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
from bowkit import bow_top  # noqa: E402
from candykit import cane as candy_cane  # noqa: E402

# ---------------------------------------------------------------------------------------------- dimensions
DAIS_R, DAIS_H = 7.4, 0.30          # the dais: its radius and the snow's level (the deck's floor is 0)
TRACK_R, GAUGE = 6.0, 0.36          # the track's middle line and the rails' spacing
RAIL_TOP = DAIS_H + 0.11            # the rails' tops (the train's z 0)
# r36: the tunnel (decor): its arch's half-width and height over the snow (outside), its wall's thickness, its middle's
# offset outward from the track's middle line, its half-length in angle (each way of th 0)
TUN_A, TUN_B, TUN_T, TUN_OFF, TUN_TH = 1.00, 1.80, 0.06, 0.06, 0.27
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
SNOW_SHADE = Material("xmas_snow_shade", (0.52, 0.57, 0.68), rough=0.9)   # r29c: the tunnel's shaded inside
LACQUER = Material("xmas_lacquer_red", (0.42, 0.015, 0.02), rough=0.18, metal=0.25)
BRASS = Material("xmas_brass", (0.95, 0.72, 0.36), rough=0.22, metal=1.0)
STEEL = Material("xmas_rail_steel", (0.62, 0.63, 0.66), rough=0.3, metal=1.0)
TIE = Material("xmas_tie_wood", (0.18, 0.11, 0.07), rough=0.9)
LANTERN_GLOW = Material("xmas_lantern_glow", (1.0, 0.8, 0.45), rough=0.4, emissive=(1.0, 0.66, 0.30))
BLACK = Material("xmas_black", (0.02, 0.02, 0.025), rough=0.4, metal=0.4)
SOOT = Material("xmas_soot", (0.012, 0.011, 0.011), rough=0.95)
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
    frustum_smooth(secs[0]["mesh"], BARK, (0, 0, -0.05), (0, 0, cuts[1]), 0.40, trunk_r(cuts[1]), n=14, caps=(False, True))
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
            tris2 += [(a0, b1, b0), (a0, a1, b1)]   # front faces out (CCW seen from outside)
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
                # r29c: counter-clockwise seen from outside (the rim runs counter-clockwise in the across-up plane, which
                # faces -normal, so the +normal half takes (apex, b, a)); both halves were wound inwards
                if side > 0:
                    m.add_flat(STAR_GLOW, [apex, b, a], [(0, 1, 2)])
                else:
                    m.add_flat(STAR_GLOW, [apex, a, b], [(0, 1, 2)])
        # a gold edge round the star (closed bars, a gold bead on every point and notch so the corners meet)
        for k in range(10):
            beam(m, GOLD, rim[k], rim[(k + 1) % 10], normal, 0.035, 0.05, caps=True)
            ball(m, GOLD, rim[k], 0.03, nu=10, nv=6)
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
        # r35: a ribbon bow (bowkit.bow_top): two satin loops standing on the lid, a knot, two notched tails lying on it
        # (r29's were round wires bent into arcs, a ball and two rods -- "the bowties not looking like bowties")
        top = c + np.array([0, 0, sz / 2 + e])
        L = 0.07 + 0.25 * min(sx, sy) * 0.5
        bow_top(mesh, ribbon_mat, top, L, yaw=yaw, W=min(0.6 * L, w * 1.2), reach=0.42 * min(sx, sy))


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
        stacked = sx > 0.6 and sy > 0.6 and rng.uniform() < 0.45   # r35: decided first (no bow under the box on top)
        present(m, papers[k], RIBBONS[PAPER_RIBBON[k]], (x, y, z), (sx, sy, sz), yaw, bow=not stacked, rng=rng)
        placed.append((x, y, rad, z + sz / 2))
        n += 1
        if stacked:                                          # a smaller one on top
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
        bow_top(m, RIBBONS[PAPER_RIBBON[k]], (x, y, z0 + hz + 0.002), 0.13, yaw=th * 57.0, reach=0.22)   # r35: a bow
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
    # r29c: each rail a true ring with a flat-bottomed rail's section (foot, web, head), swept round the dais (it was 240
    # straight bars, a sliver open at every joint)
    zb, zt = RAIL_TOP - 0.05, RAIL_TOP
    sec = [(0.020, zb), (0.020, zb + 0.006), (0.006, zb + 0.012), (0.006, zt - 0.016), (0.013, zt - 0.012), (0.013, zt),
           (-0.013, zt), (-0.013, zt - 0.012), (-0.006, zt - 0.016), (-0.006, zb + 0.012), (-0.020, zb + 0.006),
           (-0.020, zb), (0.020, zb)]          # walked counter-clockwise in (r, z): the lathe's outside is right of travel
    for off in (-GAUGE / 2, GAUGE / 2):
        r = TRACK_R + off
        lathe(m, STEEL, [(r + dr, z) for dr, z in sec], n=n, smooth=False)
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
    # the tunnel: east (th 0), an arch of snow over the track, stone portals.
    # r36 (the owner: "XMAS TRAIN - INCREASE SIZE OF TUNNEL"): r29's arch was 0.70 wide and 0.95 high over the snow (its
    # inside 0.64 x 0.89, lumps of +-0.10 / 0.06 on top) and the train is 1.375 high over the snow (the caboose's cupola;
    # the locomotive's stack 1.265) and 0.38 to each side, its long cars' ends swinging 0.15 out on the curve: the train
    # ran through the tunnel's roof and sides. Now the arch is TUN_A wide and TUN_B high (half-ellipse; lumps +-0.07 /
    # 0.04), its inside 6 cm in, centred TUN_OFF outward on the track (the cars' ends swing out), TUN_TH long each way of
    # th 0: the train passes inside with room (tests/xmas_models_test.py checks every car along the curve).
    nt, nj = 28, 18
    pos, tris = [], []
    for i in range(nt + 1):
        tha = -TUN_TH + 2 * TUN_TH * i / nt
        for j in range(nj + 1):
            ang = math.pi * j / nj
            w = TUN_A + 0.07 * math.sin(3 * tha * 10 + j)
            rr = TRACK_R + TUN_OFF + w * math.cos(ang)
            zz = DAIS_H + (TUN_B + 0.04 * math.sin(7 * tha * 10 + j * 0.7)) * math.sin(ang)
            pos.append((rr * math.cos(tha), rr * math.sin(tha), zz))
    for i in range(nt):
        for j in range(nj):
            a, b, c, d = i * (nj + 1) + j, (i + 1) * (nj + 1) + j, (i + 1) * (nj + 1) + j + 1, i * (nj + 1) + j + 1
            tris += [(a, b, c), (a, c, d)]
    m.add_smooth(SNOW, pos, tris)
    # r29c: the arch's inside (it was one-sided: from the portals the tunnel was see-through): a lining 6 cm in, facing in
    pos_in = []
    for i in range(nt + 1):
        tha = -TUN_TH + 2 * TUN_TH * i / nt
        for j in range(nj + 1):
            ang = math.pi * j / nj
            w = TUN_A + 0.07 * math.sin(3 * tha * 10 + j) - TUN_T
            rr = TRACK_R + TUN_OFF + w * math.cos(ang)
            zz = DAIS_H + (TUN_B + 0.04 * math.sin(7 * tha * 10 + j * 0.7) - TUN_T) * math.sin(ang)
            pos_in.append((rr * math.cos(tha), rr * math.sin(tha), zz))
    m.add_smooth(SNOW_SHADE, pos_in, [(a, c, b) for a, b, c in tris])
    for tha in (-TUN_TH, TUN_TH):                  # the portals: the arch's cut faces, then the stone arches
        i = 0 if tha < 0 else nt
        ring_o = [pos[i * (nj + 1) + j] for j in range(nj + 1)]
        ring_i = [pos_in[i * (nj + 1) + j] for j in range(nj + 1)]
        want = np.array([-math.sin(tha), math.cos(tha), 0.0]) * (1.0 if tha > 0 else -1.0)
        fpos, ftri = ring_o + ring_i, []
        for j in range(nj):
            q = (j, j + 1, nj + 1 + j + 1, nj + 1 + j)
            for t3 in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                fn = np.cross(np.array(fpos[t3[1]]) - np.array(fpos[t3[0]]), np.array(fpos[t3[2]]) - np.array(fpos[t3[0]]))
                ftri.append(t3 if np.dot(fn, want) >= 0 else (t3[0], t3[2], t3[1]))
        m.add(SNOW, fpos, [want] * len(fpos), ftri)
    for tha in (-TUN_TH, TUN_TH):                  # the portals' stone arches: over the cut face, between in and out
        arc = []
        for j in range(19):
            ang = math.pi * j / 18
            rr = TRACK_R + TUN_OFF + (TUN_A - 0.04) * math.cos(ang)
            arc.append((rr * math.cos(tha), rr * math.sin(tha), DAIS_H + (TUN_B - 0.04) * math.sin(ang)))
        tube(m, STONE, arc, 0.075, n=8)
        # the keystone at the arch's crown
        kx, ky = (TRACK_R + TUN_OFF) * math.cos(tha), (TRACK_R + TUN_OFF) * math.sin(tha)
        box(m, STONE, (kx, ky, DAIS_H + TUN_B - 0.02), (0.17, 0.20, 0.22), yaw=math.degrees(tha) + 90.0)
    # lanterns: six on the snow between the track and the fence
    for k in range(6):
        tha = 2 * math.pi * k / 6 + 0.52
        rr = TRACK_R + 0.85
        x, y = rr * math.cos(tha), rr * math.sin(tha)
        frustum_smooth(m, BLACK, (x, y, DAIS_H), (x, y, DAIS_H + 0.42), 0.025, 0.02, n=6)
        box(m, LANTERN_GLOW, (x, y, DAIS_H + 0.52), (0.13, 0.13, 0.18))
        box(m, BLACK, (x, y, DAIS_H + 0.63), (0.17, 0.17, 0.03))
    # candy canes, hooked (r35: candykit -- smooth, the giant canes' stripes as exact helices; r29's were eight-sided
    # tubes in red and cream segments: rings, blocky -- "the candy cains having pixelated stripes around it")
    for k in range(4):
        tha = 2 * math.pi * k / 4 + 1.2
        rr = TRACK_R - 1.05
        x, y = rr * math.cos(tha), rr * math.sin(tha)
        candy_cane(m, (x, y, DAIS_H), 0.9 + 0.14 + 0.035, 0.035, 0.14, 0.24, yaw=0.0, n_shaft=24, n_hook=20, cols=32)
    return m


