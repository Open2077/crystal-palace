"""m_stairs (r37.2): the palace's staircases closed -- solid stringers, glass balustrades on them, closed risers and soffits.

  python3 m_stairs.py <out dir> [--spec <stairs_spec.json>]

The owner (2026-12-02, after r37): "fix all the staircases through the palace the frame of them you can see right
through it at certain angles". The palace's staircases were open frames of game pieces: the 43 floating stairs of the
penthouse mansions (35) and the Staff Residences (8) -- treads hanging free of any stringer, a stepped glass panel every
three treads whose grey frame blocks floated beside them, an 0.85 m slot beside the penthouses' party walls that only
invisible collision filled -- and the server room's spiral stair in the Head Admin Dome: each step a thin floor tile with
another 0.3 m under it, open between the two all round, glass panels on both sides. Seen from the side or from below
they were see-through. Each staircase now gets ONE closed frame made for it (build372.py places them; the treads and
the collision stay as they are):

  ph      a mansion's stair (35): a closed stringer on the open side (its top 6 cm over the nosings, its foot on the
          floor) carrying a continuous glass balustrade and a handrail, the steps carried on to the party wall on the
          other side (each tread's own height, a block into the wall -- the slot the collision filled), a closed riser
          under every nosing, a soffit under the whole flight, an end plate under the landing's edge.
          Origin: the middle of the first riser at the floor; +y up the flight; x across (the wall on +x).
  sr      a Staff Residence's stair (8): the same with a stringer, glass and handrail on both sides.
  spiral  the server room's stair (1): 40 solid steps (each 0.5 m deep, so the flight is one stepped band), helical
          stringers inside and out with glass and a handrail on each, the landing at the room's door as one block, and
          a fascia round the platform's rim (the gap between its floor and its underside). Origin: the dome's middle
          on its floor; axes the world's (angles as the generator's P(th, r): counter-clockwise from +x).

Every face points out (closed solids, no back faces to see through); deterministic; every model < 65535 vertices.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh  # noqa: E402

GRAPHITE = Material("stair satin graphite", (0.085, 0.09, 0.098), rough=0.38, metal=0.6)
SOFFIT = Material("stair soffit matte", (0.045, 0.047, 0.052), rough=0.82, metal=0.1)
RISER = Material("stair riser graphite", (0.06, 0.063, 0.07), rough=0.5, metal=0.4)
STEEL = Material("stair brushed steel rail", (0.60, 0.62, 0.64), rough=0.30, metal=0.92)
GLASS = Material("stair balustrade glass", (0.62, 0.70, 0.74), rough=0.05, metal=0.0, alpha=0.22)
STEP = Material("spiral step dark grey", (0.11, 0.115, 0.125), rough=0.55, metal=0.2)
RED = Material("spiral light red", (1.0, 0.12, 0.08), rough=0.4, emissive=(1.0, 0.08, 0.05))

# the straight stairs (both kinds, from the build: build13.py's and build14_staff.py's floating stairs)
STRAIGHT = {"treads": 24, "rise": 0.252, "run": 1.0 / 3.0, "half": 1.7, "thick": 0.206, "landing_tile": 0.103}
# the penthouses' party wall in the stair's frame: its middle line x = X0 + SLOPE * (y - Y0), 0.15 m either side
PH_WALL = {"x0": 2.50, "y0": 0.1267, "slope": -0.0701, "half": 0.15,
           # r41: what the wall is in the game -- two thin sheets back to back (the wall module is one sheet at its
           # local y = 0.2: NCWE's rays land there from both sides), not a 0.3 m solid. Measured in the stair's frame
           # in all 35 mansions: the nearer sheet at x = SHEET0 + SHEET_SLOPE * y (the other 4 mm behind it). The
           # steps and the soffit stop CLEAR short of it; carried "into the wall's middle" they stood 0.18 m out of
           # the wall in the mansion next door, the soffit (one straight prism) 0.73 m at the top of the flight.
           "sheet0": 2.3542, "sheet_slope": -0.07037, "clear": 0.005}
# the server room's stair (layout r15.server_room: the stair and the landing, the platform's radius and height)
SPIRAL = {"a0": -56.0, "a1": 5.8891120478863925, "r0": 10.7, "r1": 13.0, "steps": 40, "rise": 0.20025,
          "landing": [5.8891120478863925, 21.11105148227873], "platform_r": 10.4, "platform_z": 8.01}

STRINGER_OVER = 0.06       # a stringer's top over the nosing line
GLASS_H = 0.92             # the glass over the stringer's top; the handrail over that
RAIL_H = 0.05


# ---------------------------------------------------------------------------------------------- closed solids
def _solid(m, mat, bottom, top):
    """A closed solid between two rings of points (same count, the same order): side quads, the two caps (convex or
    star-shaped from their centroid), every face turned outward from the solid's centroid."""
    bottom, top = np.asarray(bottom, float), np.asarray(top, float)
    n = len(bottom)
    cen = (bottom.sum(axis=0) + top.sum(axis=0)) / (2.0 * n)
    pos, tri = [], []

    def face(pts):
        pts = [np.asarray(p_, float) for p_ in pts]
        c = sum(pts) / len(pts)
        nrm = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        if np.linalg.norm(nrm) < 1e-12 and len(pts) > 3:
            nrm = np.cross(pts[2] - pts[0], pts[3] - pts[0])
        if np.dot(nrm, c - cen) < 0:
            pts = pts[::-1]
        base = len(pos)
        pos.extend(pts)
        for k in range(1, len(pts) - 1):
            tri.append((base, base + k, base + k + 1))
    for k in range(n):
        k2 = (k + 1) % n
        face([bottom[k], bottom[k2], top[k2], top[k]])
    face(list(bottom))
    face(list(top))
    m.add_flat(mat, np.array(pos), np.array(tri))


