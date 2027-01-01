"""m_ads (r44): the bright bands round the two big rings.

In the game's art the habitat rings wear a belt of screens round their outermost edge: saturated neon, panel by panel, in a
dark frame, the plated hull with its rows of small windows above and below it. The game's own part for it
(orbital_station_a_m.mesh) is two rows of see-through holograms 20 m off the hull, 47 m high; half of them read backwards,
and over a lit hull they are pale. Here the belt is a built thing: a dark backing on the ring's nose, decks that tie it to the
hull, rails, mullions, a big row and a small row of screens, a light line along its edges; and under the ring's keel a narrow
ribbon that shows both ways, for those who look up at it from the Penthouses.

What is on the screens: the palace's own adverts (the sheet cp_ads, m_hulltex.ads) and, two in five of the big ones, the game's
own running adverts -- its materials' template and its pictures, by their paths, every one the right way round.
Model frame: the station's axis, the ring's middle height = 0 (m_station.RING). One model for both rings, the upper one turned.
Run: python3 m_ads.py <out dir>"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hullkit import Mesh, annulus, box, drum, pt, quad  # noqa: E402
from m_hulltex import ADS_BIG, ADS_H, ADS_SMALL, ads_fields  # noqa: E402

KEY = "cp_ads_band"
NOSE = 464.0                                                # the ring hull's outermost edge (z 4..14 of its frame)
BACK, FACE, EDGE = 465.2, 467.6, 469.2                      # the belt: its back, the backing's front, the rails' front
SCREEN = 467.95
Z = (-0.4, 0.8, 6.4, 7.1, 18.1, 19.3)                       # bottom rail | small screens | middle rail | big screens | top rail
KEEL = dict(r=429.0, half=0.45, z0=-38.6, z1=-33.0)         # the ribbon under the keel (the hull's lowest rib ends at -32)
GAP = 0.9                                                   # a mullion's width
# the game's running adverts (wear.SCREENS): slot -> width on a screen 11 m high (one frame of each, in its own proportions)
LIVE = {"ad_live_sets": 22.0, "ad_live_sets_b": 22.0, "ad_live_food": 22.0, "ad_live_care": 44.0, "ad_live_news": 20.6}
ARC = 2.0                                                   # degrees a flat piece at most: 7 cm off the circle


def _screen(m, name, r, a, b, z0, z1, uv, out=True):
    """a curved screen from angle a to b (degrees); uv = (u0, v0, u1, v1), v0 at the top: reads rightly for who faces it"""
    k = max(1, int(math.ceil((b - a) / ARC)))
    u0, v0, u1, v1 = uv
    for i in range(k):
        s0, s1 = i / k, (i + 1) / k
        t0, t1 = math.radians(a + (b - a) * s0), math.radians(a + (b - a) * s1)
        tm = (t0 + t1) / 2
        q = 1.0 if out else -1.0
        # seen from outside the angle grows to the right, from inside to the left
        ua, ub = (u0 + (u1 - u0) * s0, u0 + (u1 - u0) * s1) if out else (u1 - (u1 - u0) * s0, u1 - (u1 - u0) * s1)
        quad(m, name, pt(r, t0, z0), pt(r, t1, z0), pt(r, t1, z1), pt(r, t0, z1), (q * math.cos(tm), q * math.sin(tm), 0.0),
             [(ua, v1), (ub, v1), (ub, v0), (ua, v0)], size=1.0)


def _row(rng, total, choices, gap):
    """panels round the ring: [(name, width in m)], never the same twice running, their widths stretched to fit exactly"""
    out, used = [], 0.0
    while True:
        names = [c for c in choices if not out or c[0] not in [o[0] for o in out[-3:]]]
        c = names[int(rng.choice(len(names), p=np.array([x[2] for x in names]) / sum(x[2] for x in names)))]
        if used + c[1] + gap > total and len(out) > 8:
            break
        out.append((c[0], c[1]))
        used += c[1] + gap
    k = (total - gap * len(out)) / (used - gap * len(out))  # (a couple of hundredths)
    return [(n, w * k) for n, w in out]


def build():
    m = Mesh(KEY)
    rng = np.random.default_rng(4431)
    F = ads_fields()
    sheet = lambda n: (lambda x, y, w, h: ((x + 0.03) / 64.0, (y + 0.03) / 64.0, (x + w - 0.03) / 64.0, (y + h - 0.03) / 64.0))(*F[n])
    dark = lambda i, k: ("plate_c", "plate_c", "plate_c", "plate_a")[int(rng.integers(4))]
    N = int(360 / ARC)
    # the belt's body: backing, rails, decks to the hull
    drum(m, "ad_back", FACE, Z[0], Z[5], n=N)
    for a, b in ((0, 1), (2, 3), (4, 5)):
        e = EDGE if a != 2 else EDGE - 0.5
        drum(m, "plate_c" if a == 2 else "plate_a", e, Z[a], Z[b], n=N, tone=None if a == 2 else dark)
        annulus(m, "plate_c", FACE, e, Z[b], n=N)
        annulus(m, "plate_c", FACE, e, Z[a], up=False, n=N)
    annulus(m, "plate_c", 455.0, EDGE, Z[5], n=N, tone=dark)                       # the deck over it, in to the hull's slope
    annulus(m, "plate_c", 458.5, EDGE, Z[0], up=False, n=N, tone=dark)
    for z in (Z[5] - 0.38, Z[0] + 0.38):                                            # a light line along either edge
        drum(m, "hull_line_w", EDGE + 0.05, z - 0.09, z + 0.09, n=N)
    # what hangs on the deck behind it: lockers, vents -- a built thing, not a strip
    for i in range(96):
        t = 360.0 * (i + float(rng.uniform(0.1, 0.9))) / 96
        s = (float(rng.uniform(1.4, 3.6)), float(rng.uniform(2.0, 7.0)), float(rng.uniform(0.5, 1.5)))
        box(m, ("plate_c", "plate_a", "plate_e", "plate_b")[int(rng.integers(4))], pt(461.5, math.radians(t), Z[5] + s[2] / 2), s, t, faces="xXyYZ")
    # the screens, row by row, and the mullions between them
    big = [(n, w, 1.0) for r in ADS_BIG for n, w in r] + [(n, w, {"ad_live_care": 0.7, "ad_live_sets": 1.4, "ad_live_sets_b": 1.4}.get(n, 2.0)) for n, w in LIVE.items()]
    small = [(n, w, 1.0) for r in ADS_SMALL for n, w in r]
    for z0, z1, choice in ((Z[1], Z[2], small), (Z[3], Z[4], big)):
        t = 0.0
        for name, w in _row(rng, 2 * math.pi * SCREEN, choice, GAP):
            d, g = math.degrees(w / SCREEN), math.degrees(GAP / SCREEN)
            a, b = t + g / 2, t + g / 2 + d
            if name in LIVE:
                _screen(m, name, SCREEN, a, b, z0 + 0.1, z1 - 0.1, (0.004, 0.004, 0.996, 0.996))
            else:
                _screen(m, "ads", SCREEN, a, b, z0 + 0.1, z1 - 0.1, sheet(name))
            box(m, "ad_back", pt(FACE + 0.45, math.radians(t), (z0 + z1) / 2), (0.9, GAP, z1 - z0), t, faces="XyY")
            t += d + g
        assert abs(t - 360.0) < 0.05, t
    # the ribbon under the keel: screens either way, rails, hangers
    r, h, z0, z1 = KEEL["r"], KEEL["half"], KEEL["z0"], KEEL["z1"]
    for out in (True, False):
        q = 1 if out else -1
        drum(m, "ad_back", r + q * h * 0.6, z0, z1, out=out, n=N)
        for a, b in ((z0, z0 + 0.45), (z1 - 0.45, z1)):
            drum(m, "plate_c", r + q * (h + 0.25), a, b, out=out, n=N)
            annulus(m, "plate_c", min(r + q * h * 0.6, r + q * (h + 0.25)), max(r + q * h * 0.6, r + q * (h + 0.25)), b, n=N)
            annulus(m, "plate_c", min(r + q * h * 0.6, r + q * (h + 0.25)), max(r + q * h * 0.6, r + q * (h + 0.25)), a, up=False, n=N)
        t, R = 0.0, r + q * (h * 0.6 + 0.12)
        for name, w in _row(rng, 2 * math.pi * R, small, 0.5):
            d, g = math.degrees(w / R), math.degrees(0.5 / R)
            _screen(m, "ads", R, t + g / 2, t + g / 2 + d, z0 + 0.5, z1 - 0.5, sheet(name), out=out)
            t += d + g
    annulus(m, "plate_c", r - h * 0.6, r + h * 0.6, z0, up=False, n=N)
    annulus(m, "plate_c", r - h * 0.6, r + h * 0.6, z1, n=N)
    for i in range(72):                                     # hangers up into the lowest rib
        t = 360.0 * (i + 0.5) / 72
        box(m, "plate_c", pt(426.9, math.radians(t), z1 + 1.6), (4.6, 1.0, 3.6), t, faces="xXyYz")
    return m


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    m = build()
    m.write_glb(os.path.join(out, KEY + ".glb"))
    print(KEY, "verts %d tris %d" % m.counts(), {k: v[4] for k, v in m.parts.items()}, m.bounds())
