"""m_falls (r37.3): the Galleria Casino's infinity falls -- water walls along the casino's glass.

  python3 m_falls.py <out dir> [--preview <png dir>]

The owner (2026-12-02): "add some cool water infinity falls around the galleria casino to display more dominant luxury".

  cp_falls_wall   a monolith of polished black granite (5.0 m wide, 0.55 m thick, 6.4 m tall) with a brushed-gold lip
                  along its top's front edge -- the water pours over it (the game's own waterfall sheet,
                  fx_waterfall_1m "waterfall", placed by build373.py) -- two lit lines framing its face, and its basin
                  at its foot: black granite, a gold rim, the water's surface 4 cm under it lit from inside (a cyan
                  waterline). Built facing +y (the room); origin: the floor under the middle of the monolith's face.

LIP (the lip's front edge, frame above) and WATER_W / WATER_Z (the sheet's width and the basin's water level) are where
build373.py hangs the game's sheet and its splash. Deterministic.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, cbox  # noqa: E402

FW, FT, FH = 5.0, 0.55, 6.40          # the monolith
BW, B_BACK, B_FRONT, BH = 5.6, -(FT + 0.10), 1.15, 0.45     # the basin: width, back and front (y), height
RIM = 0.09
WATER_Z = BH - 0.04
WATER_W = 4.6                          # the sheet's width (inside the lit lines)
LIP = (0.0, 0.0, FH)                   # the lip's front edge (its middle)

GRANITE = Material("falls black granite", (0.016, 0.017, 0.02), rough=0.10, metal=0.22)
GRANITE_HONED = Material("falls honed granite", (0.028, 0.03, 0.034), rough=0.45, metal=0.1)
GOLD = Material("falls brushed gold", (0.86, 0.66, 0.32), rough=0.24, metal=0.95)
LED = Material("falls led white", (0.88, 0.96, 1.0), rough=0.4, emissive=(0.85, 0.95, 1.0))
CYAN = Material("falls led cyan", (0.25, 0.85, 1.0), rough=0.4, emissive=(0.22, 0.85, 1.0))
WATER = Material("falls basin water", (0.012, 0.07, 0.085), rough=0.02, metal=0.1, emissive=(0.0, 0.10, 0.13))


def wall():
    m = Mesh("cp_falls_wall")
    # the monolith: its face at y = 0, its back against the glass side
    cbox(m, GRANITE, (0, -FT / 2.0, FH / 2.0), (FW, FT, FH), ch=0.012)
    # vertical grooves on its back and sides (honed), the lip: gold along the top's front edge and over its top
    for k in range(-4, 5):
        box(m, GRANITE_HONED, (k * 0.5, -FT - 0.002, FH / 2.0 + 0.2), (0.03, 0.006, FH - 0.8))
    cbox(m, GOLD, (0, -0.03, FH - 0.03), (FW + 0.02, 0.07, 0.06), ch=0.008)
    box(m, GOLD, (0, -FT / 2.0, FH + 0.004), (FW - 0.1, FT - 0.12, 0.008))
    # the lit lines framing the water on the face
    for sx in (-1, 1):
        box(m, LED, (sx * (WATER_W / 2.0 + 0.11), 0.004, (BH + FH) / 2.0), (0.025, 0.008, FH - BH - 0.2))
    # the basin round the monolith's foot: the floor of the pool under the water, the walls, the gold rim, the waterline
    x0, x1, y0, y1 = -BW / 2.0, BW / 2.0, B_BACK, B_FRONT
    for (c, s) in (((0, y1 - RIM / 2.0, BH / 2.0), (BW, RIM, BH)),                 # front wall
                   ((0, y0 + RIM / 2.0, BH / 2.0), (BW, RIM, BH)),                 # back wall (behind the monolith)
                   ((x0 + RIM / 2.0, (y0 + y1) / 2.0, BH / 2.0), (RIM, y1 - y0, BH)),
                   ((x1 - RIM / 2.0, (y0 + y1) / 2.0, BH / 2.0), (RIM, y1 - y0, BH))):
        cbox(m, GRANITE, c, s, ch=0.008)
    box(m, GRANITE, (0, (y0 + y1) / 2.0, 0.03), (BW - 2 * RIM, y1 - y0 - 2 * RIM, 0.06))
    for (c, s) in (((0, y1 - RIM / 2.0, BH + 0.012), (BW + 0.02, RIM + 0.02, 0.024)),
                   ((0, y0 + RIM / 2.0, BH + 0.012), (BW + 0.02, RIM + 0.02, 0.024)),
                   ((x0 + RIM / 2.0, (y0 + y1) / 2.0, BH + 0.012), (RIM + 0.02, y1 - y0 + 0.02, 0.024)),
                   ((x1 - RIM / 2.0, (y0 + y1) / 2.0, BH + 0.012), (RIM + 0.02, y1 - y0 + 0.02, 0.024))):
        cbox(m, GOLD, c, s, ch=0.004)
    # the water in front of the monolith (and the thin strip behind it), a cyan line under the rim inside
    box(m, WATER, (0, (0.0 + y1 - RIM) / 2.0, WATER_Z - 0.01), (BW - 2 * RIM, y1 - RIM, 0.02))
    box(m, WATER, (0, (y0 + RIM - FT) / 2.0, WATER_Z - 0.01), (BW - 2 * RIM, -FT - (y0 + RIM), 0.02))
    box(m, CYAN, (0, y1 - RIM - 0.006, WATER_Z - 0.05), (BW - 2 * RIM - 0.04, 0.008, 0.02))
    for sx in (-1, 1):
        box(m, CYAN, (sx * (BW / 2.0 - RIM - 0.006), (0.0 + y1 - RIM) / 2.0, WATER_Z - 0.05), (0.008, y1 - RIM - 0.04, 0.02))
    return m


def build_all():
    return {"cp_falls_wall": wall()}


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    models = build_all()
    for key, mm in models.items():
        parts = {k: v[4] for k, v in mm.parts.items()}
        assert all(n < 65535 for n in parts.values()), (key, parts)
        mm.write_glb(os.path.join(outdir, key + ".glb"))
        lo, hi = mm.bounds()
        print("%-18s verts %6d tris %6d  bounds %s .. %s" % ((key,) + mm.counts() + (np.round(lo, 3), np.round(hi, 3))))
    if prev:
        from preview29 import render
        render([(models["cp_falls_wall"], (0, 0, 0), 0)], os.path.join(prev, "falls_front.png"), eye=(4.5, 9.0, 3.0),
               target=(0, 0, 2.8), fov=55)
