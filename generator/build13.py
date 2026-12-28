# build13 (kit r14; exec'd by build5.py after build12.py, before the shift -- design frame): THE PENTHOUSES.
#
# The owner (2026-11-14): "add a new mansions penthouse suites across from the cinema on the cinema level for the
# corporate high end elite with huge mansions rooms with super high end luxury things and fully furnished make as many
# as possible" -- open to everyone, about 40, two floors each.
#
# The cinema level is the wheel rim D1 (floor 3918, the Grand Lift's lowest stop). The Palace Cinema fills 30 deg of it
# (-105..-75); the other 330 deg were hull. Now:
#   * a promenade runs round the whole rim (r 224..230): glass towards the station's core, a lit ceiling, a carpet,
#     palms and benches, and the mansions' front doors (a gold light curtain in each, the number over it). It passes
#     through both of the cinema's end walls, by its top cross-aisle;
#   * 40 mansions behind it (PH01..PH40, 8.05 deg each: about 32 m wide at the door, 38 m at the glass, 40 m deep), two
#     floors each (3918 and 3924.3, 6.3 m high; the great room is 12.6 m high), the outer wall glass from floor to
#     ceiling -- space, the Earth and the Moon behind it (the hull's skin is not drawn from inside). Five looks in turn
#     (Arasaka Noir, Konpeki White, Gold Empire, Jade Garden, Midnight Violet): a supercar on a dais in the hall, a
#     fireplace, a piano and a sunken lounge under a chandelier in the great room, a 10-seat marble dining table, a
#     kitchen with an island, a bar, an indoor pool along the glass in three looks out of five (a billiard room and a
#     sky lounge in the others), a floating staircase, a study, a gallery round the great room, a master suite behind
#     glass with a rain shower and two more bedrooms;
#   * the Penthouse lobby straight across the station from the cinema (north, 86..94 deg): reception, a reflecting pool,
#     chandeliers, the Earth in its glass;
#   * a deck round both lift shafts at the cinema stop (the Grand Lift's doors open south onto the cinema bridge; the
#     deck takes people round the shafts) and three new glass bridges, north (to the lobby), east and west, so no
#     mansion is more than a short walk from a lift;
#   * the station mesh cut out of all of it (promenade, mansions, lobby, bridges), as build10 did for the other rooms.
# Deterministic: no random choices.
import json as _json13
import math as _m

R13_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions), "cuts": len(CUTS)}
R13_LOG = []

PH_F1 = D1_Z                       # 3918.0: promenade, lobby and every mansion's ground floor
PH_F2 = D1_Z + 6.3                 # 3924.3: the mansions' upper floor
PH_TOP = D1_Z + 12.6               # 3930.6: their ceiling
PH_SLAB = 0.3                      # the upper floor's slab: the ground floor's ceiling is 0.3 m under PH_F2
R_PI, R_PO, R_MO = 224.0, 230.0, 270.0   # promenade glass (core side), mansion fronts, mansion glass (space side)
PROM_H = 6.0
CIN_E, CIN_W = -75.0, 255.0        # the cinema's end walls: the free arc runs CCW from -75 round to 255 (= -105)
PH_LOBBY = (86.0, 94.0)            # north, straight across the station from the cinema
PH_W = 8.05
PH_NSEG = 5
PH_BANDS = (230.0, 240.0, 250.0, 260.0, 270.0)
PH_MANSIONS = [(k + 1, CIN_E + PH_W * k, CIN_E + PH_W * (k + 1)) for k in range(20)] + \
              [(k + 21, PH_LOBBY[1] + PH_W * k, PH_LOBBY[1] + PH_W * (k + 1)) for k in range(20)]
assert abs(PH_MANSIONS[19][2] - PH_LOBBY[0]) < 1e-9 and abs(PH_MANSIONS[-1][2] - CIN_W) < 1e-9
# r29b (the owner, 2026-11-28: "the entrances to the ncart on the cinema ring is sticking out the side of the ring and
# is visible on the inner side of ring ... for the cinema ring ncart entrances we can remove some of the penthouses to
# fit the entrances without taking up hall space how it looks now looks hidious"): five of the forty units are the
# Penthouse Line's station halls. Each keeps the unit's shell -- its floor, ceiling, party walls, glass and its real
# front door on the promenade -- with nothing of a home in it; NCART's stairs come up through its floor from the
# platform's end right under it (build29_ncart_entr.py, kind "unit"), and the hall's dressing is NCART's (its project).
# Unit -> its station (the station's id and name, as NC_LINE_SPECS has them).
PH_NCART_HALLS = {3: ("NC20", "Penthouses South-East"), 12: ("NC21", "Penthouses East"), 21: ("NC22", "Penthouse Lobby"),
                  30: ("NC23", "Penthouses West"), 37: ("NC24", "Penthouses South-West")}
PH_HALL_SID = lambda k: "NCH" + PH_NCART_HALLS[k][0][2:]          # the hall's sector: NCH20 .. NCH24
PH_DOOR_W, PH_DOOR_H = 3.0, 2.45      # r17: a real door's opening (r13..r16: 3.2 x 4.2 with a light curtain)
PH_GOLD = (1.0, 0.78, 0.42)
PH_BRIDGE_TH = (0.0, 90.0, 180.0)  # east, north, west bridges arrive on the promenade here
PH_MOUTH_HALF = _m.degrees(4.15 / R_PI)

FB = B + "decoration\\furniture\\"
PH_A = {
    "RICH_SOFA": {"path": FB + "living_room\\rich_asian_sofa\\rich_asian_sofa_a.mesh", "min": (-1.591, -0.473, 0.0), "max": (1.591, 0.426, 1.233)},
    "CHAIR": {"path": FB + "living_room\\rich_asian_chairs\\rich_asian_chair_a.mesh", "min": (-0.242, -0.231, 0.0), "max": (0.244, 0.241, 0.911)},
    "WARDROBE": {"path": FB + "living_room\\rich_asian_wardrobe\\rich_asian_wardrobe_01_a.mesh", "min": (-0.691, -0.379, 0.0), "max": (0.691, 0.386, 2.677)},
    "GLASS_CAB": {"path": FB + "living_room\\glass_cabinet\\glass_cabinet.mesh", "min": (-1.21, -0.41, -0.02), "max": (1.21, 0.41, 3.391)},
    "FIREPLACE": {"path": FB + "living_room\\arasaka_estate_fireplace\\arasaka_estate_fireplace_a.mesh", "min": (-1.8, -1.8, -0.285), "max": (1.8, 1.8, 3.603)},
    "KITCHEN": {"path": FB + "kitchen\\rich_kitchen_furniture\\rich_kitchen_furniutre_b.mesh", "min": (-1.401, 0.0, 0.0), "max": (0.0, 0.904, 1.051)},
    "ISLAND": {"path": FB + "kitchen\\rich_kitchen_furniture\\rich_kitchen_furniture_counter_a.mesh", "min": (-0.701, -0.004, 0.0), "max": (0.002, 1.695, 1.002)},
    "FRIDGE": {"path": FB + "kitchen\\neokitsch_fridge\\neokitsch_fridge_a.mesh", "min": (-0.601, -0.422, 0.0), "max": (0.601, 0.422, 2.176)},
    "TOILET": {"path": FB + "bathroom\\rich_toilet\\rich_toilet_a.mesh", "min": (-0.201, 0.0, 0.142), "max": (0.201, 0.596, 0.528)},
    "NIGHTSTAND": {"path": FB + "living_room\\rich_sideboard\\rich_sideboard_a.mesh", "min": (-0.8, 0.0, 0.0), "max": (0.0, 0.8, 0.4)},
    "BILLIARD": {"path": B + "decoration\\recreation\\sports\\billiard_table\\billiard_table_b.mesh", "min": (-1.585, -0.875, 0.0), "max": (1.585, 0.875, 0.854)},
}
PH_CARS = {"caliburn": ("base\\vehicles\\decoration\\entities\\caliburn_clean_01.ent", 0.424),
           "shion": ("base\\vehicles\\decoration\\entities\\shion_clean_01.ent", 0.383),
           "type66": ("base\\vehicles\\decoration\\entities\\type66_clean_01.ent", 0.418)}
AMBER_ = (1.0, 0.62, 0.25)
PH_THEMES = [
    {"key": "arasaka", "name": "Arasaka Noir", "floor": "darkgrey_ep1", "ceil": "dark", "rug": "dark_grey", "trim": "mikoshi_red",
     "accent": (1.0, 0.2, 0.2), "temp": 2700, "car": "caliburn", "pool": True, "sofa": "rich", "duvet": "neokitsch_b",
     "sculpt": ("arasaka", "arasaka_a")},
    {"key": "konpeki", "name": "Konpeki White", "floor": "mikoshi_white", "ceil": "light", "rug": "cream", "trim": "mikoshi_white",
     "accent": (0.2, 0.85, 1.0), "temp": 4000, "car": "shion", "pool": False, "sofa": "nk", "duvet": "neokitsch_a",
     "sculpt": ("crane_a", "crane_b")},
    {"key": "gold", "name": "Gold Empire", "floor": "mikoshi_white", "ceil": "villa", "rug": "Red_kts_pattern", "trim": "mikoshi_red",
     "accent": AMBER_, "temp": 2600, "car": "type66", "pool": True, "sofa": "nk", "duvet": "neokitsch_b",
     "sculpt": ("exotic_a", "exotic_b")},
    {"key": "jade", "name": "Jade Garden", "floor": "matte", "ceil": "dark", "rug": "grey_plain", "trim": "mikoshi_white",
     "accent": (0.3, 1.0, 0.55), "temp": 3200, "car": "caliburn", "pool": True, "sofa": "rich", "duvet": "neokitsch_a",
     "sculpt": ("organic_a", "organic_b")},
    {"key": "violet", "name": "Midnight Violet", "floor": "darkgrey_ep1", "ceil": "light", "rug": "Purple", "trim": "mikoshi_red",
     "accent": (0.55, 0.3, 1.0), "temp": 3000, "car": "shion", "pool": False, "sofa": "nk", "duvet": "neokitsch_b",
     "sculpt": ("crane_b", "exotic_a")},
]
AR_WALL_LONG = dict(A["AR_WALL"], pref=10.0)
GLASS_RAIL = dict(GLASS, pref=3.0)
RAIL_H = 1.15


# ------------------------------------------------------------------------------------------------ local frame helpers
# A mansion's frame: u along the CCW tangent at its middle angle m, v the radius (outwards). put()'s yaw_local: 0 =
# local +Y inwards (towards the promenade), 180 = outwards (towards the glass), 90 = +Y clockwise, -90 = counter-clockwise.
def lxy(m, u, v):
    x, y = P(m, v)
    t = tang(m)
    return (x + t[0] * u, y + t[1] * u)


