# build372.py (r37.2; exec'd by build5.py after build37_frames.py, before build36_ncart_occl.py and the shift -- design
# frame): THE OWNER'S r37.2 LIST (2026-12-02).
#
#   "there are some collisions in the walkway of the elevators fix"
#       Every lift stop's walkway was measured (tests/world_checks.py r37.2: nothing but the building in front of a
#       landing door, the door's width, 5 m out). Two stood in one: the Palace Core's valve manifold in the NCART Palace
#       Core lift's door (build36_core.py: it moves along the wall), and the arrivals hall's L1 refreshment bar -- its
#       end stools and their collision 4.6..6 m straight out of the NCART Arrivals Hall lift, the bar's corner at 3.8 m.
#       The bar moves 2 m along the hall (here): counters, back-bar, shelves and their stock, stools, lamps, lights,
#       signs, collision, its two bins and the lights project's counter lines with it.
#   "fix all the staircases through the palace the frame of them you can see right through it at certain angles"
#       The 43 floating stairs (the 35 mansions', the 8 Staff Residences') and the server room's spiral stair get one
#       closed frame each (models/m_stairs.py): stringers carrying glass and a handrail, risers, a soffit, the mansions'
#       steps carried on to the party wall, the spiral's solid steps and its landing. The stepped glass panels (and the
#       spiral's tiles and per-step glass) go; every tread's and railing's collision stays.
#   "also there are some golden rodes radnomly placed in the admin dome remove them"
#       build29_xmas.py: the inner ring's giant baubles hang from the crown's ceiling (their gold cords stood 1.8 m out
#       of the dome's floor); build37_dj.py: no beam cone mesh under the DJ booth's moving heads.
#   "also there is a chair overlapping with a tree in admin dome"            build5_new.py: the view lounge at -135.
#   "also fix all the monitors on the desk through out the palace they all are backwards and need to be flipped"
#       Every desk monitor (the game's old_monitor_thin_16_9: its screen faces its local +Y, the placements took -Y;
#       monitor_device_c at the Sky Port's checkpoint desks: screen on -X, placed for +X) turns 180 degrees about its
#       own footprint's middle: the same footprint on the desk, its screen to whoever sits there -- 66 of the 68; the
#       hotel reception's two faced the receptionists' chairs already and stay.
import json as _j372
import math as _m372
import os as _o372
import re as _re372
import sys as _s372

_s372.path.insert(0, _o372.path.join(_o372.path.dirname(_o372.path.abspath("build5.py")), "models"))
import m_stairs as _MST  # noqa: E402

R372_LAYOUT = {}
_PROJ372 = [("main", p)] + [(n_, g_) for n_, g_ in (("casino", globals().get("CASINO_P")), ("ncart", globals().get("NCART_P")),
                                                    ("theater", globals().get("THEATER_P")), ("skyport", globals().get("SKYPORT_P")),
                                                    ("xmas", globals().get("XMAS_P")), ("lights", globals().get("LIGHTS_P")))
                            if g_ is not None]


def _log372(msg):
    print("build372: " + msg)


def _q372(o):
    r_ = o["Transform"].get("Rotation") or {}
    return (r_.get("X", 0.0), r_.get("Y", 0.0), r_.get("Z", 0.0), r_.get("W", 1.0))


def _scale372(o):
    s_ = o["Transform"].get("Scale") or {}
    return (s_.get("X", 1.0), s_.get("Y", 1.0), s_.get("Z", 1.0))


def _rot372(q, v):
    """v turned by the unit quaternion q (x, y, z, w)."""
    x, y, z, w = q
    m = ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
         (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
         (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))
    return tuple(m[i][0] * v[0] + m[i][1] * v[1] + m[i][2] * v[2] for i in range(3))


def _yaw372(o):
    x, y, z, w = _q372(o)
    return _m372.degrees(_m372.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))


