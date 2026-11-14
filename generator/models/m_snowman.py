"""Snowmen for the Snow Realm (r15): three packed-snow balls, coal eyes and smile, a carrot nose, gold buttons, stick
arms, and corporate finery -- variant A a top hat with a gold band and a crimson scarf, variant B a bow tie and a
gold-banded black bowler. Origin: the middle of the base, on the ground; the face looks along +Y."""
import math

import numpy as np

from meshkit import Material, Mesh, Noise, box, frustum_smooth, sphere, torus

SNOW = Material("snow", (0.94, 0.96, 0.99), rough=0.92)
COAL = Material("coal", (0.03, 0.03, 0.035), rough=0.6)
CARROT = Material("carrot", (0.95, 0.42, 0.08), rough=0.7)
GOLD = Material("gold", (1.0, 0.77, 0.34), rough=0.28, metal=1.0)
CRIMSON = Material("scarf", (0.5, 0.02, 0.05), rough=0.85)
HAT = Material("hat", (0.02, 0.02, 0.025), rough=0.45)
TWIG = Material("twig", (0.22, 0.13, 0.07), rough=0.9)

_N = Noise(11)


def _lumpy(seed):
    def d(v):
        return 0.03 * (_N.fbm(v[0] * 2.3 + seed, v[1] * 2.3, v[2] * 2.3, 3) - 0.5)
    return d


def _on(center, r, az, el):
    """A point on a sphere: azimuth from +Y towards +X (deg), elevation (deg)."""
    a, e = math.radians(az), math.radians(el)
    return np.array(center) + r * np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])


def snowman(variant="a"):
    m = Mesh("cp_snowman_" + variant)
    balls = [((0.0, 0.0, 0.52), 0.62, (1, 1, 0.88)), ((0.0, 0.0, 1.33), 0.46, (1, 1, 0.93)), ((0.0, 0.0, 1.95), 0.32, (1, 1, 1))]
    for k, (c, r, sq) in enumerate(balls):
        pts, tri = sphere(c, r, nu=40, nv=22, squash=sq, disp=_lumpy(k * 7.1))
        m.add_smooth(SNOW, pts, tri)
    head_c, head_r = balls[2][0], balls[2][1]
    for az in (-17.0, 17.0):                                   # eyes
        pts, tri = sphere(_on(head_c, head_r - 0.005, az, 14.0), 0.036, nu=10, nv=6)
        m.add_smooth(COAL, pts, tri)
    for k in range(5):                                         # the smile
        az = -26.0 + 13.0 * k
        el = -20.0 - 6.0 * math.cos(math.radians(az * 3.4))
        pts, tri = sphere(_on(head_c, head_r - 0.004, az, el), 0.022, nu=8, nv=5)
        m.add_smooth(COAL, pts, tri)
    nose0 = _on(head_c, head_r - 0.03, 0.0, 0.0)               # the carrot
    frustum_smooth(m, CARROT, nose0, nose0 + np.array([0.0, 0.34, -0.02]), 0.052, 0.006, n=12)
    mid_c, mid_r = balls[1][0], balls[1][1]
    for el in (28.0, 4.0, -20.0):                              # gold buttons
        pts, tri = sphere(_on(mid_c, mid_r * 0.97, 0.0, el), 0.048, nu=12, nv=7, squash=(1, 0.55, 1))
        m.add_smooth(GOLD, pts, tri)
    for sx in (-1.0, 1.0):                                     # stick arms with two twigs each
        a0 = np.array([sx * 0.38, 0.02, 1.47])
        a1 = np.array([sx * 1.08, 0.06, 1.86])
        frustum_smooth(m, TWIG, a0, a1, 0.028, 0.012, n=7)
        for t, dz, dl in ((0.55, 0.16, 0.24), (0.8, -0.12, 0.18)):
            b0 = a0 + (a1 - a0) * t
            frustum_smooth(m, TWIG, b0, b0 + np.array([sx * dl, 0.02, dz]), 0.014, 0.005, n=6)
    if variant == "a":
        pts, tri = torus((0.0, 0.0, 1.69), 0.27, 0.075, nu=28, nv=10)   # crimson scarf and its tails
        m.add_smooth(CRIMSON, pts, tri)
        box(m, CRIMSON, (0.14, 0.28, 1.47), (0.13, 0.05, 0.42), yaw=-12.0)
        box(m, CRIMSON, (0.24, 0.25, 1.5), (0.12, 0.05, 0.36), yaw=-25.0)
        frustum_smooth(m, HAT, (0.0, 0.0, 2.205), (0.0, 0.0, 2.235), 0.36, 0.36, n=28)   # top hat
        frustum_smooth(m, HAT, (0.0, 0.0, 2.23), (0.0, 0.0, 2.6), 0.215, 0.228, n=28)
        frustum_smooth(m, GOLD, (0.0, 0.0, 2.245), (0.0, 0.0, 2.32), 0.219, 0.221, n=28, caps=(False, False))
    else:
        for sx in (-1.0, 1.0):                                 # bow tie: two wedges and a knot
            box(m, HAT, (sx * 0.085, 0.3, 1.71), (0.14, 0.05, 0.11), yaw=0.0)
        pts, tri = sphere((0.0, 0.33, 1.71), 0.04, nu=10, nv=6)
        m.add_smooth(GOLD, pts, tri)
        pts, tri = torus((0.0, 0.0, 1.70), 0.25, 0.03, nu=24, nv=8)        # a black collar band
        m.add_smooth(HAT, pts, tri)
        pts, tri = sphere((0.0, 0.0, 2.24), 0.24, nu=28, nv=14, squash=(1, 1, 0.62))   # bowler crown
        m.add_smooth(HAT, pts, [t for t in tri])
        frustum_smooth(m, HAT, (0.0, 0.0, 2.2), (0.0, 0.0, 2.225), 0.33, 0.33, n=28)
        frustum_smooth(m, GOLD, (0.0, 0.0, 2.23), (0.0, 0.0, 2.29), 0.236, 0.226, n=28, caps=(False, False))
    return m


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for v in ("a", "b"):
        sm = snowman(v)
        print(sm.name, sm.counts(), [list(np.round(b, 3)) for b in sm.bounds()])
        sm.write_glb("%s/cp_snowman_%s.glb" % (out, v))
