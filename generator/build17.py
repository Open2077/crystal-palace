# build17 (kit r17; exec'd by build5.py after build16.py, before the shift -- design frame): REAL DOORS, THE SNOW
# REALM'S ROOF.
#
# The owner (2026-11-15): "fix the doors on the palace there isnt any real doors anywhere and the snow realm doesnt have
# a roof fix" -- answers: doors open when a player presses the interact key and close again after a few seconds (the
# crystal_palace resource syncs them: everyone sees the same door move; staff-area doors stay locked for guests), the
# big 8 m openings between the ring's sections get glass doors too (a glass storefront), the Snow Realm a glass roof.
#
#   1. the Snow Realm's glass roof: glass panels on beams over the whole realm (-3 .. 51 deg) just under its collision
#      lid, like the resort lobby's and the pool deck's (the stars stay in view, the snow falls under the glass)
#   2. a real door (a game Door device: native sliding animation, sound, collision and the "Open" prompt) in every
#      doorway the walls leave: build5/6/13/14 record each one as they build it (DOORWAYS); a doorway whose walls a
#      later round took away is skipped, the two faces of one wall count once, and the pieces a glass wall's opening
#      was cut in are joined again. Three fittings:
#        narrow     (up to 1.45 m: the Grand Hotel's 500 rooms) the game's frameless sliding panel, 1.48 x 2.60 m
#        embedded   (up to 3.05 m) a framed double sliding door (clear 2.9 x 2.45 m) set into the wall: its frame and
#                   leaves run on inside the wall either side; above its head, up to the opening's top, wall or glass
#        storefront (wider) the framed door in the middle, panels from its frame to the opening's sides and over it:
#                   glass in the glass walls, the ring's gates, the bridge mouths and the hotel's wings; wall at the
#                   cinema's end walls
#      The doors are INTERACTIVE, CLOSED, without the game's own auto-close: the server (server/doors.lua) opens a door
#      for everyone in the bucket when one player opens it, and closes it again when nobody stands in the doorway.
#      Each door is recorded with its id, place, size, kind, the sectors either side and the staff guard of the
#      stricter side (R17_LAYOUT["doors"] -> layout -> station.lua): the resource locks guarded doors in a guest's game.
#      The light curtains the Penthouses and the Staff Residences had in their doorways go (a door hangs there now).
# Deterministic: doors are numbered in build order.
import math as _m17

R17_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions)}
R17_LOG = []
R17_LAYOUT = {"doors": [], "fittings": {}, "roof": {}}


def _log17(*a):
    R17_LOG.append(" ".join(str(x) for x in a))


# ============================================================================================ 1. the Snow Realm's roof
p.folder("CP L10 Snow Realm", "#BFE6FF")
_n17 = len(p.added)
SN_ROOF_Z = FL + SN_H - 0.3               # the glass mid-plane, 0.3 m under the realm's collision lid (FL + SN_H)
roof_polar(SN_A0, SN_A1, SN_ROOF_Z, ROWS, name="snow realm glass roof")
_roof_n = len(p.added) - _n17
R17_LAYOUT["roof"] = {"a0": SN_A0, "a1": SN_A1, "z": SN_ROOF_Z, "rows": list(ROWS), "pieces": _roof_n}
_log17("snow realm: a glass roof at %.2f m over %.0f..%.0f deg (%d panels and beams)" % (SN_ROOF_Z - FL, SN_A0, SN_A1, _roof_n))

# ============================================================================================ 2. the doors
p.folder("CP Doors", "#C9A86A")
DOOR_NARROW = {"path": "base\\gameplay\\devices\\doors\\single_door\\single_sliding_door_4.ent", "panel": (-1.493, -0.01),
               "height": 2.606}
