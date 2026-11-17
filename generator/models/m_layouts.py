"""m_layouts (r21): the printed felts the table games need and the game's tables lack.

  python3 m_layouts.py <out dir> [--png]

  cp_roulette_layout   a European single-zero betting layout (1.78 x 0.90 m, 3 mm) laid on the base roulette table's
                       empty glass board (casino_table_roulette.mesh, centre-relative (-0.411, 0.224), z 1.017).
  cp_baccarat_layout   a punto banco felt shaped like the dollhouse blackjack table B's felt (a disc of 1.39 m round
                       (0, -0.986), cut at y -0.63), laid over its blackjack print (z 0.809) on the Baccarat room's
                       tables: four stations of PLAYER / BANKER / TIE boxes and pairs, the dealer's two card boxes.

Both are drawn in the players' view (the far side at the top of the picture). The geometry of the boxes is in
ROULETTE / BACCARAT below; resources/crystal_palace_games reads the same numbers (generator/casino_games.py writes
them into shared/tables.lua), so a chip lands in the box the picture shows.
"""
import io
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh  # noqa: E402

SERIF = "/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyrebonum-bold.otf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
GOLD = (214, 178, 92)
GOLD_D = (150, 116, 44)
WHITE = (240, 236, 222)
RED = (190, 22, 40)
BLACK = (16, 16, 20)
REDS = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}


def font(px, path=SERIF):
    return ImageFont.truetype(path if os.path.exists(path) else "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", int(px))


def png(img):
    b = io.BytesIO()
    img.save(b, "PNG", optimize=True)
    return b.getvalue()


