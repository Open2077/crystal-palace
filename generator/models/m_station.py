"""m_station (r44): the palace's outside, made of the game's own finished Crystal Palace.

Until r43 the hull was orbital_station_a.mesh: the game's unfinished stand-in (grey placeholder material, no textures). The
station the game shows far off is fourteen finished parts, orbital_station_a_{a..n}.mesh: panelled, worn, lit windows,
orange edge lines, real advertising. PARTS puts twenty-nine of them round the palace's rooms. Fifteen are the game's
parts as they are and nine are cut by the editor (build44_station.py writes the cuts into the project); the five ring
hulls the rooms sit in are made here: cut round every room, walkway, lift and track, the cuts closed with walls, and
plated in metres (the parts' own texture is drawn for a station seen from kilometres away) with the sheets of m_hulltex.py.
The big rings' adverts (part m: two rows of see-through holograms, half of them back to front) are m_ads.py's belts instead.

  python3 m_station.py <station_parts.npz> <out.zip> [--write-ids]

station_parts.npz: the fourteen parts, read out of YOUR game (the file is not in this repository). Per part letter and
chunk: "<letter>/<chunk>/P", "/N" (n x 3), "/UV" (n x 2), "/I" (m x 3, wound as in the game) and "/mat" (the material's name).
Reads data/r44_boxes.json (build44_station.py: what to cut out); writes the five models (ncwe_library.py puts them into the
editor's library) and data/r44_station.json: the models' ids and which boxes each of the game's parts is cut with.
Frame: the old hull's -- the station's axis, z = world z - 14000."""
import collections
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
from meshkit import Material, Mesh  # noqa: E402

BASE = (-15000.0, 10500.0, 14000.0)
DATA = os.path.join(HERE, "..", "data")
# ring: height of its middle, scale in plane, scale along the axis
RING = {"L": (1045.6, 0.907, 1.55), "U": (1194.4, 0.907, 1.55), "D2": (1106.5, 1.083, 0.90), "D1": (905.0, 0.945, 1.25), "D3": (1254.5, 0.975, 0.80)}
# name, part, height, yaw, upside down, scale in plane, scale along the axis
PARTS = [
    ("ring L", "j", RING["L"][0], 0.0, 0, 0.907, 1.55), ("ring U", "j", RING["U"][0], 180.0, 0, 0.907, 1.55),
    ("ring D1", "i", RING["D1"][0], 45.0, 0, 0.945, 1.25), ("ring D2", "i", RING["D2"][0], 0.0, 0, 1.083, 0.90), ("ring D3", "i", RING["D3"][0], 180.0, 0, 0.975, 0.80),
    # the hub's cones between the levels
    ("cone D1", "l", 888.0, 15.0, 1, 1.185, 0.708), ("cone D1-L", "l", 984.0, 15.0, 1, 0.87, 0.56), ("cone L-D2", "l", 1089.0, 15.0, 1, 0.87, 0.34),
    ("cone D2-U", "l", 1153.0, 15.0, 1, 0.87, 0.30), ("cone U-D3", "l", 1233.0, 15.0, 1, 0.80, 0.33), ("cone D3-dish", "l", 1300.0, 15.0, 1, 0.70, 0.36),
    ("upper docking ring", "b", 1303.0, 135.0, 0, 0.635, 0.34),
    ("dish", "n", 1362.8, 15.0, 0, 1.08, 0.88), ("slats", "k", 1497.0, 24.9, 0, 1.0, 1.0), ("mast", "a", -20.0, 0.0, 0, 1.0, 1.0), ("mast head", "l", 1705.0, 15.0, 0, 0.40, 0.857),
    # the shaft
    ("drum under D1", "h", 835.0, 15.0, 0, 0.970, 1.299), ("spheres 2", "d", 784.0, 15.0, 1, 1.605, 1.591), ("spheres 1", "d", 758.0, 3.6, 0, 1.605, 1.591),
    ("docking ring", "b", 716.0, 15.0, 0, 0.908, 0.708), ("tanks", "g", 660.0, 15.0, 0, 1.0, 1.0), ("collar 4", "d", 625.0, 15.0, 1, 1.1975, 1.1975),
    ("tubes 2", "e", 548.0, 15.0, 0, 1.0, 1.0), ("collar 3", "f", 477.0, 15.0, 0, 1.643, 1.643), ("tubes 1", "e", 404.0, 15.0, 0, 1.0, 1.0),
    ("collar 2", "d", 332.0, 15.0, 0, 1.248, 1.248), ("scaled drum", "c", 224.0, 15.0, 0, 1.0, 1.0), ("collar 1", "d", 115.0, 15.0, 1, 1.351, 1.351),
    ("lower docking ring", "b", 77.0, 15.0, 0, 0.635, 0.6755)]
