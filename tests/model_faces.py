"""model_faces (r29c): the custom models as the game draws them -- back faces culled.

Two checks on every model the generator imports into NCWE (generator/models/m_*.py):
  winding: every triangle's winding (counter-clockwise seen from its front, glTF's rule) agrees with its normals;
  views:   from all round (orthographic, above the horizon or all round for hung things), from eye height round the
           model (perspective, near and far, looking up at tall ones) and, where people walk in, from inside, a small
           z-buffer finds the nearest surface under every pixel. Where that is a back face of a one-sided material the
           game draws a hole there (or the far wall's inside): the share of such pixels must stay under the model's
           limit (LIMITS, default 0.05%).
In r29 the check found the Christmas star, the pool lamp shades, the igloo's tunnel, the fire pit, the sauna bucket and
more drawn inside out or see-through. Run alone: python3 tests/model_faces.py [--res 192] [--only key,key]
"""
import argparse
import importlib
import io
import contextlib
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(HERE, "..", "generator", "models")
sys.path.insert(0, MODELS_DIR)
from meshkit import Mesh  # noqa: E402

MODULES = ["m_xmas", "m_xmas2", "m_pool", "m_skydome", "m_dome", "m_snow", "m_snowman", "m_spa", "m_rotunda", "m_theater",
           "m_cradles", "m_stairs"]
LIMITS = {   # model: (largest hole share, why it may show some)
    "cp_fire_pit": (0.008, "the stone ring flattened where it meets the floor (seen only from under the floor)"),
    "cp_ice_crystals": (0.002, "the crystals' feet at the floor"),
    "cp_pine": (0.005, "snow pads on the branches seen from under them (the needles behind are two-sided)"),
    "cp_snow_ground_1": (0.003, "the ground's cut edges at the realm's walls"),
    "cp_snow_ground_2": (0.003, "the ground's cut edges at the realm's walls"),
    "cp_snow_ground_3": (0.003, "the ground's cut edges at the realm's walls"),
    "cp_snow_ground_lift": (0.003, "the ground's cut edges at the realm's walls"),
    "cp_igloo": (0.002, "the bench and the shell where they meet the floor"),
    "cp_rotunda_vault": (0.003, "the vault's glass from outside (it is a ceiling)"),
}
WINDING_LIMITS = {"cp_xmas_dais": 8,          # folded slivers in the snow's noise
                  "cp_rotunda_vault": 48}     # r16: a seam of slivers at x 0 (its glass is two sheets, read from both sides)


def models_of(modname):
    """{key: Mesh} of a model module (its build_all / MODELS / build)."""
    with contextlib.redirect_stdout(io.StringIO()):
        mod = importlib.import_module(modname)
        if modname == "m_snowman":
            return {"cp_snowman_a": mod.snowman("a"), "cp_snowman_b": mod.snowman("b")}
        if modname == "m_rotunda":
            return {"cp_rotunda_vault": mod.build()[0]}
        if hasattr(mod, "build_all"):
            r = mod.build_all()
            r = r[0] if isinstance(r, tuple) else r
            return {k: v for k, v in r.items() if isinstance(v, Mesh)}
        if hasattr(mod, "MODELS"):
            return {k: f() for k, f in mod.MODELS.items()}
    return {}


def winding_disagreements(m):
    bad = 0
    for mn, (P, N, U, T, _) in m.parts.items():
        if m.mats[mn].double:
            continue
        P = np.concatenate(P)
        N = np.concatenate(N)
        T = np.concatenate(T)
        a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
        fn = np.cross(b - a, c - a)
        keep = np.linalg.norm(fn, axis=1) > 1e-9
        vn = N[T[:, 0]] + N[T[:, 1]] + N[T[:, 2]]
        bad += int((((fn * vn).sum(axis=1) <= 0) & keep).sum())
    return bad