def prism_x(m, mat, poly_yz, x0, x1):
    """A polygon in the y-z plane (a convex or star-shaped outline) extruded across x from x0 to x1."""
    _solid(m, mat, [(x0, y, z) for y, z in poly_yz], [(x1, y, z) for y, z in poly_yz])


def block(m, mat, x0, x1, y0, y1, z0, z1):
    prism_x(m, mat, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1)


def band(m, mat, pts_bottom, pts_top, r_in, r_out):
    """A helical band: for each sample (angle a deg, z bottom, z top) a section between radii r_in..r_out; closed."""
    rings = []
    for (a, zb), (_, zt) in zip(pts_bottom, pts_top):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        rings.append([(r_in * c, r_in * s, zb), (r_out * c, r_out * s, zb), (r_out * c, r_out * s, zt),
                      (r_in * c, r_in * s, zt)])
    # consecutive rings joined by quads (4 faces per segment), the two end rings capped
    pos, tri = [], []
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        seg_c = (np.mean(A, axis=0) + np.mean(B, axis=0)) / 2.0
        for k in range(4):
            k2 = (k + 1) % 4
            quad = [np.array(A[k]), np.array(A[k2]), np.array(B[k2]), np.array(B[k])]
            c = sum(quad) / 4.0
            nrm = np.cross(quad[1] - quad[0], quad[2] - quad[0])
            if np.dot(nrm, c - seg_c) < 0:
                quad = quad[::-1]
            base = len(pos)
            pos.extend(quad)
            tri += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    for ring, nxt in ((rings[0], rings[1]), (rings[-1], rings[-2])):
        quad = [np.array(p_) for p_ in ring]
        c = sum(quad) / 4.0
        nrm = np.cross(quad[1] - quad[0], quad[2] - quad[0])
        if np.dot(nrm, c - np.mean(nxt, axis=0)) < 0:        # the cap faces away from the band's next ring
            quad = quad[::-1]
        base = len(pos)
        pos.extend(quad)
        tri += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    m.add_flat(mat, np.array(pos), np.array(tri))


