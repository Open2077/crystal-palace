"""m_board (r42): NCART's departure boards -- a wall board a line with real windows, and the strips that roll behind them.

  python3 m_board.py <out dir>

The owner (2026-12-28): "ncart station screens dont work right either they arent displaying the arrival and departure
correctly fix all do all". The stations' boards were the game's own timetable devices, which count down on a clock of
their own, under a panel each game drew the real times on -- with Open77's world screens, which only game build 2.5 can
draw ("never live ... waiting_texture" on the owner's 2.51): what players saw was the device's own numbers. Now the board
is a thing, not a screen: its numbers are strips of numerals each game slides up and down behind the board's windows
(client/ncart_board.lua), as an old departure board rolls. Any game that moves the trains can move them.

Frame: the board's middle on the wall's face; its front faces +y, z up, a reader's right is -x; metres.

  cp_board_<line>     the board: a black face with the line's band, TRACK A / TRACK B, the stops in the trains' order, and
                      for each track a window for what the time is (STATE) and one a digit (minutes : seconds)
  cp_board_strip_a/_b the numerals 0..4 and 5..9, cell i PITCH lower than cell i-1, the first at the origin: each digit has
                      the two, the one in use in its window, the other put away
  cp_board_state_a/_b what the time is: NEXT TRAIN IN, ARRIVING IN / LEAVES IN, DOORS CLOSING (SPITCH apart)
  cp_board_here       the mark a station puts on its own stop: its origin the stop's dot on the face
Deterministic.
"""
import io
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, cbox  # noqa: E402

W, H = 2.90, 2.30                       # the board
FACE = 0.100                            # its face from the wall
PLATE = 0.012                           # the face's thickness (the windows' edges)
Y_DIGIT, Y_STATE = 0.052, 0.076         # the strips' faces from the wall (the state strips in front of the digits')
PITCH, SPITCH = 0.24, 0.15              # a numeral's cell, a state's
DW, DH = 0.185, 0.215                   # a digit's window
SW, SH = 1.18, 0.128                    # a state's window
TRACK_U = (-0.70, 0.70)                 # the two tracks' halves (a reader's right)
DIGIT_U = {"m": -0.235, "s10": 0.020, "s1": 0.222}          # ... and each digit's window in its half
COLON_U = -0.109
DIGIT_Z, STATE_Z = 0.060, 0.400
STOPS_X, STOP_Z = (-W / 2 + 0.24, W / 2 - 0.24), -0.625     # the line's stops: from here to here, this high
STATES = ("NEXT TRAIN IN", "ARRIVING IN", "LEAVES IN", "DOORS CLOSING")     # (strip a: the first two, b: the others)
PX = 560.0                              # the face's picture: pixels a metre

AMBER = (255, 190, 70)
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
LINES = {   # the palace's four (shared/station.lua: layout.ncart); their stops in the trains' order
    "pl": ("PALACE LINE", (232, 176, 74), ["Casino East", "Table Games", "Starlight Lounge", "Cashier", "Champagne Bar", "Casino West"]),
    "rl": ("RING LINE", (74, 176, 232), ["Nightclub", "Arrivals Hall", "Sky Lounge", "Snow Realm", "Arms Market", "Food Hall", "Palace Core"]),
    "rs": ("RESORT LINE", (107, 211, 107), ["Grand Hotel West", "Hotel Suites", "Resort Lobby", "Pool Deck", "Grand Hotel East",
                                            "Grand Hotel Lobby"]),
    "ph": ("PENTHOUSE LINE", (211, 107, 211), ["Penthouses South-East", "Penthouses East", "Penthouse Lobby", "Penthouses West",
                                                "Penthouses South-West"]),
}


