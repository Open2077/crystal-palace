# r29: the palace's map boards (exec'd by build5.py after build29_ncart.py; p is the palace's main project).
#
# The palace's map (generator/gen_maps.py draws it from this build's layout: one picture a level, every sector and its
# name, the lifts, the walkways, NCART's entrances) is shown in the game by crystal_palace's client/maps.lua: near a map
# board a prompt card says "E: Palace map", and E opens the map at the player's level with a "you are here" marker. The
# boards are this file's:
#   * in every walkway and bridge near both its ends (the lifts' end and the far end), against its glass on one side:
#     an Arasaka panel 2.8 m wide and 3 m tall, the city's metro map board on it (the station kit's own), PALACE MAP in
#     glowing letters over it, a small light, a collision box -- a spot clear of everything else there is searched for;
#   * two on the Sky Deck, between the lifts and the docks;
#   * and NCART's 24 route maps on the platforms (build29_ncart.py's) open the palace's map too (no new board).
# The levels the map has (their heights, the picture's world box) and the boards go to R29_LAYOUT["maps"]. The boards
# are NCART's project's (the palace's own is near NCWE Studio's 64 MiB): the spots are searched in both.
import math as _mM

MAP_BOARD_W, MAP_BOARD_H = 2.8, 3.0
MAP_FACE_OFF = 3.6                    # the board's face this far from the walkway's axis (its back 0.2 m further out)
MAP_ENT = "base\\open_world\\metro\\ue_metro\\entities\\ue_station_metro_map.ent"
MAP_LEVELS = [
    # id, name, z0..z1 (design: the sectors drawn), floor, the public's way there
    {"id": "cinema", "name": "Penthouses and Cinema", "z0": 3890.0, "z1": 3960.0, "floor": 3918.0},
    {"id": "ringL", "name": "Casino Ring", "z0": 4020.0, "z1": 4080.0, "floor": 4042.0},
    {"id": "galleria", "name": "Galleria Casino", "z0": 4090.0, "z1": 4145.0, "floor": 4116.0},
    {"id": "ringU", "name": "Resort Ring", "z0": 4165.0, "z1": 4225.0, "floor": 4192.0},
    {"id": "skygarden", "name": "Sky Garden", "z0": 4240.0, "z1": 4290.0, "floor": 4250.0},
    {"id": "residences", "name": "Staff Residences", "z0": 4385.0, "z1": 4412.0, "floor": 4395.0},
    {"id": "skydeck", "name": "Sky Port and Sky Deck", "z0": 4412.0, "z1": 4449.0, "floor": 4416.0},
    {"id": "dome", "name": "Head Admin Dome", "z0": 4449.0, "z1": 4480.0, "floor": 4451.0},
]
MAP_BOUNDS = [CX - 520.0, CY - 520.0, CX + 520.0, CY + 520.0]
# the walkways: (sector, the name its pieces carry, its floor, axis x or y, the core's end, the far end, along x?)
MAP_WALKS = [
    ("C3", "Bridge D1 (cinema)", 3918.0), ("C1", "Spoke walkway L (casino ring)", 4055.0),
    ("C4", "Bridge D2 (galleria)", 4116.0), ("C2", "Spoke walkway U (resort ring)", 4192.0),
    ("C5", "Bridge D3 (sky garden)", 4250.0), ("C9", "Bridge to the Penthouses", 3918.0),
    ("C7", "North walkway L (casino ring)", 4055.0), ("C8", "North walkway U (resort ring)", 4192.0),
    ("CE", "East bridge", 3918.0), ("CW", "West bridge", 3918.0),
]
MAP_SKIP = ("floor collision", "glass collision", "lid collision", "underside")
MAP_BOARDS = []
_SECT_M = {}
for s_ in SECTORS:
    _SECT_M.setdefault(s_["id"], []).append(s_)


