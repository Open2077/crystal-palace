"""m_cards (r21): the Crystal Casino's playing cards -- 52 faces and a back -- as textured card meshes for the table
games (resources/crystal_palace_games). Each card is its own model (props spawn by model; only yaw can be set, so a
face-down card is the back model): a thin slab with rounded corners, the face (or the back) on top as a texture, the
edge ivory, the underside plain.

  python3 m_cards.py <out dir> [--tex 512] [--only AS,KH,back] [--png]

Writes cp_card_<rank><suit>.glb (ranks A 2..9 T J Q K, suits S H D C) and cp_card_back.glb; --png also writes the
face pictures (for the UI: resources/crystal_palace_games/ui/cards/*.png). The card is 84 x 120 mm (1.43x a real
poker card, like the game's own table cards, so it reads from the table camera), 1.4 mm thick; its pivot is the
middle of its underside, its top edge (the face's head) along +Y.
"""
import io
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh  # noqa: E402

W, H, T = 0.084, 0.120, 0.0014       # metres
RAD = 0.0058                          # corner radius
PX = 20                               # drawing pixels per millimetre (supersampled; scaled down to the texture)
CW, CH = int(W * 1000 * PX), int(H * 1000 * PX)

IVORY = (251, 248, 240)
RED = (176, 18, 42)
BLACK = (18, 18, 24)
GOLD = (196, 158, 64)
GOLD_D = (128, 96, 30)
NAVY = (14, 24, 52)
NAVY_L = (28, 44, 88)

RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "T", "J", "Q", "K"]
SUITS = ["S", "H", "D", "C"]
RED_SUITS = ("H", "D")
LABEL = {"T": "10"}

FONT_DIRS = ["/usr/share/texmf/fonts/opentype/public/tex-gyre/", "/usr/share/fonts/truetype/dejavu/"]


def font(size, kind="serif"):
    names = {"serif": ["texgyrebonum-bold.otf", "DejaVuSerif-Bold.ttf"],
             "serif_reg": ["texgyrebonum-regular.otf", "DejaVuSerif.ttf"],
             "sans": ["texgyreheros-bold.otf", "DejaVuSans-Bold.ttf"]}[kind]
    for d in FONT_DIRS:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def mm(v):
    return v * PX


