# build37_dj.py (r37; exec'd by build5.py after build36_audio.py, before the shift -- design frame): THE DOME'S DJ BOOTH.
#
# The owner (2026-12-02): "give the admin dome music booth a realistic looking proffesional dj booth design with 3 working
# native ui tv also give dj booth audio visualizer that works and audio equalizer to give each place an audio effect when
# playing in that location".
#
# r36's audio console (a desk by the dome's south glass) gives its place to a club stage (models/m_dj.py), facing the
# room (north) between the palm's planter and the server room's stair, its back 1.1..2.3 m off the glass:
#   * the riser (7.5 x 3.3 m, 0.30 m high, steps at both ends), the DJ's counter on it with two players, the mixer, a
#     laptop, monitors, headphones and a mic, the truss behind the DJ with its three screens' bezels and four moving
#     heads, two PA stacks on the floor either side of the stage, toed in toward the room;
#   * collision for the riser and its steps (walkable), the counter, the PA stacks and the truss's towers;
#   * lights: the four moving heads' coloured spots on the floor in front of the stage (r37.2: no beam cone mesh -- it
#     showed as a gold rod), two warm spots on the DJ, a cyan glow under the stage's front;
#   * the DJ's spot is the layout's audio_console point (the staff's panel opens with E there: client/music.lua);
#   * R37_LAYOUT["dj"]: the screens' pictures in the world (client/djbooth.lua hangs a NativeUI screen in each: what plays,
#     the visualizer, the palace's places), the stage's box, the DJ's spot.
import math as _m37
import os as _os37
import sys as _sys37

_sys37.path.insert(0, _os37.path.join(_os37.path.dirname(_os37.path.abspath("build37_dj.py")), "models"))
import m_dj as _DJ  # noqa: E402

_log37 = globals().get("_log29") or print
R37_LAYOUT = globals().get("R37_LAYOUT") or {}

DJ_X, DJ_Y = -14997.4, -5012.4          # the riser's front edge's middle (design): the old console's front line
DJ_Z = ADMIN_Z                          # the dome's floor
DJ_DECK = DJ_Z + _DJ.RISER_H            # the deck's top
DJ_OPERATOR = (DJ_X, round(DJ_Y - 1.25, 3), round(DJ_DECK + 0.05, 3), 0.0)    # the DJ: behind the counter, facing north

_saved37 = _MAIN_P.folder_id
_fd37 = _MAIN_P.folder("CP T2 Head Admin Dome - DJ booth (r37)", "#C86BFF")
DJ_MESHES = {k_: custom29(k_) for k_ in ("cp_dj_riser", "cp_dj_booth", "cp_dj_truss", "cp_dj_pa")}
_MAIN_P.mesh(DJ_MESHES["cp_dj_riser"], (DJ_X, DJ_Y, DJ_Z), yaw=0.0, name="dj booth riser", folder=_fd37)
_MAIN_P.mesh(DJ_MESHES["cp_dj_booth"], (DJ_X, DJ_Y - 0.05, DJ_DECK), yaw=0.0, name="dj booth counter", folder=_fd37)
_MAIN_P.mesh(DJ_MESHES["cp_dj_truss"], (DJ_X, DJ_Y, DJ_DECK), yaw=0.0, name="dj booth truss and screens", folder=_fd37)
_pa37 = []
for _sx in (-1.0, 1.0):
    _x, _y = DJ_X + _sx * _DJ.PA_X, DJ_Y + _DJ.PA_Y
    _yaw = _sx * _DJ.PA_YAW                       # the left one turned toward +x, the right one toward -x
    _MAIN_P.mesh(DJ_MESHES["cp_dj_pa"], (_x, _y, DJ_Z), yaw=_yaw, name="dj booth PA stack", folder=_fd37)
    _MAIN_P.box((_x, _y, DJ_Z + 1.05), (0.62, 0.70, 2.10), yaw=_yaw, name="dj booth PA stack collision", folder=_fd37)
    _pa37.append((_x, _y, _yaw))