def _map_blockers(cx, cy, ux, uy, half_len, depth, z0, z1, nx, ny):
    """Collision boxes (other than floors, glass and lids) and named fittings in the board's footprint: half_len along
    (ux, uy), from the face back `depth` along (nx, ny) (towards the glass)."""
    obb = (cx + nx * depth / 2.0, cy + ny * depth / 2.0, half_len, depth / 2.0, ux, uy)
    out = []
    for table, kind in ((_MAINN.collisions, "collision"), (_MAINN.added, "mesh"), (_MAINN.elements, "element"),
                        (NCART_P.collisions, "collision"), (NCART_P.added, "mesh"), (NCART_P.elements, "element")):
        for k, o in table.items():
            x, y, z = obj_pos(o)
            if abs(x - cx) > 12.0 or abs(y - cy) > 12.0:
                continue
            nm = (o.get("Name") or "")
            if kind == "collision":
                if nm.endswith(MAP_SKIP):
                    continue
                b = _obbE(o)
                if b[7] < z0 or b[6] > z1 or not _obb_hit(obb, b[:6]):
                    continue
                out.append(nm)
            elif any(w_ in nm.lower() for w_ in ("ad billboard", "vending", "tv pole", "bench", "ad stand", "trash", "planter",
                                                 "palm", "door", "sign")):
                if (x - obb[0]) ** 2 + (y - obb[1]) ** 2 <= (half_len + 1.2) ** 2 and z0 - 1.0 <= z <= z1:
                    out.append(nm)
    return out


def map_board(x, y, z_f, fx, fy, label):
    """A map board standing on the floor at z_f, its face's middle at (x, y), facing (fx, fy)."""
    ux, uy = -fy, fx                                            # along the board (to the right of a reader? either way)
    yaw_w = _mM.degrees(_mM.atan2(fy, fx)) - 90.0              # the panel's local +y (its face) along (fx, fy)
    # the panel: local x -6..0 along (cos yaw, sin yaw), so its pivot at the board's end that way
    cy_, sy_ = _mM.cos(_mM.radians(yaw_w)), _mM.sin(_mM.radians(yaw_w))
    px, py = x + cy_ * MAP_BOARD_W / 2.0 - fx * 0.202, y + sy_ * MAP_BOARD_W / 2.0 - fy * 0.202
    p.mesh(A["AR_WALL"]["path"], (px, py, z_f), yaw=yaw_w, scale=(MAP_BOARD_W / 6.001, 1.0, MAP_BOARD_H / 4.001),
           name=label + " map board")
    p.box((x - fx * 0.12, y - fy * 0.12, z_f + MAP_BOARD_H / 2.0), (MAP_BOARD_W, 0.26, MAP_BOARD_H),
          yaw=_mM.degrees(_mM.atan2(uy, ux)), name=label + " map board collision")
    # the city's metro map board on its face (as on the NCART platforms: yaw = the face's heading + 180)
    p._element(label + " map", {"Kind": 6, "Resource": MAP_ENT, "Appearance": "default", "ResourceExtension": ".ent"},
               (x + fx * 0.01, y + fy * 0.01, z_f + 1.35), yaw=(_mM.degrees(_mM.atan2(fy, fx)) + 180.0) % 360.0)
    plate_text("PALACE MAP", x + fx * 0.03, y + fy * 0.03, z_f + 2.62, _mM.degrees(_mM.atan2(-fx, fy)) % 360.0, scale=0.75,
               app=GLOW, name=label + " map title")
    p.light((x + fx * 1.1, y + fy * 1.1, z_f + 3.1), 220, 5, temp=5200, name=label + " map light")