VIEWS = {
    "cp_xmas_star": ("allround",), "cp_pool_lamp": ("allround",), "cp_skydome_crown": ("below",),   # the raised admin dome's floor covers it
    "cp_skydome_frame": ("allround",), "cp_skydome_glass": ("allround",), "cp_snowflake_orn": ("allround",),
    "cp_xmas_bauble_giant_red": ("allround",), "cp_xmas_bauble_giant_gold": ("allround",),
    "cp_xmas_bauble_giant_green": ("allround",), "cp_xmas_ornaments": ("allround",),
    # r37.2: the staircases closed (the owner: "the frame of them you can see right through it at certain angles"):
    # seen from every side, from below too (a mansion's stair from the hall under its landing, the spiral from the
    # dome's floor)
    "cp_stair_ph": ("allround",), "cp_stair_sr": ("allround",), "cp_stair_spiral": ("allround",),
    "cp_rotunda_vault": ("below",), "cp_xmas_skirt": ("above",), "cp_xmas_dais": ("above",), "cp_snow_ground_1": ("above",),
    "cp_snow_ground_2": ("above",), "cp_snow_ground_3": ("above",), "cp_duckboard": ("above",),
    # the snow realm's backdrop: seen from the realm (west of it, -x) only
    "cp_mountains_1": ("backdrop", 180.0), "cp_mountains_2": ("backdrop", 180.0), "cp_mountains_3": ("backdrop", 180.0),
    # r42: the wedge a lift stands in (the shaft cut out of the ground and the mountain: _shafts)
    "cp_snow_ground_lift": ("above",), "cp_mountains_lift": ("backdrop", 180.0),
    # the igloo: walked round and into
    "cp_igloo": ("inside", [((0.0, 0.0, 1.5), (0.0, 3.0, 1.2)), ((0.0, 0.0, 1.5), (0.0, -3.0, 1.0)),
                            ((0.0, 0.0, 1.5), (3.0, 0.0, 1.0)), ((0.0, 0.0, 1.5), (-3.0, 0.0, 1.0)),
                            ((0.0, 0.0, 1.5), (0.0, 0.0, 3.0)), ((0.0, 4.2, 1.2), (0.0, 0.0, 1.0))]),
}


# r30: the Holo Opera House (m_theater): its hall, tiers, stage and foyer are seen only from inside (the round wall's
# back, the tiers' wall side, the stage house's outside are hidden in the building); the eyes below stand where people
# do: the stalls, the tiers' corridors and rows, a box, the stage, the foyer, the stair towers and their passages
_TH_HALL = [((0.0, -36.0, 1.6), (0.0, 40.0, 10.0)), ((0.0, -36.0, 1.6), (-40.0, 0.0, 5.0)), ((0.0, -36.0, 1.6), (40.0, 0.0, 5.0)),
            ((0.0, -36.0, 1.6), (0.0, 0.0, 48.0)), ((0.0, 15.0, -2.4), (0.0, -40.0, 10.0)), ((0.0, 15.0, -2.4), (-40.0, 0.0, 12.0)),
            ((0.0, 15.0, -2.4), (40.0, 0.0, 12.0)), ((-25.0, -5.0, -0.2), (30.0, 10.0, 20.0)), ((-40.3, 0.0, 10.45), (40.0, 0.0, 10.0)),
            ((-40.3, 0.0, 10.45), (-38.0, 25.0, 10.0)), ((-40.3, 0.0, 10.45), (-38.0, -25.0, 10.0)), ((0.0, -36.5, 29.0), (0.0, 40.0, 10.0)),
            ((0.0, -40.3, 31.4), (30.0, -20.0, 31.0)), ((30.5, 23.5, 17.0), (-10.0, 30.0, 6.0)), ((30.5, 23.5, 17.0), (0.0, 0.0, 17.0)),
            ((0.0, 44.0, -0.8), (0.0, -40.0, 15.0)), ((0.0, 44.0, -0.8), (-40.0, 0.0, 20.0)), ((0.0, 44.0, -0.8), (40.0, 0.0, 20.0))]