# ---------------------------------------------------------------------------------------------- the train
# r29b (the owner, 2026-11-28: "fix the wheels on the train under the christmas tree also part of the trains frame and
# cabin are missing on some carts fix make it look super high detailed"): the boxes and bars wound inside out (fixed in
# meshkit.box / kit29.beam / kit29.tube), and the train itself rebuilt in detail -- spoked wheels with tyres, flanges,
# hubs and axles; the cars and the tender on arch-bar trucks; the loco with cylinders, crossheads and rods, handrails,
# a proper cab with framed windows and an arched roof, lamps, a wreath on the smokebox door; the coach with framed
# windows, doors, end platforms with railings and a clerestory roof; the caboose with its cupola, ladders and railings.
IRON = Material("xmas_iron", (0.05, 0.05, 0.055), rough=0.45, metal=0.7)
WREATH = Material("xmas_wreath_green", (0.02, 0.16, 0.05), rough=0.85)
GLASS_DARK = Material("xmas_glass_dark", (0.10, 0.12, 0.14), rough=0.05, metal=0.2)


def _addo(m, mat, pos, nrm, tri):
    """Triangles wound to agree with the normals given (counter-clockwise seen from the side they face)."""
    P = np.asarray(pos, dtype=np.float64).reshape(-1, 3)
    N = np.asarray(nrm, dtype=np.float64).reshape(-1, 3)
    out = []
    for a, b, c in tri:
        n = np.cross(P[b] - P[a], P[c] - P[a])
        out.append((a, c, b) if np.dot(n, N[a] + N[b] + N[c]) < 0 else (a, b, c))
    m.add(mat, P, N, out)


