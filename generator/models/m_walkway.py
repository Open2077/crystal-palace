"""m_walkway (r44): moving walkways, as in an airport, for the palace's ten long bridges and spokes.

"Add airport-style moving walkways" (a player's wish, 2026-12-31). Two belts side by side, people keep to the right: seen along
+y the belt at x > 0 runs to +y, the one at x < 0 to -y. Glass balustrades with running handrails, a light line at their foot,
steel decks, comb plates, landing plates, newels, and over each end a gantry with the lit signs. The belts are the game's own
moving-picture material (metal_base_animated_uv.mt, its gym's treadmill: UvPanningSpeedX carries the picture towards +u, in
widths of the picture a second), slow at the ends and faster in the middle, as fast as the riders are carried (SPEEDS).

  end   8 m: landing, comb, newels, gantry, the first 5.8 m of belt    (turned half round: the other end)
  ramp 10 m, mid 12 m (stretched a little to fit), sign_<place>: the gantry's lettering
Frame: y along the walkway, the floor at z 0. build44_walkways.py places them."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m_hulltex import SIGNS  # noqa: E402
from meshkit import Material, Mesh  # noqa: E402

END, RAMP, MID, COMB = 8.0, 10.0, 12.0, 2.2              # the modules' lengths; where the belt starts in an end
SPEEDS = {"belt_slow": 1.5, "belt_mid": 3.0, "belt_fast": 5.0}   # metres a second
TILE = 1.6                                                  # the belt's picture, metres
IN, OUT = 0.17, 1.47                                        # a belt's edges
GLASS_IN, GLASS_OUT, EDGE = 0.085, 1.575, 1.68             # the panes, the outer deck's edge
TOP, DECK, BELT = 0.975, 0.08, 0.014                        # the handrail's middle, the decks, the belts
R = 0.38                                                    # the newels' radius
NEWEL = 0.77                                                # where the balustrades begin in an end
SECTION = [(-0.040, -0.014), (-0.040, 0.010), (-0.028, 0.024), (0.028, 0.024), (0.040, 0.010), (0.040, -0.014), (0.026, -0.024), (-0.026, -0.024)]


def mat(n):
    return Material(n, (0.5, 0.5, 0.5), rough=0.5, metal=0.0)


class W:
    def __init__(self, name):
        self.m = Mesh(name)

    def quad(self, slot, a, b, c, d, n, uv=None):
        a, b, c, d, n = (np.asarray(v, float) for v in (a, b, c, d, n))
        tri = np.array([[0, 1, 2], [0, 2, 3]])
        self.m.add(mat(slot), [a, b, c, d], np.tile(n, (4, 1)), tri if np.cross(b - a, c - a) @ n > 0 else tri[:, ::-1], uv)

    def box(self, slot, x0, x1, y0, y1, z0, z1, faces="xXyYZ"):
        if x0 > x1:
            x0, x1 = x1, x0
        c = lambda i, j, k: ((x0, x1)[i], (y0, y1)[j], (z0, z1)[k])
        F = {"x": ((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1), (-1, 0, 0)), "X": ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1), (1, 0, 0)), "y": ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1), (0, -1, 0)),
             "Y": ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1), (0, 1, 0)), "z": ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, -1)), "Z": ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1), (0, 0, 1))}
        for f in faces:
            a, b, d, e, n = F[f]
            self.quad(slot, c(*a), c(*b), c(*d), c(*e), n)

    # a belt's picture: u along the way it runs, v from the walkway's middle outwards
    def belt(self, slot, s, y0, y1):
        xa, xb = s * IN, s * OUT
        w = (OUT - IN) / TILE
        self.quad(slot, (xa, y0, BELT), (xb, y0, BELT), (xb, y1, BELT), (xa, y1, BELT), (0, 0, 1),
                  [(s * y0 / TILE, 0), (s * y0 / TILE, w), (s * y1 / TILE, w), (s * y1 / TILE, 0)])

    def rail(self, slot, x, s, path, caps=False):
        """a handrail along a path [(y, z)] in the plane x; s: the way its belt runs"""
        p = np.array(path, float)
        d = np.gradient(p, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        up = np.c_[-d[:, 1], d[:, 0]]
        if up[0] @ (0, 1) < 0:
            up = -up
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        u = s * (p[0, 0] + L * (1 if d[0, 0] >= 0 else -1)) / TILE
        k, S = len(SECTION), SECTION
        per = np.r_[0, np.cumsum([math.dist(S[i], S[(i + 1) % k]) for i in range(k)])]
        for i in range(k):
            a, b = S[i], S[(i + 1) % k]
            n2 = np.array([-(b[1] - a[1]), b[0] - a[0]])
            n2 = n2 / np.linalg.norm(n2)
            if n2 @ ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) < 0:
                n2 = -n2
            P, N, U, I = [], [], [], []
            for j in range(len(p)):
                for q, e in ((a, i), (b, i + 1)):
                    P.append((x + q[0], p[j, 0] + up[j, 0] * q[1], p[j, 1] + up[j, 1] * q[1]))
                    N.append((n2[0], up[j, 0] * n2[1], up[j, 1] * n2[1]))
                    U.append((u[j], (1.36 + 0.14 * per[e] / per[-1]) / TILE))
            for j in range(len(p) - 1):
                I += [(2 * j, 2 * j + 1, 2 * j + 3), (2 * j, 2 * j + 3, 2 * j + 2)]
            P, I = np.array(P), np.array(I)
            if np.cross(P[I[0, 1]] - P[I[0, 0]], P[I[0, 2]] - P[I[0, 0]]) @ np.array(N[0]) < 0:
                I = I[:, ::-1]
            self.m.add(mat(slot), P, N, I, U)

    def pane(self, x, y0, y1, z0, z1, t=0.012):
        self.box("glass", x - t / 2, x + t / 2, y0, y1, z0, z1, "xX")
        self.box("glass_edge", x - t / 2, x + t / 2, y0, y1, z0, z1, "yYZ")


def _sides(w, slot, y0, y1, deck0=None):
    """decks, panes, clamps, light lines and handrails between y0 and y1"""
    d0 = y0 if deck0 is None else deck0
    ends = "y" if deck0 is not None else ""
    w.box("steel", -IN, IN, d0, y1, 0, DECK, "xXZ" + ends)
    for s in (1, -1):
        w.box("steel", s * OUT, s * EDGE, d0, y1, 0, DECK, "xXZ" + ends)
        for x, face in ((s * GLASS_IN, s), (s * GLASS_OUT, -s)):
            w.box("steel_dark", x - 0.024, x + 0.024, d0 + (0.1 if ends else 0), y1, DECK, DECK + 0.055, "xXZ" + ends)
            # the light line on the side of the belt
            w.quad("lamp", (x + face * 0.0255, y0, DECK + 0.016), (x + face * 0.0255, y1, DECK + 0.016), (x + face * 0.0255, y1, DECK + 0.034), (x + face * 0.0255, y0, DECK + 0.034), (face, 0, 0))
            n = max(1, int(round((y1 - y0) / 2.0)))
            for k in range(n):
                a, b = y0 + (y1 - y0) * k / n + 0.006, y0 + (y1 - y0) * (k + 1) / n - 0.006
                w.pane(x, a, b, DECK + 0.055, TOP - 0.045)
                w.box("steel", x - 0.02, x + 0.02, a - 0.05 if k else a, a + 0.05, DECK + 0.055, DECK + 0.13, "xXyYZ")
            w.box("steel_dark", x - 0.016, x + 0.016, y0, y1, TOP - 0.046, TOP - 0.022, "xXz")
            w.rail(slot, x, s, [(y0, TOP), (y1, TOP)])


def straight(name, slot, length):
    w = W(name)
    for s in (1, -1):
        w.belt(slot, s, 0.0, length)
    _sides(w, slot, 0.0, length)
    return w.m


def end():
    w = W("cp_walkway_end")
    slot = "belt_slow"
    yc = NEWEL + R
    for s in (1, -1):
        w.belt(slot, s, COMB, END)
        # the landing: a steel plate with rubber strips, flush with the floor; the comb
        w.box("steel", s * IN, s * OUT, 0.10, COMB - 0.16, 0.0, 0.013, "xXyYZ")
        for k in range(9):
            y = 0.26 + 0.185 * k
            w.box("rubber", s * (IN + 0.05), s * (OUT - 0.05), y, y + 0.09, 0.012, 0.016, "xXyYZ")
        w.box("comb", s * IN, s * OUT, COMB - 0.16, COMB - 0.05, 0.0, 0.020, "xXyYZ")
        n = 26
        for k in range(n):
            x = IN + (OUT - IN) * (k + 0.5) / n
            a, b = s * (x - 0.014), s * (x + 0.014)
            w.quad("comb", (a, COMB - 0.05, 0.020), (b, COMB - 0.05, 0.020), (b, COMB + 0.05, BELT + 0.001), (a, COMB + 0.05, BELT + 0.001), (0, 0.06, 1.0))
            for x_, nx in ((min(a, b), -1), (max(a, b), 1)):
                w.quad("comb", (x_, COMB - 0.05, 0.0), (x_, COMB - 0.05, 0.020), (x_, COMB + 0.05, BELT + 0.001), (x_, COMB + 0.05, 0.0), (nx, 0, 0))
    _sides(w, slot, yc, END, deck0=NEWEL + 0.10)
    arc = [(yc - R * math.sin(t), TOP - R + R * math.cos(t)) for t in np.linspace(0, math.pi, 13)]
    for s in (1, -1):
        for x in (s * GLASS_IN, s * GLASS_OUT):
            # the handrail goes round the newel and back into its box
            w.rail(slot, x, s, [(yc + 0.001, TOP)] + arc[1:] + [(yc + 0.34, TOP - 2 * R)])
            # the newel's glass: half a disc
            r = R - 0.045
            P = [(yc, TOP - R)] + [(yc - r * math.sin(t), TOP - R + r * math.cos(t)) for t in np.linspace(0, math.pi, 13)]
            for sx in (-1, 1):
                V = [(x + sx * 0.006, y, z) for y, z in P]
                I = np.array([(0, k, k + 1) for k in range(1, len(P) - 1)])
                g = np.cross(np.subtract(V[1], V[0]), np.subtract(V[2], V[0]))[0]
                w.m.add(mat("glass"), V, [(sx, 0, 0)] * len(V), I if g * sx > 0 else I[:, ::-1])
            w.box("steel", x - 0.05, x + 0.05, yc + 0.05, yc + 0.62, DECK, TOP - 2 * R + 0.07, "xXyYZ")
        # what one may do here: green on the belt that leaves, red on the one that arrives
        for x in (s * GLASS_IN, s * GLASS_OUT):
            w.box("go" if s > 0 else "stop", x - 0.022, x + 0.022, NEWEL + 0.085, NEWEL + 0.10, 0.018, 0.062, "y")
    # the gantry
    for s in (1, -1):
        w.box("steel_dark", s * 1.80 - 0.055, s * 1.80 + 0.055, 0.945, 1.055, 0, 2.86, "xXyY")
        w.box("steel", s * 1.80 - 0.09, s * 1.80 + 0.09, 0.91, 1.09, 0, 0.03, "xXyYZ")
        w.box("lamp", s * 1.80 - 0.012, s * 1.80 + 0.012, 0.940, 0.9449, 0.25, 2.60, "y")
        w.box("steel_dark", s * 0.90 - 0.83, s * 0.90 + 0.83, 0.955, 1.045, 2.13, 2.72, "xXyYzZ")
        for q in (-0.55, 0.55):
            w.box("steel", s * 0.90 + q - 0.02, s * 0.90 + q + 0.02, 0.98, 1.02, 2.72, 2.80, "xXyY")
    w.box("steel_dark", -1.855, 1.855, 0.935, 1.065, 2.80, 2.92, "xXyYzZ")
    return w.m


def sign(k):
    """the lettering of one gantry: where the belt goes, and NO ENTRY beside it; for those who come: mind your step"""
    w = W("cp_walkway_sign_" + SIGNS[k].lower().replace(" ", "_"))

    def put(i, xm, back):
        u0, v0 = 0.5 * (i % 2), 0.165 * (i // 2)
        hw, z0, z1 = 0.80, 2.425 - 0.264, 2.425 + 0.264
        y = 1.0465 if back else 0.9535
        a, b = (xm + hw, xm - hw) if back else (xm - hw, xm + hw)   # its left end for whoever reads it
        w.quad("sign", (a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1), (0, 1 if back else -1, 0), [(u0, v0 + 0.165), (u0 + 0.5, v0 + 0.165), (u0 + 0.5, v0), (u0, v0)])
    put(k, 0.90, False)
    put(SIGNS.index("NO ENTRY"), -0.90, False)
    put(SIGNS.index("MIND YOUR STEP"), -0.90, True)
    put(len(SIGNS) - 1, 0.90, True)
    return w.m


def slots():
    """what the slots are made of"""
    import ncwe_package as K
    import wear as WR
    p = WR.sheet_path("belt").rsplit("\\", 1)[0] + "\\"
    out = {"steel": ("metal", (0.40, 0.41, 0.42), 0.32, 1.0), "steel_dark": ("metal_rolled", (0.10, 0.105, 0.115), 0.40, 0.95), "rubber": ("rubber", (0.022, 0.022, 0.023), 0.7, 0.0),
           "comb": ("paint", (0.62, 0.43, 0.030), 0.45, 0.1), "lamp": ("glow", (150, 215, 240), 3.0), "go": ("glow", (40, 255, 110), 5.0), "stop": ("glow", (255, 40, 30), 5.0),
           "sign": ("record", K.material("", "Instance", base=WR.sheet_path("signs")), None), "glass_edge": ("glow", (120, 190, 200), 0.6),
           "glass": ("record", K.material("", "Glass", color=(0.80, 0.90, 0.92, 1.0), rough=0.05, opacity=0.14), None)}
    for n, v in SPEEDS.items():
        out[n] = ("record", K.material("", "Instance", color=(0.3, 0.3, 0.31), rough=0.45, metal=0.6, base="engine\\materials\\metal_base_animated_uv.mt", params=[
            ("BaseColor", "Resource", p + "d.xbm"), ("BaseColorScale", "Vector", (1.0, 1.0, 1.0, 1.0)), ("Normal", "Resource", p + "n.xbm"), ("NormalStrength", "Float", 1.0),
            ("Roughness", "Resource", p + "r.xbm"), ("RoughnessScale", "Float", 1.0), ("RoughnessBias", "Float", 0.0), ("Metalness", "Resource", p + "m.xbm"), ("MetalnessScale", "Float", 1.0), ("MetalnessBias", "Float", 0.0),
            ("Emissive", "Resource", p + "e.xbm"), ("EmissiveColor", "Color", (255, 255, 255, 255)), ("EmissiveEV", "Float", WR.SHEET_EV["belt"]), ("LayerTile", "Float", 1.0),
            ("UvPanningSpeedX", "Float", round(v / TILE, 4)), ("UvPanningSpeedY", "Float", 0.0)]), None)
    return out


def models(places):
    return [end(), straight("cp_walkway_ramp", "belt_mid", RAMP), straight("cp_walkway_mid", "belt_fast", MID)] + [sign(SIGNS.index(p)) for p in places]


def items(places=SIGNS[:9]):
    import wear
    s = slots()
    return [wear.dressed(m.name, m, s) for m in models(places)]


if __name__ == "__main__":
    for m in models(SIGNS[:9]):
        v, t = m.counts()
        print("%-32s verts %6d tris %6d" % (m.name, v, t), sorted(m.parts))
