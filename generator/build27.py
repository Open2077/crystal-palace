# build27 (kit r27; exec'd by build5.py after build26b.py, before the shift -- design frame): THE SKY PORT'S TWO
# AIRLOCK DOORS, CYNOSURE'S OWN.
#
# The owner (2026-11-19): "fix the sky decks doorlock doors you didnt pick the right airlock doors from cynosure phantom
# liberty its the one where v sees a memory of songbird signing up for the nusa with rosland myers thatscene in that
# little airlock chamber also the airlock steam isnt properly aligning with door way and crevice fix", then "also do two
# of those doors i belive they are normal rectangles doors with airlocks and big industrail looking".
#
# r25 stood Cynosure's core vault door (q305__cynosure_core_door, round) at the Sky Port. The airlock of the memory -- V
# sees Songbird sign up with the NUSA, Myers beside her -- is the little chamber between Cynosure's two airlock doors
# (Phantom Liberty, q305 "Somewhat Damaged"; the chamber's smoke for that scene is q305_airlock_smoke.ent): the door is
# ep1\quest\main_quests\q305\entities\q305_airlock_doors.ent, a rectangular leaf that slides sideways in a heavy frame,
# set deep in a thick industrial bulkhead. Both Sky Port doors become that door in that bulkhead:
#   * D028, the Sky Deck's gate, and D712, the hatch at the ship: the round door, its octagon bulkhead (r25), its collar
#     (r26b) and their lights gone; Cynosure's door in their place, its chamber face (its +forward side) towards the
#     gangway -- the gangway is the chamber between the two doors, as Cynosure's chamber lies between its doors A and B
#     (both face into it);
#   * round each door the pieces Cynosure stands round door A, where they stand there (NCWE Studio, 2026-11-19: door A
#     at -2091.877 -2244.465 -194.219 yaw -5, each piece in the door's own frame): the techpanel door walls on both
#     faces (int_common_techpanel_a_wall_door_elevator, white), the tube frames, the hoods over the doorway (tech
#     shells), the air conditioners under them, the elevator panels and screens beside the door, the chamber face's
#     screw panels, the outer face's lamp over the door, its CAUTION and warning decals, its ground vapour and the cold
#     smoke pouring from its air conditioners; yellow lights over the door on both faces;
#   * the bulkhead closes the gangway's whole section round them: techpanel walls on both faces out to the gangway's
#     glass sides, end caps against the glass, a cap on top -- no see-through anywhere: the door's round pressure plate
#     (4 m across, 1 m deep) stays hidden between the faces, as in Cynosure -- and collision round the doorway;
#   * fitted to the gangway (its glass roof's underside 3.58 m over the floor, rays in Studio): the walls, 3.8 m in
#     Cynosure, stand 3.6 m (scaled 0.947 upright; their opening keeps clear of the door's header), the hoods shortened
#     and the outer face's air conditioners lowered to stay under the glass;
#   * D028's deck face lies in the deck's south wall (with the header over the gate and the deck's walls: one plane),
#     its chamber face 1.1 m into the gangway; the gangway's roof beam at the gate (it stood inside the old bulkhead,
#     its north half would stand out of the deck face) is gone. D712 stays on its line, 3 m short of the ship;
#   * the arrivals' Orbital Air signs and r24's accent strips go to the new faces.
# The steam (server/airlock.lua, config.airlock.steam) comes out of the door's own crevices, measured on the door alone
# with rays in Studio (R27_LAYOUT["airlock"]["door"]): the 6 cm grooves up both sides of its leaf and the recessed bands
# over and under it, on both faces.
import math as _m27

R27_LAYOUT = {}
R27_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions),
             "lights_strips": len(LIGHTS_P.added)}


def _log27(msg):
    print("build27: " + msg)


def _r27(v, n=4):
    v = round(float(v), n)
    return 0.0 if v == 0 else v


