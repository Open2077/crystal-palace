"""m_pool (r29): the pool tables' balls, cue, lamp and cue stand (the tables are the game's billiard_table_a).

  python3 m_pool.py <out dir> [--preview <png dir>]

  cp_pool_ball_0 .. 15   a 57 mm ball (r 0.0285), its pivot its middle: 0 the cue ball, 1-7 solids, 8 black, 9-15 the
                         stripes, in the standard colours, the number in a white circle on two sides (a printed texture,
                         equirectangular)
  cp_pool_cue            a 1.45 m cue lying along -x from its tip at the origin, its butt raised 5 deg (as held): the
                         games place its tip behind the cue ball along the aim
  cp_pool_lamp           a free-standing billiard lamp over a table: two brass posts beyond the table's ends (x +-1.95),
                         a crossbar at 2.2 m and three black shades with warm glowing diffusers (x -0.95, 0, 0.95);
                         origin the table's middle on the floor
  cp_pool_cue_stand      a floor stand with four cues and two chalk cubes
  cp_pool_lamp_hanging   r36: the lamp hung from a 7 m ceiling on two brass rods (Cloud Nine's tables)
  cp_pool_cue_rail       r36: a lean rail with four cues leaning on it and chalk (Cloud Nine's tables)
Deterministic.
"""
import io
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, frustum_smooth  # noqa: E402
from kit29 import ball, beam, lathe, tube  # noqa: E402

R = 0.0285
COLORS = {1: (245, 196, 20), 2: (20, 60, 175), 3: (205, 25, 30), 4: (95, 40, 140), 5: (240, 120, 20), 6: (25, 125, 60),
          7: (120, 25, 30), 8: (15, 15, 18)}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _png(img):
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


def ball_texture(n):
    W, H = 256, 128
    if n == 0:
        img = Image.new("RGB", (W, H), (246, 244, 236))
        d = ImageDraw.Draw(img)
        for u in (64, 192):                       # the red dots of a pro cue ball
            d.ellipse([u - 5, 64 - 5, u + 5, 64 + 5], fill=(200, 30, 30))
        return _png(img)
    col = COLORS[n if n <= 8 else n - 8]
    if n <= 8:
        img = Image.new("RGB", (W, H), col)
    else:
        img = Image.new("RGB", (W, H), (246, 244, 236))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 38, W, 90], fill=col)
    d = ImageDraw.Draw(img)
    fnt = ImageFont.truetype(FONT, 26)
    for u in (64, 192):
        d.ellipse([u - 21, 64 - 21, u + 21, 64 + 21], fill=(250, 250, 245))
        txt = str(n)
        bb = d.textbbox((0, 0), txt, font=fnt)
        d.text((u - (bb[2] - bb[0]) / 2 - bb[0], 64 - (bb[3] - bb[1]) / 2 - bb[1]), txt, fill=(20, 20, 20), font=fnt)
    return _png(img)


def uv_sphere(mesh, mat, r, nu=24, nv=16):
    pos, nrm, uv, tris = [], [], [], []
    for j in range(nv + 1):
        ph = math.pi * (j / nv - 0.5)
        for i in range(nu + 1):
            th = 2 * math.pi * i / nu
            d = (math.cos(ph) * math.cos(th), math.cos(ph) * math.sin(th), math.sin(ph))
            pos.append((r * d[0], r * d[1], r * d[2]))
            nrm.append(d)
            uv.append((i / nu, 1.0 - j / nv))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            b, c, dd = a + 1, a + nu + 2, a + nu + 1
            tris += [(a, b, c), (a, c, dd)]
    mesh.add(mat, pos, nrm, tris, uv=uv)


def pool_ball(n):
    m = Mesh("cp_pool_ball_%d" % n)
    mat = Material("pool_ball_%d" % n, (1, 1, 1), rough=0.12, metal=0.0, texture=ball_texture(n))
    uv_sphere(m, mat, R)
    return m


