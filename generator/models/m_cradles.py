"""m_cradles (r30): the Sky Port's three docking berths -- hydraulic launch clamps under each shuttle, two service
towers beside it with a hydraulic docking arm each and a hammerhead boom over it holding a top clamp, DOCK n signs,
lamps and beacons.

The owner (2026-11-28):
  "now add some braces for support to the 3 rocket ship shuttles at the top of skydeck"
  "make sure the brace strucure is attached to something on both ends one end the shuttle the other the palace"
  "also add hydralicus so we can sell the moving brace idea for the shuttles if they ever take off in the future as a
   new design we add"
  "make the docking station for the shuttles look more over all like a docking station to"

Where (rays in NCWE Studio, 2026-11-28; every contact below is a ray): the three Orbital Air ships (docks 1-3, r27/r28)
lie on their sides round the Sky Deck, one ship turned 120 and 240 degrees about the station's axis. In a ship's frame
-- t m along its axis from its pivot (tail -> nose), e m across (e > 0: away from the station's axis), z the world's
height -- the boosters run t 11..99 (z 15406..15445, e -21.6..21.6), the chassis t 65..176 (z 15411..15435), the
shuttle cabin under the chassis from t ~100. Under them the station's top is a dish: its floor at ~15364 out to ~96 m
from the axis, a ledge (~15380) from there, rising to ~15384 at 112 m and to the rim (~15403) at 125 m.

Per dock:
  * five launch clamps under the boosters (t 42 and 60 in pairs at e -8/+8, t 76 at e +8; the cabin carries the
    nose): a footing on the dish (as deep as the dish falls away under it), an octagonal column, a tie-rod hydraulic
    cylinder on a pinned mount, its chrome rod, a pinned rod end and a shoe with a rubber pad pressed to the hull
    (the pad's top is the hull's underside, fitted through five rays, reaching 5 cm into it at every ray); hoses to a
    power unit on the footing; ties and cross bracing between the columns.
  * an aft service tower on the dish's rim beside the boosters (t 45, e 31) and a forward one on the dish's floor beside
    the chassis (t 128, e 28.5): lattice towers with platforms; each carries a swing arm on a hinge (a telescopic arm
    pushed by a hydraulic cylinder, a clamp head and pad on the hull's flank, umbilical hoses) and, on a slewing ring at
    its top, a hammerhead boom over the ship with a counterweight, an A-frame and pendants, a vertical hydraulic top
    clamp from the boom's tip down to the ship's back, floodlights under it, a red beacon and DOCK n signs.
Everything that moves is a hydraulic cylinder on pins -- the clamps can drop, the arms swing away, the top clamps lift
-- for a ship that may some day leave (static here).

One model for the three docks (positions in the world frame less ORIGIN), placed at ORIGIN with yaw 0 (pivot
"original"). Run: python3 m_cradles.py <out dir>  (prints the report: every footing, contact and length).
"""
import io
import math
import os
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, frustum_smooth  # noqa: E402
from kit29 import ball, quad, tube  # noqa: E402

ORIGIN = (-15000.0, 10500.0, 15400.0)     # world: the station's axis, z 15400 (the model's pivot)

# the ships: their pivot (world x, y) and their axis (tail -> nose); e > 0 is the outer side (away from the axis)
SHIPS = {1: ((-14869.5, 10439.7), (-1.0, 0.0)),
         2: ((-15013.03, 10643.17), (0.5, -0.8660254)),
         3: ((-15117.47, 10417.13), (0.5, 0.8660254))}

