#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Import known one-shots, verify size, provenance, deterministic output & C decoder."""
import ctypes as C
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

import numpy as np

FW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FW / "tools"))
import import_drum_kit as I
import gen_drum_kit as G
from drum_kit_flags import flags_for

def write_stereo(path, mono):
    # PCM24 stereo at 48 kHz: actual pack format; different channel levels.
    x = np.column_stack((mono, mono * .65))
    pcm = np.round(x * (2**23 - 1)).astype("<i4")
    data = pcm.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(48000)
        w.writeframes(data)

def run(*args, ok=True):
    r = subprocess.run([sys.executable, str(FW / "tools/import_drum_kit.py"), *map(str,args)],
                       capture_output=True, text=True)
    assert (r.returncode == 0) == ok, r.stdout + r.stderr
    return r

with tempfile.TemporaryDirectory(prefix="import kit ") as tmp:
    root = Path(tmp)
    # Use the project's own synthetic one-shots as known inputs. Encode as
    # stereo 48k PCM24 to exercise the production sample conversion.
    orig = G.render()
    for voice, (pack, instrument) in I.VINTAGE_MAP.items():
        pcm = orig[voice].astype(float) / 32768
        t = np.arange(round(len(pcm) * 48000 / G.FS)) * G.FS / 48000
        pcm = np.interp(t, np.arange(len(pcm)), pcm)
        write_stereo(root / pack / f"{pack} - {instrument} (medium).wav", np.r_[np.zeros(480), pcm])
        # Hard duplicates must not override medium.
        write_stereo(root / pack / f"{pack} - {instrument} (hard).wav", pcm * .8)
    header = root / "vintage.inc"
    preview = root / "wav"
    print(run("--vintage", root, "--out", header, "--wav", preview, "--require-all").stdout)
    report = json.loads(header.with_suffix(".report.json").read_text())
    assert 0 < report["estimated_bytes"] <= I.MAX_BYTES
    assert report["missing_acoustic_voices"] == []
    assert next(v for v in report["voices"] if v["voice"] == "ride")["codec"] == "ulaw"
    assert len(report["voices"]) == 13
    assert all("(medium)" in v["source"] for v in report["voices"] if v["voice"] != "click")
    first = header.read_bytes()
    run("--vintage", root, "--out", header)
    assert header.read_bytes() == first
    bad = root / "over-budget.inc"
    run("--vintage", root, "--budget", 1, "--out", bad, ok=False)
    assert not bad.exists()
    run("--vintage", root, "--out", FW / "src/dsp/drum_kit.inc", ok=False)
    # Compile the real C decoder with the custom include (path contains spaces).
    # Use the same compilation flag the native emulator uses.
    lib = root / ("drums.dylib" if sys.platform == "darwin" else "drums.so")
    shared = ["-dynamiclib"] if sys.platform == "darwin" else ["-shared", "-fPIC"]
    subprocess.run([os.environ.get("CC","clang"), *shared, "-O2", "-I", str(FW/"include"),
                    "-DPA_HOST_SIM=1", "-DBOARD_POCKET_AMP=1", *flags_for(header),
                    str(FW/"src/dsp/drums_synth.c"), "-lm", "-o", str(lib)], check=True)
    d = C.CDLL(str(lib))
    d.pa_drums_voice_decode.argtypes = [C.c_uint32, C.POINTER(C.c_float), C.c_uint32]
    d.pa_drums_voice_decode.restype = C.c_uint32
    for i, (voice, _) in enumerate(G.VOICES + [("click", G.click)]):
        with wave.open(str(preview / f"{voice}.wav"), "rb") as w:
            expected = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float)
        buf = (C.c_float * len(expected))()
        n = d.pa_drums_voice_decode(i, buf, len(expected))
        assert n == len(expected), (voice, n)
        np.testing.assert_array_equal(np.asarray(buf), expected, err_msg=voice)
    print("PASS: all 13 real firmware decodes match exported previews sample-for-sample")
    # Partial import retains stock fallbacks; mixed codec (u-law and PCM).
    manifest = root / "mixed.json"
    manifest.write_text(json.dumps({"voices": {
        "kick": {"file": str(next(root.rglob("*Kick (medium).wav"))), "codec":"ulaw"},
        "rim": {"file": str(next(root.rglob("*Side Stick (medium).wav"))), "codec":"pcm", "max_ms": 50}
    }}))
    mixed = root / "mixed.inc"
    run("--manifest", manifest, "--out", mixed, "--budget", 100000)
    m = json.loads(mixed.with_suffix(".report.json").read_text())
    assert len(m["missing_acoustic_voices"]) == 10
    assert "#define KIT_KICK_KIND PA_DK_ULAW8" in mixed.read_text()
    assert "#define KIT_RIM_KIND PA_DK_PCM16" in mixed.read_text()
    assert "#define KIT_TOM_LO_KIND PA_DK_TOM" in mixed.read_text()
    run("--manifest", manifest, "--require-all", "--out", root/"incomplete.inc", ok=False)
    print("PASS: mixed codec and fallback, missing voice and byte budget validation")
