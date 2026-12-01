# build29_ncart_entr (r29b; exec'd by build29_ncart.py before its stations are built -- design frame): THE NCART
# ENTRANCES -- a real door, a real staircase down, the station.
#
# The owner (2026-11-27): "i noticed there isnt proper entrances to the ncart train tunnels from the rings you just have
# make shift rooms fix this i want real stair case down with real doors make it look good and highly detailed do all
# fix all". r29's entrances were a plain door on a wall upstairs and a small lobby behind the platform (E on the door
# faded you down). Now every station has a staircase you walk:
#   * upstairs, an NCART entrance booth (a kiosk) against a wall of the room over the line: walls in the room's own
#     finish outside, the metro kit's tiles inside, a lit NCART sign and a line-coloured lamp over a REAL door (the
#     game's sliding door: interact to open; server/doors.lua opens and shuts it for everyone, like every palace door);
#   * inside it the stairs go down through the floor: the metro kit's stairs (2.5 m wide, ten steps a section) with
#     their balustrades, landings, an enclosure of tiled walls and a tiled, lit ceiling following the stairs;
#   * downstairs they come out on the platform (the ring lines: the stairs land ON the platform, its back wall open
#     over them) or through a doorway in the platform's back wall (the casino and the penthouses: the stairs run along
#     behind the wall), with the NCART turnstiles at their foot;
#   * the room's floor is opened under the booth (its tiles cut round the hole, their collision boxes too) and anything
#     standing where the booth goes that may move (benches, stools, plants, wall vents, light bars, lamps ...) makes
#     room; game tables, slot banks, bars, lifts, walls never do -- a spot with one of those is not taken.
# Where (the platform's side decides it):
#   radial  the ring lines (RL, RS): their platforms on the line's OUTER side now (r 415..421, under the ring rooms);
#           the stairs rise straight outwards from the platform to a booth against the ring's outer wall
#   along   the Palace Line (under the casino; inner platforms, the casino's glass at r 264.6) and the Penthouse Line
#           (inner platforms; the promenade r 224..230 over them): a doorway in the back wall, the stairs along the
#           line behind it, a booth against the casino's glass / the mansions' fronts
#   hall    Grand Hotel East and West (RS): the wings' rooms fill the ring, so their stations lie under the open gaps at
#           the wings' far ends; each gap gets a small NCART hall (floor, glass, walls, ceiling) behind a real door at
#           the end of the wing's corridor, the stairs coming up in the hall (build29_ncart_hall.py)
# Deterministic; everything logged ("build29: ncart entrances: ...").
import math as _mE

NCE_LOG = []


def _logE(msg):
    NCE_LOG.append(msg)
    print("build29: ncart entrances: " + msg)


KW = {"path": MK % "wall_l600_h800_a", "min": (-6.0, 0.0, 0.0), "max": (0.0, 0.2, 7.8), "pref": 6.0}   # the kit's tiled wall (face +y)
NCE_STAIR = MK % "stairs_l300_w250_a"        # 2.5 wide (x -2.5..0), 3 m run, 2 m rise in ten steps: rises along local -y
NCE_LAND2 = MK % "stairs_platform_l250_w200_a"    # a landing 2.5 x 2 (local y 0..2), its top at z 0
NCE_RAIL_L = MK % "stairs_handrail_left_l300_a"   # the balustrade on the stair's x = 0 edge (on your left, climbing)
NCE_RAIL_R = MK % "stairs_handrail_right_l300_a"  # ... on its x = -2.5 edge (placed 2.5 m over)
NCE_FLOOR = MK % "floor_l300_a"                   # 3 x 3 tile (x -3..0, y 0..3), its top at z 0
NCE_DOOR = DOOR_NARROW["path"]                    # the game's sliding door (r17's narrow fitting): a real door
NCE_DOOR_W = 1.48                                 # its panel (local x -1.493..-0.01)
NCE_DOOR_H = DOOR_NARROW["height"]
NCE_KH = 3.6                                      # the booth: its inside height ...
NCE_SKIN = 0.25                                   # ... its walls: the room's finish outside, the kit's tiles inside
NCE_HALF = 1.7                                    # the stairs' enclosure: its walls' faces 1.7 m either side of the
                                                  # stairs' middle (the balustrades stand 0.4 / 0.3 m out of the steps)
NCE_HALF_NARROW = 1.3                             # ... 1.3 m where the stairs have no balustrades (the casino's and the
                                                  # promenade's: walls close to the glass)
NCE_HALF_OF = lambda rails: NCE_HALF if rails else NCE_HALF_NARROW
NCE_HEAD = 2.6                                    # clear height over the steps' nosing line
NCE_LAND = 2.0                                    # a landing's length
NCE_TOP = 2.0                                     # the top landing (in the booth), the door on its side
NCE_OPEN = 3.2                                    # the room's floor opens where the nosing line is 3.2 m under it (a
                                                  # 1.9 m head clears the floor's 1 m collision; the stairs' ceiling
                                                  # (NCE_HEAD over the nosing) meets the floor's underside there)
NCE_ZS_MAX = 1.09                                 # a section's rise at most 2.18 m (36 deg)

# what may make room for a booth (by name) and what never does
NCE_NEVER = ("wall", "floor", "ceiling", "glass", "pilaster", "column", "elevator", "lift", "shaft", "door", "stair",
             "railing", "balustrade", "slot", "game table", "roulette", "blackjack", "craps", "poker", "baccarat", "bar ",
             "counter", "cage", "screen", "pool", "plinth", "hologram", "dais", "ncart", "lid", "beam", "pillar",
             "partition", "window", "frame", "dealer", "cashier", "sign", "tree", "christmas", "jukebox", "pool table",
             "billiard", "vending", "bar", "car ", "statue", "fountain", "waterfall", "terrarium", "gate", "desk")
NCE_MAY = ("bench", "stool", "chair", "sofa", "lounge", "low table", "side table", "bar table", "tall table", "planter",
           "plant", "palm", "pot", "painting", "wall art", "light bar", "grille", "vent", "tv pole", "tv ", "lamp", "light",
           "rug", "carpet", "cart", "boxes", "box", "towel", "chest", "fish", "diffuser", "rest stop", "trash", "bin",
           "ashtray", "flower", "magazine", "speaker", "neon")


NCE_MAY_COMPOUND = ("light bar", "bar stool", "bar table", "tv pole", "floor lamp", "wall vent", "glass lounge")


def _mayE(name):
    """May a thing of this name make room for a booth? Never what is the room's own or a game's (NCE_NEVER wins, but for
    the few compound names that are only furniture)."""
    n = " " + (name or "").lower() + " "
    if not any(k in n for k in NCE_MAY):
        return False
    m = n
    for c_ in NCE_MAY_COMPOUND:
        m = m.replace(c_, " ")
    return not any(k in m for k in NCE_NEVER)


def nce_cut_strips(obb, z_f, nm):
    """The accent lights' floor lines (r24, their own project) that run where a booth now stands: cut round it."""
    cut = 0
    R = _mE.hypot(obb[2], obb[3]) + 12.0
    for k, o in list(LIGHTS_P.added.items()):
        ln = (o.get("Name") or "").lower()
        if "accent" not in ln or "line" not in ln:
            continue
        x, y, z = obj_pos(o)
        if abs(x - obb[0]) > R or abs(y - obb[1]) > R or abs(z - z_f) > 0.35:
            continue
        sc = o["Transform"].get("Scale") or {"X": 1, "Y": 1, "Z": 1}
        L_ = _L24.STRIP_L * sc["X"]
        ax, ay, up = _q_axes(o)
        la = _mE.hypot(*ax) or 1.0
        ax = (ax[0] / la, ax[1] / la)
        sob = (x + ay[0] * 0.015, y + ay[1] * 0.015, L_ / 2.0, 0.03, ax[0], ax[1])
        if not _obb_hit(obb, sob):
            continue
        hx0, hx1, hy0, hy1, ax2, ay2 = _local_rect(o, obb)
        q = o["Transform"]["Rotation"]
        mesh = o["Mesh"]
        entry = dict(LIGHTS_P.outliner["Entries"].get(k) or {})
        kind = {"accent floor line": "floor edges", "accent counter line": "counters", "accent step line": "stairs",
                "accent rail line": "railings"}.get(o.get("Name"), "floor edges")
        LIGHTS_P.delete(k)
        cut += 1
        net = -1
        for a_, b_ in ((-L_ / 2.0, max(-L_ / 2.0, hx0)), (min(L_ / 2.0, hx1), L_ / 2.0)):
            if b_ - a_ < 0.45:
                continue
            cxl = (a_ + b_) / 2.0
            nid = LIGHTS_P.mesh(mesh["Path"], (x + ax[0] * cxl, y + ax[1] * cxl, z), scale=((b_ - a_) / _L24.STRIP_L, sc["Y"], sc["Z"]),
                                app=mesh.get("Appearance", "default"), name=o.get("Name"))
            LIGHTS_P.added[nid]["Transform"]["Rotation"] = dict(q)
            if entry:
                LIGHTS_P.outliner["Entries"][nid] = dict(entry)
            net += 1
        R24_LAYOUT["strips"] += net                  # the lights' record follows (as r25 and r27 keep it)
        R24_LAYOUT["by_kind"][kind] += net
        NCE_CUT["strips_net"] = NCE_CUT.get("strips_net", 0) + net
    NCE_CUT["strips"] = NCE_CUT.get("strips", 0) + cut
    return cut


