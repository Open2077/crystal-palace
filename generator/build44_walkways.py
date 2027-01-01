# build44_walkways.py (r44; exec'd by build5.py between build44_seats.py and build44_station.py -- design frame): MOVING WALKWAYS.
#
# A player (2026-12-31): "Add airport-style moving walkways". The palace's ten long straight bridges and spokes -- 190 to
# 417 m of walking each -- get one down their middle: two belts side by side, keep right, slow at the ends and 5 m/s in
# between (models/m_walkway.py). They stand on the floors as these are, over the red runners; 1.5 m stay free on either
# side of them beside the benches, the boards and the posters. Who stands on a belt is carried by the scripts
# (client/walkways.lua; in the single-player twin Walkways.reds): the lanes they need go to the layout (r44.walkways).
# Everything is in the Sky Port's project, as the station outside.
import math as _m44

import m_walkway as MW44          # noqa: E402

SKYPORT_P.folder("CP r44 Moving walkways")
# id, name, its foot at the core's end, the way it runs, its length, the floor, the signs at its far and its core end
_WALK44 = [
    ("C1", "casino ring spoke, south", (-14997.5, -5022.0), (0, -1), 378.0, 4055.0, "CASINO RING", "LIFTS"),
    ("C2", "resort ring spoke, south", (-14997.5, -5022.0), (0, -1), 378.0, 4192.0, "RESORT RING", "LIFTS"),
    ("C3", "cinema bridge", (-14997.5, -5056.0), (0, -1), 156.0, 3918.0, "CINEMA", "LIFTS"),
    ("C4", "galleria bridge", (-14997.5, -5022.0), (0, -1), 224.0, 4116.0, "GALLERIA", "LIFTS"),
    ("C5", "sky garden bridge", (-14997.5, -5022.0), (0, -1), 198.0, 4250.0, "SKY GARDEN", "LIFTS"),
    ("C7", "casino ring spoke, north", (-15002.5, -4986.0), (0, 1), 384.0, 4055.0, "NORTH HALL", "LIFTS"),
    ("C8", "resort ring spoke, north", (-14995.5, -4980.0), (0, 1), 378.0, 4192.0, "GRAND HOTEL", "LIFTS"),
    ("C9", "penthouse bridge, north", (-14997.5, -4980.0), (0, 1), 193.0, 3918.0, "PENTHOUSES", "LIFTS"),
    ("CE", "penthouse bridge, east", (-14977.0, -5000.0), (1, 0), 191.0, 3918.0, "PENTHOUSES", "LIFTS"),
    ("CW", "penthouse bridge, west", (-15022.0, -5000.0), (-1, 0), 192.0, 3918.0, "PENTHOUSES", "LIFTS"),
]
WALKWAYS44 = []
_n44w = 0
for _id, _what, _a, _d, _len, _z, _far, _near in _WALK44:
    _yaw = _m44.degrees(_m44.atan2(_d[1], _d[0])) - 90.0        # the modules run along their own +y
    _at = lambda s, x=0.0: (_a[0] + _d[0] * s + _d[1] * x, _a[1] + _d[1] * s - _d[0] * x, _z)
    _nm = "walkway %s " % _id
    for _s, _y, _sg in ((0.0, _yaw, _far), (_len, _yaw + 180.0, _near)):
        SKYPORT_P.mesh(custom29("cp_walkway_end"), _at(_s), yaw=_y, name=_nm + "end")
        SKYPORT_P.mesh(custom29("cp_walkway_sign_" + _sg.lower().replace(" ", "_")), _at(_s), yaw=_y, name=_nm + "sign " + _sg)
        _in = MW44.END if _s == 0.0 else _len - MW44.END
        SKYPORT_P.mesh(custom29("cp_walkway_ramp"), _at(_in), yaw=_y, name=_nm + "ramp")
        for _x in (-1.80, 1.80):                            # the gantry's posts
            _p = _at(1.0 if _s == 0.0 else _len - 1.0, _x)
            SKYPORT_P.box((_p[0], _p[1], _z + 1.43), (0.14, 0.14, 2.86), yaw=_yaw, name=_nm + "gantry post")
        _n44w += 3
    _free = _len - 2 * (MW44.END + MW44.RAMP)
    _k = max(1, int(round(_free / MW44.MID)))
    _one = _free / _k
    assert 0.9 < _one / MW44.MID < 1.1, (_id, _one)
    for _i in range(_k):
        SKYPORT_P.mesh(custom29("cp_walkway_mid"), _at(MW44.END + MW44.RAMP + _one * _i), yaw=_yaw, scale=(1, _one / MW44.MID, 1), name=_nm + "belt")
        _n44w += 1
    # the balustrades are solid: three rows from newel to newel (boxes of at most 60 m)
    _l = _len - 2 * MW44.NEWEL
    _b = int(_m44.ceil(_l / 60.0))
    for _x, _w in ((0.0, 0.26), (-MW44.GLASS_OUT, 0.11), (MW44.GLASS_OUT, 0.11)):
        for _i in range(_b):
            _p = _at(MW44.NEWEL + _l * (_i + 0.5) / _b, _x)
            SKYPORT_P.box((_p[0], _p[1], _z + 0.51), (_w, _l / _b, 1.02), yaw=_yaw, name=_nm + "balustrade")
    WALKWAYS44.append({"id": _id, "what": _what, "a": [_a[0], _a[1], _z], "d": list(_d), "length": _len, "comb": MW44.COMB, "in": MW44.IN, "out": MW44.OUT,
                       "far": _far, "near": _near, "belts": _k + 4})
