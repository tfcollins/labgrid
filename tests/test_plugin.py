"""
Unit tests for the labgrid plugin system.

These tests verify the plugin discovery and loading mechanism works correctly
with no plugins, single plugin, and multiple plugins.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from importlib.metadata import EntryPoint

from labgrid.factory import TargetFactory, target_factory
from labgrid.plugin import PluginManager
from labgrid.exceptions import RegistrationError
from labgrid.driver import Driver
from labgrid.resource import Resource


class TestPluginManagerCreation:
    """Test PluginManager instantiation and basic functionality."""

    def test_plugin_manager_creates_with_factory(self):
        """Test that PluginManager can be instantiated with a factory."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        assert pm.factory is factory
        assert isinstance(pm._loaded_groups, set)
        assert isinstance(pm._loaded_plugins, set)
        assert len(pm._loaded_groups) == 0
        assert len(pm._loaded_plugins) == 0

    def test_plugin_manager_has_correct_group_names(self):
        """Test that PluginManager defines the expected entry point groups."""
        assert PluginManager.DRIVER_GROUP == "labgrid.drivers"
        assert PluginManager.RESOURCE_GROUP == "labgrid.resources"
        assert PluginManager.STRATEGY_GROUP == "labgrid.strategies"
        assert PluginManager.PROTOCOL_GROUP == "labgrid.protocols"


class TestPluginDiscoveryNoPlugins:
    """Test plugin discovery when no plugins are installed."""

    def test_discover_no_plugins_empty_result(self):
        """Test that discovery works when no plugins are present."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        # Mock entry_points to return no plugins
        with patch('labgrid.plugin.entry_points') as mock_ep:
            mock_ep.return_value = []

            count = pm.discover_and_register("labgrid.drivers", factory.reg_driver)

            assert count == 0
            assert "labgrid.drivers" in pm._loaded_groups
            mock_ep.assert_called_once_with(group="labgrid.drivers")

    def test_load_all_no_plugins(self):
        """Test that load_all works when no plugins are installed."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        with patch('labgrid.plugin.entry_points') as mock_ep:
            mock_ep.return_value = []

            total = pm.load_all()

            assert total == 0
            assert "labgrid.drivers" in pm._loaded_groups
            assert "labgrid.resources" in pm._loaded_groups
            assert "labgrid.strategies" in pm._loaded_groups


class TestPluginDiscoveryWithPlugins:
    """Test plugin discovery when plugins are installed."""

    def test_discover_single_driver_plugin(self):
        """Test discovering a single driver plugin."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        # Create a mock driver class
        @factory.reg_driver
        class TestDriver(Driver):
            pass

        # Create mock entry point
        mock_ep = MagicMock(spec=EntryPoint)
        mock_ep.name = "testdriver"
        mock_ep.value = "test_module:TestDriver"
        mock_ep.load.return_value = TestDriver

        with patch('labgrid.plugin.entry_points') as mock_entry_points:
            mock_entry_points.return_value = [mock_ep]

            # We need to remove TestDriver first since it's already registered
            factory.drivers.pop('TestDriver', None)
            factory.all_classes.pop('TestDriver', None)

            count = pm.discover_and_register("labgrid.drivers", factory.reg_driver)

            assert count == 1
            assert "labgrid.drivers:testdriver" in pm._loaded_plugins
            mock_ep.load.assert_called_once()

    def test_discover_multiple_plugins(self):
        """Test discovering multiple plugins from the same group."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        # Create mock driver classes
        class TestDriver1(Driver):
            pass

        class TestDriver2(Driver):
            pass

        # Create mock entry points
        mock_ep1 = MagicMock(spec=EntryPoint)
        mock_ep1.name = "testdriver1"
        mock_ep1.value = "test_module:TestDriver1"
        mock_ep1.load.return_value = TestDriver1

        mock_ep2 = MagicMock(spec=EntryPoint)
        mock_ep2.name = "testdriver2"
        mock_ep2.value = "test_module:TestDriver2"
        mock_ep2.load.return_value = TestDriver2

        with patch('labgrid.plugin.entry_points') as mock_entry_points:
            mock_entry_points.return_value = [mock_ep1, mock_ep2]

            count = pm.discover_and_register("labgrid.drivers", factory.reg_driver)

            assert count == 2
            assert "labgrid.drivers:testdriver1" in pm._loaded_plugins
            assert "labgrid.drivers:testdriver2" in pm._loaded_plugins


