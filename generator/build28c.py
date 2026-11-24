# build28c (kit r28c; exec'd by build5.py after build28b.py, before the shift -- design frame): THE WEST LIFT, A THIRD
# LIFT IN THE MAIN CORE.
#
# The owner (2026-11-19, with the round Sky Deck and the CCTV): "... lets add 3rd elevator to the main elevator core".
#
# The core holds the Grand Lift (its doors south, onto the five south walkways and bridges, the Sky Deck and the dome)
# and the North Lift (doors north) side by side. The third shaft stands against the North Lift's back, west of the
# south walkways' end, its doors facing east onto them: the walkways are 8.4 m wide and end at the Grand Lift's doors,
# and their west glass gives way to the new shaft's front for 7 m. It serves the six public stops the Grand Lift
# serves -- the Palace Cinema and the Penthouses, the Casino Ring, the Galleria, the Resort Ring, the Sky Garden and the
# Sky Port's Sky Deck; the staff-only Maintenance level and the Head Admin Dome stay the Grand Lift's (and the dome the
# North Lift's), so the shaft stands on the lift column's plinth (3912.9, above the station mesh's stem and the column
# floor's tiles) and ends under the dome's floor.
#
# Measured before it was built (generator/survey: every object in or next to the footprint, in the four projects; rays
# in NCWE Studio down and across the footprint under the plinth):
#   - footprint x -15007.73..-15001.50, y -5009.24..-5002.22 (the megabuilding lift's own shaft, turned 90 degrees): its
#     south face 4 cm inside the rotunda's glass at the cinema level, its north face on the North Lift's back face;
#   - in the way, cut round the shaft or moved: the cinema deck's floor, underside and the rotunda's lid collision; on
#     the four walkways above it the last panel of the west glass, the glass collision, the end wall's first 0.4 m and the
#     trash can by the Grand Lift's door; on the Sky Deck its floor, filler, glass roof, roof collar and their collision;
#     a rotunda uplight and a plinth light strip inside the footprint go;
#   - left as they are: the rotunda's glass vault (the shaft rises through it near its foot, as a column through a glass
#     roof), the Sky Port, casino and accent-light projects (nothing of theirs inside the footprint).
# Built as build12, build16 and build20 build the Grand Lift's: the shaft with its doors and call-panel windows, the
# niches, roof, pit and glowing corners, the glass either side of the doors, the inside skin and its corners, the doors'
# surround, a portal with the lift's name (WEST LIFT, amber lights) and a sill between the shaft's front and the cabin
# at each stop. Everything new sits in the station's project (it is at 61.3 of NCWE Studio's 64 MiB; this adds ~1 MiB).
# Deterministic: no random choices (object IDs aside, as everywhere).
import copy as _c28c
import math as _m28c
import uuid as _u28c

R28C_LOG = []


def _log28c(msg):
    R28C_LOG.append(msg)
    print("build28c: " + msg)


def _r28c(v, n=4):
    v = round(float(v), n)
    return 0.0 if v == 0 else v


# =============================================================================================== 1. the elevator
WL_NAME, WL_KEY, WL_SECTOR = "West Lift", "west", "WL"
WL_X, WL_Y, WL_YAW = -15005.01, -5005.41, 90
WL_STOPS = [D1_Z, SPOKE_L_Z, D2_Z, SPOKE_U_Z, D3_Z, DECK_Z]
WL_START = 5                                      # parked at the Sky Deck, where the shuttles bring people in
WL_GLOW = AMBER
WL_MAT_DEPTH = 1.1                                # its landing mat stops 16 cm short of the Grand Lift's
_grand28c = next(e for e in p.d["Changes"]["Elevators"].values() if e["Name"] == "Grand Lift")
_names28c = {round(_grand28c["Position"]["Z"] + f["Height"], 3): f["Name"] for f in _grand28c["Floors"]}
assert all(round(z, 3) in _names28c for z in WL_STOPS), ("a West Lift stop the Grand Lift does not have", WL_STOPS)
assert len(p.d["Changes"]["Elevators"]) == 7, len(p.d["Changes"]["Elevators"])
p.folder("CP West Lift (r28c)", "#F2A33A")
_wl28c = _c28c.deepcopy(_grand28c)
_wl_id28c = "l:" + _u28c.uuid4().hex
_wl28c.update({"Id": _wl_id28c, "Name": WL_NAME, "Position": {"X": WL_X, "Y": WL_Y, "Z": D1_Z}, "Yaw": WL_YAW,
               "Floors": [{"Height": round(z - D1_Z, 3), "Name": _names28c[round(z, 3)], "Door": True} for z in WL_STOPS],
               "StartFloor": WL_START, "Speed": _grand28c["Speed"], "Appearance": "", "CabinAppearance": ""})
p.d["Changes"]["Elevators"][_wl_id28c] = _wl28c
p.outliner["Entries"][_wl_id28c] = {"Folder": p.folder_id, "Color": None, "Order": 0, "Label": None, "Hidden": False,
                                    "Locked": False, "IsEmpty": False}
WL = lift_info(_wl28c)
LIFTS[WL_NAME] = WL
assert [round(z, 3) for z in WL["stops"]] == [round(z, 3) for z in WL_STOPS], WL["stops"]

_c28, _n28, _s28 = shaft_box(WL)
_xs28, _ys28 = [q[0] for q in _c28.values()], [q[1] for q in _c28.values()]
FP28C = (min(_xs28), max(_xs28), min(_ys28), max(_ys28))
WL_Z0 = D1_Z - WL["below"]                        # 3912.9: the pit, on the plinth like the North Lift's
WL_Z1 = ADMIN_Z - 0.02                            # 4425.98: the shaft's walls' top, inside the dome floor's slab
WL_ROOF = ADMIN_Z - 0.07                          # 4425.93: its roof, under the dome floor's turned-over tiles (4425.96)
CAB28C = (WL["x"] - WL["maxy"], WL["x"] - WL["miny"], WL["y"] + WL["minx"], WL["y"] + WL["maxx"])   # yaw 90: lx -> +y, ly -> -x
_GLS28, _NLS28 = SHAFTS["Grand Lift"], SHAFTS["North Lift"]
assert abs(WL_YAW - 90) < 1e-9 and abs(_n28[0] - 1.0) < 1e-9, _n28                     # doors to +x
assert abs(FP28C[1] - (-15001.5)) < 0.005 and abs(FP28C[0] - (-15007.73)) < 0.005, FP28C
assert abs(FP28C[3] - _NLS28["y0"]) < 0.005, (FP28C, _NLS28["y0"])                      # against the North Lift's back
assert FP28C[1] < _GLS28["x0"] - 1.4, (FP28C, _GLS28)                                    # 1.49 m west of the Grand Lift's
assert FP28C[2] > -5009.28 + 0.03, FP28C                                                  # inside the rotunda's glass
assert CAB28C[0] > FP28C[0] + 0.4 and CAB28C[1] < FP28C[1] - 0.4 and CAB28C[2] > FP28C[2] + 0.4 and CAB28C[3] < FP28C[3] - 0.4
assert WL_Z0 > Z_CUT0 and WL_Z1 > DECK_Z + WL["above"], (WL_Z0, WL_Z1)
_log28c("%s: %d stops %s, base z %.1f, yaw %d, start %d (%s); shaft x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f; cabin x "
        "%.2f..%.2f y %.2f..%.2f" % (WL_NAME, len(WL["stops"]), [round(z, 1) for z in WL["stops"]], D1_Z, WL_YAW, WL_START,
                                     _wl28c["Floors"][WL_START]["Name"], FP28C[0], FP28C[1], FP28C[2], FP28C[3], WL_Z0, WL_Z1,
                                     CAB28C[0], CAB28C[1], CAB28C[2], CAB28C[3]))


