"""The Penthouse Rotunda's glass vault (r15): over the cinema level's lift deck, from the top of its glass walls (the
deck's rectangle, 6 m up) to the two lift shafts (13 m up), a quarter-ellipse in section -- upright where it meets the
walls, level where it meets the shafts -- frameless glass with gold ribs. Built in the DESIGN frame relative to the
station axis on the cinema floor (CX, CY, D1_Z): build14.py places it there and checks the deck and the shafts
still have these outlines."""
import math

import numpy as np

from meshkit import Material, Mesh

GLASS = Material("rotunda_glass", (0.86, 0.9, 0.94), rough=0.05)
GOLD = Material("rotunda_gold", (1.0, 0.78, 0.36), rough=0.25, metal=1.0)

CX, CY = -15000.0, -5000.0
DECK = (-15012.0, -14987.0, -5009.28, -4990.0)            # x0, x1, y0, y1 (build13 DK_*)
GLS = (-15000.01, -14992.99, -5003.51, -4997.28)           # the Grand Lift's shaft outline (build12)
NLS = (-15007.01, -14999.99, -5002.22, -4995.99)           # the North Lift's
WLS = (-15007.73, -15001.50, -5009.24, -5002.22)           # the West Lift's (r28c), 0.3 m walls: it stands in the vault
Z_WALL, Z_TOP = 6.0, 13.0                                  # above the deck: the walls' top, the vault's top
C = (-15000.0, -4999.75)                                   # a point inside both shafts: every ray from it leaves once


def union_outline():
    """The two shafts' outline (they overlap 2 cm in x): eight corners, counter-clockwise."""
    g, n = GLS, NLS
    return [(n[0], n[2]), (g[0], n[2]), (g[0], g[2]), (g[1], g[2]), (g[1], g[3]), (n[1], g[3]), (n[1], n[3]), (n[0], n[3])]


def ray_hit(poly, ang):
    """Distance from C along angle ang (rad) to the polygon's boundary (the farthest crossing)."""
    d = (math.cos(ang), math.sin(ang))
    best = None
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        ex, ey = b[0] - a[0], b[1] - a[1]
        den = d[0] * ey - d[1] * ex
        if abs(den) < 1e-12:
            continue
        wx, wy = a[0] - C[0], a[1] - C[1]
        t = (wx * ey - wy * ex) / den
        u = (wx * d[1] - wy * d[0]) / den
        if t > 1e-9 and -1e-9 <= u <= 1 + 1e-9:
            best = t if best is None else max(best, t)
    return best


def vault(rows=16, step_deg=2.0):
    rect = [(DECK[0], DECK[2]), (DECK[1], DECK[2]), (DECK[1], DECK[3]), (DECK[0], DECK[3])]
    inner = union_outline()
    angs = set()
    for q in rect + inner:
        angs.add(round(math.atan2(q[1] - C[1], q[0] - C[0]) % (2 * math.pi), 9))
    k = 0.0
    while k < 360.0 - 1e-9:
        angs.add(round(math.radians(k), 9))
        k += step_deg
    angs = sorted(angs)
    # drop near-duplicates (a corner within 0.05 deg of a uniform sample)
    clean = []
    for a in angs:
        if not clean or a - clean[-1] > math.radians(0.05):
            clean.append(a)
    if 2 * math.pi - clean[-1] + clean[0] < math.radians(0.05):
        clean.pop()
    angs = clean
    nu = len(angs)
    pts = np.zeros((nu, rows + 1, 3))
    for i, a in enumerate(angs):
        ro, ri = ray_hit(rect, a), ray_hit(inner, a)
        d = (math.cos(a), math.sin(a))
        for j in range(rows + 1):
            s = j / rows
            f, g = 1.0 - math.cos(math.pi / 2 * s), math.sin(math.pi / 2 * s)
            r = ro + (ri - ro) * f
            pts[i, j] = (C[0] + d[0] * r - CX, C[1] + d[1] * r - CY, Z_WALL + (Z_TOP - Z_WALL) * g)
    return angs, pts


