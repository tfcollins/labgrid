def test_example_power_driver(target):
    power = target.get_driver("ExamplePowerDriver")
    power.on()
    assert power._powered
    power.off()
    assert power._powered is False