def _ring_y(m, mat, cx, cz, ro, ri, y0, y1, n=24, a0=0.0, a1=360.0):
    """A ring (or, ri = 0, a disc) round an axle along y at (cx, cz), from y0 to y1: its outer band, inner band and both
    faces, hard edges. a0..a1 (degrees, in the x-z plane from +x towards +z) for a sector."""
    full = abs(a1 - a0 - 360.0) < 1e-9
    nn = n if full else n + 1
    angs = [math.radians(a0 + (a1 - a0) * k / n) for k in range(nn)]
    d = [(math.cos(a), math.sin(a)) for a in angs]
    segs = [(k, (k + 1) % nn) for k in range(n)] if full else [(k, k + 1) for k in range(n)]

    def band(r, sg):
        pos, nrm, tri = [], [], []
        for dx, dz in d:
            pos += [(cx + r * dx, y0, cz + r * dz), (cx + r * dx, y1, cz + r * dz)]
            nrm += [(sg * dx, 0, sg * dz)] * 2
        for k, k2 in segs:
            tri += [(2 * k, 2 * k2, 2 * k2 + 1), (2 * k, 2 * k2 + 1, 2 * k + 1)]
        _addo(m, mat, pos, nrm, tri)
    band(ro, 1.0)
    if ri > 1e-6:
        band(ri, -1.0)
    for yy, sg in ((y0, -1.0), (y1, 1.0)):
        pos, nrm, tri = [], [], []
        if ri > 1e-6:
            for dx, dz in d:
                pos += [(cx + ri * dx, yy, cz + ri * dz), (cx + ro * dx, yy, cz + ro * dz)]
            for k, k2 in segs:
                tri += [(2 * k, 2 * k2, 2 * k2 + 1), (2 * k, 2 * k2 + 1, 2 * k + 1)]
        else:
            pos.append((cx, yy, cz))
            for dx, dz in d:
                pos.append((cx + ro * dx, yy, cz + ro * dz))
            for k, k2 in segs:
                tri.append((0, 1 + k, 1 + k2))
        nrm = [(0, sg, 0)] * len(pos)
        _addo(m, mat, pos, nrm, tri)
    if not full:          # a sector's two cut ends
        for a in (angs[0], angs[-1]):
            dx, dz = math.cos(a), math.sin(a)
            p0, p1 = (cx + ri * dx, y0, cz + ri * dz), (cx + ro * dx, y0, cz + ro * dz)
            p2, p3 = (cx + ro * dx, y1, cz + ro * dz), (cx + ri * dx, y1, cz + ri * dz)
            sg = -1.0 if a == angs[0] else 1.0
            nr = (-dz * sg, 0, dx * sg)
            _addo(m, mat, [p0, p1, p2, p3], [nr] * 4, [(0, 1, 2), (0, 2, 3)])


def _cyl_x(m, mat, x0, x1, z, r, n=20, caps=(True, True)):
    frustum_smooth(m, mat, (x0, 0, z), (x1, 0, z), r, r, n=n, caps=caps)


def _cyl_y(m, mat, cx, cz, r, y0, y1, n=12):
    frustum_smooth(m, mat, (cx, y0, cz), (cx, y1, cz), r, r, n=n)


def _spoked(m, c, r, inner, mat=TRAIN_RED, rim=GOLD, spokes=10, w=0.045, counterweight=False):
    """A spoked wheel round an axle along y at c: the tyre (steel), the rim, spokes, the hub and its cap, the flange
    on the track's inner side (inner: the sign of y towards the rails' middle), a counterweight on drivers."""
    cx, cy, cz = c
    y0, y1 = cy - w / 2, cy + w / 2
    _ring_y(m, STEEL, cx, cz, r, r * 0.90, y0, y1, n=28)                      # the tyre
    _ring_y(m, mat, cx, cz, r * 0.90, r * 0.80, y0 + 0.004, y1 - 0.004, n=28)  # the rim
    fy = (y0 - 0.012, y0) if inner < 0 else (y1, y1 + 0.012)
    _ring_y(m, STEEL, cx, cz, r * 1.08, r * 0.84, fy[0], fy[1], n=28)          # the flange
    for k in range(spokes):
        a = 2 * math.pi * (k + 0.5) / spokes
        dx, dz = math.cos(a), math.sin(a)
        beam(m, mat, (cx + r * 0.20 * dx, cy, cz + r * 0.20 * dz), (cx + r * 0.82 * dx, cy, cz + r * 0.82 * dz),
             (0, 1, 0), r * 0.075, w * 0.55)
    _ring_y(m, mat, cx, cz, r * 0.24, 0.0, y0 + 0.002, y1 - 0.002, n=16)       # the hub
    _ring_y(m, rim, cx, cz, r * 0.13, 0.0, y0 - 0.006, y1 + 0.006, n=12)       # its cap
    if counterweight:
        _ring_y(m, mat, cx, cz, r * 0.80, r * 0.45, y0 + 0.006, y1 - 0.006, n=10, a0=20.0, a1=160.0)   # opposite the pin


def _axle(m, cx, cz, r_w, g):
    _cyl_y(m, IRON, cx, cz, r_w * 0.16, -g + 0.03, g - 0.03, n=10)


def _truck(m, x, g, r=0.12, wb=0.22, mat=BLACK, wheel=BLACK, rim=SILVER):
    """An arch-bar truck centred at x: two axles (wb apart), spoked wheels, side frames outside them with journal boxes
    and springs, a bolster across."""
    for xa in (x - wb / 2, x + wb / 2):
        _axle(m, xa, r, r, g)
        for sg in (-1, 1):
            _spoked(m, (xa, sg * g, r), r, -sg, mat=wheel, rim=rim, spokes=8, w=0.04)
    for sg in (-1, 1):
        yf = sg * (g + 0.055)
        beam(m, mat, (x - wb / 2 - 0.07, yf, r + 0.07), (x + wb / 2 + 0.07, yf, r + 0.07), (0, 0, 1), 0.03, 0.025)  # top bar
        beam(m, mat, (x - wb / 2 - 0.04, yf, r - 0.03), (x - 0.06, yf, r - 0.07), (0, 0, 1), 0.03, 0.02)          # arch
        beam(m, mat, (x - 0.06, yf, r - 0.07), (x + 0.06, yf, r - 0.07), (0, 0, 1), 0.03, 0.02)
        beam(m, mat, (x + 0.06, yf, r - 0.07), (x + wb / 2 + 0.04, yf, r - 0.03), (0, 0, 1), 0.03, 0.02)
        for xa in (x - wb / 2, x + wb / 2):
            box(m, mat, (xa, yf, r), (0.07, 0.045, 0.08))                                 # journal box
            box(m, rim, (xa, yf + sg * 0.024, r), (0.04, 0.004, 0.04))                   # its lid
        for dx in (-0.025, 0.025):                                                        # bolster springs
            frustum_smooth(m, rim, (x + dx, yf, r - 0.06), (x + dx, yf, r + 0.05), 0.014, 0.014, n=8)
    box(m, mat, (x, 0, r + 0.075), (0.10, 2 * g + 0.14, 0.04))                            # the bolster


