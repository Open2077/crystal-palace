"""cut_order.py (r42): an order for the station hull's cut boxes that leaves the fewest vertices.

    python3 cut_order.py hullgeo.npz crystal_palace.ncwe [seconds]      -> ../data/r42_cut_order.json

The game takes at most 65,535 vertices in one part of a mesh, and every cut box splits the hull's triangles along its faces.
The boxes take away the same whatever their order, but the triangles they leave are split differently: with r42's 384 boxes in
the order the builds made them the hull's main part had 65,695 vertices (NCWE Studio's count: the export refuses it), and in
the order this found, with three boxes more, 64,287. build5.py puts the boxes in that order (build42_cut_order.py); a box the
file does not know goes last, where it is made. Run this again when the count comes near the limit, then count in Studio (its
own count comes out up to 3 % higher than the one here: it splits a few triangles more) and write that into the file ("studio").

hullgeo.npz: the hull's geometry (orbital_station_a.mesh, its level 0) read from one's own copy of the game: 0_positions
(n x 3, metres, z up) and 0_indices of its main part ("lambert1"). It is the game's: it is not in this repository.
Needs numpy and gcc.
"""
import ctypes
import hashlib
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def key(o):
    """A cut box by what it is (its middle, turn and size), not by its place in the list."""
    v = [o["Center"][k] for k in "XYZ"] + [o["Rotation"][k] for k in "XYZW"] + [o["HalfSize"][k] for k in "XYZ"]
    return hashlib.md5((",".join("%.4f" % (x + 0.0) for x in v)).encode()).hexdigest()[:12]


def rotation(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def hull_ops(project):
    for o in json.loads(open(project, "rb").read().decode("utf-8-sig"))["Changes"]["Added"].values():
        if o["Mesh"]["Path"].endswith("orbital_station_a.mesh") and o.get("MeshEdit"):
            return o["MeshEdit"]["Ops"]
    raise SystemExit("no cut hull in " + project)


class Counter:
    def __init__(self, geo, ops):
        so = os.path.join(tempfile.mkdtemp(), "cut_count.so")
        subprocess.check_call(["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-o", so, os.path.join(HERE, "cut_count.c"), "-lm"])
        self.lib = ctypes.CDLL(so)
        z = np.load(geo)
        p, i = z["0_positions"].astype(np.float64), z["0_indices"].reshape(-1, 3).astype(np.int32)
        self.v = np.ascontiguousarray(np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1))          # (the boxes' frame: y up)
        self.i = np.ascontiguousarray(i)
        self.lib.setup(self.v.ctypes.data_as(ctypes.c_void_p), len(self.v), self.i.ctypes.data_as(ctypes.c_void_p), len(self.i))
        self.f = np.ascontiguousarray(np.array([np.concatenate([[o["Center"][k] for k in "XYZ"],
                                                                 rotation([o["Rotation"][k] for k in "XYZW"]).ravel(),
                                                                 [o["HalfSize"][k] for k in "XYZ"]]) for o in ops]))
        self.out = np.zeros(2, np.int32)

    def __call__(self, order):
        od = np.ascontiguousarray(np.asarray(order, np.int32))
        self.lib.run(self.f.ctypes.data_as(ctypes.c_void_p), od.ctypes.data_as(ctypes.c_void_p), len(od),
                     self.out.ctypes.data_as(ctypes.c_void_p), None)
        return int(self.out[0]), int(self.out[1])


def main():
    geo, project = sys.argv[1], sys.argv[2]
    seconds = float(sys.argv[3]) if len(sys.argv) > 3 else 400.0
    ops = hull_ops(project)
    count, n = Counter(geo, ops), len(ops)
    size = count.f[:, 12:15]
    starts = [list(range(n)), list(np.argsort(-size.prod(1), kind="stable")), list(np.argsort(-size[:, 1], kind="stable"))]
    print("%d boxes: as listed %s, the largest first %s, the tallest first %s" % ((n,) + tuple(count(s) for s in starts)))
    rnd = random.Random(1)
    cur = min(starts, key=lambda s: count(s)[0])
    c = best = count(cur)[0]
    keep, t0, tries = list(cur), time.time(), 0
    while time.time() - t0 < seconds:                        # (annealing: one box, two boxes or a run of them moved)
        tries += 1
        heat = 12.0 * (1.0 - (time.time() - t0) / seconds) ** 2 + 0.01
        o, r = list(cur), rnd.random()
        if r < 0.6:
            x = o.pop(rnd.randrange(n))
            o.insert(rnd.randrange(n), x)
        elif r < 0.85:
            i, j = rnd.randrange(n), rnd.randrange(n)
            o[i], o[j] = o[j], o[i]
        else:
            k = rnd.randrange(2, 14)
            i = rnd.randrange(n - k)
            seg = o[i:i + k]
            del o[i:i + k]
            j = rnd.randrange(len(o) + 1)
            o[j:j] = seg if rnd.random() < 0.5 else seg[::-1]
        e = count(o)[0]
        if e <= c or rnd.random() < math.exp((c - e) / heat):
            cur, c = o, e
            if c < best:
                best, keep = c, list(cur)
    v, f = count(keep)
    print("%d tries: %d vertices, %d faces" % (tries, v, f))
    out = os.path.join(HERE, "..", "data", "r42_cut_order.json")
    json.dump({"boxes": n, "vertices": v, "faces": f, "studio": {"vertices": None, "faces": None, "date": None},
               "order": [key(ops[i]) for i in keep]}, open(out, "w"), indent=0)
    print(out)


if __name__ == "__main__":
    main()
