"""m_dj (r37): the Head Admin Dome's DJ booth -- a club stage in place of r36's audio console.

  python3 m_dj.py <out dir> [--preview <png dir>]

The owner (2026-12-02): "give the admin dome music booth a realistic looking proffesional dj booth design with 3 working
native ui tv also give dj booth audio visualizer that works".

Four models, every one built facing +y (the audience: north in the dome), origin on its floor:

  cp_dj_riser   the stage: a 7.5 x 3.3 m deck 0.30 m high (rubber top inset in a satin skirt, an aluminium nosing along
                its front with a cyan line under it and a glow line along the floor), two lit steps at each end (0.10 m
                each). Origin: the floor under the middle of its front edge.
  cp_dj_booth   the DJ's counter on the deck: a 3.2 m console (satin body, a smoked gloss fascia with three light lines
                and the palace's crystal emblem, a black glass top with a lit front edge), two media players and a
                four-channel mixer (jog wheels, pads, displays, faders, knobs, meters), a laptop on its stand, headphones,
                a gooseneck mic, two booth monitors toed in at the DJ and a rack of amplifiers under the counter on the
                DJ's side. Origin: the deck's top under the middle of the counter's audience face.
  cp_dj_truss   a goal-post of square aluminium truss (two 4.15 m towers, a 7.2 m top span) with three screens hung in
                front of it -- the middle one 2.56 x 1.44 m, two side ones 1.60 x 0.90 m turned 15 degrees toward the
                room -- each a bezel around a black panel (the client puts a NativeUI screen in each: SCREENS below),
                four moving heads under the span (magenta, cyan, violet, amber lenses) and a pixel bar on its face.
                Origin: the deck's top under the middle of the riser's front edge (the towers stand 2.65 m behind it).
  cp_dj_pa      a PA stack: an 18-inch sub on rubber feet, a pole, and a two-way top (horn and 12-inch woofer), black
                cloth grilles. Origin: the floor under its middle, facing +y.

SCREENS (the truss's frame): where the client's screen panels go -- the middle of each picture, its size, and which
way it faces (yaw of its face normal from +y, degrees; positive turns it toward -x). build37_dj.py turns them into the
layout's world positions.
Deterministic.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, cbox, frustum_smooth, prism, sphere, sweep, torus  # noqa: E402

# ------------------------------------------------------------------------------------------------ materials
SATIN = Material("dj satin black", (0.030, 0.032, 0.036), rough=0.42, metal=0.35)
GLOSS = Material("dj black gloss", (0.012, 0.013, 0.016), rough=0.08, metal=0.6)
TOP = Material("dj counter black stone", (0.020, 0.021, 0.024), rough=0.14, metal=0.25)
GRAPH = Material("dj gear graphite", (0.105, 0.11, 0.12), rough=0.4, metal=0.55)
PLATE = Material("dj gear top plate", (0.06, 0.062, 0.068), rough=0.35, metal=0.6)
STEEL = Material("dj brushed steel", (0.62, 0.64, 0.66), rough=0.33, metal=0.9)
CHROME = Material("dj chrome", (0.90, 0.90, 0.92), rough=0.12, metal=1.0)
ALU = Material("dj truss aluminium", (0.78, 0.79, 0.81), rough=0.28, metal=0.95)
RUBBER = Material("dj rubber", (0.018, 0.018, 0.02), rough=0.92)
DECK = Material("dj stage deck", (0.042, 0.044, 0.048), rough=0.86, metal=0.05)
CLOTH = Material("dj grille cloth", (0.016, 0.016, 0.02), rough=0.95)
CONE = Material("dj speaker cone", (0.035, 0.035, 0.04), rough=0.7, metal=0.1)
SCREEN_OFF = Material("dj screen panel black", (0.008, 0.009, 0.012), rough=0.05, metal=0.3)
CAP = Material("dj fader cap", (0.86, 0.87, 0.88), rough=0.35, metal=0.2)
KNOB = Material("dj knob", (0.03, 0.03, 0.035), rough=0.5)
LED_C = Material("dj led cyan", (0.25, 0.9, 1.0), rough=0.4, emissive=(0.25, 0.92, 1.0))
LED_M = Material("dj led magenta", (1.0, 0.2, 0.85), rough=0.4, emissive=(1.0, 0.18, 0.82))
LED_V = Material("dj led violet", (0.6, 0.35, 1.0), rough=0.4, emissive=(0.55, 0.3, 1.0))
LED_A = Material("dj led amber", (1.0, 0.62, 0.15), rough=0.4, emissive=(1.0, 0.58, 0.12))
LED_W = Material("dj led white", (0.95, 0.97, 1.0), rough=0.4, emissive=(0.9, 0.95, 1.0))
LED_G = Material("dj led green", (0.2, 1.0, 0.45), rough=0.4, emissive=(0.15, 1.0, 0.4))
LED_R = Material("dj led red", (1.0, 0.15, 0.12), rough=0.4, emissive=(1.0, 0.12, 0.08))
DISPLAY = Material("dj display", (0.05, 0.16, 0.26), rough=0.2, emissive=(0.14, 0.52, 0.95))
LAPTOP = Material("dj laptop display", (0.10, 0.12, 0.2), rough=0.2, emissive=(0.35, 0.42, 0.75))

# ------------------------------------------------------------------------------------------------ dimensions
RISER_W, RISER_D, RISER_H = 7.5, 3.3, 0.30
STEP_Y = (-2.25, -1.05)            # the steps along each end of the deck (y), two of 0.10 m, 0.25 m deep each
BOOTH_W, BOOTH_D, BOOTH_H = 3.2, 0.90, 1.03      # the counter (on the deck), its top at 1.03 over the deck
TOWER_X, TOWER_Y, TOWER_H = 3.45, -2.65, 4.15    # the truss towers (x either side), their axis, their height
TRUSS = 0.29                       # a square truss's width (centre to centre of its chords 0.24)
CHORD_R, LACE_R = 0.024, 0.009
PA_X, PA_Y, PA_YAW = 4.15, -0.55, 10.0          # the PA stacks beside the deck (floor), toed in toward the room
# the screens: middle of each picture in the truss's frame (the deck's top, the riser's front edge), its size (m),
# its face's turn from +y (degrees, + turns it toward -x; all 0: flat, hung straight under the span) and the picture's pixels
SCREEN_Y = TOWER_Y + 0.175        # the pictures' plane: the bezels' backs hang under the span's front chord
SCREENS = [
    {"name": "left", "x": -2.35, "y": None, "z": 2.85, "w": 1.60, "h": 0.90, "turn": 0.0, "px": (1024, 576)},
    {"name": "middle", "x": 0.0, "y": None, "z": 2.77, "w": 2.56, "h": 1.44, "turn": 0.0, "px": (1280, 720)},
    {"name": "right", "x": 2.35, "y": None, "z": 2.85, "w": 1.60, "h": 0.90, "turn": 0.0, "px": (1024, 576)},
]
BEZEL, BEZEL_D, LIP = 0.045, 0.07, 0.012        # the bezel's width round the picture, its depth, the lip over the panel
PANEL_BACK = 0.028                 # the black panel sits this far behind the bezel's face (the client's screen in front)
SCREEN_IN = 0.016                  # ... and the client's screen this far behind the bezel's face
for s_ in SCREENS:
    # a turned screen's middle stays on the plane's line through its own hanging point: its x, the plane's y
    s_["y"] = SCREEN_Y
HEADS = [(-2.35, LED_M), (-1.42, LED_C), (1.42, LED_V), (2.35, LED_A)]     # clear of the screens' drop rods


def _rz(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _place(dst, src, offset=(0.0, 0.0, 0.0), yaw=0.0):
    dst.merge(src, offset=offset, yaw=yaw)


# ================================================================================================ the riser
def riser():
    m = Mesh("cp_dj_riser")
    hw = RISER_W / 2.0
    # the skirt (the deck's body) and the rubber top inset 25 mm from its edges
    cbox(m, SATIN, (0.0, -RISER_D / 2.0, RISER_H / 2.0 - 0.004), (RISER_W, RISER_D, RISER_H - 0.008), ch=0.012)
    box(m, DECK, (0.0, -RISER_D / 2.0 - 0.01, RISER_H - 0.004), (RISER_W - 0.05, RISER_D - 0.07, 0.008))
    # the aluminium nosing along the front: a chamfered angle over the edge, the cyan line under it, a glow on the floor
    cbox(m, STEEL, (0.0, -0.018, RISER_H - 0.012), (RISER_W + 0.004, 0.05, 0.03), ch=0.006)
    box(m, LED_C, (0.0, 0.001, RISER_H - 0.06), (RISER_W - 0.12, 0.006, 0.012))
    box(m, LED_C, (0.0, 0.006, 0.006), (RISER_W - 0.3, 0.012, 0.008))
    # the skirt's panels: a shadow joint every 1.5 m on the front and the ends
    for k in range(1, 5):
        x = -hw + k * RISER_W / 5.0
        box(m, GLOSS, (x, 0.0005, RISER_H / 2.0 - 0.03), (0.012, 0.002, RISER_H - 0.12))
    # the steps at each end: two treads, each with a steel nosing and a small light in its riser
    for sx in (-1.0, 1.0):
        y0, y1 = STEP_Y
        ym, dy = (y0 + y1) / 2.0, y1 - y0
        for k, (x_in, x_out, top) in enumerate(((hw, hw + 0.25, 0.20), (hw + 0.25, hw + 0.50, 0.10))):
            xc = sx * (x_in + x_out) / 2.0
            cbox(m, SATIN, (xc, ym, top / 2.0 - 0.003), (x_out - x_in, dy, top - 0.006), ch=0.008)
            box(m, DECK, (xc, ym, top - 0.003), (x_out - x_in - 0.03, dy - 0.03, 0.006))
            xe = sx * (x_out - 0.012)
            cbox(m, STEEL, (xe, ym, top - 0.01), (0.026, dy + 0.004, 0.022), ch=0.005)
            box(m, LED_C, (sx * (x_out + 0.0005), ym, top - 0.045), (0.002, dy - 0.2, 0.01))
    return m


# ================================================================================================ the booth (counter)
def _knob(m, x, y, z, r=0.011, h=0.018, mat=KNOB):
    frustum_smooth(m, mat, (x, y, z), (x, y, z + h), r, r * 0.85, n=12)
    box(m, CAP, (x, y + r * 0.45, z + h + 0.0005), (0.002, r * 0.8, 0.001))      # the pointer line


def _deck(m, cx, cy, z0):
    """A media player on the counter: body 0.33 x 0.46, its top plate; jog wheel, display, pads, transport, pitch."""
    W, D, H = 0.33, 0.46, 0.085
    cbox(m, GRAPH, (cx, cy, z0 + H / 2.0), (W, D, H), ch=0.012)
    box(m, PLATE, (cx, cy, z0 + H + 0.001), (W - 0.02, D - 0.02, 0.002))
    zt = z0 + H + 0.002
    # the display at the back, tilted up toward the DJ
    cbox(m, GRAPH, (cx, cy + 0.17, zt + 0.02), (0.20, 0.07, 0.04), ch=0.006)
    box(m, DISPLAY, (cx, cy + 0.17 - 0.0355, zt + 0.022), (0.17, 0.002, 0.028))
    box(m, DISPLAY, (cx, cy + 0.17, zt + 0.0405), (0.17, 0.05, 0.002))
    # the jog wheel: a steel platter in a dark ring, a lit ring round it, a centre display
    jy = cy - 0.02
    frustum_smooth(m, GRAPH, (cx, jy, zt), (cx, jy, zt + 0.012), 0.112, 0.11, n=40)
    frustum_smooth(m, STEEL, (cx, jy, zt + 0.012), (cx, jy, zt + 0.026), 0.098, 0.096, n=40)
    p_, t_ = torus((cx, jy, zt + 0.013), 0.105, 0.0035, nu=48, nv=6)
    m.add_smooth(LED_C, p_, t_)
    frustum_smooth(m, DISPLAY, (cx, jy, zt + 0.026), (cx, jy, zt + 0.027), 0.035, 0.035, n=24)
    for k in range(12):          # the platter's grip marks
        a = 2 * math.pi * k / 12.0
        box(m, PLATE, (cx + 0.085 * math.cos(a), jy + 0.085 * math.sin(a), zt + 0.0265), (0.012, 0.012, 0.001))
    # eight pads in two rows near the DJ, transport buttons at the front-left, the pitch fader at the right
    cols = (LED_M, LED_C, LED_V, LED_A)
    for r in range(2):
        for c in range(4):
            cbox(m, cols[(c + r) % 4], (cx - 0.075 + c * 0.05, cy - 0.17 - r * 0.042, zt + 0.004), (0.04, 0.034, 0.008),
                 ch=0.002)
    for k, mat in enumerate((LED_A, LED_G)):
        frustum_smooth(m, mat, (cx - 0.13, cy - 0.17 - k * 0.042, zt), (cx - 0.13, cy - 0.17 - k * 0.042, zt + 0.008),
                       0.016, 0.016, n=16)
    box(m, KNOB, (cx + 0.14, cy - 0.04, zt + 0.001), (0.008, 0.16, 0.002))
    cbox(m, CAP, (cx + 0.14, cy - 0.02, zt + 0.008), (0.026, 0.016, 0.014), ch=0.003)


def _mixer(m, cx, cy, z0):
    """A four-channel mixer: body 0.36 x 0.46; per channel four knobs, a meter, a fader; a crossfader at the front."""
    W, D, H = 0.36, 0.46, 0.095
    cbox(m, GRAPH, (cx, cy, z0 + H / 2.0), (W, D, H), ch=0.012)
    box(m, PLATE, (cx, cy, z0 + H + 0.001), (W - 0.02, D - 0.02, 0.002))
    zt = z0 + H + 0.002
    for c in range(4):
        x = cx - 0.12 + c * 0.08
        for k in range(4):
            _knob(m, x, cy + 0.16 - k * 0.055, zt, r=0.012 if k else 0.014)
        for k in range(8):      # the channel meter: green, then amber, red at the top
            mat = LED_G if k < 5 else (LED_A if k < 7 else LED_R)
            box(m, mat, (x + 0.028, cy - 0.06 + k * 0.012, zt + 0.0015), (0.008, 0.008, 0.002))
        box(m, KNOB, (x, cy - 0.12, zt + 0.0008), (0.008, 0.11, 0.0015))
        cbox(m, CAP, (x, cy - 0.12 + ((c * 37) % 5 - 2) * 0.012, zt + 0.009), (0.028, 0.016, 0.016), ch=0.003)
    box(m, KNOB, (cx, cy - 0.205, zt + 0.0008), (0.11, 0.008, 0.0015))
    cbox(m, CAP, (cx + 0.01, cy - 0.205, zt + 0.009), (0.016, 0.026, 0.016), ch=0.003)
    box(m, DISPLAY, (cx, cy + 0.215, zt + 0.0015), (0.2, 0.012, 0.002))


def booth():
    m = Mesh("cp_dj_booth")
    hw, D, H = BOOTH_W / 2.0, BOOTH_D, BOOTH_H
    y0 = -D                                  # the DJ's side; y 0 is the audience face
    # the body: cheeks, the carcass, the kick plate (recessed) with a glow line on the deck
    cbox(m, SATIN, (0.0, y0 / 2.0 - 0.02, 0.10 + (H - 0.14) / 2.0), (BOOTH_W - 0.08, D - 0.12, H - 0.14), ch=0.015)
    for sx in (-1.0, 1.0):
        cbox(m, SATIN, (sx * (hw - 0.03), y0 / 2.0, (H - 0.03) / 2.0), (0.06, D, H - 0.03), ch=0.012)
        frustum_smooth(m, STEEL, (sx * (hw - 0.01), -0.004, 0.02), (sx * (hw - 0.01), -0.004, H - 0.05), 0.012, 0.012, n=12)
    box(m, GLOSS, (0.0, -0.08, 0.05), (BOOTH_W - 0.14, 0.02, 0.10))
    box(m, LED_M, (0.0, -0.065, 0.004), (BOOTH_W - 0.3, 0.012, 0.006))
    # the fascia: a smoked gloss panel in a satin frame, three light lines, the crystal emblem in the middle
    fz0, fz1 = 0.13, H - 0.10
    cbox(m, SATIN, (0.0, -0.025, (fz0 + fz1) / 2.0), (BOOTH_W - 0.12, 0.05, fz1 - fz0 + 0.04), ch=0.01)
    box(m, GLOSS, (0.0, 0.001, (fz0 + fz1) / 2.0), (BOOTH_W - 0.2, 0.004, fz1 - fz0 - 0.03))
    for k, z in enumerate((fz0 + 0.12, (fz0 + fz1) / 2.0, fz1 - 0.12)):
        for sx in (-1.0, 1.0):
            box(m, LED_C if k != 1 else LED_V, (sx * 0.98, 0.0055, z), (1.0, 0.002, 0.008))
    ez = (fz0 + fz1) / 2.0
    p_, t_ = torus((0.0, 0.0, 0.0), 0.2, 0.011, nu=48, nv=8)
    p_ = np.array(p_)
    p_ = np.stack([p_[:, 0], p_[:, 2] + 0.012, p_[:, 1] + ez], axis=1)       # the ring stood up, facing +y
    m.add_smooth(LED_M, p_, t_, flip=True)
    # the crystal: a flat diamond (octagon-cut) of light in the ring
    dia = [(0.0, 0.15), (0.06, 0.07), (0.1, 0.0), (0.06, -0.07), (0.0, -0.15), (-0.06, -0.07), (-0.1, 0.0), (-0.06, 0.07)]
    pts = [(x, z + ez) for x, z in dia]
    _upright(m, LED_W, pts, 0.006, 0.010)
    inner = [(x * 0.55, z * 0.55 + ez) for x, z in dia]
    _upright(m, LED_C, inner, 0.0105, 0.0125)
    # the counter's top: black stone, its front edge lit
    cbox(m, TOP, (0.0, y0 / 2.0 + 0.02, H - 0.025), (BOOTH_W + 0.04, D + 0.04, 0.05), ch=0.008)
    box(m, LED_C, (0.0, 0.0405, H - 0.035), (BOOTH_W - 0.06, 0.002, 0.008))
    zt = H
    # the gear: two players either side of the mixer, the laptop on its stand at the right, headphones and the mic left
    _mixer(m, 0.0, -0.42, zt)
    _deck(m, -0.40, -0.43, zt)
    _deck(m, 0.40, -0.43, zt)
    _laptop(m, 0.88, -0.45, zt)
    _headphones(m, -0.84, -0.40, zt)
    _mic(m, -1.18, -0.30, zt)
    for sx in (-1.0, 1.0):
        _monitor(m, sx * 1.36, -0.50, zt, yaw=180.0 - sx * 25.0)
    # the DJ's side: the amplifiers' rack under the counter, a shelf for the bags
    box(m, GLOSS, (0.0, y0 + 0.015, 0.55), (BOOTH_W - 0.2, 0.01, 0.78))
    for k in range(5):
        z = 0.24 + k * 0.13
        cbox(m, GRAPH, (0.0, y0 + 0.008, z), (1.4, 0.03, 0.105), ch=0.005)
        for j in range(6):
            box(m, (LED_G, LED_C, LED_A)[(j + k) % 3], (-0.6 + j * 0.05, y0 - 0.0085, z + 0.02), (0.012, 0.002, 0.006))
        for j in range(3):
            _knob_side(m, 0.25 + j * 0.12, y0 - 0.007, z - 0.01)
    return m


def _knob_side(m, x, y, z):
    frustum_smooth(m, KNOB, (x, y, z), (x, y - 0.014, z), 0.012, 0.010, n=12)


def _upright(m, mat, pts, y0, y1):
    """A flat shape (x, z) standing up between y0 and y1 (facing +y)."""
    from meshkit import _ear_clip, ccw
    P_ = ccw(pts)
    n = len(P_)
    pos, tri = [], []
    for k in range(n):
        a, b = P_[k], P_[(k + 1) % n]
        base = len(pos)
        pos += [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])]
        tri += [(base, base + 2, base + 1), (base, base + 3, base + 2)]
    m.add_flat(mat, np.array(pos), np.array(tri))
    ct = _ear_clip(P_)
    front = np.array([(x, y1, z) for x, z in P_])
    back = np.array([(x, y0, z) for x, z in P_])
    m.add_flat(mat, front, np.array([(a, c, b) for a, b, c in ct]))
    m.add_flat(mat, back, np.array(ct))


def _laptop(m, cx, cy, z0):
    # the stand: two splayed legs and a tray tilted toward the DJ; the laptop open on it
    for sx in (-1.0, 1.0):
        frustum_smooth(m, STEEL, (cx + sx * 0.12, cy + 0.06, z0), (cx + sx * 0.12, cy + 0.02, z0 + 0.16), 0.008, 0.008, n=8)
    tilt = 14.0
    base = Mesh("lap")
    cbox(base, STEEL, (0.0, 0.0, 0.0), (0.33, 0.24, 0.014), ch=0.004)
    box(base, GRAPH, (0.0, -0.01, 0.0075), (0.29, 0.13, 0.001))
    # the lid, opened 105 degrees from the base
    lid = Mesh("lid")
    cbox(lid, STEEL, (0.0, 0.0, 0.11), (0.33, 0.008, 0.22), ch=0.003)
    box(lid, LAPTOP, (0.0, -0.0045, 0.115), (0.30, 0.001, 0.19))
    _merge_pitch(base, lid, -15.0, (0.0, 0.12, 0.007))
    _merge_pitch(m, base, tilt, (cx, cy, z0 + 0.17))


def _merge_pitch(dst, src, pitch, offset):
    a = math.radians(pitch)
    c, s = math.cos(a), math.sin(a)
    R = np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])
    for mname, (P_, N_, U_, T_, _) in src.parts.items():
        mat = src.mats[mname]
        for p_, n_, u_, t_ in zip(P_, N_, U_, T_):
            b0 = t_.min() if len(t_) else 0
            dst.add(mat, p_ @ R.T + np.array(offset), n_ @ R.T, t_ - b0, u_)


def _headphones(m, cx, cy, z0):
    for sx in (-1.0, 1.0):
        frustum_smooth(m, RUBBER, (cx + sx * 0.075, cy, z0), (cx + sx * 0.075, cy, z0 + 0.035), 0.048, 0.045, n=24)
        frustum_smooth(m, STEEL, (cx + sx * 0.075, cy, z0 + 0.035), (cx + sx * 0.075, cy, z0 + 0.04), 0.03, 0.028, n=20)
    # the band: a half ring lying on the counter between the cups
    k = 18
    for i in range(k):
        a0, a1 = math.pi * i / k, math.pi * (i + 1) / k
        p0 = (cx - 0.075 * math.cos(a0), cy + 0.075 * math.sin(a0), z0 + 0.012)
        p1 = (cx - 0.075 * math.cos(a1), cy + 0.075 * math.sin(a1), z0 + 0.012)
        frustum_smooth(m, GRAPH, p0, p1, 0.011, 0.011, n=8)


def _mic(m, cx, cy, z0):
    frustum_smooth(m, GRAPH, (cx, cy, z0), (cx, cy, z0 + 0.018), 0.06, 0.055, n=24)
    pts = [(cx, cy, z0 + 0.018)]
    for i in range(1, 13):           # the gooseneck: up, then bending toward the DJ
        t = i / 12.0
        pts.append((cx, cy - 0.16 * t * t, z0 + 0.018 + 0.30 * t - 0.06 * t * t))
    for a, b in zip(pts[:-1], pts[1:]):
        frustum_smooth(m, RUBBER, a, b, 0.008, 0.008, n=8)
    hx, hy, hz = pts[-1]
    frustum_smooth(m, GRAPH, (hx, hy, hz), (hx, hy - 0.11, hz - 0.035), 0.016, 0.022, n=16)
    p_, t_ = sphere((hx, hy - 0.115, hz - 0.036), 0.024, nu=16, nv=10)
    m.add_smooth(STEEL, p_, t_)
    box(m, LED_R, (hx, hy - 0.03, hz + 0.004), (0.006, 0.01, 0.004))


def _monitor(m, cx, cy, z0, yaw):
    mon = Mesh("mon")
    cbox(mon, SATIN, (0.0, 0.0, 0.17), (0.20, 0.24, 0.32), ch=0.012)
    box(mon, CLOTH, (0.0, 0.1205, 0.17), (0.17, 0.002, 0.28))
    frustum_smooth(mon, CONE, (0.0, 0.121, 0.12), (0.0, 0.126, 0.12), 0.062, 0.05, n=24)
    frustum_smooth(mon, STEEL, (0.0, 0.121, 0.255), (0.0, 0.126, 0.255), 0.022, 0.016, n=16)
    box(mon, LED_W, (0.07, 0.1215, 0.03), (0.008, 0.002, 0.004))
    for sx in (-1, 1):
        frustum_smooth(mon, RUBBER, (sx * 0.07, 0.0, 0.0), (sx * 0.07, 0.0, 0.01), 0.012, 0.012, n=8)
    m.merge(mon, offset=(cx, cy, z0), yaw=yaw)


# ================================================================================================ the truss
def _truss_run(m, a, b, rot_axis=None):
    """A square truss from a to b (its axis): four chords at the square's corners, zig-zag lacing on every face."""
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    d = b - a
    L = float(np.linalg.norm(d))
    w = d / L
    up = np.array([0.0, 0.0, 1.0]) if abs(w[2]) < 0.9 else np.array([0.0, 1.0, 0.0])
    u = np.cross(w, up)
    u /= np.linalg.norm(u)
    v = np.cross(w, u)
    h = (TRUSS - 2 * CHORD_R) / 2.0
    corners = [u * h + v * h, -u * h + v * h, -u * h - v * h, u * h - v * h]
    for c in corners:
        frustum_smooth(m, ALU, a + c, b + c, CHORD_R, CHORD_R, n=12, caps=(True, True))
    step = 0.5
    n = max(1, int(round(L / step)))
    for f in range(4):
        c0, c1 = corners[f], corners[(f + 1) % 4]
        for k in range(n):
            s0, s1 = a + w * (L * k / n), a + w * (L * (k + 1) / n)
            p0, p1 = (s0 + c0, s1 + c1) if (k + f) % 2 == 0 else (s0 + c1, s1 + c0)
            frustum_smooth(m, ALU, p0, p1, LACE_R, LACE_R, n=6, caps=(False, False))
        # the ladder rungs at both ends of the run
        for s_ in (a + w * 0.04, b - w * 0.04):
            frustum_smooth(m, ALU, s_ + c0, s_ + c1, LACE_R * 1.3, LACE_R * 1.3, n=6, caps=(False, False))


