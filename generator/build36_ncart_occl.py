# build36_ncart_occl (r36; exec'd by build5.py after build31's nc31_occluders_off -- design frame): NO OCCLUDER ROUND THE
# NCART STATIONS.
#
# The owner (2026-12-01): "there is still some occluders around the ncart stations find all of em and remove". r31 took
# the occluders off every mesh of the NCART project (the tunnels, the platforms, the halls' furniture); the palace's own
# meshes round the stations kept the game's default -- the mesh's own occluder: the penthouse halls' walls and glass, the
# casino ring's walls over the booths, the floors over the platforms, the accent strips. Where one of them hides more
# than it shows (a glass wall, a module cut to size or scaled down, a floor over a hall's stairs), what is behind it --
# the train, the platform, the stairs -- vanished as the player looked. Now every mesh of every project within reach of
# a station has none: the platform (30 m round three points along it), its entrance (the door, the booth, the lift's
# foot and three points down the shaft: 20..25 m), within 15 m up or down. The NCART project's own: none already (r31).
# It runs after every other build step (build5.py: last before the shift), so the Medbay's rooms, the Palace Core, the
# speakers, the opera and the Sky Port's meshes added late are covered too; the places go to the layout for the checks.
import math as _m36

_NC36 = R29_LAYOUT["ncart"]
_pts36 = []
for _s in _NC36["stations"]:
    _ox, _oy = _s["o"]
    _ux, _uy = _s["u"]
    _nx, _ny = _s["n"]
    _pl = _s["platform"]
    _tm = (_pl["t0"] + _pl["t1"]) / 2.0
    for _sv in (_pl["s0"], (_pl["s0"] + _pl["s1"]) / 2.0, _pl["s1"]):
        _pts36.append((_ox + _ux * _sv + _nx * _tm, _oy + _uy * _sv + _ny * _tm, _pl["z"], 30.0))
for _sid, _e in _NC36["entrances"].items():
    for _key in ("door_pos", "booth", "foot"):
        if _e.get(_key):
            _pts36.append((_e[_key][0], _e[_key][1], _e[_key][2], 25.0))
    if _e.get("door_pos") and _e.get("foot"):
        _a, _b = _e["door_pos"], _e["foot"]
        for _k in range(1, 4):
            _f = _k / 4.0
            _pts36.append((_a[0] + (_b[0] - _a[0]) * _f, _a[1] + (_b[1] - _a[1]) * _f, _a[2] + (_b[2] - _a[2]) * _f, 20.0))
assert len(_pts36) >= 3 * len(_NC36["stations"]) + 3 * len(_NC36["entrances"]), len(_pts36)
_NONE36 = {"Type": "None", "AutohideScale": 255}


def _near36(x, y, z):
    for px, py, pz, r in _pts36:
        if abs(z - pz) < 15.0 and (x - px) ** 2 + (y - py) ** 2 < r * r:
            return True
    return False


R36_OCCL = {}
for _nm36, _pp36 in (("station", p), ("casino", CASINO_P), ("lights", LIGHTS_P), ("ncart", NCART_P),
                     ("skyport", globals().get("SKYPORT_P")), ("xmas", globals().get("XMAS_P")),
                     ("theater", globals().get("THEATER_P"))):
    if _pp36 is None:
        continue
    _n, _was = 0, 0
    for _o in _pp36.added.values():
        if not isinstance(_o, dict) or "Mesh" not in _o:
            continue
        _q = _o["Transform"]["Position"]
        if _near36(_q["X"], _q["Y"], _q["Z"]):
            if _o.get("Occluder") == _NONE36:
                _was += 1
            else:
                _o["Occluder"] = dict(_NONE36)
                _n += 1
    R36_OCCL[_nm36] = {"off": _n, "already": _was}
R29_LAYOUT["ncart"]["occluders36"] = {"points": len(_pts36), "projects": R36_OCCL, "dz": 15.0,
                                      "near": [[round(v_, 3) for v_ in q_] for q_ in _pts36]}   # design frame
print("build36: no occluder round the NCART stations (%d places): %s" % (
    len(_pts36), ", ".join("%s %d (+%d already)" % (k_, v_["off"], v_["already"]) for k_, v_ in R36_OCCL.items())))