MESH = "base\\environment\\decoration\\misc\\various\\orbital_station\\orbital_station_a_%s.mesh"
HULLS = {"ring L": "L", "ring U": "U", "ring D1": "D1", "ring D2": "D2", "ring D3": "D3"}
# walkways through the ring hulls: x0, x1, y0, y1, z0, z1 -- a metre clear of their glass
WALK = {"C1": (-2.9, 7.9, -411.9, -1.5, 1053.9, 1065.3), "C2": (-2.9, 7.9, -411.9, -1.5, 1190.9, 1202.2), "C3": (-2.9, 7.9, -223.5, -1.5, 916.9, 924.2),
        "C4": (-2.9, 7.9, -256.0, -1.5, 1114.9, 1122.3), "C5": (-2.9, 7.9, -230.0, -1.5, 1248.9, 1256.2), "C7": (-7.9, 2.9, 3.0, 411.9, 1053.9, 1065.3),
        "C8": (-0.9, 9.9, 3.0, 411.9, 1190.9, 1202.2), "C9": (-2.9, 7.9, 3.0, 223.9, 916.9, 924.2), "CE": (3.0, 223.9, -5.4, 5.4, 916.9, 924.2), "CW": (-223.9, -3.0, -5.4, 5.4, 916.9, 924.2)}
# ring hull: from which radius it is the ring itself (inside: hub and spokes), its walkways, the lifts' well, a floor under
# which the hub is left out (the lift deck), what the promenade's windows look through (r0, r1, z0, z1)
SPEC = {"L": dict(k=372.0, walks=("C1", "C7"), well=34.0), "U": dict(k=372.0, walks=("C2", "C8"), well=34.0),
        "D1": dict(k=205.0, walks=("C3", "C9", "CE", "CW"), well=34.0, floor=929.5, view=(200.0, 224.4, 911.2, 931.5)),
        "D2": dict(k=236.0, walks=("C4",), well=34.0), "D3": dict(k=212.0, walks=("C5",), well=34.0)}
ANEW = ("C", "L0 lift column", "Penthouse promenade view")      # boxes the ring hulls do not take from the list: WALK, the well, the view
TONES = ("plate_a", "plate_a", "plate_b", "plate_e", "plate_a", "plate_c")
PLATE, BAND = 64.0, 16.0


# ------------------------------------------------------------------------------------------------ boxes
def box(x0, x1, y0, y1, z0, z1):
    """(centre, its three axes, half sizes)"""
    return np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2.0]), np.eye(3), np.array([(x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2.0])


def round_boxes(r, z0, z1, n=24):
    """a round hole (n sides, r to their middles): n/2 boxes through the axis"""
    out = []
    for k in range(n // 2):
        a = math.pi * k / (n // 2)
        c, s = math.cos(a), math.sin(a)
        out.append((np.array([0, 0, (z0 + z1) / 2.0]), np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]]), np.array([r, r * math.tan(math.pi / n), (z1 - z0) / 2.0])))
    return out


def annulus_boxes(r0, r1, z0, z1, n=72):
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        out.append((np.array([c * (r0 + r1) / 2, s * (r0 + r1) / 2, (z0 + z1) / 2.0]), np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]]),
                    np.array([(r1 - r0) / 2, r1 * math.tan(math.pi / n) + 0.05, (z1 - z0) / 2.0])))
    return out


# what no room asks for: the two ring elevators between L and U, the mast out of the core, the cone under the Penthouse
# level kept below its lift deck
EXTRA = {"": [box(3.0, 8.3, -435.4, -430.1, 1040.0, 1200.0), box(3.0, 8.3, 430.1, 435.4, 1040.0, 1200.0)],
         "mast": round_boxes(46.0, 860.0, 1478.5, 8), "cone D1": [box(-130, 130, -130, 130, 903.5, 1000.0)]}


