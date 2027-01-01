#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Convert local, licensed drum one-shots to an optional Onyx kit header.

Inputs: a JSON voice map, or a folder with canonical voice filenames.
Outputs: an include file, a provenance/size report, and optional decoded WAVs.
The checked-in synthesized kit is never overwritten.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np

import gen_drum_kit as G

FW = Path(__file__).resolve().parents[1]
DEFAULT_OUT = FW.parent / "local/drum-kits/user_kit.inc"
# Short tails keep the flash cost close to the stock kit; override per voice.
# All sizes are audio payload estimates, not a device linker's free-space report.
LIMIT_MS = dict(kick=330, snare=300, rim=190, hat=170, pedal=160,
                open=500, crash=850, ride=650, bell=450, tom_lo=400,
                tom_mid=350, tom_hi=300, click=25)
KINDS = {"pcm": "PA_DK_PCM16", "adpcm": "PA_DK_ADPCM4", "ulaw": "PA_DK_ULAW8",
         "kick": "PA_DK_KICK", "tom": "PA_DK_TOM"}
INPUT_TYPES = {".wav", ".flac", ".aif", ".aiff"}
MAX_BYTES = 70 * 1024
# A zero pre-roll plus a brief fade-in starts the decoded hit cleanly;
# at 22.05 kHz this padding is less than one millisecond.
PREROLL = 16


# The distributor describes these 24-bit WAV one-shots, including names and
# CC0 licensing. Search by exact filename rather than guessing archive layout.
VINTAGE_MAP = {
    "kick": ("Gogodze Seventies", "Kick"),
    "snare": ("Gogodze Seventies", "Snare"),
    "rim": ("Gogodze Seventies", "Side Stick"),
    "hat": ("Gogodze Seventies", "Closed Hat"),
    "pedal": ("Gogodze Seventies", "Pedal Hat"),
    "open": ("Gogodze Seventies", "Open Hat"),
    "tom_lo": ("Gogodze Seventies", "Low Tom"),
    "tom_mid": ("Gogodze Seventies", "Mid Tom"),
    "tom_hi": ("Gogodze Seventies", "High Tom"),
    "crash": ("Virtuosity Jazz", "Crash"),
    "ride": ("Virtuosity Jazz", "Ride"),
    "bell": ("Virtuosity Jazz", "Ride Bell"),
}
VINTAGE_CREDITS = {
    "Gogodze Seventies": ("Karoryfer Samples — Gogodze Phu Vol II",
                         "https://audizer.com/free-drum-kits/gogodze-seventies/"),
    "Virtuosity Jazz": ("Versilian Studios — Virtuosity Drums, Austin McMahon",
                       "https://audizer.com/free-drum-kits/virtuosity-jazz/"),
}


def vintage_map(root):
    """Find the distributor's extracted files, preferring the medium hit."""
    if not root.is_dir():
        raise ValueError(f"not an extracted sample folder: {root}")
    by_name = {}
    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() == ".wav":
            by_name.setdefault(path.name.casefold(), []).append(path)
    specs = {}
    for voice, (pack, instrument) in VINTAGE_MAP.items():
        for strength in ("medium", "hard", "soft"):
            filename = f"{pack} - {instrument} ({strength}).wav"
            paths = by_name.get(filename.casefold(), [])
            if len(paths) > 1:
                raise ValueError(f"duplicate sample {filename}; keep one copy")
            if paths:
                author, url = VINTAGE_CREDITS[pack]
                specs[voice] = dict(file=str(paths[0].relative_to(root)),
                                    author=author, license="CC0-1.0", url=url,
                                    codec="ulaw" if voice in ("crash", "ride") else "adpcm")
                break
        else:
            raise ValueError(f"missing {pack} - {instrument}; extract both WAV packs into {root}")
    return specs


