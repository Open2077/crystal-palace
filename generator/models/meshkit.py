"""meshkit (r15): small procedural mesh toolkit for the Crystal Palace's custom models, written out as glTF binaries
(.glb) for NCWE Studio's model import (ncwe_import_model). Everything is built in the GAME frame (x east, y north,
z up, metres) and converted to glTF's Y-up frame on write ((x, y, z) -> (x, z, -y)); NCWE turns glTF Y-up back into
the game frame, so a model imported with pivot "original" keeps exactly these coordinates.

Materials are glTF PBR factors. NCWE's importer makes a material whose name contains "glass" (and has no colour
texture) a Glass material (base\\materials\\glass.mt, tinted by the base colour), every other one a Standard
material (metal_base.remt: colour, roughness, metalness, emissive).
Deterministic: noise comes from fixed seeds.
"""
import json
import math
import struct

import numpy as np


class Material:
    def __init__(self, name, color, rough=0.6, metal=0.0, emissive=None, double=False, alpha=1.0, texture=None,
                 emissive_map=False):
        self.name, self.color, self.rough, self.metal = name, tuple(color), rough, metal
        self.emissive, self.double, self.alpha = emissive, double, alpha
        self.texture = texture      # r21: PNG bytes for the base colour (glTF baseColorTexture, UV set 0), or None
        # r30: the texture also masks the glow (glTF emissiveTexture): only its bright parts shine, as the stars of a
        # night sky do, instead of the whole surface glowing in the emissive colour
        self.emissive_map = bool(emissive_map)