def _coupler(m, x, z, sg):
    box(m, IRON, (x, 0, z), (0.10, 0.05, 0.045))
    box(m, IRON, (x + sg * 0.06, 0, z), (0.03, 0.09, 0.06))                               # the knuckle
    box(m, SILVER, (x + sg * 0.078, 0, z), (0.006, 0.05, 0.03))


def _rail(m, mat, pts, r=0.008, posts=True, post_down=0.0):
    """A handrail along pts on posts at its corners (each post down post_down to its foot)."""
    tube(m, mat, pts, r, n=8)
    if posts and post_down > 0:
        for p in pts:
            tube(m, mat, [(p[0], p[1], p[2]), (p[0], p[1], p[2] - post_down)], r * 0.9, n=6)


def _window(m, c, w, h, normal_y, frame=GOLD, glass=WINDOW, t=0.012):
    """A framed window on a side wall facing y (normal_y +-1) at c: the lit pane, a frame round it, a sill."""
    cx, cy, cz = c
    box(m, glass, (cx, cy, cz), (w, 0.006, h))
    for dz in (-h / 2 - t / 2, h / 2 + t / 2):
        box(m, frame, (cx, cy + normal_y * 0.004, cz + dz), (w + 2 * t, 0.012, t))
    for dx in (-w / 2 - t / 2, w / 2 + t / 2):
        box(m, frame, (cx + dx, cy + normal_y * 0.004, cz), (t, 0.012, h))
    box(m, frame, (cx, cy + normal_y * 0.006, cz), (0.008, 0.008, h))                     # the mullion
    box(m, frame, (cx, cy + normal_y * 0.012, cz - h / 2 - t - 0.006), (w + 2 * t + 0.02, 0.024, 0.012))   # sill


def _arched_roof(m, mat, x0, x1, z_eave, half_w, rise, t=0.025, n=7, trim=None):
    """An arched roof from x0 to x1: n slats over the arc from one eave to the other (half_w out, rise up)."""
    R = (half_w ** 2 + rise ** 2) / (2 * rise)
    phi = math.asin(half_w / R)
    zc = z_eave + rise - R
    for k in range(n):
        p0, p1 = -phi + 2 * phi * k / n, -phi + 2 * phi * (k + 1) / n
        pm = (p0 + p1) / 2
        y, z = R * math.sin(pm), zc + R * math.cos(pm)
        up = (0, math.sin(pm), math.cos(pm))
        beam(m, mat, (x0, y, z), (x1, y, z), up, 2 * R * math.sin((p1 - p0) / 2) + 0.004, t)
    if trim:
        for sg in (-1, 1):
            beam(m, trim, (x0, sg * half_w, z_eave - 0.008), (x1, sg * half_w, z_eave - 0.008), (0, 0, 1), 0.02, 0.016)


def _wreath(m, c, r, normal_x=1.0):
    """A small wreath facing x: a ring of fir knots, red berries, a red bow at the bottom."""
    cx, cy, cz = c
    rng = np.random.default_rng(int(abs(cy * 1000 + cz * 100)) + 7)
    for k in range(22):
        a = 2 * math.pi * k / 22
        ball(m, WREATH, (cx, cy + r * math.cos(a), cz + r * math.sin(a)), r * 0.30, nu=8, nv=6)
        if k % 3 == 0:
            ball(m, TAIL_LAMP, (cx + normal_x * r * 0.22, cy + r * 1.05 * math.cos(a + 0.2), cz + r * 1.05 * math.sin(a + 0.2)),
                 r * 0.07, nu=6, nv=4)
    for sg in (-1, 1):
        box(m, LACQUER, (cx + normal_x * r * 0.25, cy + sg * r * 0.28, cz - r * 0.95), (0.012, r * 0.5, r * 0.3), yaw=0)
    box(m, LACQUER, (cx + normal_x * r * 0.27, cy, cz - r * 1.25), (0.012, r * 0.12, r * 0.55))


