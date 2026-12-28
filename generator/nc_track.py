"""nc_track.py (r42): NCART's way -- the smoothed track its trains run on, and the room their cars need.

The owner (2026-12-27): "there are some occlusions along ncart track ... fix polish ncart ride smoothness fully end to end".
A sweep of the cars along every track against the triangles of everything round it (on the owner's PC, with the game's own
meshes) found what is in the way and why the ride was not smooth:

  * the loops are polylines of 13..15 m chords and a car took its heading from two points on them: it turned in steps, up to
    19 degrees a second from one frame to the next, at every chord's end;
  * the car (20.7 m long) swings out where the track turns: its ends reached 1..2 m into the outer walls of the train
    elevator's tubes (their inside 2.95 m either side of the track) and 0.1..0.6 m into the loops' walls by the stations;
  * the Ring and Resort Lines' spurs ran along the plane of their south station's track wall for 28 m.

Now one thing decides all of it. A track is a polyline, and the way the trains run is its mean over W metres either side
(Track.at: exact, from the polyline's integral -- shared/ncart.lua's NC.trackAt is the same arithmetic): a curve without a
corner whose heading turns at an even rate. A car stands with its middle between two points BOGIE m ahead of and behind it
and turned (and, on a climb, pitched) along them. The tunnels are built round what the cars sweep along it (reach), not
round the track's middle.

Used by build29_ncart.py, build29_ncart_lift.py, build30_ncart_floor.py, build31_ncart_clear.py and tests/world_checks.py.
"""
import math

import numpy as np

W = 7.5                 # the mean over this far either side (shared/ncart.lua NC.SMOOTH)
BOGIE = 6.5             # a car's two points on the track, from its middle (shared/ncart.lua NC.BOGIE)
HALF_LEN = 10.374       # a car: half its length ...
HALF_WID = 2.58         # ... and half its width at the widest (0.2..0.45 m over its pivot; 2.51 above, 2.47 at the roof's edge)


