"""Crystal Palace r5 (build5.py + build5_helpers/extra/new/space/shift): r4 plus roofs, sectors, TV poles, terrarium,
staff area, head admin room, Sky Port with a docked shuttle, the Earth in the windows, and the whole palace moved
out into space. Earlier notes (r3): luxury interiors INSIDE the station's two capsule rings, fitted to the measured hull.

Hull probe (station mesh alone, rays at -140 and -70 deg; both rings identical, floor zf):
  inner limit  r 381.7 (zf..zf+8) -> 390.3 (+13) -> 410.2 (+18) -> 409.9 (+21.7)
  outer limit  r 437.7 (+0.3) -> 442.8 (+3) -> 452.6 (+8) -> 456.5 (+13) -> 450.1 (+18) -> 441.4 (+21.7)
  => the box that stays inside the hull at every height is r 412..437, zf..zf+22 (rings L zf 4042.0, U 4190.5).
  The spoke at -90 does not reach into that box (down-ray grid -106..-74, both rings).
Seen from inside, the hull's floor, roof and inner side are back faces (not drawn): an open ceiling shows space,
the inner glass (r 412) shows the station core. The outer nose (purple band, ribs) IS drawn, so the outer wall
(r 437) is solid. Ring U's walking level is raised 1.5 m so pool basins stay above the hull floor.
  Ring L (walk 4042.02): club -150..-129 | casino -129..-96 | arrivals + lift -96..-84 | casino -84..-51 | sky lounge -51..-30
  Ring U (walk 4192.0):  hotel -150..-117 | spa -117..-96 | resort lobby + lift -96..-84 | pool deck + sky bar -84..-30
usage (run inside generator/): python3 build5.py base-station.ncwe ../world/crystal_palace.ncwe
"""
import copy
import math
import os
import sys
import uuid

from cp_kit import A, Project, place_anchor
from ncwe_builder import transform

src, dst = sys.argv[1], sys.argv[2]
p = Project(src)
CX, CY = -15000.0, -5000.0
R_IN, R_OUT = 412.0, 437.0
ZL, ZU = 4042.0, 4190.5
FL, FU = ZL + 0.02, ZU + 1.5
ROOF_L, ROOF_U = ZL + 22.0, ZU + 22.0
HU = ROOF_U - FU  # 20.5 m of room on ring U
DT = 1.5
ROWS = [412.0, 420.5, 428.5, 437.0]
LIFT_TH, LIFT_R, LIFT_ROW = -89.25, 432.75, 2
WIN = A["VILLA_WIN14"]
ARA = "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\"
# clean floor-to-ceiling Arasaka glass (3 m modules, stretched to about 3.6 m) and Arasaka pilasters
GLASS = {"path": ARA + "int_mlt_jp_arasaka_a_glass_wall_a_h600_l600.mesh", "min": (-3.0, -0.051, 0.0), "max": (0.0, 0.401, 6.0), "pref": 3.6}
PILASTER = {"path": ARA + "int_mlt_jp_arasaka_a_column_a_h400_l100_w200.mesh", "min": (-0.52, -1.001, 0.0), "max": (0.52, 1.003, 4.001)}
E = "ep1\\environment\\"
B = "base\\environment\\"
ORB_LIGHT = {"path": B + "architecture\\common\\int\\int_mlt_orbital_station_a\\int_mlt_orbital_station_a_ceiling_light_l600_w600.mesh",
             "min": (0, -6.0, -0.061), "max": (6.17, 0, 0.26)}
BENCH = {"path": B + "decoration\\misc\\various\\church_wooden_bench\\church_wooden_bench_a.mesh",
         "min": (-1.001, -0.333, 0), "max": (1.001, 0.333, 1.111)}
SCREEN = {"path": B + "architecture\\common\\int\\int_kts_casino_a\\int_kts_casino_a_screen_mf_w150_h100_aa.mesh",
          "min": (-1.5, 0.05, 0), "max": (0, 0.05, 1)}
PALM_LOW_F = {"path": B + "vegetation\\palms\\fan_palm\\fan_palm_low_a.mesh", "min": (-2.757, -2.756, -0.205), "max": (2.888, 2.763, 4.289)}
PALM_LOW_C = {"path": B + "vegetation\\palms\\canary_palm\\canary_palm_low.mesh", "min": (-4.183, -4.029, -0.098), "max": (4.184, 4.279, 8.661)}
CHAND = {"path": E + "architecture\\pacifica\\combat_zone\\boulevard_av\\combat_tower\\int_combat_tower_chandelier_ab.mesh",
         "min": (-4.473, -4.473, -7.754), "max": (4.473, 4.473, 1.151)}
PIANO = {"path": B + "decoration\\misc\\music\\piano\\piano_a.mesh", "min": (-0.982, -1.148, 0), "max": (0.988, 1.336, 2.095)}
LETTER = B + "decoration\\advertising\\signage\\konpeki_plaza_facade_logo\\konpeki_letters_%s.mesh"
GLOW = "horus_club_letters_emissive"
WARM, SOFT = 3000, 2700

# ------------------------------------------------------------------ start clean
for fid, f in list(p.outliner["Folders"].items()):
    if f["Name"].startswith("CP ") or f["Name"] in ("_TEST builder", "L0 Concourse", "Hotel elevator"):
        p.delete_folder_contents(fid)
        del p.outliner["Folders"][fid]
TEMPLATE_LIFT = None
for lid in list(p.d["Changes"]["Elevators"].keys()):
    TEMPLATE_LIFT = copy.deepcopy(p.d["Changes"]["Elevators"][lid])
    del p.d["Changes"]["Elevators"][lid]
    p.outliner["Entries"].pop(lid, None)
assert TEMPLATE_LIFT, "the source project must hold one elevator to copy"
for test_light in ("e:80404f68a1e04a9b860f68decb81d2e7", "e:fc6ad49949d247df937ae40b06d10d23"):
    p.delete(test_light)
# r5: the Earth was an entity (q201_q203_earth_globe.ent) scaled x1500 -- entity nodes are not scaled in game, so it
# showed about 1.5 m across, and it sat above the station where no window looks. build5_space.py rebuilds it from
# scaled meshes, north of the station and below the window line.
p.delete("e:c585515c7dda49b8a0b5dd26ed380d85")


# ------------------------------------------------------------------ polar helpers
def P(th, r):
    t = math.radians(th)
    return (CX + r * math.cos(t), CY + r * math.sin(t))


def tang(th):
    t = math.radians(th)
    return (-math.sin(t), math.cos(t))


def outw(th):
    t = math.radians(th)
    return (math.cos(t), math.sin(t))


def chord(r, dth=DT):
    return 2.0 * r * math.sin(math.radians(dth / 2.0))


def put(a, th, r, z, yaw_local=0.0, scale=1.0, app="default", name=None, anchor=(0, 0, 0), lx=0.0, ly=0.0, pitch=0.0):
    """Asset at polar (th, r) shifted lx along the CCW tangent and ly inwards. yaw_local 0: local +X runs CCW,
    local +Y points inwards (towards the glass and the station core); 90: +Y runs CW; -90: +Y runs CCW; 180: outwards."""
    x, y = P(th, r)
    t, o = tang(th), outw(th)
    x, y = x + t[0] * lx - o[0] * ly, y + t[1] * lx - o[1] * ly
    return place_anchor(p, a, anchor, (x, y, z), yaw=th + 90.0 + yaw_local, scale=scale, app=app, name=name, pitch=pitch)


def light(th, r, z, inten, rad, temp=None, color=None, name="light"):
    x, y = P(th, r)
    return p.light((x, y, z), inten, rad, temp=temp, color=color, name=name)


def box_polar(th, r, z0, z1, length, depth, name, yaw_local=0.0, preset="World Static"):
    x, y = P(th, r)
    return p.box((x, y, (z0 + z1) / 2.0), (length, depth, z1 - z0), yaw=th + 90.0 + yaw_local, name=name, preset=preset)