# =============================================================================================== 2. out of its way
def _hits28c(mn, mx, r, eps=0.005):
    return mx[0] > r[0] + eps and mn[0] < r[1] - eps and mx[1] > r[2] + eps and mn[1] < r[3] - eps


def _mesh_box28c(o):
    pth = (o.get("Mesh") or {}).get("Path")
    assert pth in ASSET_BOUNDS16, ("no bounds for", o.get("Name"), pth)
    return box_world_aabb(o, *ASSET_BOUNDS16[pth], scale=obj_scale(o))


def _quat28c(o):
    q = o["Transform"]["Rotation"]
    return (0.0, 0.0, 0.0, 1.0) if q.get("IsIdentity") else (q["X"], q["Y"], q["Z"], q["W"])


def _resized28c(o, x0, x1, y0, y1):
    """A copy of mesh o (same model, look, name, turn and height) filling exactly x0..x1 x y0..y1 (world): any turn
    whose local axes lie along the world's."""
    pth = o["Mesh"]["Path"]
    mn, mx = ASSET_BOUNDS16[pth]
    qq, sc = _quat28c(o), list(obj_scale(o))
    for i, e in enumerate(((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))):
        v = _qrot16(qq, e)
        j = max(range(3), key=lambda k: abs(v[k]))
        assert abs(abs(v[j]) - 1.0) < 1e-5, ("a piece not square to the world", o.get("Name"), v)
        ext = mx[i] - mn[i]
        if j == 0:
            sc[i] = (x1 - x0) / ext
        elif j == 1:
            sc[i] = (y1 - y0) / ext
    tmp = {"Transform": {"Position": {"X": 0.0, "Y": 0.0, "Z": 0.0}, "Rotation": o["Transform"]["Rotation"]}}
    (bx, by, bz), _hi = box_world_aabb(tmp, mn, mx, scale=sc)
    (ox, oy, oz), _ohi = box_world_aabb(o, mn, mx, scale=obj_scale(o))
    nid = p.mesh(pth, (x0 - bx, y0 - by, oz - bz), scale=1.0, app=o["Mesh"].get("Appearance") or "default", name=o.get("Name"))
    n_ = p.added[nid]
    n_["Transform"]["Rotation"] = _c28c.deepcopy(o["Transform"]["Rotation"])
    n_["Transform"]["Scale"] = {"X": _r28c(sc[0], 6), "Y": _r28c(sc[1], 6), "Z": _r28c(sc[2], 6)}
    for k_ in ("Materials", "Occluder", "StreamingDistance"):
        if o.get(k_) is not None:
            n_[k_] = _c28c.deepcopy(o[k_])
    assert not o.get("MeshEdit"), ("a cut mesh", o.get("Name"))
    return nid


def _coll28c(c):
    assert len(c["Shapes"]) == 1, c.get("Name")
    (mn, mx), = coll_aabb(c)
    v = _qrot16(_quat28c(c), (1.0, 0.0, 0.0))
    assert abs(v[2]) < 1e-6 and (abs(v[0]) < 1e-5 or abs(v[1]) < 1e-5), ("a collision not square to the world", c.get("Name"))
    return mn, mx, c["Shapes"][0]


def _new_box28c(c, x0, x1, y0, y1, z0=None, z1=None):
    mn, mx, sh = _coll28c(c)
    return p.box_minmax((x0, y0, mn[2] if z0 is None else z0), (x1, y1, mx[2] if z1 is None else z1), name=c.get("Name"),
                        preset=sh.get("Preset", "World Static"), material=sh.get("Material", "concrete.physmat"))


CUT28C = {}           # name -> [objects cut, pieces put back]


def cut_round28c(names, z0, z1, hole, expect):
    """Every mesh and collision of these names whose box crosses `hole` (x0, x1, y0, y1) between z0 and z1: cut into the
    rectangles round it. expect: how many objects (meshes and collisions together) must be cut."""
    n_obj = n_put = 0
    for tbl, is_coll in ((p.added, False), (p.collisions, True)):
        for k, o in list(tbl.items()):
            nm = o.get("Name") or ""
            if nm not in names:
                continue
            mn, mx = _coll28c(o)[:2] if is_coll else _mesh_box28c(o)
            if mx[2] < z0 or mn[2] > z1 or not _hits28c(mn, mx, hole):
                continue
            rest = rect_minus(mn[0], mx[0], mn[1], mx[1], [hole])
            for (a0, a1, b0, b1) in rest:
                if a1 - a0 < 0.02 or b1 - b0 < 0.02:
                    continue
                if is_coll:
                    _new_box28c(o, a0, a1, b0, b1)
                else:
                    _resized28c(o, a0, a1, b0, b1)
                n_put += 1
            p.delete(k)
            n_obj += 1
            rec = CUT28C.setdefault(nm, [0, 0])
            rec[0] += 1
    for nm in names:
        CUT28C.setdefault(nm, [0, 0])
    assert n_obj == expect, ("cut round the West Lift: %s" % sorted(names), n_obj, expect)
    return n_obj, n_put


_hole28c = FP28C
# ---- the Palace Cinema level: the deck's floor, its underside, the rotunda's lid (the cabin rises through 3924..3925)
_a = cut_round28c({"lift deck floor", "lift deck floor collision", "lift deck underside"}, D1_Z - 0.5, D1_Z + 0.1, _hole28c, 9)
_b = cut_round28c({"rotunda lid collision"}, D1_Z + 6.0, D1_Z + 7.4, _hole28c, 2)
# ---- the Sky Deck: its floor and filler, the glass roof, its collar, their collision
_c = cut_round28c({"sky deck floor", "sky deck floor collision", "sky deck floor filler", "sky deck floor filler collision"},
                  DECK_Z - 1.1, DECK_Z + 0.1, _hole28c, 6)
_d = cut_round28c({"sky deck glass roof", "sky deck roof collar", "sky deck glass roof collision"}, DECK_Z + 6.5, DECK_Z + 8.2,
                  _hole28c, 7)
# ---- the five south walkways' and bridges' undersides reached 0.43 m past their west glass, into the shaft
_e = cut_round28c({nm_ + " underside" for nm_, F_, h_, y_ in SOUTH_WALKS}, D1_Z - 1.0, D3_Z + 0.1, _hole28c, 10)
_log28c("cut round the shaft: %s" % ", ".join("%s %d" % (k, v[0]) for k, v in sorted(CUT28C.items())))