class _AxE:
    """A staircase's frame: O, a (the way it rises), b = a turned +90 deg (its left as you climb)."""

    def __init__(self, O, a):
        self.O = O
        self.a = _unitN(a)
        self.b = (-self.a[1], self.a[0])
        self.syaw = _mE.degrees(_mE.atan2(self.a[0], -self.a[1])) % 360.0    # the kit stairs: their local -y along a
        self.byaw = _mE.degrees(_mE.atan2(self.a[1], self.a[0])) % 360.0     # a box: its local x along a
        self.cyaw = _mE.degrees(_mE.atan2(-self.b[1], -self.b[0])) % 360.0   # a panel's local x along -b, local y along a

    def xy(self, al, ac):
        return (self.O[0] + self.a[0] * al + self.b[0] * ac, self.O[1] + self.a[1] * al + self.b[1] * ac)


# ------------------------------------------------------------------------------------------------ what stands where
def _q_axes(o):
    """An object's local x and y axes (unit, world) from its rotation quaternion -- tilted ones too."""
    q = o["Transform"]["Rotation"]
    if q.get("IsIdentity"):
        return (1.0, 0.0), (0.0, 1.0), 1.0
    x, y, z, w = q["X"], q["Y"], q["Z"], q["W"]
    ax = (1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y))
    ay = (2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x))
    up = 1 - 2 * (x * x + y * y)
    return (ax[0], ax[1]), (ay[0], ay[1]), up


def _boundsE(o):
    """(local min, local max) of an object (scaled), or None."""
    if "Shapes" in o:
        h = o["Shapes"][0]["HalfExtents"]
        return (-h["X"], -h["Y"], -h["Z"]), (h["X"], h["Y"], h["Z"])
    path = (o.get("Mesh") or {}).get("Path") or (o.get("Properties") or {}).get("Resource") or ""
    b = ASSET_BOUNDS16.get(path)
    if b is None:
        return None
    sc = o["Transform"].get("Scale") or {"X": 1, "Y": 1, "Z": 1}
    mn = (b[0][0] * sc["X"], b[0][1] * sc["Y"], b[0][2] * sc["Z"])
    mx = (b[1][0] * sc["X"], b[1][1] * sc["Y"], b[1][2] * sc["Z"])
    return (min(mn[0], mx[0]), min(mn[1], mx[1]), min(mn[2], mx[2])), (max(mn[0], mx[0]), max(mn[1], mx[1]), max(mn[2], mx[2]))


def _obbE(o):
    """An object's footprint as an oriented box: (cx, cy, hx, hy, ux, uy, z0, z1) -- unknown sizes as a 0.5 m post."""
    x, y, z = obj_pos(o)
    bb = _boundsE(o)
    ax, ay, up = _q_axes(o)
    if bb is None:
        return (x, y, 0.5, 0.5, 1.0, 0.0, z - 0.1, z + 1.8)
    mn, mx = bb
    cx_, cy_ = (mn[0] + mx[0]) / 2.0, (mn[1] + mx[1]) / 2.0
    wx, wy = x + ax[0] * cx_ + ay[0] * cy_, y + ax[1] * cx_ + ay[1] * cy_
    la = _mE.hypot(*ax) or 1.0
    if abs(up) < 0.5 and "Shapes" not in o:            # lying on its side: a generous round footprint
        r_ = max(mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]) / 2.0
        return (wx, wy, r_, r_, 1.0, 0.0, z - r_, z + r_)
    z0, z1 = (z + mn[2], z + mx[2]) if up >= 0 else (z - mx[2], z - mn[2])
    return (wx, wy, (mx[0] - mn[0]) / 2.0, (mx[1] - mn[1]) / 2.0, ax[0] / la, ax[1] / la, z0, z1)


def _obb_hit(A_, B_):
    """Do two oriented boxes (cx, cy, hx, hy, ux, uy) overlap (separating axes)?"""
    def axes(o):
        return [(o[4], o[5]), (-o[5], o[4])]

    def proj(o, ax):
        u_, v_ = (o[4], o[5]), (-o[5], o[4])
        return abs(o[2] * (u_[0] * ax[0] + u_[1] * ax[1])) + abs(o[3] * (v_[0] * ax[0] + v_[1] * ax[1]))
    d = (B_[0] - A_[0], B_[1] - A_[1])
    for ax in axes(A_) + axes(B_):
        if abs(d[0] * ax[0] + d[1] * ax[1]) > proj(A_, ax) + proj(B_, ax) - 1e-6:
            return False
    return True


def nce_box_obb(F, s0, s1, t0, t1):
    """A rectangle s0..s1 x t0..t1 in a station's frame as an oriented box."""
    c = F.xy((s0 + s1) / 2.0, (t0 + t1) / 2.0)
    return (c[0], c[1], (s1 - s0) / 2.0, (t1 - t0) / 2.0, F.U[0], F.U[1])


NCE_GRID = {}                  # id(project) -> {(cell x, cell y): [(table, key)]} while a booth's spot is being picked
NCE_CELL = 20.0


