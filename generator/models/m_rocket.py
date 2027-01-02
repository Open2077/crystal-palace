"""m_rocket (r42): the Orbital Air shuttle's passenger cabin, its window shades, its hatch, and the rocket's flames.

  python3 m_rocket.py <out dir> [--preview <png dir>]

The owner (2026-12-28): "also the crystal palace shuttle ride has many issues ... fix aswell ... also make the rocket ride
acutual rocket ride please add that aswell". The cabin docked at the Sky Port was a dark box of plain panels without a
window, and a flight was a line of messages in it. Now one model is the cabin everywhere: it stands in each docked ship
(the world package, its shades shut: the hull is outside) and it flies (each rider's own game moves one round them:
client/rocket.lua), so the cabin that docks is the cabin that is docked.

Frame: the cabin's own -- origin on the floor under its middle, x to the right (the palace's side at its dock), y to the
nose, z up; metres. Inside: x +-3.55, y +-16, z 0..2.97. The seats are the game's (space_force_1_interior seat_a),
placed by the generator and by each game (SEATS).

  cp_shuttle_cabin   floor (an aisle between lit lines), side walls with eleven panoramic windows a side (one a seat row),
                     ribs between them, overhead bins over a cove light, a lit ceiling channel, the front bulkhead with
                     its screen (our own art), the rear bulkhead, the portal of the airlock's passage (right, y 10..14)
  cp_shuttle_shades  the 22 window shades in one piece, shut; SHADE_UP higher they are open (behind the walls' tops)
  cp_shuttle_leaf    one leaf of the cabin's inner hatch (the portal's two halves: the other turned round); both faces alike
  cp_rocket_flame    the three engines' fire, in the ROCKET's frame (the game's orbital_air_rocket_basic_01.ent: z along the
                     ship, its foot at 0): turned by a third of a turn it fits again, so it flickers by turning
  cp_ship_lamp_red   (r45) a lamp on the rocket's hull, a metre and a half long, to be seen from far: its glass towards +y (the way it
  cp_ship_lamp_white shines), its base behind; generator/entities/make_parts.py sets them on the ship
Deterministic.
"""
import io
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, cbox, frustum_smooth  # noqa: E402

# ------------------------------------------------------------------------------------------------ dimensions
WX = 3.55                       # the side walls' faces
HY = 16.0                       # half the cabin's length
TOPZ = 2.97                     # the ceiling channel
ROWS = [round(6.2 - 2.0 * k, 3) for k in range(11)]          # the seats' pivots (y), row 1 at the nose
COLS = {"A": 2.6, "B": 1.55, "C": -1.55, "D": -2.6}          # ... and columns (x): A, D at the windows
WIN_W, WIN_H, WIN_Z = 1.60, 1.04, 1.42                       # a window: its width (y), height, middle's height
WIN_R = 0.20                                                 # its corners' radius
WIN_DY = 0.30                                                # its middle this far ahead of its row's pivot
WINDOWS = [round(y + WIN_DY, 3) for y in ROWS]
BAND = (0.84, 2.00)                                          # the walls' window band
REVEAL = 0.07                                                # a window's depth
SHADE_X = WX + REVEAL + 0.012
SHADE_UP = 1.20
PORTAL = (10.0, 14.0, 2.36)                                  # the airlock passage's opening: y0, y1, height
BIN_Y = (-15.9, 8.9)                                         # the overhead bins' run
SCREEN = (5.6, 2.0, 1.72)                                    # the front screen: width, height, its middle's height