CUE_TIP = Material("pool_cue_tip", (0.18, 0.35, 0.75), rough=0.8)
FERRULE = Material("pool_cue_ferrule", (0.95, 0.94, 0.9), rough=0.3)
MAPLE = Material("pool_cue_maple", (0.86, 0.72, 0.5), rough=0.35)
EBONY = Material("pool_cue_ebony", (0.06, 0.04, 0.035), rough=0.25, metal=0.1)
WRAP = Material("pool_cue_wrap", (0.35, 0.02, 0.03), rough=0.7)
SILVER = Material("pool_silver", (0.85, 0.86, 0.9), rough=0.2, metal=1.0)
BRASS = Material("pool_brass", (0.93, 0.7, 0.35), rough=0.25, metal=1.0)
SHADE = Material("pool_shade_black", (0.03, 0.03, 0.035), rough=0.35, metal=0.4)
SHADE_IN = Material("pool_shade_enamel", (0.93, 0.91, 0.86), rough=0.3, metal=0.05)   # r29c: the shades' white inside
DIFFUSER = Material("pool_diffuser", (1.0, 0.88, 0.66), rough=0.4, emissive=(1.0, 0.78, 0.45))
CHALK = Material("pool_chalk", (0.15, 0.35, 0.8), rough=0.9)
WOOD = Material("pool_stand_wood", (0.2, 0.11, 0.06), rough=0.5)


def cue(lean=5.0):
    """Tip at the origin, the cue along -x, its butt raised `lean` degrees."""
    m = Mesh("cp_pool_cue")
    prof = [(0.0, 0.0, 0.0065, CUE_TIP), (0.012, 0.0065, 0.0066, FERRULE), (0.032, 0.0066, 0.0067, MAPLE),
            (0.75, 0.0067, 0.0104, SILVER), (0.765, 0.0105, 0.0106, EBONY), (1.03, 0.0106, 0.0128, WRAP),
            (1.30, 0.0128, 0.0145, EBONY), (1.44, 0.0145, 0.0148, EBONY), (1.45, 0.0148, 0.0148, None)]
    ca, sa = math.cos(math.radians(lean)), math.sin(math.radians(lean))

    def at(d):  # a point d along the cue from the tip
        return (-d * ca, 0.0, d * sa)
    for k in range(len(prof) - 1):
        d0, r0, _, mat = prof[k]
        d1, r1, _, _ = prof[k + 1]
        r0 = prof[k][2] if k > 0 else 0.0065
        frustum_smooth(m, mat, at(d0), at(d1), prof[k][1] if k else 0.0065, prof[k + 1][1], n=12,
                       caps=(k == 0, k == len(prof) - 2))
    return m


def lamp():
    m = Mesh("cp_pool_lamp")
    for sx in (-1, 1):
        x = sx * 1.95
        frustum_smooth(m, BRASS, (x, 0, 0.0), (x, 0, 0.02), 0.22, 0.22, n=24)        # the base plate
        frustum_smooth(m, BRASS, (x, 0, 0.02), (x, 0, 2.2), 0.028, 0.024, n=12)
        ball(m, BRASS, (x, 0, 2.23), 0.04, nu=12, nv=8)
    beam(m, BRASS, (-1.95, 0, 2.18), (1.95, 0, 2.18), (0, 0, 1), 0.05, 0.05)
    for x in (-0.95, 0.0, 0.95):
        tube(m, BRASS, [(x, 0, 2.16), (x, 0, 1.78)], 0.008, n=8)
        # r29c: the lathe's outside is right of travel -- walked up the shade faces out and up (it faced in and down: from
        # beside the table and from the balcony the shades were holes); the enamel inside walks down, a step in
        lathe(m, SHADE, [(0.245, -0.262), (0.175, -0.158), (0.065, -0.027), (0.035, 0.003), (0.0, 0.003)], n=28,
              center=(x, 0, 1.78))
        lathe(m, SHADE_IN, [(0.0, -0.004), (0.03, -0.004), (0.058, -0.033), (0.168, -0.163), (0.236, -0.258)], n=28, center=(x, 0, 1.78))
        lathe(m, DIFFUSER, [(0.0, -0.22), (0.23, -0.25)], n=28, center=(x, 0, 1.78))
        lathe(m, BRASS, [(0.236, -0.258), (0.236, -0.272), (0.252, -0.272), (0.252, -0.258), (0.245, -0.262)], n=28,
              center=(x, 0, 1.78))   # the rim: a brass ring round the shade's lip
    return m


