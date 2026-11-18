"""m_snake (r23): the Terrarium's snakes, as flipbook frames for crystal_palace's client (client/terrarium.lua).

  python3 m_snake.py <out dir> [--png]

  cp_snake_<species>_<k>   one snake of a species lying on the ground, its body in the k-th of FRAMES phases of the
                           wave it slithers with (lateral undulation): k = 0 .. FRAMES-1.

Species: "python" (a Burmese python: tan with dark brown, black-edged saddles, cream belly, 2.4 m) and "boa" (an
emerald tree boa: green with white dorsal bars, yellow belly, 1.7 m).

The head's tip is the pivot and the body runs along -x behind it: a frame placed at the head's position with yaw =
the way the head travels lies where the snake is. Frame k's body is y = A env(s) sin(2 pi x / LAMBDA + 2 pi k / FRAMES),
so a snake whose head has travelled d metres shows frame round(FRAMES * d / LAMBDA) mod FRAMES: the wave then stands
still on the ground while the snake moves through it, as a real snake's body follows its head through the same
curves. Every frame has exactly the snake's length along its curved body, and lies on its belly (z >= 0).
"""
import io
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, sphere  # noqa: E402

FRAMES = 12
RINGS = 120                 # cross-sections along the body
SIDES = 16                  # vertices round a cross-section
TEX_W, TEX_H = 1024, 256    # texture: u (along the body, head at 0) x v (round the body: 0.25 top, 0.75 belly)

SPECIES = {
    "python": {"length": 2.4, "lam": 1.0, "amp": 0.10, "head_r": 0.030, "body_r": 0.050, "seed": 23},
    "boa": {"length": 1.7, "lam": 0.75, "amp": 0.075, "head_r": 0.024, "body_r": 0.032, "seed": 41},
}


def radius_profile(t, head_r, body_r):
    """Half-width of the body at t = s / length (0 = snout tip, 1 = tail tip)."""
    pts = [(0.0, 0.0), (0.004, 0.45 * head_r), (0.012, 0.80 * head_r), (0.024, 1.0 * head_r), (0.038, 0.96 * head_r),
           (0.052, 0.72 * head_r), (0.075, 0.68 * body_r), (0.16, 0.86 * body_r), (0.32, 0.98 * body_r),
           (0.50, 1.0 * body_r), (0.64, 0.92 * body_r), (0.78, 0.66 * body_r), (0.90, 0.34 * body_r),
           (0.97, 0.12 * body_r), (1.0, 0.03 * body_r)]
    xs = np.array([p[0] for p in pts])
    ys = np.array([p[1] for p in pts])
    # monotone cubic (Fritsch-Carlson) so the outline never overshoots
    h = np.diff(xs)
    d = np.diff(ys) / h
    m = np.zeros_like(ys)
    m[1:-1] = np.where(d[:-1] * d[1:] > 0, 2.0 / (1.0 / np.where(d[:-1] == 0, 1e-9, d[:-1]) +
                                                   1.0 / np.where(d[1:] == 0, 1e-9, d[1:])), 0.0)
    m[0], m[-1] = d[0], d[-1]
    t = np.clip(np.asarray(t, dtype=np.float64), 0.0, 1.0)
    i = np.clip(np.searchsorted(xs, t) - 1, 0, len(h) - 1)
    u = (t - xs[i]) / h[i]
    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]


def height_factor(t):
    """Height over half-width: the head flat, the body a little flatter than round."""
    return np.where(t < 0.06, 0.62 + 2.0 * np.clip(t, 0, 0.06), 0.84)


def envelope(t):
    """How much of the wave's amplitude each part of the body takes: the head nearly straight."""
    return np.clip((t - 0.03) / 0.22, 0.12, 1.0) * np.where(t > 0.9, 1.0 - 0.6 * (t - 0.9) / 0.1, 1.0)


