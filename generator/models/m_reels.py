"""m_reels (r45): the slot machines' own reels -- the owner: "remove the hud/ui and use actual tables". Sit down at one of the game's wall
machines and its glass becomes a cabinet with real reels that turn behind a window, a sign, a ledge with plates to press and, under it,
the glass that says what every symbol pays.

  python3 m_reels.py <out dir> [pictures dir]      (the pictures: reels/render.js; they are made when the dir is missing)

  cp_reels_<theme>          the cabinet; pivot the machine's own frame (shared/tables.lua: x right, y towards the stool, z from the floor;
                            the machine's glass is at y -0.250, its plinth's front at 0)
  cp_reel_<theme>_<symbol>  a symbol on its piece of a reel's drum: pivot on the drum's AXIS, the piece facing +y at pitch 0; a piece is
                            0.4 rad of a drum of 0.5 m. Turning the pitch turns the reel.
  cp_reel_win               a gold frame for a piece that won (the same pivot)

Reels, windows and the ledge's places are in REELS below; generator/rails45.py writes them into the games' data.
Generated art only. Deterministic.
"""
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, cbox  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
THEMES = {"neon": (3, (1.0, 0.24, 0.43), ["WD", "S7", "B3", "B2", "BR", "CH", "XX"]),
          "crystal": (5, (0.43, 0.84, 1.0), ["WD", "SC", "PL", "CR", "DM", "AC", "KG", "QN", "JK", "TN"]),
          "combat": (5, (1.0, 0.48, 0.10), ["SK", "GR", "BD", "CM", "RF", "PS", "KN", "AM"]),
          "jackpot": (5, (0.70, 0.36, 1.0), ["NE", "JP", "GD", "HS", "BL", "DC", "CN"])}
REELS = {"r": 0.5, "step": 0.4, "w": 0.2, "gap": {3: 0.034, 5: 0.016}, "axis_y": -0.575, "axis_z": 1.83,
         "half": 0.285, "x": 0.622, "z0": 1.30, "z1": 2.275, "back": -0.262, "front": -0.035,
         "ledge": ((-0.035, 1.475), (0.055, 1.385)), "strip": (1.475, 1.545), "pays": (0.66, 1.26, 1.20)}


def centres(n):
    """the reels' middles from the sitter's left (+x) to the right"""
    p = REELS["w"] + REELS["gap"][n]
    return [((n - 1) / 2 - k) * p for k in range(n)]


def arc(m, mat, r, x0, x1, a0, a1, n=7, uv=None):
    """a piece of the drum's outside: x0..x1, from angle a0 (low) to a1 (high); the picture's left at +x (the sitter's left)"""
    P, N, U, T = [], [], [], []
    for i in range(n + 1):
        t = a0 + (a1 - a0) * i / n
        for x, u in ((x1, 0.0), (x0, 1.0)):
            P.append((x, r * math.cos(t), r * math.sin(t)))
            N.append((0, math.cos(t), math.sin(t)))
            U.append((u, 1 - i / n))
    for i in range(n):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2
        T += [(a, b, c), (a, c, d)]
    m.add(mat, P, N, T, U if uv else None)


def quad(m, mat, p, n, uv=False):
    """four corners in a ring, drawn on the side of the normal n whichever way round they are given"""
    a, b, c = ([p[i][k] for k in range(3)] for i in range(3))
    u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
    g = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    right = sum(g[k] * n[k] for k in range(3)) > 0
    m.add(mat, p, [n] * 4, [(0, 1, 2), (0, 2, 3)] if right else [(0, 2, 1), (0, 3, 2)], uv=[(0, 1), (1, 1), (1, 0), (0, 0)] if uv else None)


def read(d, name):
    return open(os.path.join(d, name + ".png"), "rb").read()


