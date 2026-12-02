"""m_audio (r36): the palace's music hardware -- the speakers and the dome's audio console.

  python3 m_audio.py <out dir> [--preview <png dir>]

  cp_speaker        a ceiling-corner speaker on a wall bracket: a charcoal cabinet (0.26 wide, 0.40 high, 0.22 deep)
                    with a black cloth grille, a white status light and a brushed bracket to the wall, the cabinet
                    hung tilted 15 degrees down on its hinge. Origin: the middle of its wall plate (the wall at local
                    y = 0), the cabinet ahead along +y (to y 0.34) and below (to z -0.35, its top at z +0.09); placed
                    upright with its +y into the room (speakers36.py)
  cp_audio_console  the dome's audio desk: a slanted mixing console (1.8 m) on a pedestal with rows of faders and
                    knobs, a glowing meter bridge, two screens and a pair of near-field monitors. Origin: the floor
                    under its middle; the operator stands at -y (the console faces them)
Deterministic.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, frustum_smooth  # noqa: E402

CHARCOAL = Material("speaker graphite", (0.21, 0.22, 0.24), rough=0.5, metal=0.35)
GRILLE = Material("speaker grille cloth", (0.025, 0.025, 0.03), rough=0.95)
BRACKET = Material("brushed steel", (0.62, 0.64, 0.66), rough=0.35, metal=0.9)
LED = Material("status light", (0.9, 0.95, 1.0), rough=0.4, emissive=(0.6, 0.85, 1.0))
DESK = Material("console body", (0.07, 0.075, 0.085), rough=0.5, metal=0.3)
PANEL = Material("console panel", (0.16, 0.17, 0.19), rough=0.45, metal=0.5)
FADER = Material("fader cap", (0.85, 0.86, 0.88), rough=0.35, metal=0.2)
KNOB = Material("knob", (0.03, 0.03, 0.035), rough=0.5)
METER_G = Material("meter green", (0.1, 0.9, 0.4), rough=0.4, emissive=(0.1, 1.0, 0.45))
METER_A = Material("meter amber", (1.0, 0.65, 0.1), rough=0.4, emissive=(1.0, 0.6, 0.1))
SCREEN = Material("console screen", (0.05, 0.2, 0.3), rough=0.2, emissive=(0.2, 0.75, 1.0))
TRIM = Material("console trim", (0.42, 0.85, 1.0), rough=0.3, emissive=(0.25, 0.7, 1.0))


TILT = -15.0        # the cabinet hangs tilted down this much on its hinge (degrees about local x; negative: front down)
HINGE = (0.0, 0.09, 0.0)


def merge_pitched(dst, src, pitch, offset):
    """Every part of src turned about local x by pitch degrees (+y towards +z for a positive one), then moved."""
    a = math.radians(pitch)
    c, s = math.cos(a), math.sin(a)
    R = np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])
    for mname, (P_, N_, U_, T_, _) in src.parts.items():
        mat = src.mats[mname]
        for p_, n_, u_, t_ in zip(P_, N_, U_, T_):
            base = t_.min() if len(t_) else 0
            dst.add(mat, p_ @ R.T + np.array(offset), n_ @ R.T, t_ - base, u_)


def speaker():
    m = Mesh("cp_speaker")
    # the wall plate, the arm out of it and the hinge the cabinet hangs from
    box(m, BRACKET, (0, 0.006, 0), (0.12, 0.012, 0.16))
    box(m, BRACKET, (0, 0.051, 0), (0.035, 0.078, 0.035))
    frustum_smooth(m, BRACKET, (-0.035, HINGE[1], 0), (0.035, HINGE[1], 0), 0.022, 0.022, n=12)
    # the cabinet in its own frame (its back against the hinge, the hinge at its top third), then hung tilted down:
    # a box with a chamfered front (a slimmer box makes the bevel), the black cloth grille inset, the drivers' rims
    # proud of the cloth and a white status light
    cab = Mesh("cabinet")
    cy, cz = 0.122, -0.10
    box(cab, CHARCOAL, (0, cy, cz), (0.26, 0.20, 0.40))
    box(cab, BRACKET, (0, cy + 0.105, cz), (0.24, 0.01, 0.38))          # the bright bezel round the cloth
    box(cab, GRILLE, (0, cy + 0.112, cz - 0.01), (0.22, 0.006, 0.33))
    for z_, r_ in ((cz + 0.07, 0.055), (cz - 0.075, 0.085)):
        frustum_smooth(cab, CHARCOAL, (0, cy + 0.112, z_), (0, cy + 0.118, z_), r_, r_ - 0.01, n=24)
    box(cab, LED, (0.085, cy + 0.116, cz - 0.17), (0.012, 0.004, 0.006))
    merge_pitched(m, cab, TILT, HINGE)
    return m


def console():
    m = Mesh("cp_audio_console")
    W = 1.8
    # the pedestal and the body
    box(m, DESK, (0, 0.05, 0.36), (W - 0.2, 0.55, 0.72))
    box(m, DESK, (0, 0.05, 0.02), (W, 0.70, 0.04))
    # the slanted work surface: rises from the front (y -0.32, z 0.86) to the back (y 0.28, z 1.02)
    tilt = math.degrees(math.atan2(0.16, 0.60))
    n = 14
    for k in range(n):
        t0 = k / float(n)
        y = -0.32 + 0.60 * (t0 + 0.5 / n)
        z = 0.86 + 0.16 * (t0 + 0.5 / n)
        box(m, PANEL, (0, y, z), (W, 0.60 / n + 0.002, 0.035))
    # the arm rest along the front
    box(m, DESK, (0, -0.36, 0.84), (W, 0.10, 0.06))
    box(m, TRIM, (0, -0.415, 0.84), (W, 0.006, 0.012))
    # 16 channel strips: a fader near the front, four knobs up the strip
    for c in range(16):
        x = -0.80 + c * (1.6 / 15)
        y, z = -0.22, 0.86 + 0.16 * (0.10 / 0.60) + 0.03
        box(m, KNOB, (x, y, z - 0.012), (0.012, 0.12, 0.006))
        box(m, FADER, (x, y + ((c * 37) % 9 - 4) * 0.012, z), (0.03, 0.018, 0.02))
        for kk in range(4):
            yy = -0.06 + kk * 0.07
            zz = 0.86 + 0.16 * ((yy + 0.32) / 0.60) + 0.02
            frustum_smooth(m, KNOB, (x, yy, zz - 0.01), (x, yy, zz + 0.018), 0.012, 0.010, n=10)
    # the meter bridge at the back: lit bars
    box(m, DESK, (0, 0.33, 1.12), (W - 0.1, 0.08, 0.20))
    for c in range(16):
        x = -0.80 + c * (1.6 / 15)
        h = 0.05 + ((c * 53) % 7) * 0.012
        box(m, METER_G, (x, 0.288, 1.06 + h / 2.0), (0.035, 0.004, h))
        box(m, METER_A, (x, 0.288, 1.06 + h + 0.012), (0.035, 0.004, 0.014))
    # two screens on arms and a pair of monitors
    for sx in (-1, 1):
        box(m, BRACKET, (sx * 0.45, 0.38, 1.26), (0.03, 0.03, 0.12))
        box(m, DESK, (sx * 0.45, 0.36, 1.45), (0.62, 0.04, 0.38))
        box(m, SCREEN, (sx * 0.45, 0.338, 1.45), (0.58, 0.004, 0.34))
        box(m, CHARCOAL, (sx * 0.86, 0.30, 1.32), (0.18, 0.22, 0.28))
        box(m, GRILLE, (sx * 0.86, 0.188, 1.32), (0.15, 0.004, 0.24))
        frustum_smooth(m, CHARCOAL, (sx * 0.86, 0.186, 1.28), (sx * 0.86, 0.18, 1.28), 0.055, 0.045, n=20)
    return m


def build_all():
    return {"cp_speaker": speaker(), "cp_audio_console": console()}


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
        render([(models["cp_speaker"], (0, 0, 1.0), 0)], os.path.join(prev, "speaker.png"), eye=(0.9, 1.1, 1.1),
               target=(0, 0.15, 0.9), fov=40)
        render([(models["cp_audio_console"], (0, 0, 0), 0)], os.path.join(prev, "console.png"), eye=(0.6, -2.4, 2.0),
               target=(0, 0, 1.0), fov=50)
