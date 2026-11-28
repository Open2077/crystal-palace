"""r24: the palace's accent strips, planned from the world itself (pure: no project I/O; build24.py places them).

The owner (2026-11-18): "add some accent and strip lights throughout the palace" -- per-area colours, on the floor
edges and on the bars, counters and stairs (with the railings), a subtle glow.

The strip is the game's own neon line: the Orbitron sign font's thin line (city_deco_font_orbitron_mesh_line_thin_c,
0.728 m long, 3 cm deep, 4 cm high, 12 triangles), whose looks are the city's neon colours with dim and mid variants.
Stretched along its length it becomes an LED line of any length; it has no collision.

What is lit, all read off the world as built:
  floor edges  the foot of every wall and glass wall of the halls, walkways, bridges, promenades and corridors: the
               bottom row of the walls' own modules (the Arasaka wall and glass modules every builder uses), where
               there is floor in front of the module's face and nothing stands against it (the collision boxes of
               everything else cut the line: columns, counters, machines, planters, partitions, door frames).
               Doorways are gaps in the walls, so the lines stop at them. Private rooms are left alone.
  counters     every bar, back-bar, food and service counter and reception desk: a line under the top's lip along
               each face that is open to the room (not against a wall or buried in another box), and a small glow
               in front of it (one per ~10 m on the long bars).
  stairs       every step's nosing (the mansions' and the server room's stairs, the cinema's aisle steps, the pools'
               and hot tubs' steps).
  railings     the top of every railing and glass balustrade (mansion galleries and stairs, the server room's stair
               and landing, the mezzanines, the lagoon deck and the boardwalk).
"""
import math
import re

STRIP = ("base\\environment\\decoration\\advertising\\signage\\city_deco_font\\"
         "city_deco_font_orbitron_mesh_line_thin_c.mesh")
STRIP_L, STRIP_D, STRIP_H = 0.728, 0.03, 0.04     # local X (centred), local Y (0..0.03, pivot at the back), local Z (centred)
MAX_PIECE, MIN_PIECE = 12.0, 0.6

# the looks (Studio's night preview, r24): dim = cyan, blue_dim = ice blue, blue_mid = blue, orange_mid = amber gold,
# yellow_dim = warm yellow, pink_mid = magenta, empathy_mid = violet, empathy_green_mid = teal, dark_green = green,
# red_low = red. All are the font's subdued variants (the owner chose a subtle glow).
LOOK = {"cyan": "dim", "ice": "blue_dim", "blue": "blue_mid", "gold": "orange_mid", "warm": "yellow_dim",
        "magenta": "pink_mid", "violet": "empathy_mid", "teal": "empathy_green_mid", "green": "dark_green",
        "red": "red_low"}
RGB = {"cyan": (0.25, 0.9, 1.0), "ice": (0.45, 0.65, 1.0), "blue": (0.2, 0.4, 1.0), "gold": (1.0, 0.6, 0.15),
       "warm": (1.0, 0.85, 0.45), "magenta": (1.0, 0.25, 0.8), "violet": (0.6, 0.3, 1.0), "teal": (0.2, 1.0, 0.8),
       "green": (0.3, 0.9, 0.35), "red": (1.0, 0.15, 0.12)}

# the colour of each area (sector id); None = left dark (unbuilt stretches, the shuttle)
AREA = {
    # walkways, bridges, the Sky Deck and Sky Port, the lift decks, the arrivals hall and the North Hall: cyan
    "C1": "cyan", "C2": "cyan", "C3": "cyan", "C4": "cyan", "C5": "cyan", "C7": "cyan", "C8": "cyan", "C9": "cyan",
    "CE": "cyan", "CW": "cyan", "CD": "cyan", "T1": "cyan", "T3": "cyan", "L1": "cyan", "L7": "cyan",
    # the casinos, the Galleria and the VIP rooms: gold (their bars magenta)
    "L2": "gold", "L3": "gold", "W2": "gold", "W2C": "gold", "VP": "gold", "VH": "gold", "VS": "gold",
    "PL": "gold", "PP": "gold",
    # the nightclub magenta, Cloud Nine and the Sky Lounge violet
    "L4": "magenta", "CN": "violet", "L5": "violet",
    # the Terrarium and the Sky Garden green, the Snow Realm ice blue, the Arms Market and the Core red
    "L6": "green", "W3": "green", "L10": "ice", "L9": "red", "RC": "red", "W1": "red",
    # the Food Hall and the Grand Hotel warm
    "L8": "warm", "U4": "warm", "U6": "warm", "HE": "warm", "HW": "warm",
    # the resort (lobby, pool deck, spa) and the Medbay teal
    "U1": "teal", "U2": "teal", "U3": "teal", "MB": "teal",
    # staff areas blue
    "U5": "blue", "CQ": "blue", "LB": "blue", "T2": "blue", "T2S": "blue", "T2M": "blue", "SL": "blue", "SP": "blue",
    "SR": "blue", "MT": "blue",
    "LX": None, "UX": None, "SH": None, "C0": None, "C6": None,
}
THEME = {"Arasaka Noir": "red", "Konpeki White": "cyan", "Gold Empire": "gold", "Jade Garden": "green",
         "Midnight Violet": "violet"}
GOLD_AREAS = ("L2", "L3", "W2", "W2C", "VP", "VH", "VS")      # casino bars: magenta

