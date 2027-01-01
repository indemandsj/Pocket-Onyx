#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Build the native firmware emulator with the canonical source manifest."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

from native_library import LIBRARY_PATH

FW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FW / "tools"))
from sources import sources_for
from drum_kit_flags import flags_for


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", default=os.environ.get("CC", "clang"))
    parser.add_argument("--ble", action="store_true")
    parser.add_argument("--drum-kit", help="optional imported kit .inc header")
    parser.add_argument("--grooves", help="optional alternate groove .inc header")
    args = parser.parse_args()
    try:
        kit_flags = flags_for(args.drum_kit, args.grooves)
    except ValueError as exc:
        parser.error(str(exc))
    subprocess.run([sys.executable, str(FW / "tools/check_sources.py")], check=True)
    flags = ["-dynamiclib"] if sys.platform == "darwin" else ["-shared"]
    if sys.platform not in ("darwin", "win32"):
        flags += ["-fPIC"]
    subprocess.run([args.cc, "-O3", *flags, "-Wall", "-Wextra",
                    "-Iinclude", "-DBOARD_POCKET_AMP=1", *kit_flags,
                    f"-DPA_BLE={int(args.ble)}", "-DPA_HOST_SIM=1",
                    "-DPA_EMU_DLL=1", "-DPA_STOCK_FLASH_LOADER=1",
                    "emu/emu_bridge.c", *sources_for("emu"), "-lm",
                    "-o", str(LIBRARY_PATH)], cwd=FW, check=True)
    print(f"Built {LIBRARY_PATH}")


if __name__ == "__main__":
    main()
