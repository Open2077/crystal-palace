#!/usr/bin/env python3
"""walk_palace.py (r44): a body walks out of every lift and through the whole palace, every 10 cm: can it fall anywhere?

    python3 walk_palace.py <folder with the .ncwe projects> <layout.json> [<keep the walk's output here>]

2027-01-01 a player fell between the opera house's bridge and its lift. Measuring the lifts' landings alone would have found that
one; the walk found the rest: the Sky Residences' floors with a wedge open between two strips, a metre of floor missing behind the
opera's last row, a way out of the house beside its stage. walk_palace.c does the walking (30 s for 330,000 m2); it needs a C
compiler, and is left out where there is none."""
import collections
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "generator")]
import build44_fit as FIT  # noqa: E402

SHIFT = (0.0, 15500.0, 11000.0)
# where the walk may end in the air: the ladders' openings in the railings of the Palace Core's two galleries
LADDERS = 6


def cabin(e, z):
    """a lift's cabin standing at this stop, its doors open: its floor and three walls"""
    t = e["TypeInfo"]
    x0, x1, y0, y1 = t["Min"]["X"], t["Max"]["X"], t["Min"]["Y"], t["Max"]["Y"]
    m = FIT.rot({"Z": math.sin(math.radians(e["Yaw"]) / 2), "W": math.cos(math.radians(e["Yaw"]) / 2)})
    for a0, a1, b0, b1, c0, c1 in ((x0, x1, y0, y1, -0.3, 0.0), (x0 - 0.1, x0, y0, y1, 0.0, 2.6), (x1, x1 + 0.1, y0, y1, 0.0, 2.6), (x0, x1, y1, y1 + 0.1, 0.0, 2.6)):
        x, y = FIT.local(e, (a0 + a1) / 2, (b0 + b1) / 2)
        yield (x, y, z + (c0 + c1) / 2), ((a1 - a0) / 2, (b1 - b0) / 2, (c1 - c0) / 2), m


def walk(projects, keep=None):
    """-> [(x, y, z, drop)] of the places to fall from, [(x, y, z)] of every square metre one can stand on, what the walk says"""
    C, h, M, _, _ = FIT.boxes(projects)
    extra, seeds = [], []
    for _, e, _, z in FIT.stops(projects):
        extra += list(cabin(e, z))
        t = e["TypeInfo"]
        seeds.append([*FIT.local(e, (t["Min"]["X"] + t["Max"]["X"]) / 2, 0.0), z + 0.05])
    C = np.concatenate([C, [q[0] for q in extra]])
    h = np.concatenate([h, [q[1] for q in extra]])
    M = np.concatenate([M, [q[2] for q in extra]])
    r = (np.abs(M) @ h[:, :, None])[:, :, 0]
    rows = np.c_[C, h, M.reshape(-1, 9), C - r, C + r].astype("<f8")
    tmp = tempfile.mkdtemp(prefix="walk_palace_")
    try:
        exe, a, b, out = (os.path.join(tmp, n) for n in ("walk_palace", "boxes", "seeds", "out"))
        cc = next(c for c in ("cc", "gcc", "clang") if shutil.which(c))
        subprocess.run([cc, "-O2", "-o", exe, os.path.join(HERE, "walk_palace.c"), "-lm"], check=True)
        open(a, "wb").write(struct.pack("<i", len(rows)) + rows.tobytes())
        open(b, "wb").write(struct.pack("<i", len(seeds)) + np.array(seeds, "<f8").tobytes())
        said = subprocess.run([exe, a, b, out], check=True, capture_output=True, text=True).stderr.strip()
        rows = [ln.split() for ln in open(out)]
        if keep:
            shutil.copy(out, keep)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return [tuple(map(float, r_[1:])) for r_ in rows if r_[0] == "F"], np.array([list(map(float, r_[1:])) for r_ in rows if r_[0] == "P"]), said


def groups(falls, near=0.5):
    """the places to fall from, one for each opening"""
    left, out = list(falls), []
    while left:
        g, todo = [], [left.pop()]
        while todo:
            p = todo.pop()
            g.append(p)
            n = [q for q in left if max(abs(a - b) for a, b in zip(p[:3], q[:3])) <= near]
            left = [q for q in left if q not in n]
            todo += n
        out.append(g)
    return out


def rooms(layout, P):
    """how many square metres of each of the layout's rooms the walk came to"""
    x, y, z = (P[:, k] - SHIFT[k] for k in range(3))
    n, size = collections.Counter(), collections.Counter()
    for s in layout["sectors"]:
        m = (z > s["z0"] - 0.3) & (z < s["z1"])
        if s["kind"] == "ring":
            turn = (np.degrees(np.arctan2(y + 5000, x + 15000)) - s["a0"]) % 360
            r = np.hypot(x + 15000, y + 5000)
            m &= (r > s["r0"]) & (r < s["r1"]) & (turn <= s["a1"] - s["a0"])
        elif s["kind"] == "box":
            m &= (x > s["x0"]) & (x < s["x1"]) & (y > s["y0"]) & (y < s["y1"])
        elif s["kind"] == "obox":
            a = math.radians(s["yaw"])
            dx, dy = x - s["x"], y - s["y"]
            m &= (abs(dx * math.cos(a) + dy * math.sin(a)) < s["hx"]) & (abs(-dx * math.sin(a) + dy * math.cos(a)) < s["hy"])
        else:
            m &= np.hypot(x - s["x"], y - s["y"]) < s["r"]
        n[s["name"]] += int(m.sum())
        size[s["name"]] += 1
    return n


def main():
    folder, layout = sys.argv[1:3]
    if not any(shutil.which(c) for c in ("cc", "gcc", "clang")):
        print("walk_palace: left out, there is no C compiler here")
        return 0
    projects = [(os.path.join(folder, f), json.loads(open(os.path.join(folder, f), "rb").read().decode("utf-8-sig"))) for f in sorted(os.listdir(folder)) if f.endswith(".ncwe")]
    falls, P, said = walk(projects, sys.argv[3] if len(sys.argv) > 3 else None)
    print(said)
    g, bad = groups(falls), 0
    core = [q for q in g if abs(q[0][2] - 15048.0) < 0.3 or abs(q[0][2] - 15054.0) < 0.3]
    rest = [q for q in g if q not in core]
    n = rooms(json.load(open(layout, encoding="utf-8")), P)
    none = [k for k, v in n.items() if v < 2 and k not in ("NCART car",)]           # (the car comes with its train)
    for what, ok, more in (
            ("a body walks out of every lift through the whole palace (%d m2) and finds no place to fall from" % len(P), len(P) > 300000 and not rest,
             [(tuple(round(v, 1) for v in q[0][:3]), "drop %.1f" % q[0][3], "%d cells" % len(q)) for q in rest[:6]]),
            ("but for the ladders' openings in the Palace Core's galleries (%d)" % len(core), len(core) == LADDERS, [q[0] for q in core]),
            ("and it comes to every one of the %d rooms" % len(n), not none, none[:8])):
        bad += not ok
        print("  %s  %s%s" % ("PASS" if ok else "FAIL", what, "" if ok else "  %s" % (more,)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