def lput(a, m, u, v, z, yaw=0.0, **kw):
    return put(a, m, v, z, yaw_local=yaw, lx=u, **kw)


def lbox(m, u, v, z0, z1, su, sv, name, yaw=0.0):
    x, y = lxy(m, u, v)
    return p.box((x, y, (z0 + z1) / 2.0), (su, sv, z1 - z0), yaw=m + 90.0 + yaw, name=name)


def lface(m, fu, fv):
    """A direction in the frame (fu along u, fv along v) as a world unit vector."""
    t, o = tang(m), outw(m)
    x, y = t[0] * fu + o[0] * fv, t[1] * fu + o[1] * fv
    n = _m.hypot(x, y)
    return (x / n, y / n)


def lwall(m, ua, va, ub, vb, z0, h, face, a=None, name="wall", collision=True, app="default", target=4.2, coll_top=None):
    a = a or AR_WALL_LONG
    chord_wall(lxy(m, ua, va), lxy(m, ub, vb), z0, wall_rows(a, h, target), lface(m, *face), app=app, name=name,
               collision=collision, coll_top=coll_top)


PH_STAIRS = []           # r22: each staircase's top (the landing, the upper floor's edge, the railing along it)
STAIR_GROUP = 3          # r22: a balustrade panel every 3 treads


def stair_balustrade(m, u, v_top, v_bot, f1, rise, run, nst, face, sid):
    """r22: stepped glass along a floating stair's open side (the frame's line u, from its foot at v_bot up to the
    landing at v_top): a panel every STAIR_GROUP treads, from under its lowest tread (the floor, for the first) to
    RAIL_H over its highest, with collision behind its face (over the drop)."""
    n_t = nst - 1
    k = 0
    while k < n_t:
        s_lo, s_hi = k + 1, min(k + STAIR_GROUP, n_t)
        va, vb = v_bot - run * (s_lo - 1), v_bot - run * s_hi
        z0 = f1 if s_lo == 1 else f1 + rise * s_lo - 0.25
        z1 = f1 + rise * s_hi + RAIL_H
        lwall(m, u, vb, u, va, z0, z1 - z0, face, a=GLASS_RAIL, name=sid + " stair balustrade", target=z1 - z0,
              coll_top=z1 + 0.1)
        k += STAIR_GROUP


def to_polar(m, u, v):
    return m + _m.degrees(_m.atan2(u, v)), _m.hypot(u, v)


def lpalm(m, u, v, z, big=False):
    th, r = to_polar(m, u, v)
    palm(th, r, z, big=big)


def lchand(m, u, v, ceil_z, scale, name, inten=2200, temp=2700):
    lput(CHAND, m, u, v, ceil_z - 1.151 * scale, scale=scale, name=name + " chandelier")
    x, y = lxy(m, u, v)
    p.light((x, y, ceil_z - 7.0 * scale), inten, 16 * scale + 6, temp=temp, name=name + " chandelier light")


def llight(m, u, v, z, inten, rad, temp=None, color=None, name="light"):
    x, y = lxy(m, u, v)
    return p.light((x, y, z), inten, rad, temp=temp, color=color, name=name)


def polar_tile(a0, a1, r0, r1, z, kind, app, name, collision=None):
    """One tile over angles a0..a1 and radii r0..r1: kind floor (walking surface at z), dark (an Arasaka floor
    turned over: its face down at z), light (orbital light panel, face down at z), villa (villa ceiling panel)."""
    mm = (a0 + a1) / 2.0
    w, rc = r1 - r0, (r0 + r1) / 2.0
    ln = chord(r1, a1 - a0) + 0.05
    if kind == "floor":
        put(A["AR_FLOOR"], mm, rc, z, scale=(ln / 6.0, (w + 0.02) / 6.0, 1), app=app, name=name, anchor=(-3, -3, 0.003))
    elif kind == "dark":
        put(A["AR_FLOOR"], mm, rc, z, scale=(ln / 6.0, (w + 0.02) / 6.0, 1), app="matte", name=name, anchor=(-3, -3, 0.003),
            pitch=180)
    elif kind == "light":
        put(ORB_LIGHT, mm, rc, z, scale=(ln / 6.17, (w + 0.02) / 6.0, 1), app=app, name=name, anchor=(3.085, -3, -0.061))
    elif kind == "villa":
        put(A["VILLA_CEIL"], mm, rc, z, scale=(ln / 6.0, (w + 0.02) / 6.0, 1), name=name, anchor=(-3, -3, 0))
    if collision:
        z0, z1 = collision
        box_polar(mm, rc, z0, z1, ln, w, name + " collision")


def arc_wall(a0, a1, r, z0, rows, face_out, app="default", name="wall", collision=True, coll_top=None):
    """Straight chords along radius r from a0 to a1 (pieces of at most 1.61 deg); face_out True faces outwards."""
    n = max(1, int(_m.ceil((a1 - a0) / 1.61 - 1e-9)))
    for i in range(n):
        s0, s1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        o = outw((s0 + s1) / 2.0)
        f = (o[0], o[1]) if face_out else (-o[0], -o[1])
        chord_wall(P(s0, r), P(s1, r), z0, rows, f, app=app, name=name, collision=collision, coll_top=coll_top)


def light_curtain(xa, ya, xb, yb, z0, w, h, app, name):
    """A doorway's light curtain: two orbital light panels back to back on the line a->b (no collision)."""
    cx, cy = (xa + xb) / 2.0, (ya + yb) / 2.0
    dx, dy = xb - xa, yb - ya
    L = _m.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    for sgn in (1.0, -1.0):
        n = (nx * sgn, ny * sgn)
        psi = _m.degrees(_m.atan2(-n[0], n[1]))
        sx, sy = w / 6.172, h / 6.004
        centre_local = (3.086 * sx, -3.002 * sy, -0.061 * 0.25)
        off = _rot_pitch90(centre_local, psi)
        pivot = (cx + n[0] * 0.03 - off[0], cy + n[1] * 0.03 - off[1], z0 + h / 2.0 - off[2])
        p.mesh(ORB_LIGHT["path"], pivot, yaw=psi, pitch=90.0, scale=(sx, sy, 0.25), app=app, name=name)


def cut_x(x0, x1, y0, y1, z0, z1, name):
    station_cut(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0), (1.0, 0.0), y1 - y0, z1 - z0, x1 - x0, name)


def walkway_x(name, F, y0, y1, xa, xb, wall_h, lid_h, light_every=42.0, bill_every=40.0, neon_every=16.0):
    """walkway_y (build6) along x: a straight glass walkway from xa to xb at walking level F, y0..y1."""
    lo, hi = min(xa, xb), max(xa, xb)
    L, w, yc = hi - lo, y1 - y0, (y0 + y1) / 2.0
    n = max(1, int(_m.ceil(L / 8.0)))
    seg = L / n
    for k in range(n):
        cx = lo + seg * (k + 0.5)
        xy_put(A["AR_FLOOR"], cx, yc, F + 0.006 * (k % 2), scale=(seg / 6.0 + 0.01, w / 6.0 + 0.01, 1), app="mikoshi_white",
               anchor=(-3, -3, 0.003), name=name + " floor")
        strip_xy(cx, y0 + 0.45 if k % 2 == 0 else y1 - 0.45, F, along_y=False, name=name + " walkway light")
    p.box(((lo + hi) / 2.0, yc, F - 0.5), (L, w + 0.4, 1.0), name=name + " floor collision")
    p.box(((lo + hi) / 2.0, yc, F + lid_h + 0.5), (L, w + 0.6, 1.0), name=name + " lid collision")
    roof_rect(lo, y0, hi, y1, F + wall_h, panel=7.0, collision=False, name=name + " glass roof")
    for y, fy in ((y0, 1.0), (y1, -1.0)):
        chord_wall((lo, y), (hi, y), F, [(GLASS_LONG, wall_h)], (0.0, fy), name=name + " glass", coll_top=F + lid_h)
    d = neon_every / 2.0
    while d < L:
        for y, yaw in ((y0 + 0.35, 0.0), (y1 - 0.35, 180.0)):
            xy_put(ARA_GLOW, lo + d, y, F, yaw=yaw, scale=(0.2, 1.0, wall_h / 8.0), anchor=(-1.5, 0.2, 0.0), app="emissive",
                   name=name + " light pylon")
        d += neon_every
    d, k = light_every / 2.0, 0
    while d < L:
        p.light((lo + d, yc, F + lid_h - 0.8), 1300, 14, color=(CYAN, MAGENTA, VIOLET)[k % 3], name=name + " light")
        p.light((lo + d + light_every / 2.0, yc, F + 0.5), 350, 6, temp=2700, name=name + " walkway glow")
        d, k = d + light_every, k + 1
    d, k = bill_every / 2.0, 0
    s = min(0.62, (wall_h + 1.0) / 10.42)
    while d < L - 4.0:
        y, yaw = (y0 + 0.25, 0.0) if k % 2 == 0 else (y1 - 0.25, 180.0)
        xy_put(BILL_A, lo + d, y, F + 0.6 + 5.21 * s, yaw=yaw, scale=s, name=name + " ad billboard")
        d, k = d + bill_every, k + 1


def rail_xy(xa, ya, xb, yb, F, face, name):
    chord_wall((xa, ya), (xb, yb), F, [(GLASS_RAIL, RAIL_H)], face, name=name + " railing", coll_top=F + RAIL_H + 0.1)


def pick(seq, k):
    return seq[k % len(seq)]


# =============================================================================================== 1. the cinema's end walls get doors
# The promenade goes through both end walls by the cinema's top cross-aisle (r 224..229 at D1_Z): the doorway is the
# cross-aisle's width, 4.5 m high; the wall stays below it (the rows step down from there) and above it.
p.folder("CP D1 Palace Cinema", "#E35D6A")
_gone = [oid for oid, o in p.added.items() if o["Name"] == "cinema end wall"]
_gone_c = [oid for oid, c in p.collisions.items() if c["Name"] == "cinema end wall collision"]
assert len(_gone_c) == 2 and len(_gone) >= 20, (len(_gone), len(_gone_c))
for oid in _gone + _gone_c:
    p.delete(oid)
