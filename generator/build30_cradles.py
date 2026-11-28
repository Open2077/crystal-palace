# build30_cradles (r30; exec'd by build5.py after build30_theater.py -- design frame): THE SKY PORT'S DOCKING BERTHS.
#
# The owner (2026-11-28): "now add some braces for support to the 3 rocket ship shuttles at the top of skydeck", "make
# sure the brace strucure is attached to something on both ends one end the shuttle the other the palace", "also add
# hydralicus so we can sell the moving brace idea for the shuttles if they ever take off in the future as a new design
# we add", "make the docking station for the shuttles look more over all like a docking station to".
# Each of the three docked Orbital Air ships gets a berth (generator/models/m_cradles.py: one model for the three, every
# contact a ray in NCWE Studio): five hydraulic launch clamps from the station's dish up to its boosters, an aft and a
# forward service tower beside it, each with a hydraulic swing arm on the hull's flank and a hammerhead boom over it
# holding a hydraulic top clamp on the ship's back, DOCK n signs, lamps and a red beacon on each tower; the floodlights
# and the beacons' lights are elements here. In the palace's own project: nobody walks there (no collision), it is one
# object and 18 lights.
import math as _m30c
import sys as _sys30c

_sys30c.path.insert(0, os.path.join(os.path.dirname(os.path.abspath("build5.py")), "models"))
import m_cradles as _MC  # noqa: E402

_SHIFT30C = (0.0, 15500.0, 11000.0)            # build5_shift.py's SHIFT (asserted there against the layout)
_O30C = (_MC.ORIGIN[0] - _SHIFT30C[0], _MC.ORIGIN[1] - _SHIFT30C[1], _MC.ORIGIN[2] - _SHIFT30C[2])
assert abs(_O30C[0] - CX) < 1e-6 and abs(_O30C[1] - CY) < 1e-6, ("the berths' origin is the station's axis", _O30C, CX, CY)
_f30c = p.folder("CP Sky Port docking berths (r30)", "#9AA6B4")
_cr30 = p.mesh(custom29("cp_skyport_cradles"), _O30C, name="sky port docking berths")
# the ships the survey was made against are where it says (dock 1 in this project, docks 2 and 3 in the Sky Port's)
_ships30c = {}
for _prj in (p, SKYPORT_P):
    for _o in _prj.added.values():
        _nm = _o.get("Name") or ""
        if _nm.startswith("NCX ship chassis"):
            _pos = _o["Transform"]["Position"]
            _n = 1 if "(dock" not in _nm else int(_nm.split("(dock ")[1].rstrip(")"))
            _ships30c[_n] = (_pos["X"] + _SHIFT30C[0], _pos["Y"] + _SHIFT30C[1])
assert sorted(_ships30c) == [1, 2, 3], _ships30c
for _n, (_sx, _sy) in _ships30c.items():
    _wx, _wy = _MC.SHIPS[_n][0]
    assert abs(_sx - _wx) < 0.05 and abs(_sy - _wy) < 0.05, ("ship %d moved since the berths' survey" % _n, (_sx, _sy), (_wx, _wy))
# the model's own build (deterministic) gives its lamps and beacons and the report of every footing and contact
_MC.build_all()
for _line in _MC.report_lines():
    print("build30: berths: " + _line)
_lights30c = {"flood": 0, "beacon": 0}
for _n in sorted(_MC.LIGHTS):
    for _l in _MC.LIGHTS[_n]:
        _q = (float(_l["pos"][0]) - _SHIFT30C[0], float(_l["pos"][1]) - _SHIFT30C[1], float(_l["pos"][2]) - _SHIFT30C[2])
        if _l["kind"] == "flood":
            _ax, _ay, _az = (float(v_) for v_ in _l["aim"])
            _yaw = _m30c.degrees(_m30c.atan2(-_ax, _ay))          # NCWE: 0 looks along +y, 90 along -x
            _pitch = _m30c.degrees(_m30c.asin(max(-1.0, min(1.0, _az))))
            p.light(_q, 3200, 26, temp=5600, spot=True, yaw=round(_yaw, 2), pitch=round(_pitch, 2), inner=28, outer=55,
                    name="dock %d %s tower flood" % (_n, _l["tower"]))
        else:
            p.light(_q, 260, 6, color=(1.0, 0.12, 0.08), name="dock %d %s tower beacon" % (_n, _l["tower"]))
        _lights30c[_l["kind"]] += 1
assert _lights30c == {"flood": 12, "beacon": 6}, _lights30c
R30_LAYOUT["cradles"] = {
    "origin": list(_O30C), "lights": _lights30c,
    "docks": {str(_n): {"ship": {"p": [float(v_) for v_ in _MC.SHIPS[_n][0]], "axis": [float(v_) for v_ in _MC.SHIPS[_n][1]]},
                        "clamps": {k_: {"footing": c_["footing"], "pad_top": c_["pad_top"],
                                        "pad_into_hull": c_["pad_into_hull"]}
                                   for k_, c_ in _MC.REPORT[_n]["clamps"].items()},
                        "towers": {k_: {"centre": [round(float(v_), 3) for v_ in _MC.Frame(_n).w(_MC.TOWERS[k_]["t"],
                                                                                              _MC.TOWERS[k_]["e"], 0.0)[:2]],
                                        "footing": t_["footing"], "arm_pad_e": t_["arm"]["pad_e"],
                                        "arm_into_hull": t_["arm"]["pad_into_hull"],
                                        "top_clamp_pad": t_["top_clamp"]["pad_under"],
                                        "top_into_hull": t_["top_clamp"]["pad_into_hull"]}
                                   for k_, t_ in _MC.REPORT[_n]["towers"].items()}}
              for _n in sorted(_MC.REPORT)}}
print("build30: the Sky Port's docking berths: one model at the axis -- %d launch clamps, %d service towers (arms, "
      "booms, top clamps), %d floodlights and %d beacons"
      % (sum(len(v_["clamps"]) for v_ in _MC.REPORT.values()), sum(len(v_["towers"]) for v_ in _MC.REPORT.values()),
         _lights30c["flood"], _lights30c["beacon"]))
