"""m_plates (r45): what you touch on the tables -- the owner: "make the pool and casino game scripts better remove the
hud/ui and use actual tables".

  python3 m_plates.py <out dir> [--png <dir>]

  cp_plate_<word>   a small brass plate with black enamel and the house's gold letters, 124 x 52 x 7 mm: HIT, STAND, DEAL,
                    SPIN, FOLD ... It lies on the felt in front of whoever can play that move, rises under the pointer and
                    is pressed down by a click (crystal_palace_games/client/felt.lua; Plates.reds in the single-player mod).
                    Pivot: the middle of its underside; it reads for somebody sitting at its -y side.
  cp_aim_<cm>       pool: 80, 40, 20, 10 and 5 cm of the cue ball's way, 5 mm wide, lit; pivot at its start, along +x (laid
                    end to end they make any length: client/felt.lua)
  cp_aim_ring       pool: where the cue ball will stand as it meets the other one (a ring of a ball's size); pivot its middle
  cp_hand_ring      the box under the pointer: a thin gold ring, 86 mm across; pivot its middle

Generated art only. Deterministic.
"""
import io
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, cbox  # noqa: E402

W, D_, H = 0.124, 0.052, 0.007              # a plate, metres
LIP = 0.0035                                # the brass rim round the enamel
TW, TH = 512, 214                           # its picture (the enamel alone)
SERIF = "/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyrebonum-bold.otf"
#   word on the plate -> model name; the order is the play's
WORDS = {"HIT": "hit", "STAND": "stand", "DOUBLE": "double", "SPLIT": "split", "INSURE": "insure", "NO": "no", "DEAL": "deal", "AGAIN": "again",
         "CLEAR": "clear", "SPIN": "spin", "UNDO": "undo", "ROLL": "roll", "PASS DICE": "pass_dice", "FOLD": "fold", "CHECK": "check", "CALL": "call",
         "BET": "bet", "RAISE": "raise", "ALL IN": "allin", "SIT OUT": "sitout", "I'M BACK": "back", "TOP UP": "topup", "NEW RACK": "rerack",
         "GIVE UP": "concede", "STAND UP": "leave", "\u2212": "minus", "+": "plus", "AUTO": "auto"}


def font(px):
    return ImageFont.truetype(SERIF if os.path.exists(SERIF) else "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", int(px))


