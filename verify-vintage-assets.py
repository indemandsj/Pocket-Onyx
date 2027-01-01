"""Offline check of the built app's exact sample/groove data. No USB access."""
import hashlib
from pathlib import Path
import re
import struct
import sys
ROOT = Path(__file__).resolve().parent
if len(sys.argv) != 2:
    raise SystemExit("Usage: python verify-vintage-assets.py PATH_TO_BUILT_APP.bin")
app = Path(sys.argv[1]).read_bytes()
if not 0 < len(app) <= 0x81CD9:
    raise SystemExit(f"FAIL: app size {len(app)} is outside conservative slot limit")
data = ROOT / 'custom-fw/src/dsp'
sample_text = (data/'vintage_kit.inc').read_text()
groove_text = (data/'bass_grooves.inc').read_text()
def numbers(body, bits):
    # Comments cannot contribute bytes.
    body = re.sub(r'/\*.*?\*/', '', body, flags=re.S)
    vals = re.findall(r'0x[0-9A-Fa-f]+', body)
    return b''.join(int(v,16).to_bytes(bits//8,'little') for v in vals)
checks = []
for name, body in re.findall(r'static const uint8_t (k_kit_\w+)\[[^\]]+\]\s*=\s*\{(.*?)\};',sample_text,re.S):
    blob = numbers(body,8)
    checks.append((name,blob))
assert len(checks)==12, len(checks)
m = re.search(r'k_groove_steps\[\]\s*=\s*\{(.*?)\};',groove_text,re.S)
grooves = numbers(m.group(1),16)
assert len(grooves)==9696
checks.append(('k_groove_steps',grooves))
bad = []
for name, blob in checks:
    if not blob or blob not in app:
        bad.append(name)
    else:
        print(f'PASS {name}: {len(blob)} bytes match exactly')
print(f'app size {len(app):,} B; sha256 {hashlib.sha256(app).hexdigest()}')
if bad:
    raise SystemExit(f'FAIL exact content: {bad}')
print('All vintage asset checks passed. This is NOT a boot or hardware safety test.')
