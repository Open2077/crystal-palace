# build373.py (r37.3; exec'd by build5.py after build372.py, before build36_ncart_occl.py and the shift -- design
# frame): THE OWNER'S r37.3 LIST (2026-12-02).
#
#   "move the dj booth out the head admin dome ... build a super high tech futuristic elevator that is under neath the
#    skydeck that brings the entire studio up to inside the skydeck wrapped in glass make it build seamlessley into the
#    floor so it can retract underneath the skydeck as a white floor only a person can get in the dj booth studio when the
#    floor elevator has been called"
#       A. The Head Admin Dome's DJ booth (build37_dj.py: stage, counter, truss, PA stacks, their collision and lights) goes.
#       B. The Sky Studio (models/m_studio.py), on the Sky Deck's north side facing the lifts (the Sky Port's project): a
#          glass studio in a steel frame (r37.4: 12.0 x 7.6 m, 3.7 m inside; r37.3: 8.0 x 5.2 m) with the r37 booth's DJ
#          counter, its PA stacks, a media wall of three screens (their pictures in the model) and the visualizer's bars.
#          r37.4: it rises out of the deck's floor and sinks back into its pit (the owner's game is 2.50: Open77 draws the
#          model as each game's prop and moves it every frame; r37.3 stood it on the deck, wrongly saying 2.31 could not).
#          Staff only: its doorway leads into sector STU, whose guard (while it is up) walks anyone else back out.
#       The layout: the studio (R373_LAYOUT["studio"]); the DJ booth's layout (R37_LAYOUT["dj"]: client/djbooth.lua,
#       client/music.lua's console) is the studio's -- its DJ, its three screens, its bars.
#   "remove the pools in the way in the resort we only needthe big long infinity that goes all the way down"
#       build5.py / build9.py: the main pool and the two jacuzzis are gone (their cells the deck's floor), loungers
#       where they were; the infinity pool stays.
#   "add some cool water infinity falls around the galleria casino to display more dominant luxury"
#       C. The Galleria Casino's infinity falls (models/m_falls.py, the casino's project): 25 water walls along the
#          casino's glass -- a black granite monolith with a gold lip the game's waterfall sheet pours over
#          (fx_waterfall_1m) into a lit basin (its splash: fx_waterfall_low_1m), two uplights, a cyan glow, the game's
#          waterfall sound, collision -- one in each stretch of the glass with nothing in front of it, two in each foyer,
#          none in a lift's shaft or way out.
#   "make the cctv screens render the cameras screen ... it should be stuck frozen on the mesh frame"
#       D. Each of the twelve CCTV screens carries its camera's picture in its own model, fixed to the wall.
#   The owner's second list (2026-12-02):
#       E. the lifts' doorways: NCWE's invisible shafts off on every elevator ("Shaft" false), collision cut back out of
#          every landing door's opening; F. the arrival checkpoints' glass framed (models/m_checkpoint.py) and a red
#          light curtain in every scanner gate; G. the Sky Deck's map board under the Christmas tree gone; H. the Food
#          Hall's six venues (order points, stools, televisions on drop rods: models/m_food.py); I. every bench a place
#          to sit (two each), its collision split into back and seat; J. VANTA//OS consoles on the monitoring office's
#          four operator desks and the maintenance security desk (their monitors gone); K. no occluder on the game's
#          glass, on a cut mesh, or round a lift's doors and shaft.
import math as _m373
import os as _o373
import re as _re373
import sys as _s373

_s373.path.insert(0, _o373.path.join(_o373.path.dirname(_o373.path.abspath("build5.py")), "models"))
import lights24 as _L373  # noqa: E402
import m_falls as _FA  # noqa: E402
import m_studio as _ST  # noqa: E402

R373_LAYOUT = {}


def _log373(msg):
    print("build373: " + msg)


def _pos373(o):
    p_ = o["Transform"]["Position"]
    return p_["X"], p_["Y"], p_["Z"]


def _boxes373(prj, src):
    out = []
    for c_ in prj.collisions.values():
        if not c_.get("Shapes"):
            continue
        b_ = _L373.box_of(c_, src)
        if b_ is not None:
            out.append(b_)
    return out


# the Sky Port's project as r37.2 left it (its record in r28's counts follows r37.3's changes: see the end)
_sp0_373 = {"meshes": len(SKYPORT_P.added), "elements": len(SKYPORT_P.elements), "collisions": len(SKYPORT_P.collisions)}

# ======================================================================================== A. the dome's DJ booth goes
_n373a = _MAIN_P.delete_folder_contents(_fd37)
_MAIN_P.outliner["Folders"].pop(_fd37, None)
_left373 = [o_.get("Name") for t_ in (_MAIN_P.added, _MAIN_P.elements, _MAIN_P.collisions) for o_ in t_.values()
            if (o_.get("Name") or "").startswith("dj booth ")]
assert _n373a > 20 and not _left373, (_n373a, _left373[:5])
_log373("A. the Head Admin Dome's DJ booth gone: %d objects (its stage, counter, truss, PA stacks, collision, lights)" % _n373a)

# ======================================================================================== B. the Sky Studio
# r37.4: it rises out of the Sky Deck's floor, as the owner drew it. (r37.3 stood it on the deck, saying Open77 could not
# move a custom model there: wrong -- the owner's game is 2.50, where Open77 (Stable 156 on) draws a raw .mesh as a prop,
# as the palace's Christmas train and the Terrarium's snakes always have.) What stands in the world
# is what does not move: the pit under the deck (cp_studio_housing: the Staff Residences' bridge looks up at it through
# its glass roof), the deck's floor cut open over the studio's footprint (its collision stays: you walk over it, down or
# up), and the call point beside the door (cp_studio_pillar). The studio itself -- one model (cp_studio_body: the shell,
# its door open, the DJ's counter, the PA stacks, the visualizer's bars) -- is each game's own prop
# (client/studio.lua), moved on the server's clock (server/studio.lua): down, its white roof is the deck's floor (6 mm
# proud, a cyan seam round it); called up by staff (E at the call point, or /cp_studio), it rises out of the floor; sent
# down, it sinks back. Staff only: its doorway leads into sector STU, whose guard (on only while it is up) walks anyone
# else back out to the deck in front of it; the DJ's spot inside is the audio_console point (E there: the music panel,
# staff only, while it is up). One copy of the model stands in the pit's floor at 1 % so the package carries it.
STU_X, STU_Y = -15001.0, -4980.6          # the studio's middle (design; world -15001, 10519.4): the Sky Deck's north side
                                           # (r37.4: 1.4 m further north, larger -- 12.0 x 7.6 m -- its front as far from the lifts)
STU_YAW = 180.0                            # its front (door, DJ's audience) faces south: the lifts' landings, the deck
STU_DECK = DECK_Z                          # 4416: the deck's floor
STU_FLOOR = round(STU_DECK + 0.02, 4)      # the studio's floor top (2 cm over the deck's; its slab sunk in the deck)
STU_MESHES = {k_: custom29(k_) for k_ in ("cp_studio_shell", "cp_studio_door", "cp_studio_bar_c", "cp_studio_bar_m",
                                          "cp_studio_bar_v", "cp_dj_booth", "cp_dj_pa")}


def _sw373(lx, ly, lz=0.0):
    """A point of the studio's frame in the design frame (z over the studio's floor)."""
    return _ST.to_world(STU_X, STU_Y, STU_FLOOR, STU_YAW, lx, ly, lz)


# ---- the place is clear: the studio's box and 0.3 m round it, the deck to its roof
_obst373 = []
for _nm, _prj in (("main", _MAIN_P), ("skyport", SKYPORT_P), ("ncart", globals().get("NCART_P")), ("xmas", globals().get("XMAS_P")),
                  ("lights", globals().get("LIGHTS_P"))):
    if _prj is not None:
        _obst373 += [b_ for b_ in _boxes373(_prj, _nm) if not _L373.NOT_OBSTACLE_RE.search(b_.name)]
_up373 = _L373.Box("the studio", (STU_X, STU_Y, STU_DECK + _ST.TOP / 2.0 + 0.05), STU_YAW,
                   (_ST.HX + 0.3, _ST.HY + 0.3, _ST.TOP / 2.0 + 0.05))
_hit373 = [b_.name for b_ in _obst373 if _L373.boxes_touch(_up373, b_, 0.0)]
assert not _hit373, ("the Sky Studio's place is not clear", _hit373[:8])
_mh373 = []
for _nm, _prj in (("main", _MAIN_P), ("skyport", SKYPORT_P), ("ncart", globals().get("NCART_P")), ("xmas", globals().get("XMAS_P"))):
    if _prj is None:
        continue
    for o_ in list(_prj.added.values()) + list(_prj.elements.values()):
        x_, y_, z_ = _pos373(o_)
        if _up373.contains2d(x_, y_) and STU_DECK + 0.05 < z_ < STU_DECK + _ST.TOP + 0.25:
            _mh373.append((_nm, o_.get("Name")))
