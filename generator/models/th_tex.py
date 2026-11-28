"""th_tex (r30): the Holo Opera House's painted textures (PIL, deterministic): red damask, cream-and-gold ornament,
the auditorium's painted ceiling, stage planks, marble, stone, rustication, a starfield for the cyclorama, carpet,
the foyer's coffered ceiling. Each returns PNG bytes (cached).
"""
import io
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter


def _png(img):
    b = io.BytesIO()
    img.save(b, "PNG", optimize=True)
    return b.getvalue()


def _lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


@lru_cache(None)
def damask():
    """Red silk damask: a symmetric flower-and-scroll motif, darker on the red, tile 256 (2.4 m on the wall)."""
    W = 256
    base, dark, light = (118, 10, 20), (84, 5, 12), (140, 18, 30)
    img = Image.new("RGB", (W, W), base)
    d = ImageDraw.Draw(img)
    for cx, cy in ((W // 2, W // 2), (0, 0), (W, 0), (0, W), (W, W)):
        # a lozenge of scrolls
        for k in range(8):
            a = math.pi * k / 4.0
            x = cx + 46 * math.cos(a)
            y = cy + 62 * math.sin(a)
            d.ellipse([x - 14, y - 9, x + 14, y + 9], fill=dark)
        d.ellipse([cx - 24, cy - 30, cx + 24, cy + 30], fill=dark)
        d.ellipse([cx - 14, cy - 19, cx + 14, cy + 19], fill=light)
        d.polygon([(cx, cy - 40), (cx + 9, cy), (cx, cy + 40), (cx - 9, cy)], fill=base)
        for sg in (-1, 1):
            d.arc([cx + sg * 30 - 22, cy - 70, cx + sg * 30 + 22, cy - 26], 0, 360, fill=dark, width=5)
            d.arc([cx + sg * 30 - 22, cy + 26, cx + sg * 30 + 22, cy + 70], 0, 360, fill=dark, width=5)
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    return _png(img)


@lru_cache(None)
def ornament(kind="parapet"):
    """Cream panel with gilded relief: a cartouche in the middle and acanthus scrolls either side (tile 512 x 128 for
    a 4 m length of a balcony's front; 'fascia': a running wave scroll)."""
    W, H = 512, 128
    cream, shade, gold, gold_d = (232, 220, 196), (205, 190, 160), (214, 168, 74), (160, 116, 40)
    img = Image.new("RGB", (W, H), cream)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 9], fill=gold)
    d.rectangle([0, H - 10, W, H], fill=gold)
    d.rectangle([0, 10, W, 13], fill=gold_d)
    d.rectangle([0, H - 14, W, H - 11], fill=gold_d)
    if kind == "parapet":
        # a sunk panel with a gold frame, a cartouche in the middle, scrolls either side
        d.rectangle([14, 22, W - 14, H - 22], outline=gold, width=4)
        d.rectangle([20, 28, W - 20, H - 28], fill=shade)
        cx, cy = W // 2, H // 2
        d.ellipse([cx - 34, cy - 26, cx + 34, cy + 26], fill=gold)
        d.ellipse([cx - 24, cy - 17, cx + 24, cy + 17], fill=(150, 20, 28))
        d.ellipse([cx - 20, cy - 13, cx + 20, cy + 13], outline=gold_d, width=2)
        for sg in (-1, 1):
            for k in range(4):
                x0 = cx + sg * (52 + 46 * k)
                d.arc([x0 - 22, cy - 20, x0 + 22, cy + 20], 200 if sg > 0 else -20, 520 if sg > 0 else 300, fill=gold, width=6)
                d.ellipse([x0 - 5, cy - 5, x0 + 5, cy + 5], fill=gold)
            d.line([(cx + sg * 36, cy), (cx + sg * 230, cy)], fill=gold_d, width=2)
    else:
        # the fascia: a running wave scroll between beads
        for k in range(0, W, 64):
            d.arc([k, 30, k + 64, 98], 180, 360, fill=gold, width=7)
            d.arc([k + 32, 30, k + 96, 98], 0, 180, fill=gold, width=7)
            d.ellipse([k + 26, 58, k + 38, 70], fill=gold)
        for k in range(8, W, 16):
            d.ellipse([k - 3, 16, k + 3, 22], fill=gold)
            d.ellipse([k - 3, H - 22, k + 3, H - 16], fill=gold)
    img = img.filter(ImageFilter.GaussianBlur(0.7))
    return _png(img)


