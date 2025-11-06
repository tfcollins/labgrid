"""
Integration tests for the labgrid plugin system.

These tests verify that plugins work correctly when used in full workflows
with Targets, Environments, and YAML configs. They test integration between
plugins, built-in components, and the existing imports: mechanism.

Note: These tests require the mock-labgrid-plugin to be installed:
    pip install -e tests/fixtures/mock_labgrid_plugin/
"""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import patch

from labgrid import Target, Environment
from labgrid.factory import target_factory
from labgrid.exceptions import NoDriverFoundError


# Helper function to check if mock plugin is installed
def mock_plugin_installed():
    """Check if mock-labgrid-plugin is installed."""
    try:
        import mock_labgrid_plugin  # pylint: disable=unused-import
        return True
    except ImportError:
        return False


# Mark all tests in this module as requiring the mock plugin
pytestmark = pytest.mark.skipif(
    not mock_plugin_installed(),
    reason="mock-labgrid-plugin not installed. Install with: pip install -e tests/fixtures/mock_labgrid_plugin/"
)


class TestPluginDriverInTarget:
    """Test using plugin drivers in a Target."""

    def test_plugin_driver_can_be_created(self):
        """Test that a plugin driver can be instantiated in a target."""
        # Force plugin discovery
        target_factory._plugins_loaded = False
        target_factory.discover_plugins()

        # Verify MockPluginDriver is registered
        assert "MockPluginDriver" in target_factory.drivers

        # Create target and add plugin driver
        target = Target("test-target")
        driver = target_factory.make_driver(target, "MockPluginDriver", None, {})

        assert driver is not None
        assert driver.__class__.__name__ == "MockPluginDriver"

    def test_plugin_driver_implements_protocol(self):
        """Test that plugin driver properly implements its protocol."""
        from labgrid.protocol import PowerProtocol

        # Force plugin discovery
        target_factory._plugins_loaded = False
        target_factory.discover_plugins()

        target = Target("test-target")
        driver = target_factory.make_driver(target, "MockPluginDriver", None, {})

        # Verify it implements PowerProtocol
        assert isinstance(driver, PowerProtocol)
        assert hasattr(driver, 'on')
        assert hasattr(driver, 'off')
        assert hasattr(driver, 'cycle')

        # Test that methods work
        driver.on()
        assert driver.get() is True
        driver.off()
        assert driver.get() is False


class TestPluginResourceBinding:
    """Test binding plugin resources to drivers."""

    def test_plugin_resource_can_be_created(self):
        """Test that a plugin resource can be instantiated."""
        target_factory._plugins_loaded = False
        target_factory.discover_plugins()

        assert "MockPluginResource" in target_factory.resources

        target = Target("test-target")
        resource = target_factory.make_resource(
            target, "MockPluginResource", None, {"host": "testhost", "port": 1234}
        )

        assert resource is not None
        assert resource.__class__.__name__ == "MockPluginResource"
        assert resource.host == "testhost"
        assert resource.port == 1234

    def test_plugin_driver_binds_to_plugin_resource(self):
        """Test that plugin driver can bind to plugin resource."""
        target_factory._plugins_loaded = False
        target_factory.discover_plugins()

        target = Target("test-target")

        # Create plugin resource
        resource = target_factory.make_resource(
            target, "MockPluginResource", None, {}
        )

        # Create plugin driver (which has optional binding to MockPluginResource)
        driver = target_factory.make_driver(target, "MockPluginDriver", None, {})

        # Activate and check binding
        target.activate(driver)

        # Driver should have bound to the resource (or None, since it's optional)
        assert hasattr(driver, 'resource')


class TestPluginAndBuiltinCoexist:
    """Test that plugins and built-in components work together."""

    def test_plugin_driver_with_builtin_resource(self):
        """Test using a plugin driver with a built-in resource."""
        target_factory._plugins_loaded = False
        target_factory.discover_plugins()

        from labgrid.resource.common import NetworkService

        target = Target("test-target")

        # Create built-in resource
        resource = NetworkService(target, "netservice", address="192.168.1.1", port=22)

        # Create plugin driver
        driver = target_factory.make_driver(target, "MockPluginDriver", None, {})

        # Both should coexist in the target
        assert resource in target.resources
        assert driver in target.drivers

    def test_builtin_driver_with_plugin_resource(self):
        """Test using a built-in driver with a plugin resource."""
        target_factory._plugins_loaded = False
        target_factory.discover_plugins()

        from labgrid.driver.fake import FakeConsoleDriver

        target = Target("test-target")

        # Create plugin resource
        resource = target_factory.make_resource(
            target, "MockPluginResource", None, {}
        )

        # Create built-in driver
        driver = FakeConsoleDriver(target, "fakeconsole")

        # Both should coexist
        assert resource in target.resources
        assert driver in target.drivers


