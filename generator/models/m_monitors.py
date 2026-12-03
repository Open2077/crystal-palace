"""m_monitors (r37.4): the Head Admin Dome's monitoring wall -- a picture on every screen.

  python3 m_monitors.py <layout.json> <out dir> [--png <dir>]

The owner (2026-12-02): "only a few tvs in admin dome are showing fix i want em all to show keep the performance low keep
the res low". The monitoring office's wall (build14_dome.py: one screen a sector, the game's casino screen panel, dim)
showed nothing on its 94 sector screens; only its six CCTV screens had pictures (m_cctv.py). Now each sector screen shows
its sector the way an operations room would: the sector's id and name, its plan (the sector's own shape, drawn from the
layout's sector table, with the people in it as dots), its level, a locator on the palace's plan, and its readings.

  cp_monitor_wall_pics   one model for the whole wall: a flat picture 6 mm in front of each of the 94 sector screens
                         (1.12 x 0.63 m), all on one material and one picture (a 2048 x 2048 sheet of 256 x 144 tiles:
                         low resolution, one draw), lit by its picture. Origin: the station's middle (design x, y) at
                         ORIGIN_Z; build374.py places it there unturned.
Generated art only (no game imagery). Deterministic.
"""
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh  # noqa: E402

TILE_W, TILE_H = 256, 144
SHEET = 2048
COLS = SHEET // TILE_W              # 8
ROWS = SHEET // TILE_H              # 14
SS = 2                              # drawn at twice the size, then reduced (crisp letters)
SCR_W, SCR_H = 1.12, 0.63           # the screen's picture (build14_dome.py: _SCR_W, _SCR_H)
SCR_MID = 0.315                     # its middle over the screen's bottom (the layout's z)
PROUD = 0.006                       # the picture this far in front of the screen's face (radius MO_R)
ORIGIN_Z = 4450.0
FONT_DIR = "/usr/share/fonts/truetype/google-fonts/"
CYAN, WHITE, GREEN, DIM, AMBER = (90, 225, 255), (228, 238, 245), (90, 235, 140), (120, 150, 170), (255, 190, 70)