def sector(m, mat, a0, a1, r0, r1, z0, z1, seg_deg=1.0):
    """An annular sector (degrees a0..a1, radii r0..r1) from z0 to z1, closed (its arcs in seg_deg pieces); a full
    turn (a1 - a0 >= 360) is a closed ring with no end faces."""
    full = (a1 - a0) >= 359.999
    n = max(1, int(math.ceil((a1 - a0) / seg_deg)))
    angs = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    pos, tri = [], []

    def put(pts, want):
        """a quad whose normal must point along `want` (a vector)"""
        pts = [np.asarray(p_, float) for p_ in pts]
        nrm = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        if np.dot(nrm, want) < 0:
            pts = pts[::-1]
        base = len(pos)
        pos.extend(pts)
        tri.extend([(base, base + 1, base + 2), (base, base + 2, base + 3)])
    for i in range(n):
        a, b = math.radians(angs[i]), math.radians(angs[i + 1])
        ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
        for z, up in ((z1, 1.0), (z0, -1.0)):
            put([(r0 * ca, r0 * sa, z), (r1 * ca, r1 * sa, z), (r1 * cb, r1 * sb, z), (r0 * cb, r0 * sb, z)], (0.0, 0.0, up))
        mid = ((ca + cb) / 2.0, (sa + sb) / 2.0, 0.0)
        for r, sgn in ((r1, 1.0), (r0, -1.0)):
            put([(r * ca, r * sa, z0), (r * cb, r * sb, z0), (r * cb, r * sb, z1), (r * ca, r * sa, z1)],
                (sgn * mid[0], sgn * mid[1], 0.0))
    if not full:
        for a, sgn in ((angs[0], -1.0), (angs[-1], 1.0)):
            ra = math.radians(a)
            c, s_ = math.cos(ra), math.sin(ra)
            put([(r0 * c, r0 * s_, z0), (r1 * c, r1 * s_, z0), (r1 * c, r1 * s_, z1), (r0 * c, r0 * s_, z1)],
                (-s_ * sgn, c * sgn, 0.0))
    m.add_flat(mat, np.array(pos), np.array(tri))