REMOVED28C = []
for _k, _o in list(p.elements.items()):
    _pp = obj_pos(_o)
    if (_o.get("Name") or "") == "rotunda uplight" and FP28C[0] < _pp[0] < FP28C[1] and FP28C[2] < _pp[1] < FP28C[3]:
        REMOVED28C.append(("rotunda uplight", [_r28c(v, 3) for v in _pp]))
        p.delete(_k)
for _k, _o in list(p.added.items()):
    _pp = obj_pos(_o)
    if (_o.get("Name") or "") == "lift plinth light" and FP28C[0] < _pp[0] < FP28C[1] and FP28C[2] < _pp[1] < FP28C[3]:
        REMOVED28C.append(("lift plinth light", [_r28c(v, 3) for v in _pp]))
        p.delete(_k)
assert sorted(n for n, _q in REMOVED28C) == ["lift plinth light", "rotunda uplight"], REMOVED28C

# ---- the four walkways and bridges above the cinema's: west glass, its collision, the end wall, the trash can
WALKS28C = []
MOVED28C = []
for _nm, _F, _h, _yend in SOUTH_WALKS:
    _rec = {"walk": _nm, "z": _F}
    # the end wall: from the new shaft's front east to the Grand Lift's shaft (its first 0.4 m stood where the shaft is)
    _ew = [(k, o) for k, o in p.added.items() if o.get("Name") == _nm + " end wall"]
    _ewc = [(k, c) for k, c in p.collisions.items() if c.get("Name") == _nm + " end wall collision"]
    assert _ew and len(_ewc) == 1, (_nm, len(_ew), len(_ewc))
    for _k, _o in _ew + _ewc:
        _is_c = _k in p.collisions
        _mn, _mx = _coll28c(_o)[:2] if _is_c else _mesh_box28c(_o)
        assert abs(_mn[0] - (-15001.9)) < 0.01 and abs(_mx[0] - _GLS28["x0"]) < 0.01, (_nm, _mn, _mx)
        if _is_c:
            _new_box28c(_o, FP28C[1], _mx[0], _mn[1], _mx[1])
        else:
            _resized28c(_o, FP28C[1], _mx[0], _mn[1], _mx[1])
        p.delete(_k)
    _rec["end_wall"] = len(_ew) + len(_ewc)
    if abs(_F - D1_Z) < 1e-6:          # the cinema's bridge: its glass already ends at the rotunda's (y -5009.28)
        WALKS28C.append(_rec)
        continue
    # the west glass: the panel along the shaft goes; the one before it reaches 2 cm into the shaft's corner
    _gl = [(k, o) for k, o in p.added.items() if o.get("Name") == _nm + " glass"]
    _west = []
    for _k, _o in _gl:
        _mn, _mx = _mesh_box28c(_o)
        if _mx[0] < -15001.3 and _mn[0] > -15002.1 and _mn[2] < _F + 0.5:
            _west.append((_k, _o, _mn, _mx))
    _hit = [w for w in _west if w[3][1] > FP28C[2] + 0.005]
    assert len(_hit) == 1 and abs(_hit[0][3][1] - (-5002.35)) < 0.01, (_nm, [(w[2], w[3]) for w in _hit])
    _hk, _ho, _hmn, _hmx = _hit[0]
    _south = max((w for w in _west if w[3][1] <= _hmn[1] + 0.01), key=lambda w: w[3][1])
    _rec["glass_removed"] = [_r28c(_hmn[1], 3), _r28c(_hmx[1], 3)]
    if _south[3][1] < FP28C[2] + 0.02:
        _resized28c(_ho, _hmn[0], _hmx[0], _south[3][1], FP28C[2] + 0.02)
        _rec["glass_filler"] = [_r28c(_south[3][1], 3), _r28c(FP28C[2] + 0.02, 3)]
    p.delete(_hk)
    _gc = [(k, c) for k, c in p.collisions.items() if c.get("Name") == _nm + " glass collision"
           and _coll28c(c)[1][0] < -15001.3 and _coll28c(c)[0][0] > -15002.1]
    assert len(_gc) == 1, (_nm, len(_gc))
    _gk, _gcol = _gc[0]
    _gmn, _gmx, _gsh = _coll28c(_gcol)
    assert abs(_gmx[1] - (-5002.35)) < 0.01, (_nm, _gmx)
    _new_box28c(_gcol, _gmn[0], _gmx[0], _gmn[1], FP28C[2])
    p.delete(_gk)
    _rec["glass_collision"] = [_r28c(_gmn[1], 2), _r28c(FP28C[2], 3)]
    # the trash can by the Grand Lift's door stood in front of the new one: 1.2 m past the shaft's south face
    _tc = [(k, o) for k, o in p.added.items() if o.get("Name") == "trash can" and abs(obj_pos(o)[2] - _F) < 0.3
           and FP28C[1] < obj_pos(o)[0] < FP28C[1] + 1.2 and FP28C[2] < obj_pos(o)[1] < FP28C[3]]
    assert len(_tc) == 1, (_nm, len(_tc))
    _tk, _to = _tc[0]
    _from = obj_pos(_to)
    # (build20's move_any20 takes every box named after it within 0.6 m across, at any height: the four cans stand one
    # over the other, so only the box at this one's height comes along here)
    _dx, _dy = -15000.6 - _from[0], FP28C[2] - 1.2 - _from[1]
    _with = 0
    for _ck, _co in p.collisions.items():
        _cp = obj_pos(_co)
        if (_co.get("Name") or "") == "trash can collision" and _m28c.hypot(_cp[0] - _from[0], _cp[1] - _from[1]) <= 0.6 \
                and abs(_cp[2] - _from[2]) < 1.0:
            _co["Transform"]["Position"]["X"] = round(_cp[0] + _dx, 4)
            _co["Transform"]["Position"]["Y"] = round(_cp[1] + _dy, 4)
            _with += 1
    _to["Transform"]["Position"]["X"], _to["Transform"]["Position"]["Y"] = -15000.6, round(FP28C[2] - 1.2, 4)
    assert _with == 1, (_nm, _with)
    MOVED28C.append({"name": "trash can", "z": _F, "from": [_r28c(_from[0], 2), _r28c(_from[1], 2)],
                     "to": [-15000.6, _r28c(FP28C[2] - 1.2, 2)]})
    WALKS28C.append(_rec)
assert len(WALKS28C) == 5 and len(MOVED28C) == 4, (len(WALKS28C), len(MOVED28C))
_log28c("walkways: west glass ended at the shaft on %d, end walls cut back on %d, %d trash cans moved" % (
    sum(1 for r in WALKS28C if "glass_removed" in r), len(WALKS28C), len(MOVED28C)))