def chord_wall(pa, pb, z0, rows, face, app="default", name="wall", collision=True, coll_top=None, preset="World Static",
               coll_depth=0.3):
    """Modules along the straight line pa->pb, face pointing along `face` (unit, into the room). The collision box runs
    from the face coll_depth back."""
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    L = math.hypot(dx, dy)
    if L < 0.05:
        return
    d = (dx / L, dy / L)
    psi = math.degrees(math.atan2(face[1], face[0])) - 90.0
    X = (math.cos(math.radians(psi)), math.sin(math.radians(psi)))
    z = z0
    for a, h in rows:
        mlen, thick = -a["min"][0], a["max"][1]
        n = max(1, int(round(L / a.get("pref", mlen))))
        sx, sz = L / (n * mlen), h / (a["max"][2] - a["min"][2])
        for k in range(n):
            s = (pa[0] + d[0] * L * k / n, pa[1] + d[1] * L * k / n)
            e = (pa[0] + d[0] * L * (k + 1) / n, pa[1] + d[1] * L * (k + 1) / n)
            end = e if X[0] * d[0] + X[1] * d[1] > 0 else s
            place_anchor(p, a, (0, thick, a["min"][2]), (end[0], end[1], z), yaw=psi, scale=(sx, 1, sz), app=app, name=name)
        z += h
    if collision:
        top = coll_top if coll_top is not None else z
        mx, my = (pa[0] + pb[0]) / 2 - face[0] * coll_depth / 2, (pa[1] + pb[1]) / 2 - face[1] * coll_depth / 2
        p.box((mx, my, (z0 + top) / 2), (L, coll_depth, top - z0), yaw=math.degrees(math.atan2(d[1], d[0])), name=name + " collision",
              preset=preset)


def wall_rows(a, h, target):
    n = max(1, int(round(h / target)))
    return [(a, h / n)] * n


# r17: every doorway the walls leave open (radial_wall and wall_cut here, arc_wall_door in build6), with the meshes the
# call made: build17 gives each doorway that still stands at the end a real door. Recording changes nothing built.
DOORWAYS = []


def _new_ids(n0):
    return list(p.added)[n0:]


def radial_wall(th, z0, h, toward, r0=R_IN, r1=R_OUT, door=None, name="partition", a=None):
    """A solid wall h high across the ring at angle th; toward=+1 faces the CCW side, -1 the CW side.
    door=(r_a, r_b, height): an opening with a lintel above it."""
    a = a or A["AR_WALL"]
    t = tang(th)
    face = (t[0] * toward, t[1] * toward)
    rows = wall_rows(a, h, 5.0)
    if door is None:
        chord_wall(P(th, r0), P(th, r1), z0, rows, face, name=name)
        return
    ra, rb, dh = door
    n0 = len(p.added)
    chord_wall(P(th, r0), P(th, ra), z0, rows, face, name=name)
    chord_wall(P(th, rb), P(th, r1), z0, rows, face, name=name)
    if h - dh > 0.05:
        chord_wall(P(th, ra), P(th, rb), z0 + dh, wall_rows(a, h - dh, 5.0), face, name=name + " lintel")
    DOORWAYS.append({"src": "radial", "name": name, "pa": P(th, ra), "pb": P(th, rb), "z0": z0, "h": dh,
                     "face": face, "ids": _new_ids(n0)})


def partition(th, z0, h_ccw, h_cw, door=None, name="partition"):
    """Both faces of a wall between two zones: h_ccw high on the CCW side, h_cw on the CW side."""
    radial_wall(th, z0, h_ccw, +1, door=door, name=name)
    radial_wall(th, z0, h_cw, -1, door=door, name=name)


def segs(a0, a1):
    n = int(round((a1 - a0) / DT))
    return [(a0 + DT * k, a0 + DT * (k + 1)) for k in range(n)]


def cell_pieces(ln, w, hole, hy=0.0):
    """The cell [-ln/2, ln/2] x [-w/2, w/2] (tangent, inward) as rectangles (cx, cy, sx, sy), minus a square hole
    of side `hole` centred at (0, hy)."""
    if not hole:
        return [(0.0, 0.0, ln, w)]
    h = hole / 2.0
    lo, hi = (hy - h) - (-w / 2.0), (w / 2.0) - (hy + h)
    return [((-ln / 2 - h) / 2, 0.0, ln / 2 - h, w), ((ln / 2 + h) / 2, 0.0, ln / 2 - h, w),
            (0.0, (-w / 2 + hy - h) / 2, 2 * h, lo), (0.0, (hy + h + w / 2) / 2, 2 * h, hi)]


def cell_box(m, r_c, lx, ly, z0, z1, sx, sy, name):
    x, y = P(m, r_c)
    t, o = tang(m), outw(m)
    p.box((x + t[0] * lx - o[0] * ly, y + t[1] * lx - o[1] * ly, (z0 + z1) / 2), (sx, sy, z1 - z0), yaw=m + 90.0, name=name)


def merged_boxes(m, spans, z0, z1, name):
    """One collision slab per run of touching radial spans in a segment."""
    runs = []
    for a, b in sorted(spans):
        if runs and a <= runs[-1][1] + 1e-6:
            runs[-1][1] = max(runs[-1][1], b)
        else:
            runs.append([a, b])
    for a, b in runs:
        cell_box(m, (a + b) / 2.0, 0.0, 0.0, z0, z1, chord(b) + 0.05, b - a, name)


def pilasters(F, a0, a1, h, skip=(), name="pilaster", light_every=3, temp=WARM, r_out=None):
    """Arasaka columns against the outer wall at every segment boundary inside a0..a1, with wall-wash lights."""
    for j in range(1, int(round((a1 - a0) / DT))):
        th = a0 + DT * j
        if any(lo <= th <= hi for lo, hi in skip):
            continue
        ro = r_out or R_OUT
        put(PILASTER, th, ro - 0.52, F, yaw_local=90.0, scale=(1.0, 1.0, h / 4.001), name=name)
        box_polar(th, ro - 0.52, F, F + h, 2.0, 1.04, name + " collision")
        if j % light_every == 0:
            light(th, ro - 2.0, F + 1.2, 900, 9, temp=temp, name="wall wash")


OPENINGS = []  # (x_lo, x_hi, z_lo, z_hi, side): doorways cut into inner walls where a corridor or bridge arrives;
#                side -1: the south half of the rings (y < CY), +1: the north half (r6c: the North Lift's walkways)


def wall_cut(pa, pb, z0, h, a, target, face, app="default", name="wall"):
    """chord_wall from pa to pb, minus any OPENINGS the chord crosses (corridors run along y, so cut by x; an
    opening only cuts walls on its own side of the axis)."""
    top = z0 + h
    side = -1 if (pa[1] + pb[1]) / 2.0 < CY else 1
    for x_lo, x_hi, oz0, oz1, o_side in OPENINGS:
        if o_side != side or oz1 <= z0 or oz0 >= top or abs(pb[0] - pa[0]) < 1e-6:
            continue
        t1, t2 = sorted(((x_lo - pa[0]) / (pb[0] - pa[0]), (x_hi - pa[0]) / (pb[0] - pa[0])))
        if t2 <= 0.0 or t1 >= 1.0:
            continue
        t1, t2 = max(t1, 0.0), min(t2, 1.0)
        at = lambda t: (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t)
        lo, hi = max(oz0, z0), min(oz1, top)
        n0 = len(p.added)
        if lo - z0 > 0.05:
            chord_wall(pa, pb, z0, wall_rows(a, lo - z0, target), face, app=app, name=name)
        if t1 > 0.002:
            chord_wall(pa, at(t1), lo, wall_rows(a, top - lo, target), face, app=app, name=name)
        if t2 < 0.998:
            chord_wall(at(t2), pb, lo, wall_rows(a, top - lo, target), face, app=app, name=name)
        if top - hi > 0.05:
            chord_wall(at(t1), at(t2), hi, wall_rows(a, top - hi, target), face, app=app, name=name + " lintel")
        DOORWAYS.append({"src": "cut", "name": name, "pa": at(t1), "pb": at(t2), "z0": lo, "h": hi - lo, "face": face,
                         "glass": "glass" in a["path"], "ids": _new_ids(n0)})
        return
    chord_wall(pa, pb, z0, wall_rows(a, h, target), face, app=app, name=name)