# ---------------------------------------------------------------------------------------------- suit shapes
def suit_poly(suit, cx, cy, size, flip=False):
    """Polygons (lists of (x, y) pixels) drawing a suit symbol of height `size` px centred on (cx, cy); flip turns it
    upside down (the lower half of a card)."""
    polys = []
    s = size

    def tr(pts):
        out = []
        for x, y in pts:
            if flip:
                x, y = -x, -y
            out.append((cx + x * s, cy - y * s))
        return out

    def heart(ox=0.0, oy=0.0, k=1.0, inv=False):
        pts = []
        for i in range(160):
            t = 2 * math.pi * i / 160
            x = 16 * math.sin(t) ** 3
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            x, y = x / 34.0, (y + 2.5) / 32.0       # about 1 x 1, centred
            if inv:
                y = -y
            pts.append((ox + x * k, oy + y * k))
        return pts

    def circle(ox, oy, r, n=72):
        return [(ox + r * math.cos(2 * math.pi * i / n), oy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]

    def stem(top, bottom, half_w):
        pts = []
        n = 24
        for i in range(n + 1):        # concave flanks
            f = i / n
            y = top + (bottom - top) * f
            w = 0.035 + (half_w - 0.035) * (f ** 2.2)
            pts.append((w, y))
        pts.append((-half_w, bottom))
        for i in range(n, -1, -1):
            f = i / n
            y = top + (bottom - top) * f
            w = 0.035 + (half_w - 0.035) * (f ** 2.2)
            pts.append((-w, y))
        return pts

    if suit == "H":
        polys.append(tr(heart(0, 0.02, 1.02)))
    elif suit == "D":
        pts = []
        n = 40
        corners = [(0, 0.52), (0.40, 0), (0, -0.52), (-0.40, 0)]
        for a, b in zip(corners, corners[1:] + corners[:1]):
            mx, my = (a[0] + b[0]) / 2 * 0.86, (a[1] + b[1]) / 2 * 0.86      # sides bowed slightly in
            for i in range(n):
                f = i / n
                x = (1 - f) ** 2 * a[0] + 2 * (1 - f) * f * mx + f ** 2 * b[0]
                y = (1 - f) ** 2 * a[1] + 2 * (1 - f) * f * my + f ** 2 * b[1]
                pts.append((x, y))
        polys.append(tr(pts))
    elif suit == "S":
        polys.append(tr(heart(0, 0.10, 0.86, inv=True)))
        polys.append(tr(stem(-0.08, -0.50, 0.20)))
    else:   # clubs
        r = 0.205
        polys.append(tr(circle(0, 0.255, r)))
        polys.append(tr(circle(-0.225, -0.06, r)))
        polys.append(tr(circle(0.225, -0.06, r)))
        polys.append(tr(circle(0, 0.02, 0.12)))
        polys.append(tr(stem(-0.02, -0.50, 0.20)))
    return polys


def draw_suit(d, suit, cx, cy, size, fill, flip=False, outline=None, ow=0):
    for poly in suit_poly(suit, cx, cy, size, flip):
        d.polygon(poly, fill=fill)
    if outline is not None and ow > 0:
        for poly in suit_poly(suit, cx, cy, size, flip):
            d.line(poly + [poly[0]], fill=outline, width=ow, joint="curve")


def rounded_mask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
    return m


def text_center(d, xy, s, f, fill, anchor="mm"):
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


def rotated_copy(img, box):
    """The region `box` of img turned 180 degrees about the card's centre (the double-headed lower half)."""
    return img


# ---------------------------------------------------------------------------------------------- faces
PIPS = {   # pip positions in the pip field: x in -1..1 (columns at -1, 0, 1), y in -1..1 (top +1); lower ones flip
    1: [(0, 0)],
    2: [(0, 1), (0, -1)],
    3: [(0, 1), (0, 0), (0, -1)],
    4: [(-1, 1), (1, 1), (-1, -1), (1, -1)],
    5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)],
    6: [(-1, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (1, -1)],
    7: [(-1, 1), (1, 1), (0, 0.5), (-1, 0), (1, 0), (-1, -1), (1, -1)],
    8: [(-1, 1), (1, 1), (0, 0.5), (-1, 0), (1, 0), (0, -0.5), (-1, -1), (1, -1)],
    9: [(-1, 1), (1, 1), (-1, 1 / 3), (1, 1 / 3), (0, 0), (-1, -1 / 3), (1, -1 / 3), (-1, -1), (1, -1)],
    10: [(-1, 1), (1, 1), (0, 2 / 3), (-1, 1 / 3), (1, 1 / 3), (-1, -1 / 3), (1, -1 / 3), (0, -2 / 3), (-1, -1), (1, -1)],
}


def base_card():
    img = Image.new("RGB", (CW, CH), IVORY)
    d = ImageDraw.Draw(img)
    # a fine gold inner border
    inset = mm(2.2)
    d.rounded_rectangle((inset, inset, CW - inset, CH - inset), radius=mm(3.6), outline=GOLD, width=max(2, int(mm(0.35))))
    return img, d


