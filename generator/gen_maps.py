"""Draw the Crystal Palace's map from a build's layout: one picture a level (every sector and its name, the lifts, the
walkways and bridges, NCART's entrances, the map boards), and docs/MAP.md with the sectors of each level.

usage: gen_maps.py <layout.json> <resource dir> <docs dir>
  <resource dir>/ui/maps/<level>.png   what the game shows (client/maps.lua, ui/map.rml): 1400 x 1400, a palette PNG
  <docs dir>/maps/<level>.png          the same pictures for the docs
  <docs dir>/MAP.md                    the map: each level's picture and its sectors, NCART's stations, the boards
Everything in the layout is in the design frame.

r36 (the owner, 2026-12-01: "THE MAP - IMPROVE THE DETAIL TO BE 3D LOOKING"): each level is drawn in 3D -- seen from
the south, looking north and down (mapview.py: an orthographic view tilted 42 degrees, the heights stretched on the
rings' big pictures): every area a floor plate with its edge's thickness, cut-away walls round it (the ring's hull
behind, low in front; the ring's glass and the walkways' glass see-through), the walkways and bridges at their own
heights, the lifts as lit glass shafts, NCART's entrances as pins in their line's colour, the map boards as posts, the
Sky Deck's and the Admin Dome's glass domes; a glow under the level, the rings' circles on its floor, stars behind; a
legend of little blocks, a north arrow on the floor and the levels' stack (this one lit). The game finds the player on
the picture with mapview's bounds and tilt (gen_station_lua.py emits them; client/maps.lua).
"""
import json
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.collections import PolyCollection                  # noqa: E402
from matplotlib.colors import to_rgb                               # noqa: E402
from matplotlib.patches import Circle, Ellipse, Polygon, Rectangle  # noqa: E402
from matplotlib.path import Path as MPath                          # noqa: E402
import matplotlib.patheffects as pe                                # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapview as MV                                               # noqa: E402

layout_path, res_dir, docs_dir = sys.argv[1:4]
L = json.load(open(layout_path))
CX, CY = L["ring_center_design"]
MAPS = L["r29"]["maps"]
NC = L["r29"].get("ncart") or {}
PX = MV.PX
BG, INK, MUTED = "#040B15", "#F2F6F8", "#9AA6B4"
FONT = "Inter"
# each kind: the floor's top; the sides and walls are shades of it
FILL = {"walk": "#B9C8D6", "lift": "#FFD34D", "staff": "#8E3349", "room": "#1F6F8E", "ncart": "#E8B04A", "deck": "#2C8070"}
STAFF_GUARDS = {"staff", "vip", "residences", "crew", "dome"}
LINE_COLOR = {l_["id"]: l_["color"] for l_ in NC.get("lines", [])}
LIGHT = np.array([-0.45, -0.75, 0.0])                 # where the light comes from (south-south-west), for the walls' shade
LIGHT = LIGHT / np.linalg.norm(LIGHT)
# heights in pixels on the picture (mapview.metres_for_px turns them into the level's metres)
SLAB_PX, PART_PX, GLASS_PX, HULL_PX, HULL_FRONT_PX, WALK_GLASS_PX, LIFT_PX, PIN_PX = 6.0, 9.0, 11.0, 26.0, 6.0, 7.0, 64.0, 30.0
os.makedirs(os.path.join(res_dir, "ui", "maps"), exist_ok=True)
os.makedirs(os.path.join(docs_dir, "maps"), exist_ok=True)


def kind_of(s):
    sid = s["id"]
    if sid in ("C0", "C6", "WL"):
        return "lift"
    if sid.startswith(("NCE", "NCH")):                # r29b: NCH = the Penthouse Line's station halls
        return "ncart"
    if sid.startswith(("NCS", "NCR")):
        return None                                   # the platforms and the hidden car are not on the public map
    if s.get("guard") in STAFF_GUARDS or sid in ("MT", "LB", "T2", "T2M", "T2S", "CQ") or sid.startswith(("SR", "SL", "SP")):
        return "staff"
    if sid.startswith("C") and sid not in ("CN", "CQ"):
        return "walk"
    if sid in ("T1",):
        return "deck"
    return "room"


def area_of(s):
    k = s["kind"]
    if k == "box":
        return abs(s["x1"] - s["x0"]) * abs(s["y1"] - s["y0"])
    if k == "cyl":
        return math.pi * s["r"] ** 2
    if k == "obox":
        return 4.0 * s["hx"] * s["hy"]
    return math.radians(s["a1"] - s["a0"]) * (s["r1"] ** 2 - s["r0"] ** 2) / 2.0


def centre_of(s):
    k = s["kind"]
    if k == "box":
        return (s["x0"] + s["x1"]) / 2.0, (s["y0"] + s["y1"]) / 2.0
    if k in ("cyl", "obox"):
        return s["x"], s["y"]
    am = math.radians((s["a0"] + s["a1"]) / 2.0)
    rm = (s["r0"] + s["r1"]) / 2.0
    return CX + rm * math.cos(am), CY + rm * math.sin(am)


def floor_of(s, lv):
    """The height a sector's floor is drawn at: the level's floor, or its own when it lies wholly under it (the
    maintenance level) or starts above it (a walkway 13 m up: sectors start 2 m under their floors); None for a tall
    hall of the level under this one that only reaches its floor (the Palace Cinema's roof under the opera's)."""
    f = lv["floor"]
    if s["z1"] <= f + 0.5:
        return s["z0"] + 2.0
    if s["z0"] + 2.0 < f - 6.0 and s["z1"] < f + 4.0:
        return None
    if s["z0"] <= f + 0.5:
        return f
    return s["z0"] + 2.0


def wrap(text, n=16):
    out, line = [], ""
    for w_ in text.split():
        if line and len(line) + 1 + len(w_) > n:
            out.append(line)
            line = w_
        else:
            line = (line + " " + w_).strip()
    if line:
        out.append(line)
    return "\n".join(out[:3])


def fit_text(poly, c, chars, lines, lo=4.8, hi=13.0):
    """The biggest font size (points) whose text box (chars wide, lines high; Inter at 100 dpi) fits inside poly (pixels)
    round c; 0 when not even lo fits."""
    def fits(fs):
        w, h = 0.80 * fs * chars + 4.0, 1.62 * fs * lines + 2.0
        pts = [(c[0] + fx * w, c[1] + fy * h) for fx in (-0.5, -0.25, 0.0, 0.25, 0.5) for fy in (-0.5, 0.5)]
        pts += [(c[0] + fx * w, c[1] + fy * h) for fx in (-0.5, 0.5) for fy in (-0.25, 0.0, 0.25)]
        return bool(poly.contains_points(pts).all())
    if not fits(lo):
        return 0.0
    if fits(hi):
        return hi
    a, b = lo, hi
    for _ in range(14):
        m = (a + b) / 2.0
        a, b = (m, b) if fits(m) else (a, m)
    return a


