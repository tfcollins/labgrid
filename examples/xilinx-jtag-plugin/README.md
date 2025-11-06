# Labgrid Xilinx JTAG Plugin

A comprehensive plugin for booting AMD/Xilinx devices (Zynq, ZynqMP, Versal) via JTAG using the xsdb (Xilinx System Debugger) tool from Vivado.

## Features

- 🔧 **JTAG Resource**: Manages Xilinx JTAG connections via xsdb
- 📥 **Bitstream Programming**: Program FPGA fabric (PL) with `.bit` or `.bin` files
- 🚀 **ELF Loading**: Load and execute ARM code on Processing System (PS)
- 📦 **Multi-file Boot**: Support for FSBL, U-Boot, Linux kernel, device tree
- 🎯 **Boot Strategy**: Complete boot sequence automation
- 🔄 **Reset Control**: Target reset via JTAG
- 📊 **Status Monitoring**: Query device state and running cores
- 🏭 **Device Support**: Zynq-7000, Zynq UltraScale+ (ZynqMP), Versal

## Supported Use Cases

### 1. FPGA-Only Programming
Program just the PL (Programmable Logic) with a bitstream:
```yaml
targets:
  main:
    resources:
      XilinxJTAGResource:
        cable: "Digilent JTAG-SMT3"
    drivers:
      XilinxXSDBDriver:
        bitstream: "/path/to/design.bit"
```

### 2. Bare-Metal Application
Load and run bare-metal application on PS:
```yaml
drivers:
  XilinxXSDBDriver:
    elf_file: "/path/to/application.elf"
    target_core: "Cortex-A53 #0"
```

### 3. Complete Linux Boot
Full boot sequence with FSBL → U-Boot → Linux:
```yaml
drivers:
  XilinxJTAGBootStrategy:
    bitstream: "/path/to/system.bit"
    fsbl: "/path/to/fsbl.elf"
    uboot: "/path/to/u-boot.elf"
    kernel: "/path/to/Image"
    dtb: "/path/to/system.dtb"
    rootfs: "/path/to/rootfs.cpio.gz"
```

### 4. Development Workflow
Rapid iteration during development:
```python
from labgrid import Target
target = Target("zynq-dev")
driver = target.get_driver("XilinxXSDBDriver")

# Program bitstream
driver.program_bitstream("/path/to/design.bit")

# Load new application
driver.load_elf("/path/to/app.elf")
driver.run_core()

# Debug
driver.read_memory(0x00100000, 256)
```

## Installation

### Prerequisites

1. **Vivado/Vitis installed** with xsdb in PATH:
   ```bash
   source /tools/Xilinx/Vivado/2024.1/settings64.sh
   ```

2. **JTAG cable connected** (Digilent, Platform Cable USB, etc.)

3. **Python 3.9+** and labgrid:
   ```bash
   pip install labgrid
   ```

### Install Plugin

```bash
pip install labgrid-xilinx-jtag
```

Or from source:
```bash
cd examples/xilinx-jtag-plugin
pip install -e .
```

### Verify Installation

```bash
# Check xsdb is available
xsdb -version

# Check plugin is registered
python -c "from labgrid.factory import target_factory; print('XilinxJTAGResource' in target_factory.resources)"
```

## Quick Start

### 1. Create Configuration

```yaml
# zynq-config.yaml
targets:
  zynq:
    resources:
      XilinxJTAGResource:
        cable: "Digilent JTAG-HS2"  # Or auto-detect with "auto"
        device: 0                    # Device index on JTAG chain
        hw_server: "localhost:3121"  # Optional, for remote hw_server

    drivers:
      XilinxXSDBDriver:
        bitstream: "/path/to/design.bit"

      XilinxJTAGBootStrategy:
        fsbl: "/path/to/fsbl.elf"
        bitstream: "/path/to/system.bit"
        uboot: "/path/to/u-boot.elf"
```

### 2. Use in Test