def _corner_block(m, c):
    cbox(m, ALU, c, (TRUSS + 0.02, TRUSS + 0.02, TRUSS + 0.02), ch=0.02)
    for sx in (-1, 1):
        for sz in (-1, 1):
            frustum_smooth(m, STEEL, (c[0] + sx * 0.07, c[1] + (TRUSS / 2 + 0.01), c[2] + sz * 0.07),
                           (c[0] + sx * 0.07, c[1] + (TRUSS / 2 + 0.02), c[2] + sz * 0.07), 0.012, 0.012, n=6)


def _screen_frame(m, s):
    """A bezel round the picture's rectangle (turned with the screen), the black panel in it, the back box and the two
    drop rods to the span."""
    W, H = s["w"], s["h"]
    fr = Mesh("frame")
    hw, hh = W / 2.0 + BEZEL, H / 2.0 + BEZEL
    # the back box (2 cm behind the panel) and the panel, then the bezel ring with its lip over the panel's edges
    cbox(fr, SATIN, (0.0, -BEZEL_D / 2.0 - 0.02, 0.0), (W + 2 * BEZEL - 0.02, BEZEL_D - 0.02, H + 2 * BEZEL - 0.02),
         ch=0.01)
    box(fr, SCREEN_OFF, (0.0, -PANEL_BACK, 0.0), (W + 0.004, 0.004, H + 0.004))
    ring = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    inner = [(-W / 2.0 + LIP, -H / 2.0 + LIP), (W / 2.0 - LIP, -H / 2.0 + LIP), (W / 2.0 - LIP, H / 2.0 - LIP),
             (-W / 2.0 + LIP, H / 2.0 - LIP)]
    _frame_ring(fr, GLOSS, ring, inner, -0.010, 0.0)
    _frame_ring(fr, SATIN, ring, [(x * 0.999, z * 0.999) for x, z in ring], -BEZEL_D, -0.010)   # (its sides: thin)
    # a hairline of light round the bezel's outer edge
    _frame_ring(fr, LED_C, [(x * 1.0, z * 1.0) for x, z in ring],
                [(x - math.copysign(0.004, x), z - math.copysign(0.004, z)) for x, z in ring], 0.0, 0.0025)
    m.merge(fr, offset=(s["x"], s["y"], s["z"]), yaw=s["turn"])
    # the drop rods: from the back box's top straight up to the span's front bottom chord, a clamp on the chord
    top = s["z"] + H / 2.0 + BEZEL - 0.01
    chord_z = TOWER_H + TRUSS / 2.0 - (TRUSS - 2 * CHORD_R) / 2.0          # the bottom chords' axis
    ry = TOWER_Y + (TRUSS - 2 * CHORD_R) / 2.0                             # the front chords' axis (y)
    for sx in (-1.0, 1.0):
        rx = s["x"] + sx * (W / 2.0 - 0.15)
        frustum_smooth(m, STEEL, (rx, ry, top), (rx, ry, chord_z - CHORD_R - 0.03), 0.011, 0.011, n=10)
        cbox(m, STEEL, (rx, ry, chord_z), (0.05, 0.07, 0.075), ch=0.008)                       # the half-coupler
        cbox(m, STEEL, (rx, ry, top + 0.012), (0.06, 0.04, 0.024), ch=0.005)