CIN_PIT_Z = D1_Z - (15 + 0.5) * 0.45
CIN_TOP_Z = D1_Z + 32.0
CIN_DOOR = (224.0, 229.2, 4.5)
for th_, toward in ((-105.0, +1), (-75.0, -1)):
    t_ = tang(th_)
    f_ = (t_[0] * toward, t_[1] * toward)
    chord_wall(P(th_, CIN_DOOR[0]), P(th_, CIN_DOOR[1]), CIN_PIT_Z, wall_rows(A["AR_WALL"], D1_Z - CIN_PIT_Z, 5.0), f_,
               name="cinema end wall")
    n0 = len(p.added)
    chord_wall(P(th_, CIN_DOOR[0]), P(th_, CIN_DOOR[1]), D1_Z + CIN_DOOR[2],
               wall_rows(A["AR_WALL"], CIN_TOP_Z - D1_Z - CIN_DOOR[2], 5.0), f_, name="cinema end wall lintel")
    DOORWAYS.append({"src": "cinema", "name": "cinema %s end wall" % ("west" if th_ < -90.0 else "east"),
                     "pa": P(th_, CIN_DOOR[0]), "pb": P(th_, CIN_DOOR[1]), "z0": D1_Z, "h": CIN_DOOR[2], "face": f_,
                     "ids": _new_ids(n0)})
    chord_wall(P(th_, CIN_DOOR[1]), P(th_, 270.0), CIN_PIT_Z, wall_rows(A["AR_WALL"], CIN_TOP_Z - CIN_PIT_Z, 5.0), f_,
               name="cinema end wall")
    # the promenade's side of the same wall: over the doorway up to the promenade's ceiling, and the strip beyond it
    g_ = (-f_[0], -f_[1])
    th_o = th_ + toward * -0.02
    chord_wall(P(th_o, CIN_DOOR[0]), P(th_o, CIN_DOOR[1]), D1_Z + CIN_DOOR[2],
               wall_rows(A["AR_WALL"], PROM_H - CIN_DOOR[2], 5.0), g_, name="promenade end wall", collision=False)
    chord_wall(P(th_o, CIN_DOOR[1]), P(th_o, R_PO), D1_Z, wall_rows(A["AR_WALL"], PROM_H, 5.0), g_, name="promenade end wall",
               collision=False)
    light(th_ + toward * -0.5, 226.5, D1_Z + 4.2, 700, 6, color=PH_GOLD, name="cinema door light")
R13_LOG.append("cinema end walls: %d pieces replaced, a %.1f x %.1f m doorway in each at the cross-aisle" %
               (len(_gone), CIN_DOOR[1] - CIN_DOOR[0], CIN_DOOR[2]))

# =============================================================================================== 2. the deck round the lift shafts
# The Grand Lift opens south onto the cinema bridge (C3) at 3918. A deck at the same level runs round both shafts (the
# Grand Lift's, x -15000.01..-14992.99 y -5003.51..-4997.28, and the North Lift's, x -15007.01..-14999.99
# y -5002.22..-4995.99, which has no stop here) to the three new bridges. The first glass module on either side of
# the cinema bridge comes out so people can step from the bridge onto the deck.
p.folder("CP CD Cinema level lift deck", "#F2C14E")
DK_X0, DK_X1, DK_Y0, DK_Y1 = -15012.0, -14987.0, -5009.28, -4990.0
DECK_RECTS = [(-15012.0, -15001.5, -5009.28, -5003.8), (-14993.5, -14987.0, -5009.28, -5003.8),   # south, either side of C3
              (-15007.05, -15001.5, -5003.8, -5002.25),                                            # under the North Lift's shaft
              (-15012.0, -15007.05, -5003.8, -4995.95), (-14992.95, -14987.0, -5003.8, -4997.25),   # west and east of the shafts
              (-15012.0, -15000.0, -4995.95, -4990.0), (-15000.0, -14987.0, -4997.25, -4990.0)]     # north of them
for x0_, x1_, y0_, y1_ in DECK_RECTS:
    w_, l_ = x1_ - x0_, y1_ - y0_
    xy_put(A["AR_FLOOR"], (x0_ + x1_) / 2.0, (y0_ + y1_) / 2.0, PH_F1, scale=(w_ / 6.0 + 0.01, l_ / 6.0 + 0.01, 1),
           app="mikoshi_white", anchor=(-3, -3, 0.003), name="lift deck floor")
    xy_put(A["AR_FLOOR"], (x0_ + x1_) / 2.0, (y0_ + y1_) / 2.0, PH_F1 - 0.3, scale=(w_ / 6.0 + 0.01, l_ / 6.0 + 0.01, 1),
           app="matte", anchor=(-3, -3, 0.003), pitch=180, name="lift deck underside")
    p.box_minmax((x0_, y0_, PH_F1 - 0.3), (x1_, y1_, PH_F1), name="lift deck floor collision")
# open the cinema bridge's first glass module on either side (the module nearest the lift) and shorten its collision
_c3 = [(oid, o) for oid, o in p.added.items() if o["Name"] == "Bridge D1 (cinema) glass"]
for side in (-1, 1):
    mods = [(o["Transform"]["Position"]["Y"], oid) for oid, o in _c3 if (o["Transform"]["Position"]["X"] - XC) * side > 0]
    assert len(mods) >= 30, len(mods)
    p.delete(max(mods)[1])
_c3c = [oid for oid, c in p.collisions.items() if c["Name"] == "Bridge D1 (cinema) glass collision"]
assert len(_c3c) == 2, len(_c3c)
for oid in _c3c:
    p.delete(oid)
C3_OPEN_Y = Y_DOOR - (abs(-5224.0 - Y_DOOR) / max(1, int(round(abs(-5224.0 - Y_DOOR) / 7.0))))
for x_, sgn in ((CX0, -1.0), (CX1, 1.0)):
    p.box_minmax((min(x_, x_ + sgn * 0.3), -5224.0, D1_Z), (max(x_, x_ + sgn * 0.3), C3_OPEN_Y, D1_Z + 4.6),
                 name="Bridge D1 (cinema) glass collision")
# railings round the deck's open edges, leaving the bridge mouths open
MOUTH_N = (CX0, CX1)                 # the north bridge, on the cinema bridge's line
MOUTH_EW = (-5004.0, -4996.0)        # the east and west bridges
rail_xy(DK_X0, DK_Y0, -15001.5, DK_Y0, PH_F1, (0.0, 1.0), "lift deck")
rail_xy(-14993.5, DK_Y0, DK_X1, DK_Y0, PH_F1, (0.0, 1.0), "lift deck")
rail_xy(DK_X0, DK_Y1, MOUTH_N[0], DK_Y1, PH_F1, (0.0, -1.0), "lift deck")
rail_xy(MOUTH_N[1], DK_Y1, DK_X1, DK_Y1, PH_F1, (0.0, -1.0), "lift deck")
for x_, f_ in ((DK_X0, 1.0), (DK_X1, -1.0)):
    rail_xy(x_, DK_Y0, x_, MOUTH_EW[0], PH_F1, (f_, 0.0), "lift deck")
    rail_xy(x_, MOUTH_EW[1], x_, DK_Y1, PH_F1, (f_, 0.0), "lift deck")
for xy_ in ((-15009.5, -5007.0), (-14989.5, -5007.0), (-15009.5, -4992.5), (-14989.5, -4992.5)):
    p.light((xy_[0], xy_[1], PH_F1 + 4.0), 900, 9, color=PH_GOLD, name="lift deck light")
plate_text("PENTHOUSES", XC, DK_Y1 - 0.2, PH_F1 + 3.6, 180.0, scale=1.6, app=GLOW, name="lift deck sign north")
plate_text("PENTHOUSES", DK_X1 - 0.2, -5000.0, PH_F1 + 3.6, 90.0, scale=1.4, app=GLOW, name="lift deck sign east")
plate_text("PENTHOUSES", DK_X0 + 0.2, -5000.0, PH_F1 + 3.6, -90.0, scale=1.4, app=GLOW, name="lift deck sign west")
plate_text("CD", -15011.6, -5007.6, PH_F1 + 2.4, -90.0, scale=1.6, name="plate CD")
R13_LOG.append("lift deck: %d floor pieces round both shafts, the cinema bridge opened 1 module each side (to y %.2f)" %
               (len(DECK_RECTS), C3_OPEN_Y))

# =============================================================================================== 3. three bridges to the promenade
Y_N_END = CY + _m.sqrt(R_PI * R_PI - (XC - CX) ** 2) - 0.05
X_E_END = CX + _m.sqrt(R_PI * R_PI - 16.0) - 0.05
X_W_END = CX - _m.sqrt(R_PI * R_PI - 16.0) + 0.05
p.folder("CP C9 Bridge to the Penthouses", "#8FD3FF")
walkway_y("Bridge to the Penthouses", PH_F1, CX0, CX1, DK_Y1, Y_N_END, 4.5, 4.6)
plate_text("C9", CX1 - 0.3, DK_Y1 + 8.0, PH_F1 + 2.4, 90.0, scale=2.0, name="plate C9")
p.folder("CP CE East bridge (cinema level)", "#8FD3FF")
walkway_x("East bridge", PH_F1, MOUTH_EW[0], MOUTH_EW[1], DK_X1, X_E_END, 4.5, 4.6)
plate_text("CE", DK_X1 + 8.0, MOUTH_EW[0] + 0.3, PH_F1 + 2.4, 0.0, scale=2.0, name="plate CE")
p.folder("CP CW West bridge (cinema level)", "#8FD3FF")
walkway_x("West bridge", PH_F1, MOUTH_EW[0], MOUTH_EW[1], DK_X0, X_W_END, 4.5, 4.6)
plate_text("CW", DK_X0 - 8.0, MOUTH_EW[0] + 0.3, PH_F1 + 2.4, 0.0, scale=2.0, name="plate CW")
cut_y(CX0 - 0.1, CX1 + 0.1, DK_Y1 - 0.1, Y_N_END + 0.3, PH_F1 + 0.03, PH_F1 + 4.6, "C9 penthouse bridge")
cut_x(DK_X1 - 0.1, X_E_END + 0.3, MOUTH_EW[0] - 0.1, MOUTH_EW[1] + 0.1, PH_F1 + 0.03, PH_F1 + 4.6, "CE east bridge")
cut_x(X_W_END - 0.3, DK_X0 + 0.1, MOUTH_EW[0] - 0.1, MOUTH_EW[1] + 0.1, PH_F1 + 0.03, PH_F1 + 4.6, "CW west bridge")
R13_LOG.append("bridges: north to y %.2f, east to x %.2f, west to x %.2f (%.0f m in all)" %
               (Y_N_END, X_E_END, X_W_END, (Y_N_END - DK_Y1) + (X_E_END - DK_X1) + (DK_X0 - X_W_END)))

# =============================================================================================== 4. the promenade (r 224..230)
p.folder("CP PP Penthouse promenade", "#E8C872")


def _door_span(mm):
    h = _m.degrees(PH_DOOR_W / 2.0 / R_PO)
    return (mm - h, mm + h)


PH_DOORS = {k: _door_span((a + b) / 2.0) for k, a, b in PH_MANSIONS}
# r15 (kit r15): each mouth is exactly its bridge's width -- the angles where the promenade's glass circle meets the
# bridge's two glass walls. r14 cut them 8.3 m wide centred on 0, 90 and 180 deg; the north bridge runs 2.5 m east of
# 90 deg (on the cinema bridge's line, x -15001.5..-14993.5), so a 2.6 m gap opened west of it in the lobby (sector
# PL) with no floor under it, and the glass stood across the bridge's east 2.4 m.


