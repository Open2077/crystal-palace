"""m_moss (r44): sphagnum moss all round the Terrarium.

The server owner (2026-12-31): "add moss all around the terrarium to". Until now the jungle stood on a flat black floor before
a flat grey wall, 200 m long and 22 m high. Now:

  ground   one model a bay (18): a carpet with hummocks on every piece of the gardens' floor, its rim over the walk's boards and
           down into the ponds, cushions in four colours, moss on the tops of the banks' rocks; thin where the animals go, so
           that nobody's snake drowns in it
  wall     the outer wall and the end wall towards the Snow Realm as a living wall: fields of cushions in dark steel frames with
           a warm line of light, two troughs a bay for ferns; the grilles, the speakers and the signs keep their places

The mosses are the game's own pictures by their paths (the moss of its corporate terrariums), tinted: green, deep green, gold and
the rust red sphagnum turns in the sun. The shapes are ours; the tops of the rocks are heights measured on the built world
(data/r44_moss.json, generator/measure_rocks.py).

Frames: a wall bay's origin is the foot of its middle on the wall's front plane, x along the wall, y into the room, z up. A
ground bay's origin is on the floor in the walk's middle (r 424.5), x along the ring, y towards the axis, z up."""
import math
import os
import sys

import numpy as np

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")]
import ncwe_package as K  # noqa: E402
import wear  # noqa: E402
from meshkit import Material, Mesh  # noqa: E402

T0, T1, BAYS, DT, WALK = -30.0, -3.0, 18, 1.5, 424.5        # the Terrarium: degrees, its bays, the walk's middle
BANDS = ((412.0, 416.5), (416.5, 421.5), (421.5, 427.5), (427.5, 432.5), (432.5, 437.0))
WALL_R, HALF, HEIGHT = 436.963, 5.719, 22.0                 # the outer wall's front plane from the axis, half a bay, its height
TILE = 1.35                                                 # metres one tile of the moss pictures covers
_M = "base\\environment\\vegetation\\furniture\\moss\\textures\\moss_bottom_plane_"
_P = wear.G + "ground\\soil_peat\\soil_peat_coarse_01_100_"


def _moss(pic, tint, rough=0.93, strength=1.35):
    return K.material("", "Instance", color=(0.10, 0.17, 0.02), rough=rough, metal=0.0, base="engine\\materials\\metal_base.remt", params=[
        ("BaseColor", "Resource", _M + pic + "color.xbm"), ("BaseColorScale", "Vector", (*tint, 1.0)), ("Metalness", "Resource", wear.BLACK), ("MetalnessScale", "Float", 0.0),
        ("Roughness", "Resource", wear.WHITE), ("RoughnessScale", "Float", rough), ("RoughnessBias", "Float", 0.0), ("Normal", "Resource", _M + pic + "normal.xbm"), ("NormalStrength", "Float", strength)])


# slot: (the game's picture, its tint). The pictures' averages are (84, 115, 12) and (80, 107, 25) of 255
MOSS = {"moss_green": ("2_", (1.02, 1.06, 2.2)), "moss_deep": ("", (0.72, 0.88, 1.1)), "moss_gold": ("2_", (1.62, 1.34, 5.0)), "moss_rust": ("2_", (1.95, 0.54, 4.2))}
SLOTS = {k: ("record", _moss(*v), None) for k, v in MOSS.items()}
SLOTS["peat"] = ("record", K.material("", "Instance", color=(0.05, 0.035, 0.02), rough=0.9, metal=0.0, base="engine\\materials\\metal_base.remt", params=[
    ("BaseColor", "Resource", _P + "d.xbm"), ("BaseColorScale", "Vector", (0.36, 0.29, 0.22, 1.0)), ("Metalness", "Resource", wear.BLACK), ("MetalnessScale", "Float", 0.0),
    ("Roughness", "Resource", _P + "r.xbm"), ("RoughnessScale", "Float", 1.0), ("RoughnessBias", "Float", 0.15), ("Normal", "Resource", _P + "n.xbm"), ("NormalStrength", "Float", 1.2)]), None)
SLOTS["steel"] = ("metal_rolled", (0.045, 0.044, 0.046), 0.40, 0.92)
SLOTS["sign_steel"] = ("metal_rolled", (0.020, 0.021, 0.023), 0.46, 0.85)
SLOTS["led"] = ("glow", (255, 206, 138), 3.0)