assert not _mh373, ("something stands where the Sky Studio goes", _mh373[:8])
# the North Lift's landing: its walkway (5 m out of the door, the door's width) is clear of the studio
_walk373 = _L373.Box("north lift walkway", (-15003.84, 10504.01 - 15500.0 + 2.5, STU_DECK + 1.0), 0.0, (1.45, 2.5, 1.0))
assert not _walk373.contains2d(*_sw373(0.0, _ST.HY)[:2], pad=0.6), "the studio's front in the North Lift's walkway"
assert _sw373(0.0, _ST.HY)[1] - (_walk373.cy + _walk373.hy) > 5.5, "the studio's front 5.5 m past the walkway's end"

STU_BODY = custom29("cp_studio_body")
STU_DROP = round(_ST.TOP + 0.014, 4)       # down: the floor's top this far below its up place (the roof 6 mm proud)
STU_PIT = round(STU_DECK - 0.03, 4)        # the deck's underside: the pit housing's open top
STU_MESHES = {"cp_studio_body": STU_BODY, "cp_studio_housing": custom29("cp_studio_housing"),
              "cp_studio_pillar": custom29("cp_studio_pillar")}

# ---- the pit: the housing's box (its ribs and rams) under the deck is clear of everything but the deck's floor
_hx373, _hy373 = _ST.HOUSING_IN[0] + 0.10 + 0.34, _ST.HOUSING_IN[1] + 0.10 + 0.34
_pit373 = (STU_X, STU_Y, _hx373 + 0.10, _hy373 + 0.10, _m373.cos(_m373.radians(STU_YAW)), _m373.sin(_m373.radians(STU_YAW)))
_pz0, _pz1 = STU_PIT - _ST.HOUSING_DEPTH - 0.30, STU_DECK - 0.06
_pithit373 = []
for _nm, _prj in (("main", _MAIN_P), ("skyport", SKYPORT_P), ("ncart", globals().get("NCART_P")), ("xmas", globals().get("XMAS_P")),
                  ("lights", globals().get("LIGHTS_P")), ("theater", globals().get("THEATER_P")), ("casino", CASINO_P)):
    if _prj is None:
        continue
    for _t in (_prj.added, _prj.elements, _prj.collisions):
        for _k, _o in _t.items():
            _x, _y, _z = obj_pos(_o)
            if abs(_x - STU_X) > 40.0 or abs(_y - STU_Y) > 40.0:
                continue
            _ln = (_o.get("Name") or "").lower()
            if "floor" in _ln and "lamp" not in _ln and "light" not in _ln:
                continue                            # the deck's own floor (its tiles are cut below, its collision stays)
            _b = _obbE(_o)
            if _b[7] < _pz0 or _b[6] > _pz1 or not _obb_hit(_pit373, _b[:6]):
                continue
            _pithit373.append((_nm, _o.get("Name")))
assert not _pithit373, ("the Sky Studio's pit is not clear", _pithit373[:8])

# ---- the deck's floor cut open over the footprint (its tiles and their undersides: pieces fill round the hole; the
# floor's collision is left whole -- it carries you over the hole, the studio down or up)
_hole373 = (STU_X, STU_Y, _ST.HX + 0.005, _ST.HY + 0.005, _m373.cos(_m373.radians(STU_YAW)), _m373.sin(_m373.radians(STU_YAW)))
STU_CUT = {"tiles": 0, "fillers": 0, "patches": 0, "names": []}


def _cut_deck373(prj, hole, z_f):
    R = _m373.hypot(hole[2], hole[3]) + 30.0
    for k, o in list(prj.added.items()):
        ln = (o.get("Name") or "").lower()
        if "floor" not in ln or "lamp" in ln or "light" in ln or "collision" in ln:
            continue
        x, y, z = obj_pos(o)
        if abs(x - hole[0]) > R or abs(y - hole[1]) > R or abs(z - z_f) > 0.35:
            continue
        b = _obbE(o)
        if not _obb_hit(hole, b[:6]):
            continue
        bb = _boundsE(o)
        assert bb is not None, ("the Sky Studio: a floor piece of unknown size over the pit", o.get("Name"))
        mn, mx = bb
        hx0, hx1, hy0, hy1, ax, ay = _local_rect(o, hole)
        hx0, hx1, hy0, hy1 = max(hx0, mn[0]), min(hx1, mx[0]), max(hy0, mn[1]), min(hy1, mx[1])
        path = o["Mesh"]["Path"]
        app = o["Mesh"].get("Appearance", "default")
        sc = o["Transform"].get("Scale") or {"X": 1, "Y": 1, "Z": 1}
        b0 = ASSET_BOUNDS16[path]
        ux0, ux1, uy0, uy1 = b0[0][0], b0[1][0], b0[0][1], b0[1][1]
        q = o["Transform"]["Rotation"]
        prj.delete(k)
        STU_CUT["tiles"] += 1
        STU_CUT["names"].append(o.get("Name"))
        for fx0, fx1, fy0, fy1 in ((mn[0], hx0, mn[1], mx[1]), (hx1, mx[0], mn[1], mx[1]), (hx0, hx1, mn[1], hy0),
                                   (hx0, hx1, hy1, mx[1])):
            if fx1 - fx0 < 0.02 or fy1 - fy0 < 0.02:
                continue
            sx_, sy_ = (fx1 - fx0) / (ux1 - ux0), (fy1 - fy0) / (uy1 - uy0)
            lx, ly = fx0 - ux0 * sx_, fy0 - uy0 * sy_
            px, py = x + ax[0] * lx + ay[0] * ly, y + ax[1] * lx + ay[1] * ly
            nid = prj.mesh(path, (px, py, z), scale=(sx_, sy_, sc["Z"]), app=app, name=o.get("Name"))
            prj.added[nid]["Transform"]["Rotation"] = dict(q)
            STU_CUT["fillers"] += 1
        if hx1 > hx0 and hy1 > hy0:
            yaw_h = _m373.degrees(_m373.atan2(hole[5], hole[4]))
            u_, v_ = (hole[4], hole[5]), (-hole[5], hole[4])
            for ua, ub, va, vb in _nce_patch_strips((x, y), ax, ay, (hx0, hx1, hy0, hy1), hole):
                sx_, sy_ = (ub - ua) / (ux1 - ux0), (vb - va) / (uy1 - uy0)
                lu, lv = ua - ux0 * sx_, va - uy0 * sy_
                px, py = hole[0] + u_[0] * lu + v_[0] * lv, hole[1] + u_[1] * lu + v_[1] * lv
                prj.mesh(path, (px, py, z - 0.01), yaw=yaw_h, scale=(sx_, sy_, sc["Z"]), app=app, name=o.get("Name"))
                STU_CUT["patches"] += 1


for _prj in (SKYPORT_P, _MAIN_P):
    _cut_deck373(_prj, _hole373, STU_DECK)
assert STU_CUT["tiles"] >= 2, ("the Sky Studio: no deck tiles over its footprint?", STU_CUT)

# ---- the call point beside the door, in front of the studio: its place is clear
_pil373 = _sw373(_ST.PILLAR[0], _ST.PILLAR[1], -0.02)
_pb373 = _L373.Box("the call point", (_pil373[0], _pil373[1], STU_DECK + 0.6), STU_YAW, (0.45, 0.45, 0.55))
_pilhit373 = [b_.name for b_ in _obst373 if _L373.boxes_touch(_pb373, b_, 0.0)]
assert not _pilhit373, ("the Sky Studio's call point is not clear", _pilhit373[:6])

_saved373 = SKYPORT_P.folder_id
_fd373 = SKYPORT_P.folder("CP Sky Deck - Sky Studio (r37.3, r37.4: it rises)", "#6FD6FF")
SKYPORT_P.mesh(STU_MESHES["cp_studio_housing"], (STU_X, STU_Y, STU_PIT), yaw=STU_YAW, name="sky studio pit", folder=_fd373)
SKYPORT_P.mesh(STU_MESHES["cp_studio_pillar"], _pil373, yaw=STU_YAW, name="sky studio call point", folder=_fd373)
SKYPORT_P.box((_pil373[0], _pil373[1], STU_DECK + _ST.PILLAR_H / 2.0), (0.34, 0.34, _ST.PILLAR_H), yaw=STU_YAW,
              name="sky studio call point collision", folder=_fd373)
# r37.5: the pit is a room when the studio is down with people in it (they ride down with it: the control post inside,
# client/studio.lua): a floor at the studio floor's down height and walls round its glass up to under the deck's floor
# collision -- all under the deck: nobody reaches them but a rider
_dfl373 = round(STU_FLOOR - STU_DROP, 4)
_wz0, _wz1 = _dfl373, STU_DECK - 0.3
_pc373 = _sw373(0.0, 0.0)
SKYPORT_P.box((_pc373[0], _pc373[1], _dfl373 - 0.25), (_ST.W - 0.1, _ST.D - 0.1, 0.5), yaw=STU_YAW,
              name="sky studio pit floor collision", folder=_fd373)
