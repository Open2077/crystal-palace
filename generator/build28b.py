# build28b (r28b; exec'd by build5.py after build28.py, before the shift -- design frame): THE PALACE'S CCTV.
#   * security cameras all round the palace (corpo_security_camera_a_indoor, as on the maintenance level and r28's
#     checkpoint bands), one in each of sixteen areas, each on a wall (its bracket against it) or under a ceiling,
#     looking along its hall: the Sky Port's three checkpoints (r28's camera on each sign band's arrival face, east of
#     the gates, watching the queue lanes), the round Sky Deck (on a column between docks 1 and 2, looking at the lift
#     core), the Galleria, the Palace Cinema (over its back, at the screen), the Sky Garden, the casino ring's two
#     casinos, the Sky Lounge, the Terrarium, the Snow Realm, the Arms Market, the Food Hall, the Grand Hotel's lobby and
#     the resort's pool deck (from the Sky Bar's end).
#     Each camera's lens pose goes to the layout (r28b.cctv.cameras): crystal_palace's server/cctv.lua makes a render
#     camera of Open77's open77_remote_camera service at each lens. The poses were chosen in NCWE Studio from the view
#     each one gives (the Studio camera at the lens, 70-72 degrees), the mounts with rays (the wall's face and normal).
#   * six screens in the middle of the monitoring office's video wall (the fourth row, columns 8..13: PH13..PH18) are
#     the CCTV's: their labels read CCTV 1..6 / LIVE; the live panels lie over them (r28b.cctv.screens: each screen's
#     face, 1.12 x 0.63 m, and its normal into the room), numbered left to right as the operator desks see them.
# All in the station's project (the Sky Port's own project is untouched). Deterministic: no random choices.
import math as _m28b

R28B_LOG = []


def _log28b(*a):
    R28B_LOG.append(" ".join(str(x) for x in a))


SHIFT28B = (0.0, 15500.0, 11000.0)            # build5_shift's: the poses below were measured in the shifted world
CAMERA28B = "base\\environment\\decoration\\electronics\\security\\corpo_security_camera\\corpo_security_camera_a_indoor.mesh"
BRACKET28B = 0.085                            # the mesh's bracket (its local +x end) this far from the wall face
DROP28B = 0.25                                # the render camera this far under the mesh's pivot ...
AHEAD28B = 0.65                               # ... and this far ahead of it (in front of the lens and its glass)


def _d28b(x, y, z):
    """A point measured in the shifted world, in the design frame."""
    return (x - SHIFT28B[0], y - SHIFT28B[1], z - SHIFT28B[2])


def _fwd28b(heading):
    h = _m28b.radians(heading)
    return (-_m28b.sin(h), _m28b.cos(h))


# id, name, sector, (mount: "wall", wall x, y measured, normal into the room) or ("ceiling", x, y, ceiling z), pivot z,
# heading, pitch, fov -- all measured in the shifted world (NCWE Studio)
CCTV28B = [
    ("CAM05", "Galleria", "W2", ("wall", -14984.0, 10244.995, (0.054, -0.999)), 15121.05, 135.0, -17.0, 72.0),
    ("CAM06", "Palace Cinema", "W1", ("wall", -14982.0, 10276.731, (0.1, -0.995)), 14925.25, 172.0, -14.0, 72.0),
    ("CAM07", "Sky Garden", "W3", ("wall", -14988.0, 10269.52, (0.071, -0.997)), 15255.05, 162.0, -17.0, 72.0),
    ("CAM08", "West Casino", "L2", ("wall", -15267.052, 10170.332, (0.776, -0.631)), 15047.85, -129.0, -17.0, 70.0),
    ("CAM09", "East Casino", "L3", ("wall", -14733.262, 10170.096, (-0.779, -0.627)), 15047.85, 129.0, -17.0, 70.0),
    ("CAM10", "Sky Lounge", "L5", ("wall", -14733.219, 10170.113, (0.778, 0.629)), 15047.85, -48.0, -17.0, 70.0),
    ("CAM11", "Terrarium", "L6", ("wall", -14632.426, 10287.461, (0.505, 0.863)), 15048.05, -27.0, -17.0, 70.0),
    ("CAM12", "Snow Realm", "L10", ("wall", -14733.641, 10828.414, (0.766, -0.643)), 15048.45, -128.0, -17.0, 70.0),
    ("CAM13", "Arms Market", "L9", ("wall", -14732.873, 10829.432, (-0.753, 0.659)), 15047.25, 50.0, -16.0, 70.0),
    ("CAM14", "Food Hall", "L8", ("wall", -15266.928, 10829.629, (0.786, 0.619)), 15047.25, -50.0, -16.0, 70.0),
    ("CAM15", "Grand Hotel lobby", "U6", ("wall", -14954.913, 10928.965, (-0.995, 0.096)), 15198.6, 95.0, -15.0, 72.0),
    ("CAM16", "Pool deck and Sky Bar", "U2", ("wall", -14632.911, 10287.69, (-0.489, -0.873)), 15198.45, 152.0, -17.0, 70.0),
]
CCTV28B_CAMS = []                             # the layout's cameras (design frame), in id order
CCTV28B_MESHES = 0
p.folder("CP CCTV (r28b)", "#5B6B7C")


