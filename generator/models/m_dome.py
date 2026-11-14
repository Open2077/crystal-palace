"""The Head Admin Dome's server room models (r15).
  cp_server_rack   a red-lit server rack: foot centre on the floor, its door (smoked glass) towards +Y; 0.8 x 1.15 x 2.35 m
"""
import math

import numpy as np

from meshkit import Material, Mesh, box

BODY = Material("rack_body", (0.016, 0.016, 0.02), rough=0.22, metal=0.7)
UNIT = Material("rack_unit", (0.06, 0.06, 0.07), rough=0.45, metal=0.5)
RED = Material("rack_red", (1.0, 0.06, 0.04), rough=0.4, emissive=(1.0, 0.04, 0.03))
WHITE = Material("rack_white", (0.9, 0.95, 1.0), rough=0.4, emissive=(0.85, 0.92, 1.0))
SMOKE = Material("rack_glass", (0.35, 0.08, 0.08), rough=0.05)
GOLD = Material("gold", (1.0, 0.77, 0.34), rough=0.28, metal=1.0)


def server_rack():
    m = Mesh("cp_server_rack")
    W, D, H = 0.8, 1.15, 2.35
    t = 0.035
    box(m, BODY, (0, 0, 0.04), (W, D, 0.08))                      # plinth
    box(m, BODY, (0, 0, H - 0.04), (W, D, 0.08))                  # top
    for sx in (-1, 1):                                            # side panels
        box(m, BODY, (sx * (W - t) / 2, 0, H / 2), (t, D, H - 0.16))
    box(m, BODY, (0, -(D - t) / 2, H / 2), (W - 2 * t, t, H - 0.16))   # back
    # twenty server units behind the door, each with a row of LEDs (mostly red, a white one now and then)
    n = 20
    z0, z1 = 0.16, H - 0.2
    hu = (z1 - z0) / n
    for k in range(n):
        zc = z0 + hu * (k + 0.5)
        box(m, UNIT, (0, -0.02, zc), (W - 2 * t - 0.02, D - 0.2, hu - 0.012))
        for j in range(7):
            mat = WHITE if (k * 7 + j) % 11 == 3 else RED
            box(m, mat, (-0.28 + 0.07 * j, (D - 0.2) / 2 - 0.015, zc + 0.01), (0.022, 0.012, 0.012))
        box(m, RED, (0.25, (D - 0.2) / 2 - 0.016, zc - 0.012), (0.12, 0.01, 0.006))
    # the door: smoked glass in a slim frame, red light lines up both front edges, a red band at the top, a gold badge
    box(m, SMOKE, (0, D / 2 - 0.02, H / 2), (W - 0.06, 0.012, H - 0.2))
    for sx in (-1, 1):
        box(m, RED, (sx * (W / 2 - 0.012), D / 2 - 0.005, H / 2), (0.02, 0.02, H - 0.24))
        box(m, BODY, (sx * (W / 2 - 0.035), D / 2 - 0.02, H / 2), (0.03, 0.03, H - 0.16))
    box(m, RED, (0, D / 2 - 0.004, H - 0.13), (W - 0.1, 0.012, 0.035))
    box(m, GOLD, (0, D / 2 - 0.003, H - 0.22), (0.16, 0.01, 0.05))
    return m


MODELS = {"cp_server_rack": server_rack}

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for name, fn in MODELS.items():
        mm = fn()
        v, tr = mm.counts()
        lo, hi = mm.bounds()
        print("%-18s v %6d t %6d  min %s max %s" % (name, v, tr, np.round(lo, 2), np.round(hi, 2)))
        mm.write_glb("%s/%s.glb" % (out, name))