def _mouth_x(x0, x1):
    """North: the glass circle (r R_PI) meets the walls x = x0 and x = x1."""
    return (_m.degrees(_m.acos((x1 - CX) / R_PI)), _m.degrees(_m.acos((x0 - CX) / R_PI)))


def _mouth_y(y0, y1, east):
    """East (or west): the glass circle meets the walls y = y0 and y = y1."""
    a, b = _m.degrees(_m.asin((y0 - CY) / R_PI)), _m.degrees(_m.asin((y1 - CY) / R_PI))
    return (a, b) if east else (180.0 - b, 180.0 - a)


PH_MOUTHS = [_mouth_y(MOUTH_EW[0], MOUTH_EW[1], True), _mouth_x(CX0, CX1), _mouth_y(MOUTH_EW[0], MOUTH_EW[1], False)]
for (lo_, hi_), w_ in zip(PH_MOUTHS, (MOUTH_EW[1] - MOUTH_EW[0], CX1 - CX0, MOUTH_EW[1] - MOUTH_EW[0])):
    assert abs(chord(R_PI, hi_ - lo_) - w_) < 0.01, (lo_, hi_, w_)      # the opening is the bridge, no wider
_pts = {CIN_E, CIN_W, PH_LOBBY[0], PH_LOBBY[1]}
for k, a, b in PH_MANSIONS:
    _pts |= {a, b, PH_DOORS[k][0], PH_DOORS[k][1]}
for lo, hi in PH_MOUTHS:
    _pts |= {lo, hi}
_pts = sorted(_pts)
PROM_SEGS = []
for lo, hi in zip(_pts, _pts[1:]):
    n_ = max(1, int(_m.ceil((hi - lo) / 1.6 - 1e-9)))
    for i in range(n_):
        PROM_SEGS.append((lo + (hi - lo) * i / n_, lo + (hi - lo) * (i + 1) / n_))


def _inside(th, spans):
    return any(lo - 1e-6 <= th <= hi + 1e-6 for lo, hi in spans)


_door_spans = list(PH_DOORS.values())
_MOUTH_IDS13 = {}     # r17: mouth index -> its lintel pieces (each mouth gets a door)
_prom_counts = {"segments": len(PROM_SEGS), "doors": 0, "mouths": 0, "lobby": 0}
for s0, s1 in PROM_SEGS:
    sm = (s0 + s1) / 2.0
    in_door, in_mouth, in_lobby = _inside(sm, _door_spans), _inside(sm, PH_MOUTHS), PH_LOBBY[0] < sm < PH_LOBBY[1]
    polar_tile(s0, s1, R_PI - 0.15, R_PO + 0.25, PH_F1, "floor", "mikoshi_white", "promenade floor")
    polar_tile(s0, s1, 226.2, 227.8, PH_F1 + 0.006, "floor", "mikoshi_red", "promenade carpet")
    polar_tile(s0, s1, R_PI - 0.15, R_PO + 0.1, PH_F1 + PROM_H, "light", "dim", "promenade ceiling")
    o = outw(sm)
    if in_mouth:      # a bridge arrives: the glass stops 4.5 m up, a lintel above
        _prom_counts["mouths"] += 1
        n0 = len(p.added)
        chord_wall(P(s0, R_PI), P(s1, R_PI), PH_F1 + 4.5, wall_rows(A["AR_WALL"], PROM_H - 4.5, 5.0), (o[0], o[1]),
                   name="promenade lintel")
        _MOUTH_IDS13.setdefault(next(i for i, (lo_, hi_) in enumerate(PH_MOUTHS) if lo_ - 1e-6 <= sm <= hi_ + 1e-6),
                                []).extend(_new_ids(n0))
    else:
        chord_wall(P(s0, R_PI), P(s1, R_PI), PH_F1, [(GLASS, PROM_H)], (o[0], o[1]), name="promenade glass", collision=False)
    if in_lobby:
        _prom_counts["lobby"] += 1
    elif in_door:     # a mansion's front door: a lintel over it
        _prom_counts["doors"] += 1
        chord_wall(P(s0, R_PO), P(s1, R_PO), PH_F1 + PH_DOOR_H, wall_rows(A["AR_WALL"], PROM_H - PH_DOOR_H, 5.0),
                   (-o[0], -o[1]), app="default", name="promenade wall")
    else:
        chord_wall(P(s0, R_PO), P(s1, R_PO), PH_F1, wall_rows(A["AR_WALL"], PROM_H, 5.0), (-o[0], -o[1]), name="promenade wall",
                   collision=False)


def _wall_runs(r, solid, name, sgn):
    """One collision box per run of consecutive solid promenade pieces (at most 3 deg), 0.3 m behind the face at r."""
    run = []
    for s0, s1 in PROM_SEGS + [(None, None)]:
        ok_ = s0 is not None and solid((s0 + s1) / 2.0) and (not run or (s1 - run[0][0]) <= 3.0)
        if ok_:
            run.append((s0, s1))
            continue
        if run:
            a0_, a1_ = run[0][0], run[-1][1]
            box_polar((a0_ + a1_) / 2.0, r + sgn * 0.15, PH_F1, PH_F1 + PROM_H, chord(r, a1_ - a0_) + 0.05, 0.3, name)
        run = [(s0, s1)] if (s0 is not None and solid((s0 + s1) / 2.0)) else []


_wall_runs(R_PI, lambda th: not _inside(th, PH_MOUTHS), "promenade glass collision", -1.0)
_wall_runs(R_PO, lambda th: not _inside(th, _door_spans) and not (PH_LOBBY[0] < th < PH_LOBBY[1]), "promenade wall collision", +1.0)
# floor and lid collision in pieces of at most 3 degrees
_n = int(_m.ceil((CIN_W - CIN_E) / 3.0))
for i in range(_n):
    a0_ = CIN_E + (CIN_W - CIN_E) * i / _n
    a1_ = CIN_E + (CIN_W - CIN_E) * (i + 1) / _n
    mm_ = (a0_ + a1_) / 2.0
    box_polar(mm_, (R_PI + R_PO) / 2.0, PH_F1 - 1.0, PH_F1, chord(R_PO + 0.3, a1_ - a0_) + 0.1, R_PO - R_PI + 0.6,
              "promenade floor collision")
    box_polar(mm_, (R_PI + R_PO) / 2.0, PH_F1 + PROM_H, PH_F1 + PROM_H + 1.0, chord(R_PO + 0.3, a1_ - a0_) + 0.1,
              R_PO - R_PI + 0.6, "promenade lid collision")
# lights, palms and benches along the glass, door portals and numbers
_th = CIN_E + 1.5
_k = 0
while _th < CIN_W - 0.5:
    light(_th, 227.0, PH_F1 + PROM_H - 0.8, 1100, 9, temp=3000, name="promenade light")
    _th += 3.0
_th, _k = CIN_E + 2.75, 0
PROM_PLANTS, PROM_BENCHES = 0, 0
while _th < CIN_W - 1.0:
    if not _inside(_th, [(lo - 1.2, hi + 1.2) for lo, hi in PH_MOUTHS]):
        if _k % 2 == 0:
            pass        # r36: no palm here (the owner: "remove the trees in the penthouse walkways ... those trees dont fit
                        # in the hallway"); the benches stay
        else:
            x_, y_ = P(_th, R_PI + 1.05)
            yaw_ = _th - 90.0          # the bench faces the glass (the core)
            p.mesh(CP_BENCH["path"], (x_, y_, PH_F1), yaw=yaw_, app="rich", name="promenade bench")
            p.box((x_, y_, PH_F1 + 0.5), (2.0, 0.6, 1.0), yaw=yaw_, name="promenade bench collision")
            PROM_BENCHES += 1
    _th += 4.0
    _k += 1
for _i13, (lo_, hi_) in enumerate(PH_MOUTHS):     # r17: a door in each bridge mouth (the glass lintel over it stays)
    _o13 = outw((lo_ + hi_) / 2.0)
    DOORWAYS.append({"src": "mouth", "name": "promenade bridge mouth %d" % (_i13 + 1), "pa": P(lo_, R_PI), "pb": P(hi_, R_PI),
                     "z0": PH_F1, "h": 4.5, "face": (_o13[0], _o13[1]), "ids": _MOUTH_IDS13.get(_i13, [])})
for k, a, b in PH_MANSIONS:
    mm_ = (a + b) / 2.0
    th_t = PH_THEMES[(k - 1) % len(PH_THEMES)]
    for sgn in (-1.0, 1.0):    # gold light pylons either side of the door
        put(ARA_GLOW, mm_ + sgn * (_m.degrees((PH_DOOR_W / 2.0 + 0.55) / R_PO)), R_PO - 0.06, PH_F1 + 0.1,
            scale=(0.2, 1.0, (PH_DOOR_H + 0.4) / 8.0), anchor=(-1.5, 0.2, 0.0), app="emissive", name="penthouse door pylon")
    if k in PH_NCART_HALLS:     # r29b: an NCART hall -- its name over the door (NCART's signs beside it: build29)
        plate_polar("NCART", mm_, R_PO - 0.08, PH_F1 + PH_DOOR_H + 0.75, facing="in", scale=1.35, app=GLOW,
                    name="ncart hall door sign")
    else:
        plate_polar("PH %02d" % k, mm_, R_PO - 0.08, PH_F1 + PH_DOOR_H + 0.75, facing="in", scale=1.35, app=GLOW,
                    name="penthouse door number")
    lo, hi = PH_DOORS[k]
    xa, ya = P(lo, R_PO)
    xb, yb = P(hi, R_PO)
    light_curtain(xa, ya, xb, yb, PH_F1, _m.hypot(xb - xa, yb - ya) + 0.05, PH_DOOR_H, "ep1_yellow_a_dim", "penthouse door curtain")
    light(mm_, R_PO - 1.4, PH_F1 + PH_DOOR_H + 0.3, 800, 6, color=(0.83, 0.42, 0.83) if k in PH_NCART_HALLS else th_t["accent"],
          name="penthouse door light")
for lo_, hi_ in PH_MOUTHS:     # over each bridge mouth, read from the promenade: the way back to the lifts
    plate_polar("GRAND LIFT", (lo_ + hi_) / 2.0, R_PI + 0.12, PH_F1 + 5.05, facing="out", scale=1.2, app=GLOW, name="promenade lift sign")