AIRLOCK27 = "ep1\\quest\\main_quests\\q305\\entities\\q305_airlock_doors.ent"
LIFT27 = 0.072            # the door's pivot over the floor (Cynosure's floors round door A lie 0.072 under it)
# the door alone (rays in NCWE Studio, 2026-11-19): metres in its own frame from its pivot -- a across (its +x), f
# towards its chamber face (its +y), h up; the door is the same on both faces (f -> -f)
DOOR27 = {
    "leaf": {"half": 0.685, "face": 0.107, "bottom": 0.17, "top": 2.34},
    "grooves": {"across": 0.715, "half_width": 0.03, "depth": 0.073, "from": 0.25, "to": 2.25},   # up both sides
    "top_band": {"up": 2.42, "half_height": 0.08, "half": 0.50, "depth": 0.053},                 # over the leaf
    "bottom_band": {"up": 0.09, "half_height": 0.08, "half": 0.50, "depth": 0.053},              # under it
    "jamb": {"across": 0.745, "face": 0.34, "ridge": 0.465},
    "header": {"up": 2.50, "face": 0.34},
    "sill": {"top": 0.0, "face": 0.34},
    "plate": {"radius": 2.0, "centre": 1.2, "depth": 0.5},        # the round pressure plate (hidden in the bulkhead)
    "wall_opening": {"half": 0.99, "top": 2.92},                  # Cynosure's walls' opening (unscaled)
}
TP27 = "base\\environment\\architecture\\common\\int\\int_common_techpanel_a\\"
DOORWALL27 = TP27 + "int_common_techpanel_a_wall_door_elevator_h400_l300_a.mesh"     # x -3.02..0.02, y 0..0.25, z 0..3.8
FILLWALL27 = TP27 + "int_common_techpanel_a_wall_h400_l200_a.mesh"                   # x -2.02..0.02, y 0..0.25, z 0..3.8
TP_FACE27 = 0.2           # a techpanel wall's face: its local y 0.2 (rays, Cynosure); trims stand out to 0.25
FRAME27 = "base\\environment\\decoration\\doors\\door_frame\\door_frame_single_h.mesh"
HOOD27 = "base\\environment\\architecture\\common\\tech_shell\\tech_shell_a_w200_l80_h300_ext_as.mesh"   # z 0..2.001
AC27 = "base\\environment\\decoration\\electronics\\appliances\\poor_airconditioner\\poor_airconditioner_c.mesh"
ELEV27 = "base\\environment\\decoration\\electronics\\devices\\device_neomilitary\\device_neomilitary_c_elevator_inside.mesh"
SCREEN27 = "base\\environment\\decoration\\electronics\\devices\\computer_panels\\computer_panels_mlt_j.mesh"
LAMP27 = "base\\environment\\decoration\\lighting\\residential\\wall_lamps\\wall_lamp_a.mesh"
SCREW27 = "base\\environment\\decoration\\decals\\mesh_decal\\entropy_panel_small_09_a.mesh"
WARN27 = "base\\surfaces\\textures\\decals\\industrial\\industrial_symbol_warning_c_white.mi"
CAUTION27 = "base\\surfaces\\textures\\decals\\industrial\\industrial_lettering_caution_white.mi"
VAPOUR27 = "ep1\\fx\\quest\\q305\\q305_airlock_vapour_ground.particle"
ICE27 = "base\\fx\\devices\\bathtub_ice\\d_bathtub_ice_smoke_pouring.particle"

GANGWAY_H27 = 3.6         # the bulkhead's height (the gangway's walls; its glass roof's underside at 3.58)
TOP_LIMIT27 = 3.53        # nothing of the dressing over this (over the floor): under the roof's glass
WALL_Z27 = GANGWAY_H27 / 3.8                      # 0.9474: the techpanel walls upright
# Cynosure's two door walls (door A: pivots in its frame) and so the bulkhead's faces
DWALL27 = {"chamber": {"a": 1.502, "f": 0.385, "ry": 0.0}, "outer": {"a": -1.497, "f": -0.315, "ry": 180.0}}
FACE27 = {"chamber": _r27(DWALL27["chamber"]["f"] + TP_FACE27), "outer": _r27(DWALL27["outer"]["f"] - TP_FACE27)}
assert FACE27 == {"chamber": 0.585, "outer": -0.515}, FACE27
HALF27 = 3.99             # the bulkhead out to the gangway's glass (its inner faces 4.0 from the middle line)
HOOD_TOP_C27 = 2.688      # the chamber face's hoods' foot over the pivot (Cynosure), pitch -10
HOOD_TOP_O27 = 2.763      # the outer face's, pitch -5
# the hoods shortened (their height scale) so their top stays at TOP_LIMIT27 over the floor
HOOD_SZ_C27 = round((TOP_LIMIT27 - LIFT27 - HOOD_TOP_C27) / (2.001 * _m27.cos(_m27.radians(10.0))), 4)
HOOD_SZ_O27 = round((TOP_LIMIT27 - LIFT27 - HOOD_TOP_O27) / (2.001 * _m27.cos(_m27.radians(5.0))), 4)
# the air conditioners (roll -165): their top 0.218 over their pivot; the outer face's lowered to the limit
AC_TOP27 = 0.218
AC_H_O27 = round(TOP_LIMIT27 - LIFT27 - AC_TOP27, 3)        # 3.240 (Cynosure: 3.325)
AC_DROP_O27 = round(3.325 - AC_H_O27, 3)

