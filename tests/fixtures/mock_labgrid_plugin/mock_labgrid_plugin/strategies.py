"""Mock strategy for testing labgrid plugin system."""

import enum

import attr

from labgrid.factory import target_factory
from labgrid.strategy import Strategy, StrategyError
from labgrid.step import step


class Status(enum.Enum):
    """Mock strategy states."""
    unknown = 0
    off = 1
    on = 2


@target_factory.reg_driver
@attr.s(eq=False)
class MockPluginStrategy(Strategy):
    """A mock strategy provided by a plugin for testing purposes."""

    bindings = {
        "power": {"PowerProtocol", None},
    }

    status = attr.ib(default=Status.unknown)

    @step()
    def transition(self, status, *, step):  # pylint: disable=redefined-outer-name
        """Transition to a new state."""
        if not isinstance(status, Status):
            status = Status[status]

        if status == Status.unknown:
            raise StrategyError(f"can not transition to {status}")
        if status == self.status:
            step.skip("nothing to do")
            return

        if status == Status.off:
            if self.power:
                self.power.off()
        elif status == Status.on:
            if self.power:
                self.power.on()
        else:
            raise StrategyError(f"no transition found from {self.status} to {status}")

        self.status = status
