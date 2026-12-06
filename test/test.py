# SPDX-FileCopyrightText: © 2024 Tiny Tapeout
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly


@cocotb.test()
async def test_project(dut):
    dut._log.info("Start")

    # 400 ms period = 2.5 Hz. The RTL advances once per rising edge.
    clock = Clock(dut.clk, 400, unit="ms")

    # Reset
    dut._log.info("Reset")
    dut.clk.value = 0
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0

    cocotb.start_soon(clock.start())
    await ClockCycles(dut.clk, 2)
    await ReadOnly()
    assert int(dut.uo_out.value) == 0b00000001, "Reset must select pin 0"

    await FallingEdge(dut.clk)
    dut.rst_n.value = 1

    dut._log.info("Test project behavior")

    # Exercise more than three full rotations, including pin 5 -> pin 0.
    for cycle in range(1, 21):
        await ClockCycles(dut.clk, 1)
        await ReadOnly()

        expected = 1 << (cycle % 6)
        actual = int(dut.uo_out.value)
        assert actual == expected, (
            f"Cycle {cycle}: expected {expected:08b}, got {actual:08b}"
        )
        assert int(dut.uio_out.value) == 0, "Unused outputs must stay low"
        assert int(dut.uio_oe.value) == 0, "Bidirectional pins must stay inputs"

    # Verify reset restarts the sequence from a different segment.
    dut._log.info("Test reset during sequence")
    await FallingEdge(dut.clk)
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 1)
    await ReadOnly()
    assert int(dut.uo_out.value) == 0b00000001

    # Verify the sequence resumes after reset.
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 1)
    await ReadOnly()
    assert int(dut.uo_out.value) == 0b00000010

    dut._log.info("All segment sequence tests passed")