def shell(F, a0, a1, floor_app, ceiling="light", height=22.0, rows=ROWS, inner="glass", name="ring",
          floor_hole=None, ceiling_hole=None, lid=None, r_in=None, r_out=None, lift_th=None):
    """Floor, ceiling and both long walls of one stretch of a ring (r 412..437) with their collision.
    height: room height above F. ceiling 'none' leaves the room open to space; lid: z of an invisible
    collision lid for open rooms (the hull itself has no collision). lift_th: the ring elevator the holes are
    for (default the south one at LIFT_TH)."""
    cz = F + height
    hole_th = LIFT_TH if lift_th is None else lift_th
    nrow = len(rows) - 1
    for k, (s0, s1) in enumerate(segs(a0, a1)):
        m = (s0 + s1) / 2.0
        mm = 0.006 * (k % 2)  # alternate a few mm so overlapping tile edges never flicker
        floor_spans, ceil_spans = [], []
        for i in range(nrow):
            r_lo, r_hi = rows[i], rows[i + 1]
            e_lo = r_lo - (0.15 if i == 0 else 0.0)   # slide under the glass
            e_hi = r_hi + (0.25 if i == nrow - 1 else 0.0)  # and under the outer wall
            w, r_c = e_hi - e_lo, (e_lo + e_hi) / 2.0
            ln = chord(e_hi) + 0.05
            app = floor_app(m, (r_lo + r_hi) / 2.0) if callable(floor_app) else floor_app
            at_lift = abs(m - hole_th) < 0.01 and i == LIFT_ROW
            fh = 4.4 if (floor_hole and at_lift) else None
            ch = 4.4 if (ceiling_hole and at_lift) else None
            hy = r_c - LIFT_R
            if app is not None:
                for cx, cy, sx, sy in cell_pieces(ln, w, fh, hy):
                    put(A["AR_FLOOR"], m, r_c, F + mm, scale=(sx / 6.0, sy / 6.0, 1), app=app, lx=cx, ly=cy,
                        name=name + " floor", anchor=(-3, -3, 0.003))
                if fh:
                    for cx, cy, sx, sy in cell_pieces(ln, w, fh, hy):
                        cell_box(m, r_c, cx, cy, F - 1.0, F, sx, sy, name + " floor collision")
                else:
                    floor_spans.append((e_lo, e_hi))
            if ceiling != "none":
                for cx, cy, sx, sy in cell_pieces(ln, w, ch, hy):
                    if ceiling == "light":
                        put(ORB_LIGHT, m, r_c, cz + mm, scale=(sx / 6.17, sy / 6.0, 1), lx=cx, ly=cy, name=name + " ceiling",
                            anchor=(3.085, -3, -0.061))
                    elif ceiling == "dark":
                        put(A["AR_FLOOR"], m, r_c, cz + mm, scale=(sx / 6.0, sy / 6.0, 1), app="matte", lx=cx, ly=cy,
                            name=name + " ceiling", anchor=(-3, -3, 0.003), pitch=180)
                    elif ceiling == "villa":
                        put(A["VILLA_CEIL"], m, r_c, cz + mm, scale=(sx / 6.0, sy / 6.0, 1), lx=cx, ly=cy,
                            name=name + " ceiling", anchor=(-3, -3, 0))
                if ch:
                    for cx, cy, sx, sy in cell_pieces(ln, w, ch, hy):
                        cell_box(m, r_c, cx, cy, cz, cz + 1.0, sx, sy, name + " ceiling collision")
                else:
                    ceil_spans.append((e_lo, e_hi))
            elif lid is not None:
                ceil_spans.append((e_lo, e_hi))
        merged_boxes(m, floor_spans, F - 1.0, F, name + " floor collision")
        if ceiling != "none":
            merged_boxes(m, ceil_spans, cz, cz + 1.0, name + " ceiling collision")
        elif lid is not None:
            merged_boxes(m, ceil_spans, lid, lid + 1.0, name + " lid collision")
        o = outw(m)
        ri, ro = r_in or R_IN, r_out or R_OUT
        chord_wall(P(s0, ro), P(s1, ro), F, wall_rows(A["AR_WALL"], height, 5.0), (-o[0], -o[1]), name=name + " outer wall")
        if inner == "glass":
            wall_cut(P(s0, ri), P(s1, ri), F, height, GLASS, 11.0 if height > 14 else height, (o[0], o[1]), name=name + " glass")
        else:
            wall_cut(P(s0, ri), P(s1, ri), F, height, A["AR_WALL"], 5.0, (o[0], o[1]), name=name + " inner wall")


def pool_side(pa, pb, face, bottom, depth, name):
    """Pool-kit wall planes (the plane shows its local +X side) along pa->pb, 6 m pieces, facing `face`."""
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    L = math.hypot(dx, dy)
    d = (dx / L, dy / L)
    yaw = math.degrees(math.atan2(face[1], face[0]))
    Y = (-math.sin(math.radians(yaw)), math.cos(math.radians(yaw)))
    n = max(1, int(round(L / 6.0)))
    for k in range(n):
        s = (pa[0] + d[0] * L * k / n, pa[1] + d[1] * L * k / n)
        e = (pa[0] + d[0] * L * (k + 1) / n, pa[1] + d[1] * L * (k + 1) / n)
        start = s if Y[0] * d[0] + Y[1] * d[1] > 0 else e
        place_anchor(p, A["POOL_WALL"], (-0.2, 0, 0), (start[0], start[1], bottom), yaw=yaw, scale=(1, L / n / 3.0, depth),
                     name=name + " side")


def polar_pool(a0, a1, r0, r1, z, depth=1.2, light_color=(0.35, 0.78, 1.0), light_every=2, name="pool"):
    """A basin over angles a0..a1 and radii r0..r1, one water sheet and floor tile per 1.5-degree cell."""
    bottom = z - depth
    for j, (s0, s1) in enumerate(segs(a0, a1)):
        m = (s0 + s1) / 2.0
        ln = chord(r1, s1 - s0) + 0.04
        w = r1 - r0
        put(A["POOL_FLOOR"], m, (r0 + r1) / 2, bottom, scale=(ln / 3.0, w / 3.0, 1), anchor=(-1.5, 1.5, 0),
            name=name + " floor")
        put(A["WATER"], m, (r0 + r1) / 2, z - 0.1, scale=(ln / 44.322, w / 68.563, 1), name=name + " water")
        o = outw(m)
        for rr, f in ((r1, (-o[0], -o[1])), (r0, (o[0], o[1]))):  # tiled basin sides along the arc, facing the water
            pool_side(P(s0, rr), P(s1, rr), f, bottom, depth, name)
        box_polar(m, (r0 + r1) / 2, bottom - 0.5, bottom, chord(r1) + 0.2, w, name + " bottom collision")
        for rr, sgn in ((r1, 1), (r0, -1)):  # arc sides: collision from the bottom to the deck
            box_polar(m, rr + sgn * 0.15, bottom - 0.5, z, chord(rr) + 0.2, 0.3, name + " side collision")
        if j % light_every == light_every // 2:
            light(m, (r0 + r1) / 2, bottom + 0.35, 700, 9, color=light_color, name=name + " light")
    for th, tw in ((a0, 1), (a1, -1)):
        t = tang(th)
        pool_side(P(th, r0), P(th, r1), (t[0] * tw, t[1] * tw), bottom, depth, name)
        x0, y0 = P(th, (r0 + r1) / 2)
        p.box((x0 - t[0] * tw * 0.15, y0 - t[1] * tw * 0.15, bottom + depth / 2 - 0.25), (r1 - r0, 0.3, depth + 0.5),
              yaw=th, name=name + " end collision")   # r11: up to the deck (was 0.25 m above it)


def in_box(th, r, boxes):
    return any(b[0] - 0.01 <= th <= b[1] + 0.01 and b[2] - 0.01 <= r <= b[3] + 0.01 for b in boxes)


def sign_polar(text, th_center, r, z, scale, app=GLOW, facing="in", name="sign"):
    """Konpeki letters standing at radius r. facing='in': read from inside the room looking at the outer wall."""
    widths = 0.19 * scale + 0.3
    total = sum(widths if ch != " " else 0.16 * scale for ch in text)
    arc = total / r  # radians
    sign_dir = 1 if facing == "out" else -1
    th = th_center - sign_dir * math.degrees(arc) / 2
    for ch in text:
        step = widths if ch != " " else 0.16 * scale
        mid = th + sign_dir * math.degrees(step / 2 / r)
        if ch != " ":
            put({"path": LETTER % ch.lower(), "min": (0, 0, 0), "max": (0, 0, 0)}, mid, r, z,
                yaw_local=180.0 if facing == "out" else 0.0, scale=scale, app=app, name=name + " " + ch)
        th += sign_dir * math.degrees(step / r)


def sign_skip(text, th_center, scale, r=R_OUT - 0.5, pad=0.35):
    """The angles a sign covers, padded: no pilaster may stand in front of its letters."""
    total = sum(0.19 * scale + 0.3 if ch != " " else 0.16 * scale for ch in text)
    half = math.degrees(total / r) / 2.0
    return (th_center - half - pad, th_center + half + pad)


def lounge(th, r, z, yaw_local=0.0, name="lounge"):
    """Two sofas face to face across a low table."""
    for d, ry in ((2.3, 180.0), (-2.3, 0.0)):
        c, s = math.cos(math.radians(yaw_local)), math.sin(math.radians(yaw_local))
        put(A["SOFA_NK"], th, r, z, yaw_local=yaw_local + ry, lx=-s * d, ly=c * d, name=name + " sofa")
    put(A["LOW_TABLE"], th, r, z, yaw_local=yaw_local, name=name + " table")


