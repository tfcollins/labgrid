Plugin Development
==================

Labgrid supports a plugin system that allows external packages to extend
labgrid with custom drivers, resources, strategies, and protocols. The plugin
system uses Python entry points, similar to pytest's plugin mechanism.

Overview
--------

The plugin system automatically discovers and loads components from installed
packages that declare appropriate entry points. This allows you to:

- Create reusable drivers for custom hardware
- Package and distribute labgrid extensions
- Maintain custom components separate from the main labgrid repository
- Use semantic versioning for your hardware support code

How It Works
------------

When labgrid starts (specifically when an Environment is created), it:

1. Scans for installed packages that declare labgrid entry points
2. Loads the declared plugin modules
3. Registers discovered drivers, resources, and strategies with the factory
4. Makes them available for use in YAML configs

This happens automatically - no explicit plugin activation is needed.

Creating a Plugin
-----------------

Project Structure
~~~~~~~~~~~~~~~~~

A typical labgrid plugin package has this structure:

.. code-block:: text

    my-labgrid-plugin/
    ├── pyproject.toml
    ├── README.md
    ├── my_labgrid_plugin/
    │   ├── __init__.py
    │   ├── drivers.py
    │   ├── resources.py
    │   └── strategies.py
    └── tests/
        └── test_plugin.py

Entry Points Configuration
~~~~~~~~~~~~~~~~~~~~~~~~~~~

In your ``pyproject.toml``, declare entry points for each component type:

.. code-block:: toml

    [project]
    name = "my-labgrid-plugin"
    version = "0.1.0"
    requires-python = ">=3.9"
    dependencies = [
        "labgrid>=24.0",  # Specify minimum labgrid version
    ]

    [project.entry-points."labgrid.drivers"]
    mycustomdriver = "my_labgrid_plugin.drivers:MyCustomDriver"

    [project.entry-points."labgrid.resources"]
    mycustomresource = "my_labgrid_plugin.resources:MyCustomResource"

    [project.entry-points."labgrid.strategies"]
    mycustomstrategy = "my_labgrid_plugin.strategies:MyCustomStrategy"

Entry Point Groups
~~~~~~~~~~~~~~~~~~

Labgrid recognizes these entry point groups:

- ``labgrid.drivers``: Driver implementations
- ``labgrid.resources``: Resource definitions
- ``labgrid.strategies``: Strategy implementations
- ``labgrid.protocols``: Protocol definitions (advanced)

Writing Plugin Components
--------------------------

Plugin Drivers
~~~~~~~~~~~~~~

Plugin drivers are written exactly like built-in drivers:

.. code-block:: python

    # my_labgrid_plugin/drivers.py
    import attr

    from labgrid.factory import target_factory
    from labgrid.driver import Driver
    from labgrid.protocol import PowerProtocol
    from labgrid.step import step


    @target_factory.reg_driver
    @attr.s(eq=False)
    class MyCustomDriver(Driver, PowerProtocol):
        """
        Driver for controlling my custom hardware.
        """

        bindings = {
            "resource": "MyCustomResource",
        }

        def __attrs_post_init__(self):
            super().__attrs_post_init__()
            self._powered = False

        @step()
        def on(self):
            """Turn power on."""
            # Implementation here
            self._powered = True

        @step()
        def off(self):
            """Turn power off."""
            # Implementation here
            self._powered = False

        @step()
        def cycle(self):
            """Cycle power."""
            self.off()
            self.on()

**Important:** You must use the ``@target_factory.reg_driver`` decorator even
for plugin drivers. This registers the driver when the module is imported.

Plugin Resources
~~~~~~~~~~~~~~~~

Plugin resources follow the same pattern as built-in resources:

.. code-block:: python

    # my_labgrid_plugin/resources.py
    import attr

    from labgrid.factory import target_factory
    from labgrid.resource import Resource


    @target_factory.reg_resource
    @attr.s(eq=False)
    class MyCustomResource(Resource):
        """
        Resource representing my custom hardware.
        """

        host = attr.ib(validator=attr.validators.instance_of(str))
        port = attr.ib(
            default=8080,
            validator=attr.validators.instance_of(int)
        )

Plugin Strategies
~~~~~~~~~~~~~~~~~

Plugin strategies implement state machines for complex boot sequences:

.. code-block:: python

    # my_labgrid_plugin/strategies.py
    import enum
    import attr

    from labgrid.factory import target_factory
    from labgrid.strategy import Strategy, StrategyError
    from labgrid.step import step


    class Status(enum.Enum):
        unknown = 0
        off = 1
        ready = 2


    @target_factory.reg_driver
    @attr.s(eq=False)
    class MyCustomStrategy(Strategy):
        """
        Strategy for booting my custom hardware.
        """

        bindings = {
            "power": "PowerProtocol",
            "console": "ConsoleProtocol",
        }

        status = attr.ib(default=Status.unknown)

        @step()
        def transition(self, status, *, step):
            """Transition to a new state."""
            if not isinstance(status, Status):
                status = Status[status]

            if status == Status.unknown:
                raise StrategyError(f"Cannot transition to {status}")

            if status == self.status:
                step.skip("nothing to do")
                return

            # Implement transitions here
            # ...

            self.status = status

Testing Your Plugin
-------------------

Unit Tests
~~~~~~~~~~

Test your plugin components using pytest:

.. code-block:: python

    # tests/test_plugin.py
    import pytest
    from labgrid import Target


    def test_driver_creation():
        """Test that our driver can be created."""
        from my_labgrid_plugin.drivers import MyCustomDriver
        from my_labgrid_plugin.resources import MyCustomResource

        target = Target("test")
        resource = MyCustomResource(target, "resource", host="localhost")
        driver = MyCustomDriver(target, "driver")

        assert driver is not None

    def test_driver_power_control():
        """Test driver power control methods."""
        target = Target("test")
        driver = MyCustomDriver(target, "driver")

        driver.on()
        # Add assertions here

        driver.off()
        # Add assertions here

Integration Tests
~~~~~~~~~~~~~~~~~

Test your plugin in realistic scenarios with YAML configs:

.. code-block:: python

    def test_plugin_in_environment(tmp_path):
        """Test plugin works in Environment."""
        from labgrid import Environment

        config = tmp_path / "test.yaml"
        config.write_text("""
    targets:
      main:
        resources:
          MyCustomResource:
            host: "testhost"
        drivers:
          MyCustomDriver: {}
    """)

        env = Environment(config_file=str(config))
        target = env.get_target()

        # Verify components were created
        assert target is not None

Installing and Using Plugins
-----------------------------

Installation
~~~~~~~~~~~~

Install plugins like any Python package:

.. code-block:: bash

    # From PyPI
    pip install my-labgrid-plugin

    # From source
    pip install -e /path/to/my-labgrid-plugin

    # From git
    pip install git+https://github.com/user/my-labgrid-plugin.git

Using in Configs
~~~~~~~~~~~~~~~~

Once installed, plugin components are automatically available in YAML configs:

.. code-block:: yaml

    targets:
      main:
        resources:
          MyCustomResource:
            host: "192.168.1.100"
            port: 8080
        drivers:
          MyCustomDriver: {}

No explicit import or activation is needed - the plugin system discovers and
registers components automatically.

Best Practices
--------------

Naming Conventions
~~~~~~~~~~~~~~~~~~

- Use descriptive names for drivers, resources, and strategies
- Avoid naming conflicts with built-in components
- Consider prefixing with your organization or hardware type:
  ``MyCompanyPowerDriver``, ``AcmeHardwareResource``

Version Compatibility
~~~~~~~~~~~~~~~~~~~~~

Declare your labgrid version dependencies clearly:

.. code-block:: toml

    dependencies = [
        "labgrid>=23.0,<25.0",  # Works with labgrid 23.x and 24.x
    ]

Test across multiple labgrid versions if possible.

Documentation
~~~~~~~~~~~~~

- Document all driver and resource attributes
- Explain hardware requirements and setup
- Provide usage examples in your README
- Include troubleshooting section

Error Handling
~~~~~~~~~~~~~~

- Raise ``labgrid.util.exceptions.UserError`` for configuration errors
- Provide clear error messages that guide users
- Log detailed information for debugging

Dependency Management
~~~~~~~~~~~~~~~~~~~~~

- Minimize external dependencies where possible
- Declare all dependencies in ``pyproject.toml``
- Pin versions for critical dependencies
- Consider making hardware-specific dependencies optional:

.. code-block:: toml

    [project.optional-dependencies]
    hardware = ["special-sdk>=1.0"]

Distributing Plugins
--------------------

PyPI Publication
~~~~~~~~~~~~~~~~

1. Build your package:

.. code-block:: bash

    pip install build
    python -m build

2. Upload to PyPI:

.. code-block:: bash

    pip install twine
    twine upload dist/*

GitHub/GitLab
~~~~~~~~~~~~~

Users can install directly from version control:

.. code-block:: bash

    pip install git+https://github.com/user/my-labgrid-plugin.git@v1.0.0

Private Repositories
~~~~~~~~~~~~~~~~~~~~

For proprietary plugins, use private package repositories or direct file
installation:

.. code-block:: bash

    pip install /path/to/my-labgrid-plugin

Troubleshooting
---------------

Plugin Not Discovered
~~~~~~~~~~~~~~~~~~~~~

If your plugin isn't found:

1. Verify installation: ``pip list | grep my-labgrid-plugin``
2. Check entry points are declared in ``pyproject.toml``
3. Ensure package is installed (not just source code present)
4. Check for import errors: ``python -c "import my_labgrid_plugin"``
5. Enable debug logging: ``export LABGRID_DEBUG=1``

Import Errors
~~~~~~~~~~~~~

If your plugin fails to load:

- Check all imports are available
- Verify labgrid version compatibility
- Check for circular import issues
- Look in logs for specific error messages

Registration Errors
~~~~~~~~~~~~~~~~~~~

If components fail to register:

- Ensure ``@target_factory.reg_driver`` or ``@target_factory.reg_resource``
  decorators are used
- Check for duplicate component names
- Verify class inheritance (Driver, Resource, Strategy)

Migration from File Imports
----------------------------

If you're migrating custom components from file-based imports to plugins:

Old Way (YAML config with imports):

.. code-block:: yaml

    imports:
      - /path/to/custom_driver.py

    targets:
      main:
        drivers:
          CustomDriver: {}

New Way (Plugin):

1. Package your driver in a plugin
2. Install the plugin: ``pip install my-plugin``
3. Remove the ``imports:`` section from config:

.. code-block:: yaml

    targets:
      main:
        drivers:
          CustomDriver: {}

Both methods continue to work - plugins are complementary, not a replacement.

Example Plugin
--------------

See the example plugin in ``examples/plugin/`` for a complete, working plugin
implementation.

For creating new plugins from a template, use the cookiecutter template:

.. code-block:: bash

    pip install cookiecutter
    cookiecutter gh:labgrid-project/cookiecutter-labgrid-plugin

Further Reading
---------------

- `Python Packaging Guide <https://packaging.python.org/>`_
- `Entry Points Specification <https://packaging.python.org/specifications/entry-points/>`_
- :doc:`development` - Guide for contributing to labgrid itself
- :doc:`getting_started` - Labgrid basics

Support
-------

For plugin development questions:

- IRC: ``#labgrid`` on libera.chat
- Matrix: ``#labgrid:matrix.org``
- GitHub Issues: https://github.com/labgrid-project/labgrid/issues
