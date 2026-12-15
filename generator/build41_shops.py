# build41_shops.py (r41; exec'd by build5.py after build374.py -- design frame): THE OWNER'S r41 LIST (2026-12-14).
#
#   "also add proper clothing rooms and clothing stores in free space in palace"
#       A. Two clothing stores, each a glass pavilion on a hall's open floor (models/m_boutique.py: the shell, its sign, the
#          racks, the display tables, the plinths, the cash desk, three fitting rooms, two mirrors), filled with the game's
#          clothes (hanging on the racks, folded on the tables) and its shop mannequins in the windows:
#            ATELIER CRYSTAL -- the Galleria (W2) at -98.2 deg: its back to the outer wall, its door on the walkway. The
#                               one painting the gallery hung on that stretch of wall goes (it would hang behind the store).
#            MAISON ORBITALE -- the Grand Hotel's lobby (U6) at 87.0 deg: free-standing in the lobby's open middle (the
#                               refreshment bar's side has the bar, this side had nothing), its door towards the lounge and
#                               the North walkway's door, clear of the way from that door to the North ring lift. The TV
#                               pole that stood behind it (it would show the store's back wall) goes.
#          Six lamps inside; solid: the walls, the glass, the roof, the cash desk, the tables, the plinths, the racks, the
#          fitting rooms' walls and benches, the mirrors (the door and the fitting rooms' curtains open).
#       B. The palace's clothing rooms -- where a guest changes clothes. Each is a "spot" in the layout (r41.clothing.spots,
#          design frame; gen_station_lua.py moves them to the world): the two stores' fitting rooms, the Resort & Spa's
#          changing room, the staff lockers, every penthouse's and staff residence's master wardrobe. server/clothing.lua
#          and client/clothing.lua give them Open77's wardrobe where a server runs it; a server that runs opx_infinity
#          opens its own fitting room at its own spots: deploy/opx/clothing_spots.lua (gen_station_lua.py) lists ours.
# The free space was found with the audit's scan of every object's box (14 x 8 m clear on the floor, 1.5 m round it); the
# build checks it again (no object of any project but the floor's, the walls' and the lights' within the footprint).
import math as _m41
import sys as _s41

_s41.path.insert(0, "models")
import m_boutique as _BQ41  # noqa: E402

_FIT41 = _BQ41.FIT
_LF41 = _BQ41.FLOOR                      # the store's floor over the hall's (5 cm)
_L41, _D41, _H41 = _BQ41.L, _BQ41.D, _BQ41.H
_FD41 = "CP Clothing stores (r41)"
SHOPS41 = [
    # the front line (y 0) at r_front, the back (y 8) at r_front + 8 ("in": the door towards the rings' axis) or - 8 ("out")
    {"id": "atelier", "name": "Atelier Crystal", "sign": "atelier", "th": -98.2, "r_front": 280.40, "facing": "in",
     "floor": D2_Z, "where": "the Galleria (W2)", "against_wall": True,
     "racks": ("female", "male", "female", "mixed"), "looks": ("chrome", "fancy_a", "fancy_a", "chrome", "default", "holo", "holo",
                                                              "default")},
    {"id": "maison", "name": "Maison Orbitale", "sign": "maison", "th": 87.0, "r_front": 421.5, "facing": "in",
     "floor": FU, "where": "the Grand Hotel's lobby (U6)", "against_wall": False,
     "racks": ("male", "female", "male", "mixed"), "looks": ("fancy_a", "chrome", "chrome", "fancy_a", "holo", "default", "default",
                                                            "holo")},
]
_CLO41 = "base\\environment\\decoration\\textiles\\clothes\\"
HANGING41 = {   # z of the hook's top over the pivot; (min x, max x) across the rail
    "male": [_CLO41 + "clothes_hanging_male\\clothes_hanging_male_a.mesh", _CLO41 + "clothes_hanging_male\\clothes_hanging_male_c.mesh"],
    "female": [_CLO41 + "clothes_hanging_female\\clothes_hanging_female_a.mesh",
               _CLO41 + "clothes_hanging_female\\clothes_hanging_female_d.mesh"],
}
HANGING41["mixed"] = [HANGING41["female"][0], HANGING41["male"][0], HANGING41["female"][1], HANGING41["male"][1]]
FOLDED41 = {    # the depth of the pile under its pivot (its box's min z, measured in NCWE Studio) and its height
    "a": (_CLO41 + "clothes_folded\\clothes_folded_a.mesh", 0.079, 0.121),
    "polo": (_CLO41 + "clothes_folded\\clothes_folded_polo.mesh", 0.036, 0.070),
    "pants": (_CLO41 + "clothes_folded\\clothes_folded_pants.mesh", 0.031, 0.063),
}
MANNEQUIN41 = "base\\environment\\decoration\\small_shops\\stands\\mannequin\\mannequin_a_full_a.mesh"   # faces +y, feet at z 0
RACK_SLOTS41 = [-0.76 + 0.19 * i_ for i_ in range(9)]           # garments along the rail (0.19 m apart, clear of the posts)
TABLE_TOP41 = [((-0.6, -0.2), "polo", 2, 3.0), ((-0.6, 0.2), "pants", 1, -4.0), ((0.0, -0.2), "a", 1, 2.0),
               ((0.0, 0.2), "polo", 1, -2.0), ((0.6, -0.2), "pants", 2, 4.0), ((0.6, 0.2), "a", 1, -3.0)]