def loco():
    """The locomotive: a red 4-4-0 in detail, 2.3 m long, front +x, z 0 the rail tops."""
    m = Mesh("cp_xmas_loco")
    g = GAUGE / 2 + 0.035
    # ---- the frame, the buffer beams, the running boards with a gold line and their handrails
    for sg in (-1, 1):
        beam(m, BLACK, (-1.00, sg * 0.15, 0.23), (1.02, sg * 0.15, 0.23), (0, 0, 1), 0.04, 0.12)     # frame plates
    box(m, TRAIN_RED, (1.04, 0, 0.30), (0.06, 0.64, 0.10))                                         # front buffer beam
    box(m, GOLD, (1.075, 0, 0.30), (0.006, 0.58, 0.02))
    box(m, BLACK, (-1.02, 0, 0.26), (0.06, 0.60, 0.10))                                            # rear beam
    _coupler(m, 1.10, 0.24, 1)
    _coupler(m, -1.08, 0.24, -1)
    for sg in (-1, 1):
        box(m, BLACK, (-0.04, sg * 0.30, 0.42), (1.32, 0.13, 0.025))
        box(m, GOLD, (-0.04, sg * 0.367, 0.425), (1.32, 0.006, 0.014))
        for x in (-0.55, -0.05, 0.45):                                                       # board brackets
            beam(m, BLACK, (x, sg * 0.18, 0.30), (x, sg * 0.35, 0.41), (1, 0, 0), 0.02, 0.012)
        _rail(m, GOLD, [(-0.42, sg * 0.262, 0.74), (0.86, sg * 0.262, 0.74)], r=0.007)            # boiler handrail
        for x in (-0.30, 0.10, 0.50, 0.82):
            tube(m, GOLD, [(x, sg * 0.25, 0.74), (x, sg * 0.235, 0.70)], 0.005, n=6)              # its stanchions
    # ---- drivers (spoked, counterweighted) and the pilot truck; rods, crossheads, guides, cylinders
    for sg in (-1, 1):
        for x in (-0.28, 0.22):
            _spoked(m, (x, sg * g, 0.21), 0.21, -sg, mat=TRAIN_RED, rim=GOLD, spokes=12, w=0.05, counterweight=True)
            frustum_smooth(m, SILVER, (x, sg * g, 0.09), (x, sg * (g + 0.06), 0.09), 0.016, 0.016, n=8)  # crank pin
            box(m, GOLD, (x, sg * (g + 0.032), 0.21 - 0.12), (0.03, 0.012, 0.03))                # crank pin boss
        for x in (0.66, 0.90):
            _spoked(m, (x, sg * g, 0.12), 0.12, -sg, mat=BLACK, rim=SILVER, spokes=8, w=0.04)
        yr = sg * (g + 0.045)
        beam(m, SILVER, (-0.28, yr, 0.09), (0.22, yr, 0.09), (0, sg, 0), 0.035, 0.016)             # the coupling rod
        beam(m, SILVER, (0.22, yr + sg * 0.018, 0.09), (0.56, yr + sg * 0.018, 0.345), (0, sg, 0), 0.03, 0.016)  # main rod
        box(m, SILVER, (0.56, yr + sg * 0.018, 0.345), (0.08, 0.03, 0.05))                         # crosshead
        for dz in (-0.035, 0.035):
            beam(m, SILVER, (0.50, yr + sg * 0.018, 0.345 + dz), (0.66, yr + sg * 0.018, 0.345 + dz), (0, 0, 1), 0.015, 0.012)
        for x in (0.64, 0.98):
            frustum_smooth(m, GOLD, (x - 0.008, sg * 0.278, 0.345), (x + 0.008, sg * 0.278, 0.345), 0.098, 0.098, n=16)
        frustum_smooth(m, BLACK, (0.64, sg * 0.278, 0.345), (0.98, sg * 0.278, 0.345), 0.09, 0.09, n=16)    # the cylinder
        box(m, BLACK, (0.81, sg * 0.278, 0.475), (0.30, 0.13, 0.07))                                    # steam chest
        box(m, GOLD, (0.81, sg * 0.345, 0.475), (0.30, 0.006, 0.012))
    for x in (0.66, 0.90):
        _axle(m, x, 0.12, 0.12, g)
    for x in (-0.28, 0.22):
        _axle(m, x, 0.21, 0.21, g)
    for sg in (-1, 1):                                                                              # brake shoes
        for x in (-0.28, 0.22):
            beam(m, IRON, (x - 0.24, sg * g, 0.16), (x - 0.23, sg * g, 0.28), (1, 0, 0), 0.03, 0.025)
    # ---- the boiler: bands, domes, bell, whistle, sand pipes, the smokebox and its door with a wreath
    _cyl_x(m, TRAIN_RED, -0.45, 0.80, 0.58, 0.24, n=32)
    for x in (-0.38, -0.12, 0.14, 0.40, 0.66):
        _cyl_x(m, GOLD, x, x + 0.03, 0.58, 0.247, n=32, caps=(False, False))
    _cyl_x(m, BLACK, 0.80, 1.03, 0.58, 0.255, n=32)
    frustum_smooth(m, GOLD, (1.03, 0, 0.58), (1.045, 0, 0.58), 0.215, 0.215, n=32)               # the door's ring
    frustum_smooth(m, BLACK, (1.045, 0, 0.58), (1.06, 0, 0.58), 0.19, 0.14, n=32)                # the door
    for dz in (-0.07, 0.07):                                                                       # hinge straps
        box(m, GOLD, (1.058, -0.05, 0.58 + dz), (0.01, 0.20, 0.018))
    _cyl_x(m, GOLD, 1.06, 1.10, 0.58, 0.018, n=10)                                                 # the dart
    _wreath(m, (1.095, 0.0, 0.60), 0.085)
    lathe(m, BLACK, [(0.075, 0.0), (0.062, 0.12), (0.078, 0.26), (0.115, 0.34)], n=20, center=(0.90, 0, 0.78))
    lathe(m, GOLD, [(0.115, 0.34), (0.124, 0.37), (0.10, 0.375)], n=20, center=(0.90, 0, 0.78))
    # the stack's mouth: a sooty inner wall down to a sooty floor (the lathe's outside is right of travel: walk down and in)
    lathe(m, SOOT, [(0.10, 0.375), (0.092, 0.33), (0.066, 0.25), (0.05, 0.20), (0.0, 0.20)], n=20, center=(0.90, 0, 0.78))
    lathe(m, GOLD, [(0.115, 0.0), (0.115, 0.09), (0.085, 0.16), (0.0, 0.19)], n=20, center=(0.32, 0, 0.78))   # steam dome
    lathe(m, TRAIN_RED, [(0.095, 0.0), (0.095, 0.07), (0.07, 0.12), (0.0, 0.14)], n=18, center=(-0.05, 0, 0.78))  # sand dome
    for sg in (-1, 1):                                                                             # sand pipes
        tube(m, GOLD, [(-0.05, sg * 0.07, 0.86), (-0.03, sg * 0.20, 0.80), (-0.01, sg * 0.256, 0.58), (0.01, sg * 0.256, 0.433)],
             0.009, n=6)
    for sg in (-1, 1):                                                                             # the bell's yoke
        beam(m, GOLD, (0.58, sg * 0.07, 0.80), (0.58, sg * 0.07, 0.93), (1, 0, 0), 0.015, 0.015)
    beam(m, GOLD, (0.58, -0.07, 0.93), (0.58, 0.07, 0.93), (0, 0, 1), 0.015, 0.015)
    lathe(m, GOLD, [(0.065, 0.0), (0.055, 0.04), (0.035, 0.09), (0.0, 0.10)], n=16, center=(0.58, 0, 0.81))
    lathe(m, BRASS, [(0.015, 0.0), (0.015, 0.08), (0.025, 0.10), (0.0, 0.11)], n=10, center=(0.10, 0, 0.82))   # whistle
    # ---- the headlamp (its glass at x 1.05, z 0.94: build29_xmas's headlamp light), marker lamps, number boards
    box(m, BLACK, (0.95, 0, 0.94), (0.18, 0.17, 0.16))
    box(m, GOLD, (0.95, 0, 1.03), (0.20, 0.19, 0.02))
    frustum_smooth(m, GOLD, (1.04, 0, 0.94), (1.05, 0, 0.94), 0.068, 0.068, n=16)
    frustum_smooth(m, LAMP, (1.05, 0, 0.94), (1.056, 0, 0.94), 0.056, 0.056, n=16)
    for sg in (-1, 1):
        box(m, BLACK, (0.98, sg * 0.26, 0.72), (0.05, 0.05, 0.06))
        box(m, LAMP if sg > 0 else TAIL_LAMP, (1.007, sg * 0.26, 0.72), (0.004, 0.03, 0.03))
        box(m, CREAM, (0.88, sg * 0.10, 1.00), (0.10, 0.006, 0.05))                                # number boards
    # ---- the pilot (cowcatcher): gold bars to the rails, its frame
    for k in range(9):
        yv = -0.26 + 0.065 * k
        beam(m, GOLD, (1.06, yv, 0.30), (1.33, yv * 0.55, 0.04), (1, 0, 1), 0.022, 0.022)
    beam(m, GOLD, (1.33, -0.15, 0.04), (1.33, 0.15, 0.04), (0, 0, 1), 0.025, 0.02)
    box(m, TRAIN_RED, (1.08, 0, 0.33), (0.07, 0.64, 0.05))
    # ---- the cab: walls with framed windows, an arched roof, steps, a handrail at its door
    cx0, cx1 = -1.00, -0.42
    for sg in (-1, 1):
        box(m, TRAIN_RED, ((cx0 + cx1) / 2, sg * 0.32, 0.56), (cx1 - cx0, 0.025, 0.30))           # below the windows
        box(m, TRAIN_RED, ((cx0 + cx1) / 2, sg * 0.32, 1.00), (cx1 - cx0, 0.025, 0.06))           # over them
        for x, w in ((cx0 + 0.03, 0.06), (-0.71, 0.04), (cx1 - 0.03, 0.06)):
            box(m, TRAIN_RED, (x, sg * 0.32, 0.84), (w, 0.025, 0.26))                              # pillars
        _window(m, (-0.835, sg * 0.326, 0.84), 0.186, 0.236, sg, glass=GLASS_DARK)
        _window(m, (-0.585, sg * 0.326, 0.84), 0.186, 0.236, sg, glass=GLASS_DARK)
        box(m, GOLD, ((cx0 + cx1) / 2, sg * 0.334, 0.71), (cx1 - cx0, 0.006, 0.014))
        _rail(m, GOLD, [(cx0 + 0.02, sg * 0.35, 0.50), (cx0 + 0.02, sg * 0.35, 0.92)], r=0.007)
        for z in (0.12, 0.26):                                                                     # steps
            box(m, BLACK, (cx0 + 0.06, sg * 0.30, z), (0.10, 0.10, 0.015))
        beam(m, BLACK, (cx0 + 0.02, sg * 0.35, 0.10), (cx0 + 0.02, sg * 0.35, 0.40), (1, 0, 0), 0.015, 0.01)
    box(m, TRAIN_RED, (cx1, 0, 0.56), (0.025, 0.64, 0.30))                                         # its front wall
    for sg in (-1, 1):
        box(m, TRAIN_RED, (cx1, sg * 0.27, 0.84), (0.025, 0.10, 0.26))
        box(m, GLASS_DARK, (cx1 + 0.004, sg * 0.15, 0.86), (0.006, 0.14, 0.18))                   # front spectacles
        box(m, GOLD, (cx1 + 0.012, sg * 0.15, 0.86), (0.008, 0.16, 0.20))
    box(m, TRAIN_RED, (cx1, 0, 1.00), (0.025, 0.64, 0.06))
    box(m, TRAIN_RED, (cx1, 0, 0.895), (0.025, 0.16, 0.15))                                         # over the boiler
    box(m, BLACK, ((cx0 + cx1) / 2, 0, 0.415), (cx1 - cx0 + 0.04, 0.66, 0.03))                    # the cab floor
    _arched_roof(m, BLACK, cx0 - 0.06, cx1 + 0.05, 1.03, 0.37, 0.07, t=0.02, n=7, trim=GOLD)
    box(m, BLACK, (-0.455, 0, 0.50), (0.012, 0.14, 0.10))                                        # the firebox door
    for dy in (-0.07, 0.07):                                                                       # the gauges
        frustum_smooth(m, BRASS, (-0.452, dy, 0.70), (-0.46, dy, 0.70), 0.035, 0.035, n=12)
    return m


