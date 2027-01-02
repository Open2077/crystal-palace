#!/usr/bin/env python3
"""walkmap_test.py (r45): does the walking map (world/walkmap, generator/walkmap) lie where people walk, and is it this world's map?

    python3 walkmap_test.py <folder with the .ncwe projects> <layout.json> <what walk_palace.py kept> [<pictures go here>]

The map says where the game's people can go. The walk (walk_palace.py) says where a body can stand: it came out of every lift on its own feet, through the
same collision but by other code. So the two are held against each other: under every floor the map, no map where nobody gets to, and from a level's lift a
way on the map into the level's rooms."""
import collections
import hashlib
import json
import os
import sys
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "generator", "walkmap"), os.path.join(HERE, "..", "generator")]
import build44_fit as FIT  # noqa: E402
import walk_palace  # noqa: E402
import walkmap  # noqa: E402

MAP = os.path.join(HERE, "..", "world", "walkmap")


class Map:
    def __init__(self, path):
        d = np.load(path)
        self.v, self.t, self.tile, self.key = d["v"].astype(float), d["t"], d["tile"], d["key"]
        self.world, self.archive, self.sectors = str(d["world"]), str(d["archive"]), d["sectors"]
        self.p = self.v[self.t[:, :3]]                                       # [triangle][corner][x y z]
        a, b, c = self.p[:, 0], self.p[:, 1], self.p[:, 2]
        self.area = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])) / 2
        self.low, self.high = self.p.min(1), self.p.max(1)
        self.grid = collections.defaultdict(list)
        g0, g1 = ((self.low[:, :2] - 0.5) // 4).astype(int), ((self.high[:, :2] + 0.5) // 4).astype(int)
        for i in range(len(self.t)):
            for x in range(g0[i, 0], g1[i, 0] + 1):
                for y in range(g0[i, 1], g1[i, 1] + 1):
                    self.grid[x, y].append(i)
        self.grid = {k: np.array(v) for k, v in self.grid.items()}

    def pieces(self):
        """-> which piece every triangle belongs to (one can go from any place of a piece to any other), links that do not lead back"""
        up, n, bad = np.arange(len(self.t)), len(self.t), 0

        def root(i):
            while up[i] != i:
                up[i] = up[up[i]]
                i = up[i]
            return i
        first = np.searchsorted(self.tile, np.arange(len(self.key)))
        rim = collections.defaultdict(list)
        for i in range(n):
            for k in range(3):
                q = self.t[i, 3 + k]
                if q == 0:
                    continue
                if q < 0x8000:                                               # a neighbour in the same square
                    j = first[self.tile[i]] + q - 1
                    bad += self.tile[j] != self.tile[i] or (i - first[self.tile[i]] + 1) not in self.t[j, 3:]
                    a, b = root(i), root(j)
                    up[max(a, b)] = min(a, b)
                    continue
                a, b = self.v[self.t[i, k]], self.v[self.t[i, (k + 1) % 3]]  # an edge on the square's rim: what lies on the other side
                up_ = abs(a[0] - b[0]) < abs(a[1] - b[1])
                lo, hi = sorted((a[1], b[1]) if up_ else (a[0], b[0]))
                rim[up_, round((a[0] if up_ else a[1]) * 10)].append((lo, hi, (a[2] + b[2]) / 2, i))
        for edges in rim.values():
            edges.sort()
            for x, e in enumerate(edges):
                for f in edges[x + 1:]:
                    if f[0] >= e[1] - 0.01:
                        break
                    if self.tile[e[3]] != self.tile[f[3]] and abs(e[2] - f[2]) <= 0.6:
                        a, b = root(e[3]), root(f[3])
                        up[max(a, b)] = min(a, b)
        return np.array([root(i) for i in range(n)]), bad

    def under(self, P, near=0.45, tall=0.5):
        """-> for every place the triangle it stands on (or next to), -1: none"""
        out = np.full(len(P), -1)
        for k, p in enumerate(P):
            i = self.grid.get((int(p[0] // 4), int(p[1] // 4)))
            if i is None:
                continue
            i = i[(self.low[i, 2] - tall < p[2]) & (self.high[i, 2] + tall > p[2])]
            if not len(i):
                continue
            q, best = self.p[i][:, :, :2] - p[:2], np.full(len(i), 9.0)
            r = np.roll(q, -1, 1)
            s = q[:, :, 0] * r[:, :, 1] - q[:, :, 1] * r[:, :, 0]
            best[(s >= 0).all(1) | (s <= 0).all(1)] = 0
            e = r - q
            t = np.clip(-(q * e).sum(2) / np.maximum((e * e).sum(2), 1e-9), 0, 1)
            best = np.minimum(best, np.hypot(*np.moveaxis(q + e * t[:, :, None], 2, 0)).min(1))
            if best.min() < near:
                out[k] = i[best.argmin()]
        return out


def cabins(projects, P):
    """which places of the walk are the floor of a lift's cabin: it moves, no map can be there"""
    inside = np.zeros(len(P), bool)
    for _, e, _, z in FIT.stops(projects):
        t = e["TypeInfo"]
        o, u, v = (np.array(FIT.local(e, *q)) for q in ((0, 0), (1, 0), (0, 1)))
        d = P[:, :2] - o
        x, y = d @ (u - o), d @ (v - o)
        inside |= (abs(P[:, 2] - z) < 0.5) & (x > t["Min"]["X"] - 0.1) & (x < t["Max"]["X"] + 0.1) & (y > t["Min"]["Y"] - 0.3) & (y < t["Max"]["Y"] + 0.1)
    return inside


def main():
    folder, layout_path, kept = sys.argv[1:4]
    paths = sorted(os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".ncwe"))
    projects = [(p, json.loads(open(p, "rb").read().decode("utf-8-sig"))) for p in paths]
    bad = 0

    def check(what, ok, more=""):
        nonlocal bad
        bad += not ok
        print("  %s  %s%s" % ("PASS" if ok else "FAIL", what, "" if ok else "  %s" % (more,)))
    m = Map(os.path.join(MAP, "tiles.npz"))
    archive = open(os.path.join(MAP, walkmap.NAME + ".archive"), "rb").read()
    check("the walking map is this world's: worked out from these very collisions, and the archive beside it is the map checked here",
          m.world == walkmap.fingerprint(projects) and m.archive == hashlib.sha256(archive).hexdigest(), "run generator/walkmap/walkmap.py again")
    block = json.load(open(os.path.join(MAP, walkmap.NAME + ".archive.xl")))["streaming"]["blocks"]
    check("the game's loader is told its streaming block", block == ["ncwe\\%s\\world.streamingblock" % walkmap.PROJECT.replace("-", "")], block)
    package = os.path.join(HERE, "..", "resources", "crystal_palace_world", "dist", "crystal-palace-world.zip")
    if os.path.exists(package):
        with zipfile.ZipFile(package) as z:
            inside = [n for n in z.namelist() if walkmap.NAME + ".archive" in n and z.read(n) == open(os.path.join(MAP, os.path.basename(n)), "rb").read()]
        check("the world's package carries it", len(inside) == 2, inside)
    P = np.array([list(map(float, r.split()[1:])) for r in open(kept) if r.startswith("P")])
    P = P[~cabins(projects, P)]
    rng = np.random.default_rng(45)
    levels, share, whole = [(low, high) for low, high, *_ in walkmap.levels(P)], [], 0.0
    for low, high in levels:
        here = P[(P[:, 2] > low) & (P[:, 2] < high)]
        some = here if len(here) <= 4000 else here[rng.choice(len(here), 4000, replace=False)]
        on = m.under(some) >= 0
        share.append((round(float(low) + 0.6, 1), round(float(on.mean()), 3), [[round(float(v), 1) for v in q] for q in some[~on][:3]]))
        whole += on.mean() * len(here)
    check("under what one walks on lies the map: %.1f %% of the %d m2, on each of the %d levels more than 85 %% (the rest: what one can climb on)" % (whole / len(P) * 100, len(P), len(levels)),
          whole > 0.99 * len(P) and min(s[1] for s in share) > 0.85, [s for s in share if s[1] <= 0.85])
    if "-v" in sys.argv:
        print(*share, sep="\n")
    # and the other way round: the middle of every triangle has a place of the walk close by
    size = 1.5
    have = {tuple(q) for q in np.round(P / [size, size, 1.0]).astype(int)}
    near = [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)]
    mid = np.round(m.p.mean(1) / [size, size, 1.0]).astype(int)
    off = np.array([not any((a + x, b + y, c + z) in have for x, y, z in near) for a, b, c in mid])
    check("no map where nobody gets to (%.2f %% of its %d m2 away from the walk)" % (m.area[off].sum() / m.area.sum() * 100, m.area.sum()), m.area[off].sum() < 0.01 * m.area.sum())
    piece, wrong = m.pieces()
    check("every link between two triangles leads back", wrong == 0, wrong)
    big = collections.Counter()
    for r, a in zip(piece, m.area):
        big[r] += a
    check("no scraps: each of the %d pieces is larger than %g m2" % (len(big), walkmap.LEAST), min(big.values()) > walkmap.LEAST * 0.99, min(big.values()))
    # the rooms: one can go into each of them on the map, and from the lift of its level
    layout = json.load(open(layout_path, encoding="utf-8"))
    lifts = set()
    for _, e, _, z in FIT.stops(projects):
        t = e["TypeInfo"]
        x0, x1, y0 = t["Min"]["X"], t["Max"]["X"], t["Min"]["Y"]
        ahead = np.array([[*FIT.local(e, (x0 + x1) / 2, y0 - d), z + 0.05] for d in (0.8, 1.2, 1.6, 2.0, 2.6)])
        got = m.under(ahead)
        if (got >= 0).any():
            lifts.add(piece[got[got >= 0][0]])
        else:
            check("before the lift %s at %.1f lies the map" % (e.get("Name"), z), False, [round(float(v), 1) for v in ahead[0]])
    check("from the map's pieces at the %d landings one gets to %.1f %% of the map" % (len(lifts), sum(big[r] for r in lifts) / m.area.sum() * 100), sum(big[r] for r in lifts) > 0.97 * m.area.sum(),
          [(round(a), [round(float(v)) for v in m.p[piece == r].reshape(-1, 3).mean(0)]) for r, a in big.most_common() if r not in lifts][:12])
    Q = P[rng.choice(len(P), min(len(P), 200000), replace=False)]
    i = m.under(Q)
    all_, mapped = walk_palace.rooms(layout, Q), walk_palace.rooms(layout, Q[i >= 0])
    reach = walk_palace.rooms(layout, Q[(i >= 0) & np.isin(piece[np.maximum(i, 0)], list(lifts))])
    poor = [(k, mapped[k], n) for k, n in all_.items() if n >= 8 and mapped[k] < 0.75 * n]
    check("the map goes into every one of the %d rooms the walk comes to" % sum(n >= 8 for n in all_.values()), not poor, poor[:12])
    shut = [(k, reach[k], n) for k, n in all_.items() if n >= 8 and reach[k] < 0.6 * n]
    check("and from a lift's door there is a way to them on the map", not shut, shut[:20])
    if len(sys.argv) > 4 and sys.argv[4] != "-v":
        picture(m, piece, big, lifts, levels, sys.argv[4])
    return 1 if bad else 0


def picture(m, piece, big, lifts, levels, folder):
    """the levels from above, each piece in a colour of its own (grey: no way there from a lift)"""
    from PIL import Image, ImageDraw
    os.makedirs(folder, exist_ok=True)
    tone = ["#3fa7d6", "#59cd90", "#fac05e", "#ee6352", "#b388eb", "#f79d84", "#2ec4b6", "#ff9f1c", "#8ac926", "#ff595e"]
    place = {r: k for k, (r, _) in enumerate(big.most_common())}
    for low, high in levels:
        i = np.where((m.low[:, 2] > low - 0.1) & (m.high[:, 2] < high + 0.1))[0]
        if not len(i):
            continue
        q = m.p[i]
        x0, y0, x1, y1 = q[:, :, 0].min() - 3, q[:, :, 1].min() - 3, q[:, :, 0].max() + 3, q[:, :, 1].max() + 3
        s = 1800 / max(x1 - x0, y1 - y0)
        im = Image.new("RGB", (int((x1 - x0) * s), int((y1 - y0) * s)), "#14161a")
        d = ImageDraw.Draw(im)
        for k, tri in zip(i, q):
            r = piece[k]
            d.polygon([((x - x0) * s, (y1 - y) * s) for x, y, _ in tri], fill=tone[place[r] % len(tone)] if r in lifts else "#8a8a8a", outline="#14161a")
        im.save(os.path.join(folder, "level_%05.0f.png" % (low + 0.6)))


if __name__ == "__main__":
    sys.exit(main())