p = NCART_P                                  # the boards go into NCART's project (plate_text and the helpers use p)
p.folder("CP palace map boards (r29)", "#7FD3FF")
_mb_log = []
for sid_, wn_, zf_ in MAP_WALKS:
    sec_ = [s_ for s_ in _SECT_M.get(sid_, []) if s_["kind"] == "box"]
    if not sec_:
        _mb_log.append("%s: no sector" % sid_)
        continue
    s_ = sec_[0]
    # the walkway itself: its floor's collision (a sector's box may be wider than the walkway: C8's holds its landing)
    _fl = [c_ for c_ in _MAINN.collisions.values() if c_.get("Name") == wn_ + " floor collision"]
    assert _fl, ("map board: no floor for", wn_)
    _fc = max(_fl, key=lambda c_: c_["Shapes"][0]["HalfExtents"]["X"] * c_["Shapes"][0]["HalfExtents"]["Y"])
    _fx_, _fy_, _fz_ = obj_pos(_fc)
    _hX, _hY = _fc["Shapes"][0]["HalfExtents"]["X"], _fc["Shapes"][0]["HalfExtents"]["Y"]
    x0_, x1_, y0_, y1_ = _fx_ - _hX, _fx_ + _hX, _fy_ - _hY, _fy_ + _hY
    along_y = (y1_ - y0_) > (x1_ - x0_)
    if along_y:
        ax_ = (x0_ + x1_) / 2.0
        a0_, a1_ = (y0_, y1_)
        core_lo = abs(y0_ - CY) < abs(y1_ - CY)           # the core's end is the one nearer the axis
    else:
        ax_ = (y0_ + y1_) / 2.0
        a0_, a1_ = (x0_, x1_)
        core_lo = abs(x0_ - CX) < abs(x1_ - CX)
    for end_, side_ in (("core", 1.0), ("far", -1.0)):
        start_ = (a0_ if core_lo else a1_) if end_ == "core" else (a1_ if core_lo else a0_)
        step_ = (1.0 if (end_ == "core") == core_lo else -1.0)   # inwards from that end
        placed = None
        tried = []
        for k_ in range(0, 40):
            a_ = start_ + step_ * (9.0 + k_ * 1.0)
            if along_y:
                x_, y_ = ax_ + side_ * MAP_FACE_OFF, a_
                fx_, fy_ = -side_, 0.0
            else:
                x_, y_ = a_, ax_ + side_ * MAP_FACE_OFF
                fx_, fy_ = 0.0, -side_
            ux_, uy_ = -fy_, fx_
            bl_ = _map_blockers(x_, y_, ux_, uy_, MAP_BOARD_W / 2.0 + 0.3, 0.6, zf_ + 0.1, zf_ + MAP_BOARD_H, -fx_, -fy_)
            if bl_:
                tried.append("%.0f: %s" % (a_, bl_[0]))
                continue
            placed = (x_, y_, fx_, fy_)
            break
        assert placed, ("map board: no spot in", sid_, end_, tried[:6])
        x_, y_, fx_, fy_ = placed
        lbl_ = "%s %s" % (sid_, end_)
        map_board(x_, y_, zf_, fx_, fy_, "map " + lbl_)
        MAP_BOARDS.append({"id": "M%02d" % (len(MAP_BOARDS) + 1), "where": "%s (%s end)" % (s_.get("name", sid_), "the lifts'" if end_ == "core" else "the far"),
                           "x": round(x_, 3), "y": round(y_, 3), "z": zf_, "fx": fx_, "fy": fy_, "sector": sid_})
        _mb_log.append("%s %s at %.1f %.1f" % (sid_, end_, x_, y_))
# the Sky Deck: two boards between the lifts and the docks, facing the core (a clear spot on a ring round it)
_SD_Z = 4416.0
_sd_n = 0
for th_ in [k_ * 7.5 for k_ in range(48)]:
    if _sd_n >= 2:
        break
    if MAP_BOARDS and any(b_.get("sector") == "T1" and abs(((th_ - b_["th"] + 180.0) % 360.0) - 180.0) < 120.0
                          for b_ in MAP_BOARDS):
        continue
    for r_ in (24.0, 26.0, 28.0):
        x_, y_ = P(th_, r_)
        fx_, fy_ = (CX - x_) / r_, (CY - y_) / r_
        bl_ = _map_blockers(x_, y_, -fy_, fx_, MAP_BOARD_W / 2.0 + 0.4, 1.6, _SD_Z + 0.1, _SD_Z + MAP_BOARD_H, -fx_, -fy_)
        bl_ += _map_blockers(x_ + fx_ * 2.2, y_ + fy_ * 2.2, -fy_, fx_, MAP_BOARD_W / 2.0, 2.0, _SD_Z + 0.1, _SD_Z + 2.0, -fx_, -fy_)
        if bl_:
            continue
        # a floor under it (the Sky Deck's) and no sector but the deck's
        if not any(c_.get("Name", "").endswith("floor collision") and abs(obj_pos(c_)[2] + c_["Shapes"][0]["HalfExtents"]["Z"] - _SD_Z) < 0.3
                   and _obb_hit((x_, y_, 0.5, 0.5, 1.0, 0.0), _obbE(c_)[:6]) for c_ in _MAINN.collisions.values()):
            continue
        map_board(x_, y_, _SD_Z, fx_, fy_, "map T1 %d" % (_sd_n + 1))
        MAP_BOARDS.append({"id": "M%02d" % (len(MAP_BOARDS) + 1), "where": "the Sky Deck", "x": round(x_, 3), "y": round(y_, 3),
                           "z": _SD_Z, "fx": round(fx_, 6), "fy": round(fy_, 6), "sector": "T1", "th": th_})
        _mb_log.append("T1 at %.1f deg r %.1f" % (th_, r_))
        _sd_n += 1
        break
