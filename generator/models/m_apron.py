"""m_apron (r44): the Sky Port's apron -- the stepped basin under the three docked ships, in the middle of the mirror dish.

r30's cradles (m_cradles.py) stand on the old placeholder hull's dish: a floor at 15364, a ledge at ~15380..15384, the rim
at ~15402. The finished station's dish is open mirror rings; this is the structure the cradles stand on now: a plated deck,
a ledge, a terrace, the walls between them with lit windows and vents, railings, painted edges and lights, and the drum
that carries it all down into the dish.
Model frame: the station's axis, z 15400 in the world = 0 (as the cradles). Run: python3 m_apron.py <out dir>"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hullkit import Mesh, annulus, box, drum, pt, quad, rail  # noqa: E402

ORIGIN = (-15000.0, 10500.0, 15400.0)
Z0, Z1, Z2 = -36.0, -19.6, 1.3             # the deck (15364.0), the ledge (15380.4), the terrace (15401.3)
R_IN, R0, R1, R2 = 36.0, 97.0, 118.0, 134.0
BOTTOM = -46.0


def build():
    m = Mesh("cp_skyport_apron")
    rng = np.random.default_rng(44)
    tone = lambda w: (lambda i, k: w[int(rng.integers(len(w)))])
    # decks
    for a, b in ((R_IN, 56.0), (56.0, 76.0), (76.0, R0)):
        annulus(m, "plate_c", a, b, Z0, n=48, tone=tone(("plate_c", "plate_c", "plate_a")))
    annulus(m, "plate_a", R0, R1, Z1, n=72, tone=tone(("plate_a", "plate_c", "plate_b")))
    annulus(m, "plate_a", R1, R2, Z2, n=72, tone=tone(("plate_a", "plate_e", "plate_c")))
    # painted edges, a hand over the decks
    for r, z, w in ((R0 - 0.9, Z0, -0.8), (R0 + 0.2, Z1, 0.8), (R1 - 0.9, Z1, -0.8), (R1 + 0.2, Z2, 0.8), (R_IN + 0.3, Z0, 0.8)):
        annulus(m, "hazard", min(r, r + abs(w)), max(r, r + abs(w)), z + 0.02, n=72)
    # the walls that look inwards, each in three bands: plates, a row of windows, plates
    for r, a, b in ((R0, Z0, Z1), (R1, Z1, Z2)):
        h = b - a
        drum(m, "plate_a", r, a, a + h * 0.38, out=False, tone=tone(("plate_a", "plate_e", "plate_c")))
        drum(m, "band", r, a + h * 0.38, a + h * 0.40, out=False)
        drum(m, "plate_c", r + 0.5, a + h * 0.40, a + h * 0.62, out=False)
        annulus(m, "plate_c", r, r + 0.5, a + h * 0.40, n=72)
        annulus(m, "plate_c", r, r + 0.5, a + h * 0.62, up=False, n=72)
        drum(m, "band", r, a + h * 0.62, a + h * 0.64, out=False)
        drum(m, "plate_b", r, a + h * 0.64, b, out=False, tone=tone(("plate_a", "plate_b", "plate_a")))
        # windows: two rows of panes in the recess
        k = int(2 * math.pi * r / 2.6)
        for i in range(k):
            for zz in (0.455, 0.555):
                if rng.random() < 0.28:
                    continue
                t = 2 * math.pi * (i + 0.5) / k
                c, d, u = pt(r + 0.47, t, a + h * zz), -pt(1, t, 0), np.array([-math.sin(t), math.cos(t), 0.0])
                w_, hh = 1.9 * (r / 97.0), 1.15
                q = [c - u * w_ / 2 - [0, 0, hh / 2], c + u * w_ / 2 - [0, 0, hh / 2], c + u * w_ / 2 + [0, 0, hh / 2], c - u * w_ / 2 + [0, 0, hh / 2]]
                quad(m, "hull_glow" if rng.random() < 0.8 else "hull_line_c", *q, d, [(0, 1), (1, 1), (1, 0), (0, 0)], size=1.0)
        # buttresses
        for i in range(24):
            t = 360.0 * (i + 0.5) / 24
            box(m, "plate_e" if i % 2 else "plate_c", pt(r - 0.5, math.radians(t), (a + b) / 2), (1.5, 2.2, h), t, faces="xyY")
            box(m, "hull_line_a", pt(r - 1.27, math.radians(t), a + h * 0.5), (0.03, 0.18, h * 0.7), t, faces="x")
    # the drum that carries it, down into the dish
    drum(m, "plate_a", R2, BOTTOM, Z2, out=True, tone=tone(("plate_a", "plate_b", "plate_e", "plate_c")))
    drum(m, "band", R2 + 0.35, Z2 - 1.6, Z2 - 0.2, out=True)
    annulus(m, "band", R2, R2 + 0.35, Z2 - 0.2, n=72)
    drum(m, "hull_line_a", R2 + 0.05, Z2 - 2.6, Z2 - 2.1, out=True)
    drum(m, "plate_c", R_IN, Z0 - 8.0, Z0, out=False, n=48)
    annulus(m, "plate_c", R_IN, R2, BOTTOM, up=False, n=48)
    # deck lights round the core and along the ledge's foot
    for r, z, k in ((40.0, Z0, 48), (94.5, Z0, 72), (114.0, Z1, 72), (R2 - 1.2, Z2, 72)):
        for i in range(k):
            t = 360.0 * (i + 0.5) / k
            box(m, "hull_line_c" if z == Z0 else "hull_line_w", pt(r, math.radians(t), z + 0.06), (0.35, 0.35, 0.12), t, faces="xXyYZ")
    # railings where somebody could fall
    rail(m, R0 + 0.25, Z1)
    rail(m, R1 + 0.25, Z2)
    rail(m, R2 - 0.3, Z2)
    rail(m, R_IN + 0.4, Z0, n=48)
    return m


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    m = build()
    m.write_glb(os.path.join(out, "cp_skyport_apron.glb"))
    print("cp_skyport_apron", "verts %d tris %d" % m.counts(), {k: v[4] for k, v in m.parts.items()})