# ------------------------------------------------------------------------------------------------ noise, small helpers
def _hash(i, j, s):
    h = (np.asarray(i, np.int64) * 374761393 + np.asarray(j, np.int64) * 668265263 + s * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / 16777215.0


def noise(x, y, cell, seed=0):
    """smooth noise, 0..1, one hill a cell (metres)"""
    x, y = np.asarray(x, float) / cell + 1000.0, np.asarray(y, float) / cell + 1000.0
    i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (_hash(i, j, seed) * (1 - u) + _hash(i + 1, j, seed) * u) * (1 - v) + (_hash(i, j + 1, seed) * (1 - u) + _hash(i + 1, j + 1, seed) * u) * v


def step(a, b, v):
    t = np.clip((np.asarray(v, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ring(th, r):
    t = np.radians(th)
    return r * np.cos(t), r * np.sin(t)


def tone(x, y, rnd, seed=0):
    """which moss grows here: patches of some metres, the rust in clusters of its own, a stray cushion now and then"""
    if float(noise(x, y, 5.5, 91 + seed)) + 0.22 * (rnd[0] - 0.5) > 0.715:
        return "moss_rust"
    v = 0.72 * float(noise(x, y, 4.2, 17 + seed)) + 0.28 * rnd[1]
    return "moss_deep" if v < 0.345 else "moss_gold" if v > 0.655 else "moss_green"


class Rng:
    def __init__(self, seed):
        self.g = np.random.default_rng(seed)

    def __call__(self, a=0.0, b=1.0):
        return float(self.g.uniform(a, b))

    def many(self, n, a=0.0, b=1.0):
        return self.g.uniform(a, b, n)


def spread(X, Y, R, apart, fill):
    """of many throws those that keep `apart` (one for each) of their radii between them, until they cover `fill` square metres"""
    cells, out, have = {}, [], 0.0
    for x, y, r, p in zip(X.tolist(), Y.tolist(), R.tolist(), apart.tolist()):
        i, j = int(x // 2.2), int(y // 2.2)
        if any((x - a) ** 2 + (y - b) ** 2 < (max(p, q) * (r + c)) ** 2 for di in (-1, 0, 1) for dj in (-1, 0, 1) for a, b, c, q in cells.get((i + di, j + dj), ())):
            continue
        cells.setdefault((i, j), []).append((x, y, r, p))
        out.append((x, y, r))
        have += math.pi * r * r
        if have >= fill:
            break
    return out


def crowd(x, y, seed):
    """where cushions stand packed (1) and where the carpet lies open (0): moss grows in colonies"""
    return step(0.40, 0.56, 0.75 * noise(x, y, 3.1, 61 + seed) + 0.25 * noise(x, y, 1.1, 62 + seed))


def sizes(rng, n, crowded, lo, hi):
    """some small cushions, more middling ones, a few wide ones; small at a colony's rim, none out in the open (0)"""
    q = rng.many(n)
    d = hi - lo
    R = np.where(q < 0.34, rng.many(n, lo, lo + 0.2 * d), np.where(q < 0.80, rng.many(n, lo + 0.2 * d, lo + 0.55 * d), rng.many(n, lo + 0.55 * d, hi)))
    return np.where(crowded < 0.10, 0.0, np.minimum(R, lo + d * (0.12 + 0.9 * crowded)))


def between(rng, X, Y, crowded, gap, most, colony=0.45):
    """places for the game's tufts of moss: in the open carpet between the colonies, `gap` metres apart"""
    out = []
    for x, y, c in zip(X.tolist(), Y.tolist(), crowded.tolist()):
        if c < colony and all((x - a) ** 2 + (y - b) ** 2 > gap * gap for a, b in out):
            out.append((x, y))
            if len(out) >= most:
                break
    return out


def cushion(R, h, rng, sink=0.05, near=1):
    """a cushion of moss in its own plane (x, y, out): (points, triangles, uv in metres along its skin); near: how closely it is
    looked at (0 high up on a wall, 1 across the garden, 2 from the walk's edge)"""
    k = 0 if R < 0.24 else 1 if R < 0.5 else 2
    rings, seg = (((2, 7), (2, 8), (3, 10)), ((2, 8), (3, 10), (3, 13)), ((3, 12), (3, 15), (4, 17)))[near][k]
    a2, a3, a5 = rng(0.05, 0.21), rng(0.04, 0.15), rng(0.0, 0.08)
    p2, p3, p5, turn = rng(0, 6.283), rng(0, 6.283), rng(0, 6.283), rng(0, 6.283)
    ph = 2 * np.pi * (np.arange(seg) + rng(0, 1)) / seg
    edge = R * (1 + a2 * np.cos(2 * ph + p2) + a3 * np.cos(3 * ph + p3) + a5 * np.cos(5 * ph + p5))
    rho = {2: (0.64, 1.0), 3: (0.46, 0.80, 1.0), 4: (0.34, 0.62, 0.86, 1.0)}[rings]
    tilt, td = rng(0.0, 0.25) * h, rng(0, 6.283)
    P, U = [(0.0, 0.0, h)], [(0.0, 0.0)]
    arc, last = np.zeros(seg), np.c_[np.zeros(seg), np.full(seg, h)]
    for q in rho:
        z = np.full(seg, -sink) if q == 1.0 else h * (1 - q ** 2.1) ** 0.86 * (1 + 0.26 * (noise(edge * q * np.cos(ph) + p2 * 9, edge * q * np.sin(ph) + p3 * 9, 0.23, 5) - 0.5) * 2)
        z = z + (0.0 if q == 1.0 else q * tilt * np.cos(ph - td))
        now = np.c_[edge * q, z]
        arc = arc + np.linalg.norm(now - last, axis=1)
        last = now
        P += [(edge[i] * q * math.cos(ph[i]), edge[i] * q * math.sin(ph[i]), z[i]) for i in range(seg)]
        U += [(arc[i] * math.cos(ph[i] + turn), -arc[i] * math.sin(ph[i] + turn)) for i in range(seg)]
    T = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
    for k in range(rings - 1):
        a, b = 1 + k * seg, 1 + (k + 1) * seg
        for i in range(seg):
            j = (i + 1) % seg
            T += [(a + i, b + i, b + j), (a + i, b + j, a + j)]
    return np.array(P), np.array(T), np.array(U) + (rng(0, 1) * TILE, rng(0, 1) * TILE)


def put_cushion(m, slot, at, frame, R, h, rng, sink=0.05, near=1):
    """frame: rows x, y, out"""
    P, T, U = cushion(R, h, rng, sink, near)
    m.add_smooth(Material(slot, (0.1, 0.17, 0.02)), np.asarray(at) + P @ np.asarray(frame), T, U / TILE)


def sheet(m, slot, X, Y, Z, keep, normals, place, uv0=(0.0, 0.0), tile=TILE, right=1.0):
    """a grid (rows, columns) of ground: X, Y along it, Z off it; place((n, 3) points or directions, direction?) -> the model's;
    right: -1 where X runs to the left of whoever looks at it"""
    nr, nc = X.shape
    id_ = np.arange(nr * nc).reshape(nr, nc)
    a, b, c, d = id_[:-1, :-1][keep], id_[:-1, 1:][keep], id_[1:, 1:][keep], id_[1:, :-1][keep]
    T = np.concatenate([np.c_[a, b, c], np.c_[a, c, d]])
    if not len(T):
        return
    used, inv = np.unique(T, return_inverse=True)
    P = np.c_[X.ravel(), Y.ravel(), Z.ravel()][used]
    U = np.c_[right * (P[:, 0] - uv0[0]), -(P[:, 1] - uv0[1])] / tile
    U = U - np.round(U.mean(0))                             # (whole tiles off: the same picture, and numbers a game's mesh can hold)
    m.add(Material(slot, (0.1, 0.17, 0.02)), place(P, False), place(normals.reshape(-1, 3)[used], True), inv.reshape(-1, 3), U)


def slab(m, slot, x0, x1, y0, y1, z0, z1, skip=""):
    """a box; skip: its faces nobody sees, of xXyYzZ (small: the low side)"""
    c = Material(slot, (0.05, 0.05, 0.05))
    for f, n, q in (("x", (-1, 0, 0), ((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1))), ("X", (1, 0, 0), ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))),
                    ("y", (0, -1, 0), ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))), ("Y", (0, 1, 0), ((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1))),
                    ("z", (0, 0, -1), ((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0))), ("Z", (0, 0, 1), ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)))):
        if f not in skip:
            m.add(c, q, [n] * 4, [[0, 1, 2], [0, 2, 3]])