@lru_cache(None)
def ceiling_paint():
    """The auditorium's painted ceiling seen from below, planar over x, y in -42 .. 42 (1024 px): a night sky deepening
    to the crown, soft clouds round the rim, gold stars, the zodiac ring at half radius, gilded bands at the oculus and
    the rim; outside the round, gold."""
    N = 1024
    img = Image.new("RGB", (N, N), (196, 150, 64))
    px = img.load()
    rnd = random.Random(30)
    R = N / 2.0
    for j in range(N):
        for i in range(N):
            x, y = (i + 0.5 - R) / R, (j + 0.5 - R) / R
            d = math.hypot(x, y)
            if d > 1.0:
                continue
            t = d
            col = _lerp((14, 22, 64), (52, 70, 128), t ** 1.6)
            # clouds near the rim
            c = 0.5 + 0.5 * math.sin(9 * math.atan2(y, x) + 7 * d) * math.cos(5 * math.atan2(y, x) - 11 * d)
            if t > 0.62:
                w = min(1.0, (t - 0.62) / 0.3) * max(0.0, c - 0.35) * 1.3
                col = _lerp(col, (226, 196, 170), min(1.0, w))
            px[i, j] = col
    d = ImageDraw.Draw(img)
    gold, gold_d = (222, 176, 82), (150, 108, 36)
    for rr, w in ((1.0, 22), (0.985, 4), (0.56, 10), (0.52, 4), (0.13, 18), (0.155, 4)):
        r = rr * R
        d.ellipse([R - r, R - r, R + r, R + r], outline=gold if w > 5 else gold_d, width=w)
    # twelve signs round the zodiac ring: gold medallions
    for k in range(12):
        a = 2 * math.pi * k / 12.0
        x, y = R + 0.54 * R * math.cos(a), R + 0.54 * R * math.sin(a)
        d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=gold)
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=(30, 40, 96))
        d.regular_polygon((x, y, 11), 5, rotation=k * 30, fill=gold)
    # stars
    for _ in range(420):
        a = rnd.uniform(0, 2 * math.pi)
        rr = math.sqrt(rnd.uniform(0.02, 0.9)) * R
        x, y = R + rr * math.cos(a), R + rr * math.sin(a)
        s = rnd.choice((2, 2, 3, 4))
        d.regular_polygon((x, y, s), 4, rotation=45, fill=(255, 226, 150))
    # radial gilded ribs' shadows (the real ribs are geometry)
    img = img.filter(ImageFilter.GaussianBlur(0.8))
    return _png(img)


