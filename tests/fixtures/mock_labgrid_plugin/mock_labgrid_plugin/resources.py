"""Mock resource for testing labgrid plugin system."""

import attr

from labgrid.factory import target_factory
from labgrid.resource import Resource


@target_factory.reg_resource
@attr.s(eq=False)
class MockPluginResource(Resource):
    """A mock resource provided by a plugin for testing purposes."""

    host = attr.ib(default="localhost", validator=attr.validators.instance_of(str))
    port = attr.ib(default=9999, validator=attr.validators.instance_of(int))