# ------------------------------------------------------------------------------------------------ the living wall
def _edge(x, z, region, holes):
    """how far a point of the field is from its frame or a hole's (metres, negative: in a hole)"""
    d = np.minimum(np.minimum(x - region[0], region[1] - x), np.minimum(z - region[2], region[3] - z))
    for a, b, c, e in holes:
        dx, dz = np.maximum(np.maximum(a - x, x - b), 0), np.maximum(np.maximum(c - z, z - e), 0)
        out = np.hypot(dx, dz)
        d = np.minimum(d, np.where(out > 0, out, -np.minimum(np.minimum(x - a, b - x), np.minimum(z - c, e - z))))
    return d


def field(m, region, rng, seed, holes=(), size=(0.18, 0.80), cover=0.62, low=(), grid=0.5, deep=0.21, tufts=(1.25, 14, 0.75, 1.15)):
    """moss in a frame: region x0, x1, z0, z1 on the wall; holes: what stays free; low: where it stays flat (speakers);
    tufts: metres between the game's tufts, how many at most, their sizes -> where they go: (x, off the wall, z, size)"""
    x0, x1, z0, z1 = region
    gx, gz = np.linspace(x0, x1, max(2, int(round((x1 - x0) / grid)) + 1)), np.linspace(z0, z1, max(2, int(round((z1 - z0) / grid)) + 1))
    for a, b, c, e in holes:                                # (the holes' edges are lines of the grid)
        for g, v in ((0, a), (0, b), (1, c), (1, e)):
            if g == 0 and x0 < v < x1:
                gx = np.unique(np.append(gx[np.abs(gx - v) > 0.12], v))
            if g == 1 and z0 < v < z1:
                gz = np.unique(np.append(gz[np.abs(gz - v) > 0.12], v))
    gx, gz = np.unique(np.r_[x0, gx, x1]), np.unique(np.r_[z0, gz, z1])

    def rise(x, z):
        return 0.012 + step(0.0, 0.4, _edge(x, z, region, holes)) * (0.022 + 0.03 * noise(x, z, 1.5, seed) + 0.03 * noise(x, z, 0.6, seed + 1) + 0.055 * crowd(x, z, seed))
    X, Z = np.meshgrid(gx, gz)
    Y = rise(X, Z)
    e = 0.05
    nx, nz = -(rise(X + e, Z) - rise(X - e, Z)) / (2 * e), -(rise(X, Z + e) - rise(X, Z - e)) / (2 * e)
    N = np.stack([nx, nz, np.ones_like(nx)], -1)
    cx, cz = (X[:-1, :-1] + X[1:, 1:]) / 2, (Z[:-1, :-1] + Z[1:, 1:]) / 2
    keep = _edge(cx, cz, region, holes) > 0
    # (whoever looks at the wall has x running to the left: the grid is turned round)
    sheet(m, "moss_deep", X[:, ::-1], Z[:, ::-1], Y[:, ::-1], keep[:, ::-1], N[:, ::-1], lambda p, d: np.c_[p[:, 0], p[:, 2], p[:, 1]], right=-1.0)
    area = (x1 - x0) * (z1 - z0) - sum(max(0, min(x1, b) - max(x0, a)) * max(0, min(z1, e_) - max(z0, c)) for a, b, c, e_ in holes)
    frame = np.array([(-1.0, 0, 0), (0, 0, 1.0), (0, 1.0, 0)])                # right-handed: -x, z, out
    n = int(60 * area)
    x, z = rng.many(n, x0, x1), rng.many(n, z0, z1)
    c_ = crowd(x, z, seed)
    R = sizes(rng, n, c_, *size)
    good = (_edge(x, z, region, holes) > 0.72 * R) & (R > 0)
    for X_, Z_, R in spread(x[good], z[good], R[good], (1.10 - 0.44 * c_)[good], cover * area):
        h = min(deep, 0.03 + R * rng(0.24, 0.40))
        for a, b, c, e_ in low:
            if a - R < X_ < b + R and c - R < Z_ < e_ + R:
                h = min(h, 0.07)
        put_cushion(m, tone(X_, Z_, (rng(), rng()), seed), (X_, 0.015 + 0.055 * float(crowd(X_, Z_, seed)), Z_), frame, R, h, rng, sink=0.08, near=2 if Z_ < 2.9 else 1 if Z_ < 6.7 else 0)
    s = rng.many(n, tufts[2], tufts[3])
    good = (_edge(x, z, region, holes) > 0.88 * s) & np.all([(x < a - 0.6) | (x > b + 0.6) | (z < c - 0.6) | (z > e_ + 0.6) for a, b, c, e_ in low] or [np.ones(n, bool)], 0)
    return [(a, float(rise(a, b)) - 0.02, b, rng(tufts[2], tufts[3])) for a, b in between(rng, x[good], z[good], c_[good], tufts[0], tufts[1])]


