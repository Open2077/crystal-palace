"""m_boutique (r41): the palace's clothing stores -- a glass pavilion and what stands in it.

  python3 m_boutique.py <out dir> [--only key,key] [--png]

The owner (2026-12-14): "add proper clothing rooms and clothing stores in free space in palace". A store is an island
pavilion on a hall's open floor (generator/build41_shops.py places it and fills it); every piece is one model, so
nothing in it can drift out of line with anything else.

  cp_boutique_shell       the pavilion, 14.0 x 8.0 x 3.6 m. Its frame: x along the front (the middle 0), y from the
                          front (0) to the back (8), z up from the hall's floor. A low stone sill, bronze posts and
                          mullions, glass on the front and both ends, a 2.8 m doorway in the middle of the front, a
                          fascia round the top, a solid back wall (panelled inside, three lit posters outside), a
                          floor of dark stone a step (5 cm) over the hall's, a ceiling with four light troughs.
  cp_boutique_sign_<x>    the store's name in lit letters for the fascia over the door (atelier, maison),
                          between the fascia's gold line and the roof's edge (5.2 x 0.355 m).
  cp_boutique_rack        a clothes rail on two posts (2.0 m, the rail 1.66 m up): the game's hanging clothes hang on it.
  cp_boutique_table       a display table (1.8 x 0.9 x 0.8 m, a stone top on bronze legs, a shelf under it).
  cp_boutique_plinth      a mannequin's round plinth (1.0 m across, 0.2 high) with a lit ring.
  cp_boutique_counter     the cash desk (2.4 x 0.75 x 1.05 m) with its till screen.
  cp_boutique_cabin       a fitting room (1.5 x 1.6 x 2.4 m): panelled walls, a curtain drawn half across its front on
                          a rail, a bench, a mirror on one wall, hooks. Its frame: x across its front (middle 0), y
                          from its front (0) to its back wall (1.6).
  cp_boutique_mirror      a standing mirror (0.72 x 1.95 m) in a bronze frame, leaning back on its stand.

Glass is a material named "..._glass" (NCWE Studio makes it the game's glass); the mirrors are polished metal.
"""
import io
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, cbox, frustum_smooth  # noqa: E402

SERIF = "/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyrebonum-bold.otf"
SERIF_FB = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
L, D, H = 14.0, 8.0, 3.6          # the pavilion: along its front, its depth, its height
SILL, FASCIA, CEIL = 0.38, 2.95, 3.15
DOOR_W, DOOR_H = 2.8, 2.65
POST, WALL = 0.24, 0.20
FLOOR = 0.05                      # the shop's floor over the hall's
BRONZE = (0.36, 0.27, 0.16)
GOLD = (0.80, 0.63, 0.26)
STONE = (0.10, 0.10, 0.12)
CREAM = (0.86, 0.82, 0.74)
SIGNS = {"atelier": "ATELIER CRYSTAL", "maison": "MAISON ORBITALE"}


def _font(px):
    return ImageFont.truetype(SERIF if os.path.exists(SERIF) else SERIF_FB, int(px))


def png(img):
    b = io.BytesIO()
    img.save(b, "PNG", optimize=True)
    return b.getvalue()


def quad(mesh, mat, p0, p1, p2, p3, uv=((0, 1), (1, 1), (1, 0), (0, 0))):
    """A textured rectangle p0..p3 (counter-clockwise seen from its front): p0 bottom left, p1 bottom right."""
    P = np.array([p0, p1, p2, p3], dtype=float)
    n = np.cross(P[1] - P[0], P[3] - P[0])
    mesh.add(mat, P, [n] * 4, [(0, 1, 2), (0, 2, 3)], uv)


def bx(mesh, mat, x0, y0, z0, x1, y1, z1):
    box(mesh, mat, ((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)))


# ---------------------------------------------------------------------------------------------- pictures
def panel_png(w=1024, h=512):
    """The back wall inside: cream panels with a fine bronze inlay, a dado rail."""
    img = Image.new("RGB", (w, h), (214, 205, 186))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(41)
    a = np.asarray(img).astype(float) + rng.normal(0, 2.2, (h, w, 1))
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img)
    n = 14
    for i in range(n):
        x0, x1 = i * w / n + 9, (i + 1) * w / n - 9
        d.rectangle((x0, 26, x1, h * 0.60), outline=(150, 118, 62), width=3)
        d.rectangle((x0 + 9, 35, x1 - 9, h * 0.60 - 9), outline=(184, 160, 112), width=1)
        d.rectangle((x0, h * 0.70, x1, h - 26), outline=(150, 118, 62), width=3)
    d.rectangle((0, h * 0.635, w, h * 0.665), fill=(150, 118, 62))
    return img