for (_lx, _ly, _sx, _sy) in ((_ST.HX + 0.12, 0.0, 0.2, _ST.D + 0.44), (-_ST.HX - 0.12, 0.0, 0.2, _ST.D + 0.44),
                             (0.0, _ST.HY + 0.12, _ST.W + 0.44, 0.2), (0.0, -_ST.HY - 0.12, _ST.W + 0.44, 0.2)):
    _wc = _sw373(_lx, _ly)
    SKYPORT_P.box((_wc[0], _wc[1], (_wz0 + _wz1) / 2.0), (_sx, _sy, _wz1 - _wz0), yaw=STU_YAW,
                  name="sky studio pit wall collision", folder=_fd373)
# r37.5: the dancing bars' models ride in the package too (each game's props): one copy of each at 1 % beside the body's
for _k, _bk in enumerate(("cp_studio_bar_c", "cp_studio_bar_m", "cp_studio_bar_v")):
    SKYPORT_P.mesh(custom29(_bk), (STU_X - 1.0 + _k, STU_Y, STU_PIT - _ST.HOUSING_DEPTH - 0.075 - 0.016), yaw=STU_YAW,
                   scale=(0.01, 0.01, 0.01), name="sky studio bar model (in the package: each game's props draw it)", folder=_fd373)
# r37.6: the sliding door's frame (each game's prop: client/studio.lua) rides in the package the same way
SKYPORT_P.mesh(custom29("cp_studio_door"), (STU_X + 2.0, STU_Y, STU_PIT - _ST.HOUSING_DEPTH - 0.075 - 0.016), yaw=STU_YAW,
               scale=(0.01, 0.01, 0.01), name="sky studio door model (in the package: each game's prop draws it)", folder=_fd373)
# the package carries the studio's model: one copy at 1 % inside the pit's floor slab (nobody sees it)
SKYPORT_P.mesh(STU_BODY, (STU_X, STU_Y, STU_PIT - _ST.HOUSING_DEPTH - 0.075 - 0.016), yaw=STU_YAW, scale=(0.01, 0.01, 0.01),
               name="sky studio model (in the package: each game's prop draws it)", folder=_fd373)
_bars373 = _ST.bar_heights()
_T373 = 0.14
SKYPORT_P.folder_id = _saved373

# ---- the layout: the studio (its sector and guard: build5's sector table below), the DJ booth in it (music.lua)
_scr373 = []
_fx373, _fy373 = _ST.to_world(0.0, 0.0, 0.0, STU_YAW, 0.0, 1.0, 0.0)[:2]           # the screens' face: the studio's front
for _s in _ST.SCREENS:
    _x, _y, _z = _sw373(_s["x"], _ST.MW_Y + _ST.SCREEN_PROUD + 0.001, _s["z"])
    _scr373.append({"name": _s["name"], "x": round(_x, 4), "y": round(_y, 4), "z": round(_z, 4),
                    "face": [round(_fx373, 6), round(_fy373, 6)], "w": _s["w"], "h": _s["h"], "px": list(_s["px"])})
_op373 = _sw373(_ST.OPERATOR[0], _ST.OPERATOR[1], _ST.OPERATOR[2])
STU_OPERATOR = (round(_op373[0], 3), round(_op373[1], 3), round(_op373[2], 3), round((STU_YAW + _ST.OPERATOR[3]) % 360.0, 1))
_out373 = _sw373((_ST.DOOR_X0 + _ST.DOOR_X1) / 2.0, _ST.HY + 1.6)
STU_OUT = (round(_out373[0], 3), round(_out373[1], 3), round(STU_DECK + 0.05, 3), round(STU_YAW % 360.0, 1))
# sector STU: the studio's inside (its glass's inner faces), before T1 (the deck) in the table: first match wins
SECTORS.insert([s_["id"] for s_ in SECTORS].index("T1"), {
    "id": "STU", "name": "The Sky Studio", "kind": "obox", "x": STU_X, "y": STU_Y, "yaw": STU_YAW,
    "hx": round(_ST.HX - _T373, 3), "hy": round(_ST.HY - _T373, 3), "z0": round(STU_DECK - 1.0, 3),
    "z1": round(STU_DECK + _ST.TOP, 3), "guard": "studio", "out": list(STU_OUT)})
_lights373 = []
for _l in _ST.LIGHTS:
    _x, _y, _z = _sw373(_l["x"], _l["y"], _l["z"])
    _d = {"x": round(_x, 3), "y": round(_y, 3), "z": round(_z, 3), "intensity": _l["intensity"], "radius": _l["radius"]}
    if "color" in _l:
        _d["color"] = [round(c_, 3) for c_ in _l["color"]]
    else:
        _d["temp"] = _l["temp"]
    _lights373.append(_d)
R373_LAYOUT["studio"] = {
    "x": STU_X, "y": STU_Y, "yaw": STU_YAW, "deck": STU_DECK, "floor": STU_FLOOR, "w": _ST.W, "d": _ST.D, "top": _ST.TOP,
    "inside": [_ST.HX - _T373, _ST.HY - _T373, _ST.H_IN],
    "door": {"x0": _ST.DOOR_X0, "x1": _ST.DOOR_X1, "h": _ST.DOOR_H, "front": _ST.HY},
    "booth": list(_ST.BOOTH), "pa": [list(p_) for p_ in _ST.PA], "bars": _bars373, "lights": _lights373,
    "meshes": STU_MESHES, "sector": "STU", "out": list(STU_OUT),
    # r37.4: it rises: the model each game moves, how far down it waits, the pit, the deck's cut, the call point
    "body": STU_BODY, "drop": STU_DROP, "pit": {"top": STU_PIT, "depth": _ST.HOUSING_DEPTH, "hx": _hx373, "hy": _hy373},
    "hole": [_ST.HX + 0.005, _ST.HY + 0.005], "cut": {k_: v_ for k_, v_ in STU_CUT.items() if k_ != "names"},
    "pillar": {"x": round(_pil373[0], 3), "y": round(_pil373[1], 3), "z": round(STU_DECK, 3),
               "heading": round(STU_YAW % 360.0, 1), "h": _ST.PILLAR_H},
    # r37.5: the control post inside (E: down with whoever is in it, and up again), where it is when the studio is up;
    # the pit's floor (a rider's feet when it is down)
    "button": dict(zip(("x", "y"), [round(v_, 3) for v_ in _sw373(_ST.INSIDE_BTN[0], _ST.INSIDE_BTN[1])[:2]]),
                   z=round(STU_FLOOR, 3), r=1.6),
    "pit_floor": round(STU_FLOOR - STU_DROP, 4),
    # r37.5: the glass (the game's window glass, each pane a prop), the fence (where nobody stands while it is up: its
    # frame), the dancing bars (props sliding out of the ledge's slot)
    "panes": [dict(q_, **dict(zip(("x", "y"), [round(v_, 3) for v_ in _sw373(q_["x"], q_["y"])[:2]])),
                   z=round(STU_FLOOR + q_["z"], 3), yaw=round((STU_YAW + q_["yaw"]) % 360.0, 1)) for q_ in _ST.panes()],
    "glass": _ST.GLASS_MESH, "fence": _ST.fence(),
    "bars": {"y": round(_ST.BAR_Y, 4), "z0": _ST.BAR_Z0, "len": _ST.BAR_LEN, "hmin": _ST.BAR_HMIN, "hmax": _ST.BAR_HMAX,
             "x": list(_ST.BARS_X), "mesh": [custom29(_ST.bar_mesh_key(i_)) for i_ in range(len(_ST.BARS_X))]},
    # r37.4: Cloud Nine's clouds under its ceiling, up (each game's props: they rise with it)
    "clouds": [dict(c_, **dict(zip(("x", "y", "z"), [round(v_, 3) for v_ in _sw373(c_["x"], c_["y"], c_["z"])])),
                    yaw=round((STU_YAW + c_["yaw"]) % 360.0, 1)) for c_ in _ST.clouds()],
    # r37.6: the sliding glass door (its frame's model in the package, its glass the game's), the chairs (the game's club
    # chair; E sits down), the solid boxes hidden in its opaque parts, where each game tries the game's glass for
    # collision -- all in the studio's frame (client/studio.lua turns them with it)
    "door_leaf": dict(_ST.DOOR_LEAF, frame=custom29("cp_studio_door")),
    "chairs": [[x_, y_, h_] for (x_, y_, h_) in _ST.CHAIRS], "chair_mesh": _ST.CHAIR_MESH, "chair_half": list(_ST.CHAIR_HALF),
    "solids": _ST.solids(), "glass_test": _ST.glass_test(),
}
R37_LAYOUT["dj"] = {
    "x": STU_X, "y": STU_Y, "z": STU_DECK, "deck": STU_FLOOR, "yaw": STU_YAW, "studio": True,
    "riser": {"w": _ST.W, "d": _ST.D, "h": round(STU_FLOOR - STU_DECK, 3)},
    "operator": list(STU_OPERATOR), "screens": _scr373, "heads": [], "pa": [], "meshes": STU_MESHES,
}
NEW_POINTS["audio_console"] = STU_OPERATOR
_log373("B. the Sky Studio at %.1f %.1f (design) on the Sky Deck, facing the lifts -- r37.4: it rises: each game's prop of "
        "cp_studio_body (%d bars, %d lights of its own), %.3f m down in the pit (%.2f m deep) under the deck's floor cut "
        "open (%d tiles, %d fillers, %d patches; its collision whole), the call point at %s; sector STU (staff, while it "
        "is up: the guard walks others out to %s); the DJ at %s" % (
            STU_X, STU_Y, len(_bars373), len(_ST.LIGHTS), STU_DROP, _ST.HOUSING_DEPTH, STU_CUT["tiles"], STU_CUT["fillers"],
            STU_CUT["patches"], (round(_pil373[0], 2), round(_pil373[1], 2)), STU_OUT[:2], STU_OPERATOR[:3]))

