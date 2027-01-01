"""surfkit (r44): seamless surface textures for the palace's own models, drawn from nothing but numbers and a seed.

Until r44 the custom models wore flat colours (one RGB, one roughness, one metalness a part). A Sheet holds the maps the
game's metal_base material reads -- base colour, roughness, metalness, a normal map made from a height map in metres, a
glow map -- and every mark drawn on it (plates, seams, bolts, louvres, hatches, stains, scratches, stencils, windows)
touches all of them at once, the way a real surface is one thing and not five pictures.
Everything wraps round at the borders: a sheet tiles in both directions. Deterministic (a seed per sheet).
"""
import io
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def srgb(c):
    """sRGB 0..255 -> linear 0..1"""
    c = np.asarray(c, np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(a):
    a = np.clip(a, 0.0, 1.0)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(a, 1 / 2.4) - 0.055)


def wrap_noise(n, cells, rng, octaves=4, gain=0.5, aspect=(1, 1)):
    """tiling value noise n x n in 0..1, `cells` lattice cells across at the first octave"""
    out = np.zeros((n, n))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        cy, cx = max(1, int(cells * aspect[1] * 2 ** o)), max(1, int(cells * aspect[0] * 2 ** o))
        g = rng.random((cy, cx))
        y, x = np.arange(n) * cy / n, np.arange(n) * cx / n
        y0, x0 = y.astype(int), x.astype(int)
        fy, fx = y - y0, x - x0
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        y1, x1 = (y0 + 1) % cy, (x0 + 1) % cx
        a = g[np.ix_(y0 % cy, x0 % cx)] * (1 - fx) + g[np.ix_(y0 % cy, x1)] * fx
        b = g[np.ix_(y1, x0 % cx)] * (1 - fx) + g[np.ix_(y1, x1)] * fx
        out += amp * (a * (1 - fy)[:, None] + b * fy[:, None])
        tot += amp
        amp *= gain
    return out / tot


def blur(a, r):
    """a wrap-round box blur, twice (r pixels)"""
    if r < 1:
        return a
    for ax in (0, 1):
        for _ in range(2):
            p = np.concatenate([np.take(a, range(-r, 0), ax), a, np.take(a, range(0, r + 1), ax)], ax)
            c = np.cumsum(p, ax)
            n = a.shape[ax]
            hi = np.take(c, range(2 * r, 2 * r + n), ax)
            lo = np.concatenate([np.zeros_like(np.take(c, [0], ax)), np.take(c, range(0, n - 1), ax)], ax)
            a = (hi - lo) / (2 * r + 1)
    return a