def font(size, weight="Bold"):
    for name in ("Poppins-%s.ttf" % weight, "Poppins-Bold.ttf"):
        p = os.path.join(FONT_DIR, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def rnd(seed):
    """A small deterministic generator per sector (its id)."""
    h = 2166136261
    for ch in seed:
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return np.random.RandomState(h & 0x7FFFFFFF)


def shapes(sectors, sid, cx, cy):
    """The sector's outlines in the design plane (x, y): every box of its id."""
    out = []
    for s in sectors:
        if s["id"] != sid:
            continue
        k = s["kind"]
        if k == "cyl":
            out.append([(s["x"] + s["r"] * math.cos(t), s["y"] + s["r"] * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48)])
        elif k == "ring":
            a0, a1 = math.radians(s["a0"]), math.radians(s["a1"])
            if a1 < a0:
                a1 += 2 * math.pi
            n = max(6, int((a1 - a0) / math.radians(3.0)))
            ts = np.linspace(a0, a1, n)
            outer = [(cx + s["r1"] * math.cos(t), cy + s["r1"] * math.sin(t)) for t in ts]
            inner = [(cx + s["r0"] * math.cos(t), cy + s["r0"] * math.sin(t)) for t in ts[::-1]]
            out.append(outer + inner)
        elif k == "box":
            out.append([(s["x0"], s["y0"]), (s["x1"], s["y0"]), (s["x1"], s["y1"]), (s["x0"], s["y1"])])
        elif k == "obox":
            c, sn = math.cos(math.radians(s["yaw"])), math.sin(math.radians(s["yaw"]))
            pts = []
            for lx, ly in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                x, y = lx * s["hx"], ly * s["hy"]
                pts.append((s["x"] + c * x - sn * y, s["y"] + sn * x + c * y))
            out.append(pts)
    return out


def level_of(sectors, sid):
    zs = [s["z0"] for s in sectors if s["id"] == sid and "z0" in s]
    return min(zs) if zs else 0.0


def tile(sector_id, name, sectors, cx, cy, cams, guard):
    W, H = TILE_W * SS, TILE_H * SS
    img = Image.new("RGB", (W, H), (4, 9, 18))
    d = ImageDraw.Draw(img, "RGBA")
    a = np.linspace(0, 1, H)[:, None, None]
    bg = (np.array([8, 16, 32]) * (1 - a) + np.array([2, 4, 10]) * a) * np.ones((1, W, 1))
    img.paste(Image.fromarray(bg.astype(np.uint8), "RGB"))
    d = ImageDraw.Draw(img, "RGBA")
    R = rnd(sector_id)
    for x in range(0, W, 32):
        d.line([(x, 52), (x, H - 30)], fill=(40, 90, 120, 38), width=1)
    for y in range(52, H - 30, 32):
        d.line([(0, y), (W, y)], fill=(40, 90, 120, 38), width=1)
    # the header: id, name, LIVE
    d.rectangle([0, 0, W, 48], fill=(6, 22, 38, 255))
    d.line([(0, 48), (W, 48)], fill=CYAN + (200,), width=2)
    f_id, f_nm, f_sm = font(30, "Bold"), font(19, "Medium"), font(15, "Medium")
    d.text((12, 6), sector_id, font=f_id, fill=CYAN)
    idw = d.textlength(sector_id, font=f_id)
    nm = name.upper()
    while nm and d.textlength(nm, font=f_nm) > W - idw - 110:
        nm = nm[:-1]
    d.text((24 + idw, 14), nm, font=f_nm, fill=WHITE)
    d.ellipse([W - 86, 18, W - 74, 30], fill=GREEN + (255,))
    d.text((W - 68, 13), "LIVE", font=f_sm, fill=GREEN)
    # the plan: the sector's shape fitted in the left two thirds
    box = (14, 60, int(W * 0.64), H - 36)
    polys = shapes(sectors, sector_id, cx, cy)
    pts = [p for poly in polys for p in poly]
    people = 0
    if pts:
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        sx = (box[2] - box[0] - 16) / max(x1 - x0, 1e-3)
        sy = (box[3] - box[1] - 16) / max(y1 - y0, 1e-3)
        k = min(sx, sy)
        ox = box[0] + (box[2] - box[0] - k * (x1 - x0)) / 2.0
        oy = box[1] + (box[3] - box[1] - k * (y1 - y0)) / 2.0

        def P(p):
            return (ox + (p[0] - x0) * k, oy + (y1 - p[1]) * k)      # north up
        for poly in polys:
            q = [P(p) for p in poly]
            d.polygon(q, fill=(40, 170, 220, 46))
            d.line(q + [q[0]], fill=CYAN + (235,), width=3)
        # people: a few dots inside the shape (its bounding box's points that fall in a polygon)
        want = int(R.randint(0, 7))
        tries = 0
        while people < want and tries < 200:
            tries += 1
            px, py = x0 + R.rand() * (x1 - x0), y0 + R.rand() * (y1 - y0)
            if any(_inside((px, py), poly) for poly in polys):
                q = P((px, py))
                d.ellipse([q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5], fill=(255, 210, 90, 235))
                people += 1
        for c in cams:
            q = P((c[0], c[1]))
            if box[0] <= q[0] <= box[2] and box[1] <= q[1] <= box[3]:
                d.polygon([(q[0], q[1]), (q[0] + 22 * math.cos(c[2] - 0.4), q[1] - 22 * math.sin(c[2] - 0.4)),
                           (q[0] + 22 * math.cos(c[2] + 0.4), q[1] - 22 * math.sin(c[2] + 0.4))], fill=(255, 80, 80, 90))
                d.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], fill=(255, 80, 80, 255))
    d.rectangle(box, outline=(60, 120, 150, 150), width=2)
    # the readings
    rx = int(W * 0.67)
    lv = level_of(sectors, sector_id)
    temp = 20.5 + R.rand() * 2.4
    air = 97 + int(R.rand() * 3)
    pwr = 88 + int(R.rand() * 12)
    rows = [("LEVEL", "%+.0f M" % (lv - 4416.0)), ("OCC", "%d" % people), ("TEMP", "%.1f C" % temp), ("AIR", "%d %%" % air),
            ("POWER", "%d %%" % pwr), ("DOORS", "SECURE")]
    for i, (k_, v_) in enumerate(rows):
        y = 62 + i * 27
        d.text((rx, y), k_, font=f_sm, fill=DIM)
        d.text((W - 12 - d.textlength(v_, font=f_sm), y), v_, font=f_sm, fill=WHITE if k_ != "DOORS" else GREEN)
    # the footer: who may be there; the palace's plan with the sector as a dot
    d.rectangle([0, H - 30, W, H], fill=(6, 18, 30, 255))
    d.text((12, H - 26), "CRYSTAL PALACE OPS  -  %s" % ("STAFF ONLY" if guard else "PUBLIC AREA"), font=f_sm,
           fill=AMBER if guard else DIM)
    lc = (W - 30, H - 15)
    d.ellipse([lc[0] - 12, lc[1] - 12, lc[0] + 12, lc[1] + 12], outline=(80, 160, 200, 255), width=2)
    if pts:
        mx, my = sum(xs) / len(xs) - cx, sum(ys) / len(ys) - cy
        rr = math.hypot(mx, my)
        sc = 11.0 * min(1.0, rr / 440.0) / max(rr, 1e-6)
        d.ellipse([lc[0] + mx * sc - 3, lc[1] - my * sc - 3, lc[0] + mx * sc + 3, lc[1] - my * sc + 3], fill=CYAN + (255,))
    return img.resize((TILE_W, TILE_H), Image.LANCZOS)