def to_game(v):
    return np.array([v[0], -v[2], v[1]])


def from_op(o):
    """an NCWE cut (the editor's y-up frame) -> (centre, axes, half sizes) in the hull's"""
    x, y, z, w = (o["Rotation"][k] for k in "XYZW")
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return to_game([o["Center"][k] for k in "XYZ"]), np.stack([to_game(R[:, i]) for i in range(3)]), np.array([o["HalfSize"][k] for k in "XYZ"])


def matrix(part):
    _n, _p, z, yaw, up, k, s = part
    c, d = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    R = np.array([[c, -d, 0], [d, c, 0], [0, 0, 1.0]])
    if up:
        R = R @ np.diag([-1.0, 1.0, -1.0])                  # turned 180 degrees about its own y
    M = np.eye(4)
    M[:3, :3] = R * np.array([k, k, s])
    M[:3, 3] = (0, 0, z)
    return M


def to_op(b, part):
    """a box of the hull's frame -> the NCWE cut in the part's own frame (unturned, unscaled, y up)"""
    c, A, h = b
    M = matrix(part)
    R, S = M[:3, :3] / np.array([part[5], part[5], part[6]]), np.array([part[5], part[5], part[6]])
    ax, hs = [], []
    for a, q in zip(A, h):
        assert abs(a[2]) < 1e-6 or abs(abs(a[2]) - 1) < 1e-6, "a leaning box does not stay a box in a stretched part"
        v = (R.T @ (a * q)) / S
        hs.append(float(np.linalg.norm(v)))
        ax.append(v / hs[-1])
    p = (R.T @ (c - M[:3, 3])) / S
    ed = lambda v: np.array([v[0], v[2], -v[1]])
    C = np.stack([ed(a) for a in ax], 1)                    # columns: the box's axes in the editor's frame
    if np.linalg.det(C) < 0:
        C[:, 2] *= -1
    w = math.sqrt(max(0.0, 1 + C[0, 0] + C[1, 1] + C[2, 2])) / 2
    x = math.copysign(math.sqrt(max(0.0, 1 + C[0, 0] - C[1, 1] - C[2, 2])) / 2, C[2, 1] - C[1, 2])
    y = math.copysign(math.sqrt(max(0.0, 1 - C[0, 0] + C[1, 1] - C[2, 2])) / 2, C[0, 2] - C[2, 0])
    z = math.copysign(math.sqrt(max(0.0, 1 - C[0, 0] - C[1, 1] + C[2, 2])) / 2, C[1, 0] - C[0, 1])
    if w < 1e-6:                                            # half a turn: the signs come from the products
        i = int(np.argmax([x, y, z]))
        v = C[:, i] + np.eye(3)[i]
        x, y, z = v / np.linalg.norm(v)
    q = np.array([x, y, z, w])
    q /= np.linalg.norm(q)
    r = lambda v, n=5: round(float(v), n) + 0.0
    e = ed(p)
    return {"op": "cut", "Center": {"X": r(e[0]), "Y": r(e[1]), "Z": r(e[2])},
            "Rotation": {"IsIdentity": bool(abs(q[3] - 1) < 1e-9), "X": r(q[0], 7), "Y": r(q[1], 7), "Z": r(q[2], 7), "W": r(q[3], 7)},
            "HalfSize": {"X": r(hs[0]), "Y": r(hs[1]), "Z": r(hs[2])}, "Jambs": False}


# ------------------------------------------------------------------------------------------------ cutting
def split(T, d):
    """triangles by signed distance: (the part with d > 0, the rest)"""
    pos = d > 1e-7
    n = pos.sum(1)
    out, ins = [T[n == 3]], [T[n == 0]]
    for cnt in (1, 2):
        m = n == cnt
        if not m.any():
            continue
        t, dd, p = T[m], d[m], pos[m]
        lone = np.argmax(p if cnt == 1 else ~p, 1)
        r = np.arange(len(t))
        a, b, c = t[r, lone], t[r, (lone + 1) % 3], t[r, (lone + 2) % 3]
        da, db, dc = dd[r, lone], dd[r, (lone + 1) % 3], dd[r, (lone + 2) % 3]
        ab = a + (b - a) * (da / (da - db))[:, None]
        ac = a + (c - a) * (da / (da - dc))[:, None]
        one, two = np.stack([a, ab, ac], 1), np.concatenate([np.stack([ab, b, c], 1), np.stack([ab, c, ac], 1)])
        (out if cnt == 1 else ins).append(one)
        (ins if cnt == 1 else out).append(two)
    return np.concatenate(out), np.concatenate(ins)


