"""Mock driver for testing labgrid plugin system."""

import attr

from labgrid.factory import target_factory
from labgrid.driver import Driver
from labgrid.protocol import PowerProtocol
from labgrid.step import step


@target_factory.reg_driver
@attr.s(eq=False)
class MockPluginDriver(Driver, PowerProtocol):
    """A mock driver provided by a plugin for testing purposes."""

    bindings = {
        "resource": {"MockPluginResource", None},
    }

    def __attrs_post_init__(self):
        super().__attrs_post_init__()
        self._state = False

    @step()
    def on(self):
        """Turn power on."""
        self._state = True

    @step()
    def off(self):
        """Turn power off."""
        self._state = False

    @step()
    def cycle(self):
        """Cycle power."""
        self.off()
        self.on()

    @step()
    def get(self):
        """Get power state."""
        return self._state