def png(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def windows():
    """The face's windows: (u, z, width, height), a reader's right and up."""
    out = []
    for t in TRACK_U:
        out.append((t, STATE_Z, SW, SH))
        for k in ("m", "s10", "s1"): out.append((t + DIGIT_U[k], DIGIT_Z, DW, DH))
    return out


def fit(dr, text, font, size, width):
    while size > 8:
        f = ImageFont.truetype(font, size)
        if dr.textlength(text, font=f) <= width: return f
        size -= 1
    return ImageFont.truetype(font, 8)


def face_png(name, color, stops):
    w, h = int(round(W * PX)), int(round(H * PX))
    im = Image.new("RGB", (w, h), (7, 9, 12))
    dr = ImageDraw.Draw(im)
    X = lambda u: (u + W / 2) * PX                                       # noqa: E731
    Y = lambda z: (H / 2 - z) * PX                                       # noqa: E731
    # the line's band
    dr.rectangle([0, 0, w, Y(H / 2 - 0.27)], fill=color)
    dark = (12, 12, 14)
    f = ImageFont.truetype(FB, 104)
    dr.text((X(-W / 2 + 0.09), Y(H / 2 - 0.135)), "NCART", font=f, fill=dark, anchor="lm")
    x1 = X(-W / 2 + 0.09) + dr.textlength("NCART", font=f)
    dr.rectangle([x1 + 26, Y(H / 2 - 0.05), x1 + 32, Y(H / 2 - 0.22)], fill=dark)
    dr.text((x1 + 60, Y(H / 2 - 0.135)), name, font=fit(dr, name, FB, 88, w - x1 - 80), fill=dark, anchor="lm")
    # the two tracks
    for t, lab, sub in ((TRACK_U[0], "TRACK A", "THIS PLATFORM'S TRACK"), (TRACK_U[1], "TRACK B", "THE FAR TRACK")):
        dr.text((X(t), Y(0.740)), lab, font=ImageFont.truetype(FB, 92), fill=(236, 241, 245), anchor="mm")
        dr.text((X(t), Y(0.595)), sub, font=ImageFont.truetype(FR, 34), fill=(142, 154, 166), anchor="mm")
        dr.rounded_rectangle([X(t - 0.40), Y(DIGIT_Z + 0.150), X(t + 0.39), Y(DIGIT_Z - 0.245)], radius=18, outline=(52, 60, 70), width=4)
        for dz in (0.046, -0.046):                                       # the colon
            cx, cy = X(t + COLON_U), Y(DIGIT_Z + dz)
            dr.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=AMBER)
        dr.text((X(t + DIGIT_U["m"]), Y(DIGIT_Z - 0.180)), "MIN", font=ImageFont.truetype(FB, 40), fill=(142, 154, 166), anchor="mm")
        dr.text((X(t + (DIGIT_U["s10"] + DIGIT_U["s1"]) / 2), Y(DIGIT_Z - 0.180)), "SEC", font=ImageFont.truetype(FB, 40),
                fill=(142, 154, 166), anchor="mm")
    dr.line([X(0), Y(0.82), X(0), Y(DIGIT_Z - 0.245)], fill=(52, 60, 70), width=4)
    # the stops, in the order the trains call
    z0 = -0.300
    dr.line([X(-W / 2 + 0.09), Y(z0), X(W / 2 - 0.09), Y(z0)], fill=(52, 60, 70), width=4)
    dr.text((X(-W / 2 + 0.09), Y(z0 - 0.085)), "TRAINS CALL IN THIS ORDER, ROUND AND ROUND", font=ImageFont.truetype(FR, 34),
            fill=(142, 154, 166), anchor="lm")
    n = len(stops)
    xa, xb, zl = STOPS_X[0], STOPS_X[1], STOP_Z
    dr.line([X(xa), Y(zl), X(xb), Y(zl)], fill=color, width=20)
    for (x, sg) in ((xb + 0.02, 1), (xa - 0.02, -1)):                    # it goes on round: arrows at both ends
        dr.polygon([(X(x), Y(zl + 0.05)), (X(x + 0.075), Y(zl)), (X(x), Y(zl - 0.05))] if sg > 0 else
                   [(X(x - 0.075), Y(zl + 0.05)), (X(x), Y(zl)), (X(x - 0.075), Y(zl - 0.05))], fill=color)
    step = (xb - xa) / n
    for i, s in enumerate(stops):
        u = xa + step * (i + 0.5)
        cx, cy = X(u), Y(zl)
        dr.ellipse([cx - 19, cy - 19, cx + 19, cy + 19], fill=(236, 241, 245), outline=(7, 9, 12), width=6)
        words, rows, cur = s.upper().split(" "), [], ""
        fs = ImageFont.truetype(FB, 38)
        for q in words:                                                  # the name under its dot, broken into rows
            t = (cur + " " + q).strip()
            if cur and dr.textlength(t, font=fs) > step * PX - 14: rows.append(cur); cur = q
            else: cur = t
        rows.append(cur)
        for r, t in enumerate(rows):
            dr.text((cx, Y(zl - 0.115) + r * 46), t, font=fit(dr, t, FB, 38, step * PX - 10), fill=(236, 241, 245), anchor="mm")
    dr.rectangle([0, h - 14, w, h], fill=color)
    return png(im)


