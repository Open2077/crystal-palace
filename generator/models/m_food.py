"""m_food (r37.3): the Food Hall booths' ceiling-hung televisions -- their drop rods, brackets and ceiling flanges.

  python3 m_food.py <out dir>

The owner (2026-12-02): "also add tvs to the food venu booth mounted to the roof with stools for people to sit at". The
televisions are the game's own (tv_1.ent, the palace's TV poles' set: real channels); these hang them from the hall's
ceiling (12 m up):
  cp_tv_rod      a black steel drop rod, 1 m long (build373.py scales it to the drop), origin: its bottom's middle.
  cp_tv_bracket  the yoke on the television's top: a plate the rod comes down into and two arms. Origin: the rod's foot.
  cp_tv_flange   the round plate on the ceiling the rod hangs from. Origin: the ceiling's face, the rod's top.
Deterministic.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, cbox, frustum_smooth  # noqa: E402

BLACK = Material("tv mount black steel", (0.03, 0.032, 0.035), rough=0.35, metal=0.85)
CHROME = Material("tv mount chrome", (0.85, 0.86, 0.88), rough=0.15, metal=1.0)


def rod():
    m = Mesh("cp_tv_rod")
    frustum_smooth(m, BLACK, (0, 0, 0), (0, 0, 1.0), 0.022, 0.022, n=16, caps=(False, False))
    return m


def bracket():
    m = Mesh("cp_tv_bracket")
    frustum_smooth(m, CHROME, (0, 0, -0.06), (0, 0, 0.0), 0.034, 0.034, n=20)
    cbox(m, BLACK, (0, 0, -0.075), (0.42, 0.10, 0.03), ch=0.006)
    for sx in (-1, 1):
        cbox(m, BLACK, (sx * 0.19, 0, -0.11), (0.03, 0.08, 0.07), ch=0.004)
    return m


def flange():
    m = Mesh("cp_tv_flange")
    frustum_smooth(m, BLACK, (0, 0, -0.03), (0, 0, 0.0), 0.09, 0.11, n=24)
    frustum_smooth(m, CHROME, (0, 0, -0.06), (0, 0, -0.03), 0.035, 0.035, n=20)
    return m


def build_all():
    return {"cp_tv_rod": rod(), "cp_tv_bracket": bracket(), "cp_tv_flange": flange()}


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    for key, mm in build_all().items():
        mm.write_glb(os.path.join(outdir, key + ".glb"))
        lo, hi = mm.bounds()
        print("%-14s verts %6d tris %6d  bounds %s .. %s" % ((key,) + mm.counts() + (np.round(lo, 3), np.round(hi, 3))))