def felt(w, h, rgb, seed):
    rng = np.random.default_rng(seed)
    base = np.ones((h, w, 3)) * np.array(rgb, dtype=float)
    n = rng.normal(0, 4.0, (h // 4 + 1, w // 4 + 1, 1))
    n = np.kron(n, np.ones((4, 4, 1)))[:h, :w]
    img = np.clip(base + n, 0, 255).astype(np.uint8)
    return Image.fromarray(img, "RGB")


# ================================================================================================ roulette
# plate coordinates: x right (towards the wheel at +x), y towards the players (+y); metres, centred on the plate.
ROULETTE = {
    "size": (1.78, 0.90), "thick": 0.003,
    "plate_center": (-0.411, 0.224),            # table centre-relative, where the generator lays it
    "x0": 0.58, "cw": 0.098,                    # the numbers' right edge (next to 0) and column width (leftwards)
    "rows": (-0.30, -0.18, -0.06, 0.06),         # row 0 (3, 6 .. 36) far, row 2 (1, 4 .. 34) near
    "zero": (0.58, 0.71),
    "col_bets": 0.11,                            # the 2-to-1 boxes' width left of the numbers
    "dozens": (0.06, 0.18), "outside": (0.18, 0.30),
}


def roulette_cells():
    """Every bet box: key -> (x0, y0, x1, y1) in plate coordinates (x0 < x1, y0 < y1)."""
    R = ROULETTE
    cells = {}
    x0, cw = R["x0"], R["cw"]
    rows = R["rows"]
    for j in range(12):
        xa, xb = x0 - (j + 1) * cw, x0 - j * cw
        for r in range(3):
            n = 3 * j + (3 - r)        # row 0: 3j+3, row 1: 3j+2, row 2: 3j+1
            cells["n%d" % n] = (xa, rows[r], xb, rows[r + 1])
    cells["n0"] = (R["zero"][0], rows[0], R["zero"][1], rows[3])
    xl = x0 - 12 * cw
    for r in range(3):
        cells["col%d" % (3 - r)] = (xl - R["col_bets"], rows[r], xl, rows[r + 1])   # col3 = the 3, 6 .. 36 row
    d0, d1 = R["dozens"]
    for k in range(3):
        cells["doz%d" % (k + 1)] = (x0 - (4 * k + 4) * cw, d0, x0 - 4 * k * cw, d1)
    o0, o1 = R["outside"]
    for k, key in enumerate(("low", "even", "red", "black", "odd", "high")):
        cells[key] = (x0 - (2 * k + 2) * cw, o0, x0 - 2 * k * cw, o1)
    return cells


def roulette_png(W=2048, H=1024):
    R = ROULETTE
    sw, sh = R["size"]
    S = 2
    img = felt(W * S, H * S, (12, 92, 58), 7)
    d = ImageDraw.Draw(img)
    kx, ky = W * S / sw, H * S / sh

    def P(x, y):              # plate -> picture (players' view: +x on the left, far side (-y) at the top)
        return ((sw / 2 - x) * kx, (y + sh / 2) * ky)

    def rect(c, fill=None, outline=GOLD, width=5):
        xa, ya, xb, yb = c
        (pxa, pya), (pxb, pyb) = P(xb, ya), P(xa, yb)
        d.rectangle((pxa, pya, pxb, pyb), fill=fill, outline=outline, width=width * S // 2)

    def text(c, s, size, fill=WHITE, path=SERIF, rot=0):
        xa, ya, xb, yb = c
        cx, cy = P((xa + xb) / 2, (ya + yb) / 2)
        f = font(size * S, path)
        if rot:
            tw = int(d.textlength(s, font=f)) + 20
            tile = Image.new("RGBA", (tw, int(size * S * 1.6)), (0, 0, 0, 0))
            ImageDraw.Draw(tile).text((tw / 2, tile.height / 2), s, font=f, fill=fill, anchor="mm")
            tile = tile.rotate(rot, expand=True)
            img.paste(tile, (int(cx - tile.width / 2), int(cy - tile.height / 2)), tile)
        else:
            d.text((cx, cy), s, font=f, fill=fill, anchor="mm")

    cells = roulette_cells()
    # an outer gold border round the whole layout
    xs = [c[0] for c in cells.values()] + [c[2] for c in cells.values()]
    ys = [c[1] for c in cells.values()] + [c[3] for c in cells.values()]
    rect((min(xs) - 0.02, min(ys) - 0.02, max(xs) + 0.02, max(ys) + 0.02), outline=GOLD_D, width=4)
    for key, c in cells.items():
        if key.startswith("n") and key != "n0":
            n = int(key[1:])
            rect(c, outline=GOLD, width=5)
            xa, ya, xb, yb = c
            cx, cy = P((xa + xb) / 2, (ya + yb) / 2)
            r = 0.040 * kx
            d.ellipse((cx - r, cy - r * ky / kx, cx + r, cy + r * ky / kx), fill=RED if n in REDS else BLACK)
            text(c, str(n), 50, WHITE)
    # zero: a pointed end towards the wheel
    xa, ya, xb, yb = cells["n0"]
    pts = [P(xa, ya), P(xb - 0.04, ya), P(xb, (ya + yb) / 2), P(xb - 0.04, yb), P(xa, yb)]
    d.polygon(pts, fill=(14, 120, 70), outline=GOLD)
    d.line(pts + [pts[0]], fill=GOLD, width=5 * S // 2)
    text(cells["n0"], "0", 80, WHITE)
    for k in (1, 2, 3):
        rect(cells["col%d" % k], width=5)
        text(cells["col%d" % k], "2 TO 1", 30, WHITE)
    for k, lab in ((1, "1st 12"), (2, "2nd 12"), (3, "3rd 12")):
        rect(cells["doz%d" % k], width=5)
        text(cells["doz%d" % k], lab, 46, WHITE)
    for key, lab in (("low", "1 - 18"), ("even", "EVEN"), ("odd", "ODD"), ("high", "19 - 36")):
        rect(cells[key], width=5)
        text(cells[key], lab, 40, WHITE)
    for key, col in (("red", RED), ("black", BLACK)):
        rect(cells[key], width=5)
        xa, ya, xb, yb = cells[key]
        cx, cy = P((xa + xb) / 2, (ya + yb) / 2)
        hw, hh = 0.07 * kx, 0.045 * ky
        d.polygon([(cx - hw, cy), (cx, cy - hh), (cx + hw, cy), (cx, cy + hh)], fill=col, outline=GOLD)
    # the house's line under the layout, the racetrack's place above it
    text((-0.6, 0.32, 0.6, 0.40), "CRYSTAL PALACE  ·  EUROPEAN ROULETTE  ·  SINGLE ZERO", 30, GOLD)
    text((-0.6, -0.42, 0.6, -0.34), "NO MORE BETS WHEN THE BALL DROPS", 30, GOLD_D)
    return img.resize((W, H), Image.LANCZOS)


def plate_mesh(key, outline_pts, uv_of, thick, tex_png, edge_rgb):
    """A flat plate: top textured (fan over the polygon), a thin edge, no underside (it lies on the table)."""
    m = Mesh(key)
    top = Material(key + "_print", (1, 1, 1), rough=0.85, texture=tex_png)
    edge = Material(key + "_edge", edge_rgb, rough=0.6)
    n = len(outline_pts)
    cx = sum(p[0] for p in outline_pts) / n
    cy = sum(p[1] for p in outline_pts) / n
    P = [(cx, cy, thick)] + [(x, y, thick) for x, y in outline_pts]
    UV = [uv_of(cx, cy)] + [uv_of(x, y) for x, y in outline_pts]
    tri = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    m.add(top, P, [(0, 0, 1)] * len(P), tri, UV)
    P, N_, tri = [], [], []
    for i in range(n):
        x0, y0 = outline_pts[i]
        x1, y1 = outline_pts[(i + 1) % n]
        k = len(P)
        P += [(x0, y0, 0), (x1, y1, 0), (x1, y1, thick), (x0, y0, thick)]
        N_ += [(y1 - y0, -(x1 - x0), 0)] * 4
        tri += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    m.add(edge, P, N_, tri)
    return m


def roulette_mesh():
    sw, sh = ROULETTE["size"]
    r = 0.025
    pts = []
    for cx, cy, a0 in ((sw / 2 - r, sh / 2 - r, 0), (-sw / 2 + r, sh / 2 - r, 90), (-sw / 2 + r, -sh / 2 + r, 180), (sw / 2 - r, -sh / 2 + r, 270)):
        for i in range(7):
            a = math.radians(a0 + 15 * i)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    # counter-clockwise seen from above: the corners go round +x+y, -x+y, -x-y, +x-y
    return plate_mesh("cp_roulette_layout", pts, lambda x, y: ((sw / 2 - x) / sw, (y + sh / 2) / sh), ROULETTE["thick"],
                      png(roulette_png()), (0.05, 0.30, 0.19))


# ================================================================================================ baccarat
BACCARAT = {
    "arc_center": (0.0, -0.986), "radius": 1.39, "cut": -0.63,     # table centre-relative (the overlay's own frame)
    "thick": 0.002,
    "seats": (145.0, 111.0, 69.0, 35.0),         # each station's direction (deg) seen from the arc centre
    "boxes": {"player": (1.20, 1.31), "banker": (1.08, 1.19), "tie": (0.97, 1.07)},   # radial extents (m)
    "span": 8.5,                                  # half the angle of a station's boxes (deg)
    "pair": (0.91, 5.0), "pair_r": 0.042,         # the pairs: two discs inside the TIE box (radius, +-deg off the station)
    "cards": {"banker": (0.27, -0.45), "player": (-0.27, -0.45)},  # the dealer's two card boxes (centres)
    "card_box": (0.40, 0.17),
}


def bac_pair(ang, sgn):
    """The centre of a station's pair disc: sgn +1 the player pair, -1 the banker pair."""
    cx, cy = BACCARAT["arc_center"]
    r, da = BACCARAT["pair"]
    a = math.radians(ang + sgn * da)
    return (cx + r * math.cos(a), cy + r * math.sin(a))


def bac_seg_pts(r0, r1, a0, a1, n=12):
    cx, cy = BACCARAT["arc_center"]
    out = [(cx + r1 * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r1 * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    out += [(cx + r0 * math.cos(math.radians(a1 - (a1 - a0) * i / n)), cy + r0 * math.sin(math.radians(a1 - (a1 - a0) * i / n))) for i in range(n + 1)]
    return out


def baccarat_bounds():
    R, cy, cut = BACCARAT["radius"], BACCARAT["arc_center"][1], BACCARAT["cut"]
    hw = math.sqrt(R * R - (cut - cy) ** 2)
    return (-hw, cut, hw, cy + R)


def baccarat_png(W=2048, H=1024):
    S = 2
    x0, y0, x1, y1 = baccarat_bounds()
    bw, bh = x1 - x0, y1 - y0
    img = felt(W * S, H * S, (96, 14, 30), 11)
    d = ImageDraw.Draw(img)
    kx, ky = W * S / bw, H * S / bh

    def P(x, y):              # players' view: +x on the left, the dealer (-y) at the top
        return ((x1 - x) * kx, (y - y0) * ky)

    def poly(pts, fill=None, outline=GOLD, width=6):
        q = [P(x, y) for x, y in pts]
        if fill is not None:
            d.polygon(q, fill=fill)
        d.line(q + [q[0]], fill=outline, width=width * S // 2)

    def label(x, y, s, size, fill=WHITE, rot=0.0, path=SERIF):
        f = font(size * S, path)
        tw = int(d.textlength(s, font=f)) + 24
        tile = Image.new("RGBA", (tw, int(size * S * 1.7)), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((tw / 2, tile.height / 2), s, font=f, fill=fill, anchor="mm")
        if rot:
            tile = tile.rotate(rot, expand=True, resample=Image.BICUBIC)
        cx, cy = P(x, y)
        img.paste(tile, (int(cx - tile.width / 2), int(cy - tile.height / 2)), tile)

    B = BACCARAT
    cx, cy = B["arc_center"]
    # the rim line
    poly(bac_seg_pts(B["radius"] - 0.03, B["radius"] - 0.025, 180.0 - 63, 63, 40), outline=GOLD_D, width=4)
    fills = {"player": (22, 52, 120), "banker": (150, 18, 36), "tie": (14, 104, 60)}
    names = {"player": "PLAYER", "banker": "BANKER", "tie": "TIE 8:1"}
    for k, ang in enumerate(B["seats"]):
        for key, (r0, r1) in B["boxes"].items():
            a0, a1 = ang - B["span"], ang + B["span"]
            poly(bac_seg_pts(r0, r1, a0, a1), fill=fills[key])
            rm = (r0 + r1) / 2
            # the text runs along the arc, read from the players' side
            label(cx + rm * math.cos(math.radians(ang)), cy + rm * math.sin(math.radians(ang)), names[key],
                  30 if key != "tie" else 26, WHITE, rot=(ang - 90.0))
        for sgn, key in ((1, "ppair"), (-1, "bpair")):
            px, py = bac_pair(ang, sgn)
            rr = B["pair_r"]
            q = [P(px + rr * math.cos(t), py + rr * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40)]
            d.polygon(q, fill=(22, 52, 120) if key == "ppair" else (150, 18, 36))
            d.line(q + [q[0]], fill=GOLD, width=3 * S)
            label(px, py, "P" if key == "ppair" else "B", 24, WHITE, rot=(ang - 90.0))
        # the station's number
        rr = B["boxes"]["player"][1] + 0.05
        label(cx + rr * math.cos(math.radians(ang)), cy + rr * math.sin(math.radians(ang)), str(k + 1), 30, GOLD,
              rot=(ang - 90.0))
    # the dealer's card boxes
    bw_, bh_ = B["card_box"]
    for key, (x, y) in B["cards"].items():
        poly([(x - bw_ / 2, y - bh_ / 2), (x + bw_ / 2, y - bh_ / 2), (x + bw_ / 2, y + bh_ / 2), (x - bw_ / 2, y + bh_ / 2)],
             outline=GOLD, width=5)
        label(x, y + bh_ / 2 + 0.028, key.upper(), 28, GOLD)
    label(0.0, -0.245, "BANKER PAYS 19 TO 20  ·  TIE 8 TO 1  ·  PAIRS 11 TO 1", 22, GOLD)
    label(0.0, -0.600, "CRYSTAL PALACE  BACCARAT", 30, GOLD)
    return img.resize((W, H), Image.LANCZOS)


def baccarat_mesh():
    B = BACCARAT
    x0, y0, x1, y1 = baccarat_bounds()
    R, (cx, cy), cut = B["radius"], B["arc_center"], B["cut"]
    a_end = math.degrees(math.asin((cut - cy) / R))      # where the circle meets the cut
    pts = [(cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a)))
           for a in np.linspace(a_end, 180.0 - a_end, 72)]
    # counter-clockwise seen from above: from the right end of the cut over the top to its left end (the cut closes it)
    bw, bh = x1 - x0, y1 - y0
    return plate_mesh("cp_baccarat_layout", pts, lambda x, y: ((x1 - x) / bw, (y - y0) / bh), B["thick"],
                      png(baccarat_png()), (0.35, 0.05, 0.10))


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for make in (roulette_mesh, baccarat_mesh):
        m = make()
        m.write_glb(os.path.join(out, m.name + ".glb"))
    if "--png" in sys.argv:
        roulette_png().resize((1024, 512), Image.LANCZOS).save(os.path.join(out, "cp_roulette_layout.png"))
        baccarat_png().resize((1024, 512), Image.LANCZOS).save(os.path.join(out, "cp_baccarat_layout.png"))
    print("m_layouts: 2 layouts -> %s" % out)


if __name__ == "__main__":
    main()