plate_polar("PP", CIN_E + 0.6, R_PO - 0.08, PH_F1 + 2.4, facing="in", scale=2.0, name="plate PP")
plate_polar("PP", CIN_W - 0.6, R_PO - 0.08, PH_F1 + 2.4, facing="in", scale=2.0, name="plate PP")
R13_LOG.append("promenade: %(segments)d pieces, %(doors)d door pieces, %(mouths)d bridge-mouth pieces, %(lobby)d open to the lobby" %
               _prom_counts + "; %d palms, %d benches" % (PROM_PLANTS, PROM_BENCHES))

# =============================================================================================== 5. the Penthouse lobby (86..94, north)
p.folder("CP PL Penthouse lobby", "#E8C872")
LB_M = (PH_LOBBY[0] + PH_LOBBY[1]) / 2.0
_lb_edges = [PH_LOBBY[0] + (PH_LOBBY[1] - PH_LOBBY[0]) * i / 5 for i in range(6)]
for i in range(5):
    s0, s1 = _lb_edges[i], _lb_edges[i + 1]
    for r0, r1 in zip(PH_BANDS, PH_BANDS[1:]):
        if i == 2 and r0 == 240.0:
            continue           # the reflecting pool's cell (r 244..250) and the floor before it
        polar_tile(s0, s1, r0, r1 + (0.25 if r1 == R_MO else 0.0), PH_F1, "floor", "mikoshi_white", "lobby floor",
                   collision=(PH_F1 - 1.0, PH_F1))
    polar_tile(s0, s1, R_PO, R_MO + 0.1, PH_TOP, "light", "default", "lobby ceiling", collision=(PH_TOP, PH_TOP + 1.0))
    o = outw((s0 + s1) / 2.0)
    chord_wall(P(s0, R_MO), P(s1, R_MO), PH_F1, [(GLASS, 6.3), (GLASS, 6.3)], (-o[0], -o[1]), name="lobby glass")
    chord_wall(P(s0, R_PO), P(s1, R_PO), PH_F1 + PROM_H, wall_rows(AR_WALL_LONG, PH_TOP - PH_F1 - PROM_H, 4.2), (o[0], o[1]),
               name="lobby wall over the promenade", collision=False)
polar_tile(_lb_edges[2], _lb_edges[3], 240.0, 244.0, PH_F1, "floor", "mikoshi_white", "lobby floor", collision=(PH_F1 - 1.0, PH_F1))
for lo, hi in ((_lb_edges[2], LB_M - 0.75), (LB_M + 0.75, _lb_edges[3])):
    polar_tile(lo, hi, 244.0, 250.0, PH_F1, "floor", "mikoshi_white", "lobby floor", collision=(PH_F1 - 1.0, PH_F1))
polar_pool(LB_M - 0.75, LB_M + 0.75, 244.0, 250.0, PH_F1, depth=0.6, light_color=PH_GOLD, light_every=1, name="lobby reflecting pool")
radial_wall(PH_LOBBY[0], PH_F1, PH_TOP - PH_F1, +1, r0=R_PO, r1=R_MO, name="lobby wall", a=AR_WALL_LONG)
radial_wall(PH_LOBBY[1], PH_F1, PH_TOP - PH_F1, -1, r0=R_PO, r1=R_MO, name="lobby wall", a=AR_WALL_LONG)
polar_tile(LB_M - 0.25, LB_M + 0.25, R_PO, 244.0, PH_F1 + 0.006, "floor", "mikoshi_red", "lobby carpet")
polar_tile(LB_M - 0.25, LB_M + 0.25, 250.0, 261.0, PH_F1 + 0.006, "floor", "mikoshi_red", "lobby carpet")
lput(LOBBY_DESK, LB_M, 0.0, 262.6, PH_F1, yaw=0.0, name="lobby reception desk")
lbox(LB_M, 0.0, 262.6, PH_F1, PH_F1 + 1.0, 3.7, 1.9, "lobby reception desk collision")
lput(CHAIR_RICH, LB_M, 0.0, 264.0, PH_F1, yaw=0.0, name="lobby reception chair")
sign_polar("THE PENTHOUSES", LB_M, R_MO - 0.6, PH_F1 + 7.6, 3.8, app=GLOW, facing="in", name="lobby sign")
for u_ in (-8.5, 8.5):
    lchand(LB_M, u_, 250.0, PH_TOP, 0.75, "lobby", inten=2600)
    lpalm(LB_M, u_ * 1.45, 233.0, PH_F1, big=True)
    lpalm(LB_M, u_ * 1.65, 268.5, PH_F1, big=True)
lchand(LB_M, 0.0, 256.5, PH_TOP, 0.55, "lobby", inten=1800)
for u_, yaw_ in ((-9.5, 180.0), (9.5, 180.0)):     # sofas facing the glass
    lput(A["SOFA_NK"], LB_M, u_, 264.0, PH_F1, yaw=yaw_, name="lobby sofa")
    lput(A["SOFA_NK_B"], LB_M, u_ - 2.6, 266.0, PH_F1, yaw=-90.0, name="lobby sofa")
    lput(A["SOFA_NK_B"], LB_M, u_ + 2.6, 266.0, PH_F1, yaw=90.0, name="lobby sofa")
    lput(A["LOW_TABLE"], LB_M, u_, 266.0, PH_F1, name="lobby table")
    lput(RUG, LB_M, u_, 266.0, PH_F1 + 0.005, scale=(3.0, 3.0, 1.0), app="cream", name="lobby rug")
for u_ in (-4.0, 4.0):
    x_, y_ = lxy(LB_M, u_, 236.5)
    sculpture(x_, y_, PH_F1, "crane_a" if u_ < 0 else "crane_b", LB_M + 90.0, "PL")
for side, th_w in ((+1, PH_LOBBY[0]), (-1, PH_LOBBY[1])):
    t_ = tang(th_w)
    x0_, y0_ = P(th_w + side * 0.03, 252.0)
    frame_at(x0_, y0_, (t_[0] * side, t_[1] * side), PH_F1, "land", 2.2, "gold", "PL", z_c=PH_F1 + 4.2)
for u_ in (-12.0, 0.0, 12.0):
    llight(LB_M, u_, 240.0, PH_F1 + 9.0, 1600, 16, temp=3000, name="lobby light")
llight(LB_M, 0.0, 268.5, PH_F1 + 2.0, 900, 10, color=PH_GOLD, name="lobby glass glow")
plate_polar("PL", PH_LOBBY[0] + 0.4, R_PO + 0.12, PH_F1 + 2.4, facing="out", scale=2.0, name="plate PL")
R13_LOG.append("lobby: reception, reflecting pool, 3 chandeliers, sign, 2 lounges, 2 sculptures, 2 paintings")

# =============================================================================================== 6. the forty mansions
PH_LAYOUT = {"levels": [PH_F1, PH_F2, PH_TOP], "radii": [R_PI, R_PO, R_MO], "lobby": list(PH_LOBBY), "mansions": []}
_mcount = {"pools": 0, "cars": 0, "beds": 0, "treads": 0}


def ncart_hall_shell(k, a, b):
    """r29b: unit k as an NCART station hall -- the shell only (a mansion's floor, ceiling, party walls, glass and front
    door, both floors' height open: 12.6 m), in the promenade's finish. NCART's stairs, signs and furniture: build29."""
    sid = PH_HALL_SID(k)
    stid, stnm = PH_NCART_HALLS[k]
    p.folder("CP %s NCART hall (%s)" % (sid, stnm), "#D36BD3")
    F1, TOP = PH_F1, PH_TOP
    edges = [a + (b - a) * i / PH_NSEG for i in range(PH_NSEG + 1)]
    for i in range(PH_NSEG):
        s0, s1 = edges[i], edges[i + 1]
        for j, (r0, r1) in enumerate(zip(PH_BANDS, PH_BANDS[1:])):
            r0x, r1x = r0 - (0.1 if j == 0 else 0.0), r1 + (0.25 if j == 3 else 0.0)
            polar_tile(s0, s1, r0x, r1x, F1, "floor", "mikoshi_white", sid + " floor")
            polar_tile(s0, s1, r0x, r1x, TOP, "light", "dim", sid + " ceiling")
        mm_, ln_ = (s0 + s1) / 2.0, chord(R_MO + 0.25, s1 - s0) + 0.05
        box_polar(mm_, (R_PO - 0.1 + R_MO + 0.25) / 2.0, F1 - 1.0, F1, ln_, R_MO + 0.25 - R_PO + 0.1, sid + " floor collision")
        box_polar(mm_, (R_PO + R_MO) / 2.0, TOP, TOP + 1.0, ln_, R_MO - R_PO + 0.3, sid + " lid collision")
    radial_wall(a, F1, TOP - F1, +1, r0=R_PO, r1=R_MO, name=sid + " party wall", a=AR_WALL_LONG)
    radial_wall(b, F1, TOP - F1, -1, r0=R_PO, r1=R_MO, name=sid + " party wall", a=AR_WALL_LONG)
    dlo, dhi = PH_DOORS[k]
    n0 = len(p.added)
    for lo, hi in ((a, dlo), (dhi, b)):
        arc_wall(lo, hi, R_PO + 0.02, F1, wall_rows(AR_WALL_LONG, TOP - F1, 4.2), True, name=sid + " front wall")
    arc_wall(dlo, dhi, R_PO + 0.02, F1 + PH_DOOR_H, wall_rows(AR_WALL_LONG, TOP - F1 - PH_DOOR_H, 4.2), True,
             name=sid + " front wall")
    _o13 = outw((dlo + dhi) / 2.0)
    DOORWAYS.append({"src": "ncart hall", "name": sid + " entrance", "pa": P(dlo, R_PO + 0.02), "pb": P(dhi, R_PO + 0.02),
                     "z0": F1, "h": PH_DOOR_H, "face": (_o13[0], _o13[1]), "ids": _new_ids(n0)})
    arc_wall(a, b, R_MO, F1, [(GLASS, 6.3), (GLASS, 6.3)], False, name=sid + " glass")
    # two glass rooms in the corners on the glass, where a mansion's side bedrooms were: NCART's lounge (CW) and the
    # station's office (CCW), each with a real door from the hall's window side -- r17 numbers the palace's doors in
    # the order they are built, and these two take the bedrooms' numbers (no other door's id changes)
    v1, v2 = edges[1], edges[4]
    for th_p in (v1, v2):
        for tw in (+1, -1):
            radial_wall(th_p, F1, TOP - F1, tw, r0=260.0, r1=R_MO, door=(261.0, 264.0, 2.45),
                        name=sid + (" lounge" if th_p == v1 else " office"), a=AR_WALL_LONG)
    arc_wall(a, v1, 260.0, F1, [(GLASS, 6.3), (GLASS, 6.3)], True, name=sid + " lounge glass")
    arc_wall(v2, b, 260.0, F1, [(GLASS, 6.3), (GLASS, 6.3)], True, name=sid + " office glass")
    m = (a + b) / 2.0
    PH_LAYOUT.setdefault("ncart_halls", []).append({"id": sid, "n": k, "station": stid, "name": stnm, "a0": round(a, 4),
                                                    "a1": round(b, 4), "door": [round(c, 3) for c in lxy(m, 0.0, R_PO + 1.5)] + [F1]})


