"""m_xmas (r29): the Sky Deck's Christmas tree, its presents and dais, and the red train that runs round it.

  python3 m_xmas.py <out dir> [--preview <png dir>]

The owner (2026-11-27): "add a super high detailed tall large christmas tree with lights and presents underneath and a
working moving red train going around it". The tree stands on the Sky Deck's east floor (build29_xmas.py) on a round,
snowy dais; every model's origin is the dais's centre on the deck's floor (z 0 = the floor), pivot "original".

The tree (an 18 m Nordmann fir): a tapering trunk; 45 whorls of branches (14 a whorl at the foot, 5 at the top, a
golden angle between whorls), each branch a drooping, serrated spray with side shoots and a fresh light-green tip, a
darker under-layer and a dark core cone (no see-through gaps); 4 meshes by height (the importer takes 65,535 vertices
in a part). On it: red, gold and champagne baubles hanging from the branches' tips on gold hooks, glass baubles, a gold
ribbon garland in swags and a champagne bead garland, eight strands of lights (four warm white -- always on, part of the
world -- and four coloured: red, green, blue, gold, which the games switch in patterns: client/xmas.lua), and a double
gold star on top. Under it: a red velvet skirt with a white fur trim and 44 presents (eight wrapping papers -- printed
textures -- satin ribbons and bows), on a snowy dais (r 7.4, 0.30 high, lacquered red side with gold lines) with a brass
fence round it, a toy station and a snowy tunnel on the track, lanterns and candy canes.

The train (props each game moves on the server's clock): a red 4-4-0 locomotive with a gold-banded boiler, a tender, a
gondola full of presents, a coach with lit windows and a caboose; each car's origin is its middle on the rails (z 0 =
the rail tops), its front +x. The track: two rails (0.36 m apart) on ties, r 6.0 about the dais's centre.
Deterministic: every random choice comes from a fixed seed.
"""
import io
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, frustum_smooth  # noqa: E402
from kit29 import annulus, ball, beam, cyl_band, lathe, quad, tube, unit  # noqa: E402

# ---------------------------------------------------------------------------------------------- dimensions
DAIS_R, DAIS_H = 7.4, 0.30          # the dais: its radius and the snow's level (the deck's floor is 0)
TRACK_R, GAUGE = 6.0, 0.36          # the track's middle line and the rails' spacing
RAIL_TOP = DAIS_H + 0.11            # the rails' tops (the train's z 0)
TREE_Z = DAIS_H                     # the tree stands on the dais
H = 18.0                            # the tree's height over the dais
Z_LOW = 1.05                        # its lowest whorl
RB = 4.85                           # the branches' reach at the lowest whorl
STAR_Z = H + 0.72                   # the star's middle (over the dais's top)

# ---------------------------------------------------------------------------------------------- materials
BARK = Material("xmas_bark", (0.16, 0.10, 0.06), rough=0.95)
FIR_DARK = Material("xmas_fir_dark", (0.018, 0.065, 0.035), rough=0.9, double=True)
FIR_MID = Material("xmas_fir_mid", (0.035, 0.125, 0.06), rough=0.85, double=True)
FIR_TIP = Material("xmas_fir_tip", (0.075, 0.21, 0.085), rough=0.8, double=True)
CORE = Material("xmas_fir_core", (0.012, 0.045, 0.025), rough=1.0)
RED_BAUBLE = Material("xmas_bauble_red", (0.62, 0.015, 0.025), rough=0.14, metal=0.55)
GOLD_BAUBLE = Material("xmas_bauble_gold", (1.0, 0.72, 0.28), rough=0.2, metal=1.0)
CHAMP_BAUBLE = Material("xmas_bauble_champagne", (0.93, 0.82, 0.62), rough=0.18, metal=0.95)
GLASS_BAUBLE = Material("xmas_bauble_glass", (0.85, 0.92, 1.0), rough=0.02)
GOLD = Material("xmas_gold", (1.0, 0.76, 0.33), rough=0.25, metal=1.0)
RIBBON_GOLD = Material("xmas_ribbon_gold", (1.0, 0.74, 0.30), rough=0.35, metal=0.85, double=True)
BEADS = Material("xmas_beads", (0.95, 0.88, 0.70), rough=0.22, metal=0.8)
BULB = {"warm": Material("xmas_bulb_warm", (1.0, 0.8, 0.5), rough=0.3, emissive=(1.0, 0.70, 0.36)),
        "red": Material("xmas_bulb_red", (1.0, 0.12, 0.1), rough=0.3, emissive=(1.0, 0.07, 0.05)),
        "green": Material("xmas_bulb_green", (0.2, 1.0, 0.3), rough=0.3, emissive=(0.12, 1.0, 0.22)),
        "blue": Material("xmas_bulb_blue", (0.25, 0.5, 1.0), rough=0.3, emissive=(0.16, 0.38, 1.0)),
        "gold": Material("xmas_bulb_gold", (1.0, 0.68, 0.2), rough=0.3, emissive=(1.0, 0.58, 0.10))}
STAR_GLOW = Material("xmas_star_glow", (1.0, 0.82, 0.45), rough=0.3, metal=0.5, emissive=(1.0, 0.74, 0.32))
STAR_CORE = Material("xmas_star_core", (1.0, 0.97, 0.9), rough=0.3, emissive=(1.0, 0.95, 0.85))
VELVET = Material("xmas_velvet_red", (0.33, 0.012, 0.022), rough=0.92)
FUR = Material("xmas_fur_white", (0.92, 0.92, 0.9), rough=1.0)
SNOW = Material("xmas_snow", (0.92, 0.94, 0.98), rough=0.9)
LACQUER = Material("xmas_lacquer_red", (0.42, 0.015, 0.02), rough=0.18, metal=0.25)
BRASS = Material("xmas_brass", (0.95, 0.72, 0.36), rough=0.22, metal=1.0)
STEEL = Material("xmas_rail_steel", (0.62, 0.63, 0.66), rough=0.3, metal=1.0)
TIE = Material("xmas_tie_wood", (0.18, 0.11, 0.07), rough=0.9)
LANTERN_GLOW = Material("xmas_lantern_glow", (1.0, 0.8, 0.45), rough=0.4, emissive=(1.0, 0.66, 0.30))
BLACK = Material("xmas_black", (0.02, 0.02, 0.025), rough=0.4, metal=0.4)
TRAIN_RED = Material("xmas_train_red", (0.64, 0.02, 0.025), rough=0.16, metal=0.3)
TRAIN_GREEN = Material("xmas_train_green", (0.02, 0.22, 0.08), rough=0.2, metal=0.3)
CREAM = Material("xmas_cream", (0.93, 0.87, 0.72), rough=0.4)
WINDOW = Material("xmas_window_lit", (1.0, 0.84, 0.55), rough=0.2, emissive=(1.0, 0.72, 0.38))
LAMP = Material("xmas_lamp", (1.0, 0.95, 0.8), rough=0.2, emissive=(1.0, 0.9, 0.7))
TAIL_LAMP = Material("xmas_tail_lamp", (1.0, 0.1, 0.05), rough=0.3, emissive=(1.0, 0.06, 0.03))
SILVER = Material("xmas_silver", (0.85, 0.86, 0.9), rough=0.2, metal=1.0)
COAL = Material("xmas_coal", (0.03, 0.03, 0.035), rough=0.7, metal=0.2)
ROOF_GREY = Material("xmas_roof_grey", (0.18, 0.2, 0.22), rough=0.6)
STONE = Material("xmas_stone", (0.45, 0.43, 0.42), rough=0.9)
WOOD_RED = Material("xmas_wood_red", (0.5, 0.05, 0.04), rough=0.6)


