# Development on Apple Silicon

The fork starts at Onyx v1.19, commit `d9dc075` (tag `baseline-v1.19`).
Keep the tag immutable; make changes on `development` and feature branches.

## Native emulator

From the repository root, with Xcode Command Line Tools (Apple clang) and a
native ARM64 Python:

```sh
python3 custom-fw/emu/build_native.py
file custom-fw/emu/libpocket_amp_emu.dylib
python3 custom-fw/tools/test_native.py
python3 custom-fw/emu/test_practice.py
python3 custom-fw/test/test_midi_control.py custom-fw/emu/libpocket_amp_emu.dylib
```

The library is built from the same source manifest as the Windows DLL. No
cross-compiler or Python audio dependencies are needed for these tests.
`test_native.py --filter test_tuner` runs a single C suite.

For the browser UI and live audio, use a native Python 3.12 or 3.13 virtual
environment (not necessarily the newest system Python, where wheels may be
unavailable):

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install numpy sounddevice pillow
python custom-fw/emu/build_native.py
python custom-fw/emu/server.py --offline
```

Open http://127.0.0.1:8080. Offline mode does not open a microphone or
speakers; select your audio interface in the UI when ready. On macOS,
grant microphone permission to the terminal if requested. Use headphones
or an interface to avoid feedback. Windows users can continue using
`custom-fw/emu/run_emu.ps1`.

The emulator runs the portable firmware DSP and front panel, not the actual
AC791N chip or peripherals. Stock amp/cab data is not distributed with the
source; without a compatible simulated flash image, the emulator uses the
existing fallback. A simulation is not proof of device audio timing or safety.

## Bass practice

- HOME + VOL- opens the Groove Station. LEFT/RIGHT select all 49 patterns
  (40 grooves and nine click patterns); scrolling left from the first groove
  reaches the metronome quickly. METRO 3 (index 43) is accented 4/4. PARA turns
  adjust BPM and a PARA press starts/stops playback. VOL-/VOL+ set drum volume.
- The tuner now supports standard four-string bass E1/A1/D2/G2, alongside
  guitar, as tested with detuned harmonic signals including weak fundamentals.
  It uses a longer lag search (not a lower sample rate); the per-slice
  multiply-add count is unchanged, but its lag buffer grows by 440 bytes and
  the detector's stack array also grows. Actual device RAM, stack and CPU
  margin must be verified before flashing. Five-string low B0 is not supported
  by this range. No claim is made about actual bass input until hardware tests.

## Repeatable device firmware builds (Windows)

The real hardware build is still the upstream Windows PowerShell pipeline.
The macOS native library is not flashable. Use a Windows machine/VM with
the JieLi pi32v2/r3 toolchain, native host clang, and Python dependencies
used by the original build. The SDK fetcher already pins a commit and checks
SHA-256 of the three package inputs. The existing BLE bootstrap also checks
the compiler installer; refer to it for toolchain acquisition, but build
from **this checked-out fork**, not a downloaded upstream snapshot.

From a clean checkout of a specific commit on the same branch, record
the exact compiler distributions and Python environment. For repeat
builds, pin the embedded build timestamp to the commit epoch:

```powershell
$env:PI32_ROOT = "C:\JL\pi32"
$env:SOURCE_DATE_EPOCH = (git show -s --format=%ct HEAD)
git rev-parse HEAD
python --version
clang --version
python -m pip freeze
Get-FileHash "$env:PI32_ROOT\bin\clang.exe" -Algorithm SHA256
powershell -NoProfile -ExecutionPolicy Bypass -File custom-fw/build.ps1
```

Default build flags: Pocket AMP, Onyx, BLE off. Do not add `-Ble` unless
intentionally testing a separate radio-enabled build. The builder writes a
generated `custom-fw/include/pa_build_id.h`; do not commit it as an incidental
build change. Keep the SDK/toolchain and stock files (if used) private and
out of Git. Without a stock template the release builder uses the vendor-free
SDK package path. Save the release SHA256SUMS and the exact toolchain,
configuration, input checksums and build log for each build. Repeat from a
fresh checkout of the same commit, same branch and inputs, and compare the
`.bin` and `.fwsc` hashes. The fixed timestamp eliminates one known source of
variation; binary reproducibility is not verified until two real builds match.

The device cross-compiler, packaging, device link/RAM layout, live audio and
hardware regressions have not yet been verified on this Mac. Do not flash
a development build until those stages and the existing recovery procedure
have been validated. See [RECOVERY.md](../RECOVERY.md).