# =============================================================================================== 3. the shaft
_n0_28c = (len(p.added), len(p.elements), len(p.collisions))
_door_u28 = WL["door_c"] - (WL["minx"] - SHAFT_C - SHAFT_T)
shaft_face(_c28["fl"], _c28["fr"], WL_Z0, WL_Z1, _n28, [(_door_u28, WL["door_w"], WL["door_h"], WL["stops"])] +
           panel_windows(WL, _c28["fl"], _c28["fr"]), A["AR_WALL"], WL_NAME + " shaft front")
panel_niches(WL)
shaft_face(_c28["fr"], _c28["br"], WL_Z0, WL_Z1, _s28, [], A["AR_WALL"], WL_NAME + " shaft side")
shaft_face(_c28["bl"], _c28["fl"], WL_Z0, WL_Z1, (-_s28[0], -_s28[1]), [], A["AR_WALL"], WL_NAME + " shaft side")
shaft_face(_c28["br"], _c28["bl"], WL_Z0, WL_Z1, (-_n28[0], -_n28[1]), [], A["AR_WALL"], WL_NAME + " shaft back")
# (its walls reach 2 cm into the dome floor's turned-over tiles, 4425.96; its roof and ceiling stay under them)
cap(FP28C[0], FP28C[2], FP28C[1], FP28C[3], WL_ROOF, True, WL_NAME + " shaft roof")
cap(FP28C[0], FP28C[2], FP28C[1], FP28C[3], WL_ROOF - 0.02, False, WL_NAME + " shaft ceiling")
cap(FP28C[0], FP28C[2], FP28C[1], FP28C[3], WL_Z0, False, WL_NAME + " shaft underside")
cap(FP28C[0], FP28C[2], FP28C[1], FP28C[3], WL_Z0 + 0.02, True, WL_NAME + " shaft pit")
_faces28 = [(_c28["fl"], _c28["fr"], _n28), (_c28["fr"], _c28["br"], _s28), (_c28["br"], _c28["bl"], (-_n28[0], -_n28[1])),
            (_c28["bl"], _c28["fl"], (-_s28[0], -_s28[1]))]
_corner28 = corner_lines(_c28, _faces28, WL_Z0, WL_Z1, WL_NAME + " shaft corner light")
SHAFTS[WL_NAME] = {"x0": FP28C[0], "x1": FP28C[1], "y0": FP28C[2], "y1": FP28C[3], "z0": WL_Z0, "z1": WL_Z1, "front": _n28,
                   "corners": _c28}
_shaft28 = len(p.added) - _n0_28c[0]

# ---- the glass either side of the doors (build16_fix) and the inside skin and its corners
# (build16_fix's _lift_face, spelt out: a later script reuses the global name of its _spec helper)
_ox28 = SHAFT_C + SHAFT_T
_fl28, _fr28 = lw(WL, WL["minx"] - _ox28, WL["wall_y"] - FRONT_OUT), lw(WL, WL["maxx"] + _ox28, WL["wall_y"] - FRONT_OUT)
_fdx28, _fdy28 = _fr28[0] - _fl28[0], _fr28[1] - _fl28[1]
_fL28 = _m28c.hypot(_fdx28, _fdy28)
_F28 = {"label": WL_NAME, "fl": _fl28, "fr": _fr28, "n": _n28, "d": (_fdx28 / _fL28, _fdy28 / _fL28), "L": _fL28,
        "doors": [(WL["door_c"] - (WL["minx"] - _ox28), WL["door_w"], WL["door_h"], WL["stops"])],
        "panels": panel_windows(WL, _fl28, _fr28), "outer": [WL_NAME + " shaft front"], "inner": [],
        "door_half": (WL["door_w"] - 0.1) / 2.0}
LANDINGS28C = []
_gcut28, _gback28 = landing_glass16(_F28, out=LANDINGS28C)
assert len(LANDINGS28C) == len(WL_STOPS), len(LANDINGS28C)
_names28 = {WL_NAME + " shaft front", WL_NAME + " shaft side", WL_NAME + " shaft back"}
_skin28 = [o for o in p.added.values() if (o.get("Name") or "") in _names28 and (o.get("Mesh") or {}).get("Path") == _AR["path"]]
for o in _skin28:
    _yaw, _sc, _pos = obj_yaw(o), obj_scale(o), obj_pos(o)
    _cs, _sn = _m28c.cos(_m28c.radians(_yaw)), _m28c.sin(_m28c.radians(_yaw))
    _lx, _ly = -_AR_LX * _sc[0], _AR_TH * _sc[1]
    p.mesh(_AR["path"], (_pos[0] + _lx * _cs - _ly * _sn, _pos[1] + _lx * _sn + _ly * _cs, _pos[2]), yaw=_yaw + 180.0,
           scale=_sc, app=o["Mesh"].get("Appearance") or "default", name=WL_NAME + " shaft inside")
_ccx28, _ccy28 = sum(q[0] for q in _c28.values()) / 4.0, sum(q[1] for q in _c28.values()) / 4.0
_nseg28 = max(1, int(_m28c.ceil((WL_Z1 - WL_Z0) / GLOW_SEG - 1e-9)))
_hseg28 = (WL_Z1 - WL_Z0) / _nseg28
_in_lines28 = 0
for _pa, _pb in ((_c28["fl"], _c28["fr"]), (_c28["fr"], _c28["br"]), (_c28["br"], _c28["bl"]), (_c28["bl"], _c28["fl"])):
    _mx_, _my_ = (_pa[0] + _pb[0]) / 2.0, (_pa[1] + _pb[1]) / 2.0
    _ln = _m28c.hypot(_mx_ - _ccx28, _my_ - _ccy28)
    _no = ((_mx_ - _ccx28) / _ln, (_my_ - _ccy28) / _ln)
    _lf = _m28c.hypot(_pb[0] - _pa[0], _pb[1] - _pa[1])
    _du = ((_pb[0] - _pa[0]) / _lf, (_pb[1] - _pa[1]) / _lf)
    _ni = (-_no[0], -_no[1])
    for _u in (_AR_TH + 0.11, _lf - _AR_TH - 0.11):
        for _k in range(_nseg28):
            xy_put(ARA_GLOW, _pa[0] + _du[0] * _u + _ni[0] * (_AR_TH + 0.05), _pa[1] + _du[1] * _u + _ni[1] * (_AR_TH + 0.05),
                   WL_Z0 + _hseg28 * _k, yaw=_yaw_of(_ni), scale=(0.06, 0.25, _hseg28 / 8.0), anchor=(-1.5, 0.2, 0.0),
                   app="emissive", name=WL_NAME + " shaft inside corner light")
            _in_lines28 += 1
_log28c("shaft: %d pieces (%d corner lights), the landing glass at %d stops (%d modules cut, %d put back; %d panes, %d posts),"
        " inside skin %d, inside corner lights %d" % (_shaft28, _corner28, len(LANDINGS28C), _gcut28, _gback28,
                                                       sum(r["panes"] for r in LANDINGS28C), sum(r["posts"] for r in LANDINGS28C),
                                                       len(_skin28), _in_lines28))

