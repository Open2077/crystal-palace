"""m_xmas2 (r29): the Sky Deck dressed for Christmas -- giant candy canes, giant nutcrackers, giant presents and giant
baubles hanging from the glass dome.

  python3 m_xmas2.py <out dir> [--preview <png dir>]

The owner (2026-11-27): "also add giant candy canes and giant nutcracker around the tree area and maybe sky deck make
the sky deck look more like christmas". Placed by build29_xmas.py round the tree (models/m_xmas.py) and over the deck.

  cp_xmas_cane_giant        a 4.6 m candy cane: a glossy tube, a red spiral stripe with a green pin-stripe beside it on
                            white, a hook, a red satin bow tied under the hook, a gold collar on the floor. Its origin is
                            the shaft's foot (z 0 = the floor); the hook leans over local +x.
  cp_xmas_nutcracker_red    a 5.6 m toy soldier (to the plume's tip) on a lacquered plinth: black boots, white
  cp_xmas_nutcracker_blue   trousers with a gold stripe, a coat (red or royal blue) with gold frogging across the chest,
                            two rows of gold buttons, a belt with a buckle, gold epaulettes with fringes, sleeves with
                            gold cuffs and white gloves, a gold sceptre in the right hand, a big painted head (eyes,
                            white brows, rosy cheeks, a round nose, a white moustache and beard, the jaw's line), white
                            hair, a black shako with a gold band, star and visor, a plume (red or white), the lever on the
                            back. Origin: the plinth's foot; it faces local +y.
  cp_xmas_presents_giant    three giant presents stacked (1.6 m, 1.15 m, 0.75 m), turned on each other, papers and
                            ribbons from the tree's presents, bows, two smaller ones at the foot. Origin: the floor.
  cp_xmas_bauble_giant_*    a 1.6 m glass-and-metal bauble (red, gold, green) with a gold cap and loop on a 6 m gold
                            cord. Origin: the cord's top (z 0), the bauble hangs under it.
Deterministic: no random choices but fixed seeds.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, frustum_smooth  # noqa: E402
from kit29 import ball, beam, cyl_band, lathe, tube, unit  # noqa: E402
import m_xmas  # noqa: E402

# ---------------------------------------------------------------------------------------------- materials
CANE_WHITE = Material("xmas_cane_white", (0.93, 0.92, 0.9), rough=0.2)
CANE_RED = Material("xmas_cane_red", (0.72, 0.02, 0.04), rough=0.18)
CANE_GREEN = Material("xmas_cane_green", (0.03, 0.36, 0.12), rough=0.2)
GOLD = m_xmas.GOLD
SATIN_RED = m_xmas.RIBBONS["red"]
BLACK_GLOSS = Material("xmas_nc_black", (0.015, 0.015, 0.02), rough=0.12, metal=0.3)
WHITE_PAINT = Material("xmas_nc_white", (0.9, 0.89, 0.86), rough=0.35)
SKIN = Material("xmas_nc_skin", (0.86, 0.66, 0.52), rough=0.45)
NOSE = Material("xmas_nc_nose", (0.9, 0.55, 0.45), rough=0.4)
CHEEK = Material("xmas_nc_cheek", (0.95, 0.42, 0.42), rough=0.5)
EYE_WHITE = Material("xmas_nc_eye_white", (0.97, 0.97, 0.96), rough=0.25)
PUPIL = Material("xmas_nc_pupil", (0.02, 0.03, 0.06), rough=0.15)
BEARD = Material("xmas_nc_beard", (0.94, 0.94, 0.92), rough=0.95)
MOUTH = Material("xmas_nc_mouth", (0.08, 0.01, 0.015), rough=0.6)
COATS = {"red": (Material("xmas_nc_coat_red", (0.55, 0.025, 0.035), rough=0.2, metal=0.15),
                 Material("xmas_nc_plume_red", (0.8, 0.05, 0.06), rough=0.9),
                 Material("xmas_nc_plinth_red", (0.36, 0.015, 0.025), rough=0.15, metal=0.2)),
         "blue": (Material("xmas_nc_coat_blue", (0.04, 0.1, 0.45), rough=0.2, metal=0.15),
                  Material("xmas_nc_plume_white", (0.95, 0.95, 0.94), rough=0.9),
                  Material("xmas_nc_plinth_blue", (0.03, 0.06, 0.26), rough=0.15, metal=0.2))}
BAUBLES = {"red": m_xmas.RED_BAUBLE, "gold": m_xmas.GOLD_BAUBLE,
           "green": Material("xmas_bauble_green", (0.02, 0.32, 0.12), rough=0.14, metal=0.55)}


# ---------------------------------------------------------------------------------------------- helpers
def frames(path):
    """Parallel-transport frames along a polyline: [(point, tangent, normal, binormal, arc length)]."""
    P = [np.array(p, float) for p in path]
    T = []
    for i in range(len(P)):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]
        T.append(unit(b - a))
    n = np.cross(T[0], [0.0, 1.0, 0.0]) if abs(T[0][1]) < 0.9 else np.cross(T[0], [1.0, 0.0, 0.0])
    n = unit(n)
    out, s = [], 0.0
    for i in range(len(P)):
        if i > 0:
            s += float(np.linalg.norm(P[i] - P[i - 1]))
            v = np.cross(T[i - 1], T[i])
            if np.linalg.norm(v) > 1e-9:
                ang = math.atan2(np.linalg.norm(v), float(np.dot(T[i - 1], T[i])))
                k = unit(v)
                n = n * math.cos(ang) + np.cross(k, n) * math.sin(ang) + k * np.dot(k, n) * (1 - math.cos(ang))
            n = unit(n - T[i] * np.dot(n, T[i]))
        out.append((P[i], T[i], n, np.cross(T[i], n), s))
    return out


def striped_tube(mesh, path, r, stripe_of, n=36):
    """A tube along path whose quads take the material stripe_of(angle fraction, arc length) gives -- spiral stripes."""
    F = frames(path)
    rings = []
    for (p, t, nn, bb, s) in F:
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            d = nn * math.cos(a) + bb * math.sin(a)
            ring.append((p + d * r, d))
        rings.append(ring)
    parts = {}
    for i in range(len(F) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            mat = stripe_of((k + 0.5) / n, (F[i][4] + F[i + 1][4]) / 2.0)
            pos, nrm, tri = parts.setdefault(mat.name, (mat, [], [], []))[1:]
            base = len(pos)
            for (p_, d_) in (rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]):
                pos.append(p_)
                nrm.append(d_)
            tri += [(base, base + 2, base + 1), (base, base + 3, base + 2)]   # front faces out (CCW seen from outside)
    for mat, pos, nrm, tri in parts.values():
        mesh.add(mat, pos, nrm, tri)
    return F


def squashed_ball(mesh, mat, c, r, squash=(1.0, 1.0, 1.0), nu=20, nv=12):
    pos, nrm, tri = [], [], []
    for j in range(nv + 1):
        v = math.pi * j / nv
        for i in range(nu + 1):
            u = 2 * math.pi * i / nu
            d = np.array([math.sin(v) * math.cos(u), math.sin(v) * math.sin(u), math.cos(v)])
            pos.append(np.array(c) + d * r * np.array(squash))
            nrm.append(d / np.array(squash))
    for j in range(nv):
        for i in range(nu):
            a, b = j * (nu + 1) + i, j * (nu + 1) + i + 1
            c2, d2 = (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i
            tri += [(a, d2, c2), (a, c2, b)]
    mesh.add(mat, pos, nrm, tri)


def bow(mesh, mat, top, size, yaw=0.0, w=None):
    """A satin bow: two loops, two tails and a knot, its middle at top, spread along local x (turned by yaw)."""
    cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    R = np.array([[cs, -sn, 0], [sn, cs, 0], [0, 0, 1]])
    top = np.array(top, float)
    w = w or size * 0.18
    for sgn in (1, -1):
        loop = []
        for k in range(17):
            ang = math.pi * k / 16
            loop.append(np.array([sgn * (0.04 * size + size * (1 - math.cos(ang)) * 0.9), 0.0, size * 0.7 * math.sin(ang)]))
        tube(mesh, mat, [p @ R.T + top for p in loop], w * 0.5, n=10)
        tail = [np.array([0, 0, 0.0]), np.array([sgn * size * 0.45, 0.2 * size, -size * 0.5]),
                np.array([sgn * size * 0.75, 0.3 * size, -size * 1.0])]
        tube(mesh, mat, [p @ R.T + top for p in tail], w * 0.3, n=8)
    ball(mesh, mat, top + np.array([0, 0, 0.02 * size]), w * 0.75, nu=12, nv=8)


# ---------------------------------------------------------------------------------------------- the candy cane
CANE_H, CANE_R, HOOK_R = 4.6, 0.16, 0.62


def cane():
    m = Mesh("cp_xmas_cane_giant")
    top = CANE_H - HOOK_R - CANE_R                       # the shaft's top: the hook's centre's height
    path = [(0.0, 0.0, z) for z in np.linspace(0.0, top, 120)]
    for a in np.linspace(0.0, math.pi * 1.12, 70)[1:]:   # the hook over local +x
        path.append((HOOK_R * (1 - math.cos(a)), 0.0, top + HOOK_R * math.sin(a)))
    pitch = 1.1                                          # one turn of the stripe every 1.1 m

    def stripe(f, s):
        q = (f + s / pitch) % 1.0
        if q < 0.30:
            return CANE_RED
        if 0.36 <= q < 0.41:
            return CANE_GREEN
        if 0.55 <= q < 0.62:
            return CANE_RED
        return CANE_WHITE
    F = striped_tube(m, path, CANE_R, stripe)
    # rounded ends
    p_end, t_end = F[-1][0], F[-1][1]
    ball(m, CANE_WHITE, p_end, CANE_R, nu=24, nv=12)
    ball(m, CANE_WHITE, (0, 0, 0.0), CANE_R, nu=24, nv=12)
    # a gold collar on the floor (a ring and a disc) and a red satin bow under the hook
    lathe(m, GOLD, [(0.0, 0.0), (0.34, 0.0), (0.34, 0.05), (0.26, 0.09), (0.2, 0.16), (0.17, 0.22)], n=40)
    bow(m, SATIN_RED, (0.0, CANE_R + 0.02, top - 0.35), 0.38, yaw=0.0)
    cyl_band(m, SATIN_RED, (0, 0, 0), CANE_R + 0.012, top - 0.42, top - 0.3, n=36)
    return m


# ---------------------------------------------------------------------------------------------- the nutcracker
def nutcracker(color):
    coat, plume, plinth = COATS[color]
    m = Mesh("cp_xmas_nutcracker_" + color)
    # the plinth: a lacquered drum with gold rings, a white top
    lathe(m, GOLD, [(0.0, 0.0), (1.08, 0.0), (1.08, 0.1), (1.0, 0.12)], n=56)
    lathe(m, plinth, [(1.0, 0.12), (1.0, 0.4)], n=56)
    for z in (0.17, 0.35):
        cyl_band(m, GOLD, (0, 0, 0), 1.006, z, z + 0.025, n=56, lip=0.01)
    lathe(m, GOLD, [(1.0, 0.4), (1.05, 0.42), (1.05, 0.47), (0.0, 0.47)], n=56)
    Z0 = 0.47
    # boots (black gloss) with toes, gold cuffs; trousers (white) with a gold side stripe
    for sx in (-1, 1):
        x = 0.3 * sx
        lathe(m, BLACK_GLOSS, [(0.0, Z0), (0.2, Z0), (0.2, Z0 + 0.2), (0.185, Z0 + 0.85), (0.2, Z0 + 0.88)], n=32,
              center=(x, 0.0, 0.0))
        squashed_ball(m, BLACK_GLOSS, (x, 0.13, Z0 + 0.12), 0.2, squash=(0.95, 1.35, 0.6))
        cyl_band(m, GOLD, (x, 0, 0), 0.205, Z0 + 0.8, Z0 + 0.88, n=32, lip=0.025)
        lathe(m, WHITE_PAINT, [(0.2, Z0 + 0.88), (0.23, Z0 + 1.3), (0.26, Z0 + 1.6)], n=32, center=(x, 0.0, 0.0))
        beam(m, GOLD, (x + sx * 0.212, 0.0, Z0 + 0.9), (x + sx * 0.255, 0.0, Z0 + 1.58), (sx, 0, 0), 0.06, 0.012)
    # the coat's skirt, the belt with its buckle, the torso
    zs = Z0 + 1.5
    lathe(m, coat, [(0.66, zs), (0.6, zs + 0.3), (0.58, zs + 0.38)], n=48, cap_bottom=True)
    cyl_band(m, GOLD, (0, 0, 0), 0.665, zs, zs + 0.05, n=48, lip=0.02)
    zb = zs + 0.38
    lathe(m, BLACK_GLOSS, [(0.58, zb), (0.6, zb), (0.6, zb + 0.16), (0.58, zb + 0.16)], n=48)   # with its edges (r29c)
    box(m, GOLD, (0.0, 0.61, zb + 0.08), (0.22, 0.04, 0.17))
    box(m, BLACK_GLOSS, (0.0, 0.632, zb + 0.08), (0.12, 0.02, 0.08))
    zt = zb + 0.16
    torso = [(0.58, zt), (0.6, zt + 0.5), (0.62, zt + 0.85), (0.56, zt + 1.0), (0.4, zt + 1.08), (0.3, zt + 1.12)]
    lathe(m, coat, torso, n=48)
    # gold frogging across the chest and two rows of buttons
    for k in range(5):
        z = zt + 0.15 + k * 0.16
        rr = 0.6 + 0.02 * min(k, 3) / 3.0
        arc = [(rr * math.cos(math.radians(a)), rr * math.sin(math.radians(a)), z) for a in np.linspace(62, 118, 12)]
        tube(m, GOLD, [np.array(p) * np.array([1.0, 1.0, 1.0]) + np.array([0, 0.012, 0]) for p in arc], 0.022, n=8)
        for sx in (-1, 1):
            a = math.radians(90 - sx * 28)
            ball(m, GOLD, (rr * math.cos(a), rr * math.sin(a) + 0.02, z), 0.05, nu=12, nv=8)
    # the collar
    zc = zt + 1.12
    lathe(m, coat, [(0.3, zc), (0.31, zc + 0.16)], n=40)
    cyl_band(m, GOLD, (0, 0, 0), 0.314, zc + 0.12, zc + 0.16, n=40, lip=0.01)
    # epaulettes with fringes
    for sx in (-1, 1):
        c = np.array([0.52 * sx, 0.0, zt + 0.98])
        frustum_smooth(m, GOLD, c - np.array([0, 0, 0.03]), c + np.array([0, 0, 0.04]), 0.2, 0.17, n=24)
        for k in range(14):
            a = 2 * math.pi * k / 14
            p0 = c + np.array([0.19 * math.cos(a), 0.19 * math.sin(a), -0.02])
            frustum_smooth(m, GOLD, p0, p0 + np.array([0, 0, -0.17]), 0.018, 0.014, n=6, caps=(False, True))
    # arms: sleeves with gold cuffs, white gloves; a gold sceptre in the right hand (local +x)
    for sx in (-1, 1):
        sh = np.array([0.62 * sx, 0.0, zt + 0.88])
        el = np.array([0.72 * sx, 0.1, zt + 0.3])
        hd = np.array([0.6 * sx, 0.52, zt + 0.12])
        tube(m, coat, [sh, sh * np.array([1.02, 1, 1]) + np.array([0, 0.04, -0.3]), el], 0.17, n=20)
        tube(m, coat, [el, el + (hd - el) * 0.5, hd - unit(hd - el) * 0.12], 0.15, n=20)
        frustum_smooth(m, GOLD, hd - unit(hd - el) * 0.2, hd - unit(hd - el) * 0.1, 0.165, 0.165, n=20)
        ball(m, WHITE_PAINT, hd, 0.14, nu=16, nv=10)
        ball(m, WHITE_PAINT, hd + np.array([0.0, 0.0, 0.1]), 0.08, nu=10, nv=6)
    hx = np.array([0.6, 0.52, zt + 0.12])
    frustum_smooth(m, GOLD, hx + np.array([0, 0, -1.05]), hx + np.array([0, 0, 1.1]), 0.045, 0.045, n=12)
    ball(m, GOLD, hx + np.array([0, 0, 1.22]), 0.13, nu=18, nv=12)
    ball(m, GOLD, hx + np.array([0, 0, -1.08]), 0.06, nu=10, nv=6)
    for k in range(5):                                   # a little star crown on the sceptre's ball
        a = 2 * math.pi * k / 5
        p0 = hx + np.array([0, 0, 1.3])
        frustum_smooth(m, GOLD, p0, p0 + np.array([0.12 * math.cos(a), 0.12 * math.sin(a), 0.1]), 0.025, 0.008, n=6)
    # the head: a big painted face on local +y
    zh = zc + 0.14
    head = [(0.0, zh), (0.33, zh), (0.37, zh + 0.12), (0.38, zh + 0.45), (0.37, zh + 0.72), (0.35, zh + 0.8)]
    lathe(m, SKIN, head, n=48)
    # the jaw's line and the mouth
    arc = [(0.381 * math.cos(math.radians(a)), 0.381 * math.sin(math.radians(a)), zh + 0.24) for a in np.linspace(55, 125, 14)]
    tube(m, MOUTH, arc, 0.018, n=6)
    # beard: a fluffy white U round the jaw and a point at the chin
    lathe(m, BEARD, [(0.33, zh - 0.02), (0.39, zh - 0.02), (0.43, zh + 0.08), (0.42, zh + 0.2), (0.385, zh + 0.27),
                     (0.37, zh + 0.27)], n=40, a0=10.0, a1=170.0, ends=True)   # closed under and over, and at its ends (r29c)
    squashed_ball(m, BEARD, (0.0, 0.36, zh - 0.02), 0.2, squash=(1.0, 0.8, 1.3))
    for k in range(9):                                   # curls
        a = math.radians(20 + k * 17.5)
        ball(m, BEARD, (0.41 * math.cos(a), 0.41 * math.sin(a), zh + 0.06 + 0.06 * (k % 2)), 0.07, nu=10, nv=6)
    # moustache, nose, cheeks, eyes, brows
    for sx in (-1, 1):
        must = [(0.0, 0.385, zh + 0.3), (0.1 * sx, 0.39, zh + 0.29), (0.2 * sx, 0.36, zh + 0.31), (0.27 * sx, 0.3, zh + 0.37)]
        tube(m, BEARD, must, 0.045, n=10)
        squashed_ball(m, CHEEK, (0.2 * sx, 0.325, zh + 0.38), 0.075, squash=(1.0, 0.35, 0.8), nu=14, nv=8)
        squashed_ball(m, EYE_WHITE, (0.12 * sx, 0.355, zh + 0.5), 0.075, squash=(0.9, 0.35, 1.2), nu=14, nv=8)
        squashed_ball(m, PUPIL, (0.12 * sx, 0.38, zh + 0.495), 0.035, squash=(1.0, 0.5, 1.2), nu=10, nv=6)
        brow = [(0.05 * sx, 0.375, zh + 0.6), (0.13 * sx, 0.37, zh + 0.63), (0.21 * sx, 0.345, zh + 0.6)]
        tube(m, BEARD, brow, 0.028, n=8)
    ball(m, NOSE, (0.0, 0.405, zh + 0.39), 0.075, nu=14, nv=10)
    # white hair at the sides and the back
    lathe(m, BEARD, [(0.36, zh + 0.18), (0.385, zh + 0.18), (0.4, zh + 0.5), (0.39, zh + 0.74), (0.36, zh + 0.74)], n=40,
          a0=165.0, a1=375.0, ends=True)
    # the shako: black, a gold band, a gold star at the front, a visor, a plume
    zk = zh + 0.76
    lathe(m, BLACK_GLOSS, [(0.36, zk), (0.37, zk + 0.1), (0.42, zk + 0.78), (0.43, zk + 0.8), (0.0, zk + 0.8)], n=48)
    cyl_band(m, GOLD, (0, 0, 0), 0.372, zk + 0.02, zk + 0.12, n=48, lip=0.015)
    cyl_band(m, GOLD, (0, 0, 0), 0.432, zk + 0.72, zk + 0.8, n=48, lip=0.015)
    # (the lathe's outside is on the right of travel: walk the visor's cross-section underside first, so its top faces up)
    lathe(m, BLACK_GLOSS, [(0.36, zk - 0.02), (0.56, zk - 0.03), (0.55, zk - 0.01), (0.36, zk + 0.02)], n=24, a0=40.0, a1=140.0,
          ends=True, smooth=False)
    star = []
    for k in range(10):                                  # a five-point star, flat on the shako's front
        a = math.pi / 2 + 2 * math.pi * k / 10
        rr = 0.15 if k % 2 == 0 else 0.065
        star.append((rr * math.cos(a), rr * math.sin(a)))
    cz, cy = zk + 0.45, 0.41
    pos = [(0.0, cy + 0.02, cz)] + [(sx_, cy + 0.005, cz + sz_) for sx_, sz_ in star]
    m.add(GOLD, pos, [(0, 1, 0)] * len(pos), [(0, (k + 1) % 10 + 1, k + 1) for k in range(10)])   # faces the front (+y)
    pl = [(0.0, zk + 0.8), (0.1, zk + 0.86), (0.13, zk + 1.0), (0.11, zk + 1.2), (0.06, zk + 1.32), (0.0, zk + 1.36)]
    lathe(m, plume, pl, n=24, center=(0.0, 0.08, 0.0))
    ball(m, GOLD, (0.0, 0.08, zk + 0.82), 0.07, nu=12, nv=8)
    # the lever on the back
    beam(m, coat, (0.0, -0.36, zh + 0.3), (0.0, -0.62, zt + 0.3), (1, 0, 0), 0.12, 0.1)
    ball(m, GOLD, (0.0, -0.63, zt + 0.26), 0.07, nu=12, nv=8)
    return m


# ---------------------------------------------------------------------------------------------- giant presents
def presents_giant():
    tex = m_xmas.paper_textures()
    papers = {k: Material("xmas_paper_" + k, (1, 1, 1), rough=0.55, metal=0.25 if "gold" in k or "silver" in k else 0.0,
                          texture=v) for k, v in tex.items()}
    m = Mesh("cp_xmas_presents_giant")
    stack = [("snowflake_red", (1.6, 1.6, 1.1), 0.0, (0.0, 0.0)), ("stars_green", (1.15, 1.15, 0.85), 18.0, (0.05, -0.04)),
             ("gold_lattice", (0.75, 0.75, 0.62), -14.0, (-0.04, 0.03))]
    z = 0.0
    for key, size, yaw, (dx, dy) in stack:
        _present_big(m, papers[key], m_xmas.RIBBONS[m_xmas.PAPER_RIBBON[key]], (dx, dy, z + size[2] / 2), size, yaw)
        z += size[2] + 0.005
    for key, size, yaw, (dx, dy) in (("dots_blue", (0.55, 0.45, 0.4), 30.0, (1.2, 0.55)),
                                     ("tartan", (0.5, 0.5, 0.55), -20.0, (-0.95, 1.05))):
        _present_big(m, papers[key], m_xmas.RIBBONS[m_xmas.PAPER_RIBBON[key]], (dx, dy, size[2] / 2), size, yaw)
    return m


def _present_big(m, paper, ribbon, c, size, yaw):
    m_xmas._box_uv(m, paper, c, size, yaw, tile=0.9)
    sx, sy, sz = size
    w = min(sx, sy) * 0.14
    cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    R = np.array([[cs, -sn, 0], [sn, cs, 0], [0, 0, 1]])
    c = np.array(c)
    e = 0.008
    for along_x in (True, False):
        if along_x:
            pts = [(-sx / 2 - e, 0, -sz / 2), (-sx / 2 - e, 0, sz / 2 + e), (sx / 2 + e, 0, sz / 2 + e), (sx / 2 + e, 0, -sz / 2)]
            S = np.array([0, 1.0, 0])
        else:
            pts = [(0, -sy / 2 - e, -sz / 2), (0, -sy / 2 - e, sz / 2 + e), (0, sy / 2 + e, sz / 2 + e), (0, sy / 2 + e, -sz / 2)]
            S = np.array([1.0, 0, 0])
        P = [np.array(p) for p in pts]
        for a, b in ((P[0], P[1]), (P[1], P[2]), (P[2], P[3])):
            q = [x @ R.T + c for x in (a - S * w / 2, b - S * w / 2, b + S * w / 2, a + S * w / 2)]
            m_xmas.quad(m, ribbon, q[0], q[1], q[2], q[3], two_sided=True)
    bow(m, ribbon, c + np.array([0, 0, sz / 2 + e]), 0.16 + 0.22 * min(sx, sy), yaw=yaw + 45.0, w=w * 0.9)


# ---------------------------------------------------------------------------------------------- giant baubles
CORD = 6.0


def bauble(color):
    m = Mesh("cp_xmas_bauble_giant_" + color)
    r = 0.8
    c = np.array([0.0, 0.0, -CORD - 0.25 - r])
    ball(m, BAUBLES[color], c, r, nu=40, nv=24)
    frustum_smooth(m, GOLD, c + np.array([0, 0, r - 0.06]), c + np.array([0, 0, r + 0.16]), 0.2, 0.17, n=28)
    for k in range(12):                                  # the cap's crown of points
        a = 2 * math.pi * k / 12
        p0 = c + np.array([0.17 * math.cos(a), 0.17 * math.sin(a), r + 0.16])
        frustum_smooth(m, GOLD, p0, p0 + np.array([0, 0, 0.05]), 0.03, 0.005, n=6, caps=(False, True))
    loop = [c + np.array([0.09 * math.sin(a), 0.0, r + 0.16 + 0.09 * (1 - math.cos(a))]) for a in np.linspace(0, 2 * math.pi, 20)]
    tube(m, GOLD, loop, 0.018, n=8)
    frustum_smooth(m, GOLD, c + np.array([0, 0, r + 0.33]), np.array([0, 0, 0.0]), 0.012, 0.012, n=8)
    # a gold band and a glittering ring of studs round its middle
    cyl_band(m, GOLD, (0.0, 0.0, 0.0), r * 1.002, c[2] - 0.05, c[2] + 0.05, n=64, lip=0.01)
    for k in range(24):
        a = 2 * math.pi * k / 24
        ball(m, m_xmas.CHAMP_BAUBLE, c + np.array([r * 1.01 * math.cos(a), r * 1.01 * math.sin(a), 0.12]), 0.03, nu=8, nv=6)
    return m


def build_all():
    out = {"cp_xmas_cane_giant": cane(), "cp_xmas_nutcracker_red": nutcracker("red"),
           "cp_xmas_nutcracker_blue": nutcracker("blue"), "cp_xmas_presents_giant": presents_giant()}
    for c in ("red", "gold", "green"):
        out["cp_xmas_bauble_giant_" + c] = bauble(c)
    return out


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    models = build_all()
    for key, mm in models.items():
        parts = {k: v[4] for k, v in mm.parts.items()}
        assert all(n < 65535 for n in parts.values()), (key, parts)
        v, t = mm.counts()
        b = mm.bounds()
        print("%-28s verts %6d tris %6d  bounds %s" % (key, v, t, [[round(x, 2) for x in bb] for bb in b]))
        mm.write_glb(os.path.join(outdir, key + ".glb"))
    if prev:
        from preview29 import render
        render([(models["cp_xmas_nutcracker_red"], (0, 0, 0), 0), (models["cp_xmas_nutcracker_blue"], (2.6, 0.4, 0), -12),
                (models["cp_xmas_cane_giant"], (-2.2, 0.8, 0), 200), (models["cp_xmas_presents_giant"], (4.6, 1.5, 0), 0)],
               os.path.join(prev, "xmas2_front.png"), eye=(1.0, 9.5, 2.9), target=(1.0, 0.0, 2.6), fov=50)
        render([(models["cp_xmas_nutcracker_red"], (0, 0, 0), 0)], os.path.join(prev, "xmas2_face.png"),
               eye=(0.9, 2.6, 4.6), target=(0.0, 0.0, 4.25), fov=40)
        render([(models["cp_xmas_bauble_giant_red"], (0, 0, 8.0), 0), (models["cp_xmas_bauble_giant_gold"], (2.2, 0, 8.6), 0),
                (models["cp_xmas_bauble_giant_green"], (-2.2, 0, 7.6), 0)], os.path.join(prev, "xmas2_baubles.png"),
               eye=(0, 7.5, 1.5), target=(0, 0, 1.2), fov=50)