def env(z):
    """The tree's outline: the branches' reach at height z over the dais."""
    f = max(0.0, (H - z) / (H - Z_LOW))
    return RB * f ** 0.93 + 0.10 * f


def trunk_r(z):
    return 0.40 + (0.05 - 0.40) * min(1.0, max(0.0, z / (H - 0.2)))


# ---------------------------------------------------------------------------------------------- a spray of needles
def spray(mesh, mat, path, width_fn, up_hint, serr=0.62, droop=0.24, seg_len=0.085):
    """A serrated, V-folded spray along path(t) (t 0..1, points in the tree's frame): its width width_fn(t); the edges
    alternate between the needles' tips (full width, pushed forward) and the notches (serr of it); the sides droop by
    droop x half the width. Returns the tip point."""
    p0, p1 = np.array(path(0.0)), np.array(path(1.0))
    L = np.linalg.norm(p1 - p0) + 1e-9
    n = max(3, int(math.ceil(L / seg_len)))
    pos, tris = [], []
    up_hint = np.array(up_hint, dtype=np.float64)
    for i in range(n + 1):
        t = i / n
        P = np.array(path(t))
        T = np.array(path(min(1.0, t + 0.5 / n))) - np.array(path(max(0.0, t - 0.5 / n)))
        T = unit(T)
        S = unit(np.cross(up_hint, T))
        if np.linalg.norm(S) < 1e-6:
            S = unit(np.cross(np.array([1.0, 0, 0]), T))
        N = unit(np.cross(T, S))
        w = width_fn(t) / 2.0
        tooth = (i % 2 == 0)
        we = w if tooth else w * serr
        fwd = T * (0.35 * L / n if tooth else 0.0)
        left = P + S * we - N * droop * we + fwd
        right = P - S * we - N * droop * we + fwd
        pos += [left, P + N * 0.012, right]
    for i in range(n):
        a = 3 * i
        b = 3 * (i + 1)
        tris += [(a, b, a + 1), (a + 1, b, b + 1), (a + 1, b + 1, a + 2), (a + 2, b + 1, b + 2)]
    mesh.add_smooth(mat, pos, tris)
    return np.array(path(1.0))


def branch(meshes, z0, az, L, rng, tips):
    """One branch from the trunk at height z0 and azimuth az (rad), reaching L out: a main spray (mid green), side
    shoots (mid and light green), a fresh tip (light green) and a dark under-layer. Appends the tips ornaments may hang
    from to `tips` (point, size, outward)."""
    d = np.array([math.cos(az), math.sin(az), 0.0])
    sd = np.array([-math.sin(az), math.cos(az), 0.0])
    r0 = trunk_r(z0) * 0.9
    lift = rng.uniform(0.06, 0.14)
    sag = rng.uniform(0.20, 0.30)
    curl = rng.uniform(0.06, 0.12)
    wob = rng.uniform(-0.04, 0.04)

    def path(t):
        r = r0 + L * t
        z = z0 + L * (lift * t - sag * t * t + curl * t ** 3)
        return d * r + sd * (wob * L * t * t) + np.array([0, 0, z])

    W0 = min(0.52, 0.11 + 0.095 * L)
    up = np.array([0, 0, 1.0])
    tip = spray(meshes["mid"], FIR_MID, path, lambda t: W0 * (0.30 + 0.70 * math.sin(math.pi * min(1.0, 0.12 + t)) ** 0.6), up)
    # the dark under-layer: wider, no teeth, a little under the spray
    spray(meshes["dark"], FIR_DARK, lambda t: path(0.04 + 0.78 * t) - np.array([0, 0, 0.05 + 0.02 * L]),
          lambda t: 1.35 * W0 * (0.4 + 0.6 * math.sin(math.pi * t)), up, serr=1.0, droop=0.32, seg_len=0.22)
    # side shoots, alternating, angled 38..48 deg forward, shorter towards the tip
    k = 0
    ts = 0.20 + rng.uniform(0.0, 0.05)
    while ts < 0.90:
        side = 1.0 if k % 2 == 0 else -1.0
        P = path(ts)
        T = unit(np.array(path(min(1.0, ts + 0.02))) - np.array(path(ts - 0.02)))
        S = unit(np.cross(up, T))
        ang = math.radians(rng.uniform(38.0, 48.0))
        dirv = unit(T * math.cos(ang) + S * side * math.sin(ang) + np.array([0, 0, rng.uniform(-0.05, 0.08)]))
        Ls = 0.42 * L * (1.0 - ts) ** 0.55 + 0.10
        Ws = 0.08 + 0.085 * Ls
        sg = rng.uniform(0.10, 0.22)
        start = np.array(P) + S * side * 0.02

        def spath(t, start=start, dirv=dirv, Ls=Ls, sg=sg):
            return start + dirv * Ls * t - np.array([0, 0, sg * Ls * t * t])

        mat_key = "tip" if ts > 0.62 or (k % 3 == 2) else "mid"
        stip = spray(meshes[mat_key], FIR_TIP if mat_key == "tip" else FIR_MID, spath,
                     lambda t, Ws=Ws: Ws * (0.35 + 0.65 * math.sin(math.pi * min(1.0, 0.15 + t)) ** 0.6), up,
                     seg_len=0.075)
        if Ls > 0.45:
            tips.append((stip, Ls, unit(np.array([stip[0], stip[1], 0.0]))))
        ts += rng.uniform(0.085, 0.12)
        k += 1
    # the fresh tip, light green, carrying on
    Tt = unit(np.array(path(1.0)) - np.array(path(0.96)))
    Lt = 0.10 + 0.11 * math.sqrt(L)

    def tpath(t, tip=tip, Tt=Tt, Lt=Lt):
        return tip + Tt * Lt * t + np.array([0, 0, 0.25 * Lt * t * t])

    spray(meshes["tip"], FIR_TIP, tpath, lambda t: (0.07 + 0.04 * L) * (0.5 + 0.5 * math.sin(math.pi * min(1.0, t + 0.2))), up,
          seg_len=0.06)
    tips.append((np.array(path(0.86)), L, d))


def tree_sections():
    """The tree in four meshes by height (each with its dark, mid and light parts) and the list of branch tips."""
    rng = np.random.default_rng(2911)
    cuts = (0.0, 4.6, 9.0, 13.2, H + 1.0)
    secs = []
    for i in range(4):
        secs.append({"mesh": Mesh("cp_xmas_tree_%d" % (i + 1))})
    tips = []
    z = Z_LOW
    whorl = 0
    golden = math.radians(137.508)
    az0 = 0.0
    while z < H - 0.42:
        si = max(i for i in range(4) if z >= cuts[i])
        m = secs[si]["mesh"]
        meshes = {"dark": m, "mid": m, "tip": m}
        R = env(z)
        nb = max(4, int(round(4.6 + 9.4 * (R / RB) ** 0.9)))
        tier = 0.90 if whorl % 2 else 1.0                      # the tiers show: every other whorl a little shorter
        for b in range(nb):
            az = az0 + 2 * math.pi * b / nb + rng.uniform(-0.18, 0.18)
            reach = rng.uniform(0.80, 1.0) if rng.uniform() < 0.8 else rng.uniform(1.0, 1.10)
            L = max(0.25, R * tier * reach - trunk_r(z) * 0.9)
            branch(meshes, z + rng.uniform(-0.06, 0.06), az, L, rng, tips)
        az0 += golden
        whorl += 1
        z += 0.50 - 0.22 * (z / H)
    # the very top: a leader shoot and a few upturned sprays round it
    m = secs[3]["mesh"]
    spray(m, FIR_TIP, lambda t: np.array([0.0, 0.0, H - 0.6 + 0.62 * t]), lambda t: 0.16 * (1 - 0.7 * t),
          np.array([1.0, 0, 0]), seg_len=0.05)
    for b in range(5):
        az = 2 * math.pi * b / 5 + 0.3
        d = np.array([math.cos(az), math.sin(az), 0.0])
        spray(m, FIR_TIP, lambda t, d=d: np.array([0, 0, H - 0.55]) + d * 0.32 * t + np.array([0, 0, 0.30 * t]),
              lambda t: 0.10 * (1 - 0.5 * t), np.array([0, 0, 1.0]), seg_len=0.05)
    # the trunk and the dark core (so no gap shows the deck behind)
    frustum_smooth(secs[0]["mesh"], BARK, (0, 0, -0.05), (0, 0, cuts[1]), 0.40, trunk_r(cuts[1]), n=14, caps=(False, False))
    frustum_smooth(secs[1]["mesh"], BARK, (0, 0, cuts[1]), (0, 0, H - 0.2), trunk_r(cuts[1]), 0.05, n=12, caps=(False, True))
    prof = [(0.36 * env(zz), zz) for zz in np.linspace(Z_LOW - 0.35, H - 1.6, 24)]
    lathe(secs[1]["mesh"], CORE, prof, n=28)
    return [s["mesh"] for s in secs], tips