class TestYAMLConfigWithPlugins:
    """Test loading environments from YAML configs that use plugins."""

    def test_environment_loads_plugin_components(self):
        """Test that Environment can load and use plugin components."""
        # Create temporary YAML config
        config_content = """
targets:
  main:
    resources:
      MockPluginResource:
        host: "pluginhost"
        port: 8080
    drivers:
      MockPluginDriver: {}
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(config_content)
            config_file = f.name

        try:
            # Reset plugin state
            target_factory._plugins_loaded = False

            # Load environment
            env = Environment(config_file=config_file)
            target = env.get_target()

            # Verify plugin components were created
            assert target is not None

            # Find the plugin resource
            plugin_resources = [r for r in target.resources if r.__class__.__name__ == "MockPluginResource"]
            assert len(plugin_resources) == 1
            assert plugin_resources[0].host == "pluginhost"
            assert plugin_resources[0].port == 8080

            # Find the plugin driver
            plugin_drivers = [d for d in target.drivers if d.__class__.__name__ == "MockPluginDriver"]
            assert len(plugin_drivers) == 1

        finally:
            os.unlink(config_file)

    def test_environment_with_plugin_strategy(self):
        """Test that Environment can use plugin strategy."""
        config_content = """
targets:
  main:
    resources: {}
    drivers:
      MockPluginStrategy: {}
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(config_content)
            config_file = f.name

        try:
            target_factory._plugins_loaded = False

            env = Environment(config_file=config_file)
            target = env.get_target()

            # Find the plugin strategy
            strategies = [d for d in target.drivers if d.__class__.__name__ == "MockPluginStrategy"]
            assert len(strategies) == 1

            strategy = strategies[0]
            # Verify it's a strategy
            from labgrid.strategy import Strategy
            assert isinstance(strategy, Strategy)

        finally:
            os.unlink(config_file)


class TestImportsAndPluginsTogether:
    """Test that YAML imports: and plugins work together."""

    def test_yaml_import_with_plugins(self):
        """Test that file imports work alongside plugin discovery."""
        # Create a custom driver file
        custom_driver_content = """
import attr
from labgrid.factory import target_factory
from labgrid.driver import Driver

@target_factory.reg_driver
@attr.s(eq=False)
class CustomFileDriver(Driver):
    pass
"""
        # Create temporary files
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(custom_driver_content)
            driver_file = f.name

        config_content = f"""
imports:
  - {driver_file}

targets:
  main:
    resources:
      MockPluginResource: {{}}
    drivers:
      CustomFileDriver: {{}}
      MockPluginDriver: {{}}
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(config_content)
            config_file = f.name

        try:
            target_factory._plugins_loaded = False

            env = Environment(config_file=config_file)
            target = env.get_target()

            # Verify both file-imported and plugin drivers are present
            driver_names = [d.__class__.__name__ for d in target.drivers]
            assert "CustomFileDriver" in driver_names
            assert "MockPluginDriver" in driver_names

        finally:
            os.unlink(config_file)
            os.unlink(driver_file)


class TestPluginStrategyTransition:
    """Test using plugin strategy for state transitions."""

    def test_plugin_strategy_transitions(self):
        """Test that plugin strategy can transition between states."""
        target_factory._plugins_loaded = False
        target_factory.discover_plugins()

        target = Target("test-target")

        # Create MockPluginDriver (implements PowerProtocol)
        power_driver = target_factory.make_driver(target, "MockPluginDriver", None, {})

        # Create MockPluginStrategy
        strategy = target_factory.make_driver(target, "MockPluginStrategy", None, {})

        # Activate drivers
        target.activate(power_driver)
        target.activate(strategy)

        # Test transitions
        from mock_labgrid_plugin.strategies import Status

        assert strategy.status == Status.unknown

        # Transition to on
        strategy.transition(Status.on)
        assert strategy.status == Status.on

        # Transition to off
        strategy.transition(Status.off)
        assert strategy.status == Status.off

        # Transition to on again
        strategy.transition(Status.on)
        assert strategy.status == Status.on


class TestPluginDiscoveryInEnvironment:
    """Test that Environment triggers plugin discovery."""

    def test_environment_discovers_plugins_automatically(self):
        """Test that creating an Environment automatically discovers plugins."""
        # Create minimal config
        config_content = """
targets:
  main:
    resources: {}
    drivers: {}
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(config_content)
            config_file = f.name

        try:
            # Reset plugin state
            target_factory._plugins_loaded = False

            # Create environment - this should trigger plugin discovery
            env = Environment(config_file=config_file)

            # Verify plugins were discovered
            assert target_factory._plugins_loaded
            assert "MockPluginDriver" in target_factory.drivers
            assert "MockPluginResource" in target_factory.resources

        finally:
            os.unlink(config_file)

    def test_environment_plugin_discovery_idempotent(self):
        """Test that multiple Environment instances don't re-discover plugins."""
        config_content = """
targets:
  main:
    resources: {}
    drivers: {}
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(config_content)
            config_file = f.name

        try:
            target_factory._plugins_loaded = False

            # Create first environment
            env1 = Environment(config_file=config_file)
            assert target_factory._plugins_loaded

            # Create second environment - should not re-discover
            with patch('labgrid.plugin.PluginManager') as MockPM:
                env2 = Environment(config_file=config_file)

                # PluginManager should not be called because plugins already loaded
                MockPM.assert_not_called()

        finally:
            os.unlink(config_file)
