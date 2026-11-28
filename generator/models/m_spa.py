"""The Resort & Spa's models (r20). Built in the game frame (x east, y north, z up, metres), the pivot on the floor.
  cp_massage_table  a padded massage table: 0.76 x 2.32 m (the face cradle at +Y), top 0.80 m; a folded towel at the
                    foot, a rolled towel under the cradle. Long side along local Y, the head end at +Y.
  cp_sauna_stove    a sauna stove: a black steel body 0.62 x 0.62 x 0.70 with a cage on top heaped with stones, the
                    gaps between them glowing; the door and the dial on its front (+Y).
  cp_sauna_bucket   a wooden sauna bucket with two brass bands and a ladle in it.
  cp_sauna_bench    a two-tier slatted sauna bench, 3.0 m long (local X): a step 0.45 m high and 0.55 m deep at the
                    front (+Y), the seat 0.90 m high and 0.60 m deep at the back; the back edge on y = 0.
  cp_duckboard      a 1 x 1 m slatted wooden floor (slats along X), 4 cm high, centred on the pivot -- scaled to fit.
  cp_wood_panel     a 1 x 1 m wall of vertical wooden boards, 3 cm thick, standing on y 0..0.03 (the face at +Y),
                    x -0.5..0.5, z 0..1 -- scaled to fit.
Deterministic: the stones come from a fixed seed. No logos, no labels: everything is plain.
"""
import math

import numpy as np

from meshkit import Material, Mesh, Noise, box, frustum, frustum_smooth, sphere, torus
from kit29 import lathe

LEATHER = Material("spa_leather", (0.80, 0.74, 0.66), rough=0.55)
WALNUT = Material("spa_walnut", (0.22, 0.13, 0.07), rough=0.45, metal=0.0)
CHROME = Material("spa_chrome", (0.85, 0.86, 0.88), rough=0.18, metal=1.0)
TOWEL = Material("spa_towel", (0.95, 0.94, 0.90), rough=0.95)
TOWEL_SAGE = Material("spa_towel_sage", (0.56, 0.66, 0.56), rough=0.95)
STEEL_BLACK = Material("sauna_steel", (0.035, 0.035, 0.04), rough=0.5, metal=0.85)
STONE = Material("sauna_stone", (0.19, 0.18, 0.17), rough=0.85)
STONE_LIGHT = Material("sauna_stone_light", (0.32, 0.30, 0.28), rough=0.85)
GLOW = Material("sauna_glow", (1.0, 0.38, 0.08), rough=0.6, emissive=(1.0, 0.36, 0.06))
PINE = Material("sauna_pine", (0.70, 0.50, 0.30), rough=0.7)
PINE_DARK = Material("sauna_pine_dark", (0.52, 0.34, 0.19), rough=0.72)
BRASS = Material("sauna_brass", (0.85, 0.62, 0.30), rough=0.3, metal=1.0)