class Sheet:
    def __init__(self, n, metres, seed, color=(150, 150, 148), rough=0.5, metal=0.0):
        self.n, self.m, self.ppm = n, metres, n / metres
        self.rng = np.random.default_rng(seed)
        self.col = np.ones((n, n, 3)) * srgb(color)
        self.h = np.zeros((n, n))
        self.rough = np.full((n, n), float(rough))
        self.metal = np.full((n, n), float(metal))
        self.glow = np.zeros((n, n, 3))
        self.crop = None

    # -------------------------------------------------------------- where: a mask from a picture drawn with wrap-round
    def mask(self, draw, ss=2):
        """draw(d, s) paints white on a 3 x 3 of tiles' middle one (coordinates in pixels * s + offset): wraps round"""
        n, s = self.n, ss
        im = Image.new("L", (n * s, n * s), 0)
        d = ImageDraw.Draw(im)
        draw(_Wrap(d, n * s, s))
        return np.asarray(im.resize((n, n), Image.BOX), np.float64) / 255.0

    def rects(self, rs, grow=0.0, radius=0.0, ss=2):
        """mask of rectangles (x, y, w, h) in metres"""
        p = self.ppm

        def go(w):
            for x, y, a, b in rs:
                w.rect((x - grow) * p, (y - grow) * p, (x + a + grow) * p, (y + b + grow) * p, radius * p)
        return self.mask(go, ss)

    def discs(self, cs, ss=3):
        p = self.ppm

        def go(w):
            for x, y, r in cs:
                w.disc(x * p, y * p, r * p)
        return self.mask(go, ss)

    def lines(self, ls, width, ss=2):
        """polylines [(x, y), ...] in metres"""
        p = self.ppm

        def go(w):
            for pts in ls:
                w.line([(x * p, y * p) for x, y in pts], width * p)
        return self.mask(go, ss)

    def text(self, items, ss=2):
        """(x, y, height, string[, quarter turns]) in metres -> mask"""
        p = self.ppm

        def go(w):
            for it in items:
                w.text(it[0] * p, it[1] * p, it[2] * p, it[3], it[4] if len(it) > 4 else 0)
        return self.mask(go, ss)

    # -------------------------------------------------------------- what
    def paint(self, m, color=None, rough=None, metal=None, glow=None, mul=None):
        m3 = m[..., None]
        if color is not None:
            self.col = self.col * (1 - m3) + np.asarray(color) * m3
        if mul is not None:
            self.col = self.col * (1 - m3 + m3 * np.asarray(mul))
        if rough is not None:
            self.rough = self.rough * (1 - m) + rough * m
        if metal is not None:
            self.metal = self.metal * (1 - m) + metal * m
        if glow is not None:
            self.glow = np.maximum(self.glow, np.asarray(glow) * m3)

    def dent(self, m, depth):
        self.h -= m * depth

    def rise(self, m, height):
        self.h += m * height

    def stains(self, amount, seed_cells=24, color=(70, 56, 44), down=True, length=7):
        """grime drawn out along v (what runs down a wall) or in clouds"""
        a = wrap_noise(self.n, seed_cells, self.rng, 3, aspect=(1, 0.12 if down else 1))
        b = wrap_noise(self.n, 5, self.rng, 3)
        m = np.clip((a * 0.65 + b * 0.55 - 0.66) * 5.0, 0, 1) * amount
        self.paint(m, mul=srgb(color) * 1.35)
        self.rough = np.clip(self.rough + 0.18 * m, 0.02, 1)

    def scratches(self, count, length=(0.3, 2.5), width=0.012, strength=0.5, color=(210, 210, 208)):
        rng, m = self.rng, self.m
        ls = []
        for _ in range(count):
            x, y, a = rng.random() * m, rng.random() * m, rng.normal(0, 0.5) + (math.pi / 2 if rng.random() < 0.3 else 0)
            L = rng.uniform(*length)
            ls.append([(x, y), (x + L * math.cos(a), y + L * math.sin(a))])
        k = self.lines(ls, width) * strength
        self.paint(k, color=srgb(color), rough=0.35)

    def grain(self, amount=0.05, cells=256, rough=0.06):
        g = wrap_noise(self.n, cells, self.rng, 2) - 0.5
        self.col *= (1 + 2 * amount * g)[..., None]
        self.rough = np.clip(self.rough + 2 * rough * (wrap_noise(self.n, cells // 4, self.rng, 3) - 0.5), 0.02, 1)

    # -------------------------------------------------------------- out
    def normal(self, strength=1.0):
        """tangent-space normal map (x right, y up) as 0..1; the game stores x and y only"""
        px = 1.0 / self.ppm
        gx = (np.roll(self.h, -1, 1) - np.roll(self.h, 1, 1)) / (2 * px) * strength
        gy = (np.roll(self.h, -1, 0) - np.roll(self.h, 1, 0)) / (2 * px) * strength      # + = down the picture
        k = 1.0 / np.sqrt(1 + gx * gx + gy * gy)
        return np.stack([-gx * k, gy * k, k], -1) * 0.5 + 0.5

    def save(self, base, normal_strength=1.0, small=1, glow=True):
        """<base>_{d,n,r,m[,e]}.png; `small`: the roughness, metalness and glow maps' size divisor"""
        out = {}

        def put(tag, a, mode, div=1):
            if self.crop:                                   # a sheet that is not square in metres: its first rows, squeezed
                a = a[:self.crop[1]]
            im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), mode)
            w, h = self.crop or (self.n, self.n)
            if (w // div, h // div) != im.size:
                im = im.resize((w // div, h // div), Image.BOX)
            im.save(base + "_" + tag + ".png", optimize=True)
            out[tag] = base + "_" + tag + ".png"
        put("d", to_srgb(self.col), "RGB")
        put("n", self.normal(normal_strength), "RGB")
        put("r", self.rough, "L", small)
        put("m", self.metal, "L", small)
        if glow and self.glow.max() > 0:
            put("e", to_srgb(self.glow), "RGB", small)
        return out


class _Wrap:
    """a drawing board whose shapes come back in at the other side"""

    def __init__(self, d, n, s):
        self.d, self.n, self.s = d, n, s

    def _each(self, x0, y0, x1, y1):
        for ox in (-self.n, 0, self.n):
            for oy in (-self.n, 0, self.n):
                if x1 + ox >= 0 and x0 + ox <= self.n and y1 + oy >= 0 and y0 + oy <= self.n:
                    yield ox, oy

    def rect(self, x0, y0, x1, y1, r=0):
        x0, y0, x1, y1, r = (v * self.s for v in (x0, y0, x1, y1, r))
        if x1 <= x0 or y1 <= y0:
            return
        for ox, oy in self._each(x0, y0, x1, y1):
            b = (x0 + ox, y0 + oy, x1 + ox - 1, y1 + oy - 1)
            if b[2] < b[0] or b[3] < b[1]:
                continue
            if r > 0.5:
                self.d.rounded_rectangle(b, r, fill=255)
            else:
                self.d.rectangle(b, fill=255)

    def disc(self, x, y, r):
        x, y, r = x * self.s, y * self.s, r * self.s
        for ox, oy in self._each(x - r, y - r, x + r, y + r):
            self.d.ellipse((x - r + ox, y - r + oy, x + r + ox, y + r + oy), fill=255)

    def line(self, pts, w):
        pts = [(x * self.s, y * self.s) for x, y in pts]
        w = max(1, int(round(w * self.s)))
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        for ox, oy in self._each(min(xs) - w, min(ys) - w, max(xs) + w, max(ys) + w):
            self.d.line([(x + ox, y + oy) for x, y in pts], fill=255, width=w, joint="curve")

    def text(self, x, y, h, t, turns=0):
        f = font(max(6, int(round(h * self.s))))
        box = f.getbbox(t)
        im = Image.new("L", (box[2] + 4, box[3] + 4), 0)
        ImageDraw.Draw(im).text((0, 0), t, font=f, fill=255)
        if turns:
            im = im.rotate(90 * turns, expand=True)
        x, y = x * self.s, y * self.s
        for ox, oy in self._each(x, y, x + im.width, y + im.height):
            self.d.bitmap((x + ox, y + oy), im, fill=255)


_FONTS = {}


def font(px):
    if px not in _FONTS:
        for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf"):
            try:
                _FONTS[px] = ImageFont.truetype(p, px)
                break
            except OSError:
                continue
        else:
            _FONTS[px] = ImageFont.load_default(px)
    return _FONTS[px]


def rows(total, lo, hi, rng, step=0.25):
    """lengths between lo and hi that add up to total"""
    out, left = [], total
    while left > 0:
        if left <= hi:
            if left < lo and out:
                out[-1] += left
            else:
                out.append(left)
            break
        w = round(rng.uniform(lo, min(hi, left - lo if left - lo > lo else hi)) / step) * step
        out.append(w)
        left -= w
    return out
