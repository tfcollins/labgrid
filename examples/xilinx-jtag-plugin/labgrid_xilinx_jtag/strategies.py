"""
Boot strategy for Xilinx devices using JTAG.

Manages complete boot sequence from bitstream programming through Linux boot.
"""

import enum
import time

import attr

from labgrid.factory import target_factory
from labgrid.step import step
from labgrid.strategy.common import Strategy, StrategyError, never_retry


class Status(enum.Enum):
    """
    Boot states for Xilinx devices.

    State transitions:
    unknown -> off -> programmed -> fsbl -> uboot -> linux
    """
    unknown = 0   # Initial/unknown state
    off = 1       # Device powered off or in reset
    programmed = 2  # PL programmed with bitstream
    fsbl = 3      # First Stage Boot Loader running
    uboot = 4     # U-Boot running
    linux = 5     # Linux kernel loaded and running


@target_factory.reg_driver
@attr.s(eq=False)
class XilinxJTAGBootStrategy(Strategy):
    """
    Strategy for booting Xilinx devices via JTAG.

    Supports complete boot sequence for Zynq-7000, ZynqMP, and Versal:
    1. Program PL with bitstream (FPGA fabric)
    2. Load and run FSBL (First Stage Boot Loader)
    3. Load and run U-Boot
    4. Load and run Linux kernel

    Can also be used for simpler scenarios:
    - FPGA-only (just bitstream)
    - Bare-metal (bitstream + application ELF)
    - Custom boot sequences

    Bindings:
        xsdb: XilinxXSDBDriver for JTAG operations
        power: (Optional) PowerProtocol for device power control
        serial: (Optional) ConsoleProtocol for boot monitoring
    """

    bindings = {
        "xsdb": "XilinxXSDBDriver",
        # Optional bindings
        "power": {"PowerProtocol", None},
        "serial": {"ConsoleProtocol", None},
    }

    # Boot image paths (resolved from config)
    bitstream = attr.ib(
        default=None,
        validator=attr.validators.optional(attr.validators.instance_of(str))
    )

    fsbl = attr.ib(
        default=None,
        validator=attr.validators.optional(attr.validators.instance_of(str))
    )

    uboot = attr.ib(
        default=None,
        validator=attr.validators.optional(attr.validators.instance_of(str))
    )

    kernel = attr.ib(
        default=None,
        validator=attr.validators.optional(attr.validators.instance_of(str))
    )

    devicetree = attr.ib(
        default=None,
        validator=attr.validators.optional(attr.validators.instance_of(str))
    )

    # Boot configuration
    target_core = attr.ib(
        default=None,
        validator=attr.validators.optional(attr.validators.instance_of(str))
    )

    boot_delay = attr.ib(
        default=1.0,
        validator=attr.validators.instance_of((int, float))
    )

    wait_for_boot = attr.ib(
        default=True,
        validator=attr.validators.instance_of(bool)
    )

    fsbl_timeout = attr.ib(
        default=10.0,
        validator=attr.validators.instance_of((int, float))
    )

    uboot_timeout = attr.ib(
        default=30.0,
        validator=attr.validators.instance_of((int, float))
    )

    linux_timeout = attr.ib(
        default=60.0,
        validator=attr.validators.instance_of((int, float))
    )

    # Current state
    status = attr.ib(default=Status.unknown)

    def __attrs_post_init__(self):
        super().__attrs_post_init__()

        # Resolve paths from config if available
        if self.target.env:
            config = self.target.env.config
            if self.bitstream:
                self.bitstream = config.resolve_path(self.bitstream)
            if self.fsbl:
                self.fsbl = config.resolve_path(self.fsbl)
            if self.uboot:
                self.uboot = config.resolve_path(self.uboot)
            if self.kernel:
                self.kernel = config.resolve_path(self.kernel)
            if self.devicetree:
                self.devicetree = config.resolve_path(self.devicetree)

    @never_retry
    @step(args=['status'])
    def transition(self, status, *, step):  # pylint: disable=redefined-outer-name
        """
        Transition to the requested boot state.

        Args:
            status: Target Status to transition to

        Raises:
            StrategyError: If transition is not possible
        """
        if not isinstance(status, Status):
            status = Status[status]

        if status == Status.unknown:
            raise StrategyError(f"Cannot transition to {status}")

        if status == self.status:
            step.skip("nothing to do")
            return  # Already in requested state

        # Activate JTAG driver for all transitions
        self.target.activate(self.xsdb)

        if status == Status.off:
            self._transition_to_off()
        elif status == Status.programmed:
            self._transition_to_programmed()
        elif status == Status.fsbl:
            self._transition_to_fsbl()
        elif status == Status.uboot:
            self._transition_to_uboot()
        elif status == Status.linux:
            self._transition_to_linux()
        else:
            raise StrategyError(
                f"No transition found from {self.status} to {status}"
            )

        self.status = status

    def _transition_to_off(self):
        """Transition to off state - reset system and stop cores."""
        # Stop any running cores
        try:
            self.xsdb.stop_core()
        except Exception as e:
            self.logger.debug(f"Could not stop core: {e}")

        # Reset system
        self.xsdb.reset_system("system")

        # If power control available, power off
        if self.power:
            self.target.activate(self.power)
            self.power.off()
            if self.serial:
                self.target.deactivate(self.serial)

    def _transition_to_programmed(self):
        """Transition to programmed state - program PL with bitstream."""
        # Ensure we start from off state
        if self.status != Status.off:
            self.transition(Status.off)

        # Power on if power control available
        if self.power:
            self.power.on()
            time.sleep(self.boot_delay)

        # Program bitstream
        if not self.bitstream:
            raise StrategyError("No bitstream configured")

        self.logger.info("Programming FPGA with bitstream")
        self.xsdb.program_bitstream(self.bitstream)

        # Wait for PL to stabilize
        time.sleep(self.boot_delay)

    def _transition_to_fsbl(self):
        """Transition to FSBL state - load and run first stage bootloader."""
        # Ensure PL is programmed first
        if self.status not in (Status.programmed, Status.off):
            self.transition(Status.programmed)
        elif self.status == Status.off:
            self.transition(Status.programmed)

        if not self.fsbl:
            raise StrategyError("No FSBL configured")

        self.logger.info("Loading and running FSBL")

        # Reset PS before loading FSBL
        self.xsdb.reset_system("processor")
        time.sleep(0.5)

        # Load FSBL
        self.xsdb.load_elf(self.fsbl, target_core=self.target_core)

        # Run FSBL
        self.xsdb.run_core(core=self.target_core)

        # Wait for FSBL initialization
        if self.wait_for_boot:
            self.logger.info(f"Waiting {self.fsbl_timeout}s for FSBL to initialize")
            time.sleep(self.fsbl_timeout)

            # Check if still running (FSBL should complete and stop)
            # Some FSBLs run continuously, others exit
            # This is device/implementation specific

    def _transition_to_uboot(self):
        """Transition to U-Boot state - load and run U-Boot."""
        # Ensure FSBL has run
        if self.status not in (Status.fsbl, Status.programmed, Status.off):
            self.transition(Status.fsbl)
        elif self.status in (Status.programmed, Status.off):
            self.transition(Status.fsbl)

        if not self.uboot:
            raise StrategyError("No U-Boot configured")

        self.logger.info("Loading and running U-Boot")

        # Stop core before loading U-Boot
        self.xsdb.stop_core(core=self.target_core)
        time.sleep(0.5)

        # Load U-Boot
        self.xsdb.load_elf(self.uboot, target_core=self.target_core)

        # Run U-Boot
        self.xsdb.run_core(core=self.target_core)

        # Activate serial console if available
        if self.serial:
            self.target.activate(self.serial)

        # Wait for U-Boot to initialize
        if self.wait_for_boot:
            self.logger.info(f"Waiting {self.uboot_timeout}s for U-Boot to initialize")
            time.sleep(self.uboot_timeout)

    def _transition_to_linux(self):
        """Transition to Linux state - load and run Linux kernel."""
        # Ensure U-Boot has run
        if self.status not in (Status.uboot, Status.fsbl, Status.programmed, Status.off):
            self.transition(Status.uboot)
        elif self.status in (Status.fsbl, Status.programmed, Status.off):
            self.transition(Status.uboot)

        if not self.kernel:
            raise StrategyError("No kernel configured")

        self.logger.info("Loading and running Linux kernel")

        # Stop core before loading kernel
        self.xsdb.stop_core(core=self.target_core)
        time.sleep(0.5)

        # Load device tree if provided
        if self.devicetree:
            self.logger.info(f"Loading device tree: {self.devicetree}")
            # Device tree loading is implementation-specific
            # May require loading to specific memory address
            # For now, log a warning if provided
            self.logger.warning(
                "Device tree loading via JTAG requires custom implementation"
            )

        # Load kernel
        self.xsdb.load_elf(self.kernel, target_core=self.target_core)

        # Run kernel
        self.xsdb.run_core(core=self.target_core)

        # Ensure serial console is active
        if self.serial:
            self.target.activate(self.serial)

        # Wait for Linux to boot
        if self.wait_for_boot:
            self.logger.info(f"Waiting {self.linux_timeout}s for Linux to boot")
            time.sleep(self.linux_timeout)

    @never_retry
    @step(args=['status'])
    def force(self, status):
        """
        Force strategy to assume current state without transitions.

        Useful for recovery when state is known but strategy is out of sync.

        Args:
            status: Status to force

        Raises:
            StrategyError: If status cannot be forced
        """
        if not isinstance(status, Status):
            status = Status[status]

        if status == Status.unknown:
            raise StrategyError(f"Cannot force to {status}")

        # Activate JTAG for verification
        self.target.activate(self.xsdb)

        # Activate serial if available and in running state
        if status in (Status.uboot, Status.linux) and self.serial:
            self.target.activate(self.serial)

        self.logger.info(f"Forcing state to {status}")
        self.status = status

    def invalidate(self):
        """
        Invalidate current state, forcing re-detection on next transition.

        Useful after manual interventions or external resets.
        """
        self.logger.info("Invalidating strategy state")
        self.status = Status.unknown
        self.broken = None