WHITE = Material("shuttle_white", (0.62, 0.64, 0.66), rough=0.42, metal=0.0)
GREY = Material("shuttle_grey", (0.22, 0.235, 0.25), rough=0.55, metal=0.1)
DARK = Material("shuttle_dark", (0.055, 0.06, 0.07), rough=0.6, metal=0.2)
FLOOR = Material("shuttle_floor", (0.075, 0.08, 0.09), rough=0.78, metal=0.0)
AISLE = Material("shuttle_aisle", (0.12, 0.125, 0.135), rough=0.7, metal=0.0)
STEEL = Material("shuttle_steel", (0.42, 0.44, 0.46), rough=0.32, metal=0.85)
GLOW = Material("shuttle_glow", (0.95, 0.97, 1.0), rough=0.5, emissive=(0.95, 0.97, 1.0))
COVE = Material("shuttle_cove", (0.45, 0.85, 1.0), rough=0.5, emissive=(0.16, 0.42, 0.62))
LINE = Material("shuttle_line", (0.4, 0.85, 1.0), rough=0.5, emissive=(0.25, 0.75, 1.0))
AMBER = Material("shuttle_amber", (1.0, 0.62, 0.2), rough=0.5, emissive=(0.9, 0.45, 0.08))
SHADE = Material("shuttle_shade", (0.30, 0.31, 0.33), rough=0.6, metal=0.25)
CORE = Material("flame_core", (1.0, 0.95, 0.8), rough=1.0, emissive=(1.0, 0.86, 0.55), double=True)
FIRE = Material("flame_fire", (1.0, 0.5, 0.12), rough=1.0, emissive=(1.0, 0.36, 0.06), double=True)
# the engines' bells' middles in the rocket's frame (x, y at z NOZ_Z), measured on the docked ship in NCWE Studio
NOZZLES = ((11.2, 0.0), (-5.4, 9.25), (-5.4, -9.25))
NOZ_Z, NOZ_R = 13.5, 4.4


def rrect(w, h, r, n=8):
    """A rounded rectangle's boundary (u, v), counter-clockwise from its right side's bottom, n points a corner."""
    pts = []
    for (cx, cy, a0) in ((w / 2 - r, h / 2 - r, 0.0), (-w / 2 + r, h / 2 - r, 90.0), (-w / 2 + r, -h / 2 + r, 180.0),
                         (w / 2 - r, -h / 2 + r, 270.0)):
        for k in range(n):
            a = math.radians(a0 + 90.0 * k / (n - 1))
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _tri(m, mat, pts, want):
    """A flat convex face (its points in order) whose normal points towards `want`."""
    P = np.array(pts, dtype=np.float64)
    n = np.cross(P[1] - P[0], P[2] - P[0])
    k = 3
    while np.linalg.norm(n) < 1e-10 and k < len(P):
        n = np.cross(P[k - 1] - P[0], P[k] - P[0])
        k += 1
    idx = [(0, i, i + 1) for i in range(1, len(P) - 1)]
    if float(np.dot(n, np.array(want, dtype=np.float64))) < 0:
        idx = [(a, c, b) for a, b, c in idx]
    m.add_flat(mat, P, np.array(idx))


def wall_window(m, side, y0, y1, yc):
    """A bay of the window band with its hole, the hole's reveal and its bezel. side: +1 right, -1 left."""
    z0, z1 = BAND
    hole = [(yc + u, WIN_Z + v) for u, v in rrect(WIN_W, WIN_H, WIN_R)]
    X, inw = side * WX, (-side, 0.0, 0.0)
    # the panel round the hole: each boundary point's ray out to the bay's edge
    def edge(p):
        dy, dz = p[0] - yc, p[1] - WIN_Z
        t = 1e9
        if dy > 1e-9: t = min(t, (y1 - yc) / dy)
        if dy < -1e-9: t = min(t, (y0 - yc) / dy)
        if dz > 1e-9: t = min(t, (z1 - WIN_Z) / dz)
        if dz < -1e-9: t = min(t, (z0 - WIN_Z) / dz)
        return (yc + dy * t, WIN_Z + dz * t)
    outer = [edge(p) for p in hole]
    corners = [(y1, z1), (y0, z1), (y0, z0), (y1, z0)]
    N = len(hole)
    for i in range(N):
        a, b, ao, bo = hole[i], hole[(i + 1) % N], outer[i], outer[(i + 1) % N]
        ring = [a, ao]
        for c in corners:                                    # a bay's corner between the two rays
            same_y = abs(ao[0] - c[0]) < 1e-6 or abs(ao[1] - c[1]) < 1e-6
            other = abs(bo[0] - c[0]) < 1e-6 or abs(bo[1] - c[1]) < 1e-6
            if same_y and other and not (abs(ao[0] - bo[0]) < 1e-6 or abs(ao[1] - bo[1]) < 1e-6):
                ring.append(c)
        ring += [bo, b]
        _tri(m, WHITE, [(X, q[0], q[1]) for q in ring], inw)
        # the reveal: from the wall's face out to the shade, facing the hole's middle
        cy, cz = yc - (a[0] + b[0]) / 2, WIN_Z - (a[1] + b[1]) / 2
        _tri(m, DARK, [(X, a[0], a[1]), (X, b[0], b[1]), (X + side * REVEAL, b[0], b[1]), (X + side * REVEAL, a[0], a[1])], (0, cy, cz))
    # the bezel: a proud ring round the hole
    r1 = [(yc + u, WIN_Z + v) for u, v in rrect(WIN_W + 0.11, WIN_H + 0.11, WIN_R + 0.055)]
    P = 0.022
    for i in range(N):
        j = (i + 1) % N
        a, b, c, d = hole[i], hole[j], r1[j], r1[i]
        _tri(m, STEEL, [(X - side * P, *a), (X - side * P, *b), (X - side * P, *c), (X - side * P, *d)], inw)
        cy, cz = yc - (a[0] + b[0]) / 2, WIN_Z - (a[1] + b[1]) / 2
        _tri(m, STEEL, [(X - side * P, *a), (X - side * P, *b), (X, *b), (X, *a)], (0, cy, cz))
        _tri(m, STEEL, [(X - side * P, *d), (X - side * P, *c), (X, *c), (X, *d)], (0, -cy, -cz))