DOOR_SOLID = "base\\gameplay\\devices\\doors\\double_door\\double_door_sliding_n.ent"   # dark leaves, blue trim
# r20: the glass doorways' door is the plain glass double door. r17..r19 hung double_door_glass_k there -- the keypad
# model, whose game record asks for Body before it opens (the owner, 2026-11-17: "they are records from the cynosure
# bunker and they require strength to open ... use a different glass double door simple").
DOOR_GLASS = "base\\gameplay\\devices\\doors\\double_door\\glass_double_door.ent"       # two glass leaves, no keypad
GLASS_HEAD = 2.51         # its leaves: 3.007 x 2.504 m, 0.15 m deep, pivot at the middle of their foot
GLASS_OUT = 0.10          # it hangs this far out of the wall line on the face side: its leaves slide open in front of
#                           the panels beside them, as a sliding door on its track does, never through them
FRAME_CLEAR, FRAME_OUTER, FRAME_HEAD = 2.9, 3.1, 2.45    # measured with rays in Studio: leaves |x| < 1.45, frame to 1.55,
#                                                          clear to 2.40 above the floor, the frame's head 2.40..2.58
NARROW_MAX, EMBED_MAX = 1.45, 3.05
DOOR_PROPS = {"Decorative": False, "DoorType": "INTERACTIVE", "InitialState": "CLOSED", "Opening": "SLIDING_HORIZONTALLY",
              "ClosesAutomatically": False, "CloseDelay": 3, "OpeningSpeed": 1, "PlayerCanToggleLock": False}
R17_LAYOUT["fittings"] = {"narrow": DOOR_NARROW["path"], "solid": DOOR_SOLID, "glass": DOOR_GLASS,
                          "frame": {"clear": FRAME_CLEAR, "outer": FRAME_OUTER, "head": FRAME_HEAD},
                          "glass_head": GLASS_HEAD, "glass_out": GLASS_OUT}

# what the walls around each kind of doorway are made of, and so the door and the panels round it
GLASS_SRC = ("gate", "mouth", "sauna")      # and "cut" when the wall it was cut in is glass
GLASS_NAMES = ("arrivals east wall", "arrivals west wall", "club entrance wall", "sky lounge entrance wall",
               "terrarium gate wall", "spa entrance wall", "staff gate wall", "hotel spa wall", "north hall east wall",
               "north hall west wall", "hotel east wing door", "hotel west wing door", "snow realm terrarium wall",
               "snow realm arms market wall", "galleria end wall")      # r20: the Galleria Casino's two doors
EXCLUDE = ()          # every recorded doorway gets a door (the lifts' own landing doors are not doorways here)
GUARD_ORDER = ("admin", "dome", "residences", "staff")


def door_kind(src, name):
    """What kind of doorway: config.doors.autoOpen picks kinds that open by themselves."""
    if src == "arc":
        return "hotel room" if name.startswith("room ") or name == "hotel room" else "office"
    if src == "radial":
        return "bedroom" if " bedroom" in name else "gate"
    if src in ("cut", "mouth", "ncart hall"):      # r29b: an NCART station hall's front door (a penthouse unit's)
        return "passage"
    if src in ("penthouse", "residence"):
        return "home"
    return src            # gate, suite, staff room, sauna, cinema, server room


def _unit17(v):     # (r18: its own name -- build10's 3-d _unit stays for station_cut)
    L = _m17.hypot(v[0], v[1])
    return (v[0] / L, v[1] / L)


# ---- the records still standing, the two faces of a wall once, cut pieces joined
_live17 = set(p.added)
_raw = [d for d in DOORWAYS if d["name"] not in EXCLUDE]
_gone = [d for d in _raw if d["ids"] and not any(i in _live17 for i in d["ids"])]
_raw = [d for d in _raw if d not in _gone]


def _key(d):
    cx, cy = (d["pa"][0] + d["pb"][0]) / 2.0, (d["pa"][1] + d["pb"][1]) / 2.0
    return (round(cx, 1), round(cy, 1), round(d["z0"], 1))


