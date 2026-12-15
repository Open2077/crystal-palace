"""m_layouts (r21, r41): the printed felts the table games need and the game's tables lack.

  python3 m_layouts.py <out dir> [--png]

  cp_roulette_layout     a European single-zero betting layout: a 3 mm plate that covers the base roulette table's
                         glass board exactly (casino_table_roulette.mesh; r41: the board measured with rays, 1.79 x
                         0.92 m -- r21's plate lay 2.7 cm off its middle and left a blue strip of the board showing).
  cp_blackjack_felt_a/b  (r41) the house's own blackjack felt for the dollhouse blackjack tables A and B: a raised
                         insert over the WHOLE felt, up to the rail's lip. The game's tables print seven bet circles
                         for four chairs, and their print floats 1.6 to 2.4 cm over the felt (rays), so cards dealt
                         next to a circle hung in the air. The insert's top is the playing surface: four bet circles
                         in front of the four chairs, the insurance line, the house's rules.
  cp_baccarat_layout     a punto banco felt for table B (the Baccarat room): four stations of PLAYER / BANKER / TIE
                         boxes and pairs, the dealer's two card boxes. r41: the same raised insert over the whole
                         felt (r21's was a disc that left the blackjack print showing all round it).

All are drawn in the players' view (the far side at the top of the picture). The felts' outlines and heights were
measured in NCWE Studio (generator/data/r41_felts.json says how). The geometry of the boxes is in ROULETTE / BLACKJACK /
BACCARAT below; resources/crystal_palace_games reads the same numbers (build21_games.py puts them in the layout,
gen_games_lua.py writes them into shared/tables.lua), so a chip lands in the box the picture shows.
"""
import io
import json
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


# ================================================================================================ the tables (r41)
# What NCWE Studio measured on the game's tables (data/r41_felts.json): the blackjack tables' felt edges, the roulette
# table's glass board, the poker table's dealer tray. Pivot-relative metres: x right, y towards the players.
FELTS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "r41_felts.json")))
INSERT_TOP = 0.813       # a card felt's playing surface above the floor: 4 mm over the game's printed pads (0.809)
INSERT_GROW = 0.006      # the insert reaches this far onto the rail's lip (no strip of the old felt shows)
INSERT_DROP = 0.020      # its skirt goes this far under the old felt's level (hidden in the table)
INSERT_BEVEL = 0.005     # the top's bevelled edge


def offset(poly, d):
    """A counter-clockwise polygon moved outwards by d metres (inwards when negative), its corners mitred."""
    n = len(poly)
    out = []
    for i in range(n):
        (x0, y0), (x1, y1), (x2, y2) = poly[i - 1], poly[i], poly[(i + 1) % n]
        la, lb = math.hypot(x1 - x0, y1 - y0) or 1.0, math.hypot(x2 - x1, y2 - y1) or 1.0
        n1 = ((y1 - y0) / la, -(x1 - x0) / la)          # the edges' outward normals
        n2 = ((y2 - y1) / lb, -(x2 - x1) / lb)
        bx, by = n1[0] + n2[0], n1[1] + n2[1]
        L = math.hypot(bx, by)
        if L < 1e-9:
            bx, by, L = n1[0], n1[1], 1.0
        bx, by = bx / L, by / L
        c = max(0.5, bx * n1[0] + by * n1[1])            # the mitre, at most twice the distance
        out.append((x1 + bx * d / c, y1 + by * d / c))
    return out


def inside(poly, x, y):
    hit = False
    n = len(poly)
    for i in range(n):
        (xa, ya), (xb, yb) = poly[i], poly[(i + 1) % n]
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya):
            hit = not hit
    return hit


def edge_on(poly, a, b):
    """Where the way from a (outside) to b (inside) crosses the polygon's edge: the crossing nearest to a."""
    best = None
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    n = len(poly)
    for i in range(n):
        (xa, ya), (xb, yb) = poly[i], poly[(i + 1) % n]
        ex, ey = xb - xa, yb - ya
        den = dx * ey - dy * ex
        if abs(den) < 1e-12:
            continue
        t = ((xa - ax) * ey - (ya - ay) * ex) / den
        u = ((xa - ax) * dy - (ya - ay) * dx) / den
        if 0.0 <= t <= 1.0 and -1e-9 <= u <= 1.0 + 1e-9 and (best is None or t < best):
            best = t
    assert best is not None, ("no way onto the felt", a, b)
    return (ax + dx * best, ay + dy * best)


