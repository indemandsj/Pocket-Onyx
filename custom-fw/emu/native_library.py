# SPDX-License-Identifier: GPL-3.0-only
"""Native emulator library naming, shared by the server and tests."""
import sys
from pathlib import Path

EMU_DIR = Path(__file__).resolve().parent
LIBRARY_PATH = EMU_DIR / (
    "libpocket_amp_emu.dylib" if sys.platform == "darwin" else
    "pocket_amp_emu.dll" if sys.platform == "win32" else
    "libpocket_amp_emu.so"
)
