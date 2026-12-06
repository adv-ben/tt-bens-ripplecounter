# SPDX-FileCopyrightText: © 2024 Tiny Tapeout
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly


@cocotb.test()
async def test_project(dut):
    dut._log.info("Start")

    # Set the clock period to 10 us (100 kHz)
    clock = Clock(dut.clk, 10, unit="us")

    # Reset
    dut._log.info("Reset")
    dut.clk.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0

    cocotb.start_soon(clock.start())

    await ClockCycles(dut.clk, 10)
    await ReadOnly()
    assert int(dut.uo_out.value) == 0, "Reset failed"

    # Release reset and enable counting away from the rising edge.
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1
    dut.ui_in.value = 1

    dut._log.info("Test project behavior")

    # Check increments, including wraparound from 15 to 0.
    for i in range(1, 19):
        await ClockCycles(dut.clk, 1)
        await ReadOnly()

        expected = i % 16
        actual = int(dut.uo_out.value)
        assert actual == expected, (
            f"Cycle {i}: expected {expected}, got {actual}"
        )

    # Disable counting. After 18 increments, count should hold at 2.
    dut._log.info("Test hold")
    await FallingEdge(dut.clk)
    dut.ui_in.value = 0

    for _ in range(3):
        await ClockCycles(dut.clk, 1)
        await ReadOnly()
        assert int(dut.uo_out.value) == 2, "Count changed while disabled"

    # Reset must override enable.
    dut._log.info("Test reset while enabled")
    await FallingEdge(dut.clk)
    dut.ui_in.value = 1
    dut.rst_n.value = 0

    await ClockCycles(dut.clk, 1)
    await ReadOnly()
    assert int(dut.uo_out.value) == 0, "Reset did not override enable"

    dut._log.info("All counter tests passed")