@lru_cache(None)
def planks():
    """Stage boards: dark oiled planks, 6 across a 2 m tile, staggered joints."""
    W = 256
    img = Image.new("RGB", (W, W), (58, 36, 22))
    d = ImageDraw.Draw(img)
    rnd = random.Random(31)
    pw = W // 6
    for k in range(6):
        x0 = k * pw
        off = rnd.randint(0, W)
        tone = rnd.randint(-8, 8)
        d.rectangle([x0, 0, x0 + pw - 2, W], fill=(62 + tone, 39 + tone // 2, 23 + tone // 3))
        for g in range(14):
            yy = rnd.randint(0, W)
            d.line([(x0 + 3, yy), (x0 + pw - 5, yy + rnd.randint(-3, 3))], fill=(50 + tone, 31, 18), width=1)
        d.line([(x0, (off) % W), (x0 + pw - 2, off % W)], fill=(30, 18, 10), width=2)
        d.line([(x0 + pw - 2, 0), (x0 + pw - 2, W)], fill=(28, 16, 9), width=2)
    return _png(img.filter(ImageFilter.GaussianBlur(0.5)))


@lru_cache(None)
def marble_checker():
    """The foyer's floor: cream and black-green marble squares (two each way: a 2 m tile), fine veins."""
    W = 256
    img = Image.new("RGB", (W, W), (230, 222, 205))
    d = ImageDraw.Draw(img)
    rnd = random.Random(32)
    h = W // 2
    for (i, j) in ((0, 0), (1, 1)):
        d.rectangle([i * h, j * h, i * h + h, j * h + h], fill=(24, 40, 34))
    for _ in range(14):
        x, y = rnd.uniform(0, W), rnd.uniform(0, W)
        a = rnd.uniform(0, math.pi)
        pts = []
        for _k in range(24):
            a += rnd.uniform(-0.25, 0.25)
            x += 4.0 * math.cos(a)
            y += 4.0 * math.sin(a)
            pts.append((x, y))
        dark = (int(pts[0][0]) // h + int(pts[0][1]) // h) % 2 == 0
        d.line(pts, fill=(78, 98, 88) if dark else (204, 192, 172), width=1)
    for k in (0, h, W - 1):
        d.line([(k, 0), (k, W)], fill=(196, 160, 90), width=2)
        d.line([(0, k), (W, k)], fill=(196, 160, 90), width=2)
    return _png(img.filter(ImageFilter.GaussianBlur(0.4)))


@lru_cache(None)
def stone(kind="ashlar"):
    """Cream ashlar (blocks 1.2 x 0.6 m on a 2.4 m tile) or rustication (deep joints, the podium)."""
    W, H = 256, 256
    base = (222, 212, 188) if kind == "ashlar" else (196, 186, 162)
    img = Image.new("RGB", (W, H), base)
    d = ImageDraw.Draw(img)
    rnd = random.Random(33 if kind == "ashlar" else 34)
    rows = 4 if kind == "ashlar" else 3
    bh = H // rows
    for r in range(rows):
        y0 = r * bh
        off = (r % 2) * (W // 4)
        for c in range(-1, 3):
            x0 = off + c * (W // 2)
            t = rnd.randint(-7, 7)
            d.rectangle([x0 + 2, y0 + 2, x0 + W // 2 - 3, y0 + bh - 3], fill=(base[0] + t, base[1] + t, base[2] + t))
        jw = 3 if kind == "ashlar" else 9
        d.rectangle([0, y0, W, y0 + jw], fill=(150, 140, 120) if kind == "ashlar" else (110, 100, 84))
        for c in range(-1, 3):
            x0 = off + c * (W // 2)
            d.rectangle([x0, y0, x0 + jw, y0 + bh], fill=(150, 140, 120) if kind == "ashlar" else (110, 100, 84))
    return _png(img.filter(ImageFilter.GaussianBlur(0.6)))


@lru_cache(None)
def starfield():
    """The cyclorama: deep space -- a blue-violet nebula, a band of stars (2048 x 1024 over 68 x 50 m)."""
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (4, 6, 18))
    px = img.load()
    for j in range(H):
        for i in range(W):
            x, y = i / W, j / H
            n = 0.5 + 0.5 * math.sin(7 * x + 3 * math.sin(5 * y)) * math.cos(6 * y - 2 * x)
            band = math.exp(-((y - 0.45 - 0.15 * math.sin(4 * x)) ** 2) / 0.03)
            v = n * band
            px[i, j] = (int(10 + 60 * v), int(8 + 30 * v), int(28 + 110 * v))
    d = ImageDraw.Draw(img)
    rnd = random.Random(35)
    for _ in range(1600):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        b = rnd.choice((150, 190, 230, 255))
        s = rnd.choice((0.6, 0.8, 1.0, 1.4))
        d.ellipse([x - s, y - s, x + s, y + s], fill=(b, b, min(255, b + 20)))
    return _png(img)


@lru_cache(None)
def carpet():
    """Red carpet with a small gold diamond (tile 128 for 1 m)."""
    W = 128
    img = Image.new("RGB", (W, W), (112, 10, 18))
    d = ImageDraw.Draw(img)
    for (cx, cy) in ((0, 0), (W, 0), (0, W), (W, W), (W // 2, W // 2)):
        d.polygon([(cx, cy - 10), (cx + 10, cy), (cx, cy + 10), (cx - 10, cy)], fill=(170, 120, 50))
        d.polygon([(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)], fill=(96, 8, 14))
    return _png(img.filter(ImageFilter.GaussianBlur(0.6)))


@lru_cache(None)
def coffers():
    """The foyer's coffered ceiling: deep cream coffers with gilded rims and a painted rosette (tile 256 for 4 m)."""
    W = 256
    img = Image.new("RGB", (W, W), (214, 200, 170))
    d = ImageDraw.Draw(img)
    d.rectangle([18, 18, W - 18, W - 18], fill=(176, 160, 128))
    d.rectangle([30, 30, W - 30, W - 30], fill=(60, 70, 120))
    d.rectangle([18, 18, W - 18, W - 18], outline=(214, 168, 74), width=6)
    d.rectangle([30, 30, W - 30, W - 30], outline=(214, 168, 74), width=3)
    c = W // 2
    for k in range(8):
        a = math.pi * k / 4
        d.ellipse([c + 34 * math.cos(a) - 14, c + 34 * math.sin(a) - 14, c + 34 * math.cos(a) + 14, c + 34 * math.sin(a) + 14],
                  fill=(214, 168, 74))
    d.ellipse([c - 22, c - 22, c + 22, c + 22], fill=(214, 168, 74))
    d.ellipse([c - 12, c - 12, c + 12, c + 12], fill=(150, 20, 28))
    return _png(img.filter(ImageFilter.GaussianBlur(0.6)))


@lru_cache(None)
def wood_panel():
    """Dark polished wood with raised panels and a gold line (the stage's front, the doors)."""
    W, H = 256, 128
    img = Image.new("RGB", (W, H), (46, 24, 14))
    d = ImageDraw.Draw(img)
    for k in range(2):
        x0 = 10 + k * 128
        d.rectangle([x0, 12, x0 + 108, H - 12], fill=(62, 34, 20))
        d.rectangle([x0, 12, x0 + 108, H - 12], outline=(196, 150, 64), width=2)
        d.rectangle([x0 + 10, 22, x0 + 98, H - 22], outline=(36, 18, 10), width=3)
    return _png(img.filter(ImageFilter.GaussianBlur(0.6)))


ALL = {"damask": damask, "ornament_parapet": lambda: ornament("parapet"), "ornament_fascia": lambda: ornament("fascia"),
       "ceiling": ceiling_paint, "planks": planks, "marble": marble_checker, "ashlar": lambda: stone("ashlar"),
       "rustic": lambda: stone("rustic"), "starfield": starfield, "carpet": carpet, "coffers": coffers,
       "wood_panel": wood_panel}

if __name__ == "__main__":
    import os
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for k, f in ALL.items():
        data = f()
        with open(os.path.join(out, k + ".png"), "wb") as fh:
            fh.write(data)
        print(k, len(data))