def poster_png(k, w=512, h=512):
    """A lit poster for the back wall outside: a figure in a few flat shapes, the season's line."""
    pal = [((16, 20, 44), (222, 178, 92), (236, 232, 222)), ((44, 14, 26), (236, 196, 120), (240, 236, 228)),
           ((12, 36, 40), (120, 214, 208), (236, 240, 238))][k % 3]
    img = Image.new("RGB", (w, h), pal[0])
    d = ImageDraw.Draw(img)
    for i in range(h):                                   # a soft light from above
        t = i / h
        d.line([(0, i), (w, i)], fill=tuple(int(c * (1.25 - 0.55 * t)) for c in pal[0]))
    cx = w * (0.36, 0.64, 0.42)[k % 3]
    # a standing figure: head, shoulders, a long coat
    d.ellipse((cx - 22, 70, cx + 22, 118), fill=pal[1])
    d.polygon([(cx - 62, 140), (cx + 62, 140), (cx + 92, 400), (cx + 30, 430), (cx, 300), (cx - 30, 430), (cx - 92, 400)], fill=pal[1])
    d.polygon([(cx - 10, 140), (cx + 10, 140), (cx, 250)], fill=pal[0])
    f = _font(40)
    d.text((w / 2, h - 58), ("NEW SEASON", "CRYSTAL COUTURE", "RESORT 2077")[k % 3], font=f, fill=pal[2], anchor="mm")
    d.rectangle((14, 14, w - 14, h - 14), outline=pal[1], width=3)
    return img


SIGN_W, SIGN_H, SIGN_T = 5.2, 0.355, 0.06      # the sign: it fits the fascia (FASCIA .. H - 0.2) under the roof's edge
SIGN_FACE = (5.16, 5.16 / 16.0)                # its lit face: 16 to 1, the picture's own shape (2048 x 128)


def sign_png(text, w=2048, h=None):
    """The store's name in lit letters, a gold line under it; the picture has the face's own shape (no stretching)."""
    h = h or int(round(w * SIGN_FACE[1] / SIGN_FACE[0] / 4.0)) * 4
    img = Image.new("RGB", (w, h), (10, 10, 13))
    d = ImageDraw.Draw(img)
    f = _font(h * 0.62)
    tw = d.textlength(text, font=f)
    while tw > w - 150:
        f = _font(f.size - 4)
        tw = d.textlength(text, font=f)
    d.text((w / 2, h * 0.46), text, font=f, fill=(255, 226, 150), anchor="mm")
    d.line([(60, h - 14), (w - 60, h - 14)], fill=(214, 172, 86), width=4)
    return img