# ---- collision: the riser and its steps (walkable), the counter, the truss's towers
_hw37 = _DJ.RISER_W / 2.0
_MAIN_P.box((DJ_X, DJ_Y - _DJ.RISER_D / 2.0, DJ_Z + _DJ.RISER_H / 2.0), (_DJ.RISER_W, _DJ.RISER_D, _DJ.RISER_H),
            name="dj booth riser collision", folder=_fd37)
_sy0, _sy1 = _DJ.STEP_Y
for _sx in (-1.0, 1.0):
    for _x_in, _x_out, _top in ((_hw37, _hw37 + 0.25, 0.20), (_hw37 + 0.25, _hw37 + 0.50, 0.10)):
        _MAIN_P.box((DJ_X + _sx * (_x_in + _x_out) / 2.0, DJ_Y + (_sy0 + _sy1) / 2.0, DJ_Z + _top / 2.0),
                    (_x_out - _x_in, _sy1 - _sy0, _top), name="dj booth step collision", folder=_fd37)
_bw37, _bd37 = _DJ.BOOTH_W + 0.04, _DJ.BOOTH_D + 0.04
_MAIN_P.box((DJ_X, DJ_Y - 0.05 - _bd37 / 2.0 + 0.04, DJ_DECK + _DJ.BOOTH_H / 2.0), (_bw37, _bd37, _DJ.BOOTH_H),
            name="dj booth counter collision", folder=_fd37)
for _sx in (-1.0, 1.0):
    _MAIN_P.box((DJ_X + _sx * _DJ.TOWER_X, DJ_Y + _DJ.TOWER_Y, DJ_DECK + (_DJ.TOWER_H + _DJ.TRUSS) / 2.0),
                (_DJ.TRUSS + 0.02, _DJ.TRUSS + 0.02, _DJ.TOWER_H + _DJ.TRUSS), name="dj booth truss tower collision", folder=_fd37)

# ---- lights: each moving head's spot (and its beam) on the floor in front of the stage, the DJ lit, the stage's glow
_LCOL37 = {"magenta": (1.0, 0.22, 0.85), "cyan": (0.22, 0.9, 1.0), "violet": (0.62, 0.38, 1.0), "amber": (1.0, 0.62, 0.18)}
_heads37 = []
for (_hx, _lens), _cname, _tx in zip(_DJ.HEADS, ("magenta", "cyan", "violet", "amber"), (-3.4, -1.1, 1.1, 3.4)):
    # the lens: the head hangs 0.36 m under the span's underside, tilted 40 degrees toward the room
    _lx, _ly, _lz = DJ_X + _hx, DJ_Y + _DJ.TOWER_Y + 0.02 + 0.17 * _m37.cos(_m37.radians(40.0)), \
        DJ_DECK + _DJ.TOWER_H + 0.005 - 0.36 - 0.17 * _m37.sin(_m37.radians(40.0))
    _tgx, _tgy, _tgz = DJ_X + _tx, DJ_Y + 4.2, DJ_Z
    _dx, _dy, _dz = _tgx - _lx, _tgy - _ly, _tgz - _lz
    _yawL = _m37.degrees(_m37.atan2(-_dx, _dy))
    _pitchL = _m37.degrees(_m37.atan2(_dz, _m37.hypot(_dx, _dy)))
    _len = _m37.sqrt(_dx * _dx + _dy * _dy + _dz * _dz)
    # r37.2 (the owner, 2026-12-02: "there are some golden rods randomly placed in the admin dome remove them"): no beam
    # cone mesh (the game's pyramid_beam drew a solid gold rod from each head to the floor) -- the spot light stays
    _MAIN_P.light((_lx, _ly, _lz), 1900, _len + 2.5, color=_LCOL37[_cname], spot=True, yaw=_yawL, pitch=_pitchL, inner=9,
                  outer=18, name="dj booth moving head (%s)" % _cname, folder=_fd37)
    _heads37.append({"color": _cname, "lens": [round(_lx, 3), round(_ly, 3), round(_lz, 3)], "target": [_tgx, _tgy, _tgz]})