def _frame_ring(m, mat, outer, inner, y0, y1):
    """A flat ring (x, z) between an outer and an inner rectangle, standing between y0 and y1 (facing +y)."""
    pos, tri = [], []
    for k in range(4):
        a, b = outer[k], outer[(k + 1) % 4]
        c, d = inner[(k + 1) % 4], inner[k]
        for y, flip in ((y1, False), (y0, True)):
            base = len(pos)
            pos += [(a[0], y, a[1]), (b[0], y, b[1]), (c[0], y, c[1]), (d[0], y, d[1])]
            t1, t2 = (base, base + 1, base + 2), (base, base + 2, base + 3)
            if not flip:
                t1, t2 = (t1[0], t1[2], t1[1]), (t2[0], t2[2], t2[1])
            tri += [t1, t2]
        # the outer and inner edges' sides
        if y1 > y0:
            for (p0, p1, out) in ((a, b, True), (d, c, False)):
                base = len(pos)
                pos += [(p0[0], y0, p0[1]), (p1[0], y0, p1[1]), (p1[0], y1, p1[1]), (p0[0], y1, p0[1])]
                if out:
                    tri += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
                else:
                    tri += [(base, base + 2, base + 1), (base, base + 3, base + 2)]
    m.add_flat(mat, np.array(pos), np.array(tri))


