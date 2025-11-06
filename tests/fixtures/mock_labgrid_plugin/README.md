# Mock Labgrid Plugin

This is a mock plugin used for testing labgrid's plugin system.

It provides:
- MockPluginDriver: A simple power protocol driver
- MockPluginResource: A simple resource with host and port
- MockPluginStrategy: A simple strategy with on/off states

## Installation for Testing

From the labgrid repository root:

```bash
pip install -e tests/fixtures/mock_labgrid_plugin/
```

## Uninstallation

```bash
pip uninstall mock-labgrid-plugin
```

## Entry Points

This plugin registers its components via entry points in pyproject.toml:

```toml
[project.entry-points."labgrid.drivers"]
mockplugindriver = "mock_labgrid_plugin.drivers:MockPluginDriver"

[project.entry-points."labgrid.resources"]
mockpluginresource = "mock_labgrid_plugin.resources:MockPluginResource"

[project.entry-points."labgrid.strategies"]
mockpluginstrategy = "mock_labgrid_plugin.strategies:MockPluginStrategy"
```
