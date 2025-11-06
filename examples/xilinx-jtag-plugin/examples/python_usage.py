#!/usr/bin/env python3
"""
Example Python script using the Xilinx JTAG plugin.

Demonstrates programmatic usage of the plugin for automated testing
or custom workflows.
"""

import sys
import time
from labgrid import Environment


def example_fpga_programming():
    """Example 1: Simple FPGA programming."""
    print("=== Example 1: FPGA Programming ===")

    # Load environment from YAML config
    env = Environment("zynq7000-fpga-only.yaml")
    target = env.get_target("main")

    # Get the JTAG driver
    xsdb = target.get_driver("XilinxXSDBDriver")

    # Program the bitstream
    print("Programming FPGA...")
    xsdb.program_bitstream()

    # Check if programmed
    if xsdb.is_device_programmed():
        print("✓ FPGA programmed successfully")
    else:
        print("✗ FPGA programming may have failed")

    print()


def example_baremetal_execution():
    """Example 2: Load and run bare-metal application."""
    print("=== Example 2: Bare-Metal Application ===")

    env = Environment("zynq7000-baremetal.yaml")
    target = env.get_target("main")

    xsdb = target.get_driver("XilinxXSDBDriver")
    serial = target.get_driver("SerialDriver")

    # Activate drivers
    target.activate(xsdb)
    target.activate(serial)

    print("Programming FPGA and loading application...")

    # Program FPGA
    xsdb.program_bitstream()

    # Reset processor
    xsdb.reset_system("processor")
    time.sleep(0.5)

    # Load and run application
    xsdb.load_elf()
    xsdb.run_core()

    print("✓ Application running")
    print("Serial console output available via SerialDriver")

    # You could read from serial here
    # console_output = serial.read_until_timeout(timeout=5)

    print()


def example_linux_boot():
    """Example 3: Boot Linux using strategy."""
    print("=== Example 3: Linux Boot ===")

    env = Environment("zynqmp-linux-boot.yaml")
    target = env.get_target("main")

    # Get the boot strategy
    strategy = target.get_driver("XilinxJTAGBootStrategy")

    print("Starting Linux boot sequence...")

    # Boot through each stage
    stages = ["off", "programmed", "fsbl", "uboot", "linux"]

    for stage in stages:
        print(f"Transitioning to: {stage}")
        strategy.transition(stage)
        print(f"✓ Reached {stage}")

    print("✓ Linux boot complete")
    print()


def example_device_info():
    """Example 4: Query device information."""
    print("=== Example 4: Device Information ===")

    env = Environment("zynq7000-baremetal.yaml")
    target = env.get_target("main")

    xsdb = target.get_driver("XilinxXSDBDriver")
    target.activate(xsdb)

    # Get device info
    info = xsdb.get_device_info()
    print(f"Device info: {info}")

    # List all targets on JTAG chain
    targets = xsdb.list_targets()
    print("\nJTAG Targets:")
    for i, target_info in enumerate(targets):
        print(f"  {i}: {target_info}")

    print()


def example_memory_operations():
    """Example 5: Memory read/write operations."""
    print("=== Example 5: Memory Operations ===")

    env = Environment("zynq7000-baremetal.yaml")
    target = env.get_target("main")

    xsdb = target.get_driver("XilinxXSDBDriver")
    target.activate(xsdb)

    # Ensure device is ready
    xsdb.program_bitstream()
    xsdb.reset_system("processor")

    # Write to memory
    address = 0x00100000  # DDR base address (example)
    test_data = b"Hello from labgrid!"

    print(f"Writing to memory at 0x{address:08X}")
    xsdb.write_memory(address, test_data)

    # Read back
    print(f"Reading from memory at 0x{address:08X}")
    read_data = xsdb.read_memory(address, len(test_data))

    if read_data == test_data:
        print("✓ Memory test passed")
    else:
        print("✗ Memory test failed")

    print()


def example_error_handling():
    """Example 6: Error handling and recovery."""
    print("=== Example 6: Error Handling ===")

    env = Environment("zynqmp-linux-boot.yaml")
    target = env.get_target("main")

    strategy = target.get_driver("XilinxJTAGBootStrategy")

    try:
        # Attempt boot
        print("Attempting Linux boot...")
        strategy.transition("linux")
        print("✓ Boot successful")

    except Exception as e:
        print(f"✗ Boot failed: {e}")

        # Attempt recovery
        print("Attempting recovery...")
        try:
            # Reset to known state
            strategy.invalidate()
            strategy.transition("off")

            # Try again
            strategy.transition("uboot")
            print("✓ Recovered to U-Boot")

        except Exception as recovery_error:
            print(f"✗ Recovery failed: {recovery_error}")
            print("Manual intervention may be required")

    print()


def example_conditional_boot():
    """Example 7: Conditional boot based on device state."""
    print("=== Example 7: Conditional Boot ===")

    env = Environment("zynqmp-linux-boot.yaml")
    target = env.get_target("main")

    xsdb = target.get_driver("XilinxXSDBDriver")
    strategy = target.get_driver("XilinxJTAGBootStrategy")

    target.activate(xsdb)

    # Check if device is already running
    if xsdb.is_target_running():
        print("Device is already running")
        print("Forcing strategy to current state...")
        strategy.force("linux")
    else:
        print("Device not running, performing full boot...")
        strategy.transition("linux")

    print("✓ Ready to use")
    print()


def example_custom_boot_sequence():
    """Example 8: Custom boot sequence with manual control."""
    print("=== Example 8: Custom Boot Sequence ===")

    env = Environment("zynqmp-linux-boot.yaml")
    target = env.get_target("main")

    xsdb = target.get_driver("XilinxXSDBDriver")
    target.activate(xsdb)

    print("Performing custom boot sequence...")

    # 1. Program FPGA
    print("1. Programming FPGA...")
    xsdb.program_bitstream("/path/to/custom.bit")
    time.sleep(1)

    # 2. Load custom FSBL
    print("2. Loading custom FSBL...")
    xsdb.reset_system("processor")
    xsdb.load_elf("/path/to/custom_fsbl.elf", target_core="Cortex-A53 #0")
    xsdb.run_core("Cortex-A53 #0")
    time.sleep(5)

    # 3. Stop and load custom firmware (skip U-Boot/Linux)
    print("3. Loading custom firmware...")
    xsdb.stop_core("Cortex-A53 #0")
    xsdb.load_elf("/path/to/firmware.elf", target_core="Cortex-A53 #0")
    xsdb.run_core("Cortex-A53 #0")

    print("✓ Custom boot complete")
    print()


def main():
    """Run all examples."""
    examples = [
        example_fpga_programming,
        example_baremetal_execution,
        example_linux_boot,
        example_device_info,
        example_memory_operations,
        example_error_handling,
        example_conditional_boot,
        example_custom_boot_sequence,
    ]

    if len(sys.argv) > 1:
        # Run specific example
        example_num = int(sys.argv[1])
        if 1 <= example_num <= len(examples):
            examples[example_num - 1]()
        else:
            print(f"Example {example_num} not found")
            print(f"Available examples: 1-{len(examples)}")
    else:
        # Run all examples
        print("Running all examples...")
        print("=" * 60)
        for example in examples:
            try:
                example()
            except Exception as e:
                print(f"Error in {example.__name__}: {e}")
                print()


if __name__ == "__main__":
    main()