def indices(img, rank, suit):
    """The corner indices (rank over suit), top left and turned at the bottom right, in a 12 mm column clear of the
    pips and of a court card's frame."""
    col = RED if suit in RED_SUITS else BLACK
    lab = LABEL.get(rank, rank)
    tile = Image.new("RGBA", (int(mm(12)), int(mm(25))), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    if len(lab) == 1:
        text_center(td, (tile.width / 2, mm(6.6)), lab, font(int(mm(10.6))), col)
    else:                                   # "10": the two figures drawn closer than the font sets them
        f = font(int(mm(9.0)))
        w1 = td.textlength("1", font=f)
        w0 = td.textlength("0", font=f)
        kern = mm(0.9)
        x = tile.width / 2 - (w1 + w0 - kern) / 2
        td.text((x, mm(6.6)), "1", font=f, fill=col, anchor="lm")
        td.text((x + w1 - kern, mm(6.6)), "0", font=f, fill=col, anchor="lm")
    draw_suit(td, suit, tile.width / 2, mm(17.4), mm(8.0), col)
    x0, y0 = int(mm(2.4)), int(mm(3.0))
    img.paste(tile, (x0, y0), tile)
    rt = tile.rotate(180)
    img.paste(rt, (CW - x0 - tile.width, CH - y0 - tile.height), rt)


def pip_face(rank, suit):
    img, d = base_card()
    col = RED if suit in RED_SUITS else BLACK
    n = 1 if rank == "A" else (10 if rank == "T" else int(rank))
    if n == 1:
        size = mm(46) if suit == "S" else mm(36)
        if suit == "S":   # the ace of spades: an ornate spade in a gold ring, the house's name under it
            cx, cy = CW / 2, CH / 2 - mm(3)
            rr = mm(30)
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=GOLD, width=int(mm(1.0)))
            rr2 = mm(27.5)
            d.ellipse((cx - rr2, cy - rr2, cx + rr2, cy + rr2), outline=GOLD_D, width=int(mm(0.35)))
            for k in range(24):
                a = 2 * math.pi * k / 24
                r1, r2 = mm(30.8), mm(33.0) if k % 2 == 0 else mm(32.0)
                d.line((cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + r2 * math.cos(a), cy + r2 * math.sin(a)),
                       fill=GOLD, width=int(mm(0.5)))
            draw_suit(d, "S", cx, cy, size * 0.88, col)
            draw_suit(d, "S", cx, cy - mm(1.0), size * 0.30, GOLD)
            text_center(d, (CW / 2, cy + mm(39)), "CRYSTAL  PALACE", font(int(mm(4.2)), "serif"), GOLD_D)
        else:
            draw_suit(d, suit, CW / 2, CH / 2, size, col)
    else:
        fx, fy = mm(16.5), mm(36.0)          # the pip field's half extents (clear of the indices)
        size = mm(12.2)
        for px, py in PIPS[n]:
            draw_suit(d, suit, CW / 2 + px * fx, CH / 2 - py * fy, size, col, flip=py < 0)
    indices(img, rank, suit)
    return img