```python
import pytest

@pytest.fixture
def zynq_target(env):
    return env.get_target("zynq")

def test_fpga_programming(zynq_target):
    """Test FPGA bitstream programming."""
    driver = zynq_target.get_driver("XilinxXSDBDriver")

    # Program FPGA
    driver.program_bitstream("/path/to/design.bit")

    # Verify programming
    assert driver.is_device_programmed()

def test_boot_linux(zynq_target):
    """Test complete Linux boot sequence."""
    strategy = zynq_target.get_driver("XilinxJTAGBootStrategy")

    # Boot to Linux
    strategy.transition("linux")

    # Verify system is running
    # ... additional checks
```

### 3. Use from CLI

```python
# boot_zynq.py
from labgrid import Environment

env = Environment("zynq-config.yaml")
target = env.get_target("zynq")

# Get driver
driver = target.get_driver("XilinxXSDBDriver")

# Program and boot
driver.program_bitstream()  # Uses config path
driver.load_elf()           # Uses config path

print("Zynq booted successfully!")
```

```bash
python boot_zynq.py
```

## Components

### XilinxJTAGResource

Resource representing JTAG connection to Xilinx device.

**Attributes:**
- `cable` (str): JTAG cable name or "auto" for auto-detection
- `device` (int): Device index on JTAG chain (default: 0)
- `hw_server` (str): Hardware server address (default: "localhost:3121")
- `xsdb_path` (str): Path to xsdb executable (default: auto-detect from PATH)

**Example:**
```yaml
XilinxJTAGResource:
  cable: "Digilent JTAG-HS3"
  device: 0
  hw_server: "192.168.1.100:3121"
```

### XilinxXSDBDriver

Driver for controlling Xilinx devices via xsdb.

**Methods:**
- `program_bitstream(path=None)`: Program FPGA with bitstream
- `load_elf(path=None, target_core=None)`: Load ELF file to memory
- `run_core(core=None)`: Start execution on specified core
- `stop_core(core=None)`: Stop execution on core
- `reset_system()`: Reset entire system via JTAG
- `read_memory(address, length)`: Read memory region
- `write_memory(address, data)`: Write to memory
- `is_device_programmed()`: Check if PL is programmed
- `get_device_info()`: Get device name and ID

**Configuration:**
```yaml
XilinxXSDBDriver:
  bitstream: "/path/to/design.bit"       # Optional
  elf_file: "/path/to/application.elf"  # Optional
  target_core: "Cortex-A53 #0"          # Optional, for ZynqMP
  auto_run: true                        # Auto-run after loading
```

### XilinxJTAGBootStrategy

Strategy for complete boot sequence.

**States:**
- `unknown`: Initial state
- `off`: System powered but not programmed
- `programmed`: PL programmed with bitstream
- `fsbl`: First Stage Boot Loader running
- `uboot`: U-Boot running
- `linux`: Linux kernel booted

**Configuration:**
```yaml
XilinxJTAGBootStrategy:
  bitstream: "/path/to/system.bit"
  fsbl: "/path/to/fsbl.elf"
  pmu_fw: "/path/to/pmufw.elf"        # ZynqMP only
  uboot: "/path/to/u-boot.elf"
  kernel_image: "/path/to/Image"
  dtb: "/path/to/system.dtb"
  rootfs: "/path/to/rootfs.cpio.gz"
  kernel_load_addr: "0x00200000"      # Default for ZynqMP
  dtb_load_addr: "0x00100000"
  timeout: 60                          # Boot timeout in seconds
```

**Usage:**
```python
strategy = target.get_driver("XilinxJTAGBootStrategy")

# Boot to specific state
strategy.transition("fsbl")      # Just FSBL
strategy.transition("uboot")     # Through U-Boot
strategy.transition("linux")     # Full Linux boot

# Reset and reboot
strategy.transition("off")
strategy.transition("linux")
```

## Device-Specific Notes

### Zynq-7000 (e.g., Zybo, ZedBoard)

**Architecture:** ARM Cortex-A9 dual-core + FPGA

**Typical boot sequence:**
1. Program PL with bitstream (optional)
2. Load FSBL to OCM (0x00000000)
3. Run FSBL - initializes PS, DDR
4. FSBL loads U-Boot to DDR
5. U-Boot loads Linux kernel and device tree

