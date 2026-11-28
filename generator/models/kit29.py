"""kit29 (r29): geometry helpers shared by the r29 models (the Sky Deck's dome, the Christmas tree and its train, the
NCART props, the map boards), on top of meshkit. Everything in the GAME frame (x east, y north, z up, metres).
Deterministic: no randomness here (the models seed their own).
"""
import math

import numpy as np


def _v(p):
    return np.asarray(p, dtype=np.float64)


def unit(v):
    v = _v(v)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def quad(mesh, mat, p0, p1, p2, p3, two_sided=False, uv=None):
    """A flat quad p0-p1-p2-p3 (counter-clockwise seen from the side its normal points to); two_sided adds the back."""
    pts = [_v(p0), _v(p1), _v(p2), _v(p3)]
    n = unit(np.cross(pts[1] - pts[0], pts[3] - pts[0]))
    if np.linalg.norm(n) < 1e-9:
        n = unit(np.cross(pts[2] - pts[1], pts[0] - pts[1]))
    uvs = uv or [(0, 1), (1, 1), (1, 0), (0, 0)]
    mesh.add(mat, pts, [n] * 4, [(0, 1, 2), (0, 2, 3)], uv=uvs)
    if two_sided:
        mesh.add(mat, pts, [-n] * 4, [(0, 2, 1), (0, 3, 2)], uv=uvs)


def tri(mesh, mat, p0, p1, p2, two_sided=False):
    pts = [_v(p0), _v(p1), _v(p2)]
    n = unit(np.cross(pts[1] - pts[0], pts[2] - pts[0]))
    mesh.add(mat, pts, [n] * 3, [(0, 1, 2)])
    if two_sided:
        mesh.add(mat, pts, [-n] * 3, [(0, 2, 1)])


def beam(mesh, mat, a, b, up, w, d, caps=True, offset=0.0):
    """A rectangular bar from a to b: w across (square to the bar and to `up`), d along `up`, its centre line `offset`
    along `up` from the line a-b. Hard edges (flat faces)."""
    a, b, up = _v(a), _v(b), unit(up)
    ax = b - a
    L = np.linalg.norm(ax)
    if L < 1e-6:
        return
    t = ax / L
    up = unit(up - np.dot(up, t) * t)
    s = np.cross(t, up)
    a = a + up * offset
    b = b + up * offset
    hw, hd = w / 2.0, d / 2.0
    c = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]
    ra = [a + s * x + up * y for x, y in c]
    rb = [b + s * x + up * y for x, y in c]
    # r29b: wound counter-clockwise seen from outside (they were the other way: every beam drew inside out in the game)
    for k in range(4):
        k2 = (k + 1) % 4
        quad(mesh, mat, ra[k], rb[k], rb[k2], ra[k2])
    if caps:
        quad(mesh, mat, ra[0], ra[1], ra[2], ra[3])
        quad(mesh, mat, rb[3], rb[2], rb[1], rb[0])


def tube(mesh, mat, pts, r, n=8, closed=False, smooth=True, caps=True):
    """A round tube along the polyline pts (radius r, n sides); smooth normals. A loop when closed; otherwise its ends
    are capped with flat discs (r29c: they were open -- a sleeve, a moustache or a rail end showed its hollow inside)."""
    pts = [_v(p) for p in pts]
    m = len(pts)
    rings = []
    prev_u = None
    for i in range(m):
        if closed:
            t = unit(pts[(i + 1) % m] - pts[(i - 1) % m])
        else:
            t = unit(pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)])
        if prev_u is None:
            a = np.array([0, 0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])
            u = unit(np.cross(t, a))
        else:
            u = unit(prev_u - np.dot(prev_u, t) * t)
        v = np.cross(t, u)
        prev_u = u
        rings.append([(pts[i] + r * (math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * v),
                       math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * v) for k in range(n)])
    pos, nrm, tris = [], [], []
    for ring in rings:
        for p, nn in ring:
            pos.append(p)
            nrm.append(nn)
    segs = m if closed else m - 1
    for i in range(segs):
        i2 = (i + 1) % m
        for k in range(n):
            k2 = (k + 1) % n
            a0, a1, b0, b1 = i * n + k, i * n + k2, i2 * n + k, i2 * n + k2
            tris += [(a0, b1, b0), (a0, a1, b1)]      # r29b: counter-clockwise from outside (they wound inwards)
    mesh.add(mat, pos, nrm, tris)
    if caps and not closed and m >= 2:
        for end, ring, sg in ((0, rings[0], -1.0), (m - 1, rings[-1], 1.0)):
            t = unit(pts[min(end + 1, m - 1)] - pts[max(end - 1, 0)]) * sg
            cpos = [pts[end]] + [p for p, _ in ring]
            # the ring runs counter-clockwise about the tube's direction: (centre, k, k+1) faces along it, the far end's
            # way; the near end's cap takes (centre, k+1, k)
            ctri = [(0, 1 + k, 1 + (k + 1) % n) if sg > 0 else (0, 1 + (k + 1) % n, 1 + k) for k in range(n)]
            mesh.add(mat, cpos, [t] * len(cpos), ctri)