# the wall modules every builder uses (chord_wall's convention: local +Y is the face, the face at local y = max):
# (bounds min, bounds max, the plane each side shows at (local y): front, back). Measured in NCWE Studio (r24, rays at
# the foot and up the wall): the Arasaka wall is a thin panel at its front plane, seen from both sides there (two of
# them back to back at one line make a double-faced wall: the room front walls, the partitions); the glass wall's
# frame reaches its front plane at the foot (the pane stands 0.2 m back) and its back plane behind.
WALL_ASSETS = {
    "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_wall_a_l600.mesh":
        ((-6.001, 0.0, 0.0), (0.0, 0.202, 4.001), 0.202, 0.202),
    "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_glass_wall_a_h600_l600.mesh":
        ((-3.0, -0.051, 0.0), (0.0, 0.401, 6.0), 0.401, -0.051),
    # r27: the Sky Port airlocks' bulkheads (Cynosure's techpanel walls, their face at local y 0.2; built after r24's
    # strips were planned -- r27 moves the strips at the airlocks onto them)
    "base\\environment\\architecture\\common\\int\\int_common_techpanel_a\\int_common_techpanel_a_wall_h400_l200_a.mesh":
        ((-2.02, 0.0, 0.0), (0.02, 0.25, 3.8), 0.2, 0.2),
}
# walls of private rooms and of odd little rooms get no floor line
WALL_SKIP = re.compile(r"^(room party wall|PH\d+ |SR\d+ |NCH\d+ front wall|cabin |suite wall|party wall|changing room|office |range lane|"
                       r"sauna|cash cage|lap pool|maintenance (janitor|restroom|toilet)|galleria casino cashier|"
                       r"shuttle)")

# the steps' treads as laid (r24: their collision boxes run on under the balustrades and into the walls, so the nosing
# follows the tread itself): the Arasaka floor tile (its top at local z 0.003) and the pool kit's floor (a plane at 0)
TREAD_ASSETS = {
    "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_floor_a_l600.mesh":
        ((-6.0, -6.0), (0.0, 0.0), 0.003),
    "base\\environment\\architecture\\common\\pool\\pool_a_floor_w300_l300_a.mesh": ((-3.0, 0.0), (0.0, 3.0), 0.0),
}
TREAD_RE = re.compile(r"(stair tread|aisle step floor|pool step|tub step|jacuzzi step)$")
FLOOR_RE = re.compile(r"(floor|deck|landing)( filler| patch)? collision$")
NOT_OBSTACLE_RE = re.compile(r"(floor|ceiling|lid|roof|deck|landing|bottom)( filler| patch)? collision$|"
                             r"(floor|ceiling|lid|roof) collision \(")
WALLISH_RE = re.compile(r"(wall|glass|lintel|transom|side panel)( \w+)? collision$")
COUNTER_RE = re.compile(r"(\bbar|back-bar|back bar|counter) collision( \(r\d+\))?$")
COUNTER_NOT = re.compile(r"(stool|shelves|table|sofa|chair|seats)")
COUNTERISH_RE = re.compile(r"(\bbar|back-bar|back bar|counter|desk|reception) collision( \(r\d+\))?$")
# the counters' own meshes, measured in NCWE Studio (r24: asset bounds, local, at yaw 0): their faces are the
# counter's faces. The collision boxes round them are rougher (r16's fitted boxes stand up to 0.6 m off the long
# bars' meshes, the galleria's concierge desks' boxes are a metre longer), so a counter built of these meshes is lit
# from its meshes and its collision boxes only stand in for counters of other meshes (the food hall's counters, the
# back-bars). Not the desks: the reception and concierge desks are tables or floating-top desks, whose boxes and
# bounds stand well off the top (checked in Studio, r24); the kiosks and snack stands are boxed whole, roofs and all.
COUNTER_ASSETS = {
    "base\\environment\\decoration\\furniture\\restaurant\\bar_counter_01\\bar_counter_01_a.mesh":
        ((-0.084, -0.002, 0.0), (0.523, 2.003, 1.1)),
    "base\\environment\\decoration\\small_shops\\stands\\market_stand_01\\market_stand_01_a_counter.mesh":
        ((-1.601, 0.438, -0.002), (1.599, 1.16, 1.101)),
    "ncwe\\custom\\cp_ice_bar_40a8a3\\cp_ice_bar_40a8a3.mesh": ((-3.6, -0.71, 0.0), (3.6, 0.62, 1.12)),
    "base\\environment\\decoration\\furniture\\lab\\lab_table\\lab_table_c.mesh":
        ((-1.128, -0.435, 0.0), (1.128, 0.448, 1.184)),
}
COUNTER_MESH_RE = re.compile(r"(\bbar\b|counter|desk)")
COUNTER_MESH_NOT = re.compile(r"(stool|shelves|table|sofa|chair|seat|bottle|glass|lamp|neon|sign|light|rug|monitor|"
                              r"screen|item|cabin desk)")
MAX_COUNTER_LIGHTS = 4          # a long bar gets a glow every ~10 m (at most this many)
RAIL_RE = re.compile(r"(railing|rail) collision$")      # not the stairs' balustrades: they step up in short panels
STOOLISH_RE = re.compile(r"(stool|chair|seat|sofa|bench|table|lounger|trash can|planter|palm|undergrowth)")


# ------------------------------------------------------------------------------------------------- geometry
def yaw_of(q):
    """Yaw (degrees) of a rotation about Z only (the builder and Studio place walls and boxes upright)."""
    x, y, z, w = q
    if abs(x) > 1e-4 or abs(y) > 1e-4:
        return None
    return math.degrees(2.0 * math.atan2(z, w))


