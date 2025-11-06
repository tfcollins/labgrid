# Example Labgrid Plugin

This is a simple example plugin that demonstrates how to create custom labgrid components as a plugin package.

## What's Included

This plugin provides:

- **ExamplePowerResource**: A resource representing a network-controlled power switch
- **ExamplePowerDriver**: A driver that controls the power switch via HTTP
- **ExampleBootStrategy**: A strategy for booting a device using the power driver

## Installation

From the labgrid repository root:

```bash
pip install -e examples/plugin/
```

Or install from source:

```bash
cd examples/plugin
pip install .
```

## Usage

Once installed, the plugin components are automatically available in labgrid configs:

```yaml
# config.yaml
targets:
  main:
    resources:
      ExamplePowerResource:
        host: "192.168.1.100"
        port: 8080
    drivers:
      ExamplePowerDriver: {}
```

No explicit `imports:` needed - the plugin system discovers components automatically!

## Verifying Installation

Check that the plugin is installed:

```bash
pip list | grep example-labgrid-plugin
```

Test in Python:

```python
from labgrid.factory import target_factory

# Plugin components should be registered
assert "ExamplePowerDriver" in target_factory.drivers
assert "ExamplePowerResource" in target_factory.resources
```

## Structure

```
example_labgrid_plugin/
├── __init__.py          # Package initialization
├── drivers.py           # Driver implementations
├── resources.py         # Resource definitions
└── strategies.py        # Strategy implementations
```

The `pyproject.toml` file declares entry points that make components discoverable:

```toml
[project.entry-points."labgrid.drivers"]
examplepowerdriver = "example_labgrid_plugin.drivers:ExamplePowerDriver"

[project.entry-points."labgrid.resources"]
examplepowerresource = "example_labgrid_plugin.resources:ExamplePowerResource"

[project.entry-points."labgrid.strategies"]
examplebootstrategy = "example_labgrid_plugin.strategies:ExampleBootStrategy"
```

## Customization

To create your own plugin:

1. Copy this directory structure
2. Rename the package (update `pyproject.toml` and directory name)
3. Implement your drivers, resources, and strategies
4. Update entry points in `pyproject.toml`
5. Install and use!

Or use the cookiecutter template for a complete setup:

```bash
pip install cookiecutter
cookiecutter gh:labgrid-project/cookiecutter-labgrid-plugin
```

## See Also

- [Plugin Development Guide](../../doc/plugin_development.rst) - Comprehensive documentation
- [Mock Plugin](../../tests/fixtures/mock_labgrid_plugin/) - Testing plugin used in labgrid's test suite