def trough(m, x0, x1, z, rng, seed, depth=0.52):
    """a planter across the field: dark steel, a warm line under its lip, moss over the brim -> where its ferns stand"""
    slab(m, "steel", x0, x1, 0.0, depth, z, z + 0.34, skip="yxX")
    slab(m, "peat", x0 + 0.03, x1 - 0.03, 0.0, depth - 0.03, z + 0.34, z + 0.345, skip="xXyYz")
    slab(m, "led", x0 + 0.12, x1 - 0.12, depth - 0.11, depth - 0.06, z - 0.012, z, skip="Z")
    up = np.eye(3)
    x = x0 + 0.15
    while x < x1 - 0.1:
        R = rng(0.20, 0.36)
        x += R * 0.8
        put_cushion(m, tone(x, z, (rng(), rng()), seed), (min(x, x1 - 0.2), depth - rng(0.10, 0.20), z + 0.33), up, R, R * rng(0.45, 0.62), rng, sink=0.11)
        x += R * 0.75
    return [(x0 + (i + rng(0.3, 0.7)) * (x1 - x0) / 5, rng(0.16, 0.30), z + 0.34) for i in range(5)]


def rib(m, x, z0, z1, w=0.32, d=0.30, skip="yzZ"):
    """a steel rib over the joint of two bays, its line of light set in"""
    g = 0.035
    slab(m, "steel", x - w / 2, x - g, 0.0, d, z0, z1, skip="y")
    slab(m, "steel", x + g, x + w / 2, 0.0, d, z0, z1, skip="y")
    slab(m, "led", x - g, x + g, 0.0, d - 0.03, z0 + 0.02, z1 - 0.02, skip="yxXzZ")


