"""m_chips (r21): the Crystal Casino's chips and table pieces for the table games (resources/crystal_palace_games).

  python3 m_chips.py <out dir> [--only key,key] [--png]

  cp_chip_<value>_<n>   a stack of n chips (n 1..5) of one value (1 5 25 100 500 1000 5000): clay chips 43 mm across,
                        3.6 mm thick, eight edge inserts wrapped onto both faces, a gold trim ring and, on the top
                        chip, the printed inlay (the value in the house's serif). Each chip of a stack is turned a
                        little and set off by a fraction of a millimetre, like a stack a dealer cut. Props only turn
                        about Z, so a pile is these stacks side by side (and on top of each other).
  cp_die_<k>            a red casino die (19 mm, sharp edges, pips filled white) lying with k on top.
  cp_roulette_ball      the ivory ball (19 mm).
  cp_dealer_button      the poker dealer's button (55 mm, "DEALER").
  cp_puck_on/off        the craps puck (60 mm), white ON / black OFF.
  cp_roulette_dolly     (r41) roulette's win marker: a turned brass piece (57 mm tall, a 27 mm foot) with a ruby top;
                        the croupier stands it on the winning number -- on the winning chips when there are some.

Every model's pivot is the middle of its underside (it rests on the felt at its position).
"""
import io
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh  # noqa: E402

R, TH = 0.0215, 0.0036          # chip radius and thickness (metres)
R_IN, R_TRIM, R_SPOT = 0.0128, 0.0141, 0.0168
SEG = 40                         # segments round the chip (a multiple of SPOTS)
SPOTS = 8                        # edge inserts

#           value: (base rgb, insert rgb, inlay text rgb)
CHIPS = {1: ((0.90, 0.90, 0.87), (0.10, 0.25, 0.68), (0.10, 0.25, 0.68)),
         5: ((0.62, 0.05, 0.08), (0.94, 0.93, 0.90), (0.62, 0.05, 0.08)),
         25: ((0.05, 0.40, 0.20), (0.94, 0.93, 0.90), (0.05, 0.40, 0.20)),
         100: ((0.07, 0.07, 0.08), (0.94, 0.93, 0.90), (0.07, 0.07, 0.08)),
         500: ((0.33, 0.10, 0.50), (0.93, 0.76, 0.22), (0.33, 0.10, 0.50)),
         1000: ((0.88, 0.62, 0.10), (0.10, 0.10, 0.10), (0.45, 0.28, 0.02)),
         5000: ((0.42, 0.22, 0.13), (0.95, 0.88, 0.70), (0.42, 0.22, 0.13))}
VALUES = sorted(CHIPS)
STACK_MAX = 5

FONT = "/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyrebonum-bold.otf"
FONT_FB = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _font(px, path=None):
    for p in ([path] if path else []) + [FONT, FONT_FB]:
        if p and os.path.exists(p):
            return ImageFont.truetype(p, px)
    return ImageFont.load_default()


def png(img):
    b = io.BytesIO()
    img.save(b, "PNG", optimize=True)
    return b.getvalue()


def c255(rgb):
    return tuple(int(round(v * 255)) for v in rgb)


