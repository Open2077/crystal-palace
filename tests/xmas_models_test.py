"""xmas_models_test (r35): the candy canes' stripes and the bows, as the owner asked for them.

The owner (2026-12-01): "fix the candy cains having pixelated stripes around it also fix the bowties not looking like
bowties on the candy canes and presents". Two checks on the models (generator/models/m_xmas2.py, m_xmas.py, bowkit.py):
  stripes: every vertex of the giant candy cane's red and green stripes lies inside its stripe's band of the helix
           (q = the angle's turn + the height / the pitch): the stripes' edges ARE helices. r29's cane gave each quad of a
           36-sided tube one stripe's colour, so its stripes' vertices stood up to a quad (1/36 of a turn and a ring's
           rise) outside their band (0.028 of a turn) -- the staircase the owner saw. Its stripes also meet edge to edge (no cracks).
  bows:    seen from its front, each wing of a bow is a filled petal of ribbon (most of the wing's box covered), wider at
           its end than at the knot; r29's were round wires bent into an arc (an outline: little of the box covered).
           The cane's (bowkit.bow_front), a giant present's and a tree present's (bowkit.bow_top, seen from the side).
           Every present with nothing stacked on it has its bow; the three hat boxes too.
Run alone: python3 tests/xmas_models_test.py [--old <m_xmas2.py of r29..r34>]  (the old model must fail the stripes)
"""
import contextlib
import importlib.util
import io
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(HERE, "..", "generator", "models")
sys.path.insert(0, MODELS_DIR)

results = []


def ok(name, cond, detail=None):
    results.append((name, bool(cond)))
    print("  %s  %s%s" % ("PASS" if cond else "FAIL", name, "" if cond or detail is None else "  -- %s" % (detail,)))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(mod)
    return mod


def part(mesh, mname):
    P_, N_, U_, T_, _ = mesh.parts[mname]
    return np.concatenate(P_), np.concatenate(T_)


def stripes(m2, label):
    """the shaft's stripe vertices against their bands: the worst overshoot, in turns"""
    cane = m2.cane()
    top = m2.CANE_H - m2.HOOK_R - m2.CANE_R
    pitch = 1.1
    F = m2.frames([(0.0, 0.0, 0.0), (0.0, 0.0, 1.0)])
    nn, bb = F[0][2], F[0][3]
    bands = {"xmas_cane_red": [(0.0, 0.30), (0.55, 0.62)], "xmas_cane_green": [(0.36, 0.41)]}
    worst = 0.0
    n = 0
    for mname, bl in bands.items():
        P, T = part(cane, mname)
        for p in P:
            z = p[2]
            if not (0.3 < z < top - 0.7) or abs(math.hypot(p[0], p[1]) - m2.CANE_R) > 1e-6:
                continue                                 # the shaft only (under the bow's band; the hook turns the frame)
            d = np.array([p[0], p[1], 0.0]) / math.hypot(p[0], p[1])
            a = math.atan2(float(np.dot(d, bb)), float(np.dot(d, nn)))
            q = (a / (2 * math.pi) + z / pitch) % 1.0
            off = min(max(q0 - (q + k), 0.0, (q + k) - q1) for q0, q1 in bl for k in (-1.0, 0.0, 1.0))   # round the turn
            worst = max(worst, off)
            n += 1
    return worst, n, cane


def seams(cane):
    """every edge vertex of a stripe has its neighbour stripe's vertex at the same place (no cracks between stripes)"""
    pts = {}
    for mname in ("xmas_cane_red", "xmas_cane_green", "xmas_cane_white"):
        P, _ = part(cane, mname)
        for p in P:
            pts.setdefault(tuple(np.round(p, 6)), set()).add(mname)
    return pts