def lamp_hanging(ceiling=7.0):
    """r36: the billiard lamp hung from the ceiling (the owner: "make the lamps hang from the ceiling instead"): the same
    bar and three shades as the floor lamp's (the bar at 2.18 m, the shades' lips at 1.52 m), hung on two brass rods from
    ceiling roses `ceiling` m over the floor (Cloud Nine's: 7.0 m; the rods go up through its clouds). Origin: the
    table's middle on the floor, the bar along x."""
    m = Mesh("cp_pool_lamp_hanging")
    beam(m, BRASS, (-1.30, 0, 2.18), (1.30, 0, 2.18), (0, 0, 1), 0.05, 0.05)
    for x in (-1.30, 1.30):                                       # the bar's end caps
        ball(m, BRASS, (x, 0, 2.18), 0.034, nu=12, nv=8)
    for x in (-1.0, 1.0):
        ball(m, BRASS, (x, 0, 2.225), 0.022, nu=12, nv=8)         # the rod's joint on the bar
        frustum_smooth(m, BRASS, (x, 0, 2.225), (x, 0, ceiling - 0.04), 0.011, 0.011, n=10)
        lathe(m, BRASS, [(0.0, ceiling - 0.075), (0.03, ceiling - 0.075), (0.085, ceiling - 0.045), (0.095, ceiling - 0.005),
                         (0.0, ceiling - 0.005)], n=28, center=(x, 0, 0))       # the ceiling rose
    for x in (-0.95, 0.0, 0.95):
        tube(m, BRASS, [(x, 0, 2.16), (x, 0, 1.78)], 0.008, n=8)
        lathe(m, SHADE, [(0.245, -0.262), (0.175, -0.158), (0.065, -0.027), (0.035, 0.003), (0.0, 0.003)], n=28,
              center=(x, 0, 1.78))
        lathe(m, SHADE_IN, [(0.0, -0.004), (0.03, -0.004), (0.058, -0.033), (0.168, -0.163), (0.236, -0.258)], n=28, center=(x, 0, 1.78))
        lathe(m, DIFFUSER, [(0.0, -0.22), (0.23, -0.25)], n=28, center=(x, 0, 1.78))
        lathe(m, BRASS, [(0.236, -0.258), (0.236, -0.272), (0.252, -0.272), (0.252, -0.258), (0.245, -0.262)], n=28,
              center=(x, 0, 1.78))
    return m


def _cue_along(m, butt, tip):
    """A cue from its butt to its tip (the cue's own profile: maple shaft, a silver joint, an ebony butt with a wrap)."""
    butt, tip = np.array(butt, float), np.array(tip, float)
    L = float(np.linalg.norm(tip - butt))
    u = (butt - tip) / L                                          # from the tip towards the butt
    prof = [(0.0, 0.0065, CUE_TIP), (0.012, 0.0066, FERRULE), (0.032, 0.0067, MAPLE), (0.75, 0.0104, SILVER),
            (0.765, 0.0105, EBONY), (1.03, 0.0128, WRAP), (1.30, 0.0145, EBONY), (1.45, 0.0148, None)]
    for k in range(len(prof) - 1):
        d0, r0, mat = prof[k]
        d1, r1, _ = prof[k + 1]
        d0, d1 = d0 * L / 1.45, d1 * L / 1.45
        frustum_smooth(m, mat, tip + u * d0, tip + u * d1, r0, r1, n=10, caps=(k == 0, k == len(prof) - 2))