# Cynosure's dressing round door A (face, path, appearance, a, f, h, relative yaw, pitch, roll, scale, name)
PIECES27 = [
    ("chamber", FRAME27, "default", 0.016, 0.173, -0.081, 0.0, 0.0, 0.0, (1.241, 1.727, 1.082), "frame"),
    ("outer", FRAME27, "default", 0.019, -0.226, -0.081, 180.0, 0.0, 0.0, (1.241, 1.404, 1.082), "frame"),
    ("chamber", HOOD27, "default", 0.048, 0.371, HOOD_TOP_C27, 0.0, -10.0, 0.0, (0.674, 0.645, HOOD_SZ_C27), "hood"),
    ("chamber", HOOD27, "default", 1.406, 0.368, HOOD_TOP_C27, 0.0, -10.0, 0.0, (0.674, 0.645, HOOD_SZ_C27), "hood"),
    ("outer", HOOD27, "default", -1.314, -0.202, HOOD_TOP_O27, 180.0, -5.0, 0.0, (0.674, 0.645, HOOD_SZ_O27), "hood"),
    ("outer", HOOD27, "default", 0.044, -0.204, HOOD_TOP_O27, 180.0, -5.0, 0.0, (0.674, 0.645, HOOD_SZ_O27), "hood"),
    ("chamber", AC27, "default", -0.621, 0.679, 3.149, 90.0, 0.0, -165.0, (0.736, 0.867, 0.783), "air conditioning unit"),
    ("chamber", AC27, "default", 0.726, 0.679, 3.149, 90.0, 0.0, -165.0, (0.736, 0.867, 0.783), "air conditioning unit"),
    ("outer", AC27, "default", -0.624, -0.506, AC_H_O27, -90.0, 0.0, -165.0, (0.736, 0.867, 0.783), "air conditioning unit"),
    ("outer", AC27, "default", 0.710, -0.506, AC_H_O27, -90.0, 0.0, -165.0, (0.736, 0.867, 0.783), "air conditioning unit"),
    ("chamber", ELEV27, "default", -1.381, 0.547, 1.466, -90.0, 0.0, 0.0, (1.0, 1.0, 1.0), "panel"),
    ("outer", ELEV27, "default", 1.302, -0.474, 1.538, 90.0, 0.0, 0.0, (1.0, 1.0, 1.0), "panel"),
    ("chamber", SCREEN27, "default", -1.382, 0.605, 1.632, 0.0, 0.0, 0.0, (1.0, 1.0, 1.0), "screen"),
    ("outer", SCREEN27, "default", 1.302, -0.532, 1.688, 180.0, 0.0, 0.0, (1.0, 1.0, 1.0), "screen"),
    ("outer", LAMP27, "warm", 0.009, -0.165, 2.506, 0.0, -89.98, 0.0, (0.878, 1.2, 1.2), "lamp"),
]
# the chamber face's screw panels on the door wall (a, f, h, relative yaw, pitch, roll): their heights follow the wall
SCREWS27 = [
    (-1.362, 0.593, 1.980, 90.0, -40.0, 90.0), (-1.362, 0.593, 2.239, -90.0, -70.0, -90.0),
    (-1.358, 0.592, 0.908, -90.0, -70.0, -90.0), (-1.356, 0.592, 0.389, 0.0, -90.0, 0.0),
    (-1.356, 0.592, 0.648, 90.0, -40.0, 90.0), (-1.191, 0.592, 1.591, -90.0, -55.0, -90.0),
    (-1.191, 0.592, 1.850, 0.0, -90.0, 0.0), (-1.189, 0.592, 2.109, 90.0, 30.0, 90.0),
    (-1.187, 0.592, 0.260, -90.0, -55.0, -90.0), (-1.187, 0.592, 0.519, 0.0, -90.0, 0.0),
    (-1.187, 0.593, 2.369, 0.0, -90.0, 0.0), (-1.185, 0.591, 0.778, 90.0, 30.0, 90.0),
    (-1.185, 0.593, 1.037, 0.0, -90.0, 0.0), (1.199, 0.590, 0.219, 180.0, 90.0, 0.0),
    (1.200, 0.592, 1.619, 180.0, 90.0, 0.0), (1.205, 0.588, 0.478, -90.0, -30.0, -90.0),
    (1.205, 0.589, 0.737, 180.0, 90.0, 0.0), (1.205, 0.589, 0.996, 90.0, 55.0, 90.0),
    (1.205, 0.590, 1.878, -90.0, -30.0, -90.0), (1.205, 0.590, 2.137, 180.0, 90.0, 0.0),
    (1.205, 0.590, 2.396, 90.0, 55.0, 90.0), (1.376, 0.590, 0.348, 90.0, 70.0, 90.0),
    (1.376, 0.590, 0.608, -90.0, 40.0, -90.0), (1.376, 0.590, 0.867, 180.0, 90.0, 0.0),
    (1.376, 0.591, 2.008, -90.0, 40.0, -90.0), (1.376, 0.591, 2.267, 180.0, 90.0, 0.0),
    (1.378, 0.591, 1.748, 90.0, 70.0, 90.0),
]
assert len(SCREWS27) == 27
# the outer face's decals (a, f, h, path, scale): the warning sign on the door wall (as Cynosure's), CAUTION WEAR
# PROTECTIVE EQUIPMENT beside it (Cynosure's stands on a rounded corner; here on the flat wall)
DECALS27 = [(-1.391, -0.572, 1.500, WARN27, (0.425, 0.425, 0.286), "warning sign"),
            (-1.874, -0.585, 1.501, CAUTION27, (0.472, 0.425, 0.286), "caution sign")]
