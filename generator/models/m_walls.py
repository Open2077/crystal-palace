"""m_walls (r44): the palace's walls, designed.

Until r43 every wall was one module of the game (int_mlt_jp_arasaka_a_wall_a_l600.mesh: 6 x 4 m, flat and black) put up
thirteen thousand times and stretched to whatever size was wanted. build44_walls.py finds the runs they make (one plane, next to
each other, doors left open) and asks here for one wall per run, in metres, composed over its whole width and height:

  hall      the tall halls: a granite plinth with a light slot, marble fields between bronze strips, a cornice, then ribbed
            fields and slabs in turn with lit grooves, and at the top a louvre, a cove light, a fascia
  salon     the casinos, the lounge, the club: wainscot, channelled leather in bronze frames, light lines, ribs and marble above
  market    the food hall and the arms market: steel plates, perforated fields, upright orange lights, louvres
  room      flats, suites, hotel rooms: walnut panels, a bronze rail, plaster; storey by storey
  passage   corridors and the flats' fronts: wainscot, rail, linen, plaster
  stone     the spa: courses of honed marble, a light slot at the foot
  clinic    the Medbay: white panels, a service rail with a light and sockets
  works     the crew's and the engineers' levels: painted plates between steel uprights, pipes in a channel, vents
  core      the train elevator's shaft: the lifts' cladding (the sheet cp_core_panel) between steel frames
  skin      the outsides of its spurs: the hull's plating

Two ways to put one up: `inset` (the old modules go; everything in relief lies behind their front) and `onlay` (22 mm in front of
a wall that stays: the game's module hides what is behind it from the renderer, ours cannot).
Frame: the old module's -- x -W..0 along the wall, y into the room (its front at 0.2016), z up from the run's floor."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh  # noqa: E402

FRONT, ONLAY = 0.2016, 0.022
# what each slot is made of: (surface of the game, colour, roughness, metalness), a light ("glow", rgb 0..255, EV) or a sheet of ours
SLOTS = {
    "granite": ("marble", (0.020, 0.020, 0.022), 0.22, 0.0), "bronze": ("metal", (0.46, 0.29, 0.13), 0.30, 1.0), "bronze_dark": ("metal_rolled", (0.16, 0.105, 0.06), 0.38, 1.0),
    "marble_dark": ("sheet", "marble_dark"), "marble_light": ("sheet", "marble_light"), "marble_grey": ("sheet", "marble_grey"), "marble_honey": ("sheet", "marble_honey"),
    "ribs": ("metal_rolled", (0.085, 0.078, 0.072), 0.36, 0.95), "fascia": ("paint", (0.040, 0.041, 0.045), 0.42, 0.35), "gap": ("metal_rolled", (0.012, 0.012, 0.013), 0.7, 0.5),
    "louvre": ("paint", (0.055, 0.055, 0.058), 0.45, 0.35), "walnut": ("walnut", (0.150, 0.083, 0.042), 0.42, 0.0), "walnut_dark": ("walnut", (0.060, 0.034, 0.020), 0.40, 0.0),
    "plaster_warm": ("plaster", (0.42, 0.38, 0.33), 0.75, 0.0), "plaster_dark": ("plaster", (0.10, 0.098, 0.10), 0.7, 0.0), "linen": ("cloth", (0.34, 0.30, 0.25), 0.85, 0.0),
    "leather_red": ("leather", (0.155, 0.018, 0.024), 0.42, 0.0), "velvet_red": ("velvet", (0.120, 0.010, 0.016), 0.8, 0.0), "steel": ("metal", (0.36, 0.37, 0.38), 0.34, 1.0),
    "steel_dark": ("metal_rolled", (0.13, 0.135, 0.145), 0.40, 0.95), "perforated": ("perforated", (0.15, 0.15, 0.155), 0.45, 0.95), "white": ("plastic", (0.66, 0.68, 0.69), 0.38, 0.0),
    "grey": ("plastic", (0.30, 0.31, 0.32), 0.45, 0.0), "rubber": ("rubber", (0.02, 0.02, 0.02), 0.7, 0.0), "painted": ("paint", (0.145, 0.155, 0.165), 0.5, 0.15), "painted_light": ("paint", (0.33, 0.345, 0.35), 0.5, 0.1),
    "pipe": ("metal", (0.40, 0.39, 0.37), 0.36, 1.0), "pipe_copper": ("metal", (0.45, 0.20, 0.10), 0.34, 1.0), "core": ("sheet", "core"), "plate_a": ("sheet", "plate_a"), "plate_c": ("sheet", "plate_c"),
    "light_warm": ("glow", (255, 196, 122), 3.3), "light_soft": ("glow", (255, 214, 160), 2.4), "light_dim": ("glow", (255, 190, 130), 1.2), "light_cyan": ("glow", (70, 200, 255), 3.0),
    "light_orange": ("glow", (255, 140, 40), 3.2), "light_white": ("glow", (235, 242, 255), 3.0),
}
# what a hall is clad in
SCHEMES = {"arasaka": dict(base="marble_dark", slab="marble_dark", ribs="ribs", line="bronze", light="light_soft", slot="light_warm"),
           "resort": dict(base="marble_light", slab="marble_light", ribs="walnut", line="bronze", light="light_soft", slot="light_warm"),
           "galleria": dict(base="marble_grey", slab="marble_dark", ribs="ribs", line="bronze", light="light_soft", slot="light_warm"),
           "cinema": dict(base="walnut_dark", slab="velvet_red", ribs="ribs", line="bronze", light="light_dim", slot="light_dim"),
           "plain": dict(base="marble_grey", slab="plaster_dark", ribs="steel_dark", line="steel", light="light_soft", slot="light_soft")}


def mat(name):
    return Material(name, (0.5, 0.5, 0.5), rough=0.5, metal=0.0)


class Wall:
    """a wall being drawn: its size, where its front and the bottom of its recesses are"""

    def __init__(self, W, H, onlay=False):
        self.W, self.H, self.onlay = W, H, onlay
        self.F = FRONT + ONLAY if onlay else FRONT
        self.B = FRONT if onlay else 0.03
        self.m = Mesh("wall")
        self.k = 0                                          # slabs drawn: each shows another part of its marble

    def y(self, f):
        """a depth: 0 the recesses' bottom, 1 the front"""
        return self.B + (self.F - self.B) * f

    def quad(self, slot, a, b, c, d, n):
        a, b, c, d, n = (np.asarray(v, float) for v in (a, b, c, d, n))
        tri = np.array([[0, 1, 2], [0, 2, 3]])
        self.m.add(mat(slot), [a, b, c, d], np.tile(n, (4, 1)), tri if np.cross(b - a, c - a) @ n > 0 else tri[:, ::-1])

    def face(self, slot, x0, x1, z0, z1, f=1.0):
        y = self.y(f)
        self.quad(slot, (x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), (0, 1, 0))

    def panel(self, slot, x0, x1, z0, z1, f=1.0, bevel=0.014, sides="lrbt", slab=False):
        """a panel with bevelled edges; its sides (left, right, bottom, top) run back into the wall"""
        if x1 - x0 < 0.012 or z1 - z0 < 0.012:
            return
        if slab:                                            # (one slab, one piece of stone)
            slot = "%s#%d" % (slot, self.k % 23)
            self.k += 1
        y, back = self.y(f), self.B
        b = min(bevel, (x1 - x0) * 0.4, (z1 - z0) * 0.4, (y - back) * 0.8)
        s = math.sqrt(0.5)
        self.quad(slot, (x0 + b, y, z0 + b), (x1 - b, y, z0 + b), (x1 - b, y, z1 - b), (x0 + b, y, z1 - b), (0, 1, 0))
        self.quad(slot, (x0, y - b, z0), (x0 + b, y, z0 + b), (x0 + b, y, z1 - b), (x0, y - b, z1), (-s, s, 0))
        self.quad(slot, (x1, y - b, z0), (x1 - b, y, z0 + b), (x1 - b, y, z1 - b), (x1, y - b, z1), (s, s, 0))
        self.quad(slot, (x0, y - b, z0), (x1, y - b, z0), (x1 - b, y, z0 + b), (x0 + b, y, z0 + b), (0, s, -s))
        self.quad(slot, (x0, y - b, z1), (x1, y - b, z1), (x1 - b, y, z1 - b), (x0 + b, y, z1 - b), (0, s, s))
        self._sides(slot, x0, x1, z0, z1, y - b, sides)

    def bar(self, slot, x0, x1, z0, z1, f=1.0, sides="lrbt"):
        """a plain strip"""
        self.face(slot, x0, x1, z0, z1, f)
        self._sides(slot, x0, x1, z0, z1, self.y(f), sides)

    def _sides(self, slot, x0, x1, z0, z1, y, sides):
        back = self.B
        if "l" in sides:
            self.quad(slot, (x0, back, z0), (x0, y, z0), (x0, y, z1), (x0, back, z1), (-1, 0, 0))
        if "r" in sides:
            self.quad(slot, (x1, back, z0), (x1, y, z0), (x1, y, z1), (x1, back, z1), (1, 0, 0))
        if "b" in sides:
            self.quad(slot, (x0, back, z0), (x1, back, z0), (x1, y, z0), (x0, y, z0), (0, 0, -1))
        if "t" in sides:
            self.quad(slot, (x0, back, z1), (x1, back, z1), (x1, y, z1), (x0, y, z1), (0, 0, 1))

    def across(self, slot, z0, z1, f=1.0, sides="bt"):
        self.bar(slot, -self.W, 0.0, z0, z1, f, sides)

    def light(self, slot, z0, z1, f=0.35):
        self.face(slot, -self.W, 0.0, z0, z1, f)

    def ribs(self, slot, x0, x1, z0, z1, pitch=0.145, top=0.46):
        """upright ribs of trapezoid section"""
        n = max(1, int(round((x1 - x0) / pitch)))
        p, y, back = (x1 - x0) / n, self.F, self.B
        w, g, d = p * top / 2, p * 0.41, self.F - self.B
        if self.onlay:
            g = min(g, w + d)
        q = math.hypot(g - w, d)
        for i in range(n):
            c = x0 + p * (i + 0.5)
            self.face(slot, c - w, c + w, z0, z1)
            self.quad(slot, (c - g, back, z0), (c - w, y, z0), (c - w, y, z1), (c - g, back, z1), (-d / q, (g - w) / q, 0))
            self.quad(slot, (c + g, back, z0), (c + w, y, z0), (c + w, y, z1), (c + g, back, z1), (d / q, (g - w) / q, 0))

    def channels(self, slot, x0, x1, z0, z1, pitch=0.21):
        """upholstery: upright rounded channels"""
        n, k = max(1, int(round((x1 - x0) / pitch))), 5
        p, y = (x1 - x0) / n, self.y(0.97)
        back = self.y(0.50 if not self.onlay else 0.1)
        s0 = math.sin(math.pi * 0.10)
        for i in range(n):
            P, N, I = [], [], []
            for j in range(k + 1):
                t = math.pi * (0.10 + 0.80 * j / k)
                nn = np.array([-math.cos(t) * (y - back), math.sin(t) * p / 2, 0])
                nn /= np.linalg.norm(nn)
                v = (x0 + p * (i + 0.5 - 0.5 * math.cos(t) / math.cos(math.pi * 0.10)), back + (y - back) * (math.sin(t) - s0) / (1 - s0))
                P += [(v[0], v[1], z0), (v[0], v[1], z1)]
                N += [nn, nn]
            for j in range(k):
                q = 2 * j
                I += [(q, q + 1, q + 3), (q, q + 3, q + 2)]
            P, I = np.array(P), np.array(I)
            if np.cross(P[I[0, 1]] - P[I[0, 0]], P[I[0, 2]] - P[I[0, 0]])[1] < 0:
                I = I[:, ::-1]
            self.m.add(mat(slot), P, N, I)

    def tube(self, slot, x0, x1, f, z, r, n=8):
        y, P, N, I = self.y(f), [], [], []
        for j in range(n + 1):
            t = 2 * math.pi * j / n
            d = (0.0, math.cos(t), math.sin(t))
            P += [(x0, y + r * d[1], z + r * d[2]), (x1, y + r * d[1], z + r * d[2])]
            N += [d, d]
        for j in range(n):
            q = 2 * j
            I += [(q, q + 3, q + 1), (q, q + 2, q + 3)]
        P, I = np.array(P), np.array(I)
        if np.cross(P[I[0, 1]] - P[I[0, 0]], P[I[0, 2]] - P[I[0, 0]]) @ np.array(N[0]) < 0:
            I = I[:, ::-1]
        self.m.add(mat(slot), P, N, I)

    def louvre(self, slot, x0, x1, z0, z1, pitch=0.125, f=1.0):
        """blades that lean out and down"""
        n = max(2, int(round((z1 - z0) / pitch)))
        p, y = (z1 - z0) / n, self.y(f)
        for i in range(n):
            a = z0 + p * i
            u, v, w = (self.y(0.15), a + p * 0.95), (y, a + p * 0.30), (y, a + p * 0.12)
            nn = np.array([0, u[1] - v[1], v[0] - u[0]])
            nn = nn / np.linalg.norm(nn)
            self.quad(slot, (x0, *v), (x1, *v), (x1, *u), (x0, *u), nn)
            self.quad(slot, (x0, *w), (x1, *w), (x1, *v), (x0, *v), (0, 1, 0))

    def bays(self, width, x0=None, x1=None):
        """the run in equal fields of about `width`: [(x0, x1)]"""
        a, b = -self.W if x0 is None else x0, 0.0 if x1 is None else x1
        n = max(1, int(round((b - a) / width)))
        return [(a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]

    def back(self, slot="gap", z0=0.0, z1=None):
        """the bottom of the recesses (an onlay has the old wall behind it)"""
        if not self.onlay:
            self.face(slot, -self.W, 0.0, z0, self.H if z1 is None else z1, 0.0)

    def courses(self, slot, x0, x1, z0, z1, h=2.7, joint=0.012, **kw):
        """slabs one above the other"""
        n = max(1, int(round((z1 - z0) / h)))
        for i in range(n):
            a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
            self.panel(slot, x0, x1, a + (joint / 2 if i else 0), b - (joint / 2 if i < n - 1 else 0), slab=slot.startswith("marble"), **kw)


# ------------------------------------------------------------------------------------------------ the designs
def _field(w, x0, x1, z0, z1, S, kind):
    """one tall bay of a hall, between the cornice and the crown"""
    L = x1 - x0
    if kind == 0 or L < 2.6:                                # ribs, a lit groove, a slab, a lit groove, ribs
        r = L * 0.315
        g = 0.05
        w.ribs(S["ribs"], x0 + 0.05, x0 + r - 0.09, z0, z1)
        w.ribs(S["ribs"], x1 - r + 0.09, x1 - 0.05, z0, z1)
        for c in (x0 + r, x1 - r):
            w.face(S["light"], c - 0.016, c + 0.016, z0, z1, 0.30)
            for s in (-1, 1):
                w.bar(S["line"], c + s * g - 0.009, c + s * g + 0.009, z0, z1, 0.97, sides="lr")
        w.courses(S["slab"], x0 + r + 0.085, x1 - r - 0.085, z0, z1)
    else:                                                   # a slab with a bronze lattice let in, ribs, a slab
        r = L * 0.085
        c = (x0 + x1) / 2
        w.ribs(S["ribs"], c - r, c + r, z0, z1)
        for a, b in ((x0 + 0.03, c - r - 0.05), (c + r + 0.05, x1 - 0.03)):
            w.courses(S["slab"], a, b, z0, z1)
            for f in (0.30, 0.70):
                x = a + (b - a) * f
                w.quad(S["line"], (x - 0.009, w.F + 0.004, z0), (x + 0.009, w.F + 0.004, z0), (x + 0.009, w.F + 0.004, z1), (x - 0.009, w.F + 0.004, z1), (0, 1, 0))
            n = max(1, int(round((z1 - z0) / 2.7)))
            for i in range(n):
                for f in (0.25, 0.75):
                    z = z0 + (z1 - z0) * (i + f) / n
                    w.quad(S["line"], (a + 0.02, w.F + 0.007, z - 0.009), (b - 0.02, w.F + 0.007, z - 0.009), (b - 0.02, w.F + 0.007, z + 0.009), (a + 0.02, w.F + 0.007, z + 0.009), (0, 1, 0))
    for x in (x0, x1):                                      # the seam to the next bay
        w.bar("bronze_dark", max(-w.W, x - 0.022), min(0.0, x + 0.022), z0, z1, 0.9, sides="lr")


def hall(w, scheme="arasaka", turn=0):
    S, H = SCHEMES[scheme], w.H
    w.k = 9 * turn
    w.back()
    zb = min(4.55, H * 0.40)
    top = 3.1 if H > 11 else 0.0
    w.panel("granite", -w.W, 0, 0.0, 0.40, bevel=0.012, sides="t")
    w.light(S["slot"], 0.415, 0.465)
    w.across("bronze_dark", 0.475, 0.510, 0.96)
    fields = w.bays(1.92)
    for i, (a, b) in enumerate(fields):
        w.courses(S["base"], a + 0.022, b - 0.022, 0.525, zb - 0.09, 2.3)
        for x in (a, b):
            w.bar(S["line"], max(-w.W, x - 0.007), min(0.0, x + 0.007), 0.525, zb - 0.09, 0.80, sides="lr")
    w.across(S["line"], zb - 0.065, zb, 1.0)
    for i in range(3):
        w.panel("fascia", -w.W, 0, zb + 0.03 + 0.175 * i, zb + 0.18 + 0.175 * i, bevel=0.010, sides="bt")
    z0 = zb + 0.56
    w.across(S["line"], z0, z0 + 0.03, 1.0)
    z0 += 0.055
    z1 = H - top - (0.05 if top else 0.45)
    for i, (a, b) in enumerate(w.bays(5.7)):
        _field(w, a, b, z0, z1, S, i % 2)
    if top:
        w.across(S["line"], z1 + 0.02, z1 + 0.075)
        w.louvre("louvre", -w.W, 0, z1 + 0.11, H - 1.90)
        w.across("bronze_dark", H - 1.87, H - 1.80)
        w.light(S["slot"], H - 1.76, H - 1.64, 0.2)
        for a, b in ((H - 1.62, H - 0.83), (H - 0.80, H)):
            w.panel("fascia", -w.W, 0, a, b, bevel=0.012, sides="bt")
    else:
        w.across(S["line"], z1 + 0.02, z1 + 0.06)
        w.panel("fascia", -w.W, 0, z1 + 0.08, H, bevel=0.012, sides="b")


def salon(w, turn=0):
    H = w.H
    w.k = 9 * turn
    w.back()
    w.panel("granite", -w.W, 0, 0.0, 0.18, bevel=0.01, sides="t")
    hi = 3.35 if H > 4.6 else H - 0.95
    for a, b in w.bays(1.92):
        w.panel("walnut_dark", a + 0.02, b - 0.02, 0.20, 0.92)
        for x0, x1, z0, z1, s in ((a + 0.02, a + 0.05, 1.06, hi, "lr"), (b - 0.05, b - 0.02, 1.06, hi, "lr"), (a + 0.05, b - 0.05, 1.06, 1.09, "bt"), (a + 0.05, b - 0.05, hi - 0.03, hi, "bt")):
            w.bar("bronze", x0, x1, z0, z1, sides=s)
        w.channels("leather_red", a + 0.055, b - 0.055, 1.095, hi - 0.035)
    w.across("bronze", 0.945, 0.985)
    w.light("light_warm", 0.995, 1.035)
    w.across("bronze", hi + 0.03, hi + 0.065)
    w.light("light_soft", hi + 0.08, hi + 0.12)
    z0 = hi + 0.14
    if H > 7.0:                                             # a tall room: marble and ribs in turn above, a crown
        for i in range(2):
            w.panel("fascia", -w.W, 0, z0 + 0.20 * i, z0 + 0.18 + 0.20 * i, bevel=0.01, sides="bt")
        z0, z1 = z0 + 0.43, H - 1.25
        for i, (a, b) in enumerate(w.bays(1.92)):
            if i % 3 == 1:
                w.ribs("ribs", a + 0.04, b - 0.04, z0, z1)
            else:
                w.courses("marble_dark", a + 0.022, b - 0.022, z0, z1, 2.9)
            for x in (a, b):
                w.bar("bronze", max(-w.W, x - 0.007), min(0.0, x + 0.007), z0, z1, 0.80, sides="lr")
        w.across("bronze", z1 + 0.03, z1 + 0.08)
        w.light("light_warm", z1 + 0.10, z1 + 0.18, 0.2)
        w.louvre("louvre", -w.W, 0, z1 + 0.21, H - 0.45)
        w.panel("fascia", -w.W, 0, H - 0.43, H, bevel=0.012, sides="b")
    else:
        w.panel("fascia", -w.W, 0, z0, H, bevel=0.012, sides="b")


def market(w, turn=0):
    H = w.H
    w.back()
    w.panel("rubber", -w.W, 0, 0.0, 0.20, bevel=0.01, sides="t")
    lo = min(2.9, H * 0.7)
    for i, (a, b) in enumerate(w.bays(2.9)):
        L = b - a
        x1, x2 = a + L * 0.40, a + L * 0.79
        w.panel("steel_dark", a + 0.02, x1 - 0.015, 0.23, lo)
        w.panel("perforated", x1 + 0.015, x2 - 0.015, 0.23, lo, 0.84)
        w.panel("steel_dark", x2 + 0.015, b - 0.02, 0.23, lo * 0.53)
        w.panel("steel", x2 + 0.015, b - 0.02, lo * 0.53 + 0.03, lo)
    w.across("steel", lo + 0.03, lo + 0.08)
    w.light("light_orange", lo + 0.095, lo + 0.135)
    z = lo + 0.15
    if H > 6.5:
        w.louvre("louvre", -w.W, 0, z, z + 0.62)
        z0, z1 = z + 0.66, H - 0.85
        for i, (a, b) in enumerate(w.bays(2.9)):
            n = max(1, int(round((z1 - z0) / 2.4)))
            for q in range(n):
                u, v = z0 + (z1 - z0) * q / n, z0 + (z1 - z0) * (q + 1) / n
                s = "perforated" if (i + q + turn) % 3 == 0 else "painted" if (i + q) % 2 else "steel_dark"
                w.panel(s, a + 0.16, b - 0.16, u + 0.015, v - 0.015, 0.84 if s == "perforated" else 1.0)
            for x in (a, b):
                w.face("light_orange", max(-w.W, x - 0.02), min(0.0, x + 0.02), z0 + 0.3, z1 - 0.3, 0.3)
                for s in (-1, 1):
                    if -w.W <= x + s * 0.115 - 0.03 and x + s * 0.115 + 0.03 <= 0:
                        w.bar("steel_dark", x + s * 0.10 - 0.035, x + s * 0.10 + 0.035, z0, z1, sides="lr")
        w.across("steel", z1 + 0.03, z1 + 0.08)
        w.panel("fascia", -w.W, 0, z1 + 0.11, H, bevel=0.012, sides="b")
    else:
        w.panel("fascia", -w.W, 0, z, H, bevel=0.012, sides="b")


def _storeys(w, h):
    """a wall over several floors: [(z0, z1)], each about h high"""
    n = max(1, int(w.H / (h - 0.1) + 0.25))
    return [(w.H * i / n, w.H * (i + 1) / n) for i in range(n)]


def room(w, storey=4.2, turn=0):
    w.back()
    for z0, z1 in _storeys(w, storey):
        h = z1 - z0
        r = min(2.50, h * 0.6)
        w.panel("bronze_dark", -w.W, 0, z0, z0 + 0.10, bevel=0.006, sides="t")
        for a, b in w.bays(1.55):
            w.panel("walnut", a + 0.006, b - 0.006, z0 + 0.112, z0 + r, bevel=0.007, sides="lrt")
        w.across("bronze", z0 + r + 0.014, z0 + r + 0.038)
        u = z0 + r + 0.052
        if h > 5.2:                                         # a high room: linen to 4.4 m, a picture rail, plaster
            for a, b in w.bays(1.55):
                w.panel("linen", a + 0.006, b - 0.006, u, z0 + 4.40, bevel=0.006, sides="lrb")
            w.across("bronze", z0 + 4.414, z0 + 4.440)
            u = z0 + 4.454
        for a, b in w.bays(3.1):
            w.panel("plaster_warm", a + 0.003, b - 0.003, u, z1, bevel=0.005, sides="b")


def passage(w, storey=4.2, turn=0):
    w.back()
    for z0, z1 in _storeys(w, storey):
        w.panel("bronze_dark", -w.W, 0, z0, z0 + 0.10, bevel=0.006, sides="t")
        wide = w.bays(1.55)
        for a, b in wide:
            w.panel("walnut", a + 0.005, b - 0.005, z0 + 0.112, z0 + 1.08, bevel=0.008, sides="lrt")
            w.panel("linen", a + 0.005, b - 0.005, z0 + 1.14, z0 + 2.86, bevel=0.008, sides="lrbt")
        w.across("bronze", z0 + 1.094, z0 + 1.124)
        w.across("bronze", z0 + 2.876, z0 + 2.900)
        w.panel("plaster_warm", -w.W, 0, z0 + 2.916, z1, bevel=0.005, sides="b")


def stone(w, turn=0):
    w.k = 11 * turn
    w.back()
    w.light("light_soft", 0.0, 0.085, 0.3)
    hs, z, n = (1.45, 1.15, 0.85), 0.10, 0
    zs = [z]
    while z < w.H - 0.5:
        z += hs[n % 3]
        n += 1
        zs.append(z)
    zs[-1] = w.H
    if len(zs) > 2 and zs[-1] - zs[-2] < 0.5:
        del zs[-2]
    for q, (z0, z1) in enumerate(zip(zs, zs[1:])):
        cols = w.bays(2.3 if q % 2 else 1.75)
        for i, (a, b) in enumerate(cols):
            w.panel("marble_honey" if (i * 7 + q * 3) % 7 == 0 else "marble_light", a + 0.004, b - 0.004, z0 + 0.004, z1 - 0.004, bevel=0.007, slab=True)


def clinic(w, turn=0):
    H = w.H
    w.back("grey")
    w.panel("grey", -w.W, 0, 0.0, 0.16, bevel=0.014, sides="t")
    up = [0.18, 1.02, None, 1.34, min(3.22, H - 0.5)]
    for a, b in w.bays(1.5):
        w.panel("white", a + 0.010, b - 0.010, up[0], up[1], bevel=0.014)
        w.panel("white", a + 0.010, b - 0.010, up[3], up[4], bevel=0.014)
        z, n = up[4] + 0.08, max(1, int(round((H - up[4] - 0.08) / 1.4)))
        for i in range(n):
            q = (H - z) / n
            w.panel("white", a + 0.010, b - 0.010, z + q * i + (0.008 if i else 0), z + q * (i + 1) - 0.008, bevel=0.014)
        for f in (0.28, 0.72):                              # sockets on the rail
            x = a + (b - a) * f
            w.panel("grey", x - 0.08, x + 0.08, 1.105, 1.215, 0.9, bevel=0.008)
    w.across("steel", 1.05, 1.075)
    w.across("steel", 1.285, 1.31)
    w.light("light_white", 1.235, 1.265, 0.2)
    w.light("light_cyan", up[4] + 0.025, up[4] + 0.055, 0.2)


def works(w, turn=0):
    H = w.H
    w.back()
    w.panel("rubber", -w.W, 0, 0.0, 0.14, bevel=0.01, sides="t")
    cols = w.bays(1.95)
    for i, (a, b) in enumerate(cols):
        w.panel("painted", a + 0.07, b - 0.07, 0.17, 1.62, bevel=0.016)
        z0, n = 2.42, max(1, int(round((H - 2.42) / 1.9)))
        q = (H - z0) / n
        for k in range(n):
            s = "painted_light" if (i + k + turn) % 2 == 0 else "painted"
            w.panel(s, a + 0.07, b - 0.07, z0 + q * k + (0.012 if k else 0), z0 + q * (k + 1) - 0.012, bevel=0.016)
            if (i + k) % 3 == 0 and b - a > 1.2 and not w.onlay:
                c, zz = (a + b) / 2, z0 + q * k + q * 0.30
                w.panel("steel_dark", c - 0.48, c + 0.48, zz - 0.04, zz + 0.50, 1.02, bevel=0.01)
        for x in (a, b):
            w.bar("steel_dark", max(-w.W, x - 0.045), min(0.0, x + 0.045), 0.14, H, sides="lr")
    w.across("steel_dark", 1.64, 1.67)
    w.across("steel_dark", 2.37, 2.40)
    if w.onlay:                                             # no depth for pipes: a cable duct
        w.panel("steel", -w.W, 0, 1.72, 2.28, 0.9, bevel=0.008, sides="bt")
    else:
        for z, r, s in ((1.77, 0.05, "pipe"), (1.93, 0.07, "pipe"), (2.09, 0.04, "pipe_copper"), (2.21, 0.04, "pipe_copper")):
            w.tube(s, -w.W, 0, 0.5, z, r)
    w.light("light_orange", 2.325, 2.35, 0.4)


def core(w, turn=0):
    """the cladding sheet at its own size, steel frames every four metres"""
    w.face("core", -w.W, 0, 0, w.H, 0.78)
    for z in np.arange(0.0, w.H + 0.01, 4.0):
        w.bar("steel_dark", -w.W, 0, max(0.0, z - 0.09), min(w.H, z + 0.09), sides="bt")
    for x in (-w.W, 0.0):
        w.bar("steel_dark", max(-w.W, x - 0.16), min(0.0, x + 0.16), 0, w.H, 0.97, sides="lr")


def skin(w, turn=0):
    for a, b in w.bays(5.8):
        w.face("plate_c" if int(-a * 1.7 + turn) % 3 else "plate_a", a, b, 0, w.H, 1.0)


DESIGNS = dict(hall=hall, salon=salon, market=market, room=room, passage=passage, stone=stone, clinic=clinic, works=works, core=core, skin=skin)


# ------------------------------------------------------------------------------------------------ one run
def _cells(rects):
    """rectangles [(x0, x1, z0, z1)] -> the fewest big ones a row sweep finds that cover the same"""
    xs, zs = sorted({round(v, 3) for r in rects for v in r[:2]}), sorted({round(v, 3) for r in rects for v in r[2:]})
    full = [[any(r[0] - 2e-3 <= xs[i] and xs[i + 1] <= r[1] + 2e-3 and r[2] - 2e-3 <= zs[k] and zs[k + 1] <= r[3] + 2e-3 for r in rects) for i in range(len(xs) - 1)] for k in range(len(zs) - 1)]
    out = []
    for k in range(len(zs) - 1):
        i = 0
        while i < len(xs) - 1:
            if not full[k][i]:
                i += 1
                continue
            j = i
            while j + 1 < len(xs) - 1 and full[k][j + 1]:
                j += 1
            e = k                                           # the same strip upwards
            while e + 1 < len(zs) - 1 and all(full[e + 1][q] for q in range(i, j + 1)) and not (i and full[e + 1][i - 1]) and not (j + 2 < len(xs) and full[e + 1][j + 1]):
                e += 1
            for q in range(k, e + 1):
                for g in range(i, j + 1):
                    full[q][g] = False
            out.append((xs[i], xs[j + 1], zs[k], zs[e + 1]))
            i = j + 1
    return out


def _window(T, ax, lo, hi):
    """triangles (n, 3, 8: P N UV) cut to lo <= P[ax] <= hi"""
    from m_station import split
    for s, v in ((1.0, hi), (-1.0, -lo)):
        if len(T):
            T = split(T, s * T[:, :, ax] - v)[1]
    return T


def run(design, rects, onlay=False, **kw):
    """the wall of one run: rects [(x0, x1, z0, z1)] in its frame, all within x -W..0, z 0..H -> a meshkit.Mesh"""
    W, H = -min(r[0] for r in rects), max(r[3] for r in rects)
    w = Wall(W, H, onlay)
    DESIGNS[design](w, **kw)
    cells = _cells(rects)
    m = Mesh("wall")
    for name, p in w.m.parts.items():
        P, N, I = np.concatenate(p[0]), np.concatenate(p[1]), np.concatenate(p[3])
        T = np.concatenate([P, N], 1)[I]
        out = T if len(cells) == 1 and abs(cells[0][0] + W) < 2e-3 and abs(cells[0][3] - H) < 2e-3 and cells[0][2] < 2e-3 and abs(cells[0][1]) < 2e-3 else \
            np.concatenate([_window(_window(T, 0, c[0], c[1]), 2, c[2], c[3]) for c in cells])
        if not len(out):
            continue
        A = np.linalg.norm(np.cross(out[:, 1, :3] - out[:, 0, :3], out[:, 2, :3] - out[:, 0, :3]), axis=1)
        out = out[A > 1e-7].reshape(-1, 6)
        _, ix, inv = np.unique(np.round(out, 4), axis=0, return_index=True, return_inverse=True)
        m.add(mat(name), out[ix, :3], out[ix, 3:], inv.reshape(-1, 3))
    return m


def item(design, rects, onlay=False, **kw):
    import wear
    return wear.dressed("cp_wall_" + design, run(design, rects, onlay, **kw), SLOTS)


if __name__ == "__main__":
    for d, W, H in (("hall", 11.44, 22.0), ("hall", 8.5, 8.0), ("salon", 11.44, 12.0), ("salon", 7.7, 8.5), ("market", 11.44, 12.0), ("room", 18.0, 4.2), ("passage", 5.0, 4.2), ("stone", 11.44, 9.0),
                    ("clinic", 8.5, 6.0), ("works", 7.5, 6.0), ("core", 5.6, 24.0), ("skin", 12.0, 5.9)):
        for o in (False, True):
            m = run(d, [(-W, 0, 0, H)], o)
            print("%-8s %5.1f x %4.1f %-6s verts %5d tris %5d" % (d, W, H, "onlay" if o else "inset", *m.counts()), len(m.parts), "slots")