# ---------------------------------------------------------------------------------------------- the dressing
def ornaments(tips):
    """Baubles on gold hooks under the branches' tips: red, gold, champagne, now and then glass; bigger lower down."""
    rng = np.random.default_rng(2912)
    m = Mesh("cp_xmas_ornaments")
    cols = [RED_BAUBLE, GOLD_BAUBLE, CHAMP_BAUBLE, RED_BAUBLE, GOLD_BAUBLE, CHAMP_BAUBLE, GLASS_BAUBLE]
    placed = []
    order = rng.permutation(len(tips))
    n_by = {}
    for idx in order:
        P, L, out = tips[idx]
        z = P[2]
        if z < 1.2 or z > H - 0.9:
            continue
        rr = math.hypot(P[0], P[1])
        if rr < 0.74 * env(z):
            continue
        r = 0.085 + 0.11 * (1.0 - z / H) + rng.uniform(-0.015, 0.02)
        c = np.array([P[0], P[1], z - 0.06 - r]) + out * 0.04
        if any(np.linalg.norm(c - q) < (r + rq) * 1.9 for q, rq in placed[-60:]):
            continue
        mat = cols[int(rng.integers(0, len(cols)))]
        ball(m, mat, c, r, nu=12, nv=8)
        # the cap and the hook
        frustum_smooth(m, GOLD, c + np.array([0, 0, r * 0.9]), c + np.array([0, 0, r * 0.9 + 0.035]), 0.022 + 0.1 * r * 0.25,
                       0.02 + 0.1 * r * 0.25, n=6, caps=(False, True))
        tube(m, GOLD, [c + np.array([0, 0, r * 0.9 + 0.035]), np.array([P[0], P[1], z - 0.02])], 0.004, n=4)
        placed.append((c, r))
        n_by[mat.name] = n_by.get(mat.name, 0) + 1
    return m, n_by


def garlands():
    """A gold ribbon in swags round the tree (5.5 turns) and a champagne bead garland (4.5 turns), on its outline."""
    m = Mesh("cp_xmas_garland")
    rng = np.random.default_rng(2913)
    # the ribbon: points every 0.12 m along a helix, sagging between hold points every 55 deg
    turns, z0, z1 = 5.5, 1.6, H - 1.6
    pts = []
    n = 1400
    for i in range(n + 1):
        u = i / n
        th = 2 * math.pi * turns * u + 0.4
        z = z0 + (z1 - z0) * u
        hold = (math.degrees(th) % 55.0) / 55.0
        r = env(z) * 0.96 + 0.10
        zz = z - 0.30 * math.sin(math.pi * hold) * (1.0 - 0.6 * u)
        pts.append(np.array([r * math.cos(th), r * math.sin(th), zz]))
    # the ribbon's strip: across it the outline's slope (it lies on the tree), 0.20 m wide, a gentle twist
    pos, tris = [], []
    for i, P in enumerate(pts):
        T = unit(pts[min(i + 1, n)] - pts[max(i - 1, 0)])
        out = unit(np.array([P[0], P[1], 0.0]))
        S = unit(np.cross(T, out))
        tw = 0.25 * math.sin(i * 0.11)
        S = unit(S * math.cos(tw) + out * math.sin(tw))
        pos += [P + S * 0.10, P - S * 0.10]
    for i in range(n):
        a, b = 2 * i, 2 * (i + 1)
        tris += [(a, b, b + 1), (a, b + 1, a + 1)]
    m.add_smooth(RIBBON_GOLD, pos, tris)
    # the beads: a tube with a bead every 0.09 m (a bulge), 4.5 turns, opposite phase
    turns2, z0b, z1b = 4.5, 2.2, H - 2.6
    bp = []
    n2 = 1100
    for i in range(n2 + 1):
        u = i / n2
        th = 2 * math.pi * turns2 * u + 3.3
        z = z0b + (z1b - z0b) * u
        hold = (math.degrees(th) % 40.0) / 40.0
        r = env(z) * 0.97 + 0.08
        zz = z - 0.22 * math.sin(math.pi * hold)
        bp.append(np.array([r * math.cos(th), r * math.sin(th), zz]))
    # resample every 0.045 m and bulge every other ring
    res = [bp[0]]
    acc = 0.0
    for i in range(1, len(bp)):
        seg = np.linalg.norm(bp[i] - bp[i - 1])
        acc += seg
        while acc >= 0.045:
            acc -= 0.045
            t = 1.0 - acc / max(seg, 1e-9)
            res.append(bp[i - 1] + (bp[i] - bp[i - 1]) * t)
    pos2, nrm2, tris2 = [], [], []
    ns = 6
    for i, P in enumerate(res):
        T = unit(res[min(i + 1, len(res) - 1)] - res[max(i - 1, 0)])
        a = np.array([0, 0, 1.0]) if abs(T[2]) < 0.9 else np.array([1.0, 0, 0])
        u_ = unit(np.cross(T, a))
        v_ = np.cross(T, u_)
        rr = 0.028 if i % 2 == 0 else 0.010
        for k in range(ns):
            ang = 2 * math.pi * k / ns
            dvec = math.cos(ang) * u_ + math.sin(ang) * v_
            pos2.append(P + rr * dvec)
            nrm2.append(dvec)
    for i in range(len(res) - 1):
        for k in range(ns):
            k2 = (k + 1) % ns
            a0, a1, b0, b1 = i * ns + k, i * ns + k2, (i + 1) * ns + k, (i + 1) * ns + k2
            tris2 += [(a0, b0, b1), (a0, b1, a1)]
    m.add(BEADS, pos2, nrm2, tris2)
    return m


def bulbs():
    """Eight strands of lights on helices round the tree (7 turns each, a bulb every 0.42 m, sagging swags): strands
    0, 2, 4, 6 warm white (always lit, the world's), 1 red, 3 green, 5 blue, 7 gold (switched by the games)."""
    groups = {"warm": Mesh("cp_xmas_bulbs_warm"), "red": Mesh("cp_xmas_bulbs_red"), "green": Mesh("cp_xmas_bulbs_green"),
              "blue": Mesh("cp_xmas_bulbs_blue"), "gold": Mesh("cp_xmas_bulbs_gold")}
    kinds = ["warm", "red", "warm", "green", "warm", "blue", "warm", "gold"]
    counts = {k: 0 for k in groups}
    for s in range(8):
        kind = kinds[s]
        m = groups[kind]
        turns = 7.0
        z0, z1 = 1.3, H - 0.9
        prev = None
        acc = 0.0
        n = 2600
        for i in range(n + 1):
            u = i / n
            th = 2 * math.pi * turns * u + s * (2 * math.pi / 8)
            z = z0 + (z1 - z0) * u
            hold = (math.degrees(th) % 50.0) / 50.0
            r = env(z) * 0.95 + 0.07
            P = np.array([r * math.cos(th), r * math.sin(th), z - 0.16 * math.sin(math.pi * hold)])
            if prev is not None:
                acc += np.linalg.norm(P - prev)
            prev = P
            if i == 0 or acc >= 0.42:
                acc = 0.0
                rb = 0.042 + 0.012 * (1.0 - u)
                ball(m, BULB[kind], P, rb, nu=7, nv=5)
                counts[kind] += 1
    return groups, counts