# the outer face's own vapour (particles, always on in Cynosure): on the floor in the doorway, and out of the air
# conditioners (lowered with them)
PARTICLES27 = [(0.022, -0.469, 0.010, 0.0, VAPOUR27, "ground vapour"),
               (-0.600, -0.840, round(3.248 - AC_DROP_O27, 3), 5.0, ICE27, "cold smoke"),
               (0.641, -0.732, round(3.248 - AC_DROP_O27, 3), 5.0, ICE27, "cold smoke")]
# yellow lights over the door, both faces (as the yellow ones over Cynosure's): (f sign, a, |f|, h, rel yaw, pitch, lm, r)
LIGHTS27 = [(0.0, 0.25, 2.45, 0.0, -90.0, 650, 4.5, "door light"), (0.0, 0.80, 2.75, 0.0, -60.0, 550, 5.0, "face light")]
LIGHT_RGB27 = (1.0, 0.74, 0.30)


def _frame27(d):
    """A door's frame: its pivot (design), right (+a) and forward (+f) in the plane."""
    yr = _m27.radians(d["yaw"])
    return (d["x"], d["y"], d["z"]), (_m27.cos(yr), _m27.sin(yr)), (-_m27.sin(yr), _m27.cos(yr))


def _at27(d, a, f, h):
    piv, r_, f_ = _frame27(d)
    return (piv[0] + r_[0] * a + f_[0] * f, piv[1] + r_[1] * a + f_[1] * f, piv[2] + h)


def _wall27(path, e0, e1, n, z0, z1, name, depth=1.0):
    """A techpanel wall (white) whose face runs from e0 to e1 (plane points), facing n, from z0 to z1: its local x along
    the face (pivot at its +x end), its face (local y TP_FACE27) on the line. Returns its id."""
    yaw = _m27.degrees(_m27.atan2(-n[0], n[1]))
    u = (n[1], -n[0])                                   # the wall's local +x
    L = _m27.hypot(e1[0] - e0[0], e1[1] - e0[1])
    pe = e1 if (e1[0] - e0[0]) * u[0] + (e1[1] - e0[1]) * u[1] > 0 else e0
    nominal = 3.0 if path == DOORWALL27 else 2.0
    piv = (pe[0] - n[0] * TP_FACE27 * depth, pe[1] - n[1] * TP_FACE27 * depth, z0)
    return p.mesh(path, piv, yaw=yaw, scale=(round(L / nominal, 4), depth, round((z1 - z0) / 3.8, 4)), app="white",
                  name=name)


def _box27(d, a0, a1, f0, f1, h0, h1, name):
    c = _at27(d, (a0 + a1) / 2.0, (f0 + f1) / 2.0, (h0 + h1) / 2.0)
    return p.box(c, (a1 - a0, f1 - f0, h1 - h0), yaw=d["yaw"], name=name)


def _floor_of27(d):
    return d["z"] - LIFT27


# ================================================================================================ 1. the old doors go
p.folder("CP Doors", "#C9A86A")
NAMES27 = {"D028": "sky deck gate", "D712": "sky port hatch"}
_byid27 = {dd["id"]: dd for dd in R17_LAYOUT["doors"]}
REMOVED27 = {}
for _id, _nm in NAMES27.items():
    _dd = _byid27[_id]
    assert _dd["fitting"] == "round" and _dd["element"] in p.elements, (_id, _dd["fitting"])
    _full = "%s %s" % (_id, _nm)
    _want = {"bulkhead wall": 6, "bulkhead corner": 4, "bulkhead collar": 42, "bulkhead corner (deck face)": 4}
    _got = {}
    for _what, _n in _want.items():
        _ks = [k for k, o in p.added.items() if o.get("Name") == "%s %s" % (_full, _what)]
        assert len(_ks) == _n, (_id, _what, len(_ks))
        for _k in _ks:
            p.delete(_k)
        _got[_what] = len(_ks)
    _cs = [k for k, o in p.collisions.items() if o.get("Name") == "%s bulkhead wall collision" % _full]
    _ls = [k for k, o in p.elements.items() if o.get("Name") == "%s airlock light" % _full]
    assert len(_cs) == 3 and len(_ls) == 2, (_id, len(_cs), len(_ls))
    for _k in _cs + _ls + [_dd["element"]]:
        p.delete(_k)
    _got.update({"collision": len(_cs), "lights": len(_ls), "door": 1})
    REMOVED27[_id] = _got
# the roof beam at the gate (inside r25's thin bulkhead; its north half would stand out of the new deck face)
_beam27 = [k for k, o in p.added.items() if o.get("Name") == "sky port gangway roof beam" and
           abs(o["Transform"]["Position"]["Y"] - DY0) < 0.01]
assert len(_beam27) == 1, ("the gangway's roof beam at the gate", len(_beam27))
_bp27 = p.added[_beam27[0]]["Transform"]["Position"]
BEAM_GONE27 = {"x": _bp27["X"], "y": _bp27["Y"], "z": _bp27["Z"]}
p.delete(_beam27[0])