TABLE_SHELF41 = [((-0.5, 0.0), "pants", 1, 0.0), ((0.0, 0.0), "a", 1, 3.0), ((0.5, 0.0), "polo", 1, -3.0)]
_SH_Z41 = 0.315                                                   # the tables' shelf (m_boutique.table)


def _frame41(s):
    """(at(lx, ly, lz) -> design point, the pavilion's yaw): x along its front (0 its middle), y from the front to the back."""
    t = _m41.radians(s["th"])
    o = (_m41.cos(t), _m41.sin(t))
    if s["facing"] == "in":
        ydir, xdir = o, (_m41.sin(t), -_m41.cos(t))
    else:
        ydir, xdir = (-o[0], -o[1]), (-_m41.sin(t), _m41.cos(t))
    fx, fy = P(s["th"], s["r_front"])
    yaw = _m41.degrees(_m41.atan2(xdir[1], xdir[0]))

    def at(lx, ly, lz=0.0):
        return (fx + lx * xdir[0] + ly * ydir[0], fy + lx * xdir[1] + ly * ydir[1], s["floor"] + lz)
    return at, yaw


def _rot41(lx, ly, deg):
    a_ = _m41.radians(deg)
    return lx * _m41.cos(a_) - ly * _m41.sin(a_), lx * _m41.sin(a_) + ly * _m41.cos(a_)


def _polar41(x, y):
    return _m41.degrees(_m41.atan2(y - CY, x - CX)), _m41.hypot(x - CX, y - CY)


def _r3(v):
    return [round(float(c), 3) for c in v]


# ---------------------------------------------------------------------------------------------- the free space, again
# (what may be there: the hall's floor and ceiling, the floor's light strips, the outer wall behind the Atelier and what is
# on it -- grilles, vents, speakers; lights and sounds are not things)
_FLOORISH41 = ("floor", "walkway light", "accent floor line", "ceiling", "outer wall", "palace speaker (wall)", "grille",
               "vent")
_hits41 = []
for _s in SHOPS41:
    _at, _yw = _frame41(_s)
    _c, _sn = _m41.cos(_m41.radians(_yw)), _m41.sin(_m41.radians(_yw))
    _ox, _oy, _ = _at(0.0, 0.0)
    for _pn, _prj in (("main", _MAIN_P), ("casino", CASINO_P), ("ncart", globals().get("NCART_P")),
                      ("theater", globals().get("THEATER_P")), ("skyport", SKYPORT_P), ("lights", globals().get("LIGHTS_P")),
                      ("xmas", globals().get("XMAS_P"))):
        if _prj is None:
            continue
        for _o in (list(_prj.added.values()) + [e_ for e_ in _prj.elements.values() if e_["Properties"].get("Kind") == 6] +
                   list(_prj.collisions.values())):
            _q = _o["Transform"]["Position"]
            if not (_s["floor"] - 0.3 <= _q["Z"] <= _s["floor"] + _H41 + 0.4):
                continue
            _dx, _dy = _q["X"] - _ox, _q["Y"] - _oy
            _lx, _ly = _dx * _c + _dy * _sn, -_dx * _sn + _dy * _c
            if abs(_lx) <= _L41 / 2.0 + 0.5 and -0.6 <= _ly <= _D41 + (0.9 if _s["against_wall"] else 0.6):
                _nm = (_o.get("Name") or "?").lower()
                if _s["against_wall"] and _nm.startswith("w2 galleria painting"):
                    continue                                    # taken down below
                if any(w_ in _nm for w_ in _FLOORISH41):
                    continue
                _hits41.append((_s["id"], _pn, _o.get("Name"), round(_lx, 2), round(_ly, 2)))