def tender():
    m = Mesh("cp_xmas_tender")
    g = GAUGE / 2 + 0.035
    box(m, BLACK, (0, 0, 0.255), (1.12, 0.46, 0.05))                                                # underframe
    for sg in (-1, 1):
        beam(m, BLACK, (-0.56, sg * 0.20, 0.235), (0.56, sg * 0.20, 0.235), (0, 0, 1), 0.04, 0.07)
    _truck(m, -0.28, g, r=0.12, wb=0.22)
    _truck(m, 0.28, g, r=0.12, wb=0.22)
    box(m, TRAIN_RED, (0, 0, 0.53), (1.15, 0.64, 0.50))                                             # the tank
    box(m, GOLD, (0, 0, 0.78), (1.17, 0.66, 0.03))
    box(m, GOLD, (0, 0, 0.29), (1.17, 0.66, 0.025))
    for sg in (-1, 1):                                                                              # the flared coal boards
        box(m, TRAIN_RED, (0.13, sg * 0.335, 0.86), (0.86, 0.02, 0.14))
        box(m, GOLD, (0.13, sg * 0.335, 0.935), (0.88, 0.03, 0.012))
        for x in (-0.48, -0.24, 0.0, 0.24, 0.48):                                                    # rivet strips
            box(m, GOLD, (x, sg * 0.322, 0.53), (0.012, 0.006, 0.44))
        _rail(m, GOLD, [(0.58, sg * 0.30, 0.40), (0.58, sg * 0.30, 0.74)], r=0.007)
        _rail(m, GOLD, [(-0.58, sg * 0.30, 0.40), (-0.58, sg * 0.30, 0.74)], r=0.007)
    box(m, TRAIN_RED, (0.555, 0, 0.86), (0.04, 0.69, 0.14))
    rng = np.random.default_rng(2921)
    for k in range(60):                                                                             # the coal heap
        ball(m, COAL, (rng.uniform(-0.05, 0.50), rng.uniform(-0.27, 0.27), 0.80 + rng.uniform(0.0, 0.10)),
             rng.uniform(0.04, 0.08), nu=6, nv=4)
    lathe(m, BLACK, [(0.13, 0.0), (0.13, 0.04), (0.0, 0.05)], n=20, center=(-0.38, 0, 0.795))      # water hatch
    box(m, GOLD, (-0.38, 0.12, 0.85), (0.04, 0.02, 0.02))
    for k in range(5):                                                                              # the ladder (back)
        box(m, GOLD, (-0.585, 0.16, 0.36 + 0.09 * k), (0.012, 0.10, 0.01))
    for yy in (0.11, 0.21):
        box(m, GOLD, (-0.585, yy, 0.55), (0.012, 0.012, 0.44))
    for sg in (-1, 1):
        box(m, BLACK, (-0.59, sg * 0.25, 0.66), (0.05, 0.06, 0.07))
        box(m, TAIL_LAMP, (-0.617, sg * 0.25, 0.66), (0.004, 0.035, 0.035))
    _wreath(m, (-0.60, -0.12, 0.60), 0.07, normal_x=-1.0)
    _coupler(m, 0.60, 0.24, 1)
    _coupler(m, -0.60, 0.24, -1)
    return m


