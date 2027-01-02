"""m_vanta (r45): the palace's security consoles -- the owner's issue 1: "security monitor vanta//os still not working".

  python3 m_vanta.py <out dir>

Until r44 the consoles' monitors were props whose pictures the platform had to paint on (Open77.screens): on his version of the game that cannot
work, and the desks stood bare. Now the monitors are part of the world, lit by their own pictures on every game version; the desktop itself opens
over the whole screen when somebody sits down (Open2077/open77_vantaos, client/desk.lua; Vanta.reds in the single-player mod).

  cp_vanta_desk   what stands on a security desk (base neomilitarism_office_desk_c, top 0.81 m): three monitors -- the cameras, VANTA//OS's lock
                  screen, the station -- on one stand, a keyboard, a mouse, a mat. Origin: the station's own (resources/open77_vantaos places it):
                  on the floor, half a metre before the middle screen's face; the screens face +y, to the chair.
The pictures: vanta/pics.html (VANTA//OS's own look, MIT; the cameras' pictures are the palace's), drawn by vanta/render.js. Deterministic."""
import io
import math
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from meshkit import Material, Mesh, cbox  # noqa: E402

TOP = 0.8095                    # the desk's top
MID = 1.2175                    # the middle of the screens, over the floor
BACK = -0.50                    # the middle screen's face (the desk's front edge is at y +0.06, its back at -0.90)
HANDS = -0.125                  # the keyboard's middle
W, H = 1.04, 0.585              # the middle screen's picture
SW, SH = 0.80, 0.450            # a side screen's
TURN = 24.0                     # ... turned towards the chair
RIM = 0.011
PX = (1024, 512)


def png(im):
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return b.getvalue()


def pictures(folder=None):
    folder = folder or tempfile.mkdtemp()
    if not os.path.exists(os.path.join(folder, "vanta_main.png")):
        subprocess.run(["node", os.path.join(HERE, "vanta", "render.js"), folder], check=True)
    return {k: png(Image.open(os.path.join(folder, "vanta_%s.png" % k)).convert("RGB").resize(PX, Image.LANCZOS)) for k in ("main", "cams", "ops")}


def keys_picture():
    """the keyboard from above: caps of black glass, a red light between them"""
    s = 4
    w, h = 512 * s, 168 * s
    im = Image.new("RGB", (w, h), (88, 10, 20))
    d = ImageDraw.Draw(im)
    u = 33.4 * s
    rows = [[1] * 15, [1.5] + [1] * 12 + [1.5], [1.8] + [1] * 11 + [2.2], [2.3] + [1] * 10 + [2.7], [1.4, 1.2, 1.3, 6.2, 1.3, 1.2, 1.2, 1.2]]
    y = 7 * s
    for r, row in enumerate(rows):
        x, k = 5.5 * s, (15 * u) / (sum(row) * u)
        kh = (26 if r == 0 else 31) * s
        for n in row:
            d.rounded_rectangle((x + 1.6 * s, y, x + n * k * u - 1.6 * s, y + kh - 3 * s), radius=4 * s, fill=(17, 15, 18))
            cx, cy = x + n * k * u / 2, y + kh / 2 - 2 * s
            if n < 3:
                d.rounded_rectangle((cx - 3.2 * s, cy - 2.2 * s, cx + 3.2 * s, cy + 2.2 * s), radius=1.5 * s, fill=(190, 40, 58))
            x += n * k * u
        y += kh + 1.2 * s
    return png(im.resize((512, 168), Image.LANCZOS))


BODY = Material("vanta_body", (0.030, 0.030, 0.034), rough=0.38, metal=0.5)
ARM = Material("vanta_arm", (0.16, 0.16, 0.175), rough=0.34, metal=0.9)
MAT = Material("vanta_mat", (0.020, 0.018, 0.020), rough=0.86, metal=0.0)
STRIP = Material("vanta_strip", (0.35, 0.03, 0.06), rough=0.5, metal=0.0, emissive=(1.0, 0.085, 0.16))


def quad(m, mat, c, w, h, y):
    """an upright picture facing +y, its middle at (c, y, c[1]); seen from +y its left side is at +x"""
    x0, x1, z0, z1 = c[0] + w / 2, c[0] - w / 2, c[1] - h / 2, c[1] + h / 2
    m.add(mat, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 0)] * 4, [(0, 1, 2), (0, 2, 3)], [(0, 1), (1, 1), (1, 0), (0, 0)])