def star():
    """Two gold five-pointed stars crossed at 90 deg, glowing, round a bright core, on a gold spike."""
    m = Mesh("cp_xmas_star")
    c = np.array([0.0, 0.0, STAR_Z])
    for rot in (0.0, 90.0):
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        across = np.array([ca, sa, 0.0])          # the star's plane: across and up
        normal = np.array([-sa, ca, 0.0])
        Ro, Ri, depth = 0.88, 0.37, 0.20
        rim = []
        for k in range(10):
            ang = math.pi / 2 + k * math.pi / 5
            r = Ro if k % 2 == 0 else Ri
            rim.append(c + across * (r * math.cos(ang)) + np.array([0, 0, r * math.sin(ang)]))
        for side in (1.0, -1.0):
            apex = c + normal * depth * side
            for k in range(10):
                a, b = rim[k], rim[(k + 1) % 10]
                if side > 0:
                    m.add_flat(STAR_GLOW, [apex, a, b], [(0, 1, 2)])
                else:
                    m.add_flat(STAR_GLOW, [apex, b, a], [(0, 1, 2)])
        # a gold edge round the star
        for k in range(10):
            beam(m, GOLD, rim[k], rim[(k + 1) % 10], normal, 0.035, 0.05, caps=False)
    ball(m, STAR_CORE, c, 0.16, nu=14, nv=10)
    frustum_smooth(m, GOLD, (0, 0, H - 0.55), (0, 0, STAR_Z - 0.75), 0.05, 0.025, n=10)
    return m


def skirt():
    """A red velvet skirt (r 3.2, its hem in soft folds) with a white fur trim and gold snowflakes."""
    m = Mesh("cp_xmas_skirt")
    n, nr = 96, 10
    pos, tris = [], []
    for i in range(n):
        th = 2 * math.pi * i / n
        for j in range(nr + 1):
            r = 0.45 + (3.2 - 0.45) * j / nr
            fold = 0.035 * math.sin(9 * th) * (j / nr) ** 2 + 0.02 * math.sin(23 * th + 1.0) * (j / nr) ** 3
            pos.append((r * math.cos(th), r * math.sin(th), DAIS_H + 0.03 + 0.05 * (1 - j / nr) + fold))
    for i in range(n):
        i2 = (i + 1) % n
        for j in range(nr):
            a, b, c, d = i * (nr + 1) + j, i2 * (nr + 1) + j, i2 * (nr + 1) + j + 1, i * (nr + 1) + j + 1
            tris += [(a, c, b), (a, d, c)]
    m.add_smooth(VELVET, pos, tris)
    trim = [np.array([3.2 * math.cos(2 * math.pi * k / 160), 3.2 * math.sin(2 * math.pi * k / 160),
                      DAIS_H + 0.06 + 0.035 * math.sin(9 * 2 * math.pi * k / 160)]) for k in range(160)]
    tube(m, FUR, trim, 0.075, n=8, closed=True)
    for k in range(8):                       # gold snowflakes on the velvet
        th = 2 * math.pi * k / 8 + 0.2
        cc = np.array([2.2 * math.cos(th), 2.2 * math.sin(th), DAIS_H + 0.10])
        for a in range(3):
            ang = th + a * math.pi / 3
            dv = np.array([math.cos(ang), math.sin(ang), 0.0])
            beam(m, GOLD, cc - dv * 0.28, cc + dv * 0.28, (0, 0, 1), 0.035, 0.012, caps=True)
            for sgn in (-1, 1):
                for f in (0.16, -0.16):
                    p0 = cc + dv * f
                    dv2 = np.array([math.cos(ang + sgn * 0.8), math.sin(ang + sgn * 0.8), 0.0]) * (1 if f > 0 else -1)
                    beam(m, GOLD, p0, p0 + dv2 * 0.09, (0, 0, 1), 0.025, 0.012, caps=True)
    return m


# ---------------------------------------------------------------------------------------------- presents
def _png(img):
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


def paper_textures():
    """Eight wrapping papers (256 px for 0.5 m): name -> PNG bytes."""
    S = 256
    out = {}
    img = Image.new("RGB", (S, S), (150, 8, 18))           # red, white snowflakes
    d = ImageDraw.Draw(img)
    for (x, y) in ((64, 64), (192, 192), (192, 64), (64, 192), (128, 128), (0, 128), (128, 0)):
        for a in range(6):
            ang = a * math.pi / 3
            d.line([(x, y), (x + 26 * math.cos(ang), y + 26 * math.sin(ang))], fill=(245, 245, 245), width=4)
            for f in (0.55,):
                px, py = x + 26 * f * math.cos(ang), y + 26 * f * math.sin(ang)
                for s2 in (-1, 1):
                    d.line([(px, py), (px + 9 * math.cos(ang + s2 * 0.9), py + 9 * math.sin(ang + s2 * 0.9))], fill=(245, 245, 245), width=3)
    out["snowflake_red"] = img
    img = Image.new("RGB", (S, S), (10, 75, 32))             # green, gold stars
    d = ImageDraw.Draw(img)
    for (x, y, r) in ((50, 50, 20), (180, 90, 16), (110, 180, 22), (220, 220, 14), (20, 200, 12), (150, 20, 12)):
        pts = []
        for k in range(10):
            ang = -math.pi / 2 + k * math.pi / 5
            rr = r if k % 2 == 0 else r * 0.42
            pts.append((x + rr * math.cos(ang), y + rr * math.sin(ang)))
        d.polygon(pts, fill=(235, 185, 70))
    out["stars_green"] = img
    img = Image.new("RGB", (S, S), (22, 45, 150))            # blue, silver polka dots
    d = ImageDraw.Draw(img)
    for i in range(4):
        for j in range(4):
            x, y = 32 + 64 * i + (32 if j % 2 else 0), 32 + 64 * j
            d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=(215, 220, 230))
    out["dots_blue"] = img
    img = Image.new("RGB", (S, S), (245, 242, 236))          # white, red candy stripes
    d = ImageDraw.Draw(img)
    for k in range(-S, 2 * S, 64):
        d.polygon([(k, 0), (k + 32, 0), (k + 32 - S, S), (k - S, S)], fill=(190, 12, 26))
    out["stripes_white"] = img
    img = Image.new("RGB", (S, S), (130, 10, 20))            # tartan
    d = ImageDraw.Draw(img)
    for k in range(0, S, 64):
        d.rectangle([k + 10, 0, k + 30, S], fill=(20, 70, 35))
        d.rectangle([0, k + 10, S, k + 30], fill=(20, 70, 35))
        d.rectangle([k + 44, 0, k + 47, S], fill=(230, 190, 80))
        d.rectangle([0, k + 44, S, k + 47], fill=(230, 190, 80))
    out["tartan"] = img
    img = Image.new("RGB", (S, S), (70, 18, 95))             # violet, gold dots
    d = ImageDraw.Draw(img)
    for i in range(8):
        for j in range(8):
            x, y = 16 + 32 * i, 16 + 32 * j + (16 if i % 2 else 0)
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(230, 180, 70))
    out["dots_violet"] = img
    img = Image.new("RGB", (S, S), (200, 160, 70))           # gold with a fine lattice
    d = ImageDraw.Draw(img)
    for k in range(0, S, 32):
        d.line([(k, 0), (k, S)], fill=(235, 200, 110), width=2)
        d.line([(0, k), (S, k)], fill=(235, 200, 110), width=2)
    out["gold_lattice"] = img
    img = Image.new("RGB", (S, S), (205, 208, 214))          # silver with white snowflakes
    d = ImageDraw.Draw(img)
    for (x, y) in ((40, 40), (170, 70), (90, 170), (220, 200)):
        for a in range(6):
            ang = a * math.pi / 3
            d.line([(x, y), (x + 20 * math.cos(ang), y + 20 * math.sin(ang))], fill=(250, 250, 252), width=3)
    out["snowflake_silver"] = img
    return {k: _png(v) for k, v in out.items()}


