"""
Performance tests for the labgrid plugin system.

These tests ensure that the plugin discovery and loading mechanism doesn't
add significant overhead to labgrid's startup time.
"""

import pytest
import time
import tempfile
from unittest.mock import patch, MagicMock
from importlib.metadata import EntryPoint

from labgrid import Environment
from labgrid.factory import TargetFactory, target_factory
from labgrid.plugin import PluginManager


class TestPluginDiscoveryPerformance:
    """Test that plugin discovery completes in reasonable time."""

    def test_plugin_discovery_startup_time(self):
        """Test that plugin discovery completes in less than 100ms."""
        factory = TargetFactory()
        factory._plugins_loaded = False

        # Measure discovery time
        start_time = time.time()
        factory.discover_plugins()
        elapsed_time = time.time() - start_time

        # Should complete in less than 100ms
        assert elapsed_time < 0.1, f"Plugin discovery took {elapsed_time:.3f}s, expected < 0.1s"

    def test_no_plugins_overhead_minimal(self):
        """Test that discovery with no plugins adds minimal overhead."""
        factory = TargetFactory()

        with patch('labgrid.plugin.entry_points') as mock_ep:
            mock_ep.return_value = []

            start_time = time.time()
            factory._plugins_loaded = False
            factory.discover_plugins()
            elapsed_time = time.time() - start_time

            # With no plugins, should be very fast (< 10ms)
            assert elapsed_time < 0.01, f"Empty discovery took {elapsed_time:.3f}s, expected < 0.01s"

    def test_many_plugins_reasonable_time(self):
        """Test that discovery with many plugins completes in reasonable time."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        # Create mock entry points for 20 plugins
        mock_eps = []
        for i in range(20):
            mock_ep = MagicMock(spec=EntryPoint)
            mock_ep.name = f"testplugin{i}"
            mock_ep.value = f"test_module:TestPlugin{i}"
            mock_ep.load.return_value = type(f"TestPlugin{i}", (), {})
            mock_eps.append(mock_ep)

        with patch('labgrid.plugin.entry_points') as mock_entry_points:
            mock_entry_points.return_value = mock_eps

            start_time = time.time()
            pm.discover_and_register("labgrid.drivers", lambda x: None)
            elapsed_time = time.time() - start_time

            # Even with 20 plugins, should complete quickly (< 50ms)
            assert elapsed_time < 0.05, f"Loading 20 plugins took {elapsed_time:.3f}s, expected < 0.05s"


class TestEnvironmentCreationPerformance:
    """Test that Environment creation with plugins is not significantly slower."""

    def test_environment_creation_with_plugins(self):
        """Test that Environment creation time with plugins is reasonable."""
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

            # Measure Environment creation time
            start_time = time.time()
            env = Environment(config_file=config_file)
            target = env.get_target()
            elapsed_time = time.time() - start_time

            # Should complete in reasonable time (< 200ms)
            # This includes config parsing, plugin discovery, and target creation
            assert elapsed_time < 0.2, f"Environment creation took {elapsed_time:.3f}s, expected < 0.2s"

        finally:
            import os
            os.unlink(config_file)

    def test_environment_second_instance_faster(self):
        """Test that second Environment instance is faster (plugins already loaded)."""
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

            # First environment - includes plugin discovery
            start_time1 = time.time()
            env1 = Environment(config_file=config_file)
            target1 = env1.get_target()
            time1 = time.time() - start_time1

            # Second environment - plugins already loaded
            start_time2 = time.time()
            env2 = Environment(config_file=config_file)
            target2 = env2.get_target()
            time2 = time.time() - start_time2

            # Second should be faster or similar (no plugin discovery overhead)
            # Allow some variance, but second shouldn't be slower
            assert time2 <= time1 * 1.2, f"Second environment slower: {time2:.3f}s vs {time1:.3f}s"

        finally:
            import os
            os.unlink(config_file)


class TestPluginManagerPerformance:
    """Test PluginManager performance characteristics."""

    def test_idempotent_discovery_no_overhead(self):
        """Test that repeated discovery calls have minimal overhead."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        with patch('labgrid.plugin.entry_points') as mock_ep:
            mock_ep.return_value = []

            # First call does actual discovery
            pm.discover_and_register("labgrid.drivers", factory.reg_driver)

            # Time repeated calls
            start_time = time.time()
            for _ in range(100):
                pm.discover_and_register("labgrid.drivers", factory.reg_driver)
            elapsed_time = time.time() - start_time

            # 100 no-op calls should be very fast (< 1ms total)
            assert elapsed_time < 0.001, f"100 no-op discoveries took {elapsed_time:.3f}s, expected < 0.001s"

    def test_load_all_groups_performance(self):
        """Test that load_all with all groups completes quickly."""
        factory = TargetFactory()
        pm = PluginManager(factory)

        with patch('labgrid.plugin.entry_points') as mock_ep:
            mock_ep.return_value = []

            start_time = time.time()
            pm.load_all()
            elapsed_time = time.time() - start_time

            # Loading all groups (even if empty) should be fast
            assert elapsed_time < 0.05, f"load_all() took {elapsed_time:.3f}s, expected < 0.05s"