def _cam28b(cid, name, sector, lens, heading, pitch, fov, mount):
    CCTV28B_CAMS.append({"id": cid, "name": name, "sector": sector, "x": round(lens[0], 3), "y": round(lens[1], 3),
                         "z": round(lens[2], 3), "yaw": round(heading, 3), "pitch": round(pitch, 3), "fov": fov,
                         "mount": mount})


# ---- 1. the Sky Port's three checkpoints: r28's camera on each band's arrival face, east of the gates (w +3.6), its
# lens to the lanes (dock 1: south, tilted 20 degrees down); docks 2 and 3 turned with their docks
_bz28b = DECK_Z + CP28["band"]["z0"] + 0.02
for _k, _dr28b in enumerate(DOCK_ROT28):
    _px, _py = rot_xy28(*cpxy28(BAND_FACE28["arrivals"] + 0.05, 3.6), _dr28b)
    _hd = (180.0 + _dr28b + 180.0) % 360.0 - 180.0         # -180..180
    _fx, _fy = _fwd28b(_hd)
    _n28b = sum(1 for o in SKYPORT_P.added.values() if (o.get("Name") or "").startswith("checkpoint security camera") and
                _m28b.hypot(obj_pos(o)[0] - _px, obj_pos(o)[1] - _py) < 0.02 and abs(obj_pos(o)[2] - _bz28b) < 0.02)
    assert _n28b == 1, ("dock %d's checkpoint camera" % (_k + 1), _n28b)
    _cam28b("CAM%02d" % (_k + 1), "Sky Port - dock %d checkpoint" % (_k + 1), ("T1", "T1", "T1")[_k],
            (_px + _fx * AHEAD28B, _py + _fy * AHEAD28B, _bz28b - DROP28B), _hd, -20.0, 70.0, "r28 band camera")

# ---- 2. the round Sky Deck: on the column at -33 degrees (between docks 1 and 2), its bracket on the column's inner
# face (r 32.5), looking at the lift core
_a28b = -33.0
assert any(abs(((PHI0_28 + 18.0 * j_) - _a28b + 180.0) % 360.0 - 180.0) < 1e-6 for j_ in range(20)), "no column at -33"
_rf28b = R28 - 0.5 - BRACKET28B
_px, _py = P(_a28b, _rf28b)
_ny = (-_m28b.cos(_m28b.radians(_a28b)), -_m28b.sin(_m28b.radians(_a28b)))
_hd = _m28b.degrees(_m28b.atan2(-_ny[0], _ny[1]))
_pz = DECK_Z + 3.8
p.mesh(CAMERA28B, (_px, _py, _pz), yaw=_m28b.degrees(_m28b.atan2(-_ny[1], -_ny[0])), roll=-12.0, name="cctv camera")
CCTV28B_MESHES += 1
_cam28b("CAM04", "Sky Deck lobby", "T1", (_px + _ny[0] * AHEAD28B, _py + _ny[1] * AHEAD28B, _pz - DROP28B), _hd, -12.0,
        72.0, "column")