def _box_uv(mesh, mat, c, size, yaw, tile=0.5):
    """A box with every face's UVs in metres / tile (the paper's pattern the same size on every face)."""
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    R = np.array([[cs, -sn, 0], [sn, cs, 0], [0, 0, 1]])
    c = np.array(c)
    faces = [  # (normal, u axis, v axis, half sizes)
        ((0, 0, 1), (1, 0, 0), (0, 1, 0), hx, hy, hz), ((0, 0, -1), (1, 0, 0), (0, -1, 0), hx, hy, hz),
        ((1, 0, 0), (0, 1, 0), (0, 0, 1), hy, hz, hx), ((-1, 0, 0), (0, -1, 0), (0, 0, 1), hy, hz, hx),
        ((0, 1, 0), (-1, 0, 0), (0, 0, 1), hx, hz, hy), ((0, -1, 0), (1, 0, 0), (0, 0, 1), hx, hz, hy)]
    for nrm, ua, va, hu, hv, hn in faces:
        n_, u_, v_ = np.array(nrm, float), np.array(ua, float), np.array(va, float)
        ctr = n_ * hn
        pts = [ctr - u_ * hu - v_ * hv, ctr + u_ * hu - v_ * hv, ctr + u_ * hu + v_ * hv, ctr - u_ * hu + v_ * hv]
        pts = [p @ R.T + c for p in pts]
        uv = [(0, 0), (2 * hu / tile, 0), (2 * hu / tile, 2 * hv / tile), (0, 2 * hv / tile)]
        mesh.add(mat, pts, [n_ @ R.T] * 4, [(0, 1, 2), (0, 2, 3)], uv=uv)


RIBBONS = {"gold": Material("xmas_satin_gold", (1.0, 0.78, 0.36), rough=0.3, metal=0.8, double=True),
           "red": Material("xmas_satin_red", (0.7, 0.03, 0.05), rough=0.3, metal=0.2, double=True),
           "silver": Material("xmas_satin_silver", (0.86, 0.88, 0.92), rough=0.25, metal=0.8, double=True),
           "white": Material("xmas_satin_white", (0.95, 0.95, 0.94), rough=0.35, double=True),
           "green": Material("xmas_satin_green", (0.05, 0.4, 0.15), rough=0.3, metal=0.2, double=True)}
PAPER_RIBBON = {"snowflake_red": "gold", "stars_green": "red", "dots_blue": "silver", "stripes_white": "green",
                "tartan": "gold", "dots_violet": "gold", "gold_lattice": "red", "snowflake_silver": "red"}


def present(mesh, paper_mat, ribbon_mat, c, size, yaw, bow=True, rng=None):
    """A wrapped box: the paper, two satin ribbons round it, a bow on top (two loops, two tails, a knot)."""
    _box_uv(mesh, paper_mat, c, size, yaw)
    sx, sy, sz = size
    cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    R = np.array([[cs, -sn, 0], [sn, cs, 0], [0, 0, 1]])
    c = np.array(c)
    w = min(sx, sy) * 0.12 + 0.02
    e = 0.006
    for along_x in (True, False):
        # a band round the box over its top and down two sides
        if along_x:
            pts = [(-sx / 2 - e, 0, -sz / 2), (-sx / 2 - e, 0, sz / 2 + e), (sx / 2 + e, 0, sz / 2 + e), (sx / 2 + e, 0, -sz / 2)]
            S = np.array([0, 1.0, 0])
        else:
            pts = [(0, -sy / 2 - e, -sz / 2), (0, -sy / 2 - e, sz / 2 + e), (0, sy / 2 + e, sz / 2 + e), (0, sy / 2 + e, -sz / 2)]
            S = np.array([1.0, 0, 0])
        P = [np.array(p) for p in pts]
        for a, b in ((P[0], P[1]), (P[1], P[2]), (P[2], P[3])):
            q = [a - S * w / 2, b - S * w / 2, b + S * w / 2, a + S * w / 2]
            q = [x @ R.T + c for x in q]
            quad(mesh, ribbon_mat, q[0], q[1], q[2], q[3])
    if bow:
        top = c + np.array([0, 0, sz / 2 + e])
        lr = 0.06 + 0.22 * min(sx, sy) * 0.5
        for sgn in (1, -1):
            loop = []
            for k in range(13):
                ang = math.pi * k / 12
                lx = sgn * (0.02 + lr * (1 - math.cos(ang)) * 0.9)
                lz = lr * 0.75 * math.sin(ang)
                loop.append(np.array([lx, 0.0, lz]))
            loop = [p @ R.T + top for p in loop]
            tube(mesh, ribbon_mat, loop, w * 0.35, n=6)
            tail = [np.array([0, 0, 0.01]), np.array([sgn * lr * 0.5, sgn * 0.3 * lr, -0.005]),
                    np.array([sgn * lr * 0.9, sgn * 0.5 * lr, -0.02])]
            tube(mesh, ribbon_mat, [p @ R.T + top for p in tail], w * 0.18, n=5)
        ball(mesh, ribbon_mat, top + np.array([0, 0, 0.02]), w * 0.45, nu=8, nv=6)


def presents():
    """44 presents round the trunk: on the skirt and spilling onto the snow, some stacked, some round hat boxes."""
    rng = np.random.default_rng(2914)
    tex = paper_textures()
    papers = {k: Material("xmas_paper_" + k, (1, 1, 1), rough=0.55, metal=0.25 if "gold" in k or "silver" in k else 0.0,
                          texture=v) for k, v in tex.items()}
    m = Mesh("cp_xmas_presents")
    keys = list(papers)
    placed = []
    n = 0
    tries = 0
    while n < 44 and tries < 4000:
        tries += 1
        r = rng.uniform(0.75, 3.9)
        th = rng.uniform(0, 2 * math.pi)
        sx, sy = rng.uniform(0.32, 0.85), rng.uniform(0.32, 0.85)
        sz = rng.uniform(0.22, 0.65)
        rad = 0.5 * math.hypot(sx, sy)
        x, y = r * math.cos(th), r * math.sin(th)
        if any(math.hypot(x - px, y - py) < rad + pr + 0.04 for px, py, pr, _ in placed):
            continue
        if r + rad > 4.4:
            continue
        on_skirt = r < 3.2
        z = DAIS_H + (0.09 if on_skirt else 0.0) + sz / 2
        yaw = rng.uniform(0, 90)
        k = keys[n % len(keys)]
        present(m, papers[k], RIBBONS[PAPER_RIBBON[k]], (x, y, z), (sx, sy, sz), yaw, rng=rng)
        placed.append((x, y, rad, z + sz / 2))
        n += 1
        if sx > 0.6 and sy > 0.6 and rng.uniform() < 0.45:     # a smaller one on top
            k2 = keys[(n * 3) % len(keys)]
            s2 = (sx * 0.55, sy * 0.55, rng.uniform(0.18, 0.32))
            present(m, papers[k2], RIBBONS[PAPER_RIBBON[k2]], (x, y, z + sz / 2 + s2[2] / 2 + 0.005), s2, yaw + 25, rng=rng)
            n += 1
    # three hat boxes (round)
    for i, (r, th) in enumerate(((2.6, 0.5), (3.5, 2.6), (1.6, 4.4))):
        x, y = r * math.cos(th), r * math.sin(th)
        k = keys[(i * 5 + 1) % len(keys)]
        hz = 0.38
        z0 = DAIS_H + (0.09 if r < 3.2 else 0.0)
        lathe(m, papers[k], [(0.0, z0), (0.30, z0), (0.30, z0 + hz), (0.0, z0 + hz)], n=20, center=(x, y, 0))
        cyl_band(m, RIBBONS[PAPER_RIBBON[k]], (x, y, 0), 0.305, z0 + hz - 0.08, z0 + hz, n=20)
        ball(m, RIBBONS[PAPER_RIBBON[k]], (x, y, z0 + hz + 0.04), 0.06, nu=8, nv=6)
        n += 1
    return m, n


