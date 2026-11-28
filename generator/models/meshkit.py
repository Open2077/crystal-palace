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