def picture(word):
    s = 3
    w, h = TW * s, TH * s
    im = Image.new("RGB", (w, h), (9, 9, 12))
    a = np.asarray(im, float)
    yy, xx = np.mgrid[0:h, 0:w]
    a = a + (18 * np.clip(1 - ((xx - w * .5) / (w * .62)) ** 2 - ((yy - h * .30) / (h * .75)) ** 2, 0, 1))[..., None] * np.array([1.0, .98, 1.1])
    im = Image.fromarray(a.clip(0, 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    for k, col in ((15, (120, 92, 38)), (21, (205, 166, 86))):
        m = k * s // 2
        d.rounded_rectangle((m, m, w - m, h - m), radius=16 * s, outline=col, width=2 * s)
    px = 128 * s
    f = font(px)
    gap = 9 * s
    wide = lambda f_: sum(f_.getlength(c) for c in word) + gap * (len(word) - 1)
    while wide(f) > w - 74 * s:
        px -= 2 * s
        f = font(px)
    x = (w - wide(f)) / 2
    top, bot = f.getbbox("H")[1], f.getbbox("H")[3]
    y = h / 2 - (top + bot) / 2
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    for c in word:
        md.text((x, y), c, font=f, fill=255)
        x += f.getlength(c) + gap
    # the letters: gold, lighter at their top, a dark edge under them as if cut in
    shade = Image.new("RGB", (w, h), (0, 0, 0))
    im.paste(shade, (0, 3 * s), mask.filter(ImageFilter.GaussianBlur(1.2 * s)))
    g = np.linspace(0, 1, h)[:, None, None]
    gold = np.broadcast_to(np.array([255, 226, 158.]) * (1 - g) + np.array([204, 150, 66.]) * g, (h, w, 3)).astype("uint8")
    im.paste(Image.fromarray(gold), (0, 0), mask)
    return im.resize((TW, TH), Image.LANCZOS)


def png(im):
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return b.getvalue()


def plate(word):
    key = "cp_plate_" + WORDS[word]
    m = Mesh(key)
    brass = Material("plate_brass", (0.80, 0.60, 0.26), rough=0.30, metal=0.9)
    cbox(m, brass, (0, 0, H / 2), (W, D_, H), ch=0.0016)
    face = Material(key + "_face", (1.0, 1.0, 1.0), rough=0.42, metal=0.0, emissive=(0.55, 0.55, 0.55), texture=png(picture(word)), emissive_map=True)
    hx, hy, z = W / 2 - LIP, D_ / 2 - LIP, H + 0.0003
    # the sitter is at -y: the picture's bottom edge is there
    pos = [(-hx, -hy, z), (hx, -hy, z), (hx, hy, z), (-hx, hy, z)]
    m.add(face, pos, [(0, 0, 1)] * 4, [(0, 1, 2), (0, 2, 3)], uv=[(0, 1), (1, 1), (1, 0), (0, 0)])
    return m


def ring(key, r, w, col, glow, h=0.0012, n=48):
    m = Mesh(key)
    mat = Material(key + "_lit", col, rough=0.4, emissive=glow)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    pos, tri = [], []
    for rr, z in ((r - w / 2, 0.0), (r - w / 2, h), (r + w / 2, h), (r + w / 2, 0.0)):
        pos += [(rr * math.cos(t), rr * math.sin(t), z) for t in a]
    for k in range(3):
        for i in range(n):
            j = (i + 1) % n
            p, q = k * n, (k + 1) * n
            tri += [(p + i, q + i, q + j), (p + i, q + j, p + j)]
    m.add_flat(mat, pos, tri, flip=True)
    return m


AIM = (80, 40, 20, 10, 5)


def line(cm):
    m = Mesh("cp_aim_%02d" % cm)
    mat = Material("aim_line_lit", (1.0, 0.97, 0.88), rough=0.5, emissive=(0.9, 0.86, 0.72))
    x = cm / 100
    m.add(mat, [(0, -0.0025, 0), (x, -0.0025, 0), (x, 0.0025, 0), (0, 0.0025, 0)], [(0, 0, 1)] * 4, [(0, 1, 2), (0, 2, 3)])
    return m


def build_all():
    out = {"cp_plate_" + k: plate(w) for w, k in WORDS.items()}
    for cm in AIM:
        out["cp_aim_%02d" % cm] = line(cm)
    out["cp_aim_ring"] = ring("cp_aim_ring", 0.0285, 0.0035, (1.0, 0.97, 0.88), (0.9, 0.86, 0.72))
    out["cp_hand_ring"] = ring("cp_hand_ring", 0.0430, 0.0032, (0.95, 0.75, 0.36), (1.0, 0.72, 0.28))
    return out


if __name__ == "__main__":
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    for name, mesh in build_all().items():
        mesh.write_glb(os.path.join(outdir, name + ".glb"))
        v, t = mesh.counts()
        lo, hi = mesh.bounds()
        print("%-20s %4d v %4d t  %s .. %s" % (name, v, t, np.round(lo, 4).tolist(), np.round(hi, 4).tolist()))
    if "--png" in sys.argv:
        o = sys.argv[sys.argv.index("--png") + 1]
        os.makedirs(o, exist_ok=True)
        sheet = Image.new("RGB", (5 * 260, 6 * 112), (22, 60, 44))
        for i, w in enumerate(WORDS):
            sheet.paste(picture(w).resize((250, 104), Image.LANCZOS), (5 + (i % 5) * 260, 4 + (i // 5) * 112))
        sheet.save(os.path.join(o, "plates.png"))