# ---------------------------------------------------------------------------------------------- the dais
def dais():
    """The dais: a lacquered red drum (r 7.4, 0.30 high) with gold lines, a snow top with drifts (low by the track),
    the track's bed, and the brass fence on its rim (24 posts with ball finials, two rails)."""
    m = Mesh("cp_xmas_dais")
    n = 120
    cyl_band(m, LACQUER, (0, 0, 0), DAIS_R, 0.0, DAIS_H - 0.02, n=n)
    for zz in (0.04, DAIS_H - 0.07):
        cyl_band(m, GOLD, (0, 0, 0), DAIS_R + 0.006, zz, zz + 0.025, n=n)
    # the snow: a grid in r, th; a soft mound towards the tree, drifts by noise, flat at the track's bed
    nr, nt = 26, 144
    pos, tris = [], []
    for j in range(nr + 1):
        r = DAIS_R * j / nr
        for i in range(nt):
            th = 2 * math.pi * i / nt
            mound = 0.20 * max(0.0, 1.0 - r / 4.6) ** 1.5
            drift = 0.035 * math.sin(5 * th + 1.3 * r) + 0.02 * math.sin(11 * th - 2.1 * r)
            bed = max(0.0, 1.0 - abs(r - TRACK_R) / 0.55)
            z = DAIS_H + mound + drift * (1.0 - bed) - 0.015 * bed
            if r > DAIS_R - 0.12:
                z = DAIS_H - 0.01
            pos.append((r * math.cos(th), r * math.sin(th), z))
    for j in range(nr):
        for i in range(nt):
            i2 = (i + 1) % nt
            a, b, c, d = j * nt + i, j * nt + i2, (j + 1) * nt + i2, (j + 1) * nt + i
            tris += [(a, c, b), (a, d, c)]
    m.add_smooth(SNOW, pos, tris)
    annulus(m, LACQUER, (0, 0, DAIS_H - 0.02), DAIS_R - 0.12, DAIS_R + 0.01, n=n, up=True)
    # the fence
    nposts = 24
    rf = DAIS_R - 0.06
    for k in range(nposts):
        th = 2 * math.pi * (k + 0.5) / nposts
        x, y = rf * math.cos(th), rf * math.sin(th)
        frustum_smooth(m, BRASS, (x, y, DAIS_H - 0.02), (x, y, DAIS_H + 0.72), 0.03, 0.025, n=8)
        ball(m, BRASS, (x, y, DAIS_H + 0.76), 0.05, nu=10, nv=6)
    for zz in (DAIS_H + 0.68, DAIS_H + 0.32):
        tube(m, BRASS, [(rf * math.cos(2 * math.pi * k / 96), rf * math.sin(2 * math.pi * k / 96), zz) for k in range(96)],
             0.018, n=6, closed=True)
    return m


def track():
    """The track: two steel rails (0.36 m gauge) on dark ties every 0.22 m round r 6.0."""
    m = Mesh("cp_xmas_track")
    n = 240
    for off in (-GAUGE / 2, GAUGE / 2):
        r = TRACK_R + off
        pts = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), RAIL_TOP - 0.025) for k in range(n)]
        for k in range(n):
            a, b = np.array(pts[k]), np.array(pts[(k + 1) % n])
            beam(m, STEEL, a, b, (0, 0, 1), 0.035, 0.05, caps=False)
    nt = int(2 * math.pi * TRACK_R / 0.22)
    for k in range(nt):
        th = 2 * math.pi * k / nt
        c = (TRACK_R * math.cos(th), TRACK_R * math.sin(th), DAIS_H + 0.025)
        box(m, TIE, c, (0.07, GAUGE + 0.22, 0.05), yaw=math.degrees(th))
    return m


def decor():
    """On the snow: a toy station with a red roof and a lit window (west), a snowy tunnel over the track (east), six
    lanterns with warm glass, four candy canes."""
    m = Mesh("cp_xmas_decor")
    # the station: west of the tree (th 180), outside the track
    th = math.pi
    cx, cy = (TRACK_R + 0.75) * math.cos(th), (TRACK_R + 0.75) * math.sin(th)
    yaw = math.degrees(th) + 90
    box(m, CREAM, (cx, cy, DAIS_H + 0.32), (1.1, 0.55, 0.64), yaw=yaw)
    box(m, WINDOW, (cx + 0.28, cy, DAIS_H + 0.38), (0.02, 0.32, 0.2), yaw=0)
    for sgn in (-1, 1):                            # the roof: two slopes
        a = math.radians(yaw)
        ca, sa = math.cos(a), math.sin(a)
        p0 = np.array([cx, cy, DAIS_H + 0.64])
        nrm = np.array([-sa * 0, 0, 0])
        cpt = p0 + np.array([ca * 0, 0, 0])
        quad(m, ROOF_GREY if False else WOOD_RED,
             cpt + np.array([-ca * 0.62, -sa * 0.62, 0]) + np.array([sgn * sa * 0.0, 0, 0.0]) + np.array([sgn * (-sa) * 0.34, sgn * ca * 0.34, -0.12]),
             cpt + np.array([ca * 0.62, sa * 0.62, 0]) + np.array([sgn * (-sa) * 0.34, sgn * ca * 0.34, -0.12]),
             cpt + np.array([ca * 0.62, sa * 0.62, 0.16]),
             cpt + np.array([-ca * 0.62, -sa * 0.62, 0.16]), two_sided=True)
    box(m, GOLD, (cx, cy, DAIS_H + 0.86), (0.08, 0.08, 0.1), yaw=yaw)          # the clock tower's lantern
    ball(m, LAMP, (cx, cy, DAIS_H + 0.94), 0.05, nu=8, nv=6)
    # the tunnel: east (th 0), an arch of snow over the track, stone portals
    for k in range(9):
        tha = -0.20 + 0.40 * k / 8
        r0 = TRACK_R
        x, y = r0 * math.cos(tha), r0 * math.sin(tha)
        prof = []
        for j in range(13):
            ang = math.pi * j / 12
            prof.append((0.62 * math.cos(ang), DAIS_H + 0.85 * math.sin(ang) + 0.02))
    nt, nj = 24, 16
    pos, tris = [], []
    for i in range(nt + 1):
        tha = -0.22 + 0.44 * i / nt
        for j in range(nj + 1):
            ang = math.pi * j / nj
            w = 0.70 + 0.10 * math.sin(3 * tha * 10 + j)
            rr = TRACK_R + w * math.cos(ang)
            zz = DAIS_H + (0.95 + 0.06 * math.sin(7 * tha * 10 + j * 0.7)) * math.sin(ang)
            pos.append((rr * math.cos(tha), rr * math.sin(tha), zz))
    for i in range(nt):
        for j in range(nj):
            a, b, c, d = i * (nj + 1) + j, (i + 1) * (nj + 1) + j, (i + 1) * (nj + 1) + j + 1, i * (nj + 1) + j + 1
            tris += [(a, b, c), (a, c, d)]
    m.add_smooth(SNOW, pos, tris)
    for tha in (-0.22, 0.22):                      # the portals' stone arches
        arc = []
        for j in range(15):
            ang = math.pi * j / 14
            rr = TRACK_R + 0.66 * math.cos(ang)
            arc.append((rr * math.cos(tha), rr * math.sin(tha), DAIS_H + 0.88 * math.sin(ang)))
        tube(m, STONE, arc, 0.07, n=6)
    # lanterns: six on the snow between the track and the fence
    for k in range(6):
        tha = 2 * math.pi * k / 6 + 0.52
        rr = TRACK_R + 0.85
        x, y = rr * math.cos(tha), rr * math.sin(tha)
        frustum_smooth(m, BLACK, (x, y, DAIS_H), (x, y, DAIS_H + 0.42), 0.025, 0.02, n=6)
        box(m, LANTERN_GLOW, (x, y, DAIS_H + 0.52), (0.13, 0.13, 0.18))
        box(m, BLACK, (x, y, DAIS_H + 0.63), (0.17, 0.17, 0.03))
    # candy canes: white with red stripes (segments), hooked
    for k in range(4):
        tha = 2 * math.pi * k / 4 + 1.2
        rr = TRACK_R - 1.05
        x, y = rr * math.cos(tha), rr * math.sin(tha)
        path = [np.array([x, y, DAIS_H + 0.9 * t]) for t in np.linspace(0, 1, 10)]
        hook = [np.array([x + 0.14 * (1 - math.cos(a)), y, DAIS_H + 0.9 + 0.14 * math.sin(a)]) for a in np.linspace(0, math.pi, 8)]
        pts = path + hook[1:]
        for i in range(len(pts) - 1):
            tube(m, TAIL_LAMP if False else (CREAM if i % 2 == 0 else TRAIN_RED), [pts[i], pts[i + 1]], 0.035, n=8)
    return m