def _inside(p, poly):
    x, y = p
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            c = not c
    return c


def wall_screens(L):
    mo = L["r15"]["monitoring"]
    return [s for s in mo["screens"] if not str(s["id"]).startswith("CCTV")], mo["r"]


def build(L):
    cx, cy = L["station_center_design"][0], L["station_center_design"][1]
    sectors = L["sectors"]
    names = {}
    guards = {}
    for s in sectors:
        names.setdefault(s["id"], s["name"])
        guards.setdefault(s["id"], bool(s.get("guard")))
    cams = {}
    for c in (L.get("r28b", {}).get("cctv", {}).get("cameras") or []):
        pos = c.get("pos") or c.get("position") or [c.get("x"), c.get("y")]
        if pos and pos[0] is not None:
            cams.setdefault(c.get("sector"), []).append((pos[0], pos[1], math.radians(90.0 + float(c.get("heading", c.get("yaw", 0.0))))))
    screens, mo_r = wall_screens(L)
    assert len(screens) <= COLS * ROWS, len(screens)
    sheet = Image.new("RGB", (SHEET, SHEET), (0, 0, 0))
    m = Mesh("cp_monitor_wall_pics")
    buf = io.BytesIO()
    tiles = []
    for i, s in enumerate(screens):
        sid = str(s["id"])
        im = tile(sid, names.get(sid, s.get("label", sid)), sectors, cx, cy, cams.get(sid, []), guards.get(sid, False))
        col, row = i % COLS, i // COLS
        sheet.paste(im, (col * TILE_W, row * TILE_H))
        tiles.append((s, col, row))
    sheet.save(buf, "PNG", optimize=True)
    mat = Material("cp_monitor_wall_pics picture", (1.0, 1.0, 1.0), rough=0.2, metal=0.0, emissive=(0.85, 0.85, 0.85),
                   texture=buf.getvalue(), emissive_map=True)
    up = np.array([0.0, 0.0, 1.0])
    for s, col, row in tiles:
        th = math.radians(float(s["th"]))
        r = mo_r - PROUD
        c = np.array([r * math.cos(th), r * math.sin(th), float(s["z"]) + SCR_MID - ORIGIN_Z])
        n = np.array([-math.cos(th), -math.sin(th), 0.0])              # toward the room's middle
        right = np.array([math.sin(th), -math.cos(th), 0.0])            # the right hand of someone facing the wall
        P = [c - right * SCR_W / 2 + up * SCR_H / 2, c + right * SCR_W / 2 + up * SCR_H / 2,
             c + right * SCR_W / 2 - up * SCR_H / 2, c - right * SCR_W / 2 - up * SCR_H / 2]
        # a half texel in from each tile's edge, so a neighbour never bleeds in
        u0, u1 = (col * TILE_W + 0.5) / SHEET, ((col + 1) * TILE_W - 0.5) / SHEET
        v0, v1 = (row * TILE_H + 0.5) / SHEET, ((row + 1) * TILE_H - 0.5) / SHEET
        m.add(mat, [tuple(p) for p in P], [tuple(n)] * 4, [(0, 2, 1), (0, 3, 2)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    return m, sheet, len(tiles)


if __name__ == "__main__":
    lay, outdir = sys.argv[1:3]
    L = json.load(open(lay))
    os.makedirs(outdir, exist_ok=True)
    m, sheet, n = build(L)
    m.write_glb(os.path.join(outdir, "cp_monitor_wall_pics.glb"))
    if "--png" in sys.argv:
        pdir = sys.argv[sys.argv.index("--png") + 1]
        os.makedirs(pdir, exist_ok=True)
        sheet.save(os.path.join(pdir, "cp_monitor_wall_pics.png"))
    print("cp_monitor_wall_pics", n, "screens", m.counts())
