"""plan_terrarium_routes (r23): make the Terrarium animals' routes (terrarium_routes.json "routes") from their "spec".

  python3 plan_terrarium_routes.py ../world/crystal_palace.layout.json terrarium_routes.json [map.png]

Needs numpy and scipy (and Pillow for the picture). The map is the one the last build read off the Terrarium (the
layout's r23 wildlife map), so after moving a palm: build, plan, build again (build23.py checks every route against
what stands there and stops the build on a route that fails).

A snake's loop: a Catmull-Rom curve through its "via" points, then relaxed as an elastic band on a clearance grid --
smooth (bending), evenly spaced at 0.5 m, at least "margin" clear of everything it keeps off, curvature under
1 / "rmin", optionally pulled toward the drawn shape ("anchor") -- and kept SNAKE_APART off the snakes planned before
it. An iguana's polygon: the shortest clear way (A* on the grid, "margin" clear) between its "via" points, cut into
straight legs wherever a straight line is clear. Every route is then checked as the build checks it.
"""
import heapq
import json
import math
import os
import sys

import numpy as np
from scipy import ndimage, optimize

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrarium_lib as TL  # noqa: E402

RES = 0.1               # m per grid cell
RU = 424.5              # the radius the grid's u (arc metres) is measured along


class Grid:
    def __init__(self, mp, walk_ok, extra=()):
        b = mp.bounds
        self.th0 = b[0] - 0.6
        self.r0 = b[2] - 0.6
        self.nu = int(math.radians(b[1] - b[0] + 1.2) * RU / RES) + 1
        self.nv = int((b[3] - b[2] + 1.2) / RES) + 1
        u = np.arange(self.nu) * RES
        v = self.r0 + np.arange(self.nv) * RES
        TH = self.th0 + np.degrees(u / RU)[:, None] + 0 * v[None, :]
        R = v[None, :] + 0 * TH
        F = (TH < b[0]) | (TH > b[1]) | (R < b[2]) | (R > b[3])
        for (a0, a1, r0, r1) in mp.ponds:
            F |= (TH >= a0) & (TH <= a1) & (R >= r0) & (R <= r1)
        if not walk_ok:
            F |= (R >= mp.walk[0]) & (R <= mp.walk[1])
        X, Y = R * np.cos(np.radians(TH)), R * np.sin(np.radians(TH))
        for (ox, oy), rad, _ in list(mp.obstacles) + [((x, y), rad, n) for (x, y, rad, n) in extra]:
            F |= (X - ox) ** 2 + (Y - oy) ** 2 < rad * rad
        self.F = F
        self.d = ndimage.distance_transform_edt(~F) * RES
        self.gu, self.gv = np.gradient(self.d, RES)

    def to_uv(self, th, r):
        return math.radians(th - self.th0) * RU, r

    def to_polar(self, u, v):
        return self.th0 + math.degrees(u / RU), v

    def cell(self, th, r):
        u, v = self.to_uv(th, r)
        return int(round(u / RES)), int(round((v - self.r0) / RES))

    def sample(self, U, V):
        fu = np.clip(U / RES, 0, self.nu - 1.001)
        fv = np.clip((V - self.r0) / RES, 0, self.nv - 1.001)
        i, j = fu.astype(int), fv.astype(int)
        a, b = fu - i, fv - j

        def bil(A):
            return A[i, j] * (1 - a) * (1 - b) + A[i + 1, j] * a * (1 - b) + A[i, j + 1] * (1 - a) * b + A[i + 1, j + 1] * a * b
        return bil(self.d), bil(self.gu), bil(self.gv)


def catmull(ctrl, step=0.25):
    """Closed uniform Catmull-Rom through ctrl (x, y), about every `step` metres."""
    n = len(ctrl)
    out = []
    for i in range(n):
        p0, p1, p2, p3 = ctrl[(i - 1) % n], ctrl[i], ctrl[(i + 1) % n], ctrl[(i + 2) % n]
        m = max(2, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / step))
        for j in range(m):
            t = j / m
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[c] + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2 +
                                    (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in (0, 1)))
    return out