class TestPluginLoadingScalability:
    """Test that plugin system scales well with plugin count."""

    def test_linear_scaling_with_plugin_count(self):
        """Test that loading time scales linearly with number of plugins."""
        factory = TargetFactory()

        def measure_load_time(num_plugins):
            """Measure time to load N plugins."""
            pm = PluginManager(factory)
            pm._loaded_groups.clear()
            pm._loaded_plugins.clear()

            mock_eps = []
            for i in range(num_plugins):
                mock_ep = MagicMock(spec=EntryPoint)
                mock_ep.name = f"plugin{i}"
                mock_ep.value = f"module:Plugin{i}"
                mock_ep.load.return_value = type(f"Plugin{i}", (), {})
                mock_eps.append(mock_ep)

            with patch('labgrid.plugin.entry_points') as mock_entry_points:
                mock_entry_points.return_value = mock_eps

                start_time = time.time()
                pm.discover_and_register("test.group", lambda x: None)
                return time.time() - start_time

        # Measure time for 5, 10, and 20 plugins
        time_5 = measure_load_time(5)
        time_10 = measure_load_time(10)
        time_20 = measure_load_time(20)

        # Check roughly linear scaling (with some tolerance)
        # 20 plugins shouldn't take more than 5x the time of 5 plugins
        ratio = time_20 / time_5 if time_5 > 0 else 0
        assert ratio < 5.0, f"Non-linear scaling detected: 20 plugins took {ratio:.1f}x vs 5 plugins"

        # Also check that all are reasonably fast
        assert time_5 < 0.02, f"Loading 5 plugins took {time_5:.3f}s"
        assert time_10 < 0.03, f"Loading 10 plugins took {time_10:.3f}s"
        assert time_20 < 0.05, f"Loading 20 plugins took {time_20:.3f}s"


class TestMemoryEfficiency:
    """Test that plugin system doesn't waste memory."""

    def test_plugin_manager_memory_footprint(self):
        """Test that PluginManager doesn't maintain unnecessary references."""
        import sys
        factory = TargetFactory()
        pm = PluginManager(factory)

        # Get rough size estimate
        initial_size = sys.getsizeof(pm._loaded_groups) + sys.getsizeof(pm._loaded_plugins)

        # Load some plugins
        with patch('labgrid.plugin.entry_points') as mock_ep:
            mock_ep.return_value = []
            pm.load_all()

        # Size shouldn't grow dramatically
        final_size = sys.getsizeof(pm._loaded_groups) + sys.getsizeof(pm._loaded_plugins)

        # Should only store small amount of tracking data (< 10KB)
        assert final_size < 10000, f"Plugin manager tracking data size: {final_size} bytes"

    def test_factory_doesnt_duplicate_storage(self):
        """Test that factory doesn't duplicate plugin data."""
        factory = TargetFactory()

        initial_driver_count = len(factory.drivers)
        initial_resource_count = len(factory.resources)

        # Discover plugins twice
        factory._plugins_loaded = False
        factory.discover_plugins()

        mid_driver_count = len(factory.drivers)
        mid_resource_count = len(factory.resources)

        # Try to discover again (should be no-op)
        factory.discover_plugins()

        final_driver_count = len(factory.drivers)
        final_resource_count = len(factory.resources)

        # Counts should not increase on second call
        assert final_driver_count == mid_driver_count
        assert final_resource_count == mid_resource_count


if __name__ == '__main__':
    # Allow running directly for manual performance testing
    pytest.main([__file__, '-v', '-s'])