_merged = []
for d in _raw:
    if d["src"] == "cut":
        for e in _merged:     # a glass wall's opening was cut piece by piece along the wall: join touching pieces
            if e["src"] != "cut" or e["name"] != d["name"] or abs(e["z0"] - d["z0"]) > 0.01 or abs(e["h"] - d["h"]) > 0.01:
                continue
            ue, ud = _unit17((e["pb"][0] - e["pa"][0], e["pb"][1] - e["pa"][1])), _unit17((d["pb"][0] - d["pa"][0], d["pb"][1] - d["pa"][1]))
            if abs(ue[0] * ud[1] - ue[1] * ud[0]) > 0.06:      # the wall's 1.5 deg chords meet at a slight angle
                continue
            ends = [(e["pa"], e["pb"]), (d["pa"], d["pb"])]
            pts = [e["pa"], e["pb"], d["pa"], d["pb"]]
            touch = min(_m17.hypot(a[0] - b[0], a[1] - b[1]) for a in ends[0] for b in ends[1])
            if touch > 0.05:
                continue
            # the farthest pair of the four ends spans the joined opening
            best = max(((a, b) for a in pts for b in pts), key=lambda ab: _m17.hypot(ab[0][0] - ab[1][0], ab[0][1] - ab[1][1]))
            e["pa"], e["pb"] = best
            e["ids"] = e["ids"] + d["ids"]
            e["pieces"] = e.get("pieces", 1) + 1
            break
        else:
            _merged.append(dict(d))
        continue
    k = _key(d)
    twin = next((e for e in _merged if e["src"] == d["src"] and _key(e) == k), None)
    if twin is not None:        # the other face of the same wall (partition, radial_wall twice)
        twin["ids"] = twin["ids"] + d["ids"]
        twin["faces"] = twin.get("faces", 1) + 1
        continue
    _merged.append(dict(d))
_log17("doorways: %d records, %d gone with their walls, %d doorways" % (len(DOORWAYS), len(_gone), len(_merged)))


# ---- the floor under a doorway (the top of the highest collision under it), from the project's collision boxes
_CELL17 = 8.0
_cgrid = {}
for _cid, _c in p.collisions.items():
    for (mn, mx) in coll_aabb(_c):
        if mx[0] - mn[0] > 400 or mx[1] - mn[1] > 400:
            continue
        for gx in range(int(_m17.floor(mn[0] / _CELL17)), int(_m17.floor(mx[0] / _CELL17)) + 1):
            for gy in range(int(_m17.floor(mn[1] / _CELL17)), int(_m17.floor(mx[1] / _CELL17)) + 1):
                _cgrid.setdefault((gx, gy), []).append((mn, mx, _c["Name"]))


def floor_under(x, y, z_hint, below=0.6, above=0.35):
    """The top of the highest collision box under (x, y) within [z_hint - below, z_hint + above], or None."""
    best = None
    for mn, mx, nm in _cgrid.get((int(_m17.floor(x / _CELL17)), int(_m17.floor(y / _CELL17))), ()):
        if mn[0] - 0.01 <= x <= mx[0] + 0.01 and mn[1] - 0.01 <= y <= mx[1] + 0.01 and z_hint - below <= mx[2] <= z_hint + above:
            if best is None or mx[2] > best:
                best = mx[2]
    return best


# ---- the sector either side (the resource's first-match rule, design frame)
def sector_of(x, y, z):
    dx, dy = x - CX, y - CY
    r, th = _m17.hypot(dx, dy), _m17.degrees(_m17.atan2(dy, dx))
    for s in SECTORS:
        if z < s["z0"] or z > s["z1"]:
            continue
        if s["kind"] == "box":
            if s["x0"] <= x <= s["x1"] and s["y0"] <= y <= s["y1"]:
                return s
        elif s["kind"] == "cyl":
            if (x - s["x"]) ** 2 + (y - s["y"]) ** 2 <= s["r"] ** 2:
                return s
        elif s["kind"] == "obox":            # r28: an oriented box (docks 2 and 3's gangways and cabins)
            c_, s_ = _m17.cos(_m17.radians(s["yaw"])), _m17.sin(_m17.radians(s["yaw"]))
            lx, ly = (x - s["x"]) * c_ + (y - s["y"]) * s_, -(x - s["x"]) * s_ + (y - s["y"]) * c_
            if abs(lx) <= s["hx"] and abs(ly) <= s["hy"]:
                return s
        else:
            if r < s["r0"] or r > s["r1"]:
                continue
            t = th + 360.0 if th < s["a0"] else th
            if s["a0"] <= t <= s["a1"]:
                return s
    return None


# ---- fillers: wall (both faces, collision on one) or glass (one face, set back off the leaves' track)
FILL_GLASS_SET = 0.07     # a glass panel stands this far behind the door's plane: the leaves slide in front of it