class TestPluginDiscoveryIdempotent:
    """Test that plugin discovery is idempotent and can be called multiple times."""

    def test_discover_same_group_twice(self):
        """Test that discovering the same group twice doesn't reload plugins."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        with patch('labgrid.plugin.entry_points') as mock_ep:
            mock_ep.return_value = []

            count1 = pm.discover_and_register("labgrid.drivers", factory.reg_driver)
            count2 = pm.discover_and_register("labgrid.drivers", factory.reg_driver)

            assert count1 == 0
            assert count2 == 0
            # entry_points should only be called once
            assert mock_ep.call_count == 1

    def test_factory_discover_plugins_idempotent(self):
        """Test that factory.discover_plugins() can be called multiple times safely."""
        factory = TargetFactory()

        assert not factory._plugins_loaded

        with patch('labgrid.plugin.PluginManager') as MockPM:
            mock_pm_instance = Mock()
            MockPM.return_value = mock_pm_instance

            factory.discover_plugins()
            assert factory._plugins_loaded
            mock_pm_instance.load_all.assert_called_once()

            # Second call should not create new PluginManager
            factory.discover_plugins()
            assert mock_pm_instance.load_all.call_count == 1


class TestPluginEdgeCases:
    """Test edge cases and error handling in plugin discovery."""

    def test_broken_plugin_import_handled(self):
        """Test that a plugin with import errors is handled gracefully."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        mock_ep = MagicMock(spec=EntryPoint)
        mock_ep.name = "brokendriver"
        mock_ep.value = "broken_module:BrokenDriver"
        mock_ep.load.side_effect = ImportError("Module not found")

        with patch('labgrid.plugin.entry_points') as mock_entry_points:
            mock_entry_points.return_value = [mock_ep]

            # Should not raise, but should log warning
            count = pm.discover_and_register("labgrid.drivers", factory.reg_driver)

            assert count == 0
            assert "labgrid.drivers:brokendriver" not in pm._loaded_plugins

    def test_plugin_registration_error_handled(self):
        """Test that a plugin that fails registration is handled gracefully."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        # Pre-register a driver with same name
        @factory.reg_driver
        class ConflictDriver(Driver):
            pass

        # Try to load another plugin with same name
        mock_ep = MagicMock(spec=EntryPoint)
        mock_ep.name = "conflictdriver"
        mock_ep.value = "test_module:ConflictDriver"
        mock_ep.load.return_value = ConflictDriver

        with patch('labgrid.plugin.entry_points') as mock_entry_points:
            mock_entry_points.return_value = [mock_ep]

            # Should handle RegistrationError gracefully
            count = pm.discover_and_register("labgrid.drivers", factory.reg_driver)

            # Count should be 0 because registration failed
            assert count == 0

    def test_entry_points_discovery_error_handled(self):
        """Test that errors during entry point discovery are handled."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        with patch('labgrid.plugin.entry_points') as mock_ep:
            mock_ep.side_effect = RuntimeError("Discovery failed")

            # Should not raise, should return 0
            count = pm.discover_and_register("labgrid.drivers", factory.reg_driver)

            assert count == 0
            assert "labgrid.drivers" in pm._loaded_groups

    def test_unknown_entry_point_group(self):
        """Test that unknown entry point groups are handled correctly."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        with patch('labgrid.plugin.entry_points') as mock_ep:
            mock_ep.return_value = []

            count = pm.discover_and_register("unknown.group", factory.reg_driver)

            assert count == 0
            assert "unknown.group" in pm._loaded_groups


class TestTargetFactoryPluginIntegration:
    """Test that TargetFactory properly integrates with plugin system."""

    def test_target_factory_has_discover_plugins(self):
        """Test that TargetFactory has discover_plugins method."""
        factory = TargetFactory()
        assert hasattr(factory, 'discover_plugins')
        assert callable(factory.discover_plugins)

    def test_target_factory_plugins_flag(self):
        """Test that TargetFactory tracks plugin loading state."""
        factory = TargetFactory()
        assert hasattr(factory, '_plugins_loaded')
        assert factory._plugins_loaded is False

    def test_discover_plugins_calls_plugin_manager(self):
        """Test that discover_plugins creates and uses PluginManager."""
        factory = TargetFactory()

        with patch('labgrid.plugin.PluginManager') as MockPM:
            mock_pm = Mock()
            MockPM.return_value = mock_pm

            factory.discover_plugins()

            MockPM.assert_called_once_with(factory)
            mock_pm.load_all.assert_called_once()
            assert factory._plugins_loaded

    def test_global_target_factory_can_discover_plugins(self):
        """Test that the global target_factory instance can discover plugins."""
        # This should not raise and should be safe to call
        # Note: We're testing the real global instance here
        with patch('labgrid.plugin.entry_points') as mock_ep:
            mock_ep.return_value = []

            # Reset the flag if it was set
            original_state = target_factory._plugins_loaded
            target_factory._plugins_loaded = False

            target_factory.discover_plugins()

            assert target_factory._plugins_loaded

            # Restore original state
            target_factory._plugins_loaded = original_state


class TestPluginPrinting:
    """Test plugin printing functionality."""

    def test_print_plugins_with_plugins(self, capsys):
        """Test that print_plugins displays loaded plugins correctly."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        # Manually populate plugin details
        pm._plugin_details = [
            {'name': 'driver1', 'group': 'labgrid.drivers', 'module': 'example.drivers:Driver1'},
            {'name': 'resource1', 'group': 'labgrid.resources', 'module': 'example.resources:Resource1'},
            {'name': 'driver2', 'group': 'labgrid.drivers', 'module': 'example.drivers:Driver2'},
        ]

        pm.print_plugins()

        captured = capsys.readouterr()
        assert 'labgrid-plugins:' in captured.out
        assert 'labgrid.drivers' in captured.out
        assert 'labgrid.resources' in captured.out
        assert 'driver1' in captured.out
        assert 'driver2' in captured.out
        assert 'resource1' in captured.out
        assert 'example.drivers:Driver1' in captured.out
        assert 'example.resources:Resource1' in captured.out

    def test_print_plugins_with_no_plugins(self, capsys):
        """Test that print_plugins produces no output when no plugins are loaded."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        # No plugin details
        pm._plugin_details = []

        pm.print_plugins()

        captured = capsys.readouterr()
        assert captured.out == ''