def inlay_png(value, size=256):
    base, ins, txt = CHIPS[value]
    S = size * 4
    img = Image.new("RGB", (S, S), c255(base))
    d = ImageDraw.Draw(img)
    cream = (246, 241, 228)
    d.ellipse((0, 0, S - 1, S - 1), fill=cream)
    d.ellipse((S * 0.035, S * 0.035, S * 0.965, S * 0.965), outline=c255(txt), width=int(S * 0.018))
    # a ring of small diamonds
    for k in range(24):
        a = 2 * math.pi * k / 24
        cx, cy = S / 2 + S * 0.425 * math.cos(a), S / 2 + S * 0.425 * math.sin(a)
        r = S * 0.014
        d.polygon([(cx, cy - r * 1.4), (cx + r, cy), (cx, cy + r * 1.4), (cx - r, cy)], fill=c255(txt))
    label = "{:,}".format(value) if value < 1000 else ("%dK" % (value // 1000))
    f = _font(int(S * (0.42 if len(label) <= 2 else 0.33 if len(label) == 3 else 0.28)))
    d.text((S / 2, S * 0.45), label, font=f, fill=c255(txt), anchor="mm")
    f2 = _font(int(S * 0.058), SANS)
    d.text((S / 2, S * 0.69), "CRYSTAL PALACE", font=f2, fill=c255(txt), anchor="mm")
    return img.resize((size, size), Image.LANCZOS)


def chip_into(mesh, mats, z0, turn, dx, dy, top_textured, faces=(True, True)):
    """One chip with its underside at z0, turned by `turn` radians, set off by (dx, dy)."""
    base, ins, trim, inlay, inlay_tex = mats
    t = TH
    bev = 0.00045

    def ang(i):
        return 2 * math.pi * i / SEG + turn

    def spot(i):         # an insert covers 2 of every 5 segments
        return (i % (SEG // SPOTS)) < 2

    # the side: a band per segment, insert or base; a small bevel top and bottom
    for i in range(SEG):
        a0, a1 = ang(i), ang(i + 1)
        m = ins if spot(i) else base
        c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
        P, N_ = [], []
        for (r, z, nr, nz) in ((R - bev, z0, 0.55, -0.83), (R, z0 + bev, 1.0, 0.0), (R, z0 + t - bev, 1.0, 0.0), (R - bev, z0 + t, 0.55, 0.83)):
            P.append((dx + r * c0, dy + r * s0, z))
            P.append((dx + r * c1, dy + r * s1, z))
            N_.append((nr * c0, nr * s0, nz))
            N_.append((nr * c1, nr * s1, nz))
        tri = [(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4), (4, 5, 7), (4, 7, 6)]
        mesh.add(m, P, N_, tri)

    # the faces: insert/base annulus out to the rim, the trim ring, the inlay
    for top in (True, False):
        if not faces[0 if top else 1]:       # a face pressed against the next chip of the stack is never seen
            continue
        z = z0 + (t if top else 0.0)
        nz = 1.0 if top else -1.0
        for i in range(SEG):
            a0, a1 = ang(i), ang(i + 1)
            c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
            rings = ((R_SPOT, R - bev, ins if spot(i) else base), (R_TRIM, R_SPOT, base), (R_IN, R_TRIM, trim))
            for ra, rb, m in rings:
                P = [(dx + ra * c0, dy + ra * s0, z), (dx + ra * c1, dy + ra * s1, z),
                     (dx + rb * c1, dy + rb * s1, z), (dx + rb * c0, dy + rb * s0, z)]
                tri = [(0, 1, 2), (0, 2, 3)] if top else [(0, 2, 1), (0, 3, 2)]
                mesh.add(m, P, [(0, 0, nz)] * 4, tri)
        # the inlay disc (textured on the top chip)
        P = [(dx, dy, z)]
        UV = [(0.5, 0.5)]
        for i in range(SEG + 1):
            a = ang(i)
            P.append((dx + R_IN * math.cos(a), dy + R_IN * math.sin(a), z))
            # the picture stays upright in the model frame whatever the chip's turn: u along +x, v down from +y
            UV.append((0.5 + 0.5 * math.cos(a), 0.5 - 0.5 * math.sin(a)))
        tri = [(0, 1 + i, 2 + i) for i in range(SEG)] if top else [(0, 2 + i, 1 + i) for i in range(SEG)]
        m = inlay_tex if (top and top_textured) else inlay
        mesh.add(m, P, [(0, 0, nz)] * len(P), tri, UV)


def chip_stack(value, n):
    base_rgb, ins_rgb, txt_rgb = CHIPS[value]
    key = "cp_chip_%d_%d" % (value, n)
    mesh = Mesh(key)
    mats = (Material("%s_clay" % key, base_rgb, rough=0.62),
            Material("%s_insert" % key, ins_rgb, rough=0.6),
            Material("%s_trim" % key, (0.80, 0.64, 0.28), rough=0.35, metal=0.6),
            Material("%s_inlay" % key, (0.96, 0.94, 0.89), rough=0.4),
            Material("%s_print" % key, (1, 1, 1), rough=0.4, texture=png(inlay_png(value))))
    rng = np.random.default_rng(value * 31 + n)
    for k in range(n):
        turn = rng.uniform(0, 2 * math.pi) if k < n - 1 else 0.0
        dx, dy = (rng.uniform(-0.0004, 0.0004), rng.uniform(-0.0004, 0.0004)) if k < n - 1 else (0.0, 0.0)
        chip_into(mesh, mats, k * TH, turn, dx, dy, top_textured=(k == n - 1), faces=(k == n - 1, k == 0))
    return key, mesh


# ---------------------------------------------------------------------------------------------- dice
DIE = 0.019
PIP_LAYOUT = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, 1), (1, 1), (-1, -1), (1, -1)],
              5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)], 6: [(-1, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (1, -1)]}