# ---- the doors' surround (build20_lifts): jambs and head in the reveal, an architrave round it, a glowing line inside it
SURROUND28C = []
_cw, _ww, _hw = WL["door_c"], WL["door_w"], WL["door_h"]
_lyf, _lyd = WL["wall_y"] - FRONT_OUT, WL["door_face_y"]
_hl, _hr = _cw - _ww / 2.0 - SHAFT_GAP, _cw + _ww / 2.0 + SHAFT_GAP
for z in WL["stops"]:
    _top = z + _hw + SHAFT_GAP
    _k0 = len(p.added)
    _box_lift(WL, _hl, _cw - _ww / 2.0 - FR_GAPIN, _lyf - FR_PROUD, _lyd, z, _top, WL_NAME + " landing door jamb")
    _box_lift(WL, _cw + _ww / 2.0 + FR_GAPIN, _hr, _lyf - FR_PROUD, _lyd, z, _top, WL_NAME + " landing door jamb")
    _box_lift(WL, _hl, _hr, _lyf - FR_PROUD, _lyd, z + _hw + 0.005, _top, WL_NAME + " landing door head")
    _box_lift(WL, _hl - ARCH_W, _hl, _lyf - ARCH_D, _lyf - 0.002, z, _top + ARCH_W, WL_NAME + " landing door architrave")
    _box_lift(WL, _hr, _hr + ARCH_W, _lyf - ARCH_D, _lyf - 0.002, z, _top + ARCH_W, WL_NAME + " landing door architrave")
    _box_lift(WL, _hl - ARCH_W, _hr + ARCH_W, _lyf - ARCH_D, _lyf - 0.002, _top, _top + ARCH_W, WL_NAME + " landing door architrave")
    _gy = _lyf - ARCH_D - 0.004
    _glow_lift(WL, _hl - 0.03, _gy, z + 0.05, _top + 0.05 - (z + 0.05), GLOW_W, WL_NAME + " landing door light line")
    _glow_lift(WL, _hr + 0.03, _gy, z + 0.05, _top + 0.05 - (z + 0.05), GLOW_W, WL_NAME + " landing door light line")
    _glow_lift(WL, _cw, _gy, _top + 0.05, None, _hr - _hl + 0.06, WL_NAME + " landing door light line", along=True)
    SURROUND28C.append({"z": z, "door": [_r28c(_cw - _ww / 2.0, 3), _r28c(_cw + _ww / 2.0, 3), _r28c(_hw, 3)],
                        "opening": [_r28c(_hl, 3), _r28c(_hr, 3), _r28c(_top - z, 3)], "pieces": len(p.added) - _k0})

# ---- a sill between the shaft's front and the cabin at every stop (the walkways' floors run under the Grand Lift's
# doors up to its cabin; here the walkways end at the shaft's front)
SILL28C = (CAB28C[1] + 0.05, FP28C[1], FP28C[2] + SHAFT_T, FP28C[3] - SHAFT_T)
for z in WL["stops"]:
    fill_rects([SILL28C], z, "darkgrey_ep1", WL_NAME + " landing sill", collision=True, underside=False)


# ---- the portal (build12's lift_entrance, r22's rules): the panel side's column just outside the call panel's window,
# the other mirrored where the room has space, against the room's side where it has some, none where the walkway's end
# wall stands close to the door (on the four walkways and the cinema's bridge): the lintel then runs to that wall. The
# panel side's column ends at the shaft's corner (0.35 m wide: past it stands the walkway's glass) and is narrower still
# where the room squeezes it (the rotunda's south door frame at the cinema), never moved.
ENTRANCES28C = []