# ------------------------------------------------------------------------------------------------ the survey
# The hulls are one hull in the ship's frame (the three agree to 2 mm); the dish under them is not the same at each.
CLAMPS = ((42.0, -8.0), (42.0, 8.0), (60.0, -8.0), (60.0, 8.0), (76.0, 8.0))
# the boosters' underside at each clamp: {(dt, de): z} -- its centre and the shoe's corners (1.7 along, 1.2 across)
HULL_UNDER = {
    (42.0, -8.0): {(0.0, 0.0): 15407.426, (1.7, 1.2): 15407.849, (1.7, -1.2): 15407.417, (-1.7, 1.2): 15407.584,
                   (-1.7, -1.2): 15407.136},
    (42.0, 8.0): {(0.0, 0.0): 15407.322, (1.7, 1.2): 15407.326, (1.7, -1.2): 15407.749, (-1.7, 1.2): 15407.062,
                  (-1.7, -1.2): 15407.503},
    (60.0, -8.0): {(0.0, 0.0): 15408.869, (1.7, 1.2): 15409.246, (1.7, -1.2): 15408.942, (-1.7, 1.2): 15408.983,
                   (-1.7, -1.2): 15408.649},
    (60.0, 8.0): {(0.0, 0.0): 15408.869, (1.7, 1.2): 15408.942, (1.7, -1.2): 15409.246, (-1.7, 1.2): 15408.649,
                  (-1.7, -1.2): 15408.983},
    (76.0, 8.0): {(0.0, 0.0): 15410.193, (1.7, 1.2): 15410.396, (1.7, -1.2): 15410.546, (-1.7, 1.2): 15410.075,
                  (-1.7, -1.2): 15410.234},
}
# the dish under each clamp's footing: its centre and corners (dt, de) = (-2.9,-2.9), (-2.9,2.9), (2.9,-2.9), (2.9,2.9)
FOOT = 2.9
FOOT_PTS = ((0.0, 0.0), (-FOOT, -FOOT), (-FOOT, FOOT), (FOOT, -FOOT), (FOOT, FOOT))
GROUND = {
    1: {(42.0, -8.0): (15381.351, 15381.570, 15382.454, 15380.247, 15381.131),
        (42.0, 8.0): (15383.790, 15384.010, 15384.894, 15382.687, 15383.570),
        (60.0, -8.0): (15364.741, 15364.976, 15365.918, 15363.564, 15364.507),
        (60.0, 8.0): (15379.685, 15379.903, 15380.788, 15366.164, 15379.682),      # on the ledge's edge: a pier
        (76.0, 8.0): (15364.538, 15364.297, 15365.713, 15363.362, 15364.780)},
    2: {(42.0, -8.0): (15380.307, 15380.598, 15381.394, 15379.221, 15380.017),
        (42.0, 8.0): (15382.502, 15382.793, 15383.589, 15381.416, 15382.212),
        (60.0, -8.0): (15363.735, 15364.045, 15364.894, 15362.577, 15363.426),
        (60.0, 8.0): (15366.815, 15366.580, 15380.080, 15365.621, 15379.187),
        (76.0, 8.0): (15364.176, 15363.938, 15365.367, 15362.984, 15364.414)},
    3: {(42.0, -8.0): (15380.396, 15380.552, 15381.510, 15379.282, 15380.240),
        (42.0, 8.0): (15383.042, 15383.197, 15384.155, 15381.928, 15382.886),
        (60.0, -8.0): (15364.141, 15364.307, 15365.328, 15362.953, 15363.975),
        (60.0, 8.0): (15366.963, 15379.256, 15380.214, 15365.773, 15366.800),
        (76.0, 8.0): (15363.592, 15363.396, 15364.750, 15362.435, 15363.902)},
}
# the towers: centre (t, e), post half-spacing, footing half size, top deck z, the swing arm's height, the top clamp's
# place on the ship's back (t, e)
TOWERS = {
    "aft": {"t": 45.0, "e": 31.0, "hs": 3.6, "slab": 4.8, "top": 15452.0, "arm_z": 15419.5},
    "fwd": {"t": 128.0, "e": 28.5, "hs": 3.6, "slab": 4.5, "top": 15444.0, "arm_z": 15426.0},
}
# the dish under each tower: centre, the posts (+-3.6) and the footing's corners (+-slab), (dt, de) as FOOT_PTS
TOWER_GROUND = {
    1: {"aft": (15402.767, 15402.702, 15403.672, 15401.861, 15402.953, 15402.763, 15403.974, 15401.561, 15403.015),
        "fwd": (15364.640, 15363.805, 15365.878, 15363.451, 15365.504, 15363.598, 15366.188, 15363.262, 15365.828)},
    2: {"aft": (15402.405, 15402.222, 15403.322, 15401.487, 15402.588, 15402.160, 15403.628, 15401.181, 15402.649),
        "fwd": (15364.828, 15363.893, 15366.013, 15363.644, 15365.763, 15363.658, 15366.309, 15363.348, 15365.996)},
    3: {"aft": (15402.129, 15402.257, 15403.043, 15401.215, 15402.002, 15402.299, 15403.348, 15400.909, 15402.048),
        "fwd": (15363.969, 15363.063, 15365.151, 15362.787, 15364.876, 15362.837, 15365.446, 15362.491, 15365.103)},
}
# the hull's flank where each tower's arm presses (rays from the tower towards the ship): {(dt, z): e}
FLANK = {
    "aft": {(-1.2, 15419.0): 20.175, (0.0, 15419.0): 20.056, (1.2, 15419.0): 19.938,
            (-1.2, 15420.0): 20.012, (0.0, 15420.0): 19.895, (1.2, 15420.0): 19.778,
            (-1.2, 15421.0): 19.746, (0.0, 15421.0): 19.630, (1.2, 15421.0): 19.513},
    "fwd": {(-1.2, 15425.0): 9.236, (0.0, 15425.0): 9.200, (1.2, 15425.0): 9.107,
            (-1.2, 15426.0): 9.396, (0.0, 15426.0): 9.343, (1.2, 15426.0): 9.291,
            (-1.2, 15427.0): 9.152, (0.0, 15427.0): 9.079, (1.2, 15427.0): 9.022},
}
# the ship's back where each boom's top clamp presses (rays down): {(dt, de): z}, at e 0 (aft: the flat between the
# upper boosters, 2.7 m below their crests; fwd: the chassis' ridge)
TOP = {
    "aft": {(-1.5, -2.0): 15440.614, (-1.5, 0.0): 15440.613, (-1.5, 2.0): 15440.614,
            (0.0, -2.0): 15440.469, (0.0, 0.0): 15440.469, (0.0, 2.0): 15440.469,
            (1.5, -2.0): 15440.910, (1.5, 0.0): 15440.910, (1.5, 2.0): 15440.910},
    "fwd": {(-1.5, -2.0): 15432.209, (-1.5, 0.0): 15432.305, (-1.5, 2.0): 15432.209,
            (0.0, -2.0): 15432.139, (0.0, 0.0): 15432.237, (0.0, 2.0): 15432.139,
            (1.5, -2.0): 15432.142, (1.5, 0.0): 15432.237, (1.5, 2.0): 15432.142},
}
TOP_E = 0.0
EMBED = 0.05          # every pad reaches this far into the hull at every ray (no gap anywhere it was measured)

# ------------------------------------------------------------------------------------------------ materials
FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
FONT_FALLBACK = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _png(img):
    b = io.BytesIO()
    img.save(b, "PNG", optimize=True)
    return b.getvalue()