def small(data, size):
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert("RGB").resize(size, Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return b.getvalue()


def piece(theme, sym, pics):
    m = Mesh("cp_reel_%s_%s" % (theme, sym.lower()))
    h = REELS["step"] / 2 - 0.002
    mat = Material("reel_%s_%s" % (theme, sym.lower()), (1, 1, 1), rough=0.35, texture=small(read(pics, "%s_%s" % (theme, sym)), (256, 256)), emissive=(0.8, 0.8, 0.8), emissive_map=True)
    arc(m, mat, REELS["r"], -REELS["w"] / 2, REELS["w"] / 2, -h, h, uv=True)
    return m


def win():
    m = Mesh("cp_reel_win")
    mat = Material("reel_win_lit", (1.0, 0.86, 0.45), rough=0.4, emissive=(1.0, 0.80, 0.32))
    r, w, h, t = REELS["r"] + 0.006, REELS["w"] / 2, REELS["step"] / 2 - 0.004, 0.0075
    a = t / r
    arc(m, mat, r, -w, w, h - a, h, 1)
    arc(m, mat, r, -w, w, -h, -h + a, 1)
    arc(m, mat, r, -w, -w + t, -h + a, h - a, 6)
    arc(m, mat, r, w - t, w, -h + a, h - a, 6)
    return m


def cabinet(theme, pics):
    n, c, _ = THEMES[theme]
    R = REELS
    X, z0, z1, yb, yf = R["x"], R["z0"], R["z1"], R["back"], R["front"]
    (la, lz), (lb, lw) = R["ledge"]
    wz0, wz1 = R["axis_z"] - R["half"], R["axis_z"] + R["half"]
    half = (n * R["w"] + (n - 1) * R["gap"][n]) / 2
    m = Mesh("cp_reels_" + theme)
    shell = Material("reels_shell_" + theme, tuple(0.018 + 0.05 * v for v in c), rough=0.28, metal=0.55)
    dark = Material("reels_inside", (0.006, 0.006, 0.008), rough=0.9)
    brass = Material("plate_brass", (0.80, 0.60, 0.26), rough=0.30, metal=0.9)
    tube = Material("reels_tube_" + theme, c, rough=0.4, emissive=c)
    glass = Material("reels_strip", (0.010, 0.010, 0.014), rough=0.12, metal=0.0)
    sign = Material("reels_sign_" + theme, (1, 1, 1), rough=0.3, texture=read(pics, "sign_" + theme), emissive=(1, 1, 1), emissive_map=True)
    pays = Material("reels_pays_" + theme, (1, 1, 1), rough=0.25, texture=read(pics, "pays_" + theme), emissive=(0.75, 0.75, 0.75), emissive_map=True)
    # the shell: sides, top, the ledge with its underside
    for s in (-1, 1):
        quad(m, shell, [(s * X, yb, z0), (s * X, yf, z0), (s * X, yf, z1), (s * X, yb, z1)], (s, 0, 0))
        quad(m, shell, [(s * X, la, lz), (s * X, lb, lw), (s * X, lb, lw - 0.016), (s * X, la, z0)], (s, 0, 0))
    quad(m, shell, [(-X, yf, z1), (X, yf, z1), (X, yb, z1), (-X, yb, z1)], (0, 0, 1))
    q = math.sqrt(0.5)
    quad(m, shell, [(X, lb, lw), (-X, lb, lw), (-X, la, lz), (X, la, lz)], (0, q, q))
    quad(m, brass, [(X, lb, lw - 0.016), (-X, lb, lw - 0.016), (-X, lb, lw), (X, lb, lw)], (0, 1, 0))
    d = (0.09, lw - 0.016 - z0)
    k = math.hypot(*d)
    quad(m, shell, [(X, la, z0), (-X, la, z0), (-X, lb, lw - 0.016), (X, lb, lw - 0.016)], (0, d[1] / k, -d[0] / k))
    quad(m, shell, [(-X, yb, z0), (X, yb, z0), (X, la, z0), (-X, la, z0)], (0, 0, -1))
    # the front round the window
    def front(mat, x0, x1, a, b, y=yf, uv=False):
        quad(m, mat, [(x1, y, a), (x0, y, a), (x0, y, b), (x1, y, b)], (0, 1, 0), uv)
    front(shell, -X, X, wz1, z1)
    front(glass, -X, X, lz, wz0)
    for s in (-1, 1):
        front(shell, min(s * half, s * X), max(s * half, s * X), wz0, wz1)
    front(sign, -0.56, 0.56, wz1 + 0.012, wz1 + 0.012 + 0.14, yf + 0.002, True)
    # the window's reveal, black inside so nothing of the machine shows between the reels
    for s in (-1, 1):
        quad(m, dark, [(s * half, yf, wz0), (s * half, yb + 0.004, wz0), (s * half, yb + 0.004, wz1), (s * half, yf, wz1)], (-s, 0, 0))
    quad(m, dark, [(-half, yf, wz0), (half, yf, wz0), (half, yb, wz0), (-half, yb, wz0)], (0, 0, 1))
    quad(m, dark, [(-half, yb, wz1), (half, yb, wz1), (half, yf, wz1), (-half, yf, wz1)], (0, 0, -1))
    quad(m, dark, [(half, -0.244, wz0), (-half, -0.244, wz0), (-half, -0.244, wz1), (half, -0.244, wz1)], (0, 1, 0))
    # bars between the reels, a lit tube round the window
    cx = centres(n)
    for a, b in zip(cx, cx[1:]):
        g = R["gap"][n]
        cbox(m, brass, ((a + b) / 2, yf - 0.014, R["axis_z"]), (g - 0.002, 0.026, 2 * R["half"]), ch=0.003)
    t = 0.007
    for (x0, x1, a, b) in ((-half - t, half + t, wz1, wz1 + t), (-half - t, half + t, wz0 - t, wz0), (-half - t, -half, wz0, wz1), (half, half + t, wz0, wz1)):
        cbox(m, tube, ((x0 + x1) / 2, yf + 0.003, (a + b) / 2), (x1 - x0, 0.010, b - a), ch=0.002)
    for s in (-1, 1):
        cbox(m, tube, (s * (X - 0.012), yf + 0.003, (wz0 + z1) / 2), (0.008, 0.010, z1 - wz0 - 0.03), ch=0.002)
    # the glass under it: what every symbol pays
    a, b, w = R["pays"]
    y = -0.150
    cbox(m, shell, (0, y - 0.022, (a + b) / 2), (w + 0.03, 0.04, b - a + 0.03), ch=0.004)
    quad(m, pays, [(w / 2, y, a), (-w / 2, y, a), (-w / 2, y, b), (w / 2, y, b)], (0, 1, 0), True)
    return m


def build_all(pics):
    if not os.path.exists(os.path.join(pics, "pays_jackpot.png")):
        subprocess.check_call(["node", os.path.join(HERE, "reels", "render.js"), pics])
    out = {"cp_reel_win": win()}
    for t, (n, c, syms) in THEMES.items():
        out["cp_reels_" + t] = cabinet(t, pics)
        for s in syms:
            out["cp_reel_%s_%s" % (t, s.lower())] = piece(t, s, pics)
    return out


if __name__ == "__main__":
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    pics = sys.argv[2] if len(sys.argv) > 2 else os.path.join(outdir, "reels")
    for name, mesh in build_all(pics).items():
        mesh.write_glb(os.path.join(outdir, name + ".glb"))
        v, t = mesh.counts()
        print("%-24s %5d v %5d t" % (name, v, t))