def mansion(k, a, b):
    if k in PH_NCART_HALLS:          # r29b: an NCART station hall, not a home
        return ncart_hall_shell(k, a, b)
    sid = "PH%02d" % k
    th = PH_THEMES[(k - 1) % len(PH_THEMES)]
    m = (a + b) / 2.0
    edges = [a + (b - a) * i / PH_NSEG for i in range(PH_NSEG + 1)]
    v1, v2 = edges[1], edges[4]                      # the void (great room) spans segments 1..3
    p.folder("CP %s Penthouse %d" % (sid, k), "#E8C872")
    F1, F2, TOP = PH_F1, PH_F2, PH_TOP
    pool = th["pool"]
    pa0, pa1 = m - 2.25, m + 2.25                    # the pool: 4.5 deg (3 x 1.5) along the glass, r 261.5..268.5
    PR0, PR1 = 261.5, 268.5

    def void(i, j):      # upper-floor cells left open: the great room, and the staircase's cell
        return (1 <= i <= 3 and j in (1, 2)) or (i == 4 and j == 1)

    # ---- floors, slab, ceilings
    for i in range(PH_NSEG):
        s0, s1 = edges[i], edges[i + 1]
        for j, (r0, r1) in enumerate(zip(PH_BANDS, PH_BANDS[1:])):
            r1x = r1 + (0.25 if j == 3 else 0.0)
            r0x = r0 - (0.1 if j == 0 else 0.0)
            if not (pool and j == 3 and 1 <= i <= 3):
                polar_tile(s0, s1, r0x, r1x, F1, "floor", th["floor"], sid + " floor")
            if not void(i, j):
                polar_tile(s0, s1, r0x, r1x, F2, "floor", th["floor"], sid + " upper floor")
                polar_tile(s0, s1, r0x, r1x, F2 - PH_SLAB, "dark" if th["ceil"] == "dark" else th["ceil"],
                           "dim", sid + " ceiling")
            polar_tile(s0, s1, r0x, r1x, TOP, th["ceil"], "dim", sid + " upper ceiling")
        # collision, merged along each segment: the ground floor (up to the pool's band), the upper floor's runs, the lid
        mm_, ln_ = (s0 + s1) / 2.0, chord(R_MO + 0.25, s1 - s0) + 0.05
        g_hi = 260.0 if (pool and 1 <= i <= 3) else R_MO + 0.25
        box_polar(mm_, (R_PO - 0.1 + g_hi) / 2.0, F1 - 1.0, F1, ln_, g_hi - R_PO + 0.1, sid + " floor collision")
        # r22: a box a band, as long as the band's outer edge: one box a run, as long as the glass's, stood up to 0.6 m
        # into the open cells beside it (an invisible ledge over the great room and the stairwell)
        for j in range(4):
            if void(i, j):
                continue
            lo_ = PH_BANDS[j] - (0.1 if j == 0 else 0.0)
            hi_ = PH_BANDS[j + 1] + (0.25 if j == 3 else 0.0)
            box_polar(mm_, (lo_ + hi_) / 2.0, F2 - PH_SLAB, F2, chord(hi_, s1 - s0) + 0.05, hi_ - lo_, sid + " upper floor collision")
        box_polar(mm_, (R_PO + R_MO) / 2.0, TOP, TOP + 1.0, ln_, R_MO - R_PO + 0.3, sid + " lid collision")
    if pool:     # the band along the glass round the pool
        for lo, hi in ((edges[1], pa0), (pa1, edges[4])):
            polar_tile(lo, hi, 260.0, 270.25, F1, "floor", th["floor"], sid + " floor", collision=(F1 - 1.0, F1))
        for r0, r1 in ((260.0, PR0), (PR1, 270.25)):
            polar_tile(pa0, pa1, r0, r1, F1, "floor", th["trim"], sid + " pool deck", collision=(F1 - 1.0, F1))
        polar_pool(pa0, pa1, PR0, PR1, F1, depth=1.25, light_color=th["accent"], light_every=1, name=sid + " pool")
        _mcount["pools"] += 1
    # ---- walls: party walls, the front (inside face), the glass, the upper floor's partitions and the master's glass
    radial_wall(a, F1, TOP - F1, +1, r0=R_PO, r1=R_MO, name=sid + " party wall", a=AR_WALL_LONG)
    radial_wall(b, F1, TOP - F1, -1, r0=R_PO, r1=R_MO, name=sid + " party wall", a=AR_WALL_LONG)
    dlo, dhi = PH_DOORS[k]
    n0 = len(p.added)
    for lo, hi in ((a, dlo), (dhi, b)):
        arc_wall(lo, hi, R_PO + 0.02, F1, wall_rows(AR_WALL_LONG, TOP - F1, 4.2), True, name=sid + " front wall")
    arc_wall(dlo, dhi, R_PO + 0.02, F1 + PH_DOOR_H, wall_rows(AR_WALL_LONG, TOP - F1 - PH_DOOR_H, 4.2), True,
             name=sid + " front wall")
    _o13 = outw((dlo + dhi) / 2.0)
    DOORWAYS.append({"src": "penthouse", "name": sid + " entrance", "pa": P(dlo, R_PO + 0.02), "pb": P(dhi, R_PO + 0.02),
                     "z0": F1, "h": PH_DOOR_H, "face": (_o13[0], _o13[1]), "ids": _new_ids(n0)})
    arc_wall(a, b, R_MO, F1, [(GLASS, 6.3), (GLASS, 6.3)], False, name=sid + " glass")
    for th_p in (v1, v2):        # bedroom partitions on the upper floor, r 260..270, a door each
        for tw in (+1, -1):
            radial_wall(th_p, F2, TOP - F2, tw, r0=260.0, r1=R_MO, door=(261.0, 264.0, 2.45), name=sid + " partition",
                        a=AR_WALL_LONG)
    arc_wall(v1, v2, 260.0, F2, [(GLASS, TOP - F2)], True, name=sid + " master suite glass")
    # ---- railings on the upper floor round the great room and the stairwell
    t1, t2 = tang(v1), tang(v2)
    arc_wall(v1, v2, 240.0, F2, [(GLASS_RAIL, RAIL_H)], False, name=sid + " gallery railing", coll_top=F2 + RAIL_H + 0.1)
    chord_wall(P(v1, 240.0), P(v1, 260.0), F2, [(GLASS_RAIL, RAIL_H)], (-t1[0], -t1[1]), name=sid + " gallery railing",
               coll_top=F2 + RAIL_H + 0.1)
    chord_wall(P(v2, 250.0), P(v2, 260.0), F2, [(GLASS_RAIL, RAIL_H)], (t2[0], t2[1]), name=sid + " gallery railing",
               coll_top=F2 + RAIL_H + 0.1)
    arc_wall(v2, b, 250.0, F2, [(GLASS_RAIL, RAIL_H)], True, name=sid + " gallery railing", coll_top=F2 + RAIL_H + 0.1)
    # ---- the floating staircase: 25 rises of 0.252 m up to the upper floor, rising inwards along the CCW party wall
    U0_ST, U1_ST = 13.5, 16.9                         # the staircase's width (u)
    NST = 25
    rise = (F2 - F1) / NST
    v_bot, v_top = 249.5, 241.5
    run = (v_bot - v_top) / (NST - 1)
    uc = (U0_ST + U1_ST) / 2.0
    for s in range(1, NST):
        z_s = F1 + rise * s
        vc = v_bot - run * (s - 0.5)
        lput(A["AR_FLOOR"], m, uc, vc, z_s, scale=((U1_ST - U0_ST) / 6.0, (run + 0.01) / 6.0, 2.0), app=th["trim"],
             anchor=(-3, -3, 0.003), name=sid + " stair tread")
        lbox(m, (U0_ST + 17.7) / 2.0, vc, z_s - 0.3, z_s, 17.7 - U0_ST, run + 0.02, sid + " stair collision")
        _mcount["treads"] += 1
    # r22 (the owner, 2026-11-17: "the resident mansions staircase are cutoff at the top leaving players where they can
    # fall threw the floor"): the landing reached v 240 while the upper floor's edge (segment 4's tile and box, square to
    # the segment's middle, 3.2 deg off the frame's) stops at v 239.4..239.8: a 0.2-0.6 m slot across the top of the
    # stairs. The landing now runs on under that edge (2 mm under the floor, so the two never flicker), its open side is
    # the stair's (u 13.5), and glass stands on every edge where the upper floor meets the stairwell: on the floor's own
    # edge from the gallery's corner to the landing, up the landing's open side and down the stair's (stepped panels).
    seg4 = (v2 + b) / 2.0                             # segment 4's middle: its band-0 tile and box are square to it
    _k4 = _m.radians(seg4 - m)
    edge_v = lambda u_: (PH_BANDS[1] - u_ * _m.sin(_k4)) / _m.cos(_k4)     # the upper floor's edge (band 0 | 1) at u
    v_land = edge_v(U1_ST + 0.3) - 0.3                # 0.3 m under the floor at its lowest corner
    lput(A["AR_FLOOR"], m, (U0_ST + U1_ST + 0.3) / 2.0, (v_land + v_top) / 2.0, F2 - 0.002,
         scale=((U1_ST + 0.3 - U0_ST) / 6.0, (v_top - v_land) / 6.0, 1), app=th["floor"], anchor=(-3, -3, 0.003),
         name=sid + " stair landing")
    lbox(m, (U0_ST - 0.02 + 17.8) / 2.0, (v_land + v_top) / 2.0, F2 - PH_SLAB, F2, 17.8 - (U0_ST - 0.02), v_top - v_land,
         sid + " stair landing collision")
    _ga = (240.0 * _m.sin(_m.radians(v2 - m)), 240.0 * _m.cos(_m.radians(v2 - m)))     # the gallery railing's corner
    _ea = (U0_ST - 0.02, edge_v(U0_ST - 0.02))       # where the floor's edge meets the landing's open side
    lwall(m, _ga[0], _ga[1], _ea[0], _ea[1], F2, RAIL_H, (0.0, -1.0), a=GLASS_RAIL, name=sid + " gallery railing",
          target=RAIL_H, coll_top=F2 + RAIL_H + 0.1)
    lwall(m, _ea[0], _ea[1], _ea[0], v_top, F2, RAIL_H, (1.0, 0.0), a=GLASS_RAIL, name=sid + " stair railing", target=RAIL_H,
          coll_top=F2 + RAIL_H + 0.1)
    stair_balustrade(m, U0_ST - 0.02, v_top, v_bot, F1, rise, run, NST, (1.0, 0.0), sid)
    PH_STAIRS.append({"id": sid, "landing_v": [round(v_land, 3), v_top], "edge_v": [round(edge_v(U0_ST), 3),
                      round(edge_v(U1_ST + 0.3), 3)], "railing": [[round(_ga[0], 3), round(_ga[1], 3)], [round(_ea[0], 3), round(_ea[1], 3)]]})
    llight(m, uc, 245.5, F2 + 3.5, 900, 9, temp=th["temp"], name=sid + " stair light")
    # ---- ground floor: the hall with the supercar, the foyer
    lput(A["AR_FLOOR"], m, -10.5, 235.2, F1 + 0.12, scale=(7.0 / 6.0, 5.2 / 6.0, 2.2), app=th["trim"], anchor=(-3, -3, 0.003),
         name=sid + " car dais")
    lbox(m, -10.5, 235.2, F1, F1 + 0.12, 7.0, 5.2, sid + " car dais collision")
    car, dz = PH_CARS[th["car"]]
    x_, y_ = lxy(m, -10.5, 235.2)
    p.entity(car, (x_, y_, F1 + 0.12 + dz), yaw=m + 90.0 + 60.0, name=sid + " supercar")
    lbox(m, -10.5, 235.2, F1 + 0.12, F1 + 1.4, 2.3, 5.0, sid + " supercar collision", yaw=60.0)
    _mcount["cars"] += 1
    for u_ in (-13.0, -8.0):
        llight(m, u_, 235.2, F2 - 1.2, 900, 7, temp=5000, name=sid + " car spot")
    lput(RUG, m, 0.0, 234.6, F1 + 0.005, scale=(2.6, 2.6, 1.0), app=th["rug"], name=sid + " foyer rug")
    for u_, key in ((-3.9, th["sculpt"][0]), (3.9, th["sculpt"][1])):
        x_, y_ = lxy(m, u_, 237.0)
        sculpture(x_, y_, F1, key, m + 90.0, sid)
    lchand(m, 0.0, 234.6, F2 - PH_SLAB, 0.32, sid + " foyer", inten=1300, temp=th["temp"])
    # ---- the great room (both floors high): fireplace, lounge, piano, chandelier, palms
    lput(PH_A["FIREPLACE"], m, 0.0, 245.0, F1 + 0.285, name=sid + " fireplace")
    llight(m, 0.0, 245.0, F1 + 0.9, 1400, 8, color=(1.0, 0.55, 0.2), name=sid + " fire glow")
    sofa = PH_A["RICH_SOFA"] if th["sofa"] == "rich" else A["SOFA_NK"]
    LC = 252.6
    for (u_, v_, yaw_) in ((0.0, LC - 2.6, 180.0), (0.0, LC + 2.6, 0.0), (-3.0, LC, -90.0), (3.0, LC, 90.0)):
        lput(sofa, m, u_, v_, F1, yaw=yaw_, name=sid + " lounge sofa")
    lput(RUG, m, 0.0, LC, F1 + 0.005, scale=(3.4, 3.4, 1.0), app=th["rug"], name=sid + " lounge rug")
    for u_ in (-0.85, 0.85):
        lput(A["LOW_TABLE"], m, u_, LC, F1, name=sid + " lounge table")
    lput(PIANO, m, -6.0, 244.0, F1, yaw=35.0, name=sid + " grand piano")
    lbox(m, -6.0, 244.0, F1, F1 + 1.0, 2.0, 2.4, sid + " grand piano collision", yaw=35.0)
    lchand(m, 0.0, LC, TOP, 0.55, sid + " great room", inten=2600, temp=th["temp"])
    for u_, v_ in ((-8.6, 241.2), (8.6, 241.2), (-8.6, 258.8), (8.6, 258.8)):
        lpalm(m, u_, v_, F1, big=(v_ > 250))
    for u_ in (-7.5, 7.5):
        llight(m, u_, 250.0, F1 + 8.5, 1500, 14, temp=th["temp"], name=sid + " great room light")
        llight(m, u_ * 1.9, 249.0, F1 + 0.6, 700, 7, color=th["accent"], name=sid + " accent light")
    # ---- dining (CW side, under the gallery)
    DU, DV = -13.7, 250.0
    lput(A["MARBLE_TABLE"], m, DU, DV, F1, yaw=90.0, name=sid + " dining table")
    lbox(m, DU, DV, F1, F1 + 0.9, 2.8, 7.4, sid + " dining table collision")
    for dv in (-2.6, -0.9, 0.9, 2.6):
        lput(PH_A["CHAIR"], m, DU + 1.95, DV + dv, F1, yaw=90.0, name=sid + " dining chair")
        lput(PH_A["CHAIR"], m, DU - 1.95, DV + dv, F1, yaw=-90.0, name=sid + " dining chair")
    lput(PH_A["CHAIR"], m, DU, DV - 4.35, F1, yaw=180.0, name=sid + " dining chair")
    lput(PH_A["CHAIR"], m, DU, DV + 4.35, F1, yaw=0.0, name=sid + " dining chair")
    lchand(m, DU, DV, F2 - PH_SLAB, 0.3, sid + " dining", inten=1200, temp=th["temp"])
    put(PH_A["GLASS_CAB"], a + _m.degrees(0.48 / 243.0), 243.0, F1, yaw_local=-90.0, name=sid + " display cabinet")
    # ---- kitchen (CCW side, past the foot of the stairs)
    for i in range(5):
        r_ = 251.0 + 1.401 * i
        put(PH_A["KITCHEN"], b - _m.degrees(0.03 / r_), r_, F1, yaw_local=90.0, app="rich_wood", name=sid + " kitchen")
    box_polar(b - _m.degrees(0.5 / 254.5), 254.5, F1, F1 + 1.05, 7.1, 1.0, sid + " kitchen collision", yaw_local=90.0)
    put(PH_A["FRIDGE"], b - _m.degrees(0.45 / 258.75), 258.75, F1, yaw_local=90.0, app="marble", name=sid + " fridge")
    for dv in (0.0, 1.7):
        lput(PH_A["ISLAND"], m, 12.4, 253.2 + dv, F1, yaw=180.0, app="rich_wood", name=sid + " kitchen island")
    lbox(m, 12.75, 254.9, F1, F1 + 1.0, 0.8, 3.4, sid + " kitchen island collision")
    for dv in (0.6, 1.7, 2.8):
        lput(BAR_STOOL, m, 11.8, 253.2 + dv, F1, name=sid + " bar stool")
    llight(m, 13.5, 255.5, F2 - 1.0, 1100, 9, temp=4000, name=sid + " kitchen light")
    # ---- along the glass: the pool (three looks) or a sky lounge; billiards (CW corner); the bar (CCW corner)
    if pool:
        for u_ in (-6.0, -2.0, 2.0, 6.0):
            lput(A["DECK_CHAIR"], m, u_, 258.0, F1, yaw=180.0, name=sid + " pool lounger")
        lpalm(m, -12.2, 268.6, F1, big=True)      # r42: 0.4 m in: its corner stood 0.3 m into the window
    else:
        for u_ in (-6.5, 6.5):
            lput(sofa, m, u_, 263.2, F1, yaw=180.0, name=sid + " sky lounge sofa")
            lput(A["SOFA_NK_B"], m, u_ - 2.7, 265.0, F1, yaw=-90.0, name=sid + " sky lounge sofa")
            lput(A["SOFA_NK_B"], m, u_ + 2.7, 265.0, F1, yaw=90.0, name=sid + " sky lounge sofa")
            lput(A["LOW_TABLE"], m, u_, 265.0, F1, name=sid + " sky lounge table")
            lput(RUG, m, u_, 265.0, F1 + 0.005, scale=(2.6, 2.6, 1.0), app=th["rug"], name=sid + " sky lounge rug")
        lput(PH_A["BILLIARD"], m, 0.0, 262.6, F1, yaw=0.0, name=sid + " billiard table")
        lbox(m, 0.0, 262.6, F1, F1 + 0.86, 3.2, 1.8, sid + " billiard table collision")
        llight(m, 0.0, 262.6, F1 + 3.0, 900, 6, temp=3400, name=sid + " billiard light")
    if pool:
        lput(PH_A["BILLIARD"], m, -14.6, 266.0, F1, yaw=90.0, name=sid + " billiard table")
        lbox(m, -14.6, 266.0, F1, F1 + 0.86, 1.8, 3.2, sid + " billiard table collision")
        llight(m, -14.6, 266.0, F1 + 3.0, 900, 6, temp=3400, name=sid + " billiard light")
    for i in range(3):
        lput(A["BAR"], m, 15.1, 261.5 + 2.0 * i, F1, yaw=180.0, app="default", name=sid + " home bar")
    lbox(m, 14.8, 264.5, F1, F1 + 1.1, 0.7, 6.0, sid + " home bar collision")
    for dv in (1.0, 3.0, 5.0):
        lput(BAR_STOOL, m, 13.8, 261.5 + dv, F1, name=sid + " bar stool")
    llight(m, 15.0, 264.5, F1 + 3.2, 800, 6, color=th["accent"], name=sid + " bar light")
    llight(m, 0.0, 266.0, F1 + 5.0, 1300, 13, temp=th["temp"], name=sid + " glass light")
    # ---- upper floor: the hall and study (front), the galleries, the master suite and two bedrooms (rear)
    lput(sofa, m, 0.0, 236.4, F2, yaw=180.0, name=sid + " hall sofa")
    lput(A["LOW_TABLE"], m, 0.0, 238.0, F2, name=sid + " hall table")
    lput(RUG, m, 0.0, 236.8, F2 + 0.005, scale=(2.2, 2.2, 1.0), app=th["rug"], name=sid + " hall rug")
    lput(DESK_C, m, -10.5, 235.4, F2, yaw=0.0, name=sid + " study desk")
    lput(CHAIR_RICH, m, -10.5, 236.5, F2, yaw=0.0, name=sid + " study chair")
    lput(PH_A["GLASS_CAB"], m, -14.2, 230.6, F2, yaw=180.0, name=sid + " study cabinet")
    for u_ in (-4.8, 4.8):
        x0_, y0_ = lxy(m, u_, R_PO + 0.02)
        o_ = outw(m)
        frame_at(x0_, y0_, (o_[0], o_[1]), F2, "land", 1.5, "gold", sid, z_c=F2 + 2.4)
    for u_ in (-8.0, 8.0):
        llight(m, u_, 235.0, F2 + 4.6, 1000, 10, temp=th["temp"], name=sid + " hall light")
    lpalm(m, -13.2, 251.0, F2)
    llight(m, -13.5, 250.0, F2 + 4.6, 800, 9, temp=th["temp"], name=sid + " gallery light")
    llight(m, 14.0, 255.0, F2 + 4.6, 800, 9, temp=th["temp"], name=sid + " gallery light")
    # master suite (segments 1..3, behind the glass at r 260)
    bed(m, 264.2, F2, yaw_local=0.0, duvet_app=th["duvet"], name=sid + " master bed")
    lput(RUG, m, 0.0, 264.6, F2 + 0.005, scale=(2.4, 2.4, 1.0), app=th["rug"], name=sid + " master rug")
    lput(sofa, m, 0.0, 268.4, F2, yaw=180.0, name=sid + " master sofa")
    for v_ in (266.0, 267.5):
        put(PH_A["WARDROBE"], v1 + _m.degrees(0.45 / v_), v_, F2, yaw_local=-90.0, name=sid + " wardrobe")
    lwall(m, 6.4, 261.6, 6.4, 268.2, F2, 2.0, (-1.0, 0.0), a=A["AR_WALL2"], name=sid + " bathroom screen", target=2.0)
    lput(A["RAIN_SHOWER"], m, 8.9, 266.6, TOP - 0.05, name=sid + " rain shower")
    lput(PH_A["TOILET"], m, 9.6, 260.45, F2, yaw=180.0, name=sid + " toilet")
    llight(m, 0.0, 264.0, F2 + 4.8, 1100, 10, temp=th["temp"], name=sid + " master light")
    llight(m, 8.5, 265.0, F2 + 4.2, 700, 6, temp=4200, name=sid + " bathroom light")
    _mcount["beds"] += 1
    # the two side bedrooms (segment 0 and 4, r 260..270): head against the party wall
    for side, wall_th, yl in ((-1, a, 90.0), (+1, b, -90.0)):
        r_b = 265.2
        th_b = wall_th - side * _m.degrees((1.414 + 0.12) / r_b)
        bed(th_b, r_b, F2, yaw_local=yl, duvet_app=th["duvet"], name=sid + " bedroom bed")
        _mcount["beds"] += 1
        # r41: in the bedroom, against its party wall with the master suite (it stood on the suite's side, half inside
        # the suite's second wardrobe, its doors to the wall)
        thw = (v1 if side < 0 else v2) + side * _m.degrees(0.42 / 268.4)
        put(PH_A["WARDROBE"], thw, 268.4, F2, yaw_local=90.0 if side < 0 else -90.0, name=sid + " wardrobe")
        light(th_b, r_b, F2 + 4.6, 800, 8, temp=th["temp"], name=sid + " bedroom light")
    # the door's light curtain from inside is the same pair of panels (built with the promenade)
    PH_LAYOUT["mansions"].append({"id": sid, "n": k, "theme": th["key"], "a0": round(a, 4), "a1": round(b, 4),
                                  "door": [round(c, 3) for c in lxy(m, 0.0, R_PO + 1.5)] + [F1],
                                  "pool": pool, "car": th["car"]})