class Mesh:
    """Triangles grouped by material. add() takes positions (n, 3), normals (n, 3) and triangles (m, 3)."""

    def __init__(self, name):
        self.name = name
        self.parts = {}          # material name -> [positions list, normals list, uv list, index list, vertex count]
        self.mats = {}

    def add(self, mat, pos, nrm, tri, uv=None):
        pos = np.asarray(pos, dtype=np.float64).reshape(-1, 3)
        nrm = np.asarray(nrm, dtype=np.float64).reshape(-1, 3)
        tri = np.asarray(tri, dtype=np.int64).reshape(-1, 3)
        if uv is None:
            uv = np.zeros((len(pos), 2))
        n = np.linalg.norm(nrm, axis=1, keepdims=True)
        n[n < 1e-12] = 1.0
        nrm = nrm / n
        self.mats[mat.name] = mat
        part = self.parts.setdefault(mat.name, [[], [], [], [], 0])
        part[0].append(pos)
        part[1].append(nrm)
        part[2].append(np.asarray(uv, dtype=np.float64).reshape(-1, 2))
        part[3].append(tri + part[4])
        part[4] += len(pos)

    def add_smooth(self, mat, pos, tri, uv=None, flip=False):
        """Triangles with normals averaged over shared vertices (area weighted)."""
        pos = np.asarray(pos, dtype=np.float64).reshape(-1, 3)
        tri = np.asarray(tri, dtype=np.int64).reshape(-1, 3)
        if flip:
            tri = tri[:, ::-1]
        a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
        fn = np.cross(b - a, c - a)
        nrm = np.zeros_like(pos)
        for k in range(3):
            np.add.at(nrm, tri[:, k], fn)
        self.add(mat, pos, nrm, tri, uv)

    def add_flat(self, mat, pos, tri, flip=False):
        """Every triangle with its own three vertices and face normal (hard edges)."""
        pos = np.asarray(pos, dtype=np.float64).reshape(-1, 3)
        tri = np.asarray(tri, dtype=np.int64).reshape(-1, 3)
        if flip:
            tri = tri[:, ::-1]
        p = pos[tri.reshape(-1)]
        a, b, c = p[0::3], p[1::3], p[2::3]
        fn = np.cross(b - a, c - a)
        nrm = np.repeat(fn, 3, axis=0)
        self.add(mat, p, nrm, np.arange(len(p)).reshape(-1, 3))

    def merge(self, other, offset=(0, 0, 0), yaw=0.0, scale=1.0):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        sc = np.array(scale if isinstance(scale, (tuple, list)) else (scale, scale, scale), dtype=np.float64)
        for mname, (P_, N_, U_, T_, _) in other.parts.items():
            mat = other.mats[mname]
            for p_, n_, u_, t_ in zip(P_, N_, U_, T_):
                base = t_.min() if len(t_) else 0
                pp = (p_ * sc) @ R.T + np.array(offset)
                nn = (n_ / sc) @ R.T
                self.add(mat, pp, nn, t_ - base, u_)

    def cut_box(self, cx, cy, yaw, x0, x1, y0, y1, z0=-1e9, z1=1e9):
        """Everything inside a box taken out (r42: a lift's shaft through a model): its middle's place (cx, cy), turned by
        yaw (deg), its sides x0..x1, y0..y1 from there in its own frame, z0..z1 up. Triangles across its faces are cut on
        them, their normals and texture places kept along the cut. Returns how many triangles it touched."""
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        ax, ay = np.array([c, s, 0.0]), np.array([-s, c, 0.0])
        o = np.array([cx, cy, 0.0])
        # inside = every plane's value >= 0
        planes = [(ax, x0 + ax @ o, 1.0), (ax, x1 + ax @ o, -1.0), (ay, y0 + ay @ o, 1.0), (ay, y1 + ay @ o, -1.0),
                  (np.array([0, 0, 1.0]), z0, 1.0), (np.array([0, 0, 1.0]), z1, -1.0)]

        def val(p, pl):
            return pl[2] * (p[..., :3] @ pl[0] - pl[1])

        def clip(poly, pl, keep):                  # the side of a plane of a convex polygon (n, 8); keep +1 inside, -1 outside
            d = keep * val(poly, pl)
            out = []
            for k in range(len(poly)):
                a_, b_, da, db = poly[k - 1], poly[k], d[k - 1], d[k]
                if (da >= 0) != (db >= 0):
                    out.append(a_ + (b_ - a_) * (da / (da - db)))
                if db >= 0:
                    out.append(b_)
            return np.array(out)

        touched = 0
        for mname, part in list(self.parts.items()):
            P_, N_, U_, T_ = (np.concatenate(x) for x in part[:4])
            V = np.concatenate([P_, N_, U_], axis=1)
            Q = V[T_]                                                        # (m, 3, 8)
            d = np.stack([val(Q, pl) for pl in planes], axis=0)              # (6, m, 3)
            clear = np.any(np.all(d <= 1e-9, axis=2), axis=0)                # wholly outside one plane
            if clear.all():
                continue
            touched += int((~clear).sum())
            new = []
            for q in Q[~clear]:
                rest = q
                for pl in planes:
                    out = clip(rest, pl, -1.0)
                    if len(out) >= 3:
                        new += [(out[0], out[k], out[k + 1]) for k in range(1, len(out) - 1)]
                    rest = clip(rest, pl, 1.0)
                    if len(rest) < 3:
                        break
            keep = T_[clear]
            used, inv = np.unique(keep.reshape(-1), return_inverse=True)
            pos, nrm, uv, tri = P_[used], N_[used], U_[used], inv.reshape(-1, 3)
            if new:
                W = np.array(new).reshape(-1, 8)
                e = np.cross(W[1::3, :3] - W[0::3, :3], W[2::3, :3] - W[0::3, :3])
                ok = np.repeat(np.linalg.norm(e, axis=1) > 1e-10, 3)          # no slivers without an area
                W = W[ok]
                tri = np.concatenate([tri, len(pos) + np.arange(len(W)).reshape(-1, 3)])
                pos, nrm, uv = (np.concatenate([a_, W[:, i:j]]) for a_, i, j in ((pos, 0, 3), (nrm, 3, 6), (uv, 6, 8)))
            if len(tri):
                n_ = np.linalg.norm(nrm, axis=1, keepdims=True)
                n_[n_ < 1e-12] = 1.0
                self.parts[mname] = [[pos], [nrm / n_], [uv], [tri], len(pos)]
            else:
                del self.parts[mname]
        return touched

    def counts(self):
        v = sum(p[4] for p in self.parts.values())
        t = sum(sum(len(x) for x in p[3]) for p in self.parts.values())
        return v, t

    def bounds(self):
        allp = np.concatenate([np.concatenate(p[0]) for p in self.parts.values()])
        return allp.min(axis=0), allp.max(axis=0)

    # ------------------------------------------------------------------------------------------ glTF binary
    def write_glb(self, path):
        bin_ = bytearray()
        views, accessors, prims, materials = [], [], [], []
        images, textures = [], []

        def push(arr, target, comp, typ, minmax=False):
            while len(bin_) % 4:
                bin_.append(0)
            off = len(bin_)
            data = arr.tobytes()
            bin_.extend(data)
            views.append({"buffer": 0, "byteOffset": off, "byteLength": len(data), "target": target})
            acc = {"bufferView": len(views) - 1, "componentType": comp, "count": int(arr.shape[0]), "type": typ}
            if minmax:
                acc["min"] = [float(x) for x in arr.min(axis=0)]
                acc["max"] = [float(x) for x in arr.max(axis=0)]
            accessors.append(acc)
            return len(accessors) - 1

        for mi, (mname, (P_, N_, U_, T_, _)) in enumerate(self.parts.items()):
            m = self.mats[mname]
            pos = np.concatenate(P_)
            nrm = np.concatenate(N_)
            uv = np.concatenate(U_)
            tri = np.concatenate(T_)
            gpos = np.stack([pos[:, 0], pos[:, 2], -pos[:, 1]], axis=1).astype(np.float32)
            gnrm = np.stack([nrm[:, 0], nrm[:, 2], -nrm[:, 1]], axis=1).astype(np.float32)
            ip = push(gpos, 34962, 5126, "VEC3", True)
            inn = push(gnrm, 34962, 5126, "VEC3")
            iuv = push(uv.astype(np.float32), 34962, 5126, "VEC2")
            ii = push(tri.reshape(-1).astype(np.uint32), 34963, 5125, "SCALAR")
            prims.append({"attributes": {"POSITION": ip, "NORMAL": inn, "TEXCOORD_0": iuv}, "indices": ii, "material": mi})
            md = {"name": m.name, "pbrMetallicRoughness": {"baseColorFactor": [m.color[0], m.color[1], m.color[2], m.alpha],
                                                            "metallicFactor": m.metal, "roughnessFactor": m.rough},
                  "doubleSided": bool(m.double)}
            if m.emissive is not None:
                md["emissiveFactor"] = [float(x) for x in m.emissive]
            if m.texture is not None:           # r21: an embedded PNG (the importer converts it to a game texture)
                while len(bin_) % 4:
                    bin_.append(0)
                off = len(bin_)
                bin_.extend(m.texture)
                views.append({"buffer": 0, "byteOffset": off, "byteLength": len(m.texture)})
                images.append({"bufferView": len(views) - 1, "mimeType": "image/png", "name": m.name})
                textures.append({"source": len(images) - 1, "sampler": 0})
                md["pbrMetallicRoughness"]["baseColorTexture"] = {"index": len(textures) - 1, "texCoord": 0}
                if m.emissive_map and m.emissive is not None:
                    md["emissiveTexture"] = {"index": len(textures) - 1, "texCoord": 0}
            materials.append(md)
        while len(bin_) % 4:
            bin_.append(0)
        doc = {"asset": {"version": "2.0", "generator": "crystal-palace meshkit r15"},
               "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": self.name}],
               "meshes": [{"name": self.name, "primitives": prims}], "materials": materials,
               "buffers": [{"byteLength": len(bin_)}], "bufferViews": views, "accessors": accessors}
        if images:
            doc["images"], doc["textures"] = images, textures
            doc["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}]
        js = json.dumps(doc, separators=(",", ":")).encode("utf-8")
        while len(js) % 4:
            js += b" "
        total = 12 + 8 + len(js) + 8 + len(bin_)
        with open(path, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, total))
            f.write(struct.pack("<II", len(js), 0x4E4F534A))
            f.write(js)
            f.write(struct.pack("<II", len(bin_), 0x004E4942))
            f.write(bytes(bin_))
        return path