def crown(d, cx, cy, w, kind, col_main, col_jewel):
    """A royal emblem: K a crown, Q a tiara, J a plumed helmet -- centred on (cx, cy), width w (pixels)."""
    h = w * 0.62
    if kind == "K":
        pts = [(-0.5, -0.5), (-0.5, 0.15), (-0.32, -0.05), (-0.25, 0.42), (-0.12, 0.02), (0, 0.5), (0.12, 0.02), (0.25, 0.42),
               (0.32, -0.05), (0.5, 0.15), (0.5, -0.5)]
        d.polygon([(cx + x * w, cy - y * h) for x, y in pts], fill=col_main)
        d.rectangle((cx - 0.52 * w, cy + 0.36 * h, cx + 0.52 * w, cy + 0.56 * h), fill=col_main)
        for x, y in ((-0.25, 0.42), (0, 0.5), (0.25, 0.42), (-0.5, 0.15), (0.5, 0.15)):
            r = w * 0.055
            d.ellipse((cx + x * w - r, cy - y * h - r, cx + x * w + r, cy - y * h + r), fill=col_jewel)
        for x in (-0.3, 0, 0.3):
            r = w * 0.05
            d.ellipse((cx + x * w - r, cy + 0.46 * h - r, cx + x * w + r, cy + 0.46 * h + r), fill=col_jewel)
    elif kind == "Q":
        pts = []
        for i in range(41):
            a = math.pi * i / 40
            pts.append((-0.5 * math.cos(a), 0.05 + 0.32 * math.sin(a)))
        pts += [(0.5, -0.12), (-0.5, -0.12)]
        d.polygon([(cx + x * w, cy - y * h) for x, y in pts], fill=col_main)
        for k in range(7):
            a = math.pi * (k + 0.5) / 7
            x, y = -0.5 * math.cos(a) * 0.92, 0.05 + 0.32 * math.sin(a) + 0.1
            r = w * (0.06 if k == 3 else 0.035)
            d.ellipse((cx + x * w - r, cy - y * h - r, cx + x * w + r, cy - y * h + r), fill=col_jewel)
        r = w * 0.09
        d.ellipse((cx - r, cy - 0.15 * h - r, cx + r, cy - 0.15 * h + r), fill=col_jewel)
    else:
        # a laurel wreath: two branches of leaves up the sides of a circle, tied with a bow at the bottom
        R = 0.40 * w
        ccx, ccy = cx, cy + 0.06 * h

        def leaf(px, py, ang, L, Wd):
            pts = []
            for i in range(18):
                t = 2 * math.pi * i / 18
                lx, ly = L * math.cos(t), Wd * math.sin(t) * (1.0 if math.cos(t) > 0 else 0.8)
                xr = lx * math.cos(ang) - ly * math.sin(ang)
                yr = lx * math.sin(ang) + ly * math.cos(ang)
                pts.append((px + xr, py - yr))
            d.polygon(pts, fill=col_main)
        for side in (-1, 1):
            for k in range(8):
                phi = math.radians(262 - 17 * k) if side < 0 else math.radians(278 + 17 * k)
                px, py = ccx + R * math.cos(phi), ccy - R * math.sin(phi) * 0.92
                tang = phi - side * math.pi / 2 * -1      # along the branch, towards its tip
                tx, ty = -math.sin(phi) * (-side), math.cos(phi) * (-side)
                ang = math.atan2(ty, tx)
                for off in (-1, 1):
                    oa = ang + off * 0.55
                    ox, oy = math.cos(oa) * w * 0.05, math.sin(oa) * w * 0.05
                    leaf(px + ox, py - oy, oa, w * 0.075, w * 0.03)
            # the tip leaf
            phi = math.radians(262 - 17 * 8) if side < 0 else math.radians(278 + 17 * 8)
            px, py = ccx + R * math.cos(phi), ccy - R * math.sin(phi) * 0.92
            leaf(px, py, math.atan2(math.cos(phi) * (-side), -math.sin(phi) * (-side)), w * 0.07, w * 0.028)
        r = w * 0.05
        by = ccy + R * 0.92
        d.polygon([(cx, by), (cx - 0.15 * w, by - 0.07 * h), (cx - 0.12 * w, by + 0.10 * h)], fill=col_jewel)
        d.polygon([(cx, by), (cx + 0.15 * w, by - 0.07 * h), (cx + 0.12 * w, by + 0.10 * h)], fill=col_jewel)
        d.ellipse((cx - r, by - r, cx + r, by + r), fill=col_jewel)
        # a small star in the middle
        pts = []
        for i in range(10):
            a_ = math.pi / 2 + math.pi * i / 5
            rr = w * (0.09 if i % 2 == 0 else 0.038)
            pts.append((ccx + rr * math.cos(a_), ccy - rr * math.sin(a_)))
        d.polygon(pts, fill=col_main)