for k, a, b in PH_MANSIONS:
    mansion(k, a, b)
PH_LAYOUT["stair_tops"] = PH_STAIRS          # r22
R13_LOG.append("mansions: %d (pools %d, supercars %d, beds %d, stair treads %d, stair tops %d); NCART halls: %d (units %s)" %
               (len(PH_MANSIONS) - len(PH_NCART_HALLS), _mcount["pools"], _mcount["cars"], _mcount["beds"], _mcount["treads"],
                len(PH_STAIRS), len(PH_NCART_HALLS), ", ".join(str(k_) for k_ in sorted(PH_NCART_HALLS))))

# =============================================================================================== 7. the hull cut out of all of it
# Every cut box splits the station mesh's triangles along its faces, and the game takes at most 65,535 vertices in one
# part of a mesh. The station's main part (chunk 0, "lambert1") has 59,407 after r13's 250 boxes; this level's two rings
# in 3 deg boxes added 8,015 (67,422: the export failed), in 10 deg boxes with a 1.5 deg box at each end 4,320 (63,727,
# counted in NCWE Studio: api.meshedit.select {by: part, part: 0} in vertex mode). So: few, large boxes.
PH_CUT_STEP, PH_CUT_END = 10.0, 1.5


def cut_ring_spans(a0, a1, step, end):
    """The ring's pieces: an end piece of `end` deg at each end (none if 0), the rest in pieces of at most `step`."""
    spans = []
    lo, hi = a0, a1
    if end > 0:
        spans.append((a0, a0 + end))
        lo, hi = a0 + end, a1 - end
    n = max(1, int(_m.ceil((hi - lo) / step - 1e-9)))
    spans += [(lo + (hi - lo) * k / n, lo + (hi - lo) * (k + 1) / n) for k in range(n)]
    if end > 0:
        spans.append((a1 - end, a1))
    return spans


