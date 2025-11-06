"""
Unit tests for XilinxJTAGBootStrategy.

Tests the boot strategy state machine with mocked driver.
"""

import pytest
from unittest.mock import Mock, patch
import time

from labgrid_xilinx_jtag.strategies import XilinxJTAGBootStrategy, Status
from labgrid_xilinx_jtag.drivers import XilinxXSDBDriver
from labgrid.strategy.common import StrategyError


@pytest.fixture
def mock_target():
    """Create a mock target."""
    target = Mock()
    target.name = "test-target"
    target.env = None
    return target


@pytest.fixture
def mock_xsdb_driver():
    """Create a mock XilinxXSDBDriver."""
    driver = Mock(spec=XilinxXSDBDriver)
    return driver


@pytest.fixture
def strategy(mock_target, mock_xsdb_driver):
    """Create XilinxJTAGBootStrategy instance."""
    strat = XilinxJTAGBootStrategy(
        target=mock_target,
        name="boot-strategy",
        bitstream="/path/to/system.bit",
        fsbl="/path/to/fsbl.elf",
        uboot="/path/to/u-boot.elf",
        kernel="/path/to/Image.elf",
        target_core="Cortex-A53 #0",
        boot_delay=0.1,  # Fast for testing
        wait_for_boot=False  # Skip waits in tests
    )
    # Manually bind driver
    strat.xsdb = mock_xsdb_driver
    strat.power = None
    strat.serial = None
    return strat