# ---------------------------------------------------------------------------------------------- the straight stairs
def straight(key, sides, wall=None, P=STRAIGHT):
    """A floating stair's frame. sides: the open sides (-1: -x, +1: +x) that get a stringer with glass and a rail;
    wall: the party wall on +x (PH_WALL) -- the steps carried on into it."""
    m = Mesh(key)
    N, R, G, H, TH = P["treads"], P["rise"], P["run"], P["half"], P["thick"]
    k = R / G
    Y1 = N * G                                     # the last tread's back edge: the landing's edge
    F2 = (N + 1) * R                               # the upper floor (the landing's top)
    nos = lambda y: R + y * k                      # the nosing line
    zt = lambda y: nos(y) + STRINGER_OVER          # a stringer's top
    zs = lambda y: y * k - TH - 0.03               # the soffit's top: 3 cm under every tread's back bottom corner
    zb = lambda y: zs(y) - 0.05                    # the soffit's (and the stringers') bottom
    y_zs0 = (TH + 0.03) / k                        # where the soffit's top meets the floor
    y_zb0 = (TH + 0.08) / k                        # where its bottom does
    stringer = [(0.0, 0.0), (y_zb0, 0.0), (Y1, zb(Y1)), (Y1, zt(Y1)), (0.0, zt(0.0))]
    for sd in sides:
        xi, xo = sd * (H - 0.01), sd * (H + 0.16)  # the inner face 1 cm into the treads' ends, 17 cm thick
        prism_x(m, GRAPHITE, stringer, min(xi, xo), max(xi, xo))
        xg = sd * (H + 0.075)                      # the glass in the stringer's middle, the rail over it
        prism_x(m, GLASS, [(0.0, zt(0.0) - 0.01), (Y1, zt(Y1) - 0.01), (Y1, zt(Y1) + GLASS_H), (0.0, zt(0.0) + GLASS_H)],
                xg - 0.006, xg + 0.006)
        prism_x(m, STEEL, [(-0.03, zt(-0.03) + GLASS_H), (Y1 + 0.03, zt(Y1 + 0.03) + GLASS_H),
                           (Y1 + 0.03, zt(Y1 + 0.03) + GLASS_H + RAIL_H), (-0.03, zt(-0.03) + GLASS_H + RAIL_H)],
                xg - 0.028, xg + 0.028)
    # the soffit under the whole flight, between the stringers (or the stringer and the wall's blocks)
    x_lo = -(H - 0.005) if -1 in sides else -(H + 0.0)
    x_hi = (H - 0.005) if 1 in sides else (H + 0.0)
    prism_x(m, SOFFIT, [(y_zs0, 0.0), (Y1, zs(Y1)), (Y1, zb(Y1)), (y_zb0, 0.0)], x_lo, x_hi)
    # a closed riser under every nosing (2 cm behind it), from the tread below (the floor) into the tread above
    for s in range(1, N + 1):
        y0 = (s - 1) * G + 0.005
        z0 = (s - 1) * R if s > 1 else 0.0
        block(m, RISER, -H + 0.002, H - 0.002, y0, y0 + 0.02, z0, s * R - TH + 0.006)
    # the end plate at the landing's edge: under the last tread's back to the landing's tile (the 25th riser too)
    block(m, RISER, -H + 0.002, H - 0.002, Y1, Y1 + 0.02, zb(Y1), F2 - P["landing_tile"] + 0.004)
    if wall is not None:
        # the steps carried on to the party wall: each tread's own height, from its line to the wall's sheet (r41: to
        # the sheet's nearer end across the step, 5 mm short -- the wall runs 4 degrees off the flight)
        xc = lambda y: wall["sheet0"] + wall["sheet_slope"] * y - wall["clear"]
        for s in range(1, N + 1):
            y0, y1 = (s - 1) * G - 0.005, s * G + 0.005
            x_out = min(xc(y0), xc(y1))
            top = s * R
            prism_x(m, GRAPHITE, [(y0, max(0.0, zb(y0))), (y1, max(0.0, zb(y1))), (y1, top), (y0, top)], H - 0.01, x_out)
        # under the wall's blocks: the soffit as far as the wall comes at the top of the flight (the blocks' own
        # undersides close the rest: they reach down to the soffit's line)
        prism_x(m, SOFFIT, [(y_zs0, 0.0), (Y1, zs(Y1)), (Y1, zb(Y1)), (y_zb0, 0.0)], H - 0.01,
                min(xc(0.0), xc(Y1)))
    return m


