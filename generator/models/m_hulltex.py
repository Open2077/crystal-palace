"""m_hulltex (r44): the palace's outside plating as seamless texture sheets (surfkit): a patchwork of painted plates with
seams, bolts, hatches, louvres, radiators, equipment bays, rows of small lit windows and stencils, 64 m a tile.
Drawn after the look of the station in the game's own art (patchwork of light grey, beige, brown and rust plates, dark
grooves, dotted window rows); every mark is made here, no picture of the game is used.
Run: python3 m_hulltex.py <out dir> [--size 2048]"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surfkit import Sheet, blur, rows, srgb, wrap_noise  # noqa: E402

TONES = {"light": (186, 186, 181), "mid": (150, 151, 150), "white": (208, 208, 203), "beige": (181, 167, 143), "sand": (160, 145, 122),
         "brown": (134, 117, 101), "rust": (132, 97, 76), "dark": (118, 120, 124), "black": (34, 36, 40), "steel": (130, 133, 137)}
MIX = (("light", 31), ("mid", 27), ("white", 11), ("beige", 11), ("sand", 6), ("brown", 2.8), ("rust", 0.9), ("dark", 4.2), ("steel", 4))
WARM = (1.0, 0.86, 0.62)
COLD = (0.72, 0.88, 1.0)
WORDS = ("CP-07", "CP-12", "L-14", "U-03", "NO STEP", "O2", "N2", "VENT", "PWR", "A-4", "B-11", "CAUTION", "KEEP CLEAR", "DATA", "H2O", "EVA 2", "LOCK 9", "R-21",
         "INSPECT", "40 KV", "GROUND", "77", "08", "15", "23", "31")


def plating(n=2048, metres=64.0, seed=4401, mix=MIX, windows=0.055):
    s = Sheet(n, metres, seed, TONES["mid"], rough=0.55, metal=0.05)
    rng = s.rng
    names, w = [a for a, _ in mix], np.array([b for _, b in mix], float)
    w /= w.sum()
    plates = []                                 # (x, y, w, h, tone, kind)
    y = 0.0
    for rh in rows(metres, 2.5, 10.0, rng):
        x = rng.uniform(0, metres)
        for rw in rows(metres, 4.5, 21.0, rng):
            tone = names[rng.choice(len(names), p=w)]
            u = rng.random()
            kind = "plain"
            for k, p in (("grid", 0.24), ("louvre", 0.07), ("hatch", 0.08), ("bay", 0.07), ("fins", 0.05), ("win", windows if rw > 6 and rh > 2.9 else 0), ("split", 0.16)):
                if u < p:
                    kind = k
                    break
                u -= p
            plates.append((x, y, rw, rh, tone, kind))
            x += rw
        y += rh
    gap = 0.055
    # ---- the plates: each a little higher or lower than its neighbours, its own shade
    for tone in TONES:
        for lev in range(3):
            g = [p for i, p in enumerate(plates) if p[4] == tone and i % 3 == lev]
            if not g:
                continue
            m = s.rects([(p[0] + gap, p[1] + gap, p[2] - 2 * gap, p[3] - 2 * gap) for p in g], radius=0.06)
            s.paint(m, color=srgb(TONES[tone]) * rng.uniform(0.9, 1.1), rough=rng.uniform(0.42, 0.62) if tone != "steel" else 0.34, metal=0.0 if tone not in ("steel", "dark") else 0.25 if tone == "steel" else 0.08)   # (bare metal has nothing but black space to mirror out here)
            s.rise(m, 0.05 + 0.05 * lev)
    seam = 1 - s.rects([(p[0] + gap, p[1] + gap, p[2] - 2 * gap, p[3] - 2 * gap) for p in plates], radius=0.06)
    s.paint(seam, color=srgb((22, 23, 26)), rough=0.85, metal=0.1)
    s.dent(seam, 0.05)
    # worn, brighter rims
    rim = s.rects([(p[0] + gap, p[1] + gap, p[2] - 2 * gap, p[3] - 2 * gap) for p in plates], radius=0.06) - s.rects([(p[0] + gap + 0.07, p[1] + gap + 0.07, p[2] - 2 * gap - 0.14, p[3] - 2 * gap - 0.14) for p in plates], radius=0.05)
    worn = np.clip((wrap_noise(n, 60, rng, 3) - 0.45) * 4, 0, 1)
    s.paint(np.clip(rim, 0, 1) * worn * 0.7, color=srgb((196, 196, 192)), rough=0.3, metal=0.6)
    # ---- what is on them
    bolts, sub, subseam, lou, hat, bay, pipes, fins, win, glass, lines = [], [], [], [], [], [], [], [], [], [], []
    words = []
    for x, y, a, b, tone, kind in plates:
        if kind in ("plain", "split"):
            k = max(2, int(a // 1.6))
            for i in range(k):
                for yy in (0.28, b - 0.28):
                    bolts.append((x + 0.28 + (a - 0.56) * i / (k - 1), y + yy, 0.055))
            if kind == "split":
                xx = x + a * rng.uniform(0.3, 0.7)
                lines.append([(xx, y + 0.1), (xx, y + b - 0.1)])
                if b > 4:
                    yy = y + b * rng.uniform(0.35, 0.65)
                    lines.append([(xx, yy), (x + a - 0.1, yy)])
            if rng.random() < 0.34:
                h = rng.choice([0.35, 0.5, 0.8, 1.3], p=[0.35, 0.35, 0.2, 0.1])
                words.append((x + 0.6, y + 0.55, h, WORDS[rng.integers(len(WORDS))], tone))
        elif kind == "grid":
            nx, ny = max(2, int(a // rng.uniform(1.4, 3.2))), max(1, int(b // rng.uniform(1.3, 2.6)))
            cw, ch = (a - 0.3) / nx, (b - 0.3) / ny
            for i in range(nx):
                for j in range(ny):
                    if rng.random() < 0.9:
                        sub.append((x + 0.15 + i * cw + 0.06, y + 0.15 + j * ch + 0.06, cw - 0.12, ch - 0.12, rng.random()))
        elif kind == "louvre":
            k = int((b - 0.8) / 0.34)
            for j in range(k):
                lou.append((x + 0.5, y + 0.45 + j * 0.34, a - 1.0, 0.2))
        elif kind == "hatch":
            hw, hh = min(2.2, a - 1.2), min(1.9, b - 0.9)
            hat.append((x + (a - hw) / 2, y + (b - hh) / 2, hw, hh))
        elif kind == "bay":
            bay.append((x + 0.4, y + 0.4, a - 0.8, b - 0.8))
            yy = y + 0.75
            while yy < y + b - 0.7:
                pipes.append(([(x + 0.45, yy), (x + a - 0.45, yy)], rng.choice([0.16, 0.26, 0.4])))
                yy += rng.uniform(0.35, 0.8)
        elif kind == "fins":
            xx = x + 0.5
            while xx < x + a - 0.5:
                fins.append((xx, y + 0.45, 0.11, b - 0.9))
                xx += 0.3
        elif kind == "win":
            for j in range(1 if b < 4.4 else 2):
                y0 = y + b * (0.5 if b < 4.4 else (0.3 if j == 0 else 0.7)) - 0.42
                win.append((x + 0.4, y0, a - 0.8, 0.84))
                xx = x + 0.62
                while xx < x + a - 1.0:
                    if rng.random() < 0.8:
                        glass.append((xx, y0 + 0.2, 0.52, 0.44, rng.random()))
                    xx += 0.78
    if sub:
        m = s.rects([q[:4] for q in sub], radius=0.05)
        edge = s.rects([q[:4] for q in sub], grow=0.06, radius=0.05) - m
        s.paint(np.clip(edge, 0, 1) * 0.85, mul=(0.3, 0.3, 0.32), rough=0.8)
        s.dent(np.clip(edge, 0, 1), 0.03)
        for k in range(4):
            g = [q[:4] for q in sub if int(q[4] * 8) == k]
            if g:
                s.paint(s.rects(g, radius=0.05) * 0.85, mul=np.array([0.72, 0.86, 1.14, 1.28])[k] * np.ones(3), rough=0.38 + 0.08 * k)
    if lines:
        m = s.lines(lines, 0.05)
        s.paint(m * 0.9, color=srgb((26, 27, 30)), rough=0.8)
        s.dent(m, 0.03)
    if lou:
        box = s.rects([(p[0] + 0.35, p[1] + 0.3, p[2] - 0.7, p[3] - 0.6) for p in plates if p[5] == "louvre"])
        s.paint(box, color=srgb((24, 25, 28)), rough=0.8, metal=0.2)
        s.dent(box, 0.12)
        m = s.rects(lou)
        s.paint(m, color=srgb((104, 106, 109)), rough=0.42, metal=0.6)
        s.rise(m, 0.11)
    if fins:
        box = s.rects([(p[0] + 0.3, p[1] + 0.3, p[2] - 0.6, p[3] - 0.6) for p in plates if p[5] == "fins"])
        s.paint(box, color=srgb((30, 32, 36)), rough=0.7, metal=0.4)
        s.dent(box, 0.1)
        m = s.rects(fins)
        s.paint(m, color=srgb((170, 172, 174)), rough=0.3, metal=0.85)
        s.rise(m, 0.16)
    if bay:
        m = s.rects(bay, radius=0.1)
        s.paint(m, color=srgb((28, 29, 33)), rough=0.7, metal=0.3)
        s.dent(m, 0.35)
        for wd, tn in ((0.16, (150, 92, 52)), (0.26, (132, 134, 137)), (0.4, (96, 98, 102))):
            g = [q[0] for q in pipes if abs(q[1] - wd) < 1e-6]
            if g:
                k = s.lines(g, wd)
                s.paint(k, color=srgb(tn), rough=0.35, metal=0.8)
                s.rise(k, wd * 0.8)
    if hat:
        o = s.rects(hat, grow=0.16, radius=0.34)
        i = s.rects(hat, radius=0.26)
        s.paint(np.clip(o - i, 0, 1), color=srgb((188, 152, 46)), rough=0.5)
        s.paint(i, mul=(0.9, 0.9, 0.92), rough=0.45)
        r = s.rects(hat, radius=0.26) - s.rects(hat, grow=-0.06, radius=0.22)
        s.paint(np.clip(r, 0, 1), color=srgb((20, 21, 24)), rough=0.8)
        s.dent(np.clip(r, 0, 1), 0.05)
        m = s.rects([(x + w_ * 0.5 - 0.35, y + h_ * 0.5 - 0.06, 0.7, 0.12) for x, y, w_, h_ in hat], radius=0.05)
        s.paint(m, color=srgb((190, 60, 40)), rough=0.4)
        s.rise(m, 0.08)
    if win:
        m = s.rects(win, radius=0.08)
        s.paint(m, color=srgb((18, 19, 22)), rough=0.35, metal=0.4)
        s.dent(m, 0.1)
        for lo, hi, c, st in ((0.0, 0.55, WARM, 1.0), (0.55, 0.8, COLD, 0.9), (0.8, 1.0, WARM, 0.25)):
            g = [q[:4] for q in glass if lo <= q[4] < hi]
            if g:
                k = s.rects(g, radius=0.05)
                s.paint(k, color=np.array(c) * 0.6, rough=0.12, metal=0.0, glow=np.array(c) * st)
    if bolts:
        m = s.discs(bolts)
        s.paint(m * 0.8, color=srgb((64, 66, 70)), rough=0.35, metal=0.7)
        s.rise(m, 0.02)
    for dark in (True, False):
        g = [q[:4] for q in words if (q[4] in ("light", "white", "beige", "sand", "mid", "steel")) == dark]
        if g:
            s.paint(s.text(g) * 0.85, color=srgb((34, 36, 40) if dark else (196, 196, 190)), rough=0.6)
    # ---- years of it
    s.stains(0.55, 30)
    s.stains(0.35, 14, color=(92, 70, 52), down=False)
    s.scratches(500)
    s.grain(0.045, 512)
    return s


def band(n=1024, metres=16.0, seed=4402):
    """a machined metal band: brushed along u, fine grooves, joints every 8 m"""
    s = Sheet(n, metres, seed, (176, 178, 180), rough=0.28, metal=0.95)
    b = wrap_noise(n, 300, s.rng, 2, aspect=(0.05, 1)) - 0.5
    s.col *= (1 + 0.22 * b)[..., None]
    s.rough = np.clip(s.rough + 0.14 * b, 0.05, 1)
    g = s.lines([[(0, y), (metres, y)] for y in np.arange(0.5, metres, 2.0)], 0.05)
    s.paint(g, color=srgb((40, 42, 46)), rough=0.6)
    s.dent(g, 0.03)
    j = s.lines([[(x, 0), (x, metres)] for x in (0.02, 8.02)], 0.06)
    s.paint(j, color=srgb((30, 32, 36)), rough=0.6)
    s.dent(j, 0.03)
    s.discs([])
    m = s.discs([(x + dx, y, 0.05) for x in (0.02, 8.02) for dx in (-0.3, 0.3) for y in np.arange(0.25, metres, 0.5)])
    s.paint(m, color=srgb((90, 92, 96)), rough=0.4)
    s.rise(m, 0.015)
    s.stains(0.3, 20)
    s.grain(0.02, 512, 0.04)
    return s


def hazard(n=512, metres=4.0, seed=4403):
    """yellow and black warning stripes, worn"""
    s = Sheet(n, metres, seed, (196, 158, 34), rough=0.55, metal=0.0)
    p = s.ppm

    def go(w):
        for k in range(-4, 8):
            x = k * 1.0 * p
            for i in range(64):                      # a slanted band from little steps: it wraps round both ways
                w.rect(x + i * 2 * p / 64.0 * (metres / 4.0), i * metres * p / 64.0, x + i * 2 * p / 64.0 * (metres / 4.0) + 0.5 * p, (i + 1) * metres * p / 64.0)
    m = s.mask(go, 2)
    s.paint(m, color=srgb((26, 27, 30)), rough=0.6)
    worn = np.clip((wrap_noise(n, 9, s.rng, 4) - 0.56) * 6, 0, 1)
    s.paint(worn * 0.8, color=srgb((104, 104, 102)), rough=0.45, metal=0.5)
    s.stains(0.5, 10, down=False)
    s.grain(0.05, 200)
    return s


def core(n=1536, metres=6.0, seed=4404):
    """one floor panel of the lifts' shafts, 6 m wide and 4 m high (the sheet's top 4 m): machined cladding in two fields,
    a cable tray and pipes down the middle, vents, hatches, rails, small lamps and stencils"""
    s = Sheet(n, metres, seed, (58, 60, 65), rough=0.5, metal=0.35)
    rng = s.rng
    P = [(0.06, 0.06, 1.74, 1.28), (0.06, 1.42, 1.74, 1.16), (0.06, 2.66, 1.74, 1.28), (4.2, 0.06, 1.74, 0.9), (4.2, 1.04, 1.74, 1.86), (4.2, 2.98, 1.74, 0.96)]
    T = ((70, 73, 78), (52, 54, 59), (84, 86, 90), (52, 54, 59), (76, 78, 83), (60, 62, 67))
    for p, t in zip(P, T):
        m = s.rects([p], radius=0.03)
        s.paint(m, color=srgb(t), rough=0.42, metal=0.45)
        s.rise(m, 0.02)
        e = np.clip(m - s.rects([p], grow=-0.025, radius=0.02), 0, 1)
        s.paint(e * 0.6, color=srgb((140, 142, 146)), rough=0.3, metal=0.7)
    s.scratches(70, (0.1, 0.5), 0.004, 0.25)
    # inner frames and bolts
    b = []
    for x, y, a, c in P:
        for i in range(5):
            for yy in (0.09, c - 0.09):
                b.append((x + 0.09 + (a - 0.18) * i / 4, y + yy, 0.016))
    m = s.discs(b)
    s.paint(m, color=srgb((150, 152, 156)), rough=0.3, metal=0.9)
    s.rise(m, 0.006)
    # the middle: a recess with a ladder tray, cables and pipes
    m = s.rects([(1.9, -0.1, 2.2, 6.2)])
    s.paint(m, color=srgb((24, 25, 28)), rough=0.7, metal=0.3)
    s.dent(m, 0.12)
    for x, w, c, r, mt in ((2.06, 0.09, (150, 152, 155), 0.28, 0.9), (2.2, 0.09, (150, 152, 155), 0.28, 0.9), (2.36, 0.14, (138, 86, 44), 0.32, 0.9), (3.86, 0.12, (126, 32, 26), 0.4, 0.2), (3.7, 0.08, (168, 130, 34), 0.42, 0.2)):
        k = s.rects([(x - w / 2, -0.1, w, 6.2)])
        s.paint(k, color=srgb(c), rough=r, metal=mt)
        s.rise(k, w)
        cl = s.rects([(x - w / 2 - 0.02, y, w + 0.04, 0.05) for y in (0.55, 1.55, 2.55, 3.55)])
        s.paint(cl, color=srgb((96, 98, 102)), rough=0.35, metal=0.85)
        s.rise(cl, 0.02)
    tray = s.rects([(2.56, -0.1, 0.04, 6.2), (3.5, -0.1, 0.04, 6.2)] + [(2.56, y, 0.98, 0.035) for y in np.arange(0.1, 4, 0.3)])
    cab = s.rects([(2.64 + 0.075 * i, -0.1, 0.055, 6.2) for i in range(11)])
    s.paint(cab, color=srgb((18, 18, 21)), rough=0.6, metal=0.0)
    s.rise(cab, 0.05)
    for i, c in ((1, (20, 70, 130)), (4, (150, 60, 20)), (8, (150, 150, 150))):
        s.paint(s.rects([(2.64 + 0.075 * i, -0.1, 0.055, 6.2)]), color=srgb(c), rough=0.55)
    s.paint(tray, color=srgb((132, 134, 138)), rough=0.35, metal=0.85)
    s.rise(tray, 0.07)
    # a vent, a hatch, a fuse box
    v = [(0.4, 1.66 + 0.07 * i, 1.06, 0.035) for i in range(10)]
    m = s.rects([(0.34, 1.6, 1.18, 0.8)], radius=0.03)
    s.paint(m, color=srgb((18, 19, 21)), rough=0.8)
    s.dent(m, 0.04)
    m = s.rects(v)
    s.paint(m, color=srgb((100, 102, 106)), rough=0.35, metal=0.8)
    s.rise(m, 0.03)
    for x, y, a, c in ((4.5, 1.3, 1.14, 1.3), (0.5, 2.96, 0.86, 0.7)):
        r = np.clip(s.rects([(x, y, a, c)], radius=0.06) - s.rects([(x, y, a, c)], grow=-0.018, radius=0.05), 0, 1)
        s.paint(r, color=srgb((14, 15, 17)), rough=0.8)
        s.dent(r, 0.02)
        h = s.rects([(x + a - 0.2, y + c / 2 - 0.09, 0.05, 0.18)], radius=0.02)
        s.paint(h, color=srgb((180, 182, 186)), rough=0.25, metal=0.95)
        s.rise(h, 0.03)
    st = [(4.5 + 0.1 * i, 2.68, 0.05, 0.1) for i in range(11)]
    s.paint(s.rects(st), color=srgb((190, 150, 36)), rough=0.5)
    s.paint(s.text([(0.16, 0.2, 0.2, "CP CORE"), (4.32, 0.22, 0.15, "SHAFT 4"), (4.56, 1.36, 0.1, "ACCESS PANEL"), (0.56, 3.0, 0.08, "400 V  ~  60 HZ"), (4.3, 3.1, 0.24, "07")]) * 0.8, color=srgb((170, 172, 176)), rough=0.5)
    # lamps
    for xs, c in (([1.62, 1.62], (0.25, 0.85, 1.0)), ([5.72], (1.0, 0.55, 0.12))):
        m = s.rects([(x, 0.3 + 2.6 * i, 0.05, 0.16) for i, x in enumerate(xs)], radius=0.015)
        s.paint(m, color=np.array(c) * 0.6, rough=0.3, metal=0.0, glow=np.array(c))
    s.stains(0.5, 26)
    s.grain(0.05, 400)
    return s


def _cracks(n, metres, rng, count, angle, spread, width, length, branch=0.5, rough=0.16, ss=2):
    """healed fractures as marble has them: broken lines that mostly run one way, fork, swell and fade. -> n x n in 0..1, wraps"""
    from PIL import Image, ImageDraw
    N = n * ss
    im = np.zeros((N, N), np.float32)
    k = N / metres
    todo = [(rng.random() * metres, rng.random() * metres, angle + rng.normal(0, spread), width * (0.35 + 1.3 * rng.random() ** 2), length * (0.5 + rng.random()), 0) for _ in range(count)]
    layer = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(layer)
    while todo:
        x, y, a, w, run, depth = todo.pop()
        step = 0.045 + 0.05 * rng.random()
        m, turn, swell, done = int(run / step), 0.0, rng.random() * 6.28, 0.0
        for q in range(m):
            t = q / max(1, m - 1)
            turn = 0.80 * turn + rng.normal(0, rough)
            if rng.random() < 0.10:                          # a sharp knee, as where a crack met a harder grain
                turn += rng.normal(0, rough * 3.5)
            aa = a + turn
            x1, y1 = x + step * math.cos(aa), y + step * math.sin(aa)
            f = math.sin(math.pi * min(1.0, 0.06 + t)) ** 0.6 * (0.55 + 0.45 * math.sin(swell + q * 0.21) * math.sin(swell * 1.7 + q * 0.077))
            ww = max(0.0, w * f) * k
            if ww > 0.05:
                v = int(255 * min(1.0, ww))
                ix, iy = math.floor(x / metres), math.floor(y / metres)
                for ox in (-1, 0, 1):
                    for oy in (-1, 0, 1):
                        p = ((x - ix * metres + ox * metres) * k, (y - iy * metres + oy * metres) * k, (x1 - ix * metres + ox * metres) * k, (y1 - iy * metres + oy * metres) * k)
                        if min(p[0], p[2]) < N + 8 and max(p[0], p[2]) > -8 and min(p[1], p[3]) < N + 8 and max(p[1], p[3]) > -8:
                            d.line(p, fill=v, width=max(1, int(round(ww))))
            if depth < 2 and rng.random() < branch * step:
                todo.append((x1, y1, aa + rng.choice((-1, 1)) * rng.uniform(0.35, 1.0), w * rng.uniform(0.25, 0.6), run * rng.uniform(0.2, 0.55) * (1 - t * 0.5), depth + 1))
            x, y = x1, y1
    im = np.asarray(layer, np.float32) / 255.0
    return im.reshape(n, ss, n, ss).mean((1, 3))


def marble(n=1024, metres=6.0, seed=4410, dark=True):
    """polished marble: black with white and gold veins, or ivory with grey and honey ones; 6 m before it comes again"""
    base, vein, gold = ((21, 21, 23), (205, 200, 192), (158, 112, 52)) if dark else ((208, 201, 188), (116, 110, 106), (178, 138, 88))
    s = Sheet(n, metres, seed, base, rough=0.15, metal=0.0)
    rng = s.rng
    cloud, fine = wrap_noise(n, 3, rng, 6, 0.55, aspect=(1, 2)), wrap_noise(n, 24, rng, 5, 0.6)
    s.col = s.col * (0.70 + 0.50 * cloud[..., None] + 0.16 * fine[..., None]) if dark else s.col * (0.84 + 0.18 * cloud[..., None] + 0.06 * fine[..., None])
    fade = np.clip(1.9 * wrap_noise(n, 5, rng, 4) - 0.35, 0.05, 1.0)          # veins come and go
    a = math.radians(-34)
    big = _cracks(n, metres, rng, 5, a, 0.16, 0.022 if dark else 0.035, 5.5, branch=0.9)
    mid = _cracks(n, metres, rng, 16, a, 0.35, 0.0075, 2.6, branch=0.7, rough=0.20)
    hair = _cracks(n, metres, rng, 120, a + 0.5, 0.9, 0.0028, 0.9, branch=0.3, rough=0.24)
    honey = _cracks(n, metres, rng, 9, a - 0.25, 0.35, 0.010, 2.8, branch=0.6, rough=0.20)
    soft = lambda m, r: blur(m, max(1, int(r / metres * n)))
    if dark:
        s.paint(np.clip(soft(big, 0.05) * 0.55, 0, 1) * fade, color=srgb((96, 92, 88)))
    else:                                                    # broad grey drifts beside the big veins
        s.paint(np.clip(soft(big, 0.16) * 2.2, 0, 1) * 0.55 * fade, color=srgb((158, 152, 146)))
        s.paint(np.clip(soft(honey, 0.10) * 1.8, 0, 1) * 0.45 * fade, color=srgb((200, 176, 138)))
    s.paint(np.clip(honey * 0.9, 0, 1) * fade, color=srgb(gold))
    s.paint(np.clip(big * 1.0, 0, 1) * np.clip(fade + 0.25, 0, 1), color=srgb(vein), rough=0.19)
    s.paint(np.clip(mid * 0.85, 0, 1) * fade, color=srgb(vein))
    s.paint(np.clip(hair * 0.6, 0, 1) * fade, color=srgb(vein))
    return s


def belt(n=1024, metres=1.6, seed=4420):
    """a moving walkway's belt: four 0.4 m pallets of ribbed aluminium, u along the way it runs (the game's moving-picture
    material carries a picture towards +u). v 0..1.30: the belt, yellow at its edges; v 1.36..1.50: the handrail"""
    s = Sheet(n, metres, seed, (74, 76, 80), rough=0.42, metal=0.85)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) * metres / n
    on = (y < 1.30).astype(float)
    groove = ((((y - 0.045) % 0.0125) < 0.0055) & (y > 0.045) & (y < 1.255)).astype(float)
    s.paint(groove * 0.9, color=srgb((26, 27, 30)), rough=0.6)
    s.dent(groove, 0.006)
    tone = np.array([1.0, 0.90, 1.06, 0.94])[(x / 0.4).astype(int) % 4]
    s.col *= (1 - on + on * tone)[..., None]
    for k in range(4):                                      # the gap between two pallets, a yellow line before it
        g = ((np.abs((x - 0.4 * k + 0.8) % 1.6 - 0.8) < 0.0035) & (y < 1.30)).astype(float)
        s.paint(g, color=srgb((8, 8, 9)), rough=0.8, metal=0.0)
        s.dent(g, 0.01)
        q = (((x - 0.4 * k) % 1.6 > 0.008) & ((x - 0.4 * k) % 1.6 < 0.022) & (y < 1.30)).astype(float)
        s.paint(q * 0.9 * (1 - 0.4 * groove), color=srgb((196, 150, 22)), rough=0.5, metal=0.1)
    edge = ((y < 0.040) | ((y > 1.260) & (y < 1.30))).astype(float)
    s.paint(edge * 0.95, color=srgb((206, 158, 22)), rough=0.5, metal=0.05)
    rest = (y >= 1.30).astype(float)
    s.paint(rest, color=srgb((16, 16, 17)), rough=0.62, metal=0.0)
    s.h *= on
    # the handrail's marks: what shows that it moves
    for k in range(2):
        t = ((np.abs((x - 0.8 * k + 0.8) % 1.6 - 0.8) < 0.014) & (y > 1.385) & (y < 1.475)).astype(float)
        s.paint(t, color=srgb((180, 184, 188)), rough=0.5)
    # two chevrons of light in the middle pallet: the way it goes
    c = s.lines([[(0.52 + 0.17 * k, 0.49), (0.68 + 0.17 * k, 0.65), (0.52 + 0.17 * k, 0.81)] for k in (0, 1)], 0.030)
    s.paint(c, color=srgb((120, 205, 235)), rough=0.3, metal=0.0, glow=srgb((70, 190, 255)))
    s.stains(0.25, 20, (54, 50, 46), False)
    s.grain(0.03, 256, 0.05)
    return s


SIGNS = ("LIFTS", "CASINO RING", "RESORT RING", "CINEMA", "GALLERIA", "SKY GARDEN", "NORTH HALL", "GRAND HOTEL", "PENTHOUSES", "NO ENTRY", "MIND YOUR STEP", "STAND RIGHT  /  WALK LEFT")


def signs(n=1024, metres=4.0, seed=4421):
    """the walkways' lit signs: twelve fields, two across and six down, each 2.0 x 0.66 m of the sheet (the last 0.04 m empty)"""
    s = Sheet(n, metres, seed, (9, 10, 12), rough=0.25, metal=0.0)
    for k, t in enumerate(SIGNS):
        x, y = 2.0 * (k % 2), 0.66 * (k // 2)
        bad, note = t == "NO ENTRY", k >= 10
        c = (255, 64, 52) if bad else (235, 240, 245) if not note else (255, 190, 60)
        h = 0.25 if len(t) < 12 else 0.185
        while True:
            m = s.text([(0, 0, h, t)])
            w = (np.nonzero(m.max(0) > 0.5)[0].max() + 1) / s.ppm
            if w < (1.34 if not note else 1.84):
                break
            h *= 0.95
        b = np.nonzero(m.max(1) > 0.5)[0]
        x0 = x + (0.46 if not note else (2.0 - w) / 2)
        m = s.text([(x0, y + 0.33 - (b.min() + b.max()) / 2 / s.ppm, h, t)])
        s.paint(m, color=srgb(c), glow=srgb(c))
        if bad:                                             # a red disc with a bar
            m = np.clip(s.discs([(x + 0.25, y + 0.33, 0.15)]) - s.rects([(x + 0.15, y + 0.30, 0.20, 0.06)]), 0, 1)
            s.paint(m, color=srgb(c), glow=srgb(c))
        elif not note:                                      # a green arrow
            g = (60, 255, 130)
            m = np.clip(s.lines([[(x + 0.25, y + 0.47), (x + 0.25, y + 0.22)], [(x + 0.14, y + 0.33), (x + 0.25, y + 0.20), (x + 0.36, y + 0.33)]], 0.055), 0, 1)
            s.paint(m, color=srgb(g), glow=srgb(g))
        s.paint(np.clip(s.rects([(x + 0.02, y + 0.02, 1.96, 0.62)], radius=0.04) - s.rects([(x + 0.035, y + 0.035, 1.93, 0.59)], radius=0.03), 0, 1), color=srgb((60, 64, 70)), glow=srgb((30, 34, 40)))
    return s


# ---------------------------------------------------------------------------------------------- the big rings' screens
# the palace's own adverts, all drawn here: name, width in metres; four rows of 11 m, then four of 5 m, each row 64 m long
ADS_BIG = [[("palace", 22), ("bars", 14), ("casino", 28)], [("sunset", 32), ("dots", 11), ("night", 21)], [("snow", 18), ("galleria", 26), ("lounge", 20)], [("hotel", 40), ("opera", 24)]]
ADS_SMALL = [[("win", 12), ("noise_pink", 8), ("welcome", 16), ("code", 10), ("arrows", 18)], [("heart", 6), ("jackpot", 14), ("blocks", 9), ("shuttle", 20), ("wave", 15)],
             [("spa", 10), ("stars", 16), ("checker", 7), ("love", 13), ("skyline", 18)], [("terrarium", 20), ("dice", 8), ("seven", 12), ("pearls", 11), ("dance", 13)]]
ADS_H = (11.0, 5.0)


def ads_fields():
    """{name: (x, y, w, h)} on the sheet, in metres from its upper left"""
    out, y = {}, 0.0
    for rows_, h in ((ADS_BIG, ADS_H[0]), (ADS_SMALL, ADS_H[1])):
        for r in rows_:
            x = 0.0
            for name, w in r:
                out[name] = (x, y, float(w), h)
                x += w
            assert x == 64.0, (r, x)
            y += h
    assert y == 64.0
    return out


_MAG, _PINK, _PUR, _VIO, _BLUE, _CYAN = (255, 24, 150), (255, 96, 196), (150, 48, 255), (70, 18, 190), (24, 84, 255), (40, 220, 255)
_YEL, _ORA, _RED, _GREEN, _WHITE, _INK = (255, 208, 36), (255, 112, 24), (255, 34, 56), (40, 235, 130), (255, 255, 255), (8, 5, 16)


def _ad_font(px, cjk=False):
    for p in (("/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",) if cjk else ()) + ("/usr/share/fonts/truetype/google-fonts/Anton-Regular.ttf", "Anton-Regular.ttf"):
        try:
            return ImageFont.truetype(p, int(px))
        except OSError:
            continue
    import glob
    for p in sorted(glob.glob("/usr/share/fonts/**/Anton-Regular.ttf", recursive=True)) + ["DejaVuSans-Bold.ttf"]:
        try:
            return ImageFont.truetype(p, int(px))
        except OSError:
            continue
    return ImageFont.load_default(int(px))


class _Ad:
    """one picture: a canvas of its own, 64 px a metre"""

    def __init__(self, w, h, rng):
        self.w, self.h, self.rng = int(w * 64), int(h * 64), rng
        self.im = Image.new("RGB", (self.w, self.h), _INK)
        self.d = ImageDraw.Draw(self.im)

    def grad(self, a, b, across=True, box=None):
        x0, y0, x1, y1 = box or (0, 0, self.w, self.h)
        n = (x1 - x0) if across else (y1 - y0)
        t = np.linspace(0, 1, max(2, n))[:, None]
        row = (np.array(a) * (1 - t) + np.array(b) * t).astype(np.uint8)
        g = np.repeat(row[None], y1 - y0, 0) if across else np.repeat(row[:, None], x1 - x0, 1)
        self.im.paste(Image.fromarray(g, "RGB"), (x0, y0))

    def text(self, t, x, y, h, fill=_WHITE, cjk=False, anchor="lm", fit=None, glow=None, to=None):
        """x, y, h in shares of the height; fit: at most this share of the width; to: no further right than this"""
        if to is not None:
            fit = (to - x) * self.h / self.w
        px = h * self.h * (1.0 if cjk else 1.18)
        f = _ad_font(px, cjk)
        if fit:
            while f.getlength(t) > fit * self.w and px > 8:
                px *= 0.96
                f = _ad_font(px, cjk)
        p = (x * self.h if anchor[0] == "l" else x * self.w, y * self.h)
        if glow:
            g = Image.new("RGB", self.im.size, (0, 0, 0))
            ImageDraw.Draw(g).text(p, t, font=f, fill=glow, anchor=anchor)
            g = g.filter(ImageFilter.GaussianBlur(self.h * 0.035))
            self.im = ImageChops.add(self.im, g)
            self.d = ImageDraw.Draw(self.im)
        self.d.text(p, t, font=f, fill=fill, anchor=anchor)
        return f.getlength(t) / self.h

    def poly(self, pts, fill):
        self.d.polygon([(x * self.h, y * self.h) for x, y in pts], fill=fill)

    def line(self, pts, fill, w=0.02):
        self.d.line([(x * self.h, y * self.h) for x, y in pts], fill=fill, width=max(1, int(w * self.h)), joint="curve")

    def disc(self, x, y, r, fill=None, outline=None, w=0.02):
        q = [(x - r) * self.h, (y - r) * self.h, (x + r) * self.h, (y + r) * self.h]
        self.d.ellipse(q, fill=fill, outline=outline, width=max(1, int(w * self.h)))

    def gem(self, x, y, s, tones=(_WHITE, (210, 235, 255), (150, 200, 255), (255, 200, 240))):
        """a cut crystal"""
        a, b, c, d, e = (-0.5, -0.12), (-0.28, -0.42), (0.28, -0.42), (0.5, -0.12), (0, 0.5)
        m, n = (-0.17, -0.12), (0.17, -0.12)
        for k, f in enumerate(((a, b, m), (b, (0, -0.42), m), ((0, -0.42), m, n), ((0, -0.42), c, n), (c, d, n), (a, m, e), (m, n, e), (n, d, e))):
            self.poly([(x + p[0] * s, y + p[1] * s) for p in f], tones[(k * 3) % len(tones)])


def _lerp(a, b, t):
    return tuple(int(p * (1 - t) + q * t) for p, q in zip(a, b))


def _draw_ad(name, w, h, rng):
    """one advert -> its picture"""
    A, r = _Ad(w, h, rng), w / h
    if name == "palace":
        A.grad(_MAG, _VIO)
        for _ in range(26):                                 # facets
            x, y, s = rng.uniform(-0.2, r + 0.2), rng.uniform(-0.2, 1.2), rng.uniform(0.2, 0.7)
            q = [(x + s * math.cos(t), y + s * math.sin(t)) for t in np.sort(rng.uniform(0, 6.28, 3))]
            A.poly(q, _lerp(_lerp(_MAG, _VIO, min(1, max(0, x / r))), _WHITE if rng.random() < 0.5 else _INK, rng.uniform(0.06, 0.28)))
        A.gem(0.42, 0.5, 0.72)
        A.text("CRYSTAL", 0.86, 0.31, 0.36, to=r - 0.10)
        A.text("PALACE", 0.86, 0.71, 0.36, to=r - 0.10)
    elif name == "bars":
        k = 22
        for i in range(k):
            v = 0.18 + 0.78 * abs(math.sin(i * 0.55) * 0.6 + math.sin(i * 1.7 + 1) * 0.4)
            for j in range(18):
                if (j + 1) / 18 <= v:
                    x0, y1 = i * r / k, 1 - j / 18
                    A.d.rectangle([(x0 + 0.008) * A.h, (y1 - 0.045) * A.h, (x0 + r / k - 0.008) * A.h, (y1 - 0.006) * A.h], fill=_lerp(_CYAN, _MAG, j / 15 if j < 15 else 1))
    elif name == "casino":
        A.grad(_YEL, _ORA)
        for i in range(-2, 24):                             # rays
            A.poly([(r * 0.5, 0.5), (r * 0.5 + 4 * math.cos(i * 0.262), 0.5 + 4 * math.sin(i * 0.262)), (r * 0.5 + 4 * math.cos(i * 0.262 + 0.131), 0.5 + 4 * math.sin(i * 0.262 + 0.131))], (255, 160, 30))
        A.text("カジノ", 0.10, 0.46, 0.42, _INK, cjk=True, to=1.22)
        A.text("CASINO", 1.32, 0.33, 0.36, _RED, to=r - 0.46)
        A.text("RING", 1.32, 0.73, 0.36, _INK, to=r - 0.46)
        for i, c in enumerate((_RED, _INK)):                # a heart and a spade, on top of each other
            x, y, s = r - 0.30, 0.28 + 0.44 * i, 0.15
            f = 1 if i == 0 else -1
            A.disc(x - s * 0.5, y - f * s * 0.2, s * 0.55, c)
            A.disc(x + s * 0.5, y - f * s * 0.2, s * 0.55, c)
            A.poly([(x - s * 0.98, y + f * s * 0.05), (x + s * 0.98, y + f * s * 0.05), (x, y + f * s * 1.25)], c)
            if i:
                A.poly([(x - s * 0.3, y + s * 1.2), (x + s * 0.3, y + s * 1.2), (x, y)], c)
    elif name == "sunset":
        A.grad((44, 6, 96), (200, 20, 130), across=False, box=(0, 0, A.w, int(A.h * 0.62)))
        for i in range(24):
            t = i / 23
            y0, y1 = 0.10 + 0.56 * t, 0.10 + 0.56 * (t + 1 / 24)
            if t > 0.45 and i % 3 == 0:
                continue
            hw = math.sqrt(max(0, 0.34 ** 2 - (y0 - 0.46) ** 2))
            A.d.rectangle([(r * 0.5 - hw) * A.h, y0 * A.h, (r * 0.5 + hw) * A.h, y1 * A.h], fill=_lerp(_YEL, _MAG, min(1, t * 1.2)))
        A.d.rectangle([0, 0.62 * A.h, A.w, A.h], fill=(18, 2, 50))
        for i in range(8):
            y = 0.62 + 0.38 * (i / 8) ** 1.8
            A.line([(0, y), (r, y)], _CYAN, 0.006 + 0.008 * i / 8)
        for i in range(-16, 17):
            A.line([(r * 0.5 + i * 0.09, 0.62), (r * 0.5 + i * 0.42, 1.0)], _CYAN, 0.007)
    elif name == "dots":
        A.grad((10, 26, 150), _BLUE, across=False)
        for i in range(14):
            for j in range(14):
                q = 0.5 + 0.5 * math.sin(i * 0.5 + j * 0.32)
                A.disc((i + 0.5) / 14, (j + 0.5) / 14, 0.005 + 0.030 * q, _lerp(_CYAN, _WHITE, q * 0.6))
    elif name == "night":
        A.grad((26, 4, 44), (8, 4, 30))
        A.text("NIGHT", 0.5, 0.33, 0.46, (255, 190, 235), anchor="mm", fit=0.86, glow=_MAG)
        A.text("NEVER ENDS", 0.5, 0.76, 0.26, (200, 240, 255), anchor="mm", fit=0.86, glow=_BLUE)
    elif name == "snow":
        A.grad((12, 70, 190), (120, 225, 255), across=False)
        for k, (c, b) in enumerate((((70, 150, 235), 0.42), ((190, 235, 255), 0.58), (_WHITE, 0.78))):
            pts, x = [(0, 1)], 0.0
            while x < r + 0.2:
                pts.append((x, b + rng.uniform(-0.16, 0.10)))
                x += rng.uniform(0.10, 0.22)
            A.poly(pts + [(r + 0.3, 1)], c)
        for _ in range(70):
            A.disc(rng.uniform(0, r), rng.uniform(0, 0.8), rng.uniform(0.004, 0.012), _WHITE)
        A.text("SNOW REALM", 0.5, 0.25, 0.28, anchor="mm", fit=0.84)
    elif name == "galleria":
        A.d.rectangle([0, 0, A.w, A.h], fill=_YEL)
        for i in range(-3, 10):
            A.poly([(i * 0.34, 0), (i * 0.34 + 0.17, 0), (i * 0.34 - 0.33, 1), (i * 0.34 - 0.5, 1)], (255, 176, 0))
        A.text("24H", 0.12, 0.5, 0.60, _INK, to=1.06)
        A.text("GALLERIA", 1.20, 0.37, 0.32, _INK, to=r - 0.10)
        A.text("OPEN ALL ORBIT", 1.20, 0.72, 0.18, (190, 20, 40), to=r - 0.10)
    elif name == "lounge":
        A.grad(_VIO, _MAG, across=False)
        x = 0.42
        A.line([(x - 0.24, 0.20), (x + 0.24, 0.20), (x, 0.52), (x - 0.24, 0.20)], (255, 220, 245), 0.022)
        A.poly([(x - 0.17, 0.29), (x + 0.17, 0.29), (x, 0.51)], _CYAN)
        A.line([(x, 0.52), (x, 0.82)], (255, 220, 245), 0.022)
        A.line([(x - 0.13, 0.82), (x + 0.13, 0.82)], (255, 220, 245), 0.026)
        A.line([(x - 0.05, 0.40), (x + 0.22, 0.08)], _YEL, 0.014)
        A.disc(x - 0.04, 0.36, 0.045, _RED)
        A.text("SKY", 0.86, 0.35, 0.40)
        A.text("LOUNGE", 0.86, 0.73, 0.28, (200, 240, 255))
    elif name == "hotel":
        A.grad((60, 12, 20), (150, 40, 10))
        for i in range(36):                                 # a fan of gold
            a0 = math.pi * i / 36
            A.poly([(0.9, 1.0), (0.9 - 3 * math.cos(a0), 1.0 - 3 * math.sin(a0)), (0.9 - 3 * math.cos(a0 + 0.043), 1.0 - 3 * math.sin(a0 + 0.043))], (230, 120, 24))
        for q, c in ((0.62, _YEL), (0.44, (120, 30, 14)), (0.36, (255, 170, 60)), (0.20, (120, 30, 14))):
            A.disc(0.9, 1.0, q, c)
        A.d.rectangle([1.62 * A.h, 0, A.w, A.h], fill=(70, 14, 18))
        A.text("GRAND HOTEL", 1.76, 0.37, 0.38, (255, 226, 150), to=r - 0.14)
        A.text("500 ROOMS, ONE EARTH", 1.76, 0.75, 0.19, (255, 180, 90), to=r - 0.14)
    elif name == "opera":
        for i in range(0, A.w, 4):                          # a curtain
            q = 0.5 + 0.5 * math.sin(i / A.h * 34) * math.cos(i / A.h * 5)
            A.d.rectangle([i, 0, i + 4, A.h], fill=_lerp((96, 0, 18), (236, 22, 52), q))
        A.text("HOLO", 0.5, 0.33, 0.40, (255, 222, 130), anchor="mm", glow=(120, 60, 0))
        A.text("OPERA", 0.5, 0.74, 0.34, (255, 222, 130), anchor="mm", glow=(120, 60, 0))
    elif name == "win":
        A.grad(_RED, _MAG)
        A.text("WIN WIN WIN", 0.5, 0.5, 0.66, _YEL, anchor="mm", fit=0.90)
    elif name == "noise_pink":
        for i in range(16):
            for j in range(10):
                A.d.rectangle([i * A.w / 16, j * A.h / 10, (i + 1) * A.w / 16, (j + 1) * A.h / 10], fill=_lerp(_VIO, _PINK, float(rng.random()) ** 0.8))
    elif name == "welcome":
        A.grad((120, 24, 220), _MAG)
        A.text("水晶宮へようこそ", 0.5, 0.48, 0.52, cjk=True, anchor="mm", fit=0.92)
    elif name == "code":
        x = 0.06
        while x < r - 0.06:
            a = rng.uniform(0.012, 0.06)
            A.d.rectangle([x * A.h, 0.14 * A.h, (x + a) * A.h, 0.86 * A.h], fill=_CYAN if rng.random() < 0.8 else _WHITE)
            x += a + rng.uniform(0.014, 0.05)
    elif name == "arrows":
        A.grad((60, 20, 0), _ORA)
        for i in range(12):
            x = i * 0.32 - 0.1
            A.poly([(x, 0.1), (x + 0.12, 0.1), (x + 0.36, 0.5), (x + 0.12, 0.9), (x, 0.9), (x + 0.24, 0.5)], _lerp(_ORA, _YEL, i / 11))
    elif name == "heart":
        A.grad((70, 0, 40), (30, 0, 30), across=False)
        x, s = r / 2, 0.32
        A.disc(x - s * 0.5, 0.40, s * 0.56, _MAG)
        A.disc(x + s * 0.5, 0.40, s * 0.56, _MAG)
        A.poly([(x - s * 1.0, 0.50), (x + s * 1.0, 0.50), (x, 0.88)], _MAG)
    elif name == "jackpot":
        A.grad(_INK, (40, 0, 60))
        for i in range(30):                                 # bulbs round it
            for y in (0.07, 0.93):
                A.disc((i + 0.5) * r / 30, y, 0.03, _YEL if i % 2 else _ORA)
        A.text("JACKPOT", 0.5, 0.5, 0.58, _YEL, anchor="mm", fit=0.88, glow=_ORA)
    elif name == "blocks":
        C = (_MAG, _YEL, _CYAN, _PUR, _ORA, _WHITE, _BLUE, _PINK)
        x = 0.0
        while x < r:
            a = rng.uniform(0.12, 0.42)
            y = 0.0
            while y < 1:
                b = rng.choice((0.25, 0.5, 1.0))
                A.d.rectangle([x * A.h, y * A.h, (x + a) * A.h, (y + b) * A.h], fill=C[int(rng.integers(len(C)))])
                y += b
            x += a
    elif name == "shuttle":
        A.d.rectangle([0, 0, A.w, A.h], fill=(4, 10, 26))
        A.poly([(0.14, 0.62), (0.52, 0.40), (0.86, 0.34), (0.66, 0.50), (0.60, 0.72), (0.46, 0.58)], _CYAN)
        A.text("NEXT SHUTTLE", 1.06, 0.30, 0.30, (190, 230, 255))
        A.text("DOCK 1   BOARDING", 1.06, 0.70, 0.30, _YEL)
    elif name == "wave":
        A.grad((0, 30, 50), (0, 60, 90))
        for k in range(5):
            A.line([(x, 0.5 + 0.36 * math.sin(x * 4.2 + k * 0.5) * math.cos(x * 1.3 + k * 0.2)) for x in np.linspace(0, r, 160)], _lerp(_CYAN, _GREEN, k / 4), 0.022)
    elif name == "spa":
        A.grad((0, 120, 130), (90, 240, 210), across=False)
        A.text("SPA", 0.5, 0.5, 0.74, anchor="mm")
    elif name == "stars":
        A.grad((10, 14, 80), (70, 20, 140))
        for _ in range(60):
            A.disc(rng.uniform(0, r), rng.uniform(0, 1), rng.uniform(0.006, 0.02), _WHITE)
        A.text("星空レストラン", 0.5, 0.48, 0.50, (255, 240, 190), cjk=True, anchor="mm", fit=0.90)
    elif name == "checker":
        for i in range(7):
            for j in range(5):
                A.d.rectangle([i * A.w / 7, j * A.h / 5, (i + 1) * A.w / 7, (j + 1) * A.h / 5], fill=_PUR if (i + j) % 2 else (30, 6, 70))
    elif name == "love":
        A.grad(_PINK, _ORA)
        A.text("LOVE IN ORBIT", 0.5, 0.5, 0.52, anchor="mm", fit=0.90)
    elif name == "skyline":
        A.grad((20, 0, 60), (190, 20, 120), across=False)
        x = 0.0
        while x < r:
            a, b = rng.uniform(0.08, 0.26), rng.uniform(0.25, 0.80)
            A.d.rectangle([x * A.h, (1 - b) * A.h, (x + a) * A.h, A.h], fill=(12, 4, 34))
            for wx in np.arange(x + 0.02, x + a - 0.02, 0.035):
                for wy in np.arange(1 - b + 0.04, 0.96, 0.06):
                    if rng.random() < 0.45:
                        A.d.rectangle([wx * A.h, wy * A.h, (wx + 0.018) * A.h, (wy + 0.03) * A.h], fill=_YEL if rng.random() < 0.7 else _CYAN)
            x += a + 0.01
    elif name == "terrarium":
        A.grad((0, 46, 24), (10, 120, 60))
        for i in range(34):
            x, y, s, t = rng.uniform(0, r), rng.uniform(0.1, 1.1), rng.uniform(0.18, 0.5), rng.uniform(-2.6, -0.5)
            c, n = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
            A.poly([(x, y), (x + c[0] * s * 0.5 + n[0] * s * 0.13, y + c[1] * s * 0.5 + n[1] * s * 0.13), (x + c[0] * s, y + c[1] * s), (x + c[0] * s * 0.5 - n[0] * s * 0.13, y + c[1] * s * 0.5 - n[1] * s * 0.13)],
                   _lerp((8, 110, 50), _GREEN, float(rng.random())))
        A.text("TERRARIUM", 0.5, 0.5, 0.50, anchor="mm", fit=0.86)
    elif name == "dice":
        A.grad((90, 0, 30), (160, 0, 60))
        for x, n in ((0.42, 5), (1.14, 6)):
            A.d.rounded_rectangle([(x - 0.27) * A.h, 0.23 * A.h, (x + 0.27) * A.h, 0.77 * A.h], int(0.08 * A.h), fill=_WHITE)
            for px, py in {5: ((-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)), 6: ((-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1))}[n]:
                A.disc(x + px * 0.14, 0.5 + py * 0.14, 0.045, _RED)
    elif name == "seven":
        A.grad(_INK, (60, 0, 0), across=False)
        A.text("777", 0.5, 0.5, 0.78, _RED, anchor="mm", glow=_ORA)
    elif name == "pearls":
        for i in range(22):
            for j in range(10):
                A.disc((i + 0.5) * r / 22, (j + 0.5) / 10, 0.036, _lerp(_MAG, _CYAN, (i / 21 + j / 9) / 2))
    elif name == "dance":
        A.grad(_BLUE, _PUR)
        for i in range(9):
            A.disc(r / 2, 0.5, 1.4 - i * 0.15, None, _lerp(_PUR, _PINK, i / 8), 0.02)
        A.text("DANCE", 0.5, 0.5, 0.62, anchor="mm")
    else:
        raise KeyError(name)
    return A.im


def ads(n=1024, metres=64.0, seed=4430):
    """the bright bands round the two big rings (m_ads.py): thirty-one adverts of the palace's own, as lit screens: LED modules
    of a metre with their seams, scan lines, a few dead pixels' worth of dirt"""
    s = Sheet(n, metres, seed, (14, 14, 16), rough=0.30, metal=0.0)
    im = Image.new("RGB", (n, n))
    for name, (x, y, w, h) in ads_fields().items():
        a = _draw_ad(name, w, h, np.random.default_rng([seed, sum(map(ord, name))]))
        im.paste(a.resize((int(w * s.ppm), int(h * s.ppm)), Image.LANCZOS), (int(x * s.ppm), int(y * s.ppm)))
    g = srgb_image(np.asarray(im, np.float64))
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / s.ppm
    g *= (0.88 + 0.12 * ((y * s.ppm).astype(int) % 2))[..., None]                     # scan lines
    seam = ((x % 1.0 < 1.1 / s.ppm) | (y % 1.0 < 1.1 / s.ppm)).astype(float)          # the modules' seams
    g *= (1 - 0.55 * seam)[..., None]
    mod = np.random.default_rng(seed).uniform(0.86, 1.0, (64, 64))                    # no two modules quite as bright
    g *= mod[y.astype(int) % 64, x.astype(int) % 64][..., None]
    s.glow = g
    s.paint(seam * 0.8, color=srgb((4, 4, 5)), rough=0.6)
    return s


def srgb_image(a):
    """0..255 picture -> light"""
    a = a / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


SHEETS = {"cp_belt": (belt, {}), "cp_walkway_signs": (signs, {}), "cp_marble_dark": (marble, {}), "cp_marble_light": (marble, {"dark": False, "seed": 4411}), "cp_core_panel": (core, {}), "cp_hull_plating": (plating, {}), "cp_hull_band": (band, {}), "cp_hazard": (hazard, {}),
          "cp_ads": (ads, {})}


def draw(out, size=None, keys=None):
    """every sheet's pictures into `out`; data/r44_sheets.json gets their names in the editor's library (made from what is
    in them): {sheet: {"d": "<sha256>.png", ...}}"""
    import json
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from ncwe_package import sha_name
    os.makedirs(out, exist_ok=True)
    names = {}
    for key, (fn, kw) in SHEETS.items():
        if keys and key not in keys:
            continue
        s = fn(**({"n": size} if size and key == "cp_hull_plating" else {}), **kw)
        if key == "cp_core_panel":                          # 6 x 4 m: the top 1024 of 1536 rows, 1024 across
            s.crop = (1024, 1024)
        files = s.save(os.path.join(out, key), small=1 if key == "cp_ads" else 2)
        names[key] = {k: sha_name(v) for k, v in files.items()}
        print(key, s.n, "px", s.m, "m", {k: os.path.getsize(v) for k, v in files.items()})
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "r44_sheets.json")
    old = json.load(open(f)) if os.path.exists(f) else {}
    json.dump({**old, **names}, open(f, "w"), indent=1)


if __name__ == "__main__":
    draw(sys.argv[1], int(sys.argv[sys.argv.index("--size") + 1]) if "--size" in sys.argv else None)