def board(key):
    name, color, stops = LINES[key]
    m = Mesh("cp_board_" + key)
    art = Material("board_" + key + "_face", (1.0, 1.0, 1.0), rough=0.55, emissive=(0.34, 0.34, 0.34),
                   texture=face_png(name, color, stops), emissive_map=True)
    black = Material("board_black", (0.01, 0.01, 0.012), rough=0.9)
    steel = Material("board_steel", (0.33, 0.35, 0.37), rough=0.35, metal=0.85)
    lamp = Material("board_lamp_" + key, tuple(c / 255.0 for c in color), rough=0.5, emissive=tuple((c / 255.0) ** 2.2 * 0.9 for c in color))
    win = windows()
    us = sorted({-W / 2, W / 2} | {round(u + s * w / 2, 5) for u, z, w, h in win for s in (-1, 1)})
    zs = sorted({-H / 2, H / 2} | {round(z + s * h / 2, 5) for u, z, w, h in win for s in (-1, 1)})

    def hole(u, z): return any(abs(u - a) < w / 2 and abs(z - b) < h / 2 for a, b, w, h in win)
    # the face, the windows left out (a reader's right is -x)
    pos, nrm, uv, tri = [], [], [], []
    for u0, u1 in zip(us, us[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            if hole((u0 + u1) / 2, (z0 + z1) / 2): continue
            b = len(pos)
            for (u, z) in ((u0, z0), (u1, z0), (u1, z1), (u0, z1)):
                pos.append((-u, FACE, z)); nrm.append((0, 1, 0)); uv.append(((u + W / 2) / W, (H / 2 - z) / H))
            tri += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    m.add(art, pos, nrm, tri, uv=uv)
    # the windows' edges, and the dark behind the strips
    for (u, z, w, h) in win:
        x = -u
        for (cx, cz, sx, sz) in ((x - w / 2 - 0.002, z, 0.004, h + 0.008), (x + w / 2 + 0.002, z, 0.004, h + 0.008),
                                 (x, z - h / 2 - 0.002, w + 0.008, 0.004), (x, z + h / 2 + 0.002, w + 0.008, 0.004)):
            box(m, black, (cx, FACE - PLATE / 2 - 0.0005, cz), (sx, PLATE, sz))
    box(m, black, (0, 0.016, 0), (W - 0.04, 0.008, H - 0.04))
    # the housing's frame, a lit line of the line's colour over it
    fr = 0.055
    for (cx, cz, sx, sz) in ((0, H / 2 + fr / 2, W + 2 * fr, fr), (0, -H / 2 - fr / 2, W + 2 * fr, fr),
                             (-W / 2 - fr / 2, 0, fr, H), (W / 2 + fr / 2, 0, fr, H)):
        cbox(m, steel, (cx, (FACE + 0.012) / 2, cz), (sx, FACE + 0.012, sz), ch=0.008)
    box(m, lamp, (0, FACE + 0.006, H / 2 + fr * 0.62), (W - 0.2, 0.016, 0.014))
    return m


def _strip(name, cells, w, pitch, px_w):
    """Cells one under the other (cell i at z -i * pitch), their face at y 0."""
    n = len(cells)
    ch = int(round(px_w * pitch / w))
    im = Image.new("RGB", (px_w, ch * n), (6, 6, 8))
    dr = ImageDraw.Draw(im)
    for i, (text, col) in enumerate(cells):
        cy = ch * (i + 0.5)
        if len(text) == 1:                                               # a numeral: a flap's cream numerals, a hair line across
            f = ImageFont.truetype(FB, int(ch * 0.80))
            bb = dr.textbbox((0, 0), text, font=f)
            dr.text(((px_w - (bb[2] - bb[0])) / 2 - bb[0], cy - (bb[1] + bb[3]) / 2), text, font=f, fill=col)
            dr.line([0, cy, px_w, cy], fill=(6, 6, 8), width=2)
        else:
            f = fit(dr, text, FB, int(ch * 0.62), px_w - 40)
            dr.text((px_w / 2, cy), text, font=f, fill=col, anchor="mm")
    mat = Material(name + "_print", (1.0, 1.0, 1.0), rough=0.6, emissive=(1.0, 1.0, 1.0), texture=png(im), emissive_map=True)
    back = Material("board_black", (0.01, 0.01, 0.012), rough=0.9)
    m = Mesh(name)
    top, bot = pitch / 2, -pitch * (n - 0.5)
    m.add(mat, [(w / 2, 0, bot), (-w / 2, 0, bot), (-w / 2, 0, top), (w / 2, 0, top)], [(0, 1, 0)] * 4, [(0, 1, 2), (0, 2, 3)],
          uv=[(0, 1), (1, 1), (1, 0), (0, 0)])
    box(m, back, (0, -0.003, (top + bot) / 2), (w, 0.004, top - bot))
    return m


def strip_a(): return _strip("cp_board_strip_a", [(str(i), AMBER) for i in range(5)], DW + 0.008, PITCH, 160)
def strip_b(): return _strip("cp_board_strip_b", [(str(i), AMBER) for i in range(5, 10)], DW + 0.008, PITCH, 160)


STATE_COL = ((236, 241, 245), (120, 220, 255), (120, 255, 170), (255, 140, 80))


def state_a(): return _strip("cp_board_state_a", list(zip(STATES[:2], STATE_COL[:2])), 1.20, SPITCH, 1024)
def state_b(): return _strip("cp_board_state_b", list(zip(STATES[2:], STATE_COL[2:])), 1.20, SPITCH, 1024)


def stop_u(i, n):
    """Stop i of n (0 the first): how far to a reader's right its dot is."""
    return STOPS_X[0] + (STOPS_X[1] - STOPS_X[0]) / n * (i + 0.5)


def here():
    """A lit ring round the station's own dot, YOU ARE HERE over it."""
    m = Mesh("cp_board_here")
    lit = Material("board_here", tuple(c / 255.0 for c in AMBER), rough=0.5, emissive=tuple((c / 255.0) ** 2.2 for c in AMBER))
    n, r0, r1, y0, y1 = 40, 0.040, 0.056, 0.0, 0.007
    for k in range(n):                                          # a flat ring: its front and its two rims
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
        m.add(lit, [(r0 * ca, y1, r0 * sa), (r1 * ca, y1, r1 * sa), (r1 * cb, y1, r1 * sb), (r0 * cb, y1, r0 * sb)],
              [(0, 1, 0)] * 4, [(0, 2, 1), (0, 3, 2)])
        m.add(lit, [(r1 * ca, y0, r1 * sa), (r1 * cb, y0, r1 * sb), (r1 * cb, y1, r1 * sb), (r1 * ca, y1, r1 * sa)],
              [(ca, 0, sa), (cb, 0, sb), (cb, 0, sb), (ca, 0, sa)], [(0, 1, 2), (0, 2, 3)])
        m.add(lit, [(r0 * ca, y0, r0 * sa), (r0 * cb, y0, r0 * sb), (r0 * cb, y1, r0 * sb), (r0 * ca, y1, r0 * sa)],
              [(-ca, 0, -sa), (-cb, 0, -sb), (-cb, 0, -sb), (-ca, 0, -sa)], [(0, 2, 1), (0, 3, 2)])
    w, h, zc = 0.36, 0.070, 0.120
    im = Image.new("RGB", (720, 140), AMBER)
    dr = ImageDraw.Draw(im)
    dr.text((360, 70), "YOU ARE HERE", font=fit(dr, "YOU ARE HERE", FB, 84, 670), fill=(12, 12, 14), anchor="mm")
    art = Material("board_here_tag", (1.0, 1.0, 1.0), rough=0.5, emissive=(0.8, 0.8, 0.8), texture=png(im), emissive_map=True)
    m.add(art, [(w / 2, y1, zc - h / 2), (-w / 2, y1, zc - h / 2), (-w / 2, y1, zc + h / 2), (w / 2, y1, zc + h / 2)], [(0, 1, 0)] * 4,
          [(0, 1, 2), (0, 2, 3)], uv=[(0, 1), (1, 1), (1, 0), (0, 0)])
    box(m, lit, (0, y1 / 2 - 0.0004, zc), (w, y1 - 0.0008, h))
    m.add(lit, [(0.026, y1, zc - h / 2), (-0.026, y1, zc - h / 2), (0.0, y1, 0.058)], [(0, 1, 0)] * 3, [(0, 2, 1)])
    return m


MODELS = {"cp_board_" + k: (lambda k=k: board(k)) for k in LINES}
MODELS.update({"cp_board_strip_a": strip_a, "cp_board_strip_b": strip_b, "cp_board_state_a": state_a, "cp_board_state_b": state_b,
               "cp_board_here": here})


def check():
    """The strips stay inside the housing at every cell, and none shows in another's window."""
    top, bot = H / 2, -H / 2
    for i in range(5):                                  # cell i in the window: the strip's middle cell i at DIGIT_Z
        hi, lo = DIGIT_Z + i * PITCH + PITCH / 2, DIGIT_Z - (4 - i) * PITCH - PITCH / 2
        assert hi <= top + 1e-6 and lo >= bot + 1e-6, ("a digit strip out of its housing", i, hi, lo)
    for i in range(2):
        hi, lo = STATE_Z + i * SPITCH + SPITCH / 2, STATE_Z - (1 - i) * SPITCH - SPITCH / 2
        assert hi <= top and lo >= DIGIT_Z + DH / 2 - 1e-6, ("a state strip in the digits' windows", i, hi, lo, DIGIT_Z + DH / 2)
    for a in DIGIT_U.values():
        for b in DIGIT_U.values(): assert a == b or abs(a - b) >= DW + 0.012, ("two digits' strips touch", a, b)


check()
if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for k_, f_ in MODELS.items():
        me = f_()
        me.write_glb(os.path.join(out, k_ + ".glb"))
        print(k_, me.counts(), [np.round(b, 3).tolist() for b in me.bounds()], os.path.getsize(os.path.join(out, k_ + ".glb")))
