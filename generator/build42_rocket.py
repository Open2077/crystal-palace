# build42_rocket.py (r42; exec'd by build5.py after build42_clear.py -- design frame): what the rocket ride needs to know.
#
# The owner (2026-12-28): "also the crystal palace shuttle ride has many issues ... fix aswell ... also make the rocket ride
# acutual rocket ride please add that aswell". The ships docked at the Sky Port are the game's Orbital Air rocket lying
# down (build25), and on NCX's launch mount the same rocket stands. A flight now goes from the one to the other with its
# riders inside: each game moves the cabin's one model (models/m_rocket.py), its seats, its hatch and its lights round
# its rider along a path both sides reckon (shared/rocket.lua). At a dock the cabin that flew coincides with the one that
# is docked: this records where that is, and what is in it, measured from what the world build placed.
import m_rocket as _MR42          # noqa: E402

_cab42 = R25_LAYOUT["orbital_air"]["cabin"]
_at42, _yaw42r = _cab42["at"], _cab42["yaw"]
# the docked seats (dock 1's: build5_new) are the model's rows and columns
_seat42 = sorted((round(-(y_ - _at42[1]) * -1.0, 3), round(_at42[0] - x_, 3)) for x_, y_ in SEATS)     # (right = +y, nose = -x)
_want42 = sorted((x_, y_) for y_ in _MR42.ROWS for x_ in _MR42.COLS.values())
assert len(_seat42) == 44 and all(abs(a_[0] - b_[0]) < 0.002 and abs(a_[1] - b_[1]) < 0.002 for a_, b_ in zip(_seat42, _want42)), \
    ("the docked seats are not the cabin model's rows and columns", _seat42[:3], _want42[:3])
_foot42 = R25_LAYOUT["ship"]["tail"]
R42["rocket"] = {
    # dock 1's cabin: its origin (on the floor, under its middle) and its nose's heading; docks 2 and 3 are dock 1 turned
    "cabin": {"at": [round(v_, 3) for v_ in _at42], "yaw": _yaw42r}, "axis": [CX, CY], "docks": [0.0, 120.0, 240.0],
    # the cabin in the ship: this far up its axis from its foot, this far to its down side (the ship's own x is the cabin's up)
    "along": round(_foot42[0] - _at42[0], 3), "below": round(_foot42[2] - _at42[2], 3),
    "models": {k_: custom29("cp_" + v_) for k_, v_ in (("cabin", "shuttle_cabin"), ("shades", "shuttle_shades"), ("leaf", "shuttle_leaf"),
                                                      ("flame", "rocket_flame"))},
    "seat": SF1_SEAT["path"], "rows": list(_MR42.ROWS), "cols": dict(_MR42.COLS), "shade_up": _MR42.SHADE_UP,
    "portal": list(_MR42.PORTAL), "leaf": list(_MR42.LEAF), "wall": _MR42.WX, "half": _MR42.HY, "top": _MR42.TOPZ,
    "lights": [round(lx_ + 20.0, 3) for lx_ in CABIN_LIGHTS], "light_z": round(CABIN_H - 0.4, 3),
}
assert abs(_foot42[1] - _at42[1]) < 1e-6 and R42["rocket"]["along"] == 116.0 and R42["rocket"]["below"] == 7.5, R42["rocket"]
_log42("the rocket ride: the cabin %.1f m up the ship's axis and %.1f m under it, %d seats, 3 docks" % (
    R42["rocket"]["along"], R42["rocket"]["below"], len(_seat42)))
