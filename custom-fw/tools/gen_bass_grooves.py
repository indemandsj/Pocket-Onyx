#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Optional original bass-practice groove bank, compatible with the Onyx v1.19 sequencer.
Keep 40 grooves + 9 clicks and the stock 4/4 click at index 43.
Pattern data only: the shared step velocity and quantized grid are unchanged.
"""
import argparse
from pathlib import Path
import json
import gen_drum_patterns as stock

bar, with_, loop2 = stock.bar, stock.with_, stock.loop2
OUT = Path(__file__).resolve().parents[2] / "local/drum-kits/bass-grooves.inc"


def four(b, **last):
    return [b, b, b, with_(b, **last)]


def build():
    # Retain useful stock beats and preserve their indices. Reassign less relevant
    # styles to focused exercises; all new grooves are original genre-based patterns.
    g = list(stock.G)
    def put(i, name, bars, grid=16):
        g[i] = (name, grid, bars)

    b = bar(H="x.o. x.o. x.o. x.o.", K="X... ..x. X... ..o.", S=".... X... .... X...")
    put(2, "VINTAGE POP", four(b, K="X... ..x. X.x. ...o"))
    b = bar(H="x.x. x.o. x.x. x.o.", K="X... .... X.x. ..x.", S=".... X... .... X...")
    put(3, "BRIT BEAT", loop2(b, K="X.x. .... X... ..x."))
    put(6, "KICK ONLY", [bar(K="X... x... x... x...")])
    put(7, "KICK SNARE", [bar(K="X... ..x. X... ..x.", S=".... X... .... X...")])
    b = bar(H="x.o. x.o. x.o. x.o.",K="X... .... ..x. ....",R=".... X... .... X...")
    put(9, "SOFT POP", loop2(b,K="X... .... X... ...o"))
    put(14, "BACKBEAT", [bar(S=".... X... .... X...")])
    b = bar(H="x... x.o. x... x.o.", K="X... ..x. X... ....", S="..g. X..g ..g. X..g")
    put(15, "GHOST NOTES", loop2(b, K="X... ...x ..X. ....", S="..g. X.g. .g.. X..g"))
    b = bar(H="x.o. .... x.o. ..o.", K="X..x .... ..X. ....", S=".... X... .... X...")
    put(16, "SPARSE FUNK", loop2(b, K="X... ...x ..X. ...."))
    b = bar(H="x... x... x... x...",O="..o. ..o. ..o. ..o.",K="X... x... x... x...",S=".... X... .... X...")
    put(17, "DISCO", loop2(b, H="x... x... x.o. x...", O="..o. ..o. .... ..o."))
    b = bar(H="x.o. x.o. x.o. x.o.", K="X..x .... ..X. ....", S=".... X..g .g.. X..g")
    put(18, "FUNK 1", four(b, K="X..x ...x ..X. .x..", H="x.o. x.o. x.o. x...", O=".... .... .... ..o."))
    b = bar(H="xoxo xoxo xoxo xoxo", K="X... ...x ..X. .x..", S="..g. X.g. ...g X...")
    put(19, "FUNK 2", four(b, K="X..x ...x X.x. ....", S="..g. X.g. .g.. X..g"))
    b = bar(H="x.o. x.o. x.o. x.o.", K="X... ...x X... ....", S=".... X... .g.. X...")
    put(20, "SOUL", four(b, K="X... ...x X.x. ...o", H="x.o. x.o. x.o. x...", O=".... .... .... ..o."))
    b = bar(H="x.o. x.o. x.o. x.o.", K="x... x... x... x...", S="x... X... x... X...")
    put(21, "MOTOWN", four(b, K="x... x... x... x..o", H="x.o. x.o. x.o. x..."))
    b = bar(H="x.o. x.o. x.o. x.o.", K="X.x. ..x. X.x. ....", S=".... X... .... X...")
    put(22, "MOTOWN BOUNCE", four(b, K="X.x. ...x X... ..x.", S=".... X... .g.. X..."))
    b = bar(H="x.o. x.o. x.o. x.o.", K="X... .... ..x. ....", R=".... X... .... X...")
    put(24, "VINT BALLAD", loop2(b, K="X... .... X... ...."))
    b = bar(H="x.o. x.o. x.o. x.o.", K="X... ..x. X... ..x.", S=".... X... .... X...")
    put(26, "MEMPHIS SOUL", loop2(b, K="X... ..x. X.x. ...."))
    b = bar(H="x... ..o. x... ..o.", K="X... .... ...x ....", R=".... X... .... X...")
    put(29, "DEEP SOUL", loop2(b, K="X... .... ..X. ...."))
    # Keep a familiar hip-hop pocket instead of the second tom-heavy groove.
    g[30] = stock.G[22]
    # A clear walking pulse; still a generic swung pattern, not a song.
    b = bar(Y="x.. x.o x.. x.o", P="... o.. ... o..", K="o.. o.. o.. o..")
    put(35, "SWING", loop2(b), 12)
    b = bar(Y="x.. x.o x.. x.o", P="... o.. ... o..", S="..g ... ..g ...")
    put(36, "JAZZ", loop2(b, S="... ..g ... ..g"), 12)

    metro = list(stock.METRO)
    # Replace redundant 2+2 and two-bar click with timekeeping exercises.
    # Gap click: beats 1 and 2, then two silent beats; bar-off lasts a full bar.
    metro[7] = ("GAP CLICK", 16, [bar(K="X... x... .... ....")])
    metro[8] = ("BAR ON OFF", 16, [bar(K="X... x... x... x..."), {}])
    lib = [(n, stock.encode(grid, bars, n)) for n, grid, bars in g + metro]
    assert len(lib) == 49 and len({n for n, _ in lib}) == 49
    assert all(0 < len(s) <= 192 and len(s) % 48 == 0 and any(s) for _, s in lib)
    assert all(len(n) <= 16 and n.isascii() for n, _ in lib)
    assert lib[43] == stock.build()[43]
    return lib


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    if args.out.resolve() == Path(stock.OUT).resolve():
        p.error("refusing to overwrite the stock bank")
    lib = build()
    text = stock.emit(lib).replace("tools/gen_drum_patterns.py", "tools/gen_bass_grooves.py")
    if args.check:
        return 0 if args.out.read_text() == text else 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text)
    report = [{"index": i, "name": n, "bars": len(s)//48,
               "hits": sum(bool(x & 0xfff) for x in s)} for i, (n,s) in enumerate(lib)]
    args.out.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{len(lib)} styles; {sum(len(s)*2 for _,s in lib)} bytes; {args.out}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