def resample_closed(X, step):
    seg = np.linalg.norm(np.roll(X, -1, 0) - X, axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    n = max(8, int(round(cum[-1] / step)))
    out = []
    for t in np.arange(n) * cum[-1] / n:
        i = min(np.searchsorted(cum, t, side="right") - 1, len(X) - 1)
        a, b = X[i], X[(i + 1) % len(X)]
        out.append(a + (b - a) * ((t - cum[i]) / seg[i] if seg[i] > 0 else 0))
    return np.array(out)


def relax(X0, grid, margin, rmin, w_bend=4.0, w_space=2.0, w_clear=60.0, w_curv=100.0, w_anchor=0.0, iters=4000):
    """The elastic band: minimise bending + uneven spacing (at the start's spacing: the length holds) + curvature over
    1 / rmin + shortfall of clearance under margin (+ distance from the start, w_anchor)."""
    X0 = np.array(X0, dtype=float)
    N = len(X0)
    h = np.sum(np.linalg.norm(np.roll(X0, -1, 0) - X0, axis=1)) / N
    kmax = 1.0 / rmin

    def energy(flat):
        X = flat.reshape(N, 2)
        g = np.zeros_like(X)
        d = np.roll(X, -1, 0) - X
        ln = np.linalg.norm(d, axis=1) + 1e-9
        D2 = np.roll(X, -1, 0) - 2 * X + np.roll(X, 1, 0)
        E = w_bend * np.sum(D2 ** 2) / h ** 2
        g += w_bend * 2 * (np.roll(D2, 1, 0) - 2 * D2 + np.roll(D2, -1, 0)) / h ** 2
        e = ln - h
        u = d / ln[:, None]
        E += w_space * np.sum(e ** 2)
        g += w_space * (2 * np.roll(e, 1)[:, None] * np.roll(u, 1, 0) - 2 * e[:, None] * u)
        nD = np.linalg.norm(D2, axis=1)
        over = np.maximum(0, nD / h ** 2 - kmax)
        E += w_curv * np.sum(over ** 2)
        dk = (w_curv * 2 * over / h ** 2)[:, None] * D2 / (nD[:, None] + 1e-9)
        g += np.roll(dk, 1, 0) - 2 * dk + np.roll(dk, -1, 0)
        if w_anchor:
            E += w_anchor * np.sum((X - X0) ** 2)
            g += w_anchor * 2 * (X - X0)
        dist, gu, gv = grid.sample(X[:, 0], X[:, 1])
        short = np.maximum(0, margin - dist)
        E += w_clear * np.sum(short ** 2)
        g[:, 0] += w_clear * -2 * short * gu
        g[:, 1] += w_clear * -2 * short * gv
        return E, g.ravel()

    res = optimize.minimize(energy, X0.ravel(), jac=True, method="L-BFGS-B", options={"maxiter": iters, "maxfun": iters * 2})
    return res.x.reshape(N, 2)


def plan_snake(mp, sp, before):
    extra = []
    for pts in before:                                   # the snakes planned before: SNAKE_APART off their loops
        for (x, y) in TL.dense(pts, step=0.5):
            extra.append((x, y, TL.SNAKE_APART + 0.15, "another snake's loop"))
    grid = Grid(mp, sp.get("walk", False), extra)
    ctrl = [grid.to_uv(th, r) for th, r in sp["via"]]
    X = resample_closed(np.array(catmull(ctrl)), 0.4)
    kw = {"w_anchor": sp.get("anchor", 0.05)}
    for _ in range(2):
        X = relax(X, grid, sp.get("margin", 0.4), sp["rmin"], **kw)
        X = resample_closed(X, 0.5)
    return [[round(grid.to_polar(u, v)[0], 4), round(v, 3)] for u, v in X]


def astar(free, dist, a, b):
    nu, nv = free.shape
    g, came = {a: 0.0}, {}
    pq = [(0.0, a)]
    nb = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
    while pq:
        _, c = heapq.heappop(pq)
        if c == b:
            break
        for di, dj in nb:
            n = (c[0] + di, c[1] + dj)
            if not (0 <= n[0] < nu and 0 <= n[1] < nv) or not free[n]:
                continue
            ng = g[c] + math.hypot(di, dj) * RES * (1.0 + 1.2 / max(0.2, dist[n]))     # prefer room around the path
            if ng < g.get(n, 1e18):
                g[n] = ng
                came[n] = c
                heapq.heappush(pq, (ng + math.hypot(n[0] - b[0], n[1] - b[1]) * RES, n))
    if b not in came and b != a:
        raise SystemExit("no way from %s to %s" % (a, b))
    path = [b]
    while path[-1] != a:
        path.append(came[path[-1]])
    return path[::-1]


def plan_iguana(mp, sp, snakes):
    extra = []
    for pts in snakes:
        for (x, y) in TL.dense(pts, step=0.5):
            extra.append((x, y, TL.IGUANA_APART + 0.1, "a snake's loop"))
    m = sp.get("margin", 0.35)
    grid = Grid(mp, sp.get("walk", False), extra)
    free = grid.d >= m
    dist = grid.d
    cells = []
    for th, r in sp["via"]:
        c = grid.cell(th, r)
        if not free[c]:                       # the nearest free cell within 2 m
            best = None
            for di in range(-20, 21):
                for dj in range(-20, 21):
                    n = (c[0] + di, c[1] + dj)
                    if 0 <= n[0] < grid.nu and 0 <= n[1] < grid.nv and free[n] and (best is None or di * di + dj * dj < best[0]):
                        best = (di * di + dj * dj, n)
            if best is None:
                raise SystemExit("iguana point %s has no clear ground within 2 m" % ([th, r],))
            c = best[1]
        cells.append(c)

    def polar_of(c):
        return grid.to_polar(c[0] * RES, grid.r0 + c[1] * RES)

    def clear(a, b):
        ax, ay = TL.xy(*a)
        bx, by = TL.xy(*b)
        k = max(2, int(math.hypot(bx - ax, by - ay) / 0.05))
        for j in range(k + 1):
            f = j / float(k)
            if mp.problems(ax + (bx - ax) * f, ay + (by - ay) * f, sp.get("walk", False), margin=m - 0.1, first=True):
                return False
        return True
    out = []
    for k in range(len(cells)):
        seg = [polar_of(c) for c in astar(free, dist, cells[k], cells[(k + 1) % len(cells)])]
        i, n = 0, len(seg)
        out.append(seg[0])
        while i < n - 1:
            j = n - 1
            while j > i + 1 and not clear(seg[i], seg[j]):
                j -= 1
            if j < n - 1:
                out.append(seg[j])
            i = j
    keep = [out[0]]
    for q in out[1:]:
        a, b = TL.xy(*keep[-1]), TL.xy(*q)
        if math.hypot(a[0] - b[0], a[1] - b[1]) > 0.6:
            keep.append(q)
    return [[round(th, 4), round(r, 3)] for th, r in keep]


def picture(mp, routes, out, px=10):
    """The Terrarium unrolled at true scale, west half over east half: the gardens, the walk, the ponds, what the animals
    keep off and every route (the glass at the bottom of each half, the outer wall at the top)."""
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 13)
        small = ImageFont.truetype("DejaVuSans.ttf", 11)
    except OSError:
        font = small = ImageFont.load_default()
    b = mp.bounds
    th0, th1, r0, r1 = b[0] - 0.6, b[1] + 0.4, b[2] - 0.8, b[3] + 0.7
    mid = (th0 + th1) / 2.0
    halves = [(th0, mid), (mid, th1)]
    W_m = math.radians(mid - th0) * RU
    H_m = r1 - r0
    pad, gap, legend_h = 40, 34, 70
    W, H = int(W_m * px) + 2 * pad, int(2 * H_m * px) + gap + 2 * pad + legend_h
    im = Image.new("RGB", (W, H), (18, 22, 20))
    d = ImageDraw.Draw(im)
    names = {"S1": "S1 python", "S2": "S2 boa", "S3": "S3 boa", "I1": "I1 iguana", "I2": "I2 iguana", "I3": "I3 iguana",
             "I4": "I4 iguana"}
    pal = {"S1": (255, 120, 210), "S2": (90, 230, 255), "S3": (255, 236, 90), "I1": (255, 150, 60), "I2": (150, 255, 120),
           "I3": (205, 140, 255), "I4": (255, 255, 255)}
    for row, (a0, a1) in enumerate(halves):
        oy = pad + row * (int(H_m * px) + gap)

        def pt(th, r):
            return pad + math.radians(th - a0) * RU * px, oy + (r1 - r) * px
        # gardens, walk, ponds (cell by cell, along the arc)
        steps = 120
        for i in range(steps):
            ta, tb = a0 + (a1 - a0) * i / steps, a0 + (a1 - a0) * (i + 1) / steps
            x0, x1 = pt(ta, r0)[0], pt(tb, r0)[0] + 1
            d.rectangle([x0, pt(ta, b[3] + 0.7)[1], x1, pt(ta, b[2] - 0.8)[1]], fill=(40, 70, 40))
            d.rectangle([x0, pt(ta, 427.5)[1], x1, pt(ta, 421.5)[1]], fill=(110, 86, 60))
        for (p0, p1, q0, q1) in mp.m["ponds"]:
            if p1 <= a0 or p0 >= a1:
                continue
            x0, y0 = pt(max(p0, a0), q1)
            x1, y1 = pt(min(p1, a1), q0)
            d.rectangle([x0, y0, x1, y1], fill=(36, 92, 150))
            if q0 < 427.5 and q1 > 421.5:                        # the walk crosses this pond on a boardwalk
                d.rectangle([x0, pt(p0, 427.5)[1], x1, pt(p0, 421.5)[1]], fill=(84, 70, 56))
        for (ox, oy_), rad, n in mp.obstacles:
            th, r = TL.polar(ox, oy_)
            if not a0 - 0.2 <= th <= a1 + 0.2:
                continue
            x, y = pt(th, r)
            n = n.lower()
            col = (120, 80, 50) if "trunk" in n else (30, 120, 40) if "xate" in n else (240, 220, 140) if "lamp" in n else (150, 150, 150)
            rr = max(2, rad * px)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col)
        for name, rt in sorted(routes.items()):
            P = [pt(th, r) for th, r in rt["points"] if a0 - 0.05 <= th <= a1 + 0.05]
            if len(P) < 2:
                continue
            closed = all(a0 <= th <= a1 for th, r in rt["points"])
            pts = [pt(th, r) for th, r in rt["points"]]
            if closed:
                pts = pts + [pts[0]]
            d.line(pts, fill=pal[name], width=3 if rt["kind"] == "snake" else 2, joint="curve")
            if rt["kind"] == "iguana":
                for x, y in pts:
                    d.ellipse([x - 2.5, y - 2.5, x + 2.5, y + 2.5], fill=pal[name])
            lx = min(p_[0] for p_ in P)
            ly = min(p_[1] for p_ in P)
            d.text((lx, ly - 16), names.get(name, name), fill=pal[name], font=font)
        d.text((pad, oy - 22), "angle %.1f to %.1f deg (outer wall at the top, the glass at the bottom)" % (a0, a1),
               fill=(200, 200, 200), font=small)
    ly = H - legend_h + 10
    d.text((pad, ly), "Crystal Palace Terrarium (L6): the animals' routes, at true scale (%d px per metre). Gardens green, the "
                      "jungle walk brown (a boardwalk over the ponds), ponds blue;" % px, fill=(220, 220, 220), font=small)
    d.text((pad, ly + 14), "palms green dots, tree trunks brown, rocks, bins and poles grey, lamps pale.", fill=(220, 220, 220),
           font=small)
    x = pad
    for name in sorted(routes):
        d.line([x, ly + 44, x + 26, ly + 44], fill=pal[name], width=3)
        d.text((x + 32, ly + 36), names.get(name, name), fill=pal[name], font=font)
        x += 150
    im.save(out)
    print("picture:", out, im.size)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    layout = json.load(open(argv[1]))
    wild = (layout.get("r23") or {}).get("wildlife")
    if not wild or "map" not in wild:
        raise SystemExit("%s has no r23 wildlife map: build first" % argv[1])
    mp = TL.Map(wild["map"])
    doc = json.load(open(argv[2]))
    spec = doc["spec"]
    routes = {}
    snakes = []
    for name in doc["order"]:
        sp = spec[name]
        if sp["kind"] == "snake":
            pts = plan_snake(mp, sp, snakes)
            snakes.append(pts)
            routes[name] = {"kind": "snake", "body": sp["body"], "walk": sp.get("walk", False), "points": pts}
        else:
            routes[name] = {"kind": "iguana", "walk": sp.get("walk", False), "points": plan_iguana(mp, sp, snakes)}
    bad = 0
    for name, (kind, L, probs) in sorted(TL.check_all(mp, routes).items()):
        print("%-4s %-6s %6.1f m %4d points  %s" % (name, kind, L, len(routes[name]["points"]),
                                                    "clear" if not probs else "%d PROBLEMS %s" % (len(probs), probs[:4])))
        bad += len(probs)
    doc["routes"] = routes
    with open(argv[2], "w") as f:
        f.write(json.dumps(doc, indent=1) + "\n")
    print("written: %s (%d routes)" % (argv[2], len(routes)))
    if len(argv) > 3:
        picture(mp, routes, argv[3])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
