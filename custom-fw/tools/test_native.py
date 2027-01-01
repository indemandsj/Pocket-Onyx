#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Run the Windows builder's C host regression suites on native macOS/Linux."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from sources import sources_for
from drum_kit_flags import flags_for

FW = Path(__file__).resolve().parents[1]

# Keep the test cases in sync with build.ps1; module groups come from sources.txt.
# (test file, extra sources or @manifest group, extra compiler flags)
SUITES = [
    ('test/test_cpu_meter.c', ['@host_meter'], []),
    ('test/test_reclaim.c', ['@host_reclaim'], []),
    ('test/test_dsp_chain.c', ['@host_dsp'], []),
    ('test/test_smp_pipeline.c', ['@host_dsp'], []),
    ('test/test_fft_conv2.c', ['src/fx/fft_conv.c'], []),
    ('test/test_cab_stereo.c', ['src/fx/fx_cab_ir.c', 'src/fx/fft_conv.c', 'src/fx/fx_eq.c'], []),
    ('test/test_ble_midi_bridge.c', ['src/board/ble_midi_bridge.c'], []),
    ('test/test_ble_remap.c', [], []),
    ('test/test_usb_chunk.c', [], []),
    ('test/test_diag_profile.c', ['src/sys/pa_diag.c'], []),
    ('test/test_usb_stereo.c', ['src/board/usb_ble.c'], []),
    ('test/test_usb_capture_tone.c', ['src/board/usb_ble.c'], []),
    ('test/test_usb_capture_missed.c', ['src/board/usb_ble.c'], []),
    ('test/test_usb_playback_tone.c', ['src/board/usb_ble.c'], []),
    ('test/test_sysex_read.c', ['src/sys/sysex.c'], []),
    ('test/test_usb_midi_e2e.c', ['src/sys/sysex.c', 'src/sys/pa_diag.c', 'src/sys/pa_ota.c', 'src/board/ble_midi.c', 'test/comms_sysex_stubs.c'], []),
    ('test/test_usb_desc.c', [], []),
    ('test/test_biquad.c', ['src/dsp/pa_biquad.c'], []),
    ('test/test_stereo_spread.c', [], []),
    ('test/test_wild.c', [], []),
    ('test/test_reverb_switch_race.c', [], ['-lm']),
    ('test/test_reverb_type_clicks.c', ['src/fx/fx_reverb.c'], ['-lm']),
    ('test/test_delay_clicks.c', [], ['-lm']),
    ('test/test_display_list.c', ['src/board/ui_5x7.c'], ['-DPA_EMU_DLL=1']),
    ('test/test_reverb.c', ['@host_dsp'], []),
    ('test/test_pool.c', ['@host_dsp'], ['-DPA_POOL_TEST=1']),
    ('test/test_drums.c', ['@host_dsp'], []),
    ('test/test_kit.c', ['@host_dsp'], ['-lm']),
    ('test/test_drum_codecs.c', [], ['-lm']),
    ('test/test_flash_guard.c', [], []),
    ('test/test_overload_rule.c', [], []),
    ('test/test_fft_conv_mac.c', ['src/fx/fft_conv.c'], []),
    ('test/test_tuner.c', ['src/dsp/tuner.c'], ['-lm']),
    ('test/test_full_firmware.c', ['@host_full'], []),
    ("test/test_wavenet_cycles.c", ["src/nam/pa_wavenet.c", "src/dsp/hw_accel.c"], []),
    ("test/test_ms_clock.c", [], []),
    ("test/test_ota.c", ["src/sys/pa_ota.c"], []),
    ("test/test_robustness.c", ["src/sys/settings.c", "src/sys/pa_bond.c",
                               "src/sys/pa_ble_trims_mirror.c", "@host_robust"], ["-DPA_POOL_TEST=1"]),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", default=os.environ.get("CC", "clang"))
    parser.add_argument("--filter", default="", help="only suites matching this substring")
    parser.add_argument("--drum-kit", help="optional imported kit .inc header")
    parser.add_argument("--grooves", help="optional alternate groove .inc header")
    args = parser.parse_args()
    try:
        kit_flags = flags_for(args.drum_kit, args.grooves)
    except ValueError as exc:
        parser.error(str(exc))
    subprocess.run([sys.executable, str(FW / "tools/check_sources.py")], check=True)
    failed = []
    selected = [s for s in SUITES if args.filter in s[0]]
    if not selected:
        parser.error("no matching suites")
    with tempfile.TemporaryDirectory(prefix="onyx-host-") as tmp:
        for test, sources, flags in selected:
            name = Path(test).stem
            path = Path(tmp) / name
            modules = []
            for src in sources:
                modules.extend(sources_for(src[1:]) if src.startswith("@") else [src])
            cmd = [args.cc, "-O2", "-Wall", "-Wextra", "-Iinclude", "-DPA_HOST_SIM=1",
                   "-DBOARD_POCKET_AMP=1", *kit_flags, *flags, test, *modules, "-lm", "-o", str(path)]
            print(f"=== {name} ===", flush=True)
            try:
                subprocess.run(cmd, cwd=FW, check=True)
                # Each executable gets a clean working directory, with no device dump.
                work = Path(tmp) / (name + "-work")
                work.mkdir()
                subprocess.run([str(path)], cwd=work, check=True)
            except subprocess.CalledProcessError:
                failed.append(name)
    print(f"Host suites: {len(selected)-len(failed)}/{len(selected)} passed")
    if failed:
        print("Failed: " + ", ".join(failed))
    return bool(failed)


if __name__ == "__main__":
    raise SystemExit(main())