def shade(col, f, alpha=1.0):
    r, g, b = to_rgb(col)
    return (min(1.0, r * f), min(1.0, g * f), min(1.0, b * f), alpha)


def mix(col, other, f, alpha=1.0):
    a, b = np.array(to_rgb(col)), np.array(to_rgb(other))
    c = a * (1 - f) + b * f
    return (c[0], c[1], c[2], alpha)


def ccw(pts):
    a = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        a += x0 * y1 - x1 * y0
    return pts if a >= 0 else pts[::-1]


def arc(r, a0, a1, step=1.5):
    n = max(2, int(math.ceil(abs(a1 - a0) / step)) + 1)
    return [(CX + r * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))),
             CY + r * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]


def outline(s):
    """The sector's footprint: polygons (CCW), each with its edges' kinds ('arc_in', 'arc_out', 'side')."""
    k = s["kind"]
    if k == "box":
        x0, x1 = min(s["x0"], s["x1"]), max(s["x0"], s["x1"])
        y0, y1 = min(s["y0"], s["y1"]), max(s["y0"], s["y1"])
        return [([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], ["side"] * 4)]
    if k == "obox":
        c, n = math.cos(math.radians(s["yaw"])), math.sin(math.radians(s["yaw"]))
        pts = []
        for sx_, sy_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            lx, ly = sx_ * s["hx"], sy_ * s["hy"]
            pts.append((s["x"] + lx * c - ly * n, s["y"] + lx * n + ly * c))
        return [(ccw(pts), ["side"] * 4)]
    if k == "cyl":
        pts = [(s["x"] + s["r"] * math.cos(2 * math.pi * i / 72), s["y"] + s["r"] * math.sin(2 * math.pi * i / 72)) for i in range(72)]
        return [(pts, ["arc_out"] * 72)]
    a0, a1 = s["a0"], s["a1"]
    if a1 - a0 >= 359.0:                              # a whole ring: two halves
        out = []
        for h0 in (a0, a0 + 180.0):
            o_ = arc(s["r1"], h0, h0 + 180.0)
            i_ = arc(s["r0"], h0 + 180.0, h0)
            out.append((o_ + i_, ["arc_out"] * (len(o_) - 1) + ["cut"] + ["arc_in"] * (len(i_) - 1) + ["cut"]))
        return out
    o_ = arc(s["r1"], a0, a1)
    i_ = arc(s["r0"], a1, a0)
    return [(o_ + i_, ["arc_out"] * (len(o_) - 1) + ["side"] + ["arc_in"] * (len(i_) - 1) + ["side"])]


class Scene:
    """Polygons in the picture's plane with a depth each: drawn far to near (the painter's way)."""

    def __init__(self, vw):
        self.vw = vw
        self.first = []                               # (order key, verts, face, edge, lw): the floors on the level's floor
        self.items = []                               # (depth, verts, face, edge, lw, low)

    def P(self, x, y, z):
        return MV.project(self.vw, x, y, z)

    def D(self, x, y, z):
        return MV.depth(self.vw, x, y, z)

    def poly(self, pts3, face, edge="none", lw=0.0, first=None, bias=0.0):
        verts = [self.P(*p_) for p_ in pts3]
        if first is not None:
            self.first.append((first, verts, face, edge, lw))
            return
        cx_ = sum(p_[0] for p_ in pts3) / len(pts3)
        cy_ = sum(p_[1] for p_ in pts3) / len(pts3)
        cz_ = sum(p_[2] for p_ in pts3) / len(pts3)
        low = max(p_[2] for p_ in pts3) < self.vw["floor"] - 0.3
        self.items.append((self.D(cx_, cy_, cz_) + bias, verts, face, edge, lw, low))

    def quad_wall(self, p, q, z0, z1, face, edge="none", lw=0.0, bias=0.0):
        """A vertical quad over the segment p..q from z0 to z1: its depth at its foot's middle (walls go after the
        floor they stand on)."""
        verts = [self.P(p[0], p[1], z0), self.P(q[0], q[1], z0), self.P(q[0], q[1], z1), self.P(p[0], p[1], z1)]
        mx, my = (p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0
        self.items.append((self.D(mx, my, z0) - 0.01 + bias, verts, face, edge, lw, z1 < self.vw["floor"] - 0.3))

    def draw(self, ax):
        """What lies under the level's floor (the maintenance level), far to near; the floors on the level's floor,
        the bigger first; then everything else far to near."""
        firsts = sorted(self.first, key=lambda t: t[0])
        lows = sorted([t for t in self.items if t[5]], key=lambda t: -t[0])
        items = sorted([t for t in self.items if not t[5]], key=lambda t: -t[0])
        allp = [t[1:5] for t in lows] + [t[1:5] for t in firsts] + [t[1:5] for t in items]
        if not allp:
            return
        pc = PolyCollection([a[0] for a in allp], facecolors=[a[1] for a in allp], edgecolors=[a[2] for a in allp],
                            linewidths=[a[3] for a in allp], antialiaseds=True, joinstyle="round")
        ax.add_collection(pc)


def opera_inside(sc, th, f0, mpx):
    """The Holo Opera House inside its box (layout r30.theater): the foyer's marble, the stalls' rows round the
    hall, the four tiers' balconies stacked round it (open to the stage), the stage and its curtain line, the two
    lifts by the foyer's ends."""
    X, Y = th["frame"][0], th["frame"][1]
    ox, oy = X, Y - 6.0                               # the horseshoe's middle
    fx, fy = th["foyer"]["x"], th["foyer"]["y"]
    sc.poly([(fx[0], fy[0], f0), (fx[1], fy[0], f0), (fx[1], fy[1], f0), (fx[0], fy[1], f0)], mix("#D9D2C4", "#1F6F8E", 0.25, 0.9),
            edge=(1, 1, 1, 0.35), lw=0.5, bias=0.5)

    def band(a0, a1, ra, rb, z, col, edge=None, lw=0.0, step=6.0, scale=(1.0, 0.8)):
        n = max(2, int(abs(a1 - a0) / step) + 1)
        outer = [(ox + rb * scale[0] * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))),
                  oy + rb * scale[1] * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1))), z) for i in range(n)]
        inner = [(ox + ra * scale[0] * math.cos(math.radians(a1 - (a1 - a0) * i / (n - 1))),
                  oy + ra * scale[1] * math.sin(math.radians(a1 - (a1 - a0) * i / (n - 1))), z) for i in range(n)]
        for i in range(n - 1):                        # piece by piece: each its own depth
            sc.poly([outer[i], outer[i + 1], inner[n - 2 - i], inner[n - 1 - i]], col, edge=edge or "none", lw=lw, bias=0.3)
        return outer, inner

    for k in range(13):                               # the stalls' rows (the floor pitched up to the back)
        r_ = 9.0 + 2.1 * k
        band(198.0, 342.0, r_, r_ + 1.0, f0 + 0.02, (0.52, 0.06, 0.1, 0.9))
    slab = mpx(4.0)
    for i_, tz in enumerate(th["tiers"]):           # the balconies: floors at their heights, gold fronts, open to the stage
        outer, inner = band(168.0, 372.0, 37.0 - 0.6 * i_, 43.0, tz, (0.42, 0.05, 0.08, 0.93), step=4.0)
        for i in range(len(inner) - 1):
            p, q = inner[i], inner[i + 1]
            sc.quad_wall((p[0], p[1]), (q[0], q[1]), tz - slab, tz + slab * 0.6, (0.86, 0.66, 0.3, 0.95), bias=-0.05)
    sx, sy = th["stage"]["x"], th["stage"]["y"]
    hs = mpx(5.0)
    sc.poly([(sx[0], sy[0], f0 + hs), (sx[1], sy[0], f0 + hs), (sx[1], sy[1], f0 + hs), (sx[0], sy[1], f0 + hs)], (0.36, 0.22, 0.12, 0.97),
            edge=(0.9, 0.7, 0.4, 0.6), lw=0.6, bias=-0.2)
    sc.quad_wall((sx[0], sy[0]), (sx[1], sy[0]), f0, f0 + hs, (0.25, 0.15, 0.08, 0.97), bias=-0.21)
    op = th["stage"]["opening"][0] / 2.0             # the curtain line along the stage's front
    sc.quad_wall((X - op, sy[0] + 0.5), (X + op, sy[0] + 0.5), f0 + hs, f0 + hs + mpx(14.0), (0.62, 0.03, 0.08, 0.9), bias=-0.22)
    for lf in th.get("lifts") or []:                  # the two lifts by the foyer's ends: small lit shafts
        pts = lf["shaft"]
        for i in range(len(pts)):
            p, q = pts[i], pts[(i + 1) % len(pts)]
            sc.quad_wall(tuple(p), tuple(q), f0, f0 + mpx(40.0), (1.0, 0.83, 0.3, 0.45), edge=(1.0, 0.9, 0.55, 0.6), lw=0.3, bias=-0.3)


