# build42_clear.py (r42; exec'd by build5.py after build41_speakers.py -- design frame): what stood in a way.
#
# The owner (2026-12-27): "fix anything that is in the way ... there are still many props placed in positions like doorways
# in galleria to casino a painting frame". Every doorway (821 of them: the doors', the lifts' landings') was measured for
# what covers it, every narrowing of the floors for what stands in it, every lift for what is inside its way. What was found
# is put right where it is made:
#   build12       the Galleria's painting that hung over the doorway to the casino (D707): on the wall beside it
#   build5_new    the staff area's security room: the monitors and the console clear of the gate (D009), which is in their wall
#   build17       the Grand Hotel's two wing doors turned round: their glass stood in the doors of rooms 1 and 2
#   build36_ncart_lifts   a lift comes up where nothing fixed stands within 2.8 m of its door: a casino table's chair did, twice
#   build29_ncart_hall   Grand Hotel West's hall door (D718) opened: the wing's wall was still in it
#   build10       the pool deck's kiosk umbrella turned over its counter: it stuck out of the station's outer wall
#   build6        the cash cage's and the staff room's lockers beside the pilasters, not in them
#   build13, 14, 29_unit   the corner planters of the penthouses, the staff lobby and the train halls clear of the windows
# and here, the lifts that pass through a model: the Snow Realm's snow and mountain (NCART's lift), the rotunda's glass vault
# (the West Lift). The models are cut (models/m_snow.py, m_rotunda.py); this puts the cut ones in their places.
import math as _m42
import sys as _sys42

if "models" not in _sys42.path:
    _sys42.path.insert(0, "models")
import m_rotunda as _mr42          # noqa: E402
import m_snow as _ms42             # noqa: E402

R42_LOG = []
R42 = {"models": []}


def _log42(msg):
    R42_LOG.append(msg)
    print("build42: " + msg)


# ---- the Snow Realm's wedge with the lift in it
_l42 = next(l_ for l_ in R29_LAYOUT["ncart"]["lifts"] if l_["name"] == "NCART Snow Realm lift")
_L42 = _ms42.LIFT
assert abs(_l42["x"] - CX - _L42["x"]) < 0.002 and abs(_l42["y"] - CY - _L42["y"]) < 0.002 and abs(_adiff(_l42["yaw"], _L42["yaw"])) < 0.01, \
    ("the Snow Realm's lift has moved: models/m_snow.py LIFT", _l42["x"] - CX, _l42["y"] - CY, _l42["yaw"])
_sx42 = [((x_ - _l42["x"]) * _m42.cos(_m42.radians(-_l42["yaw"])) - (y_ - _l42["y"]) * _m42.sin(_m42.radians(-_l42["yaw"])),
          (x_ - _l42["x"]) * _m42.sin(_m42.radians(-_l42["yaw"])) + (y_ - _l42["y"]) * _m42.cos(_m42.radians(-_l42["yaw"])))
         for x_, y_ in _l42["shaft"]]
assert abs(max(a_ for a_, _ in _sx42) - _L42["half"]) < 0.01 and abs(max(b_ for _, b_ in _sx42) - _L42["back"]) < 0.01 and \
    abs(-min(b_ for _, b_ in _sx42) - _L42["front"]) < 0.01, ("the lift's shaft is not the one cut out of the models", _sx42)
for _name42, _old42, _new42, (_var42, _yaw42) in (("snow realm snow", "cp_snow_ground_", "cp_snow_ground_lift", _ms42.LIFT_GROUND),
                                                  ("snow realm mountains", "cp_mountains_", "cp_mountains_lift", _ms42.LIFT_MOUNTAINS)):
    _was42 = custom("%s%d" % (_old42, _var42))["path"]
    _hit42 = [k_ for k_, o_ in _MAIN_P.added.items() if o_.get("Name") == _name42 and abs(_adiff(obj_yaw(o_), _yaw42)) < 0.01]
    assert len(_hit42) == 1 and _MAIN_P.added[_hit42[0]]["Mesh"]["Path"] == _was42, (_name42, len(_hit42))
    _MAIN_P.added[_hit42[0]]["Mesh"].update(Path=custom29(_new42), Hash=fnv1a64(custom29(_new42)))     # (the export goes by the hash)
    R42["models"].append({"name": _name42, "model": _new42, "yaw": _yaw42, "lift": _l42["name"]})
# ---- the vault: one model, the West Lift's shaft (build28c) cut out of it
assert all(abs(a_ - b_) < 0.006 for a_, b_ in zip(_mr42.WLS, FP28C)), ("the West Lift's shaft is not the one cut out of the vault", FP28C)
R42["models"].append({"name": "rotunda vault", "model": "cp_rotunda_vault", "lift": WL_NAME})
_log42("cut round a lift's shaft: %s" % ", ".join("%s (%s)" % (m_["model"], m_["lift"]) for m_ in R42["models"]))