def monitor(key, picture, w, h):
    """one of them, its picture's middle at the origin, facing +y"""
    m = Mesh(key)
    face = Material("vanta_screen_" + key, (0.10, 0.10, 0.10), rough=0.16, metal=0.0, emissive=(1.0, 1.0, 1.0), texture=picture, emissive_map=True)
    quad(m, face, (0, 0), w, h, 0.0)
    # the rim round it, a hair proud of the glass; the back, thicker in its middle
    for sx in (-1, 1): cbox(m, BODY, (sx * (w / 2 + RIM / 2), -0.010, 0), (RIM, 0.026, h + 2 * RIM), ch=0.0022)
    cbox(m, BODY, (0, -0.010, h / 2 + RIM / 2), (w, 0.026, RIM), ch=0.0022)
    cbox(m, BODY, (0, -0.010, -h / 2 - RIM * 0.9), (w, 0.026, RIM * 1.8), ch=0.0022)
    cbox(m, BODY, (0, -0.0155, 0), (w + 0.004, 0.019, h + 0.004), ch=0.002)
    cbox(m, BODY, (0, -0.040, -h * 0.05), (w * 0.52, 0.034, h * 0.52), ch=0.008)
    cbox(m, STRIP, (0, 0.0040, -h / 2 - RIM * 0.95), (w * 0.16, 0.0022, 0.0030), ch=0.0005)
    return m


def desk(folder=None):
    P = pictures(folder)
    m = Mesh("cp_vanta_desk")
    m.merge(monitor("main", P["main"], W, H), (0, BACK, MID))
    half = W / 2 + RIM + 0.004
    a = math.radians(TURN)
    for side, key in ((1, "cams"), (-1, "ops")):           # (for the one in the chair, the cameras are on the left: +x)
        reach = SW / 2 + RIM
        m.merge(monitor(key, P[key], SW, SH), (side * (half + reach * math.cos(a)), BACK + reach * math.sin(a), MID - 0.012), yaw=side * TURN)
        # the arm behind it, from the stand to the monitor's back
        n = Mesh("arm")
        cbox(n, ARM, (0, 0, 0), (0.56, 0.022, 0.046), ch=0.004)
        m.merge(n, (side * (0.34 + 0.27 * math.cos(a * .55)), BACK - 0.078 + 0.27 * math.sin(a * .55), MID - 0.03), yaw=side * TURN * .55)
    cbox(m, ARM, (0, BACK - 0.088, MID - 0.03), (0.72, 0.026, 0.060), ch=0.005)
    # the post and its foot
    cbox(m, ARM, (0, BACK - 0.104, (TOP + MID + 0.05) / 2), (0.085, 0.030, MID + 0.05 - TOP), ch=0.005)
    cbox(m, ARM, (0, BACK - 0.100, TOP + 0.0065), (0.46, 0.230, 0.0130), ch=0.004)
    cbox(m, STRIP, (0, BACK + 0.0162, TOP + 0.0060), (0.20, 0.0016, 0.0026), ch=0.0004)
    # on the desk: the mat, the keyboard, the mouse
    cbox(m, MAT, (-0.04, HANDS, TOP + 0.0013), (0.86, 0.290, 0.0026), ch=0.0008)
    cbox(m, BODY, (0.03, HANDS, TOP + 0.0125), (0.472, 0.158, 0.0200), ch=0.0035)
    kf = Material("vanta_keys", (0.55, 0.55, 0.55), rough=0.42, metal=0.0, emissive=(0.9, 0.9, 0.9), texture=keys_picture(), emissive_map=True)
    z = TOP + 0.0229
    # the keys read from the chair: their top is away from it (-y), their left at +x
    x0, x1, y0, y1 = 0.03 + 0.230, 0.03 - 0.230, HANDS + 0.073, HANDS - 0.073
    m.add(kf, [(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)], [(0, 0, 1)] * 4, [(0, 2, 1), (0, 3, 2)], [(0, 1), (0, 0), (1, 0), (1, 1)])
    cbox(m, BODY, (-0.320, HANDS + 0.010, TOP + 0.0165), (0.062, 0.112, 0.0290), ch=0.0105)
    cbox(m, STRIP, (-0.320, HANDS - 0.022, TOP + 0.0313), (0.0050, 0.022, 0.0012), ch=0.0003)
    return m


def build_all(folder=None):
    return {"cp_vanta_desk": desk(folder)}


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    for k, mesh in build_all(sys.argv[2] if len(sys.argv) > 2 else None).items():
        mesh.write_glb(os.path.join(sys.argv[1], k + ".glb"))
        print(k, mesh.counts(), [round(float(v), 3) for v in sum((list(b) for b in mesh.bounds()), [])])