def die(top):
    """A die lying with `top` up: faces +z top, -z 7-top; the others fixed by a right-handed standard die."""
    key = "cp_die_%d" % top
    mesh = Mesh(key)
    red = Material(key + "_body", (0.70, 0.04, 0.06), rough=0.12, metal=0.0)
    pipm = Material(key + "_pip", (0.97, 0.97, 0.95), rough=0.3)
    h = DIE / 2
    # a right-handed standard die (opposite faces add to 7; 1, 2, 3 counter-clockwise round their corner seen from
    # outside): at rest 1 up (+z), 2 north (+y), 3 east (+x). Turned whole so that `top` is up.
    rest = {(0, 0, 1): 1, (0, 1, 0): 2, (1, 0, 0): 3, (0, 0, -1): 6, (0, -1, 0): 5, (-1, 0, 0): 4}

    def rot(axis, q):
        c, s = int(round(math.cos(q))), int(round(math.sin(q)))
        if axis == "x":
            return lambda v: (v[0], c * v[1] - s * v[2], s * v[1] + c * v[2])
        return lambda v: (c * v[0] + s * v[2], v[1], -s * v[0] + c * v[2])
    turn = {1: [], 2: [("x", math.pi / 2)], 3: [("y", -math.pi / 2)], 4: [("y", math.pi / 2)], 5: [("x", -math.pi / 2)],
            6: [("x", math.pi)]}[top]
    cur = dict(rest)
    for axis, q in turn:
        f = rot(axis, q)
        cur = {tuple(int(round(c_)) for c_ in f(k)): v for k, v in cur.items()}
    assert cur[(0, 0, 1)] == top, (top, cur)
    north, east = cur[(0, 1, 0)], cur[(1, 0, 0)]
    faces = {(0, 0, 1): top, (0, 0, -1): 7 - top, (0, 1, 0): north, (0, -1, 0): 7 - north, (1, 0, 0): east, (-1, 0, 0): 7 - east}
    bev = 0.0012
    for nrm, val in faces.items():
        n = np.array(nrm, dtype=float)
        # two axes in the face
        u = np.array((1.0, 0, 0)) if abs(n[0]) < 0.5 else np.array((0, 1.0, 0))
        v = np.cross(n, u)
        c = n * h + np.array((0, 0, h))
        P = [c + (u * a + v * b) * (h - bev) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        mesh.add(red, P, [n] * 4, [(0, 1, 2), (0, 2, 3)])
        for px, py in PIP_LAYOUT[val]:
            pc = c + n * 0.00012 + (u * px + v * py) * (h * 0.52)
            r = h * 0.17
            P = [pc] + [pc + (u * math.cos(2 * math.pi * i / 20) + v * math.sin(2 * math.pi * i / 20)) * r for i in range(21)]
            mesh.add(pipm, P, [n] * len(P), [(0, 1 + i, 2 + i) for i in range(20)])
    # the bevelled edges and corners: a hull of the twelve edge strips
    for ax in range(3):
        for s1 in (-1, 1):
            for s2 in (-1, 1):
                a1, a2 = [i for i in range(3) if i != ax]
                p0 = np.zeros(3)
                p1 = np.zeros(3)
                p0[ax], p1[ax] = -(h - bev), (h - bev)
                q = np.zeros(3)
                q[a1] = s1 * h
                q[a2] = s2 * (h - bev)
                r_ = np.zeros(3)
                r_[a1] = s1 * (h - bev)
                r_[a2] = s2 * h
                off = np.array((0, 0, h))
                P = [p0 + q + off, p1 + q + off, p1 + r_ + off, p0 + r_ + off]
                nn = np.zeros(3)
                nn[a1], nn[a2] = s1, s2
                tri = [(0, 1, 2), (0, 2, 3)]
                # orient outwards
                e1, e2 = P[1] - P[0], P[2] - P[0]
                if np.dot(np.cross(e1, e2), nn) < 0:
                    tri = [(0, 2, 1), (0, 3, 2)]
                mesh.add(red, P, [nn] * 4, tri)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                off = np.array((0, 0, h))
                P = [np.array((sx * h, sy * (h - bev), sz * (h - bev))) + off,
                     np.array((sx * (h - bev), sy * h, sz * (h - bev))) + off,
                     np.array((sx * (h - bev), sy * (h - bev), sz * h)) + off]
                nn = np.array((sx, sy, sz), dtype=float)
                tri = [(0, 1, 2)]
                if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), nn) < 0:
                    tri = [(0, 2, 1)]
                mesh.add(red, P, [nn] * 3, tri)
    return key, mesh