# ======================================================================================== C. the casino's infinity falls
FALL_R = C_RI + 1.0                       # the monolith's face (its back 0.55 m behind it, 0.45 m off the glass)
FALL_MESH = custom29("cp_falls_wall")
FALL_SHEET = "base\\fx\\_meshes\\primitives\\fx_waterfall_1m.mesh"        # x -0.499..0.159, y -1..1, z -1.03..0
FALL_SPLASH = "base\\fx\\_meshes\\primitives\\fx_waterfall_low_1m.mesh"   # x -1.406..0.274, y -1.708..1.708, flat
FALL_SX, FALL_SY, FALL_SZ = 0.6, _FA.WATER_W / 2.0, (_FA.FH + 0.01 - _FA.WATER_Z) / 1.03
# every stretch of the glass with nothing in front of it 8 m or more (measured on r37.2's casino: slots, lounges,
# planters, benches, tables, bars round the glass), one fall in its middle; the foyers' stretches (37 m) two each
# (the NCART lifts that come up by the glass took three of those stretches' middles: the Starlight Lounge's at 42.6 and the
# Champagne Bar's at 173.1 leave no room for a fall; the one by the Casino West lift moved to 241.86, clear of its shaft)
FALLS_TH = [-72.5, -69.5, -42.84, -5.68, 11.615, 48.61, 51.625, 62.375, 65.67, 71.985, 78.065, 83.95, 89.845,
            101.65, 143.235, 148.71, 166.125, 184.5, 190.5, 196.595, 211.15, 235.78, 241.86, 248.5, 251.6]


def _fw373(th, lx, ly, lz=0.0):
    """A point of a fall's frame (x along the glass, y into the room) at angle th, in the design frame."""
    a_ = _m373.radians(th)
    ux, uy = _m373.cos(a_), _m373.sin(a_)          # out from the axis: into the room
    tx, ty = -uy, ux                                # along the glass (increasing angle)
    bx, by = CX + FALL_R * ux, CY + FALL_R * uy
    return (bx + tx * lx + ux * ly, by + ty * lx + uy * ly, C_F + lz)


_cobst373 = [b_ for b_ in _boxes373(CASINO_P, "casino") if not _L373.NOT_OBSTACLE_RE.search(b_.name) and
             not _re373.search(r"(outer wall|glass)( \w+)? collision$", b_.name)]
# ... and every other project's collision at the casino's level, and every lift: its shaft (0.5 m round it) and the way out
# of its door (3.5 m out, 3.4 m wide) -- NCART's lifts come up into the casino by the glass
for _nm, _prj in (("main", _MAIN_P), ("ncart", globals().get("NCART_P")), ("lights", globals().get("LIGHTS_P")),
                  ("theater", globals().get("THEATER_P")), ("skyport", SKYPORT_P)):
    if _prj is None:
        continue
    _cobst373 += [b_ for b_ in _boxes373(_prj, _nm) if not _L373.NOT_OBSTACLE_RE.search(b_.name) and
                  not _re373.search(r"(outer wall|glass)( \w+)? collision$", b_.name) and b_.z1 > C_F - 0.5 and b_.z0 < C_F + 7.0]
for _nm, _prj in (("main", _MAIN_P), ("ncart", globals().get("NCART_P")), ("theater", globals().get("THEATER_P")),
                  ("casino", CASINO_P), ("skyport", SKYPORT_P)):
    if _prj is None:
        continue
    _E = _prj.d["Changes"].get("Elevators") or {}
    for _e in (_E.values() if isinstance(_E, dict) else _E):
        _t, _p = _e["TypeInfo"], _e["Position"]
        _zs = [_p["Z"] + f_["Height"] for f_ in _e["Floors"]]
        _z0, _z1 = min(_zs) - _t["Below"], max(_zs) + _t["Above"]
        if _z1 < C_F - 0.5 or _z0 > C_F + 7.0:
            continue
        _yw = float(_e["Yaw"])
        _c, _s = _m373.cos(_m373.radians(_yw)), _m373.sin(_m373.radians(_yw))
        _mx, _my = (_t["Min"]["X"] + _t["Max"]["X"]) / 2.0, (_t["Min"]["Y"] + _t["Max"]["Y"]) / 2.0
        _cobst373.append(_L373.Box(_e["Name"] + " shaft", (_p["X"] + _mx * _c - _my * _s, _p["Y"] + _mx * _s + _my * _c,
                                                            (_z0 + _z1) / 2.0), _yw,
                                   ((_t["Max"]["X"] - _t["Min"]["X"]) / 2.0 + 0.5, (_t["Max"]["Y"] - _t["Min"]["Y"]) / 2.0 + 0.5,
                                    (_z1 - _z0) / 2.0)))
        _wy = _t["Min"]["Y"] - 1.75
        _cobst373.append(_L373.Box(_e["Name"] + " way out", (_p["X"] - _wy * _s, _p["Y"] + _wy * _c, C_F + 1.5), _yw,
                                   (1.7, 1.75, 1.5)))
_saved373 = CASINO_P.folder_id
_fdC373 = CASINO_P.folder("CP Galleria Casino - infinity falls (r37.3)", "#4FC3F7")
_falls373, _hitC373 = [], []
_pS373 = p
p = CASINO_P                                       # _sound23 writes to the global p (and its project's sources)
for _k, _th in enumerate(FALLS_TH):
    _yaw = _th - 90.0                               # the model's +y (its face) into the room
    _cx, _cy, _ = _fw373(_th, 0.0, (_FA.B_BACK + _FA.B_FRONT) / 2.0)
    _fb = _L373.Box("fall %d" % (_k + 1), (_cx, _cy, C_F + 1.6), _yaw,
                    (_FA.BW / 2.0 + 0.35, (_FA.B_FRONT - _FA.B_BACK) / 2.0 + 0.35, 1.5))
    _hitC373 += [(_th, b_.name) for b_ in _cobst373 if _L373.boxes_touch(_fb, b_, 0.0)]
    for _onm, _oprj in (("casino", CASINO_P), ("main", _MAIN_P), ("ncart", globals().get("NCART_P")),
                        ("theater", globals().get("THEATER_P")), ("skyport", SKYPORT_P)):
        if _oprj is None:
            continue
        for o_ in list(_oprj.added.values()) + list(_oprj.elements.values()):
            x_, y_, z_ = _pos373(o_)
            if _fb.contains2d(x_, y_) and C_F - 0.5 < z_ < C_F + _FA.FH + 0.5:
                _hitC373.append((_th, _onm, o_.get("Name")))
    _nm = "infinity fall %d" % (_k + 1)
    CASINO_P.mesh(FALL_MESH, _fw373(_th, 0.0, 0.0), yaw=_yaw, name=_nm, folder=_fdC373)
    # the game's sheet: its lip (local +x) on the monolith's gold lip, the water falling toward local -x (the room)
    CASINO_P.mesh(FALL_SHEET, _fw373(_th, 0.0, 0.159 * FALL_SX + 0.03, _FA.FH + 0.01), yaw=_yaw - 90.0,
                  scale=(FALL_SX, FALL_SY, FALL_SZ), app="waterfall", name=_nm + " water", folder=_fdC373)
    _land = 0.159 * FALL_SX + 0.03 + 0.499 * FALL_SX             # where the sheet meets the basin's water
    CASINO_P.mesh(FALL_SPLASH, _fw373(_th, 0.0, _land + 0.274 * 0.3, _FA.WATER_Z + 0.006), yaw=_yaw - 90.0,
                  scale=(0.3, _FA.WATER_W / 3.416, 1.0), app="waterfall_splash_wave", name=_nm + " splash", folder=_fdC373)
    for _sx in (-1.2, 1.2):
        CASINO_P.light(_fw373(_th, _sx, 0.32, _FA.WATER_Z - 0.03), 900, 8.0, temp=6500, spot=True, yaw=_yaw + 180.0,
                       pitch=78.0, inner=14, outer=38, name=_nm + " uplight", folder=_fdC373)
    CASINO_P.light(_fw373(_th, 0.0, 0.62, 0.65), 240, 4.0, color=(0.25, 0.85, 1.0), name=_nm + " glow", folder=_fdC373)
    _sound23("amb_g_fx_water_deco_waterfall_02_slurry_bright_close", _fw373(_th, 0.0, 0.6, 1.6), _nm + " sound")
    # collision: the monolith, and the basin up to 1 m (nobody walks into the water) -- the basin's front (from the
    # monolith's face out) and its two ends beside the monolith, none of them overlapping the monolith's box
    CASINO_P.box(_fw373(_th, 0.0, -_FA.FT / 2.0, _FA.FH / 2.0), (_FA.FW, _FA.FT, _FA.FH), yaw=_yaw, name=_nm + " collision",
                 folder=_fdC373)
    CASINO_P.box(_fw373(_th, 0.0, _FA.B_FRONT / 2.0, 0.5), (_FA.BW, _FA.B_FRONT, 1.0), yaw=_yaw,
                 name=_nm + " basin collision", folder=_fdC373)
    for _sx in (-1, 1):
        CASINO_P.box(_fw373(_th, _sx * (_FA.FW + _FA.BW) / 4.0, _FA.B_BACK / 2.0, 0.5),
                     ((_FA.BW - _FA.FW) / 2.0, -_FA.B_BACK, 1.0), yaw=_yaw, name=_nm + " basin end collision",
                     folder=_fdC373)
    _falls373.append({"n": _k + 1, "th": _th, "x": round(_cx, 3), "y": round(_cy, 3), "yaw": round(_yaw, 3)})