def felt_outline(kind):
    """A blackjack table's felt edge as measured (kind "bj_a" or "bj_b")."""
    return [tuple(p) for p in FELTS[kind]["outline"]]


def felt_shape(kind):
    """The insert's outline on that table: the felt's edge taken onto the rail's lip, never past the dealer's edge."""
    return [(x, max(y, 0.001)) for x, y in offset(felt_outline(kind), INSERT_GROW)]


def insert_base(kind):
    """The insert's underside above the floor (its pivot), and its height from there to the playing surface."""
    base = FELTS[kind]["felt_z"] - INSERT_DROP
    return round(base, 4), round(INSERT_TOP - base, 4)


def insert_mesh(key, shape, uv_of, top_h, tex_png, trim_rgb, bevel=INSERT_BEVEL):
    """A raised felt: the printed top (a fan over the outline taken in by the bevel), a bevelled edge and a skirt down
    to z 0 in the trim's metal. No underside (it stands in the table)."""
    m = Mesh(key)
    top = Material(key + "_print", (1, 1, 1), rough=0.85, texture=tex_png)
    trim = Material(key + "_trim", trim_rgb, rough=0.38, metal=0.75)
    inner = offset(shape, -bevel)
    n = len(shape)
    cx = sum(p_[0] for p_ in inner) / n
    cy = sum(p_[1] for p_ in inner) / n
    P = [(cx, cy, top_h)] + [(x, y, top_h) for x, y in inner]
    UV = [uv_of(cx, cy)] + [uv_of(x, y) for x, y in inner]
    m.add(top, P, [(0, 0, 1)] * len(P), [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], UV)
    P, N_, tri = [], [], []
    zb = top_h - bevel
    for i in range(n):
        (x0, y0), (x1, y1) = shape[i], shape[(i + 1) % n]
        (u0, v0), (u1, v1) = inner[i], inner[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0) or 1.0
        nx, ny = (y1 - y0) / L, -(x1 - x0) / L
        k = len(P)
        P += [(x0, y0, zb), (x1, y1, zb), (u1, v1, top_h), (u0, v0, top_h)]            # the bevel
        N_ += [(nx, ny, 1.0)] * 4
        tri += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        k = len(P)
        P += [(x0, y0, 0.0), (x1, y1, 0.0), (x1, y1, zb), (x0, y0, zb)]                # the skirt
        N_ += [(nx, ny, 0.0)] * 4
        tri += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    m.add(trim, P, N_, tri)
    return m


