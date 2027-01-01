#!/usr/bin/env python3
"""measure_rocks.py (r44): where moss can sit on the Terrarium's rocks -> data/r44_moss.json.

    python3 measure_rocks.py <rocks.npz> <crystal_palace.ncwe> <crystal_palace.layout.json>

rocks.npz: the six rocks the Terrarium is built of, read out of YOUR game (the file is not in this repository): "<name>/P"
(n x 3 positions), "<name>/I" (m x 3 triangles). Every rock that stands in the Terrarium is looked at from above on a grid of 4
cm; where a top is flat enough, in the open air (no other rock in it or close over it) and over the water, a patch of moss gets a
middle, and in each of 12 directions how far it reaches and the rock's height on the way: numbers, nothing of the rocks' shapes.
models/m_moss.py makes the moss of them."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
C = (-15000.0, 10500.0)
NAMES = ("pond edge rock", "pond stone", "waterfall cliff rock", "waterfall base rock", "waterfall pool rock", "waterfall lip")
G = 0.04


def matrix(t):
    x, y, z, w = (t["Rotation"][k] for k in "XYZW")
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return R * np.array([t["Scale"][k] for k in "XYZ"]), np.array([t["Position"][k] for k in "XYZ"])


def seen(P, I):
    """a rock from above and from below: heights on the grid (nan: beside it), the grid's corner"""
    a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]
    size = np.maximum(np.maximum(np.abs(a - b)[:, :2].max(1), np.abs(b - c)[:, :2].max(1)), np.abs(c - a)[:, :2].max(1))
    lo = np.floor(P[:, :2].min(0) / G).astype(int) - 1
    n = np.ceil(P[:, :2].max(0) / G).astype(int) + 2 - lo
    top, low = np.full(n, -1e9), np.full(n, 1e9)
    for k in np.unique(np.ceil(size / G * 1.5).astype(int)):
        m = np.ceil(size / G * 1.5).astype(int) == k
        k = max(int(k), 1)
        u, v = np.meshgrid(np.arange(k + 1) / k, np.arange(k + 1) / k)
        ok = u + v <= 1.0 + 1e-9
        u, v = u[ok], v[ok]
        q = a[m][:, None] * (1 - u - v)[None, :, None] + b[m][:, None] * u[None, :, None] + c[m][:, None] * v[None, :, None]
        q = q.reshape(-1, 3)
        i, j = np.round(q[:, 0] / G).astype(int) - lo[0], np.round(q[:, 1] / G).astype(int) - lo[1]
        np.maximum.at(top, (i, j), q[:, 2])
        np.minimum.at(low, (i, j), q[:, 2])
    top[top < -1e8], low[low > 1e8] = np.nan, np.nan
    return top, low, lo


def main():
    Z, d, L = np.load(sys.argv[1]), json.loads(open(sys.argv[2], "rb").read().decode("utf-8-sig")), json.load(open(sys.argv[3]))
    floor = L["r23"]["wildlife"]["floor"] + L["shift"][2]
    rocks = []
    for o in d["Changes"]["Added"].values():
        if o.get("Name") in NAMES:
            p = o["Mesh"]["Path"].split("\\")[-1][:-5]
            R, t = matrix(o["Transform"])
            P = Z[p + "/P"].astype(float) @ R.T + t - (C[0], C[1], floor)
            rocks.append((o["Name"], seen(P, Z[p + "/I"])))
    rocks.sort(key=lambda r: (r[0], r[1][2].tolist()))
    rng, caps = np.random.default_rng(44), []

    def at(r, x, y, which=0):
        t, lo = r[1][which], r[1][2]
        i, j = np.round(np.asarray(x) / G).astype(int) - lo[0], np.round(np.asarray(y) / G).astype(int) - lo[1]
        ok = (i >= 0) & (j >= 0) & (i < t.shape[0]) & (j < t.shape[1])
        out = np.full(np.shape(x), np.nan)
        out[ok] = t[i[ok], j[ok]]
        return out

    def free(k, x, y, z):
        """open air over the point: in no other rock, none close over it"""
        for n, r in enumerate(rocks):
            if n == k:
                continue
            a, b = at(r, x, y, 0), at(r, x, y, 1)
            if np.any((z < a + 0.02) & (z > b - 0.75)):
                return False
        return True
    for k, r in enumerate(rocks):
        top, _, lo = r[1]
        sx, sy = np.gradient(top, G)
        slope = np.hypot(sx, sy)
        cliff = "cliff" in r[0] or "base" in r[0] or "lip" in r[0]
        cand = np.argwhere((slope < 0.85) & (top > 0.02))
        mine = []
        rng.shuffle(cand)
        area = len(cand) * G * G
        want, have = (0.62 if not cliff else 0.5) * area, 0.0
        for i, j in cand[:400]:
            if have >= want or len(mine) >= (5 if not cliff else 9):
                break
            x, y, z = (i + lo[0]) * G, (j + lo[1]) * G, float(top[i, j])
            far = float(rng.uniform(0.26, 0.62) if not cliff else rng.uniform(0.35, 0.95))
            if any(math.hypot(x - a, y - b) < 0.62 * (far + c) and abs(z - h) < 1.2 for a, b, c, h in mine):
                continue
            if not free(k, np.array([x]), np.array([y]), z):
                continue
            rim = []
            for a in range(12):
                ph, last, reach = 2 * math.pi * a / 12, z, 0.0
                end = far * float(rng.uniform(0.72, 1.12))
                s = np.arange(1, int(end / G) + 1) * G
                h = at(r, x + s * math.cos(ph), y + s * math.sin(ph))
                for q, v in zip(s, h):
                    if not v == v or last - v > 1.5 * G or v - last > 1.2 * G or v < -0.03 or not free(k, np.array([x + q * math.cos(ph)]), np.array([y + q * math.sin(ph)]), v):
                        break
                    last, reach = v, q
                hs = [float(at(r, np.array([x + reach * f * math.cos(ph)]), np.array([y + reach * f * math.sin(ph)]))[0]) for f in (0.45, 0.80, 1.0)]
                rim.append([round(reach, 3)] + [round(v if v == v else z, 3) for v in hs])
            m = np.mean([q[0] for q in rim])
            if m < 0.17 or min(q[0] for q in rim) < 0.06:
                continue
            mine.append((x, y, m, z))
            have += math.pi * m * m
            caps.append({"on": r[0], "x": round(x, 3), "y": round(y, 3), "z": round(z, 3), "thick": round(float(rng.uniform(0.045, 0.095)), 3), "rim": rim})
    out = {"_note": "written by measure_rocks.py: places for moss on the Terrarium's rocks (metres from the station's axis, heights over the Terrarium's floor)", "caps": caps}
    f = os.path.join(HERE, "data", "r44_moss.json")
    json.dump(out, open(f, "w"), separators=(",", ":"))
    import collections
    print("rocks %d, patches of moss %d" % (len(rocks), len(caps)), dict(collections.Counter(c["on"] for c in caps)), "%.0f kB" % (os.path.getsize(f) / 1e3))


if __name__ == "__main__":
    main()