# ================================================================================================ 2. Cynosure's doors
# D028: its deck face (the outer face) in the deck's south wall (y DY0), its chamber face into the gangway: yaw 180
#       (its +forward south, into the gangway). D712: on its r25 line, its chamber face north: yaw 0.
DOORS27 = [
    {"id": "D028", "x": XC, "y": DY0 + FACE27["outer"], "yaw": 180.0},       # the outer face (f -0.515) at y DY0
    {"id": "D712", "x": XC, "y": HATCH_Y25, "yaw": 0.0},
]
for _d in DOORS27:
    _d["z"] = DECK_Z + LIFT27
assert abs(_at27(DOORS27[0], 0.0, FACE27["outer"], 0.0)[1] - DY0) < 1e-9
R27_DOORS = []
for _d in DOORS27:
    _id = _d["id"]
    _full = "%s %s" % (_id, NAMES27[_id])
    _n0 = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions)}
    piv, rt, fw = _frame27(_d)
    fl = _floor_of27(_d)
    # -- the door
    el = p._element("door " + _full, {"Kind": 5, "Resource": AIRLOCK27, "Appearance": "default", "ResourceExtension": ".ent",
                                       "Door": dict(DOOR_PROPS)}, piv, yaw=_d["yaw"])
    # -- Cynosure's door walls, both faces (3.6 m: scaled upright)
    walls = []
    for _face, _w in DWALL27.items():
        walls.append(p.mesh(DOORWALL27, _at27(_d, _w["a"], _w["f"], -LIFT27), yaw=_d["yaw"] + _w["ry"],
                            scale=(1.0, 1.0, round(WALL_Z27, 4)), app="white", name="%s airlock door wall" % _full))
    # -- the bulkhead out to the glass: both faces (their faces in the door walls' planes), the end caps, the top cap
    fills = []
    for _face, _sgn in (("chamber", 1.0), ("outer", -1.0)):
        _f = FACE27[_face]
        _a_lo = DWALL27[_face]["a"] - 3.0 if _face == "chamber" else DWALL27[_face]["a"]
        _a_hi = _a_lo + 3.0
        _n = (fw[0] * _sgn, fw[1] * _sgn)
        for _a0, _a1 in ((-HALF27, _a_lo), (_a_hi, HALF27)):
            _e0, _e1 = _at27(_d, _a0, _f, 0.0)[:2], _at27(_d, _a1, _f, 0.0)[:2]
            fills.append({"id": _wall27(FILLWALL27, _e0, _e1, _n, fl, fl + GANGWAY_H27, "%s airlock bulkhead" % _full),
                          "face": _face, "a": (_r27(_a0), _r27(_a1)), "f": _f})
    caps = []
    _cap_a = HALF27 - (0.25 - TP_FACE27)           # the caps' trims (local y 0.25) at the bulkhead's ends
    for _s in (-1.0, 1.0):
        _e0 = _at27(_d, _s * _cap_a, FACE27["outer"], 0.0)[:2]
        _e1 = _at27(_d, _s * _cap_a, FACE27["chamber"], 0.0)[:2]
        caps.append(_wall27(FILLWALL27, _e0, _e1, (rt[0] * _s, rt[1] * _s), fl, fl + GANGWAY_H27,
                            "%s airlock bulkhead end" % _full))
    _fm = (FACE27["outer"] + FACE27["chamber"]) / 2.0
    top_cap, _ = slab26b(_at27(_d, 0.0, _fm, GANGWAY_H27 - LIFT27 + 0.005), (rt[0], rt[1], 0.0), (fw[0], fw[1], 0.0),
                         (0.0, 0.0, 1.0), 2.0 * HALF27, FACE27["chamber"] - FACE27["outer"], 0.08,
                         "%s airlock bulkhead top" % _full)
    # -- Cynosure's dressing
    dressing = []
    for (_face, _path, _app, _a, _f, _h, _ry, _pi, _ro, _sc, _what) in PIECES27:
        dressing.append(p.mesh(_path, _at27(_d, _a, _f, _h), yaw=_d["yaw"] + _ry, pitch=_pi, roll=_ro, scale=_sc, app=_app,
                               name="%s airlock %s" % (_full, _what)))
    for (_a, _f, _h, _ry, _pi, _ro) in SCREWS27:
        _hw = round((_h + LIFT27) * WALL_Z27 - LIFT27, 4)        # on the wall, which stands 0.947 of Cynosure's
        dressing.append(p.mesh(SCREW27, _at27(_d, _a, _f, _hw), yaw=_d["yaw"] + _ry, pitch=_pi, roll=_ro, scale=0.864,
                               name="%s airlock screw panel" % _full))
    decals = []
    for (_a, _f, _h, _path, _sc, _what) in DECALS27:
        decals.append(p._element("%s airlock %s" % (_full, _what), {"Kind": 4, "Resource": _path, "ResourceExtension": ".mi"},
                                 _at27(_d, _a, _f, _h), yaw=_d["yaw"], pitch=89.93, scale=_sc))
    particles = []
    for (_a, _f, _h, _ry, _path, _what) in PARTICLES27:
        particles.append(p._element("%s airlock %s" % (_full, _what),
                                    {"Kind": 1, "Resource": _path, "ResourceExtension": ".particle"},
                                    _at27(_d, _a, _f, _h), yaw=_d["yaw"] + _ry))
    lights = []
    for _face, _sgn in (("chamber", 1.0), ("outer", -1.0)):
        for (_a, _f, _h, _ry, _pi, _lm, _rad, _what) in LIGHTS27:
            # each aims at the door: the chamber face's turned round (their +Y towards -f)
            lights.append(p.light(_at27(_d, _a, _sgn * _f, _h), _lm, _rad, color=LIGHT_RGB27, spot=True,
                                  yaw=_d["yaw"] + (0.0 if _sgn < 0 else 180.0) + _ry, pitch=_pi, inner=35, outer=70,
                                  name="%s airlock %s" % (_full, _what)))
    # -- collision: the bulkhead either side of the doorway (from the tube frames' posts), the jambs, over the doorway
    J = DOOR27["jamb"]
    _post = 0.95
    _top = DOOR27["header"]["up"] + 0.10                 # over the door's header (2.60 over its pivot)
    cols = []
    for _s in (-1.0, 1.0):
        _lo, _hi = sorted((_s * _post, _s * HALF27))
        cols.append(_box27(_d, _lo, _hi, FACE27["outer"], FACE27["chamber"], -LIFT27, GANGWAY_H27 - LIFT27,
                           "%s airlock bulkhead wall collision" % _full))
        _lo, _hi = sorted((_s * J["across"], _s * _post))
        cols.append(_box27(_d, _lo, _hi, -J["face"], J["face"], -LIFT27, _top, "%s airlock jamb wall collision" % _full))
    cols.append(_box27(_d, -_post, _post, FACE27["outer"], FACE27["chamber"], _top, GANGWAY_H27 - LIFT27,
                       "%s airlock lintel collision" % _full))
    # -- the top of everything stays under the roof's glass (the hoods, the air conditioners: from their boxes)
    for _k in dressing:
        _o = p.added[_k]
        if _o["Mesh"]["Path"] in (HOOD27, AC27):
            _q = _o["Transform"]["Rotation"]
            _s3 = _o["Transform"]["Scale"]
            _mn, _mx = {HOOD27: ((-2.016, -0.008, 0.0), (0.024, 0.881, 2.001)),
                        AC27: ((-0.456, -0.643, -0.289), (0.0, 0.643, 0.289))}[_o["Mesh"]["Path"]]
            _top_z = max(_qrot25((_q["X"], _q["Y"], _q["Z"], _q["W"]),
                                 (x_ * _s3["X"], y_ * _s3["Y"], z_ * _s3["Z"]))[2]
                         for x_ in (_mn[0], _mx[0]) for y_ in (_mn[1], _mx[1]) for z_ in (_mn[2], _mx[2]))
            assert _o["Transform"]["Position"]["Z"] + _top_z <= fl + TOP_LIMIT27 + 0.002, (_o["Name"], _top_z)
    # -- the layout's door record
    dd = _byid27[_id]
    _s1 = sector_of(piv[0] + fw[0] * 1.2, piv[1] + fw[1] * 1.2, fl + 1.0)
    _s2 = sector_of(piv[0] - fw[0] * 1.2, piv[1] - fw[1] * 1.2, fl + 1.0)
    _secs = sorted([_s1["id"] if _s1 else None, _s2["id"] if _s2 else None], key=lambda s_: str(s_))
    assert sorted(dd["sectors"], key=lambda s_: str(s_)) == _secs, (_id, dd["sectors"], _secs)
    dd.update({"fitting": "airlock", "glass": False, "x": round(piv[0], 3), "y": round(piv[1], 3), "z": round(fl, 3),
               "cx": round(piv[0], 3), "cy": round(piv[1], 3), "yaw": _d["yaw"],
               "w": round(2.0 * J["across"], 2), "h": round(DOOR27["header"]["up"] + LIFT27, 2),
               "nx": 0.0, "ny": 1.0, "element": el})
    R27_DOORS.append({"id": _id, "yaw": _d["yaw"], "pivot": [round(c_, 4) for c_ in piv], "floor": round(fl, 4),
                      "chamber": [round(fw[0], 6), round(fw[1], 6)],
                      "faces": {"chamber": round(piv[1] + fw[1] * FACE27["chamber"], 4),
                                "outer": round(piv[1] + fw[1] * FACE27["outer"], 4)},
                      "door_walls": walls, "fills": fills, "caps": caps, "top_cap": top_cap, "dressing": len(dressing),
                      "screws": len(SCREWS27), "decals": decals, "particles": particles, "lights": lights,
                      "collision": cols,
                      "added": {"meshes": len(p.added) - _n0["meshes"], "elements": len(p.elements) - _n0["elements"],
                                "collisions": len(p.collisions) - _n0["collisions"]}})
    _log27("%s (the %s): Cynosure's airlock door (q305_airlock_doors) yaw %.0f at %.3f %.3f, its pivot %.3f over the floor; "
           "the bulkhead's faces at y %.3f (chamber, the gangway) and %.3f (outer); %d pieces of Cynosure's dressing (%d "
           "screw panels), %d bulkhead walls, 2 end caps, a top cap, %d decals, %d particles, %d lights, %d collision boxes"
           % (_id, NAMES27[_id], _d["yaw"], piv[0], piv[1], LIFT27, R27_DOORS[-1]["faces"]["chamber"],
              R27_DOORS[-1]["faces"]["outer"], len(dressing), len(SCREWS27), len(fills), len(decals), len(particles),
              len(lights), len(cols)))