# ---------------------------------------------------------------------------------------------- the train
def _wheel(m, c, r, axis_y=True, mat=BLACK, rim=SILVER):
    p0 = np.array(c) + np.array([0, -0.025, 0])
    p1 = np.array(c) + np.array([0, 0.025, 0])
    frustum_smooth(m, mat, p0, p1, r, r, n=16)
    frustum_smooth(m, rim, p0 - np.array([0, 0.004, 0]), p1 + np.array([0, 0.004, 0]), r * 0.35, r * 0.35, n=10)


def _cyl_x(m, mat, x0, x1, z, r, n=20, caps=(True, True)):
    frustum_smooth(m, mat, (x0, 0, z), (x1, 0, z), r, r, n=n, caps=caps)


def loco():
    """The locomotive: a red 4-4-0, 2.25 m long, front +x, z 0 the rail tops."""
    m = Mesh("cp_xmas_loco")
    g = GAUGE / 2 + 0.035
    box(m, BLACK, (0.0, 0, 0.22), (2.0, 0.42, 0.10))                       # frame
    for sgn in (-1, 1):                                                     # running boards with a gold line
        box(m, BLACK, (0.05, sgn * 0.30, 0.42), (1.55, 0.12, 0.025))
        box(m, GOLD, (0.05, sgn * 0.362, 0.425), (1.55, 0.006, 0.012))
        for x in (-0.28, 0.22):                                             # two big drivers a side
            _wheel(m, (x, sgn * g, 0.21), 0.21, mat=TRAIN_RED, rim=GOLD)
            frustum_smooth(m, BLACK, (x - 0.21, sgn * g, 0.21), (x + 0.21, sgn * g, 0.21), 0.212, 0.212, n=16, caps=(False, False)) if False else None
        for x in (0.66, 0.90):                                              # the pilot truck
            _wheel(m, (x, sgn * g, 0.12), 0.12)
        beam(m, SILVER, (-0.28, sgn * (g + 0.04), 0.24), (0.22, sgn * (g + 0.04), 0.24), (0, sgn, 0), 0.03, 0.02)   # rod
        _cyl_x(m, BLACK, 0.62, 0.95, 0.30, 0.09, n=12)                     # cylinder (both sides share)
    _cyl_x(m, TRAIN_RED, -0.45, 0.80, 0.58, 0.24, n=24)                    # the boiler
    for x in (-0.30, 0.05, 0.40, 0.72):                                     # gold bands
        _cyl_x(m, GOLD, x, x + 0.035, 0.58, 0.247, n=24, caps=(False, False))
    _cyl_x(m, BLACK, 0.80, 1.03, 0.58, 0.255, n=24)                         # the smokebox
    frustum_smooth(m, GOLD, (1.03, 0, 0.58), (1.045, 0, 0.58), 0.20, 0.20, n=24)   # its door's ring
    frustum_smooth(m, BLACK, (1.045, 0, 0.58), (1.06, 0, 0.58), 0.17, 0.12, n=24)
    # the chimney: flared, black with a gold rim
    lathe(m, BLACK, [(0.07, 0.0), (0.06, 0.12), (0.075, 0.26), (0.11, 0.34)], n=16, center=(0.90, 0, 0.78))
    lathe(m, GOLD, [(0.11, 0.34), (0.118, 0.37)], n=16, center=(0.90, 0, 0.78))
    # the steam dome and the bell (gold)
    lathe(m, GOLD, [(0.11, 0.0), (0.11, 0.08), (0.08, 0.15), (0.0, 0.18)], n=16, center=(0.30, 0, 0.78))
    lathe(m, GOLD, [(0.06, 0.0), (0.05, 0.05), (0.03, 0.09), (0.0, 0.1)], n=12, center=(0.58, 0, 0.80))
    # the headlamp
    box(m, BLACK, (0.96, 0, 0.94), (0.16, 0.16, 0.15))
    frustum_smooth(m, LAMP, (1.04, 0, 0.94), (1.05, 0, 0.94), 0.055, 0.055, n=12)
    # the cowcatcher: gold bars sloping to the rails
    for k in range(7):
        yv = -0.24 + 0.08 * k
        beam(m, GOLD, (1.05, yv, 0.30), (1.32, yv * 0.6, 0.05), (1, 0, 1), 0.025, 0.025)
    box(m, TRAIN_RED, (1.06, 0, 0.32), (0.06, 0.62, 0.08))
    # the cab
    box(m, TRAIN_RED, (-0.72, 0, 0.72), (0.58, 0.66, 0.62))
    for sgn in (-1, 1):
        box(m, WINDOW, (-0.70, sgn * 0.332, 0.86), (0.30, 0.01, 0.20))
    box(m, WINDOW, (-0.42, 0, 0.88), (0.01, 0.44, 0.16))
    box(m, BLACK, (-0.72, 0, 1.06), (0.74, 0.78, 0.05))                    # its roof
    box(m, GOLD, (-0.72, 0, 1.03), (0.62, 0.70, 0.015))
    box(m, GOLD, (-0.72, 0, 0.42), (0.60, 0.68, 0.025))
    return m