def _moving_head(m, x, y, z, lens):
    """A moving head hung under the span at (x, y, z top): clamp, base, yoke, the head tilted toward the room."""
    cbox(m, STEEL, (x, y, z - 0.03), (0.08, 0.06, 0.06), ch=0.008)
    cbox(m, SATIN, (x, y, z - 0.12), (0.30, 0.24, 0.12), ch=0.02)
    box(m, LED_W, (x, y + 0.1205, z - 0.12), (0.06, 0.002, 0.02))
    for sx in (-1.0, 1.0):
        cbox(m, SATIN, (x + sx * 0.13, y, z - 0.30), (0.04, 0.10, 0.26), ch=0.01)
    hd = Mesh("head")
    frustum_smooth(hd, SATIN, (0.0, -0.14, 0.0), (0.0, 0.16, 0.0), 0.105, 0.115, n=28)
    frustum_smooth(hd, GLOSS, (0.0, 0.16, 0.0), (0.0, 0.17, 0.0), 0.10, 0.10, n=28)
    frustum_smooth(hd, lens, (0.0, 0.17, 0.0), (0.0, 0.173, 0.0), 0.085, 0.085, n=28)
    for sx in (-1.0, 1.0):
        frustum_smooth(hd, STEEL, (sx * 0.11, 0.0, 0.0), (sx * 0.125, 0.0, 0.0), 0.03, 0.03, n=12)
    _merge_pitch(m, hd, -40.0, (x, y, z - 0.36))