# ================================================================================================ 3. what moves to the faces
_d028_27 = R27_DOORS[0]
_d712_27 = R27_DOORS[1]
assert abs(_d028_27["faces"]["outer"] - DY0) < 1e-6
# the arrivals' Orbital Air signs: from r25's thin bulkhead (DY0 - 0.05) to the chamber face, 5 cm off it as before
_arr27 = [k for k, o in p.added.items() if o.get("Name") == "Orbital Air sign (Sky Port, arrivals)"]
assert len(_arr27) == 2, len(_arr27)
for _k in _arr27:
    _pp = p.added[_k]["Transform"]["Position"]
    assert abs(_pp["Y"] - (DY0 - 0.05)) < 1e-6, _pp
    _pp["Y"] = round(_d028_27["faces"]["chamber"] - 0.05, 4)
    assert abs(_pp["X"] - XC) >= 1.8, _pp                     # clear of the door wall (|a| <= 1.52) and its panel
for _s in R25_LAYOUT["orbital_air"]["sky_entrance"]["arrivals"]["signs"]:
    _s["y"] = round(_d028_27["faces"]["chamber"] - 0.05, 4)
R25_LAYOUT["orbital_air"]["sky_entrance"]["arrivals"]["moved_r27"] = {"face": _d028_27["faces"]["chamber"],
                                                                      "beam_gone": True}