def centerline(sp, phase):
    """(s, x, y) samples of the body's centreline: exactly sp['length'] long along the curve."""
    L, lam, A = sp["length"], sp["lam"], sp["amp"]
    xs = np.linspace(0.0, -1.4 * L, 6000)
    # envelope by approximate arc position (x / L), refined below by the true arc length
    t_guess = np.clip(-xs / L, 0, 1)
    for _ in range(3):
        ys = A * envelope(t_guess) * np.sin(2 * math.pi * xs / lam + phase)
        seg = np.hypot(np.diff(xs), np.diff(ys))
        s = np.concatenate([[0.0], np.cumsum(seg)])
        t_guess = np.clip(s / L, 0, 1)
    end = np.searchsorted(s, L)
    return s[:end + 1], xs[:end + 1], ys[:end + 1]


def body(sp, phase):
    """Positions, uvs and triangles of the body tube for one wave phase."""
    L = sp["length"]
    s_all, x_all, y_all = centerline(sp, phase)
    # rings denser at the head and the tail
    t_r = np.concatenate([np.linspace(0.0, 0.06, 24, endpoint=False), np.linspace(0.06, 0.92, RINGS - 40, endpoint=False),
                          np.linspace(0.92, 1.0, 16)])
    s_r = t_r * L
    cx = np.interp(s_r, s_all, x_all)
    cy = np.interp(s_r, s_all, y_all)
    # tangent (pointing from tail to head, i.e. +x on a straight body)
    eps = 1e-3
    tx = np.interp(s_r - eps, s_all, x_all) - np.interp(s_r + eps, s_all, x_all)
    ty = np.interp(s_r - eps, s_all, y_all) - np.interp(s_r + eps, s_all, y_all)
    tn = np.hypot(tx, ty)
    tx, ty = tx / tn, ty / tn
    nx, ny = -ty, tx                      # the body's left side
    r = radius_profile(t_r, sp["head_r"], sp["body_r"])
    hf = height_factor(t_r)
    pos, uv = [], []
    for i in range(len(t_r)):
        w, h = r[i], r[i] * hf[i]
        zc = 0.72 * h                     # the belly (flattened to 0.72 h) rests on the ground
        for j in range(SIDES + 1):        # one extra column so the texture's seam is not stretched
            th = 2 * math.pi * j / SIDES
            c, sn = math.cos(th), math.sin(th)
            z = zc + h * sn * (0.72 if sn < 0 else 1.0)
            pos.append((cx[i] + w * c * nx[i], cy[i] + w * c * ny[i], z))
            uv.append((t_r[i], j / SIDES))
    tri = []
    nv = SIDES + 1
    for i in range(len(t_r) - 1):
        for j in range(SIDES):
            a, b, c2, d = i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1
            tri += [(a, b, c2), (a, c2, d)]      # outward: round the body (j) then towards the tail (i)
    return np.array(pos), np.array(uv), np.array(tri), (cx, cy, tx, ty, nx, ny, r, hf)


# ----------------------------------------------------------------------------------------------- textures
def _noise(seed, w, h, cells_u, cells_v):
    """Smooth periodic value noise (w x h), cells_u x cells_v lattice cells, tiling round v."""
    rng = np.random.default_rng(seed)
    g = rng.random((cells_v, cells_u + 1))
    yy = (np.arange(h) + 0.5) / h * cells_v
    xx = (np.arange(w) + 0.5) / w * cells_u
    y0 = np.floor(yy).astype(int)
    x0 = np.floor(xx).astype(int)
    fy = yy - y0
    fx = xx - x0
    sy = fy * fy * (3 - 2 * fy)
    sx = fx * fx * (3 - 2 * fx)
    y1 = (y0 + 1) % cells_v
    x1 = np.minimum(x0 + 1, cells_u)
    a = g[y0][:, x0] * (1 - sx) + g[y0][:, x1] * sx
    b = g[y1][:, x0] * (1 - sx) + g[y1][:, x1] * sx
    return a * (1 - sy)[:, None] + b * sy[:, None]


