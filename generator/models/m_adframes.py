"""m_adframes (r45): what the city's billboards hang in aboard the palace -- the owner's issue 6: "add real night city billboard animated art and
neon signs around the palace in perfect asthetic places".

  python3 m_adframes.py <out dir>

The pictures are the game's own animated billboards (as ../entities/make_parts.py makes them for indoors: a bare lit
picture each, one-sided, its front to +y, its pivot in the middle). These are their cases, in the palace's own black lacquer and brass:

  cp_ad_frame_<format>   on a wall or beside a walkway: a case 20 cm deep round one picture, closed at the back; pivot as the billboard's
  cp_ad_twin_<format>    hanging in a hall: a case 24 cm deep for two pictures back to back (each 12 cm from its middle); pivot its middle
  cp_ad_rod              what it hangs on: a rod a metre long (made as long as it must be by its scale), its top at the pivot
Formats: the game's names (16_9 is 6.22 x 3.50 m, 9_16 is 3.50 x 6.22 ...). Generated only. Deterministic."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, cbox, frustum_smooth  # noqa: E402

#            width, height of the picture (the game's shapes, measured)
SIZES = {"9_16": (3.50, 6.222), "16_9": (6.222, 3.50), "10_33": (3.50, 11.56), "33_10": (11.56, 3.50), "9_21": (3.50, 8.18), "21_9": (8.18, 3.50),
         "16_9s": (5.06, 2.86)}                     # (the same picture, smaller: beside the low bridges)
WALL = ("9_16", "16_9", "10_33", "16_9s")
TWIN = ("16_9",)
BEZEL, LIP, DEEP = 0.075, 0.018, 0.20
LACQUER = Material("ad_lacquer", (0.018, 0.018, 0.021), rough=0.24, metal=0.35)
BACK = Material("ad_back", (0.040, 0.040, 0.046), rough=0.55, metal=0.6)
BRASS = Material("ad_brass", (0.74, 0.54, 0.25), rough=0.27, metal=0.95)
GLOW = Material("ad_glow", (0.30, 0.20, 0.10), rough=0.5, metal=0.0, emissive=(1.0, 0.66, 0.34))


def rim(m, mat, w, h, t, y0, y1, ch):
    """a picture frame of bars t wide round an opening w x h, from y0 to y1"""
    yc, d = (y0 + y1) / 2, y1 - y0
    for s in (-1, 1):
        cbox(m, mat, (s * (w / 2 + t / 2), yc, 0), (t, d, h + 2 * t), ch=ch)
        cbox(m, mat, (0, yc, s * (h / 2 + t / 2)), (w, d, t), ch=ch)


def front(m, w, h, y, side):
    """the brass line on the bezel; side: +1 faces +y, -1 faces -y"""
    a = BEZEL * 0.42
    rim(m, BRASS, w + 2 * a, h + 2 * a, 0.008, *sorted((y - side * 0.004, y + side * 0.0022)), ch=0.001)


def frame(fmt):
    w, h = SIZES[fmt]
    m = Mesh("cp_ad_frame_" + fmt)
    w_, h_ = w - 0.02, h - 0.02                        # (the bezel covers the picture's edge by a centimetre)
    rim(m, LACQUER, w_, h_, BEZEL + 0.01, -DEEP, LIP, ch=0.007)
    front(m, w_, h_, LIP, 1)
    # the back: a plate, two long ribs, the glow along its edge that lies on the wall behind it
    cbox(m, BACK, (0, -(DEEP + 0.015) / 2, 0), (w_ + 0.01, DEEP - 0.015, h_ + 0.01), ch=0.004)          # (1.5 cm behind the picture)
    for s in (-1, 1):
        cbox(m, GLOW, (s * (w / 2 + BEZEL + 0.0005), -DEEP + 0.022, 0), (0.005, 0.012, h * 0.94), ch=0.001)
        cbox(m, BRASS, (s * w * 0.30, -DEEP + 0.004, 0), (0.05, 0.016, h * 0.9), ch=0.003)
    return m


def twin(fmt):
    w, h = SIZES[fmt]
    m = Mesh("cp_ad_twin_" + fmt)
    w_, h_ = w - 0.02, h - 0.02
    rim(m, LACQUER, w_, h_, BEZEL + 0.01, -0.12 - LIP, 0.12 + LIP, ch=0.008)
    for s in (-1, 1): front(m, w_, h_, s * (0.12 + LIP), s)
    cbox(m, BACK, (0, 0, 0), (w_ + 0.01, 0.224, h_ + 0.01), ch=0.004)
    # the eyes it hangs on, a thin light along its underside
    for s in (-1, 1): cbox(m, BRASS, (s * w * 0.36, 0, h / 2 + BEZEL + 0.03), (0.09, 0.09, 0.07), ch=0.012)
    cbox(m, GLOW, (0, 0, -h / 2 - BEZEL - 0.001), (w * 0.92, 0.012, 0.005), ch=0.001)
    return m


def rod():
    m = Mesh("cp_ad_rod")
    frustum_smooth(m, LACQUER, (0, 0, -1.0), (0, 0, 0), 0.014, 0.014, n=10)
    return m


def build_all():
    out = {"cp_ad_frame_" + f: frame(f) for f in WALL}
    out.update({"cp_ad_twin_" + f: twin(f) for f in TWIN})
    out["cp_ad_rod"] = rod()
    return out


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    for k, mesh in build_all().items():
        mesh.write_glb(os.path.join(sys.argv[1], k + ".glb"))
        print("%-20s" % k, mesh.counts(), [round(float(v), 3) for v in sum((list(b) for b in mesh.bounds()), [])])