def read_map(folder, manifest, vintage=None):
    if vintage is not None:
        base, name = vintage, "Vintage Soul"
        specs = vintage_map(vintage)
    elif manifest:
        doc = json.loads(manifest.read_text(encoding="utf-8"))
        if not isinstance(doc, dict) or not isinstance(doc.get("voices"), dict):
            raise ValueError("manifest must have a 'voices' object")
        base = manifest.parent
        specs = doc["voices"]
        if isinstance(doc.get("name"), str):
            name = doc["name"]
        else:
            name = manifest.stem
    else:
        base, name = folder, folder.name
        specs = {}
        for path in sorted(folder.iterdir()):
            if path.suffix.lower() in INPUT_TYPES and path.stem.lower() in LIMIT_MS:
                key = path.stem.lower()
                if key in specs:
                    raise ValueError(f"multiple files for {key}; use a manifest")
                specs[key] = path.name
    if not specs:
        raise ValueError("no matching voice files; use canonical filenames or a manifest")
    unknown = set(specs) - set(LIMIT_MS)
    if unknown:
        raise ValueError("unknown voices: " + ", ".join(sorted(unknown)))
    result = {}
    for voice, spec in specs.items():
        if isinstance(spec, str):
            spec = {"file": spec}
        if not isinstance(spec, dict) or not isinstance(spec.get("file"), str):
            raise ValueError(f"{voice}: expected a file path or object containing 'file'")
        path = (base / spec["file"]).resolve()
        if not path.is_file() or path.suffix.lower() not in INPUT_TYPES:
            raise ValueError(f"{voice}: expected a local WAV, FLAC or AIFF: {path}")
        if path.stat().st_size > 50 * 1024 * 1024:
            raise ValueError(f"{voice}: file exceeds 50 MiB; use a short isolated hit")
        codec = spec.get("codec", "pcm" if voice == "click" else "adpcm")
        if codec not in ("pcm", "adpcm", "ulaw"):
            raise ValueError(f"{voice}: codec must be pcm, adpcm or ulaw")
        limit = spec.get("max_ms", LIMIT_MS[voice])
        if isinstance(limit, bool) or not isinstance(limit, (float, int)) or not math.isfinite(limit) or not 20 <= limit <= 2000:
            raise ValueError(f"{voice}: max_ms must be between 20 and 2000")
        # Click can use the smaller stock duration.
        result[voice] = {**spec, "path": path, "codec": codec, "max_ms": limit}
    return name, result


def load_hit(path, ffmpeg):
    # FFmpeg uses an anti-aliasing resampler (unlike naive array decimation).
    # Decode only local audio, request mono, and bound memory use to 15 seconds.
    cmd = [ffmpeg, "-nostdin", "-v", "error", "-i", str(path),
           "-map", "0:a:0", "-t", "15", "-ac", "1", "-ar", str(G.FS),
           "-f", "f32le", "pipe:1"]
    p = subprocess.run(cmd, capture_output=True, check=True)
    x = np.frombuffer(p.stdout, dtype="<f4").astype(np.float64)
    if not x.size or not np.all(np.isfinite(x)):
        raise ValueError(f"{path}: no finite audio")
    if x.size >= 15 * G.FS:
        raise ValueError(f"{path}: input at least 15 seconds long; use isolated hits")
    return x