if _hits41:
    raise SystemExit("build41: a store's footprint is not free: %s" % _hits41[:12])

# ---------------------------------------------------------------------------------------------- A. the stores
_saved41 = CASINO_P.folder_id
_fd41 = CASINO_P.folder(_FD41, "#E0B050")
SHOPS41_REC = []
_count41 = {"meshes": 0, "garments": 0, "folded": 0, "mannequins": 0, "lights": 0, "collisions": 0, "paintings_down": 0}
_M41 = {k_: custom29("cp_boutique_" + k_) for k_ in ("shell", "rack", "table", "plinth", "counter", "cabin", "mirror")}


def _put41(path, at, x, y, z, yaw, name, app="default"):
    _count41["meshes"] += 1
    return CASINO_P.mesh(path, at(x, y, z), yaw=yaw, app=app, name=name, folder=_fd41)


def _box41(at, yw, x, y, z, sx, sy, sz, name, yaw_add=0.0):
    _count41["collisions"] += 1
    return CASINO_P.box(at(x, y, z), (sx, sy, sz), yaw=yw + yaw_add, name=name, folder=_fd41)


for _s in SHOPS41:
    _at, _yw = _frame41(_s)
    _nm = _s["name"]
    _put41(_M41["shell"], _at, 0.0, 0.0, 0.0, _yw, _nm + " pavilion")
    _sx, _sy, _sz = _FIT41["sign"]
    _put41(custom29("cp_boutique_sign_" + _s["sign"]), _at, _sx, _sy, _sz, _yw, _nm + " sign")
    # the mannequins on their plinths (the window's ones look out through the front, the ends' ones through the ends)
    for _k, (_x, _y, _fy) in enumerate(_FIT41["plinths"]):
        _put41(_M41["plinth"], _at, _x, _y, _LF41, _yw, _nm + " plinth")
        _put41(MANNEQUIN41, _at, _x, _y, _LF41 + _FIT41["plinth_z"], _yw + _fy, _nm + " mannequin",
               app=_s["looks"][_k % len(_s["looks"])])
        _count41["mannequins"] += 1
        _box41(_at, _yw, _x, _y, _LF41 + 1.0, 0.9, 0.9, 2.0, _nm + " plinth collision")
    # the clothes rails and what hangs on them: the garments turned with the rail (their thin side along it)
    for _k, (_x, _y, _ry) in enumerate(_FIT41["racks"]):
        _put41(_M41["rack"], _at, _x, _y, _LF41, _yw + _ry, _nm + " clothes rail")
        _kinds = HANGING41[_s["racks"][_k % len(_s["racks"])]]
        for _j, _u in enumerate(RACK_SLOTS41):
            _gx, _gy = _rot41(_u, 0.0, _ry)
            _put41(_kinds[(_j + _k) % len(_kinds)], _at, _x + _gx, _y + _gy, _LF41 + _FIT41["rail_z"] + 0.004, _yw + _ry,
                   _nm + " clothes on the rail")
            _count41["garments"] += 1
        _box41(_at, _yw, _x, _y, _LF41 + 0.875, 2.0, 0.66, 1.75, _nm + " clothes rail collision", yaw_add=_ry)
    # the display tables: folded clothes on the top (some in piles of two) and on the shelf under it
    for _k, (_x, _y, _ty) in enumerate(_FIT41["tables"]):
        _put41(_M41["table"], _at, _x, _y, _LF41, _yw + _ty, _nm + " display table")
        for _rows, _z0 in ((TABLE_TOP41, _FIT41["table_z"]), (TABLE_SHELF41, _SH_Z41)):
            for (_u, _v), _kind, _n, _tw in _rows:
                _path, _dep, _ht = FOLDED41[_kind]
                _gx, _gy = _rot41(_u, _v, _ty)
                for _q in range(_n):
                    _put41(_path, _at, _x + _gx, _y + _gy, _LF41 + _z0 + _dep + _q * _ht, _yw + _ty + _tw + 7.0 * _q * (-1) ** _k,
                           _nm + " folded clothes")
                    _count41["folded"] += 1
        _box41(_at, _yw, _x, _y, _LF41 + 0.4, 1.8, 0.9, 0.8, _nm + " display table collision", yaw_add=_ty)
    # the cash desk (the customer's side towards the door), the fitting rooms along the back wall, the mirrors
    _cx, _cy, _cr = _FIT41["counter"]
    _put41(_M41["counter"], _at, _cx, _cy, _LF41, _yw + _cr, _nm + " cash desk")
    _box41(_at, _yw, _cx, _cy, _LF41 + 0.525, 2.5, 0.8, 1.05, _nm + " cash desk collision", yaw_add=_cr)
    _walls41 = set()
    for _x, _y, _cr in _FIT41["cabins"]:
        _put41(_M41["cabin"], _at, _x, _y, _LF41, _yw + _cr, _nm + " fitting room")
        _walls41.update((round(_x - 0.75, 3), round(_x + 0.75, 3)))
        _box41(_at, _yw, _x, _y + 1.34, _LF41 + 0.235, 1.18, 0.38, 0.47, _nm + " fitting room bench collision")
    for _xw in sorted(_walls41):
        _box41(_at, _yw, _xw, 7.0, _LF41 + 1.215, 0.12, 1.6, 2.43, _nm + " fitting room wall collision")
    for _x, _y, _my in _FIT41["mirrors"]:
        _put41(_M41["mirror"], _at, _x, _y, _LF41, _yw + _my, _nm + " standing mirror")
        _mx, _myy = _rot41(0.0, 0.2, _my)
        _box41(_at, _yw, _x + _mx, _y + _myy, _LF41 + 1.0, 0.72, 0.5, 2.0, _nm + " standing mirror collision", yaw_add=_my)
    # the lamps (under the ceiling's troughs), warm
    for _x, _y in _FIT41["lights"]:
        CASINO_P.light(_at(_x, _y, _BQ41.CEIL - 0.12), 420, 5.0, temp=3200, name=_nm + " lamp", folder=_fd41)
        _count41["lights"] += 1
    # the shell solid, in boxes that only meet (none in another): the back wall; the ends between the front and the back;
    # the front either side of the door up to the lintel; over the door and the front's top up to the roof; the roof;
    # the floor's step inside the walls
    _hx, _dw, _t = _L41 / 2.0, _BQ41.DOOR_W / 2.0, 0.2
    _top, _dh, _fy = _H41 - 0.2, _BQ41.DOOR_H, 0.3
    _box41(_at, _yw, 0.0, _D41 - _t / 2.0, _top / 2.0, _L41, _t, _top, _nm + " back wall collision")
    if _s["against_wall"]:                              # the gap behind it to the hall's wall closed (nobody squeezes in)
        _box41(_at, _yw, 0.0, _D41 + 0.4, _top / 2.0, _L41 + 0.3, 0.8, _top, _nm + " gap to the wall collision")
    for _sg in (-1, 1):
        _box41(_at, _yw, _sg * (_hx - _t / 2.0), (_fy + _D41 - _t) / 2.0, _top / 2.0, _t, _D41 - _t - _fy, _top,
               _nm + " end collision")
        _box41(_at, _yw, _sg * (_dw + _hx - _t) / 2.0, _fy / 2.0, _dh / 2.0, _hx - _t - _dw, _fy, _dh, _nm + " front collision")
    _box41(_at, _yw, 0.0, _fy / 2.0, (_dh + _top) / 2.0, _L41, _fy, _top - _dh, _nm + " over the door collision")
    _box41(_at, _yw, 0.0, _D41 / 2.0, _H41 - 0.1, _L41 + 0.3, _D41 + 0.3, 0.2, _nm + " roof collision")
    _box41(_at, _yw, 0.0, (_fy + _D41 - _t) / 2.0, _LF41 / 2.0, _L41 - 2 * _t, _D41 - _t - _fy, _LF41, _nm + " floor collision")
    # what the layout keeps: the frame, the door, where the fitting rooms are used, the footprint's corners
    _fx, _fy = _FIT41["fitting"]
    SHOPS41_REC.append({"id": _s["id"], "name": _nm, "where": _s["where"], "th": _s["th"], "facing": _s["facing"],
                        "origin": _r3(_at(0.0, 0.0, 0.0)), "yaw": round(_yw, 4), "floor": round(_s["floor"] + _LF41, 3),
                        "door": _r3(_at(0.0, -0.8, 0.0)), "fitting": _r3(_at(_fx, _fy, _LF41)),
                        "counter": _r3(_at(_cx, _cy - 0.9, _LF41)),
                        "corners": [_r3(_at(_a, _b)[:2]) for _a, _b in ((-_hx, 0.0), (_hx, 0.0), (_hx, _D41), (-_hx, _D41))],
                        "size": [_L41, _D41, _H41], "cabins": len(_FIT41["cabins"])})
