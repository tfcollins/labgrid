"""
Plugin discovery and loading system for labgrid.

This module implements a pytest-style plugin system using Python entry points.
External packages can register drivers, resources, strategies, and protocols
by defining entry points in their pyproject.toml.

NOTE: There are two ways to register plugin components with labgrid:

1. Entry Point Registration (recommended for external plugins):
   - Define entry points in your plugin's pyproject.toml
   - Do NOT use @target_factory decorators on your plugin classes
   - Registration happens automatically via PluginManager.discover_and_register()
   - Example:

    [project.entry-points."labgrid.drivers"]
    mydriver = "my_plugin.drivers:MyDriver"

    [project.entry-points."labgrid.resources"]
    myresource = "my_plugin.resources:MyResource"

    # In my_plugin/drivers.py - NO decorator
    class MyDriver(Driver):
        pass

2. Decorator Registration (for internal/bundled components):
   - Use @target_factory.reg_driver or @target_factory.reg_resource decorators
   - Do NOT define entry points in pyproject.toml
   - Manually import the module to trigger registration
   - Example:

    # In my_module/drivers.py
    from labgrid.factory import target_factory

    @target_factory.reg_driver
    class MyDriver(Driver):
        pass

Both methods can coexist. Decorator-registered components are automatically
registered when their modules are imported, while entry point-registered components
are discovered and registered dynamically by the PluginManager. Plugins that use
decorators will be skipped during entry point registration to avoid duplicate
registrations, but their details will still be recorded for display.
"""

import logging
from typing import Callable, Set
from importlib.metadata import entry_points


logger = logging.getLogger(__name__)


class PluginManager:
    """Manages discovery and registration of labgrid plugins via entry points."""

    # Entry point group names for different plugin types
    DRIVER_GROUP = "labgrid.drivers"
    RESOURCE_GROUP = "labgrid.resources"
    STRATEGY_GROUP = "labgrid.strategies"
    PROTOCOL_GROUP = "labgrid.protocols"

    def __init__(self, factory):
        """
        Initialize the plugin manager.

        Args:
            factory: The TargetFactory instance to register plugins with
        """
        self.factory = factory
        self._loaded_groups: Set[str] = set()
        self._loaded_plugins: Set[str] = set()
        self._plugin_details: list = []  # Store details of loaded plugins for display

    def discover_and_register(self, group: str, registrar: Callable) -> int:
        """
        Discover plugins from entry points and register them.

        This method is intended for plugins that do not use the decorator-based
        registration pattern (e.g., @target_factory.reg_driver). It loads plugin
        classes via entry points and registers them dynamically.

        Decorator-registered plugins are automatically registered when their
        modules are imported, so they do not need to be handled here. They will 
        be skipped if already registered, but their details will be recorded for
        display.

        Args:
            group: The entry point group name (e.g., "labgrid.drivers")
            registrar: The factory registration method (e.g., factory.reg_driver)

        Returns:
            Number of plugins successfully loaded from this group

        Raises:
            RegistrationError: If a plugin class is already registered (typically
                              because it was decorated with @target_factory.reg_*)
        """
        if group in self._loaded_groups:
            logger.debug(f"Plugin group '{group}' already loaded, skipping")
            return 0

        loaded_count = 0

        try:
            eps = entry_points(group=group)
        except Exception as e:  # pylint: disable=broad-except
            logger.warning(f"Failed to discover entry points for group '{group}': {e}")
            self._loaded_groups.add(group)
            return 0

        for ep in eps:
            plugin_id = f"{group}:{ep.name}"

            if plugin_id in self._loaded_plugins:
                logger.debug(f"Plugin '{ep.name}' already loaded, skipping")
                continue

            try:
                logger.debug(f"Loading plugin '{ep.name}' from {ep.value}")
                plugin_class = ep.load()

                # Register the plugin using the provided registrar
                registrar(plugin_class)

                self._loaded_plugins.add(plugin_id)
                # Store plugin details for display
                self._plugin_details.append({
                    'name': ep.name,
                    'group': group,
                    'module': ep.value
                })
                loaded_count += 1
                logger.debug(f"Loaded plugin '{ep.name}' from {ep.value}")

            except Exception as e:  # pylint: disable=broad-except
                if "was already registered" not in str(e):
                    logger.warning(
                        f"Failed to load plugin '{ep.name}' from {ep.value}: {e}",
                        exc_info=logger.isEnabledFor(logging.DEBUG)
                    )
                else:
                    if not any(p['name'] == ep.name and 
                        p['group'] == group for p in self._plugin_details):
                        self._plugin_details.append({
                            'name': ep.name,
                            'group': group,
                        })
                        loaded_count += 1

        self._loaded_groups.add(group)
        return loaded_count

    def print_plugins(self):
        """
        Print a list of loaded plugins in a pytest-style format.

        This displays all plugins that were successfully loaded, organized by
        their entry point group (drivers, resources, strategies).
        """
        if not self._plugin_details:
            return

        # Group plugins by type for organized display
        groups = {}
        for plugin in self._plugin_details:
            group = plugin['group']
            if group not in groups:
                groups[group] = []
            groups[group].append(plugin)

        plugin_list = []
        for plugin in self._plugin_details:
            plugin_list.append(f"{plugin['name']}")

        print(f"labgrid-plugins: {', '.join(sorted(plugin_list))}")

    def load_all(self) -> int:
        """
        Discover and load all labgrid plugins from all known entry point groups.

        Returns:
            Total number of plugins successfully loaded
        """
        total_loaded = 0

        # Load each plugin type in order
        total_loaded += self.discover_and_register(
            self.DRIVER_GROUP,
            self.factory.reg_driver
        )
        total_loaded += self.discover_and_register(
            self.RESOURCE_GROUP,
            self.factory.reg_resource
        )
        total_loaded += self.discover_and_register(
            self.STRATEGY_GROUP,
            self.factory.reg_driver  # Strategies are registered as drivers
        )
        # Note: Protocols typically don't need registration, but we support it
        # total_loaded += self.discover_and_register(
        #     self.PROTOCOL_GROUP,
        #     self._register_protocol  # Would need implementation if needed
        # )

        if total_loaded > 0:
            logger.info(f"Loaded {total_loaded} plugin(s) total")
        else:
            logger.debug("No plugins found")

        return total_loaded