def prepare_hit(x, max_ms):
    # Remove DC using a slow high-pass (retains bass kick fundamental).
    x = G.onepole_hp(x, 12)
    peak = float(np.max(np.abs(x)))
    if peak < 1e-5:
        raise ValueError("silent or almost-silent sample")
    # Trim leading silence but retain 1ms before the first transient.
    hits = np.flatnonzero(np.abs(x) >= peak * 0.01)
    start = max(0, int(hits[0]) - G.FS // 1000)
    x = x[start:]
    peak = float(np.max(np.abs(x)))
    tail = np.flatnonzero(np.abs(x) >= peak * 0.001)
    natural_end = min(len(x), int(tail[-1]) + 1 + int(0.010 * G.FS))
    limit = int(max_ms * G.FS / 1000) - PREROLL
    n = min(natural_end, limit)
    y = x[:n].copy()
    if len(y) < 8:
        raise ValueError("sample too short after trimming")
    # Fade the end even if the original was already quiet. Never truncate with
    # a discontinuity at the explicit memory-saving tail cap.
    fade = min(len(y) // 2, int(.010 * G.FS))
    y[-fade:] *= np.linspace(1, 0, fade)
    fade_in = min(8, len(y) // 2)
    y[:fade_in] *= np.linspace(0, 1, fade_in)
    peak = float(np.max(np.abs(y)))
    if peak < 1e-9:
        raise ValueError("sample has no usable audio after fades")
    y = y / peak * G.PEAK
    return np.concatenate((np.zeros(PREROLL, np.int16), np.round(y).astype(np.int16)))


def encode_voice(name, x, how):
    if how == "pcm":
        data, played = x, x
    elif how == "adpcm":
        data = G.ima_encode(x)
        played = G.ima_decode(data, len(x))
    else:
        data = G.ulaw_encode(x)
        played = G.ulaw_decode(data)
    return dict(name=name, n=len(x), store=how, data=data), played


def build(name, specs, ffmpeg, require_all=False):
    # Missing voices retain stock synthesis or stock encoded data, not silence.
    expected = set(LIMIT_MS) - {"click"}
    missing = sorted(expected - set(specs))
    if require_all and missing:
        raise ValueError("missing acoustic voices: " + ", ".join(missing))
    voices, played, _ = G.build()
    records = []
    for i, v in enumerate(voices):
        key = v["name"]
        if key not in specs:
            records.append(dict(voice=key, source="built-in Onyx", codec=v["store"],
                                frames=v["n"], bytes=G.stored_bytes(v)))
            continue
        spec = specs[key]
        path = spec["path"]
        raw = load_hit(path, ffmpeg)
        pcm = prepare_hit(raw, spec["max_ms"])
        new, decoded = encode_voice(key, pcm, spec["codec"])
        voices[i], played[key] = new, decoded
        records.append(dict(voice=key, source=spec["file"], sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                            author=spec.get("author"), license=spec.get("license"),
                            url=spec.get("url"), codec=spec["codec"], frames=len(pcm),
                            bytes=G.stored_bytes(new), snr_db=round(G.snr_db(pcm, decoded), 1),
                            max_ms=spec["max_ms"]))
    # The source emitter provides the sine lookup table even for fully recorded
    # kits. Count it conservatively, plus the synth structures and sample arrays.
    total = sum(G.stored_bytes(v) for v in voices) + 257 * 4
    return voices, played, dict(name=name, sample_rate=G.FS, estimated_bytes=total,
                               missing_acoustic_voices=missing, voices=records)


def emit(voices):
    # Reuse the original C data emitter, but not its synthetic-only provenance
    # comment. The generated header is local and does not claim sample ownership.
    body = G.emit(voices)
    body = body[body.index("/* the synthesised voices' sine:"):]
    defs = "\n".join(f"#define KIT_{v['name'].upper()}_KIND {KINDS[v['store']]}" for v in voices)
    return ("/* Generated by import_drum_kit.py from local one-shots.\n"
            " * See adjacent .json report for sample provenance. Do not commit\n"
            " * or redistribute unless the source sample licenses allow it. */\n"
            + defs + "\n\n" + body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--folder", type=Path, help="directory of canonical voice filenames")
    source.add_argument("--manifest", type=Path, help="JSON voice mapping")
    source.add_argument("--vintage", type=Path, help="folder containing both extracted CC0 WAV packs")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--wav", type=Path, help="export exactly what the firmware decoder plays")
    parser.add_argument("--budget", type=int, default=MAX_BYTES, help="max estimated kit bytes")
    parser.add_argument("--require-all", action="store_true", help="require all 12 acoustic voices (click optional)")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg executable")
    args = parser.parse_args()
    try:
        out = args.out.resolve()
        if out == (FW / "src/dsp/drum_kit.inc").resolve():
            raise ValueError("refusing to overwrite the built-in kit; use a separate header")
        if out.suffix.lower() != ".inc":
            raise ValueError("--out must be an .inc file")
        if args.budget <= 0:
            raise ValueError("--budget must be positive")
        name, specs = read_map(args.folder, args.manifest, args.vintage)
        report_path = out.with_suffix(".report.json")
        if args.manifest and report_path == args.manifest.resolve():
            raise ValueError("report would overwrite the input manifest")
        if args.wav:
            inputs = {spec["path"] for spec in specs.values()}
            if any((args.wav / f"{v}.wav").resolve() in inputs for v in LIMIT_MS):
                raise ValueError("preview folder would overwrite a source audio file")
        voices, played, report = build(name, specs, args.ffmpeg, args.require_all)
        total = report["estimated_bytes"]
        if total > args.budget:
            biggest = sorted(report["voices"], key=lambda v: v["bytes"], reverse=True)[:4]
            raise ValueError(f"kit uses {total:,} bytes, exceeds {args.budget:,} budget. "
                             "Reduce max_ms or choose adpcm for: " + ", ".join(v["voice"] for v in biggest))
        report["budget_bytes"] = args.budget
        text = emit(voices)
        report["header_sha256"] = hashlib.sha256(text.encode()).hexdigest()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8", newline="\n")
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        if args.wav:
            G.write_wavs(played, str(args.wav))
        print(f"{name}: {total:,}/{args.budget:,} bytes, {len(specs)} imported voice(s)")
        for v in report["voices"]:
            print(f"  {v['voice']:8} {v['codec']:6} {v['bytes']:6,} B  {v['source']}")
        print(f"Header: {out}\nReport: {report_path}")
        if report["missing_acoustic_voices"]:
            print("Stock fallback: " + ", ".join(report["missing_acoustic_voices"]))
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        if isinstance(exc, subprocess.CalledProcessError) and exc.stderr:
            print(exc.stderr.decode(errors="replace"), file=sys.stderr)
        print(f"import_drum_kit: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