**Example:**
```yaml
XilinxJTAGBootStrategy:
  bitstream: "system.bit"
  fsbl: "zynq_fsbl.elf"
  uboot: "u-boot.elf"
  kernel_image: "uImage"
  dtb: "devicetree.dtb"
  kernel_load_addr: "0x00200000"  # DDR starts at 0x00000000
```

### Zynq UltraScale+ MPSoC (ZCU102, Ultra96)

**Architecture:** ARM Cortex-A53 quad-core + Cortex-R5 dual-core + FPGA

**Typical boot sequence:**
1. Program PL with bitstream (optional)
2. Load PMU firmware to PMU ROM
3. Load FSBL to OCM
4. Run FSBL - initializes PS, DDR, power domains
5. FSBL loads ATF (ARM Trusted Firmware)
6. ATF loads U-Boot
7. U-Boot loads Linux

**Example:**
```yaml
XilinxJTAGBootStrategy:
  bitstream: "system.bit"
  pmu_fw: "pmufw.elf"           # Required for ZynqMP
  fsbl: "zynqmp_fsbl.elf"
  atf: "bl31.elf"               # ARM Trusted Firmware
  uboot: "u-boot.elf"
  kernel_image: "Image"          # ARM64 kernel
  dtb: "system.dtb"
  kernel_load_addr: "0x00200000"
```

**Target Cores:**
- `Cortex-A53 #0`, `Cortex-A53 #1`, `Cortex-A53 #2`, `Cortex-A53 #3`
- `Cortex-R5 #0`, `Cortex-R5 #1`
- `MicroBlaze PMU #0`

### Versal ACAP

**Architecture:** ARM Cortex-A72 dual-core + Cortex-R5F + AI Engines + FPGA

**Boot sequence:**
1. PLM (Platform Loader and Manager) - ROM code
2. Load PDI (Programmable Device Image) - includes bitstream + software
3. PLM boots specified cores

**Note:** Versal uses a different boot flow with PDI files. Plugin supports basic Versal operation but full PDI support is limited.

## Advanced Usage

### Memory Operations

```python
driver = target.get_driver("XilinxXSDBDriver")

# Read memory
data = driver.read_memory(0x00100000, 1024)
print(f"Read {len(data)} bytes")

# Write memory
driver.write_memory(0x00100000, b'\x00\x01\x02\x03')

# Read registers
pc = driver.read_register("pc")
sp = driver.read_register("sp")
```

### Multi-Core Programming

```python
# Load different programs on different cores
driver.load_elf("app_core0.elf", target_core="Cortex-A53 #0")
driver.load_elf("app_core1.elf", target_core="Cortex-A53 #1")

# Start both cores
driver.run_core("Cortex-A53 #0")
driver.run_core("Cortex-A53 #1")
```

### Custom Boot Scripts

```python
strategy = target.get_driver("XilinxJTAGBootStrategy")
driver = target.get_driver("XilinxXSDBDriver")

# Custom boot sequence
driver.reset_system()
driver.program_bitstream("custom.bit")

# Load to specific memory locations
driver.load_elf_to_address("fsbl.elf", 0x00000000)
driver.run_core()

# Wait for FSBL to initialize DDR
time.sleep(2)

# Load kernel manually
with open("Image", "rb") as f:
    kernel_data = f.read()
driver.write_memory(0x00200000, kernel_data)

# Load device tree
with open("system.dtb", "rb") as f:
    dtb_data = f.read()
driver.write_memory(0x00100000, dtb_data)

# Jump to kernel
driver.write_register("pc", 0x00200000)
driver.run_core()
```

### Debugging

```python
# Stop core for debugging
driver.stop_core()

# Read current state
info = driver.get_device_info()
print(f"Device: {info['name']}")

# Set breakpoint
driver.set_breakpoint(0x00100400)

# Single-step
driver.step()

# Continue
driver.run_core()
```

## Troubleshooting

### xsdb not found

```
Error: xsdb command not found
```

**Solution:** Source Vivado/Vitis settings:
```bash
source /tools/Xilinx/Vivado/2024.1/settings64.sh
labgrid-client ...
```

### JTAG cable not detected

