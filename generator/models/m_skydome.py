"""m_skydome (r29): the Sky Deck's glass dome.

  python3 m_skydome.py <out dir>

The Sky Deck (r28: a round lobby, r 33.0 about the station's axis, its glass wall 7 m high on 60 chords from 3 deg)
gets a glass hemisphere for a roof: R 33.0 about the axis at the wall's top (the springing, design z 4423.0), from the
springing (elevation 0, r 33.0) up to the crown (r 18.3, elevation 56.33 deg, z +27.46), where the Head Admin Dome's
floor (raised 25 m, r29) closes it -- the admin dome sits on it as its lantern. The models' origin is the axis at the
springing; build29_dome.py places them there (pivot "original").

  cp_skydome_glass   60 x 10 flat panes (the wall's 60 chords carried up: 6 deg from 3 deg; 10 rows of 5.633 deg), both
                     faces, a light blue tint (the importer makes a material named *glass* a Glass material)
  cp_skydome_frame   satin white metal: mullions on every pane edge (0.10 x 0.16 m), ribs every 18 deg over the wall's
                     columns (0.30 x 0.42 m, inside the glass), ring beams at the springing and the crown (0.40 x 0.45 m)
                     and half way (0.22 x 0.30 m); a cool LED line under every rib and ring beam
  cp_skydome_crown   the crown: a band round the glass's top edge up to the raised floor (r 18.45, +27.40..+28.10) and a
                     ceiling under the raised floor (r 8.7..18.45, facing down, +27.85) with gold rings and LED rings
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh  # noqa: E402
from kit29 import annulus, beam, cyl_band, quad  # noqa: E402

R = 33.0                       # the hemisphere's radius (the lobby's)
R_CROWN = 18.3                 # the raised admin dome's floor rim
N_LON, PHI0 = 60, 3.0          # the wall's chords: 6 deg from 3 deg
N_ROWS = 10
TH_C = math.degrees(math.acos(R_CROWN / R))      # 56.33 deg
Z_CROWN = R * math.sin(math.radians(TH_C))       # 27.46
RIB_EVERY = 3                  # every 18 deg: over the wall's columns
BAND_R, BAND_Z0, BAND_Z1 = 18.45, 27.40, 28.10
CEIL_Z, CEIL_R0 = 27.85, 8.7

GLASS = Material("skydome_glass", (0.82, 0.91, 1.0), rough=0.04)
FRAME = Material("skydome_frame", (0.86, 0.88, 0.91), rough=0.32, metal=0.75)
LED = Material("skydome_led", (0.78, 0.9, 1.0), rough=0.4, emissive=(0.62, 0.84, 1.0))
GOLD = Material("skydome_gold", (1.0, 0.78, 0.38), rough=0.25, metal=1.0)
CEIL = Material("skydome_ceiling", (0.93, 0.93, 0.94), rough=0.55, metal=0.05)


def V(k, j):
    """The grid's node: longitude k (0..N_LON, wraps), row j (0 springing .. N_ROWS crown)."""
    ph = math.radians(PHI0 + 360.0 * (k % N_LON) / N_LON)
    th = math.radians(TH_C * j / N_ROWS)
    return np.array([R * math.cos(th) * math.cos(ph), R * math.cos(th) * math.sin(ph), R * math.sin(th)])


def normal_at(p):
    return p / np.linalg.norm(p)


def glass():
    m = Mesh("cp_skydome_glass")
    for k in range(N_LON):
        for j in range(N_ROWS):
            a, b, c, d = V(k, j), V(k + 1, j), V(k + 1, j + 1), V(k, j + 1)
            quad(m, GLASS, a, b, c, d, two_sided=True)
    return m


def frame():
    m = Mesh("cp_skydome_frame")
    for k in range(N_LON):
        rib = k % RIB_EVERY == 0
        for j in range(N_ROWS):
            a, b = V(k, j), V(k, j + 1)
            up = normal_at((a + b) / 2.0)
            beam(m, FRAME, a, b, up, 0.10, 0.16, caps=False)
            if rib:
                beam(m, FRAME, a, b, up, 0.30, 0.42, caps=False, offset=-0.29)
                beam(m, LED, a, b, up, 0.07, 0.02, caps=False, offset=-0.51)
    for j in range(N_ROWS + 1):
        for k in range(N_LON):
            a, b = V(k, j), V(k + 1, j)
            up = normal_at((a + b) / 2.0)
            beam(m, FRAME, a, b, up, 0.10, 0.16, caps=False)
            if j in (0, N_ROWS):
                beam(m, FRAME, a, b, up, 0.40, 0.45, caps=False, offset=-0.30)
                beam(m, LED, a, b, up, 0.08, 0.02, caps=False, offset=-0.535)
            elif j == N_ROWS // 2:
                beam(m, FRAME, a, b, up, 0.22, 0.30, caps=False, offset=-0.22)
    return m


def crown():
    m = Mesh("cp_skydome_crown")
    o = (0.0, 0.0, 0.0)
    cyl_band(m, FRAME, o, BAND_R, BAND_Z0, BAND_Z1, n=120, outward=True)
    cyl_band(m, FRAME, o, BAND_R - 0.02, BAND_Z0, BAND_Z1, n=120, outward=False)
    annulus(m, FRAME, (0, 0, BAND_Z0), BAND_R - 0.02, BAND_R, n=120, up=False)
    cyl_band(m, LED, o, BAND_R - 0.04, BAND_Z0 + 0.12, BAND_Z0 + 0.20, n=120, outward=False)
    annulus(m, CEIL, (0, 0, CEIL_Z), CEIL_R0, BAND_R - 0.02, n=120, up=False)
    for r0, r1 in ((9.6, 9.75), (12.9, 13.05), (16.2, 16.35)):
        annulus(m, GOLD, (0, 0, CEIL_Z - 0.012), r0, r1, n=120, up=False)
    for r0, r1 in ((11.2, 11.32), (17.6, 17.72)):
        annulus(m, LED, (0, 0, CEIL_Z - 0.012), r0, r1, n=120, up=False)
    # sixteen gold spokes between the rings: a sunburst under the lantern
    for k in range(16):
        ph = math.radians(PHI0 + 22.5 * k)
        a = np.array([9.75 * math.cos(ph), 9.75 * math.sin(ph), CEIL_Z - 0.03])
        b = np.array([16.2 * math.cos(ph), 16.2 * math.sin(ph), CEIL_Z - 0.03])
        beam(m, GOLD, a, b, (0, 0, -1.0), 0.06, 0.03, caps=True)
    # the inner edge: a short white skirt round the shafts' opening
    cyl_band(m, FRAME, o, CEIL_R0, CEIL_Z - 0.35, CEIL_Z, n=96, outward=False)
    # r29c: its outside and its lower edge too (seen from the deck outside the opening it was a half ring)
    cyl_band(m, FRAME, o, CEIL_R0 + 0.03, CEIL_Z - 0.35, CEIL_Z, n=96, outward=True)
    annulus(m, FRAME, (0, 0, CEIL_Z - 0.35), CEIL_R0, CEIL_R0 + 0.03, n=96, up=False)
    return m


MODELS = {"cp_skydome_glass": glass, "cp_skydome_frame": frame, "cp_skydome_crown": crown}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for key, fn in MODELS.items():
        mm = fn()
        parts = {k: v[4] for k, v in mm.parts.items()}
        assert all(n < 65535 for n in parts.values()), (key, parts)
        print(key, mm.counts(), parts, [list(np.round(b, 3)) for b in mm.bounds()])
        mm.write_glb(os.path.join(out, key + ".glb"))
