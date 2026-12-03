"""m_studio (r37.3, r37.4): the Sky Studio -- the DJ booth's glass studio that rises out of the Sky Deck's floor.

  python3 m_studio.py <out dir> [--preview <png dir>]

The owner (2026-12-02): "move the dj booth out the head admin dome ... build a super high tech futuristic elevator that is
under neath the skydeck that brings the entire studio up to inside the skydeck wrapped in glass make it build seamlessley
into the floor so it can retract underneath the skydeck as a white floor only a person can get in the dj booth studio
when the floor elevator has been called"; r37.4: "the booth is to small make it larger". The owner's game is 2.50, where
Open77 draws a raw .mesh as a prop and moves it in place every frame: cp_studio_body (the whole studio in one model) is
each game's own prop, raised and lowered on the server's clock (generator/build373.py B, client/studio.lua,
server/studio.lua); cp_studio_housing (the pit) and cp_studio_pillar (the call point) stand in the world.
Every model is built facing +y (the audience), in metres, z up:

  cp_studio_shell    the studio: an 8.0 x 5.2 m floor slab (a black gloss floor in a white body, a cyan line round its
                     edge), a brushed-steel frame (corner posts, mullions, a sill and a head beam all round), glass on all
                     four sides with a sliding door's opening in the front, a white roof whose top is the deck's floor when
                     the studio is down (an inset cyan seam round it), a lit ceiling (two LED panels, a cyan cove), and
                     the media wall behind the DJ: three screens (static art: the palace's crest, the sound's rings, the
                     palace's places -- textures, part of the mesh, so they sit on it however the camera moves) over a
                     steel ledge for the visualizer's bars, the palace's crest on its back. Origin: the floor's top under
                     the studio's middle.
  cp_studio_door     the sliding door's leaf: glass in a steel frame, a pull bar outside. Origin: its bottom edge's middle.
  cp_studio_cap      the white floor panel the studio leaves in the deck (static): white gloss, a cyan seam inset round it.
                     Origin: its top's middle.
  cp_studio_pillar   the call point beside the studio's door (static): a white column with a steel band, a lit ring and a
                     slanted glass panel with the up/down mark. Origin: the floor under its middle.
  cp_studio_housing  the lift's pit under the deck (static): a dark steel box with ribs that hides the parked studio from
                     the Staff Residences' bridge (its glass roof is 16 m under the deck). Origin: its open top's middle.
  cp_studio_bar_c/_m/_v  one bar of the visualizer (cyan, magenta, violet): 0.155 x 0.03 x 1.0 m, lit; r37.5: each game
                     makes it BAR_LEN long (scaled once) and slides it up and down out of the ledge's slot with the music
                     (moved only: r37.3 placed them at fixed heights). Origin: its bottom's middle.

The DJ's counter and the PA stacks are the r37 booth's own models (m_dj.py: cp_dj_booth, cp_dj_pa), placed in the studio
by the same offsets (BOOTH, PA below). Deterministic.
"""
import io
import math
import os
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, cbox, frustum_smooth, torus  # noqa: E402

# ------------------------------------------------------------------------------------------------ dimensions
W, D = 12.0, 7.6               # outside of the frame (x, y) -- r37.4: larger (r37.3: 8.0 x 5.2)
SLAB = 0.25                     # the floor slab under the floor's top (z = 0)
H_IN = 3.70                     # floor to ceiling (r37.3: 3.30)
ROOF = 0.25                     # the roof's thickness: its top (TOP) is the deck's floor when the studio is down
TOP = H_IN + ROOF               # 3.95
POST = 0.12                     # the frame's steel (posts, mullions, beams)
SILL = 0.10
GLASS_T = 0.024
HX, HY = W / 2.0, D / 2.0
# the front's sliding door: the opening between two jambs, the leaf on a track just inside the glass, sliding toward -x
DOOR_X0, DOOR_X1 = 2.00, 3.40   # the clear opening (x)
DOOR_H = 2.45                   # the leaf's height (and the opening's)
LEAF_W = DOOR_X1 - DOOR_X0 + 0.06
LEAF_Y = HY - POST / 2.0 - 0.075     # the leaf's plane: inside the front glass
DOOR_SLIDE = LEAF_W             # open: the leaf this far toward -x (behind the fixed glass)
FRONT_MULLIONS = (-3.0, 0.0, DOOR_X0 - POST / 2.0, DOOR_X1 + POST / 2.0)
BACK_MULLIONS = (-3.0, 0.0, 3.0)
SIDE_MULLIONS = (-1.27, 1.27)
# inside: the DJ's counter (m_dj.cp_dj_booth: origin under the middle of its audience face), the DJ, the PA stacks
BOOTH = (0.0, 0.40, 0.0)
OPERATOR = (0.0, -0.80, 0.05, 0.0)        # the DJ's spot (x, y, z over the floor, heading: facing +y)
PA = [(-4.60, 2.40, -10.0), (4.60, 2.40, 10.0)]     # x, y, yaw (toed in toward the middle)
# the media wall behind the DJ (its front face at MW_Y), the screens on it, the visualizer's bars under them
MW_Y, MW_T = -HY + 0.42, 0.12   # the wall's front face, its thickness (it stands 0.30 m inside the back glass)
MW_X, MW_Z0, MW_Z1 = 5.0, 0.92, 3.42
SCREEN_PROUD = 0.012            # the pictures this far in front of the wall's face
SCREENS = [
    {"name": "left", "x": -3.45, "z": 2.45, "w": 2.00, "h": 1.125, "px": (640, 360)},      # r37.4: larger, the live
    {"name": "middle", "x": 0.0, "z": 2.40, "w": 3.00, "h": 1.6875, "px": (960, 540)},    # pictures low resolution
    {"name": "right", "x": 3.45, "z": 2.45, "w": 2.00, "h": 1.125, "px": (640, 360)},
]
NBARS, BAR_PITCH, BAR_W, BAR_T = 40, 0.22, 0.17, 0.03
BAR_Z0, BAR_HMAX, BAR_HMIN = 1.04, 0.48, 0.035
BAR_Y = MW_Y + BAR_T / 2.0 + 0.004
BARS_X = [round(-BAR_PITCH * (NBARS - 1) / 2.0 + BAR_PITCH * i, 4) for i in range(NBARS)]
# lights the client hangs in the studio (local lights: they rise with it)
LIGHTS = [{"x": -3.0, "y": 0.6, "z": H_IN - 0.15, "intensity": 750, "radius": 8.5, "temp": 5200},
          {"x": 3.0, "y": 0.6, "z": H_IN - 0.15, "intensity": 750, "radius": 8.5, "temp": 5200},
          {"x": 0.0, "y": -2.2, "z": H_IN - 0.15, "intensity": 450, "radius": 6.0, "temp": 5600},
          {"x": 0.0, "y": MW_Y + 0.6, "z": 0.25, "intensity": 260, "radius": 4.0, "color": (0.25, 0.85, 1.0)},
          # r37.5: Cloud Nine's glow in the clouds (pink, blue)
          {"x": -2.6, "y": 1.2, "z": H_IN - 0.55, "intensity": 320, "radius": 5.5, "color": (1.0, 0.45, 0.85)},
          {"x": 2.6, "y": 1.2, "z": H_IN - 0.55, "intensity": 320, "radius": 5.5, "color": (0.45, 0.7, 1.0)}]
