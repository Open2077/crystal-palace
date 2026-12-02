"""m_core (r36): the Palace Core's engineering hardware -- pipes, risers, valve manifolds, data panels, the overhead
ducts and the maintenance ducts players crawl through.

  python3 m_core.py <out dir> [--preview <png dir>]

The owner (2026-12-01): "THE PALACE CORE - ENGINEERING SECTION NEEDS TOO LOOK LIKE A WORKING CORE OF A SHIP WITH PIPES
MOVING PARTS STEAM ASWEL AS LADDERS AND UPPER PARTS AND VENTS TO CRAWL THROUGH ASWEL AS DATA PANELS AND , A LINEAR
WALKWAY THROUGH IT ASWEL AS LINEAR VENT SYSTEM AND PIPING".

  cp_core_pipes_6    a 6 m run of four pipes on wall brackets (an insulated main, red, yellow and blue lines, flanges at
                     the joints and the middle). Origin: the run's start on the wall, at the brackets' foot; the run
                     along +x (0..6), off the wall along +y (to 0.62), up +z (to 0.66). Runs placed end to end join.
  cp_core_riser_6    three pipes rising 6 m against a wall (a valve wheel and a pressure gauge at hand height on the
                     first length; brackets, flanges). Origin: the foot on the wall; up +z (0..6), off the wall +y.
  cp_core_manifold   a floor valve manifold: a header on two stands, four branch lines with gate valves and hand
                     wheels, two gauges, a steam vent on its end (its mouth at local (0.95, 0, 1.64): the steam
                     effect goes there). Origin: the floor under the header's middle; its valves face -y.
  cp_core_data_panel an engineering data panel (2.4 x 1.6 m): a bar graph, a trace, rows of readouts, status lights.
                     Origin: the bottom middle of its back on the wall; it faces +y.
  cp_core_duct_6     a 6 m length of overhead ventilation duct (0.9 x 0.7) with flanges, hanger straps and side
                     grilles. Origin: the duct's top middle at its start; along +x, the body under z = 0, the straps
                     up to z = 0.5 (the ceiling).
  cp_crawl_duct_4    a 4 m maintenance duct to crawl through: 1.8 x 1.75 outside, 1.56 x 1.56 clear inside (crouch),
                     a grated floor, ribs, amber guide lights, a cable tray. Origin: the middle of its floor at its
                     start; along +x (0..4), open at both ends.
  cp_crawl_duct_end  the duct's mouth: a heavy frame with hazard stripes and its grille door swung open. Origin as the
                     duct's (the mouth's frame from x -0.3 to 0, outward along -x).
  cp_crawl_junction  a vent chamber (3 x 3 x 2.6) where the duct's two halves meet: openings for them on +-x, a big
                     square opening on -y for an exhaust fan, room to stand. Origin: the middle of its floor.
  cp_core_rod        a steel hanger rod 1 m long (+z), 6 cm across: stretched to the length wanted.
Deterministic.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, frustum_smooth  # noqa: E402
from kit29 import quad, tube, beam  # noqa: E402

STEEL = Material("core galvanized steel", (0.52, 0.54, 0.56), rough=0.42, metal=0.85)
DARK = Material("core dark steel", (0.11, 0.115, 0.125), rough=0.5, metal=0.7)
CLAD = Material("core pipe cladding", (0.74, 0.76, 0.78), rough=0.32, metal=0.9)
RED = Material("core pipe red", (0.5, 0.05, 0.04), rough=0.45, metal=0.3)
YEL = Material("core pipe yellow", (0.85, 0.6, 0.05), rough=0.5, metal=0.2)
BLUE = Material("core pipe blue", (0.07, 0.22, 0.55), rough=0.45, metal=0.3)
BAND = Material("core band", (0.06, 0.06, 0.07), rough=0.55, metal=0.4)
HAZY = Material("core hazard yellow", (0.9, 0.68, 0.04), rough=0.55)
HAZK = Material("core hazard black", (0.03, 0.03, 0.03), rough=0.6)
GRATE = Material("core grating", (0.2, 0.205, 0.215), rough=0.55, metal=0.8)
SCREEN_BG = Material("core screen black", (0.012, 0.02, 0.028), rough=0.2, metal=0.1)
EM_CYAN = Material("core light cyan", (0.2, 0.8, 1.0), rough=0.4, emissive=(0.25, 0.85, 1.0))
EM_AMBER = Material("core light amber", (1.0, 0.6, 0.1), rough=0.4, emissive=(1.0, 0.55, 0.08))
EM_GREEN = Material("core light green", (0.2, 1.0, 0.4), rough=0.4, emissive=(0.2, 1.0, 0.4))
EM_RED = Material("core light red", (1.0, 0.1, 0.08), rough=0.4, emissive=(1.0, 0.1, 0.06))
GAUGE = Material("core gauge face", (0.92, 0.92, 0.88), rough=0.4, emissive=(0.25, 0.25, 0.22))


def qn(m, mat, p0, p1, p2, p3, n):
    """A quad facing n (its corners in order round it, either way: flipped to face n)."""
    P_ = [np.asarray(p_, float) for p_ in (p0, p1, p2, p3)]
    c = np.cross(P_[1] - P_[0], P_[3] - P_[0])
    if float(np.dot(c, np.asarray(n, float))) < 0.0:
        P_ = P_[::-1]
    quad(m, mat, *P_)


def _ring_x(m, mat, x, yz, r, t):
    """A flange: a short fat disc around a pipe along x at x (thickness t)."""
    frustum_smooth(m, mat, (x - t / 2.0, yz[0], yz[1]), (x + t / 2.0, yz[0], yz[1]), r, r, n=20)


def _ring_z(m, mat, z, xy, r, t):
    frustum_smooth(m, mat, (xy[0], xy[1], z - t / 2.0), (xy[0], xy[1], z + t / 2.0), r, r, n=20)


def _wheel(m, mat, c, axis, R, r=0.018, spokes=4):
    """A hand wheel: a rim of radius R around c, square to axis ('x', 'y' or 'z'), with spokes and a hub."""
    c = np.asarray(c, float)
    if axis == "y":
        u, v, w = np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), np.array([0, 1.0, 0])
    elif axis == "x":
        u, v, w = np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), np.array([1.0, 0, 0])
    else:
        u, v, w = np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])
    pts = [c + R * (math.cos(2 * math.pi * k / 24) * u + math.sin(2 * math.pi * k / 24) * v) for k in range(24)]
    tube(m, mat, pts, r, n=8, closed=True)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes + math.pi / 4
        tube(m, mat, [c, c + R * (math.cos(a) * u + math.sin(a) * v)], r * 0.6, n=6)
    frustum_smooth(m, mat, c - w * 0.03, c + w * 0.03, r * 2.2, r * 2.2, n=12)


def _gauge(m, c, axis_dir, r=0.08):
    """A pressure gauge facing axis_dir (unit): a dark rim, a light face, a red needle."""
    c, d = np.asarray(c, float), np.asarray(axis_dir, float)
    frustum_smooth(m, DARK, c - d * 0.03, c + d * 0.01, r, r, n=20)
    frustum_smooth(m, GAUGE, c + d * 0.01, c + d * 0.016, r * 0.86, r * 0.86, n=20, caps=(False, True))
    up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([0, 1.0, 0])
    side = np.cross(d, up)
    beam(m, EM_RED, c + d * 0.02, c + d * 0.02 + (up * 0.6 + side * 0.45) * r, d, 0.008, 0.004)


def core_pipes():
    m = Mesh("cp_core_pipes_6")
    L = 6.0
    for z in (0.12, 0.54):                                   # the back rails along the wall
        box(m, DARK, (L / 2.0, 0.02, z), (L, 0.04, 0.08))
    for x in (0.6, 3.0, 5.4):                                # the brackets: a frame round the bundle
        box(m, DARK, (x, 0.32, 0.02), (0.08, 0.64, 0.04))
        box(m, DARK, (x, 0.32, 0.64), (0.08, 0.64, 0.04))
        box(m, DARK, (x, 0.62, 0.33), (0.08, 0.04, 0.6))
    pipes = ((CLAD, 0.17, 0.22, 0.38, 18), (RED, 0.095, 0.48, 0.44, 14), (YEL, 0.085, 0.47, 0.17, 14),
             (BLUE, 0.065, 0.2, 0.12, 12))
    for mat, r, y, z, n in pipes:
        tube(m, mat, [(0.0, y, z), (L, y, z)], r, n=n)
        for x in (0.035, 3.0, L - 0.035):
            _ring_x(m, STEEL if mat is not CLAD else BAND, x, (y, z), r + 0.035, 0.05)
        if mat is CLAD:
            for x in (1.0, 2.0, 4.0, 5.0):
                _ring_x(m, BAND, x, (y, z), r + 0.006, 0.03)
    # flow arrows on the main (painted chevrons on its outer side)
    for x in (1.5, 4.5):
        qn(m, HAZY, (x - 0.12, 0.395, 0.34), (x + 0.12, 0.395, 0.38), (x + 0.12, 0.395, 0.38), (x - 0.12, 0.395, 0.42), (0, 1, 0))
    return m


def core_riser():
    m = Mesh("cp_core_riser_6")
    H = 6.0
    pipes = ((CLAD, 0.15, -0.32, 0.22, 18), (RED, 0.1, 0.06, 0.2, 14), (YEL, 0.08, 0.36, 0.18, 14))
    for z in (0.5, 3.0, 5.5):                                # the brackets
        box(m, DARK, (0.0, 0.21, z), (1.1, 0.42, 0.05))
        box(m, DARK, (0.0, 0.02, z), (1.1, 0.04, 0.18))
    for mat, r, x, y, n in pipes:
        tube(m, mat, [(x, y, 0.0), (x, y, H)], r, n=n)
        for z in (0.035, 3.0, H - 0.035):
            _ring_z(m, STEEL if mat is not CLAD else BAND, z, (x, y), r + 0.035, 0.05)
    # the red line's valve at hand height (its wheel towards the room) and the main's gauge
    box(m, DARK, (0.06, 0.2, 1.35), (0.26, 0.26, 0.32))
    tube(m, STEEL, [(0.06, 0.33, 1.35), (0.06, 0.5, 1.35)], 0.02, n=8)
    _wheel(m, RED, (0.06, 0.5, 1.35), "y", 0.17)
    tube(m, STEEL, [(-0.32, 0.37, 1.7), (-0.32, 0.45, 1.7)], 0.015, n=8)
    _gauge(m, (-0.32, 0.47, 1.7), (0, 1.0, 0))
    return m


def core_manifold():
    m = Mesh("cp_core_manifold")
    tube(m, CLAD, [(-0.8, 0.0, 1.0), (0.8, 0.0, 1.0)], 0.13, n=18)
    for x in (-0.8, 0.8):
        _ring_x(m, BAND, x, (0.0, 1.0), 0.17, 0.06)
    for x in (-0.62, 0.62):                                  # the stands
        box(m, DARK, (x, 0.0, 0.43), (0.1, 0.3, 0.86))
        box(m, DARK, (x, 0.0, 0.02), (0.3, 0.45, 0.04))
        box(m, HAZY, (x, -0.151, 0.45), (0.1, 0.002, 0.2))
    for k, (x, mat) in enumerate(((-0.45, RED), (-0.15, YEL), (0.15, BLUE), (0.45, RED))):
        tube(m, mat, [(x, 0.0, 1.0), (x, 0.0, 0.0)], 0.055, n=12)
        _ring_z(m, STEEL, 0.03, (x, 0.0), 0.1, 0.05)
        box(m, DARK, (x, 0.0, 0.55), (0.16, 0.16, 0.2))      # the gate valve
        tube(m, STEEL, [(x, -0.08, 0.55), (x, -0.25, 0.55)], 0.015, n=8)
        _wheel(m, mat, (x, -0.25, 0.55), "y", 0.11)
    for x in (-0.3, 0.3):                                    # gauges on the header
        tube(m, STEEL, [(x, 0.0, 1.12), (x, 0.0, 1.24)], 0.015, n=8)
        _gauge(m, (x, -0.02, 1.3), (0, -1.0, 0), r=0.07)
    # the steam vent: an elbow up from the header's end, its mouth open
    tube(m, CLAD, [(0.8, 0.0, 1.0), (0.95, 0.0, 1.0), (0.95, 0.0, 1.55)], 0.08, n=14)
    frustum_smooth(m, STEEL, (0.95, 0.0, 1.55), (0.95, 0.0, 1.62), 0.1, 0.13, n=16, caps=(True, False))
    frustum_smooth(m, BAND, (0.95, 0.0, 1.6), (0.95, 0.0, 1.61), 0.12, 0.12, n=16)
    return m


def data_panel():
    m = Mesh("cp_core_data_panel")
    W, H = 2.4, 1.6
    box(m, DARK, (0.0, 0.06, H / 2.0), (W, 0.12, H))
    for (cx, cz, sx, sz) in ((0.0, H - 0.03, W, 0.06), (0.0, 0.03, W, 0.06), (-W / 2 + 0.03, H / 2, 0.06, H),
                             (W / 2 - 0.03, H / 2, 0.06, H)):
        box(m, STEEL, (cx, 0.13, cz), (sx, 0.02, sz))
    Y = 0.123

    def rect(mat, x0, z0, x1, z1, y=Y):
        qn(m, mat, (x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0), (0, 1, 0))

    # screen 1: a bar graph
    rect(SCREEN_BG, -1.1, 0.5, -0.1, 1.42)
    heights = (0.55, 0.72, 0.48, 0.81, 0.66, 0.39, 0.74, 0.58, 0.86, 0.62)
    for k, hh in enumerate(heights):
        x0 = -1.04 + k * 0.094
        rect(EM_CYAN if hh < 0.8 else EM_AMBER, x0, 0.58, x0 + 0.06, 0.58 + 0.74 * hh, Y + 0.002)
    rect(EM_CYAN, -1.06, 0.555, -0.14, 0.562, Y + 0.002)
    # screen 2: a trace
    rect(SCREEN_BG, 0.05, 1.0, 1.1, 1.42)
    pts = []
    for k in range(41):
        x = 0.09 + 0.97 * k / 40.0
        z = 1.21 + 0.13 * math.sin(k * 0.55) * math.cos(k * 0.17) + 0.04 * math.sin(k * 1.9)
        pts.append((x, z))
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        dx, dz = xb - xa, zb - za
        L = math.hypot(dx, dz)
        nx, nz = -dz / L * 0.008, dx / L * 0.008
        qn(m, EM_AMBER, (xa - nx, Y + 0.002, za - nz), (xa + nx, Y + 0.002, za + nz), (xb + nx, Y + 0.002, zb + nz),
           (xb - nx, Y + 0.002, zb - nz), (0, 1, 0))
    for zl in (1.08, 1.21, 1.34):                            # its grid
        rect(BAND, 0.07, zl - 0.002, 1.08, zl + 0.002, Y + 0.001)
    # screen 3: rows of readouts
    rect(SCREEN_BG, 0.05, 0.5, 1.1, 0.92)
    lens = ((0.32, 0.18, 0.21), (0.25, 0.3, 0.12), (0.4, 0.14, 0.2), (0.22, 0.26, 0.3), (0.35, 0.2, 0.15))
    for r_, row in enumerate(lens):
        z = 0.85 - r_ * 0.07
        x = 0.1
        for seg in row:
            rect(EM_GREEN if (r_ + int(seg * 100)) % 3 else EM_CYAN, x, z - 0.012, x + seg, z + 0.012, Y + 0.002)
            x += seg + 0.06
    # the status lights and the title line
    cols = (EM_GREEN, EM_GREEN, EM_AMBER, EM_GREEN, EM_RED, EM_GREEN, EM_CYAN, EM_GREEN)
    for k in range(16):
        x = -1.08 + k * 0.142
        rect(cols[k % len(cols)], x, 0.2, x + 0.06, 0.26, Y + 0.004)
        box(m, STEEL, (x + 0.03, 0.125, 0.34), (0.03, 0.02, 0.05))
    rect(EM_CYAN, -1.1, 1.47, 1.1, 1.49)
    return m


def overhead_duct():
    m = Mesh("cp_core_duct_6")
    L = 6.0
    box(m, STEEL, (L / 2.0, 0.0, -0.35), (L, 0.9, 0.7))
    for x in (0.025, 1.5, 3.0, 4.5, L - 0.025):              # flanges
        box(m, DARK, (x, 0.0, -0.35), (0.05, 0.98, 0.78))
    for x in (1.5, 4.5):                                     # hanger straps to the ceiling
        for y in (-0.5, 0.5):
            box(m, DARK, (x, y, -0.05), (0.06, 0.03, 1.1))
        box(m, DARK, (x, 0.0, 0.49), (0.12, 1.06, 0.02))
    for sy in (-1.0, 1.0):                                   # side grilles: a frame and louvres
        y = sy * 0.451
        box(m, DARK, (3.0, y, -0.35), (0.6, 0.004, 0.36))
        for k in range(6):
            box(m, STEEL, (3.0, y + sy * 0.006, -0.49 + k * 0.056), (0.52, 0.008, 0.02))
    return m


def crawl_duct():
    m = Mesh("cp_crawl_duct_4")
    L = 4.0
    YO, ZO, YI, Z0, Z1 = 0.9, 1.75, 0.78, 0.06, 1.62
    # outer shell (facing out) and inner shell (facing in): quads winding CCW seen from the normal side
    qn(m, STEEL, (0, -YO, ZO), (0, YO, ZO), (L, YO, ZO), (L, -YO, ZO), (0, 0, 1))           # top, up
    qn(m, STEEL, (0, -YO, 0), (L, -YO, 0), (L, YO, 0), (0, YO, 0), (0, 0, -1))              # bottom, down
    qn(m, STEEL, (0, -YO, 0), (0, -YO, ZO), (L, -YO, ZO), (L, -YO, 0), (0, -1, 0))          # -y side, out
    qn(m, STEEL, (0, YO, 0), (L, YO, 0), (L, YO, ZO), (0, YO, ZO), (0, 1, 0))               # +y side, out
    qn(m, STEEL, (0, -YI, Z1), (L, -YI, Z1), (L, YI, Z1), (0, YI, Z1), (0, 0, -1))          # ceiling, down
    qn(m, GRATE, (0, -YI, Z0), (0, YI, Z0), (L, YI, Z0), (L, -YI, Z0), (0, 0, 1))           # floor, up
    qn(m, STEEL, (0, -YI, Z0), (L, -YI, Z0), (L, -YI, Z1), (0, -YI, Z1), (0, 1, 0))         # -y wall, facing in
    qn(m, STEEL, (0, YI, Z0), (0, YI, Z1), (L, YI, Z1), (L, YI, Z0), (0, -1, 0))            # +y wall, facing in
    for x, sx in ((0.0, -1.0), (L, 1.0)):                    # the rims at both ends (a rectangle frame)
        rim = [((-YO, 0), (-YI, Z0), (YI, Z0), (YO, 0)), ((YO, 0), (YI, Z0), (YI, Z1), (YO, ZO)),
               ((YO, ZO), (YI, Z1), (-YI, Z1), (-YO, ZO)), ((-YO, ZO), (-YI, Z1), (-YI, Z0), (-YO, 0))]
        for a, b, c, d in rim:
            qn(m, DARK, (x, a[0], a[1]), (x, b[0], b[1]), (x, c[0], c[1]), (x, d[0], d[1]), (sx, 0, 0))
    for x in (0.04, 2.0, L - 0.04):                          # ribs round the outside
        box(m, DARK, (x, 0.0, ZO + 0.02), (0.06, 2 * YO + 0.08, 0.04))
        box(m, DARK, (x, 0.0, -0.0), (0.06, 2 * YO + 0.08, 0.001))
        for sy in (-1.0, 1.0):
            box(m, DARK, (x, sy * (YO + 0.02), ZO / 2.0), (0.06, 0.04, ZO + 0.04))
    for k in range(16):                                      # the floor's bars
        box(m, STEEL, (0.125 + k * 0.25, 0.0, Z0 + 0.012), (0.03, 2 * YI - 0.02, 0.024))
    for x in (0.5, 1.5, 2.5, 3.5):                           # amber guide lights low on both walls
        for sy in (-1.0, 1.0):
            box(m, EM_AMBER, (x, sy * (YI - 0.006), 0.32), (0.12, 0.012, 0.04))
    box(m, DARK, (L / 2.0, YI - 0.07, Z1 - 0.06), (L, 0.12, 0.08))     # the cable tray under the ceiling
    for x in (1.0, 3.0):
        box(m, EM_CYAN, (x, 0.0, Z1 - 0.006), (0.6, 0.05, 0.012))      # a strip light
    return m


def crawl_end():
    m = Mesh("cp_crawl_duct_end")
    D = 0.3
    YI, Z0, Z1 = 0.78, 0.06, 1.62
    box(m, DARK, (-D / 2.0, 0.0, 1.735), (D, 2.0, 0.23))                # head
    box(m, DARK, (-D / 2.0, 0.0, 0.03), (D, 2.0, 0.06))                 # sill (floor height)
    for sy in (-1.0, 1.0):
        box(m, DARK, (-D / 2.0, sy * 0.89, 0.9), (D, 0.22, 1.8))        # jambs
        for k in range(8):                                   # hazard stripes on the jamb's face
            z0 = 0.08 + k * 0.2
            qn(m, HAZY if k % 2 == 0 else HAZK, (-D - 0.002, sy * 0.89 - 0.1, z0), (-D - 0.002, sy * 0.89 - 0.1, z0 + 0.2),
               (-D - 0.002, sy * 0.89 + 0.1, z0 + 0.2), (-D - 0.002, sy * 0.89 + 0.1, z0), (-1, 0, 0))
    for k in range(10):                                      # stripes along the head
        y0 = -0.95 + k * 0.19
        qn(m, HAZY if k % 2 == 0 else HAZK, (-D - 0.002, y0, 1.64), (-D - 0.002, y0, 1.83), (-D - 0.002, y0 + 0.19, 1.83),
           (-D - 0.002, y0 + 0.19, 1.64), (-1, 0, 0))
    # the grille door, hinged on the -y jamb at the mouth, swung open 105 degrees outward (towards -x)
    hx, hy = -D, -YI
    ang = math.radians(105.0)
    ca, sa = math.cos(ang), math.sin(ang)

    def door(px, py):                                       # a point of the shut door (x = -D plane), turned on the hinge
        dx, dy = px - hx, py - hy
        return (hx + dx * ca - dy * sa, hy + dx * sa + dy * ca)
    W = 2 * YI - 0.04
    corners = [(hx, hy + 0.02), (hx, hy + 0.02 + W)]
    for zz in (Z0 + 0.04, Z1 - 0.04):
        a, b = door(*corners[0]), door(*corners[1])
        beam(m, STEEL, (a[0], a[1], zz), (b[0], b[1], zz), (0, 0, 1.0), 0.04, 0.05)
    for k in range(11):
        yy = hy + 0.02 + W * k / 10.0
        a = door(hx, yy)
        beam(m, STEEL, (a[0], a[1], Z0 + 0.04), (a[0], a[1], Z1 - 0.04), (1.0, 0, 0), 0.025, 0.025)
    return m


def crawl_junction():
    m = Mesh("cp_crawl_junction")
    X, Y, H, T = 1.5, 1.5, 2.6, 0.12
    YI, Z0, Z1 = 0.78, 0.06, 1.62
    box(m, GRATE, (0.0, 0.0, 0.03), (2 * X, 2 * Y, 0.06))                         # floor
    box(m, STEEL, (0.0, 0.0, H - T / 2.0), (2 * X, 2 * Y, T))                     # roof
    box(m, STEEL, (0.0, Y - T / 2.0, H / 2.0), (2 * X, T, H))                     # +y wall (the hall's wall side)
    # -y wall: a square opening 2.2 x 2.2 (the exhaust fan over it)
    box(m, STEEL, (0.0, -Y + T / 2.0, 0.125), (2 * X, T, 0.25))
    box(m, STEEL, (0.0, -Y + T / 2.0, (2.45 + H - T) / 2.0), (2 * X, T, H - T - 2.45))
    for sx in (-1.0, 1.0):
        box(m, STEEL, (sx * (1.1 + (X - 1.1) / 2.0), -Y + T / 2.0, 1.35), (X - 1.1, T, 2.2))
    # +-x walls with the ducts' openings (1.56 wide, from the floor to 1.62)
    for sx in (-1.0, 1.0):
        x = sx * (X - T / 2.0)
        box(m, STEEL, (x, 0.0, (Z1 + H - T) / 2.0), (T, 2 * Y, H - T - Z1))
        for sy in (-1.0, 1.0):
            box(m, STEEL, (x, sy * (YI + (Y - YI) / 2.0), Z1 / 2.0), (T, Y - YI, Z1))
    box(m, EM_CYAN, (0.0, 0.0, H - T - 0.01), (1.6, 0.08, 0.02))                  # a strip light
    for k in range(6):                                                            # hazard stripes under the fan opening
        x0 = -1.1 + k * 0.367
        qn(m, HAZY if k % 2 == 0 else HAZK, (x0, -Y + T + 0.002, 0.13), (x0 + 0.367, -Y + T + 0.002, 0.13),
           (x0 + 0.367, -Y + T + 0.002, 0.25), (x0, -Y + T + 0.002, 0.25), (0, 1, 0))
    return m


def rod():
    m = Mesh("cp_core_rod")
    frustum_smooth(m, DARK, (0, 0, 0), (0, 0, 1.0), 0.03, 0.03, n=10)
    return m


def build_all():
    return {mm.name: mm for mm in (core_pipes(), core_riser(), core_manifold(), data_panel(), overhead_duct(), crawl_duct(),
                                   crawl_end(), crawl_junction(), rod())}


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    models = build_all()
    for key, mm in models.items():
        parts = {k: v[4] for k, v in mm.parts.items()}
        assert all(n < 65535 for n in parts.values()), (key, parts)
        mm.write_glb(os.path.join(outdir, key + ".glb"))
        print("%-20s verts %6d tris %6d" % ((key,) + mm.counts()))
    if prev:
        from preview29 import render
        render([(models["cp_core_pipes_6"], (0, 0, 0), 0)], os.path.join(prev, "pipes.png"), eye=(3.0, 3.0, 1.6), target=(3.0, 0.3, 0.35), fov=60)
        render([(models["cp_core_riser_6"], (0, 0, 0), 0)], os.path.join(prev, "riser.png"), eye=(1.2, 3.0, 2.2), target=(0, 0.2, 1.8), fov=55)
        render([(models["cp_core_manifold"], (0, 0, 0), 0)], os.path.join(prev, "manifold.png"), eye=(1.4, -2.6, 1.9), target=(0.1, 0, 0.8), fov=45)
        render([(models["cp_core_data_panel"], (0, 0, 0), 0)], os.path.join(prev, "panel.png"), eye=(0.4, 2.6, 0.9), target=(0, 0.1, 0.8), fov=50)
        render([(models["cp_core_duct_6"], (0, 0, 0), 0)], os.path.join(prev, "duct.png"), eye=(4.5, -3.0, -1.4), target=(3.0, 0, -0.3), fov=55)
        render([(models["cp_crawl_duct_4"], (0, 0, 0), 0), (models["cp_crawl_duct_end"], (0, 0, 0), 0)],
               os.path.join(prev, "crawl.png"), eye=(-2.6, -1.6, 1.4), target=(1.0, 0, 0.8), fov=55)
        render([(models["cp_crawl_junction"], (0, 0, 0), 0)], os.path.join(prev, "junction.png"), eye=(2.0, -4.5, 2.6), target=(0, 0, 1.2), fov=50)