def wall_face(col, n, alpha):
    """A wall's colour lit by LIGHT: n its outward normal (horizontal)."""
    lam = abs(n[0] * LIGHT[0] + n[1] * LIGHT[1])
    return shade(col, 0.55 + 0.45 * lam, alpha)


def canvas_rgb(fig):
    """The figure as an RGB array (as savefig at 100 dpi would write it)."""
    fig.canvas.draw()
    return np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy()


def draw_level(lv, lvl_index, back_only=False):
    vw = MV.view(lv, CX, CY)
    B = lv.get("bounds") or MAPS["bounds"]
    zoom = vw["w"] / 1040.0                           # the labels and marks scale with the level's picture
    W = vw["w"]
    u0, v1 = vw["u0"], vw["v1"]
    ppm = vw["ppm"]
    mpx = lambda px: MV.metres_for_px(vw, px)          # noqa: E731
    fig = plt.figure(figsize=(PX / 100.0, PX / 100.0), dpi=100)
    fig.patch.set_facecolor(BG)
    # ---- the back: a deep blue vignette and the stars
    axb = fig.add_axes([0, 0, 1, 1])
    axb.axis("off")
    yy, xx = np.mgrid[0:PX:4, 0:PX:4]
    rr = np.hypot((xx - PX * 0.5) / PX, (yy - PX * (1 - MV.AXIS_AT)) / PX)
    base = np.array(to_rgb(BG))
    glow = np.array([0.05, 0.16, 0.26])
    img = base[None, None, :] + glow[None, None, :] * np.clip(1.0 - rr * 1.55, 0, 1)[:, :, None] ** 2
    axb.imshow(np.clip(img, 0, 1), extent=(0, PX, 0, PX), origin="lower", interpolation="bilinear")
    rng = np.random.default_rng(36 + lvl_index)
    sx, sy = rng.uniform(0, PX, 340), rng.uniform(0, PX, 340)
    axb.scatter(sx, sy, s=rng.uniform(0.15, 2.2, 340), c=[(0.85, 0.92, 1.0, a_) for a_ in rng.uniform(0.15, 0.75, 340)],
                linewidths=0)
    axb.set_xlim(0, PX)
    axb.set_ylim(0, PX)
    # ---- the level, in the picture's plane (u, v)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.patch.set_alpha(0.0)
    ax.set_xlim(u0, u0 + W)
    ax.set_ylim(v1 - W, v1)
    ax.set_aspect("equal")
    ax.axis("off")
    sc = Scene(vw)
    f0 = lv["floor"]
    # the sectors on this level
    secs, seen = [], set()
    reach = 40.0
    for s in L["sectors"]:
        k = kind_of(s)
        if k is None or s["z1"] < lv["z0"] or s["z0"] > lv["z1"]:
            continue
        key = (s["id"], s["kind"], round(centre_of(s)[0], 1), round(centre_of(s)[1], 1))
        if key in seen:
            continue
        if k != "lift":
            fz_ = floor_of(s, lv)
            if fz_ is None or (k == "ncart" and fz_ < lv["floor"] - 0.6):
                continue                              # not on this level (an entrance's shaft foot: the platforms')
        seen.add(key)
        secs.append((area_of(s), s, k))
        if k != "lift":
            for pts_, _ in outline(s):
                reach = max(reach, max(math.hypot(x_ - CX, y_ - CY) for x_, y_ in pts_))
    secs.sort(key=lambda t: -t[0])
    # the glow under the level and the rings' circles on its floor
    # (a smooth glow: an image over the floor's ellipse, its light falling off from the axis)
    gu, gv = sc.P(CX, CY, f0)
    rg = reach * 1.15
    gn = 260
    gx, gy = np.meshgrid(np.linspace(-1.0, 1.0, gn), np.linspace(-1.0, 1.0, gn))
    gr = np.clip(np.hypot(gx, gy), 0.0, 1.0)
    galpha = 0.20 * (1.0 - gr) ** 1.6 + 0.05 * np.exp(-((gr - 0.86) / 0.09) ** 2) * (reach > 150.0)
    gimg = np.zeros((gn, gn, 4))
    gimg[:, :, 0], gimg[:, :, 1], gimg[:, :, 2], gimg[:, :, 3] = 0.25, 0.72, 1.0, galpha
    ax.imshow(gimg, extent=(gu - rg, gu + rg, gv - rg * vw["ct"], gv + rg * vw["ct"]), origin="lower", interpolation="bilinear",
              zorder=0.5)
    for r_ in (33.0, 224.0, 230.0, 264.6, 295.0, 412.0, 437.0):
        if r_ > reach * 1.15:
            continue
        u_, v_ = sc.P(CX, CY, f0)
        ax.add_patch(Ellipse((u_, v_), 2 * r_, 2 * r_ * vw["ct"], fill=False, edgecolor=(0.35, 0.65, 0.9, 0.16), linewidth=0.8))
    for a_ in range(0, 360, 30):                       # faint spokes on the floor (the holo table's grid)
        p0, p1 = sc.P(CX, CY, f0), sc.P(CX + reach * 1.08 * math.cos(math.radians(a_)), CY + reach * 1.08 * math.sin(math.radians(a_)), f0)
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=(0.35, 0.65, 0.9, 0.07), linewidth=0.7)
    if back_only:                                     # the back alone: its colours make the picture's palette's ramp
        img_ = canvas_rgb(fig)
        plt.close(fig)
        return img_
    # ---- the floors, their edges and their walls
    ring_big = any(s["kind"] == "ring" and s["r1"] >= 400.0 for _, s, _ in secs)
    walls_done = set()
    slab_m = mpx(SLAB_PX)
    for order, (a_, s, k) in enumerate(secs):
        if k == "lift":
            continue
        fz = floor_of(s, lv)
        fc = FILL[k]
        if k == "ncart":
            st = next((t for t in NC.get("stations", []) if "NCE" + t["id"][2:] == s["id"]), None)
            fc = LINE_COLOR.get(st["line"], fc) if st else fc
        top_alpha = 0.97 if k in ("walk", "ncart") else 0.93
        tint = (0.0, 0.06, 0.12)[sum(ord(c_) for c_ in s["id"]) % 3] if k in ("room", "staff") else 0.06
        top = mix(fc, "#FFFFFF", tint, top_alpha)
        on_floor = abs(fz - f0) < 0.6
        for pts, kinds in outline(s):
            pts = ccw(pts) if s["kind"] != "ring" else pts
            pts3 = [(x_, y_, fz) for x_, y_ in pts]
            if on_floor:
                sc.poly(pts3, top, edge=mix(fc, "#FFFFFF", 0.45, 0.55), lw=0.6, first=(0, order))
            else:
                sc.poly(pts3, top, edge=mix(fc, "#FFFFFF", 0.45, 0.6), lw=0.6, bias=-0.02)
            n_ = len(pts)
            for i_ in range(n_):
                p, q = pts[i_], pts[(i_ + 1) % n_]
                ex, ey = q[0] - p[0], q[1] - p[1]
                ln = math.hypot(ex, ey)
                if ln < 1e-6:
                    continue
                nrm = (ey / ln, -ex / ln)            # outward (the polygons run counter-clockwise)
                ek = kinds[i_]
                # the plate's edge (thickness) where it faces the eye and is an outside edge (not between two of the
                # ring's sectors)
                if nrm[1] < -0.05 and ((s["kind"] != "ring" and ek != "cut") or ek in ("arc_in", "arc_out")):
                    sc.quad_wall(p, q, fz - slab_m, fz, wall_face(fc, nrm, 0.95 if k != "room" else 0.9), bias=0.02)
                # the walls
                if k == "walk":
                    if s["kind"] == "box" and ek == "side":
                        along_y = abs(s["y1"] - s["y0"]) > abs(s["x1"] - s["x0"])
                        if (along_y and abs(nrm[0]) > 0.9) or (not along_y and abs(nrm[1]) > 0.9):
                            sc.quad_wall(p, q, fz, fz + mpx(WALK_GLASS_PX), (0.55, 0.85, 1.0, 0.16),
                                         edge=(0.75, 0.93, 1.0, 0.55), lw=0.5)
                    continue
                if k == "ncart" and s["kind"] == "obox":
                    continue                          # the entrances' pads: no walls (the pins mark them)
                if ek == "cut":
                    continue
                big = s["kind"] == "ring" and s["r1"] >= 400.0
                if big and ek in ("arc_in", "arc_out"):
                    continue                          # the big ring's hull and glass: once for the whole ring (below)
                wkey = (round(p[0], 1), round(p[1], 1), round(q[0], 1), round(q[1], 1))
                rkey = (wkey[2], wkey[3], wkey[0], wkey[1])
                if wkey in walls_done or rkey in walls_done:
                    continue
                walls_done.add(wkey)
                if s["id"] in ("T1",):
                    continue                          # the Sky Deck: its dome (below)
                h = mpx(PART_PX) if ek == "side" else mpx(GLASS_PX if ek == "arc_in" else PART_PX * 1.15)
                if nrm[1] < -0.3 and ek == "arc_out":
                    h = h * 0.55                      # the front's outer walls cut low (the floor behind them shows)
                col = "#8FA6BA" if k != "staff" else "#A9707E"
                sc.quad_wall(p, q, fz, fz + h, wall_face(col, nrm, 0.62), edge=mix(col, "#FFFFFF", 0.5, 0.7), lw=0.45)
    # the big ring's hull (behind: full height; in front: cut low) and its glass (see-through), once round the ring
    if ring_big:
        rs = [s for _, s, _ in secs if s["kind"] == "ring" and s["r1"] >= 400.0]
        r_in, r_out = min(s["r0"] for s in rs), max(s["r1"] for s in rs)
        for a_ in np.arange(0.0, 360.0, 1.5):
            for r_, kind_ in ((r_out, "hull"), (r_in, "glass")):
                p = (CX + r_ * math.cos(math.radians(a_)), CY + r_ * math.sin(math.radians(a_)))
                q = (CX + r_ * math.cos(math.radians(a_ + 1.5)), CY + r_ * math.sin(math.radians(a_ + 1.5)))
                am = math.radians(a_ + 0.75)
                out = (math.cos(am), math.sin(am)) if kind_ == "hull" else (-math.cos(am), -math.sin(am))
                if kind_ == "hull":
                    front = out[1] < 0.0
                    h = mpx(HULL_FRONT_PX if front else HULL_PX)
                    sc.quad_wall(p, q, f0, f0 + h, wall_face("#4C5D70", out, 0.94 if not front else 0.9),
                                 edge=(0.55, 0.8, 1.0, 0.35 if not front else 0.6), lw=0.4)
                    if not front:                     # the hull's lit band along its top
                        sc.quad_wall(p, q, f0 + h * 0.86, f0 + h * 0.93, (0.45, 0.85, 1.0, 0.55), bias=-0.005)
                else:
                    sc.quad_wall(p, q, f0, f0 + mpx(GLASS_PX), (0.5, 0.85, 1.0, 0.13), edge=(0.7, 0.95, 1.0, 0.5), lw=0.45)
    # the glass domes (the Sky Deck's, the Head Admin Dome's): meridians and rings over their floors
    domes = []
    for _, s, k in secs:
        if s["kind"] == "cyl" and s["id"] in ("T1", "T2"):
            domes.append(s)
    # ---- the lifts: lit glass shafts
    lifts = []
    for _, s, k in secs:
        if k != "lift":
            continue
        h = mpx(LIFT_PX)
        z0_, z1_ = f0 - mpx(10.0), min(f0 + h, s["z1"] - 1.0)       # (the top stop's shaft ends over its floor)
        if s["kind"] == "cyl":
            n_ = 28
            pts = [(s["x"] + s["r"] * math.cos(2 * math.pi * i / n_), s["y"] + s["r"] * math.sin(2 * math.pi * i / n_)) for i in range(n_)]
        else:
            pts = outline(s)[0][0]
        pts = ccw(pts)
        n_ = len(pts)
        for i_ in range(n_):
            p, q = pts[i_], pts[(i_ + 1) % n_]
            ex, ey = q[0] - p[0], q[1] - p[1]
            ln = math.hypot(ex, ey) or 1.0
            nrm = (ey / ln, -ex / ln)
            if nrm[1] > 0.15:
                continue                              # its back (behind the front's glass)
            sc.quad_wall(p, q, z0_, z1_, wall_face("#FFD34D", nrm, 0.42), edge=(1.0, 0.9, 0.55, 0.5), lw=0.35, bias=-0.3)
        sc.poly([(x_, y_, z1_) for x_, y_ in pts], (1.0, 0.86, 0.4, 0.75), edge=(1.0, 0.95, 0.7, 0.9), lw=0.6, bias=-0.31)
        lifts.append((s, z1_))
    TH = (L.get("r30") or {}).get("theater")
    if TH and any(s["id"] == "OH" for _, s, _ in secs):
        opera_inside(sc, TH, f0, mpx)
    sc.draw(ax)
    if TH and any(s["id"] == "OH" for _, s, _ in secs):
        hx_, hy_ = TH["holo"]["x"], TH["holo"]["y"]
        hb, ht = sc.P(hx_, hy_, f0 + 1.0), sc.P(hx_, hy_, f0 + 1.0 + min(30.0, mpx(90.0)))
        for w_, a_ in ((9.0, 0.10), (5.0, 0.18), (2.0, 0.6)):        # the hologram's beam over the stage
            ax.plot([hb[0], ht[0]], [hb[1], ht[1]], color=(0.45, 0.95, 1.0, a_), linewidth=w_, solid_capstyle="round")
        ax.text(ht[0], ht[1] + 6.0 / (PX / W), "HOLOGRAM STAGE", color="#8FF3FF", fontsize=8.5, ha="center", va="bottom",
                fontweight="bold", family=FONT, path_effects=[pe.withStroke(linewidth=2.6, foreground=BG)])
    # the domes' wires over everything on their floors
    for s in domes:
        fz = floor_of(s, lv)
        hd = min(s["z1"] - (s["z0"] + 2.0), s["r"] * 0.9)
        for k_ in range(1, 6):                        # rings of latitude
            ph = math.radians(90.0 * k_ / 6.0)
            rr_ = s["r"] * math.cos(ph)
            zz = fz + hd * math.sin(ph)
            pts = [sc.P(s["x"] + rr_ * math.cos(2 * math.pi * i / 72), s["y"] + rr_ * math.sin(2 * math.pi * i / 72), zz) for i in range(73)]
            ax.plot([p_[0] for p_ in pts], [p_[1] for p_ in pts], color=(0.6, 0.9, 1.0, 0.22), linewidth=0.7)
        for k_ in range(12):                          # meridians
            th = 2 * math.pi * k_ / 12
            pts = [sc.P(s["x"] + s["r"] * math.cos(math.radians(90.0 * i / 24)) * math.cos(th),
                        s["y"] + s["r"] * math.cos(math.radians(90.0 * i / 24)) * math.sin(th),
                        fz + hd * math.sin(math.radians(90.0 * i / 24))) for i in range(25)]
            ax.plot([p_[0] for p_ in pts], [p_[1] for p_ in pts], color=(0.6, 0.9, 1.0, 0.2), linewidth=0.7)
        pts = [sc.P(s["x"] + s["r"] * math.cos(2 * math.pi * i / 96), s["y"] + s["r"] * math.sin(2 * math.pi * i / 96), fz) for i in range(97)]
        ax.plot([p_[0] for p_ in pts], [p_[1] for p_ in pts], color=(0.7, 0.95, 1.0, 0.5), linewidth=1.0)
    # ---- the labels: the bigger first; a name once per sector id
    halo = [pe.withStroke(linewidth=2.8, foreground=BG)]
    labels = {}
    for a_, s, k in secs:
        if k in ("lift", "ncart"):
            continue
        labels.setdefault(s["id"], (a_, s, k))
    ppx = PX / W
    placed = []                                       # the label boxes placed (pixels): the callouts keep clear of them

    def to_px(u, v):
        return (u - u0) * ppx, (v - (v1 - W)) * ppx

    def box_of(cx_, cy_, w_, h_, ha, va):
        x0_ = cx_ - w_ / 2.0 if ha == "center" else (cx_ if ha == "left" else cx_ - w_)
        y0_ = cy_ - h_ / 2.0 if va == "center" else (cy_ if va == "bottom" else cy_ - h_)
        return (x0_, y0_, x0_ + w_, y0_ + h_)

    def clear(b_):
        return all(b_[2] < q[0] or b_[0] > q[2] or b_[3] < q[1] or b_[1] > q[3] for q in placed) and \
            b_[0] > 4 and b_[2] < PX - 4 and b_[1] > 4 and b_[3] < PX - 120

    callouts = []                                     # (the sector, its name): names outside their floors (below)
    placed += [(0, PX - 120, 400, PX), (PX - 120, PX - 120, PX, PX), (0, 0, 340, 230), (PX - 360, 0, PX, 310)]  # the frame's
    for sid, (a_, s, k) in sorted(labels.items(), key=lambda kv: -kv[1][0]):
        x, y = centre_of(s)
        fz = floor_of(s, lv)
        name = s.get("name") or sid
        if k == "walk" and s["kind"] == "box":
            # a walkway's name beside it, along it (the strip itself is too thin to hold it)
            along_y = abs(s["y1"] - s["y0"]) > abs(s["x1"] - s["x0"])
            mid_far = 0.55
            if along_y:
                y = s["y0"] + (s["y1"] - s["y0"]) * (mid_far if abs(s["y1"] - CY) > abs(s["y0"] - CY) else 1 - mid_far)
                x = max(s["x0"], s["x1"]) + 9.0 * zoom
                rot = 90
            else:
                x = s["x0"] + (s["x1"] - s["x0"]) * (mid_far if abs(s["x1"] - CX) > abs(s["x0"] - CX) else 1 - mid_far)
                y = max(s["y0"], s["y1"]) + 9.0 * zoom / vw["ct"]
                rot = 0
            u_, v_ = sc.P(x, y, fz)
            ax.text(u_, v_, "%s  %s" % (sid, name), color="#E3ECF4", fontsize=9.5, ha="center", va="center", rotation=rot,
                    fontweight="bold", path_effects=halo, family=FONT)
            continue
        # the text: the id, and the name -- its part in brackets when it has one -- wrapped to fit; the size: the
        # biggest that fits inside the sector's floor as the picture shows it (its outline at a slant: a box round the
        # label's middle tried against it), the name dropped only when even small it would not fit
        if s["id"] == "OH" and TH:
            x, y = TH["frame"][0], sum(TH["foyer"]["y"]) / 2.0     # the opera's name on its foyer (the hall is drawn)
        if s["kind"] == "cyl" and any(math.hypot(centre_of(t[0])[0] - s["x"], centre_of(t[0])[1] - s["y"]) < s["r"] * 0.5 for t in lifts):
            y = s["y"] - 0.55 * s["r"]                # the lifts stand in its middle: the label in front of them
        u_, v_ = sc.P(x, y, fz)
        cpx = ((u_ - u0) * ppx, (v_ - (v1 - W)) * ppx)
        polys = [MPath([((pu - u0) * ppx, (pv - (v1 - W)) * ppx) for pu, pv in (sc.P(px_, py_, fz) for px_, py_ in pts_)])
                 for pts_, _ in outline(s)]
        poly = next((pp for pp in polys if pp.contains_point(cpx)), polys[0])
        short = name.split(" (")[-1].rstrip(")") if "(" in name and name.endswith(")") else name
        if len(short) < 5:
            short = name                              # "High Limit (VIP)": the whole name
        cands = [sid] + ["%s\n%s" % (sid, wrap(short, n_)) for n_ in (8, 10, 12, 14, 17, 22)]
        best = None
        for txt in dict.fromkeys(cands):
            lines = txt.split("\n")
            fs = fit_text(poly, cpx, max(len(l_) for l_ in lines), len(lines))
            score = (fs if fs >= 7.0 else -1.0) if len(lines) > 1 else fs - 4.0     # a name only where it reads
            if fs > 0 and (best is None or score > best[0] + 1e-6):
                best = (score, fs, txt)
        if best is None:
            best = (0.0, 4.8, sid)
        ax.text(u_, v_, best[2], color=INK, fontsize=best[1], ha="center", va="center", linespacing=1.05, path_effects=halo,
                family=FONT, fontweight="medium")
        lines_ = best[2].split("\n")
        placed.append(box_of(cpx[0], cpx[1], 0.8 * best[1] * max(len(l_) for l_ in lines_), 1.62 * best[1] * len(lines_),
                             "center", "center"))
        if len(lines_) == 1 and s["kind"] == "ring" and short and short != sid:
            callouts.append((s, short, fz))           # the name did not fit on the floor: beside the ring, outside it
    # the lifts' names over their shafts (one label for the three when they stand close together on the picture)
    LNAME = {"C0": "GRAND", "C6": "NORTH", "WL": "WEST"}
    tops = [(s, sc.P(*centre_of(s), ztop)) for s, ztop in lifts]
    if tops:
        us = [t[1][0] for t in tops]
        if (max(us) - min(us)) * ppx < 70.0:
            u_ = sum(us) / len(us)
            v_ = max(t[1][1] for t in tops)
            names = [LNAME[t[0]["id"]] for t in sorted(tops, key=lambda t: ("C0", "C6", "WL").index(t[0]["id"]))]
            ax.text(u_, v_ + 7.0 / ppx, ("  -  ".join(names) + (" LIFTS" if len(names) > 1 else " LIFT")), color="#FFD34D",
                    fontsize=8.5, ha="center", va="bottom", fontweight="bold", family=FONT,
                    path_effects=[pe.withStroke(linewidth=2.6, foreground=BG)])
        else:
            for s, (u_, v_) in tops:
                ax.text(u_, v_ + 7.0 / ppx, LNAME[s["id"]] + " LIFT", color="#FFD34D", fontsize=8.5, ha="center", va="bottom",
                        fontweight="bold", family=FONT, path_effects=[pe.withStroke(linewidth=2.6, foreground=BG)])
    # NCART's entrances on this level: a pin over the door in the line's colour
    pins = []
    for st in NC.get("stations", []):
        e = st.get("entrance") or {}
        dp = e.get("door_pos")
        if not dp or not (lv["z0"] <= dp[2] <= lv["z1"]):
            continue
        pins.append((MV.depth(vw, dp[0], dp[1], dp[2]), st, dp))
    pins.sort(key=lambda t: -t[0])
    for _, st, dp in pins:
        c_ = LINE_COLOR.get(st["line"], "#E8B04A")
        ub, vb = sc.P(dp[0], dp[1], dp[2])
        ut, vt = sc.P(dp[0], dp[1], dp[2] + mpx(PIN_PX))
        ax.add_patch(Ellipse((ub, vb), 9.0 / ppx, 9.0 * vw["ct"] / ppx, facecolor=(1, 1, 1, 0.0), edgecolor=c_, linewidth=1.4))
        ax.plot([ub, ut], [vb, vt], color=c_, linewidth=1.6, solid_capstyle="round")
        ax.add_patch(Circle((ut, vt), 7.5 / ppx, facecolor=c_, edgecolor=INK, linewidth=1.2, zorder=5))
        ax.text(ut, vt, "N", color="#06101C", fontsize=8, ha="center", va="center", fontweight="bold", family=FONT, zorder=6)
        ox, oy = dp[0] - CX, dp[1] - CY               # the name inwards of the door (the ring's open middle), on its floor
        rr_ = math.hypot(ox, oy) or 1.0
        ul, vl = sc.P(dp[0] - ox / rr_ * 40.0 * zoom, dp[1] - oy / rr_ * 40.0 * zoom, dp[2])
        ax.plot([ub, ul], [vb, vl], color=c_, linewidth=0.6, alpha=0.55)
        lx_, ly_ = to_px(ul, vl)
        placed.append(box_of(lx_, ly_, 0.8 * 8 * max(5, len(st["name"])), 1.62 * 8 * 2, "center", "center"))
        placed.append(box_of(*to_px(ut, vt), 18.0, 18.0, "center", "center"))
        ax.text(ul, vl, "NCART\n" + st["name"], color=c_, fontsize=8, ha="center", va="center", fontweight="bold", family=FONT,
                linespacing=1.0, path_effects=[pe.withStroke(linewidth=2.6, foreground=BG)], zorder=6)
    # the ring sectors' names that did not fit on their floors: outside the ring by their sector, clear of the others
    for s, short, fz in sorted(callouts, key=lambda t: -area_of(t[0])):
        am = math.radians((s["a0"] + s["a1"]) / 2.0)
        if s["a1"] - s["a0"] >= 359.0:
            am = 0.0
        bu, bv = sc.P(CX + s["r1"] * math.cos(am), CY + s["r1"] * math.sin(am), fz)
        bx_, by_ = to_px(bu, bv)
        dx_, dy_ = math.cos(am), math.sin(am) * vw["ct"]
        dl = math.hypot(dx_, dy_) or 1.0
        dx_, dy_ = dx_ / dl, dy_ / dl
        wall_px = (HULL_PX if s["r1"] >= 400.0 else PART_PX * 1.15) * max(0.0, math.sin(am))
        iu, iv = sc.P(CX + s["r0"] * math.cos(am), CY + s["r0"] * math.sin(am), fz)
        ix_, iy_ = to_px(iu, iv)
        txt = wrap(short, 14)
        lines_ = txt.split("\n")
        done_ = False
        # outside the ring first; inside it (its open middle) when the outside is taken
        for (ax_, ay_, sg) in ((bx_ + dx_ * 9.0, by_ + dy_ * 9.0 + wall_px, 1.0), (ix_ - dx_ * 9.0, iy_ - dy_ * 9.0, -1.0)):
            ha = "left" if sg * dx_ > 0.35 else ("right" if sg * dx_ < -0.35 else "center")
            va = "bottom" if sg * dy_ > 0.35 else ("top" if sg * dy_ < -0.35 else "center")
            for fs in ((10.0, 9.0, 8.0, 7.0) if s["r1"] >= 400.0 else (8.5, 7.5, 7.0)):
                b_ = box_of(ax_, ay_, 0.8 * fs * max(len(l_) for l_ in lines_), 1.62 * fs * len(lines_), ha, va)
                if clear(b_):
                    placed.append(b_)
                    ax.text(u0 + ax_ / ppx, (v1 - W) + ay_ / ppx, txt, color="#CFE3F1", fontsize=fs, ha=ha, va=va,
                            linespacing=1.0, family=FONT, fontweight="medium", path_effects=halo)
                    done_ = True
                    break
            if done_:
                break
    # the map boards: little lit posts
    for b_ in MAPS["boards"]:
        if lv["z0"] <= b_["z"] <= lv["z1"]:
            ub, vb = sc.P(b_["x"], b_["y"], b_["z"])
            ut, vt = sc.P(b_["x"], b_["y"], b_["z"] + mpx(12.0))
            ax.add_patch(Rectangle((ub - 3.2 / ppx, vb), 6.4 / ppx, vt - vb, facecolor="#7FD3FF", edgecolor=INK, linewidth=0.7, zorder=4))
            ax.add_patch(Ellipse((ub, vb), 12.0 / ppx, 12.0 * vw["ct"] / ppx, facecolor=(0.5, 0.83, 1.0, 0.25), edgecolor="none", zorder=3))
    # ---- the frame: title, legend, north, the levels' stack (pixels)
    axu = fig.add_axes([0, 0, 1, 1])
    axu.patch.set_alpha(0.0)
    axu.set_xlim(0, PX)
    axu.set_ylim(0, PX)
    axu.axis("off")
    axu.text(22, PX - 22, "CRYSTAL PALACE", color=INK, fontsize=26, ha="left", va="top", fontweight="bold", family=FONT)
    axu.text(24, PX - 64, lv["name"].upper(), color="#E8B04A", fontsize=18, ha="left", va="top", family=FONT, fontweight="medium")
    axu.text(24, PX - 96, "3D MAP  -  LEVEL %d OF %d" % (lvl_index + 1, len(MAPS["levels"])), color=MUTED, fontsize=10.5,
             ha="left", va="top", family=FONT)

    def cube(x, y, s_, col):
        """A little block in the legend (its front corner at x, y)."""
        ct = vw["ct"]
        topf = [(x - s_, y + s_ * 0.5 * ct), (x, y + s_ * ct), (x + s_, y + s_ * 0.5 * ct), (x, y)]
        left = [(x - s_, y + s_ * 0.5 * ct), (x, y), (x, y - s_ * 0.7), (x - s_, y + s_ * 0.5 * ct - s_ * 0.7)]
        right = [(x, y), (x + s_, y + s_ * 0.5 * ct), (x + s_, y + s_ * 0.5 * ct - s_ * 0.7), (x, y - s_ * 0.7)]
        axu.add_patch(Polygon(left, closed=True, facecolor=shade(col, 0.62), edgecolor="none"))
        axu.add_patch(Polygon(right, closed=True, facecolor=shade(col, 0.8), edgecolor="none"))
        axu.add_patch(Polygon(topf, closed=True, facecolor=mix(col, "#FFFFFF", 0.06), edgecolor=mix(col, "#FFFFFF", 0.5, 0.8), linewidth=0.6))

    leg = [("walk", "walkways and bridges"), ("room", "public areas"), ("staff", "staff only"), ("lift", "lifts")]
    for i, (k, t) in enumerate(leg[::-1]):
        yy_ = 40 + (i + 2) * 30
        cube(36, yy_ - 6, 11, FILL[k])
        axu.text(58, yy_, t, color=MUTED, fontsize=11, va="center", family=FONT)
    axu.plot([36, 36], [40 + 30 - 13, 40 + 30 + 4], color="#E8B04A", linewidth=1.6)
    axu.add_patch(Circle((36, 40 + 30 + 6), 6, facecolor="#E8B04A", edgecolor=INK, linewidth=0.9))
    axu.text(58, 40 + 30, "NCART entrance (the line's colour)", color=MUTED, fontsize=11, va="center", family=FONT)
    axu.add_patch(Rectangle((33, 40 - 9), 6, 16, facecolor="#7FD3FF", edgecolor=INK, linewidth=0.6))
    axu.text(58, 40, "map board", color=MUTED, fontsize=11, va="center", family=FONT)
    # north: an arrow lying on a disc of the floor
    nx_, ny_ = PX - 62, PX - 70
    axu.add_patch(Ellipse((nx_, ny_), 70, 70 * vw["ct"], facecolor=(0.3, 0.7, 1.0, 0.10), edgecolor=(0.6, 0.85, 1.0, 0.6), linewidth=1.0))
    axu.add_patch(Polygon([(nx_, ny_ + 30 * vw["ct"]), (nx_ - 9, ny_ - 4), (nx_, ny_ + 3), (nx_ + 9, ny_ - 4)], closed=True,
                          facecolor=INK, edgecolor="none"))
    axu.text(nx_, ny_ + 30 * vw["ct"] + 8, "N", color=INK, fontsize=14, ha="center", va="bottom", fontweight="bold", family=FONT)
    # the levels' stack (bottom right): every level a disc, this one lit
    lvls = sorted(MAPS["levels"], key=lambda l_: l_["floor"])
    bx, by, gap = PX - 140, 36, 26
    axu.text(bx, by + gap * len(lvls) + 26, "LEVELS", color=MUTED, fontsize=10, ha="center", va="bottom", family=FONT, fontweight="bold")
    for i, l_ in enumerate(lvls):
        cy_ = by + 14 + i * gap
        cur = l_["id"] == lv["id"]
        axu.add_patch(Ellipse((bx, cy_ - 3), 120, 34 * vw["ct"], facecolor=(0, 0, 0, 0.35), edgecolor="none"))
        axu.add_patch(Ellipse((bx, cy_), 120, 34 * vw["ct"], facecolor=(1.0, 0.83, 0.3, 0.9) if cur else (0.16, 0.38, 0.52, 0.55),
                              edgecolor=(1.0, 0.95, 0.75, 1.0) if cur else (0.55, 0.8, 1.0, 0.55), linewidth=1.2 if cur else 0.7))
        axu.text(bx - 70, cy_, l_["name"], color="#FFD34D" if cur else MUTED, fontsize=9 if not cur else 9.5, ha="right", va="center",
                 family=FONT, fontweight="bold" if cur else "normal", path_effects=[pe.withStroke(linewidth=2.2, foreground=BG)])
    full = canvas_rgb(fig)
    plt.close(fig)
    # a palette PNG: a fraction of the size for the game's download. 256 colours: 104 for the back's smooth blues (a
    # median cut of the back drawn alone: the glow's falloff in steps too small to see), the rest the whole picture's octree
    # (the small marks -- the boards' posts, the pins, the lifts -- keep their colours; r29's median cut merged them into
    # their neighbours); no dithering (it tripled the files)
    from PIL import Image
    back = Image.fromarray(draw_level(lv, lvl_index, back_only=True)).quantize(colors=104, method=Image.Quantize.MEDIANCUT)
    im = Image.fromarray(full)
    rest = im.quantize(colors=152, method=Image.Quantize.FASTOCTREE)
    pal = back.getpalette()[:104 * 3] + rest.getpalette()[:152 * 3]
    pim = Image.new("P", (1, 1))
    pim.putpalette(pal + [0] * (768 - len(pal)))
    q = im.quantize(palette=pim, dither=Image.Dither.NONE)
    out = []
    for base_ in (os.path.join(res_dir, "ui", "maps"), os.path.join(docs_dir, "maps")):
        path = os.path.join(base_, lv["id"] + ".png")
        q.save(path, optimize=True)
        out.append(path)
    return [s for _, s, _ in secs], out, vw


