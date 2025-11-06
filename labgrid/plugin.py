"""
Plugin discovery and loading system for labgrid.

This module implements a pytest-style plugin system using Python entry points.
External packages can register drivers, resources, strategies, and protocols
by defining entry points in their pyproject.toml:

    [project.entry-points."labgrid.drivers"]
    mydriver = "my_plugin.drivers:MyDriver"

    [project.entry-points."labgrid.resources"]
    myresource = "my_plugin.resources:MyResource"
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

    def discover_and_register(self, group: str, registrar: Callable) -> int:
        """
        Discover plugins from entry points and register them.

        Args:
            group: The entry point group name (e.g., "labgrid.drivers")
            registrar: The factory registration method (e.g., factory.reg_driver)

        Returns:
            Number of plugins successfully loaded from this group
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
                loaded_count += 1
                logger.info(f"Loaded plugin '{ep.name}' from {ep.value}")

            except Exception as e:  # pylint: disable=broad-except
                logger.warning(
                    f"Failed to load plugin '{ep.name}' from {ep.value}: {e}",
                    exc_info=logger.isEnabledFor(logging.DEBUG)
                )

        self._loaded_groups.add(group)
        return loaded_count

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