def lounge_view(th, r, z, name="view lounge"):
    """A sofa with its back to the room facing the glass, a low table and two side sofas: a U open to the view."""
    put(A["SOFA_NK"], th, r, z, yaw_local=0.0, name=name + " sofa")
    put(A["LOW_TABLE"], th, r, z, ly=1.8, name=name + " table")
    put(A["SOFA_NK_B"], th, r, z, yaw_local=-90.0, lx=-2.7, ly=1.8, name=name + " sofa")
    put(A["SOFA_NK_B"], th, r, z, yaw_local=90.0, lx=2.7, ly=1.8, name=name + " sofa")


def palm(th, r, z, big=False):
    put(A["PLANTER"], th, r, z, app="gold_like", anchor=(0.915, 0.915, 0), name="planter")
    put(PALM_LOW_C if big else PALM_LOW_F, th, r, z + 1.1, yaw_local=(th * 37) % 360, name="palm")


def chandelier(th, r, ceil_z, scale=1.0, inten=2600, lit=True):
    put(CHAND, th, r, ceil_z - 1.151 * scale, scale=scale, name="chandelier")
    if lit:
        light(th, r, ceil_z - 7.0 * scale, inten, 16 * scale + 6, temp=2700, name="chandelier light")


def screen_outer(th, z, w, h, name="video wall"):
    """A casino screen on the outer wall, facing into the room."""
    put(SCREEN, th, R_OUT - 0.12, z, scale=(w / 1.5, 1, h), anchor=(-0.75, 0.05, 0), name=name)


def bar_run(th0, th1, r, z, app="default", name="bar"):
    """Bar counter modules (2 m, long axis local +Y) along the chord th1 -> th0 at radius r, local +X facing inwards."""
    pa, pb = P(th1, r), P(th0, r)
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    L = math.hypot(dx, dy)
    d = (dx / L, dy / L)
    n = max(1, int(round(L / 2.0)))
    yaw = math.degrees(math.atan2(-d[0], d[1]))
    for k in range(n):
        s = (pa[0] + d[0] * L * k / n, pa[1] + d[1] * L * k / n)
        place_anchor(p, A["BAR"], (0, 0, 0), (s[0], s[1], z), yaw=yaw, scale=(1, L / n / 2.003, 1), app=app, name=name)
    m = (th0 + th1) / 2.0
    box_polar(m, r - 0.2, z, z + 1.1, L, 0.7, name + " collision")


def lift(name, th, r, z0, floors):
    lid = "l:" + uuid.uuid4().hex
    e = copy.deepcopy(TEMPLATE_LIFT)
    x, y = P(th, r)
    # doors open towards -Y at yaw 0; th - 90 turns them inwards, towards the glass
    e.update({"Id": lid, "Name": name, "Position": {"X": round(x, 3), "Y": round(y, 3), "Z": round(z0, 3)},
              "Yaw": round(th - 90.0, 3), "Floors": [{"Height": round(h, 3), "Name": n, "Door": True} for h, n in floors],
              "Speed": 14, "StartFloor": 0})
    p.d["Changes"]["Elevators"][lid] = e
    p.outliner["Entries"][lid] = {"Folder": p.folder_id, "Color": None, "Order": 0, "Label": None, "Hidden": False,
                                  "Locked": False, "IsEmpty": False}
    return lid


exec(open("build5_helpers.py").read())

# Grand Lift corridors: x range of every walkway that runs south from the station axis
CX0, CX1 = -15001.5, -14993.5
SPOKE_L_Z, SPOKE_U_Z = 4055.0, FU          # spoke beams: ring L z 4054.8-4065.2, ring U z 4190.85-4201.25
OPENINGS += [(CX0, CX1, SPOKE_L_Z - 0.05, SPOKE_L_Z + 8.9, -1), (CX0, CX1, SPOKE_U_Z - 0.05, SPOKE_U_Z + 8.8, -1)]
# r6c: the North Lift's walkways reach the north halves of both rings (build6.py builds them; the shells there are
# built later, so their glass is cut here already): ring L at x XB0..XB1, ring U at x XU0..XU1
XB0, XB1 = -15006.5, -14998.5
XU0, XU1 = -14999.5, -14991.5
OPENINGS += [(XB0, XB1, SPOKE_L_Z - 0.05, SPOKE_L_Z + 8.9, 1), (XU0, XU1, SPOKE_U_Z - 0.05, SPOKE_U_Z + 8.8, 1)]

# ================================================================== RING L: casino ring (walk FL)
DOOR_L = (420.5, 428.5, 7.0)  # 8 m wide, 7 m high

p.folder("CP L1 Arrivals", "#4FB8B0")
shell(FL, -96, -84, "mikoshi_white", ceiling="light", height=22.0, name="arrivals",
      floor_hole=True, ceiling_hole=True)
partition(-96.0, FL, 22.0, 12.0, door=DOOR_L, name="arrivals west wall")
partition(-84.0, FL, 12.0, 22.0, door=DOOR_L, name="arrivals east wall")
pilasters(FL, -96, -84, 22.0, skip=[sign_skip("CRYSTAL PALACE", -90.5, 6)], name="arrivals pilaster", light_every=2, temp=4200)
lift("Ring elevator", LIFT_TH, LIFT_R, FL, [(0.0, "Casino ring"), (FU - FL, "Resort ring")])
put(A["MARBLE_TABLE"], -93.0, 431.5, FL, name="reception desk")
box_polar(-93.0, 431.5, FL, FL + 0.95, 7.6, 2.9, "reception collision")
sign_polar("CRYSTAL PALACE", -90.5, R_OUT - 0.5, FL + 12.5, 6, name="arrivals sign")
for th, r in ((-94.5, 424.5), (-91.8, 429.0), (-85.5, 424.5)):
    chandelier(th, r, FL + 22.0, 1.0, 3200)
for th in (-93.5, -86.5):
    lounge_view(th, 416.5, FL, "arrivals lounge")
put(PIANO, -86.8, 426.0, FL, yaw_local=200.0, name="grand piano")
box_polar(-86.8, 426.0, FL, FL + 1.0, 2.2, 2.6, "piano collision")
for th in (-95.3, -84.7):
    palm(th, 414.5, FL, big=True)
    palm(th, 434.0, FL, big=True)
for th in (-94.0, -90.0, -86.0):
    for r in (417.0, 432.0):
        light(th, r, FL + 19.0, 3000, 18, temp=4200, name="arrivals light")
light(-90.5, 433.0, FL + 14.0, 1800, 10, temp=4200, name="sign light")

p.folder("CP L2 Casino", "#D9C24A")
L2_TABLES = []                  # r21: the casino halls' game tables (kind, pose), for the table games
CASINO_BAR_K = (2, 6, 9)        # r6c: these slot islands became island bars (build6.py)
CASINO_OFFICE_K = (0, 1)        # r6c: the west casino's first two islands made room for its back office (build6.py)
for a0, a1 in ((-129.0, -96.0), (-84.0, -51.0)):
    shell(FL, a0, a1, lambda m, r: "mikoshi_white" if r < 420.5 else "mikoshi_red", ceiling="dark", height=12.0,
          name="casino")
    mid = (a0 + a1) / 2.0
    for k in range(12):  # slot islands near the outer wall: two rows back to back, 12 machines each
        if k in CASINO_BAR_K or (a0 < -100.0 and k in CASINO_OFFICE_K):
            continue
        th = a0 + 1.375 + 2.75 * k
        for m_ in range(6):
            lx = -4.5 + 1.5 * m_
            put(A["SLOTS"], th, 432.5, FL, yaw_local=0, lx=lx + 1.5, ly=-0.298, name="slots")
            put(A["SLOTS"], th, 432.5, FL, yaw_local=180, lx=lx, ly=0.298, name="slots")
        box_polar(th, 432.5, FL, FL + 2.3, 9.0, 1.3, "slots collision")
        if k % 2 == 0:
            light(th + 1.375, 432.5, FL + 5.0, 1500, 11, color=(0.8, 0.35, 1.0), name="slots light")
    for k in range(12):  # table games in two staggered rows under a line of chandeliers
        for row, (r_t, off) in enumerate(((422.0, 1.375), (427.0, 2.75))):
            th = a0 + off + 2.75 * k
            if th >= a1 - 0.5 or (a0 < -100.0 and row == 1 and k in CASINO_OFFICE_K):
                continue
            a = (A["ROULETTE"], A["BLACKJACK"], A["CRAPS"])[(k + row) % 3]
            put(a, th, r_t, FL, yaw_local=90 if (k + row) % 3 == 2 else 0, name="table")
            # r21: the table games play here too (standing: no stools in this hall) -- build21_games.py
            L2_TABLES.append({"kind": ("roulette", "blackjack", "craps")[(k + row) % 3], "th": th, "r": r_t, "z": FL,
                              "yaw": th + 90.0 + (90.0 if (k + row) % 3 == 2 else 0.0), "hall": "west" if a0 < -100.0 else "east"})
            # r21: the collision fits the table (as in the Galleria Casino) so the players' places round it stay free:
            # roulette 3.2 x 1.7 (the wheel's housing outwards), blackjack 2.2 x 1.97 round the felt (inwards of the
            # dealer's edge on the pivot), craps 4.0 x 2.1 (its long side along the ring)
            _kt = (k + row) % 3
            if _kt == 0:
                box_polar(th, r_t + 0.136, FL, FL + 1.1, 3.2, 1.7, "table collision")
            elif _kt == 1:
                box_polar(th, r_t - 0.966, FL, FL + 0.85, 2.2, 1.972, "table collision")
            else:
                box_polar(th, r_t, FL, FL + 1.15, 4.0, 2.1, "table collision")
        chandelier(a0 + 2.0625 + 2.75 * k, 424.5, FL + 12.0, 0.6, 2600, lit=(k % 2 == 0))
    for k in range(6):  # lounges along the glass, palms between them (r6c: every other palm made room for a glass bar)
        lounge_view(a0 + 2.75 + 5.5 * k, 416.5, FL, "casino lounge")
        if k % 2 == 1:
            palm(a0 + 5.5 + 5.5 * k - (0.6 if k == 5 else 0.0), 414.2, FL)
    sign_polar("CASINO", mid, R_OUT - 0.5, FL + 6.5, 5, name="casino sign")
    for th in (mid - 9.0, mid + 9.0):
        screen_outer(th, FL + 4.0, 9.0, 5.0)
    pilasters(FL, a0, a1, 12.0, skip=[(mid - 10.0, mid - 8.0), (mid + 8.0, mid + 10.0), sign_skip("CASINO", mid, 5)],
              name="casino pilaster")
    for k in range(3):
        light(a0 + 5.5 + 11.0 * k, 416.0, FL + 10.0, 1500, 12, temp=SOFT, name="glass lounge light")