def court_face(rank, suit):
    img, d = base_card()
    col = RED if suit in RED_SUITS else BLACK
    tint = (250, 234, 234) if suit in RED_SUITS else (233, 237, 247)
    lat = (238, 212, 212) if suit in RED_SUITS else (212, 219, 237)
    # the frame, clear of the indices, its lattice drawn on its own picture (clipped to the frame)
    fx0, fy0, fx1, fy1 = int(mm(15.5)), int(mm(13.0)), int(CW - mm(15.5)), int(CH - mm(13.0))
    fw, fh = fx1 - fx0, fy1 - fy0
    panel = Image.new("RGB", (fw, fh), tint)
    pd = ImageDraw.Draw(panel)
    step = mm(3.2)
    k = -int(fh / step) - 2
    while k * step < fw + fh:
        x = k * step
        pd.line((x, fh, x + fh, 0), fill=lat, width=int(mm(0.25)))
        pd.line((x, 0, x + fh, fh), fill=lat, width=int(mm(0.25)))
        k += 1
    img.paste(panel, (fx0, fy0))
    d.rectangle((fx0, fy0, fx1, fy1), outline=GOLD, width=int(mm(0.9)))
    d.rectangle((fx0 + mm(1.4), fy0 + mm(1.4), fx1 - mm(1.4), fy1 - mm(1.4)), outline=col, width=int(mm(0.35)))
    # one half (the upper), turned for the lower: emblem, monogram on a medallion, suit marks
    half = Image.new("RGBA", (fw, int(fh / 2)), (0, 0, 0, 0))
    hd = ImageDraw.Draw(half)
    hw, hh = half.width, half.height
    crown(hd, hw / 2, hh * (0.22 if rank == 'J' else 0.25), hw * (0.42 if rank == 'J' else 0.50), rank, GOLD, col)
    mx, my, mr = hw / 2, hh * 0.64, mm(10.5)
    hd.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=IVORY, outline=GOLD, width=int(mm(0.7)))
    f = font(int(mm(17)))
    hd.text((mx + mm(0.45), my + mm(0.45)), rank, font=f, fill=GOLD_D, anchor="mm")
    hd.text((mx, my), rank, font=f, fill=col, anchor="mm")
    draw_suit(hd, suit, hw * 0.16, hh * 0.64, mm(7.0), col)
    draw_suit(hd, suit, hw * 0.84, hh * 0.64, mm(7.0), col)
    img.paste(half, (fx0, fy0), half)
    rh = half.rotate(180)
    img.paste(rh, (fx0, fy1 - rh.height), rh)
    # the diagonal divider of a double-headed card
    d.line((fx0 + mm(1.4), (fy0 + fy1) / 2 + mm(2), fx1 - mm(1.4), (fy0 + fy1) / 2 - mm(2)), fill=GOLD, width=int(mm(0.6)))
    indices(img, rank, suit)
    return img


def face(rank, suit):
    return court_face(rank, suit) if rank in ("J", "Q", "K") else pip_face(rank, suit)


def back():
    img = Image.new("RGB", (CW, CH), IVORY)
    d = ImageDraw.Draw(img)
    b = mm(4.2)
    d.rounded_rectangle((b, b, CW - b, CH - b), radius=mm(2.0), fill=NAVY)
    # an Art Deco lattice: gold diamonds on navy
    x0, y0, x1, y1 = b + mm(2.2), b + mm(2.2), CW - b - mm(2.2), CH - b - mm(2.2)
    d.rectangle((x0, y0, x1, y1), outline=GOLD, width=int(mm(0.5)))
    step = mm(6.0)
    cxm, cym = CW / 2, CH / 2
    i = -20
    while i <= 20:
        j = -30
        while j <= 30:
            cx, cy = cxm + i * step, cym + j * step
            if (i + j) % 2 == 0 and x0 + mm(1) < cx < x1 - mm(1) and y0 + mm(1) < cy < y1 - mm(1):
                r = mm(2.2)
                d.polygon([(cx, cy - r), (cx + r * 0.8, cy), (cx, cy + r), (cx - r * 0.8, cy)], outline=GOLD_D, width=int(mm(0.3)))
                rr = mm(0.55)
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=NAVY_L)
            j += 1
        i += 1
    # the medallion
    for rr, colr, wdt in ((mm(17), GOLD, 1.0), (mm(15.6), GOLD_D, 0.3), (mm(13.5), GOLD, 0.5)):
        d.ellipse((cxm - rr, cym - rr, cxm + rr, cym + rr), outline=colr, width=int(mm(wdt)))
    rr = mm(13.2)
    d.ellipse((cxm - rr, cym - rr, cxm + rr, cym + rr), fill=NAVY)
    for k in range(32):
        a = 2 * math.pi * k / 32
        r1, r2 = mm(17.6), mm(20.5 if k % 2 == 0 else 19.0)
        d.line((cxm + r1 * math.cos(a), cym + r1 * math.sin(a), cxm + r2 * math.cos(a), cym + r2 * math.sin(a)),
               fill=GOLD, width=int(mm(0.45)))
    f = font(int(mm(13)))
    d.text((cxm, cym + mm(0.4)), "CP", font=f, fill=GOLD, anchor="mm")
    # the corner fans
    for sx, sy, a0 in ((x0, y0, 0), (x1, y0, 90), (x1, y1, 180), (x0, y1, 270)):
        for k in range(5):
            r = mm(3 + 2.2 * k)
            d.arc((sx - r, sy - r, sx + r, sy + r), a0, a0 + 90, fill=GOLD, width=int(mm(0.35)))
    return img