def car(kind):
    """A car behind the tender: "gondola" (green, full of presents), "coach" (red, lit windows), "caboose" (red, a cupola,
    red tail lamps). 1.45 m long, front +x, on two arch-bar trucks."""
    m = Mesh("cp_xmas_car_" + kind)
    g = GAUGE / 2 + 0.035
    L = 1.25 if kind == "caboose" else 1.45
    box(m, BLACK, (0, 0, 0.255), (L - 0.02, 0.46, 0.05))                                           # underframe
    for sg in (-1, 1):
        beam(m, BLACK, (-L / 2 + 0.01, sg * 0.21, 0.24), (L / 2 - 0.01, sg * 0.21, 0.24), (0, 0, 1), 0.035, 0.06)
    for yy in (-0.10, 0.10):                                                                        # truss rods
        tube(m, IRON, [(-L / 2 + 0.1, yy, 0.23), (-0.18, yy, 0.16), (0.18, yy, 0.16), (L / 2 - 0.1, yy, 0.23)], 0.007, n=6)
    box(m, IRON, (0.05, 0.05, 0.20), (0.12, 0.08, 0.06))                                            # brake cylinder
    _truck(m, -L / 2 + 0.30, g, r=0.12, wb=0.22)
    _truck(m, L / 2 - 0.30, g, r=0.12, wb=0.22)
    _coupler(m, L / 2 + 0.04, 0.24, 1)
    _coupler(m, -L / 2 - 0.04, 0.24, -1)
    if kind == "gondola":
        box(m, TRAIN_GREEN, (0, 0, 0.30), (1.45, 0.66, 0.05))
        for sg in (-1, 1):
            box(m, TRAIN_GREEN, (0, sg * 0.31, 0.50), (1.45, 0.04, 0.40))
            for x in (-0.60, -0.36, -0.12, 0.12, 0.36, 0.60):                                      # the side stakes
                box(m, TRAIN_GREEN, (x, sg * 0.335, 0.50), (0.035, 0.012, 0.40))
                box(m, GOLD, (x, sg * 0.342, 0.32), (0.03, 0.004, 0.03))
            box(m, GOLD, (0, sg * 0.333, 0.71), (1.47, 0.012, 0.025))
            box(m, GOLD, (0, sg * 0.333, 0.31), (1.47, 0.012, 0.02))
        for sg in (-1, 1):
            box(m, TRAIN_GREEN, (sg * 0.705, 0, 0.50), (0.04, 0.62, 0.40))
            box(m, GOLD, (sg * 0.728, 0, 0.71), (0.012, 0.64, 0.025))
            _rail(m, GOLD, [(sg * 0.735, -0.2, 0.62), (sg * 0.735, 0.2, 0.62)], r=0.007)
        tex = paper_textures()
        rng = np.random.default_rng(2922)
        keys = list(tex)
        for i, (x, y, s) in enumerate(((-0.42, -0.1, 0.34), (-0.05, 0.12, 0.38), (0.36, -0.08, 0.32), (0.10, -0.14, 0.24),
                                       (-0.30, 0.15, 0.22), (0.52, 0.14, 0.20))):
            k = keys[i % len(keys)]
            mat = Material("xmas_paper_" + k, (1, 1, 1), rough=0.55, texture=tex[k])
            present(m, mat, RIBBONS[PAPER_RIBBON[k]], (x, y, 0.325 + s / 2), (s, s * 0.9, s), rng.uniform(0, 40))
    elif kind == "coach":
        bx0, bx1 = -0.62, 0.62
        box(m, TRAIN_RED, (0, 0, 0.30), (1.45, 0.66, 0.05))                                         # the floor
        for sg in (-1, 1):
            box(m, TRAIN_RED, (0, sg * 0.31, 0.43), (bx1 - bx0, 0.03, 0.22))                       # below the windows
            box(m, TRAIN_RED, (0, sg * 0.31, 0.86), (bx1 - bx0, 0.03, 0.10))                       # over them
            xs = [-0.45, -0.15, 0.15, 0.45]
            edges = [bx0] + [x_ + sgn_ * 0.10 for x_ in xs for sgn_ in (-1, 1)] + [bx1]
            for a_, b_ in zip(edges[0::2], edges[1::2]):                                              # the piers
                box(m, TRAIN_RED, ((a_ + b_) / 2, sg * 0.31, 0.665), (b_ - a_, 0.03, 0.29))
            for x_ in xs:
                _window(m, (x_, sg * 0.327, 0.665), 0.19, 0.24, sg)
            box(m, CREAM, (0, sg * 0.327, 0.52), (bx1 - bx0, 0.004, 0.035))
            box(m, GOLD, (0, sg * 0.329, 0.83), (bx1 - bx0, 0.004, 0.014))
        for sx in (-1, 1):                                                                          # the ends: a door each
            xe = sx * bx1
            for sg in (-1, 1):
                box(m, TRAIN_RED, (xe, sg * 0.21, 0.635), (0.03, 0.20, 0.62))
            box(m, TRAIN_RED, (xe, 0, 0.90), (0.03, 0.22, 0.10))
            box(m, LACQUER, (xe + sx * 0.005, 0, 0.58), (0.02, 0.21, 0.52))                         # the door
            box(m, WINDOW, (xe + sx * 0.017, 0, 0.70), (0.004, 0.12, 0.16))
            box(m, GOLD, (xe + sx * 0.02, 0.07, 0.56), (0.008, 0.015, 0.03))                      # its handle
            _wreath(m, (xe + sx * 0.03, 0.0, 0.86), 0.05, normal_x=sx)
            box(m, BLACK, (sx * 0.68, 0, 0.30), (0.12, 0.66, 0.03))                                  # the end platform
            for sg in (-1, 1):                                                                      # its railings
                _rail(m, GOLD, [(xe, sg * 0.31, 0.62), (sx * 0.735, sg * 0.31, 0.62), (sx * 0.735, sg * 0.12, 0.62)],
                      r=0.007, post_down=0.30)
                for z in (0.10, 0.21):                                                              # steps
                    box(m, BLACK, (sx * 0.70, sg * 0.30, z), (0.10, 0.08, 0.012))
                beam(m, BLACK, (sx * 0.74, sg * 0.34, 0.06), (sx * 0.74, sg * 0.34, 0.30), (1, 0, 0), 0.012, 0.008)
        _arched_roof(m, BLACK, bx0 - 0.10, bx1 + 0.10, 0.92, 0.36, 0.05, t=0.02, n=7, trim=GOLD)
        box(m, TRAIN_RED, (0, 0, 1.01), (1.00, 0.30, 0.07))                                         # the clerestory
        for sg in (-1, 1):
            for k in range(8):
                box(m, WINDOW, (-0.44 + 0.125 * k, sg * 0.151, 1.01), (0.07, 0.004, 0.035))
        _arched_roof(m, BLACK, -0.53, 0.53, 1.045, 0.18, 0.025, t=0.015, n=5)
        for sx in (-1, 1):
            box(m, BLACK, (sx * 0.645, 0.25, 0.80), (0.04, 0.05, 0.06))
            box(m, LAMP, (sx * 0.667, 0.25, 0.80), (0.004, 0.03, 0.03))
    else:  # caboose
        bx0, bx1 = -0.45, 0.45
        box(m, TRAIN_RED, (0, 0, 0.30), (1.25, 0.66, 0.05))
        for sg in (-1, 1):
            box(m, TRAIN_RED, (0, sg * 0.31, 0.43), (bx1 - bx0, 0.03, 0.22))
            box(m, TRAIN_RED, (0, sg * 0.31, 0.86), (bx1 - bx0, 0.03, 0.10))
            for a_, b_ in ((bx0, -0.42), (-0.22, 0.22), (0.42, bx1)):
                box(m, TRAIN_RED, ((a_ + b_) / 2, sg * 0.31, 0.665), (b_ - a_, 0.03, 0.29))
            for x_ in (-0.32, 0.32):
                _window(m, (x_, sg * 0.327, 0.665), 0.19, 0.22, sg)
            box(m, GOLD, (0, sg * 0.329, 0.54), (bx1 - bx0, 0.004, 0.014))
        for sx in (-1, 1):
            xe = sx * bx1
            for sg in (-1, 1):
                box(m, TRAIN_RED, (xe, sg * 0.21, 0.635), (0.03, 0.20, 0.62))
            box(m, TRAIN_RED, (xe, 0, 0.90), (0.03, 0.22, 0.10))
            box(m, LACQUER, (xe + sx * 0.005, 0, 0.58), (0.02, 0.21, 0.52))
            box(m, WINDOW, (xe + sx * 0.017, 0, 0.70), (0.004, 0.12, 0.16))
            box(m, BLACK, (sx * 0.54, 0, 0.30), (0.18, 0.66, 0.03))                                 # the platforms
            for sg in (-1, 1):
                _rail(m, GOLD, [(xe, sg * 0.31, 0.62), (sx * 0.62, sg * 0.31, 0.62), (sx * 0.62, sg * 0.12, 0.62)],
                      r=0.007, post_down=0.30)
                for z in (0.10, 0.21):
                    box(m, BLACK, (sx * 0.57, sg * 0.30, z), (0.10, 0.08, 0.012))
            for k in range(6):                                                                      # a ladder to the roof
                box(m, GOLD, (xe + sx * 0.03, -0.20, 0.42 + 0.09 * k), (0.01, 0.10, 0.01))
            for yy in (-0.25, -0.15):
                box(m, GOLD, (xe + sx * 0.03, yy, 0.66), (0.01, 0.012, 0.52))
        _arched_roof(m, BLACK, bx0 - 0.08, bx1 + 0.08, 0.92, 0.36, 0.05, t=0.02, n=7, trim=GOLD)
        box(m, TRAIN_RED, (-0.10, 0, 1.09), (0.48, 0.50, 0.26))                                     # the cupola
        for sg in (-1, 1):
            for x_ in (-0.21, 0.01):
                _window(m, (x_, sg * 0.252, 1.10), 0.12, 0.10, sg)
        for sx in (-1, 1):
            box(m, WINDOW, (-0.10 + sx * 0.242, 0, 1.10), (0.004, 0.18, 0.09))
        _arched_roof(m, BLACK, -0.38, 0.18, 1.22, 0.29, 0.035, t=0.02, n=5, trim=GOLD)
        lathe(m, BLACK, [(0.03, 0.0), (0.03, 0.16), (0.05, 0.20), (0.0, 0.21)], n=12, center=(0.30, 0.12, 0.95))  # stack
        for sg in (-1, 1):                                                                          # the tail lamps
            box(m, BLACK, (-0.665, sg * 0.25, 0.70), (0.05, 0.05, 0.07))
            box(m, TAIL_LAMP, (-0.692, sg * 0.25, 0.70), (0.004, 0.035, 0.04))
        _wreath(m, (-0.48, 0.0, 0.86), 0.05, normal_x=-1.0)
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