class Sheet:
    """A felt's picture in the players' view at one scale both ways: +x on the left, the dealer (small y) at the top."""

    def __init__(self, W, H, x_mid, y0, width, rgb, seed, S=2):
        self.W, self.H, self.S = W, H, S
        self.x1, self.y0, self.width = x_mid + width / 2.0, y0, width
        self.height = width * H / float(W)
        self.k = W * S / width                                  # pixels a metre (supersampled)
        self.img = felt(W * S, H * S, rgb, seed)
        self.d = ImageDraw.Draw(self.img)

    def P(self, x, y):
        return ((self.x1 - x) * self.k, (y - self.y0) * self.k)

    def uv(self, x, y):
        return ((self.x1 - x) / self.width, (y - self.y0) / self.height)

    def px(self, metres):
        return max(1, int(round(metres * self.k)))

    def poly(self, pts, fill=None, outline=GOLD, width=0.004, closed=True):
        q = [self.P(x, y) for x, y in pts]
        if fill is not None:
            self.d.polygon(q, fill=fill)
        if outline is not None:
            self.d.line(q + ([q[0]] if closed else []), fill=outline, width=self.px(width), joint="curve")

    def disc(self, x, y, r, fill=None, outline=GOLD, width=0.004):
        cx, cy = self.P(x, y)
        rr = r * self.k
        self.d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=fill, outline=outline,
                       width=self.px(width) if outline is not None else 0)

    def tile(self, tile, x, y, angle=0.0):
        """Paste an RGBA tile centred on (x, y), turned `angle` degrees counter-clockwise as seen in the picture."""
        if angle:
            tile = tile.rotate(angle, expand=True, resample=Image.BICUBIC)
        cx, cy = self.P(x, y)
        self.img.paste(tile, (int(round(cx - tile.width / 2.0)), int(round(cy - tile.height / 2.0))), tile)

    def text_tile(self, s, cap, fill, path=SERIF):
        f = font(cap * self.k / 0.70, path)                     # the font's capitals are 0.70 of its size
        w = int(self.d.textlength(s, font=f)) + 8
        h = int(cap * self.k / 0.70 * 1.5)
        t = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((w / 2.0, h / 2.0), s, font=f, fill=fill, anchor="mm")
        return t

    def label(self, x, y, s, cap, fill=WHITE, up=None, path=SERIF):
        """Text centred on (x, y) with capitals `cap` metres high. `up` (a table direction) is where the letters' tops
        point; None: towards the dealer (upright in the picture)."""
        ang = 0.0 if up is None else math.degrees(math.atan2(up[0], -up[1]))
        self.tile(self.text_tile(s, cap, fill, path), x, y, ang)

    def along(self, line, s, cap, fill=WHITE, path=SERIF, fill_part=None):
        """Text along a polyline (in its direction, the letters' tops to its left), centred on its middle. fill_part:
        spread the letters to take this part of the line's length."""
        f = font(cap * self.k / 0.70, path)
        seg = [math.hypot(line[i + 1][0] - line[i][0], line[i + 1][1] - line[i][1]) for i in range(len(line) - 1)]
        total = sum(seg)
        adv = [self.d.textlength(ch, font=f) / self.k for ch in s]
        gap = 0.0
        if fill_part and len(s) > 1:
            gap = max(0.0, (total * fill_part - sum(adv)) / (len(s) - 1))
        at = (total - sum(adv) - gap * (len(s) - 1)) / 2.0
        for ch, a in zip(s, adv):
            mid = at + a / 2.0
            at += a + gap
            if ch == " ":
                continue
            d0, i = mid, 0
            while i < len(seg) - 1 and d0 > seg[i]:
                d0 -= seg[i]
                i += 1
            t = d0 / seg[i] if seg[i] > 0 else 0.0
            x = line[i][0] + (line[i + 1][0] - line[i][0]) * t
            y = line[i][1] + (line[i + 1][1] - line[i][1]) * t
            tx, ty = (line[i + 1][0] - line[i][0]) / seg[i], (line[i + 1][1] - line[i][1]) / seg[i]
            self.tile(self.text_tile(ch, cap, fill, path), x, y, math.degrees(math.atan2(-ty, -tx)))

    def done(self):
        return self.img.resize((self.W, self.H), Image.LANCZOS)