def west_entrance28c(L, z, label, glow, room_h, where):
    nx, ny = lw({"x": 0.0, "y": 0.0, "yaw": L["yaw"]}, 0.0, -1.0)
    tx, ty = -ny, nx
    dxy = door_point(L)
    yaw_out = _m28c.degrees(_m28c.atan2(ny, nx)) - 90.0
    H = min(L["door_h"] + 1.5, room_h - 0.25)
    lint0 = z + L["door_h"] + 0.3
    side = -1.0 if L["panel_left"] else 1.0
    u_panel = panel_x(L) - L["door_c"]
    inner_p = abs(u_panel) + PANEL_WIN_W / 2.0 + PANEL_FRAME + PORTAL_PANEL_GAP
    reach = {sgn: _room_reach(L, dxy, (tx, ty), (nx, ny), z, sgn) for sgn in (-1.0, 1.0)}
    rp, rp_by = reach[side]
    corner = abs((FP28C[2] if side < 0 else FP28C[3]) - dxy[1])     # the shaft's front corner on the panel side
    w_p = min(PORTAL_W, rp - PORTAL_ROOM_GAP - inner_p, corner - PORTAL_ROOM_GAP - inner_p)
    # a model with no collision box in the column's place at eye level (the rotunda's gold post at the cinema's corner)
    hit_by = None
    for o_ in p.added.values():
        pth_ = (o_.get("Mesh") or {}).get("Path")
        if (o_.get("Name") or "").startswith(L["name"]) or pth_ not in ASSET_BOUNDS16:
            continue
        omn, omx = box_world_aabb(o_, *ASSET_BOUNDS16[pth_], scale=obj_scale(o_))
        if omx[2] < z + 0.05 or omn[2] > z + 2.9 or abs(omn[0] - dxy[0]) > 8.0 or abs(omn[1] - dxy[1]) > 8.0:
            continue
        us_ = [((qx - dxy[0]) * tx + (qy - dxy[1]) * ty) * side for qx in (omn[0], omx[0]) for qy in (omn[1], omx[1])]
        vs_ = [(qx - dxy[0]) * nx + (qy - dxy[1]) * ny for qx in (omn[0], omx[0]) for qy in (omn[1], omx[1])]
        if max(vs_) <= 0.005 or min(vs_) >= PORTAL_D - 0.005 or max(us_) <= inner_p + 0.005 or min(us_) >= inner_p + w_p - 0.005:
            continue
        w_p, hit_by = min(w_p, min(us_) - PORTAL_ROOM_GAP - inner_p), o_.get("Name")
    assert w_p >= 0.25, ("%s %.2f: no room for the panel side's column (%.2f m to %s; %s)" % (L["name"], z, rp, rp_by, hit_by))
    cols = {side: (inner_p, inner_p + w_p)}
    ro, ro_by = reach[-side]
    arch = L["door_w"] / 2.0 + SHAFT_GAP + 0.12 + PORTAL_ARCH_GAP
    if inner_p + PORTAL_W + PORTAL_ROOM_GAP <= ro:
        cols[-side] = (inner_p, inner_p + PORTAL_W)
    elif ro - PORTAL_ROOM_GAP - PORTAL_W >= arch:
        cols[-side] = (ro - PORTAL_ROOM_GAP - PORTAL_W, ro - PORTAL_ROOM_GAP)
    else:
        cols[-side] = None
        assert ro - PORTAL_ROOM_GAP >= arch - PORTAL_ARCH_GAP, ("%s %.2f: the room's side cuts the door's architrave (%.2f m to %s)"
                                                                 % (L["name"], z, ro, ro_by))
    for sgn in (-1.0, 1.0):
        if cols[sgn] is None:
            continue
        w_ = cols[sgn][1] - cols[sgn][0]
        uc = sgn * (cols[sgn][0] + cols[sgn][1]) / 2.0
        cx_, cy_ = dxy[0] + tx * uc + nx * PORTAL_D / 2.0, dxy[1] + ty * uc + ny * PORTAL_D / 2.0
        xy_put(PILASTER, cx_, cy_, z, yaw=yaw_out, scale=(w_ / 1.04, PORTAL_D / 2.004, H / 4.001), anchor=(0.0, 0.0, 0.0),
               name=L["name"] + " portal column")
        p.box((cx_, cy_, z + H / 2.0), (w_, PORTAL_D, H), yaw=yaw_out, name=L["name"] + " portal column collision")
    edge_o = {sgn: (cols[sgn][1] if cols[sgn] else reach[sgn][0] - PORTAL_ROOM_GAP) for sgn in (-1.0, 1.0)}
    edge_i = {sgn: (cols[sgn][0] if cols[sgn] else reach[sgn][0] - PORTAL_ROOM_GAP) for sgn in (-1.0, 1.0)}
    u_lo, u_hi = -edge_o[-1.0], edge_o[1.0]
    i_lo, i_hi = -edge_i[-1.0], edge_i[1.0]
    la = (dxy[0] + tx * u_lo + nx * PORTAL_D, dxy[1] + ty * u_lo + ny * PORTAL_D)
    lb = (dxy[0] + tx * u_hi + nx * PORTAL_D, dxy[1] + ty * u_hi + ny * PORTAL_D)
    chord_wall(la, lb, lint0, [(A["AR_WALL"], z + H - lint0)], (nx, ny), name=L["name"] + " portal lintel", collision=False)
    sign_scale = 1.6
    us = (u_lo + u_hi) / 2.0
    plate_text(label, dxy[0] + tx * us + nx * (PORTAL_D + 0.03), dxy[1] + ty * us + ny * (PORTAL_D + 0.03),
               lint0 + (z + H - lint0 - 0.244 * sign_scale) / 2.0, yaw_out, scale=sign_scale, app=GLOW, name=L["name"] + " portal sign")
    um = (i_lo + i_hi) / 2.0
    lx_, ly_ = dxy[0] + tx * um + nx * (PORTAL_D * 0.55), dxy[1] + ty * um + ny * (PORTAL_D * 0.55)
    span = i_hi - i_lo
    along_y = abs(ty) > abs(tx)
    sx, sy = ((0.15 / 6.17, span / 6.0) if along_y else (span / 6.17, 0.15 / 6.0))
    xy_put(ORB_LIGHT, lx_, ly_, lint0 - 0.01, scale=(sx, sy, 1), anchor=(3.085, -3.0, -0.061), name=L["name"] + " portal light line")
    for sgn in (-1.0, 1.0):
        d_ = min(2.2, reach[sgn][0] - 0.3)
        p.light((dxy[0] + nx * 1.4 + tx * sgn * d_, dxy[1] + ny * 1.4 + ty * sgn * d_, lint0 - 0.25), 650, 7, color=glow,
                name=L["name"] + " portal light")
    p.light((dxy[0] + nx * 2.2, dxy[1] + ny * 2.2, z + 2.6), 500, 6, temp=3600, name=L["name"] + " landing light")
    mw, mu = u_hi - u_lo, (u_lo + u_hi) / 2.0
    mcx, mcy = dxy[0] + tx * mu + nx * WL_MAT_DEPTH / 2.0, dxy[1] + ty * mu + ny * WL_MAT_DEPTH / 2.0
    xy_put(A["AR_FLOOR"], mcx, mcy, z + 0.014, yaw=yaw_out, scale=(mw / 6.0, WL_MAT_DEPTH / 6.0, 1), app="darkgrey_ep1",
           anchor=(-3, -3, 0.003), name=L["name"] + " landing mat")
    for sgn in (-1.0, 1.0):
        sx_, sy_ = mcx + tx * sgn * (mw / 2.0 - 0.12), mcy + ty * sgn * (mw / 2.0 - 0.12)
        strip_xy(sx_, sy_, z + 0.004, along_y=abs(ny) > abs(nx), length=WL_MAT_DEPTH - 0.2, name=L["name"] + " landing mat light")
    ENTRANCES28C.append({"lift": L["name"], "z": z, "where": where, "door": [_r28c(dxy[0], 3), _r28c(dxy[1], 3)],
                         "front": [_r28c(nx, 3), _r28c(ny, 3)], "columns_h": round(H, 2),
                         "columns": [[_r28c(u_lo, 3), _r28c(i_lo, 3)], [_r28c(i_hi, 3), _r28c(u_hi, 3)]],
                         "column_sides": [s_ for s_ in (-1.0, 1.0) if cols[s_] is not None],
                         "panel": round(u_panel, 4), "reach": {"panel side": [rp, rp_by], "far side": [ro, ro_by]},
                         "panel_column_w": round(w_p, 3), "squeezed_by": hit_by,
                         "mat": [_r28c(mw, 3), WL_MAT_DEPTH]})


for z_ in WL["stops"]:
    west_entrance28c(WL, z_, "WEST LIFT", WL_GLOW, GL_ROOMS[z_][1], GL_ROOMS[z_][0])
assert len(ENTRANCES28C) == len(WL_STOPS)
_log28c("portals: %s" % "; ".join("%.0f %s (columns %s, panel side %.2f m to %s, far side %.2f m to %s)" % (
    e_["z"], e_["where"], "both" if len(e_["column_sides"]) == 2 else "panel side", e_["reach"]["panel side"][0],
    e_["reach"]["panel side"][1], e_["reach"]["far side"][0], e_["reach"]["far side"][1]) for e_ in ENTRANCES28C))

# ---- the accent lights (build24's own project): the floor lines that ran along what the shaft took (the rotunda's glass
# behind it at the cinema, the North Lift's back on the Sky Deck), and the walkways' lines now under the West Lift's
# portal columns and landing mats, end there (pieces shorter than build24's 0.6 m go)
STRIPS28C = {"strips": 0, "removed": 0, "pieces": 0, "metres_out": 0.0, "net_gone": {}}
_blk_strip28 = []
for _k, _c in p.collisions.items():
    if (_c.get("Name") or "") == WL_NAME + " portal column collision":
        (_mn, _mx), = coll_aabb(_c)
        _blk_strip28.append((_mn[0], _mx[0], _mn[1], _mx[1], _mn[2] - 0.1, _mx[2]))
for _k, _o in p.added.items():
    if (_o.get("Name") or "") == WL_NAME + " landing mat":
        _mn, _mx = _mesh_box28c(_o)
        _blk_strip28.append((_mn[0], _mx[0], _mn[1], _mx[1], _mn[2] - 0.1, _mx[2] + 0.1))