# what one hears of them: a soft hum every 30 m (one of the game's own emitters, as build23's waterfalls are)
_HUM44 = {"Hash": 607879897067389541, "Path": "base\\worlds\\03_night_city\\_compiled\\default\\exterior_-43_-26_-1_0.streamingsector",
          "Fingerprint": "24FC6135F7E776527BB8FC5E37A535F395BD08C55ABD6E2682EDFA4572F20F14"}
SKYPORT_P.d.setdefault("Sources", {})[str(_HUM44["Hash"])] = dict(_HUM44)
_n44h = 0
for _w in WALKWAYS44:
    _k = max(2, int(round((_w["length"] - 2 * MW44.COMB) / 30.0)) + 1)
    for _i in range(_k):
        _s = MW44.COMB + (_w["length"] - 2 * MW44.COMB) * _i / (_k - 1)
        _e = SKYPORT_P._element("walkway %s hum" % _w["id"], {"Kind": 3, "Radius": 14, "SoundEvent": "dev_fan_factory_17_jet_med_quiet"},
                                (_w["a"][0] + _w["d"][0] * _s, _w["a"][1] + _w["d"][1] * _s, _w["a"][2] + 0.1))
        SKYPORT_P.elements[_e]["Template"] = {"Sector": dict(_HUM44), "NodeIndex": 25, "PlacementIndex": 72, "InstanceIndex": -1, "PlacementId": 2007976903088,
                                              "NodeType": "worldStaticSoundEmitterNode", "ExpectedNodes": 168, "ExpectedInstances": 0}
        _n44h += 1
for _o44 in SKYPORT_P.added.values():                       # (build36_ncart_occl.py's rule: nothing near a station hides anything)
    if (_o44.get("Name") or "").startswith("walkway "):
        _o44["Occluder"] = {"Type": "None", "AutohideScale": 255}
R44 = globals().get("R44") or {}
R44["walkways"] = {"list": WALKWAYS44, "speeds": MW44.SPEEDS, "end": MW44.END, "ramp": MW44.RAMP, "edge": MW44.EDGE}
print("build44: %d moving walkways, %d m of belt, %d pieces, %d hums" % (len(WALKWAYS44), 2 * sum(w_["length"] for w_ in WALKWAYS44), _n44w, _n44h))