CASINO_P.folder_id = _saved41

# what had stood where a store's back now is: the gallery's painting on the stretch of outer wall the Atelier stands against
# (with its frame, and off the gallery's record); the TV pole behind the Maison (its screen would face the store's back)
TAKE_DOWN41 = {"atelier": (("W2 Galleria painting",), _D41 - 0.5, _D41 + 2.0),
               "maison": (("U6 tv pole",), _D41, _D41 + 7.0)}
_down41 = []
for _s in SHOPS41:
    _pre, _y0, _y1 = TAKE_DOWN41.get(_s["id"], ((), 0.0, 0.0))
    if not _pre:
        continue
    _at, _yw = _frame41(_s)
    _c, _sn = _m41.cos(_m41.radians(_yw)), _m41.sin(_m41.radians(_yw))
    _ox, _oy, _ = _at(0.0, 0.0)
    _gone41 = []
    for _pn, _prj in (("main", _MAIN_P), ("casino", CASINO_P), ("lights", globals().get("LIGHTS_P"))):
        if _prj is None:
            continue
        for _tbl in (_prj.added, _prj.collisions):
            for _oid, _o in list(_tbl.items()):
                if not (_o.get("Name") or "").startswith(_pre):
                    continue
                _q = _o["Transform"]["Position"]
                _dx, _dy = _q["X"] - _ox, _q["Y"] - _oy
                _lx, _ly = _dx * _c + _dy * _sn, -_dx * _sn + _dy * _c
                if abs(_lx) <= _L41 / 2.0 + 0.4 and _y0 <= _ly <= _y1 and abs(_q["Z"] - _s["floor"]) < 4.0:
                    _gone41.append((_q["X"], _q["Y"], _o.get("Name")))
                    _down41.append({"store": _s["id"], "project": _pn, "name": _o.get("Name"), "at": _r3((_q["X"], _q["Y"], _q["Z"]))})
                    _prj.delete(_oid)
                    if _o.get("Name") == "W2 Galleria painting":
                        _count41["paintings_down"] += 1
    _g16 = (R16_LAYOUT.get("decor") or {}).get("galleria") if isinstance(R16_LAYOUT.get("decor"), dict) else None
    if _g16 is None:
        _g16 = globals().get("GAL16")
    _pics = [(x_, y_) for x_, y_, n_ in _gone41 if n_ == "W2 Galleria painting"]
    if isinstance(_g16, dict) and _pics:
        _kept = [h_ for h_ in _g16.get("hung", []) if not any(_m41.hypot(h_[0] - gx_, h_[1] - gy_) < 0.3 for gx_, gy_ in _pics)]
        _g16["paintings"] = _g16.get("paintings", 0) - (len(_g16.get("hung", [])) - len(_kept))
        _g16["hung"] = _kept