def rot(x, y, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return (x * c - y * s, x * s + y * c)


class Box(object):
    __slots__ = ("name", "cx", "cy", "cz", "yaw", "hx", "hy", "hz", "ex", "ey", "src")

    def __init__(self, name, c, yaw, h, src="main"):
        self.name, self.src = name, src
        self.cx, self.cy, self.cz = c
        self.yaw = yaw
        self.hx, self.hy, self.hz = h
        self.ex = rot(1.0, 0.0, yaw)
        self.ey = rot(0.0, 1.0, yaw)

    @property
    def z0(self):
        return self.cz - self.hz

    @property
    def z1(self):
        return self.cz + self.hz

    def corners(self):
        out = []
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            out.append((self.cx + self.ex[0] * self.hx * sx + self.ey[0] * self.hy * sy,
                        self.cy + self.ex[1] * self.hx * sx + self.ey[1] * self.hy * sy))
        return out

    def aabb(self):
        xs = [c[0] for c in self.corners()]
        ys = [c[1] for c in self.corners()]
        return (min(xs), min(ys), self.z0, max(xs), max(ys), self.z1)

    def contains2d(self, x, y, pad=0.0):
        dx, dy = x - self.cx, y - self.cy
        u = dx * self.ex[0] + dy * self.ex[1]
        v = dx * self.ey[0] + dy * self.ey[1]
        return abs(u) <= self.hx + pad and abs(v) <= self.hy + pad

    def contains(self, x, y, z, pad=0.0):
        return self.z0 - pad <= z <= self.z1 + pad and self.contains2d(x, y, pad)


def boxes_touch(b, o, pad=0.05):
    """Two upright boxes overlapping (or within pad of each other): separating axes in plan, and their heights."""
    if abs(o.cz - b.cz) > o.hz + b.hz:
        return False
    dx, dy = o.cx - b.cx, o.cy - b.cy
    for ax in (b.ex, b.ey, o.ex, o.ey):
        rb = b.hx * abs(b.ex[0] * ax[0] + b.ex[1] * ax[1]) + b.hy * abs(b.ey[0] * ax[0] + b.ey[1] * ax[1])
        ro = o.hx * abs(o.ex[0] * ax[0] + o.ex[1] * ax[1]) + o.hy * abs(o.ey[0] * ax[0] + o.ey[1] * ax[1])
        if abs(dx * ax[0] + dy * ax[1]) > rb + ro + pad:
            return False
    return True


def box_of(col, src="main"):
    t = col["Transform"]
    sh = col["Shapes"][0]
    sp = sh.get("Position") or {"X": 0, "Y": 0, "Z": 0}
    assert abs(sp["X"]) + abs(sp["Y"]) + abs(sp["Z"]) < 1e-6, ("shape off centre", col.get("Name"))
    q = t["Rotation"]
    yaw = yaw_of((q["X"], q["Y"], q["Z"], q["W"]))
    if yaw is None:
        return None
    he = sh["HalfExtents"]
    return Box(col.get("Name") or "", (t["Position"]["X"], t["Position"]["Y"], t["Position"]["Z"]), yaw,
               (he["X"], he["Y"], he["Z"]), src)


class Grid(object):
    def __init__(self, cell=8.0):
        self.cell, self.cells = cell, {}

    def add(self, item, aabb):
        c = self.cell
        for ix in range(int(math.floor(aabb[0] / c)), int(math.floor(aabb[3] / c)) + 1):
            for iy in range(int(math.floor(aabb[1] / c)), int(math.floor(aabb[4] / c)) + 1):
                self.cells.setdefault((ix, iy), []).append(item)

    def near(self, x0, y0, x1, y1):
        c, seen, out = self.cell, set(), []
        for ix in range(int(math.floor(x0 / c)), int(math.floor(x1 / c)) + 1):
            for iy in range(int(math.floor(y0 / c)), int(math.floor(y1 / c)) + 1):
                for it in self.cells.get((ix, iy), ()):
                    if id(it) not in seen:
                        seen.add(id(it))
                        out.append(it)
        return out


def clip_band(poly, n0, n1):
    """poly: [(t, n)] convex; the part with n0 <= n <= n1."""
    def clip(pts, keep, edge):
        out = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            ka, kb = keep(a), keep(b)
            if ka:
                out.append(a)
            if ka != kb:
                f = (edge - a[1]) / (b[1] - a[1])
                out.append((a[0] + (b[0] - a[0]) * f, edge))
        return out
    pts = clip(poly, lambda p_: p_[1] >= n0, n0)
    if pts:
        pts = clip(pts, lambda p_: p_[1] <= n1, n1)
    return pts


def intrudes(part, n0, n1):
    """A clipped outline really inside the band (not only touching one of its edges: no ties on float noise)."""
    return bool(part) and max(p_[1] for p_ in part) - min(p_[1] for p_ in part) > 1e-3


def z_overlap(b, z0, z1):
    """A box reaching into the heights z0..z1 by more than a millimetre."""
    return min(b.z1, z1) - max(b.z0, z0) > 1e-3


def subtract(lo, hi, cuts):
    """[lo, hi] minus the intervals in cuts -> list of (a, b)."""
    out, cur = [], lo
    for a, b in sorted(cuts):
        if b <= cur:
            continue
        if a > cur:
            out.append((cur, min(a, hi)))
        cur = max(cur, b)
        if cur >= hi:
            break
    if cur < hi:
        out.append((cur, hi))
    return [(a, b) for a, b in out if b - a > 1e-6]


def split_long(a, b, max_len=MAX_PIECE):
    n = max(1, int(math.ceil((b - a) / max_len - 1e-9)))
    return [(a + (b - a) * k / n, a + (b - a) * (k + 1) / n) for k in range(n)]


def strip_yaw(nx, ny):
    """Yaw putting the strip's local +Y (its depth, away from its back) along (nx, ny)."""
    return math.degrees(math.atan2(-nx, ny))


# ------------------------------------------------------------------------------------------------- the plan
class Planner(object):
    def __init__(self, sector_of, ring_c, private_rooms, log=print):
        """private_rooms: sector id -> (r0, r1) of its public corridor (the rest of the sector is private rooms)."""
        self.sector_of, self.log = sector_of, log
        self.ring_c, self.private_rooms = ring_c, private_rooms
        self.boxes, self.floors, self.walls, self.bodies, self.treads = [], [], [], [], []
        self.counter_meshes = []
        self.g_obst, self.g_floor, self.g_wall = Grid(), Grid(), Grid()
        self.strips, self.lights = [], []
        self.stats = {"floor edges": 0, "counters": 0, "stairs": 0, "railings": 0, "lights": 0,
                      "skipped": {}, "by_area": {}, "by_colour": {}}

    # ------------------------------------------------------------- inputs
    def add_collisions(self, cols, src):
        for col in cols:
            b = box_of(col, src)
            if b is None:
                self.skip("a tilted collision box (not upright)")
                continue
            self.boxes.append(b)
            if FLOOR_RE.search(b.name) and "rail" not in b.name and "pilaster" not in b.name:
                self.floors.append(b)
                self.g_floor.add(b, b.aabb())
            if not NOT_OBSTACLE_RE.search(b.name):
                self.g_obst.add(b, b.aabb())

    def add_wall_meshes(self, meshes):
        """meshes: (name, path, (x, y, z), (qx, qy, qz, qw), (sx, sy, sz)) of every wall and glass module."""
        for name, path, pos, q, sc in meshes:
            mn, mx, y_front, y_back = WALL_ASSETS[path]
            yaw = yaw_of(q)
            if yaw is None:
                self.skip("a wall module lying down (a floor, ceiling or roof piece)")
                continue
            sx, sy, sz = sc
            assert sx > 0 and sy > 0 and sz > 0, (name, sc)
            # what stands at the foot: the panel (a thin slab at its front plane) or the glass's frame (its whole
            # depth); its two faces: the front (local +Y) and the back, each at the plane it shows
            yb0, yb1 = (min(y_front, y_back) * sy, max(y_front, y_back) * sy)
            if yb1 - yb0 < 0.02:
                yb0 = yb1 - 0.02
            body = {"name": name, "pos": pos, "yaw": yaw, "x0": mn[0] * sx, "x1": mx[0] * sx, "y0": yb0,
                    "y1": yb1, "z0": pos[2] + mn[2] * sz, "z1": pos[2] + mx[2] * sz}
            self.bodies.append(body)
            cs = [rot(x_, y_, yaw) for x_ in (body["x0"], body["x1"]) for y_ in (body["y0"], body["y1"])]
            self.g_wall.add(body, (pos[0] + min(c[0] for c in cs), pos[1] + min(c[1] for c in cs), body["z0"],
                                   pos[0] + max(c[0] for c in cs), pos[1] + max(c[1] for c in cs), body["z1"]))
            for side, yl in ((1.0, y_front * sy), (-1.0, y_back * sy)):
                a = rot(body["x0"], yl, yaw)
                b = rot(body["x1"], yl, yaw)
                n = rot(0.0, side, yaw)
                if side < 0:
                    a, b = b, a            # keep a -> b counter-clockwise about the face normal
                self.walls.append({"name": name, "a": (pos[0] + a[0], pos[1] + a[1]), "b": (pos[0] + b[0], pos[1] + b[1]),
                                   "n": n, "z0": body["z0"], "z1": body["z1"], "body": body,
                                   "side": "front" if side > 0 else "back"})

    def add_treads(self, meshes):
        """meshes: (name, path, (x, y, z), (qx, qy, qz, qw), (sx, sy, sz)) of every step's tread."""
        for name, path, pos, q, sc in meshes:
            (x0, y0), (x1, y1), ztop = TREAD_ASSETS[path]
            yaw = yaw_of(q)
            if yaw is None:
                self.skip("stair: a tread not lying flat")
                continue
            sx, sy, sz = sc
            cx_l, cy_l = (x0 + x1) / 2.0 * sx, (y0 + y1) / 2.0 * sy
            c = rot(cx_l, cy_l, yaw)
            b = Box(name, (pos[0] + c[0], pos[1] + c[1], pos[2] + ztop * sz - 0.05), yaw,
                    (abs(x1 - x0) * sx / 2.0, abs(y1 - y0) * sy / 2.0, 0.05), "tread")
            self.treads.append(b)

    def add_counter_meshes(self, meshes):
        """meshes: (name, path, (x, y, z), (qx, qy, qz, qw), (sx, sy, sz)) of the counters' meshes (COUNTER_ASSETS)."""
        for name, path, pos, q, sc in meshes:
            if not COUNTER_MESH_RE.search(name) or COUNTER_MESH_NOT.search(name):
                continue
            (x0, y0, z0), (x1, y1, z1) = COUNTER_ASSETS[path]
            yaw = yaw_of(q)
            if yaw is None:
                self.skip("counter: a counter mesh not standing upright")
                continue
            sx, sy, sz = sc
            c = rot((x0 + x1) / 2.0 * sx, (y0 + y1) / 2.0 * sy, yaw)
            self.counter_meshes.append(Box(name, (pos[0] + c[0], pos[1] + c[1], pos[2] + (z0 + z1) / 2.0 * sz), yaw,
                                           ((x1 - x0) / 2.0 * sx, (y1 - y0) / 2.0 * sy, (z1 - z0) / 2.0 * sz),
                                           "counter mesh"))

    # ------------------------------------------------------------- helpers
    def floor_top(self, x, y, z, tol=0.12):
        best = None
        for f in self.g_floor.near(x - 0.1, y - 0.1, x + 0.1, y + 0.1):
            if abs(f.z1 - z) <= tol and f.contains2d(x, y, 0.02):
                if best is None or abs(f.z1 - z) < abs(best - z):
                    best = f.z1
        return best

    def inside_wall(self, x, y, z, skip=None):
        """A point inside a wall module's body (other than skip): a face hidden by a wall standing against it."""
        for bd in self.g_wall.near(x - 0.1, y - 0.1, x + 0.1, y + 0.1):
            if bd is skip or not (bd["z0"] - 0.01 <= z <= bd["z1"] + 0.01):
                continue
            u, v = rot(x - bd["pos"][0], y - bd["pos"][1], -bd["yaw"])
            if bd["x0"] - 0.005 <= u <= bd["x1"] + 0.005 and bd["y0"] - 0.002 <= v <= bd["y1"] + 0.002:
                return True
        return False

    def private(self, x, y, z):
        s = self.sector_of(x, y, z)
        if not s:
            return False
        sid = s[0]
        if re.match(r"^(PH\d+|SR\d+)$", sid):
            return True
        if sid in self.private_rooms:
            r = math.hypot(x - self.ring_c[0], y - self.ring_c[1])
            return not (self.private_rooms[sid][0] <= r <= self.private_rooms[sid][1])
        return False

    def area(self, x, y, z):
        s = self.sector_of(x, y, z)
        if not s:
            return None, None
        sid, sname = s
        if sid in AREA:
            return sid, AREA[sid]
        m = re.search(r"\(([^)]+)\)", sname or "")
        if (sid.startswith("PH") or sid.startswith("SR")) and m and m.group(1) in THEME:
            return sid, THEME[m.group(1)]
        return sid, None

    def emit(self, kind, sid, colour, x, y, z, yaw, length, name, pitch=0.0, roll=0.0, src=""):
        self.strips.append({"kind": kind, "sector": sid, "colour": colour, "look": LOOK[colour], "x": x, "y": y,
                            "z": z, "yaw": yaw, "pitch": pitch, "roll": roll, "length": length, "name": name, "src": src})
        self.stats[kind] += 1
        ba = self.stats["by_area"].setdefault(sid, {})
        ba[kind] = ba.get(kind, 0) + 1
        self.stats["by_colour"][colour] = self.stats["by_colour"].get(colour, 0) + 1

    def skip(self, why):
        self.stats["skipped"][why] = self.stats["skipped"].get(why, 0) + 1

    def blocked(self, ox, oy, tx, ty, nx, ny, L, z0, z1, n0, n1, ignore_parallel_walls=True, ignore=None):
        """t-intervals of [0, L] (origin o, tangent t, normal n) where an obstacle box stands in the band n0..n1."""
        xs = (ox, ox + tx * L, ox + nx * n1, ox + tx * L + nx * n1, ox + nx * n0, ox + tx * L + nx * n0)
        ys = (oy, oy + ty * L, oy + ny * n1, oy + ty * L + ny * n1, oy + ny * n0, oy + ty * L + ny * n0)
        cuts = []
        for b in self.g_obst.near(min(xs) - 0.05, min(ys) - 0.05, max(xs) + 0.05, max(ys) + 0.05):
            if b is ignore or not z_overlap(b, z0, z1):
                continue
            if ignore_parallel_walls and WALLISH_RE.search(b.name):
                axis = b.ex if b.hx >= b.hy else b.ey
                if abs(axis[0] * tx + axis[1] * ty) > math.cos(math.radians(8.0)):
                    off = (b.cx - ox) * nx + (b.cy - oy) * ny
                    if abs(off) < min(b.hx, b.hy) + 0.06:
                        continue          # the wall's own box, or its neighbour's
            poly = [((cx - ox) * tx + (cy - oy) * ty, (cx - ox) * nx + (cy - oy) * ny) for cx, cy in b.corners()]
            part = clip_band(poly, n0, n1)
            if intrudes(part, n0, n1):
                ts = [p_[0] for p_ in part]
                cuts.append((min(ts) - 0.04, max(ts) + 0.04))
        return cuts

    # ------------------------------------------------------------- 1. floor edges
    def floor_edges(self):
        groups = {}
        for w in self.walls:
            if WALL_SKIP.search(w["name"]):
                self.skip("floor edge: a private or small room's wall")
                continue
            ax, ay = w["a"]
            bx, by = w["b"]
            L = math.hypot(bx - ax, by - ay)
            if L < 0.3:
                continue
            tx, ty = (bx - ax) / L, (by - ay) / L
            nx, ny = w["n"]
            tops = []
            for f in (0.2, 0.5, 0.8):
                qx, qy = ax + tx * L * f + nx * 0.35, ay + ty * L * f + ny * 0.35
                zt = self.floor_top(qx, qy, w["z0"])
                if zt is not None:
                    tops.append(zt)
            if len(tops) < 2:
                self.skip("floor edge: no floor in front (upper rows, or the wall's back)")
                continue
            zt = sorted(tops)[len(tops) // 2]
            if self.private(ax + tx * L * 0.5 + nx * 0.35, ay + ty * L * 0.5 + ny * 0.35, zt + 0.5):
                self.skip("floor edge: inside a private room (hotel rooms and suites, the mansions)")
                continue
            mx_, my_ = ax + tx * L * 0.5 + nx * 0.025, ay + ty * L * 0.5 + ny * 0.025
            if self.inside_wall(mx_, my_, zt + 0.1, skip=w["body"]):
                self.skip("floor edge: a wall stands against the face")
                continue
            # group the modules of one straight run: same line (direction, offset) and floor
            ang = round(math.degrees(math.atan2(ty, tx)) * 4.0) / 4.0
            off = round((ax * nx + ay * ny) * 50.0) / 50.0
            key = (ang, off, round(zt * 20.0) / 20.0)
            t0, t1 = ax * tx + ay * ty, bx * tx + by * ty
            groups.setdefault(key, []).append((min(t0, t1), max(t0, t1), w, (tx, ty), (nx, ny), zt))
        for key, items in groups.items():
            items.sort(key=lambda it: it[0])
            runs, cur = [], None
            for it in items:
                if cur and it[0] <= cur[1] + 0.03:
                    cur[1] = max(cur[1], it[1])
                    cur[2].append(it[2])
                else:
                    cur = [it[0], it[1], [it[2]], it[3], it[4], it[5]]
                    runs.append(cur)
            for t0, t1, ws, (tx, ty), (nx, ny), zt in runs:
                w0 = ws[0]
                # origin of the run on the face line
                off = w0["a"][0] * nx + w0["a"][1] * ny
                ox, oy = tx * t0 + nx * off, ty * t0 + ny * off
                L = t1 - t0
                # what stands on the floor in front of the wall (2..15 cm up, 1..15 cm out) cuts the line
                cuts = self.blocked(ox, oy, tx, ty, nx, ny, L, zt + 0.02, zt + 0.15, 0.01, 0.15)
                for a, b in subtract(0.0, L, cuts):
                    if b - a < MIN_PIECE:
                        self.skip("floor edge: piece shorter than %.1f m between obstacles" % MIN_PIECE)
                        continue
                    for fa, fb in self._on_floor(ox, oy, tx, ty, nx, ny, a, b, zt):
                        for pa, pb in split_long(fa, fb):
                            cx_, cy_ = ox + tx * (pa + pb) / 2.0 + nx * 0.003, oy + ty * (pa + pb) / 2.0 + ny * 0.003
                            if self.private(cx_ + nx * 0.35, cy_ + ny * 0.35, zt + 0.5):
                                self.skip("floor edge: a piece inside a private room (a wall running on into one)")
                                continue
                            sid, colour = self.area(cx_ + nx * 0.5, cy_ + ny * 0.5, zt + 0.5)
                            if colour is None:
                                self.skip("floor edge: outside the lit areas (%s)" % sid)
                                continue
                            self.emit("floor edges", sid, colour, cx_, cy_, zt + STRIP_H / 2.0 + 0.003,
                                      strip_yaw(nx, ny), pb - pa, "accent floor line",
                                      src="%s (%s)" % (w0["name"], w0["side"]))

    def _on_floor(self, ox, oy, tx, ty, nx, ny, a, b, zt):
        """The stretches of [a, b] with the floor (its top within 1.5 cm of zt) right in front of the wall: a line
        stops where its floor ends (a mezzanine's edge, a step up or down) rather than hang over it."""
        n = max(3, int(math.ceil((b - a) / 0.25)) + 1)
        step = (b - a) / (n - 1)
        have = []
        for k in range(n):
            t = a + step * k
            have.append(self.floor_top(ox + tx * t + nx * 0.2, oy + ty * t + ny * 0.2, zt, tol=0.015) is not None)
        if all(have):
            return [(a, b)]
        out, k = [], 0
        while k < n:
            if not have[k]:
                k += 1
                continue
            j = k
            while j + 1 < n and have[j + 1]:
                j += 1
            s0 = a if k == 0 else a + step * (k - 0.5)
            s1 = b if j == n - 1 else a + step * (j + 0.5)
            if s1 - s0 >= MIN_PIECE:
                out.append((s0, s1))
            else:
                self.skip("floor edge: a stretch shorter than %.1f m on its floor" % MIN_PIECE)
            k = j + 1
        if len(out) < 1:
            self.skip("floor edge: no floor under the piece")
        return out

    # ------------------------------------------------------------- 2. counters
    def _counter_obstacles(self, gc, x0, y0, x1, y1):
        """What can hide or crowd a counter's face: the counters themselves and everything else standing (the
        counters' and desks' collision boxes aside: rougher than the meshes; stools, chairs and tables aside)."""
        for o in self.g_obst.near(x0, y0, x1, y1):
            if not STOOLISH_RE.search(o.name) and not COUNTERISH_RE.search(o.name):
                yield o
        for i in gc.near(x0, y0, x1, y1):
            yield i

    def _open_to_room(self, gc, b, qx, qy):
        """A point 0.45 m in front of a counter's face: floor there and nothing standing on it."""
        if self.floor_top(qx, qy, b.z0, tol=0.35) is None:
            return False
        for o in self._counter_obstacles(gc, qx - 0.05, qy - 0.05, qx + 0.05, qy + 0.05):
            if o is not b and o.contains(qx, qy, b.z0 + 0.4):
                return False
        return not self.inside_wall(qx, qy, b.z0 + 0.4)

    def counters(self):
        # the counters: their meshes where measured, else their collision boxes (not those round measured meshes)
        cands = []
        gm = Grid(4.0)
        for m in self.counter_meshes:
            gm.add(m, m.aabb())
        for b in self.counter_meshes + [b for b in self.boxes if COUNTER_RE.search(b.name) and
                                        not COUNTER_NOT.search(b.name)]:
            if b.src != "counter mesh":
                x0, y0, _, x1, y1, _ = b.aabb()
                if any(boxes_touch(b, m) for m in gm.near(x0 - 0.05, y0 - 0.05, x1 + 0.05, y1 + 0.05)):
                    continue                  # its meshes are lit instead
                if b.hz < 0.3:
                    self.skip("counter: too low to be a counter")
                    continue
            sid, colour = self.area(b.cx, b.cy, b.z0 + 0.5)
            if colour is None:
                self.skip("counter: outside the lit areas (%s)" % sid)
                continue
            cands.append((b, sid, "magenta" if sid in GOLD_AREAS else colour))
        gc = Grid(4.0)
        for b, _, _ in cands:
            gc.add(b, b.aabb())
        # one bar is often several pieces (a long bar's segments, an island's counters): the pieces that touch make
        # one cluster, which gets its glow along its longest line
        idx = {id(b): i for i, (b, _, _) in enumerate(cands)}
        parent = list(range(len(cands)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for i, (b, _, _) in enumerate(cands):
            x0, y0, _, x1, y1, _ = b.aabb()
            for o in gc.near(x0 - 0.05, y0 - 0.05, x1 + 0.05, y1 + 0.05):
                if o is not b and boxes_touch(b, o):
                    parent[find(i)] = find(idx[id(o)])
        # every face's stretches that are seen (not inside another piece) and open to the room
        groups = {}
        for i, (b, sid, colour) in enumerate(cands):
            z = b.z1 - 0.045
            n_open = 0
            for ax_, h_along, h_out, sgn in ((b.ey, b.hx, b.hy, 1), (b.ey, b.hx, b.hy, -1), (b.ex, b.hy, b.hx, 1),
                                             (b.ex, b.hy, b.hx, -1)):
                nx, ny = ax_[0] * sgn, ax_[1] * sgn
                tx, ty = -ny, nx
                L = 2.0 * h_along
                if L < MIN_PIECE:
                    continue
                ox, oy = b.cx + nx * h_out - tx * L / 2.0, b.cy + ny * h_out - ty * L / 2.0      # face start
                cuts = []
                xs = (ox, ox + tx * L, ox + nx * 0.05, ox + tx * L + nx * 0.05)
                ys = (oy, oy + ty * L, oy + ny * 0.05, oy + ty * L + ny * 0.05)
                for o in self._counter_obstacles(gc, min(xs) - 0.05, min(ys) - 0.05, max(xs) + 0.05, max(ys) + 0.05):
                    if o is b or not z_overlap(o, z - 0.03, z + 0.03):
                        continue
                    poly = [((cx_ - ox) * tx + (cy_ - oy) * ty, (cx_ - ox) * nx + (cy_ - oy) * ny)
                            for cx_, cy_ in o.corners()]
                    part = clip_band(poly, 0.004, 0.04)
                    if intrudes(part, 0.004, 0.04):
                        cuts.append((min(p_[0] for p_ in part), max(p_[0] for p_ in part)))
                for a, c in subtract(0.0, L, cuts):
                    if c - a < MIN_PIECE:
                        self.skip("counter face: a stretch shorter than %.1f m" % MIN_PIECE)
                        continue
                    free = sum(1 for f in (0.2, 0.5, 0.8) if self._open_to_room(
                        gc, b, ox + tx * (a + (c - a) * f) + nx * 0.45, oy + ty * (a + (c - a) * f) + ny * 0.45))
                    if free < 2:
                        self.skip("counter face: against a wall or another counter")
                        continue
                    n_open += 1
                    ang = round(math.degrees(math.atan2(ty, tx)) * 4.0) / 4.0
                    off = round(((ox * nx + oy * ny)) * 50.0) / 50.0
                    t0 = (ox + tx * a) * tx + (oy + ty * a) * ty
                    t1 = (ox + tx * c) * tx + (oy + ty * c) * ty
                    groups.setdefault((ang, off, round(z * 20.0) / 20.0), []).append(
                        (min(t0, t1), max(t0, t1), (tx, ty), (nx, ny), ox * nx + oy * ny, z, sid, colour, b.name,
                         find(i)))
            if not n_open:
                self.skip("counter: no face seen and open to the room")
        # merge the stretches of one line (the faces of a bar's pieces in one plane), then the lines and the glows
        best = {}
        for key, items in groups.items():
            items.sort(key=lambda it: it[0])
            runs, cur = [], None
            for it in items:
                if cur and it[0] <= cur[1] + 0.03:
                    cur[1] = max(cur[1], it[1])
                else:
                    cur = [it[0], it[1], it]
                    runs.append(cur)
            for t0, t1, it in runs:
                _, _, (tx, ty), (nx, ny), off, z, sid, colour, name, cl = it
                a, c = t0 + 0.06, t1 - 0.06
                if c - a < MIN_PIECE - 0.12:
                    continue
                for pa, pb in split_long(a, c):
                    m = (pa + pb) / 2.0
                    self.emit("counters", sid, colour, tx * m + nx * (off + 0.003), ty * m + ny * (off + 0.003), z,
                              strip_yaw(nx, ny), pb - pa, "accent counter line", src=name)
                if cl not in best or c - a > best[cl][0]:
                    best[cl] = (c - a, a, c, (tx, ty), (nx, ny), off, z, sid, colour)
        # a small glow in front of each bar's longest line, one per ~10 m
        for cl, (L, a, c, (tx, ty), (nx, ny), off, z, sid, colour) in sorted(best.items()):
            b = cands[cl][0]
            n_l = max(1, min(MAX_COUNTER_LIGHTS, int(round(L / 10.0))))
            for k in range(n_l):
                m = a + L * (k + 0.5) / n_l
                self.lights.append({"x": tx * m + nx * (off + 0.3), "y": ty * m + ny * (off + 0.3), "z": b.z0 + 0.2,
                                    "colour": colour, "rgb": RGB[colour], "intensity": 90.0, "radius": 2.2,
                                    "name": "accent counter glow", "sector": sid})
                self.stats["lights"] += 1

    # ------------------------------------------------------------- 3. stairs
    def stairs(self):
        by_name = {}
        for b in self.treads:
            by_name.setdefault(b.name, []).append(b)
        for name, steps in by_name.items():
            for b in steps:
                # depth axis: the shorter horizontal one; the stair climbs along it
                if b.hx <= b.hy:
                    dax, wid, dep = b.ex, b.hy, b.hx
                else:
                    dax, wid, dep = b.ey, b.hx, b.hy
                down = None
                best = None
                for o in steps:
                    if o is b:
                        continue
                    dz = o.z1 - b.z1
                    if abs(dz) < 0.05 or abs(dz) > 0.6:
                        continue
                    dx, dy = o.cx - b.cx, o.cy - b.cy
                    along = dx * dax[0] + dy * dax[1]
                    across = -dx * dax[1] + dy * dax[0]
                    if abs(along) < 0.05 or abs(along) > max(1.4, 4.0 * dep) or abs(across) > wid + 0.5:
                        continue
                    d = math.hypot(along, dz)
                    if best is None or d < best[0]:
                        best = (d, along, dz)
                if best is None:
                    self.skip("stair: a step with no neighbour")
                    continue
                _, along, dz = best
                sgn = 1.0 if (along > 0) == (dz < 0) else -1.0          # towards the lower step
                nx, ny = dax[0] * sgn, dax[1] * sgn
                fx, fy = b.cx + nx * dep, b.cy + ny * dep
                sid, colour = self.area(b.cx, b.cy, b.z1 + 0.5)
                if colour is None:
                    self.skip("stair: outside the lit areas (%s)" % sid)
                    continue
                if 2.0 * wid - 0.08 < 0.4:
                    self.skip("stair: too narrow")
                    continue
                self.emit("stairs", sid, colour, fx + nx * 0.003, fy + ny * 0.003, b.z1 - STRIP_H / 2.0 - 0.002,
                          strip_yaw(nx, ny), 2.0 * wid - 0.08, "accent step line", src=name)

    # ------------------------------------------------------------- 4. railings
    def railings(self):
        for b in self.boxes:
            if not RAIL_RE.search(b.name):
                continue
            ax_ = b.ex if b.hx >= b.hy else b.ey
            L = 2.0 * max(b.hx, b.hy)
            if L < 0.5:
                self.skip("railing: too short")
                continue
            sid, colour = self.area(b.cx, b.cy, b.z0 + 0.5)
            if colour is None:
                self.skip("railing: outside the lit areas (%s)" % sid)
                continue
            # lying on the rail's top: local X along the rail, local Y across it (the line's 3 cm), centred; whatever
            # else stands on the rail's line at its top (a lift shaft's wall it runs into, a column) cuts it
            nx, ny = -ax_[1], ax_[0]
            ox, oy = b.cx - ax_[0] * L / 2.0, b.cy - ax_[1] * L / 2.0
            cuts = []
            for o in self.g_obst.near(min(ox, ox + ax_[0] * L) - 0.1, min(oy, oy + ax_[1] * L) - 0.1,
                                      max(ox, ox + ax_[0] * L) + 0.1, max(oy, oy + ax_[1] * L) + 0.1):
                if o is b or RAIL_RE.search(o.name) or not z_overlap(o, b.z1, b.z1 + STRIP_H):
                    continue
                poly = [((cx_ - ox) * ax_[0] + (cy_ - oy) * ax_[1], (cx_ - ox) * nx + (cy_ - oy) * ny)
                        for cx_, cy_ in o.corners()]
                part = clip_band(poly, -STRIP_D / 2.0, STRIP_D / 2.0)
                if intrudes(part, -STRIP_D / 2.0, STRIP_D / 2.0):
                    cuts.append((min(p_[0] for p_ in part) - 0.02, max(p_[0] for p_ in part) + 0.02))
            for a, c in subtract(0.02, L - 0.02, cuts):
                if c - a < 0.45:
                    self.skip("railing: a stretch shorter than 0.45 m")
                    continue
                for pa, pb in split_long(a, c):
                    m = (pa + pb) / 2.0
                    self.emit("railings", sid, colour, ox + ax_[0] * m - nx * STRIP_D / 2.0,
                              oy + ax_[1] * m - ny * STRIP_D / 2.0, b.z1 + STRIP_H / 2.0, strip_yaw(nx, ny), pb - pa,
                              "accent rail line", src=b.name)

    def run(self):
        self.floor_edges()
        self.counters()
        self.stairs()
        self.railings()
        return self.strips, self.lights, self.stats