p = _pS373
CASINO_P.folder_id = _saved373
assert not _hitC373, ("an infinity fall stands in something", _hitC373[:8])
# none closer than 7 m to the next (their basins and sounds apart)
for _a, _b in zip(_falls373, _falls373[1:]):
    assert _m373.hypot(_a["x"] - _b["x"], _a["y"] - _b["y"]) > 7.0, (_a, _b)
R373_LAYOUT["falls"] = {"r": FALL_R, "falls": _falls373, "sheet": FALL_SHEET, "scale": [FALL_SX, FALL_SY, round(FALL_SZ, 4)],
                        "mesh": FALL_MESH}
_log373("C. %d infinity falls along the Galleria Casino's glass (r %.1f): the monolith, the game's sheet and splash, two "
        "uplights, a glow, the waterfall's sound, collision" % (len(_falls373), FALL_R))

# ======================================================================================== D. the CCTV walls' pictures
# The owner (2026-12-02): "make the cctv screens render the cameras screen ... make sure it is mounted/anchored right when
# moving it isnt moving at all". Each of the twelve CCTV screens (the dome's monitoring office CCTV 1..6, the maintenance
# security office CCTV 7..12) gets its picture of the cameras in its own material (models/m_cctv.py: stills of each camera's
# view taken in Studio at its lens): a flat picture the screen's size 6 mm in front of its face, part of the world -- fixed to
# the wall however the camera moves. The live feeds (server/cctv.lua) lie 20 mm out, over it, on a game that draws them.
_fd373d = _MAIN_P.folder("CP CCTV - the walls' pictures (r37.3)", "#5B6B7C")
_cctv373 = []
for _s in sorted(R28B_LAYOUT["cctv"]["screens"], key=lambda s_: s_["n"]):
    _key = "cp_cctv_feed_%02d" % _s["n"]
    _yaw = _m373.degrees(_m373.atan2(-_s["nx"], _s["ny"]))
    _pos = (_s["x"] + _s["nx"] * 0.006, _s["y"] + _s["ny"] * 0.006, _s["z"])
    _MAIN_P.mesh(custom29(_key), _pos, yaw=_yaw, name="cctv %d picture" % _s["n"], folder=_fd373d)
    _cctv373.append({"n": _s["n"], "wall": _s.get("wall", "dome"), "mesh": _key})
assert len(_cctv373) == 12, len(_cctv373)
R373_LAYOUT["cctv_pictures"] = _cctv373
_log373("D. the CCTV walls' pictures: %d screens (%s)" % (len(_cctv373), ", ".join("%d %s" % (c_["n"], c_["wall"]) for c_ in _cctv373)))

# ======================================================================================== E. the lifts' doorways
# The owner (2026-12-02, after r37.2): "still collison on right hand side of elevator entrance when walking in on all of
# them". Nothing of the palace's stands in a landing door's opening (r37.2's walkways; measured again here). What does is
# NCWE's own shaft: an elevator with "Shaft" gets invisible shaft walls (collision only), their door openings cut by the
# lift type's DoorCenter / DoorWidth -- and the megabuilding lift's DoorCenter is -1.32 m while the landing door NCWE puts
# stands at +0.016 (r20 found the same for the frames): its invisible front wall covers the right-hand 1.3 m of every
# Grand, North, West and north spoke lift door as you walk in; the common lift's opening is 5.8 cm off its door. Every
# shaft of the palace has its own walls with collision (build7.py, build12.py, build28c.py, build36_*.py, build30_theater:
# front, sides, back, cut round the real door), so NCWE's go: "Shaft" false on every elevator. And a collision box that
# reaches into a door's opening (the door's width and 10 cm each side, 1.6 m out to 0.3 m in) is cut back to 10 cm clear
# of it (the Grand Lift's portal column in the West Lift's doorway at every West Lift stop).
_L373e = []
for _nm, _prj in (("main", _MAIN_P), ("ncart", globals().get("NCART_P")), ("theater", globals().get("THEATER_P")),
                  ("casino", CASINO_P), ("skyport", SKYPORT_P)):
    if _prj is None:
        continue
    _E = _prj.d["Changes"].get("Elevators") or {}
    for _e in (_E.values() if isinstance(_E, dict) else _E):
        _was = _e.get("Shaft")
        _e["Shaft"] = False
        _L373e.append((_nm, _e["Name"], _was))
assert len(_L373e) >= 35, len(_L373e)
_CLEAR373 = 0.10
_trim373, _drop373 = [], []
for _nm, _prj in (("main", _MAIN_P), ("ncart", globals().get("NCART_P")), ("theater", globals().get("THEATER_P")),
                  ("casino", CASINO_P), ("skyport", SKYPORT_P), ("lights", globals().get("LIGHTS_P"))):
    if _prj is None:
        continue
    _boxes = []
    for _cid, _c in _prj.collisions.items():
        if _c.get("Shapes") and len(_c["Shapes"]) == 1:
            _b = _L373.box_of(_c, _nm)
            if _b is not None and not _L373.NOT_OBSTACLE_RE.search(_b.name):
                _boxes.append((_cid, _b))
    for _onm, _oprj in (("main", _MAIN_P), ("ncart", globals().get("NCART_P")), ("theater", globals().get("THEATER_P")),
                        ("casino", CASINO_P), ("skyport", SKYPORT_P)):
        if _oprj is None:
            continue
        _E = _oprj.d["Changes"].get("Elevators") or {}
        for _e in (_E.values() if isinstance(_E, dict) else _E):
            _Li = lift_info(_e)
            _n = lw({"x": 0.0, "y": 0.0, "yaw": _Li["yaw"]}, 0.0, -1.0)            # out of the door
            _t = (-_n[1], _n[0])
            _d = lw(_Li, _Li["door_c"], _Li["door_face_y"])
            _hw = _Li["door_w"] / 2.0
            for _zs in _Li["stops"]:
                _op = _L373.Box("door", (_d[0] + _n[0] * 0.65, _d[1] + _n[1] * 0.65, _zs + 1.25),
                                _m373.degrees(_m373.atan2(_t[1], _t[0])), (_hw + _CLEAR373 - 0.001, 0.95, 1.15))
                for _cid, _b0 in _boxes:
                    if _cid not in _prj.collisions or not _L373.boxes_touch(_op, _b0, 0.0):
                        continue
                    _b = _L373.box_of(_prj.collisions[_cid], _nm)          # as it stands now (an earlier stop may have cut it)
                    if not _L373.boxes_touch(_op, _b, 0.0):
                        continue
                    # the box's axis along the door's tangent (an upright box turned with the lift, or at 90)
                    _ax = None
                    for _k, _e2 in ((0, _b.ex), (1, _b.ey)):
                        if abs(abs(_e2[0] * _t[0] + _e2[1] * _t[1]) - 1.0) < 1e-3:
                            _ax = _k
                    _u = (_b.cx - _d[0]) * _t[0] + (_b.cy - _d[1]) * _t[1]
                    if _ax is None or abs(_u) < 1e-6:
                        raise AssertionError(("a box in a lift's doorway that cannot be cut back", _Li["name"], _zs, _b.name))
                    _h = _b.hx if _ax == 0 else _b.hy
                    _lo, _hi = _u - _h, _u + _h
                    if _u > 0:
                        _lo = max(_lo, _hw + _CLEAR373)
                    else:
                        _hi = min(_hi, -_hw - _CLEAR373)
                    _c = _prj.collisions[_cid]
                    if _hi - _lo < 0.02:
                        _prj.delete(_cid)
                        _drop373.append((_Li["name"], round(_zs, 2), _b.name))
                        continue
                    _um = (_lo + _hi) / 2.0
                    _p = _c["Transform"]["Position"]
                    _p["X"] = round(_p["X"] + _t[0] * (_um - _u), 4)
                    _p["Y"] = round(_p["Y"] + _t[1] * (_um - _u), 4)
                    _he = _c["Shapes"][0]["HalfExtents"]
                    _he["X" if _ax == 0 else "Y"] = round((_hi - _lo) / 2.0, 4)
                    _c["Shapes"][0]["Size"] = dict(_he)
                    _trim373.append((_Li["name"], round(_zs, 2), _b.name, round(_h - (_hi - _lo) / 2.0, 3)))
