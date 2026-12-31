#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Regression: select, play and persist the firmware metronome via the panel."""
import ctypes as C
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from native_library import LIBRARY_PATH

if len(sys.argv) == 1:
    with tempfile.TemporaryDirectory(prefix="onyx-practice-") as tmp:
        env = dict(os.environ, PA_FLASH_FILE=str(Path(tmp) / "flash.bin"))
        # A second process proves the settings survived a simulated power cycle.
        for phase in ("select", "reload"):
            subprocess.run([sys.executable, __file__, phase], env=env, check=True)
    raise SystemExit(0)

d = C.CDLL(str(LIBRARY_PATH))
d.emu_init()
d.emu_get_ui.argtypes = [C.c_int]
d.emu_get_ui.restype = C.c_int
d.emu_ui_tap.argtypes = [C.c_uint32, C.c_uint32]
F = C.POINTER(C.c_float)
d.emu_process_audio_f32.argtypes = [F, F, F, C.c_int]
inp, left, right = [(C.c_float * 64)() for _ in range(3)]

def blocks(n):
    peak = 0.0
    for _ in range(n):
        d.emu_process_audio_f32(inp, left, right, 64)
        peak = max(peak, max(abs(x) for x in left), max(abs(x) for x in right))
    return peak

def tap(mask):
    d.emu_ui_tap(mask, 0)
    blocks(300)

if sys.argv[1] == "reload":
    assert d.emu_get_ui(20) == 43, "METRO 3 not persisted"
    print("PASS: metronome selection persisted on simulated reboot")
else:
    tap(1 | 2)  # HOME + VOL-
    assert d.emu_get_ui(30) == 7, "groove station did not open"
    assert d.emu_get_ui(20) == 0
    tap(8)  # left wraps to the final metronome
    assert d.emu_get_ui(20) == 48
    tap(16)  # right wraps to groove zero
    assert d.emu_get_ui(20) == 0
    for expected in range(48, 42, -1):
        tap(8)
        assert d.emu_get_ui(20) == expected
    tap(32)  # PARA: play
    assert d.emu_get_ui(24) == 1
    assert blocks(1500) > 0.001, "no output from metronome"
    tap(32)
    assert d.emu_get_ui(24) == 0
    blocks(7000)  # wait out the settings coalescing delay
    print("PASS: panel wraps all 49 styles, plays METRO 3 and stops")