# ---------------------------------------------------------------------------------------------- the spiral stair
def spiral(key, P=SPIRAL):
    m = Mesh(key)
    A0, A1, R0, R1, N, RS = P["a0"], P["a1"], P["r0"], P["r1"], P["steps"], P["rise"]
    DA = (A1 - A0) / N
    nos = lambda a: RS * (1.0 + (a - A0) / DA)
    for s in range(1, N + 1):
        a_lo, a_hi = A0 + (s - 1) * DA - 0.03, A0 + s * DA
        z1 = s * RS
        sector(m, STEP, a_lo, a_hi, R0, R1, max(0.0, z1 - 0.50), z1, seg_deg=0.8)
    # the helical stringers inside and out, their glass and rails (samples every half degree)
    n = int(math.ceil((A1 - A0) / 0.5))
    angs = [A0 + (A1 - A0) * i / n for i in range(n + 1)]
    for r_in, r_out in ((R0 - 0.17, R0 + 0.01), (R1 - 0.01, R1 + 0.17)):
        top = [(a, nos(a) + STRINGER_OVER) for a in angs]
        bot = [(a, max(0.0, nos(a) + STRINGER_OVER - 0.80)) for a in angs]
        band(m, GRAPHITE, bot, top, r_in, r_out)
        rg = (r_in + r_out) / 2.0
        band(m, GLASS, [(a, z - 0.01) for a, z in top], [(a, z + GLASS_H) for a, z in top], rg - 0.006, rg + 0.006)
        band(m, STEEL, [(a, z + GLASS_H) for a, z in top], [(a, z + GLASS_H + RAIL_H) for a, z in top], rg - 0.028, rg + 0.028)
        # a red light line along the stringer's outer face (the server room's colour), 12 cm under its top
        r_l = (r_out + 0.004) if r_out > R1 else (r_in - 0.004)
        r_l0, r_l1 = (r_out, r_l) if r_out > R1 else (r_l, r_in)
        band(m, RED, [(a, z - 0.13) for a, z in top], [(a, z - 0.11) for a, z in top], r_l0, r_l1)
    # the landing at the room's door: one block from the platform's rim to the stair's outer line
    la0, la1 = P["landing"]
    PZ = P["platform_z"]
    sector(m, STEP, la0 - 0.03, la1, P["platform_r"] - 0.05, R1, PZ - 0.30, PZ, seg_deg=1.0)
    # the fascia round the platform's rim (its floor over its underside: the 0.2 m gap between them closed)
    sector(m, GRAPHITE, -180.0, 180.0, P["platform_r"] - 0.01, P["platform_r"] + 0.03, PZ - 0.31, PZ - 0.004, seg_deg=3.0)
    sector(m, RED, -180.0, 180.0, P["platform_r"] + 0.03, P["platform_r"] + 0.034, PZ - 0.17, PZ - 0.15, seg_deg=3.0)
    return m


MODELS = {
    "cp_stair_ph": lambda: straight("cp_stair_ph", (-1,), wall=PH_WALL),
    "cp_stair_sr": lambda: straight("cp_stair_sr", (-1, 1)),
    "cp_stair_spiral": lambda: spiral("cp_stair_spiral"),
}

SPEC = {"straight": STRAIGHT, "ph_wall": PH_WALL, "spiral": SPIRAL, "stringer_over": STRINGER_OVER, "glass_h": GLASS_H}


def check_closed(m):
    """Every edge of a closed solid is shared by exactly two triangles (positions rounded to 0.1 mm): the parts made by
    _solid/band/sector. Returns the count of open edges per material (glass and lines too: they are closed slabs)."""
    out = {}
    for mname, (P_, N_, U_, T_, _) in m.parts.items():
        pos = np.round(np.concatenate(P_) * 10000).astype(np.int64)
        tri = np.concatenate(T_)
        from collections import Counter
        e = Counter()
        for a, b, c in tri:
            for u, v in ((a, b), (b, c), (c, a)):
                pu, pv = tuple(pos[u]), tuple(pos[v])
                e[(min(pu, pv), max(pu, pv))] += 1
        out[mname] = sum(1 for v in e.values() if v % 2)
    return out


if __name__ == "__main__":
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    if "--spec" in sys.argv:
        json.dump(SPEC, open(sys.argv[sys.argv.index("--spec") + 1], "w"), indent=1)
    for key, fn in MODELS.items():
        mm = fn()
        v, t = mm.counts()
        assert v < 65535 * len(mm.parts), (key, v)
        for mname, part in mm.parts.items():
            assert part[4] < 65535, (key, mname, part[4])
        mn, mx = mm.bounds()
        path = mm.write_glb(os.path.join(outdir, key + ".glb"))
        print("%-16s %6d vertices %6d triangles  box %s .. %s  %s" % (key, v, t, np.round(mn, 3), np.round(mx, 3), path))
