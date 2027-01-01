"""Crystal Palace README hero banner and GitHub social card, built from the gallery shots.

  python3 docs/images/make_hero.py            (from anywhere: paths are resolved from this file)
      -> docs/images/hero.jpg (1920x840: the station + 2x3 tiles) and docs/images/social-preview.jpg (1280x640, 2x2)

Needs Pillow and the Inter Display fonts (Debian/Ubuntu: apt install fonts-inter; elsewhere set CP_FONTS to the
folder holding InterDisplay-*.otf). The pictures are r44's renders (gallery/r44-*.jpg), made outside the game with its own
textures. The social card is uploaded by hand on GitHub (Settings > Social preview); a push cannot set it.

  python3 docs/images/make_hero.py OUT SUBTITLE     the banner once more with another line under the title (the single-player mod's)
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(HERE, "gallery")
EARTH = os.path.join(G, "r44-station.jpg")
BG = (5, 7, 13)
CYAN = (62, 230, 255)
MAGENTA = (255, 64, 190)
FONTS = os.environ.get("CP_FONTS", "/usr/share/fonts/opentype/inter/")

# tile: (file, crop box or None, focus x, focus y, caption)
TILES = {
    "lobby": ("r44-resort-lobby.jpg", None, 0.3, 0.5, "RESORT  ·  MARBLE AND BRONZE"),
    "walkway": ("r44-walkway.jpg", None, 0.5, 0.5, "MOVING WALKWAYS"),
    "casino": ("r44-casino.jpg", None, 0.5, 0.5, "CASINOS  ·  BARS"),
    "moss": ("r44-terrarium-end.jpg", None, 0.45, 0.5, "TERRARIUM  ·  LIVING WALL"),
    "cinema": ("r44-cinema.jpg", None, 0.5, 0.5, "PALACE CINEMA"),
    "penthouse": ("r44-promenade.jpg", None, 0.5, 0.5, "PENTHOUSES"),
}
LAYOUTS = {
    "hero": dict(W=1920, H=840, LEFT_W=1104, cols=2, tiles=["lobby", "walkway", "casino", "moss", "cinema", "penthouse"],
                 title=92, title_sp=9, sub=22, sub_sp=4.2, line=20, cap=17, cap_sp=2.2, pad=58, bar=(110, 32),
                 tagline="Casinos, a metro, a rainforest, a snow resort, penthouses, an opera house, and a rocket to get there"),
    "social": dict(W=1280, H=640, LEFT_W=720, cols=2, tiles=["lobby", "walkway", "casino", "moss"],
                   title=62, title_sp=6, sub=15, sub_sp=2.8, line=14.5, cap=12.5, cap_sp=1.6, pad=44, bar=(76, 22),
                   tagline="Casinos, a metro, a rainforest, a snow resort, and a rocket to get there"),
}


def build(KIND, OUT, SUB="ORBITAL LUXURY STATION  ·  OPEN77  ·  CYBERPUNK 2077"):
    LAYOUT = LAYOUTS[KIND]
    W, H, LEFT_W = LAYOUT["W"], LAYOUT["H"], LAYOUT["LEFT_W"]
    GAP = 6


    def font(name, size):
        return ImageFont.truetype(os.path.join(FONTS, name), round(size))


    def load(path, box=None):
        im = Image.open(path).convert("RGB")
        return im.crop(box) if box else im


    def cover(im, w, h, fx=0.5, fy=0.5):
        s = max(w / im.width, h / im.height)
        nw, nh = max(w, round(im.width * s)), max(h, round(im.height * s))
        im = im.resize((nw, nh), Image.LANCZOS)
        x0, y0 = round((nw - w) * fx), round((nh - h) * fy)
        return im.crop((x0, y0, x0 + w, y0 + h))


    def spaced(draw, xy, text, fnt, fill, spacing):
        x, y = xy
        for ch in text:
            draw.text((x, y), ch, font=fnt, fill=fill)
            x += fnt.getlength(ch) + spacing
        return x


    def spaced_width(text, fnt, spacing):
        return sum(fnt.getlength(ch) + spacing for ch in text) - spacing


    def vgradient(w, h, top_alpha, bottom_alpha):
        g = Image.new("L", (1, h))
        for y in range(h):
            t = y / max(1, h - 1)
            g.putpixel((0, y), round(top_alpha + (bottom_alpha - top_alpha) * (t ** 1.6)))
        return g.resize((w, h))


    canvas = Image.new("RGB", (W, H), BG)

    # ---- left: the station before the Earth
    hero = cover(load(EARTH, (70, 0, 1500, 1080)), LEFT_W, H, fx=0.5, fy=0.0)
    shade = Image.new("RGB", hero.size, (0, 0, 0))
    grad = Image.new("L", (LEFT_W, H), 0)
    gh = round(H * 0.52)
    grad.paste(vgradient(LEFT_W, gh, 0, 215), (0, H - gh))
    hero = Image.composite(shade, hero, grad)
    canvas.paste(hero, (0, 0))

    # ---- right: the tile grid
    names = LAYOUT["tiles"]
    cols = LAYOUT["cols"]
    rows = (len(names) + cols - 1) // cols
    gx0 = LEFT_W + GAP
    tw = (W - gx0 - GAP * (cols - 1)) // cols
    th = (H - GAP * (rows - 1)) // rows
    cap = font("InterDisplay-SemiBold.otf", LAYOUT["cap"])
    for i, key in enumerate(names):
        name, box, fx, fy, label = TILES[key]
        col, row = i % cols, i // cols
        x = gx0 + col * (tw + GAP)
        y = row * (th + GAP)
        w = tw if col < cols - 1 else W - x
        h = th if row < rows - 1 else H - y
        tile = cover(load(os.path.join(G, name), box), w, h, fx, fy)
        canvas.paste(tile, (x, y))
        d = ImageDraw.Draw(canvas, "RGBA")
        lw = spaced_width(label, cap, LAYOUT["cap_sp"])
        ph = round(LAYOUT["cap"] * 1.65)
        px, py = x + round(LAYOUT["cap"] * 0.82), y + h - ph - round(LAYOUT["cap"] * 0.7)
        d.rounded_rectangle((px, py, px + lw + round(LAYOUT["cap"] * 1.5), py + ph), radius=5, fill=(4, 6, 12, 190))
        d.rectangle((px, py + round(ph * 0.21), px + 3, py + ph - round(ph * 0.21)), fill=CYAN + (255,))
        spaced(d, (px + round(LAYOUT["cap"] * 0.76), py + round(ph * 0.14)), label, cap, (236, 242, 255, 255), LAYOUT["cap_sp"])

    d = ImageDraw.Draw(canvas, "RGBA")

    # ---- title block
    t_font = font("InterDisplay-Black.otf", LAYOUT["title"])
    s_font = font("InterDisplay-Medium.otf", LAYOUT["sub"])
    l_font = font("InterDisplay-Regular.otf", LAYOUT["line"])
    title = "CRYSTAL PALACE"
    sub = SUB
    line = LAYOUT["tagline"]
    pad = LAYOUT["pad"]
    t_w = spaced_width(title, t_font, LAYOUT["title_sp"])
    l_w = l_font.getlength(line)
    assert l_w < LEFT_W - pad - 30, f"tagline too wide: {l_w:.0f} px for {LEFT_W - pad - 30}"
    assert t_w < LEFT_W - pad - 20, f"title too wide: {t_w:.0f} px"
    tx = pad
    ty = H - round(LAYOUT["title"] * 2.41)
    b1, b2 = LAYOUT["bar"]
    d.rectangle((tx + 2, ty - round(LAYOUT["title"] * 0.28), tx + 2 + b1, ty - round(LAYOUT["title"] * 0.22)), fill=CYAN + (255,))
    d.rectangle((tx + 8 + b1, ty - round(LAYOUT["title"] * 0.28), tx + 8 + b1 + b2, ty - round(LAYOUT["title"] * 0.22)), fill=MAGENTA + (255,))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    spaced(gd, (tx, ty), title, t_font, CYAN + (70,), LAYOUT["title_sp"])
    glow = glow.filter(ImageFilter.GaussianBlur(LAYOUT["title"] * 0.15))
    canvas.paste(glow, (0, 0), glow)
    d = ImageDraw.Draw(canvas, "RGBA")
    spaced(d, (tx, ty), title, t_font, (246, 249, 255, 255), LAYOUT["title_sp"])
    spaced(d, (tx + 3, ty + round(LAYOUT["title"] * 1.22)), sub, s_font, CYAN + (255,), LAYOUT["sub_sp"])
    d.text((tx + 3, ty + round(LAYOUT["title"] * 1.63)), line, font=l_font, fill=(205, 214, 232, 255))

    # ---- bottom accent line, magenta -> cyan
    for x in range(W):
        t = x / (W - 1)
        c = tuple(round(MAGENTA[k] + (CYAN[k] - MAGENTA[k]) * t) for k in range(3))
        d.line((x, H - 3, x, H - 1), fill=c + (255,))

    canvas = canvas.convert("RGB")
    canvas.save(OUT, quality=90, optimize=True, progressive=True)
    print(OUT, canvas.size, os.path.getsize(OUT), "bytes", f"tagline {l_w:.0f}px, title {t_w:.0f}px")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        build("hero", sys.argv[1], sys.argv[2])
    else:
        build("hero", os.path.join(HERE, "hero.jpg"))
        build("social", os.path.join(HERE, "social-preview.jpg"))
