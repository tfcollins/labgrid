"""
Example resource for a network-controlled power switch.

This demonstrates how to create a resource in a labgrid plugin.
"""

import attr

from labgrid.factory import target_factory
from labgrid.resource import Resource


@target_factory.reg_resource
@attr.s(eq=False)
class ExamplePowerResource(Resource):
    """
    Resource representing a network-controlled power switch.

    This is a simplified example. Real implementations would include:
    - Authentication credentials
    - SSL/TLS configuration
    - Port/outlet selection
    - Timeout settings

    Args:
        host (str): Hostname or IP address of the power switch
        port (int): HTTP port for the power switch API (default: 8080)
    """

    host = attr.ib(validator=attr.validators.instance_of(str))
    port = attr.ib(
        default=8080,
        validator=attr.validators.instance_of(int)
    )

    def __attrs_post_init__(self):
        super().__attrs_post_init__()
        # Additional initialization if needed
        self.url = f"http://{self.host}:{self.port}"
