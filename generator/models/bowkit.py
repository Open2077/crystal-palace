"""bowkit (r35): satin ribbon bows that read as bows -- flat ribbon loops, a knot, notched tails.

The owner (2026-12-01): "fix the bowties not looking like bowties on the candy canes and presents". r29's bows were
round wires bent into two arcs (kit29.tube), a ball for a knot and two thin rods for tails: from the deck they looked
like a pretzel, not a bow. A bow here is made of ribbon -- a thin solid strip (both faces and its edges, so it draws from
either side in the game whatever the material's double-sidedness):

  the loops   two puffed teardrop loops of ribbon, left and right of the knot: the ribbon runs out along the front,
              folds round at the loop's end and comes back along the back; pinched narrow at the knot, full width at
              the end, its edges flared a little (a satin loop's cup). Each loop rises by `tilt` from the bow's spread.
  the knot    a short band of ribbon wrapped round the loops' pinch: a rounded barrel across the spread.
  the tails   two strips from under the knot, with a dovetail (V) cut at their ends: hanging down the front
              (bow_front: the candy canes) or lying on the box's lid, point-symmetric (bow_top: the presents).

Everything in the GAME frame (x east, y north, z up, metres); a bow is built in its own frame (x the spread, y the
front, z up) and turned by `yaw` about z. Deterministic: no randomness.
"""
import math

import numpy as np

from kit29 import unit


def _rot(yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def ribbon_solid(mesh, mat, P, N, t):
    """A thin solid ribbon from a grid of points P[i][j] (i along, j across) with the face's normals N[i][j]: the face
    +t/2 along N, the back -t/2, and the two long edges (j first and last) closed. Each triangle wound so it faces the way
    its vertices' normal says (counter-clockwise seen from outside)."""
    P = np.asarray(P, dtype=np.float64)
    N = np.asarray(N, dtype=np.float64)
    ni, nj = P.shape[0], P.shape[1]
    N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)

    def sheet(Q, Nq):
        pos = Q.reshape(-1, 3)
        nrm = Nq.reshape(-1, 3)
        tri = []
        for i in range(Q.shape[0] - 1):
            for j in range(Q.shape[1] - 1):
                a, b = i * Q.shape[1] + j, i * Q.shape[1] + j + 1
                c, d = (i + 1) * Q.shape[1] + j + 1, (i + 1) * Q.shape[1] + j
                for (u, v, w) in ((a, b, c), (a, c, d)):
                    g = np.cross(pos[v] - pos[u], pos[w] - pos[u])
                    want = nrm[u] + nrm[v] + nrm[w]
                    tri.append((u, v, w) if np.dot(g, want) >= 0.0 else (u, w, v))
        mesh.add(mat, pos, nrm, tri)

    sheet(P + N * (t / 2.0), N)
    sheet(P - N * (t / 2.0), -N)
    # the two long edges: a strip each, facing out across the ribbon
    for j, sg in ((0, -1.0), (nj - 1, 1.0)):
        across = P[:, min(j + 1, nj - 1)] - P[:, max(j - 1, 0)]
        across = across / np.maximum(np.linalg.norm(across, axis=1, keepdims=True), 1e-12) * sg
        E = np.stack([P[:, j] - N[:, j] * (t / 2.0), P[:, j] + N[:, j] * (t / 2.0)], axis=1)
        En = np.stack([across, across], axis=1)
        sheet(E, En)
    # the two ends (i first and last), if the ribbon does not close on itself
    if np.linalg.norm(P[0] - P[-1]) > 1e-6:
        for i, sg in ((0, -1.0), (ni - 1, 1.0)):
            along = P[min(i + 1, ni - 1)] - P[max(i - 1, 0)]
            along = along / np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-12) * sg
            E = np.stack([P[i] - N[i] * (t / 2.0), P[i] + N[i] * (t / 2.0)], axis=1)       # (nj, 2, 3)
            sheet(E, np.stack([along, along], axis=1))