def cue_rail():
    """r36: a lean rail for the cues (the owner: "bar to lean on for the cues to rest against"): two brass posts, a
    padded walnut top rail at 1.05 m and a brass foot rail, four cues leaning on it (their butts on the floor in front),
    chalk on a little shelf at one end. 1.8 m long along x; the cues' side is -y. Origin: the floor under its middle."""
    m = Mesh("cp_pool_cue_rail")
    for x in (-0.82, 0.82):
        frustum_smooth(m, BRASS, (x, 0, 0.0), (x, 0, 0.015), 0.09, 0.09, n=20)         # the foot plates
        frustum_smooth(m, BRASS, (x, 0, 0.015), (x, 0, 1.03), 0.022, 0.02, n=12)
    box(m, WOOD, (0, 0, 1.055), (1.84, 0.09, 0.05))                                      # the top rail
    box(m, EBONY, (0, 0, 1.084), (1.80, 0.07, 0.012))                                    # its pad
    for x in (-0.92, 0.92):
        ball(m, BRASS, (x, 0, 1.055), 0.03, nu=12, nv=8)
    frustum_smooth(m, BRASS, (-0.82, -0.0, 0.16), (0.82, 0.0, 0.16), 0.012, 0.012, n=10)   # the foot rail
    for k in range(4):                                                                   # the cues, leaning
        x = -0.48 + 0.32 * k
        _cue_along(m, (x, -0.36, 0.02), (x + 0.03, 0.035, 1.43))
        box(m, BRASS, (x + 0.015, 0.0, 1.035), (0.03, 0.10, 0.012))                      # a clip under the rail
    box(m, WOOD, (0.98, -0.06, 0.95), (0.16, 0.16, 0.025))                               # the chalk shelf
    for k in range(2):
        box(m, CHALK, (0.94 + 0.08 * k, -0.06, 0.974), (0.022, 0.022, 0.022))
    return m


def cue_stand():
    m = Mesh("cp_pool_cue_stand")
    box(m, WOOD, (0, 0, 0.03), (0.42, 0.22, 0.06))
    box(m, WOOD, (0, 0, 0.95), (0.42, 0.06, 0.05))
    for sx in (-1, 1):
        box(m, WOOD, (sx * 0.19, 0, 0.5), (0.04, 0.05, 0.95))
    for k in range(4):
        x = -0.14 + 0.093 * k
        lean = 3.0
        frustum_smooth(m, EBONY, (x, 0.0, 0.06), (x + 0.0, 0.02, 0.62), 0.0145, 0.0115, n=10)
        frustum_smooth(m, MAPLE, (x, 0.02, 0.62), (x, 0.045, 1.46), 0.0105, 0.0067, n=10)
        frustum_smooth(m, CUE_TIP, (x, 0.045, 1.46), (x, 0.046, 1.475), 0.0066, 0.0066, n=10)
    for k in range(2):
        box(m, CHALK, (-0.06 + 0.12 * k, 0.07, 0.085), (0.022, 0.022, 0.022))
    return m


def build_all():
    out = {}
    for n in range(16):
        b = pool_ball(n)
        out[b.name] = b
    out["cp_pool_cue"] = cue()
    out["cp_pool_lamp"] = lamp()
    out["cp_pool_cue_stand"] = cue_stand()
    out["cp_pool_lamp_hanging"] = lamp_hanging()        # r36: Cloud Nine's tables
    out["cp_pool_cue_rail"] = cue_rail()                # r36
    return out


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    models = build_all()
    for key, mm in models.items():
        parts = {k: v[4] for k, v in mm.parts.items()}
        assert all(n < 65535 for n in parts.values()), (key, parts)
        mm.write_glb(os.path.join(outdir, key + ".glb"))
        print("%-20s verts %6d tris %6d" % ((key,) + mm.counts()))
    if prev:
        from preview29 import render
        items = [(models["cp_pool_lamp"], (0, 0, 0), 0), (models["cp_pool_cue_stand"], (2.5, 0.9, 0), 90)]
        for n in range(16):
            items.append((models["cp_pool_ball_%d" % n], (-0.6 + 0.08 * n, 0.2 * ((n % 3) - 1), 0.8285), 0))
        items.append((models["cp_pool_cue"], (-0.72, 0.0, 0.83), 0))
        render(items, os.path.join(prev, "pool.png"), eye=(0.5, -3.2, 2.2), target=(0, 0, 1.0), fov=55)