def niche(m, r, d=0.15, w=0.05):
    """a steel frame round a hole of the field"""
    a, b, c, e = r
    slab(m, "steel", a, b, 0.0, d, c, c + w, skip="y")
    slab(m, "steel", a, b, 0.0, d, e - w, e, skip="y")
    slab(m, "steel", a, a + w, 0.0, d, c + w, e - w, skip="yzZ")
    slab(m, "steel", b - w, b, 0.0, d, c + w, e - w, skip="yzZ")


Z_LOW, Z_T1, Z_T2, Z_TOP = 0.62, 6.60, 14.10, 21.72         # the lower frame, the two troughs, the upper frame
SIGN = (8.45, 10.50)                                        # the room's name hangs here


def bars(m, x0, x1, top=True, bottom=True):
    if bottom:
        slab(m, "steel", x0, x1, 0.0, 0.14, Z_LOW - 0.10, Z_LOW, skip="y")
    if top:
        slab(m, "steel", x0, x1, 0.0, 0.22, Z_TOP, Z_TOP + 0.26, skip="yZ")
        slab(m, "led", x0 + 0.1, x1 - 0.1, 0.13, 0.17, Z_TOP - 0.012, Z_TOP, skip="Z")


def wall_low(k, holes, low, joint=True, wild=False):
    """the lower field of bay k with its rib at the left, its trough on top -> (the model, the ferns' feet)"""
    rng, m = Rng(4400 + k), Mesh("cp_moss_wall_low_%02d" % k)
    x0, x1 = -HALF + (0.15 if joint else 0.0), HALF - (0.15 if not wild or k != 14 else 0.0)
    ferns = []
    if wild:                                                # (behind the waterfall's cliff: no frames, no troughs, moss to the top)
        m.tufts = field(m, (x0, x1, Z_LOW, Z_TOP), rng, 300 + k, size=(0.26, 1.0), grid=0.75, tufts=(1.9, 16, 0.9, 1.5))
        bars(m, x0, x1, bottom=False)
    else:
        m.tufts = field(m, (x0, x1, Z_LOW, Z_T1), rng, 300 + k, holes=holes, low=low)
    for h in holes:
        niche(m, h)
    bars(m, x0, x1, top=False)
    if joint:
        rib(m, -HALF, 0.0, SIGN[0] if k == 9 else HEIGHT)
        if k == 9:
            rib(m, -HALF, SIGN[1], HEIGHT)
    if k == BAYS - 1:
        slab(m, "steel", HALF - 0.16, HALF, 0.0, 0.30, 0.0, HEIGHT, skip="yzZX")
    if not wild:
        ferns = trough(m, x0, x1, Z_T1, rng, 300 + k)
    return m, ferns


def wall_high(v, sign=None):
    """the two fields over it: v 0..3, four cuttings that take turns; sign: the plate behind the room's name (x0, x1)"""
    rng, m = Rng(4500 + v + (40 if sign else 0)), Mesh("cp_moss_wall_high_%s%d" % ("sign_" if sign else "", v))
    x0, x1 = -HALF + 0.15, HALF - 0.15
    holes = []
    if sign:
        a, b = max(x0 if sign[0] > -HALF else -HALF, sign[0]), min(x1 if sign[1] < HALF else HALF, sign[1])
        holes = [(a, b, SIGN[0], SIGN[1])]
        slab(m, "sign_steel", a, b, 0.0, 0.012, SIGN[0], SIGN[1], skip="yxXzZ")
        for z in (SIGN[0], SIGN[1] - 0.06):
            slab(m, "steel", a, b, 0.0, 0.17, z, z + 0.06, skip="y")
        e = a if sign[0] > -HALF else b - 0.06              # (the plate runs over the joint into the next bay)
        slab(m, "steel", e, e + 0.06, 0.0, 0.17, SIGN[0], SIGN[1], skip="yzZ")
        slab(m, "led", a + 0.08, b - 0.08, 0.10, 0.14, SIGN[1] - 0.072, SIGN[1] - 0.06, skip="Z")
    m.tufts = field(m, (x0, x1, Z_T1 + 0.34, Z_T2), rng, 500 + v, holes=holes, size=(0.26, 1.05), grid=0.7, tufts=(1.8, 8, 1.1, 1.7))
    field(m, (x0, x1, Z_T2 + 0.34, Z_TOP), rng, 520 + v, size=(0.34, 1.25), grid=0.85)
    ferns = trough(m, x0, x1, Z_T2, rng, 500 + v)
    bars(m, x0, x1, bottom=False)
    return m, ferns