# ---------------------------------------------------------------------------------------------- ball, button, puck
def sphere_into(mesh, mat, c, r, nu=28, nv=14):
    P, N_, tri = [], [], []
    for j in range(nv + 1):
        ph = math.pi * j / nv
        for i in range(nu + 1):
            th = 2 * math.pi * i / nu
            n = (math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph))
            P.append((c[0] + r * n[0], c[1] + r * n[1], c[2] + r * n[2]))
            N_.append(n)
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            b = a + nu + 1
            tri += [(a, b, a + 1), (a + 1, b, b + 1)]
    mesh.add(mat, P, N_, tri)


def ball():
    mesh = Mesh("cp_roulette_ball")
    sphere_into(mesh, Material("cp_roulette_ball_ivory", (0.95, 0.94, 0.90), rough=0.15), (0, 0, 0.0095), 0.0095)
    return "cp_roulette_ball", mesh


def lathe_into(mesh, mat, profile, nu=32):
    """A turned piece: `profile` is (radius, z) from the foot up; the normals follow the profile's slope."""
    P, N_, tri = [], [], []
    n = len(profile)
    for j, (r, z) in enumerate(profile):
        r0, z0 = profile[max(0, j - 1)]
        r1, z1 = profile[min(n - 1, j + 1)]
        dr, dz = r1 - r0, z1 - z0
        L = math.hypot(dr, dz) or 1.0
        nr, nz = dz / L, -dr / L                    # outwards from the axis
        for i in range(nu + 1):
            th = 2 * math.pi * i / nu
            P.append((r * math.cos(th), r * math.sin(th), z))
            N_.append((nr * math.cos(th), nr * math.sin(th), nz))
    for j in range(n - 1):
        for i in range(nu):
            a = j * (nu + 1) + i
            b = a + nu + 1
            tri += [(a, a + 1, b), (a + 1, b + 1, b)]
    mesh.add(mat, P, N_, tri)


DOLLY_H = 0.0575


def dolly():
    """Roulette's win marker (r41), standing on its foot at z 0."""
    mesh = Mesh("cp_roulette_dolly")
    brass = Material("cp_roulette_dolly_brass", (0.83, 0.66, 0.26), rough=0.28, metal=0.85)
    ruby = Material("cp_roulette_dolly_ruby", (0.72, 0.05, 0.10), rough=0.12)
    prof = [(0.0, 0.0), (0.0135, 0.0), (0.0135, 0.0030), (0.0115, 0.0048), (0.0068, 0.0090), (0.0052, 0.0160),
            (0.0058, 0.0225), (0.0090, 0.0285), (0.0096, 0.0320), (0.0086, 0.0352), (0.0050, 0.0390), (0.0042, 0.0425)]
    lathe_into(mesh, brass, prof)
    sphere_into(mesh, ruby, (0, 0, 0.0500), 0.0075, nu=24, nv=12)
    return "cp_roulette_dolly", mesh