# ---------------------------------------------------------------------------------------------- B. the clothing rooms (spots)
_spots41 = []


def _spot41(key, label, kind, x, y, z, where):
    _spots41.append({"key": key, "label": label, "kind": kind, "x": round(x, 3), "y": round(y, 3), "z": round(z, 3),
                     "where": where})


for _r in SHOPS41_REC:
    _spot41("cp_" + _r["id"], _r["name"], "store", _r["fitting"][0], _r["fitting"][1], _r["fitting"][2],
            _r["where"] + ": the fitting rooms")
_crx, _cry = P((CR0 + CR1) / 2.0, CR_R0 + 2.0)           # the Resort & Spa's changing room (build20): between the door and the benches
_spot41("cp_resort_changing", "Resort & Spa changing room", "changing", _crx, _cry, FU, "ring U: the Resort & Spa")
_stx, _sty = P(-25.5 + 0.5 * 1.2 * 9 * (180.0 / _m41.pi) / 436.0, 434.6)   # the staff lockers (build5_new), 1.5 m in front
_spot41("cp_staff_lockers", "Staff lockers", "staff", _stx, _sty, FU, "ring U: the staff corridor")
# every penthouse's and staff residence's master wardrobe: the pair against the suite's wall, the spot 1.2 m into the room
_ward41 = {}
for _o in _MAIN_P.added.values():
    _n = _o.get("Name") or ""
    if _n.endswith(" wardrobe") and (_n.startswith("PH") or _n.startswith("SR")):
        _q = _o["Transform"]["Position"]
        _ward41.setdefault(_n[:-len(" wardrobe")], []).append((_q["X"], _q["Y"], _q["Z"]))