R373_LAYOUT["lifts"] = {"shaft_off": len(_L373e), "trimmed": _trim373, "dropped": _drop373, "clear": _CLEAR373}
_log373("E. lifts: NCWE's invisible shafts off on %d elevators (their DoorCenter-cut fronts covered the megabuilding lifts' "
        "doors' right side); %d collision box(es) cut back out of a doorway (%s), %d gone" % (
            len(_L373e), len(_trim373), "; ".join("%s @%.0f %s -%.2f" % t_ for t_ in _trim373[:6]), len(_drop373)))

# ======================================================================================== F. the arrival checkpoints
# The owner: "make a better frame around the glass for all 3 arrival dock entrance/exits with the scanners rn it looks
# rushed also i dont see the red scanner lines between each walk way row" (Arasaka Tower's lobby). r28's checkpoint sides
# were the game's glass wall module stretched to 7.4 x 3.6 m (its frame squashed with it): each is a framed partition now
# (models/m_checkpoint.py: five panes, steel mullions, a graphite base, a head rail with a cyan line, end posts) on the
# same line as its collision. Each scanner gate's walk-through gets its red light curtain (seven lines post to post, a red
# edge up each post, a faint red sheet: lit, in the model). Every one of the three docks the same.
_fdF373 = SKYPORT_P.folder("CP Sky Port - checkpoints framed, scanner curtains (r37.3)", "#E04848")
_gl373 = [(oid_, o_) for oid_, o_ in SKYPORT_P.added.items() if (o_.get("Name") or "").startswith("checkpoint glass")]
_glc373 = [c_ for c_ in SKYPORT_P.collisions.values() if (c_.get("Name") or "").startswith("checkpoint glass collision")]
assert len(_gl373) == 6 and len(_glc373) == 6, (len(_gl373), len(_glc373))
for oid_, _o in _gl373:
    SKYPORT_P.delete(oid_)
_GLASS_M373 = custom29("cp_cp_glass")
for _c in _glc373:
    _b = _L373.box_of(_c, "skyport")
    assert abs(_b.hx - 3.7) < 0.05, _b.hx                      # cp_cp_glass is 7.4 m: the collision's length
    _x0, _y0 = _b.cx - _b.ex[0] * _b.hx, _b.cy - _b.ex[1] * _b.hx
    SKYPORT_P.mesh(_GLASS_M373, (_x0, _y0, _b.cz - _b.hz), yaw=_b.yaw, name="checkpoint glass side (r37.3)", folder=_fdF373)
_gates373 = [o_ for o_ in SKYPORT_P.added.values() if (o_.get("Name") or "").startswith("checkpoint scanner gate")
             and "top" not in (o_.get("Name") or "")]
assert len(_gates373) == 9, len(_gates373)
_CURT373 = custom29("cp_scan_curtain")
_scan373 = []
for _o in sorted(_gates373, key=lambda o_: (round(o_["Transform"]["Position"]["X"], 2), round(o_["Transform"]["Position"]["Y"], 2))):
    _x, _y, _z = _pos373(_o)
    _q = _o["Transform"]["Rotation"]
    _yw = _L373.yaw_of((_q["X"], _q["Y"], _q["Z"], _q["W"]))
    SKYPORT_P.mesh(_CURT373, (_x, _y, _z), yaw=_yw, name="checkpoint scanner curtain", folder=_fdF373)
    _scan373.append({"x": round(_x, 3), "y": round(_y, 3), "z": round(_z, 3), "yaw": round(_yw, 3)})
R373_LAYOUT["scanners"] = {"gates": _scan373, "z0": 0.22, "z1": 2.30}
_log373("F. checkpoints: %d glass sides framed (cp_cp_glass), %d scanner curtains" % (len(_glc373), len(_scan373)))

# ======================================================================================== G. the map under the tree
# The owner: "remove the map that is under the christmas tree it is overlapping props". The Sky Deck's first map board
# (build29_maps.py: "map T1 1", 24 m east of the axis) stands in the Christmas tree's dais: it goes (board, letters, map,
# light, collision); the deck keeps its other board (T1 2, by the north-west docks).
_mapdel373 = 0
for _nm, _prj in (("main", _MAIN_P), ("ncart", globals().get("NCART_P")), ("skyport", SKYPORT_P), ("lights", globals().get("LIGHTS_P"))):
    if _prj is None:
        continue
    for _t in (_prj.added, _prj.elements, _prj.collisions):
        for _oid in [k_ for k_, o_ in _t.items() if (o_.get("Name") or "").startswith("map T1 1 ")]:
            _prj.delete(_oid)
            _mapdel373 += 1
_brd373 = R29_LAYOUT["maps"]["boards"]
_gone373 = [b_ for b_ in _brd373 if b_.get("where") == "the Sky Deck" and _m373.hypot(b_["x"] - CX, b_["y"] - CY) > 20.0 and
            abs(_m373.degrees(_m373.atan2(b_["y"] - CY, b_["x"] - CX))) < 30.0]
assert len(_gone373) == 1 and _mapdel373 >= 10, (_gone373, _mapdel373)
R29_LAYOUT["maps"]["boards"] = [b_ for b_ in _brd373 if b_ is not _gone373[0]]
_log373("G. the Sky Deck's map board under the Christmas tree gone (%d objects; board %s)" % (_mapdel373, _gone373[0]["id"]))

# ======================================================================================== H. the Food Hall's venues
# The owner: "make a real food vendor script and menu ui system for palace staff to stock up each vendor and allow clients
# to purchase any food there add them at the food venue booths also add tvs to the food venu booth mounted to the roof with
# stools for people to sit at". The six venues along the Food Hall's outer wall (build6.py: the sushi, tacos and noodles
# kiosks, the ramen, steakhouse and cafe counters) are vendors now (server/food.lua, client/food.lua, web/food.html):
# each one's order point -- in front of its stools, facing its counter -- goes to the layout with its stools (to sit at:
# server/seats.lua, the "barsit" posture) and its televisions. The televisions are the game's own (tv_1.ent, the TV
# poles' set: real channels), hung from the hall's ceiling on drop rods (models/m_food.py) over each counter facing the
# stools -- two over each long counter, one over each kiosk.
FOOD373 = [("sushi", "Sushi", "kiosk"), ("ramen", "Ramen Bar", "counter"), ("tacos", "Tacos", "kiosk"),
           ("steakhouse", "Steakhouse", "counter"), ("noodles", "Noodles", "kiosk"), ("cafe", "Cafe", "counter")]