# r24's accent strips at the doors' feet (the lights project): each to the face it faces
STRIPS27 = []
for _dr, _plane in ((_d028_27, DY0), (_d712_27, HATCH_Y25)):
    _ks = sorted((k for k, o in LIGHTS_P.added.items() if o.get("Name") == "accent floor line"
                  and abs(_pos25(o)[0] - XC) < 4.0 and abs(_pos25(o)[1] - _plane) < 1e-3 and abs(_pos25(o)[2] - DECK_Z) < 0.1),
                 key=lambda k: (_pos25(LIGHTS_P.added[k])[0], _yaw25(LIGHTS_P.added[k])))
    assert len(_ks) == 4, (_dr["id"], len(_ks))
    for _k in _ks:
        _o = LIGHTS_P.added[_k]
        _ny = _m27.cos(_m27.radians(_yaw25(_o)))              # the strip's face: +y (yaw 0) or -y (yaw 180)
        _face = "chamber" if _ny * _dr["chamber"][1] > 0 else "outer"
        _o["Transform"]["Position"]["Y"] = round(_dr["faces"][_face], 4)
        STRIPS27.append({"door": _dr["id"], "id": _k, "face": _face, "y": _dr["faces"][_face],
                         "x": round(_pos25(_o)[0], 3), "yaw": round(_yaw25(_o), 1)})
assert len(STRIPS27) == 8 and len(LIGHTS_P.added) == R27_START["lights_strips"]
# r24's floor lines along the gangway's glass sides ran to r25's thin bulkheads (or through the hatch's): none runs into
# the thick ones -- cut 2 cm short of their faces; the one through the hatch's bulkhead becomes two
CUT27 = []
_spans27 = [tuple(sorted((dr["faces"]["chamber"], dr["faces"]["outer"]))) for dr in R27_DOORS]
_side27 = sorted((k for k, o in LIGHTS_P.added.items() if o.get("Name") == "accent floor line"
                  and min(abs(_pos25(o)[0] - CX0), abs(_pos25(o)[0] - CX1)) < 0.01 and abs(_pos25(o)[2] - DECK_Z) < 0.1
                  and abs(abs(_yaw25(o)) - 90.0) < 0.01), key=lambda k: (_pos25(LIGHTS_P.added[k])[0], _pos25(LIGHTS_P.added[k])[1]))