def scales(L):
    """Multiplier (h, w) drawing overlapping scales: rows along the body, columns round it."""
    u = (np.arange(TEX_W) + 0.5) / TEX_W * L / 0.014        # scale rows along the body
    v = (np.arange(TEX_H) + 0.5) / TEX_H * 44               # scales round the body
    U, V = np.meshgrid(u, v)
    V2 = V + 0.5 * (np.floor(U) % 2)                         # every other row offset by half a scale
    fu, fv = U - np.floor(U), V2 - np.floor(V2)
    d = np.maximum(np.abs(fu - 0.5) * 1.2, np.abs(fv - 0.5))  # diamond-ish cell
    return 0.86 + 0.18 * np.clip(1.0 - d * 1.9, 0, 1)


def texture(name, sp):
    L = sp["length"]
    v = (np.arange(TEX_H) + 0.5) / TEX_H
    u = (np.arange(TEX_W) + 0.5) / TEX_W
    U, V = np.meshgrid(u, v)
    top = np.cos(2 * math.pi * (V - 0.25))           # 1 on the back, -1 on the belly
    belly = np.clip((-top - 0.55) / 0.3, 0, 1)
    img = np.zeros((TEX_H, TEX_W, 3))
    if name == "python":
        # a Burmese python: dark brown blotches, edged in black, in a network of tan (cells of a Voronoi pattern
        # over the skin, measured in metres along the body and round it so the blotches keep their shape)
        net = np.array([0.74, 0.58, 0.33])
        dark = np.array([0.34, 0.22, 0.12])
        edge = np.array([0.10, 0.07, 0.04])
        cream = np.array([0.88, 0.82, 0.62])
        circ = 0.30
        rng = np.random.default_rng(sp["seed"])
        n_u = int(L / 0.075)
        pts = []
        for a in range(n_u):
            for b in range(4):
                pts.append(((a + 0.5 + rng.uniform(-0.35, 0.35)) * L / n_u,
                            ((b + 0.5) / 4.0 + rng.uniform(-0.08, 0.08) + 0.125 * (a % 2)) % 1.0 * circ))
        pts = np.array(pts)
        X, Y = U * L, V * circ
        d1 = np.full(X.shape, 9.0)
        d2 = np.full(X.shape, 9.0)
        for (px, py) in pts:
            dy = np.abs(Y - py)
            dy = np.minimum(dy, circ - dy)              # round the body
            dd = np.hypot(X - px, dy)
            d2 = np.where(dd < d1, d1, np.minimum(d2, dd))
            d1 = np.minimum(d1, dd)
        gap = (d2 - d1) * 0.5                           # distance to the cell's edge
        wob = _noise(sp["seed"] + 7, TEX_W, TEX_H, int(L / 0.03), 12) - 0.5
        border = 0.009 + 0.006 * np.clip(0.4 - top, 0, 1) + 0.004 * wob
        img = np.zeros((TEX_H, TEX_W, 3))
        img[:] = net
        img = np.where((gap > border)[..., None], dark, img)
        img = np.where(((gap > border) & (gap < border + 0.004))[..., None], edge, img)
        # lighter flanks, a cream belly
        img = img * (0.94 + 0.06 * np.clip(top + 0.5, 0, 1))[..., None]
        img = img * (1 - belly[..., None]) + cream * belly[..., None]
        # the head: tan with a dark arrowhead on top and a dark stripe through each eye
        head = U < 0.05
        arrow = head & (U > 0.012) & (np.abs(V - 0.25) < 0.03 + 0.7 * np.clip(U - 0.012, 0, None))
        img = np.where(head[..., None] & ~arrow[..., None], net * 0.95, img)
        img = np.where(arrow[..., None], dark, img)
        img = np.where((head & (np.abs(np.abs(V - 0.25) - 0.18) < 0.02))[..., None], edge, img)
        img = img * (1 - belly[..., None]) + cream * belly[..., None]
    else:
        green = np.array([0.10, 0.52, 0.17])
        light = np.array([0.36, 0.70, 0.20])
        white = np.array([0.93, 0.96, 0.88])
        yellow = np.array([0.88, 0.86, 0.42])
        side = np.clip((0.35 - top) / 0.7, 0, 1)
        img[:] = green
        img = img * (1 - side[..., None]) + light * side[..., None]
        # white bars across the back every ~9 cm, a broken line along the spine between them
        pos_m = U * L
        bar = (np.abs(((pos_m / 0.09) % 1.0) - 0.5) < 0.09) & (top > 0.55)
        spine = (np.abs(V - 0.25) < 0.012) & (((pos_m / 0.03) % 1.0) < 0.6)
        n = _noise(sp["seed"], TEX_W, TEX_H, int(L / 0.05), 10)
        bar = bar & (n > 0.3) & (U > 0.07)
        img = np.where((bar | (spine & (U > 0.07)))[..., None], white, img)
        img = img * (1 - belly[..., None]) + yellow * belly[..., None]
    img = img * scales(L)[..., None]
    # a lighter, glossier sheen along the very top
    img = np.clip(img * (1.0 + 0.06 * np.clip(top, 0, 1))[..., None], 0, 1)
    # the tail tip darkens a little, the snout too
    tip = np.clip((U - 0.96) / 0.04, 0, 1) * 0.25 + np.clip((0.01 - U) / 0.01, 0, 1) * 0.2
    img = img * (1 - tip[..., None])
    return Image.fromarray((img * 255).astype(np.uint8), "RGB")