def _loop_grid(L, Wt, Wk, gap, tilt, sgn, cup=0.12, n_round=44, n_across=6):
    """One loop's ribbon in the bow's frame: (P, N). The centre line runs in the x-y plane (out along the front, y > 0,
    round the end, back along the back), the ribbon's width along z; then the loop is turned up by tilt about y."""
    x0 = 0.06 * L
    P, N = [], []
    phis = np.linspace(0.0, 2.0 * math.pi, n_round + 1)
    cen = []
    for ph in phis:
        h = (1.0 - math.cos(ph)) / 2.0                             # 0 at the knot, 1 at the loop's end
        x = x0 + (L - x0) * h
        y = gap * math.sin(ph) * h ** 0.55                         # pinched at the knot, round at the end
        cen.append((x, y, h))
    mid = np.array([np.mean([c[0] for c in cen]), 0.0])
    for k, ph in enumerate(phis):
        x, y, h = cen[k]
        a, b = cen[max(k - 1, 0)], cen[min(k + 1, len(cen) - 1)]
        if k == 0 or k == len(cen) - 1:
            a, b = cen[-2], cen[1]
        tx, ty = b[0] - a[0], b[1] - a[1]
        nx, ny = ty, -tx
        if (x - mid[0]) * nx + (y - mid[1]) * ny < 0.0:
            nx, ny = -nx, -ny
        nl = math.hypot(nx, ny) or 1.0
        nx, ny = nx / nl, ny / nl
        W = Wk + (Wt - Wk) * h ** 0.7
        e = min(1.0, max(0.0, (h - 0.78) / 0.22))
        W *= 1.0 - 0.24 * e * e * (3.0 - 2.0 * e)                 # the loop's end rounded (no square corners)
        row, rown = [], []
        for j in range(n_across + 1):
            v = -1.0 + 2.0 * j / n_across
            flare = cup * W * v * v * h                            # the edges flare out (a satin loop's cup)
            p = np.array([x + nx * flare, y + ny * flare, v * W / 2.0])
            # the face's normal: outwards, tipped along z where the edge flares
            nrm = np.array([nx, ny, -2.0 * cup * v * h])
            row.append(p)
            rown.append(nrm)
        P.append(row)
        N.append(rown)
    P, N = np.array(P), np.array(N)
    # turned up by tilt (the loop's end rises), mirrored for the left loop
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    Ry = np.array([[c, 0.0, -s], [0.0, 1.0, 0.0], [s, 0.0, c]])
    P, N = P @ Ry.T, N @ Ry.T
    if sgn < 0:
        P[..., 0] *= -1.0
        N[..., 0] *= -1.0
    return P, N


def _tail_grid(path, across, W, notch, n_across=4):
    """A tail: its centre line `path` (points), the ribbon's width along `across` (one unit vector per point), W wide;
    its end cut in a dovetail `notch` deep. Returns (P, N)."""
    path = [np.asarray(p, dtype=np.float64) for p in path]
    P, N = [], []
    m = len(path)
    for i in range(m):
        t = unit(path[min(i + 1, m - 1)] - path[max(i - 1, 0)])
        a = unit(np.asarray(across[i], dtype=np.float64) - t * np.dot(across[i], t))
        n = np.cross(t, a)
        row, rown = [], []
        for j in range(n_across + 1):
            v = -1.0 + 2.0 * j / n_across
            back = notch * (1.0 - abs(v)) if i == m - 1 else 0.0  # the dovetail: the middle cut back
            row.append(path[i] + a * (v * W / 2.0) - t * back)
            rown.append(n)
        P.append(row)
        N.append(rown)
    return np.array(P), np.array(N)


def _knot(mesh, mat, c, R, Wk, depth, t, n=28):
    """The knot: a band of ribbon round the pinch -- a short rounded barrel along x (the spread), Wk long, round the
    loops' layers (across y) and their pinch (Wk*1.32 high along z), its rims rounded."""
    hx = 0.5 * Wk
    ry, rz = max(depth / 2.0, 0.34 * Wk) + t, 0.66 * Wk + t      # round the loops' pinch (Wk wide): it hides it
    rings = 9
    pos, nrm, tri = [], [], []
    for i in range(rings + 1):
        u = -1.0 + 2.0 * i / rings                                 # along x, -1..1
        bulge = math.sqrt(max(0.0, 1.0 - (abs(u) ** 6)))           # flat in the middle, rounded at the rims
        for k in range(n):
            a = 2.0 * math.pi * k / n
            d = np.array([0.0, ry * math.cos(a), rz * math.sin(a)]) * (0.72 + 0.28 * bulge)
            p = np.array([u * hx, 0.0, 0.0]) + d
            nn = np.array([-(u ** 5) * 1.6 / max(hx, 1e-6) * 0.05, math.cos(a) / max(ry, 1e-6), math.sin(a) / max(rz, 1e-6)])
            pos.append(c + R @ p)
            nrm.append(R @ nn)
    for i in range(rings):
        for k in range(n):
            k2 = (k + 1) % n
            a0, a1, b0, b1 = i * n + k, i * n + k2, (i + 1) * n + k, (i + 1) * n + k2
            for (u_, v_, w_) in ((a0, b0, b1), (a0, b1, a1)):
                g = np.cross(np.asarray(pos[v_]) - pos[u_], np.asarray(pos[w_]) - pos[u_])
                want = np.asarray(nrm[u_]) + nrm[v_] + nrm[w_]
                tri.append((u_, v_, w_) if np.dot(g, want) >= 0.0 else (u_, w_, v_))
    # the barrel's two ends, closed
    for i, sg in ((0, -1.0), (rings, 1.0)):
        cpos = [c + R @ np.array([(-1.0 + 2.0 * i / rings) * hx, 0.0, 0.0])] + [pos[i * n + k] for k in range(n)]
        nx = R @ np.array([sg, 0.0, 0.0])
        ctri = []
        for k in range(n):
            u_, v_, w_ = 0, 1 + k, 1 + (k + 1) % n
            g = np.cross(np.asarray(cpos[v_]) - cpos[u_], np.asarray(cpos[w_]) - cpos[u_])
            ctri.append((u_, v_, w_) if np.dot(g, nx) >= 0.0 else (u_, w_, v_))
        mesh.add(mat, cpos, [nx] * len(cpos), ctri)
    mesh.add(mat, pos, nrm, tri)