# r37.5 (the owner: "make button on inside to retract under floor while dj is inside booth"): the control post inside, by
# the DJ's counter, its panel turned to the DJ (+x): E there takes the studio down with whoever is in it, and up again
INSIDE_BTN = (-2.05, -0.95)
INSIDE_BTN_YAW = -90.0          # its panel (built facing +y) turned to face +x
# r37.4: Cloud Nine's roof clouds under the ceiling (the owner: "cloudnine clouds at roof"): the game's own balloon clouds
# (q105, Cloud Nine's), hanging from the ceiling -- each game's props, rising with the studio (client/studio.lua). x, y in
# the studio's frame, the mesh's letter, its scale, its turn. Their origin is at their top: hung 2 cm over the ceiling.
CLOUD_MESH = "base\\environment\\decoration\\unique\\quest\\q105\\q105_clouds_roof\\clouds_roof_ballons_%s.mesh"
CLOUD_HALF = {"a": (0.459, 0.543, 0.398), "b": (0.412, 0.455, 0.398), "c": (0.192, 0.19, 0.34), "d": (0.117, 0.117, 0.229),
              "e": (0.149, 0.15, 0.151)}       # the meshes' half extents (x, y) and their drop below the origin (m)
CLOUD_Z = H_IN + 0.02
CLOUDS = [(-4.9, 2.6, "a", 1.6), (-3.7, 1.2, "b", 1.3), (-4.6, -0.6, "c", 1.1), (-2.6, 2.9, "e", 1.0), (-2.2, 0.0, "a", 1.7),
          (-1.0, 2.2, "b", 1.4), (-0.8, -1.4, "c", 1.2), (0.6, 0.8, "a", 1.8), (0.4, 3.0, "d", 1.0), (1.8, 2.1, "b", 1.3),
          (2.2, -0.7, "a", 1.5), (3.3, 1.0, "c", 1.2), (3.0, 3.0, "e", 1.1), (4.4, 2.4, "a", 1.6), (4.8, -0.4, "b", 1.2),
          (-3.4, -1.9, "d", 1.0)]
# r37.5 (the owner: "add more clouds in dj both at roof"): a fuller ceiling -- 28 more, on a jittered grid between the
# sixteen (deterministic), the bigger balloons toward the middle, the small ones toward the glass
_CJ = [(0.31, -0.22), (-0.27, 0.35), (0.12, 0.41), (-0.38, -0.15), (0.22, 0.05), (-0.09, -0.33), (0.36, 0.28)]
for _i, (_gx, _gy) in enumerate([(gx, gy) for gy in (-2.05, -0.75, 0.55, 1.85, 3.0) for gx in (-4.6, -3.25, -1.6, 0.0, 1.6, 3.25, 4.6)
                                  if not (gy == 3.0 and abs(gx) < 1.0)][:28]):
    _jx, _jy = _CJ[_i % len(_CJ)]
    _k = "abcde"[(_i * 3) % 5]
    _mid = 1.0 - min(1.0, abs(_gx) / 5.0)
    CLOUDS.append((round(_gx + _jx, 2), round(_gy + _jy, 2), _k, round(0.85 + 0.75 * _mid + 0.1 * (_i % 3), 2)))


def clouds():
    """The clouds as [{x, y, z, model, yaw, scale}] in the studio's frame (z over its floor); checked to hang inside the
    glass, clear of the media wall's top and over everyone's head."""
    out = []
    for i, (x, y, k, sc) in enumerate(CLOUDS):
        hx, hy, dz = CLOUD_HALF[k]
        r = math.hypot(hx, hy) * sc                       # any turn: its circle
        xm, y0, y1 = HX - POST - 0.08 - r, MW_Y + 0.25 + r, HY - POST - 0.08 - r
        x, y = max(-xm, min(xm, x)), max(y0, min(y1, y))   # drawn near the glass: drawn in to clear it
        assert abs(x) + r <= HX - POST - 0.08 + 1e-9 and abs(y) + r <= HY - POST - 0.08 + 1e-9, ("a cloud through the glass", i)
        assert y - r >= MW_Y + 0.25, ("a cloud over the media wall", i)
        assert CLOUD_Z - dz * sc >= 2.75, ("a cloud too low", i)
        out.append({"x": round(x, 3), "y": round(y, 3), "z": round(CLOUD_Z, 3), "model": CLOUD_MESH % k, "yaw": float((i * 47) % 360),
                    "scale": sc})
    return out


# the pit under the deck (the housing) and the cap in the deck
CAP_T = 0.02
HOUSING_IN = (W / 2.0 + 0.20, D / 2.0 + 0.20)    # its inside's half extents
HOUSING_DEPTH = round(TOP + 0.70, 2)              # from the deck's underside down to its floor (4.65)
PILLAR = (DOOR_X1 + 0.95, HY + 1.45)   # the call point beside the door (studio frame: in front of it, outside)
PILLAR_H = 1.16

# ------------------------------------------------------------------------------------------------ materials
WHITE = Material("studio white gloss", (0.93, 0.94, 0.95), rough=0.18, metal=0.05)
WHITE_MATTE = Material("studio ceiling white", (0.88, 0.89, 0.90), rough=0.7)
FLOOR = Material("studio floor black gloss", (0.018, 0.019, 0.022), rough=0.10, metal=0.3)
STEEL = Material("studio brushed steel", (0.60, 0.62, 0.64), rough=0.30, metal=0.92)
DARK = Material("studio graphite steel", (0.07, 0.075, 0.08), rough=0.38, metal=0.75)
SATIN = Material("studio satin black", (0.028, 0.030, 0.034), rough=0.45, metal=0.35)
GLASS = Material("studio glass", (0.72, 0.84, 0.90), rough=0.03, metal=0.0, alpha=0.18)
DOOR_GLASS = Material("studio door glass", (0.70, 0.83, 0.90), rough=0.03, metal=0.0, alpha=0.18)
LED_C = Material("studio led cyan", (0.25, 0.90, 1.0), rough=0.4, emissive=(0.25, 0.92, 1.0))
LED_W = Material("studio led white", (0.95, 0.97, 1.0), rough=0.4, emissive=(0.92, 0.95, 1.0))
LED_M = Material("studio led magenta", (1.0, 0.22, 0.85), rough=0.4, emissive=(1.0, 0.2, 0.84))
LED_V = Material("studio led violet", (0.62, 0.38, 1.0), rough=0.4, emissive=(0.58, 0.34, 1.0))
HOUSING = Material("studio pit steel", (0.10, 0.105, 0.11), rough=0.55, metal=0.7)
RIB = Material("studio pit rib", (0.16, 0.165, 0.17), rough=0.45, metal=0.8)
HAZARD = Material("studio pit amber", (0.95, 0.62, 0.10), rough=0.5, emissive=(0.55, 0.33, 0.04))