md = ["# Crystal Palace: the map", "",
      "One picture a level, drawn in 3D from this build's layout by `generator/gen_maps.py` (r36: seen from the south,",
      "looking north and down -- `generator/mapview.py`): every sector with its id and name as a floor with its walls, the",
      "walkways and bridges at their heights, the lifts as lit shafts, NCART's entrances as pins (in their line's colour)",
      "and the palace's map boards as posts. In the game the same pictures open at a map board (or NCART's route maps on",
      "the platforms) with **E**, or anywhere on the station with `/palacemap`; a marker shows where you are. North (+y)",
      "is up, away from you.", ""]
for i_lv, lv in enumerate(MAPS["levels"]):
    secs, paths, vw_ = draw_level(lv, i_lv)
    md.append("## %s" % lv["name"])
    md.append("")
    md.append("![%s](maps/%s.png)" % (lv["name"], lv["id"]))
    md.append("")
    md.append("| Id | Area | Notes |")
    md.append("|---|---|---|")
    done = set()
    for s in sorted(secs, key=lambda s_: s_["id"]):
        if s["id"] in done:
            continue
        done.add(s["id"])
        note = "staff only" if kind_of(s) == "staff" else ("NCART entrance" if s["id"].startswith("NCE") else ("NCART station hall" if s["id"].startswith("NCH") else ""))
        md.append("| %s | %s | %s |" % (s["id"], s.get("name") or "", note))
    nb = [b_ for b_ in MAPS["boards"] if lv["z0"] <= b_["z"] <= lv["z1"]]
    if nb:
        md.append("")
        md.append("Map boards here: " + ", ".join("%s (%s)" % (b_["id"], b_["where"]) for b_ in nb) + ".")
    md.append("")
    print("map: %s: %d sectors, 3D (tilt %.0f, heights x%.2f) -> %s" % (lv["id"], len(secs), vw_["t"], vw_["E"], ", ".join(paths)))
if NC.get("lines"):
    md.append("## NCART")
    md.append("")
    md.append("| Line | Stations (in the trains' order) |")
    md.append("|---|---|")
    stn = {s_["id"]: s_ for s_ in NC["stations"]}
    for l_ in NC["lines"]:
        md.append("| %s | %s |" % (l_["name"], ", ".join("%s %s" % (sid, stn[sid]["name"]) for sid in l_["stations"])))
    md.append("")
    md.append("The four lines are joined by the train elevator by the main lifts: from a station of one line to a station of")
    md.append("another, the ride goes round to the line's junction, under its south walkway to the elevator, up or down, and")
    md.append("out along the other line.")
    md.append("")
open(os.path.join(docs_dir, "MAP.md"), "w").write("\n".join(md) + "\n")
print("map: %d levels, MAP.md written" % len(MAPS["levels"]))