_TH_STAGE = _TH_HALL[:8] + [((0.0, 44.0, -0.8), (0.0, 62.0, 20.0)), ((0.0, 44.0, -0.8), (36.0, 44.0, 20.0)),
                            ((0.0, 44.0, -0.8), (-36.0, 44.0, 20.0)), ((0.0, 44.0, -0.8), (0.0, 44.0, 56.0)),
                            ((20.0, 58.0, 1.0), (-20.0, 30.0, 10.0))]
_TH_FOYER = [((0.0, -62.0, 1.7), (0.0, -44.0, 3.0)), ((0.0, -62.0, 1.7), (40.0, -50.0, 8.0)), ((0.0, -62.0, 1.7), (-40.0, -50.0, 8.0)),
             ((0.0, -46.0, 1.7), (0.0, -64.0, 10.0)), ((0.0, -54.0, 1.7), (0.0, -54.0, 20.0)), ((38.0, -37.5, 1.7), (38.0, -37.5, 34.0)),
             ((33.6, -42.4, 1.7), (40.0, -33.0, 6.0)), ((33.6, -32.6, 10.45), (40.0, -42.0, 9.0)), ((33.6, -32.6, 10.45), (30.0, -29.0, 10.0)),
             ((31.3, -30.4, 10.45), (34.0, -33.0, 10.0)), ((-33.6, -32.6, 24.45), (-40.0, -42.0, 22.0)), ((40.0, -40.0, 31.45), (34.0, -33.0, 31.0)),
             # r36: the towers are lifts' lobbies (no stairs): standing on the top lobby (r30's eye stood on a landing
             # 29.5 m up: inside the lobby's floor now), at the lift's doors on the floor and on a tier
             ((34.0, -34.0, 1.7), (40.0, -37.5, 1.5)), ((35.0, -37.5, 10.45), (40.0, -37.5, 10.0)),
             ((-35.0, -37.5, 17.45), (-40.0, -37.5, 17.0)), ((35.0, -37.5, 31.45), (40.0, -37.5, 31.0))]
for _k in ("cp_th_tiers", "cp_th_hall", "cp_th_proscenium"):
    VIEWS[_k] = ("interior", _TH_HALL)
_TH_ROOM = ("cp_th_hall", "cp_th_tiers", "cp_th_proscenium", "cp_th_curtains", "cp_th_stage", "cp_th_foyer", "cp_th_exterior")


def _solid(name, x, y, yaw, x0, x1, y0, y1, z0, z1):
    """a closed box, turned by yaw round (x, y): what stands there in the game and hides what is behind it"""
    from meshkit import Material
    m = Mesh(name)
    mat = Material(name, (0.5, 0.5, 0.5), double=True)
    co, si = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    c = [(x + px * co - py * si, y + px * si + py * co, pz) for pz in (z0, z1) for py in (y0, y1) for px in (x0, x1)]
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        a, b, d = (np.array(c[q[k]]) for k in (0, 1, 3))
        n = np.cross(b - a, d - a)
        m.add(mat, [c[i] for i in q], [tuple(n / np.linalg.norm(n))] * 4, [(0, 1, 2), (0, 2, 3)])
    return m


def _shafts(key):
    """r42: the lift's shaft that is cut out of a model, to the middle of its walls: the walls stand in the cut's edges and
    hide them in the game (the palace's walls round NCWE's lift) -- solid in the views."""
    if key in ("cp_snow_ground_lift", "cp_mountains_lift"):
        import m_snow as S
        yaw = (S.LIFT_GROUND if key == "cp_snow_ground_lift" else S.LIFT_MOUNTAINS)[1]
        co, si, L = math.cos(math.radians(-yaw)), math.sin(math.radians(-yaw)), S.LIFT
        return [_solid("shaft", L["x"] * co - L["y"] * si, L["x"] * si + L["y"] * co, L["yaw"] - yaw,
                       -L["half"], L["half"], -L["front"], L["back"], -40.0, 120.0)]
    if key == "cp_rotunda_vault":
        import m_rotunda as R
        w = R.WLS
        return [_solid("shaft", 0.0, 0.0, 0.0, w[0] - R.CX, w[1] - R.CX, w[2] - R.CY, w[3] - R.CY, -6.0, 40.0)]
    return []