def clip(P, I, attrs, boxes, M):
    """take the boxes (hull frame) out of a part's triangles; attrs are carried along. -> P, I, attrs, the boxes that took something"""
    W = P @ M[:3, :3].T + M[:3, 3]
    T = np.concatenate([W, P] + [a.reshape(len(P), -1) for a in attrs], 1)[I]
    used = []
    for bi, (c, A, h) in enumerate(boxes):
        lo, hi = T[:, :, :3].min(1), T[:, :, :3].max(1)
        e = np.abs(A.T) @ h
        near = np.all(lo < c + e, 1) & np.all(hi > c - e, 1)
        if not near.any():
            continue
        sub = T[near]
        L = (sub[:, :, :3] - c) @ A.T
        free = np.zeros(len(sub), bool)
        for k in range(3):
            free |= (L[:, :, k] > h[k] - 1e-6).all(1) | (L[:, :, k] < -h[k] + 1e-6).all(1)
        if free.all():
            continue
        keep, cur = [T[~near], sub[free]], sub[~free]
        for k in range(3):
            for s in (1, -1):
                if len(cur):
                    o, cur = split(cur, s * ((cur[:, :, :3] - c) @ A[k]) - h[k])
                    keep.append(o)
        if len(cur):
            used.append(bi)
        T = np.concatenate([x for x in keep if len(x)]) if any(len(x) for x in keep) else T[:0]
    X = T.reshape(-1, T.shape[2])
    _, ix, inv = np.unique(np.round(X, 4), axis=0, return_index=True, return_inverse=True)
    X, J = X[ix], inv.reshape(-1, 3)
    J = J[(J[:, 0] != J[:, 1]) & (J[:, 1] != J[:, 2]) & (J[:, 0] != J[:, 2])]
    res, o = [], 6
    for a in attrs:
        w = a.reshape(len(P), -1).shape[1]
        res.append(X[:, o:o + w])
        o += w
    return X[:, 3:6], J, res, used


def single(P, I, N):
    """the parts' skins are two-sided (every triangle has a reversed twin): keep the one that agrees with the normals"""
    T = P[I]
    g = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    return I[(g * N[I].mean(1)).sum(1) < 0]


class Parts:
    def __init__(self, path):
        z = np.load(path, allow_pickle=False)
        self.chunks = collections.defaultdict(list)
        for k in sorted({tuple(n.split("/")[:2]) for n in z.files}, key=lambda t: (t[0], int(t[1]))):
            g = {q: z["%s/%s/%s" % (k[0], k[1], q)] for q in ("P", "N", "UV", "I", "mat")}
            self.chunks[k[0]].append(dict(mat=str(g["mat"]), P=g["P"].astype(float), N=g["N"].astype(float), UV=g["UV"].astype(float), I=g["I"].astype(np.int64).reshape(-1, 3)))

    def cut(self, part, boxes):
        """[(material, P, I, UV, N)] of one part after the cuts, in its own frame; the boxes that took something"""
        M, res, used = matrix(part), [], set()
        for q in self.chunks[part[1]]:
            P, J, (U, N), us = clip(q["P"], single(q["P"], q["I"], q["N"]), [q["UV"], q["N"]], boxes, M)
            used |= set(us)
            res.append((q["mat"], P, J, U, N))
        return res, sorted(used)

    def solid(self, part):
        """the part's skin as triangles in the hull frame, uncut"""
        M, q = matrix(part), self.chunks[part[1]][0]
        return (q["P"] @ M[:3, :3].T + M[:3, 3])[single(q["P"], q["I"], q["N"])]