def to_texture(img, tex):
    """The card picture (card aspect) squeezed into a square texture (the UVs stretch it back)."""
    return img.resize((tex, tex), Image.LANCZOS)


def png_bytes(img):
    b = io.BytesIO()
    img.save(b, "PNG", optimize=True)
    return b.getvalue()


# ---------------------------------------------------------------------------------------------- the mesh
def outline(n_corner=10):
    hw, hh, r = W / 2, H / 2, RAD
    pts = []
    for cx, cy, a0 in ((hw - r, hh - r, 0), (-hw + r, hh - r, 90), (-hw + r, -hh + r, 180), (hw - r, -hh + r, 270)):
        for i in range(n_corner + 1):
            a = math.radians(a0 + 90.0 * i / n_corner)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def card_mesh(name, top_png, top_name, bottom_rgb=(0.92, 0.90, 0.86)):
    m = Mesh(name)
    top = Material(top_name, (1.0, 1.0, 1.0), rough=0.42, metal=0.0, texture=top_png)
    edge = Material(name + "_edge", (0.93, 0.91, 0.86), rough=0.55)
    under = Material(name + "_under", bottom_rgb, rough=0.55)
    ol = outline()
    n = len(ol)
    # top: a fan round the centre, UVs over the whole picture (v down from the head)
    P = [(0.0, 0.0, T)] + [(x, y, T) for x, y in ol]
    UV = [(0.5, 0.5)] + [((x + W / 2) / W, (H / 2 - y) / H) for x, y in ol]
    tri = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    m.add(top, P, [(0, 0, 1)] * len(P), tri, UV)
    # underside
    P = [(0.0, 0.0, 0.0)] + [(x, y, 0.0) for x, y in ol]
    tri = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)]
    m.add(under, P, [(0, 0, -1)] * len(P), tri)
    # the edge
    P, N_, tri = [], [], []
    for i in range(n):
        x0, y0 = ol[i]
        x1, y1 = ol[(i + 1) % n]
        nx, ny = (y1 - y0), -(x1 - x0)
        k = len(P)
        P += [(x0, y0, 0), (x1, y1, 0), (x1, y1, T), (x0, y0, T)]
        N_ += [(nx, ny, 0)] * 4
        tri += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    m.add(edge, P, N_, tri)
    return m


def card_key(rank, suit):
    return "cp_card_%s%s" % (rank.lower(), suit.lower())


def main():
    out = sys.argv[1]
    tex = 512
    only = None
    png = "--png" in sys.argv
    if "--tex" in sys.argv:
        tex = int(sys.argv[sys.argv.index("--tex") + 1])
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
    os.makedirs(out, exist_ok=True)
    made = []
    jobs = [(r + s, r, s) for s in SUITS for r in RANKS] + [("back", None, None)]
    for code, r, s in jobs:
        if only and code not in only:
            continue
        img = back() if r is None else face(r, s)
        key = "cp_card_back" if r is None else card_key(r, s)
        mesh = card_mesh(key, png_bytes(to_texture(img, tex)), key + "_face",
                         bottom_rgb=(0.92, 0.90, 0.86) if r is None else (0.055, 0.094, 0.20))
        mesh.write_glb(os.path.join(out, key + ".glb"))
        if png:
            os.makedirs(os.path.join(out, "png"), exist_ok=True)
            img.resize((168, 240), Image.LANCZOS).save(os.path.join(out, "png", key + ".png"), optimize=True)
            img.resize((420, 600), Image.LANCZOS).save(os.path.join(out, "png", key + "_big.png"), optimize=True)
        made.append(key)
    print("m_cards: %d card model(s), texture %d px -> %s" % (len(made), tex, out))


if __name__ == "__main__":
    main()