def _th_lift_shafts():
    """r36: the towers' lifts' shafts (the project's, generator/build30_theater.py: the palace's walls round NCWE's common
    elevator, the tower's floor to its ceiling) -- solid in the views: the lobby floors end at them (their edges there
    are behind the shafts' walls, as in the game)."""
    import th_geom as TG
    from meshkit import Material
    m = Mesh("th_lift_shafts")
    mat = Material("th_lift_shaft", (0.5, 0.5, 0.5), double=True)
    for sx in (1.0, -1.0):
        xa, xb = sorted((sx * (TG.TW_LIFT_X - TG.TW_SHAFT[0]), sx * (TG.TW_LIFT_X + TG.TW_SHAFT[1])))
        ya, yb = TG.TW_LIFT_Y - TG.TW_SHAFT[2], TG.TW_LIFT_Y + TG.TW_SHAFT[2]
        za, zb = 0.0, TG.TW_TOP
        c = [(x, y, z) for z in (za, zb) for y in (ya, yb) for x in (xa, xb)]
        for q, n in (((0, 1, 3, 2), (0, 0, -1)), ((4, 6, 7, 5), (0, 0, 1)), ((0, 4, 5, 1), (0, -1, 0)),
                     ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (-1, 0, 0)), ((1, 5, 7, 3), (1, 0, 0))):
            m.add(mat, [c[i] for i in q], [n] * 4, [(0, 1, 2), (0, 2, 3)])
    return m
SCENES = {k: _TH_ROOM for k in _TH_ROOM}           # seen together (the foyer's doors open into the hall, the bridge's into
                                                   # the foyer: the outside is seen with what is in it)
VIEWS["cp_th_stage"] = ("interior", _TH_STAGE)
VIEWS["cp_th_foyer"] = ("interior", _TH_FOYER)
for _k in ("cp_th_seats_stalls_a", "cp_th_seats_stalls_b", "cp_th_seats_tiers_a", "cp_th_seats_tiers_b"):
    VIEWS[_k] = ("above",)


def tri_soup(m):
    P_all, T_all, dbl, mat_of = [], [], [], []
    off = 0
    for mn, (P, N, U, T, _) in m.parts.items():
        P = np.concatenate(P)
        T = np.concatenate(T)
        P_all.append(P)
        T_all.append(T + off)
        off += len(P)
        dbl.append(np.full(len(T), bool(m.mats[mn].double)))
        mat_of += [mn] * len(T)
    return np.concatenate(P_all), np.concatenate(T_all), np.concatenate(dbl), np.array(mat_of)


def directions(n=48):
    out = []
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(1 - z * z)
        out.append(np.array([r * math.cos(ga * i), r * math.sin(ga * i), z]))
    return out