_homes41 = 0
for _sid in sorted(_ward41):
    _ws = _ward41[_sid]
    _pair = None
    for _i in range(len(_ws)):
        for _j in range(_i + 1, len(_ws)):
            _ti, _ri = _polar41(_ws[_i][0], _ws[_i][1])
            _tj, _rj = _polar41(_ws[_j][0], _ws[_j][1])
            if abs(_ti - _tj) < 0.05 and 1.3 < abs(_ri - _rj) < 1.7 and abs(_ws[_i][2] - _ws[_j][2]) < 0.05:
                _pair = (_ws[_i], _ws[_j])
    if _pair is None:
        continue
    _mx = (_pair[0][0] + _pair[1][0]) / 2.0
    _my = (_pair[0][1] + _pair[1][1]) / 2.0
    _tm, _rm = _polar41(_mx, _my)
    _tg = tang(_tm)
    _spot41("cp_home_" + _sid.lower(), _sid + " wardrobe", "home", _mx + 1.2 * _tg[0], _my + 1.2 * _tg[1], _pair[0][2],
            ("penthouse " if _sid.startswith("PH") else "staff residence ") + _sid + ": the master suite")
    _homes41 += 1

_c41_before = dict(CAS20["objects"])
CAS20["objects"] = {"meshes": len(CASINO_P.added), "elements": len(CASINO_P.elements), "collisions": len(CASINO_P.collisions),
                    "lights": CASINO_P.count["lights"]}
R41_LAYOUT = {"clothing": {"casino_objects": {k_: CAS20["objects"][k_] - _c41_before.get(k_, 0) for k_ in CAS20["objects"]},
                           "stores": SHOPS41_REC, "spots": _spots41, "taken_down": _down41,
                           "fit": {k_: v_ for k_, v_ in _FIT41.items()}, "counts": dict(_count41)}}
print("build41: A. %d clothing stores (%s): %d meshes (%d garments on %d rails, %d folded, %d mannequins), %d lamps, %d "
      "collisions; taken down: %s" % (
          len(SHOPS41_REC), ", ".join("%s in %s" % (r_["name"], r_["where"]) for r_ in SHOPS41_REC), _count41["meshes"],
          _count41["garments"], len(_FIT41["racks"]) * len(SHOPS41_REC), _count41["folded"], _count41["mannequins"],
          _count41["lights"], _count41["collisions"], ", ".join("%s (%s)" % (d_["name"], d_["store"]) for d_ in _down41) or "nothing"))
print("build41: B. %d clothing spots: %s" % (len(_spots41), ", ".join(
    "%d %s" % (sum(1 for s_ in _spots41 if s_["kind"] == k_), k_) for k_ in ("store", "changing", "staff", "home"))))