# ---------------------------------------------------------------------------------------------- primitives
def grid_tris(nu, nv, wrap_u=False):
    """Triangles of an nu x nv vertex grid (index = i * nv + j); wrap_u joins the last row of u to the first."""
    tris = []
    iu = nu if wrap_u else nu - 1
    for i in range(iu):
        i2 = (i + 1) % nu
        for j in range(nv - 1):
            a, b, c, d = i * nv + j, i2 * nv + j, i2 * nv + j + 1, i * nv + j + 1
            tris.append((a, b, c))
            tris.append((a, c, d))
    return np.array(tris, dtype=np.int64)


def surface(fn, nu, nv, wrap_u=False):
    """Vertices fn(u, v) for u in [0, 1] (nu, or nu steps of a closed loop) and v in [0, 1] (nv), and triangles."""
    us = np.arange(nu) / nu if wrap_u else np.linspace(0.0, 1.0, nu)
    vs = np.linspace(0.0, 1.0, nv)
    pts = np.array([fn(u, v) for u in us for v in vs], dtype=np.float64)
    return pts, grid_tris(nu, nv, wrap_u)


def sphere(center, radius, nu=32, nv=16, squash=(1, 1, 1), disp=None):
    """A closed sphere: u around (CCW seen from above), v from the bottom pole to the top pole; outward normals."""
    cx, cy, cz = center

    def f(u, v):
        th, ph = 2 * math.pi * u, math.pi * (v - 0.5)
        d = np.array([math.cos(ph) * math.cos(th), math.cos(ph) * math.sin(th), math.sin(ph)])
        r = radius * (1.0 + (disp(d) if disp else 0.0))
        return (cx + r * d[0] * squash[0], cy + r * d[1] * squash[1], cz + r * d[2] * squash[2])
    return surface(f, nu, nv, wrap_u=True)