# ---------------------------------------------------------------------------------------------- the pavilion
def shell():
    m = Mesh("cp_boutique_shell")
    frame = Material("cp_boutique_frame", BRONZE, rough=0.42, metal=0.85)
    gold = Material("cp_boutique_gold", GOLD, rough=0.32, metal=0.9)
    stone = Material("cp_boutique_stone", STONE, rough=0.22, metal=0.0)
    dark = Material("cp_boutique_dark", (0.05, 0.05, 0.06), rough=0.5)
    white = Material("cp_boutique_ceiling", (0.90, 0.89, 0.86), rough=0.8)
    glow = Material("cp_boutique_glow", (1.0, 0.93, 0.80), rough=0.5, emissive=(1.0, 0.86, 0.62))
    glass = Material("cp_boutique_glass", (0.78, 0.90, 0.94), rough=0.05, double=True, alpha=0.25)
    panel = Material("cp_boutique_panel", (1, 1, 1), rough=0.75, texture=png(panel_png()))
    hx = L / 2.0
    # the floor: dark stone, a step over the hall's
    bx(m, stone, -hx + 0.02, 0.02, 0.0, hx - 0.02, D - 0.02, FLOOR)
    # the back wall, panelled inside
    bx(m, dark, -hx, D - WALL, 0.0, hx, D, H - 0.2)
    quad(m, panel, (-hx + 0.02, D - WALL - 0.004, FLOOR), (hx - 0.02, D - WALL - 0.004, FLOOR),
         (hx - 0.02, D - WALL - 0.004, CEIL), (-hx + 0.02, D - WALL - 0.004, CEIL))
    # three lit posters outside, in bronze frames
    for k, cxp in enumerate((-4.4, 0.0, 4.4)):
        post = Material("cp_boutique_poster_%d" % k, (1, 1, 1), rough=0.6, emissive=(0.9, 0.9, 0.9),
                        texture=png(poster_png(k)), emissive_map=True)
        # (seen from behind the shop, looking at its back wall: the picture's left is at +x)
        quad(m, post, (cxp + 1.25, D + 0.012, 0.55), (cxp - 1.25, D + 0.012, 0.55), (cxp - 1.25, D + 0.012, 3.05), (cxp + 1.25, D + 0.012, 3.05))
        for (xa, xb, za, zb) in ((cxp - 1.33, cxp + 1.33, 0.47, 0.55), (cxp - 1.33, cxp + 1.33, 3.05, 3.13),
                                 (cxp - 1.33, cxp - 1.25, 0.55, 3.05), (cxp + 1.25, cxp + 1.33, 0.55, 3.05)):
            bx(m, gold, xa, D, za, xb, D + 0.03, zb)
    # the roof and the ceiling under it, four light troughs
    bx(m, dark, -hx - 0.15, -0.15, H - 0.2, hx + 0.15, D + 0.15, H)
    bx(m, white, -hx + 0.05, 0.05, CEIL, hx - 0.05, D - WALL, CEIL + 0.06)
    for xt in (-5.0, -1.7, 1.7, 5.0):
        bx(m, glow, xt - 0.07, 1.0, CEIL - 0.025, xt + 0.07, D - 1.2, CEIL)
    # the fascia round the front and the ends, a gold line under it
    for (xa, ya, xb, yb) in ((-hx, -0.04, hx, 0.26), (-hx - 0.04, 0.0, -hx + 0.26, D), (hx - 0.26, 0.0, hx + 0.04, D)):
        bx(m, dark, xa, ya, FASCIA, xb, yb, H - 0.2)
    bx(m, gold, -hx - 0.05, -0.05, FASCIA - 0.03, hx + 0.05, 0.0, FASCIA)
    bx(m, gold, -hx - 0.05, 0.0, FASCIA - 0.03, -hx, D, FASCIA)
    bx(m, gold, hx, 0.0, FASCIA - 0.03, hx + 0.05, D, FASCIA)
    # the corner posts
    for xc in (-hx + POST / 2, hx - POST / 2):
        for yc in (POST / 2, D - POST / 2):
            bx(m, frame, xc - POST / 2, yc - POST / 2, 0.0, xc + POST / 2, yc + POST / 2, FASCIA)
    dw = DOOR_W / 2.0
    # the front: sills, glass, mullions either side of the doorway
    for sgn in (-1, 1):
        x_in, x_out = sgn * dw, sgn * (hx - POST)
        xa, xb = min(x_in, x_out), max(x_in, x_out)
        bx(m, stone, xa, 0.02, 0.0, xb, 0.02 + WALL, SILL)
        bx(m, glass, xa, 0.10, SILL, xb, 0.12, FASCIA)
        mid = (xa + xb) / 2.0
        bx(m, frame, mid - 0.04, 0.06, SILL, mid + 0.04, 0.16, FASCIA)
        bx(m, frame, xa, 0.06, SILL, xb, 0.16, SILL + 0.05)
        # the doorway's post, in gold
        bx(m, gold, sgn * dw - (0.10 if sgn > 0 else 0.0), 0.0, 0.0, sgn * dw + (0.10 if sgn < 0 else 0.0), 0.22, FASCIA)
    bx(m, gold, -dw, 0.0, DOOR_H, dw, 0.22, DOOR_H + 0.10)                       # the doorway's lintel
    bx(m, glass, -dw, 0.10, DOOR_H + 0.10, dw, 0.12, FASCIA)                     # glass over it
    # the ends: sill, glass, two mullions
    for sgn in (-1, 1):
        xo = sgn * hx
        xa, xb = (xo, xo + WALL) if sgn < 0 else (xo - WALL, xo)
        bx(m, stone, xa, POST, 0.0, xb, D - POST, SILL)
        xg = xo + (0.10 if sgn < 0 else -0.12)
        bx(m, glass, xg, POST, SILL, xg + 0.02, D - WALL, FASCIA)
        for ym in (D / 3.0, 2.0 * D / 3.0):
            bx(m, frame, xo - 0.02 if sgn > 0 else xo + 0.02 - 0.0, ym - 0.04, SILL, (xo - 0.18) if sgn > 0 else (xo + 0.18), ym + 0.04, FASCIA)
        bx(m, frame, xa, POST, SILL, xb, D - POST, SILL + 0.05)
    return m