for _sx in (-1.0, 1.0):
    _px, _py, _pz = DJ_X + _sx * 1.0, DJ_Y + _DJ.TOWER_Y + 0.3, DJ_DECK + _DJ.TOWER_H - 0.2
    _dx, _dy, _dz = DJ_X - _px, (DJ_Y - 0.9) - _py, (DJ_DECK + 1.4) - _pz
    _MAIN_P.light((_px, _py, _pz), 900, 6.5, temp=4200, spot=True, yaw=_m37.degrees(_m37.atan2(-_dx, _dy)),
                  pitch=_m37.degrees(_m37.atan2(_dz, _m37.hypot(_dx, _dy))), inner=20, outer=40, name="dj booth key light",
                  folder=_fd37)
_MAIN_P.light((DJ_X, DJ_Y + 0.35, DJ_Z + 0.12), 140, 2.8, color=(0.25, 0.9, 1.0), name="dj booth stage glow", folder=_fd37)
_MAIN_P.folder_id = _saved37

NEW_POINTS["audio_console"] = DJ_OPERATOR

# ---- the stage stands clear: nothing of the palace's in its footprint (riser, steps, PA stacks) or over the DJ
_foot37 = [("riser", (DJ_X, DJ_Y - _DJ.RISER_D / 2.0, DJ_Z + 1.2), 0.0, (_hw37 + 0.55, _DJ.RISER_D / 2.0, 1.1)),
           ("truss", (DJ_X, DJ_Y + _DJ.TOWER_Y, DJ_DECK + 2.6), 0.0, (_DJ.TOWER_X + 0.2, 0.2, 2.0))]
for _i, (_x, _y, _yaw) in enumerate(_pa37):
    _foot37.append(("PA %d" % (_i + 1), (_x, _y, DJ_Z + 1.05), _yaw, (0.31, 0.35, 1.0)))
import re as _re37  # noqa: E402

_mine37 = _re37.compile(r"^dj booth ")
_hit37 = []
for _nm, _c, _yaw, _he in _foot37:
    _b = _L24a.Box(_nm, _c, _yaw, _he)
    _hit37 += [(_nm, b_.name) for b_ in _pl36.boxes if not _L24a.NOT_OBSTACLE_RE.search(b_.name) and
               not _mine37.search(b_.name) and b_.name != "dome audio console collision" and _L24a.boxes_touch(_b, b_, 0.0)]
assert not _hit37, ("the DJ booth's place is not clear", _hit37[:8])
# the palm's planter and its fronds: the PA stack on that side stays 4 m from the palm's trunk
_palm37 = [o_ for o_ in _MAIN_P.added.values() if o_.get("Name") == "palm" and "fan_palm" in o_["Mesh"]["Path"]
           and abs(o_["Transform"]["Position"]["Z"] - (DJ_Z + 1.1)) < 1.5 and
           _m37.hypot(o_["Transform"]["Position"]["X"] - DJ_X, o_["Transform"]["Position"]["Y"] - DJ_Y) < 15.0]
for o_ in _palm37:
    _d = min(_m37.hypot(o_["Transform"]["Position"]["X"] - x_, o_["Transform"]["Position"]["Y"] - y_) for x_, y_, _ in _pa37)
    assert _d > 3.95, ("the PA stack stands in the palm's fronds", _d)

R37_LAYOUT["dj"] = {
    "x": DJ_X, "y": DJ_Y, "z": DJ_Z, "deck": round(DJ_DECK, 3), "yaw": 0.0,
    "riser": {"w": _DJ.RISER_W, "d": _DJ.RISER_D, "h": _DJ.RISER_H},
    "operator": list(DJ_OPERATOR),
    "screens": _DJ.screens_world(DJ_X, DJ_Y, DJ_DECK),
    "heads": _heads37, "pa": [[round(x_, 3), round(y_, 3), y2_] for x_, y_, y2_ in _pa37],
    "meshes": DJ_MESHES, "palms_checked": len(_palm37),
}
_log37("r37 dj booth: the stage at %.1f %.1f %.1f (design), the DJ at %s, three screens (%s), four moving heads, two PA "
       "stacks; %d palm(s) kept clear" % (DJ_X, DJ_Y, DJ_Z, DJ_OPERATOR[:3], ", ".join("%s %.2fx%.2f" % (s_["name"], s_["w"], s_["h"])
                                                                                      for s_ in R37_LAYOUT["dj"]["screens"]), len(_palm37)))