def fill(pa, pb, z0, h, n, glass, name):
    """A panel from pa to pb (the door's plane), z0..z0+h. n: the plane's normal (unit, either side)."""
    if h < 0.03 or _m17.hypot(pb[0] - pa[0], pb[1] - pa[1]) < 0.03:
        return 0
    k0 = len(p.added)
    if glass:
        qa = (pa[0] - n[0] * FILL_GLASS_SET, pa[1] - n[1] * FILL_GLASS_SET)
        qb = (pb[0] - n[0] * FILL_GLASS_SET, pb[1] - n[1] * FILL_GLASS_SET)
        chord_wall(qa, qb, z0, [(GLASS, h)], n, name=name, collision=True)
    else:
        rows = [(A["AR_WALL"], h)]
        chord_wall(pa, pb, z0, rows, n, name=name, collision=True)
        chord_wall(pa, pb, z0, rows, (-n[0], -n[1]), name=name, collision=False)
    return len(p.added) - k0


# ---- place them
_cnt = {"narrow": 0, "embedded": 0, "storefront": 0, "fill pieces": 0, "floor moved": 0, "no floor": 0}
_by_src = {}
_names_seen = {}


def place_door17(d):
    """A real door in one recorded doorway (r17's loop below; r18 calls it for the maintenance level's doorways).
    Returns the door's record (R17_LAYOUT['doors'])."""
    ax, ay = d["pa"]
    bx, by = d["pb"]
    W = _m17.hypot(bx - ax, by - ay)
    u = _unit17((bx - ax, by - ay))
    f_ = _unit17(d["face"])
    assert abs(u[0] * f_[0] + u[1] * f_[1]) < 0.06, ("face not across the opening", d["name"], u, f_)
    n = (-u[1], u[0]) if (-u[1] * f_[0] + u[0] * f_[1]) > 0 else (u[1], -u[0])   # square to the opening, on the face's side
    cx, cy = (ax + bx) / 2.0, (ay + by) / 2.0
    z0, H = d["z0"], d["h"]
    fl = floor_under(cx + n[0] * 0.6, cy + n[1] * 0.6, z0 + 0.05)
    fl2 = floor_under(cx - n[0] * 0.6, cy - n[1] * 0.6, z0 + 0.05)
    floor = max([f for f in (fl, fl2) if f is not None], default=None)
    if floor is None:
        _cnt["no floor"] += 1
        floor = z0
    elif abs(floor - z0) > 0.01:
        _cnt["floor moved"] += 1
    H = H - (floor - z0)         # the opening's top stays where the wall left it
    glass = d["src"] in GLASS_SRC or d["name"] in GLASS_NAMES or (d["src"] == "cut" and d.get("glass", False))
    yaw = _m17.degrees(_m17.atan2(u[1], u[0]))       # the door's local +X along the opening
    if W <= NARROW_MAX:
        fitting, path = "narrow", DOOR_NARROW["path"]
        off = -(DOOR_NARROW["panel"][0] + DOOR_NARROW["panel"][1]) / 2.0     # the panel's middle onto the opening's
        pos = (cx + u[0] * off, cy + u[1] * off, floor)
        head = DOOR_NARROW["height"]
    else:
        fitting = "embedded" if W <= EMBED_MAX else "storefront"
        path = DOOR_GLASS if glass else DOOR_SOLID
        pos = (cx, cy, floor)
        head = FRAME_HEAD
        if glass:
            pos = (cx + n[0] * GLASS_OUT, cy + n[1] * GLASS_OUT, floor)
            head = GLASS_HEAD
    nm = d["name"]
    if d["src"] == "arc" and nm == "room front wall":
        n_room = next((k for k, v in HOTEL_ROOMS.items() if _m17.hypot(v[0] - cx, v[1] - cy) < 1.6), None)
        nm = "room %d" % n_room if n_room else "hotel room"
    elif d["src"] == "radial" and nm.endswith(" partition"):
        nm = nm[:-len(" partition")] + " bedroom"
    _names_seen[nm] = _names_seen.get(nm, 0) + 1
    if _names_seen[nm] > 1:
        nm = "%s %d" % (nm, _names_seen[nm])
    did = "D%03d" % (len(R17_LAYOUT["doors"]) + 1)
    oid = p._element("door %s %s" % (did, nm), {"Kind": 5, "Resource": path, "Appearance": "", "ResourceExtension": ".ent",
                                                 "Door": dict(DOOR_PROPS)}, pos, yaw=yaw)
    pieces = 0
    if fitting == "storefront":      # panels from the frame to the opening's sides
        half = FRAME_OUTER / 2.0 - 0.05
        pieces += fill((ax, ay), (cx - u[0] * half, cy - u[1] * half), floor, min(head, H), n, glass, "door side panel")
        pieces += fill((cx + u[0] * half, cy + u[1] * half), (bx, by), floor, min(head, H), n, glass, "door side panel")
    if H > head + 0.03:              # over the door's head up to the opening's top
        pieces += fill((ax, ay), (bx, by), floor + head, H - head, n, glass, "door transom")
    _cnt[fitting] += 1
    _cnt["fill pieces"] += pieces
    _by_src[d["src"]] = _by_src.get(d["src"], 0) + 1
    # who is on either side, and the guard of the stricter side
    za = floor + 1.0
    s1 = sector_of(cx + n[0] * 1.2, cy + n[1] * 1.2, za)
    s2 = sector_of(cx - n[0] * 1.2, cy - n[1] * 1.2, za)
    guards = [s["guard"] for s in (s1, s2) if s and s.get("guard")]
    guard = next((g for g in GUARD_ORDER if g in guards), None)
    R17_LAYOUT["doors"].append({
        "id": did, "name": nm, "src": d["src"], "kind": door_kind(d["src"], nm), "fitting": fitting,
        "glass": bool(glass and fitting != "narrow"), "x": round(pos[0], 3), "y": round(pos[1], 3), "z": round(floor, 3),
        "cx": round(cx, 3), "cy": round(cy, 3), "yaw": round(yaw, 3), "w": round(W, 3), "h": round(H, 3),
        "nx": round(n[0], 5), "ny": round(n[1], 5), "guard": guard,
        "sectors": [s1["id"] if s1 else None, s2["id"] if s2 else None], "element": oid})
    return R17_LAYOUT["doors"][-1]