def strip(m, mat, side, prof, y0, y1, inside=(0.0, 1.4)):
    """A profile [(x, z), ...] of the right wall (mirrored for the left) run from y0 to y1, facing the cabin's middle."""
    for (xa, za), (xb, zb) in zip(prof, prof[1:]):
        want = (side * (inside[0] - (xa + xb) / 2), 0.0, inside[1] - (za + zb) / 2)
        _tri(m, mat, [(side * xa, y0, za), (side * xa, y1, za), (side * xb, y1, zb), (side * xb, y0, zb)], want)


def screen_png(w=1400, h=500):
    """The front screen's picture (our own): the Earth's limb, the palace, the flight's line, Orbital Air."""
    im = Image.new("RGB", (w, h), (3, 8, 18))
    px = np.zeros((h, w, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    px[..., 2] = 26 + 26 * (yy / h)
    px[..., 1] = 10 + 14 * (yy / h)
    px[..., 0] = 4
    cx, cy, r = w * 0.36, h * 3.55, h * 2.95                      # the Earth's limb at the bottom
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    rim = np.exp(-((d - r) / 16.0) ** 2)
    glow = np.clip(1.0 - (d - r) / 150.0, 0, 1) * (d >= r)
    px[..., 0] += 60 * rim + 8 * glow
    px[..., 1] += 170 * rim + 60 * glow
    px[..., 2] += 235 * rim + 120 * glow
    ins = d < r
    px[ins] = px[ins] * 0.0 + np.stack([6 + 10 * rim, 30 + 60 * rim, 58 + 120 * rim], -1)[ins]
    im = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    rng = np.random.default_rng(77)
    for _ in range(260):
        x, y = int(rng.integers(0, w)), int(rng.integers(0, int(h * 0.62)))
        c = int(rng.integers(90, 230))
        dr.point((x, y), fill=(c, c, c))
        if c > 205: dr.point((x + 1, y), fill=(c // 2,) * 3)
    fb = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    fr = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    big, mid, sm = ImageFont.truetype(fb, 74), ImageFont.truetype(fb, 30), ImageFont.truetype(fr, 24)
    # the flight's line from the city up to the palace
    pts = []
    for k in range(80):
        t = k / 79.0
        pts.append((w * 0.13 + (w * 0.60) * t, h * 0.80 - (h * 0.52) * math.sin(t * math.pi * 0.52)))
    for k in range(0, 79, 2): dr.line([pts[k], pts[k + 1]], fill=(255, 176, 64), width=4)
    dr.ellipse([pts[0][0] - 9, pts[0][1] - 9, pts[0][0] + 9, pts[0][1] + 9], fill=(255, 176, 64))
    dr.text((pts[0][0] - 60, pts[0][1] + 16), "NIGHT CITY", font=sm, fill=(255, 210, 150))
    # the palace: a stylised wheel station of our own drawing
    X, Y = pts[-1][0] + 60, pts[-1][1] + 4
    dr.line([X, Y - 88, X, Y + 96], fill=(214, 226, 236), width=7)
    for (ry, rx, th) in ((-26, 74, 10), (6, 118, 13), (40, 118, 13), (72, 70, 9)):
        dr.ellipse([X - rx, Y + ry - rx * 0.13, X + rx, Y + ry + rx * 0.13], outline=(214, 226, 236), width=th // 2)
    for k in range(5):
        dr.line([X, Y - 84 + k * 9, X - 92, Y - 104 + k * 9], fill=(120, 170, 205), width=3)
        dr.line([X, Y - 84 + k * 9, X + 92, Y - 98 + k * 9], fill=(120, 170, 205), width=3)
    dr.text((X - 92, Y + 104), "CRYSTAL PALACE", font=sm, fill=(190, 230, 250))
    dr.text((48, 40), "ORBITAL AIR", font=big, fill=(240, 247, 252))
    dr.text((52, 128), "FLIGHT CP-7   WELCOME ABOARD", font=mid, fill=(127, 216, 255))
    dr.line([48, 178, 560, 178], fill=(127, 216, 255), width=3)
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def cabin():
    m = Mesh("cp_shuttle_cabin")
    # ---- the floor: the aisle between two lit lines, the seats' sides
    def flat(mat, x0, x1, y0, y1, z, up=1.0):
        _tri(m, mat, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], (0, 0, up))
    flat(AISLE, -0.98, 0.98, -HY, HY, 0.004)
    for s in (-1, 1):
        a, b = sorted((s * 0.98, s * 1.015))
        flat(LINE, a, b, -HY, HY, 0.006)
        a, b = sorted((s * 1.015, s * 3.62))
        flat(FLOOR, a, b, -HY, HY, 0.004)
    # ---- the side walls
    bays = []
    for yc in WINDOWS: bays.append((yc - 1.0, yc + 1.0, yc))
    y_lo, y_hi = bays[-1][0], bays[0][1]                     # -14.5 .. 7.5
    lower = [(WX + 0.02, 0.0), (WX + 0.02, 0.10), (WX - 0.02, 0.14), (WX, 0.76), (WX - 0.09, 0.78), (WX - 0.09, 0.82), (WX, 0.84)]
    upper = [(WX, 2.00), (3.50, 2.06)]
    cove = [(3.50, 2.06), (3.18, 2.13)]
    bins = [(3.18, 2.13), (2.86, 2.22), (2.70, 2.34), (2.64, 2.50), (2.68, 2.68), (2.84, 2.80)]
    ceil_b = [(2.84, 2.80), (1.95, 2.88), (1.45, 2.90), (1.32, TOPZ), (0.62, TOPZ)]
    plain = [(3.50, 2.06), (3.44, 2.50), (3.10, 2.80), (1.95, 2.88), (1.45, 2.90), (1.32, TOPZ), (0.62, TOPZ)]
    for s in (-1, 1):
        runs = [(-HY, HY)] if s < 0 else [(-HY, PORTAL[0]), (PORTAL[1], HY)]
        for (a, b) in runs:
            strip(m, GREY, s, lower[:4], a, b)
            strip(m, STEEL, s, lower[3:6], a, b)
            strip(m, GREY, s, lower[5:], a, b)
            strip(m, WHITE, s, upper, a, b)
            # the band where there is no window: before the first bay, after the last
            for (c, d) in ((a, min(b, y_lo)), (max(a, y_hi), b)):
                if d - c > 1e-6: strip(m, WHITE, s, [(WX, BAND[0]), (WX, BAND[1])], c, d)
        for (a, b, yc) in bays: wall_window(m, s, a, b, yc)
        # the bins over the seats, their cove light under them; the entry's plain walls
        strip(m, COVE, s, cove, *BIN_Y)
        strip(m, WHITE, s, bins, *BIN_Y)
        strip(m, WHITE, s, ceil_b, *BIN_Y)
        for (a, b) in ((-HY, BIN_Y[0]), (BIN_Y[1], HY)): strip(m, WHITE, s, plain, a, b)
        for ye, sg in ((BIN_Y[0], -1.0), (BIN_Y[1], 1.0)):   # the bins' ends
            poly = [cove[0]] + bins + [(3.10, 2.80), (3.44, 2.50)]
            c = (3.12, 2.45)
            for (p, q) in zip(poly, poly[1:] + poly[:1]):
                _tri(m, WHITE, [(s * c[0], ye, c[1]), (s * p[0], ye, p[1]), (s * q[0], ye, q[1])], (0, sg, 0))
            # ... and the sliver between the ceilings over the bins and over the entry
            _tri(m, WHITE, [(s * 2.84, ye, 2.80), (s * 3.10, ye, 2.80), (s * 1.95, ye, 2.88)], (0, sg, 0))
        # a bin's doors: thin seams, and an amber row light over each row's pair of seats
        for y in ROWS:
            box(m, DARK, (s * 2.655, y + 1.3, 2.50), (0.02, 0.015, 0.34))
            box(m, AMBER, (s * 2.775, y + WIN_DY, 2.262), (0.05, 0.16, 0.012))
        # ribs between the windows, from the floor to the bins
        for y in [y_lo] + [b[1] for b in bays]:
            for (xa, za), (xb, zb) in (((WX - 0.05, 0.86), (WX - 0.05, 1.99)),):
                box(m, GREY, (s * (WX - 0.02), y, (za + zb) / 2), (0.06, 0.20, zb - za))
            box(m, STEEL, (s * (WX - 0.054), y, 1.42), (0.012, 0.035, 0.95))
    # ---- over the portal (its lintel) and round it: a steel frame with a lit line
    s = 1
    y0, y1, h = PORTAL
    for (za, zb, mat) in ((h, 2.06, WHITE),) if h < 2.06 else ():
        strip(m, mat, s, [(WX, za), (WX, zb)], y0, y1)
    # the wall's top over the portal: from the lintel's height up along the plain profile
    top = [(3.462, h), (3.44, 2.50), (3.10, 2.80)]
    strip(m, WHITE, s, top, y0, y1)
    # (the run's plain profile below the lintel's height is open there: cut away below)
    for (cy, sy) in ((y0 - 0.07, 0.14), (y1 + 0.07, 0.14)):
        cbox(m, STEEL, (3.52, cy, h / 2 + 0.02), (0.20, sy, h + 0.04), ch=0.015)
        box(m, LINE, (3.413, cy, h / 2), (0.012, 0.03, h - 0.3))
    cbox(m, STEEL, (3.50, (y0 + y1) / 2, h + 0.09), (0.24, y1 - y0 + 0.28, 0.18), ch=0.015)
    box(m, LINE, (3.373, (y0 + y1) / 2, h + 0.09), (0.012, y1 - y0 - 0.4, 0.03))
    # ---- the ceiling's channel: lit panels between ribs
    n = 16
    step = 2 * HY / n
    for k in range(n):
        a, b = -HY + k * step, -HY + (k + 1) * step
        flat(GLOW, -0.62, 0.62, a + 0.12, b - 0.12, TOPZ - 0.006, -1.0)
        for (c, d) in ((a, a + 0.12), (b - 0.12, b)): flat(GREY, -0.62, 0.62, c, d, TOPZ - 0.006, -1.0)
        for sx in (-1, 1): box(m, STEEL, (sx * 0.66, (a + b) / 2, TOPZ - 0.018), (0.05, step - 0.02, 0.03))
        if BIN_Y[0] < a < BIN_Y[1]:
            for sx in (-1, 1): box(m, GREY, (sx * 1.85, a, 2.862), (1.7, 0.06, 0.035))
    # ---- the bulkheads
    def head(y, sg):
        c = (0.0, 1.45)
        sec = [(WX + 0.02, 0.0), (WX, 2.0), (3.50, 2.06), (3.44, 2.50), (3.10, 2.80), (1.95, 2.88), (1.45, 2.90), (1.32, TOPZ)]
        ring = sec + [(-x, z) for x, z in reversed(sec)]
        for p, q in zip(ring, ring[1:] + ring[:1]):
            _tri(m, GREY, [(c[0], y, c[1]), (p[0], y, p[1]), (q[0], y, q[1])], (0, sg, 0))
    head(HY - 0.03, -1.0)
    head(-HY + 0.03, 1.0)
    w, h_, zc = SCREEN
    scr = Material("shuttle_screen", (1.0, 1.0, 1.0), rough=0.35, emissive=(0.85, 0.85, 0.85), texture=screen_png(), emissive_map=True)
    ys = HY - 0.10
    # seen from the cabin (looking to +y) the picture's left is -x
    m.add(scr, [(-w / 2, ys, zc - h_ / 2), (w / 2, ys, zc - h_ / 2), (w / 2, ys, zc + h_ / 2), (-w / 2, ys, zc + h_ / 2)],
          [(0, -1, 0)] * 4, [(0, 1, 2), (0, 2, 3)], uv=[(0, 1), (1, 1), (1, 0), (0, 0)])
    for (cx, cz, sx, sz) in ((0, zc + h_ / 2 + 0.05, w + 0.2, 0.10), (0, zc - h_ / 2 - 0.05, w + 0.2, 0.10),
                             (-w / 2 - 0.05, zc, 0.10, h_), (w / 2 + 0.05, zc, 0.10, h_)):
        cbox(m, STEEL, (cx, ys + 0.01, cz), (sx, 0.09, sz), ch=0.012)
    box(m, LINE, (0, ys - 0.03, zc - h_ / 2 - 0.13), (w - 0.6, 0.012, 0.03))
    # the rear bulkhead: a crew door between two lockers, a lit line over it
    yr = -HY + 0.03
    cbox(m, WHITE, (0, yr + 0.03, 1.08), (1.02, 0.06, 2.12), ch=0.02)
    cbox(m, STEEL, (0, yr + 0.02, 2.20), (1.30, 0.07, 0.09), ch=0.01)
    for sx in (-1, 1):
        cbox(m, STEEL, (sx * 0.60, yr + 0.02, 1.12), (0.09, 0.07, 2.24), ch=0.01)
        cbox(m, WHITE, (sx * 1.95, yr + 0.16, 1.15), (2.2, 0.30, 2.24), ch=0.02)
        for k in range(4): box(m, DARK, (sx * (0.95 + 0.55 * k), yr + 0.315, 1.15), (0.012, 0.012, 2.1))
        for k in range(3): box(m, STEEL, (sx * (1.35 + 0.55 * k), yr + 0.32, 1.25), (0.05, 0.02, 0.20))
    box(m, LINE, (0, yr + 0.06, 2.30), (3.0, 0.012, 0.03))
    box(m, AMBER, (0.38, yr + 0.066, 1.12), (0.05, 0.012, 0.09))
    # the portal's opening: nothing of the plain wall stays in it
    m.cut_box(3.5, (y0 + y1) / 2, 0.0, -0.075, 0.2, -(y1 - y0) / 2 + 0.001, (y1 - y0) / 2 - 0.001, 0.02, h - 0.001)
    return m


def shades():
    m = Mesh("cp_shuttle_shades")
    for s in (-1, 1):
        for yc in WINDOWS:
            X = s * (SHADE_X + 0.010)
            w, h = WIN_W + 0.10, WIN_H + 0.10
            n = 6
            for k in range(n):                                # slats, a shadow line between them
                zc = WIN_Z - h / 2 + h * (k + 0.5) / n
                box(m, SHADE, (X, yc, zc), (0.020, w, h / n - 0.012))
                box(m, DARK, (X + s * 0.004, yc, WIN_Z - h / 2 + h * (k + 1) / n), (0.012, w, 0.012))
            box(m, AMBER, (X - s * 0.0115, yc, WIN_Z - h / 2 + 0.045), (0.003, 0.34, 0.012))
    return m


LEAF = (2.01, 0.06, 2.37)


def leaf():
    """One half of the inner hatch: x along the portal (0 at the seam .. LEAF[0]), its middle plane at y 0, both faces alike."""
    m = Mesh("cp_shuttle_leaf")
    w, t, h = LEAF
    cbox(m, WHITE, (w / 2, 0, h / 2), (w, t, h), ch=0.012)
    for sy in (-1, 1):
        y = sy * (t / 2 + 0.004)
        cbox(m, GREY, (w / 2, y, 1.18), (w - 0.36, 0.012, 1.55), ch=0.004)
        box(m, LINE, (0.05, y + sy * 0.004, 1.18), (0.025, 0.006, 1.9))
        for k in range(5): box(m, DARK, (w / 2, y + sy * 0.008, 0.62 + 0.28 * k), (w - 0.6, 0.006, 0.02))
        box(m, AMBER, (w - 0.16, y + sy * 0.004, 1.30), (0.07, 0.006, 0.12))
    return m


def flame():
    """Three engines' fire: for each a bright core in a ragged orange sheath and tongues, each with its own noise."""
    m = Mesh("cp_rocket_flame")
    rng = np.random.default_rng(4207)
    for k, (nx, ny) in enumerate(NOZZLES):
        def lathe(mat, prof, n, amp, seed, twist):
            r = np.random.default_rng(seed)
            ph = r.uniform(0, 2 * math.pi, 5)
            fr = np.array([3, 5, 7, 4, 9])
            pos = []
            for (z, rad) in prof:
                f = min(1.0, -z / 12.0)
                for i in range(n):
                    a = 2 * math.pi * i / n + twist * z * 0.02
                    w = sum(math.sin(fr[j] * a + ph[j] + z * (0.17 + 0.05 * j)) for j in range(5)) / 5.0
                    rr = max(0.02, rad * (1.0 + amp * f * w))
                    pos.append((nx + rr * math.cos(a), ny + rr * math.sin(a), NOZ_Z + z))
            tri = []
            for q in range(len(prof) - 1):
                for i in range(n):
                    j = (i + 1) % n
                    a, b, c, d = q * n + i, q * n + j, (q + 1) * n + j, (q + 1) * n + i
                    tri += [(a, c, b), (a, d, c)]
            m.add_smooth(mat, np.array(pos), np.array(tri))
        L = 46.0 + 9.0 * k
        zs = [0, -2, -5, -9, -14, -20, -27, -35, -44]
        core = [(z * L / 58.0, r) for z, r in zip(zs, (3.7, 3.5, 3.0, 2.5, 2.1, 1.6, 1.1, 0.6, 0.1))]
        sheath = [(z * L / 44.0, r) for z, r in zip(zs, (4.4, 4.7, 4.9, 4.8, 4.4, 3.7, 2.8, 1.7, 0.2))]
        lathe(CORE, core, 20, 0.12, 100 + k, 1.0)
        # the sheath is open towards the core: streaks, not a closed cone (the core shows between them)
        r = np.random.default_rng(200 + k)
        for q in range(9):
            a0 = 2 * math.pi * (q + r.uniform(-0.2, 0.2)) / 9
            wd = r.uniform(0.20, 0.34)
            ln = r.uniform(0.62, 1.12)
            pos, tri = [], []
            for i, (z, rad) in enumerate(sheath):
                a = a0 + 0.05 * math.sin(z * 0.21 + q)
                hw = wd * (1.0 - i / (len(sheath) - 1)) + 0.01
                for sgn in (-1, 1):
                    b = a + sgn * hw
                    pos.append((nx + rad * 1.03 * math.cos(b), ny + rad * 1.03 * math.sin(b), NOZ_Z + z * ln))
                if i:
                    v = 2 * i
                    tri += [(v - 2, v - 1, v + 1), (v - 2, v + 1, v)]
            m.add_smooth(FIRE, np.array(pos), np.array(tri))
    return m


LAMP_RED = Material("ship_lamp_red", (1.0, 0.06, 0.04), rough=0.4, emissive=(1.0, 0.05, 0.03))
LAMP_WHITE = Material("ship_lamp_white", (1.0, 0.96, 0.9), rough=0.4, emissive=(1.0, 0.94, 0.86))


def ship_lamp(name, glass):
    """A bulkhead lamp: a dark round base with a collar, and the glass as a rounded cylinder along +y."""
    m = Mesh(name)
    def lathe(mat, prof, n=20):
        pos = np.array([(r * math.cos(2 * math.pi * i / n), y, r * math.sin(2 * math.pi * i / n)) for (y, r) in prof for i in range(n)])
        tri = []
        for q in range(len(prof) - 1):
            for i in range(n):
                j = (i + 1) % n
                a, b, c, d = q * n + i, q * n + j, (q + 1) * n + j, (q + 1) * n + i
                tri += [(a, c, b), (a, d, c)]
        m.add_smooth(mat, pos, np.array(tri))
    lathe(DARK, [(-0.35, 0.02), (-0.35, 0.52), (-0.05, 0.58), (0.10, 0.58), (0.10, 0.44)])
    lathe(glass, [(0.06, 0.42), (0.75, 0.42), (0.98, 0.36), (1.12, 0.22), (1.18, 0.02)])
    return m


MODELS = {"cp_ship_lamp_red": lambda: ship_lamp("cp_ship_lamp_red", LAMP_RED), "cp_ship_lamp_white": lambda: ship_lamp("cp_ship_lamp_white", LAMP_WHITE),
          "cp_shuttle_cabin": cabin, "cp_shuttle_shades": shades, "cp_shuttle_leaf": leaf, "cp_rocket_flame": flame}

if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for k_, f_ in MODELS.items():
        me = f_()
        me.write_glb(os.path.join(out, k_ + ".glb"))
        print(k_, me.counts(), [np.round(b, 3).tolist() for b in me.bounds()], os.path.getsize(os.path.join(out, k_ + ".glb")))
