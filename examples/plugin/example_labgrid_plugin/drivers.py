"""
Example driver for controlling a network power switch.

This demonstrates how to create a driver in a labgrid plugin.
"""

import attr

from labgrid.factory import target_factory
from labgrid.driver import Driver
from labgrid.protocol import PowerProtocol
from labgrid.step import step


@target_factory.reg_driver
@attr.s(eq=False)
class ExamplePowerDriver(Driver, PowerProtocol):
    """
    Driver for controlling a network power switch via HTTP.

    This is a simplified example. Real implementations would:
    - Make actual HTTP requests to the power switch
    - Handle authentication
    - Parse responses and check for errors
    - Implement proper timeouts and retries

    The driver implements the PowerProtocol, providing on(), off(), and cycle() methods.
    """

    bindings = {
        "resource": "ExamplePowerResource",
    }

    def __attrs_post_init__(self):
        super().__attrs_post_init__()
        self._powered = False
        self.log = self.target.log.getChild(self.__class__.__name__)

    @step()
    def on(self):
        """
        Turn power on.

        In a real implementation, this would make an HTTP request like:
        POST http://{host}:{port}/power/on
        """
        self.log.info("Turning power on for %s", self.resource.host)

        # Simulate power-on operation
        # Real implementation would do:
        # import requests
        # response = requests.post(f"{self.resource.url}/power/on")
        # response.raise_for_status()

        self._powered = True
        self.log.info("Power is ON")

    @step()
    def off(self):
        """
        Turn power off.

        In a real implementation, this would make an HTTP request like:
        POST http://{host}:{port}/power/off
        """
        self.log.info("Turning power off for %s", self.resource.host)

        # Simulate power-off operation
        # Real implementation would do:
        # import requests
        # response = requests.post(f"{self.resource.url}/power/off")
        # response.raise_for_status()

        self._powered = False
        self.log.info("Power is OFF")

    @step()
    def cycle(self):
        """
        Power cycle the device (off, wait, on).

        This is a common operation for recovering stuck devices.
        """
        import time

        self.log.info("Power cycling device")
        self.off()

        # Wait between off and on
        time.sleep(2)

        self.on()
        self.log.info("Power cycle complete")

    @step()
    def get(self):
        """
        Get current power state.

        Returns:
            bool: True if powered on, False if powered off

        In a real implementation, this would query the actual device state:
        GET http://{host}:{port}/power/status
        """
        self.log.debug("Querying power state: %s", self._powered)
        return self._powered