def wall_end(door, sign, holes, low):
    """the end wall towards the Snow Realm: a field on either side of the door, one over its name"""
    rng, m = Rng(4700), Mesh("cp_moss_wall_end")
    a, b = -12.5, 12.5                                      # (x = 424.5 - r)
    ferns, m.tufts = [], []
    for x0, x1 in ((a + 0.02, door[0] - 0.14), (door[1] + 0.14, b - 0.30)):
        hs = [h for h in holes if x0 < (h[0] + h[1]) / 2 < x1]
        m.tufts += field(m, (x0, x1, Z_LOW, Z_T1), rng, 700, holes=hs, low=low)
        for h in hs:
            niche(m, h)
        slab(m, "steel", x0, x1, 0.0, 0.14, Z_LOW - 0.10, Z_LOW, skip="y")
        ferns += trough(m, x0, x1, Z_T1, rng, 700)
        field(m, (x0, x1, Z_T1 + 0.34, Z_T2), rng, 720, size=(0.26, 1.05), grid=0.7)
    for x in (door[0], door[1]):
        rib(m, x, 0.0, HEIGHT, w=0.26)
    slab(m, "steel", b - 0.30, b - 0.06, 0.0, 0.26, 0.0, HEIGHT, skip="yzZ")
    x0, x1 = door[0] + 0.13, door[1] - 0.13
    slab(m, "sign_steel", x0, x1, 0.0, 0.012, 7.10, sign, skip="yxXzZ")
    slab(m, "steel", x0, x1, 0.0, 0.17, sign, sign + 0.08, skip="y")
    field(m, (x0, x1, sign + 0.08, Z_T2), rng, 740, size=(0.26, 1.0), grid=0.7)
    for x0, x1 in ((a + 0.02, door[0] - 0.14), (door[0] + 0.13, door[1] - 0.13), (door[1] + 0.14, b - 0.30)):
        ferns += trough(m, x0, x1, Z_T2, rng, 760)
        field(m, (x0, x1, Z_T2 + 0.34, Z_TOP - 1.25), rng, 780, size=(0.34, 1.25), grid=0.85)
        slab(m, "steel", x0, x1, 0.0, 0.22, Z_TOP - 1.25, Z_TOP - 1.05, skip="y")
    return m, ferns


# ------------------------------------------------------------------------------------------------ the ground
class Garden:
    """what stands in the gardens, for the moss to grow round: ponds' cells (bay, band), ways of the animals, trunks, things"""

    def __init__(self, ponds, ways, trunks, things):
        self.ponds = {(int(round((a - T0) / DT)), next(i for i, b in enumerate(BANDS) if abs(b[0] - r0) < 0.3)) for a, _, r0, _ in ponds}
        seg = []
        for w in ways:
            q = np.array([ring(t, r) for t, r in w])
            seg.append(np.c_[q, np.roll(q, -1, 0)])
        self.ways = np.concatenate(seg)
        self.trunks = np.array([(*ring(t, r), R) for t, r, R in trunks])
        self.things = np.array([(*ring(t, r), R) for t, r, R in things])

    def land(self, k, i):
        return 0 <= k < BAYS and i in (0, 1, 3, 4) and (k, i) not in self.ponds

    def way(self, x, y):
        """metres to the nearest way of an animal"""
        x, y = np.asarray(x, float), np.asarray(y, float)
        out = np.full(x.shape, 99.0)
        for a, b, c, d in self.ways:
            if (a - c) ** 2 + (b - d) ** 2 > 40.0 ** 2:
                continue
            near = (np.abs(x - (a + c) / 2) < abs(a - c) / 2 + 3) & (np.abs(y - (b + d) / 2) < abs(b - d) / 2 + 3)
            if not near.any():
                continue
            l2 = max((c - a) ** 2 + (d - b) ** 2, 1e-9)
            t = np.clip(((x[near] - a) * (c - a) + (y[near] - b) * (d - b)) / l2, 0, 1)
            out[near] = np.minimum(out[near], np.hypot(x[near] - a - t * (c - a), y[near] - b - t * (d - b)))
        return out

    def rims(self, th, r):
        """(metres to the nearest pond, negative in it; to the walk's boards; to the walls, the glass and the doors)"""
        th, r = np.asarray(th, float), np.asarray(r, float)
        pond = np.full(th.shape, 99.0)
        for k, i in self.ponds:
            a0, a1, (r0, r1) = T0 + DT * k, T0 + DT * (k + 1), BANDS[i]
            dx = np.maximum(np.maximum(a0 - th, th - a1), 0) * np.pi / 180 * r
            dy = np.maximum(np.maximum(r0 - r, r - r1), 0)
            out = np.hypot(dx, dy)
            inside = -np.minimum(np.minimum(th - a0, a1 - th) * np.pi / 180 * r, np.minimum(r - r0, r1 - r))
            pond = np.minimum(pond, np.where(out > 0, out, inside))
        walk = np.maximum(421.5 - r, r - 427.5)
        wall = np.minimum(np.minimum(r - 412.0, 437.0 - r), np.minimum(th - T0, T1 - th) * np.pi / 180 * r)
        return pond, walk, wall

    def height(self, th, r):
        """the carpet's height over the floor"""
        x, y = ring(np.asarray(th, float), np.asarray(r, float))
        pond, walk, wall = self.rims(th, r)
        full = 0.045 + 0.115 * noise(x, y, 2.6, 3) ** 1.5 + 0.045 * noise(x, y, 0.95, 4)
        for a, b, R in self.trunks:
            full = full + 0.13 * np.exp(-((x - a) ** 2 + (y - b) ** 2) / 0.62 ** 2)
        h = 0.030 + (full - 0.030) * step(0.05, 0.85, walk)
        for a, b, R in self.things:
            h = 0.014 + (h - 0.014) * step(0.75 * R, 0.75 * R + 0.45, np.hypot(x - a, y - b))
        h = 0.016 + (h - 0.016) * step(0.16, 0.62, self.way(x, y))
        h = 0.012 + (h - 0.012) * step(0.24, 0.62, wall)
        h = np.where(pond < 0.45, -0.14 + (h + 0.14) * step(-0.34, 0.34, pond + 0.14 * (noise(x, y, 0.55, 8) - 0.5)), h)
        return h