# ------------------------------------------------------------------------------------------------ the walls of a cut
def section(T, o, n):
    """segments of triangles T on the plane (o, n), in its own axes a, b"""
    n = n / np.linalg.norm(n)
    a = np.array([-n[1], n[0], 0.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0, 0])
    a /= np.linalg.norm(a)
    b = np.cross(n, a)
    d = (T - o) @ n
    d = np.where(np.abs(d) < 1e-6, 1e-6, d)
    s = d > 0
    m = s.any(1) & ~s.all(1)
    segs = []
    for t, dd, ss in zip(T[m], d[m], s[m]):
        p = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if ss[i] != ss[j]:
                p.append(t[i] + dd[i] / (dd[i] - dd[j]) * (t[j] - t[i]))
        q = [(round(float((x - o) @ a), 3), round(float((x - o) @ b), 3)) for x in p]
        if q[0] != q[1]:
            segs.append(q)
    return segs, a, b, n


def winding(T, p, d):
    """how many skins p is inside of (signed crossings along d); the game winds a skin clockwise seen from outside"""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    e1, e2 = b - a, c - a
    h = np.cross(d, e2)
    det = (e1 * h).sum(1)
    ok = np.abs(det) > 1e-9
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = p - a
    u = (s * h).sum(1) * inv
    q = np.cross(s, e1)
    v = (q @ d) * inv
    t = (e2 * q).sum(1) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6)
    return int(np.sign(det[hit]).sum())


def cap(T, o, n, rect=None, minarea=0.5):
    """the solid's section on a plane, as triangles that face n; rect = (a0, b0, a1, b1) keeps only that window"""
    import mapbox_earcut as earcut
    from shapely.geometry import LineString
    from shapely.geometry import box as sbox
    from shapely.ops import polygonize, unary_union
    none = np.zeros((0, 3, 3))
    segs, a, b, n = section(T, o, n)
    if not segs:
        return none
    dr = n * 0.97 + a * 0.17 + b * 0.11
    dr /= np.linalg.norm(dr)
    keep = []
    for f in polygonize(unary_union([LineString(s) for s in segs])):
        if f.area < 0.02:
            continue
        q = f.representative_point()
        if winding(T, o + a * q.x + b * q.y, dr) > 0:
            keep.append(f.buffer(0.004, join_style=2))
    if not keep:
        return none
    g = unary_union(keep)
    if rect is not None:
        g = g.intersection(sbox(*rect))
    out = []
    for f in (g.geoms if hasattr(g, "geoms") else [g]):
        if f.geom_type != "Polygon" or f.area < minarea:
            continue
        f = f.simplify(0.01)
        rings = [np.array(f.exterior.coords)[:-1]] + [np.array(r.coords)[:-1] for r in f.interiors]
        v = np.concatenate(rings).astype(np.float64)
        ix = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
        t = o + v[ix][:, :, :1] * a + v[ix][:, :, 1:] * b
        flip = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) @ n > 0
        t[flip] = t[flip][:, ::-1]                          # clockwise seen from n's side, as the skins
        out.append(t)
    return np.concatenate(out) if out else none


def box_walls(T, x0, x1, y0, y1, z0, z1, sides):
    """the walls of a box-shaped hole in the uncut solid T, facing into the hole"""
    at = {"x": ((x0, 0, 0), (1, 0, 0), (y0, z0, y1, z1)), "X": ((x1, 0, 0), (-1, 0, 0), (-y1, z0, -y0, z1)), "y": ((0, y0, 0), (0, 1, 0), (-x1, z0, -x0, z1)),
          "Y": ((0, y1, 0), (0, -1, 0), (x0, z0, x1, z1)), "z": ((0, 0, z0), (0, 0, 1), (x0, y0, x1, y1)), "Z": ((0, 0, z1), (0, 0, -1), (x0, -y1, x1, -y0))}
    return np.concatenate([cap(T, np.array(at[s][0], float), np.array(at[s][1], float), at[s][2]) for s in sides])


def well_walls(T, r, z0, z1, n=24):
    """the inside of a round well"""
    out, w = [], r * math.tan(math.pi / n)
    for k in range(n):
        th = 2 * math.pi * k / n
        d = np.array([math.cos(th), math.sin(th), 0.0])
        out.append(cap(T, d * r, -d, (-w, z0, w, z1)))
    return np.concatenate(out)


