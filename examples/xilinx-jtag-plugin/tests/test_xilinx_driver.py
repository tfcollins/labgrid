"""
Unit tests for XilinxXSDBDriver.

Tests the driver functionality with mocked xsdb_wrapper.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import attr

from labgrid_xilinx_jtag.drivers import XilinxXSDBDriver
from labgrid_xilinx_jtag.resources import XilinxJTAGResource
from labgrid_xilinx_jtag.xsdb_wrapper import XSDBError
from labgrid.driver.exception import ExecutionError


@pytest.fixture
def mock_target():
    """Create a mock target."""
    target = Mock()
    target.name = "test-target"
    target.env = None
    return target


@pytest.fixture
def mock_resource(mock_target):
    """Create a mock XilinxJTAGResource."""
    resource = XilinxJTAGResource(
        target=mock_target,
        name="jtag",
        cable="auto",
        device=0,
        hw_server="localhost:3121",
        xsdb_path="xsdb"
    )
    return resource


@pytest.fixture
def driver(mock_target, mock_resource):
    """Create XilinxXSDBDriver instance."""
    drv = XilinxXSDBDriver(
        target=mock_target,
        name="xsdb",
        bitstream="/path/to/design.bit",
        elf_file="/path/to/app.elf",
        target_core="Cortex-A9 #0"
    )
    # Manually bind resource
    drv.jtag = mock_resource
    return drv


class TestXilinxXSDBDriver:
    """Tests for XilinxXSDBDriver."""

    def test_driver_creation(self, driver):
        """Test driver can be created."""
        assert driver is not None
        assert driver.bitstream == "/path/to/design.bit"
        assert driver.elf_file == "/path/to/app.elf"
        assert driver.target_core == "Cortex-A9 #0"

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    @patch('labgrid_xilinx_jtag.drivers.ManagedFile')
    def test_activation(self, mock_mf, mock_wrapper_class, driver):
        """Test driver activation connects to hardware server."""
        mock_wrapper = Mock()
        mock_wrapper_class.return_value = mock_wrapper

        driver.on_activate()

        # Verify wrapper was created and connected
        mock_wrapper_class.assert_called_once_with(xsdb_path="xsdb")
        mock_wrapper.connect.assert_called_once_with(
            hw_server="localhost:3121",
            cable="auto"
        )

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    def test_deactivation(self, mock_wrapper_class, driver):
        """Test driver deactivation disconnects."""
        mock_wrapper = Mock()
        mock_wrapper_class.return_value = mock_wrapper

        driver.on_activate()
        driver.on_deactivate()

        mock_wrapper.disconnect.assert_called_once()

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    @patch('labgrid_xilinx_jtag.drivers.ManagedFile')
    def test_program_bitstream(self, mock_mf_class, mock_wrapper_class, driver):
        """Test bitstream programming."""
        mock_wrapper = Mock()
        mock_wrapper_class.return_value = mock_wrapper

        mock_mf = Mock()
        mock_mf.get_remote_path.return_value = "/remote/design.bit"
        mock_mf_class.return_value = mock_mf

        driver.on_activate()
        driver.program_bitstream()

        # Verify file was synced and bitstream downloaded
        mock_mf.sync_to_resource.assert_called_once()
        mock_wrapper.download_bitstream.assert_called_once_with("/remote/design.bit")

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    @patch('labgrid_xilinx_jtag.drivers.ManagedFile')
    def test_program_bitstream_with_path(self, mock_mf_class, mock_wrapper_class, driver):
        """Test bitstream programming with explicit path."""
        mock_wrapper = Mock()
        mock_wrapper_class.return_value = mock_wrapper

        mock_mf = Mock()
        mock_mf.get_remote_path.return_value = "/remote/custom.bit"
        mock_mf_class.return_value = mock_mf

        driver.on_activate()
        driver.program_bitstream("/path/to/custom.bit")

        mock_wrapper.download_bitstream.assert_called_once_with("/remote/custom.bit")

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    def test_program_bitstream_error(self, mock_wrapper_class, driver):
        """Test bitstream programming error handling."""
        mock_wrapper = Mock()
        mock_wrapper.download_bitstream.side_effect = XSDBError("Programming failed")
        mock_wrapper_class.return_value = mock_wrapper

        driver.on_activate()

        with pytest.raises(ExecutionError, match="Bitstream programming failed"):
            driver.program_bitstream()

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    @patch('labgrid_xilinx_jtag.drivers.ManagedFile')
    def test_load_elf(self, mock_mf_class, mock_wrapper_class, driver):
        """Test ELF loading."""
        mock_wrapper = Mock()
        mock_wrapper_class.return_value = mock_wrapper

        mock_mf = Mock()
        mock_mf.get_remote_path.return_value = "/remote/app.elf"
        mock_mf_class.return_value = mock_mf

        driver.on_activate()
        driver.load_elf()

        mock_wrapper.download_elf.assert_called_once_with(
            "/remote/app.elf",
            target="Cortex-A9 #0"
        )

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    @patch('labgrid_xilinx_jtag.drivers.ManagedFile')
    def test_load_elf_auto_run(self, mock_mf_class, mock_wrapper_class, driver):
        """Test ELF loading with auto-run."""
        driver.auto_run = True

        mock_wrapper = Mock()
        mock_wrapper_class.return_value = mock_wrapper

        mock_mf = Mock()
        mock_mf.get_remote_path.return_value = "/remote/app.elf"
        mock_mf_class.return_value = mock_mf

        driver.on_activate()
        driver.load_elf()

        # Verify both download and run were called
        mock_wrapper.download_elf.assert_called_once()
        mock_wrapper.run_target.assert_called_once()

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    @patch('labgrid_xilinx_jtag.drivers.ManagedFile')
    def test_load_bootstrap_protocol(self, mock_mf_class, mock_wrapper_class, driver):
        """Test load() method (BootstrapProtocol)."""
        mock_wrapper = Mock()
        mock_wrapper_class.return_value = mock_wrapper

        mock_mf = Mock()
        mock_mf.get_remote_path.return_value = "/remote/file"
        mock_mf_class.return_value = mock_mf

        driver.on_activate()

        # Test .bit file
        driver.load("/path/to/design.bit")
        assert mock_wrapper.download_bitstream.called

        # Test .elf file
        mock_wrapper.reset_mock()
        driver.load("/path/to/app.elf")
        assert mock_wrapper.download_elf.called

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    def test_run_stop_core(self, mock_wrapper_class, driver):
        """Test core run/stop operations."""
        mock_wrapper = Mock()
        mock_wrapper_class.return_value = mock_wrapper

        driver.on_activate()

        # Test run
        driver.run_core()
        mock_wrapper.run_target.assert_called_with(target="Cortex-A9 #0")

        # Test stop
        driver.stop_core()
        mock_wrapper.stop_target.assert_called_with(target="Cortex-A9 #0")

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    def test_reset_system(self, mock_wrapper_class, driver):
        """Test system reset."""
        mock_wrapper = Mock()
        mock_wrapper_class.return_value = mock_wrapper

        driver.on_activate()

        driver.reset_system("processor")
        mock_wrapper.reset_system.assert_called_once_with(type="processor")

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    def test_reset_protocol(self, mock_wrapper_class, driver):
        """Test ResetProtocol implementation."""
        mock_wrapper = Mock()
        mock_wrapper_class.return_value = mock_wrapper

        driver.on_activate()

        driver.reset()
        mock_wrapper.reset_system.assert_called_once_with(type="system")

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    def test_memory_operations(self, mock_wrapper_class, driver):
        """Test memory read/write."""
        mock_wrapper = Mock()
        mock_wrapper.read_memory.return_value = b"test data"
        mock_wrapper_class.return_value = mock_wrapper

        driver.on_activate()

        # Test read
        data = driver.read_memory(0x100000, 16)
        assert data == b"test data"
        mock_wrapper.read_memory.assert_called_once_with(0x100000, 16, 32)

        # Test write
        driver.write_memory(0x100000, b"new data", width=16)
        mock_wrapper.write_memory.assert_called_once_with(0x100000, b"new data", 16)

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    def test_get_device_info(self, mock_wrapper_class, driver):
        """Test device info retrieval."""
        mock_wrapper = Mock()
        mock_wrapper.get_device_info.return_value = {
            "family": "Zynq-7000",
            "targets": ["Cortex-A9 #0", "Cortex-A9 #1"]
        }
        mock_wrapper_class.return_value = mock_wrapper

        driver.on_activate()

        info = driver.get_device_info()
        assert info["family"] == "Zynq-7000"
        assert len(info["targets"]) == 2

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    def test_list_targets(self, mock_wrapper_class, driver):
        """Test JTAG target listing."""
        mock_wrapper = Mock()
        mock_wrapper.list_targets.return_value = [
            {"id": "1", "name": "Cortex-A9 #0", "state": "running"},
            {"id": "2", "name": "Cortex-A9 #1", "state": "stopped"}
        ]
        mock_wrapper_class.return_value = mock_wrapper

        driver.on_activate()

        targets = driver.list_targets()
        assert len(targets) == 2
        assert targets[0]["name"] == "Cortex-A9 #0"

    @patch('labgrid_xilinx_jtag.drivers.XSDBWrapper')
    def test_is_device_programmed(self, mock_wrapper_class, driver):
        """Test device programmed check."""
        mock_wrapper = Mock()
        mock_wrapper.get_device_info.return_value = {
            "targets": ["Cortex-A9 #0"]
        }
        mock_wrapper_class.return_value = mock_wrapper

        driver.on_activate()

        assert driver.is_device_programmed() is True

        # Test unprogrammed
        mock_wrapper.get_device_info.return_value = {"targets": []}
        assert driver.is_device_programmed() is False