def cut_ring2(spans, r0, r1, z0, z1, name):
    """cut_ring over the given pieces: one chord box per piece, r0..r1 at its middle, covering r1 at its ends."""
    for s0, s1 in spans:
        th, d = (s0 + s1) / 2.0, s1 - s0
        x, y = P(th, (r0 + r1) / 2.0)
        station_cut((x, y, (z0 + z1) / 2.0), tang(th), r1 - r0, z1 - z0, 2.0 * r1 * _m.sin(_m.radians(d / 2.0)) + 0.05,
                    "%s %.1f" % (name, th))


_cuts0 = len(CUTS)
PH_SPANS = cut_ring_spans(CIN_E, CIN_W, PH_CUT_STEP, PH_CUT_END)
cut_ring2(PH_SPANS, R_PI - 0.4, R_MO + 0.9, PH_F1 + 0.03, PH_TOP + 0.4, "Penthouse level")
# the rim's inner skin stood right behind the promenade's glass (its bulge, r 215..224, and the thicker stretches round
# 0 and 180 deg, to r 195): cut away in the glass's height so the promenade looks out across the core
cut_ring2(PH_SPANS, 193.0, R_PI - 0.4, PH_F1 + 0.03, PH_F1 + PROM_H - 0.03, "Penthouse promenade view")
R13_LOG.append("station cut-out: %d cut boxes over the promenade, the lobby and the mansions (%d in all)" %
               (len(CUTS) - _cuts0, len(CUTS)))

# =============================================================================================== 8. real water for the new pools
def _water13():
    done = {}
    for oid, o in p.added.items():
        if not o.get("Mesh") or o["Mesh"]["Path"] != WATER_SHEET:
            continue
        sc = o["Transform"]["Scale"]
        ln, w = sc["X"] * 44.322, sc["Y"] * 68.563
        o["Mesh"] = {"Hash": fnv1a64(PATCH_MESH), "Path": PATCH_MESH, "Appearance": "swimming_pool"}
        o["Transform"]["Scale"] = {"X": round(ln / 10.0, 5), "Y": round((w + 0.2) / 10.0, 5), "Z": 1}
        o["Template"] = _json13.loads(_json13.dumps(PATCH_TEMPLATE))
        o["Replaces"] = []
        o["Occluder"] = {"Type": "None", "AutohideScale": 255}
        done[o["Name"].split(" ")[0]] = done.get(o["Name"].split(" ")[0], 0) + 1

    return done


_wdone = _water13()
R13_LOG.append("water patches: %d (%d pools)" % (sum(_wdone.values()), len(_wdone)))

# =============================================================================================== 9. sectors, the lift's stop name
# the deck in boxes round the shafts; the cinema bridge's sector (C3, x -15002.5..-14992.5) keeps the strip at the lift's door
for x0_, x1_, y0_, y1_ in ((DK_X0 - 0.5, -15002.5, DK_Y0 - 0.5, -5003.8), (-14992.5, DK_X1 + 0.5, DK_Y0 - 0.5, -5003.8),
                           (-15007.0, -15002.5, -5003.8, -5002.22),
                           (DK_X0 - 0.5, DK_X1 + 0.5, -4997.25, DK_Y1 + 0.5),
                           (DK_X0 - 0.5, -15007.0, -5003.8, -4997.25), (-14993.0, DK_X1 + 0.5, -5003.8, -4997.25)):
    sector("CD", "Cinema level lift deck", "box", x0=x0_, x1=x1_, y0=y0_, y1=y1_, z0=D1_Z - 2.0, z1=D1_Z + 6.0)
sector("C9", "Bridge to the Penthouses", "box", x0=CX0 - 1.0, x1=CX1 + 1.0, y0=DK_Y1 + 0.5, y1=Y_N_END + 0.3, z0=D1_Z - 2.0,
       z1=D1_Z + 6.0)
sector("CE", "East bridge (cinema level)", "box", x0=DK_X1 + 0.5, x1=X_E_END + 0.3, y0=MOUTH_EW[0] - 1.0, y1=MOUTH_EW[1] + 1.0,
       z0=D1_Z - 2.0, z1=D1_Z + 6.0)
sector("CW", "West bridge (cinema level)", "box", x0=X_W_END - 0.3, x1=DK_X0 - 0.5, y0=MOUTH_EW[0] - 1.0, y1=MOUTH_EW[1] + 1.0,
       z0=D1_Z - 2.0, z1=D1_Z + 6.0)
sector("PL", "Penthouse lobby", "ring", a0=PH_LOBBY[0], a1=PH_LOBBY[1], r0=R_PO - 0.2, r1=R_MO + 1.0, z0=PH_F1 - 2.0,
       z1=PH_TOP + 1.0)
for k, a, b in PH_MANSIONS:
    if k in PH_NCART_HALLS:      # r29b: the hall (its stairs' head is the station's entrance sector, NCE.., inserted first)
        # (one sector a unit, as before: the monitoring office's video wall shows one screen a sector, in order)
        sector(PH_HALL_SID(k), "NCART hall (%s)" % PH_NCART_HALLS[k][1], "ring", a0=a, a1=b, r0=R_PO - 0.2, r1=R_MO + 1.0,
               z0=PH_F1 - 2.0, z1=PH_TOP + 1.0)
        continue
    sector("PH%02d" % k, "Penthouse %d (%s)" % (k, PH_THEMES[(k - 1) % len(PH_THEMES)]["name"]), "ring", a0=a, a1=b,
           r0=R_PO - 0.2, r1=R_MO + 1.0, z0=PH_F1 - 2.0, z1=PH_TOP + 1.0)
sector("PP", "Penthouse promenade", "ring", a0=CIN_E, a1=CIN_W, r0=R_PI - 0.5, r1=R_PO - 0.2, z0=PH_F1 - 2.0,
       z1=PH_F1 + PROM_H + 1.0)
grand["Floors"][0]["Name"] = "Palace Cinema - Penthouses"

R13_INFO = {"net": {key: (len(t) - R13_START[key]) for key, t in (("meshes", p.added), ("elements", p.elements),
                                                                   ("collisions", p.collisions))},
            "cuts": len(CUTS) - R13_START["cuts"]}
print("build13:", "; ".join(R13_LOG), "| net change", R13_INFO)
