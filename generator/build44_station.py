# build44_station.py (r44; exec'd by build5.py after every other step, before the shift -- design frame): THE FINISHED
# STATION OUTSIDE.
#
# The hull was the game's unfinished stand-in (orbital_station_a.mesh: one grey placeholder material, no textures). It goes;
# in its place come the game's own finished parts (models/m_station.py PARTS: twenty-four placings), the five ring hulls
# round our rooms as the palace's own plated models, the belts of screens round the two big ones (models/m_ads.py) and the Sky
# Port's apron under the three docked ships. All of it is in the Sky Port's project: the main one is close to Studio's 64 MiB.
#
#   data/r44_boxes.json     what has to stay clear (the rooms, walkways, lifts and tracks the earlier steps cut: CUTS),
#                           written here
#   data/r44_station.json   written by models/m_station.py from those boxes: which boxes each of the game's parts is cut with
#   data/r44_sheets.json    written by models/m_hulltex.py: the palace's own surface sheets (pictures by what is in them)
# When a later build moves a room the boxes change, and the build stops here: run models/pack44.py, then build again.
import hashlib as _hl44
import json as _js44
import sys as _sys44

_sys44.path.insert(0, "models")
import m_station as MS44  # noqa: E402
import ncwe_package as _pk44  # noqa: E402
import wear as WR44  # noqa: E402

STATION_STREAM = 10000.0                                    # (the editor's most; r11: the old hull had the same)
_NO_OCC44 = {"Type": "None", "AutohideScale": 255}


def _centre44(op):
    c, _a, _h = MS44.from_op(op)
    return c


# ------------------------------------------------------------------------------------------------ what has to stay clear
_names44 = [(x[1], (x[2] + 15000.0, x[3] + 5000.0, x[4] - 3000.0)) for x in R10_LOG]
_taken44, _boxes44 = set(), []
for _op in EXT["MeshEdit"]["Ops"]:
    _c = _centre44(_op)
    _hit = next((i for i, (n_, q_) in enumerate(_names44) if i not in _taken44 and max(abs(_c[k] - q_[k]) for k in range(3)) < 0.25), None)
    if _hit is not None:
        _taken44.add(_hit)
    # (r29 and r31 moved the lifts' column: those boxes no longer stand where the log has them)
    _boxes44.append({"name": _names44[_hit][0] if _hit is not None else "L0 lift column",
                     **{k: _op[k] for k in ("op", "Center", "Rotation", "HalfSize", "Jambs")}})
_left44 = sorted({n_ for i, (n_, _q) in enumerate(_names44) if i not in _taken44 and not n_.startswith("L0 lift column")})
assert not _left44, "build44: cut boxes without a box: %s" % _left44[:5]
_sha44 = _hl44.sha1(_js44.dumps(_boxes44, sort_keys=True).encode()).hexdigest()
with open(os.path.join("data", "r44_boxes.json"), "w") as _f:
    _js44.dump({"_note": "written by build44_station.py: the boxes the station's parts leave clear (NCWE cuts in the old hull's frame: world -15000, 10500, 14000)",
                "sha1": _sha44, "boxes": _boxes44}, _f, indent=0)
assert MS44.BASE == (EXT_POS[0], EXT_POS[1] + 15500.0, EXT_POS[2] + 11000.0), "the old hull stood somewhere else"
ST44 = _js44.load(open(os.path.join("data", "r44_station.json")))
if ST44["boxes_sha1"] != _sha44 and not os.environ.get("CP44_ANY_BOXES"):
    sys.exit("build44: the rooms' boxes changed (data/r44_boxes.json is written anew): run models/pack44.py, install what it makes, build again")

# ------------------------------------------------------------------------------------------------ the sheets
# one copy of each for every package: the project's own materials; the models point at the .mi files its export writes
_SHEETS44 = _js44.load(open(os.path.join("data", "r44_sheets.json")))
SKYPORT_P.folder("CP r44 Station")
_mats44 = SKYPORT_P.d["Changes"].setdefault("Materials", {})
if _mats44 is None:
    _mats44 = SKYPORT_P.d["Changes"]["Materials"] = {}