assert len(_blk_strip28) == 7 + len(WL_STOPS), len(_blk_strip28)


def _in_fp28(x, y):
    return FP28C[0] <= x <= FP28C[1] and FP28C[2] <= y <= FP28C[3]


for _k, _o in list(LIGHTS_P.added.items()):
    if (_o.get("Mesh") or {}).get("Path") != _L24.STRIP:
        continue
    _pp, _qq = obj_pos(_o), _quat28c(_o)
    _t, _nn = _qrot16(_qq, (1.0, 0.0, 0.0)), _qrot16(_qq, (0.0, 1.0, 0.0))
    _ln = _L24.STRIP_L * obj_scale(_o)[0]
    if not (WL_Z0 - 1.0 < _pp[2] < WL_Z1 + 1.0) or abs(_t[2]) > 1e-3:
        continue
    if (_pp[0] < FP28C[0] - _ln - 1.0 or _pp[0] > FP28C[1] + _ln + 2.0 or _pp[1] < FP28C[2] - _ln - 1.0
            or _pp[1] > FP28C[3] + _ln + 1.0):
        continue
    _steps = max(2, int(_m28c.ceil(_ln / 0.02)))
    _keep = []
    for _i in range(_steps + 1):
        _sv = -_ln / 2.0 + _ln * _i / _steps
        _mx_ = (_pp[0] + _t[0] * _sv + _nn[0] * 0.015, _pp[1] + _t[1] * _sv + _nn[1] * 0.015)
        _fx_ = (_pp[0] + _t[0] * _sv + _nn[0] * 0.1, _pp[1] + _t[1] * _sv + _nn[1] * 0.1)
        _bad = (_in_fp28(*_mx_) or _in_fp28(*_fx_) or
                any(b_[0] <= _mx_[0] <= b_[1] and b_[2] <= _mx_[1] <= b_[3] and b_[4] <= _pp[2] <= b_[5] for b_ in _blk_strip28))
        _keep.append((_sv, not _bad))
    if all(k_ for _sv, k_ in _keep):
        continue
    _runs, _run = [], None
    for _sv, k_ in _keep:
        if k_:
            _run = [_sv, _sv] if _run is None else [_run[0], _sv]
        elif _run is not None:
            _runs.append(_run)
            _run = None
    if _run is not None:
        _runs.append(_run)
    STRIPS28C["strips"] += 1
    _kept_len = 0.0
    for _a, _b in _runs:
        if _b - _a < _L24.MIN_PIECE:
            continue
        _cm = (_a + _b) / 2.0
        _nid = LIGHTS_P.mesh(_L24.STRIP, (_pp[0] + _t[0] * _cm, _pp[1] + _t[1] * _cm, _pp[2]), scale=1.0,
                             app=_o["Mesh"].get("Appearance") or "default", name=_o.get("Name"),
                             folder=LIGHTS_P.outliner["Entries"][_k]["Folder"])          # its area's folder (build24)
        _no = LIGHTS_P.added[_nid]
        _no["Transform"]["Rotation"] = _c28c.deepcopy(_o["Transform"]["Rotation"])
        _sc0 = obj_scale(_o)
        _no["Transform"]["Scale"] = {"X": _r28c((_b - _a) / _L24.STRIP_L, 6), "Y": _sc0[1], "Z": _sc0[2]}
        STRIPS28C["pieces"] += 1
        _kept_len += _b - _a
    _kind28 = {"accent floor line": "floor edges", "accent counter line": "counters", "accent step line": "stairs",
               "accent rail line": "railings"}[_o.get("Name")]
    STRIPS28C["net_gone"][_kind28] = STRIPS28C["net_gone"].get(_kind28, 0) + 1 - sum(1 for _a, _b in _runs
                                                                                      if _b - _a >= _L24.MIN_PIECE)
    LIGHTS_P.delete(_k)
    STRIPS28C["removed"] += 1
    STRIPS28C["metres_out"] = round(STRIPS28C["metres_out"] + _ln - _kept_len, 2)
assert STRIPS28C["strips"] > 0, STRIPS28C
_log28c("accent lights: %d floor line(s) along what the shaft took or under its portals and mats cut back: %d piece(s) "
        "kept, %.2f m of line out" % (STRIPS28C["strips"], STRIPS28C["pieces"], STRIPS28C["metres_out"]))

# ---- r22's rule: every turned-over floor tile 1.5 cm thin, its face where it was (the shaft's ceiling and underside)
_thin28 = _thin_flipped(p)
assert _thin28[1] == 0, _thin28
_log28c("turned-over tiles thinned (r22): %d" % _thin28[0])

# =============================================================================================== 4. the checks
# the cabin's path, from its pit to its top stop and a cabin's height over it: no collision and no mesh but its own
_PATH28 = (CAB28C[0] - 0.03, CAB28C[1] + 0.03, CAB28C[2] - 0.03, CAB28C[3] + 0.03)
_PZ0, _PZ1 = WL_Z0 + 0.05, DECK_Z + 4.0
_blk28 = []
for _k, _c in p.collisions.items():
    for _mn, _mx in coll_aabb(_c):
        if _hits28c(_mn, _mx, _PATH28, eps=0.0) and _mx[2] > _PZ0 and _mn[2] < _PZ1:
            _blk28.append(_c.get("Name"))
assert not _blk28, ("collision in the West Lift's path", sorted(set(_blk28)))
_vis28 = []
for _k, _o in p.added.items():
    _pth = (_o.get("Mesh") or {}).get("Path")
    if _pth not in ASSET_BOUNDS16:
        continue
    _mn, _mx = box_world_aabb(_o, *ASSET_BOUNDS16[_pth], scale=obj_scale(_o))
    if _hits28c(_mn, _mx, _PATH28, eps=0.0) and _mx[2] > _PZ0 and _mn[2] < _PZ1:
        _vis28.append(_o.get("Name"))
# (the rotunda's glass vault, a model, rises through the shaft near its foot: its glass crosses the cabin's path 6 to 13 m
# over the cinema's stop, a sheet the cabin passes through in a third of a second -- left, see the README's known limits)
assert set(_vis28) <= {WL_NAME + " shaft pit", WL_NAME + " shaft underside", "rotunda vault"}, ("a mesh in the West Lift's path",
                                                                                                sorted(set(_vis28)))
# nothing of anyone else's inside the shaft (its walls' inner faces), the rotunda's vault (a model, no bounds) aside
_IN28 = (FP28C[0] + SHAFT_T + 0.02, FP28C[1] - SHAFT_T - 0.02, FP28C[2] + SHAFT_T + 0.02, FP28C[3] - SHAFT_T - 0.02)
_inside28 = set()
for _tbl in (p.added, p.collisions):
    for _k, _o in _tbl.items():
        _nm = _o.get("Name") or ""
        if _nm.startswith(WL_NAME):
            continue
        if _tbl is p.collisions:
            _bxs = coll_aabb(_o)
        else:
            _pth = (_o.get("Mesh") or {}).get("Path")
            if _pth not in ASSET_BOUNDS16:
                continue
            _bxs = [box_world_aabb(_o, *ASSET_BOUNDS16[_pth], scale=obj_scale(_o))]
        for _mn, _mx in _bxs:
            if _hits28c(_mn, _mx, _IN28, eps=0.0) and _mx[2] > WL_Z0 + 0.05 and _mn[2] < WL_Z1 - 0.05:
                _inside28.add(_nm)