class Track:
    """A polyline (points x, y or x, y, z), closed or open, and the way the trains run on it. Places on it (u) are the
    polyline's own metres (level ones: x, y), from u0 for an open one."""

    def __init__(self, pts, closed, w=W, u0=0.0):
        p = np.array(pts, float)
        if closed:
            p = np.vstack([p, p[0]])
        d = np.diff(p, axis=0)
        l = np.hypot(d[:, 0], d[:, 1])
        assert (l > 1e-6).all(), "a track with a point twice"
        self.p, self.l, self.closed, self.w, self.u0 = p, l, closed, w, u0
        self.cum = np.concatenate([[0.0], np.cumsum(l)])
        self.L = float(self.cum[-1])
        self.I = np.concatenate([np.zeros((1, p.shape[1])), np.cumsum((p[:-1] + p[1:]) / 2.0 * l[:, None], axis=0)])

    def _i(self, u):
        k = np.clip(np.searchsorted(self.cum, u, side="right") - 1, 0, len(self.l) - 1)
        t = ((u - self.cum[k]) / self.l[k])[:, None]
        a, b = self.p[k], self.p[k + 1]
        return self.I[k] + (a * t + (b - a) * t * t / 2.0) * self.l[k][:, None]

    def raw(self, u):
        """the polyline itself at u"""
        u = np.atleast_1d(np.asarray(u, float)) - self.u0
        u = np.mod(u, self.L) if self.closed else np.clip(u, 0.0, self.L)
        return np.stack([np.interp(u, self.cum, self.p[:, i]) for i in range(self.p.shape[1])], -1)

    def at(self, u, w=None):
        """the way the trains run: the polyline's mean over u - w .. u + w (an open track's ends: over what there is, the
        same either side)"""
        u = np.atleast_1d(np.asarray(u, float)) - self.u0
        w = self.w if w is None else w
        if w <= 0:
            return self.raw(u + self.u0)
        if self.closed:
            def j(v):
                n = np.floor(v / self.L)
                return self._i(v - n * self.L) + n[:, None] * self.I[-1][None, :]
            return (j(u + w) - j(u - w)) / (2.0 * w)
        u = np.clip(u, 0.0, self.L)
        ww = np.minimum(np.minimum(u, self.L - u), w)
        out = np.empty((len(u), self.p.shape[1]))
        small = ww < 1e-6
        if small.any():
            out[small] = np.stack([np.interp(u[small], self.cum, self.p[:, i]) for i in range(self.p.shape[1])], -1)
        g = ~small
        if g.any():
            out[g] = (self._i(u[g] + ww[g]) - self._i(u[g] - ww[g])) / (2.0 * ww[g])[:, None]
        return out

    def car(self, u, bogie=BOGIE):
        """cars with their middles at u: (middle x, y, z; the way each points, a unit vector; its left, level; its up)"""
        u = np.atleast_1d(np.asarray(u, float))
        a, b = self.at(u - bogie), self.at(u + bogie)
        if a.shape[1] == 2:
            a, b = np.column_stack([a, np.zeros(len(a))]), np.column_stack([b, np.zeros(len(b))])
        f = b - a
        f /= np.linalg.norm(f, axis=1)[:, None]
        n = np.stack([-f[:, 1], f[:, 0], np.zeros(len(f))], 1)
        n /= np.linalg.norm(n, axis=1)[:, None]
        return (a + b) / 2.0, f, n, np.cross(f, n)

    def outline(self, u, half_wid=HALF_WID, n=43):
        """the two sides of the cars at u, n points along each: (left, right), level"""
        m, f, s, _ = self.car(u)
        y = np.linspace(-HALF_LEN, HALF_LEN, n)
        c = m[:, None, :] + f[:, None, :] * y[None, :, None]
        return (c + s[:, None, :] * half_wid).reshape(-1, 3), (c - s[:, None, :] * half_wid).reshape(-1, 3)

    def near(self, x, y, step=0.25):
        """the place on the way nearest to x, y (level): (u, how far)"""
        q = np.arange(self.u0, self.u0 + self.L, step)
        d = np.hypot(*(self.at(q)[:, :2] - np.array([x, y])).T)
        k = int(d.argmin())
        lo, hi = q[k] - step, q[k] + step
        for _ in range(60):
            m1, m2 = lo + (hi - lo) / 3.0, hi - (hi - lo) / 3.0
            d1, d2 = (math.hypot(*(self.at(v)[0][:2] - np.array([x, y]))) for v in (m1, m2))
            if d1 < d2:
                hi = m2
            else:
                lo = m1
        v = (lo + hi) / 2.0
        return (v % self.L if self.closed else v), math.hypot(*(self.at(v)[0][:2] - np.array([x, y])))


class Reach:
    """How far the cars reach to either side of any line beside or along their way: made once for all the cars of a track."""

    CELL = 8.0

    def __init__(self, left, right):
        self.pts = (np.asarray(left)[:, :2], np.asarray(right)[:, :2])
        self.cells = []
        for p in self.pts:
            g = {}
            k = np.floor(p / self.CELL).astype(int)
            order = np.lexsort((k[:, 1], k[:, 0]))
            ks = k[order]
            cut = np.flatnonzero(np.any(np.diff(ks, axis=0) != 0, axis=1)) + 1
            for part in np.split(order, cut):
                g[(int(k[part[0], 0]), int(k[part[0], 1]))] = part
            self.cells.append(g)

    def beside(self, a, b, ext=0.15):
        """along the line a -> b (level points), ext beyond its ends: the most the cars reach to its left and to its right
        (metres from the line; None: no car there)"""
        a, b = np.array(a[:2], float), np.array(b[:2], float)
        d = b - a
        L = float(np.hypot(*d))
        u = d / L
        n = np.array([-u[1], u[0]])
        lo, hi = np.minimum(a, b) - 9.0, np.maximum(a, b) + 9.0
        k0, k1 = np.floor(lo / self.CELL).astype(int), np.floor(hi / self.CELL).astype(int)
        out = []
        for side, (p, g) in enumerate(zip(self.pts, self.cells)):
            idx = [g[(i, j)] for i in range(k0[0], k1[0] + 1) for j in range(k0[1], k1[1] + 1) if (i, j) in g]
            if not idx:
                out.append(None)
                continue
            q = p[np.concatenate(idx)] - a
            s, o = q @ u, (q @ n) * (1.0 if side == 0 else -1.0)
            m = (s > -ext) & (s < L + ext) & (np.abs(o) < 9.0)
            out.append(float(o[m].max()) if m.any() else None)
        return out[0], out[1]