def coverage(mesh, mname, R, x_lo, res=160):
    """the bow seen along R's second row (its front): the share of the right wing's box (x > x_lo, in the bow's frame)
    the ribbon covers, and its height near the knot and at the end"""
    P, T = part(mesh, mname)
    Q = P @ R.T                                          # into the bow's frame: x the spread, y the front, z up
    tri = Q[T]
    keep = tri[:, :, 0].min(axis=1) > x_lo - 0.5
    tri = tri[keep]
    wing = Q[Q[:, 0] > x_lo]
    x0, x1 = x_lo, wing[:, 0].max()
    z0, z1 = wing[:, 2].min(), wing[:, 2].max()
    W, H = res, max(8, int(res * (z1 - z0) / max(x1 - x0, 1e-6)))
    img = np.zeros((H, W), dtype=bool)
    xs = x0 + (np.arange(W) + 0.5) * (x1 - x0) / W
    zs = z0 + (np.arange(H) + 0.5) * (z1 - z0) / H
    X, Z = np.meshgrid(xs, zs)
    for t in tri:
        a, b, c = t[0][[0, 2]], t[1][[0, 2]], t[2][[0, 2]]
        lo, hi = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
        if hi[0] < x0 or lo[0] > x1:
            continue
        m = (X >= lo[0]) & (X <= hi[0]) & (Z >= lo[1]) & (Z <= hi[1])
        if not m.any():
            continue
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-14:
            continue
        w1 = ((X - a[0]) * (c[1] - a[1]) - (Z - a[1]) * (c[0] - a[0])) / d
        w2 = ((b[0] - a[0]) * (Z - a[1]) - (b[1] - a[1]) * (X - a[0])) / d
        img |= m & (w1 >= -1e-9) & (w2 >= -1e-9) & (w1 + w2 <= 1 + 1e-9)
    col = img.sum(axis=0) * (z1 - z0) / H                # the covered height in each column
    near = col[: max(1, W // 8)].mean()
    end = col[int(W * 0.7): int(W * 0.85)].mean()
    return img.mean(), near, end


def tunnel_clearance(m1, label):
    """r36: the train through the tunnel (cp_xmas_decor's lining, its inside): every car slid along the track through it,
    each vertex of the car inside the tunnel's angle tested against the lining's cross-section there (the polygon of the
    lining's arch and the snow under it). Returns the least clearance (m; negative: through the lining), the car and the
    vertices tested."""
    with contextlib.redirect_stdout(io.StringIO()):
        dec = m1.decor()
        cars = [m1.loco(), m1.tender()] + [m1.car(k) for k in ("gondola", "coach", "caboose")]
    P_, _ = part(dec, "xmas_snow_shade")
    R, DH, RT = m1.TRACK_R, m1.DAIS_H, m1.RAIL_TOP
    th_all = np.arctan2(P_[:, 1], P_[:, 0])
    # the lining's slices: its vertices grouped by angle (each slice an arch from the outside's foot over to the inside's)
    order = np.argsort(th_all, kind="stable")
    slices, cur = [], [order[0]]
    for a_, b_ in zip(order[:-1], order[1:]):
        if abs(th_all[b_] - th_all[a_]) < 1e-6:
            cur.append(b_)
        else:
            slices.append(cur)
            cur = [b_]
    slices.append(cur)
    prof = []
    for sl in slices:
        pts = P_[sl]
        u = np.hypot(pts[:, 0], pts[:, 1]) - R
        h = pts[:, 2] - DH
        ang = np.arctan2(h, u - (u.max() + u.min()) / 2.0)
        k = np.argsort(ang)
        prof.append((float(th_all[sl[0]]), u[k], h[k]))
    ths = np.array([p_[0] for p_ in prof])
    th_lo, th_hi = ths.min(), ths.max()
    worst, worst_car, n = 9.0, None, 0
    for cm in cars:
        V = np.concatenate([np.concatenate(p_[0]) for p_ in cm.parts.values()]).reshape(-1, 3)
        half = max(abs(V[:, 0].min()), abs(V[:, 0].max())) / R
        for thc in np.arange(th_lo - half - 0.02, th_hi + half + 0.02, 0.01):
            # the client's placing: the car's middle on the track's circle at thc, its +x along the way (yaw thc + 90),
            # so its +y points in to the tree; z from the rails' tops
            tx, ty = -math.sin(thc), math.cos(thc)
            rx, ry = -math.cos(thc), -math.sin(thc)
            wx = R * math.cos(thc) + V[:, 0] * tx + V[:, 1] * rx
            wy = R * math.sin(thc) + V[:, 0] * ty + V[:, 1] * ry
            wz = RT + V[:, 2]
            th = np.arctan2(wy, wx)
            inside = (th >= th_lo) & (th <= th_hi)
            if not inside.any():
                continue
            u = np.hypot(wx[inside], wy[inside]) - R
            h = wz[inside] - DH
            idx = np.clip(np.searchsorted(ths, th[inside]), 0, len(prof) - 1)
            for si in np.unique(idx):
                sel = idx == si
                _, pu, ph = prof[si]
                # the arch's polyline: its distance to each point, and whether the point is under it (inside)
                qu, qh = u[sel][:, None], h[sel][:, None]
                au, ah, bu, bh = pu[:-1][None, :], ph[:-1][None, :], pu[1:][None, :], ph[1:][None, :]
                du, dh = bu - au, bh - ah
                t = np.clip(((qu - au) * du + (qh - ah) * dh) / np.maximum(du * du + dh * dh, 1e-12), 0.0, 1.0)
                d = np.sqrt((qu - au - t * du) ** 2 + (qh - ah - t * dh) ** 2).min(axis=1)
                # inside: a ray up from the point crosses the arch once (the polygon closed by the snow at h 0)
                crosses = (((au <= qu) & (qu < bu)) | ((bu <= qu) & (qu < au)))
                hx = ah + (qu - au) * dh / np.where(np.abs(du) < 1e-12, 1e-12, du)
                above = (crosses & (hx > qh)).sum(axis=1)
                d = np.where(above % 2 == 1, d, -d)
                n += len(d)
                if d.min() < worst:
                    worst, worst_car = float(d.min()), cm.name
    return worst, worst_car, n


def main(argv):
    m2_path = os.path.join(MODELS_DIR, "m_xmas2.py")
    old = argv[argv.index("--old") + 1] if "--old" in argv else None
    print("== r35: the candy canes' stripes and the bows (tests/xmas_models_test.py)")
    import bowkit
    from meshkit import Mesh
    m2 = load(old or m2_path, "m_xmas2_t")
    worst, n, cane = stripes(m2, "cane")
    ok("the candy cane's stripes are helices: its %d red and green shaft vertices inside their bands (the worst %.5f of a "
       "turn out; r29's 36-sided quads stood up to 0.028 out)" % (n, worst), n > 500 and worst < 1e-4, worst)
    I3 = np.eye(3)
    if old:
        # r29..r34's bow on the cane: round wires bent into arcs (and two rods): seen from the front, an outline
        m = Mesh("t")
        m2.bow(m, cane.mats["xmas_satin_red"], (0.0, 0.0, 0.0), 0.38)
        cov, near, end = coverage(m, "xmas_satin_red", I3, 0.06)
        ok("the cane's bow from the front: its wing a filled petal of ribbon (%.0f%% of the wing's box covered)" % (cov * 100),
           cov > 0.45, cov)
        return
    # the dais's four little canes (cp_xmas_decor): smooth and striped the same way (r29's: eight-sided red and cream rings)
    m1d = load(os.path.join(MODELS_DIR, "m_xmas.py"), "m_xmas_d")
    with contextlib.redirect_stdout(io.StringIO()):
        dec = m1d.decor()
    worst_d, n_d, sides = 0.0, 0, 0
    F0 = m2.frames([(0.0, 0.0, 0.0), (0.0, 0.0, 1.0)])
    nn0, bb0 = F0[0][2], F0[0][3]
    for k in range(4):
        tha = 2 * math.pi * k / 4 + 1.2
        rr = m1d.TRACK_R - 1.05
        cx, cy = rr * math.cos(tha), rr * math.sin(tha)
        for mname, bl in (("xmas_cane_red", [(0.0, 0.30), (0.55, 0.62)]), ("xmas_cane_green", [(0.36, 0.41)])):
            if mname not in dec.parts:
                worst_d = 1.0
                continue
            P, _ = part(dec, mname)
            for p_ in P:
                h = math.hypot(p_[0] - cx, p_[1] - cy)
                z = p_[2] - m1d.DAIS_H
                if abs(h - 0.035) > 1e-6 or not (0.05 < z < 0.75):
                    continue
                d = np.array([(p_[0] - cx) / h, (p_[1] - cy) / h, 0.0])
                q = (math.atan2(float(np.dot(d, bb0)), float(np.dot(d, nn0))) / (2 * math.pi) + z / 0.24) % 1.0
                worst_d = max(worst_d, min(max(q0 - (q + j), 0.0, (q + j) - q1) for q0, q1 in bl for j in (-1.0, 0.0, 1.0)))
                n_d += 1
    ok("the dais's four little canes: their stripes helices too (%d vertices, the worst %.5f of a turn out) on smooth tubes "
       "(r29's: eight-sided red and cream rings)" % (n_d, worst_d), n_d > 400 and worst_d < 1e-4, worst_d)
    # r36: "XMAS TRAIN - INCREASE SIZE OF TUNNEL" -- the whole train passes inside the tunnel with room; r29's arch
    # (0.70 x 0.95 over the snow) did not clear it
    worst_t, car_t, n_t = tunnel_clearance(m1d, "r36")
    ok("the train through the tunnel (%.2f x %.2f, %.2f m long): every car slid through it inside the lining with %.0f cm to "
       "spare at the closest (%s; %d vertex places)" % (m1d.TUN_A, m1d.TUN_B, 2 * m1d.TUN_TH * m1d.TRACK_R, worst_t * 100,
                                                         car_t, n_t), n_t > 100000 and worst_t >= 0.05, (worst_t, car_t))
    m1o = load(os.path.join(MODELS_DIR, "m_xmas.py"), "m_xmas_old")
    m1o.TUN_A, m1o.TUN_B, m1o.TUN_OFF, m1o.TUN_TH = 0.70, 0.95, 0.0, 0.22
    worst_o, car_o, _ = tunnel_clearance(m1o, "r29")
    ok("...where r29's arch (0.70 x 0.95, centred on the track) would not clear it: %s %.0f cm through its lining" % (
       car_o, -worst_o * 100), worst_o < -0.2, (worst_o, car_o))
    pts = seams(cane)
    edges = [k for k, v in pts.items() if len(v) > 1]
    ok("...and meet edge to edge: %d stripe-edge vertices each shared by both stripes at the same place" % len(edges),
       len(edges) > 1000)
    # every bow the models make (the cane's, the giant presents', the tree's presents' and hat boxes'), made again on its
    # own without its tails and seen from its front (the cane's) or its side (the presents'): a filled petal of ribbon
    m1 = load(os.path.join(MODELS_DIR, "m_xmas.py"), "m_xmas_t")
    calls = {"front": [], "top_giant": [], "top_tree": []}

    def spy(real, key):
        def f(*a, **k):
            calls[key].append((a, k))
            return real(*a, **k)
        return f
    m2.bow_front, m2.bow_top, m1.bow_top = spy(bowkit.bow_front, "front"), spy(bowkit.bow_top, "top_giant"), spy(bowkit.bow_top, "top_tree")
    with contextlib.redirect_stdout(io.StringIO()):
        m2.cane()
        m2.presents_giant()
        _, n_pr = m1.presents()
    worst = {}
    for key, cl in calls.items():
        for a, k in cl:
            L = a[3]
            k2 = dict(k)
            k2.update(yaw=0.0, tails=False)
            m = Mesh("t")
            (bowkit.bow_front if key == "front" else bowkit.bow_top)(m, a[1], (0.0, 0.0, 0.0), L, **k2)
            Wt = k.get("W") or (0.62 if key == "front" else 0.6) * L
            cov, near, end = coverage(m, a[1].name, I3, 0.55 * 0.48 * Wt)
            bad = cov < 0.45 or end < 0.33 * L or (key == "front" and end < 1.2 * near)
            w = worst.get(key)
            if w is None or cov < w[0] or bad:
                worst[key] = (round(float(cov), 3), round(float(near / L), 3), round(float(end / L), 3), bad or (w and w[3]))
    ok("the cane's bow from the front: a ribbon bow -- each wing a filled petal (%.0f%% of its box covered), pinched by the "
       "knot (%.2f L high there, %.2f L at its end)" % (worst["front"][0] * 100, worst["front"][1], worst["front"][2]),
       len(calls["front"]) == 1 and not worst["front"][3], worst.get("front"))
    for key, label in (("top_giant", "the giant presents' bows"), ("top_tree", "the tree's presents' and hat boxes' bows")):
        ok("%s from the side: ribbon loops -- each wing a filled petal (at least %.0f%% of its box), %.2f L high at its end" % (
           label, worst[key][0] * 100, worst[key][2]), calls[key] and not worst[key][3], worst.get(key))
    ok("every present with nothing stacked on it has its bow: the tree's %d bows for %d presents and hat boxes; the giant "
       "stack's %d (its top and the two at its foot, the top's the biggest: %.2f m)" % (
           len(calls["top_tree"]), n_pr, len(calls["top_giant"]), max(a[3] for a, _ in calls["top_giant"])),
       n_pr - 8 <= len(calls["top_tree"]) <= n_pr and len(calls["top_giant"]) == 3 and
       max(a[3] for a, _ in calls["top_giant"]) > 0.4, (len(calls["top_tree"]), n_pr))


if __name__ == "__main__":
    main(sys.argv)
    fails = sum(1 for _, c in results if not c)
    print("xmas models: %d checked, %d failed" % (len(results), fails))
    sys.exit(1 if fails else 0)