def lathe(mesh, mat, profile, n=24, a0=0.0, a1=360.0, center=(0, 0, 0), smooth=True, cap_top=False, cap_bottom=False,
          ends=False):
    """A surface of revolution about the z axis through center: profile = [(r, z), ...] from bottom to top. Its outside is
    on the right of travel in the (r, z) plane: walked up it faces out, walked down it faces in, walked outwards it faces
    down, inwards up. ends (a partial sweep): close both ends with the profile's polygon (r29c)."""
    cx, cy, cz = center
    full = abs((a1 - a0) - 360.0) < 1e-9
    if not smooth:      # r29c: hard edges -- every segment its own strip, flat across the profile
        for j in range(len(profile) - 1):
            if math.hypot(profile[j + 1][0] - profile[j][0], profile[j + 1][1] - profile[j][1]) > 1e-9:
                lathe(mesh, mat, [profile[j], profile[j + 1]], n=n, a0=a0, a1=a1, center=center)
        if ends and not full:
            _lathe_ends(mesh, mat, profile, a0, a1, center)
        return
    nu = n if full else n + 1
    pos, nrm, tris = [], [], []
    m = len(profile)
    # profile normals (in the r-z plane): perpendicular to the profile's tangent, pointing outwards
    pn = []
    for j in range(m):
        r0, z0 = profile[max(j - 1, 0)]
        r1, z1 = profile[min(j + 1, m - 1)]
        dr, dz = r1 - r0, z1 - z0
        L = math.hypot(dr, dz) or 1.0
        pn.append((dz / L, -dr / L))
    for i in range(nu):
        th = math.radians(a0 + (a1 - a0) * i / n)
        c, s = math.cos(th), math.sin(th)
        for j, (r, z) in enumerate(profile):
            pos.append((cx + r * c, cy + r * s, cz + z))
            nrm.append((pn[j][0] * c, pn[j][0] * s, pn[j][1]))
    for i in range(n):
        i2 = (i + 1) % nu if full else i + 1
        for j in range(m - 1):
            a, b, c2, d = i * m + j, i2 * m + j, i2 * m + j + 1, i * m + j + 1
            tris += [(a, b, c2), (a, c2, d)]
    mesh.add(mat, pos, nrm, tris)
    for cap, (r, z), sg in ((cap_bottom, profile[0], -1.0), (cap_top, profile[-1], 1.0)):
        if not cap or r < 1e-6:
            continue
        cpos = [(cx, cy, cz + z)] + [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
                                       cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)), cz + z) for k in range(n + 1)]
        ctri = [(0, k + 2, k + 1) if sg < 0 else (0, k + 1, k + 2) for k in range(n)]
        mesh.add(mat, cpos, [(0, 0, sg)] * len(cpos), ctri)
    if ends and not full:
        _lathe_ends(mesh, mat, profile, a0, a1, center)