# ------------------------------------------------------------------------------------------------ plating
def frame(n):
    """a face's horizontal to the right of whoever looks at it, and its upright"""
    u = np.array([-n[1], n[0], 0.0])
    q = np.linalg.norm(u)
    u = u / q if q > 0.05 else np.array([1.0 if n[2] >= 0 else -1.0, 0, 0])
    return u, np.cross(n, u)


def facets(J, W):
    """coplanar neighbours share a facet: its number per triangle, its normal, its area"""
    import scipy.sparse as sp
    import scipy.sparse.csgraph as cg
    T = W[J]
    n = np.cross(T[:, 2] - T[:, 0], T[:, 1] - T[:, 0])
    A = np.linalg.norm(n, axis=1) / 2
    n = n / np.maximum(2 * A[:, None], 1e-9)
    _, inv = np.unique(np.round(T.reshape(-1, 3), 2), axis=0, return_inverse=True)
    ed = collections.defaultdict(list)
    for i, t in enumerate(inv.reshape(-1, 3)):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            ed[(min(t[a], t[b]), max(t[a], t[b]))].append(i)
    r, c = [], []
    for v in ed.values():
        for i in range(len(v)):
            for j in range(i + 1, len(v)):
                if n[v[i]] @ n[v[j]] > 0.9995:
                    r.append(v[i])
                    c.append(v[j])
    nc, lab = cg.connected_components(sp.coo_matrix((np.ones(len(r)), (r, c)), shape=(len(T), len(T))), directed=False)
    N = np.zeros((nc, 3))
    np.add.at(N, lab, n * A[:, None])
    return lab, N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9), np.bincount(lab, A, nc)


def mat(name):
    return Material(name, (0.5, 0.5, 0.5), rough=0.5, metal=0.1)


GAME_SLOTS = {"windows": "hull_windows", "emissive": "hull_line_a", "emissive1": "hull_line_b", "decals_militarism": "hull_decals"}


def plate(m, part, res, k_in, seed):
    """a cut ring part as plates: wide faces wear plating in one tone per sector, narrow ones polished bands; what glows keeps
    its own picture. k_in: the radius from which it is the ring (inside: hub and spokes)"""
    rng = np.random.default_rng(seed)
    M = matrix(part)
    Mi, c0 = np.linalg.inv(M[:3, :3]).T, np.array([0, 0, M[2, 3]])
    sect = rng.integers(0, len(TONES), (4, 48))
    for slot, P, J, U, Nv in res:
        if not len(J):
            continue
        W = P @ M[:3, :3].T + M[:3, 3] - c0
        nv = Nv @ Mi.T
        nv /= np.maximum(np.linalg.norm(nv, axis=1, keepdims=True), 1e-9)
        if not slot.startswith("ml_"):
            m.add(mat(GAME_SLOTS[slot]), W, nv, J[:, ::-1], U)
            continue
        lab, N, ar = facets(J, W)
        T = W[J]
        cen = T.mean(1)
        rr, th = np.hypot(cen[:, 0], cen[:, 1]), np.degrees(np.arctan2(cen[:, 1], cen[:, 0]))
        for f, tr in enumerate(np.split(np.argsort(lab), np.cumsum(np.bincount(lab))[:-1])):
            if not len(tr):
                continue
            q = T[tr].reshape(-1, 3)
            n = N[f]
            u, v = frame(n)
            across = ar[f] / max(np.ptp(q @ u), np.ptp(q @ v), 1e-6)     # its area over its longest side
            ring = rr[tr].mean() > k_in
            side = 0 if n[2] > 0.35 else 1 if n[2] < -0.35 else 2 if n[:2] @ q[:, :2].mean(0) > 0 else 3
            if across < (2.6 if ring else 1.3):
                s = "band"
            elif ring:
                s = TONES[sect[side, int((th[tr].mean() + 180) / 7.5) % 48]]
            else:
                s = TONES[rng.integers(len(TONES))] if across > 4 else "plate_c"
            size = PLATE if s.startswith("plate") else BAND
            uu, vv = q @ u, q @ v
            if ring:                                        # whole tiles round the ring, the right way round from either side
                t, t0 = np.arctan2(q[:, 1], q[:, 0]), np.arctan2(*q[:, [1, 0]].mean(0))
                t = t0 + (t - t0 + np.pi) % (2 * np.pi) - np.pi
                rf = 425.0 if np.hypot(*q[:, :2].mean(0)) > 340 else 255.0
                flat = abs(n[2]) > 0.96
                sg = -1.0 if (n[2] > 0 if flat else n[:2] @ q[:, :2].mean(0) < 0) else 1.0
                uu = sg * t * (round(2 * np.pi * rf / size) * size / (2 * np.pi))
                if flat:
                    vv = np.hypot(q[:, 0], q[:, 1])
            m.add(mat(s), q, nv[J[tr]].reshape(-1, 3), np.arange(len(q)).reshape(-1, 3)[:, ::-1], np.c_[uu / size, -vv / size])