# r20: the Galleria's end-wall doorways onto the Galleria Casino get their doors from build20_casino, once the casino's
# sector exists (the doors' sectors either side) -- and after build18's D701..D705, so no door's id changes
DEFER17 = ("galleria end wall", "club end wall")       # r21: the club's (Cloud Nine) is placed by build21_clouds: D708
DEFERRED17 = [d for d in _merged if d["name"] in DEFER17]
# r42: the hotel wings' glass doors turned round, their panels' 0.45 m of depth on the lobby's side. On the corridor's
# side the panels and the surround stood in the doors of rooms 1 and 2, which open right behind the wing's wall
TURN17 = ("hotel east wing door", "hotel west wing door")
_turned17 = 0
for d in _merged:
    if d["name"] in TURN17:
        d["face"] = (-d["face"][0], -d["face"][1])
        _turned17 += 1
    if d["name"] not in DEFER17:
        place_door17(d)
assert _turned17 == len(TURN17), ("the wings' doors", _turned17)

# the Penthouses' and the Staff Residences' light curtains: a door hangs in those doorways now
_curt = [k for k, o in p.added.items() if (o.get("Name") or "") in ("penthouse door curtain", "staff residence door curtain")]
for k in _curt:
    p.delete(k)

_hotel = sum(1 for e in R17_LAYOUT["doors"] if e["name"].startswith("room "))
_staff = {}
for e in R17_LAYOUT["doors"]:
    if e["guard"]:
        _staff[e["guard"]] = _staff.get(e["guard"], 0) + 1
_log17("doors: %d (%d narrow, %d embedded, %d storefronts), %d fill pieces; by source %s; %d hotel rooms numbered; "
       "guarded %s; %d light curtains out; floor taken from the collision under %d, none found under %d" % (
           len(R17_LAYOUT["doors"]), _cnt["narrow"], _cnt["embedded"], _cnt["storefront"], _cnt["fill pieces"],
           dict(sorted(_by_src.items())), _hotel, _staff, len(_curt), _cnt["floor moved"], _cnt["no floor"]))
assert _hotel == 500, "every hotel room has its number: %d" % _hotel
R17_END = {"meshes": len(p.added) - R17_START["meshes"], "elements": len(p.elements) - R17_START["elements"],
           "collisions": len(p.collisions) - R17_START["collisions"]}
_log17("r17 adds %(meshes)d meshes, %(elements)d elements, %(collisions)d collisions" % R17_END)
for _l in R17_LOG:
    print("build17:", _l)