# ------------------------------------------------------------------ a line's loop
RAW_HALF = 45.0         # a station's chord lies this deep in the loop's circle: the line through the circle 45 m either side
                        # of the station's middle (r29's: every station stands where it stood)
BOX = 36.0              # the station's box, mouth to mouth: +/- 36 m
EASE_E, EASE_W = 56.0, 16.0   # the straight runs to EASE_E past the middle before the loop's arc; the corner there is rounded
                        # over EASE_W either side: straight to 40 m (the box and 4 m of tunnel), then 32 m of easement
EDGE = 15.0             # the arcs' chords, at most
EASE_STEP = 5.5         # the easements' chords


def loop(R, ths, cx, cy):
    """A line's loop: a closed polyline round (cx, cy), counter-clockwise (the trains' way), radius R, a straight of
    2 BOX m through each station's middle (ths: their angles, sorted), an easement at each end of it, arcs between.
    -> (points, the index of each station's straight, lengths)"""
    D = math.sqrt(R * R - RAW_HALF ** 2)                       # the stations' chords' distance from the centre
    half, r_e = math.degrees(math.atan2(EASE_E, D)), math.hypot(EASE_E, D)
    P = lambda t, r: (cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t)))
    raw, i0 = [], []
    for i, t in enumerate(ths):
        nx = ths[(i + 1) % len(ths)] + (360.0 if i == len(ths) - 1 else 0.0)
        a0, a1 = t + half, nx - half
        assert math.radians(a1 - a0) * R > 2.0 * EASE_W + 1.0, ("stations too close", t, nx)
        i0.append(len(raw))
        raw.append(P(t - half, r_e))
        raw.append(P(a0, r_e))
        n = int(math.ceil(math.radians(a1 - a0) * R / EDGE))
        raw += [P(a0 + (a1 - a0) * k / n, R) for k in range(1, n)]
    T = Track(raw, True, EASE_W)
    pts, edge = [], []
    for j, k in enumerate(i0):
        s0 = T.cum[k]                                           # the straight's start (EASE_E before the middle)
        s1 = T.cum[i0[(j + 1) % len(i0)]] + (T.L if j == len(i0) - 1 else 0.0)
        m, c = s0 + EASE_E, s1 + EASE_E - BOX                   # this station's middle; the next one's box begins
        b = m + BOX
        k0 = EASE_E - EASE_W - BOX                              # the straight beyond the box
        n = max(1, int(round(2.0 * EASE_W / EASE_STEP)))
        ease = [k0] + [k0 + 2.0 * EASE_W * q / n for q in range(1, n + 1)]
        lo, hi = b + ease[-1], c - ease[-1]
        na = max(1, int(math.ceil((hi - lo) / EDGE - 1e-9)))
        at = [m - BOX, b] + [b + e for e in ease] + [lo + (hi - lo) * q / na for q in range(1, na)] + [c - e for e in reversed(ease)]
        edge.append(len(pts))
        pts += [tuple(float(v) for v in q) for q in T.at(np.array(at))]
    ln = [0.0]
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        ln.append(ln[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return pts, edge, ln


# ------------------------------------------------------------------ a spur off a loop (the train elevator's)
LEAD = 30.0             # a spur's track begins this far back along its loop: the cars come onto it without a step
RAMP_IN = 16.0          # the cars change from the loop's reckoning to the spur's this far before the turnout (the mean and
                        # the bogies then still lie on the loop: shared/ncart.lua NC.LEAD_IN)


def turnout(T, th, cx, cy):
    """The loop's own point at angle th (degrees): its place u on the track, x, y, and the way's heading there"""
    q = np.arange(0.0, T.L, 0.5)
    a = T.at(q)[:, :2] - np.array([cx, cy])
    d = np.abs((np.degrees(np.arctan2(a[:, 1], a[:, 0])) - th + 180.0) % 360.0 - 180.0)
    u = float(q[int(d.argmin())])
    for _ in range(40):
        x = T.at(u)[0][:2] - np.array([cx, cy])
        e = (th - math.degrees(math.atan2(x[1], x[0])) + 180.0) % 360.0 - 180.0
        u += math.radians(e) * math.hypot(*x)
    m, a, b = T.at(u)[0], T.at(u - 0.5)[0], T.at(u + 0.5)[0]
    return u % T.L, (float(m[0]), float(m[1])), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def arc(C, R, h0, h1, step=1.0):
    """a left turn round C from heading h0 to h1 (degrees): its points"""
    n = max(2, int(math.ceil(abs(math.radians(h1 - h0)) * R / step)))
    h = np.radians(np.linspace(h0, h1, n + 1))
    return [(C[0] + R * math.sin(v), C[1] - R * math.cos(v)) for v in h]


def straight(a, b, step=1.0):
    n = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step - 1e-9)))
    return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]