# ---- 3. the halls: a camera on a wall (its bracket against the face, measured with a ray) or under a ceiling
for (_cid, _nm, _sec, _mt, _pzs, _hd, _pt, _fov) in CCTV28B:
    _fx, _fy = _fwd28b(_hd)
    if _mt[0] == "wall":
        _wx, _wy, _z0 = _d28b(_mt[1], _mt[2], _pzs)
        _nx, _ny2 = _mt[3]
        _l = _m28b.hypot(_nx, _ny2)
        _nx, _ny2 = _nx / _l, _ny2 / _l
        # the lens may look across the room, never back into the wall it hangs on
        assert _fx * _nx + _fy * _ny2 > 0.55, (_cid, "looks too far along its wall", _fx * _nx + _fy * _ny2)
        _px, _py = _wx + _nx * BRACKET28B, _wy + _ny2 * BRACKET28B
    else:
        _px, _py, _cz = _d28b(_mt[1], _mt[2], _mt[3])
        _z0 = _d28b(0, 0, _pzs)[2]
        assert _z0 < _cz, (_cid, "the pivot above its ceiling")
    p.mesh(CAMERA28B, (_px, _py, _z0), yaw=_m28b.degrees(_m28b.atan2(-_fy, -_fx)), roll=_pt, name="cctv camera")
    CCTV28B_MESHES += 1
    _cam28b(_cid, _nm, _sec, (_px + _fx * AHEAD28B, _py + _fy * AHEAD28B, _z0 - DROP28B), _hd, _pt, _fov, _mt[0])
# ---- 3b. r36: the maintenance level's three security cameras (build18's, under its ceiling: the lobby, the corridor,
# the security office) are the CCTV's too (CAM17..19, sector MT) -- "MAKE SCREENS WORK FOR CAMERAS DOWN HERE TOO"
_mtc28b = R18_LAYOUT.get("cameras", [])
assert [c_["area"] for c_ in _mtc28b] == ["lobby", "corridor", "security office"], _mtc28b
for _k, _c in enumerate(_mtc28b):
    _bx, _by = _m28b.cos(_m28b.radians(_c["yaw"])), _m28b.sin(_m28b.radians(_c["yaw"]))    # the bracket's way
    _fx, _fy = -_bx, -_by                                                                    # the lens's
    _hd = _m28b.degrees(_m28b.atan2(-_fx, _fy))
    _cam28b("CAM%02d" % (17 + _k), "Maintenance %s" % _c["area"], "MT",
            (_c["x"] + _fx * AHEAD28B, _c["y"] + _fy * AHEAD28B, _c["z"] - DROP28B), _hd, _c["pitch"], 72.0, "ceiling (r18)")
CCTV28B_CAMS.sort(key=lambda c_: c_["id"])
assert [c_["id"] for c_ in CCTV28B_CAMS] == ["CAM%02d" % (i_ + 1) for i_ in range(len(CCTV28B_CAMS))], "camera ids"
assert len(set(c_["sector"] for c_ in CCTV28B_CAMS)) >= 12, "the cameras in at least 12 areas"

# ---- 4. the video wall's six CCTV screens: the fourth row's middle six (columns 8..13), relabelled CCTV 1..6
_mo28b = R15_LAYOUT["monitoring"]
_row28b = [s_ for s_ in _mo28b["screens"][60:80]]
assert [s_["id"] for s_ in _row28b[7:13]] == ["PH13", "PH14", "PH15", "PH16", "PH17", "PH18"], [s_["id"] for s_ in _row28b[7:13]]
CCTV28B_SCREENS = []
p.folder("CP T2 Monitoring office", "#4FA3FF")
_gone28b = 0
# numbered left to right as the desks see them: angles grow to the left, so CCTV 1 is the slot of the highest angle
for _i, _s in enumerate(reversed(_row28b[7:13])):
    _lx, _ly = P(_s["th"], MO_R - 0.04)
    _old = [k for k, o in p.added.items() if (o.get("Name") or "").startswith("monitoring label ") and
            _m28b.hypot(obj_pos(o)[0] - _lx, obj_pos(o)[1] - _ly) < 0.6 and
            min(abs(obj_pos(o)[2] - (_s["z"] - 0.115)), abs(obj_pos(o)[2] - (_s["z"] - 0.2))) < 0.002]
    assert 4 <= len(_old) <= 30, ("the labels of " + _s["id"], len(_old))
    for _k in _old:
        p.delete(_k)
    _gone28b += len(_old)
    plate_text("CCTV %d" % (_i + 1), _lx, _ly, _s["z"] - 0.115, _s["th"] + 90.0, scale=0.34, app=GLOW, name="monitoring label")
    plate_text("LIVE", _lx, _ly, _s["z"] - 0.2, _s["th"] + 90.0, scale=0.2, app=GLOW, name="monitoring label")
    # the screen's face: the wall screen's plane (r MO_R, measured), its middle 0.315 m over its bottom
    _cx, _cy = P(_s["th"], MO_R)
    _t = _m28b.radians(_s["th"])
    CCTV28B_SCREENS.append({"n": _i + 1, "was": _s["id"], "th": _s["th"], "x": round(_cx, 3), "y": round(_cy, 3),
                            "z": round(_s["z"] + 0.315, 3), "nx": round(-_m28b.cos(_t), 6), "ny": round(-_m28b.sin(_t), 6),
                            "nz": 0.0, "w": 1.12, "h": 0.63})
    _s.update({"id": "CCTV%d" % (_i + 1), "label": "CCTV %d LIVE" % (_i + 1), "was": _s["id"]})