def png_bytes(img):
    b = io.BytesIO()
    img.save(b, "PNG", optimize=True)
    return b.getvalue()


def snake_mesh(name, sp, k, tex_png):
    phase = 2 * math.pi * k / FRAMES
    pos, uv, tri, geo = body(sp, phase)
    mesh = Mesh("cp_snake_%s_%d" % (name, k))
    skin = Material("snake_%s_skin" % name, (1.0, 1.0, 1.0), rough=0.38, metal=0.0, texture=tex_png)
    mesh.add_smooth(skin, pos, tri, uv=uv)
    # eyes: two small glossy black beads on the sides of the head
    cx, cy, tx, ty, nx, ny, r, hf = geo
    i = 7                                   # a ring just behind the widest part of the head
    eye_mat = Material("snake_eye", (0.02, 0.02, 0.02), rough=0.12, metal=0.0)
    for side in (1, -1):
        ex = cx[i] + side * nx[i] * r[i] * 0.80 - tx[i] * 0.0
        ey = cy[i] + side * ny[i] * r[i] * 0.80
        ez = 0.72 * r[i] * hf[i] + r[i] * hf[i] * 0.42
        ep, et = sphere((ex, ey, ez), sp["head_r"] * 0.17, nu=12, nv=8)
        mesh.add_smooth(eye_mat, ep, et)
    return mesh


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "glb"
    os.makedirs(out, exist_ok=True)
    made = []
    for name, sp in SPECIES.items():
        tex = texture(name, sp)
        if "--png" in sys.argv:
            tex.save(os.path.join(out, "snake_%s_skin.png" % name))
        tex_png = png_bytes(tex)
        for k in range(FRAMES):
            mesh = snake_mesh(name, sp, k, tex_png)
            path = os.path.join(out, "cp_snake_%s_%d.glb" % (name, k))
            mesh.write_glb(path)
            lo, hi = mesh.bounds()
            v, t = mesh.counts()
            made.append((os.path.basename(path), v, t, [round(x, 3) for x in lo], [round(x, 3) for x in hi]))
    for row in made:
        print("  %-26s %5d verts %5d tris  min %s max %s" % row)
    print("m_snake: %d snake frame(s) -> %s" % (len(made), out))


if __name__ == "__main__":
    main()