def build():
    m = Mesh("cp_rotunda_vault")
    angs, pts = vault()
    nu, nv = pts.shape[0], pts.shape[1]
    flat = pts.reshape(-1, 3)
    tris = []
    for i in range(nu):
        i2 = (i + 1) % nu
        for j in range(nv - 1):
            a, b, c, d = i * nv + j, i2 * nv + j, i2 * nv + j + 1, i * nv + j + 1
            tris += [(a, b, c), (a, c, d)]
    tris = np.array(tris)
    # outward-facing sheet and an inward-facing one 2 cm inside: glass seen from both sides
    m.add_smooth(GLASS, flat, tris)
    # normals of the outward sheet, to offset the inner sheet
    a_, b_, c_ = flat[tris[:, 0]], flat[tris[:, 1]], flat[tris[:, 2]]
    fn = np.cross(b_ - a_, c_ - a_)
    vn = np.zeros_like(flat)
    for k in range(3):
        np.add.at(vn, tris[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9)
    # which way is out? the vault's normals should point away from the shafts (up/out)
    if np.mean(vn[:, 2]) < 0:
        vn = -vn
        tris = tris[:, ::-1]
        m.parts.clear()
        m.mats.clear()
        m.add_smooth(GLASS, flat, tris)
    m.add_smooth(GLASS, flat - vn * 0.02, tris[:, ::-1])
    # gold ribs: along the loft lines through the deck's corners and every ~22.5 deg, a ring at the walls' top and
    # one round the shafts; each rib a 12 x 10 cm bar just outside the glass
    rib_lines = set()
    corner_angs = [math.atan2(q[1] - C[1], q[0] - C[0]) % (2 * math.pi) for q in
                   [(DECK[0], DECK[2]), (DECK[1], DECK[2]), (DECK[1], DECK[3]), (DECK[0], DECK[3])]]
    for ca in corner_angs + [math.radians(22.5 * k) for k in range(16)]:
        rib_lines.add(int(np.argmin([min(abs(a - ca), 2 * math.pi - abs(a - ca)) for a in angs])))
    grid = pts
    nrm = vn.reshape(nu, nv, 3)

    def bar(p0, p1, n, w=0.12, h=0.10):
        p0, p1, n = np.asarray(p0), np.asarray(p1), np.asarray(n)
        ax = p1 - p0
        L = np.linalg.norm(ax)
        if L < 1e-6:
            return
        ax = ax / L
        side = np.cross(ax, n)
        side /= max(np.linalg.norm(side), 1e-9)
        up = np.cross(side, ax)
        corners = []
        for p in (p0, p1):
            for sx, sy in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
                corners.append(p + side * sx * w / 2 + up * (0.02 + sy * h))
        q = corners
        faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        tri = []
        for a, b, c, d in faces:
            tri += [(a, b, c), (a, c, d)]
        m.add_flat(GOLD, np.array(q), tri)

    for i in sorted(rib_lines):
        for j in range(nv - 1):
            bar(grid[i, j], grid[i, j + 1], (nrm[i, j] + nrm[i, j + 1]) / 2)
    for j in (0, nv - 1):
        for i in range(nu):
            i2 = (i + 1) % nu
            bar(grid[i, j], grid[i2, j], (nrm[i, j] + nrm[i2, j]) / 2, w=0.18 if j == 0 else 0.14, h=0.12)
    # r42: the West Lift's shaft cut out of it, to the middle of its walls (its glass ran on through the cabin's way)
    w = 0.15
    cut = m.cut_box(0.0, 0.0, 0.0, WLS[0] + w - CX, WLS[1] - w - CX, WLS[2] + w - CY, WLS[3] - w - CY)
    assert cut > 0, "the West Lift's shaft does not touch the vault"
    return m, angs, pts


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    m, angs, pts = build()
    v, t = m.counts()
    print(m.name, "vertices", v, "triangles", t, "angles", len(angs), "bounds", [list(np.round(b, 2)) for b in m.bounds()])
    m.write_glb("%s/cp_rotunda_vault.glb" % out)