def truss():
    m = Mesh("cp_dj_truss")
    for sx in (-1.0, 1.0):
        x = sx * TOWER_X
        # the base plate and its bolts, the tower, the corner block at the top
        cbox(m, SATIN, (x, TOWER_Y, 0.012), (0.56, 0.56, 0.024), ch=0.006)
        for bx in (-1, 1):
            for by in (-1, 1):
                frustum_smooth(m, STEEL, (x + bx * 0.22, TOWER_Y + by * 0.22, 0.024), (x + bx * 0.22, TOWER_Y + by * 0.22, 0.04),
                               0.016, 0.014, n=6)
        _truss_run(m, (x, TOWER_Y, 0.024), (x, TOWER_Y, TOWER_H - 0.005))
        _corner_block(m, (x, TOWER_Y, TOWER_H + TRUSS / 2.0))
    # the span between the corner blocks
    zc = TOWER_H + TRUSS / 2.0
    _truss_run(m, (-TOWER_X + TRUSS / 2.0 + 0.01, TOWER_Y, zc), (TOWER_X - TRUSS / 2.0 - 0.01, TOWER_Y, zc))
    # the pixel bar on the span's face: segments of light, cyan and magenta in turn
    nseg = 24
    span = 2 * TOWER_X - TRUSS - 0.2
    for k in range(nseg):
        x = -span / 2.0 + span * (k + 0.5) / nseg
        yb = TOWER_Y + (TRUSS - 2 * CHORD_R) / 2.0 + CHORD_R + 0.025          # against the front chords
        cbox(m, SATIN, (x, yb, zc), (span / nseg - 0.01, 0.05, 0.07), ch=0.006)
        box(m, LED_C if k % 2 == 0 else LED_M, (x, yb + 0.0255, zc), (span / nseg - 0.03, 0.002, 0.04))
    for s in SCREENS:
        _screen_frame(m, s)
    for x, lens in HEADS:
        _moving_head(m, x, TOWER_Y + 0.02, TOWER_H + 0.005, lens)
    return m