@lru_cache(None)
def hazard_png():
    """Yellow and black caution stripes at 45 degrees, tile 256 x 64 (four stripes), seamless along u."""
    W, H, P = 256, 64, 64
    img = Image.new("RGB", (W, H), (22, 22, 24))
    d = ImageDraw.Draw(img)
    for k in range(-2, W // P + 2):
        x0 = k * P
        d.polygon([(x0, H), (x0 + P // 2, H), (x0 + P // 2 + H, 0), (x0 + H, 0)], fill=(240, 184, 14))
    return _png(img)


@lru_cache(None)
def sign_png(text):
    """A dock sign: white letters on deep blue, a yellow border (the letters and the border glow)."""
    W, H = 1024, 256
    img = Image.new("RGB", (W, H), (12, 18, 32))
    d = ImageDraw.Draw(img)
    d.rectangle([5, 5, W - 6, H - 6], outline=(240, 184, 14), width=10)
    for sx in (1, -1):                           # chevrons at both ends
        cx = W / 2 + sx * 420
        for k in range(2):
            x = cx - sx * k * 34
            d.polygon([(x - sx * 22, 78), (x, 128), (x - sx * 22, 178), (x - sx * 40, 178), (x - sx * 18, 128),
                       (x - sx * 40, 78)], fill=(240, 184, 14))
    font = ImageFont.truetype(FONT if os.path.exists(FONT) else FONT_FALLBACK, 150)
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=font)
    d.text(((W - (x1 - x0)) / 2 - x0, (H - (y1 - y0)) / 2 - y0), text, font=font, fill=(255, 255, 255))
    return _png(img)


FRAME = Material("cr_frame", (0.60, 0.63, 0.68), rough=0.5, metal=0.45)
FRAME_DARK = Material("cr_frame_dark", (0.26, 0.28, 0.31), rough=0.55, metal=0.5)
PIER = Material("cr_pier", (0.70, 0.72, 0.76), rough=0.75, metal=0.1)
CYL = Material("cr_cylinder", (0.10, 0.11, 0.13), rough=0.35, metal=0.8)
CHROME = Material("cr_chrome", (0.92, 0.93, 0.95), rough=0.06, metal=1.0)
FITTING = Material("cr_fitting", (0.55, 0.57, 0.60), rough=0.3, metal=0.9)
RUBBER = Material("cr_pad", (0.05, 0.05, 0.055), rough=0.9, metal=0.0)
HOSE = Material("cr_hose", (0.04, 0.04, 0.045), rough=0.65, metal=0.0)
GRATING = Material("cr_grating", (0.16, 0.17, 0.19), rough=0.7, metal=0.5)
HAZARD = Material("cr_hazard", (1.0, 1.0, 1.0), rough=0.6, metal=0.1, texture=hazard_png())
GLOW = Material("cr_light_ring", (0.55, 0.78, 1.0), rough=0.2, emissive=(0.35, 0.62, 1.0))
BEACON = Material("cr_beacon", (0.9, 0.1, 0.08), rough=0.3, emissive=(1.0, 0.1, 0.06))
LAMP = Material("cr_lamp", (1.0, 0.95, 0.85), rough=0.2, emissive=(1.0, 0.93, 0.8))
STATUS = Material("cr_status", (0.2, 0.9, 0.4), rough=0.3, emissive=(0.2, 1.0, 0.4))
SIGNS = {n: Material("cr_sign_dock%d" % n, (1.0, 1.0, 1.0), rough=0.4, emissive=(1.0, 1.0, 1.0),
                     texture=sign_png("DOCK %d" % n), emissive_map=True) for n in SHIPS}

# ------------------------------------------------------------------------------------------------ helpers
Z = np.array([0.0, 0.0, 1.0])


def _np(p):
    return np.asarray(p, dtype=np.float64)


def unit(v):
    v = _np(v)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else v


def obox(m, mat, c, ex, ey, half):
    """An oriented box: centre c, axes ex, ey (ez = ex x ey), half sizes; faces out."""
    c, ex, ey = _np(c), unit(ex), _np(ey)
    ey = unit(ey - ex * float(np.dot(ey, ex)))
    ez = np.cross(ex, ey)
    hx, hy, hz = half
    P = [c + sx * hx * ex + sy * hy * ey + sz * hz * ez for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]

    def v(i, j, k):
        return P[(i * 2 + j) * 2 + k]
    faces = [((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)),
             ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
             ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0))]
    for f in faces:
        quad(m, mat, *[v(*ix) for ix in f])


def member(m, mat, P, Q, s, side, s2=None):
    """A square (s x s2) bar from P to Q, one face square to `side`."""
    P, Q = _np(P), _np(Q)
    L = float(np.linalg.norm(Q - P))
    obox(m, mat, (P + Q) / 2.0, Q - P, side, (L / 2.0, s / 2.0, (s2 or s) / 2.0))


def box_band(m, mat, c, ex, hx, hy, z0, z1, tile=None):
    """The four upright faces of a box band (centre c's x, y; axes ex and Z x ex; half sizes hx, hy) from z0 to z1,
    textured (u along the faces, one tile every `tile` m; v up the band)."""
    ex = unit(_np(ex) - Z * float(np.dot(_np(ex), Z)))
    ey = np.cross(Z, ex)
    c = _np(c)
    tile = tile or 4.0 * (z1 - z0)
    corners = [c + ex * hx - ey * hy, c + ex * hx + ey * hy, c - ex * hx + ey * hy, c - ex * hx - ey * hy]
    u = 0.0
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        L = float(np.linalg.norm(b - a))
        a0, b0 = a.copy(), b.copy()
        a0[2] = b0[2] = z0
        a1, b1 = a0 + Z * (z1 - z0), b0 + Z * (z1 - z0)
        quad(m, mat, a0, b0, b1, a1, uv=[(u / tile, 1.0), ((u + L) / tile, 1.0), ((u + L) / tile, 0.0), (u / tile, 0.0)])
        u += L


def _oct(hw, ch):
    """An octagon: a square of half width hw with its corners cut by ch, counter-clockwise."""
    a, b = hw, hw - ch
    return [(a, -b), (a, b), (b, a), (-b, a), (-a, b), (-a, -b), (-b, -a), (b, -a)]


def prism(m, mat, P0, P1, ex, hw, ch, caps=True, tile=None):
    """An octagonal prism from P0 to P1 (section: _oct(hw, ch) in ex, ey = ez x ex), flat faces; textured along its
    perimeter when tile is given."""
    P0, P1 = _np(P0), _np(P1)
    ez = unit(P1 - P0)
    ex = unit(_np(ex) - ez * float(np.dot(_np(ex), ez)))
    ey = np.cross(ez, ex)
    sec = [ex * x + ey * y for x, y in _oct(hw, ch)]
    bot = [P0 + s for s in sec]
    top = [P1 + s for s in sec]
    u = 0.0
    for k in range(8):
        k2 = (k + 1) % 8
        L = float(np.linalg.norm(bot[k2] - bot[k]))
        uv = None
        if tile:
            uv = [(u / tile, 1.0), ((u + L) / tile, 1.0), ((u + L) / tile, 0.0), (u / tile, 0.0)]
        quad(m, mat, bot[k], bot[k2], top[k2], top[k], uv=uv)
        u += L
    if caps:
        for k in range(1, 7):
            m.add(mat, [top[0], top[k], top[k + 1]], [ez] * 3, [(0, 1, 2)])
            m.add(mat, [bot[0], bot[k + 1], bot[k]], [-ez] * 3, [(0, 1, 2)])


def cyl(m, mat, P0, P1, r, n=16, caps=(True, True)):
    frustum_smooth(m, mat, _np(P0), _np(P1), r, r, n=n, caps=caps)


def sign(m, mat, c, N, w, h):
    """A sign quad (w x h) at c facing N (horizontal), reading left to right for someone facing it."""
    c, N = _np(c), unit(N)
    R = np.cross(-N, Z)
    p0 = c - R * w / 2.0 - Z * h / 2.0
    p1 = c + R * w / 2.0 - Z * h / 2.0
    quad(m, mat, p0, p1, p1 + Z * h, p0 + Z * h, uv=[(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)])


def fit_plane(pts):
    """Least squares w = a + b u + c v through [(u, v, w)]; returns (a, b, c) and the residuals."""
    A = np.array([[1.0, u, v] for u, v, _ in pts])
    W = np.array([w for _, _, w in pts])
    sol = np.linalg.lstsq(A, W, rcond=None)[0]
    return sol, W - A @ sol


class Frame:
    """Ship n's frame: world = P + A t + L e + Z z."""

    def __init__(self, n):
        (px, py), (ax, ay) = SHIPS[n]
        self.n = n
        self.P = np.array([px, py, 0.0])
        self.A = np.array([ax, ay, 0.0])
        self.L = np.array([-ay, ax, 0.0])

    def w(self, t, e, z):
        return self.P + self.A * t + self.L * e + Z * z


# ------------------------------------------------------------------------------------------------ the parts
def hydraulic(m, top, bottom, side, r_bar, r_rod, frac_barrel, cap=0.5, square=True, rods=True, report=None):
    """A tie-rod hydraulic cylinder from `bottom` (its barrel's end) to `top` (its rod's end): square end caps, the barrel,
    four tie rods, a gland, the chrome rod. `side` is a direction across it (the caps' faces)."""
    top, bottom = _np(top), _np(bottom)
    ax = unit(top - bottom)
    L = float(np.linalg.norm(top - bottom))
    Lb = max(1.0, (L - 2 * cap) * frac_barrel)
    b0 = bottom
    b1 = bottom + ax * cap                       # the bottom cap
    b2 = b1 + ax * Lb                            # the barrel
    b3 = b2 + ax * cap                           # the head cap (gland block)
    hw = r_bar * 1.18
    if square:
        member(m, FITTING, b0, b1, 2 * hw, side)
        member(m, FITTING, b2, b3, 2 * hw, side)
    else:
        cyl(m, FITTING, b0, b1, hw)
        cyl(m, FITTING, b2, b3, hw)
    cyl(m, CYL, b1, b2, r_bar)
    if rods and square:
        s = unit(_np(side) - ax * float(np.dot(_np(side), ax)))
        s2 = np.cross(ax, s)
        for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            off = (s * a + s2 * b) * (hw - 0.12)
            cyl(m, FITTING, b1 + off - ax * 0.05, b2 + off + ax * 0.05, 0.07, n=6, caps=(False, False))
    cyl(m, FITTING, b3, b3 + ax * 0.35, r_rod * 1.45)     # the gland nut
    cyl(m, CHROME, b3 + ax * 0.35, top, r_rod)
    if report is not None:
        report.update({"barrel": round(Lb, 2), "rod": round(float(np.linalg.norm(top - b3)) - 0.35, 2), "stroke_len": round(L, 2)})
    return b1, b2, b3


def hose(m, pts, r=0.13):
    tube(m, HOSE, pts, r, n=8)


def sag(a, b, dip, n=10):
    """Points from a to b hanging `dip` m in the middle (a parabola)."""
    a, b = _np(a), _np(b)
    return [a + (b - a) * (i / n) - Z * dip * 4.0 * (i / n) * (1 - i / n) for i in range(n + 1)]


def clamp(m, fr, t, e, report):
    """A launch clamp at (t, e): footing, column, mount, cylinder, rod end, shoe and pad on the hull."""
    A, L = fr.A, fr.L
    out = L * (1.0 if e > 0 else -1.0)           # away from the ship's middle
    # ---- the pad: its top the boosters' underside fitted through the five rays, EMBED into it at every one
    hull = HULL_UNDER[(t, e)]
    (a, b, c), res = fit_plane([(dt, de, z) for (dt, de), z in hull.items()])
    s = float(res.max()) + EMBED
    nrm = unit(-A * b - L * c + Z)                # the plane's normal (world)
    pad_top = fr.w(t, e, a + s)
    PAD_T, SHOE_T = 0.25, 0.8
    ea = unit(A - nrm * float(np.dot(A, nrm)))
    obox(m, RUBBER, pad_top - nrm * PAD_T / 2.0, ea, np.cross(nrm, ea), (1.8, 1.3, PAD_T / 2.0))
    obox(m, FRAME, pad_top - nrm * (PAD_T + SHOE_T / 2.0), ea, np.cross(nrm, ea), (1.95, 1.45, SHOE_T / 2.0))
    shoe_bot = float((pad_top - nrm * (PAD_T + SHOE_T))[2])
    x, y = pad_top[0], pad_top[1]
    C = np.array([x, y, 0.0])
    # the rod end under the shoe: two lugs hanging from it, the pin (along L: the shoe rocks across the ship), the
    # rod's eye between the lugs
    for sg in (-1, 1):
        obox(m, FITTING, C + Z * (shoe_bot - 0.5) + L * sg * 0.7, A, L, (0.5, 0.15, 0.6))
    cyl(m, FITTING, C + Z * (shoe_bot - 0.6) - L * 0.95, C + Z * (shoe_bot - 0.6) + L * 0.95, 0.28)
    obox(m, FITTING, C + Z * (shoe_bot - 0.65), A, L, (0.42, 0.5, 0.45))
    rod_end = shoe_bot - 1.1
    # ---- the footing (as deep as the dish falls away under it) and its top plate, a caution band
    g = GROUND[fr.n][(t, e)]
    fb, ft = min(g) - 0.6, max(g) + 0.8
    obox(m, PIER, C + Z * (fb + ft) / 2.0, A, L, (FOOT, FOOT, (ft - fb) / 2.0))
    box_band(m, HAZARD, C, A, FOOT + 0.02, FOOT + 0.02, ft - 0.55, ft - 0.05)
    obox(m, FITTING, C + Z * (ft + 0.1), A, L, (2.5, 2.5, 0.12))
    ft += 0.2
    # ---- the column's top: the mount (plate, lugs, pin along A: the clamp swings out sideways) and the cylinder
    STACK = 1.6                                   # the mount: plate 0.4, lugs and pin 1.2
    BAR = 6.0                                     # the cylinder's whole length (caps, barrel, gland) ...
    ROD = 3.0                                     # ... and the rod showing
    cyl_bot = rod_end - ROD - BAR
    col_top = cyl_bot - STACK
    assert col_top - ft > 3.0, ("no room for the column", fr.n, t, e, col_top, ft)
    prism(m, FRAME, C + Z * (ft - 0.15), C + Z * col_top, A, 1.45, 0.42)
    k = ft + 6.0
    while k < col_top - 2.5:                      # stiffener collars every 6 m
        prism(m, FRAME_DARK, C + Z * (k - 0.2), C + Z * (k + 0.2), A, 1.58, 0.46)
        k += 6.0
    prism(m, GLOW, C + Z * (col_top - 2.3), C + Z * (col_top - 2.12), A, 1.5, 0.44, caps=False)
    prism(m, HAZARD, C + Z * (col_top - 1.5), C + Z * (col_top - 0.1), A, 1.47, 0.43, caps=False, tile=5.6)
    # the mount: a plate, two lugs, the pin (along L: the clamp tips away across the ship) through the cylinder's tongue
    obox(m, FITTING, C + Z * (col_top + 0.2), A, L, (1.7, 1.7, 0.2))
    for sg in (-1, 1):
        obox(m, FITTING, C + Z * (col_top + 1.0) + L * sg * 1.3, A, L, (0.6, 0.17, 0.65))
    cyl(m, FITTING, C + Z * (col_top + 1.05) - L * 1.6, C + Z * (col_top + 1.05) + L * 1.6, 0.3)
    obox(m, FITTING, C + Z * (col_top + 1.05), A, L, (0.55, 1.05, 0.6))
    rep = {}
    b1, b2, b3 = hydraulic(m, C + Z * rod_end, C + Z * cyl_bot, A, 0.95, 0.5, (BAR - 1.0) / (BAR + ROD - 1.0),
                           report=rep)
    # ---- the hydraulic power unit on the footing and two hoses to the cylinder's ports (on its outer side)
    hpu = C + out * 2.0 + Z * (ft + 0.55)
    obox(m, FRAME_DARK, hpu, A, L, (0.8, 0.45, 0.55))
    obox(m, STATUS, hpu + out * 0.46 + Z * 0.25, A, L, (0.25, 0.02, 0.06))
    for k_, zp in enumerate((float(b1[2]) + 0.6, float(b2[2]) - 0.6)):
        port = C + out * 0.95 + A * (0.35 if k_ else -0.35) + Z * zp
        cyl(m, FITTING, port - out * 0.1, port + out * 0.3, 0.16, n=8)
        p0 = port + out * 0.3
        pts = [p0, p0 + out * 0.35 - Z * 0.3, C + out * 2.0 + A * (0.35 if k_ else -0.35) + Z * (col_top - 3.0)]
        pts.append(C + out * 2.0 + A * (0.35 if k_ else -0.35) + Z * (ft + 1.1))
        hose(m, pts)
    report.update({"footing": [round(fb, 2), round(ft, 2)], "column": [round(ft, 2), round(col_top, 2)],
                   "column_h": round(col_top - ft, 2), "pad_top": round(float(pad_top[2]), 3),
                   "pad_into_hull": [round(float(s - r_), 3) for r_ in res], "ground_spread": round(max(g) - min(g), 2),
                   "cylinder": rep})
    return {"C": C, "col_top": col_top, "ft": ft}


def bracing(m, fr, cols, report):
    """Ties and cross bracing between the clamps' columns: across each pair, along each side."""
    A, L = fr.A, fr.L
    n_x = 0
    for t in (42.0, 60.0):
        a, b = cols[(t, -8.0)], cols[(t, 8.0)]
        hi = min(a["col_top"], b["col_top"]) - 1.0
        lo = max(a["ft"], b["ft"]) + 3.0
        member(m, FRAME_DARK, a["C"] + Z * hi + L * 1.3, b["C"] + Z * hi - L * 1.3, 1.0, A, 1.3)
        if hi - lo > 6.0:
            member(m, FRAME_DARK, a["C"] + Z * lo + L * 1.3, b["C"] + Z * lo - L * 1.3, 0.9, A)
            member(m, FRAME_DARK, a["C"] + Z * lo + L * 1.3, b["C"] + Z * (hi - 0.7) - L * 1.3, 0.7, A)
            member(m, FRAME_DARK, b["C"] + Z * lo - L * 1.3, a["C"] + Z * (hi - 0.7) + L * 1.3, 0.7, A)
            n_x += 1
    for e, ts in ((-8.0, (42.0, 60.0)), (8.0, (42.0, 60.0, 76.0))):
        for t0, t1 in zip(ts, ts[1:]):
            a, b = cols[(t0, e)], cols[(t1, e)]
            hi = min(a["col_top"], b["col_top"]) - 1.0
            member(m, FRAME_DARK, a["C"] + Z * hi + A * 1.3, b["C"] + Z * hi - A * 1.3, 1.0, L, 1.3)
            lo = max(a["ft"], b["ft"]) + 4.0
            if hi - lo > 8.0:                    # a knee brace from the lower footing's column up to the tie
                low, high = (a, b) if a["ft"] < b["ft"] else (b, a)
                d = unit(high["C"] - low["C"])
                member(m, FRAME_DARK, low["C"] + Z * (low["ft"] + 4.0) + d * 1.3, high["C"] + Z * (hi - 0.8) - d * 1.3,
                       0.7, L)
                n_x += 1
    report["bracing"] = n_x


def lamp(m, pos, aim):
    """A floodlight: a housing and its glowing lens, facing `aim`."""
    aim = unit(aim)
    side = unit(np.cross(aim, Z)) if abs(aim[2]) < 0.99 else np.array([1.0, 0.0, 0.0])
    obox(m, FRAME_DARK, pos, aim, side, (0.4, 0.55, 0.4))
    obox(m, LAMP, pos + aim * 0.42, aim, side, (0.03, 0.45, 0.32))


def tower(m, fr, key, report):
    """A service tower: footing, lattice, platforms, the swing arm, the slewing ring, the hammerhead boom with its
    top clamp, lamps, the beacon, signs. Returns its lights (world positions, aims)."""
    T = TOWERS[key]
    A, L = fr.A, fr.L
    tc, ec, hs, top = T["t"], T["e"], T["hs"], T["top"]
    C = fr.w(tc, ec, 0.0)
    g = TOWER_GROUND[fr.n][key]
    fb, ft = min(g) - 0.6, max(g) + 0.6
    obox(m, PIER, C + Z * (fb + ft) / 2.0, A, L, (T["slab"], T["slab"], (ft - fb) / 2.0))
    box_band(m, HAZARD, C, A, T["slab"] + 0.02, T["slab"] + 0.02, ft - 0.5, ft - 0.05)
    posts = [C + A * sa * hs + L * sl * hs for sa in (-1, 1) for sl in (-1, 1)]
    for P in posts:
        member(m, FRAME, P + Z * (ft - 0.2), P + Z * (top + 0.3), 0.9, A)
        obox(m, FITTING, P + Z * (ft + 0.1), A, L, (0.85, 0.85, 0.12))
    # girts every ~5 m and X bracing on the four faces
    levels = [ft + 0.8]
    nlev = max(1, int(round((top - 0.4 - levels[0]) / 5.0)))
    step = (top - 0.4 - levels[0]) / nlev
    levels += [levels[0] + step * (i + 1) for i in range(nlev)]
    faces = [(posts[0], posts[1]), (posts[1], posts[3]), (posts[3], posts[2]), (posts[2], posts[0])]
    n_mem = 0
    for P, Q in faces:
        d = unit(Q - P)
        nf = np.cross(Z, d)
        for z0, z1 in zip(levels, levels[1:]):
            member(m, FRAME_DARK, P + Z * z0 + d * 0.45, Q + Z * z0 - d * 0.45, 0.45, nf)
            member(m, FRAME_DARK, P + Z * z0 + d * 0.45, Q + Z * z1 - d * 0.45, 0.3, nf)
            member(m, FRAME_DARK, Q + Z * z0 - d * 0.45, P + Z * z1 + d * 0.45, 0.3, nf)
            n_mem += 3
        member(m, FRAME_DARK, P + Z * levels[-1] + d * 0.45, Q + Z * levels[-1] - d * 0.45, 0.45, nf)
    # the top deck (grating), its railing
    obox(m, GRATING, C + Z * (top + 0.15), A, L, (hs + 0.9, hs + 0.9, 0.15))
    rail = hs + 0.85
    rc = [C + A * sa * rail + L * sl * rail for sa, sl in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(4):
        for hz in (0.55, 1.1):
            member(m, FRAME, rc[k] + Z * (top + 0.3 + hz), rc[(k + 1) % 4] + Z * (top + 0.3 + hz), 0.08, Z)
        member(m, FRAME, rc[k] + Z * (top + 0.3), rc[k] + Z * (top + 1.45), 0.1, A)
    # ---------------------------------------------------------------- the swing arm and its platform
    az = T["arm_z"]
    obox(m, GRATING, C + Z * (az - 1.75), A, L, (hs + 0.45, hs + 0.45, 0.12))
    face_e = ec - hs                                   # the posts' line on the ship's side
    for hz in (-1.25, 1.25):                           # headers across the face carry the hinge
        member(m, FRAME, fr.w(tc - hs + 0.45, face_e, az + hz), fr.w(tc + hs - 0.45, face_e, az + hz), 0.6, -L)
    hinge = fr.w(tc, face_e - 0.7, az)
    cyl(m, FITTING, hinge - Z * 1.7, hinge + Z * 1.7, 0.35)
    for hz in (-1.25, 1.25):
        obox(m, FITTING, hinge + Z * hz + L * 0.35, A, L, (0.7, 0.55, 0.25))
    # the pad: the flank fitted through nine rays (e = a + b dt + c (z - az)), EMBED into it at every one
    (fa, fb_, fc), fres = fit_plane([(dt, z - az, ee) for (dt, z), ee in FLANK[key].items()])
    fs = float(fres.min()) - EMBED
    e_pad = fa + fs                                    # the pad's face at the arm's line
    nflank = unit(L - A * fb_ - Z * fc)                # the hull's outward normal there (towards the tower)
    pad_c = fr.w(tc, e_pad, az)
    ea = unit(A - nflank * float(np.dot(A, nflank)))
    eb = np.cross(nflank, ea)
    obox(m, RUBBER, pad_c + nflank * 0.125, ea, eb, (1.3, 1.1, 0.125))
    head_c = pad_c + nflank * (0.25 + 0.6)
    obox(m, FRAME, head_c, ea, eb, (1.45, 1.25, 0.6))
    hb = float(np.dot(head_c - fr.P, L)) + 0.6         # the head's back (e)
    box_band(m, HAZARD, head_c, A, 1.47, 0.62, float(head_c[2]) + 0.55, float(head_c[2]) + 1.0)
    span = (face_e - 0.7) - hb                         # hinge to head
    mid = hb + span * 0.45
    member(m, FRAME, fr.w(tc, face_e - 0.95, az), fr.w(tc, mid, az), 2.0, A)            # the outer box
    member(m, FRAME, fr.w(tc, mid + 0.6, az), fr.w(tc, hb - 0.05, az), 1.5, A)          # the inner box (telescopic)
    obox(m, FITTING, fr.w(tc, mid, az), A, L, (1.05, 0.12, 1.05))                       # its collar
    # the arm's cylinder on top, from a lug near the hinge to a lug on the head
    lug0 = fr.w(tc, face_e - 1.6, az + 1.35)
    lug1 = fr.w(tc, hb + 0.4, az + 1.35)
    obox(m, FITTING, lug0 - Z * 0.2, A, L, (0.35, 0.35, 0.35))
    obox(m, FITTING, lug1 - Z * 0.2, A, L, (0.35, 0.35, 0.35))
    arep = {}
    hydraulic(m, lug1, lug0, A, 0.38, 0.2, 0.55, cap=0.3, report=arep)
    # a second cylinder under a long arm: from the tower's face below up to the outer box
    if span > 10.0:
        k0 = fr.w(tc, face_e - 0.6, az - 5.0)
        k1 = fr.w(tc, face_e - 0.95 - (face_e - 0.95 - mid) * 0.7, az - 1.05)
        member(m, FRAME, fr.w(tc - 1.0, face_e, az - 5.0), fr.w(tc + 1.0, face_e, az - 5.0), 0.6, -L)
        hydraulic(m, k1, k0, A, 0.42, 0.24, 0.55, cap=0.3)
    # umbilical hoses from the head's back to the tower, hanging, then down to the platform
    for k, da in enumerate((-0.6, 0.0, 0.6)):
        h0 = fr.w(tc + da, hb + 0.1, az - 0.6)
        h1 = fr.w(tc + da, face_e + 0.2, az - 0.6)
        pts = sag(h0, h1, 0.9 + 0.2 * k)
        pts += [fr.w(tc + da, face_e + 0.2, az - 1.6)]
        hose(m, pts, r=0.16 if k == 1 else 0.12)
    # ---------------------------------------------------------------- the slewing ring and the hammerhead boom
    z_ring = top + 0.3
    cyl(m, FITTING, C + Z * z_ring, C + Z * (z_ring + 0.8), 3.2, n=24)
    zb = z_ring + 0.8                                  # the boom's underside
    BH, BW = 2.6, 2.6
    e_root = ec + hs + 4.5
    # the top clamp's pad: the ship's back fitted through nine rays (z = a + b dt + c de), EMBED into it at every one
    (ta, tb, tcf), tres = fit_plane([(dt, de, z) for (dt, de), z in TOP[key].items()])
    ts_ = float(tres.min()) - EMBED
    tn = unit(-A * tb - L * tcf + Z)
    tpad = fr.w(tc, TOP_E, ta + ts_)                   # the pad's underside at the clamp's line
    e_tip = TOP_E - 1.6
    chords = [(sa, sz) for sa in (-1, 1) for sz in (0, 1)]
    for sa, sz in chords:
        z = zb + 0.25 + sz * (BH - 0.5)
        member(m, FRAME, fr.w(tc + sa * (BW / 2 - 0.25), e_root, z), fr.w(tc + sa * (BW / 2 - 0.25), e_tip, z), 0.5, Z)
    nb = max(2, int(round((e_root - e_tip) / 3.2)))
    for i in range(nb + 1):
        ee = e_root + (e_tip - e_root) * i / nb
        for sa in (-1, 1):
            a_ = tc + sa * (BW / 2 - 0.25)
            member(m, FRAME_DARK, fr.w(a_, ee, zb + 0.5), fr.w(a_, ee, zb + BH - 0.5), 0.3, A)
            if i < nb:
                e2 = e_root + (e_tip - e_root) * (i + 1) / nb
                z0, z1 = (zb + 0.5, zb + BH - 0.5) if i % 2 == 0 else (zb + BH - 0.5, zb + 0.5)
                member(m, FRAME_DARK, fr.w(a_, ee, z0), fr.w(a_, e2, z1), 0.25, A)
        for sz in (0, 1):
            z = zb + 0.25 + sz * (BH - 0.5)
            member(m, FRAME_DARK, fr.w(tc - BW / 2 + 0.5, ee, z), fr.w(tc + BW / 2 - 0.5, ee, z), 0.25, L)
    obox(m, FRAME, fr.w(tc, e_tip + 0.15, zb + BH / 2), A, L, (BW / 2, 0.15, BH / 2))
    obox(m, FRAME, fr.w(tc, e_root - 0.15, zb + BH / 2), A, L, (BW / 2, 0.15, BH / 2))
    # the counterweight over the boom's back end; the A-frame and its pendants
    cw = fr.w(tc, e_root - 1.9, zb + BH + 1.4)
    obox(m, FRAME_DARK, cw, A, L, (1.6, 1.9, 1.4))
    box_band(m, HAZARD, cw, A, 1.62, 1.92, float(cw[2]) + 0.75, float(cw[2]) + 1.3)
    apex = fr.w(tc, ec, zb + BH + 9.0)
    for sa in (-1, 1):
        member(m, FRAME, fr.w(tc + sa * 1.3, ec + 1.4, zb + BH), apex - L * 0.0, 0.45, L)
        member(m, FRAME, fr.w(tc + sa * 1.3, ec - 1.4, zb + BH), apex, 0.45, L)
    for tgt in (fr.w(tc, e_tip + 0.6, zb + BH), fr.w(tc, e_root - 1.0, zb + BH + 2.8)):
        cyl(m, FITTING, apex, tgt, 0.12, n=6)
    ball(m, BEACON, apex + Z * 0.75, 0.45)
    obox(m, FRAME_DARK, apex + Z * 0.15, A, L, (0.35, 0.35, 0.3))
    # the top clamp: a hanger under the boom's tip, the cylinder down, the rod end, the shoe and its pad on the ship
    hz = zb                                            # the hanger's top against the boom's underside
    obox(m, FITTING, fr.w(tc, TOP_E, hz - 0.3), A, L, (1.4, 1.4, 0.3))
    for sg in (-1, 1):                                 # lugs, the pin (along A), the cylinder's tongue between them
        obox(m, FITTING, fr.w(tc, TOP_E, hz - 1.15) + A * sg * 1.2, A, L, (0.17, 0.6, 0.55))
    cyl(m, FITTING, fr.w(tc, TOP_E, hz - 1.15) - A * 1.45, fr.w(tc, TOP_E, hz - 1.15) + A * 1.45, 0.3)
    obox(m, FITTING, fr.w(tc, TOP_E, hz - 1.15), A, L, (0.95, 0.5, 0.5))
    shoe_top = tpad + tn * (0.25 + 0.8)
    ea2 = unit(A - tn * float(np.dot(A, tn)))
    obox(m, RUBBER, tpad + tn * 0.125, ea2, np.cross(tn, ea2), (1.6, 1.6, 0.125))
    obox(m, FRAME, tpad + tn * (0.25 + 0.4), ea2, np.cross(tn, ea2), (1.75, 1.75, 0.4))
    box_band(m, HAZARD, tpad + tn * 0.65, A, 1.77, 1.77, float(shoe_top[2]) - 0.75, float(shoe_top[2]) - 0.1)
    st = float(shoe_top[2])
    rod_end = st + 1.1
    Cc = fr.w(tc, TOP_E, 0.0)
    for sg in (-1, 1):                                 # lugs on the shoe, the pin (along A), the rod's eye
        obox(m, FITTING, Cc + Z * (st + 0.5) + A * sg * 0.7, A, L, (0.15, 0.5, 0.6))
    cyl(m, FITTING, Cc + Z * (st + 0.6) - A * 0.95, Cc + Z * (st + 0.6) + A * 0.95, 0.28)
    obox(m, FITTING, Cc + Z * (st + 0.65), A, L, (0.5, 0.42, 0.45))
    crep = {}
    hydraulic(m, Cc + Z * rod_end, Cc + Z * (hz - 1.6), A, 0.85, 0.45, 0.62, report=crep)
    for k_, da in enumerate((-0.45, 0.45)):            # hoses from the cylinder up into the boom
        p0 = Cc + Z * (hz - 2.6 - 2.5 * k_) + L * 0.9 + A * da
        hose(m, [p0, p0 + L * 0.4 + Z * 0.4, Cc + Z * (zb + 0.4) + L * 1.6 + A * da], r=0.12)
    # floodlights under the boom, at the ship; the signs on the boom's sides and on the tower's outer face
    lights = []
    for de in (6.0, 15.0):
        pos = fr.w(tc + 0.0, TOP_E + de, zb - 0.45)
        aim = unit(fr.w(tc, TOP_E + de * 0.2, float(tpad[2])) - pos - L * 0.0) if de < 10 else unit(-L * 0.6 - Z)
        lamp(m, pos, aim)
        lights.append({"pos": pos, "aim": aim, "kind": "flood"})
    lights.append({"pos": apex + Z * 0.75, "aim": Z, "kind": "beacon"})
    se = (e_tip + (ec - hs)) / 2.0
    sw = min(11.0, (ec - hs) - e_tip - 2.0)
    for sa in (-1, 1):
        pc = fr.w(tc + sa * (BW / 2 + 0.08), se, zb + BH / 2)
        obox(m, FRAME_DARK, pc, A, L, (0.1, sw / 2 + 0.25, BH / 2 + 0.1))
        sign(m, SIGNS[fr.n], pc + A * sa * 0.11, A * sa, sw, BH)
    so = fr.w(tc, ec + hs + 0.55, top - 5.0)
    obox(m, FRAME_DARK, so, A, L, (hs + 0.45, 0.1, 1.05))
    sign(m, SIGNS[fr.n], so + L * 0.11, L, 2 * hs - 1.4, 1.9)
    report.update({"footing": [round(fb, 2), round(ft, 2)], "posts": round(top - ft, 2), "levels": len(levels),
                   "lattice_members": n_mem, "arm": {"z": az, "pad_e": round(e_pad, 3), "span": round(span, 2),
                                                     "pad_into_hull": [round(float(r_ - fs), 3) for r_ in fres],
                                                     "cylinder": arep},
                   "boom": {"z_under": round(zb, 2), "e": [round(e_root, 2), round(e_tip, 2)],
                            "length": round(e_root - e_tip, 2), "bays": nb},
                   "top_clamp": {"pad_under": round(float(tpad[2]), 3),
                                 "pad_into_hull": [round(float(r_ - ts_), 3) for r_ in tres], "cylinder": crep}})
    return lights


def dock(m, n, report):
    fr = Frame(n)
    rep = report.setdefault(n, {"clamps": {}, "towers": {}})
    cols = {}
    for (t, e) in CLAMPS:
        r = rep["clamps"]["%g,%g" % (t, e)] = {}
        cols[(t, e)] = clamp(m, fr, t, e, r)
    bracing(m, fr, cols, rep)
    lights = []
    for key in TOWERS:
        lights += [dict(l_, tower=key) for l_ in tower(m, fr, key, rep["towers"].setdefault(key, {}))]
    rep["lights"] = len(lights)
    return lights


LIGHTS = {}          # dock -> [{"pos": world, "aim": unit, "kind": "flood" | "beacon", "tower": key}]
REPORT = {}


def cradles_mesh(name="cp_skyport_cradles"):
    m = Mesh(name)
    w = Mesh("world")
    REPORT.clear()
    LIGHTS.clear()
    for n in SHIPS:
        LIGHTS[n] = dock(w, n, REPORT)
    # the world frame less ORIGIN
    for mname, (P_, N_, U_, T_, _) in w.parts.items():
        P = np.concatenate(P_) - np.array(ORIGIN)
        m.add(w.mats[mname], P, np.concatenate(N_), np.concatenate(T_), uv=np.concatenate(U_))
    return m


def build_all():
    return {"cp_skyport_cradles": cradles_mesh()}


def report_lines():
    out = []
    for n, r in sorted(REPORT.items()):
        for k, c in r["clamps"].items():
            out.append("dock %d clamp (%s): footing %s (dish spread %.2f m), column %.2f m, pad top %.3f, pad into the "
                       "hull %s, cylinder %s" % (n, k, c["footing"], c["ground_spread"], c["column_h"], c["pad_top"],
                                                 c["pad_into_hull"], c["cylinder"]))
        for k, t in r["towers"].items():
            out.append("dock %d %s tower: footing %s, posts %.2f m, %d levels, %d lattice members; arm at %.1f: pad e "
                       "%.3f, span %.2f m, into the hull %s, cylinder %s; boom under %.2f, %.2f m (%d bays) e %s; top "
                       "clamp pad %.3f into the hull %s, cylinder %s"
                       % (n, k, t["footing"], t["posts"], t["levels"], t["lattice_members"], t["arm"]["z"],
                          t["arm"]["pad_e"], t["arm"]["span"], t["arm"]["pad_into_hull"], t["arm"]["cylinder"],
                          t["boom"]["z_under"], t["boom"]["length"], t["boom"]["bays"], t["boom"]["e"],
                          t["top_clamp"]["pad_under"], t["top_clamp"]["pad_into_hull"], t["top_clamp"]["cylinder"]))
        out.append("dock %d: %d bracing members, %d lights" % (n, r["bracing"], r["lights"]))
    return out


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    for key, mm in build_all().items():
        v, t = mm.counts()
        lo, hi = mm.bounds()
        print("%-20s verts %6d tris %6d  box %s .. %s" % (key, v, t, np.round(lo, 2).tolist(), np.round(hi, 2).tolist()))
        mm.write_glb(os.path.join(outdir, key + ".glb"))
    for line in report_lines():
        print(line)