def massage_table():
    m = Mesh("cp_massage_table")
    W, L, TOP = 0.76, 1.92, 0.80
    y0 = -L / 2.0                                              # the body from y -0.96 to +0.96, the cradle beyond
    box(m, LEATHER, (0, 0, TOP - 0.05), (W, L, 0.10))           # the padded top
    box(m, WALNUT, (0, 0, TOP - 0.13), (W - 0.06, L - 0.06, 0.06))   # the frame under it
    for sx in (-1, 1):                                          # an apron along each side
        box(m, WALNUT, (sx * (W / 2 - 0.05), 0, TOP - 0.22), (0.035, L - 0.2, 0.12))
    for sx in (-1, 1):                                          # four legs and a stretcher at each end
        for sy in (-1, 1):
            p, t = frustum((sx * (W / 2 - 0.09), sy * (L / 2 - 0.12), 0.0), (sx * (W / 2 - 0.08), sy * (L / 2 - 0.12), TOP - 0.16),
                           0.028, 0.034, n=10)
            m.add_flat(WALNUT, p, t)
    for sy in (-1, 1):
        box(m, WALNUT, (0, sy * (L / 2 - 0.12), 0.18), (W - 0.2, 0.04, 0.04))
    box(m, WALNUT, (0, 0, 0.18), (0.04, L - 0.26, 0.04))        # the long stretcher
    # the face cradle: two chrome rods out of the head end, a padded U-ring on them
    for sx in (-1, 1):
        p, t = frustum((sx * 0.12, L / 2 - 0.05, TOP - 0.12), (sx * 0.12, L / 2 + 0.22, TOP - 0.05), 0.012, 0.012, n=8)
        m.add_flat(CHROME, p, t)
    yc = L / 2 + 0.24
    pts, tri = torus((0, 0, 0), 0.115, 0.045, nu=24, nv=8)
    pts = pts * np.array([1.25, 1.0, 1.0]) + np.array([0, yc, TOP - 0.02])
    m.add_smooth(LEATHER, pts, tri)
    # a folded towel at the foot, a rolled one under the cradle
    box(m, TOWEL, (0, y0 + 0.22, TOP + 0.03), (0.5, 0.32, 0.06))
    box(m, TOWEL, (0, y0 + 0.22, TOP + 0.075), (0.46, 0.30, 0.03))
    frustum_smooth(m, TOWEL_SAGE, (-0.22, L / 2 - 0.25, TOP + 0.06), (0.22, L / 2 - 0.25, TOP + 0.06), 0.06, 0.06, n=14)
    return m


def sauna_stove():
    m = Mesh("cp_sauna_stove")
    W, H = 0.62, 0.70
    box(m, STEEL_BLACK, (0, 0, H / 2), (W, W, H))               # the body
    box(m, STEEL_BLACK, (0, 0, 0.02), (W + 0.04, W + 0.04, 0.04))   # the foot
    box(m, STEEL_BLACK, (0, W / 2 + 0.005, 0.30), (0.30, 0.012, 0.22))     # the fire door
    box(m, GLOW, (0, W / 2 + 0.012, 0.27), (0.22, 0.004, 0.05))           # its glowing slot
    p, t = frustum((0.21, W / 2, 0.55), (0.21, W / 2 + 0.03, 0.55), 0.04, 0.04, n=16)       # the dial
    m.add_flat(CHROME, p, t)
    # the stone cage: four corner posts and three rails a side
    cz0, cz1 = H, H + 0.30
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(m, STEEL_BLACK, (sx * (W / 2 - 0.015), sy * (W / 2 - 0.015), (cz0 + cz1) / 2), (0.03, 0.03, cz1 - cz0))
    for zz in (cz0 + 0.08, cz0 + 0.18, cz1 - 0.01):
        for sx in (-1, 1):
            box(m, STEEL_BLACK, (sx * (W / 2 - 0.015), 0, zz), (0.02, W, 0.02))
            box(m, STEEL_BLACK, (0, sx * (W / 2 - 0.015), zz), (W, 0.02, 0.02))
    box(m, GLOW, (0, 0, cz0 + 0.03), (W - 0.06, W - 0.06, 0.02))          # the glow under the stones
    # the stones: a heap of rounded, flattened stones (fixed seed), higher in the middle
    rng = np.random.default_rng(2077)
    nz = Noise(31)
    k = 0
    for layer, (n, rad, zb) in enumerate(((22, 0.07, cz0 + 0.07), (18, 0.068, cz0 + 0.15), (12, 0.065, cz0 + 0.23), (6, 0.06, cz0 + 0.30))):
        lim = (W / 2 - 0.08) * (1.0 - 0.18 * layer)
        for _ in range(n):
            x, y = rng.uniform(-lim, lim), rng.uniform(-lim, lim)
            r = rad * rng.uniform(0.75, 1.15)
            sq = (rng.uniform(0.9, 1.25), rng.uniform(0.8, 1.1), rng.uniform(0.55, 0.75))

            def disp(d, k=k):
                return 0.18 * (nz.fbm(d[0] * 2.0 + k * 1.7, d[1] * 2.0, d[2] * 2.0, octaves=3) - 0.5)
            pts, tri = sphere((x, y, zb + rng.uniform(-0.015, 0.015)), r, nu=12, nv=8, squash=sq, disp=disp)
            m.add_smooth(STONE if k % 3 else STONE_LIGHT, pts, tri)
            k += 1
    return m