_dm27, _dn27 = 0.0, 0
for _k in _side27:
    _o = LIGHTS_P.added[_k]
    _p = _pos25(_o)
    _len = _o["Transform"]["Scale"]["X"] * _L24.STRIP_L
    _y0, _y1 = _p[1] - _len / 2.0, _p[1] + _len / 2.0
    _pieces = [(_y0, _y1)]
    for _b0, _b1 in _spans27:
        _nxt = []
        for _a0, _a1 in _pieces:
            if _a1 <= _b0 - 0.02 or _a0 >= _b1 + 0.02:
                _nxt.append((_a0, _a1))
                continue
            for _c0, _c1 in ((_a0, min(_a1, _b0 - 0.02)), (max(_a0, _b1 + 0.02), _a1)):
                if _c1 - _c0 >= _L24.MIN_PIECE:
                    _nxt.append((_c0, _c1))
        _pieces = _nxt
    if _pieces == [(_y0, _y1)]:
        continue
    assert 1 <= len(_pieces) <= 2, (_k, _pieces)
    _ids = [_k]
    for _i, (_c0, _c1) in enumerate(_pieces):
        if _i == 0:
            _t = _o
        else:
            import copy as _cp27
            _t = _cp27.deepcopy(_o)
            _nid = "a:" + uuid.uuid4().hex
            _t["Id"] = _nid
            LIGHTS_P.added[_nid] = _t
            if _k in LIGHTS_P.outliner["Entries"]:
                LIGHTS_P.outliner["Entries"][_nid] = dict(LIGHTS_P.outliner["Entries"][_k])
            _ids.append(_nid)
            _dn27 += 1
        _t["Transform"]["Position"]["Y"] = round((_c0 + _c1) / 2.0, 4)
        _t["Transform"]["Scale"]["X"] = round((_c1 - _c0) / _L24.STRIP_L, 4)
    _after = sum(LIGHTS_P.added[i_]["Transform"]["Scale"]["X"] * _L24.STRIP_L for i_ in _ids)
    _dm27 += _after - _len
    CUT27.append({"strip": _k, "x": round(_p[0], 3), "was": [round(_y0, 3), round(_y1, 3)],
                  "now": [[round(LIGHTS_P.added[i_]["Transform"]["Position"]["Y"] - LIGHTS_P.added[i_]["Transform"]["Scale"]["X"] *
                                 _L24.STRIP_L / 2.0, 3),
                           round(LIGHTS_P.added[i_]["Transform"]["Position"]["Y"] + LIGHTS_P.added[i_]["Transform"]["Scale"]["X"] *
                                 _L24.STRIP_L / 2.0, 3)] for i_ in _ids], "ids": _ids})
assert len(CUT27) == 4 and _dn27 == 2, (len(CUT27), _dn27)
R24_LAYOUT["strips"] += _dn27
R24_LAYOUT["by_kind"]["floor edges"] += _dn27
R24_LAYOUT["metres"] = round(R24_LAYOUT["metres"] + _dm27, 1)
_col27 = next((c_ for c_, look_ in _L24.LOOK.items() if look_ == LIGHTS_P.added[_side27[0]]["Mesh"]["Appearance"]), None)
if _col27 in R24_LAYOUT["by_colour"]:
    R24_LAYOUT["by_colour"][_col27] += _dn27

# ================================================================================================ 4. the layout
R25_LAYOUT["round_doors"]["replaced_r27"] = {"by": AIRLOCK27, "doors": sorted(REMOVED27)}
R26B_LAYOUT["replaced_r27"] = {"collars": sum(v["bulkhead collar"] for v in REMOVED27.values()),
                               "deck_corners": sum(v["bulkhead corner (deck face)"] for v in REMOVED27.values())}
R27_LAYOUT["airlock"] = {
    "template": AIRLOCK27, "opening": DOOR_PROPS["Opening"], "lift": LIFT27, "door": DOOR27,
    "faces": FACE27, "wall_scale_z": round(WALL_Z27, 4), "height": GANGWAY_H27, "top_limit": TOP_LIMIT27,
    "half": HALF27, "hoods": {"chamber": HOOD_SZ_C27, "outer": HOOD_SZ_O27}, "ac_drop_outer": AC_DROP_O27,
    "measured": {"place": "Cynosure, door A of the airlock chamber", "pivot": [-2091.877, -2244.465, -194.219], "yaw": -5.0,
                 "date": "2026-11-19", "roof_underside": 3.58},
    "doors": R27_DOORS, "removed": REMOVED27, "beam_gone": BEAM_GONE27, "strips": STRIPS27,
    "side_strips": {"cut": CUT27, "added": _dn27, "metres": round(_dm27, 3)},
    "signs": sorted(_arr27),
}
R27_LAYOUT["added"] = {"meshes": len(p.added) - R27_START["meshes"], "elements": len(p.elements) - R27_START["elements"],
                       "collisions": len(p.collisions) - R27_START["collisions"]}
_log27("the arrivals' Orbital Air signs at y %.3f (the chamber face, 5 cm off it); 8 accent strips on the new faces, %d "
       "along the glass cut at the bulkheads (+%d pieces, %+.2f m); the roof beam at the gate gone; net %+d meshes, %+d "
       "elements, %+d collisions; %d doors" % (
           _d028_27["faces"]["chamber"] - 0.05, len(CUT27), _dn27, _dm27, R27_LAYOUT["added"]["meshes"],
           R27_LAYOUT["added"]["elements"], R27_LAYOUT["added"]["collisions"], len(R17_LAYOUT["doors"])))
