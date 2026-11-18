"""terrarium_lib (r23): the Terrarium's animals -- the map they live on and the checks their routes must pass.

Everything is polar about the rings' axis: th in degrees (counter-clockwise from east), r in metres. The map comes from
the build (build23.py reads it off what stands in the Terrarium and writes it into the layout): the ground the animals
may use, the ponds' cells, the jungle walk, and every obstacle an animal keeps off -- tree trunks, palms, trash cans,
the TV poles, the rocks (the banks', the stones in the water, the waterfall's cliff), the lagoon lounge and the
lamps -- each with the radius it keeps clear.

A snake is a smooth closed loop its head follows; its body is the straight chord from the head back to the point
`body` metres behind it along the loop (the flipbook frame lies along that chord), so the chord must stay clear too and
must not stray far from the curve it stands for. An iguana darts in straight legs between points of a closed polygon.
Used by build23.py (the build stops on a route that fails) and tools/plan_terrarium_routes.py (which makes them).
"""
import math

POND_MARGIN_TH = 0.06        # deg: how far off a pond's cell an animal keeps, along the ring ...
POND_MARGIN_R = 0.45         # m: ... and across it
WALK_SHY = (421.3, 427.7)    # the jungle walk (421.5..427.5) and its lamps' feet: animals that keep off it stay out
BEND_MAX = 0.36              # m: a snake's straight body may stray at most this far from the loop it stands for
SNAKE_APART = 1.6            # m: two snakes' loops never come closer than this
IGUANA_APART = 1.0           # m: an iguana's legs keep this far off every snake's loop
RADII = (("trunk", 1.05), ("xate", 0.55), ("trash", 0.6), ("tv pole", 0.8), ("sofa", 1.4), ("lounge", 1.4))
ROCK_PAD = 0.2               # m: a rock's collision box (half its longer side) plus this
LAMPS = ("jungle walk lamp", "boardwalk lamp")
LAMP_RADIUS = 0.3


def obstacle_radius(name, half=None):
    """The radius an obstacle keeps clear, by its collision's name (None: not an obstacle for the animals). A rock
    ('... rock collision': the banks' rocks, the stones, the waterfall's cliff) keeps its box's size: half its longer
    side (half: the box's HalfExtents) and ROCK_PAD."""
    n = (name or "").lower()
    if n.endswith("rock collision") or n.endswith("stone collision"):
        if not half:
            return None
        return round(max(float(half["X"]), float(half["Y"])) + ROCK_PAD, 3)
    for key, rad in RADII:
        if key in n:
            return rad
    return None


def xy(th, r):
    t = math.radians(th)
    return r * math.cos(t), r * math.sin(t)


def polar(x, y):
    return math.degrees(math.atan2(y, x)), math.hypot(x, y)


class Map:
    """m: {"bounds": [th0, th1, r0, r1], "ponds": [[th0, th1, r0, r1], ...] (the cells, without margins),
    "walk": [r0, r1], "obstacles": [[th, r, radius, name], ...]}."""

    def __init__(self, m):
        self.m = m
        self.bounds = m["bounds"]
        self.ponds = [(a - POND_MARGIN_TH, b + POND_MARGIN_TH, c - POND_MARGIN_R, d + POND_MARGIN_R) for a, b, c, d in m["ponds"]]
        self.walk = tuple(m.get("walk") or WALK_SHY)
        self.obstacles = [(xy(o[0], o[1]), float(o[2]), o[3]) for o in m["obstacles"]]

    def problems(self, x, y, walk_ok=False, margin=0.0, first=False):
        """What a point at local (x, y) is too close to (empty: clear)."""
        th, r = polar(x, y)
        bad = []
        b = self.bounds
        if not (b[0] <= th <= b[1]):
            bad.append("off the ground (angle %.2f)" % th)
        if not (b[2] <= r <= b[3]):
            bad.append("off the ground (r %.2f)" % r)
        for (a0, a1, r0, r1) in self.ponds:
            if a0 <= th <= a1 and r0 <= r <= r1:
                bad.append("pond at %.2f %.2f" % (th, r))
                break
        if not walk_ok and self.walk[0] <= r <= self.walk[1]:
            bad.append("on the walk (r %.2f)" % r)
        if first and bad:
            return bad
        for (ox, oy), rad, name in self.obstacles:
            d = math.hypot(x - ox, y - oy)
            if d < rad + margin:
                bad.append("%s %.2f m off (keeps %.2f)" % (name, d, rad + margin))
                if first:
                    return bad
        return bad


def _cumulative(pts, closed=True):
    n = len(pts)
    cum = [0.0]
    for i in range(1, n + (1 if closed else 0)):
        a, b = pts[i - 1], pts[i % n]
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return cum