assert _sd_n == 2, ("map boards: no spot on the Sky Deck", _sd_n)
# r29b: one in each of the Penthouse Line's station halls, on its CW party wall (build29_ncart_unit.py chose the spot)
for _sid_, _st_ in sorted(NCE["stations"].items()):
    _mb_ = _st_.get("map_board")
    if not _mb_:
        continue
    map_board(_mb_["x"], _mb_["y"], _mb_["z"], _mb_["fx"], _mb_["fy"], "map %s" % _mb_["sector"])
    MAP_BOARDS.append({"id": "M%02d" % (len(MAP_BOARDS) + 1), "where": _mb_["where"], "x": _mb_["x"], "y": _mb_["y"],
                       "z": _mb_["z"], "fx": _mb_["fx"], "fy": _mb_["fy"], "sector": _mb_["sector"]})
    _mb_log.append("%s (%s)" % (_mb_["sector"], _sid_))
# each level's picture: a square round the axis just big enough for its sectors (and its boards)
def _map_reach(s_):
    k = s_["kind"]
    if k == "box":
        return max(_mM.hypot(x_ - CX, y_ - CY) for x_ in (s_["x0"], s_["x1"]) for y_ in (s_["y0"], s_["y1"]))
    if k == "cyl":
        return _mM.hypot(s_["x"] - CX, s_["y"] - CY) + s_["r"]
    if k == "obox":
        return _mM.hypot(s_["x"] - CX, s_["y"] - CY) + _mM.hypot(s_["hx"], s_["hy"])
    return s_["r1"]


def _map_level_bounds(lv_, boards):
    """A level's picture: a square round the axis just big enough for its sectors (but the lifts') and its boards.
    (r30: a function -- build30_theater.py sizes the opera's level the same way.)"""
    reach_ = 40.0
    for s_ in SECTORS:
        if s_["id"] in ("C0", "C6", "WL") or s_["id"].startswith(("NCS", "NCR")):
            continue
        if s_["z1"] < lv_["z0"] or s_["z0"] > lv_["z1"]:
            continue
        reach_ = max(reach_, _map_reach(s_))
    for b_ in boards:
        if lv_["z0"] <= b_["z"] <= lv_["z1"]:
            reach_ = max(reach_, _mM.hypot(b_["x"] - CX, b_["y"] - CY))
    h_ = round(reach_ * 1.12 + 30.0, 1)
    return [CX - h_, CY - h_, CX + h_, CY + h_]


for lv_ in MAP_LEVELS:
    lv_["bounds"] = _map_level_bounds(lv_, MAP_BOARDS)
p = _MAINN
R29_LAYOUT["maps"] = {"levels": MAP_LEVELS, "bounds": MAP_BOUNDS, "boards": [{k_: v_ for k_, v_ in b_.items() if k_ != "th"}
                                                                            for b_ in MAP_BOARDS]}
print("build29: maps: %d map boards (%s); %d levels" % (len(MAP_BOARDS), "; ".join(_mb_log), len(MAP_LEVELS)))