```
Error: No JTAG cable found
```

**Solutions:**
1. Check cable is connected and powered
2. Install cable drivers: `/tools/Xilinx/Vivado/2024.1/data/xicom/cable_drivers/lin64/install_script/install_drivers/`
3. Check USB permissions: `sudo usermod -a -G dialout $USER`
4. Try auto-detection: `cable: "auto"`

### Device not responding

```
Error: Target is not responding
```

**Solutions:**
1. Check device power
2. Verify JTAG chain: Use Vivado Hardware Manager
3. Reset board physically
4. Try slower JTAG frequency in resource config

### Bitstream programming fails

```
Error: Failed to program device
```

**Solutions:**
1. Verify bitstream matches device (Zynq vs ZynqMP vs Versal)
2. Check bitstream file format (`.bit` or `.bin`)
3. Ensure PL power is on (for ZynqMP)
4. Try `driver.reset_system()` first

### Boot hangs at FSBL

**Solutions:**
1. Verify FSBL matches device and board
2. Check DDR initialization in FSBL
3. Ensure clock configuration is correct
4. Use debug FSBL with UART output

## Examples

### Example 1: Flash Programming Test

```python
# test_flash_program.py
def test_program_qspi_flash(target):
    """Program QSPI flash via JTAG."""
    driver = target.get_driver("XilinxXSDBDriver")

    # Load flash programmer
    driver.load_elf("flash_programmer.elf")
    driver.run_core()

    # Wait for programming
    time.sleep(10)

    # Verify
    data = driver.read_memory(0xC0000000, 1024)  # QSPI address
    assert data[:4] == b'\x00\x09\x0f\x00'  # Boot header
```

### Example 2: Manufacturing Test

```python
# manufacturing_test.py
from labgrid import Environment

def program_and_test_board(serial_number):
    """Complete board programming and test sequence."""
    env = Environment("manufacturing.yaml")
    target = env.get_target("dut")
    strategy = target.get_driver("XilinxJTAGBootStrategy")

    # Program board
    print(f"Programming board {serial_number}...")
    strategy.transition("linux")

    # Run tests
    shell = target.get_driver("ShellDriver")
    shell.run_check("uname -a")

    # Log results
    with open(f"results_{serial_number}.txt", "w") as f:
        f.write("PASS\n")

    return True
```

### Example 3: Automated Regression

```yaml
# regression-config.yaml
targets:
  zynq:
    resources:
      XilinxJTAGResource:
        cable: "auto"

    drivers:
      XilinxJTAGBootStrategy:
        bitstream: "${BUILD_DIR}/system.bit"
        fsbl: "${BUILD_DIR}/fsbl.elf"
        uboot: "${BUILD_DIR}/u-boot.elf"

      ShellDriver:
        prompt: "root@zynq:~# "
```

```bash
# Run regression
export BUILD_DIR=/path/to/latest/build
pytest --lg-env regression-config.yaml tests/
```

## Performance

**Typical times** (varies by device and file size):

- Bitstream programming: 5-15 seconds
- ELF loading: 1-5 seconds
- System reset: <1 second
- Full boot (FSBL→U-Boot→Linux): 20-40 seconds

## Limitations

- No support for secure boot (encrypted bitstreams/boot images)
- No support for JTAG over network (xsdb tunneling)
- Limited Versal ACAP support (no full PDI handling)
- No built-in flash programming (requires custom ELF)

## See Also

- [Xilinx xsdb Documentation](https://docs.xilinx.com/r/en-US/ug1400-vitis-embedded/XSDB-Commands)
- [Zynq-7000 TRM](https://docs.xilinx.com/v/u/en-US/ug585-Zynq-7000-TRM)
- [ZynqMP TRM](https://docs.xilinx.com/r/en-US/ug1085-zynq-ultrascale-trm)
- [Labgrid Plugin Development](../../doc/plugin_development.rst)

## License

LGPL-2.1-or-later (same as labgrid)

## Contributing

Contributions welcome! Areas for improvement:
- Versal PDI support
- Secure boot support
- Flash programming utilities
- More device-specific strategies
- GUI integration