_fdH373 = _MAIN_P.folder("CP L8 Food Hall - venues' televisions (r37.3)", "#F0A040")
_ceil373 = [_pos373(o_) for o_ in _MAIN_P.added.values() if o_.get("Name") == "food hall ceiling"]
assert _ceil373, "no food hall ceiling"
_venues373, _stools373, _tvs373 = [], [], 0
_TV373 = "base\\gameplay\\devices\\home_appliances\\tv_sets\\tv_1.ent"
for _vid, _vname, _kind in FOOD373:
    _st = [o_ for o_ in _MAIN_P.added.values() if o_.get("Name") == _vid + " stool"]
    assert len(_st) == (14 if _kind == "counter" else 3), (_vid, len(_st))
    _pol = []
    for _o in _st:
        _x, _y, _z = _pos373(_o)
        _pol.append((_m373.degrees(_m373.atan2(_y - CY, _x - CX)), _m373.hypot(_x - CX, _y - CY), _x, _y, _z))
    _thm = sum(t_[0] for t_ in _pol) / len(_pol)
    _rs = sum(t_[1] for t_ in _pol) / len(_pol)
    _fl = _pol[0][4]
    _ux, _uy = _m373.cos(_m373.radians(_thm)), _m373.sin(_m373.radians(_thm))
    _head = (_thm - 90.0) % 360.0                                   # facing out (+r): the counter, the kitchen
    _ox, _oy = CX + (_rs - 0.85) * _ux, CY + (_rs - 0.85) * _uy       # the order point: behind the stools
    for t_ in sorted(_pol):
        _stools373.append([round(t_[2], 3), round(t_[3], 3), round(t_[4], 3), round(_head, 1), _vid])
    # the televisions, hung from the ceiling (their screens on local -x): a counter's two over the counter's back, between
    # it and the kitchen, facing the stools; a kiosk's one past the end of its stool row (the kiosk_medium_b in front of
    # which they stand fills the 4.4 m behind them, 4.24 m high), 4.4 m from the middle stool, facing along the row
    if _kind == "counter":
        _tvp = [(_th, _rs + 2.4, _th % 360.0, 2.95) for _th in (_thm - 0.35, _thm + 0.35)]
    else:
        _th = _thm + _m373.degrees(4.4 / _rs)
        _tvp = [(_th, _rs, (_th + 90.0) % 360.0, 2.85)]
    _ths = _tvp
    for _th, _tv_r, _yaw, _dz in _tvp:
        _tx, _ty = CX + _tv_r * _m373.cos(_m373.radians(_th)), CY + _tv_r * _m373.sin(_m373.radians(_th))
        _tz = _fl + _dz
        _MAIN_P.entity(_TV373, (_tx, _ty, _tz), yaw=_yaw, app="tv_television_entropy_16x9", name="%s tv" % _vid, folder=_fdH373)
        _bx, _by = _tx + (-0.037) * _m373.cos(_m373.radians(_yaw)), _ty + (-0.037) * _m373.sin(_m373.radians(_yaw))
        _top = _tz + 0.85
        _cz = min((c_[2] for c_ in _ceil373 if _m373.hypot(c_[0] - _bx, c_[1] - _by) < 9.0), default=None)   # (a panel: 6 m, its pivot a corner)
        assert _cz is not None, ("no ceiling over the %s tv" % _vid)
        _cz -= 0.061                                                    # the ceiling panel's face
        _MAIN_P.mesh(custom29("cp_tv_bracket"), (_bx, _by, _top + 0.145), yaw=_yaw + 90.0, name="%s tv bracket" % _vid,
                     folder=_fdH373)
        _MAIN_P.mesh(custom29("cp_tv_rod"), (_bx, _by, _top + 0.145), yaw=0.0, scale=(1.0, 1.0, round(_cz - _top - 0.145, 4)),
                     name="%s tv drop rod" % _vid, folder=_fdH373)
        _MAIN_P.mesh(custom29("cp_tv_flange"), (_bx, _by, _cz), yaw=0.0, name="%s tv ceiling flange" % _vid, folder=_fdH373)
        _tvs373 += 1
    _venues373.append({"id": _vid, "name": _vname, "kind": _kind, "x": round(_ox, 3), "y": round(_oy, 3), "z": round(_fl, 3),
                       "heading": round(_head, 1), "stools": len(_st), "tvs": len(_ths)})
# nothing solid where a television or its rod hangs (the kiosks' collision, 4.3 m high, in particular)
_tvhit373 = []
_hall373 = [b_ for b_ in _boxes373(_MAIN_P, "main") if _m373.hypot(b_.cx - _venues373[0]["x"], b_.cy - _venues373[0]["y"]) < 90.0]
for _o in _MAIN_P.elements.values():
    if not _re373.match(r"(%s) tv$" % "|".join(v_[0] for v_ in FOOD373), _o.get("Name") or ""):
        continue
    _x, _y, _z = _pos373(_o)
    for _dz in (0.1, 0.42, 0.8, 1.5, 3.0, 5.0, 7.0, 8.5):
        _tvhit373 += [(_o["Name"], _dz, b_.name) for b_ in _hall373 if b_.contains(_x, _y, _z + _dz) and
                      not _L373.NOT_OBSTACLE_RE.search(b_.name)]
assert not _tvhit373, ("a food hall television in something", _tvhit373[:6])
R373_LAYOUT["food"] = {"venues": _venues373, "stools": _stools373, "tv": _TV373}
_log373("H. the Food Hall's %d venues: order points, %d stools to sit at, %d televisions on drop rods" % (
    len(_venues373), len(_stools373), _tvs373))

# ======================================================================================== I. the benches to sit on
# The owner: "make sure they actually sit ... lastly add that to all the bench around the palace placed along the
# walkways". Every bench along the palace's walkways (the game's outdoor_bench_a and church_wooden_bench_a: 2 m long, the
# seat facing their local +y, their pivot on the floor) gives two places to sit (0.5 m either side of its middle, the
# floor under the seat) -- server/seats.lua seats a player there (the "seated" posture, the floor under the seat: never the
# seat's height, which made the opera's float), client/seats.lua shows the prompt.
_BENCH373 = ("outdoor_bench_a.mesh", "church_wooden_bench_a.mesh")
_benches373 = []
for _nm, _prj in (("main", _MAIN_P), ("casino", CASINO_P), ("skyport", SKYPORT_P), ("ncart", globals().get("NCART_P")),
                  ("lights", globals().get("LIGHTS_P")), ("theater", globals().get("THEATER_P"))):
    if _prj is None:
        continue
    for _o in _prj.added.values():
        _mp = (_o.get("Mesh") or {}).get("Path") or ""
        if not _mp.endswith(_BENCH373):
            continue
        _q = _o["Transform"]["Rotation"]
        _yw = _L373.yaw_of((_q["X"], _q["Y"], _q["Z"], _q["W"]))
        if _yw is None:
            continue
        _x, _y, _z = _pos373(_o)
        _benches373.append([round(_x, 3), round(_y, 3), round(_z, 3), round(_yw % 360.0, 1)])