def add_flat(m, slot, T, c0):
    """flat walls with metre UVs"""
    if not len(T):
        return
    T = T - c0
    n = np.cross(T[:, 2] - T[:, 0], T[:, 1] - T[:, 0])
    A = np.linalg.norm(n, axis=1)
    T, n = T[A > 1e-6], n[A > 1e-6]
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    _, inv = np.unique(np.round(n, 2), axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    for f in range(inv.max() + 1):
        q, nn = T[inv == f].reshape(-1, 3), n[inv == f][0]
        u, v = frame(nn)
        m.add(mat(slot), q, np.tile(nn, (len(q), 1)), np.arange(len(q)).reshape(-1, 3)[:, ::-1], np.c_[q @ u / PLATE, -(q @ v) / PLATE])


def lamp(m, slot, p, a, b, n, w, h, c0):
    """a flat light: middle p, axes a (width w) and b (height h), facing n"""
    p, a, b, n = (np.asarray(x, float) for x in (p, a, b, n))
    q = np.array([p - a * w / 2 - b * h / 2, p + a * w / 2 - b * h / 2, p + a * w / 2 + b * h / 2, p - a * w / 2 + b * h / 2]) - c0
    I = np.array([[0, 1, 2], [0, 2, 3]])
    m.add(mat(slot), q, np.tile(n, (4, 1)), I if np.cross(q[1] - q[0], q[2] - q[0]) @ n > 0 else I[:, ::-1], [[0, 0], [1, 0], [1, 1], [0, 1]])


def weld(m):
    """join a slot's equal vertices"""
    for p in m.parts.values():
        P, N, U, I = np.concatenate(p[0]), np.concatenate(p[1]), np.concatenate(p[2]), np.concatenate(p[3])
        _, ix, inv = np.unique(np.c_[np.round(P, 3), np.round(N, 2), np.round(U, 4)], axis=0, return_index=True, return_inverse=True)
        p[0], p[1], p[2], p[3], p[4] = [P[ix]], [N[ix]], [U[ix]], [inv.reshape(-1)[I].reshape(-1, 3)], len(ix)
    return m


def rooms(boxes):
    """the named boxes the ring hulls are cut with: the rooms, tracks, shafts (walkways, the well and the view come anew)"""
    return [b for n, b in boxes if not n.startswith(ANEW[1:]) and not (n[0] == "C" and n[1:2] in "0123456789EW" and n[2:3] == " ")]


def ring_hull(parts, key, boxes):
    """one of the five ring hulls -> (mesh, what walls it got)"""
    S = SPEC[key]
    part = next(p for p in PARTS if HULLS.get(p[0]) == key)
    c0 = np.array([0, 0, part[2]])
    T = parts.solid(part)
    z0, z1 = T[..., 2].min() - 1, T[..., 2].max() + 1
    rr = np.hypot(*T.mean(1)[:, :2].T)
    hub, r, lo, room = T[rr < 135], S["well"], max(z0, S.get("floor", z0)), rooms(boxes)
    bx = room + [box(*WALK[w]) for w in S["walks"]] + round_boxes(r, z0, z1) + EXTRA[""]
    if "view" in S:
        bx += annulus_boxes(*S["view"])
    if "floor" in S:
        bx += [box(-132, 132, -132, 132, z0, S["floor"])]
    m = Mesh("cp_hull_" + key.lower())
    res, _used = parts.cut(part, bx)
    plate(m, part, res, S["k"], sum(map(ord, key)) * 7)
    walls = collections.Counter()

    def less(t, bs):
        P, J, _, _ = clip(t.reshape(-1, 3), np.arange(3 * len(t)).reshape(-1, 3), [], bs, np.eye(4))
        return P[J]

    well, tun = well_walls(hub, r, lo, z1), []
    for k in S["walks"]:
        x0, x1, y0, y1, a, b = WALK[k]
        if b >= lo:
            for tt in (hub, T[rr >= 135]):                  # from the well out to the ring's rooms, along the walkway
                tun.append(box_walls(tt, x0, x1, y0, y1, a, b, "xXzZ" if k not in ("CE", "CW") else "yYzZ"))
    tun = np.concatenate(tun) if tun else np.zeros((0, 3, 3))
    tun = tun[np.hypot(*tun.mean(1)[:, :2].T) > r - 0.5] if len(tun) else tun
    if len(well):
        well = less(well, [box(*WALK[k]) for k in S["walks"]])   # open where a walkway comes through
        add_flat(m, "plate_c", well, c0)
        walls["well"] = len(well)
    if len(tun):
        tun = less(tun, room)
        add_flat(m, "plate_a", tun, c0)
        walls["tunnel"] = len(tun)
    if "floor" in S:
        t = less(cap(hub, np.array([0, 0, S["floor"]]), np.array([0, 0, -1.0])), round_boxes(r, z0, z1))
        add_flat(m, "plate_c", t, c0)
        walls["floor"] = len(t)
    if len(well):                                           # upright lights in the well, between the walkways
        za, zb = well[..., 2].min(), well[..., 2].max()
        for k in range(0, 24, 2):
            th = 2 * math.pi * k / 24
            d = np.array([math.cos(th), math.sin(th), 0.0])
            p = d * (r - 0.06)
            if any((abs(p[1]) if q in ("CE", "CW") else abs(p[0] - (WALK[q][0] + WALK[q][1]) / 2)) < 7.5 for q in S["walks"]):
                continue
            lamp(m, "hull_line_w", p + [0, 0, (za + zb) / 2], [-d[1], d[0], 0.0], [0, 0, 1.0], -d, 0.28, (zb - za) * 0.72, c0)
    return weld(m), walls


def named_boxes(f):
    return [(b["name"], from_op(b)) for b in json.load(open(f))["boxes"]]


def main():
    import wear
    from ncwe_package import Item, write
    src, out = sys.argv[1:3]
    parts = Parts(src)
    f = os.path.join(DATA, "r44_boxes.json")
    boxes = named_boxes(f)
    items, rec = [], {"_note": "made by models/m_station.py: the ring hulls' models, and the boxes (numbers in r44_boxes.json's list) each of the game's parts is cut with",
                      "boxes_sha1": json.load(open(f))["sha1"], "hulls": {}, "cuts": {}}
    for p in PARTS:
        if p[0] in HULLS:
            m, walls = ring_hull(parts, HULLS[p[0]], boxes)
            it = Item(m.name, m, {k.split("\0")[0]: wear.slot_wear(k.split("\0")[0]) for k in m.parts})
            items.append(it)
            rec["hulls"][p[0]] = {"id": it.id, "triangles": it.record["Triangles"], "vertices": {k: v[4] for k, v in m.parts.items()}, "walls": dict(walls)}
            print("%-20s %s  %d triangles, walls %s" % (p[0], it.id, it.record["Triangles"], dict(walls)))
            continue
        ex = EXTRA[""] + EXTRA.get(p[0], [])
        res, used = parts.cut(p, [b for _n, b in boxes] + ex)
        if used:
            rec["cuts"][p[0]] = {"boxes": [u for u in used if u < len(boxes)], "extra": [u - len(boxes) for u in used if u >= len(boxes)],
                                 "vertices": max(len(P) for _m, P, _J, _U, _N in res)}
        print("%-20s %s  %s" % (p[0], p[1], "%d boxes, %d vertices" % (len(used), rec["cuts"][p[0]]["vertices"]) if used else "as it is"))
    print("%.1f MB" % (write(out, items) / 1e6))
    json.dump(rec, open(os.path.join(DATA, "r44_station.json"), "w"), indent=1)
    if "--write-ids" in sys.argv:
        q = os.path.join(HERE, "ids.json")
        d = json.load(open(q, encoding="utf-8"))
        d["meshes"].update({it.key: it.id for it in items})
        json.dump(d, open(q, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return items


if __name__ == "__main__":
    main()