def tender():
    m = Mesh("cp_xmas_tender")
    g = GAUGE / 2 + 0.035
    box(m, BLACK, (0, 0, 0.22), (1.1, 0.42, 0.08))
    box(m, TRAIN_RED, (0, 0, 0.50), (1.15, 0.64, 0.50))
    box(m, GOLD, (0, 0, 0.75), (1.17, 0.66, 0.03))
    box(m, GOLD, (0, 0, 0.27), (1.17, 0.66, 0.025))
    rng = np.random.default_rng(2921)
    for k in range(40):                                                     # the coal heap
        ball(m, COAL, (rng.uniform(-0.45, 0.45), rng.uniform(-0.24, 0.24), 0.78 + rng.uniform(0.0, 0.07)),
             rng.uniform(0.05, 0.09), nu=6, nv=4)
    for sgn in (-1, 1):
        for x in (-0.38, -0.18, 0.18, 0.38):
            _wheel(m, (x, sgn * g, 0.12), 0.12)
    box(m, BLACK, (0.60, 0, 0.22), (0.10, 0.06, 0.05))                     # couplers
    box(m, BLACK, (-0.60, 0, 0.22), (0.10, 0.06, 0.05))
    return m


def car(kind):
    """A car behind the tender: "gondola" (green, full of presents), "coach" (red, lit windows), "caboose" (red, a cupola,
    a red tail lamp). 1.45 m long, front +x."""
    m = Mesh("cp_xmas_car_" + kind)
    g = GAUGE / 2 + 0.035
    box(m, BLACK, (0, 0, 0.22), (1.40, 0.42, 0.08))
    for sgn in (-1, 1):
        for x in (-0.48, -0.30, 0.30, 0.48):
            _wheel(m, (x, sgn * g, 0.12), 0.12)
    box(m, BLACK, (0.76, 0, 0.22), (0.10, 0.06, 0.05))
    box(m, BLACK, (-0.76, 0, 0.22), (0.10, 0.06, 0.05))
    if kind == "gondola":
        box(m, TRAIN_GREEN, (0, 0, 0.30), (1.45, 0.66, 0.06))
        for sgn in (-1, 1):
            box(m, TRAIN_GREEN, (0, sgn * 0.31, 0.50), (1.45, 0.04, 0.40))
        for sgn in (-1, 1):
            box(m, TRAIN_GREEN, (sgn * 0.705, 0, 0.50), (0.04, 0.62, 0.40))
        for sgn in (-1, 1):
            box(m, GOLD, (0, sgn * 0.333, 0.71), (1.47, 0.01, 0.02))
        tex = paper_textures()
        rng = np.random.default_rng(2922)
        keys = list(tex)
        for i, (x, y, s) in enumerate(((-0.42, -0.1, 0.34), (-0.05, 0.12, 0.38), (0.36, -0.08, 0.32), (0.10, -0.14, 0.24),
                                       (-0.30, 0.15, 0.22))):
            k = keys[i % len(keys)]
            mat = Material("xmas_paper_" + k, (1, 1, 1), rough=0.55, texture=tex[k])
            present(m, mat, RIBBONS[PAPER_RIBBON[k]], (x, y, 0.33 + s / 2), (s, s * 0.9, s), rng.uniform(0, 40))
    elif kind == "coach":
        box(m, TRAIN_RED, (0, 0, 0.58), (1.45, 0.64, 0.62))
        for sgn in (-1, 1):
            box(m, CREAM, (0, sgn * 0.322, 0.70), (1.45, 0.006, 0.22))
            for x in (-0.48, -0.16, 0.16, 0.48):
                box(m, WINDOW, (x, sgn * 0.327, 0.70), (0.22, 0.006, 0.16))
        lathe(m, BLACK, [(0.0, 0.0), (0.36, 0.0)], n=4, center=(0, 0, 0.90)) if False else None
        box(m, BLACK, (0, 0, 0.92), (1.52, 0.72, 0.05))
        box(m, GOLD, (0, 0, 0.29), (1.47, 0.66, 0.025))
    else:  # caboose
        box(m, TRAIN_RED, (0, 0, 0.58), (1.25, 0.64, 0.62))
        for sgn in (-1, 1):
            for x in (-0.32, 0.32):
                box(m, WINDOW, (x, sgn * 0.322, 0.70), (0.2, 0.006, 0.16))
        box(m, BLACK, (0, 0, 0.92), (1.35, 0.72, 0.05))
        box(m, TRAIN_RED, (-0.10, 0, 1.08), (0.50, 0.50, 0.28))                       # the cupola
        for sgn in (-1, 1):
            box(m, WINDOW, (-0.10, sgn * 0.252, 1.10), (0.32, 0.006, 0.12))
        box(m, BLACK, (-0.10, 0, 1.24), (0.60, 0.60, 0.04))
        box(m, TRAIN_RED, (0.67, 0, 0.32), (0.12, 0.70, 0.05))                        # the platforms
        box(m, TRAIN_RED, (-0.67, 0, 0.32), (0.12, 0.70, 0.05))
        box(m, TAIL_LAMP, (-0.72, 0.24, 0.62), (0.03, 0.08, 0.10))
        box(m, GOLD, (0, 0, 0.29), (1.27, 0.66, 0.025))
    return m


TRAIN = (("cp_xmas_loco", 2.30), ("cp_xmas_tender", 1.20), ("cp_xmas_car_gondola", 1.50), ("cp_xmas_car_coach", 1.50),
         ("cp_xmas_car_caboose", 1.40))                 # (model, length along the track incl. the coupling)


def build_all():
    out = {}
    secs, tips = tree_sections()
    for s in secs:
        out[s.name] = s
    orn, n_orn = ornaments(tips)
    out[orn.name] = orn
    out["cp_xmas_garland"] = garlands()
    groups, n_bulbs = bulbs()
    for k, g in groups.items():
        out[g.name] = g
    out["cp_xmas_star"] = star()
    out["cp_xmas_skirt"] = skirt()
    pr, n_pr = presents()
    out["cp_xmas_presents"] = pr
    out["cp_xmas_dais"] = dais()
    out["cp_xmas_track"] = track()
    out["cp_xmas_decor"] = decor()
    out["cp_xmas_loco"] = loco()
    out["cp_xmas_tender"] = tender()
    for kind in ("gondola", "coach", "caboose"):
        c = car(kind)
        out[c.name] = c
    info = {"ornaments": n_orn, "bulbs": n_bulbs, "presents": n_pr, "tips": len(tips)}
    return out, info


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    models, info = build_all()
    total = 0
    for key, mm in models.items():
        parts = {k: v[4] for k, v in mm.parts.items()}
        assert all(n < 65535 for n in parts.values()), (key, parts)
        v, t = mm.counts()
        total += v
        print("%-24s verts %6d tris %6d  %s" % (key, v, t, ", ".join("%s %d" % (k.replace("xmas_", ""), n) for k, n in parts.items())))
        mm.write_glb(os.path.join(outdir, key + ".glb"))
    print("total vertices", total, info)
    if prev:
        from preview29 import render
        tree_items = [(models[k], (0, 0, 0), 0) for k in models if not k.startswith(("cp_xmas_loco", "cp_xmas_tender", "cp_xmas_car"))]
        render(tree_items, os.path.join(prev, "xmas_tree.png"), eye=(-24, -15, 9), target=(0, 0, 8), fov=55)
        # the train on the track at th 200..250 deg
        items = []
        th = math.radians(235)
        s = 0.0
        for key, ln in TRAIN:
            a = th - (s + ln / 2) / TRACK_R
            items.append((models[key], (TRACK_R * math.cos(a), TRACK_R * math.sin(a), RAIL_TOP), math.degrees(a) + 90 + 180))
            s += ln
        items += [(models["cp_xmas_dais"], (0, 0, 0), 0), (models["cp_xmas_track"], (0, 0, 0), 0), (models["cp_xmas_decor"], (0, 0, 0), 0)]
        render(items, os.path.join(prev, "xmas_train.png"), eye=(-8.5, -9.5, 2.2), target=(-3.4, -4.6, 0.5), fov=50)