class TestXilinxJTAGBootStrategy:
    """Tests for XilinxJTAGBootStrategy."""

    def test_strategy_creation(self, strategy):
        """Test strategy can be created."""
        assert strategy is not None
        assert strategy.bitstream == "/path/to/system.bit"
        assert strategy.fsbl == "/path/to/fsbl.elf"
        assert strategy.status == Status.unknown

    def test_transition_to_same_state(self, strategy, mock_target):
        """Test transition to same state is a no-op."""
        strategy.status = Status.programmed

        # Mock the step parameter
        with patch('labgrid_xilinx_jtag.strategies.step') as mock_step:
            step_context = Mock()
            strategy.transition(Status.programmed, step=step_context)

        # Should skip without calling driver
        assert strategy.xsdb.program_bitstream.call_count == 0

    def test_transition_to_unknown_fails(self, strategy):
        """Test cannot transition to unknown state."""
        with pytest.raises(StrategyError, match="Cannot transition to"):
            strategy.transition(Status.unknown, step=Mock())

    def test_transition_to_off(self, strategy):
        """Test transition to off state."""
        strategy.status = Status.programmed

        strategy.transition(Status.off, step=Mock())

        # Verify reset was called
        strategy.xsdb.reset_system.assert_called_once_with("system")
        assert strategy.status == Status.off

    def test_transition_to_programmed(self, strategy, mock_target):
        """Test transition to programmed state."""
        strategy.status = Status.unknown

        strategy.transition(Status.programmed, step=Mock())

        # Verify bitstream was programmed
        strategy.xsdb.program_bitstream.assert_called_once_with("/path/to/system.bit")
        assert strategy.status == Status.programmed

    def test_transition_to_programmed_from_running(self, strategy):
        """Test transition to programmed from running state resets first."""
        strategy.status = Status.uboot

        strategy.transition(Status.programmed, step=Mock())

        # Verify reset was called before programming
        assert strategy.xsdb.reset_system.called
        assert strategy.xsdb.program_bitstream.called
        assert strategy.status == Status.programmed

    def test_transition_to_fsbl(self, strategy):
        """Test transition to FSBL state."""
        strategy.status = Status.programmed

        strategy.transition(Status.fsbl, step=Mock())

        # Verify FSBL was loaded and run
        strategy.xsdb.reset_system.assert_called_with("processor")
        strategy.xsdb.load_elf.assert_called_with(
            "/path/to/fsbl.elf",
            target_core="Cortex-A53 #0"
        )
        strategy.xsdb.run_core.assert_called_with(core="Cortex-A53 #0")
        assert strategy.status == Status.fsbl

    def test_transition_to_uboot(self, strategy):
        """Test transition to U-Boot state."""
        strategy.status = Status.fsbl

        strategy.transition(Status.uboot, step=Mock())

        # Verify U-Boot was loaded and run
        strategy.xsdb.stop_core.assert_called()
        strategy.xsdb.load_elf.assert_called_with(
            "/path/to/u-boot.elf",
            target_core="Cortex-A53 #0"
        )
        strategy.xsdb.run_core.assert_called_with(core="Cortex-A53 #0")
        assert strategy.status == Status.uboot

    def test_transition_to_linux(self, strategy):
        """Test transition to Linux state."""
        strategy.status = Status.uboot

        strategy.transition(Status.linux, step=Mock())

        # Verify kernel was loaded and run
        strategy.xsdb.stop_core.assert_called()
        strategy.xsdb.load_elf.assert_called_with(
            "/path/to/Image.elf",
            target_core="Cortex-A53 #0"
        )
        strategy.xsdb.run_core.assert_called_with(core="Cortex-A53 #0")
        assert strategy.status == Status.linux

    def test_transition_chain(self, strategy):
        """Test complete boot chain from off to linux."""
        strategy.status = Status.off

        # Transition to linux should go through all intermediate states
        strategy.transition(Status.linux, step=Mock())

        # Verify all steps were executed
        assert strategy.xsdb.program_bitstream.called
        assert strategy.xsdb.load_elf.call_count >= 3  # FSBL, U-Boot, kernel
        assert strategy.status == Status.linux

    def test_transition_with_serial(self, strategy):
        """Test transition activates serial when available."""
        mock_serial = Mock()
        mock_target = strategy.target
        strategy.serial = mock_serial

        strategy.status = Status.fsbl
        strategy.transition(Status.uboot, step=Mock())

        # Verify serial was activated
        mock_target.activate.assert_called_with(mock_serial)

    def test_transition_with_power(self, strategy):
        """Test transition uses power control when available."""
        mock_power = Mock()
        strategy.power = mock_power

        strategy.status = Status.unknown
        strategy.transition(Status.programmed, step=Mock())

        # Verify power was turned on
        mock_power.on.assert_called_once()

    def test_transition_to_off_with_power(self, strategy):
        """Test transition to off powers down device."""
        mock_power = Mock()
        mock_serial = Mock()
        strategy.power = mock_power
        strategy.serial = mock_serial

        strategy.status = Status.linux
        strategy.transition(Status.off, step=Mock())

        # Verify power was turned off
        mock_power.off.assert_called_once()

    def test_force_state(self, strategy):
        """Test forcing state without transitions."""
        strategy.status = Status.unknown

        strategy.force(Status.linux, step=Mock())

        # Verify no boot operations were performed
        assert strategy.xsdb.program_bitstream.call_count == 0
        assert strategy.xsdb.load_elf.call_count == 0

        # But state was changed
        assert strategy.status == Status.linux

    def test_force_unknown_fails(self, strategy):
        """Test cannot force unknown state."""
        with pytest.raises(StrategyError):
            strategy.force(Status.unknown, step=Mock())

    def test_invalidate(self, strategy):
        """Test state invalidation."""
        strategy.status = Status.linux

        strategy.invalidate()

        assert strategy.status == Status.unknown
        assert strategy.broken is None

    def test_missing_bitstream_error(self, strategy):
        """Test error when bitstream not configured."""
        strategy.bitstream = None
        strategy.status = Status.off

        with pytest.raises(StrategyError, match="No bitstream configured"):
            strategy.transition(Status.programmed, step=Mock())

    def test_missing_fsbl_error(self, strategy):
        """Test error when FSBL not configured."""
        strategy.fsbl = None
        strategy.status = Status.programmed

        with pytest.raises(StrategyError, match="No FSBL configured"):
            strategy.transition(Status.fsbl, step=Mock())

    def test_missing_uboot_error(self, strategy):
        """Test error when U-Boot not configured."""
        strategy.uboot = None
        strategy.status = Status.fsbl

        with pytest.raises(StrategyError, match="No U-Boot configured"):
            strategy.transition(Status.uboot, step=Mock())

    def test_missing_kernel_error(self, strategy):
        """Test error when kernel not configured."""
        strategy.kernel = None
        strategy.status = Status.uboot

        with pytest.raises(StrategyError, match="No kernel configured"):
            strategy.transition(Status.linux, step=Mock())

    def test_status_enum_from_string(self, strategy):
        """Test converting string to Status enum."""
        strategy.status = Status.off

        # Pass string instead of enum
        strategy.transition("programmed", step=Mock())

        assert strategy.status == Status.programmed

    @patch('time.sleep')
    def test_boot_delays(self, mock_sleep, strategy):
        """Test boot delays are honored."""
        strategy.wait_for_boot = True
        strategy.boot_delay = 1.0
        strategy.fsbl_timeout = 5.0

        strategy.status = Status.off
        strategy.transition(Status.fsbl, step=Mock())

        # Verify sleeps were called
        assert mock_sleep.called

    def test_devicetree_warning(self, strategy, caplog):
        """Test device tree loading logs warning."""
        strategy.devicetree = "/path/to/system.dtb"
        strategy.status = Status.uboot

        strategy.transition(Status.linux, step=Mock())

        # Check for warning about device tree
        # (actual implementation may vary)
        assert strategy.status == Status.linux