def spur_arc(T, R, x0, y1, cx, cy):
    """Off the loop T with one left turn of radius R to due north on x = x0, on to y1 -> (u, the turnout, its heading, its
    angle, points)"""
    def f(th):
        u, m, h = turnout(T, th, cx, cy)
        return m[0] - R * math.sin(math.radians(h)) + R - x0, u, m, h
    lo, hi = -175.0, -60.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if f(mid)[0] > 0.0:
            hi = mid
        else:
            lo = mid
    _, u, m, h = f((lo + hi) / 2.0)
    C = (m[0] - R * math.sin(math.radians(h)), m[1] + R * math.cos(math.radians(h)))
    return u, m, h, (lo + hi) / 2.0, arc(C, R, h, 90.0) + straight((x0, C[1]), (x0, y1))[1:]


def spur_ring(T, R1, R2, y0, x0, y1, cx, cy):
    """Off the loop T with a left turn R1 to due east on y = y0, a left turn R2 to due north on x = x0, on to y1"""
    def f(th):
        u, m, h = turnout(T, th, cx, cy)
        return m[1] + R1 * math.cos(math.radians(h)) - R1 - y0, u, m, h
    lo, hi = -165.0, -95.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if f(mid)[0] > 0.0:
            lo = mid
        else:
            hi = mid
    _, u, m, h = f((lo + hi) / 2.0)
    C1 = (m[0] - R1 * math.sin(math.radians(h)), m[1] + R1 * math.cos(math.radians(h)))
    q1, xa = (C1[0], C1[1] - R1), x0 - R2
    assert q1[0] < xa - 1.0, ("ring spur: no straight", q1, xa)
    C2 = (xa, y0 + R2)
    return u, m, h, (lo + hi) / 2.0, (arc(C1, R1, h, 0.0) + straight(q1, (xa, y0))[1:] + arc(C2, R2, 0.0, 90.0)[1:] +
                                      straight((x0, y0 + R2), (x0, y1))[1:])


def lead_in(V, ln, u, lead=LEAD):
    """The loop's polyline (V, lengths ln) from lead m before u up to u (its own points; u itself left out)"""
    n, L = len(V), ln[-1]

    def at(s):
        s %= L
        i = max(0, min(n - 1, int(np.searchsorted(ln, s, side="right")) - 1))
        a, b = V[i], V[(i + 1) % n]
        f = (s - ln[i]) / (ln[i + 1] - ln[i])
        return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
    out = [(0.0, at(u - lead))]
    for i in range(n):
        d = (ln[i] - (u - lead)) % L
        if 0.05 < d < lead - 0.05:
            out.append((d, tuple(V[i][:2])))
    out.sort(key=lambda q: q[0])
    return [q[1] for q in out]


def bisectors(V):
    """each point's left (level): square to the line at the ends, halving the corner between"""
    d = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(V, V[1:])]
    d = [(x / math.hypot(x, y), y / math.hypot(x, y)) for x, y in d]
    out = []
    for i in range(len(V)):
        a, b = d[max(0, i - 1)], d[min(len(d) - 1, i)]
        x, y = a[0] + b[0], a[1] + b[1]
        l = math.hypot(x, y)
        c = max(0.5, (a[0] * x + a[1] * y) / l)                 # the mitre: as far along the bisector as keeps the sides parallel
        out.append((-y / l / c, x / l / c))
    return out