# ================================================================================================ the PA
def pa():
    m = Mesh("cp_dj_pa")
    # the sub: a cabinet on rubber feet, its grille and the 18" cone behind it
    for sx in (-1, 1):
        for sy in (-1, 1):
            frustum_smooth(m, RUBBER, (sx * 0.25, sy * 0.28, 0.0), (sx * 0.25, sy * 0.28, 0.02), 0.025, 0.025, n=10)
    cbox(m, SATIN, (0.0, 0.0, 0.02 + 0.30), (0.62, 0.70, 0.60), ch=0.018)
    box(m, CLOTH, (0.0, 0.351, 0.32), (0.56, 0.004, 0.54))
    frustum_smooth(m, CONE, (0.0, 0.353, 0.32), (0.0, 0.356, 0.32), 0.24, 0.22, n=40)
    box(m, STEEL, (0.20, 0.354, 0.06), (0.10, 0.002, 0.025))
    # the pole and its top hat
    frustum_smooth(m, STEEL, (0.0, 0.0, 0.62), (0.0, 0.0, 1.40), 0.019, 0.019, n=16)
    frustum_smooth(m, GRAPH, (0.0, 0.0, 0.62), (0.0, 0.0, 0.66), 0.05, 0.04, n=16)
    # the top: horn over a 12" woofer behind the grille, a blue status light
    cbox(m, SATIN, (0.0, 0.0, 1.40 + 0.35), (0.42, 0.40, 0.70), ch=0.016)
    box(m, CLOTH, (0.0, 0.201, 1.70), (0.38, 0.004, 0.64))
    frustum_smooth(m, CONE, (0.0, 0.203, 1.58), (0.0, 0.206, 1.58), 0.155, 0.14, n=36)
    cbox(m, GRAPH, (0.0, 0.205, 1.93), (0.28, 0.01, 0.12), ch=0.004)
    box(m, LED_C, (0.16, 0.2045, 1.45), (0.012, 0.002, 0.008))
    frustum_smooth(m, STEEL, (0.0, 0.0, 1.40), (0.0, 0.0, 1.44), 0.05, 0.05, n=16)
    return m