def ground(k, g, caps):
    """bay k of the gardens' floor: the carpet, its cushions, the moss on the banks' rocks"""
    rng, m = Rng(4800 + k), Mesh("cp_moss_ground_%02d" % k)
    mid = T0 + DT * (k + 0.5)
    o, t = np.array(ring(mid, 1.0)), np.array([-math.sin(math.radians(mid)), math.cos(math.radians(mid))])

    def place(p, direction):
        q = p[:, :2] if direction else p[:, :2] - WALK * o
        return np.c_[q @ t, q @ -o, p[:, 2]]
    m.tufts = []
    for i in (0, 1, 3, 4):
        if not g.land(k, i):
            continue
        r0, r1 = BANDS[i]
        sides = {"in": (k, i - 1), "out": (k, i + 1)}
        lo = [412.26] if i == 0 else [r0 - 0.30, r0 - 0.12] if sides["in"] in g.ponds else [r0]
        hi = [436.70] if i == 4 else [r1 + 0.12, r1 + 0.30] if sides["out"] in g.ponds else [r1]
        if i == 1:                                          # the rims along the walk: a hand's breadth over its boards, no straight line
            hi = [421.5 - 0.55, 421.5 - 0.18, 421.5]
        if i == 3:
            lo = [427.5, 427.5 + 0.18, 427.5 + 0.55]
        rs = np.unique(np.round(np.r_[lo, np.linspace(lo[-1], hi[0], max(2, int(round((hi[0] - lo[-1]) / 0.52)) + 1)), hi], 4))
        a0, a1 = T0 + DT * k, T0 + DT * (k + 1)
        ts = np.linspace(a0, a1, 23)
        q = 0.30 / r1 * 180 / np.pi
        if (k - 1, i) in g.ponds:
            ts = np.r_[a0 - q, a0 - q * 0.4, ts]
        elif k == 0:
            ts = np.r_[a0 + 0.02, ts[1:]]
        if (k + 1, i) in g.ponds:
            ts = np.r_[ts, a1 + q * 0.4, a1 + q]
        elif k == BAYS - 1:
            ts = np.r_[ts[:-1], a1 - 0.02]
        A, Rr = np.meshgrid(ts, rs)
        if i in (1, 3):                                     # its last row swings over the boards' edge
            e = Rr == (421.5 if i == 1 else 427.5)
            x, y = ring(A[e], 424.5)
            swing = 0.02 + 0.13 * noise(x, y, 0.8, 21) + 0.05 * (noise(x, y, 0.3, 22) - 0.5)
            Rr[e] += swing if i == 1 else -swing
        H = g.height(A, Rr)
        X, Y = ring(A, Rr)
        if i in (1, 3):
            H[e] = 0.019                                    # (on the boards, whose tops are 17 mm over the floor)
        d = 0.06
        x_, y_ = X, Y

        def at(x, y):
            return g.height(np.degrees(np.arctan2(y, x)), np.hypot(x, y))
        N = np.stack([-(at(x_ + d, y_) - at(x_ - d, y_)) / (2 * d), -(at(x_, y_ + d) - at(x_, y_ - d)) / (2 * d), np.ones_like(X)], -1)
        cA, cR = (A[:-1, :-1] + A[1:, 1:]) / 2, (Rr[:-1, :-1] + Rr[1:, 1:]) / 2
        cx, cy = ring(cA, cR)
        pond, walk, wall = g.rims(cA, cR)
        # bare peat where the animals go and at the water
        bare = (g.way(cx, cy) + 0.34 * (noise(cx, cy, 0.7, 31) - 0.5) < 0.20) | (pond + 0.5 * (noise(cx, cy, 0.8, 32) - 0.5) < 0.06)
        for slot, keep in (("moss_deep", ~bare), ("peat", bare)):    # (rows go out and columns round: turned over, it faces up)
            sheet(m, slot, X[::-1], Y[::-1], H[::-1], keep[::-1], N[::-1], place, tile=TILE * 1.2 if slot != "peat" else 1.0)
        # cushions: small ones along the walk, wide ones behind
        area = math.radians(DT) * (r0 + r1) / 2 * (r1 - r0)
        n = int(60 * area)
        near = np.where(rng.many(n) < 0.5, rng.many(n, 0, 2.4), rng.many(n, 0, r1 - r0)) if i in (1, 3) else rng.many(n, 0, r1 - r0)
        r, th = r1 - near if i < 2 else r0 + near, rng.many(n, a0, a1)
        x, y = ring(th, r)
        c_ = crowd(x, y, 0)
        strip = (near < 2.4) & (i in (1, 3))
        R = sizes(rng, n, c_, 0.16, 1.0) * np.where(strip, 0.80, 1.0)
        pond, walk, wall = g.rims(th, r)
        way, clear = g.way(x, y), np.ones(n, bool)
        gaps = [np.hypot(x - a, y - b) - 0.62 * c for a, b, c in g.things]
        for q in gaps:
            clear &= q > 1.05 * R
        good = (walk > 0.72 * R) & (pond > 0.15 * R) & (wall > 0.28 + 0.9 * R) & (way > 0.24 + 1.05 * R) & clear & (R > 0)
        for X_, Y_, R in spread(x[good], y[good], R[good], (1.08 - 0.40 * c_)[good], 0.60 * area):
            th_, r_ = math.degrees(math.atan2(Y_, X_)), math.hypot(X_, Y_)
            q = place(np.array([(X_, Y_, 0.0)]), False)[0]
            to_pond, to_walk = (float(v) for v in g.rims(th_, r_)[:2])
            put_cushion(m, tone(X_, Y_, (rng(), rng())), (q[0], q[1], float(g.height(th_, r_)) - 0.015), np.eye(3), R, min(0.25, 0.03 + R * rng(0.26, 0.46)), rng,
                        sink=0.07 if to_pond > R else 0.16, near=2 if to_walk < 1.8 else 1)
        # the game's tufts: many along the walk, some behind, none where an animal goes
        s = rng.many(n, 0.60, 1.05)
        good = (walk > 0.70 * s) & (pond > 0.70 * s) & (wall > 0.30 + 0.70 * s) & (way > 0.30 + 0.70 * s)
        for q in gaps:
            good &= q > 0.70 * s
        for spots in ((good & strip, 1.15, 9), (good & ~strip, 2.3, 4)):
            for X_, Y_ in between(rng, x[spots[0]], y[spots[0]], c_[spots[0]], spots[1], spots[2], 0.6):
                q = place(np.array([(X_, Y_, 0.0)]), False)[0]
                m.tufts.append((q[0], q[1], float(g.height(math.degrees(math.atan2(Y_, X_)), math.hypot(X_, Y_))) - 0.012, rng(0.60, 1.05)))
    for c in caps:
        cap(m, c, rng, lambda p: place(p, False))
    return m