p.folder("CP L3 Nightclub", "#DE6FB4")
DANCE = (-145.5, -136.5, 420.5, 428.5)
shell(FL, -150, -129, lambda m, r: "mikoshi_red" if in_box(m, r, [DANCE]) else "matte", ceiling="dark", height=12.0,
      name="club")
# r21: the way into Cloud Nine (build21_clouds). r22 (the owner, 2026-11-17: "fix cloud nine door and door way being right
# againts the window it doesnt look right"): it stood 0.15 m from the glass (r 412.15..413.95, the DJ stage filling
# 414..435); the stage now starts at 418 and the doorway stands between the glass and the stage, 2.1 m from each.
CLUB_CN_DOOR = (414.1, 415.9, 2.8)
STAGE_R0, STAGE_R1 = 418.0, 435.0
radial_wall(-150.0, FL, 12.0, +1, door=CLUB_CN_DOOR, name="club end wall")
partition(-129.0, FL, 12.0, 12.0, door=(420.5, 428.5, 6.0), name="club entrance wall")
pilasters(FL, -150, -129, 12.0, skip=[sign_skip("PALACE", -139.0, 5)], name="club pilaster", light_every=4, temp=2200)
_stage_n = 3
_stage_l = (STAGE_R1 - STAGE_R0) / _stage_n
_stage_m = (STAGE_R0 + STAGE_R1) / 2.0
for i in range(_stage_n):  # DJ stage against the end wall
    put(A["AR_FLOOR"], -148.5, STAGE_R0 + _stage_l * (i + 0.5), FL + 1.2, scale=(chord(437, 3.0) / 6.0, _stage_l / 6.0, 1),
        app="mikoshi_red", anchor=(-3, -3, 0.003), name="stage floor")
box_polar(-148.5, _stage_m, FL, FL + 1.2, chord(437, 3.0), STAGE_R1 - STAGE_R0, "stage collision")
chord_wall(P(-147.0, STAGE_R0), P(-147.0, STAGE_R1), FL, [(A["AR_WALL2"], 1.2)], tang(-147.0), name="stage front", collision=False)
for _r_s, _f_s in ((STAGE_R0, -1.0), (STAGE_R1, 1.0)):        # r22: the stage's two ends closed (the floor slab showed its edge)
    _o_s = outw(-148.5)
    chord_wall(P(-150.0, _r_s), P(-147.0, _r_s), FL, [(A["AR_WALL2"], 1.2)], (_o_s[0] * _f_s, _o_s[1] * _f_s), name="stage side",
               collision=False)
put(A["MARBLE_TABLE"], -148.6, _stage_m, FL + 1.2, yaw_local=90, name="dj desk")
for lx in (-1.6, 1.6):
    put(A["DJ"], -148.6, _stage_m, FL + 1.2 + 0.914, yaw_local=90, ly=lx, app="black", name="dj set")
put(SCREEN, -149.92, _stage_m, FL + 3.0, yaw_local=-90, scale=(16.0 / 1.5, 1, 7.0), anchor=(-0.75, 0.05, 0), name="dj screen")
bar_run(-141.5, -136.5, 434.6, FL, app="purple", name="club bar")
for th in (-146.0, -141.0, -136.0, -131.5):
    lounge_view(th, 416.5, FL, "vip booth")
    light(th, 416.5, FL + 4.0, 700, 7, color=(0.6, 0.2, 1.0), name="booth light")