# ================================================================================================ roulette
# plate coordinates: x right (towards the wheel at +x), y towards the players (+y); metres, centred on the plate.
_RB = FELTS["roulette_board"]
ROULETTE = {
    # r41: the plate covers the table's glass board (measured) and 4 mm more on every side
    "size": (round(_RB["x1"] - _RB["x0"] + 0.008, 4), round(_RB["y1"] - _RB["y0"] + 0.008, 4)), "thick": 0.003,
    "plate": (round((_RB["x0"] + _RB["x1"]) / 2.0, 4), round((_RB["y0"] + _RB["y1"]) / 2.0, 4)),   # its middle, pivot-relative
    "board_z": _RB["z"],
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
    r = 0.004               # r41: square corners, as the board's (r21's round ones left its corners bare)
    pts = []
    for cx, cy, a0 in ((sw / 2 - r, sh / 2 - r, 0), (-sw / 2 + r, sh / 2 - r, 90), (-sw / 2 + r, -sh / 2 + r, 180), (sw / 2 - r, -sh / 2 + r, 270)):
        for i in range(7):
            a = math.radians(a0 + 15 * i)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    # counter-clockwise seen from above: the corners go round +x+y, -x+y, -x-y, +x-y
    return plate_mesh("cp_roulette_layout", pts, lambda x, y: ((sw / 2 - x) / sw, (y + sh / 2) / sh), ROULETTE["thick"],
                      png(roulette_png()), (0.05, 0.30, 0.19))


# ================================================================================================ blackjack (r41)
# Pivot-relative (x right, y towards the players). The seats are where the Galleria's chairs stand (build20_casino);
# every spot follows from them and the measured felt: a seat's way to the table's middle crosses the felt's edge, its
# bet circle lies `bet_in` inside that, its cards `hand_in` further, its insurance spot on the insurance line -- the
# felt's edge drawn in towards the middle to `ins` of its size.
BLACKJACK = {
    "a": {"felt": "bj_a", "center_y": 0.966, "seats": [(-1.45, 0.85), (-0.66, 2.1), (0.66, 2.1), (1.45, 0.85)],
          "middle": (0.0, 0.666), "bet_in": 0.19, "hand_in": 0.17, "ins": 0.42, "ins_margin": 21.0,
          "dealer": (0.09, 0.446), "shoe": (0.55, 0.166),
          "rules_y": (0.105, 0.205, 0.285), "rules_cap": (0.016, 0.046, 0.017), "tex": (2048, 2048)},
    "b": {"felt": "bj_b", "center_y": 0.623, "seats": [(-1.8, 0.75), (-0.8, 1.6), (0.8, 1.6), (1.8, 0.75)],
          "middle": (0.0, 0.173), "bet_in": 0.19, "hand_in": 0.17, "ins": 0.48, "ins_margin": 12.0,
          "dealer": (0.09, 0.313), "shoe": (0.75, 0.123),
          "rules_y": (0.072, 0.134, 0.200), "rules_cap": (0.015, 0.046, 0.017), "tex": (2048, 1024)},
}
BJ_RING, BJ_BAND = 0.085, 0.036          # a bet circle's radius; half the insurance band's width
BJ_BLUE = (14, 32, 104)


def bj_spots(letter):
    """Blackjack table A's or B's spots: per seat its bet circle, its cards' place and their yaw (the cards' heads
    towards the middle), its insurance spot; where its way meets the felt's edge."""
    B = BLACKJACK[letter]
    poly = felt_outline(B["felt"])
    mx, my = B["middle"]
    out = {"edge": [], "bets": [], "hands": [], "insurance": []}
    for sx, sy in B["seats"]:
        ex, ey = edge_on(poly, (sx, sy), (mx, my))
        L = math.hypot(mx - ex, my - ey)
        ux, uy = (mx - ex) / L, (my - ey) / L
        bet = (ex + ux * B["bet_in"], ey + uy * B["bet_in"])
        out["edge"].append((ex, ey))
        out["bets"].append(bet)
        out["hands"].append((bet[0] + ux * B["hand_in"], bet[1] + uy * B["hand_in"],
                             math.degrees(math.atan2(-(mx - sx), my - sy))))
        out["insurance"].append((mx + (ex - mx) * B["ins"], my + (ey - my) * B["ins"]))
    return out


def bj_insurance_line(letter):
    """The insurance line: the part of the felt's edge the players sit at (and `ins_margin` degrees more at each end,
    seen from the middle), drawn in towards the middle. From the players' left to their right (+x to -x)."""
    B = BLACKJACK[letter]
    mx, my = B["middle"]
    sp = bj_spots(letter)
    angs = [math.degrees(math.atan2(ey - my, ex - mx)) % 360.0 for ex, ey in sp["edge"]]
    angs = [a - 360.0 if a > 270.0 else a for a in angs]
    a0, a1 = min(angs) - B["ins_margin"], max(angs) + B["ins_margin"]
    poly = felt_outline(B["felt"])
    line = []
    for k in range(121):
        a = math.radians(a0 + (a1 - a0) * k / 120.0)
        far = (mx + 5.0 * math.cos(a), my + 5.0 * math.sin(a))
        ex, ey = edge_on(poly, far, (mx, my))
        line.append((mx + (ex - mx) * B["ins"], my + (ey - my) * B["ins"]))
    return line


def _gem(k, size, col):
    """The house's crystal, `size` metres across: a cut stone's outline and facets."""
    S = int(size * k) + 8
    t = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    c, w = S / 2.0, size * k
    top, mid, bot = c - 0.34 * w, c - 0.12 * w, c + 0.40 * w
    pts = [(c - 0.26 * w, top), (c + 0.26 * w, top), (c + 0.5 * w, mid), (c, bot), (c - 0.5 * w, mid)]
    lw = max(2, int(0.035 * w))
    d.line(pts + [pts[0]], fill=col, width=lw, joint="curve")
    d.line([(c - 0.5 * w, mid), (c + 0.5 * w, mid)], fill=col, width=lw)
    for x_ in (-0.2, 0.2):
        d.line([(c + x_ * w, mid), (c, bot)], fill=col, width=max(1, lw // 2))
        d.line([(c + x_ * w, mid), (c + x_ * 0.55 * w, top)], fill=col, width=max(1, lw // 2))
    return t


def blackjack_sheet(letter):
    B = BLACKJACK[letter]
    shape = felt_shape(B["felt"])
    hw = max(abs(x) for x, _ in shape)
    W, H = B["tex"]
    sh = Sheet(W, H, 0.0, min(y for _, y in shape), 2.0 * hw, BJ_BLUE, 23 if letter == "a" else 29)
    assert sh.height >= max(y for _, y in shape) - sh.y0, ("the felt does not fit its picture", letter)
    return sh, shape


def blackjack_png(letter):
    B = BLACKJACK[letter]
    sh, shape = blackjack_sheet(letter)
    sp = bj_spots(letter)
    mx, my = B["middle"]
    # the rim: two gold lines inside the edge
    sh.poly(offset(shape, -0.034), outline=GOLD_D, width=0.0045)
    sh.poly(offset(shape, -0.044), outline=GOLD_D, width=0.0018)
    # the insurance line: a band with the words along it, read from the seats
    line = bj_insurance_line(letter)
    n = len(line)
    outer, inner = [], []
    for i in range(n):
        ax, ay = line[max(0, i - 1)]
        bx, by = line[min(n - 1, i + 1)]
        L = math.hypot(bx - ax, by - ay)
        nx, ny = (by - ay) / L, -(bx - ax) / L              # to the line's right: outwards, towards the seats
        outer.append((line[i][0] + nx * BJ_BAND, line[i][1] + ny * BJ_BAND))
        inner.append((line[i][0] - nx * BJ_BAND, line[i][1] - ny * BJ_BAND))
    sh.poly(outer + inner[::-1], fill=(10, 24, 82), outline=GOLD, width=0.004)
    sh.along(line, "PAYS 2 TO 1   ·   INSURANCE   ·   PAYS 2 TO 1", 0.030, WHITE, fill_part=0.80)
    # the bet circles, the house's crystal in each turned to its seat
    for (bx, by), (sx, sy) in zip(sp["bets"], B["seats"]):
        L = math.hypot(mx - sx, my - sy)
        up = ((mx - sx) / L, (my - sy) / L)
        sh.disc(bx, by, BJ_RING, fill=(20, 44, 132), outline=GOLD, width=0.0065)
        sh.disc(bx, by, BJ_RING - 0.014, fill=None, outline=GOLD_D, width=0.0018)
        sh.tile(_gem(sh.k, 0.062, GOLD_D + (255,)), bx, by, math.degrees(math.atan2(up[0], -up[1])))
    # the house's rules between the dealer's cards and the dealer
    y_house, y_pays, y_rule = B["rules_y"]
    c_house, c_pays, c_rule = B["rules_cap"]
    sh.label(0.0, y_house, "·  CRYSTAL PALACE  ·", c_house, GOLD_D)
    sh.label(0.0, y_pays, "BLACKJACK PAYS 3 TO 2", c_pays, GOLD)
    sh.label(0.0, y_rule, "DEALER MUST DRAW TO 16 AND STAND ON ALL 17s", c_rule, WHITE)
    return sh.done()


def blackjack_mesh(letter):
    B = BLACKJACK[letter]
    sh, shape = blackjack_sheet(letter)
    _, top_h = insert_base(B["felt"])
    return insert_mesh("cp_blackjack_felt_%s" % letter, shape, sh.uv, top_h, png(blackjack_png(letter)), (0.80, 0.63, 0.26))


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


BAC_Y = 0.623            # BACCARAT's numbers are from table B's middle: this far (y) from its pivot
BAC_RED = (96, 14, 30)


def baccarat_sheet():
    shape = felt_shape("bj_b")
    hw = max(abs(x) for x, _ in shape)
    return Sheet(2048, 1024, 0.0, min(y for _, y in shape), 2.0 * hw, BAC_RED, 11), shape


def baccarat_png():
    sh, shape = baccarat_sheet()
    B = BACCARAT
    cx, cy = B["arc_center"][0], B["arc_center"][1] + BAC_Y

    def seg(r0, r1, a0, a1, n=12):
        return [(x, y + BAC_Y) for x, y in bac_seg_pts(r0, r1, a0, a1, n)]

    def facing(ang):          # the letters' tops away from the station at `ang`
        return (-math.cos(math.radians(ang)), -math.sin(math.radians(ang)))

    # the rim: two gold lines inside the felt's edge
    sh.poly(offset(shape, -0.034), outline=GOLD_D, width=0.0045)
    sh.poly(offset(shape, -0.044), outline=GOLD_D, width=0.0018)
    fills = {"player": (22, 52, 120), "banker": (150, 18, 36), "tie": (14, 104, 60)}
    names = {"player": "PLAYER", "banker": "BANKER", "tie": "TIE 8:1"}
    for k, ang in enumerate(B["seats"]):
        for key, (r0, r1) in B["boxes"].items():
            sh.poly(seg(r0, r1, ang - B["span"], ang + B["span"]), fill=fills[key], outline=GOLD, width=0.004)
            rm = (r0 + r1) / 2
            sh.label(cx + rm * math.cos(math.radians(ang)), cy + rm * math.sin(math.radians(ang)), names[key],
                     0.028 if key != "tie" else 0.024, WHITE, up=facing(ang))
        for sgn, key in ((1, "ppair"), (-1, "bpair")):
            px, py = bac_pair(ang, sgn)
            sh.disc(px, py + BAC_Y, B["pair_r"], fill=(22, 52, 120) if key == "ppair" else (150, 18, 36), outline=GOLD, width=0.004)
            sh.label(px, py + BAC_Y, "P" if key == "ppair" else "B", 0.022, WHITE, up=facing(ang))
        rr = B["boxes"]["player"][1] + 0.045           # the station's number
        sh.label(cx + rr * math.cos(math.radians(ang)), cy + rr * math.sin(math.radians(ang)), str(k + 1), 0.026, GOLD,
                 up=facing(ang))
    bw_, bh_ = B["card_box"]                           # the dealer's card boxes
    for key, (x, y) in B["cards"].items():
        y += BAC_Y
        sh.poly([(x - bw_ / 2, y - bh_ / 2), (x + bw_ / 2, y - bh_ / 2), (x + bw_ / 2, y + bh_ / 2), (x - bw_ / 2, y + bh_ / 2)],
                outline=GOLD, width=0.0035)
        sh.label(x, y + bh_ / 2 + 0.028, key.upper(), 0.026, GOLD)
    sh.label(0.0, -0.245 + BAC_Y, "BANKER PAYS 19 TO 20  ·  TIE 8 TO 1  ·  PAIRS 11 TO 1", 0.020, GOLD)
    sh.label(0.0, -0.553 + BAC_Y, "·  CRYSTAL PALACE BACCARAT  ·", 0.015, GOLD_D)
    return sh.done()


def baccarat_mesh():
    sh, shape = baccarat_sheet()
    _, top_h = insert_base("bj_b")
    return insert_mesh("cp_baccarat_layout", shape, sh.uv, top_h, png(baccarat_png()), (0.80, 0.63, 0.26))


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    makes = (roulette_mesh, baccarat_mesh, lambda: blackjack_mesh("a"), lambda: blackjack_mesh("b"))
    for make in makes:
        m = make()
        m.write_glb(os.path.join(out, m.name + ".glb"))
    if "--png" in sys.argv:
        roulette_png().resize((1024, 512), Image.LANCZOS).save(os.path.join(out, "cp_roulette_layout.png"))
        baccarat_png().save(os.path.join(out, "cp_baccarat_layout.png"))
        for letter in "ab":
            blackjack_png(letter).save(os.path.join(out, "cp_blackjack_felt_%s.png" % letter))
    print("m_layouts: %d felts -> %s" % (len(makes), out))


if __name__ == "__main__":
    main()