def frustum(p0, p1, r0, r1, n=16, caps=(True, True)):
    """A cylinder or cone from p0 (radius r0) to p1 (radius r1) with flat caps; returns (pos, tri) for add_flat."""
    p0, p1 = np.array(p0, dtype=np.float64), np.array(p1, dtype=np.float64)
    ax = p1 - p0
    L = np.linalg.norm(ax)
    w = ax / L
    a = np.array([1.0, 0, 0]) if abs(w[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(w, a)
    u /= np.linalg.norm(u)
    v = np.cross(w, u)
    pos, tri = [], []
    ring0 = [p0 + r0 * (math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * v) for k in range(n)]
    ring1 = [p1 + r1 * (math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * v) for k in range(n)]
    pos = ring0 + ring1 + [p0, p1]
    for k in range(n):
        k2 = (k + 1) % n
        tri += [(k, k2, n + k2), (k, n + k2, n + k)]
        if caps[0]:
            tri.append((2 * n, k2, k))
        if caps[1]:
            tri.append((2 * n + 1, n + k, n + k2))
    return np.array(pos), np.array(tri)


def frustum_smooth(mesh, mat, p0, p1, r0, r1, n=16, caps=(True, True)):
    """frustum with smooth sides and flat caps (sides and caps as separate vertex sets)."""
    p0, p1 = np.array(p0, dtype=np.float64), np.array(p1, dtype=np.float64)
    ax = p1 - p0
    L = np.linalg.norm(ax)
    w = ax / L
    a = np.array([1.0, 0, 0]) if abs(w[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(w, a)
    u /= np.linalg.norm(u)
    v = np.cross(w, u)
    slope = (r0 - r1) / L
    pos, nrm, tri = [], [], []
    for k in range(n):
        t = 2 * math.pi * k / n
        d = math.cos(t) * u + math.sin(t) * v
        nn = d + slope * w
        pos += [p0 + r0 * d, p1 + r1 * d]
        nrm += [nn, nn]
    for k in range(n):
        k2 = (k + 1) % n
        a0, a1, b0, b1 = 2 * k, 2 * k + 1, 2 * k2, 2 * k2 + 1
        tri += [(a0, b0, b1), (a0, b1, a1)]
    mesh.add(mat, pos, nrm, tri)
    for end, (pc, rc, sg) in enumerate(((p0, r0, -1.0), (p1, r1, 1.0))):
        if not caps[end] or rc <= 1e-6:
            continue
        cpos = [pc] + [pc + rc * (math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * v) for k in range(n)]
        ctri = [(0, 1 + (k + 1) % n, 1 + k) if sg < 0 else (0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
        mesh.add(mat, cpos, [w * sg] * len(cpos), ctri)


def box(mesh, mat, c, size, yaw=0.0):
    """An axis-aligned (then yawed about z) box with hard edges."""
    hx, hy, hz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
    cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    R = np.array([[cs, -sn, 0], [sn, cs, 0], [0, 0, 1]])
    corners = np.array([(x, y, z) for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)]) @ R.T + np.array(c)
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    tri = []
    for a, b, cc, d in faces:
        tri += [(a, b, cc), (a, cc, d)]
    # r29b: the faces above wind clockwise seen from outside -- every box drew inside out in the game (its near faces
    # culled, its far faces seen from within: the Christmas train's cab and frames "missing"). Flipped: counter-clockwise
    # from outside, the glTF front face, normals outward.
    mesh.add_flat(mat, corners, tri, flip=True)


def torus(center, R, r, nu=24, nv=10, axis_z=True):
    cx, cy, cz = center

    def f(u, v):
        th, ph = 2 * math.pi * u, 2 * math.pi * v
        x = (R + r * math.cos(ph)) * math.cos(th)
        y = (R + r * math.cos(ph)) * math.sin(th)
        z = r * math.sin(ph)
        return (cx + x, cy + y, cz + z)
    pts, _ = surface(f, nu, nv + 1)
    tri = grid_tris(nu, nv + 1, wrap_u=True)
    return pts, tri


class Noise:
    """Smooth value noise on a periodic lattice (deterministic)."""

    def __init__(self, seed, size=64):
        rng = np.random.default_rng(seed)
        self.g = rng.random((size, size, size))
        self.n = size

    def __call__(self, x, y, z=0.0):
        n = self.n
        xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
        xf, yf, zf = x - xi, y - yi, z - zi
        sx, sy, sz = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf), zf * zf * (3 - 2 * zf)
        acc = 0.0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (sx if dx else 1 - sx) * (sy if dy else 1 - sy) * (sz if dz else 1 - sz)
                    acc += w * self.g[(xi + dx) % n, (yi + dy) % n, (zi + dz) % n]
        return acc

    def fbm(self, x, y, z=0.0, octaves=4):
        a, f, s, norm = 1.0, 1.0, 0.0, 0.0
        for _ in range(octaves):
            s += a * self(x * f, y * f, z * f)
            norm += a
            a *= 0.5
            f *= 2.0
        return s / norm


# ---------------------------------------------------------------------------------------------- r37: trim helpers
def _ear_clip(poly):
    """Triangles (index triples) of a simple polygon given counter-clockwise as (n, 2) points."""
    pts = np.asarray(poly, dtype=np.float64)
    idx = list(range(len(pts)))
    tris = []

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def inside(p_, a, b, c):
        return cross(a, b, p_) >= -1e-12 and cross(b, c, p_) >= -1e-12 and cross(c, a, p_) >= -1e-12

    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        n = len(idx)
        for k in range(n):
            i0, i1, i2 = idx[(k - 1) % n], idx[k], idx[(k + 1) % n]
            a, b, c = pts[i0], pts[i1], pts[i2]
            if cross(a, b, c) <= 1e-14:
                continue                                    # reflex or flat: not an ear
            if any(inside(pts[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                continue
            tris.append((i0, i1, i2))
            idx.pop(k)
            break
        else:
            break                                           # degenerate: give up on the rest
    if len(idx) == 3:
        tris.append(tuple(idx))
    return tris


def signed_area(poly):
    pts = np.asarray(poly, dtype=np.float64)
    x, y = pts[:, 0], pts[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def ccw(poly):
    """The polygon's points counter-clockwise."""
    return list(poly) if signed_area(poly) > 0 else list(poly)[::-1]


def cbox(mesh, mat, c, size, ch=0.01, yaw=0.0, pitch=0.0, roll=0.0):
    """A box with every edge chamfered by ch (flat faces, hard edges): 6 faces, 12 bevels, 8 corner triangles.
    yaw about z, then pitch about the box's own x (front +y up), then roll about its y, all in degrees."""
    hx, hy, hz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
    ch = max(0.0, min(ch, hx * 0.49, hy * 0.49, hz * 0.49))
    if ch <= 1e-6:
        box(mesh, mat, c, size, yaw)
        return
    V = {}

    def v(sx, sy, sz, ax):
        # a corner (sx, sy, sz signs) cut back along axis ax
        p_ = [sx * hx, sy * hy, sz * hz]
        for k in range(3):
            if k != ax:
                p_[k] -= (sx, sy, sz)[k] * ch
        return tuple(p_)
    corners = [(sx, sy, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    faces = []
    # main faces: for axis ax and sign s, the 4 corner points cut back along ax
    for ax in range(3):
        for s in (-1, 1):
            quad = [cc for cc in corners if cc[ax] == s]
            pts = [v(cc[0], cc[1], cc[2], ax) for cc in quad]
            faces.append(pts)
    # bevels: for every edge (two axes fixed), a quad between the two faces' points
    for ax in range(3):                       # the edge runs along ax
        o1, o2 = [k for k in range(3) if k != ax]
        for s1 in (-1, 1):
            for s2 in (-1, 1):
                q = []
                for sa in (-1, 1):
                    cc = [0, 0, 0]
                    cc[ax], cc[o1], cc[o2] = sa, s1, s2
                    q.append(v(cc[0], cc[1], cc[2], o1))
                    q.append(v(cc[0], cc[1], cc[2], o2))
                faces.append(q)
    for cc in corners:
        faces.append([v(cc[0], cc[1], cc[2], k) for k in range(3)])
    R = _rot(yaw, pitch, roll)
    cen = np.array(c, dtype=np.float64)
    pos, tri = [], []
    for f in faces:
        P_ = np.array(f, dtype=np.float64)
        ctr = P_.mean(axis=0)
        # order the face's points around its centre, counter-clockwise seen from outside (the normal: the centre's way)
        nrm = ctr / (np.linalg.norm(ctr) + 1e-12)
        a_ = P_[0] - ctr
        a_ /= np.linalg.norm(a_) + 1e-12
        b_ = np.cross(nrm, a_)
        ang = [math.atan2(float(np.dot(p_ - ctr, b_)), float(np.dot(p_ - ctr, a_))) for p_ in P_]
        order = [i for _, i in sorted(zip(ang, range(len(P_))))]
        base = len(pos)
        for i in order:
            pos.append(P_[i] @ R.T + cen)
        for k in range(1, len(order) - 1):
            tri.append((base, base + k, base + k + 1))
    mesh.add_flat(mat, np.array(pos), np.array(tri))


def _rot(yaw=0.0, pitch=0.0, roll=0.0):
    cy_, sy_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    Rz = np.array([[cy_, -sy_, 0], [sy_, cy_, 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Ry = np.array([[cr, 0, sr], [0, 1, 0], [-sr, 0, cr]])
    return Rz @ Rx @ Ry


def sweep(mesh, mat, path, profile, normal, closed=False, caps=True):
    """A 2-D profile swept along a polyline lying in a plane, mitred at every corner (frames, mouldings, rails).

    path: (n, 3) points; normal: the plane's front normal N (unit, the profile's b axis); the profile's a axis is
    S = N x T (T the path's direction): for a path going up the left jamb, across the head and down the right jamb of an
    opening seen from the front, S points into the opening. profile: (a, b) points, any winding. closed: the path is a
    loop (no caps). The faces are flat (hard edges); the ends are capped unless caps is False."""
    P_ = np.asarray(path, dtype=np.float64)
    N = np.asarray(normal, dtype=np.float64)
    N = N / np.linalg.norm(N)
    prof = np.array(ccw(profile), dtype=np.float64)
    n = len(P_)
    segs = []
    for i in range(n - 1 if not closed else n):
        d = P_[(i + 1) % n] - P_[i]
        L = np.linalg.norm(d)
        segs.append(d / L)
    sides = [np.cross(N, T) for T in segs]
    secs = []
    for i in range(n):
        if closed:
            T0, T1 = segs[(i - 1) % n], segs[i % len(segs)]
            S0, S1 = sides[(i - 1) % n], sides[i % len(segs)]
        elif i == 0:
            T0 = T1 = segs[0]
            S0 = S1 = sides[0]
        elif i == n - 1:
            T0 = T1 = segs[-1]
            S0 = S1 = sides[-1]
        else:
            T0, T1, S0, S1 = segs[i - 1], segs[i], sides[i - 1], sides[i]
        Sm = S0 + S1
        Sm /= np.linalg.norm(Sm)
        k = 1.0 / max(0.2, float(np.dot(Sm, S0)))           # the mitre stretches the side axis by 1 / cos(half the turn)
        secs.append(np.array([P_[i] + a_ * Sm * k + b_ * N for a_, b_ in prof]))
    m = len(prof)
    pos, tri = [], []
    nsec = n + (1 if closed else 0)
    for i in range(nsec - 1):
        A_, B_ = secs[i % n], secs[(i + 1) % n]
        for k in range(m):
            k2 = (k + 1) % m
            base = len(pos)
            pos += [A_[k], A_[k2], B_[k2], B_[k]]
            tri += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    mesh.add_flat(mat, np.array(pos), np.array(tri))
    if caps and not closed:
        ct = _ear_clip(prof)
        for end, sec in ((0, secs[0]), (1, secs[-1])):
            tt = [(a, b, c) for a, b, c in ct] if end == 1 else [(a, c, b) for a, b, c in ct]
            mesh.add_flat(mat, sec, np.array(tt))


def prism(mesh, mat, poly, z0, z1, yaw=0.0, offset=(0.0, 0.0, 0.0)):
    """A 2-D polygon (x, y) extruded from z0 to z1 (flat faces), turned by yaw and moved by offset."""
    pts = np.array(ccw(poly), dtype=np.float64)
    m = len(pts)
    R = _rot(yaw)
    off = np.array(offset, dtype=np.float64)

    def w(x, y, z):
        return np.array([x, y, z]) @ R.T + off
    pos, tri = [], []
    for k in range(m):
        k2 = (k + 1) % m
        base = len(pos)
        pos += [w(pts[k][0], pts[k][1], z0), w(pts[k2][0], pts[k2][1], z0), w(pts[k2][0], pts[k2][1], z1),
                w(pts[k][0], pts[k][1], z1)]
        tri += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    mesh.add_flat(mat, np.array(pos), np.array(tri))
    ct = _ear_clip(pts)
    top = np.array([w(x, y, z1) for x, y in pts])
    bot = np.array([w(x, y, z0) for x, y in pts])
    mesh.add_flat(mat, top, np.array(ct))
    mesh.add_flat(mat, bot, np.array([(a, c, b) for a, b, c in ct]))


def extrude_xz(mesh, mat, poly, y0, y1):
    """A flat shape in the x-z plane (a simple polygon, any winding) extruded from y0 to y1 (flat faces, capped)."""
    pts = ccw(poly)                         # counter-clockwise in (x, z)
    m = len(pts)
    pos, tri = [], []
    for k in range(m):
        a, b = pts[k], pts[(k + 1) % m]
        base = len(pos)
        pos += [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])]
        # the side faces outward: CCW (x, z) seen from -y is clockwise, so wind (a0, a1, b1), (a0, b1, b0) reversed
        tri += [(base, base + 2, base + 1), (base, base + 3, base + 2)]
    mesh.add_flat(mat, np.array(pos, dtype=np.float64), np.array(tri))
    ct = _ear_clip(np.array(pts))
    front = np.array([(x, y1, z) for x, z in pts])
    back = np.array([(x, y0, z) for x, z in pts])
    mesh.add_flat(mat, front, np.array([(a, c, b) for a, b, c in ct]))      # +y face
    mesh.add_flat(mat, back, np.array(ct))                                  # -y face