def cap(m, c, rng, place):
    """moss on a rock: c = (x, y, its rim's distance and three heights for each of 12 directions, the middle's height)"""
    x, y, z, rows = c["x"], c["y"], c["z"], np.array(c["rim"], float)
    n = len(rows)
    thick = c.get("thick", 0.07)
    ph = 2 * np.pi * np.arange(n) / n
    P, U = [(x, y, z + thick)], [(0.0, 0.0)]
    turn = rng(0, 6.283)
    for j, q in enumerate((0.45, 0.80, 1.0)):
        rho = rows[:, 0] * q
        off = thick * (1 - q ** 2.4) ** 0.6 if q < 1 else -0.03
        for i in range(n):
            P.append((x + rho[i] * math.cos(ph[i]), y + rho[i] * math.sin(ph[i]), rows[i, 1 + j] + off))
            s = math.hypot(rho[i], rows[i, 1 + j] - z)
            U.append((s * math.cos(ph[i] + turn), -s * math.sin(ph[i] + turn)))
    T = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for k in range(2):
        a, b = 1 + k * n, 1 + (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            T += [(a + i, b + i, b + j), (a + i, b + j, a + j)]
    m.add_smooth(Material(tone(x, y, (rng(), rng())), (0.1, 0.17, 0.02)), place(np.array(P)), np.array(T), (np.array(U) + (rng(0, 1) * TILE, rng(0, 1) * TILE)) / TILE)


def item(m):
    return wear.dressed(m.name, m, {n.split("#")[0]: SLOTS[n.split("#")[0]] for n in m.parts})