_benches373.sort()
assert len(_benches373) >= 300, len(_benches373)
# a bench's collision (2 m x 0.6 m x 1.0..1.1 m, the whole bench: r16, r20, r28, r29) filled the place a sitter sits in --
# the body is pushed up out of it, as at the opera. It becomes its back (the backrest's 0.22 m, as high as it was) and its
# seat (the rest, 0.38 m high: under the seat, which is at 0.45 m)
_bcut373 = 0
for _nm, _prj in (("main", _MAIN_P), ("casino", CASINO_P), ("skyport", SKYPORT_P), ("ncart", globals().get("NCART_P")),
                  ("lights", globals().get("LIGHTS_P")), ("theater", globals().get("THEATER_P"))):
    if _prj is None:
        continue
    _bgrid = {}
    for _o in _prj.added.values():
        if ((_o.get("Mesh") or {}).get("Path") or "").endswith(_BENCH373):
            _x, _y, _z = _pos373(_o)
            _bgrid.setdefault((int(_x // 2), int(_y // 2)), []).append((_x, _y, _z))
    _bfd = None
    for _cid, _c in list(_prj.collisions.items()):
        _n = _c.get("Name") or ""
        if not _n.endswith("bench collision") or not _c.get("Shapes"):
            continue
        _p, _he = _c["Transform"]["Position"], _c["Shapes"][0]["HalfExtents"]
        if not (abs(_he["X"] - 1.0) < 0.01 and 0.29 <= _he["Y"] <= 0.34 and 0.49 <= _he["Z"] <= 0.56):
            continue
        _gx, _gy = int(_p["X"] // 2), int(_p["Y"] // 2)
        if not any(_m373.hypot(bx_ - _p["X"], by_ - _p["Y"]) < 0.15 and abs(_p["Z"] - _he["Z"] - bz_) < 0.05
                   for dx_ in (-1, 0, 1) for dy_ in (-1, 0, 1) for bx_, by_, bz_ in _bgrid.get((_gx + dx_, _gy + dy_), [])):
            continue
        _q = _c["Transform"]["Rotation"]
        _yw = _L373.yaw_of((_q.get("X", 0.0), _q.get("Y", 0.0), _q.get("Z", 0.0), _q.get("W", 1.0))) or 0.0
        _sn, _cs = _m373.sin(_m373.radians(_yw)), _m373.cos(_m373.radians(_yw))
        _hy, _z0, _h = _he["Y"], _p["Z"] - _he["Z"], 2.0 * _he["Z"]
        _bly, _sly = -_hy + 0.11, 0.11                                 # the back's middle, the seat's (local y: +y the seat's way)
        _x0, _y0 = _p["X"], _p["Y"]
        _p["X"], _p["Y"] = round(_x0 - _bly * _sn, 4), round(_y0 + _bly * _cs, 4)
        _he["Y"] = 0.11
        _c["Shapes"][0]["Size"] = dict(_he)
        if _bfd is None:
            _sv = _prj.folder_id
            _bfd = _prj.folder("CP benches' seats (r37.3)", "#B08850")
            _prj.folder_id = _sv
        _prj.box((_x0 - _sly * _sn, _y0 + _sly * _cs, _z0 + 0.19), (2.0, 2.0 * _hy - 0.22, 0.38), yaw=_yw,
                 name=_n[:-len(" collision")] + " seat collision", folder=_bfd)
        _bcut373 += 1
assert _bcut373 >= 100, _bcut373
# (r44: the places at the seat's front edge, where the game anchors its own sitters: data/r44_seats.json; 0.05 before)
R373_LAYOUT["benches"] = {"list": _benches373, "seats": [-0.55, 0.55], "depth": 0.297, "split": _bcut373}
_log373("I. %d benches (%d places to sit); %d benches' collision split into its back and its seat" % (
    len(_benches373), 2 * len(_benches373), _bcut373))

# ======================================================================================== J. VANTA//OS on the desks
# The owner: "add vanta os to the monitor screens on the desk and also in security desk" (Open2077/open77_vantaos: a
# desktop on a console, shared by everyone near it). The monitoring office's four operator desks and the maintenance
# security desk each get a console: their three monitors go, the console's screen (the game's 16:9 television, its panel
# the page: open77_vantaos's own props) stands in the middle of the desk, facing its chair (the monitors' way). The
# stations go to the layout (server/vantaos.lua places them through open77_vantaos's place export).
_vos373 = []
_mon373 = {}
for _oid, _o in list(_MAIN_P.added.items()):
    _n = _o.get("Name") or ""
    if _n in ("monitoring desk screen", "maintenance security desk screen"):
        _x, _y, _z = _pos373(_o)
        _q = _o["Transform"]["Rotation"]
        _yw = _L373.yaw_of((_q["X"], _q["Y"], _q["Z"], _q["W"]))
        _mon373.setdefault((_n, round(_yw, 1)), []).append((_x, _y, _z, _oid))
assert sum(len(v_) for v_ in _mon373.values()) == 15, {k_: len(v_) for k_, v_ in _mon373.items()}
for (_n, _yw), _ms in sorted(_mon373.items()):
    assert len(_ms) == 3, (_n, _yw, len(_ms))
    _mx = sum(m_[0] for m_ in _ms) / 3.0
    _my = sum(m_[1] for m_ in _ms) / 3.0
    _mz = _ms[0][2]
    _fx, _fy = -_m373.sin(_m373.radians(_yw)), _m373.cos(_m373.radians(_yw))
    for m_ in _ms:
        _MAIN_P.delete(m_[3])
    _floor = _mz - 0.208 - (0.81 if True else 0.0)                     # the monitor's foot on the desk, the desk 0.81 m
    _vos373.append({"id": "palace_%s_%d" % ("security" if _n.startswith("maintenance") else "monitoring", len(_vos373) + 1),
                    "x": round(_mx + _fx * 0.05, 3), "y": round(_my + _fy * 0.05, 3), "z": round(_floor, 3), "yaw": round(_yw % 360.0, 1),
                    "desk": round(_mz - 0.208 - _floor, 3), "where": "maintenance security desk" if _n.startswith("maintenance")
                    else "the monitoring office"})
assert len(_vos373) == 5, len(_vos373)
R373_LAYOUT["vantaos"] = {"stations": _vos373, "raise": 0.81}
_log373("J. VANTA//OS: %d consoles (%s), their %d desk monitors gone" % (len(_vos373), ", ".join(v_["id"] for v_ in _vos373), 15))

# ======================================================================================== K. no occluder in a walkway
# The owner: "lastly remove any occluders in any walking path i noticed some on elevator down to ncart station". A mesh's
# occluder (the game's default: the mesh's own) hides what is behind it; where it hides more than the mesh shows, what is
# behind vanishes as the player looks. No occluder now on: (1) every glass mesh of the game's (a pane hides nothing),
# (2) every mesh cut with NCWE's mesh edit (the cut piece kept the whole module's occluder), (3) every mesh within 9 m of a
# lift's landing door at any stop and every mesh in or round a lift's shaft (the cabins pass through them), every project.
# r36's step (build36_ncart_occl.py) still takes them off round the NCART stations and their entrances afterwards.
_NONE373 = {"Type": "None", "AutohideScale": 255}
_zones373 = []
for _onm, _oprj in (("main", _MAIN_P), ("ncart", globals().get("NCART_P")), ("theater", globals().get("THEATER_P")),
                    ("casino", CASINO_P), ("skyport", SKYPORT_P)):
    if _oprj is None:
        continue
    _E = _oprj.d["Changes"].get("Elevators") or {}
    for _e in (_E.values() if isinstance(_E, dict) else _E):
        _Li = lift_info(_e)
        _d = lw(_Li, _Li["door_c"], _Li["door_face_y"])
        _zs = _Li["stops"]
        _zones373.append(("shaft", _Li["x"], _Li["y"], max(abs(_Li["minx"]), abs(_Li["maxx"]), abs(_Li["miny"]), abs(_Li["maxy"])) + 1.5,
                          min(_zs) - _Li["below"], max(_zs) + _Li["above"]))
        for _z in _zs:
            _zones373.append(("door", _d[0], _d[1], 9.0, _z - 1.0, _z + 5.0))
_occ373 = {"glass": 0, "cut": 0, "lifts": 0, "already": 0}
for _nm, _prj in (("main", _MAIN_P), ("casino", CASINO_P), ("lights", globals().get("LIGHTS_P")), ("ncart", globals().get("NCART_P")),
                  ("skyport", SKYPORT_P), ("xmas", globals().get("XMAS_P")), ("theater", globals().get("THEATER_P"))):
    if _prj is None:
        continue
    for _o in _prj.added.values():
        if not isinstance(_o, dict) or "Mesh" not in _o:
            continue
        _mp = _o["Mesh"]["Path"]
        _why = None
        if "glass" in _mp.lower() and not _mp.startswith("ncwe\\"):
            _why = "glass"
        elif _o.get("MeshEdit"):
            _why = "cut"
        else:
            _x, _y, _z = _pos373(_o)
            for (_k, _zx, _zy, _zr, _z0, _z1) in _zones373:
                if _z0 <= _z <= _z1 and (_x - _zx) ** 2 + (_y - _zy) ** 2 <= _zr * _zr:
                    _why = "lifts"
                    break
        if _why is None:
            continue
        if _o.get("Occluder") == _NONE373:
            _occ373["already"] += 1
        else:
            _o["Occluder"] = dict(_NONE373)
            _occ373[_why] += 1
R373_LAYOUT["occluders"] = dict(_occ373, zones=len(_zones373))
_log373("K. occluders off: %d glass meshes, %d cut meshes, %d round the lifts' doors and shafts (%d zones); %d had none" % (
    _occ373["glass"], _occ373["cut"], _occ373["lifts"], len(_zones373), _occ373["already"]))

# ======================================================================================== the projects' records
# the world checks count the casino's and the Sky Port's projects against these (the falls, the map board, the studio's
# pillar, the checkpoints' glass and curtains)
CAS20["objects"] = {"meshes": len(CASINO_P.added), "elements": len(CASINO_P.elements), "collisions": len(CASINO_P.collisions),
                    "lights": CASINO_P.count["lights"]}
_c28 = R28_LAYOUT["counts"]["skyport"]
for _k in ("meshes", "elements", "collisions"):
    _c28[_k] += {"meshes": len(SKYPORT_P.added), "elements": len(SKYPORT_P.elements),
                 "collisions": len(SKYPORT_P.collisions)}[_k] - _sp0_373[_k]
R373_LAYOUT["counts"] = {"casino": dict(CAS20["objects"]),
                         "skyport": {"meshes": len(SKYPORT_P.added) - _sp0_373["meshes"],
                                     "elements": len(SKYPORT_P.elements) - _sp0_373["elements"],
                                     "collisions": len(SKYPORT_P.collisions) - _sp0_373["collisions"]}}
_log373("records: the casino's project %d meshes, %d elements, %d collision boxes, %d lights; the Sky Port's %+d meshes, "
        "%+d elements, %+d collision boxes" % tuple([CAS20["objects"][k_] for k_ in ("meshes", "elements", "collisions", "lights")]
                                                    + [R373_LAYOUT["counts"]["skyport"][k_]
                                                       for k_ in ("meshes", "elements", "collisions")]))
