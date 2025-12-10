"""Test example plugin strategy"""

import pytest

@pytest.fixture(scope="function")
def booting(strategy, capsys):
    with capsys.disabled():
        strategy.transition("booting")
    yield
    with capsys.disabled():
        strategy.transition("off")

def test_example_power_driver(target, booting):
    power = target.get_driver("ExamplePowerDriver")
    assert power._powered
    power.off()
    assert power._powered is False
    power.on()
    assert power._powered