FONT_DIR = "/usr/share/fonts/truetype/google-fonts/"


def _font(size, weight="Bold"):
    for name in ("Poppins-%s.ttf" % weight, "Poppins-Bold.ttf"):
        p = os.path.join(FONT_DIR, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _png(img):
    b = io.BytesIO()
    img.save(b, "PNG", optimize=True)
    return b.getvalue()


# ------------------------------------------------------------------------------------------------ the screens' art
def _backdrop(w, h, top=(6, 10, 26), bottom=(2, 3, 10)):
    a = np.linspace(0.0, 1.0, h)[:, None]
    img = np.zeros((h, w, 3))
    for k in range(3):
        img[:, :, k] = top[k] * (1 - a) + bottom[k] * a
    return Image.fromarray(img.astype(np.uint8), "RGB")


def _crest(d, cx, cy, s, col=(120, 230, 255), width=4):
    """The palace's crest: a cut crystal (a diamond's outline with its facets)."""
    top = [(cx - s, cy - 0.35 * s), (cx - 0.55 * s, cy - 0.8 * s), (cx + 0.55 * s, cy - 0.8 * s), (cx + s, cy - 0.35 * s)]
    tip = (cx, cy + s)
    d.line(top + [tip, top[0]], fill=col, width=width, joint="curve")
    d.line([top[0], top[3]], fill=col, width=max(1, width - 1))
    for x_ in (-0.55, 0.0, 0.55):
        d.line([(cx + x_ * s, cy - 0.35 * s), tip], fill=col, width=max(1, width - 2))
    d.line([(cx - 0.55 * s, cy - 0.8 * s), (cx - 0.25 * s, cy - 0.35 * s), (cx, cy - 0.8 * s), (cx + 0.25 * s, cy - 0.35 * s),
            (cx + 0.55 * s, cy - 0.8 * s)], fill=col, width=max(1, width - 2))


def _glow(img, radius=6, amount=0.8):
    blur = img.filter(ImageFilter.GaussianBlur(radius))
    a = np.asarray(img).astype(np.float64)
    b = np.asarray(blur).astype(np.float64)
    return Image.fromarray(np.clip(a + amount * b, 0, 255).astype(np.uint8), "RGB")


def _scanlines(img, every=3, dim=0.86):
    a = np.asarray(img).astype(np.float64)
    a[::every, :, :] *= dim
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _center_text(d, cx, y, text, font, fill, spacing=0):
    if spacing:
        widths = [d.textlength(ch, font=font) for ch in text]
        total = sum(widths) + spacing * (len(text) - 1)
        x = cx - total / 2.0
        for ch, w_ in zip(text, widths):
            d.text((x, y), ch, font=font, fill=fill)
            x += w_ + spacing
        return
    w_ = d.textlength(text, font=font)
    d.text((cx - w_ / 2.0, y), text, font=font, fill=fill)


@lru_cache(None)
def tex_middle():
    w, h = SCREENS[1]["px"]
    img = _backdrop(w, h)
    d = ImageDraw.Draw(img)
    # a grid floor in perspective under a horizon glow
    hz = int(h * 0.62)
    for k in range(1, 14):
        y = hz + (h - hz) * (k / 13.0) ** 1.8
        d.line([(0, y), (w, y)], fill=(20, 60, 110), width=1)
    for k in range(-16, 17):
        d.line([(w / 2 + k * 18, hz), (w / 2 + k * 150, h)], fill=(20, 60, 110), width=1)
    d.rectangle([0, hz - 2, w, hz + 2], fill=(60, 200, 255))
    # the waveform across the horizon
    pts = []
    for i in range(0, w + 1, 4):
        t = i / float(w)
        env = math.sin(math.pi * t) ** 1.5
        y = hz - 6 - env * (38 * abs(math.sin(t * 41.0)) + 22 * abs(math.sin(t * 13.0 + 1.0)))
        pts.append((i, y))
    d.line(pts, fill=(255, 70, 210), width=3)
    _crest(d, w // 2, int(h * 0.17), 66, col=(130, 235, 255), width=5)
    _center_text(d, w / 2, int(h * 0.275), "CRYSTAL PALACE", _font(84, "Bold"), (240, 248, 255), spacing=10)
    _center_text(d, w / 2, int(h * 0.41), "SKY STUDIO", _font(40, "Medium"), (110, 225, 255), spacing=22)
    img = _glow(img, 5, 0.9)
    return _png(_scanlines(img))


@lru_cache(None)
def tex_left():
    w, h = SCREENS[0]["px"]
    img = _backdrop(w, h, top=(10, 4, 24), bottom=(2, 2, 8))
    d = ImageDraw.Draw(img)
    cx, cy = w // 2, h // 2
    for k, r in enumerate((250, 205, 165, 128, 96)):
        col = (255, 70, 210) if k % 2 == 0 else (90, 220, 255)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=4 if k == 0 else 3)
    # spectrum spokes round the inner ring
    for i in range(72):
        a = 2 * math.pi * i / 72.0
        ln = 18 + 46 * abs(math.sin(i * 0.61)) * abs(math.cos(i * 0.23 + 0.4))
        r0 = 62
        x0, y0 = cx + r0 * math.cos(a), cy + r0 * math.sin(a)
        x1, y1 = cx + (r0 + ln) * math.cos(a), cy + (r0 + ln) * math.sin(a)
        col = (int(90 + 165 * (i % 9) / 8.0), int(220 - 150 * (i % 9) / 8.0), 255)
        d.line([(x0, y0), (x1, y1)], fill=col, width=4)
    _crest(d, cx, cy, 30, col=(240, 248, 255), width=3)
    _center_text(d, w / 2, h - 70, "360  SOUND", _font(34, "Medium"), (200, 210, 255), spacing=12)
    img = _glow(img, 6, 1.0)
    return _png(_scanlines(img))


PLACES = ["SKY DECK", "GALLERIA CASINO", "RESORT & SPA", "GRAND HOTEL", "SKY LOUNGE", "CLOUD NINE", "TERRARIUM",
          "SNOW REALM", "HOLO OPERA"]


@lru_cache(None)
def tex_right():
    w, h = SCREENS[2]["px"]
    img = _backdrop(w, h, top=(4, 14, 28), bottom=(2, 4, 10))
    d = ImageDraw.Draw(img)
    _center_text(d, w / 2, 26, "THE PALACE  IN SOUND", _font(36, "Bold"), (230, 245, 255), spacing=6)
    d.rectangle([60, 82, w - 60, 85], fill=(60, 200, 255))
    f = _font(27, "Medium")
    for i, nm in enumerate(PLACES):
        y = 104 + i * 49
        d.text((80, y), nm, font=f, fill=(215, 228, 245))
        # a level meter per place
        for k in range(14):
            lit = k < 5 + (i * 7 + 3) % 9
            col = (90, 220, 255) if k < 9 else ((255, 200, 80) if k < 12 else (255, 70, 120))
            x = w - 420 + k * 24
            d.rectangle([x, y + 8, x + 16, y + 30], fill=col if lit else (22, 34, 52))
    img = _glow(img, 4, 0.7)
    return _png(_scanlines(img))


@lru_cache(None)
def tex_back():
    """The media wall's back (seen through the studio's back glass): the crest and the name, lit."""
    w, h = 1024, 384
    img = Image.new("RGB", (w, h), (6, 7, 9))
    d = ImageDraw.Draw(img)
    _crest(d, 170, h // 2, 95, col=(110, 230, 255), width=7)
    d.text((320, h // 2 - 78), "CRYSTAL PALACE", font=_font(78, "Bold"), fill=(235, 244, 255))
    d.text((324, h // 2 + 14), "SKY  STUDIO", font=_font(52, "Light"), fill=(110, 225, 255))
    return _png(_glow(img, 5, 0.8))


@lru_cache(None)
def tex_pillar():
    w, h = 256, 256
    img = Image.new("RGB", (w, h), (4, 10, 20))
    d = ImageDraw.Draw(img)
    d.polygon([(128, 34), (192, 104), (64, 104)], fill=(90, 225, 255))
    d.polygon([(128, 222), (192, 152), (64, 152)], fill=(90, 225, 255))
    d.rectangle([40, 124, 216, 132], fill=(30, 80, 120))
    return _png(_glow(img, 4, 0.7))


SCREEN_TEX = {"left": tex_left, "middle": tex_middle, "right": tex_right}


# ------------------------------------------------------------------------------------------------ helpers
def quad(m, mat, c, right, up, w, h, uv=True):
    """A one-sided rectangle centred on c, spanning right (w) and up (h); its front faces right x up. `right` is the right
    hand of someone looking at its front (the picture reads left to right for them)."""
    c, r, u = np.array(c, float), np.array(right, float), np.array(up, float)
    r, u = r / np.linalg.norm(r), u / np.linalg.norm(u)
    n = np.cross(r, u)
    P = [c - r * w / 2 + u * h / 2, c + r * w / 2 + u * h / 2, c + r * w / 2 - u * h / 2, c - r * w / 2 - u * h / 2]
    UV = [(0, 0), (1, 0), (1, 1), (0, 1)] if uv else None
    m.add(mat, P, [n] * 4, [(0, 2, 1), (0, 3, 2)], UV)


def _glass_panel(m, x0, x1, y, z0, z1, axis="x"):
    """A glass pane between two posts: along x at y (front/back) or along y at x (sides)."""
    if axis == "x":
        box(m, GLASS, ((x0 + x1) / 2.0, y, (z0 + z1) / 2.0), (x1 - x0, GLASS_T, z1 - z0))
    else:
        box(m, GLASS, (y, (x0 + x1) / 2.0, (z0 + z1) / 2.0), (GLASS_T, x1 - x0, z1 - z0))


def _posts_along(xs, y, z0, z1, m, axis="x"):
    for x in xs:
        if axis == "x":
            cbox(m, STEEL, (x, y, (z0 + z1) / 2.0), (POST, POST, z1 - z0), ch=0.008)
        else:
            cbox(m, STEEL, (y, x, (z0 + z1) / 2.0), (POST, POST, z1 - z0), ch=0.008)


# ------------------------------------------------------------------------------------------------ the models
def shell():
    m = Mesh("cp_studio_shell")
    # the slab: a white body, the black gloss floor on top (1 cm proud), a cyan line round the floor inside the glass
    box(m, WHITE, (0, 0, -SLAB / 2.0 - 0.005), (W, D, SLAB - 0.01))
    box(m, FLOOR, (0, 0, -0.005), (W - 0.02, D - 0.02, 0.01))
    for (cx, cy, sx, sy) in ((0, HY - POST - 0.03, W - 2 * POST - 0.1, 0.025), (0, -HY + POST + 0.03, W - 2 * POST - 0.1, 0.025),
                             (HX - POST - 0.03, 0, 0.025, D - 2 * POST - 0.1), (-HX + POST + 0.03, 0, 0.025, D - 2 * POST - 0.1)):
        box(m, LED_C, (cx, cy, 0.0015), (sx, sy, 0.004))
    # the frame: corner posts, mullions, the sill and the head beam all round
    zt = H_IN
    for sx in (-1, 1):
        for sy in (-1, 1):
            cbox(m, STEEL, (sx * (HX - POST / 2.0), sy * (HY - POST / 2.0), zt / 2.0), (POST, POST, zt), ch=0.01)
    yF, yB = HY - POST / 2.0, -HY + POST / 2.0
    xR, xL = HX - POST / 2.0, -HX + POST / 2.0
    _posts_along(FRONT_MULLIONS, yF, 0.0, zt, m)
    _posts_along(BACK_MULLIONS, yB, 0.0, zt, m)
    _posts_along(SIDE_MULLIONS, xR, 0.0, zt, m, axis="y")
    _posts_along(SIDE_MULLIONS, xL, 0.0, zt, m, axis="y")
    for (c, s) in (((0, yF, zt - 0.09), (W, POST, 0.18)), ((0, yB, zt - 0.09), (W, POST, 0.18)),
                   ((xR, 0, zt - 0.09), (POST, D, 0.18)), ((xL, 0, zt - 0.09), (POST, D, 0.18))):
        cbox(m, STEEL, c, s, ch=0.01)
    # the sill (none across the door's opening)
    for (x0, x1) in ((-HX, DOOR_X0 - POST), (DOOR_X1 + POST, HX)):
        cbox(m, STEEL, ((x0 + x1) / 2.0, yF, SILL / 2.0), (x1 - x0, POST, SILL), ch=0.006)
    cbox(m, STEEL, (0, yB, SILL / 2.0), (W, POST, SILL), ch=0.006)
    cbox(m, STEEL, (xR, 0, SILL / 2.0), (POST, D, SILL), ch=0.006)
    cbox(m, STEEL, (xL, 0, SILL / 2.0), (POST, D, SILL), ch=0.006)
    # the glass: from the sill to the head beam, between the posts
    gz0, gz1 = SILL, zt - 0.18
    front = [-HX + POST] + [v for x in FRONT_MULLIONS for v in (x - POST / 2.0, x + POST / 2.0)] + [HX - POST]
    spans = [(front[i], front[i + 1]) for i in range(0, len(front), 2)]
    for (x0, x1) in spans:
        if x0 >= DOOR_X0 - 0.01 and x1 <= DOOR_X1 + 0.01:
            # the door's opening: a transom over it (r37.5: its glass is a prop -- panes())
            cbox(m, STEEL, ((x0 + x1) / 2.0, yF, DOOR_H + 0.06), (x1 - x0, POST, 0.12), ch=0.006)
            # the leaf's track inside, over the opening and the fixed pane it slides behind
            cbox(m, DARK, ((DOOR_X1 - DOOR_SLIDE - LEAF_W / 2.0 + DOOR_X1) / 2.0 - 0.2, LEAF_Y, DOOR_H + 0.05),
                 (DOOR_SLIDE + LEAF_W + 0.1, 0.06, 0.08), ch=0.006)
            continue
    # r37.5 (the owner: "there isnt actual glass walls"): the glass is the game's own window glass now, each pane a prop
    # of each game moved with the studio (panes(): solid where the game's glass is) -- the model keeps the steel frame
    # the roof: white, its top the deck's floor when down; an inset cyan seam round its top; the ceiling under it lit
    box(m, WHITE, (0, 0, H_IN + ROOF / 2.0), (W, D, ROOF))
    for (cx, cy, sx, sy) in ((0, HY - 0.10, W - 0.2, 0.03), (0, -HY + 0.10, W - 0.2, 0.03),
                             (HX - 0.10, 0, 0.03, D - 0.2), (-HX + 0.10, 0, 0.03, D - 0.2)):
        box(m, LED_C, (cx, cy, TOP + 0.0008), (sx, sy, 0.002))
    box(m, WHITE_MATTE, (0, 0, H_IN - 0.004), (W - 2 * POST, D - 2 * POST, 0.008))
    for y in (-1.6, 0.0, 1.6):
        box(m, LED_W, (0, y, H_IN - 0.011), (W - 3.0, 0.24, 0.006))
    for (cx, cy, sx, sy) in ((0, HY - POST - 0.06, W - 2 * POST - 0.12, 0.04), (0, -HY + POST + 0.06, W - 2 * POST - 0.12, 0.04),
                             (HX - POST - 0.06, 0, 0.04, D - 2 * POST - 0.12), (-HX + POST + 0.06, 0, 0.04, D - 2 * POST - 0.12)):
        box(m, LED_C, (cx, cy, H_IN - 0.012), (sx, sy, 0.006))
    # the media wall: a satin black wall on two steel legs, the screens' bezels and pictures, the bars' ledge, its back
    mwc = MW_Y - MW_T / 2.0
    cbox(m, SATIN, (0, mwc, (MW_Z0 + MW_Z1) / 2.0), (2 * MW_X, MW_T, MW_Z1 - MW_Z0), ch=0.01)
    for sx in (-1, 1):
        cbox(m, STEEL, (sx * (MW_X - 0.5), mwc, MW_Z0 / 2.0), (0.10, 0.10, MW_Z0), ch=0.006)
        cbox(m, STEEL, (sx * (MW_X - 0.5), mwc, 0.012), (0.36, 0.36, 0.024), ch=0.004)
    for sc in SCREENS:
        bez = Material("studio screen bezel", (0.012, 0.013, 0.016), rough=0.08, metal=0.6)
        cbox(m, bez, (sc["x"], MW_Y + 0.006, sc["z"]), (sc["w"] + 0.06, 0.012, sc["h"] + 0.06), ch=0.004)
        mat = Material("studio screen %s" % sc["name"], (1.0, 1.0, 1.0), rough=0.12, metal=0.0,
                       emissive=(1.0, 1.0, 1.0), texture=SCREEN_TEX[sc["name"]](), emissive_map=True)
        # r37.4: facing +y, the room (r37.3 passed +x as the right: its pictures faced the back glass, unseen)
        quad(m, mat, (sc["x"], MW_Y + SCREEN_PROUD + 0.001, sc["z"]), (-1, 0, 0), (0, 0, 1), sc["w"], sc["h"])
    cbox(m, STEEL, (0, MW_Y + 0.03, BAR_Z0 - 0.025), (2 * MW_X - 0.2, 0.06, 0.04), ch=0.005)
    back_mat = Material("studio media wall crest", (1.0, 1.0, 1.0), rough=0.3, emissive=(1.0, 1.0, 1.0), texture=tex_back(),
                        emissive_map=True)
    quad(m, back_mat, (0, MW_Y - MW_T - 0.002, (MW_Z0 + MW_Z1) / 2.0 + 0.1), (1, 0, 0), (0, 0, 1), 6.0, 2.25)   # faces -y
    return m


def door():
    """r37.6 (the owner: "add a proper glass door to the studio rn there isnt one"): the sliding leaf's steel frame, pull
    bar and light line -- each game's prop, sliding on the track over the doorway (client/studio.lua); its glass is a prop
    of the game's own glass in the frame (DOOR_LEAF), the model's own glass material drawing nothing in the game. Origin:
    the bottom of the leaf's middle; its outside (+y) the studio's front."""
    m = Mesh("cp_studio_door")
    for z0, z1 in ((0.0, 0.07), (DOOR_H - 0.05, DOOR_H)):
        cbox(m, STEEL, (0, 0, (z0 + z1) / 2.0), (LEAF_W, 0.05, z1 - z0), ch=0.006)
    for sx in (-1, 1):
        cbox(m, STEEL, (sx * (LEAF_W / 2.0 - 0.025), 0, DOOR_H / 2.0), (0.05, 0.05, DOOR_H), ch=0.006)
    # the pull bar outside (+y), near the leading edge (+x)
    x = LEAF_W / 2.0 - 0.16
    cbox(m, STEEL, (x, 0.075, 1.05), (0.03, 0.03, 1.2), ch=0.008)
    for z in (0.5, 1.6):
        cbox(m, STEEL, (x, 0.045, z), (0.024, 0.05, 0.024), ch=0.004)
    box(m, LED_C, (0, 0.027, DOOR_H - 0.03), (LEAF_W - 0.12, 0.004, 0.012))
    return m


def cap():
    m = Mesh("cp_studio_cap")
    box(m, WHITE, (0, 0, -CAP_T / 2.0), (W, D, CAP_T))
    for (cx, cy, sx, sy) in ((0, HY - 0.10, W - 0.2, 0.03), (0, -HY + 0.10, W - 0.2, 0.03),
                             (HX - 0.10, 0, 0.03, D - 0.2), (-HX + 0.10, 0, 0.03, D - 0.2)):
        box(m, LED_C, (cx, cy, 0.0008), (sx, sy, 0.002))
    # the shadow gap round its edge (a dark line where it meets the deck)
    for (cx, cy, sx, sy) in ((0, HY - 0.006, W, 0.012), (0, -HY + 0.006, W, 0.012), (HX - 0.006, 0, 0.012, D), (-HX + 0.006, 0, 0.012, D)):
        box(m, DARK, (cx, cy, 0.0005), (sx, sy, 0.002))
    return m


def pillar():
    m = Mesh("cp_studio_pillar")
    frustum_smooth(m, WHITE, (0, 0, 0.0), (0, 0, PILLAR_H - 0.10), 0.15, 0.13, n=40)
    frustum_smooth(m, STEEL, (0, 0, 0.0), (0, 0, 0.06), 0.17, 0.17, n=40)
    frustum_smooth(m, STEEL, (0, 0, PILLAR_H - 0.12), (0, 0, PILLAR_H - 0.06), 0.14, 0.14, n=40)
    frustum_smooth(m, LED_C, (0, 0, PILLAR_H - 0.06), (0, 0, PILLAR_H - 0.035), 0.142, 0.142, n=40)
    frustum_smooth(m, STEEL, (0, 0, PILLAR_H - 0.035), (0, 0, PILLAR_H), 0.14, 0.12, n=40)
    # the slanted panel facing +y with the up/down mark
    icon = Material("studio pillar icon", (1, 1, 1), rough=0.1, emissive=(1, 1, 1), texture=tex_pillar(), emissive_map=True)
    a = math.radians(35.0)
    c = (0.0, 0.11, PILLAR_H - 0.22)
    up = (0.0, -math.sin(a), math.cos(a))
    quad(m, icon, c, (-1, 0, 0), up, 0.16, 0.16)      # r37.4: faces +y and up (r37.3: away)
    cbox(m, DARK, (c[0], c[1] - 0.012 * math.cos(a), c[2] - 0.012 * math.sin(a)), (0.2, 0.02, 0.2), ch=0.004, pitch=-35.0)
    return m


GLASS_MESH = "base\\environment\\architecture\\common\\windows\\window_generic\\window_glass_1x1x1m_a.mesh"


def panes():
    """r37.5: the studio's glass panes, each the game's 1 x 1 x 1 m window glass (the Sky Deck dome's) scaled to its pane:
    [{x, y, z, yaw, sx, sy, sz}] in the studio's frame (its bottom's middle, z over the floor; yaw 0: along x)."""
    out = []
    gz0, gz1 = SILL, H_IN - 0.18
    yF, yB = HY - POST / 2.0, -HY + POST / 2.0
    xR, xL = HX - POST / 2.0, -HX + POST / 2.0

    def spans(lo, hi, mull):
        e = [lo] + [v for x in mull for v in (x - POST / 2.0, x + POST / 2.0)] + [hi]
        return [(e[i], e[i + 1]) for i in range(0, len(e), 2)]
    for (a, b) in spans(-HX + POST, HX - POST, FRONT_MULLIONS):
        if a >= DOOR_X0 - 0.01 and b <= DOOR_X1 + 0.01:
            out.append({"x": (a + b) / 2.0, "y": yF, "z": DOOR_H + 0.12, "yaw": 0.0, "sx": b - a, "sy": GLASS_T, "sz": gz1 - DOOR_H - 0.12})
        else:
            out.append({"x": (a + b) / 2.0, "y": yF, "z": gz0, "yaw": 0.0, "sx": b - a, "sy": GLASS_T, "sz": gz1 - gz0})
    for (a, b) in spans(-HX + POST, HX - POST, BACK_MULLIONS):
        out.append({"x": (a + b) / 2.0, "y": yB, "z": gz0, "yaw": 0.0, "sx": b - a, "sy": GLASS_T, "sz": gz1 - gz0})
    for (a, b) in spans(-HY + POST, HY - POST, SIDE_MULLIONS):
        for x in (xR, xL):
            out.append({"x": x, "y": (a + b) / 2.0, "z": gz0, "yaw": 90.0, "sx": b - a, "sy": GLASS_T, "sz": gz1 - gz0})
    return [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in q.items()} for q in out]


# r37.6: the sliding door: the leaf (cp_studio_door: its frame) and its glass (a prop of the game's glass), closed over the
# opening, open DOOR_SLIDE toward -x behind the fixed glass; in the studio's frame (the leaf's bottom middle)
DOOR_LEAF = {"x": round((DOOR_X0 + DOOR_X1) / 2.0, 4), "y": round(LEAF_Y, 4), "w": round(LEAF_W, 4), "h": DOOR_H,
             "slide": round(DOOR_SLIDE, 4), "glass": {"w": round(LEAF_W - 0.08, 4), "t": 0.022, "h": round(DOOR_H - 0.12, 4),
                                                     "z": 0.06}, "reach": 2.4, "openMs": 600}

# r37.6 (the owner: "add some chairs for seating"): six of the game's club chairs (the casino's tub chair, its light lines
# cyan like the studio's), three along each side glass facing the room -- each game's props, riding with the studio; E
# sits down (server/seats.lua: the studio's height where it is). x, y in the studio's frame, the way a sitter faces
# (heading: 0 is +y, its front; the chair's model faces its own -y)
CHAIR_MESH = "base\\environment\\decoration\\furniture\\restaurant\\bar_lounge_chair\\bar_lounge_chair_a.mesh"
CHAIRS = [(-5.22, -2.45, -90.0), (-5.22, -1.45, -90.0), (-5.22, -0.45, -90.0),
          (5.22, -2.45, 90.0), (5.22, -1.45, 90.0), (5.22, -0.45, 90.0)]
CHAIR_HALF = (0.33, 0.388)        # its half width and depth (the mesh's bounds)


def solids():
    """r37.6 (the owner: "give the studio proper collision"): boxes each game makes solid inside the studio's opaque parts
    at rest -- a scaled prop of a game model with collision (Open77 gives a scaled prop a box collider of its scaled size),
    hidden inside the counter, the PA stacks, the control post, the media wall and each chair's base: [{x, y, z, yaw, sx,
    sy, sz, what}] in the studio's frame (the box's bottom middle; yaw against the studio's)."""
    out = [{"x": 0.0, "y": round(BOOTH[1] - 0.47, 4), "z": 0.12, "yaw": 0.0, "sx": 3.0, "sy": 0.74, "sz": 0.84,
            "what": "the DJ's counter"}]
    for x, y, yw in PA:
        out.append({"x": x, "y": y, "z": 0.05, "yaw": yw, "sx": 0.56, "sy": 0.64, "sz": 0.54, "what": "a PA stack's sub"})
        out.append({"x": x, "y": y, "z": 1.43, "yaw": yw, "sx": 0.38, "sy": 0.36, "sz": 0.64, "what": "a PA stack's top"})
    out.append({"x": INSIDE_BTN[0], "y": INSIDE_BTN[1], "z": 0.06, "yaw": 0.0, "sx": 0.13, "sy": 0.13, "sz": 0.89,
                "what": "the control post"})
    out.append({"x": 0.0, "y": round(MW_Y - MW_T / 2.0, 4), "z": round(MW_Z0 + 0.02, 4), "yaw": 0.0, "sx": round(2 * MW_X - 0.04, 4),
                "sy": round(MW_T - 0.04, 4), "sz": round(MW_Z1 - MW_Z0 - 0.04, 4), "what": "the media wall"})
    for x, y, hd in CHAIRS:
        out.append({"x": x, "y": y, "z": 0.05, "yaw": hd + 180.0, "sx": 0.40, "sy": 0.45, "sz": 0.31, "what": "a chair's base"})
    return [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in q.items()} for q in out]


def glass_test():
    """r37.6: where each game tries the game's glass meshes for collision (a thin pane each, a ray across it): behind the
    media wall, between it and the back glass, out of sight from inside -- [x, y, z] in the studio's frame (the pane's
    bottom middle, its face along x: a ray along x crosses it)."""
    y = round((MW_Y - MW_T + (-HY + POST)) / 2.0, 4)
    return [[round(x, 3), y, 1.2] for x in (-3.2, -2.4, -1.6, -0.8, 0.0, 0.8, 1.6, 2.4)]


def fence():
    """r37.5 (the owner: "add colliosn to the whole studio"): where nobody may stand while it is up, in its frame -- boxes
    [x0, x1, y0, y1] (a body's half width added) and the doorway, for client/studio.lua's fence (the studio's walls and
    furniture cannot carry collision as props that move: each game keeps its own body out of them)."""
    r = 0.3
    boxes = [[-1.62 - r, 1.62 + r, BOOTH[1] - 0.92 - r, BOOTH[1] + 0.04 + r]]                   # the DJ's counter
    for x, y, _ in PA:
        boxes.append([x - 0.36 - r, x + 0.36 + r, y - 0.4 - r, y + 0.4 + r])                       # the PA stacks
    boxes.append([INSIDE_BTN[0] - 0.13 - r, INSIDE_BTN[0] + 0.13 + r, INSIDE_BTN[1] - 0.13 - r, INSIDE_BTN[1] + 0.13 + r])
    for x, y, _ in CHAIRS:                                                                          # r37.6: the chairs
        boxes.append([x - 0.36 - r * 0.5, x + 0.36 + r * 0.5, y - 0.33 - r * 0.5, y + 0.33 + r * 0.5])
    return {"inner": [HX - POST - r, HY - POST - r], "outer": [HX + r, HY + r], "back": round(MW_Y + r, 3),
            "door": [DOOR_X0 + 0.08, DOOR_X1 - 0.08], "boxes": [[round(v, 3) for v in b] for b in boxes]}


def control_post():
    """r37.5: the control post inside the studio (built facing +y, like the call point; body() turns it to the DJ): a white
    post with a steel band, a lit ring and a slanted panel with the up/down mark. Origin: the floor under its middle."""
    m = Mesh("cp_studio_control_post")
    h = 1.08
    frustum_smooth(m, WHITE, (0, 0, 0.0), (0, 0, h - 0.10), 0.11, 0.095, n=32)
    frustum_smooth(m, STEEL, (0, 0, 0.0), (0, 0, 0.05), 0.13, 0.13, n=32)
    frustum_smooth(m, STEEL, (0, 0, h - 0.12), (0, 0, h - 0.06), 0.105, 0.105, n=32)
    frustum_smooth(m, LED_M, (0, 0, h - 0.06), (0, 0, h - 0.035), 0.107, 0.107, n=32)
    frustum_smooth(m, STEEL, (0, 0, h - 0.035), (0, 0, h), 0.105, 0.09, n=32)
    icon = Material("studio inside button icon", (1, 1, 1), rough=0.1, emissive=(1, 1, 1), texture=tex_pillar(), emissive_map=True)
    a = math.radians(35.0)
    c = (0.0, 0.085, h - 0.2)
    up = (0.0, -math.sin(a), math.cos(a))
    quad(m, icon, c, (-1, 0, 0), up, 0.13, 0.13)
    cbox(m, DARK, (c[0], c[1] - 0.012 * math.cos(a), c[2] - 0.012 * math.sin(a)), (0.16, 0.02, 0.16), ch=0.004, pitch=-35.0)
    return m


def housing():
    m = Mesh("cp_studio_housing")
    ix, iy = HOUSING_IN
    t, Dp = 0.10, HOUSING_DEPTH
    for (c, s) in (((0, iy + t / 2.0, -Dp / 2.0), (2 * ix + 2 * t, t, Dp)), ((0, -iy - t / 2.0, -Dp / 2.0), (2 * ix + 2 * t, t, Dp)),
                   ((ix + t / 2.0, 0, -Dp / 2.0), (t, 2 * iy, Dp)), ((-ix - t / 2.0, 0, -Dp / 2.0), (t, 2 * iy, Dp))):
        box(m, HOUSING, c, s)
    box(m, HOUSING, (0, 0, -Dp - 0.075), (2 * ix + 2 * t, 2 * iy + 2 * t, 0.15))
    # ribs outside, and the four rams' housings at the corners, an amber line at the bottom
    for k in range(-4, 5):
        x = k * (ix / 4.5)
        for sy in (-1, 1):
            box(m, RIB, (x, sy * (iy + t + 0.04), -Dp / 2.0), (0.08, 0.08, Dp))
    for k in (-2, -1, 0, 1, 2):
        y = k * (iy / 2.6)
        for sx in (-1, 1):
            box(m, RIB, (sx * (ix + t + 0.04), y, -Dp / 2.0), (0.08, 0.08, Dp))
    for sx in (-1, 1):
        for sy in (-1, 1):
            frustum_smooth(m, DARK, (sx * (ix + t + 0.18), sy * (iy + t + 0.18), -Dp - 0.2),
                           (sx * (ix + t + 0.18), sy * (iy + t + 0.18), 0.0), 0.16, 0.16, n=20)
    for sy in (-1, 1):
        box(m, HAZARD, (0, sy * (iy + t + 0.002), -Dp + 0.15), (2 * ix, 0.006, 0.06))
    return m


def bar(mat):
    m = Mesh("cp_studio_bar")
    box(m, mat, (0, 0, 0.5), (BAR_W, BAR_T, 1.0))
    return m


def bar_heights():
    """r37.3: the visualizer's bars as a still spectrum (low end high, a lift in the middle, the top falling away), metres."""
    out = []
    for i in range(NBARS):
        t = i / (NBARS - 1.0)
        f = 0.30 + 0.55 * math.exp(-((t - 0.18) / 0.20) ** 2) + 0.35 * math.exp(-((t - 0.58) / 0.16) ** 2) \
            + 0.10 * math.sin(i * 1.7) ** 2
        out.append(round(BAR_HMIN + (BAR_HMAX - BAR_HMIN) * min(1.0, f), 4))
    return out


def body():
    """r37.4: the whole studio as one model -- the shell, the DJ's counter, the two PA stacks (r37.5: the control post
    inside, the bars' slot; the bars are props; r37.6: the door's leaf is a prop that slides, no longer in it) -- so the one prop
    each game moves up out of the deck and down into it again carries all of it rigidly. Origin: the floor's top under
    the studio's middle."""
    import m_dj
    dj = m_dj.build_all()
    m = Mesh("cp_studio_body")
    m.merge(shell())
    # r37.6: no leaf parked behind the fixed glass any more: the door is each game's prop now, sliding on its track
    m.merge(dj["cp_dj_booth"], offset=BOOTH)
    for x, y, yw in PA:
        m.merge(dj["cp_dj_pa"], offset=(x, y, 0.0), yaw=yw)
    m.merge(control_post(), offset=(INSIDE_BTN[0], INSIDE_BTN[1], 0.0), yaw=INSIDE_BTN_YAW)     # r37.5
    # r37.5 (the owner: "make ... the visulizer dance"): the bars are each game's props now, sliding up out of a slot in
    # the ledge with the music (client/studio.lua); the model carries the slot: a black skirt in front of the bars under
    # the ledge, a back plate behind them under the wall, the ends closed -- what of a bar is down in it, nobody sees
    m.merge(bar_slot())
    return m


BAR_LEN = round(BAR_HMAX + 0.04, 3)     # r37.5: a dancing bar's length (its top BAR_HMIN..BAR_HMAX over the ledge)


def bar_slot():
    m = Mesh("cp_studio_bar_slot")
    x0 = BARS_X[0] - BAR_W / 2.0 - 0.06
    x1 = BARS_X[-1] + BAR_W / 2.0 + 0.06
    zb = BAR_Z0 - BAR_LEN - 0.03
    yf = BAR_Y + BAR_T / 2.0 + 0.012                  # the skirt's back face: in front of the bars
    box(m, SATIN, ((x0 + x1) / 2.0, yf + 0.01, (zb + BAR_Z0) / 2.0 - 0.001), (x1 - x0, 0.02, BAR_Z0 - zb - 0.002))
    yb = BAR_Y - BAR_T / 2.0 - 0.006                  # the back plate's front face: behind the bars
    box(m, SATIN, ((x0 + x1) / 2.0, yb - 0.01, (zb + MW_Z0) / 2.0), (x1 - x0, 0.02, MW_Z0 - zb + 0.01))
    for x in (x0 - 0.01, x1 + 0.01):
        box(m, SATIN, (x, (yf + yb) / 2.0, (zb + BAR_Z0) / 2.0), (0.02, yf - yb + 0.04, BAR_Z0 - zb))
    box(m, SATIN, ((x0 + x1) / 2.0, (yf + yb) / 2.0, zb - 0.01), (x1 - x0 + 0.04, yf - yb + 0.04, 0.02))
    return m


def build_all():
    return {"cp_studio_shell": shell(), "cp_studio_door": door(), "cp_studio_cap": cap(), "cp_studio_pillar": pillar(),
            "cp_studio_housing": housing(), "cp_studio_bar_c": bar(LED_C), "cp_studio_bar_m": bar(LED_M),
            "cp_studio_bar_v": bar(LED_V), "cp_studio_body": body()}


def bar_mesh_key(i):
    """The bar model of the i-th bar (left to right): cyan at the ends, violet, magenta in the middle."""
    d_ = abs(i - (NBARS - 1) / 2.0) / ((NBARS - 1) / 2.0)
    return "cp_studio_bar_m" if d_ < 0.34 else ("cp_studio_bar_v" if d_ < 0.68 else "cp_studio_bar_c")


def to_world(x0, y0, z0, yaw, lx, ly, lz):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return (x0 + c * lx - s * ly, y0 + s * lx + c * ly, z0 + lz)


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    models = build_all()
    for key, mm in models.items():
        parts = {k: v[4] for k, v in mm.parts.items()}
        assert all(n < 65535 for n in parts.values()), (key, parts)
        mm.write_glb(os.path.join(outdir, key + ".glb"))
        lo, hi = mm.bounds()
        print("%-18s verts %6d tris %6d  bounds %s .. %s" % ((key,) + mm.counts() + (np.round(lo, 3), np.round(hi, 3))))
    if prev:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import m_dj
        from preview29 import render
        dj = m_dj.build_all()
        items = [(models["cp_studio_shell"], (0, 0, 0), 0), (models["cp_studio_door"], ((DOOR_X0 + DOOR_X1) / 2.0, LEAF_Y, 0), 0),
                 (dj["cp_dj_booth"], BOOTH, 0)] + [(dj["cp_dj_pa"], (x, y, 0), yw) for x, y, yw in PA]
        for i, x in enumerate(BARS_X):
            items.append((bar(LED_M if bar_mesh_key(i).endswith("_m") else LED_C), (x, BAR_Y, BAR_Z0), 0))
        items.append((models["cp_studio_pillar"], (PILLAR[0], PILLAR[1], 0), 0))
        render(items, os.path.join(prev, "studio_front.png"), eye=(5.0, 11.0, 2.6), target=(0, 0, 1.6), fov=55)
        render(items, os.path.join(prev, "studio_inside.png"), eye=(2.2, 1.9, 1.7), target=(-0.5, -2.0, 1.8), fov=70)
        render([(models["cp_studio_housing"], (0, 0, 0), 0), (models["cp_studio_cap"], (0, 0, 0.026), 0)],
               os.path.join(prev, "studio_pit.png"), eye=(6.0, -9.0, -7.0), target=(0, 0, -2.0), fov=55)
        for k, fn in SCREEN_TEX.items():
            open(os.path.join(prev, "studio_screen_%s.png" % k), "wb").write(fn())