def sauna_bucket():
    m = Mesh("cp_sauna_bucket")
    n = 18
    # the staves: a slightly flared tub of wood, open at the top, a base inside
    # r29c: one set of lathes (the same 18 sides, so the edges meet): under the base and up the outside, over the rim,
    # down the inside and across the floor -- the lathe's outside is right of travel. (The inside was a frustum facing
    # outwards whichever way it ran, its floor facing down: from above the bucket was see-through.)
    lathe(m, PINE_DARK, [(0.0, 0.0), (0.150, 0.0), (0.175, 0.30), (0.165, 0.30)], n=n, smooth=False)
    lathe(m, PINE, [(0.165, 0.30), (0.142, 0.04), (0.0, 0.04)], n=n, smooth=False)
    for zz in (0.06, 0.24):                                      # two brass bands
        rr = 0.150 + (0.175 - 0.150) * zz / 0.30 + 0.004
        pts, tri = torus((0, 0, zz), rr, 0.009, nu=n, nv=6)
        m.add_smooth(BRASS, pts, tri)
    # the ladle: a cup in the water line, its handle leaning on the rim
    frustum_smooth(m, PINE_DARK, (0.04, 0.0, 0.16), (0.04, 0.0, 0.22), 0.045, 0.05, n=12)
    p, t = frustum((0.04, 0.0, 0.21), (-0.16, 0.0, 0.62), 0.012, 0.012, n=8)
    m.add_flat(PINE, p, t)
    return m


def sauna_bench():
    m = Mesh("cp_sauna_bench")
    L = 3.0
    # the seat at the back (y 0..0.60, top 0.90), the step in front (y 0.60..1.15, top 0.45): slats along X with gaps
    for (ya, yb, top) in ((0.0, 0.60, 0.90), (0.60, 1.15, 0.45)):
        n = 5
        w = (yb - ya) / n
        for k in range(n):
            box(m, PINE, (0, ya + w * (k + 0.5), top - 0.02), (L, w - 0.012, 0.04))
        box(m, PINE_DARK, (0, yb - 0.02, top / 2), (L, 0.03, top - 0.04))      # the riser under the front edge
        for xx in (-L / 2 + 0.05, 0.0, L / 2 - 0.05):                        # the frames
            box(m, PINE_DARK, (xx, (ya + yb) / 2, top / 2 - 0.02), (0.05, yb - ya - 0.04, top - 0.04))
    box(m, PINE_DARK, (0, 0.015, 0.45), (L, 0.03, 0.90))           # the back board
    for k in range(4):                                             # a backrest of three boards against the wall
        box(m, PINE, (0, 0.04, 1.10 + 0.14 * k), (L, 0.03, 0.10))
    return m


def duckboard():
    m = Mesh("cp_duckboard")
    n = 9
    w = 1.0 / n
    for k in range(n):
        box(m, PINE, (0, -0.5 + w * (k + 0.5), 0.03), (1.0, w - 0.015, 0.02))
    for xx in (-0.45, 0.0, 0.45):
        box(m, PINE_DARK, (xx, 0, 0.01), (0.05, 1.0, 0.02))
    return m


def wood_panel():
    m = Mesh("cp_wood_panel")
    n = 8
    w = 1.0 / n
    for k in range(n):
        box(m, PINE if k % 2 else PINE_DARK, (-0.5 + w * (k + 0.5), 0.015, 0.5), (w - 0.004, 0.03, 1.0))
    return m


MODELS = {"cp_massage_table": massage_table, "cp_sauna_stove": sauna_stove, "cp_sauna_bucket": sauna_bucket,
          "cp_sauna_bench": sauna_bench, "cp_duckboard": duckboard, "cp_wood_panel": wood_panel}

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for name, fn in MODELS.items():
        mm = fn()
        v, tr = mm.counts()
        lo, hi = mm.bounds()
        print("%-18s v %6d t %6d  min %s max %s" % (name, v, tr, np.round(lo, 3), np.round(hi, 3)))
        mm.write_glb("%s/%s.glb" % (out, name))