def at_distance(pts, cum, s):
    """The point s metres along the closed polyline pts (cum from _cumulative)."""
    n = len(pts)
    L = cum[-1]
    s %= L
    lo, hi = 0, n
    while hi - lo > 1:                      # the segment i with cum[i] <= s < cum[i + 1]
        mid = (lo + hi) // 2
        if cum[mid] <= s:
            lo = mid
        else:
            hi = mid
    i = lo
    a, b = pts[i], pts[(i + 1) % n]
    seg = cum[i + 1] - cum[i]
    u = (s - cum[i]) / seg if seg > 0 else 0.0
    return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u


def check_snake(mp, pts_polar, body, walk_ok=False):
    """A snake's loop: (length, problems). Every point clear, the body's chord from each point clear, the chord within
    BEND_MAX of the curve, the spacing even (0.3..0.7 m)."""
    pts = [xy(th, r) for th, r in pts_polar]
    n = len(pts)
    cum = _cumulative(pts)
    L = cum[-1]
    problems = []
    for i in range(n):
        seg = cum[i + 1] - cum[i]
        if not 0.3 <= seg <= 0.7:
            problems.append((i, "spacing %.2f m" % seg))
        hx, hy = pts[i]
        bad = mp.problems(hx, hy, walk_ok)
        if bad:
            problems.append((i, bad[0]))
            continue
        tx, ty = at_distance(pts, cum, cum[i] - body)
        for f in (0.2, 0.4, 0.6, 0.8, 1.0):
            bb = mp.problems(hx + (tx - hx) * f, hy + (ty - hy) * f, walk_ok, first=True)
            if bb:
                problems.append((i, "body: " + bb[0]))
                break
        mx, my = at_distance(pts, cum, cum[i] - body / 2.0)
        dev = math.hypot(mx - (hx + tx) / 2.0, my - (hy + ty) / 2.0)
        if dev > BEND_MAX:
            problems.append((i, "bend %.2f m" % dev))
    return L, problems


def check_legs(mp, pts_polar, walk_ok=False, step=0.1):
    """An iguana's closed polygon: (length, problems). Every point of every straight leg clear; no leg shorter than
    0.5 m."""
    pts = [xy(th, r) for th, r in pts_polar]
    n = len(pts)
    problems = []
    L = 0.0
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        L += d
        if d < 0.5:
            problems.append((i, "leg %.2f m" % d))
        k = max(1, int(math.ceil(d / step)))
        for j in range(k + 1):
            f = j / float(k)
            bad = mp.problems(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, walk_ok, first=True)
            if bad:
                problems.append((i, "leg at %.0f%%: %s" % (f * 100, bad[0])))
                break
    return L, problems


def dense(pts_polar, closed=True, step=0.25):
    """Points every `step` metres along the polyline (local xy)."""
    pts = [xy(th, r) for th, r in pts_polar]
    out = []
    n = len(pts)
    for i in range(n if closed else n - 1):
        a, b = pts[i], pts[(i + 1) % n]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(math.ceil(d / step)))
        for j in range(k):
            f = j / float(k)
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    return out


def apart(a_polar, b_polar):
    """The least distance between two closed routes (m)."""
    A, B = dense(a_polar), dense(b_polar)
    best = float("inf")
    cell = 2.0
    grid = {}
    for (x, y) in B:
        grid.setdefault((int(math.floor(x / cell)), int(math.floor(y / cell))), []).append((x, y))
    for (x, y) in A:
        gx, gy = int(math.floor(x / cell)), int(math.floor(y / cell))
        for i in (gx - 1, gx, gx + 1):
            for j in (gy - 1, gy, gy + 1):
                for (u, v) in grid.get((i, j), ()):
                    d = math.hypot(x - u, y - v)
                    if d < best:
                        best = d
    return best if best < float("inf") else 99.0


def check_all(mp, routes):
    """Every animal's route and the distances between them: {name: (kind, length, problems)}, plus "apart" problems."""
    out = {}
    for name, rt in sorted(routes.items()):
        pts = rt["points"]
        if rt["kind"] == "snake":
            L, probs = check_snake(mp, pts, rt["body"], rt.get("walk", False))
        else:
            L, probs = check_legs(mp, pts, rt.get("walk", False))
        out[name] = [rt["kind"], L, probs]
    names = sorted(routes)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ka, kb = routes[a]["kind"], routes[b]["kind"]
            if ka == "iguana" and kb == "iguana":
                continue
            need = SNAKE_APART if ka == kb == "snake" else IGUANA_APART
            d = apart(routes[a]["points"], routes[b]["points"])
            if d < need:
                out[a][2].append((-1, "%.2f m from %s (keeps %.1f)" % (d, b, need)))
    return out