for k, col in enumerate([(1.0, 0.1, 0.8), (0.1, 0.9, 1.0), (0.6, 0.2, 1.0), (0.2, 0.4, 1.0), (1.0, 0.2, 0.5), (0.2, 1.0, 0.7)]):
    light(-144.0 + 3.0 * (k % 3) + 1.5 * (k // 3), 422.5 + 4.0 * (k // 3), FL + 10.5, 2600, 11, color=col, name="dance light")
light(-139.0, 434.0, FL + 4.0, 1200, 10, temp=WARM, name="club bar light")
sign_polar("PALACE", -139.0, R_OUT - 0.5, FL + 5.0, 5, app="moth_bar_red", name="club sign")

p.folder("CP L4 Sky lounge", "#D9C24A")
shell(FL, -51, -30, "default", ceiling="villa", height=12.0, name="sky lounge")
partition(-51.0, FL, 12.0, 12.0, door=DOOR_L, name="sky lounge entrance wall")
partition(-30.0, FL, 22.0, 12.0, door=DOOR_L, name="terrarium gate wall")   # r5: the terrarium lies beyond
pilasters(FL, -51, -30, 12.0, skip=[sign_skip("SKY LOUNGE", -41.0, 4.5)], name="sky lounge pilaster")
bar_run(-44.0, -38.0, 434.6, FL, app="Metal", name="sky lounge bar")
light(-41.0, 434.0, FL + 4.0, 1400, 11, temp=WARM, name="bar light")
for th in (-48.0, -43.5, -39.0, -34.5):
    lounge_view(th, 416.5, FL, "sky lounge")
put(PIANO, -32.5, 424.5, FL, yaw_local=160.0, name="grand piano")
box_polar(-32.5, 424.5, FL, FL + 1.0, 2.2, 2.6, "piano collision")
for th in (-45.0, -37.0):
    chandelier(th, 424.5, FL + 12.0, 0.7, 2200)
for th in (-48.75, -41.25, -32.25):
    palm(th, 433.5, FL, big=True)
sign_polar("SKY LOUNGE", -41.0, R_OUT - 0.5, FL + 6.0, 4.5, name="sky lounge sign")

# ================================================================== RING U: resort ring (walk FU, 1.5 m over the hull floor)
p.folder("CP U1 Resort lobby", "#4FB8B0")
shell(FU, -96, -84, "mikoshi_white", ceiling="none", height=HU, name="resort lobby", floor_hole=True, lid=ROOF_U)
roof_polar(-96, -84, ROOF_U - 0.3, ROWS, name="resort lobby glass roof")
partition(-96.0, FU, HU, 9.0, door=(420.5, 428.5, 6.0), name="spa entrance wall")
pilasters(FU, -96, -84, HU, skip=[sign_skip("RESORT AND SPA", -90.5, 5)], name="resort pilaster", light_every=2, temp=4200)
put(A["MARBLE_TABLE"], -93.0, 431.5, FU, name="resort desk")
box_polar(-93.0, 431.5, FU, FU + 0.95, 7.6, 2.9, "resort desk collision")
sign_polar("RESORT AND SPA", -90.5, R_OUT - 0.5, FU + 9.0, 5, name="resort sign")
for th in (-93.5, -86.5):
    lounge_view(th, 416.5, FU, "resort lounge")
for th in (-95.3, -84.7):
    palm(th, 414.5, FU, big=True)
for th in (-95.0, -92.0, -86.0):
    palm(th, 434.0, FU, big=True)
for th in (-94.0, -90.0, -86.0):
    light(th, 424.0, FU + 9.0, 3600, 20, temp=4200, name="resort light")
light(-90.5, 433.0, FU + 10.5, 1500, 10, temp=4200, name="sign light")

p.folder("CP U2 Pools", "#6DBA6A")
PROWS = [412.0, 420.5, 424.5, 432.5, 437.0]
INF = (-82.5, -46.5, 412.0, 420.5)    # infinity pool against the glass: the station core beyond the water
MAIN = (-73.5, -58.5, 424.5, 432.5)
JACS = [(-79.5, -76.5, 424.5, 432.5), (-55.5, -52.5, 424.5, 432.5)]
# r37.3 (the owner, 2026-12-02: "remove the pools in the way in the resort we only need the big long infinity that goes all
# the way down"): the main pool and the two jacuzzis are gone -- their cells are the deck's floor (with its collision), a
# second row of loungers stands where the main pool was; the infinity pool (264 m along the glass) stays, and the spa's
# lap pool and hot tubs (U3, a room of their own) with it. MAIN and JACS stay named: the pool bars stand between them.
POOLS_U = [INF]
shell(FU, -84, -30, lambda m, r: None if in_box(m, r, POOLS_U) else "mikoshi_white", ceiling="none", height=HU, rows=PROWS,
      name="pool deck", lid=ROOF_U)
partition(-30.0, FU, 6.0, HU, door=(420.5, 428.5, 6.0), name="staff gate wall")   # r5: the staff area lies beyond
roof_polar(-84, -30, ROOF_U - 0.3, PROWS, name="pool deck glass roof")
pilasters(FU, -84, -30, HU, skip=[sign_skip("SKY BAR", -37.0, 4)], name="deck pilaster", light_every=4, temp=SOFT)
polar_pool(*INF, FU, depth=1.2, light_every=3, name="infinity pool")
for k in range(25):  # loungers on the walk between the pools, facing the infinity pool and the glass
    th = -82.5 + 1.5 * k
    put(A["DECK_CHAIR"], th, 421.6, FU, yaw_local=180, app="white", name="lounger")
    if k % 2 == 1:
        put(A["UMBRELLA"], th + 0.75, 424.2, FU, yaw_local=0, name="umbrella")
for th in (-82.5, -81.0, -48.0, -46.5):  # loungers on the deck cells beside the main pool (r11: -57 is a pool bar)
    put(A["DECK_CHAIR"], th, 426.0, FU, yaw_local=180, app="white", name="lounger")
# r37.3: where the main pool and the jacuzzis were, a second row of loungers facing the infinity pool (none within 3 deg
# of the pool bars at -75 and -57: their stools and their walk), an umbrella over every other one
_r373_lng = [round(-79.5 + 1.5 * k, 2) for k in range(23)]
_r373_lng = [th for th in _r373_lng if in_box(th, 428.5, [MAIN] + JACS) and abs(th + 75.0) > 3.0 and abs(th + 57.0) > 3.0]
assert _r373_lng == [-79.5, -70.5, -69.0, -67.5, -66.0, -64.5, -63.0, -61.5, -52.5], _r373_lng
for k, th in enumerate(_r373_lng):
    put(A["DECK_CHAIR"], th, 426.0, FU, yaw_local=180, app="white", name="lounger")
    if k % 2 == 1:
        put(A["UMBRELLA"], th - 0.75, 428.6, FU, yaw_local=0, name="umbrella")
for k in range(12):  # palms along the outer wall, none behind the sky bar
    if not -41.5 <= -81.75 + 4.5 * k <= -33.5:
        palm(-81.75 + 4.5 * k, 434.0, FU, big=(k % 2 == 0))
bar_run(-40.0, -35.0, 434.6, FU, app="Cyan_Light", name="sky bar")
light(-37.0, 434.0, FU + 4.0, 1500, 10, temp=SOFT, name="sky bar light")
for th in (-44.0, -39.5, -35.0, -31.5):
    lounge_view(th, 416.5, FU, "sky bar lounge")
sign_polar("SKY BAR", -37.0, R_OUT - 0.5, FU + 6.0, 4, name="sky bar sign")
for k in range(12):
    light(-81.0 + 4.5 * k, 428.5, FU + 7.0, 2600, 16, temp=SOFT, name="deck light")

p.folder("CP U3 Spa", "#4F8FE0")
SROWS = [412.0, 413.5, 419.5, 430.0, 437.0]
LAP = (-114.0, -99.0, 413.5, 419.5)
TUBS = [(-112.5, -111.0, 430.0, 437.0), (-105.0, -103.5, 430.0, 437.0)]
SAUNAS = [(-115.5, -114.0), (-108.75, -107.25), (-102.0, -100.5)]
shell(FU, -117, -96, lambda m, r: None if in_box(m, r, [LAP] + TUBS) else "mikoshi_white", ceiling="villa", height=9.0,
      rows=SROWS, name="spa")
polar_pool(*LAP, FU, depth=1.4, light_every=2, name="lap pool")
for t_ in TUBS:
    polar_pool(*t_, FU, depth=0.9, light_color=(1.0, 0.62, 0.3), light_every=1, name="hot tub")
for th0, th1 in SAUNAS:  # glass saunas against the outer wall, 3 m high, doorway in the front
    mid = (th0 + th1) / 2
    fin = (-outw(mid)[0], -outw(mid)[1])
    n0 = len(p.added)
    for (pa, pb, f) in ((P(th0, 430.0), P(mid - 0.14, 430.0), fin), (P(mid + 0.14, 430.0), P(th1, 430.0), fin),
                        (P(th0, 430.0), P(th0, 437.0), (-tang(th0)[0], -tang(th0)[1])),
                        (P(th1, 430.0), P(th1, 437.0), tang(th1))):
        chord_wall(pa, pb, FU, [(GLASS, 3.0)], f, name="sauna glass")
    DOORWAYS.append({"src": "sauna", "name": "sauna", "pa": P(mid - 0.14, 430.0), "pb": P(mid + 0.14, 430.0), "z0": FU,
                     "h": 3.0, "face": fin, "ids": _new_ids(n0)})
    put(A["VILLA_CEIL"], mid, 433.5, FU + 3.0, scale=(chord(437.0, th1 - th0) / 6.0, 7.0 / 6.0, 1), anchor=(-3, -3, 0),
        name="sauna ceiling")
    for lx in (-3.0, 3.0):
        put(BENCH, mid, 435.6, FU, lx=lx, name="sauna bench")
    light(mid, 433.5, FU + 2.6, 1500, 7, color=(1.0, 0.42, 0.12), name="sauna light")
for k in range(10):
    th = -113.25 + 1.5 * k
    put(A["DECK_CHAIR"], th, 421.0, FU, yaw_local=180, app="white", name="spa lounger")
for th in (-116.0, -109.9, -106.1, -98.0):
    palm(th, 427.0, FU)
for k in range(5):
    light(-115.0 + 4.5 * k, 424.0, FU + 8.4, 2200, 14, temp=SOFT, name="spa light")
sign_polar("SPA", -109.9, R_OUT - 0.5, FU + 4.6, 4, name="spa sign")

p.folder("CP U4 Hotel", "#9C7BE0")
HZ = 7.0  # suite height
HROWS = [412.0, 419.5, 427.0, 437.0]
shell(FU, -150, -117, lambda m, r: "mikoshi_white" if r < 427 else "default", ceiling="villa", height=HZ, rows=HROWS,
      name="hotel")
radial_wall(-150.0, FU, HZ, +1, name="hotel end wall")
partition(-117.0, FU, 9.0, HZ, door=(429.5, 434.5, 4.0), name="hotel spa wall")
pilasters(FU, -150, -117, HZ, name="corridor pilaster", light_every=4)
for k in range(11):  # suites 3 degrees wide (about 22 m at the glass), 15 m deep, glass onto the station core
    s0, s1 = -150.0 + 3.0 * k, -147.0 + 3.0 * k
    m = (s0 + s1) / 2.0
    o = outw(m)
    n0 = len(p.added)
    for fsign, nm in ((-1, "suite wall"), (1, "corridor wall")):  # wall at r 427 with the suite door in the middle
        f = (o[0] * fsign, o[1] * fsign)
        chord_wall(P(s0, 427.0), P(m - 0.17, 427.0), FU, [(A["AR_WALL"], HZ)], f, name=nm, collision=(fsign == 1))
        chord_wall(P(m + 0.17, 427.0), P(s1, 427.0), FU, [(A["AR_WALL"], HZ)], f, name=nm, collision=(fsign == 1))
        # r17: the doorway 2.45 m high, a real door's (it was 3.0)
        chord_wall(P(m - 0.17, 427.0), P(m + 0.17, 427.0), FU + 2.45, [(A["AR_WALL2"], HZ - 2.45)], f, name=nm,
                   collision=False)
    box_polar(m, 427.15, FU + 2.45, FU + HZ, chord(427.0, 0.34) + 0.1, 0.3, "suite lintel collision")
    DOORWAYS.append({"src": "suite", "name": "suite %d" % (k + 1), "pa": P(m - 0.17, 427.0), "pb": P(m + 0.17, 427.0),
                     "z0": FU, "h": 2.45, "face": (o[0], o[1]), "ids": _new_ids(n0)})
    if k > 0:  # party walls between suites, both faces
        radial_wall(s0, FU, HZ, +1, r1=427.0, name="party wall")
        radial_wall(s0, FU, HZ, -1, r1=427.0, name="party wall")
        put(SCREEN, s0 + 0.03, 421.0, FU + 1.3, yaw_local=-90, scale=(3.0 / 1.5, 1, 1.7), anchor=(-0.75, 0.05, 0),
            name="suite tv")
    bed(m, 420.5, FU, yaw_local=0, duvet_app="neokitsch_b", name="suite bed")   # r6c: made up (frame, mattress, duvet)
    lounge_view(m + 0.7, 415.5, FU, "suite lounge")
    palm(s0 + 0.35, 413.8, FU)
    put(A["RAIN_SHOWER"], s1 - 0.4, 425.0, FU + HZ - 0.05, name="rain shower")
    light(m, 419.0, FU + HZ - 0.6, 1600, 11, temp=SOFT, name="suite light")
for k in range(11):  # the corridor along the outer wall: a garden walk
    palm(-150.0 + 3.0 * k + 0.75, 434.4, FU, big=(k % 2 == 0))
for k in range(6):
    light(-148.5 + 6.0 * k, 432.0, FU + HZ - 0.6, 1500, 12, temp=WARM, name="corridor light")

exec(open("build5_extra.py").read())
exec(open("build5_new.py").read())
exec(open("build5_night.py").read())   # r5c: lights for the permanent night
exec(open("build6.py").read())         # r6c: North Lift, north halls, food hall, arms market, Grand Hotel, casino bars
exec(open("build7.py").read())         # r7 (kit r10): modelled lift shafts
exec(open("build8.py").read())         # r8 (kit r10): airlock gates where walkways cross the hull skin
exec(open("build9.py").read())         # r9 (kit r11): pool steps, the resort's bars, bottles and glasses on every bar
exec(open("build10.py").read())        # r10 (kit r12): station mesh cut out of the walkable volumes, real water, furnishing
exec(open("build5_space.py").read())
exec(open("build11.py").read())        # r11 (kit r12b): the space backdrop as full-size meshes (the game hid the scaled-up small ones)
exec(open("build12.py").read())        # r12 (kit r13): the lift area rebuilt, holo fish round the rings, red runners, art
exec(open("build13.py").read())        # r13 (kit r14): the Penthouses -- 40 mansions round the cinema level, its promenade, lobby and bridges
exec(open("build14.py").read())        # r14 (kit r15): the Snow Realm, the Staff Residences, the dome's server room and monitoring office, the cinema level's rotunda
exec(open("build30_bridge.py").read())  # r30: the Opera bridge from the North Lift's new first stop (the house: build30_theater)
exec(open("build16.py").read())        # r16 (kit r16): the owner's fix list -- fixes, landings, decor, collisions
exec(open("build17.py").read())        # r17 (kit r17): real doors in every doorway, the Snow Realm's glass roof
exec(open("build18.py").read())        # r18 (kit r18): the maintenance level under the cinema level, the Grand Lift's 8th stop
exec(open("build20.py").read())        # r20 (kit r20): the owner's r20 list -- signs onto walls, the Resort & Spa, hotel rooms, holograms, Medbay, crew quarters, the Core, lift domes
exec(open("build22_clouds_lib.py").read())  # r22: cloud_roof() -- Cloud Nine's and the VIP rooms' cloud roofs
exec(open("build20_casino.py").read())  # r20 (2026-11-17): the Galleria Casino round the D2 rim -- a project of its own (Studio's 64 MiB)
exec(open("build21_games.py").read())   # r21: the table games' tables, seats, felts, spots and the cashier's showcase
exec(open("build21_clouds.py").read())  # r21: Cloud Nine, the nightclub's cloud-roofed VIP lounge in ring L's last unbuilt stretch
exec(open("build22.py").read())         # r22: the VIP rooms' doors and sectors, the undersides' rims, the build's checks
exec(open("build23.py").read())         # r23: the Terrarium's ponds (as Arasaka Tower's), its waterfall and its animals
exec(open("build24.py").read())         # r24: the accent strips (floor edges, counters, stairs, railings) -- a project of their own
exec(open("build25.py").read())         # r25: the NCX ship at the Sky Port, the Cynosure round doors, Orbital Air, NCX fittings, Brendan
exec(open("build26.py").read())         # r26: Arasaka, Militech and the European Space Agency on the Sky Deck
exec(open("build26b.py").read())        # r26b: the round doors' bulkheads sealed round the bore (no see-through at their edges)
exec(open("build27.py").read())         # r27: the Sky Port's two doors are Cynosure's airlock doors (q305_airlock_doors) in a thick industrial bulkhead
exec(open("build28.py").read())         # r28: the Sky Deck a circle, three docks 120 degrees apart, NCX arrival checkpoints -- the Sky Port a project of its own
exec(open("build28b.py").read())        # r28b: the palace's CCTV -- security cameras round the palace, six CCTV screens on the dome's video wall
exec(open("build28c.py").read())        # r28c: the West Lift -- a third lift in the main core, the Grand Lift's six public stops
exec(open("build29_dome.py").read())    # r29: the Sky Deck's glass dome; the Head Admin Dome 25 m higher
exec(open("build29_xmas.py").read())    # r29: the Sky Deck's Christmas tree, its presents, dais and track -- a project of its own
exec(open("build29_pool.py").read())    # r29: pool tables in the chill areas (8-ball: crystal_palace_games)
exec(open("build36_slots.py").read())   # r36: the slot machines played (crystal_palace_games: four slot games)
exec(open("build29_ncart.py").read())   # r29: NCART, the Palace Line -- a hidden rail loop under the casino, six stations
exec(open("build31_ncart_clear.py").read())  # r31: the train elevator's spurs, bays and shaft cut out of the station's hull
exec(open("build29_maps.py").read())    # r29: the palace's map boards (the map itself: gen_maps.py from the layout)
print("build31: occluders off on %d of the NCART project's meshes (all %d of them)" % (nc31_occluders_off(NCART_P),
                                                                                       len(NCART_P.added)))
exec(open("build30_theater.py").read())  # r30: the Holo Opera House -- a project of its own, the North Lift's first stop
exec(open("build30_cradles.py").read())  # r30: support cradles under the Sky Port's three shuttles
exec(open("build35_dome_clouds.py").read())  # r35: Cloud Nine's clouds in the Sky Deck dome's crown (the Sky Port's project)
exec(open("build36_medbay.py").read())  # r36: the Medbay's rooms -- patient rooms, store rooms, the operating theatre (the casino's project)
exec(open("build36_core.py").read())    # r36: the Palace Core's engineering -- catwalks, ladders, a lift, the crawl duct, pipes, fans, panels
exec(open("build36_audio.py").read())   # r36: the palace's speakers (planned from every project) (r37: no console)
exec(open("build37_dj.py").read())      # r37: the Head Admin Dome's DJ booth (stage, counter, truss, three screens, PA)
exec(open("build37_frames.py").read())  # r37: every lift landing, doorway and storefront framed (models/m_trim.py)
exec(open("build372.py").read())        # r37.2: the walkways, the staircases closed, the dome, the desk monitors turned
exec(open("build373.py").read())        # r37.3: the Sky Studio (the DJ booth out of the dome), the casino's infinity falls
exec(open("build374.py").read())        # r37.4: the monitoring wall: a picture on every sector screen
exec(open("build41_shops.py").read())   # r41: two clothing stores (the Galleria, the Grand Hotel's lobby); the clothing spots
exec(open("build41_speakers.py").read())  # r41: the speakers left inside a lift's portal (r37 framed the landings after r36 hung them)
exec(open("build42_clear.py").read())   # r42: the lifts' shafts cut out of the models they pass through; what stands in a way
exec(open("build42_rocket.py").read())  # r42: the rocket ride -- where its cabin docks, what is in it (shared/rocket.lua)
exec(open("build36_ncart_occl.py").read())   # r36: no occluder on any project's meshes round the NCART stations (after every build step)
exec(open("build44_cinema.py").read())    # r44: the cinema's sofas ran into one another: cinema seats, each facing the screen (the opera's project)
exec(open("build44_walkways.py").read())  # r44: moving walkways on the ten long bridges and spokes (the Sky Port's project)
exec(open("build44_station.py").read())   # r44: the game's finished station round the rooms instead of its grey stand-in (the Sky Port's project)
exec(open("build5_shift.py").read())
p.save(dst)
CASINO_P.save(_casino_path)
print("casino project:", dict(CASINO_P.count), "| added", len(CASINO_P.added), "elements", len(CASINO_P.elements),
      "collisions", len(CASINO_P.collisions), "| %.2f MiB" % (CASINO_P.saved_bytes / 1048576.0))
LIGHTS_P.save(_lights_path)
print("lights project:", dict(LIGHTS_P.count), "| added", len(LIGHTS_P.added), "elements", len(LIGHTS_P.elements),
      "collisions", len(LIGHTS_P.collisions), "| %.2f MiB" % (LIGHTS_P.saved_bytes / 1048576.0))
SKYPORT_P.save(_skyport_path)
print("sky port project:", dict(SKYPORT_P.count), "| added", len(SKYPORT_P.added), "elements", len(SKYPORT_P.elements),
      "collisions", len(SKYPORT_P.collisions), "| %.2f MiB" % (SKYPORT_P.saved_bytes / 1048576.0))
for _xp_name, _xp_var, _xp_path in (("christmas", "XMAS_P", "_xmas_path"), ("ncart", "NCART_P", "_ncart_path"),   # r29
                                     ("theater", "THEATER_P", "_th_path")):                                     # r30
    _xp = globals().get(_xp_var)
    if _xp is not None:
        _xp.save(globals()[_xp_path])
        print("%s project:" % _xp_name, dict(_xp.count), "| added", len(_xp.added), "elements", len(_xp.elements),
              "collisions", len(_xp.collisions), "| %.2f MiB" % (_xp.saved_bytes / 1048576.0))
print(dict(p.count), "| added", len(p.added), "elements", len(p.elements), "collisions", len(p.collisions),
      "elevators", len(p.d["Changes"]["Elevators"]))

# r39.1: every seat faces what it is for -- r38's fix_seats.py run over every project written above, so a rebuild
# keeps the seats turned. It reads all the projects at once (a seat's table can be in another project) and writes the
# ones it turned to a scratch folder; they replace the files saved above. Then fix_seats.py --check over them all must
# find no seat left to turn (a second run turns nothing). The counts printed above are the build's, before the turn.
import shutil as _fs39_shutil
import subprocess as _fs39_sp
import tempfile as _fs39_tempfile
_fs39_tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fix_seats.py")
_fs39_paths = [os.path.abspath(dst)] + [os.path.abspath(globals()[_v]) for _v in
                                        ("_casino_path", "_lights_path", "_skyport_path", "_xmas_path", "_ncart_path", "_th_path")
                                        if isinstance(globals().get(_v), str) and os.path.exists(globals()[_v])]
_fs39_tmp = _fs39_tempfile.mkdtemp(prefix="cp_fix_seats_")
try:
    print("seats: fix_seats.py over %d projects" % len(_fs39_paths), flush=True)
    if _fs39_sp.call([sys.executable, _fs39_tool, _fs39_tmp] + _fs39_paths) != 0:
        sys.exit("build5: fix_seats.py failed -- the projects are as built, their seats NOT turned")
    for _fs39_name in sorted(os.listdir(_fs39_tmp)):
        _fs39_to = [q for q in _fs39_paths if os.path.basename(q) == _fs39_name]
        if len(_fs39_to) != 1:
            sys.exit("build5: fix_seats.py wrote %s, which is not one of the projects" % _fs39_name)
        _fs39_shutil.move(os.path.join(_fs39_tmp, _fs39_name), _fs39_to[0])
        print("seats: %s written with its seats turned" % _fs39_to[0], flush=True)
    if _fs39_sp.call([sys.executable, _fs39_tool, _fs39_tmp, "--check"] + _fs39_paths) != 0:
        sys.exit("build5: fix_seats.py --check still finds seats to turn")
finally:
    _fs39_shutil.rmtree(_fs39_tmp, ignore_errors=True)

# r41: nothing stands in, hangs off or pokes through a wall -- generator/fix_placement.py over every project written
# above (after the seats: it reads the same files), so a rebuild keeps the sweep: the palms fitted under their ceilings
# and beside their walls, the paintings and air conditioners back on their walls, the kiosks, lockers and screens out
# of them, the mansions' stairs out of the party walls, the slabs cut back to the wall sheets. It rewrites the layout
# next to the main project (the staircases' record, r41.placement). Then --check over them all must find nothing.
_fp41_tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fix_placement.py")
_fp41_layout = os.path.join(os.path.dirname(os.path.abspath(dst)), os.path.splitext(os.path.basename(dst))[0] + ".layout.json")
_fp41_tmp = _fs39_tempfile.mkdtemp(prefix="cp_fix_placement_")
try:
    print("placement: fix_placement.py over %d projects" % len(_fs39_paths), flush=True)
    if _fs39_sp.call([sys.executable, _fp41_tool, _fp41_tmp] + _fs39_paths + ["--layout", _fp41_layout]) != 0:
        sys.exit("build5: fix_placement.py failed -- the projects are as built, the sweep NOT done")
    for _fp41_name in sorted(os.listdir(_fp41_tmp)):
        _fp41_to = [q for q in _fs39_paths if os.path.basename(q) == _fp41_name]
        if len(_fp41_to) != 1:
            sys.exit("build5: fix_placement.py wrote %s, which is not one of the projects" % _fp41_name)
        _fs39_shutil.move(os.path.join(_fp41_tmp, _fp41_name), _fp41_to[0])
        print("placement: %s written" % _fp41_to[0], flush=True)
    if _fs39_sp.call([sys.executable, _fp41_tool, _fp41_tmp, "--check"] + _fs39_paths) != 0:
        sys.exit("build5: fix_placement.py --check still finds things to move")
    if _fs39_sp.call([sys.executable, _fs39_tool, _fp41_tmp, "--check"] + _fs39_paths) != 0:
        sys.exit("build5: after the placement sweep fix_seats.py --check finds seats to turn")
finally:
    _fs39_shutil.rmtree(_fp41_tmp, ignore_errors=True)

# r44: the sofas, armchairs and cinema seats to sit on, each where the sweeps above left it -- generator/build44_seats.py: it
# lists them in the layout (r44.sofas) and splits their solid boxes into back and seat.
if _fs39_sp.call([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build44_seats.py"), _fp41_layout]
                 + [q_ for q_ in _fs39_paths if q_ != os.path.abspath(_skyport_path)] + ["--into", os.path.abspath(_skyport_path)]) != 0:
    sys.exit("build5: build44_seats.py failed -- the projects are as built, their sofas solid blocks nobody can sit on")

# r44: every wall a designed one -- generator/build44_walls.py over every project written above, last of all: the sweeps
# above measure against the modules it replaces. The models of the walls go to <out>.walls.zip (ncwe_library.py installs
# them), what was taken out and put up to <out>.walls.json (the tests put the modules back before they measure).
_w44_base = os.path.join(os.path.dirname(os.path.abspath(dst)), os.path.splitext(os.path.basename(dst))[0])
if _fs39_sp.call([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build44_walls.py"), _w44_base + ".walls.zip", _w44_base + ".walls.json"]
                 + [q_ for q_ in _fs39_paths if q_ != os.path.abspath(_skyport_path)] + ["--into", os.path.abspath(_skyport_path)]) != 0:
    sys.exit("build5: build44_walls.py failed -- the projects are as built, their walls the old modules")

# r44: sphagnum moss all round the Terrarium -- generator/build44_moss.py: the gardens' floor, the outer wall and the Snow Realm's
# wall as living walls, in the Sky Port's project; its models go to <out>.moss.zip, what was put where to the layout (r44.moss).
if _fs39_sp.call([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build44_moss.py"), _w44_base + ".moss.zip", "--layout", _fp41_layout,
                  "--into", os.path.abspath(_skyport_path)]) != 0:
    sys.exit("build5: build44_moss.py failed -- the projects are as built, the Terrarium without its moss")

# r44: what the running game showed -- generator/build44_fit.py, over every project, last of all: the floor from every landing up to its
# lift's cabin, things with a face in one plane a few millimetres apart (data/r44_fit.json), no occluder a player meets before its wall.
if _fs39_sp.call([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build44_fit.py")] + _fs39_paths) != 0:
    sys.exit("build5: build44_fit.py failed -- the projects are as built")