_slots44 = []
for _key, (_file, _metres) in WR44.SHEETS.items():
    _id = "m:" + WR44.sheet_id(_key)
    _tex = _SHEETS44[_file]
    _mats44[_id] = {"Id": _id, "Name": _file, "BankId": None,
                    "Material": _pk44.material(_file, color=(1, 1, 1), rough=1.0, metal=1.0, textures=_tex, as_number=True,
                                               **({"emissive": (1, 1, 1), "ev": WR44.SHEET_EV.get(_key, 4.0)} if "e" in _tex else {}))}
    _slots44.append({"Slot": "m%02d_%s" % (len(_slots44), _key), "Material": _id})   # (the editor numbers a model's slots)
# a material is exported when something wears it: a card with a square metre of each, inside the shaft
_card44 = SKYPORT_P.mesh(custom29("cp_matcard"), (EXT_POS[0], EXT_POS[1], EXT_POS[2] + 660.0), name="station: the sheets' card")
SKYPORT_P.added[_card44]["Materials"] = _slots44

# ------------------------------------------------------------------------------------------------ the parts
_world44 = [(b["name"], MS44.from_op(b)) for b in _boxes44]
_done44, _ncut44 = [], 0
for _p in MS44.PARTS:
    _name, _letter, _z, _yaw, _up, _k, _s = _p
    _at = (EXT_POS[0], EXT_POS[1], EXT_POS[2] + _z)
    if _name in MS44.HULLS:
        _o = SKYPORT_P.mesh(custom29("cp_hull_" + MS44.HULLS[_name].lower()), _at, name="station: " + _name)
    else:
        _o = SKYPORT_P.mesh(MS44.MESH % _letter, _at, yaw=_yaw, roll=180.0 if _up else 0.0, scale=(_k, _k, _s), name="station: " + _name)
        _cut = ST44["cuts"].get(_name)
        if _cut:
            _ex = MS44.EXTRA[""] + MS44.EXTRA.get(_name, [])
            _ops = [MS44.to_op(_world44[i][1], _p) for i in _cut["boxes"]] + [MS44.to_op(_ex[i], _p) for i in _cut["extra"]]
            SKYPORT_P.added[_o]["MeshEdit"] = {"Id": _o, "Name": SKYPORT_P.added[_o]["Name"], "Source": dict(SKYPORT_P.added[_o]["Mesh"]), "SourceFingerprint": None,
                                               "Ops": _ops, "AllLods": False}
            _ncut44 += len(_ops)
    SKYPORT_P.added[_o]["StreamingDistance"] = STATION_STREAM
    SKYPORT_P.added[_o]["Occluder"] = dict(_NO_OCC44)
    _done44.append(SKYPORT_P.added[_o]["Name"])
for _name, _key, _z, _yaw in ([("the Sky Port's apron", "cp_skyport_apron", 1400.0, 0.0)]
                              + [("screens " + _k, "cp_ads_band", MS44.RING[_k][0], _y) for _k, _y in (("L", 0.0), ("U", 131.0))]):
    _o = SKYPORT_P.mesh(custom29(_key), (EXT_POS[0], EXT_POS[1], EXT_POS[2] + _z), yaw=_yaw, name="station: " + _name)
    SKYPORT_P.added[_o]["StreamingDistance"] = STATION_STREAM
    SKYPORT_P.added[_o]["Occluder"] = dict(_NO_OCC44)
    _done44.append(SKYPORT_P.added[_o]["Name"])

# the stand-in goes
p.delete(EXT_ID)
assert not any(str((o_.get("Mesh") or {}).get("Path")).endswith("orbital_station_a.mesh") for o_ in p.added.values())
R44 = globals().get("R44") or {}
R44["station"] = {"parts": _done44, "boxes": len(_boxes44), "boxes_sha1": _sha44, "cuts": _ncut44,
                   "sheets": {k: {"id": WR44.sheet_id(k), "file": f_, "metres": m_} for k, (f_, m_) in WR44.SHEETS.items()}}
print("build44: the finished station: %d parts of the game (%d cut, %d boxes), 5 ring hulls, 2 belts of screens and the apron of our own, %d sheets; the stand-in hull is gone"
      % (len(MS44.PARTS) - 5, len(ST44["cuts"]), _ncut44, len(_slots44)))