def sign(key):
    text = SIGNS[key]
    m = Mesh("cp_boutique_sign_%s" % key)
    dark = Material("cp_boutique_sign_%s_back" % key, (0.04, 0.04, 0.05), rough=0.5)
    face = Material("cp_boutique_sign_%s_face" % key, (1, 1, 1), rough=0.5, emissive=(1.0, 0.85, 0.55),
                    texture=png(sign_png(text)), emissive_map=True)
    w, h, t = SIGN_W, SIGN_H, SIGN_T
    fw, fh = SIGN_FACE
    bx(m, dark, -w / 2, 0.0, 0.0, w / 2, t, h)
    # the lit face looks out of the shop (-y); the sign's pivot is the middle of its foot on the fascia's face
    z0 = (h - fh) / 2.0
    quad(m, face, (-fw / 2, -0.004, z0), (fw / 2, -0.004, z0), (fw / 2, -0.004, z0 + fh), (-fw / 2, -0.004, z0 + fh))
    return m


# ---------------------------------------------------------------------------------------------- what stands in it
def rack():
    m = Mesh("cp_boutique_rack")
    gold = Material("cp_boutique_rack_metal", GOLD, rough=0.25, metal=0.95)
    for sx in (-0.95, 0.95):
        frustum_smooth(m, gold, (sx, 0.0, 0.03), (sx, 0.0, 1.70), 0.017, 0.017, n=12)
        cbox(m, gold, (sx, 0.0, 0.015), (0.05, 0.46, 0.03), ch=0.006)
    frustum_smooth(m, gold, (-1.0, 0.0, 1.66), (1.0, 0.0, 1.66), 0.013, 0.013, n=12)
    frustum_smooth(m, gold, (-0.95, 0.0, 0.22), (0.95, 0.0, 0.22), 0.010, 0.010, n=10)
    return m


def table():
    m = Mesh("cp_boutique_table")
    top = Material("cp_boutique_table_top", (0.88, 0.86, 0.82), rough=0.18)
    leg = Material("cp_boutique_table_metal", BRONZE, rough=0.35, metal=0.9)
    cbox(m, top, (0, 0, 0.775), (1.8, 0.9, 0.05), ch=0.008)
    cbox(m, top, (0, 0, 0.30), (1.6, 0.7, 0.03), ch=0.006)
    for sx in (-0.82, 0.82):
        for sy in (-0.37, 0.37):
            bx(m, leg, sx - 0.02, sy - 0.02, 0.0, sx + 0.02, sy + 0.02, 0.75)
    return m


def plinth():
    m = Mesh("cp_boutique_plinth")
    body = Material("cp_boutique_plinth_body", (0.07, 0.07, 0.08), rough=0.3)
    glow = Material("cp_boutique_plinth_glow", (1.0, 0.92, 0.75), rough=0.5, emissive=(1.0, 0.84, 0.55))
    frustum_smooth(m, body, (0, 0, 0.0), (0, 0, 0.17), 0.50, 0.50, n=40)
    frustum_smooth(m, glow, (0, 0, 0.17), (0, 0, 0.185), 0.50, 0.50, n=40, caps=(False, False))
    frustum_smooth(m, body, (0, 0, 0.185), (0, 0, 0.20), 0.49, 0.49, n=40)
    return m


