"""
Resources for Xilinx JTAG connections.
"""

import attr

from labgrid.factory import target_factory
from labgrid.resource import Resource


@target_factory.reg_resource
@attr.s(eq=False)
class XilinxJTAGResource(Resource):
    """
    Resource representing a JTAG connection to a Xilinx device.

    Uses Xilinx xsdb (System Debugger) for communication.

    Args:
        cable (str): JTAG cable name or "auto" for auto-detection.
                     Examples: "Digilent JTAG-HS2", "Platform Cable USB II"
        device (int): Device index on JTAG chain (default: 0)
        hw_server (str): Hardware server address in format "host:port"
                         (default: "localhost:3121")
        xsdb_path (str): Path to xsdb executable. If not specified, uses PATH
        jtag_frequency (int): JTAG frequency in Hz (optional, e.g., 10000000 for 10MHz)

    Example:
        XilinxJTAGResource:
          cable: "Digilent JTAG-HS3"
          device: 0
          hw_server: "localhost:3121"
    """

    cable = attr.ib(
        default="auto",
        validator=attr.validators.instance_of(str)
    )

    device = attr.ib(
        default=0,
        validator=attr.validators.instance_of(int)
    )

    hw_server = attr.ib(
        default="localhost:3121",
        validator=attr.validators.instance_of(str)
    )

    xsdb_path = attr.ib(
        default="xsdb",
        validator=attr.validators.instance_of(str)
    )

    jtag_frequency = attr.ib(
        default=None,
        validator=attr.validators.optional(attr.validators.instance_of(int))
    )

    def __attrs_post_init__(self):
        super().__attrs_post_init__()
        self._validate_configuration()

    def _validate_configuration(self):
        """Validate resource configuration."""
        if self.device < 0:
            raise ValueError("device index must be >= 0")

        if self.hw_server and ":" not in self.hw_server:
            raise ValueError("hw_server must be in format 'host:port'")

        if self.jtag_frequency is not None and self.jtag_frequency <= 0:
            raise ValueError("jtag_frequency must be positive")