def _res(L):
    """The loops' and tails' resolution for a bow this big (the tree's small presents need less)."""
    if L < 0.14:
        return 28, 4
    if L < 0.3:
        return 36, 5
    return 44, 6


def bow_front(mesh, mat, c, L, yaw=0.0, W=None, tilt=14.0, tail_len=None, tail_angle=26.0, t=None, tails=True):
    """A bow facing the bow's front (+y turned by yaw), its knot's middle at c: loops L long spread along x and rising by
    tilt, tails hanging down the front, splayed tail_angle from the vertical. The candy canes' bow."""
    R = _rot(yaw)
    c = np.asarray(c, dtype=np.float64)
    Wt = W or 0.62 * L
    Wk = 0.48 * Wt
    gap = 0.2 * L
    t = t or max(0.002, 0.012 * L)
    nr, na = _res(L)
    for sgn in (1, -1):
        P, N = _loop_grid(L, Wt, Wk, gap, tilt, sgn, n_round=nr, n_across=na)
        ribbon_solid(mesh, mat, P @ R.T + c, N @ R.T, t)
    tl = tail_len or 1.05 * L
    tw = 0.52 * Wt
    for sgn in ((1, -1) if tails else ()):
        a = math.radians(tail_angle)
        d = np.array([sgn * math.sin(a), 0.0, -math.cos(a)])
        path, across = [], []
        for k in range(9):
            s = k / 8.0
            wave = 0.05 * L * math.sin(math.pi * s)                # a gentle wave out of the front
            p = np.array([sgn * 0.08 * L, gap * 0.25 + wave, -0.12 * Wk]) + d * (tl * s)
            path.append(p)
            twist = math.radians(sgn * 14.0 * s)                   # the tail turns a little as it hangs
            across.append(np.array([math.cos(a) * math.cos(twist), math.sin(twist), sgn * math.sin(a) * math.cos(twist)]))
        P, N = _tail_grid(path, across, tw, 0.45 * tw, n_across=max(2, na - 2))
        # the tail's face towards the front (+y)
        flip = np.einsum("ijk,k->ij", N, np.array([0.0, 1.0, 0.0])) < 0.0
        N[flip] *= -1.0
        ribbon_solid(mesh, mat, P @ R.T + c, N @ R.T, t)
    _knot(mesh, mat, c, R, Wk, 2.0 * gap * 0.35, t)


def bow_top(mesh, mat, c, L, yaw=0.0, W=None, tilt=32.0, tail_len=None, reach=None, t=None, tails=True):
    """A bow standing on a lid, its knot's foot at c: loops L long spread along x (turned by yaw) rising by tilt, the
    tails lying on the lid point-symmetric (one out to +x -y, one to -x +y), no longer than reach (the lid's room). The
    presents' bow."""
    R = _rot(yaw)
    c = np.asarray(c, dtype=np.float64)
    Wt = W or 0.6 * L
    Wk = 0.48 * Wt
    gap = 0.2 * L
    t = t or max(0.0015, 0.012 * L)
    nr, na = _res(L)
    up = Wk * 0.42 + t                                             # the knot's middle over the lid
    k0 = c + np.array([0.0, 0.0, up])
    for sgn in (1, -1):
        P, N = _loop_grid(L, Wt, Wk, gap, tilt, sgn, n_round=nr, n_across=na)
        ribbon_solid(mesh, mat, P @ R.T + k0, N @ R.T, t)
    tl = min(tail_len or 0.95 * L, reach or 1e9)
    tw = 0.5 * Wt
    for sgn in ((1, -1) if tails else ()):
        ang = math.radians(-32.0)                                  # out at 32 deg off the spread, point-symmetric
        d = np.array([sgn * math.cos(ang), sgn * math.sin(ang), 0.0])
        path, across = [], []
        for k in range(7):
            s = k / 6.0
            lift = up * 0.7 * (1.0 - s) ** 2 + t                   # from under the knot down onto the lid
            path.append(np.array([0.0, 0.0, lift]) + d * (0.1 * L + tl * s))
            across.append(np.array([-d[1], d[0], 0.0]))
        P, N = _tail_grid(path, across, tw, 0.45 * tw, n_across=max(2, na - 2))
        flip = N[..., 2] < 0.0
        N[flip] *= -1.0                                            # face up
        ribbon_solid(mesh, mat, P @ R.T + c, N @ R.T, t)
    _knot(mesh, mat, k0, R, Wk, 2.0 * gap * 0.35, t)
