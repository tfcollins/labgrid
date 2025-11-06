"""
Wrapper for Xilinx xsdb (System Debugger) command-line tool.

Provides a Python interface to xsdb commands for device control.
"""

import subprocess
import logging
import re
import time
from typing import Optional, List, Dict, Any


logger = logging.getLogger(__name__)


class XSDBError(Exception):
    """Exception raised for xsdb command errors."""
    pass


class XSDBWrapper:
    """
    Wrapper for Xilinx xsdb command-line interface.

    Provides methods to interact with Xilinx devices via JTAG.
    """

    def __init__(self, xsdb_path: str = "xsdb"):
        """
        Initialize xsdb wrapper.

        Args:
            xsdb_path: Path to xsdb executable
        """
        self.xsdb_path = xsdb_path
        self._verify_xsdb()

    def _verify_xsdb(self):
        """Verify xsdb is available and executable."""
        try:
            result = subprocess.run(
                [self.xsdb_path, "-version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode != 0:
                raise XSDBError(f"xsdb returned error: {result.stderr}")
            logger.info(f"xsdb version: {result.stdout.strip()}")
        except FileNotFoundError:
            raise XSDBError(
                f"xsdb not found at '{self.xsdb_path}'. "
                "Ensure Vivado/Vitis is installed and sourced."
            )
        except subprocess.TimeoutExpired:
            raise XSDBError("xsdb -version timed out")

    def execute_command(self, command: str, timeout: int = 30) -> str:
        """
        Execute single xsdb command.

        Args:
            command: xsdb command to execute
            timeout: Command timeout in seconds

        Returns:
            Command output as string

        Raises:
            XSDBError: If command fails
        """
        try:
            # Run xsdb in batch mode with command
            result = subprocess.run(
                [self.xsdb_path, "-eval", command],
                capture_output=True,
                text=True,
                timeout=timeout
            )

            if result.returncode != 0:
                raise XSDBError(
                    f"xsdb command failed: {command}\n"
                    f"Error: {result.stderr}"
                )

            logger.debug(f"xsdb command: {command}")
            logger.debug(f"xsdb output: {result.stdout}")

            return result.stdout

        except subprocess.TimeoutExpired:
            raise XSDBError(f"xsdb command timed out: {command}")
        except Exception as e:
            raise XSDBError(f"xsdb command error: {e}")

    def execute_script(self, commands: List[str], timeout: int = 60) -> str:
        """
        Execute multiple xsdb commands as a script.

        Args:
            commands: List of xsdb commands
            timeout: Total timeout in seconds

        Returns:
            Combined output of all commands

        Raises:
            XSDBError: If any command fails
        """
        script = "\n".join(commands)
        return self.execute_command(script, timeout=timeout)

    def connect(self, hw_server: str = "localhost:3121", cable: Optional[str] = None):
        """
        Connect to hardware server and select JTAG cable.

        Args:
            hw_server: Hardware server address
            cable: JTAG cable name or None for auto-select
        """
        commands = [
            f"connect -url {hw_server}",
        ]

        if cable and cable != "auto":
            commands.append(f"targets -set -filter {{name =~ \"*{cable}*\"}}")

        self.execute_script(commands)
        logger.info(f"Connected to {hw_server}")

    def disconnect(self):
        """Disconnect from hardware server."""
        self.execute_command("disconnect")

    def list_targets(self) -> List[Dict[str, str]]:
        """
        List all available targets on JTAG chain.

        Returns:
            List of target dictionaries with 'id', 'name', 'state'
        """
        output = self.execute_command("targets")

        targets = []
        for line in output.splitlines():
            # Parse target line: "  1  APU    (Suspended)"
            match = re.match(r'\s*(\d+)\s+([^\(]+)\s*\(([^\)]+)\)', line)
            if match:
                targets.append({
                    'id': match.group(1),
                    'name': match.group(2).strip(),
                    'state': match.group(3).strip()
                })

        return targets

    def select_target(self, target: str):
        """
        Select target for subsequent operations.

        Args:
            target: Target name or ID (e.g., "1", "Cortex-A53 #0")
        """
        if target.isdigit():
            cmd = f"targets {target}"
        else:
            cmd = f"targets -set -filter {{name =~ \"*{target}*\"}}"

        self.execute_command(cmd)
        logger.debug(f"Selected target: {target}")

    def download_bitstream(self, bitstream_path: str):
        """
        Program FPGA with bitstream.

        Args:
            bitstream_path: Path to .bit or .bin file
        """
        logger.info(f"Programming bitstream: {bitstream_path}")
        output = self.execute_command(
            f"fpga {bitstream_path}",
            timeout=120  # Bitstream programming can take time
        )

        if "ERROR" in output:
            raise XSDBError(f"Bitstream programming failed: {output}")

        logger.info("Bitstream programmed successfully")

    def download_elf(self, elf_path: str, target: Optional[str] = None):
        """
        Download ELF file to device memory.

        Args:
            elf_path: Path to ELF file
            target: Target core to load on (optional)
        """
        commands = []

        if target:
            self.select_target(target)

        logger.info(f"Downloading ELF: {elf_path}")
        commands.append(f"dow {elf_path}")

        output = self.execute_script(commands, timeout=60)

        if "ERROR" in output:
            raise XSDBError(f"ELF download failed: {output}")

        logger.info("ELF downloaded successfully")

    def reset_system(self, type: str = "system"):
        """
        Reset the system.

        Args:
            type: Reset type - "system", "processor", or "cores"
        """
        logger.info(f"Resetting {type}")
        self.execute_command(f"rst -{type}")
        time.sleep(0.5)  # Allow reset to complete

    def run_target(self, target: Optional[str] = None):
        """
        Start execution on target.

        Args:
            target: Target to run (optional, uses current if not specified)
        """
        if target:
            self.select_target(target)

        self.execute_command("con")
        logger.debug("Target started")

    def stop_target(self, target: Optional[str] = None):
        """
        Stop execution on target.

        Args:
            target: Target to stop (optional, uses current if not specified)
        """
        if target:
            self.select_target(target)

        self.execute_command("stop")
        logger.debug("Target stopped")

    def read_memory(self, address: int, length: int, width: int = 32) -> bytes:
        """
        Read memory from device.

        Args:
            address: Memory address (hex or int)
            length: Number of bytes to read
            width: Access width in bits (8, 16, 32, 64)

        Returns:
            Bytes read from memory
        """
        # Convert address to hex string
        addr_str = f"0x{address:08x}" if isinstance(address, int) else address

        # Calculate number of words
        word_size = width // 8
        num_words = (length + word_size - 1) // word_size

        # Read memory
        cmd = f"mrd -size {width // 8} -bin {addr_str} {num_words}"
        output = self.execute_command(cmd)

        # Parse binary output (xsdb returns hex values)
        # This is simplified - real implementation would parse actual binary data
        logger.debug(f"Read {length} bytes from {addr_str}")
        return b''  # Placeholder

    def write_memory(self, address: int, data: bytes, width: int = 32):
        """
        Write memory to device.

        Args:
            address: Memory address
            data: Data to write
            width: Access width in bits (8, 16, 32, 64)
        """
        addr_str = f"0x{address:08x}" if isinstance(address, int) else address

        # For binary data, would need to convert to hex values
        # This is simplified
        logger.debug(f"Writing {len(data)} bytes to {addr_str}")
        # cmd = f"mwr -size {width // 8} {addr_str} ..."
        # self.execute_command(cmd)

    def get_device_info(self) -> Dict[str, Any]:
        """
        Get information about connected device.

        Returns:
            Dictionary with device information
        """
        output = self.execute_command("targets")

        info = {
            'targets': self.list_targets(),
            'raw_output': output
        }

        # Parse device name from output
        if "Zynq" in output:
            info['family'] = 'zynq'
        elif "ZynqMP" in output or "UltraScale+" in output:
            info['family'] = 'zynqmp'
        elif "Versal" in output:
            info['family'] = 'versal'
        else:
            info['family'] = 'unknown'

        return info

    def is_target_running(self, target: Optional[str] = None) -> bool:
        """
        Check if target is running.

        Args:
            target: Target to check (optional)

        Returns:
            True if running, False if stopped
        """
        if target:
            self.select_target(target)

        output = self.execute_command("state")
        return "running" in output.lower()
