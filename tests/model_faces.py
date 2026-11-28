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

MODULES = ["m_xmas", "m_xmas2", "m_pool", "m_skydome", "m_dome", "m_snow", "m_snowman", "m_spa", "m_rotunda"]
LIMITS = {   # model: (largest hole share, why it may show some)
    "cp_fire_pit": (0.008, "the stone ring flattened where it meets the floor (seen only from under the floor)"),
    "cp_ice_crystals": (0.002, "the crystals' feet at the floor"),
    "cp_pine": (0.005, "snow pads on the branches seen from under them (the needles behind are two-sided)"),
    "cp_snow_ground_1": (0.003, "the ground's cut edges at the realm's walls"),
    "cp_snow_ground_2": (0.003, "the ground's cut edges at the realm's walls"),
    "cp_snow_ground_3": (0.003, "the ground's cut edges at the realm's walls"),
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
    "cp_rotunda_vault": ("below",), "cp_xmas_skirt": ("above",), "cp_xmas_dais": ("above",), "cp_snow_ground_1": ("above",),
    "cp_snow_ground_2": ("above",), "cp_snow_ground_3": ("above",), "cp_duckboard": ("above",),
    # the snow realm's backdrop: seen from the realm (west of it, -x) only
    "cp_mountains_1": ("backdrop", 180.0), "cp_mountains_2": ("backdrop", 180.0), "cp_mountains_3": ("backdrop", 180.0),
    # the igloo: walked round and into
    "cp_igloo": ("inside", [((0.0, 0.0, 1.5), (0.0, 3.0, 1.2)), ((0.0, 0.0, 1.5), (0.0, -3.0, 1.0)),
                            ((0.0, 0.0, 1.5), (3.0, 0.0, 1.0)), ((0.0, 0.0, 1.5), (-3.0, 0.0, 1.0)),
                            ((0.0, 0.0, 1.5), (0.0, 0.0, 3.0)), ((0.0, 4.2, 1.2), (0.0, 0.0, 1.0))]),
}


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
                ins = valid & (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9)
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
    eye = np.asarray(eye, float)
    d = np.asarray(target, float) - eye
    d /= np.linalg.norm(d)
    up = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.95 else np.array([1.0, 0.0, 0.0])
    r = np.cross(d, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    V = P - eye
    X, Y, Z = V @ r, V @ u, V @ d
    f = (res / 2.0) / math.tan(math.radians(fov) / 2)
    near = 0.05
    Zs = np.maximum(Z, near)
    sx = res / 2.0 + f * X / Zs
    sy = res / 2.0 + f * Y / Zs
    sd = 1.0 / Zs
    A, B, C = T[:, 0], T[:, 1], T[:, 2]
    fn = np.cross(P[B] - P[A], P[C] - P[A])
    fl = np.linalg.norm(fn, axis=1)
    ok = (fl > 1e-12) & (Z[A] > near) & (Z[B] > near) & (Z[C] > near)
    to_eye = eye - P[A]
    seen_ok = ((fn * to_eye).sum(axis=1) > 0) | dbl
    shade = np.abs((fn * to_eye).sum(axis=1)) / np.maximum(fl * np.linalg.norm(to_eye, axis=1), 1e-12)
    return _raster(sx, sy, sd, T, ok, seen_ok, shade, res, True)


def cameras(P, key, ndir=48):
    pol = VIEWS.get(key, ("prop",))
    kind = pol[0]
    lo, hi = P.min(axis=0), P.max(axis=0)
    c = (lo + hi) / 2
    floor = min(0.0, lo[2])
    Rxy = float(np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]).max())
    out = []
    min_elev = {"allround": -90.0, "above": 5.0, "backdrop": -15.0, "below": -90.0}.get(kind, -5.0)
    for cam in directions(ndir):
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
    if kind == "inside":
        for eye, tgt in pol[1]:
            out.append(("eye", (np.array(eye), np.array(tgt)), 0.0))
    return out




def holes(m, key, res, ndir):
    P, T, dbl, mat_of = tri_soup(m)
    tot_h = tot_c = 0
    by_mat = {}
    for kind, cam, elev in cameras(P, key, ndir):
        if kind == "ortho":
            zf, zbk, tbk, shf = render_ortho(P, T, dbl, cam, res)
        else:
            zf, zbk, tbk, shf = render_persp(P, T, dbl, cam[0], cam[1], res)
        hole = np.isfinite(zbk) & (zbk < zf - 0.002)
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
        for key, m in models_of(modname).items():
            if only and key not in only:
                continue
            n += 1
            wd = winding_disagreements(m)
            wl = WINDING_LIMITS.get(key, 0)
            share, px, by_mat = holes(m, key, a.res, a.dirs)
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