def _nce_index(prj):
    grid = {}
    for ti, table in enumerate((prj.added, prj.elements, prj.collisions)):
        for k, o in table.items():
            x, y, z = obj_pos(o)
            grid.setdefault((int(x // NCE_CELL), int(y // NCE_CELL)), []).append((ti, k))
    return grid


def _nce_candidates(prj, obb, R):
    """(key, object) pairs whose pivot lies within R of obb's middle: from the index while one is up, else all."""
    tables = (prj.added, prj.elements, prj.collisions)
    grid = NCE_GRID.get(id(prj))
    if grid is None:
        for table in tables:
            for k, o in table.items():
                yield k, o
        return
    for cx_ in range(int((obb[0] - R) // NCE_CELL), int((obb[0] + R) // NCE_CELL) + 1):
        for cy_ in range(int((obb[1] - R) // NCE_CELL), int((obb[1] + R) // NCE_CELL) + 1):
            for ti, k in grid.get((cx_, cy_), ()):
                o = tables[ti].get(k)
                if o is not None:
                    yield k, o


def nce_conflicts(prj, obb, z0, z1, skip=()):
    """What of prj stands in obb between z0 and z1: [(id, name, may_move)] -- floors, the room's own shell and the
    things named in skip left out."""
    out = []
    R = _mE.hypot(obb[2], obb[3]) + 40.0
    if True:
        for k, o in _nce_candidates(prj, obb, R):
            x, y, z = obj_pos(o)
            if abs(x - obb[0]) > R or abs(y - obb[1]) > R:
                continue
            nm = o.get("Name") or ""
            ln = nm.lower()
            if any(s_ in ln for s_ in skip):
                continue
            if "floor" in ln and "lamp" not in ln and "light" not in ln:
                continue
            b = _obbE(o)
            if b[7] < z0 or b[6] > z1:
                continue
            if not _obb_hit(obb, b[:6]):
                continue
            props = o.get("Properties") or {}
            is_light = k.startswith("e:") and props.get("Kind", 0) == 0 and not props.get("Resource")
            out.append((k, nm, is_light or _mayE(nm)))
    return out


# ------------------------------------------------------------------------------------------------ the floor's hole
def _local_rect(o, obb):
    """obb (a world oriented box) as an axis box in o's local frame (unscaled metres, rotation only)."""
    x, y, z = obj_pos(o)
    ax, ay, up = _q_axes(o)
    la, lb = _mE.hypot(*ax) or 1.0, _mE.hypot(*ay) or 1.0
    ax, ay = (ax[0] / la, ax[1] / la), (ay[0] / lb, ay[1] / lb)
    u_, v_ = (obb[4], obb[5]), (-obb[5], obb[4])
    xs, ys = [], []
    for sx_ in (-1, 1):
        for sy_ in (-1, 1):
            px = obb[0] + u_[0] * obb[2] * sx_ + v_[0] * obb[3] * sy_ - x
            py = obb[1] + u_[1] * obb[2] * sx_ + v_[1] * obb[3] * sy_ - y
            xs.append(px * ax[0] + py * ax[1])
            ys.append(px * ay[0] + py * ay[1])
    return min(xs), max(xs), min(ys), max(ys), ax, ay


NCE_CUT = {"meshes": 0, "fillers": 0, "boxes": 0, "box_pieces": 0, "patches": 0, "box_patches": 0}


def _nce_patch_strips(o_xy, ax, ay, rect, hole):
    """A piece turned against the hole is cut by the hole's box in the piece's own axes, which is a little bigger than
    the hole (by up to L sin(angle) across): the strips (in the hole's axes) that give that overshoot back.
    -> [(u0, u1, v0, v1)] in the hole's frame (u along obb[4:6], v across), none of them inside the hole."""
    x, y = o_xy
    hx0, hx1, hy0, hy1 = rect
    u_, v_ = (hole[4], hole[5]), (-hole[5], hole[4])
    us, vs = [], []
    for lx in (hx0, hx1):
        for ly in (hy0, hy1):
            px, py = x + ax[0] * lx + ay[0] * ly - hole[0], y + ax[1] * lx + ay[1] * ly - hole[1]
            us.append(px * u_[0] + py * u_[1])
            vs.append(px * v_[0] + py * v_[1])
    U0, U1, V0, V1 = min(us), max(us), min(vs), max(vs)
    hx, hy = hole[2], hole[3]
    mu = max(0.0, max(abs(u) for u in us) - hx)
    mv = max(0.0, max(abs(v) for v in vs) - hy)
    out = []
    ua, ub = max(-hx - mu, U0), min(hx + mu, U1)
    for va, vb in ((hy, min(hy + mv, V1)), (max(-hy - mv, V0), -hy)):          # the long sides (corners included)
        out.append((ua, ub, va, vb))
    va, vb = max(-hy, V0), min(hy, V1)
    for ua2, ub2 in ((hx, min(hx + mu, U1)), (max(-hx - mu, U0), -hx)):         # the short sides
        out.append((ua2, ub2, va, vb))
    return [t_ for t_ in out if t_[1] - t_[0] > 0.01 and t_[3] - t_[2] > 0.01]


def nce_cut_floor(prj, hole, z_f, nm):
    """Open prj's floor over hole (an oriented box) at z_f: each floor tile and floor collision box it touches goes, and
    pieces of the same (the tile's mesh scaled, the box resized) fill it again round the hole."""
    cut = []
    R = _mE.hypot(hole[2], hole[3]) + 30.0
    for k, o in list(prj.added.items()):
        ln = (o.get("Name") or "").lower()
        if not any(w_ in ln for w_ in ("floor", "runner", "carpet")) or "lamp" in ln or "light" in ln or "collision" in ln:
            continue
        x, y, z = obj_pos(o)
        if abs(x - hole[0]) > R or abs(y - hole[1]) > R or abs(z - z_f) > 0.35:
            continue
        b = _obbE(o)
        if not _obb_hit(hole, b[:6]):
            continue
        bb = _boundsE(o)
        if bb is None:
            raise AssertionError("ncart: a floor piece of unknown size under %s: %s" % (nm, o.get("Name")))
        mn, mx = bb
        hx0, hx1, hy0, hy1, ax, ay = _local_rect(o, hole)
        hx0, hx1, hy0, hy1 = max(hx0, mn[0]), min(hx1, mx[0]), max(hy0, mn[1]), min(hy1, mx[1])
        path = o["Mesh"]["Path"]
        app = o["Mesh"].get("Appearance", "default")
        sc = o["Transform"].get("Scale") or {"X": 1, "Y": 1, "Z": 1}
        b0 = ASSET_BOUNDS16[path]
        ux0, ux1, uy0, uy1 = b0[0][0], b0[1][0], b0[0][1], b0[1][1]          # the mesh's own (unscaled) box
        q = o["Transform"]["Rotation"]
        prj.delete(k)
        NCE_CUT["meshes"] += 1
        pieces = [(mn[0], hx0, mn[1], mx[1]), (hx1, mx[0], mn[1], mx[1]), (hx0, hx1, mn[1], hy0), (hx0, hx1, hy1, mx[1])]
        for fx0, fx1, fy0, fy1 in pieces:
            if fx1 - fx0 < 0.02 or fy1 - fy0 < 0.02:
                continue
            sx_ = (fx1 - fx0) / (ux1 - ux0)
            sy_ = (fy1 - fy0) / (uy1 - uy0)
            lx, ly = fx0 - ux0 * sx_, fy0 - uy0 * sy_                         # the filler's pivot, local
            px, py = x + ax[0] * lx + ay[0] * ly, y + ax[1] * lx + ay[1] * ly
            nid = prj.mesh(path, (px, py, z), scale=(sx_, sy_, sc["Z"]), app=app, name=o.get("Name"))
            prj.added[nid]["Transform"]["Rotation"] = dict(q)
            NCE_CUT["fillers"] += 1
        # the overshoot of a turned piece: strips in the hole's own axes, 1 cm under the floor (the pieces round them,
        # on top where they overlap, hide their edges)
        if hx1 > hx0 and hy1 > hy0:
            yaw_h = _mE.degrees(_mE.atan2(hole[5], hole[4]))
            u_, v_ = (hole[4], hole[5]), (-hole[5], hole[4])
            for ua, ub, va, vb in _nce_patch_strips((x, y), ax, ay, (hx0, hx1, hy0, hy1), hole):
                sx_ = (ub - ua) / (ux1 - ux0)
                sy_ = (vb - va) / (uy1 - uy0)
                lu, lv = ua - ux0 * sx_, va - uy0 * sy_
                px, py = hole[0] + u_[0] * lu + v_[0] * lv, hole[1] + u_[1] * lu + v_[1] * lv
                prj.mesh(path, (px, py, z - 0.01), yaw=yaw_h, scale=(sx_, sy_, sc["Z"]), app=app, name=o.get("Name"))
                NCE_CUT["patches"] += 1
        cut.append(o.get("Name"))
    for k, o in list(prj.collisions.items()):
        ln = (o.get("Name") or "").lower()
        if "floor" not in ln:
            continue
        x, y, z = obj_pos(o)
        if abs(x - hole[0]) > R + 20.0 or abs(y - hole[1]) > R + 20.0:
            continue
        h = o["Shapes"][0]["HalfExtents"]
        if abs(z + h["Z"] - z_f) > 0.3:
            continue
        b = _obbE(o)
        if not _obb_hit(hole, b[:6]):
            continue
        hx0, hx1, hy0, hy1, ax, ay = _local_rect(o, hole)
        mn, mx = (-h["X"], -h["Y"]), (h["X"], h["Y"])
        hx0, hx1, hy0, hy1 = max(hx0, mn[0]), min(hx1, mx[0]), max(hy0, mn[1]), min(hy1, mx[1])
        yaw_ = _mE.degrees(_mE.atan2(ax[1], ax[0]))
        prj.delete(k)
        NCE_CUT["boxes"] += 1
        for fx0, fx1, fy0, fy1 in [(mn[0], hx0, mn[1], mx[1]), (hx1, mx[0], mn[1], mx[1]), (hx0, hx1, mn[1], hy0),
                                   (hx0, hx1, hy1, mx[1])]:
            if fx1 - fx0 < 0.02 or fy1 - fy0 < 0.02:
                continue
            lx, ly = (fx0 + fx1) / 2.0, (fy0 + fy1) / 2.0
            prj.box((x + ax[0] * lx + ay[0] * ly, y + ax[1] * lx + ay[1] * ly, z), (fx1 - fx0, fy1 - fy0, 2.0 * h["Z"]),
                    yaw=yaw_, name=o.get("Name"))
            NCE_CUT["box_pieces"] += 1
        if hx1 > hx0 and hy1 > hy0:                     # the overshoot given back (as for the tiles above)
            yaw_h = _mE.degrees(_mE.atan2(hole[5], hole[4]))
            u_, v_ = (hole[4], hole[5]), (-hole[5], hole[4])
            for ua, ub, va, vb in _nce_patch_strips((x, y), ax, ay, (hx0, hx1, hy0, hy1), hole):
                cu, cv = (ua + ub) / 2.0, (va + vb) / 2.0
                prj.box((hole[0] + u_[0] * cu + v_[0] * cv, hole[1] + u_[1] * cu + v_[1] * cv, z),
                        (ub - ua, vb - va, 2.0 * h["Z"]), yaw=yaw_h, name=o.get("Name"))
                NCE_CUT["box_patches"] += 1
        cut.append(o.get("Name"))
    return cut


# ------------------------------------------------------------------------------------------------ building pieces
def nce_wall(pa, pb, z0, h, face, nm, a=None, app="default", collision=True):
    """A wall from pa to pb, its face along `face` (into the space it bounds): the kit's tiles (or a), collision behind."""
    chord_wall(pa, pb, z0, wall_rows(a or KW, h, 7.8 if (a or KW) is KW else 4.0), face, app=app, name=nm,
               collision=collision, coll_depth=0.2)


def nce_flight(F, a0, c, z0, n, zs, land_after, nm, rails=True):
    """n kit sections in frame F from the foot at along a0 (the first riser), centred across at c, the foot's floor at
    z0, each 3 m on and 2*zs up; a 2 m landing after each section counted in land_after. A collision box per step and
    per landing. Returns [(kind, along0, along1, z0, z1)], the top's along and z."""
    al, z = a0, z0
    run = []
    for k in range(n):
        x, y = F.xy(al, c + 1.25)
        p.mesh(NCE_STAIR, (x, y, z), yaw=F.syaw, scale=(1.0, 1.0, zs), name=nm + " stairs")
        if rails:
            p.mesh(NCE_RAIL_L, (x, y, z), yaw=F.syaw, scale=(1.0, 1.0, zs), name=nm + " stair balustrade")
            xr, yr = F.xy(al, c - 1.25)
            p.mesh(NCE_RAIL_R, (xr, yr, z), yaw=F.syaw, scale=(1.0, 1.0, zs), name=nm + " stair balustrade")
        for j in range(10):
            zt = z + 0.2 * zs * (j + 1)
            cx_, cy_ = F.xy(al + 0.3 * j + 0.15, c)
            p.box((cx_, cy_, zt - 0.3), (0.34, 2.5, 0.6), yaw=F.byaw, name=nm + " stair step collision")
        run.append(("stairs", al, al + 3.0, z, z + 2.0 * zs))
        al, z = al + 3.0, z + 2.0 * zs
        if (k + 1) in land_after and k + 1 < n:
            nce_floor_rect(F, al, al + NCE_LAND, c - NCE_HALF_OF(rails), c + NCE_HALF_OF(rails), z, nm + " stair landing")
            run.append(("landing", al, al + NCE_LAND, z, z))
            al += NCE_LAND
    return run, al, z


def nce_floor_rect(F, a0, a1, c0, c1, z, nm, collision=True):
    """Kit floor tiles over a rectangle (along a0..a1, across c0..c1) of frame F, their tops at z."""
    na = max(1, int(_mE.ceil((a1 - a0) / 3.0 - 1e-6)))
    nc = max(1, int(_mE.ceil((c1 - c0) / 3.0 - 1e-6)))
    la, lc = (a1 - a0) / na, (c1 - c0) / nc
    yaw = (F.cyaw + 180.0) % 360.0          # the tile's local x along +b, local y along -a ... laid by its corner
    for i in range(na):
        for j in range(nc):
            # the tile: local x -3..0, y 0..3 -> with local x = +b and local y = -a: across c .. c + lc ends at the
            # pivot, along a .. a + la from the pivot back
            px, py = F.xy(a0 + la * (i + 1), c0 + lc * (j + 1))
            p.mesh(NCE_FLOOR, (px, py, z), yaw=yaw, scale=(lc / 3.0, la / 3.005, 1.0), name=nm)
    if collision:
        cx_, cy_ = F.xy((a0 + a1) / 2.0, (c0 + c1) / 2.0)
        p.box((cx_, cy_, z - 0.3), (a1 - a0, c1 - c0, 0.6), yaw=F.byaw, name=nm + " collision")


def nce_slope_ceiling(F, a0, a1, z0, z1, c0, c1, nm):
    """A tiled ceiling sloping from (a0, z0) up to (a1, z1), across c0..c1 (opaque: the kit's wall laid face down)."""
    th = _mE.atan2(z1 - z0, a1 - a0)
    L_ = _mE.hypot(a1 - a0, z1 - z0)
    n = max(1, int(_mE.ceil(L_ / 7.8 - 1e-6)))
    for k in range(n):
        f0 = k / float(n)
        al = a0 + (a1 - a0) * f0
        zz = z0 + (z1 - z0) * f0
        # the wall piece: local x along -b (x -6..0 -> across c0..c1 from the pivot at c0), local z up the slope,
        # its face (local +y) down; the face 0.2 m out of the pivot's plane -> the pivot 0.2 m above the ceiling line
        px, py = F.xy(al - _mE.sin(th) * 0.2, c0)
        p.mesh(KW["path"], (px, py, zz + _mE.cos(th) * 0.2), yaw=F.cyaw, pitch=_mE.degrees(th) - 90.0,
               scale=((c1 - c0) / 6.0, 1.0, L_ / n / 7.8), name=nm)


def nce_gate(S, s, t, z, nm, along_s=False):
    """The NCART turnstile gate across the way at (s, t) of a station's frame (its middle at its local x -0.23). r31:
    along_s -- the way runs along the platform (the stairs' turned last flight): the gate turned a quarter, across t."""
    if along_s:
        x_, y_ = S.xy(s, t + 0.23)
        yaw_ = (S.yaw + 90.0) % 360.0
    else:
        x_, y_ = S.xy(s + 0.23, t)
        yaw_ = S.yaw % 360.0
    p._element(nm + " gate", {"Kind": 6, "Resource": NC_GATE, "Appearance": "default", "ResourceExtension": ".ent"},
               (x_, y_, z), yaw=yaw_)


# r31: the ring lines' stairs (radial and hall) came straight down at the track: their foot 3.5..4.1 m from the track's
# centre, 1..1.7 m from the edge, facing it -- "players are able to go down the stair case and hit the train ... give them
# a turn" (the owner, 2026-11-29). Their first section (3 m on, 2*zs up) is now a landing over the same place and a last
# flight turned a quarter, down along the platform; the sections above, the booth, the floor's opening and the enclosure
# stay as they were. Under the landing (and the second section, to the back wall) nothing to walk into: walls on its open
# sides, one collision box. A glass balustrade round the landing's open edges; the turnstiles at the turned flight's foot.
NCE_TURN_IN = 0.5           # the landing's front edge this far up the old first section (the track's side)
NCE_TURN_REACH = 1.25 + 3.0 + 1.9     # from the stairs' middle: half their width, the turned flight, its gate and a step


def nce_turn_side(s_k, keep=()):
    """Which way the last flight turns (+1: towards +s, -1: towards -s): towards the platform's middle, unless the flight,
    its gate and a step beyond would run off the platform that way or over a kept span (s0, s1) of it."""
    order = (1, -1) if s_k <= 0.0 else (-1, 1)
    for sg in order:
        lo, hi = sorted((s_k + sg * 1.25, s_k + sg * NCE_TURN_REACH))
        if hi > NC_PLAT_HALF - 0.5 or lo < -NC_PLAT_HALF + 0.5:
            continue
        if any(not (hi <= k0 or lo >= k1) for k0, k1 in keep):
            continue
        return sg
    raise AssertionError("ncart: no way for the stairs at s %.2f to turn" % s_k)


def nce_turned_bottom(S, E, F, c, z_p, nm):
    """The stairs from the platform with their first section turned (see above). F: the stairs' frame (along = t, across
    = -s, c = -s_k). Returns the run (as nce_flight's: the landing first), the top's along and z, and what the record and
    the platform's planning need: the turned flight's foot and its way, the gate, the span of the platform it takes."""
    n, zs, sg, s_k = E["n"], E["zs"], E["turn"], E["s_k"]
    assert n >= 2, ("ncart: one section of stairs cannot turn", S.name)
    z1 = z_p + 2.0 * zs
    t0, t1 = E["t_foot"] + NCE_TURN_IN, E["t_foot"] + 3.0
    tm = (t0 + t1) / 2.0
    # the landing where the first section was
    nce_floor_rect(F, t0, t1, c - 1.25, c + 1.25, z1, nm + " stair turn landing")
    # its open sides, walled to the floor (the track's side; the side away from the turn, on under the second section to
    # the back wall; the turn's side under the second section) -- and nothing to walk into under it
    UN, US = (S.N[0], S.N[1]), (S.U[0], S.U[1])
    h_ = z1 - 0.02 - z_p
    nce_wall(S.xy(s_k - 1.25, t0), S.xy(s_k + 1.25, t0), z_p, h_, (-UN[0], -UN[1]), nm + " stair turn wall")
    s_far = s_k - sg * 1.25
    nce_wall(S.xy(s_far, t0), S.xy(s_far, NC_BACK_T), z_p, h_, (-sg * US[0], -sg * US[1]), nm + " stair turn wall")
    s_near = s_k + sg * 1.25
    nce_wall(S.xy(s_near, t1), S.xy(s_near, NC_BACK_T), z_p, h_, (sg * US[0], sg * US[1]), nm + " stair turn wall")
    S.box(s_k - 1.25, s_k + 1.25, t0, NC_BACK_T, z_p - 0.1, z1 - 0.6, nm + " stair turn fill collision")
    # the turned flight: from its foot on the platform up along -sg*U to the landing's edge
    s_foot = s_k + sg * (1.25 + 3.0)
    F2 = _AxE(S.xy(s_foot, tm), (-sg * US[0], -sg * US[1]))
    run2, a2, z2 = nce_flight(F2, 0.0, 0.0, z_p, 1, zs, [], nm + " turn", rails=True)
    assert abs(z2 - z1) < 1e-6 and abs(a2 - 3.0) < 1e-6, (S.name, z2, z1, a2)
    # the landing's open edges: a glass balustrade (the track's side, the side away from the turn)
    for pa_, pb_ in ((S.xy(s_k - 1.25, t0), S.xy(s_k + 1.25, t0)), (S.xy(s_far, t0), S.xy(s_far, t1))):
        dv = _unitN((pb_[0] - pa_[0], pb_[1] - pa_[1]))
        chord_wall(pa_, pb_, z1, wall_rows(GLASS_RAIL, RAIL_H, RAIL_H), (-dv[1], dv[0]), name=nm + " stair turn balustrade",
                   collision=True, coll_depth=0.08, coll_top=z1 + RAIL_H + 0.1)
    # the sections above, from the landing's back edge (a landing after old section m is after new section m - 1)
    la2 = [m_ - 1 for m_ in E["land_after"] if m_ - 1 >= 1]
    run, a_top, z_top = nce_flight(F, t1, c, z1, n - 1, zs, la2, nm, rails=True)
    run = [("landing", t0, t1, z1, z1)] + run
    s_gate = s_k + sg * (1.25 + 3.0 + 0.9)
    lo, hi = sorted((s_k - sg * 1.25, s_k + sg * NCE_TURN_REACH))
    return run, a_top, z_top, {"turn": sg, "t0": t0, "t1": t1, "z1": z1, "s_foot": s_foot, "t_mid": tm, "s_gate": s_gate,
                               "foot_way": (sg * US[0], sg * US[1]), "keep": (lo - 0.3, hi + 0.3)}


def nce_light(F, al, ac, z, nm, intensity=700, radius=7, color=None, temp=5400):
    x, y = F.xy(al, ac)
    if color:
        p.light((x, y, z), intensity, radius, color=color, name=nm)
    else:
        p.light((x, y, z), intensity, radius, temp=temp, name=nm)


def _hexE(c):
    c = c.lstrip("#")
    return (int(c[0:2], 16) / 255.0, int(c[2:4], 16) / 255.0, int(c[4:6], 16) / 255.0)


# ------------------------------------------------------------------------------------------------ planning
NCE = {"stations": {}, "removed": [], "doors": []}


def nce_sections(H, run_max, zs_target):
    """Sections for a climb of H: as few as keep each under 2 * zs_target up, a landing after every third while the run
    allows. -> (n, zs, land_after, run) or None."""
    n = max(1, int(_mE.ceil(H / (2.0 * zs_target) - 1e-9)))
    zs = H / (2.0 * n)
    if zs > NCE_ZS_MAX + 1e-9:
        return None
    la = [k for k in range(3, n, 3)]
    while la and 3.0 * n + NCE_LAND * len(la) > run_max:
        la.pop()
    run = 3.0 * n + NCE_LAND * len(la)
    return (n, zs, la, run) if run <= run_max + 1e-6 else None


def nce_open_len(n, zs, la):
    """How far back from the top of the stairs their nosing line is NCE_OPEN under the floor (the landings count: a
    landing in the top few metres moves the opening's edge back by its length)."""
    need, d = NCE_OPEN, 0.0
    slope = 2.0 * zs / 3.0
    for k in range(n, 0, -1):
        if need <= 2.0 * zs + 1e-9:
            return d + need / slope
        need -= 2.0 * zs
        d += 3.0
        if (k - 1) in la:                 # a landing between sections k - 1 and k
            d += NCE_LAND
    return d


def _r_o(S):
    return _mE.hypot(S.O[0] - CX, S.O[1] - CY)


def _t_at_r(S, s, r):
    """t where the circle of radius r crosses the station frame's line s (outward frames: t grows with r)."""
    ro = _r_o(S)
    rr = _mE.sqrt(max(0.0, r * r - s * s))
    return rr - ro if S.out else ro - rr


def nce_room(spec):
    return CASINO_P if spec["room"] == "casino" else _MAINN


def plan_radial(LN, S, spec, z_p, z_f):
    """The ring lines: stairs straight out from the platform to a booth against the ring's outer wall."""
    H = z_f - z_p
    prj = nce_room(spec)
    best = None
    tried = []
    for k_ in range(-104, 105):
        s_k = k_ * 0.25
        if abs(s_k) > NC_PLAT_HALF - NCE_HALF - 1.0:
            continue
        t_wall = _t_at_r(S, s_k, spec["face_r"])
        t_end = t_wall - 0.12
        t_top = t_end - NCE_TOP
        sec = nce_sections(H, t_top - 4.0, 1.04) or nce_sections(H, t_top - 4.0, NCE_ZS_MAX)   # steeper where the wall comes in
        if sec is None:
            tried.append((s_k, "no room for the stairs"))
            continue
        n, zs, la, run = sec
        slope = 2.0 * zs / 3.0
        t_foot = t_top - run
        t_op = t_top - nce_open_len(n, zs, la)
        w_ = NCE_HALF + NCE_SKIN
        booth = nce_box_obb(S, s_k - w_, s_k + w_, t_op - NCE_SKIN, t_wall - 0.02)
        hits = nce_conflicts(prj, booth, z_f + 0.05, z_f + NCE_KH + 0.4, skip=("outer wall", "ncart"))
        hard = [h_ for h_ in hits if not h_[2]]
        if hard:
            tried.append((s_k, hard[0][1]))
            continue
        for side in (1, -1):              # the door's side: +s or -s
            t_dc = (t_top + t_end) / 2.0
            s_side = s_k + side * w_
            clear = nce_box_obb(S, min(s_side, s_side + side * 1.6), max(s_side, s_side + side * 1.6), t_dc - 1.1, t_dc + 1.1)
            ch = nce_conflicts(prj, clear, z_f + 0.05, z_f + 2.2, skip=("outer wall", "ncart"))
            if any(not h_[2] for h_ in ch):
                continue
            score = abs(s_k) + 2.5 * len(hits) + 1.0 * len(ch)
            if best is None or score < best["score"] - 1e-9:
                best = {"kind": "radial", "score": score, "s_k": s_k, "side": side, "n": n, "zs": zs, "land_after": la,
                        "run": run, "slope": slope, "t_foot": t_foot, "t_top": t_top, "t_end": t_end, "t_op": t_op,
                        "t_wall": t_wall, "t_dc": t_dc, "remove": [h_[0] for h_ in hits + ch if h_[2]],
                        "removed_names": sorted(set(h_[1] for h_ in hits + ch if h_[2]))}
    if best is None:
        raise AssertionError("ncart: no spot for %s's booth: %s" % (S.name, "; ".join("%.2f %s" % t_ for t_ in tried[::8])))
    best["gap"] = (best["s_k"] - NCE_HALF - 0.2, best["s_k"] + NCE_HALF + 0.2)
    best["turn"] = nce_turn_side(best["s_k"])                 # r31: the last flight's way along the platform
    return best


NCE_ALONG_S = 12.5          # an 'along' booth stands within this of its station's middle (the chord frame and the ring
                            # part by s^2 / 2r: 0.3 m at 12.5 m on the penthouses' r 230 -- the booth stays flush on the wall)


def plan_along(LN, S, spec, z_p, z_f):
    """The casino's and the penthouses' lines: a doorway in the back wall near one end of the platform, the stairs along
    the line behind it, a booth near the station's middle against the casino's glass / the mansions' fronts."""
    H = z_f - z_p
    prj = nce_room(spec)
    half = NCE_HALF_NARROW
    sec = nce_sections(H, 200.0, 0.97)
    n, zs, la, run = sec
    slope = 2.0 * zs / 3.0
    op_len = nce_open_len(n, zs, la)
    homes = [d_ for d_ in R17_LAYOUT["doors"] if abs(d_["z"] - z_f) < 1.0]
    best, tried = None, []
    for d in (1, -1):
        for k_ in range(-118, 119):
            s_d = k_ * 0.25                              # the doorway's near edge (the stairs climb away from it along d)
            s_d1 = s_d + d * 2.6
            if max(abs(s_d), abs(s_d1)) > NC_PLAT_HALF - 0.5:
                continue
            s_f = s_d1
            s_t = s_f + d * run
            s_op = s_t - d * op_len
            s_e = s_t + d * NCE_TOP
            k0, k1 = sorted((s_op - d * NCE_SKIN, s_e + d * NCE_SKIN))
            if max(abs(k0), abs(k1)) > NCE_ALONG_S:
                continue
            s_mid = (k0 + k1) / 2.0
            if spec["face"] == "glass":                     # the casino: the stairs right behind the back wall
                t_e0 = NC_BACK_T + 0.25
                t_c = t_e0 + half
                passage = None
                t_b0, t_b1 = t_e0 - NCE_SKIN, t_c + half + NCE_SKIN
                t_g = min(_t_at_r(S, k0, spec["face_r"]), _t_at_r(S, k1, spec["face_r"]))
                if t_g < t_b1 + 0.04:
                    tried.append((s_d, d, "glass %.2f" % t_g))
                    continue
            else:                                           # the promenade: its back on the mansions' fronts there
                # the wall curves away from the straight booth by up to a few cm at its ends: its back on the wall's
                # mean line (it reaches into the wall's thickness at one end, stands that much off it at the other)
                t_e0 = (_t_at_r(S, k0, spec["face_r"]) + _t_at_r(S, k1, spec["face_r"]) + 2.0 * _t_at_r(S, s_mid, spec["face_r"])) / 4.0 + 0.02
                t_c = t_e0 + half
                passage = (NC_BACK_T + 0.2, t_e0)
                t_b0, t_b1 = t_e0, t_c + half + NCE_SKIN
                if t_b1 > _t_at_r(S, s_mid, 226.8):          # 2.8 m of the promenade left to walk past it
                    tried.append((s_d, d, "promenade too narrow"))
                    continue
            booth = nce_box_obb(S, k0, k1, t_b0, t_b1)
            hits = nce_conflicts(prj, booth, z_f + 0.05, z_f + NCE_KH + 0.4,
                                 skip=("ncart",) + (("promenade wall", "front wall", "party wall") if spec["face"] != "glass"
                                                    else ("casino hall glass",)))
            hard = [h_ for h_ in hits if not h_[2]]
            if hard:
                tried.append((s_d, d, hard[0][1]))
                continue
            # no door of the room's (a mansion's, the casino's) along the booth's span
            if any(abs(_mE.hypot(d_["cx"] - CX, d_["cy"] - CY) - spec["face_r"]) < 1.5 and
                   _obb_hit(nce_box_obb(S, k0 - 1.2, k1 + 1.2, t_b0 - 1.0, t_b1 + 1.0), (d_["cx"], d_["cy"], 0.8, 0.8, 1.0, 0.0))
                   for d_ in homes):
                tried.append((s_d, d, "a door of the room's"))
                continue
            s_dc = s_t + d * NCE_TOP / 2.0
            t_front = t_b0 if spec["face"] == "glass" else t_b1
            fdir = -1.0 if spec["face"] == "glass" else 1.0
            clear = nce_box_obb(S, s_dc - 1.1, s_dc + 1.1, min(t_front, t_front + fdir * 1.6), max(t_front, t_front + fdir * 1.6))
            ch = nce_conflicts(prj, clear, z_f + 0.05, z_f + 2.2, skip=("ncart",))
            if any(not h_[2] for h_ in ch):
                tried.append((s_d, d, "the door's way: " + [h_[1] for h_ in ch if not h_[2]][0]))
                continue
            score = abs(s_mid) * 0.3 + abs(s_d + d * 1.3) * 0.05 + 2.5 * len(hits) + 1.0 * len(ch)
            if best is None or score < best["score"] - 1e-9:
                best = {"kind": "along", "score": score, "d": d, "s_d": s_d, "s_f": s_f, "s_t": s_t, "s_op": s_op,
                        "s_e": s_e, "s_dc": s_dc, "k0": k0, "k1": k1, "t_e0": t_e0, "t_c": t_c, "t_b0": t_b0, "t_b1": t_b1,
                        "t_front": t_front, "fdir": fdir, "half": half, "passage": passage, "n": n, "zs": zs,
                        "land_after": la, "run": run, "slope": slope,
                        "remove": [h_[0] for h_ in hits + ch if h_[2]],
                        "removed_names": sorted(set(h_[1] for h_ in hits + ch if h_[2]))}
    if best is None:
        raise AssertionError("ncart: no spot for %s's booth: %s" % (S.name, "; ".join("%.2f/%d %s" % t_ for t_ in tried[::12])))
    best["gap"] = tuple(sorted((best["s_d"], best["s_d"] + best["d"] * 2.6)))
    return best


def plan_entrance(LN, S):
    spec = (LN.get("entrance_by_station") or {}).get(S.id, LN["entrance"])
    z_p = LN["z"]["plat"]
    z_f = spec["floor"] if spec.get("floor") is not None else C_F
    prj = nce_room(spec)
    NCE_GRID[id(prj)] = _nce_index(prj)        # the spot search only reads the room: an index of it for the search
    try:
        if spec["kind"] == "radial":
            E = plan_radial(LN, S, spec, z_p, z_f)
        elif spec["kind"] == "along":
            E = plan_along(LN, S, spec, z_p, z_f)
        elif spec["kind"] == "unit":          # r29b: the Penthouse Line (build29_ncart_unit.py)
            E = plan_unit(LN, S, spec, z_p, z_f)
        else:
            E = plan_hall(LN, S, spec, z_p, z_f)
    finally:
        NCE_GRID.clear()
    E["spec"], E["z_p"], E["z_f"], E["H"] = spec, z_p, z_f, z_f - z_p
    return E


# ------------------------------------------------------------------------------------------------ the booth
def nce_booth(S, E, is0, is1, it0, it1, walls, door_side, door_at, nm, color):
    """The booth over the stairs' top: its inside is0..is1 x it0..it1 (station frame) on the room's floor z_f; walls
    on the sides listed in walls ('s0', 's1', 't0', 't1') -- the kit's tiles in, the room's finish out --, a roof, and
    the real door in side door_side, its opening's middle at door_at along that side. -> the door's record."""
    z_f = E["z_f"]
    FB = _AxE(S.xy(0.0, 0.0), S.U)                # along = s, across = t
    sk = NCE_SKIN
    top = z_f + NCE_KH

    def side_line(sd, off):
        """The side's line (two station-frame points) moved off metres outwards, and its outward direction."""
        if sd == "s0":
            return (is0 - off, it0 - sk), (is0 - off, it1 + sk), (-S.U[0], -S.U[1])
        if sd == "s1":
            return (is1 + off, it0 - sk), (is1 + off, it1 + sk), (S.U[0], S.U[1])
        if sd == "t0":
            return (is0 - sk, it0 - off), (is1 + sk, it0 - off), (-S.N[0], -S.N[1])
        return (is0 - sk, it1 + off), (is1 + sk, it1 + off), (S.N[0], S.N[1])

    door = None
    for sd in walls:
        a_in, b_in, outn = side_line(sd, 0.0)
        a_out, b_out, _ = side_line(sd, sk)
        inward = (-outn[0], -outn[1])
        segs = [(0.0, 1.0)]
        if sd == door_side:
            # the opening along the side: its fraction of the side's length
            ax_ = 1 if sd in ("s0", "s1") else 0          # which station coordinate runs along this side
            L0, L1 = a_in[ax_], b_in[ax_]
            o0, o1 = door_at - NCE_DOOR_W / 2.0 - 0.02, door_at + NCE_DOOR_W / 2.0 + 0.02
            f0, f1 = (o0 - L0) / (L1 - L0), (o1 - L0) / (L1 - L0)
            segs = [(0.0, f0), (f1, 1.0)]
        for f0, f1 in segs:
            pa_i = S.xy(a_in[0] + (b_in[0] - a_in[0]) * f0, a_in[1] + (b_in[1] - a_in[1]) * f0)
            pb_i = S.xy(a_in[0] + (b_in[0] - a_in[0]) * f1, a_in[1] + (b_in[1] - a_in[1]) * f1)
            pa_o = S.xy(a_out[0] + (b_out[0] - a_out[0]) * f0, a_out[1] + (b_out[1] - a_out[1]) * f0)
            pb_o = S.xy(a_out[0] + (b_out[0] - a_out[0]) * f1, a_out[1] + (b_out[1] - a_out[1]) * f1)
            nce_wall(pa_i, pb_i, z_f - 0.7, NCE_KH + 0.7, inward, nm + " booth wall", collision=False)
            nce_wall(pa_o, pb_o, z_f, NCE_KH + 0.3, outn, nm + " booth outside", a=A["AR_WALL"], app="default", collision=True)
        if sd == door_side:
            ax_ = 1 if sd in ("s0", "s1") else 0
            fa = lambda v: (a_in[0] + (b_in[0] - a_in[0]) * ((v - a_in[ax_]) / (b_in[ax_] - a_in[ax_])),
                            a_in[1] + (b_in[1] - a_in[1]) * ((v - a_in[ax_]) / (b_in[ax_] - a_in[ax_])))
            o0, o1 = door_at - NCE_DOOR_W / 2.0 - 0.02, door_at + NCE_DOOR_W / 2.0 + 0.02
            for wa, wb in ((fa(o0), fa(o1)),):
                # over the opening: the transom, both skins
                pa_i, pb_i = S.xy(*wa), S.xy(*wb)
                nce_wall(pa_i, pb_i, z_f + NCE_DOOR_H, NCE_KH - NCE_DOOR_H, inward, nm + " booth transom", collision=False)
                off_ = (outn[0] * sk, outn[1] * sk)
                nce_wall((pa_i[0] + off_[0], pa_i[1] + off_[1]), (pb_i[0] + off_[0], pb_i[1] + off_[1]), z_f + NCE_DOOR_H,
                         NCE_KH + 0.3 - NCE_DOOR_H, outn, nm + " booth outside", a=A["AR_WALL"], collision=True)
            # the jambs and the head: the opening's reveals, tiled
            ca, cb = S.xy(*fa(o0)), S.xy(*fa(o1))
            ualong = _unitN((cb[0] - ca[0], cb[1] - ca[1]))
            for pt_, f_ in ((ca, ualong), (cb, (-ualong[0], -ualong[1]))):
                q0 = pt_
                q1 = (pt_[0] + outn[0] * sk, pt_[1] + outn[1] * sk)
                nce_wall(q0, q1, z_f, NCE_DOOR_H, f_, nm + " booth door reveal", collision=False)
            cx_, cy_ = (ca[0] + cb[0]) / 2.0 + outn[0] * sk / 2.0, (ca[1] + cb[1]) / 2.0 + outn[1] * sk / 2.0
            # the real door: the game's sliding panel, its middle on the opening's, in the wall's middle
            u_ = ualong
            off = -(DOOR_NARROW["panel"][0] + DOOR_NARROW["panel"][1]) / 2.0
            pos = (cx_ + u_[0] * off, cy_ + u_[1] * off, z_f)
            yaw = _mE.degrees(_mE.atan2(u_[1], u_[0]))
            did = "D%03d" % (len(R17_LAYOUT["doors"]) + 1)
            oid = p._element("door %s ncart %s" % (did, S.name.lower()), {"Kind": 5, "Resource": NCE_DOOR, "Appearance": "",
                                                                          "ResourceExtension": ".ent", "Door": dict(DOOR_PROPS)},
                             pos, yaw=yaw)
            door = {"id": did, "pos": pos, "c": (cx_, cy_), "yaw": yaw, "out": outn, "element": oid,
                    "head": NCE_DOOR_H}
            # the sign over the door (lit), the station's name under it, the line's colour as a lamp
            sx_, sy_ = cx_ + outn[0] * (sk / 2.0 + 0.012), cy_ + outn[1] * (sk / 2.0 + 0.012)
            p.mesh(NC_SIGN, (sx_, sy_, z_f + NCE_DOOR_H + 0.52), yaw=(_mE.degrees(_mE.atan2(outn[1], outn[0])) - 90.0) % 360.0,
                   scale=0.3, name=nm + " booth ncart sign")
            plate_text(S.name.upper(), sx_ + outn[0] * 0.01, sy_ + outn[1] * 0.01, z_f + NCE_DOOR_H + 0.16,
                       heading_of(outn), scale=0.3, app=GLOW, name=nm + " booth name sign")
            p.light((cx_ + outn[0] * 0.6, cy_ + outn[1] * 0.6, z_f + NCE_DOOR_H + 0.25), 260, 3.5, color=color,
                    name=nm + " booth door lamp")
    # the roof: tiles face down inside, the room's floor face up outside (a lid nothing shows through), its edge
    nce_slope_ceiling(FB, is0, is1, top, top, it0, it1, nm + " booth ceiling")
    rx, ry = S.xy(is1 + sk, it1 + sk)
    roof_w, roof_d = (is1 - is0) + 2 * sk, (it1 - it0) + 2 * sk
    rid = p.mesh(A["AR_FLOOR"]["path"], (rx, ry, top + 0.3), yaw=S.yaw, scale=(roof_w / 6.0, roof_d / 6.0, 1.0),
                 app="matte", name=nm + " booth roof")
    # light inside
    cxl, cyl = S.xy((is0 + is1) / 2.0, (it0 + it1) / 2.0)
    p.light((cxl, cyl, top - 0.35), 900, 7.5, temp=5600, name=nm + " booth light")
    return door


def nce_register_door(S, E, door, room_side_pt):
    """The booth's door joins the palace's doors (server/doors.lua: one door for everyone)."""
    rs = sector_of(room_side_pt[0], room_side_pt[1], E["z_f"] + 1.0)
    rec = {"id": door["id"], "name": "ncart %s" % S.name.lower(), "src": "ncart", "kind": "passage", "fitting": "narrow",
           "glass": False, "x": round(door["pos"][0], 3), "y": round(door["pos"][1], 3), "z": round(E["z_f"], 3),
           "cx": round(door["c"][0], 3), "cy": round(door["c"][1], 3), "yaw": round(door["yaw"], 3), "w": NCE_DOOR_W,
           "h": round(NCE_DOOR_H, 3), "nx": round(door["out"][0], 5), "ny": round(door["out"][1], 5), "guard": None,
           "sectors": [rs["id"] if rs else None, "NCE" + S.id[2:]], "element": door["element"]}
    R17_LAYOUT["doors"].append(rec)
    NCE["doors"].append(rec["id"])
    return rec


def nce_remove(prj, ids, why):
    gone = []
    for k in ids:
        o = prj.added.get(k) or prj.elements.get(k) or prj.collisions.get(k)
        if o is None:
            continue
        gone.append(o.get("Name"))
        prj.delete(k)
    if gone:
        NCE["removed"].append((why, gone))
    return gone


# ------------------------------------------------------------------------------------------------ the builds
def _ceiling_over(F, run, c0, c1, a_lo, a_hi, nm):
    """The stairs' ceiling NCE_HEAD over their nosing line, run piece by run piece, cut to along a_lo..a_hi."""
    for kind, a0, a1, z0, z1 in run:
        lo, hi = max(a0, a_lo), min(a1, a_hi)
        if hi - lo < 0.05:
            continue
        f = lambda a_: z0 + (z1 - z0) * (a_ - a0) / (a1 - a0)
        nce_slope_ceiling(F, lo, hi, f(lo) + NCE_HEAD, f(hi) + NCE_HEAD, c0, c1, nm + " stair ceiling")


def build_radial(LN, S, E, nm):
    z_p, z_f = E["z_p"], E["z_f"]
    prj = nce_room(E["spec"])
    s_k, half = E["s_k"], NCE_HALF
    F = _AxE(S.xy(0.0, 0.0), S.N)                    # along = t (outwards), across = -s
    c = -s_k
    # the room gives way: what stood where the booth goes, and its floor over the stairs
    rm = nce_remove(prj, E["remove"], S.name)
    hole = nce_box_obb(S, s_k - half, s_k + half, E["t_op"], E["t_end"])
    cut = nce_cut_floor(prj, hole, z_f, S.name)
    nce_cut_strips(nce_box_obb(S, s_k - half - NCE_SKIN - 0.05, s_k + half + NCE_SKIN + 0.05, E["t_op"] - NCE_SKIN - 0.05,
                               E["t_wall"] + 0.3), z_f, S.name)
    # the stairs: from the platform out, the top landing in the booth; r31: their last flight turned along the platform
    run, a_top, z_top, TB = nce_turned_bottom(S, E, F, c, z_p, nm)
    assert abs(z_top - z_f) < 1e-6 and abs(a_top - E["t_top"]) < 1e-6, (S.name, z_top, z_f, a_top, E["t_top"])
    nce_floor_rect(F, E["t_top"], E["t_end"], c - half, c + half, z_f, nm + " booth floor")
    # the enclosure under the room's floor: tiled walls either side from the platform's back wall to the booth, a tiled
    # ceiling over the stairs
    t_b = NC_BACK_T + 0.2
    for sg in (-1, 1):
        pa, pb = F.xy(NC_BACK_T, c + sg * half), F.xy(E["t_end"] + 0.1, c + sg * half)
        face = (-F.b[0] * sg, -F.b[1] * sg)
        nce_wall(pa, pb, z_p - 0.6, z_f - 0.08 - (z_p - 0.6), face, nm + " stair wall", collision=True)
    nce_floor_rect(F, NC_BACK_T, E["t_top"], c - half, c + half, z_p - 0.04, nm + " stair well floor", collision=False)
    _ceiling_over(F, run, c - half, c + half, t_b - 0.25, E["t_op"], nm)
    # the platform's back wall over the stairs' way through it: a lintel from their ceiling up
    t_w = NC_BACK_T
    z_c8 = z_p + (t_w - E["t_foot"]) * E["slope"] + NCE_HEAD
    nce_wall(S.xy(s_k - half - NCE_SKIN, t_w), S.xy(s_k + half + NCE_SKIN, t_w), z_c8 - 0.05, LN["z"]["ceil"] + 0.35 - z_c8,
             (-S.N[0], -S.N[1]), nm + " stair lintel", collision=False)
    for k_ in range(int(E["n"] * 3 // 6) + 1):           # lamps down the stairs, under their ceiling (r31: from the landing up)
        a_l = E["t_foot"] + 4.5 + 6.0 * k_
        if a_l > E["t_top"]:
            break
        zl = z_p + (a_l - E["t_foot"]) * E["slope"] + NCE_HEAD - 0.35
        if zl > z_f - 0.4:
            break
        nce_light(F, a_l, c, zl, nm + " stair lamp", intensity=650, radius=6.5)
    # the booth: against the outer wall (its back), the door on its side by the top landing
    door_side = "s1" if E["side"] > 0 else "s0"
    door = nce_booth(S, E, s_k - half, s_k + half, E["t_op"], E["t_end"], ("s0", "s1", "t0"), door_side, E["t_dc"], nm,
                     _hexE(LN["color"]))
    room_pt = S.xy(s_k + E["side"] * (half + NCE_SKIN + 1.2), E["t_dc"])
    rec = nce_register_door(S, E, door, room_pt)
    # the turnstiles at the turned flight's foot, on the platform (r31)
    nce_gate(S, TB["s_gate"], TB["t_mid"], z_p, nm, along_s=True)
    # where things are (the record; the sector round the stairs and the booth)
    fx, fy = S.xy(TB["s_foot"] + TB["turn"] * 0.6, TB["t_mid"])
    bx, by = S.xy(s_k, (E["t_top"] + E["t_end"]) / 2.0)
    ox, oy = door["c"][0] + door["out"][0] * 1.2, door["c"][1] + door["out"][1] * 1.2
    sec = {"id": "NCE" + S.id[2:], "name": "NCART %s entrance" % S.name, "kind": "obox",
           "x": round(S.xy(s_k, (t_b + E["t_wall"]) / 2.0)[0], 3), "y": round(S.xy(s_k, (t_b + E["t_wall"]) / 2.0)[1], 3),
           "yaw": round(S.yaw, 3), "hx": round(half + NCE_SKIN, 3), "hy": round((E["t_wall"] - t_b) / 2.0, 3),
           "z0": round(z_p - 0.5, 3), "z1": round(z_f + NCE_KH + 0.3, 3)}
    SECTORS.insert(0, sec)
    out = {"kind": "radial", "sector": sec["id"], "door": rec["id"],
           "door_pos": [round(ox, 3), round(oy, 3), round(z_f, 3), round(heading_of((-door["out"][0], -door["out"][1])), 2)],
           "booth": [round(bx, 3), round(by, 3), round(z_f, 3), round(heading_of((-S.N[0], -S.N[1])), 2)],
           "foot": [round(fx, 3), round(fy, 3), round(z_p, 3), round(heading_of(TB["foot_way"]), 2)],
           "stairs": {"sections": E["n"], "steps": E["n"] * 10, "rise": round(E["H"], 3), "slope_deg": round(_mE.degrees(_mE.atan(E["slope"])), 1),
                      "landings": len(E["land_after"]), "run": round(E["run"], 2),
                      "turn": {"side": TB["turn"], "landing_t": [round(TB["t0"], 3), round(TB["t1"], 3)], "landing_z": round(TB["z1"], 3),
                               "flight_s": [round(min(TB["s_foot"], s_k + TB["turn"] * 1.25), 3), round(max(TB["s_foot"], s_k + TB["turn"] * 1.25), 3)],
                               "gate_s": round(TB["s_gate"], 3)}},
           "gap": [round(E["gap"][0], 3), round(E["gap"][1], 3)], "keep": [round(TB["keep"][0], 3), round(TB["keep"][1], 3)],
           "removed": rm, "floor_cut": cut}
    _logE("%s %s: stairs straight out from the platform (s %.2f, %d steps, %.1f deg, %d landing(s); r31: the last flight turned "
          "to %ss) to a booth against the outer wall, its door %s on the %s side; %d things made room (%s); floor cut: %d pieces" % (
              S.id, S.name, s_k, E["n"] * 10, out["stairs"]["slope_deg"], len(E["land_after"]), "+" if TB["turn"] > 0 else "-", rec["id"],
              "+s" if E["side"] > 0 else "-s", len(rm), ", ".join(sorted(set(rm)))[:160], len(cut)))
    return out


def build_along(LN, S, E, nm):
    z_p, z_f = E["z_p"], E["z_f"]
    prj = nce_room(E["spec"])
    d, half, t_c = E["d"], E["half"], E["t_c"]
    F = _AxE(S.xy(0.0, t_c), (S.U[0] * d, S.U[1] * d))     # along = d*s, across = d*(t - t_c)
    A_ = lambda s_: d * s_
    rm = nce_remove(prj, E["remove"], S.name)
    hole = nce_box_obb(S, min(E["s_op"], E["s_e"]), max(E["s_op"], E["s_e"]), t_c - half, t_c + half)
    cut = nce_cut_floor(prj, hole, z_f, S.name)
    nce_cut_strips(nce_box_obb(S, E["k0"] - 0.05, E["k1"] + 0.05, E["t_b0"] - 0.05, E["t_b1"] + 0.3), z_f, S.name)
    # the bottom landing behind the doorway, the stairs climbing away from it, the top landing in the booth
    nce_floor_rect(F, A_(E["s_d"]), A_(E["s_f"]), -half, half, z_p, nm + " stair foot")
    nce_floor_rect(F, A_(E["s_f"]), A_(E["s_t"]), -half, half, z_p - 0.04, nm + " stair well floor", collision=False)
    run, a_top, z_top = nce_flight(F, A_(E["s_f"]), 0.0, z_p, E["n"], E["zs"], E["land_after"], nm, rails=False)
    assert abs(z_top - z_f) < 1e-6 and abs(a_top - A_(E["s_t"])) < 1e-6, (S.name, z_top, z_f, a_top)
    nce_floor_rect(F, A_(E["s_t"]), A_(E["s_e"]), -half, half, z_f, nm + " booth floor")
    # the enclosure: tiled walls both sides (the station's side open at the doorway), its two ends, a tiled ceiling
    a0, a1 = A_(E["s_d"]) - 0.02, A_(E["s_e"]) + 0.02
    gap_a = (A_(E["s_d"]), A_(E["s_f"]))
    near = -d                       # the station's side of the stairs (across): t smaller than t_c
    for sg in (-1, 1):
        face = (-F.b[0] * sg, -F.b[1] * sg)
        segs = [(a0, a1)] if sg != near else [(a0, gap_a[0]), (gap_a[1], a1)]
        for g0, g1 in segs:
            if g1 - g0 > 0.05:
                nce_wall(F.xy(g0, sg * half), F.xy(g1, sg * half), z_p - 0.6, z_f - 0.08 - (z_p - 0.6), face, nm + " stair wall")
    for a_e, sg in ((a0, 1), (a1, -1)):
        nce_wall(F.xy(a_e, -half - 0.02), F.xy(a_e, half + 0.02), z_p - 0.6, z_f - 0.08 - (z_p - 0.6), (F.a[0] * sg, F.a[1] * sg),
                 nm + " stair end wall")
    # over the doorway's side: a lintel in the enclosure's wall
    nce_wall(F.xy(gap_a[0], near * half), F.xy(gap_a[1], near * half), z_p + 3.0, 1.0, (-F.b[0] * near, -F.b[1] * near),
             nm + " stair doorway lintel", collision=False)
    nce_slope_ceiling(F, A_(E["s_d"]), A_(E["s_f"]), z_p + 3.0, z_p + 3.0, -half, half, nm + " stair ceiling")
    _ceiling_over(F, run, -half, half, A_(E["s_f"]), A_(E["s_op"]), nm)
    for k_ in range(40):
        a_l = A_(E["s_f"]) + 1.5 + 6.0 * k_
        if a_l > A_(E["s_op"]) - 0.5:
            break
        # the nosing line there (landings flat)
        zz = None
        for kind, b0, b1, z0, z1 in run:
            if b0 <= a_l <= b1:
                zz = z0 + (z1 - z0) * (a_l - b0) / (b1 - b0)
        if zz is not None:
            nce_light(F, a_l, 0.0, zz + NCE_HEAD - 0.35, nm + " stair lamp", intensity=650, radius=6.5)
    nce_light(F, (A_(E["s_d"]) + A_(E["s_f"])) / 2.0, 0.0, z_p + 2.6, nm + " stair foot lamp", intensity=800, radius=7)
    # the promenade's line: a short passage from the platform's back wall to the stairs' foot
    if E["passage"]:
        p0, p1 = E["passage"]
        FP = _AxE(S.xy(0.0, 0.0), S.N)                # along = t, across = -s
        s0_, s1_ = sorted((E["s_d"], E["s_f"]))
        nce_floor_rect(FP, p0 - 0.2, p1 + 0.02, -s1_, -s0_, z_p, nm + " stair passage floor")
        for s_w, sgn in ((s0_, 1), (s1_, -1)):
            nce_wall(S.xy(s_w, p0 - 0.2), S.xy(s_w, p1), z_p - 0.3, 3.3, (S.U[0] * sgn, S.U[1] * sgn), nm + " stair passage wall")
        nce_slope_ceiling(FP, p0 - 0.2, p1, z_p + 3.0, z_p + 3.0, -s1_, -s0_, nm + " stair passage ceiling")
    # the booth over the top: its back the glass (with a wall of its own) / the mansions' fronts
    k0, k1 = E["k0"] + NCE_SKIN, E["k1"] - NCE_SKIN
    it0, it1 = t_c - half, t_c + half
    if E["spec"]["face"] == "glass":
        walls, door_side = ("s0", "s1", "t0", "t1"), "t0"
    else:
        walls, door_side = ("s0", "s1", "t1"), "t1"
    door = nce_booth(S, E, k0, k1, it0, it1, walls, door_side, E["s_dc"], nm, _hexE(LN["color"]))
    room_pt = S.xy(E["s_dc"], E["t_front"] + E["fdir"] * 1.2)
    rec = nce_register_door(S, E, door, room_pt)
    # the turnstiles: on the platform, in front of the doorway
    nce_gate(S, (E["s_d"] + E["s_f"]) / 2.0, NC_BACK_T - 1.5, z_p, nm)
    fx, fy = S.xy((E["s_d"] + E["s_f"]) / 2.0, NC_BACK_T - 0.6)
    bx, by = S.xy(E["s_dc"], t_c)
    ox, oy = door["c"][0] + door["out"][0] * 1.2, door["c"][1] + door["out"][1] * 1.2
    lo, hi = sorted((E["s_d"], E["s_e"]))
    t_lo = NC_BACK_T + 0.2
    sec = {"id": "NCE" + S.id[2:], "name": "NCART %s entrance" % S.name, "kind": "obox",
           "x": round(S.xy((lo + hi) / 2.0, (t_lo + E["t_b1"]) / 2.0)[0], 3),
           "y": round(S.xy((lo + hi) / 2.0, (t_lo + E["t_b1"]) / 2.0)[1], 3), "yaw": round(S.yaw, 3),
           "hx": round((hi - lo) / 2.0 + NCE_SKIN, 3), "hy": round((E["t_b1"] - t_lo) / 2.0, 3),
           "z0": round(z_p - 0.5, 3), "z1": round(z_f + NCE_KH + 0.3, 3)}
    SECTORS.insert(0, sec)
    out = {"kind": "along", "sector": sec["id"], "door": rec["id"],
           "door_pos": [round(ox, 3), round(oy, 3), round(z_f, 3), round(heading_of((-door["out"][0], -door["out"][1])), 2)],
           "booth": [round(bx, 3), round(by, 3), round(z_f, 3), round(heading_of((S.U[0] * -d, S.U[1] * -d)), 2)],
           "foot": [round(fx, 3), round(fy, 3), round(z_p, 3), round(heading_of(S.N), 2)],
           "stairs": {"sections": E["n"], "steps": E["n"] * 10, "rise": round(E["H"], 3),
                      "slope_deg": round(_mE.degrees(_mE.atan(E["slope"])), 1), "landings": len(E["land_after"]),
                      "run": round(E["run"], 2)},
           "gap": [round(E["gap"][0], 3), round(E["gap"][1], 3)], "removed": rm, "floor_cut": cut}
    _logE("%s %s: a doorway in the back wall (s %.2f..%.2f), the stairs along the line behind it (%d steps, %.1f deg, %d "
          "landing(s), %.1f m), a booth against the %s (s %.2f..%.2f), its door %s; %d things made room (%s); floor cut: %d" % (
              S.id, S.name, E["gap"][0], E["gap"][1], E["n"] * 10, out["stairs"]["slope_deg"], len(E["land_after"]),
              E["run"], E["spec"]["face"], E["k0"], E["k1"], rec["id"], len(rm), ", ".join(sorted(set(rm)))[:160], len(cut)))
    return out


def build_entrance(LN, S, E):
    nm = "ncart %s" % S.name.lower()
    p.folder("CP NCART %s %s %s entrance (r29b)" % (LN["name"], S.id, S.name), LN["color"])
    if E["kind"] == "radial":
        out = build_radial(LN, S, E, nm)
    elif E["kind"] == "along":
        out = build_along(LN, S, E, nm)
    elif E["kind"] == "unit":
        out = build_unit(LN, S, E, nm)
    else:
        out = build_hall(LN, S, E, nm)
    NCE["stations"][S.id] = out
    return out
