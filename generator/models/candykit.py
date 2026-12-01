"""candykit (r35): candy canes whose stripes are exact helices.

The owner (2026-12-01): "fix the candy cains having pixelated stripes around it". r29's giant cane gave each quad of a
36-sided tube one stripe's colour (a staircase round every stripe's edge) and the dais's little canes were eight-sided
tubes in red and cream segments (rings, not a spiral). Here each stripe is a strip of its own whose edges lie on the
helix, the tube is smooth (60 sides), and the ends are closed by half balls. Used by m_xmas2.cane (the giant ones) and
m_xmas.decor (the dais's). Everything in the GAME frame (x east, y north, z up, metres). Deterministic.
"""
import math

import numpy as np

from kit29 import unit
from meshkit import Material

CANE_WHITE = Material("xmas_cane_white", (0.93, 0.92, 0.9), rough=0.2)
CANE_RED = Material("xmas_cane_red", (0.72, 0.02, 0.04), rough=0.18)
CANE_GREEN = Material("xmas_cane_green", (0.03, 0.36, 0.12), rough=0.2)
# a wide red band, a green pin-stripe, a thin red one, on white (one turn of the stripe)
BANDS = [(0.0, 0.30, CANE_RED), (0.30, 0.36, CANE_WHITE), (0.36, 0.41, CANE_GREEN), (0.41, 0.55, CANE_WHITE),
         (0.55, 0.62, CANE_RED), (0.62, 1.0, CANE_WHITE)]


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


def helix_tube(mesh, path, r, bands, pitch, cols=60):
    """r35: a tube along path whose stripes are exact helices. bands: [(q0, q1, material)] over one turn of the stripe
    (q = the angle's fraction + the arc length / pitch, mod 1). Each band is a strip of its own whose edges lie on the
    helix q = q0 and q = q1 -- smooth at any distance. r29's striped_tube gave each quad one stripe's material: a
    staircase round every stripe's edge (the owner, 2026-12-01: "the candy cains having pixelated stripes around it")."""
    F = frames(path)
    for q0, q1, mat in bands:
        nc = max(2, int(math.ceil((q1 - q0) * cols)))
        pos, nrm, tri = [], [], []
        for (p, t, nn, bb, s) in F:
            for c in range(nc + 1):
                a = 2 * math.pi * (q0 + (q1 - q0) * c / nc - s / pitch)
                d = nn * math.cos(a) + bb * math.sin(a)
                pos.append(p + d * r)
                nrm.append(d)
        W = nc + 1
        for i in range(len(F) - 1):
            for c in range(nc):
                a0, a1, b0, b1 = i * W + c, i * W + c + 1, (i + 1) * W + c, (i + 1) * W + c + 1
                tri += [(a0, b1, b0), (a0, a1, b1)]       # counter-clockwise from outside (as striped_tube's)
        mesh.add(mat, pos, nrm, tri)
    return F


def dome(mesh, mat, fr, r, sg, nu=48, nv=10):
    """A half ball closing a tube's end: fr the end's frame (point, tangent, normal, binormal, s), bulging along sg*tangent."""
    p, t, nn, bb = fr[0], fr[1] * sg, fr[2], fr[3]
    pos, nrm, tri = [], [], []
    for j in range(nv + 1):
        v = (math.pi / 2) * j / nv                       # 0 at the rim, pi/2 at the tip
        for i in range(nu):
            a = 2 * math.pi * i / nu
            d = (nn * math.cos(a) + bb * math.sin(a)) * math.cos(v) + t * math.sin(v)
            pos.append(p + d * r)
            nrm.append(d)
    for j in range(nv):
        for i in range(nu):
            i2 = (i + 1) % nu
            a0, a1, b0, b1 = j * nu + i, j * nu + i2, (j + 1) * nu + i, (j + 1) * nu + i2
            for (u_, v_, w_) in ((a0, a1, b1), (a0, b1, b0)):
                g = np.cross(pos[v_] - pos[u_], pos[w_] - pos[u_])
                tri.append((u_, v_, w_) if np.dot(g, nrm[u_] + nrm[v_] + nrm[w_]) >= 0 else (u_, w_, v_))
    mesh.add(mat, pos, nrm, tri)



def cane(mesh, base, height, r, hook_r, pitch, yaw=0.0, n_shaft=60, n_hook=36, cols=60, bands=None):
    """A candy cane standing at base (its foot), height to the hook's top, tube radius r, the hook (radius hook_r, round
    to 1.12 pi) leaning over local +x turned by yaw; one turn of the stripe every pitch metres. Returns the frames."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    R = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    b = np.asarray(base, dtype=np.float64)
    top = height - hook_r - r
    path = [(0.0, 0.0, z) for z in np.linspace(0.0, top, n_shaft)]
    for a in np.linspace(0.0, math.pi * 1.12, n_hook)[1:]:
        path.append((hook_r * (1 - math.cos(a)), 0.0, top + hook_r * math.sin(a)))
    path = [np.asarray(p) @ R.T + b for p in path]
    F = helix_tube(mesh, path, r, bands or BANDS, pitch, cols=cols)
    dome(mesh, CANE_WHITE, F[-1], r, 1.0, nu=cols)
    dome(mesh, CANE_WHITE, F[0], r, -1.0, nu=cols)
    return F