def _qmul372(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def _move372(o, dx, dy, dz=0.0):
    q_ = o["Transform"]["Position"]
    q_["X"], q_["Y"], q_["Z"] = round(q_["X"] + dx, 4), round(q_["Y"] + dy, 4), round(q_.get("Z", 0.0) + dz, 4)


# ================================================================================================ 1. desk monitors
# a mesh's screen side and its footprint's x and y extents (ncwe_asset_info): the turn is about the footprint's middle,
# so its new pivot is the old one moved by (min + max) in x and y, in its own (scaled, turned) frame
_MON372 = {"ep1\\environment\\decoration\\electronics\\devices\\old_computer_monitor\\old_monitor_thin_16_9.mesh":
           {"x": (-0.365, 0.365), "y": (-0.034, 0.207), "screen": "+Y"},
           "base\\environment\\decoration\\electronics\\devices\\monitor_device\\monitor_device_c.mesh":
           {"x": (-0.109, 0.002), "y": (-0.709, 0.707), "screen": "-X"}}
# the Grand Hotel's reception desk (build6.py): its two screens turned to the receptionists' chairs behind it already --
# the one pair whose placement took the screen's real side (tests/world_checks.py r37.2: every desk screen faces its desk's
# own chair, measured)
_MON_KEEP372 = {"hotel reception monitor"}
_QZ180 = (0.0, 0.0, 1.0, 0.0)
MON372 = {"turned": 0, "by_name": {}, "by_project": {}}
for _pn, _prj in _PROJ372:
    for _oid, _o in _prj.added.items():
        _spec = _MON372.get((_o.get("Mesh") or {}).get("Path"))
        if not _spec:
            continue
        if _o.get("Name") in _MON_KEEP372:                     # already facing their chair (below)
            MON372["kept"] = MON372.get("kept", 0) + 1
            continue
        _q = _q372(_o)
        _sx, _sy, _sz = _scale372(_o)
        _d = _rot372(_q, ((_spec["x"][0] + _spec["x"][1]) * _sx, (_spec["y"][0] + _spec["y"][1]) * _sy, 0.0))
        _move372(_o, _d[0], _d[1], _d[2])
        _qn = _qmul372(_q, _QZ180)
        _nrm = _m372.sqrt(sum(c_ * c_ for c_ in _qn))
        _qn = tuple(c_ / _nrm for c_ in _qn)
        _o["Transform"]["Rotation"] = {"IsIdentity": False, "X": round(_qn[0], 7), "Y": round(_qn[1], 7),
                                       "Z": round(_qn[2], 7), "W": round(_qn[3], 7)}
        _o["Name"] = _o.get("Name") or "monitor"
        MON372["turned"] += 1
        MON372["by_name"][_o["Name"]] = MON372["by_name"].get(_o["Name"], 0) + 1
        MON372["by_project"][_pn] = MON372["by_project"].get(_pn, 0) + 1
assert MON372["turned"] == 66 and MON372.get("kept") == 2, MON372
R372_LAYOUT["monitors"] = MON372
_log372("desk monitors turned to their users: %d (%s); kept as they were: %d (the hotel reception's)" % (MON372["turned"], MON372["by_project"], MON372.get("kept", 0)))

# ================================================================================================ 2. the L1 bar's walk
_ncl372 = [e_ for e_ in NCART_P.d["Changes"]["Elevators"].values() if e_.get("Name") == "NCART Arrivals Hall lift"]
assert len(_ncl372) == 1, len(_ncl372)
_L372 = lift_info(_ncl372[0])
_n372 = lw({"x": 0.0, "y": 0.0, "yaw": _L372["yaw"]}, 0.0, -1.0)          # out of the door
_t372 = (-_n372[1], _n372[0])                                            # along the door (+u: the bar's side)
_dp372 = door_point(_L372)
BAR_SHIFT372 = 2.0
_bdx, _bdy = _t372[0] * BAR_SHIFT372, _t372[1] * BAR_SHIFT372
_vend372 = next(v_ for v_ in R16_LAYOUT["decor"]["vendors"] if v_["id"] == "L1")
_bpx, _bpy = P(_vend372["th"], _vend372["r"])                            # the bar's middle (pivot) before
_bz372 = _vend372["z"]
# the bar is on the door's +u side, 3.4..7 m out (what the walk check found), and the lift's top stop is the hall's floor
_bu = (_bpx - _dp372[0]) * _t372[0] + (_bpy - _dp372[1]) * _t372[1]
_bv = (_bpx - _dp372[0]) * _n372[0] + (_bpy - _dp372[1]) * _n372[1]
assert 2.5 < _bu < 5.0 and 4.0 < _bv < 7.0 and abs(max(_L372["stops"]) - _bz372) < 0.05, (_bu, _bv, _L372["stops"], _bz372)
BAR372 = {"vendor": "L1", "lift": _L372["name"], "shift": [round(_bdx, 4), round(_bdy, 4)], "moved": {}}


def _bar_mv(prj, table, oid, what):
    o_ = table[oid]
    _move372(o_, _bdx, _bdy)
    BAR372["moved"][what] = BAR372["moved"].get(what, 0) + 1


for _tbl in (p.added, p.elements, p.collisions):
    for _oid in [k_ for k_, o_ in _tbl.items() if (o_.get("Name") or "").startswith("L1 refreshment bar")]:
        _bar_mv(p, _tbl, _oid, "bar")
# its two bins (r16: one past the stools at each end) and the lights project's counter lines and glow
_old_bins372 = []
for _tbl, _nm in ((p.added, "trash can"), (p.collisions, "trash can collision")):
    for _oid in [k_ for k_, o_ in _tbl.items() if o_.get("Name") == _nm and
                 abs(o_["Transform"]["Position"]["Z"] - _bz372) < 1.0 and
                 _m372.hypot(o_["Transform"]["Position"]["X"] - _bpx, o_["Transform"]["Position"]["Y"] - _bpy) < 5.5]:
        if _tbl is p.added:
            _old_bins372.append((_tbl[_oid]["Transform"]["Position"]["X"], _tbl[_oid]["Transform"]["Position"]["Y"]))
        _bar_mv(p, _tbl, _oid, _nm)
for _tbl, _nm in ((LIGHTS_P.added, "accent counter line"), (LIGHTS_P.elements, "accent counter glow")):
    for _oid in [k_ for k_, o_ in _tbl.items() if o_.get("Name") == _nm and
                 abs(o_["Transform"]["Position"]["Z"] - _bz372) < 1.6 and
                 _m372.hypot(o_["Transform"]["Position"]["X"] - _bpx, o_["Transform"]["Position"]["Y"] - _bpy) < 4.6]:
        _bar_mv(LIGHTS_P, _tbl, _oid, _nm)
assert BAR372["moved"].get("trash can") == 2 and BAR372["moved"].get("trash can collision") == 2, BAR372["moved"]
assert BAR372["moved"].get("accent counter line") == 8 and BAR372["moved"].get("accent counter glow") == 1, BAR372["moved"]
assert BAR372["moved"]["bar"] > 280, BAR372["moved"]
# the layout follows: the vendor's spot and the two bins
_nx372, _ny372 = _bpx + _bdx, _bpy + _bdy
_vend372["th"] = round(_m372.degrees(_m372.atan2(_ny372 - CY, _nx372 - CX)), 4)
_vend372["r"] = round(_m372.hypot(_nx372 - CX, _ny372 - CY), 4)
_vend372["moved_r372"] = BAR372["shift"]
_nb372 = 0
for _b in R16_LAYOUT["decor"]["bins"]["all"]:
    if any(abs(_b[0] - ox_) < 0.02 and abs(_b[1] - oy_) < 0.02 for ox_, oy_ in _old_bins372):
        _b[0], _b[1] = round(_b[0] + _bdx, 2), round(_b[1] + _bdy, 2)
        _nb372 += 1
assert _nb372 == 2, _nb372
BAR372["door"] = [round(_dp372[0], 3), round(_dp372[1], 3), round(max(_L372["stops"]), 3)]
BAR372["out"], BAR372["along"] = [round(_n372[0], 4), round(_n372[1], 4)], [round(_t372[0], 4), round(_t372[1], 4)]
R372_LAYOUT["l1_bar"] = BAR372
_log372("the L1 refreshment bar 2 m along the arrivals hall, out of the NCART Arrivals Hall lift's walk: %s" % BAR372["moved"])

# ================================================================================================ 3. the staircases
_saved_folder372 = p.folder_id
p.folder("CP Stairs (r37.2)", "#8C96A8")
STAIRS372 = {"straight": [], "spiral": None, "deleted": {}}


def _del372(prj, oid, what):
    prj.delete(oid)
    STAIRS372["deleted"][what] = STAIRS372["deleted"].get(what, 0) + 1


_SPEC = _MST.STRAIGHT
_by372 = {}
for _oid, _o in p.added.items():
    _m = _re372.match(r"^((PH|SR)\d+) stair (tread|balustrade)$", _o.get("Name") or "")
    if _m:
        _by372.setdefault(_m.group(1), {"tread": [], "balustrade": []})[_m.group(3)].append(_oid)
assert len([s_ for s_ in _by372 if s_.startswith("PH")]) == 35 and len([s_ for s_ in _by372 if s_.startswith("SR")]) == 8, \
    sorted(_by372)
_walls372 = {}
for _oid, _c in p.collisions.items():
    _m = _re372.match(r"^(PH\d+) party wall collision$", _c.get("Name") or "")
    if _m:
        _walls372.setdefault(_m.group(1), []).append(_c)
for _sid in sorted(_by372):
    _T = []
    for _oid in _by372[_sid]["tread"]:
        _o = p.added[_oid]
        _q = _o["Transform"]["Position"]
        _sx, _sy, _sz = _scale372(_o)
        _a = _m372.radians(_yaw372(_o))
        _lx, _ly = -3.0 * _sx, -3.0 * _sy                     # the tile's middle (its anchor (-3, -3, 0.003))
        _T.append((_q["X"] + _lx * _m372.cos(_a) - _ly * _m372.sin(_a), _q["Y"] + _lx * _m372.sin(_a) + _ly * _m372.cos(_a),
                   _q["Z"] + 0.003 * _sz, _yaw372(_o)))
    _T.sort(key=lambda t_: t_[2])
    assert len(_T) == _SPEC["treads"], (_sid, len(_T))
    _ddx, _ddy = _T[-1][0] - _T[0][0], _T[-1][1] - _T[0][1]
    _run = _m372.hypot(_ddx, _ddy) / (len(_T) - 1)
    _tx, _ty = _ddx / (_run * (len(_T) - 1)), _ddy / (_run * (len(_T) - 1))
    _rise = (_T[-1][2] - _T[0][2]) / (len(_T) - 1)
    assert abs(_run - _SPEC["run"]) < 0.002 and abs(_rise - _SPEC["rise"]) < 0.002, (_sid, _run, _rise)
    _xh = (_ty, -_tx)                                          # the model's +x in the world
    _dev = max(abs((t_[0] - _T[0][0]) * _xh[0] + (t_[1] - _T[0][1]) * _xh[1]) for t_ in _T)
    assert _dev < 0.01, (_sid, _dev)
    _yaw = _m372.degrees(_m372.atan2(-_tx, _ty))
    assert min(abs(((_yaw - _T[0][3]) + 180.0) % 360.0 - 180.0), abs(((_yaw - _T[0][3]) % 360.0) - 180.0)) < 0.05, \
        (_sid, _yaw, _T[0][3])
    # the origin: the first riser's middle on the floor, from every tread (tread s: origin + travel * run * (s - 0.5))
    _ox = sum(t_[0] - _tx * _SPEC["run"] * (k_ + 0.5) for k_, t_ in enumerate(_T)) / len(_T)
    _oy = sum(t_[1] - _ty * _SPEC["run"] * (k_ + 0.5) for k_, t_ in enumerate(_T)) / len(_T)
    _oz = sum(t_[2] - _SPEC["rise"] * (k_ + 1) for k_, t_ in enumerate(_T)) / len(_T)
    _rec = {"id": _sid, "x": round(_ox, 4), "y": round(_oy, 4), "z": round(_oz, 4), "yaw": round(_yaw, 4)}
    if _sid.startswith("PH"):
        # the party wall on the model's +x (m_stairs.PH_WALL): its middle line in the stair's frame
        _W = _walls372.get(_sid) or []
        assert len(_W) == 2, (_sid, len(_W))                   # one each side of the mansion: the stair's is on its +x
        _fits = []
        for _w in _W:
            _wb = _w["Transform"]["Position"]
            _wa = _m372.radians(_yaw372(_w))
            _he = _w["Shapes"][0]["HalfExtents"]
            _dir = (_m372.cos(_wa), _m372.sin(_wa)) if _he["X"] >= _he["Y"] else (-_m372.sin(_wa), _m372.cos(_wa))
            _Xc = (_wb["X"] - _ox) * _xh[0] + (_wb["Y"] - _oy) * _xh[1]
            _Yc = (_wb["X"] - _ox) * _tx + (_wb["Y"] - _oy) * _ty
            _dX, _dY = _dir[0] * _xh[0] + _dir[1] * _xh[1], _dir[0] * _tx + _dir[1] * _ty
            if abs(_dY) < 1e-6:
                continue
            _slope = _dX / _dY
            _fits.append((abs(_Xc + (_MST.PH_WALL["y0"] - _Yc) * _slope - _MST.PH_WALL["x0"]),
                          _Xc + (_MST.PH_WALL["y0"] - _Yc) * _slope, _slope))
        _fits.sort()
        _x_at, _slope = _fits[0][1], _fits[0][2]
        assert abs(_x_at - _MST.PH_WALL["x0"]) < 0.01 and abs(_slope - _MST.PH_WALL["slope"]) < 0.002, (_sid, _fits)
        _rec["wall"] = [round(_x_at, 4), round(_slope, 5)]
        _key = "cp_stair_ph"
    else:
        _key = "cp_stair_sr"
    _rec["model"] = _key
    _rec["oid"] = p.mesh(custom29(_key), (_ox, _oy, _oz), yaw=_yaw, name="%s stair frame (r37.2)" % _sid)
    for _oid in _by372[_sid]["balustrade"]:
        _del372(p, _oid, "stair balustrade")
    STAIRS372["straight"].append(_rec)
# the server room's spiral stair: the model at the dome's middle on its floor, axes the world's
_SP = _MST.SPIRAL
_SR15 = R15_LAYOUT["server_room"]
assert abs(_SR15["stairs"]["a0"] - _SP["a0"]) < 1e-6 and abs(_SR15["stairs"]["a1"] - _SP["a1"]) < 1e-6 and \
    abs(_SR15["stairs"]["r"][0] - _SP["r0"]) < 1e-6 and abs(_SR15["stairs"]["r"][1] - _SP["r1"]) < 1e-6 and \
    _SR15["stairs"]["steps"] == _SP["steps"] and abs(_SR15["stairs"]["rise"] - _SP["rise"]) < 1e-6 and \
    abs(_SR15["landing"][0] - _SP["landing"][0]) < 1e-6 and abs(_SR15["landing"][1] - _SP["landing"][1]) < 1e-6, _SR15
_spt = [o_ for o_ in p.added.values() if o_.get("Name") == "server room stair tread"]
assert len(_spt) == _SP["steps"], len(_spt)
_z0sp = min(o_["Transform"]["Position"]["Z"] for o_ in _spt) - _SP["rise"]         # the first tread's top, a rise down
assert abs(_z0sp - ADMIN_Z) < 0.02, (_z0sp, ADMIN_Z)
STAIRS372["spiral"] = {"x": CX, "y": CY, "z": ADMIN_Z, "yaw": 0.0, "model": "cp_stair_spiral",
                       "oid": p.mesh(custom29("cp_stair_spiral"), (CX, CY, ADMIN_Z), yaw=0.0, name="server room stair frame (r37.2)")}
for _nm in ("server room stair tread", "server room stair underside", "server room stair railing", "server room landing",
            "server room landing underside"):
    for _oid in [k_ for k_, o_ in p.added.items() if o_.get("Name") == _nm]:
        _del372(p, _oid, _nm)
assert STAIRS372["deleted"].get("stair balustrade") == 35 * 8 + 8 * 16, STAIRS372["deleted"]
assert STAIRS372["deleted"].get("server room stair railing") == 80 and STAIRS372["deleted"].get("server room landing") == 1, \
    STAIRS372["deleted"]
R372_LAYOUT["stairs"] = STAIRS372
R372_LAYOUT["stairs_spec"] = _MST.SPEC
_log372("staircases closed: %d straight (%d mansions', %d residences'), the spiral; removed %s" % (
    len(STAIRS372["straight"]), sum(1 for r_ in STAIRS372["straight"] if r_["id"].startswith("PH")),
    sum(1 for r_ in STAIRS372["straight"] if r_["id"].startswith("SR")), STAIRS372["deleted"]))

# ================================================================================================ 4. the dome
R372_LAYOUT["dome"] = {"lounge_th": -135.0, "dj_beams": sum(1 for o_ in p.added.values() if o_.get("Name") == "dj booth light beam"),
                       "baubles": [list(b_) for b_ in XM29.get("baubles", [])]}
assert R372_LAYOUT["dome"]["dj_beams"] == 0
_log372("the dome: the view lounge at -135, no DJ beam cones, the inner baubles under the crown's ceiling")
p.folder_id = _saved_folder372