def disc_png(text, fg, bg, ring, size=256, sub=None):
    S = size * 4
    img = Image.new("RGB", (S, S), bg)
    d = ImageDraw.Draw(img)
    d.ellipse((S * 0.04, S * 0.04, S * 0.96, S * 0.96), outline=ring, width=int(S * 0.03))
    f = _font(int(S * (0.30 if len(text) <= 3 else 0.20)), SANS)
    d.text((S / 2, S / 2 - (S * 0.04 if sub else 0)), text, font=f, fill=fg, anchor="mm")
    if sub:
        d.text((S / 2, S * 0.70), sub, font=_font(int(S * 0.08), SANS), fill=ring, anchor="mm")
    return img.resize((size, size), Image.LANCZOS)


def disc(key, radius, thick, top_png, side_rgb, rough=0.35):
    mesh = Mesh(key)
    side = Material(key + "_side", side_rgb, rough=rough)
    top = Material(key + "_top", (1, 1, 1), rough=rough, texture=top_png)
    n = 64
    P, N_, tri = [], [], []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        k = len(P)
        P += [(radius * math.cos(a0), radius * math.sin(a0), 0), (radius * math.cos(a1), radius * math.sin(a1), 0),
              (radius * math.cos(a1), radius * math.sin(a1), thick), (radius * math.cos(a0), radius * math.sin(a0), thick)]
        N_ += [(math.cos(a0), math.sin(a0), 0), (math.cos(a1), math.sin(a1), 0), (math.cos(a1), math.sin(a1), 0), (math.cos(a0), math.sin(a0), 0)]
        tri += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    mesh.add(side, P, N_, tri)
    P = [(0, 0, thick)] + [(radius * math.cos(2 * math.pi * i / n), radius * math.sin(2 * math.pi * i / n), thick) for i in range(n + 1)]
    UV = [(0.5, 0.5)] + [(0.5 + 0.5 * math.cos(2 * math.pi * i / n), 0.5 - 0.5 * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    mesh.add(top, P, [(0, 0, 1)] * len(P), [(0, 1 + i, 2 + i) for i in range(n)], UV)
    P = [(0, 0, 0)] + [(radius * math.cos(2 * math.pi * i / n), radius * math.sin(2 * math.pi * i / n), 0) for i in range(n + 1)]
    mesh.add(side, P, [(0, 0, -1)] * len(P), [(0, 2 + i, 1 + i) for i in range(n)])
    return key, mesh


def pieces():
    out = []
    for v in VALUES:
        for n in range(1, STACK_MAX + 1):
            out.append(lambda v=v, n=n: chip_stack(v, n))
    for k in range(1, 7):
        out.append(lambda k=k: die(k))
    out.append(ball)
    out.append(lambda: disc("cp_dealer_button", 0.0275, 0.008,
                            png(disc_png("DEALER", (20, 20, 24), (246, 243, 234), (196, 158, 64), sub="CRYSTAL PALACE")),
                            (0.95, 0.94, 0.90)))
    out.append(lambda: disc("cp_puck_on", 0.030, 0.008, png(disc_png("ON", (16, 16, 18), (246, 245, 240), (16, 16, 18))),
                            (0.95, 0.95, 0.93)))
    out.append(lambda: disc("cp_puck_off", 0.030, 0.008, png(disc_png("OFF", (246, 245, 240), (16, 16, 18), (246, 245, 240))),
                            (0.06, 0.06, 0.07)))
    out.append(dolly)
    return out


def main():
    out = sys.argv[1]
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
    os.makedirs(out, exist_ok=True)
    made = []
    for make in pieces():
        key, mesh = make()
        if only and key not in only:
            continue
        mesh.write_glb(os.path.join(out, key + ".glb"))
        made.append(key)
    if "--png" in sys.argv:
        os.makedirs(os.path.join(out, "png"), exist_ok=True)
        for v in VALUES:
            inlay_png(v, 128).save(os.path.join(out, "png", "cp_chip_%d.png" % v), optimize=True)
    print("m_chips: %d model(s) -> %s" % (len(made), out))


if __name__ == "__main__":
    main()