def counter():
    m = Mesh("cp_boutique_counter")
    body = Material("cp_boutique_counter_body", (0.06, 0.06, 0.07), rough=0.35)
    top = Material("cp_boutique_counter_top", (0.88, 0.86, 0.82), rough=0.18)
    gold = Material("cp_boutique_counter_gold", GOLD, rough=0.3, metal=0.9)
    screen = Material("cp_boutique_counter_screen", (0.02, 0.03, 0.05), rough=0.2, emissive=(0.25, 0.55, 0.75))
    # the customer stands at -y, the staff at +y
    cbox(m, body, (0, 0, 0.50), (2.4, 0.70, 1.0), ch=0.01)
    cbox(m, top, (0, 0, 1.025), (2.5, 0.80, 0.05), ch=0.01)
    bx(m, gold, -1.2, -0.356, 0.10, 1.2, -0.350, 0.13)
    bx(m, gold, -1.2, -0.356, 0.86, 1.2, -0.350, 0.89)
    # the till: a screen leaning to the staff
    cbox(m, body, (0.7, 0.12, 1.10), (0.16, 0.12, 0.10), ch=0.006)
    cbox(m, screen, (0.7, 0.14, 1.27), (0.42, 0.03, 0.27), ch=0.004, pitch=-12.0)
    return m


def cabin():
    m = Mesh("cp_boutique_cabin")
    wall = Material("cp_boutique_cabin_wall", CREAM, rough=0.7)
    gold = Material("cp_boutique_cabin_gold", GOLD, rough=0.3, metal=0.9)
    cloth = Material("cp_boutique_cabin_curtain", (0.36, 0.07, 0.12), rough=0.9, double=True)
    seat = Material("cp_boutique_cabin_seat", (0.30, 0.08, 0.12), rough=0.8)
    mirror = Material("cp_boutique_cabin_mirror", (0.93, 0.95, 0.97), rough=0.03, metal=1.0)
    w, d, h, t = 1.5, 1.6, 2.4, 0.06
    bx(m, wall, -w / 2, d - t, 0.0, w / 2, d, h)                       # the back
    for sx in (-1, 1):                                                # the sides
        xa = sx * (w / 2) - (t if sx > 0 else 0.0)
        bx(m, wall, xa, 0.0, 0.0, xa + t, d, h)
    bx(m, gold, -w / 2, -0.01, h, w / 2, d, h + 0.03)                  # a gold cap round the top
    bx(m, wall, -w / 2 + t, t, h - 0.02, w / 2 - t, d - t, h)          # (closed over: no view in from above)
    # the curtain rail and the curtain, drawn across the left 58 % of the front, in soft pleats
    frustum_smooth(m, gold, (-w / 2 + t, 0.09, 2.27), (w / 2 - t, 0.09, 2.27), 0.012, 0.012, n=10)
    x0, x1, nz, nx = -w / 2 + t + 0.01, 0.12, 2, 48
    P, UV = [], []
    for j in range(nz):
        z = 0.06 + (2.24 - 0.06) * j / (nz - 1)
        for i in range(nx + 1):
            u = i / nx
            P.append((x0 + (x1 - x0) * u, 0.09 + 0.035 * math.sin(u * math.pi * 9.0), z))
            UV.append((u, 1 - j))
    tri = []
    for i in range(nx):
        a, b = i, i + nx + 1
        tri += [(a, a + 1, b + 1), (a, b + 1, b)]
    m.add_smooth(cloth, P, tri)
    # the bench against the back wall, the mirror on the right wall, hooks on the left
    cbox(m, seat, (0.0, d - t - 0.20, 0.44), (w - 2 * t - 0.2, 0.38, 0.06), ch=0.01)
    for sx in (-0.5, 0.5):
        bx(m, gold, sx - 0.015, d - t - 0.36, 0.0, sx + 0.015, d - t - 0.33, 0.41)
    xm = w / 2 - t - 0.004
    quad(m, mirror, (xm, 1.15, 0.35), (xm, 0.35, 0.35), (xm, 0.35, 2.05), (xm, 1.15, 2.05))        # its face into the cabin (-x)
    for (ya, yb, za, zb) in ((0.31, 1.19, 0.31, 0.35), (0.31, 1.19, 2.05, 2.09), (0.31, 0.35, 0.35, 2.05), (1.15, 1.19, 0.35, 2.05)):
        bx(m, gold, xm - 0.012, ya, za, xm + 0.004, yb, zb)
    for yh in (0.6, 0.9):
        bx(m, gold, -w / 2 + t, yh - 0.012, 1.70, -w / 2 + t + 0.07, yh + 0.012, 1.724)
    return m


