"""
Driver for Xilinx devices using xsdb (Xilinx System Debugger).

Provides high-level interface for JTAG operations on Xilinx FPGAs and SoCs.
"""

import attr

from labgrid.factory import target_factory
from labgrid.protocol import BootstrapProtocol, ResetProtocol, InfoProtocol
from labgrid.step import step
from labgrid.driver.common import Driver
from labgrid.driver.exception import ExecutionError
from labgrid.util.managedfile import ManagedFile

from .xsdb_wrapper import XSDBWrapper, XSDBError


@target_factory.reg_driver
@attr.s(eq=False)
class XilinxXSDBDriver(Driver, BootstrapProtocol, ResetProtocol, InfoProtocol):
    """
    Driver for programming and controlling Xilinx devices via JTAG using xsdb.

    Supports:
    - FPGA bitstream programming (PL)
    - ELF file loading to memory (PS)
    - System and core control (reset, run, stop)
    - Memory read/write operations
    - Device information queries

    Binds to XilinxJTAGResource.
    """

    bindings = {
        "jtag": "XilinxJTAGResource",
    }

    # Optional configuration
    bitstream = attr.ib(
        default=None,
        validator=attr.validators.optional(attr.validators.instance_of(str))
    )

    elf_file = attr.ib(
        default=None,
        validator=attr.validators.optional(attr.validators.instance_of(str))
    )

    target_core = attr.ib(
        default=None,
        validator=attr.validators.optional(attr.validators.instance_of(str))
    )

    auto_run = attr.ib(
        default=False,
        validator=attr.validators.instance_of(bool)
    )

    def __attrs_post_init__(self):
        super().__attrs_post_init__()
        self._wrapper = None
        self._connected = False

        # Resolve paths from config if available
        if self.target.env:
            if self.bitstream:
                self.bitstream = self.target.env.config.resolve_path(self.bitstream)
            if self.elf_file:
                self.elf_file = self.target.env.config.resolve_path(self.elf_file)

    def on_activate(self):
        """Initialize xsdb wrapper and connect to hardware server."""
        try:
            self._wrapper = XSDBWrapper(xsdb_path=self.jtag.xsdb_path)
            self._wrapper.connect(
                hw_server=self.jtag.hw_server,
                cable=self.jtag.cable
            )
            self._connected = True
            self.logger.info("Connected to Xilinx hardware server")

            # Set JTAG frequency if specified
            if self.jtag.jtag_frequency:
                try:
                    freq_mhz = self.jtag.jtag_frequency / 1_000_000
                    self._wrapper.execute_command(
                        f"jtag frequency {freq_mhz}M"
                    )
                    self.logger.info(f"Set JTAG frequency to {freq_mhz} MHz")
                except XSDBError as e:
                    self.logger.warning(f"Failed to set JTAG frequency: {e}")

        except XSDBError as e:
            raise ExecutionError(f"Failed to initialize xsdb: {e}")

    def on_deactivate(self):
        """Disconnect from hardware server."""
        if self._wrapper and self._connected:
            try:
                self._wrapper.disconnect()
                self._connected = False
                self.logger.info("Disconnected from hardware server")
            except XSDBError as e:
                self.logger.warning(f"Error during disconnect: {e}")
        self._wrapper = None

    @Driver.check_active
    @step(args=['path'])
    def program_bitstream(self, path=None):
        """
        Program FPGA with bitstream.

        Loads bitstream to PL (Programmable Logic) via JTAG.

        Args:
            path: Path to .bit or .bin file. Uses configured bitstream if None.

        Raises:
            ExecutionError: If programming fails
        """
        if path is None:
            if self.bitstream is None:
                raise ExecutionError("No bitstream path specified")
            path = self.bitstream

        # Resolve image path if using config
        if self.target.env:
            path = self.target.env.config.get_image_path(path)

        self.logger.info(f"Programming bitstream: {path}")

        try:
            # For remote resources, sync file to target
            mf = ManagedFile(path, self.jtag)
            mf.sync_to_resource()
            remote_path = mf.get_remote_path()

            self._wrapper.download_bitstream(remote_path)
            self.logger.info("Bitstream programmed successfully")

        except XSDBError as e:
            raise ExecutionError(f"Bitstream programming failed: {e}")

    @Driver.check_active
    @step(args=['path', 'target_core'])
    def load_elf(self, path=None, target_core=None):
        """
        Load ELF file to device memory.

        Downloads executable to PS (Processing System) memory via JTAG.

        Args:
            path: Path to ELF file. Uses configured elf_file if None.
            target_core: Target core name (e.g., "Cortex-A53 #0").
                        Uses configured target_core if None.

        Raises:
            ExecutionError: If loading fails
        """
        if path is None:
            if self.elf_file is None:
                raise ExecutionError("No ELF path specified")
            path = self.elf_file

        if target_core is None:
            target_core = self.target_core

        # Resolve image path if using config
        if self.target.env:
            path = self.target.env.config.get_image_path(path)

        self.logger.info(f"Loading ELF: {path}")

        try:
            # For remote resources, sync file to target
            mf = ManagedFile(path, self.jtag)
            mf.sync_to_resource()
            remote_path = mf.get_remote_path()

            self._wrapper.download_elf(remote_path, target=target_core)
            self.logger.info("ELF loaded successfully")

            if self.auto_run:
                self.run_core(target_core)

        except XSDBError as e:
            raise ExecutionError(f"ELF loading failed: {e}")

    @Driver.check_active
    @step(title='load', args=['filename'])
    def load(self, filename=None):
        """
        BootstrapProtocol implementation.

        Loads file based on extension:
        - .bit/.bin -> program_bitstream()
        - .elf -> load_elf()

        Args:
            filename: File to load. Auto-detects type from extension.
        """
        if filename is None:
            # Load configured files in order
            if self.bitstream:
                self.program_bitstream()
            if self.elf_file:
                self.load_elf()
            return

        # Detect file type and load appropriately
        filename_lower = filename.lower()
        if filename_lower.endswith(('.bit', '.bin')):
            self.program_bitstream(filename)
        elif filename_lower.endswith('.elf'):
            self.load_elf(filename)
        else:
            raise ExecutionError(
                f"Unknown file type: {filename}. "
                "Supported: .bit, .bin, .elf"
            )

    @Driver.check_active
    @step(args=['core'])
    def run_core(self, core=None):
        """
        Start execution on specified core.

        Args:
            core: Core name (e.g., "Cortex-A53 #0"). Uses target_core if None.
        """
        if core is None:
            core = self.target_core

        try:
            self._wrapper.run_target(target=core)
            self.logger.info(f"Started core: {core or 'current'}")
        except XSDBError as e:
            raise ExecutionError(f"Failed to run core: {e}")

    @Driver.check_active
    @step(args=['core'])
    def stop_core(self, core=None):
        """
        Stop execution on specified core.

        Args:
            core: Core name (e.g., "Cortex-A53 #0"). Uses target_core if None.
        """
        if core is None:
            core = self.target_core

        try:
            self._wrapper.stop_target(target=core)
            self.logger.info(f"Stopped core: {core or 'current'}")
        except XSDBError as e:
            raise ExecutionError(f"Failed to stop core: {e}")

    @Driver.check_active
    @step(args=['reset_type'])
    def reset_system(self, reset_type="system"):
        """
        Reset the system via JTAG.

        Args:
            reset_type: Type of reset - "system", "processor", or "cores"
        """
        try:
            self._wrapper.reset_system(type=reset_type)
            self.logger.info(f"Reset {reset_type}")
        except XSDBError as e:
            raise ExecutionError(f"Reset failed: {e}")

    @Driver.check_active
    @step()
    def reset(self):
        """ResetProtocol implementation - performs system reset."""
        self.reset_system("system")

    @Driver.check_active
    @step(args=['address', 'length', 'width'])
    def read_memory(self, address, length, width=32):
        """
        Read memory from device.

        Args:
            address: Memory address (int or hex string)
            length: Number of bytes to read
            width: Access width in bits (8, 16, 32, 64)

        Returns:
            bytes: Memory contents

        Raises:
            ExecutionError: If read fails
        """
        try:
            return self._wrapper.read_memory(address, length, width)
        except XSDBError as e:
            raise ExecutionError(f"Memory read failed: {e}")

    @Driver.check_active
    @step(args=['address', 'data', 'width'])
    def write_memory(self, address, data, width=32):
        """
        Write memory to device.

        Args:
            address: Memory address (int or hex string)
            data: Data to write (bytes)
            width: Access width in bits (8, 16, 32, 64)

        Raises:
            ExecutionError: If write fails
        """
        try:
            self._wrapper.write_memory(address, data, width)
        except XSDBError as e:
            raise ExecutionError(f"Memory write failed: {e}")

    @Driver.check_active
    @step()
    def get_device_info(self):
        """
        Get information about connected device.

        Returns:
            dict: Device information including family, targets, etc.
        """
        try:
            return self._wrapper.get_device_info()
        except XSDBError as e:
            raise ExecutionError(f"Failed to get device info: {e}")

    @Driver.check_active
    @step()
    def get_info(self):
        """InfoProtocol implementation - returns device information."""
        return self.get_device_info()

    @Driver.check_active
    @step()
    def list_targets(self):
        """
        List all JTAG targets on chain.

        Returns:
            list: List of target dictionaries with 'id', 'name', 'state'
        """
        try:
            return self._wrapper.list_targets()
        except XSDBError as e:
            raise ExecutionError(f"Failed to list targets: {e}")

    @Driver.check_active
    @step(args=['target'])
    def select_target(self, target):
        """
        Select target for subsequent operations.

        Args:
            target: Target ID or name (e.g., "1" or "Cortex-A53 #0")
        """
        try:
            self._wrapper.select_target(target)
            self.logger.info(f"Selected target: {target}")
        except XSDBError as e:
            raise ExecutionError(f"Failed to select target: {e}")

    @Driver.check_active
    @step(args=['core'])
    def is_target_running(self, core=None):
        """
        Check if target core is running.

        Args:
            core: Core name. Uses target_core if None.

        Returns:
            bool: True if running, False if stopped
        """
        if core is None:
            core = self.target_core

        try:
            return self._wrapper.is_target_running(target=core)
        except XSDBError as e:
            raise ExecutionError(f"Failed to check target state: {e}")

    @Driver.check_active
    @step()
    def is_device_programmed(self):
        """
        Check if PL (FPGA fabric) is programmed.

        Returns:
            bool: True if PL is configured with bitstream

        Note:
            This is a simplified check. Some devices may report
            programming state differently.
        """
        try:
            # Query device info and check for programmed state
            info = self._wrapper.get_device_info()

            # Check if we can see targets - indicates device is programmed
            # This is a heuristic as xsdb doesn't have direct PL status query
            if info.get('targets'):
                return len(info['targets']) > 0

            return False
        except XSDBError:
            return False
