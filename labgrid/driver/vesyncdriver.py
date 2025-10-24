import attr
import time

from labgrid.driver import Driver

# from labgrid.driver.mixin.powerresetmixin import PowerResetMixin
# from labgrid.driver.protocol.powerprotocol import PowerProtocol
from .powerdriver import PowerResetMixin
from ..protocol import PowerProtocol
from ..factory import target_factory

from labgrid.step import step
import logging

from pyvesync import VeSync


@target_factory.reg_driver
@attr.s(eq=False)
class VesyncPowerDriver(Driver, PowerResetMixin, PowerProtocol):
    """VesyncPowerDriver - Driver using a Vesync Smart Outlet
    to control a target's power - https://github.com/webdjoe/pyvesync.
    Uses pyvesync tool to control the outlet."""

    bindings = {"vesync_outlet": {"VesyncOutlet"}}

    def __attrs_post_init__(self):
        super().__attrs_post_init__()
        self.logger = logging.getLogger(f"{self}")
        self.logger.info("Logging into VeSync account")
        self.pdu_dev = VeSync(self.vesync_outlet.username, self.vesync_outlet.password)
        self.pdu_dev.login()
        self.pdu_dev.update()
        self.outlets = []
        # Check and store all outlets
        self._known_outlets = [o.device_name for o in self.pdu_dev.outlets]
        outlet_names = self.vesync_outlet.outlet_names.split(",")
        assert len(outlet_names) > 0, "No outlet names provided"
        for name in outlet_names:
            outlet = self._get_outlet_vesync(name.strip())
            self.outlets.append(outlet)
            self.logger.info(f"Using VeSync outlet: {outlet.device_name}")

    def _get_outlet_vesync(self, name):
        """Get VeSync outlet by name or index"""
        if isinstance(name, str):
            for o in self.pdu_dev.outlets:
                if o.device_name == name:
                    return o
            raise Exception(
                f"Outlet {name} not found" + f" (known outlets: {self._known_outlets})"
            )
        elif isinstance(name, int):
            if name < 0 or name >= len(self.pdu_dev.outlets):
                raise Exception(f"Outlet index {name} out of range")
            return self.pdu_dev.outlets[name]
        else:
            raise Exception("Outlet must be a string or integer")

    @Driver.check_active
    @step()
    def on(self):
        for outlet in self.outlets:
            outlet.turn_on()
        self.logger.info("Powered ON via Vesync outlet")

    @Driver.check_active
    @step()
    def off(self):
        for outlet in self.outlets:
            outlet.turn_off()
        self.logger.info("Powered OFF via Vesync outlet")

    @Driver.check_active
    @step()
    def reset(self):
        self.off()
        self.logger.info(
            "Waiting %.1f seconds before powering ON", self.vesync_outlet.delay
        )
        time.sleep(self.vesync_outlet.delay)
        self.on()

    @Driver.check_active
    @step()
    def cycle(self):
        self.off()
        time.sleep(self.vesync_outlet.delay)
        self.on()

    @Driver.check_active
    @step()
    def get(self):
        return all(outlet.is_on for outlet in self.outlets)
