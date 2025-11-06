# Testing Guide

## Overview

The Xilinx JTAG plugin includes comprehensive tests:

- **Unit Tests**: Test individual components with mocks (no hardware required)
- **Integration Tests**: Test with real hardware and xsdb (hardware required)
- **Example Scripts**: Demonstrate real-world usage

## Running Unit Tests

Unit tests use mocked dependencies and don't require hardware:

```bash
# Install test dependencies
pip install pytest pytest-mock pytest-cov

# Run all unit tests
pytest tests/

# Run with coverage
pytest --cov=labgrid_xilinx_jtag --cov-report=html tests/

# Run specific test file
pytest tests/test_xilinx_driver.py

# Run specific test
pytest tests/test_xilinx_driver.py::TestXilinxXSDBDriver::test_program_bitstream
```

## Running Integration Tests

Integration tests require real hardware and xsdb:

```bash
# Mark integration tests
pytest -m integration tests/

# Skip integration tests (run only unit tests)
pytest -m "not integration" tests/
```

## Test Markers

Tests use pytest markers to categorize:

```python
@pytest.mark.unit  # No hardware required
@pytest.mark.integration  # Requires hardware
@pytest.mark.slow  # Long-running tests
```

Run specific test categories:

```bash
# Only unit tests
pytest -m unit

# Only integration tests
pytest -m integration

# Exclude slow tests
pytest -m "not slow"
```

## Manual Testing

### Testing with Real Hardware

1. **Connect Hardware**:
   - Connect JTAG cable to Xilinx device
   - Ensure hardware server is running
   - Connect serial cable (for boot monitoring)

2. **Create Test Configuration**:

```yaml
# test-config.yaml
targets:
  test:
    resources:
      XilinxJTAGResource:
        cable: "auto"
        device: 0
        hw_server: "localhost:3121"

      SerialPort:
        port: "/dev/ttyUSB0"
        speed: 115200

    drivers:
      SerialDriver: {}

      XilinxXSDBDriver:
        bitstream: "test.bit"
        elf_file: "test.elf"
        target_core: "Cortex-A9 #0"

tools:
  xsdb: /tools/Xilinx/Vitis/2023.2/bin/xsdb

images:
  test.bit: /path/to/your/test.bit
  test.elf: /path/to/your/test.elf
```

3. **Test Driver Functions**:

```bash
# List JTAG targets
labgrid-client -c test-config.yaml io list_targets

# Get device info
labgrid-client -c test-config.yaml io get_device_info

# Program bitstream
labgrid-client -c test-config.yaml io program_bitstream

# Load ELF
labgrid-client -c test-config.yaml io load_elf

# Run core
labgrid-client -c test-config.yaml io run_core

# Check if running
labgrid-client -c test-config.yaml io is_target_running
```

4. **Test Boot Strategy** (if configured):

```bash
# Transition through boot stages
labgrid-client -c test-config.yaml test transition off
labgrid-client -c test-config.yaml test transition programmed
labgrid-client -c test-config.yaml test transition fsbl
labgrid-client -c test-config.yaml test transition uboot
labgrid-client -c test-config.yaml test transition linux
```

### Testing Python API

Use the provided example script:

```bash
# Run all examples
python examples/python_usage.py

# Run specific example
python examples/python_usage.py 1  # FPGA programming
python examples/python_usage.py 3  # Linux boot
```

Or write custom test:

```python
from labgrid import Environment

env = Environment("test-config.yaml")
target = env.get_target("test")

xsdb = target.get_driver("XilinxXSDBDriver")
target.activate(xsdb)

# Test operations
info = xsdb.get_device_info()
print(f"Device info: {info}")

targets = xsdb.list_targets()
print(f"JTAG targets: {targets}")

xsdb.program_bitstream()
print("✓ Bitstream programmed")
```

## Testing Without Hardware

### Using Mock Hardware

You can test configuration and logic without hardware using mocks:

```python
import pytest
from unittest.mock import Mock, patch

from labgrid import Environment

@patch('labgrid_xilinx_jtag.xsdb_wrapper.subprocess.run')
def test_my_workflow(mock_subprocess):
    """Test workflow with mocked xsdb."""
    # Mock xsdb responses
    mock_subprocess.return_value.stdout = "JTAG target 1: Cortex-A9 #0"
    mock_subprocess.return_value.returncode = 0

    # Run your test
    env = Environment("test-config.yaml")
    target = env.get_target("test")
    # ... test logic ...
```

### Simulating xsdb Output

Create fake xsdb wrapper for testing:

```python
class FakeXSDBWrapper:
    """Fake xsdb for testing without hardware."""

    def connect(self, hw_server, cable):
        print(f"[FAKE] Connected to {hw_server}")

    def download_bitstream(self, path):
        print(f"[FAKE] Programming: {path}")

    def download_elf(self, path, target=None):
        print(f"[FAKE] Loading ELF: {path}")

    def run_target(self, target=None):
        print(f"[FAKE] Running target: {target}")

    def get_device_info(self):
        return {
            "family": "Zynq-7000",
            "targets": ["Cortex-A9 #0", "Cortex-A9 #1"]
        }
```

## Continuous Integration

### GitHub Actions Example

```yaml
name: Test Xilinx JTAG Plugin

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'

    - name: Install dependencies
      run: |
        pip install -e .
        pip install pytest pytest-cov pytest-mock

    - name: Run unit tests
      run: |
        pytest -m "not integration" --cov=labgrid_xilinx_jtag

    - name: Upload coverage
      uses: codecov/codecov-action@v3
```

## Test Coverage

Check test coverage:

```bash
# Generate coverage report
pytest --cov=labgrid_xilinx_jtag --cov-report=html tests/

# View report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

Aim for:
- **>80% overall coverage**
- **>90% for core driver/strategy code**
- **100% for critical paths** (boot sequences, error handling)

## Debugging Tests

### Enable Verbose Logging

```bash
# Pytest verbose output
pytest -vv tests/

# Labgrid debug logging
pytest --log-cli-level=DEBUG tests/
```

### Interactive Debugging

```bash
# Drop into debugger on failure
pytest --pdb tests/

# Drop into debugger on first failure
pytest -x --pdb tests/
```

### Manual xsdb Testing

Test xsdb commands directly:

```bash
# Start interactive xsdb
xsdb

# In xsdb:
xsdb% connect
xsdb% targets
xsdb% fpga /path/to/design.bit
xsdb% targets -set -filter {name =~ "Cortex-A9 #0"}
xsdb% dow /path/to/app.elf
xsdb% con
```

## Common Test Issues

### xsdb Not Found

```bash
# Add to PATH
export PATH="/tools/Xilinx/Vitis/2023.2/bin:$PATH"

# Or specify in config
tools:
  xsdb: /tools/Xilinx/Vitis/2023.2/bin/xsdb
```

### Hardware Server Not Running

```bash
# Start manually
hw_server &

# Check it's running
netstat -an | grep 3121
```

### Permission Denied on Serial Port

```bash
# Add user to dialout group
sudo usermod -a -G dialout $USER

# Or use udev rules
sudo cp 99-ftdi.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
```

### JTAG Cable Not Detected

```bash
# Check USB connection
lsusb | grep Xilinx

# Check cable with xsdb
xsdb -eval "connect; jtag targets"

# Try specific cable
cable: "Digilent 210249A12A34"
```

## Test Development Guidelines

1. **Write Unit Tests First**: Mock external dependencies
2. **Test Error Paths**: Not just happy path
3. **Use Fixtures**: Share test setup
4. **Mark Tests**: Use pytest markers appropriately
5. **Document Tests**: Explain what's being tested
6. **Keep Tests Fast**: Unit tests should be <100ms each

## Additional Resources

- pytest documentation: https://docs.pytest.org/
- labgrid testing: https://labgrid.readthedocs.io/en/latest/development.html
- xsdb reference: Xilinx UG1208 "Embedded System Tools"