def _raster(sx, sy, sd, T, ok, seen_ok, shade, res, persp):
    """sx, sy: screen coordinates per vertex; sd: depth per vertex (perspective: 1/Z, interpolated, nearer = bigger)."""
    A, B, C = T[:, 0], T[:, 1], T[:, 2]
    xa, xb, xc = sx[A], sx[B], sx[C]
    ya, yb, yc = sy[A], sy[B], sy[C]
    da, db, dc = sd[A], sd[B], sd[C]
    lo_x = np.minimum(np.minimum(xa, xb), xc)
    hi_x = np.maximum(np.maximum(xa, xb), xc)
    lo_y = np.minimum(np.minimum(ya, yb), yc)
    hi_y = np.maximum(np.maximum(ya, yb), yc)
    ok = ok & (hi_x >= 0) & (lo_x < res) & (hi_y >= 0) & (lo_y < res)
    x0 = np.clip(np.floor(lo_x), 0, res - 1).astype(np.int64)
    x1 = np.clip(np.floor(hi_x), 0, res - 1).astype(np.int64)
    y0 = np.clip(np.floor(lo_y), 0, res - 1).astype(np.int64)
    y1 = np.clip(np.floor(hi_y), 0, res - 1).astype(np.int64)
    span = np.maximum(x1 - x0, y1 - y0) + 1
    area = (xb - xa) * (yc - ya) - (xc - xa) * (yb - ya)
    ok &= np.abs(area) > 1e-12
    zf = np.full(res * res, np.inf)
    zbk = np.full(res * res, np.inf)
    tbk = np.full(res * res, -1, dtype=np.int64)
    shf = np.zeros(res * res)
    s, lo = 1, 0
    while lo < res + 1:
        sel = np.where(ok & (span > lo) & (span <= s))[0]
        if len(sel):
            oy, ox = np.mgrid[0:s, 0:s]
            ox = ox.reshape(-1)[None, :]
            oy = oy.reshape(-1)[None, :]
            for chunk in np.array_split(sel, max(1, int(len(sel) * s * s // 3_000_000) + 1)):
                qx = x0[chunk][:, None] + ox
                qy = y0[chunk][:, None] + oy
                valid = (qx <= x1[chunk][:, None]) & (qy <= y1[chunk][:, None])
                cx = qx + 0.5
                cy = qy + 0.5
                ar = area[chunk][:, None]
                w0 = ((xb[chunk][:, None] - cx) * (yc[chunk][:, None] - cy) - (xc[chunk][:, None] - cx) * (yb[chunk][:, None] - cy)) / ar
                w1 = ((xc[chunk][:, None] - cx) * (ya[chunk][:, None] - cy) - (xa[chunk][:, None] - cx) * (yc[chunk][:, None] - cy)) / ar
                w2 = 1.0 - w0 - w1
                # r30: a little slack on the edges -- two triangles sharing an edge through a pixel's centre both
                # missed it by rounding (cracks along a quad's diagonal read as holes behind a landing's underside)
                ins = valid & (w0 >= -1e-5) & (w1 >= -1e-5) & (w2 >= -1e-5)
                dep = w0 * da[chunk][:, None] + w1 * db[chunk][:, None] + w2 * dc[chunk][:, None]
                if persp:
                    dep = 1.0 / np.maximum(dep, 1e-9)
                idx = qy * res + qx
                tid = np.broadcast_to(chunk[:, None], idx.shape)
                good = ins & seen_ok[chunk][:, None]
                bad = ins & ~seen_ok[chunk][:, None]
                if good.any():
                    ii, dd, tt = idx[good], dep[good], tid[good]
                    np.minimum.at(zf, ii, dd)
                    hit = dd <= zf[ii] + 1e-12
                    shf[ii[hit]] = shade[tt[hit]]
                if bad.any():
                    ii, dd, tt = idx[bad], dep[bad], tid[bad]
                    np.minimum.at(zbk, ii, dd)
                    hit = dd <= zbk[ii] + 1e-12
                    tbk[ii[hit]] = tt[hit]
        lo = s
        s *= 2
    return zf, zbk, tbk, shf


def render_ortho(P, T, dbl, cam, res):
    d = -cam
    up = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.95 else np.array([1.0, 0.0, 0.0])
    r = np.cross(d, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    c = (P.min(axis=0) + P.max(axis=0)) / 2
    R = float(np.linalg.norm(P - c, axis=1).max()) * 1.02 or 1.0
    sx = ((P - c) @ r + R) / (2 * R) * res
    sy = ((P - c) @ u + R) / (2 * R) * res
    sd = (P - c) @ d
    A, B, C = T[:, 0], T[:, 1], T[:, 2]
    fn = np.cross(P[B] - P[A], P[C] - P[A])
    fl = np.linalg.norm(fn, axis=1)
    ok = fl > 1e-12
    seen_ok = ((fn @ d) < 0) | dbl
    shade = np.abs(fn @ d) / np.maximum(fl, 1e-12)
    return _raster(sx, sy, sd, T, ok, seen_ok, shade, res, False)


def render_persp(P, T, dbl, eye, target, res, fov=100.0):
    """r30: triangles crossing the near plane are clipped to it (they were dropped whole: a wall or underside right by an
    eye -- the opera house's tiers seen from their own corridors -- vanished and what lay behind it showed as holes).
    The pieces keep their triangle's id, front/back and shade."""
    eye = np.asarray(eye, float)
    d = np.asarray(target, float) - eye
    d /= np.linalg.norm(d)
    up = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.95 else np.array([1.0, 0.0, 0.0])
    r = np.cross(d, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    near = 0.05
    A, B, C = T[:, 0], T[:, 1], T[:, 2]
    fn = np.cross(P[B] - P[A], P[C] - P[A])
    fl = np.linalg.norm(fn, axis=1)
    to_eye = eye - P[A]
    seen_ok = ((fn * to_eye).sum(axis=1) > 0) | dbl
    shade = np.abs((fn * to_eye).sum(axis=1)) / np.maximum(fl * np.linalg.norm(to_eye, axis=1), 1e-12)
    Zv = (P - eye) @ d
    zin = Zv > near
    full = zin[A] & zin[B] & zin[C]
    part = (zin[A] | zin[B] | zin[C]) & ~full & (fl > 1e-12)
    newP, newT, newid = [], [], []
    base = len(P)
    for t in np.where(part)[0]:
        poly = [P[i] for i in T[t]]
        zs = [Zv[i] for i in T[t]]
        out = []
        for k in range(3):
            pa, pb, za, zb = poly[k], poly[(k + 1) % 3], zs[k], zs[(k + 1) % 3]
            if za > near:
                out.append(pa)
            if (za > near) != (zb > near):
                f = (near + 1e-6 - za) / (zb - za)
                out.append(pa + (pb - pa) * f)
        for k in range(1, len(out) - 1):
            i0 = base + len(newP)
            newP += [out[0], out[k], out[k + 1]]
            newT.append((i0, i0 + 1, i0 + 2))
            newid.append(t)
    keep = np.where(full)[0]
    ids = np.concatenate([keep, np.array(newid, dtype=np.int64)]) if newid else keep
    if newP:
        P2 = np.vstack([P, np.array(newP)])
        T2 = np.vstack([T[keep], np.array(newT, dtype=np.int64)])
    else:
        P2, T2 = P, T[keep]
    V = P2 - eye
    X, Y, Z = V @ r, V @ u, V @ d
    f = (res / 2.0) / math.tan(math.radians(fov) / 2)
    Zs = np.maximum(Z, near)
    sx = res / 2.0 + f * X / Zs
    sy = res / 2.0 + f * Y / Zs
    sd = 1.0 / Zs
    ok = fl[ids] > 1e-12
    zf, zbk, tbk, shf = _raster(sx, sy, sd, T2, ok, seen_ok[ids], shade[ids], res, True)
    if len(ids):
        tbk = np.where(tbk >= 0, ids[np.maximum(tbk, 0)], -1)
    return zf, zbk, tbk, shf


def cameras(P, key, ndir=48):
    pol = VIEWS.get(key, ("prop",))
    kind = pol[0]
    lo, hi = P.min(axis=0), P.max(axis=0)
    c = (lo + hi) / 2
    floor = min(0.0, lo[2])
    Rxy = float(np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]).max())
    out = []
    min_elev = {"allround": -90.0, "above": 5.0, "backdrop": -15.0, "below": -90.0}.get(kind, -5.0)
    for cam in (directions(ndir) if kind != "interior" else []):     # r30: an interior is only seen from within
        elev = math.degrees(math.asin(max(-1.0, min(1.0, cam[2]))))
        if elev < min_elev or (kind == "below" and elev > -5.0):
            continue
        if kind == "backdrop":
            az = math.degrees(math.atan2(cam[1], cam[0])) % 360.0
            if abs(((az - pol[1]) + 180.0) % 360.0 - 180.0) > 75.0 or elev > 45.0:
                continue
        out.append(("ortho", cam, elev))
    if kind in ("prop", "inside", "backdrop", "allround"):
        eye_z = floor + 1.7
        for dist in (Rxy + 1.2, Rxy + 5.0):
            for k in range(12):
                a = 2 * math.pi * (k + 0.5) / 12
                if kind == "backdrop":
                    az = math.degrees(a)
                    if abs(((az - pol[1]) + 180.0) % 360.0 - 180.0) > 60.0:
                        continue
                eye = np.array([c[0] + dist * math.cos(a), c[1] + dist * math.sin(a), eye_z])
                tz = max(min(c[2], hi[2]), eye_z - 0.5) if hi[2] - floor < 3.0 else c[2]
                out.append(("eye", (eye, np.array([c[0], c[1], tz])), math.degrees(math.atan2(tz - eye_z, dist))))
                if hi[2] - floor > 4.0:   # tall: also look up at the top
                    out.append(("eye", (eye, np.array([c[0], c[1], hi[2] - 0.3])),
                                math.degrees(math.atan2(hi[2] - 0.3 - eye_z, dist))))
    if kind in ("inside", "interior"):
        for eye, tgt in pol[1]:
            out.append(("eye", (np.array(eye), np.array(tgt)), 0.0))
    return out




def holes(m, key, res, ndir, scene=None):
    """The share of pixels where a back face of a one-sided material is the nearest surface. scene: other models seen
    together with this one (r30: the opera house's hall, tiers, proscenium, curtains and stage are seen as one room:
    each hides the others' backs) -- they hide its faces, only its own back faces count."""
    P, T, dbl, mat_of = tri_soup(m)
    own = len(T)
    if scene:
        Ps, Ts, ds, ms = [P], [T], [dbl], [mat_of]
        off = len(P)
        for o in scene:
            P2, T2, d2, m2 = tri_soup(o)
            Ps.append(P2)
            Ts.append(T2 + off)
            ds.append(d2)
            ms.append(m2)
            off += len(P2)
        P, T, dbl, mat_of = np.concatenate(Ps), np.concatenate(Ts), np.concatenate(ds), np.concatenate(ms)
    tot_h = tot_c = 0
    by_mat = {}
    for kind, cam, elev in cameras(tri_soup(m)[0], key, ndir):
        if kind == "ortho":
            zf, zbk, tbk, shf = render_ortho(P, T, dbl, cam, res)
        else:
            zf, zbk, tbk, shf = render_persp(P, T, dbl, cam[0], cam[1], res)
        hole = np.isfinite(zbk) & (zbk < zf - 0.002) & (tbk >= 0) & (tbk < own)
        tot_h += int(hole.sum())
        tot_c += int((np.isfinite(zf) | np.isfinite(zbk)).sum())
        for t in tbk[hole]:
            if t >= 0:
                by_mat[mat_of[t]] = by_mat.get(mat_of[t], 0) + 1
    return tot_h / max(tot_c, 1), tot_h, by_mat


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", type=int, default=192)
    ap.add_argument("--dirs", type=int, default=32)
    ap.add_argument("--only", default=None)
    a = ap.parse_args()
    only = set(a.only.split(",")) if a.only else None
    fails = n = 0
    print("== models: winding and culled views (res %d, %d directions + eye height)" % (a.res, a.dirs))
    for modname in MODULES:
        mods = models_of(modname)
        for key, m in mods.items():
            if only and key not in only:
                continue
            n += 1
            wd = winding_disagreements(m)
            wl = WINDING_LIMITS.get(key, 0)
            scene = [mods[k] for k in SCENES.get(key, ()) if k in mods and k != key]
            if key in _TH_ROOM:
                scene.append(_th_lift_shafts())
            scene += _shafts(key)
            share, px, by_mat = holes(m, key, a.res, a.dirs, scene)
            lim, why = LIMITS.get(key, (0.0005, ""))
            ok = wd <= wl and share <= lim
            fails += not ok
            worst = ", ".join("%s %d px" % kv for kv in sorted(by_mat.items(), key=lambda kv: -kv[1])[:3])
            print("  %s %-28s holes %.3f%% (limit %.2f%%)%s; winding: %d against its normals (limit %d)%s" % (
                "PASS" if ok else "FAIL", key, 100 * share, 100 * lim, (" -- " + worst) if px else "", wd, wl,
                (" [" + why + "]") if why and px else ""), flush=True)
    print("models: %d checked, %d failed" % (n, fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