def build_all():
    return {"cp_dj_riser": riser(), "cp_dj_booth": booth(), "cp_dj_truss": truss(), "cp_dj_pa": pa()}


def screens_world(x0, y0, z_deck, yaw=0.0):
    """The client's screen panels in the world (design frame) for a truss placed at (x0, y0, z_deck) turned by yaw:
    each picture's middle, the way its face looks (unit), its size and pixels."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    out = []
    for sc in SCREENS:
        t = math.radians(sc["turn"])
        fx, fy = -math.sin(t), math.cos(t)               # its face (local, +y turned by turn)
        # the picture's middle: SCREEN_IN behind the bezel's face, along the face's normal
        lx, ly, lz = sc["x"] - fx * SCREEN_IN, sc["y"] - fy * SCREEN_IN, sc["z"]
        wx, wy = x0 + c * lx - s * ly, y0 + s * lx + c * ly
        out.append({"name": sc["name"], "x": round(wx, 4), "y": round(wy, 4), "z": round(z_deck + lz, 4),
                    "face": [round(c * fx - s * fy, 6), round(s * fx + c * fy, 6)], "w": sc["w"], "h": sc["h"],
                    "px": list(sc["px"])})
    return out


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    models = build_all()
    for key, mm in models.items():
        parts = {k: v[4] for k, v in mm.parts.items()}
        assert all(n < 65535 for n in parts.values()), (key, parts)
        mm.write_glb(os.path.join(outdir, key + ".glb"))
        lo, hi = mm.bounds()
        print("%-14s verts %6d tris %6d  bounds %s .. %s" % ((key,) + mm.counts() + (np.round(lo, 3), np.round(hi, 3))))
    if prev:
        from preview29 import render
        items = [(models["cp_dj_riser"], (0, 0, 0), 0), (models["cp_dj_booth"], (0, -0.05, RISER_H), 0),
                 (models["cp_dj_truss"], (0, 0, RISER_H), 0),
                 (models["cp_dj_pa"], (-PA_X, PA_Y, 0), -PA_YAW), (models["cp_dj_pa"], (PA_X, PA_Y, 0), PA_YAW)]
        render(items, os.path.join(prev, "dj_front.png"), eye=(3.5, 8.5, 2.6), target=(0, -1.2, 2.0), fov=55)
        render(items, os.path.join(prev, "dj_dj.png"), eye=(-0.9, -2.4, 2.2), target=(0.1, 0.0, 1.2), fov=60)
        render(items, os.path.join(prev, "dj_side.png"), eye=(-7.5, 2.5, 3.0), target=(0, -1.5, 1.8), fov=55)
        render([(models["cp_dj_booth"], (0, 0, 0), 0)], os.path.join(prev, "dj_gear.png"), eye=(0.35, -1.45, 1.75),
               target=(0.0, -0.42, 1.05), fov=50)