def mirror():
    m = Mesh("cp_boutique_mirror")
    gold = Material("cp_boutique_mirror_frame", BRONZE, rough=0.3, metal=0.9)
    glass = Material("cp_boutique_mirror_face", (0.93, 0.95, 0.97), rough=0.03, metal=1.0)
    lean = math.radians(7.0)
    w, h = 0.72, 1.95

    def at(x, y, z):          # the mirror's own plane, leaning back (its face looks to -y)
        return (x, y * math.cos(lean) + z * math.sin(lean), -y * math.sin(lean) + z * math.cos(lean) + 0.02)

    def slab(mat, x0, y0, z0, x1, y1, z1):
        P = [at(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        idx = lambda i, j, k: i * 4 + j * 2 + k
        faces = (((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)),
                 ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
                 ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)))
        for f in faces:
            Q = [P[idx(*c)] for c in f]
            quad(m, mat, *Q)
    slab(gold, -w / 2, 0.0, 0.0, w / 2, 0.035, h)
    Q = [at(-w / 2 + 0.05, -0.002, 0.05), at(w / 2 - 0.05, -0.002, 0.05), at(w / 2 - 0.05, -0.002, h - 0.05), at(-w / 2 + 0.05, -0.002, h - 0.05)]
    quad(m, glass, *Q)
    # the stand: a foot and a strut behind
    cbox(m, gold, (0, 0.22, 0.012), (0.60, 0.50, 0.024), ch=0.005)
    frustum_smooth(m, gold, (0, 0.42, 0.02), at(0, 0.035, h * 0.62), 0.012, 0.012, n=10)
    return m


# ---------------------------------------------------------------------------------------------- a store's fit-out
# Where everything stands in the pavilion (its frame; yaw: degrees the piece is turned from the pavilion's own axes,
# counter-clockwise from above). build41_shops.py places it; tests/world_checks.py reads the same numbers.
FIT = {
    # mannequins on plinths in the windows: (x, y, the way the mannequin faces)
    "plinths": [(-5.6, 0.95, 180.0), (-3.7, 0.95, 180.0), (3.7, 0.95, 180.0), (5.6, 0.95, 180.0),
                (-6.0, 3.2, 90.0), (-6.0, 5.4, 90.0), (6.0, 3.2, -90.0), (6.0, 5.0, -90.0)],
    # clothes rails: (x, y, yaw) -- 90: the rail runs front to back
    "racks": [(-4.6, 2.9, 90.0), (-4.6, 5.0, 90.0), (4.6, 2.9, 90.0), (-4.3, 7.35, 0.0)],
    "tables": [(-2.7, 3.9, 90.0), (2.7, 3.9, 90.0)],
    "counter": (-0.9, 6.85, 0.0),                    # the customer in front of it (towards the door)
    "cabins": [(2.0, 6.2, 0.0), (3.5, 6.2, 0.0), (5.0, 6.2, 0.0)],     # each cabin's front middle
    "mirrors": [(0.8, 6.95, 0.0), (-6.1, 7.1, -35.0)],
    "lights": [(-4.5, 2.5), (0.0, 2.5), (4.5, 2.5), (-4.5, 5.5), (0.0, 5.3), (4.5, 5.0)],
    "fitting": (3.5, 5.1),                           # where a guest stands to use the fitting rooms
    "sign": (0.0, -0.045, 2.99),                     # on the fascia over the door (2.99 .. 3.345: under the roof at 3.40)
    "rail_z": 1.66, "table_z": 0.80, "plinth_z": 0.20,
}


def build_all():
    out = [shell, rack, table, plinth, counter, cabin, mirror]
    out += [lambda k=k: sign(k) for k in SIGNS]
    return out


def main():
    out = sys.argv[1]
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
    os.makedirs(out, exist_ok=True)
    made = []
    for make in build_all():
        mesh = make()
        if only and mesh.name not in only:
            continue
        mesh.write_glb(os.path.join(out, mesh.name + ".glb"))
        b = mesh.bounds()
        made.append("%s %s..%s" % (mesh.name, [round(float(v), 3) for v in b[0]], [round(float(v), 3) for v in b[1]]))
    if "--png" in sys.argv:
        panel_png().save(os.path.join(out, "cp_boutique_panel.png"))
        for k in range(3):
            poster_png(k).save(os.path.join(out, "cp_boutique_poster_%d.png" % k))
        for k, t in SIGNS.items():
            sign_png(t).save(os.path.join(out, "cp_boutique_sign_%s.png" % k))
    print("m_boutique: %d model(s) -> %s" % (len(made), out))
    for line in made:
        print("  ", line)


if __name__ == "__main__":
    main()
