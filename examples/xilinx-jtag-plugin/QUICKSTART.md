# Quickstart Guide

Get started with the Xilinx JTAG plugin in 5 minutes.

## Prerequisites

1. **Xilinx Tools**: Vitis or Vivado installed (for `xsdb`)
2. **Hardware Server**: Running on port 3121 (usually auto-started by Vivado)
3. **JTAG Cable**: Connected to your Xilinx device
4. **Plugin Installed**: `pip install -e .` from plugin directory

## Quick Start Examples

### 1. Program FPGA Only (Simplest)

**Configuration** (`my-fpga.yaml`):
```yaml
targets:
  main:
    resources:
      XilinxJTAGResource:
        cable: "auto"
        device: 0
        hw_server: "localhost:3121"

    drivers:
      XilinxXSDBDriver:
        bitstream: "design.bit"

tools:
  xsdb: /tools/Xilinx/Vitis/2023.2/bin/xsdb

images:
  design.bit: /path/to/your/design.bit
```

**Program the FPGA**:
```bash
labgrid-client -c my-fpga.yaml io program_bitstream
```

### 2. Run Bare-Metal Application

**Configuration** (`baremetal.yaml`):
```yaml
targets:
  main:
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
        bitstream: "design.bit"
        elf_file: "hello_world.elf"
        target_core: "Cortex-A9 #0"
        auto_run: true

tools:
  xsdb: /tools/Xilinx/Vitis/2023.2/bin/xsdb

images:
  design.bit: /path/to/design.bit
  hello_world.elf: /path/to/hello_world.elf
```

**Load and run**:
```bash
# Load both bitstream and ELF
labgrid-client -c baremetal.yaml io load

# Connect to serial console to see output
labgrid-client -c baremetal.yaml con
```

### 3. Boot Linux (Full Boot Sequence)

**Configuration** (`linux-boot.yaml`):
```yaml
targets:
  main:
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
        target_core: "Cortex-A53 #0"

      XilinxJTAGBootStrategy:
        bitstream: "system.bit"
        fsbl: "zynqmp_fsbl.elf"
        uboot: "u-boot.elf"
        kernel: "Image.elf"
        target_core: "Cortex-A53 #0"

tools:
  xsdb: /tools/Xilinx/Vitis/2023.2/bin/xsdb

images:
  system.bit: /path/to/system.bit
  zynqmp_fsbl.elf: /path/to/zynqmp_fsbl.elf
  u-boot.elf: /path/to/u-boot.elf
  Image.elf: /path/to/Image.elf
```

**Boot to Linux**:
```bash
# Boot complete sequence
labgrid-client -c linux-boot.yaml main transition linux

# Connect to console to interact with Linux
labgrid-client -c linux-boot.yaml con
```

**Boot to specific stages**:
```bash
# Just program FPGA
labgrid-client -c linux-boot.yaml main transition programmed

# Boot to U-Boot only
labgrid-client -c linux-boot.yaml main transition uboot

# Boot to Linux
labgrid-client -c linux-boot.yaml main transition linux
```

## Common Commands

### Using the Driver Directly

```bash
# Program bitstream
labgrid-client -c config.yaml io program_bitstream /path/to/design.bit

# Load ELF file
labgrid-client -c config.yaml io load_elf /path/to/app.elf

# Load any file (auto-detects type)
labgrid-client -c config.yaml io load /path/to/file.bit

# Run/stop cores
labgrid-client -c config.yaml io run_core "Cortex-A9 #0"
labgrid-client -c config.yaml io stop_core "Cortex-A9 #0"

# Reset device
labgrid-client -c config.yaml io reset_system

# Get device info
labgrid-client -c config.yaml io get_device_info
```

### Using the Boot Strategy

```bash
# Transition to states
labgrid-client -c config.yaml main transition off
labgrid-client -c config.yaml main transition programmed
labgrid-client -c config.yaml main transition fsbl
labgrid-client -c config.yaml main transition uboot
labgrid-client -c config.yaml main transition linux

# Force a state (skip transitions)
labgrid-client -c config.yaml main force uboot
```

## Finding Your JTAG Cable

List connected cables:
```bash
/tools/Xilinx/Vitis/2023.2/bin/xsdb -eval "connect; targets"
```

Or use hardware manager in Vivado:
```tcl
open_hw_manager
connect_hw_server
get_hw_targets
```

## Troubleshooting

### Hardware server not running
```bash
# Start hardware server manually
/tools/Xilinx/Vitis/2023.2/bin/hw_server

# Or specify remote server in config
hw_server: "192.168.1.100:3121"
```

### JTAG cable not found
```yaml
# Use specific cable serial number instead of "auto"
XilinxJTAGResource:
  cable: "Digilent 210249A12A34"
```

### xsdb not in PATH
```yaml
# Specify full path in config
tools:
  xsdb: /tools/Xilinx/Vitis/2023.2/bin/xsdb
```

### Device not responding
```bash
# Check JTAG chain
labgrid-client -c config.yaml io list_targets

# Try lower JTAG frequency
XilinxJTAGResource:
  jtag_frequency: 1000000  # 1 MHz
```

## Python API Usage

```python
from labgrid import Environment

# Load configuration
env = Environment("linux-boot.yaml")
target = env.get_target()

# Get the driver
xsdb = target.get_driver("XilinxXSDBDriver")

# Program FPGA
xsdb.program_bitstream("/path/to/design.bit")

# Load ELF
xsdb.load_elf("/path/to/app.elf", target_core="Cortex-A9 #0")

# Run code
xsdb.run_core("Cortex-A9 #0")

# Using strategy
strategy = target.get_driver("XilinxJTAGBootStrategy")
strategy.transition("linux")
```

## Next Steps

- See `examples/` directory for complete configuration examples
- Read full `README.md` for detailed documentation
- Check device-specific boot sequences for your hardware
- Explore advanced features like memory read/write

## Getting Help

- Check the main labgrid documentation: https://labgrid.readthedocs.io
- Review xsdb command reference in Xilinx documentation
- Enable debug logging: `labgrid-client -v -c config.yaml ...`