for _s in CCTV28B_SCREENS:
    _s["wall"] = "dome"
# r36 (the owner: "MAKE SCREENS WORK FOR CAMERAS DOWN HERE TOO"): the maintenance level's security office -- the middle
# two columns of its camera wall (six screens, CCTV 7..12, numbered left to right as the desk sees them: the wall faces
# east, so left is north) carry the cameras too, for staff in the maintenance level (sector MT); its prompt (E: the CCTV
# view, client/cctv.lua) works there as at the dome's wall
_mw28b = [s_ for s_ in R18_LAYOUT.get("camera_wall", []) if s_["col"] in (1, 2)]
assert len(_mw28b) == 6, len(_mw28b)
_mw28b.sort(key=lambda s_: (-s_["z"], -s_["y"]))
for _i, _s in enumerate(_mw28b):
    CCTV28B_SCREENS.append({"n": 7 + _i, "was": "MT wall %d/%d" % (_s["col"] + 1, _s["row"] + 1), "x": _s["x"], "y": _s["y"],
                            "z": _s["z"], "nx": _s["nx"], "ny": _s["ny"], "nz": 0.0, "w": _s["w"], "h": _s["h"],
                            "wall": "maintenance"})
CCTV28B_WALLS = {"dome": ["T2", "T2M", "T2S"], "maintenance": ["MT"]}
p.folder("CP CCTV (r28b)", "#5B6B7C")

# r28b.2: each camera's body spot (where a player's body waits while they watch it from far away: the CCTV view),
# found in the finished world by generator/cctv_bodies.py and kept in generator/cctv_bodies.json (design frame)
import json as _json28b
import os as _os28b
_bp28b = "cctv_bodies.json" if _os28b.path.exists("cctv_bodies.json") else _os28b.path.join("generator", "cctv_bodies.json")
_bodies28b = _json28b.load(open(_bp28b)) if _os28b.path.exists(_bp28b) else {}
for _c in CCTV28B_CAMS:
    if _c["id"] in _bodies28b:
        _c["body"] = _bodies28b[_c["id"]]
R28B_LAYOUT = {"cctv": {"cameras": CCTV28B_CAMS, "screens": CCTV28B_SCREENS, "walls": CCTV28B_WALLS, "meshes": CCTV28B_MESHES,
                        "mesh": CAMERA28B, "ahead": AHEAD28B, "drop": DROP28B, "bracket": BRACKET28B}}
_log28b("cctv: %d cameras (%d new camera meshes; the 3 checkpoints' are r28's), %d screens relabelled (%d old label letters out)"
        % (len(CCTV28B_CAMS), CCTV28B_MESHES, len(CCTV28B_SCREENS), _gone28b))
for _c in CCTV28B_CAMS:
    _log28b("  %s %-28s %-4s lens %.2f %.2f %.2f yaw %.1f pitch %.1f fov %.0f (%s)" % (_c["id"], _c["name"], _c["sector"],
            _c["x"], _c["y"], _c["z"], _c["yaw"], _c["pitch"], _c["fov"], _c["mount"]))
print("r28b:", "\n  ".join(R28B_LOG))