def _lathe_ends(mesh, mat, profile, a0, a1, center):
    """Close a partial lathe's two ends with its profile's polygon (a fan from its middle), facing out of the solid."""
    cx, cy, cz = center
    m = len(profile)
    if m >= 3:
        for th_deg, sg in ((a0, -1.0), (a1, 1.0)):
            th = math.radians(th_deg)
            c, s_ = math.cos(th), math.sin(th)
            want = np.array([-s_, c, 0.0]) * sg            # the sweep's direction at the end, outwards from the solid
            poly = [np.array([cx + r * c, cy + r * s_, cz + z]) for r, z in profile]
            ctr = np.mean(poly, axis=0)
            epos, etri = [ctr] + poly, []
            for j in range(m):
                a_, b_ = 1 + j, 1 + (j + 1) % m
                fn = np.cross(epos[a_] - ctr, epos[b_] - ctr)
                etri.append((0, a_, b_) if np.dot(fn, want) >= 0 else (0, b_, a_))
            mesh.add(mat, epos, [want] * len(epos), etri)


def ball(mesh, mat, c, r, nu=16, nv=10):
    """A sphere (smooth), poles on z."""
    prof = [(r * math.cos(math.pi * (j / nv - 0.5)), r * math.sin(math.pi * (j / nv - 0.5))) for j in range(nv + 1)]
    lathe(mesh, mat, prof, n=nu, center=c)


def annulus(mesh, mat, center, r0, r1, n=48, up=True, a0=0.0, a1=360.0):
    """A flat ring (or disc when r0 = 0) at center's height, facing up (or down)."""
    cx, cy, cz = center
    pos, tris = [], []
    full = abs((a1 - a0) - 360.0) < 1e-9
    nu = n if full else n + 1
    for i in range(nu):
        th = math.radians(a0 + (a1 - a0) * i / n)
        pos.append((cx + r0 * math.cos(th), cy + r0 * math.sin(th), cz))
        pos.append((cx + r1 * math.cos(th), cy + r1 * math.sin(th), cz))
    for i in range(n):
        i2 = (i + 1) % nu if full else i + 1
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i2 + 1, 2 * i2
        tris += [(a, b, c), (a, c, d)] if up else [(a, c, b), (a, d, c)]
    mesh.add(mat, pos, [(0, 0, 1.0 if up else -1.0)] * len(pos), tris)


def cyl_band(mesh, mat, center, r, z0, z1, n=48, outward=True, a0=0.0, a1=360.0, lip=0.0):
    """A vertical cylindrical band of radius r from z0 to z1 (relative to center's z), facing out (or in). lip: flat
    rings that wide at both edges, inwards (an outward band) facing down at z0 and up at z1 -- they close the gap to the
    surface the band sits on (r29c)."""
    cx, cy, cz = center
    full = abs((a1 - a0) - 360.0) < 1e-9
    nu = n if full else n + 1
    pos, nrm, tris = [], [], []
    for i in range(nu):
        th = math.radians(a0 + (a1 - a0) * i / n)
        c, s = math.cos(th), math.sin(th)
        sg = 1.0 if outward else -1.0
        pos += [(cx + r * c, cy + r * s, cz + z0), (cx + r * c, cy + r * s, cz + z1)]
        nrm += [(sg * c, sg * s, 0), (sg * c, sg * s, 0)]
    for i in range(n):
        i2 = (i + 1) % nu if full else i + 1
        a, b, c2, d = 2 * i, 2 * i2, 2 * i2 + 1, 2 * i + 1
        tris += [(a, b, c2), (a, c2, d)] if outward else [(a, c2, b), (a, d, c2)]
    mesh.add(mat, pos, nrm, tris)
    if lip > 0:
        rin = r - lip if outward else r + lip
        lo_, hi_ = min(r, rin), max(r, rin)
        annulus(mesh, mat, (cx, cy, cz + z0), lo_, hi_, n=n, up=False, a0=a0, a1=a1)
        annulus(mesh, mat, (cx, cy, cz + z1), lo_, hi_, n=n, up=True, a0=a0, a1=a1)


def counts(mesh):
    """{material: vertices} -- the importer's limit is 65,535 per part."""
    out = {}
    for name, part in mesh.parts.items():
        out[name] = part[4] if isinstance(part, list) and len(part) > 4 else None
    return out