assert _inside28 <= {"dome floor collision", "dome floor filler collision", "dome landing floor collision", "dome floor",
                     "dome floor filler", "dome landing floor", "rotunda vault"}, sorted(_inside28)
# in front of every door: floor (the walkway's, the bridge's, the deck's) and no edge into a drop within reach
_bx28 = _wk16.boxes_of(p.collisions.values())
FLOOR28C = []
for z in WL["stops"]:
    dxy = door_point(WL)
    res = _wk16.audit_landing(_bx28, dxy, _n28, z, (WL["door_w"] - 0.1) / 2.0)
    FLOOR28C.append({"z": z, "start": res["start"], "reachable": res["reachable"], "edges": len(res["edges"]),
                     "open": [g for g in res["edges"] if g["open"]][:3]})
    assert res["start"] == "floor", ("%s %.2f: no floor in front of the door (%s)" % (WL_NAME, z, res["start"]))
    assert not [g for g in res["edges"] if g["open"]], ("%s %.2f: an open edge in front of the door" % (WL_NAME, z),
                                                         [g for g in res["edges"] if g["open"]][:3])
_log28c("checks: the cabin's path (x %.2f..%.2f y %.2f..%.2f z %.1f..%.1f) clear; nothing else inside the shaft but the "
        "dome floor's slab over its top (%s); floor before every door: %s" % (
            _PATH28[0], _PATH28[1], _PATH28[2], _PATH28[3], _PZ0, _PZ1, ", ".join(sorted(_inside28)) or "none",
            ", ".join("%.0f %d cells" % (f_["z"], f_["reachable"]) for f_ in FLOOR28C)))

# =============================================================================================== 5. its sector, the layout
_c0_28 = next(i for i, s_ in enumerate(SECTORS) if s_["id"] == "C0")
assert not any(s_["id"] == WL_SECTOR for s_ in SECTORS)
SECTORS.insert(_c0_28 + 1, dict(id=WL_SECTOR, name=WL_NAME, kind="box", x0=_r28c(FP28C[0], 3), x1=_r28c(FP28C[1], 3),
                                y0=_r28c(FP28C[2], 3), y1=_r28c(FP28C[3], 3), z0=_r28c(WL_Z0 - 0.5, 3), z1=_r28c(WL_Z1, 3)))
# the cinema level's lift deck (CD, r14) is boxes round the shafts: they now go round this one too. The WL box comes
# first, so no point resolves differently; the CD boxes just stop claiming the shaft (two of them had their centre in it)
_wlb28 = SECTORS[_c0_28 + 1]
TRIMMED28C = []
_i28 = _c0_28 + 2
while _i28 < len(SECTORS):
    s_ = SECTORS[_i28]
    if not (s_["id"] == "CD" and s_["kind"] == "box" and s_["x0"] < _wlb28["x1"] and s_["x1"] > _wlb28["x0"]
            and s_["y0"] < _wlb28["y1"] and s_["y1"] > _wlb28["y0"] and s_["z0"] < _wlb28["z1"] and s_["z1"] > _wlb28["z0"]):
        _i28 += 1
        continue
    assert _wlb28["z0"] <= s_["z0"] and s_["z1"] <= _wlb28["z1"], s_
    _pc28 = [r_ for r_ in rect_minus(s_["x0"], s_["x1"], s_["y0"], s_["y1"],
                                     [(_wlb28["x0"], _wlb28["x1"], _wlb28["y0"], _wlb28["y1"])])
             if min(r_[1] - r_[0], r_[3] - r_[2]) >= 0.3]
    TRIMMED28C.append({"was": [s_["x0"], s_["x1"], s_["y0"], s_["y1"]], "now": [[_r28c(v, 3) for v in r_] for r_ in _pc28]})
    SECTORS[_i28:_i28 + 1] = [dict(s_, x0=_r28c(r_[0], 3), x1=_r28c(r_[1], 3), y0=_r28c(r_[2], 3), y1=_r28c(r_[3], 3))
                              for r_ in _pc28]
    _i28 += len(_pc28)
assert TRIMMED28C, "no CD box in the West Lift's shaft?"
_log28c("sector: %s (%s) after C0; the cinema deck's CD boxes cut round it: %s" % (
    WL_SECTOR, WL_NAME, "; ".join("%s -> %d piece(s)" % (t_["was"], len(t_["now"])) for t_ in TRIMMED28C)))
_new28 = (len(p.added) - _n0_28c[0], len(p.elements) - _n0_28c[1], len(p.collisions) - _n0_28c[2])
R28C_LAYOUT = {
    "lift": {"name": WL_NAME, "key": WL_KEY, "id": _wl_id28c, "x": WL_X, "y": WL_Y, "yaw": WL_YAW, "base_z": D1_Z,
             "floors": [f["Height"] for f in _wl28c["Floors"]], "names": [f["Name"] for f in _wl28c["Floors"]],
             "start": WL_START, "speed": _wl28c["Speed"], "below": WL["below"], "above": WL["above"]},
    "shaft": {"x0": FP28C[0], "x1": FP28C[1], "y0": FP28C[2], "y1": FP28C[3], "z0": WL_Z0, "z1": WL_Z1, "roof": WL_ROOF,
              "pieces": _shaft28, "corner_lights": _corner28, "skin": len(_skin28), "inside_corner_lights": _in_lines28},
    "cabin": list(CAB28C), "door": [_r28c(v, 4) for v in door_point(WL)], "front": [_r28c(_n28[0], 3), _r28c(_n28[1], 3)],
    "sill": [_r28c(v, 4) for v in SILL28C], "sector": WL_SECTOR, "sectors_trimmed": TRIMMED28C,
    "door_half": (WL["door_w"] - 0.1) / 2.0,
    "cut": {k: v[0] for k, v in sorted(CUT28C.items())}, "removed": REMOVED28C, "moved": MOVED28C, "walkways": WALKS28C,
    "landings": LANDINGS28C, "surround": SURROUND28C, "entrances": ENTRANCES28C, "floor": FLOOR28C,
    "new": {"meshes": _new28[0], "elements": _new28[1], "collisions": _new28[2]}, "strips": STRIPS28C, "thinned": _thin28[0],
    "log": R28C_LOG,
}
_log28c("%s built: %d meshes, %d lights, %d collision boxes, sector %s after C0; %d elevators" % (
    WL_NAME, _new28[0], _new28[1], _new28[2], WL_SECTOR, len(p.d["Changes"]["Elevators"])))
