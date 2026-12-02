# build29_xmas (r29; exec'd by build5.py after build29_dome.py, before the shift -- design frame): THE SKY DECK'S
# CHRISTMAS TREE.
#
# The owner (2026-11-27): "add a super high detailed tall large christmas tree with lights and presents underneath and a
# working moving red train going around it".
#
# On the Sky Deck's east floor, in front of the lifts, under the new glass dome (34 m of it over the tree): a round snowy
# dais (r 7.4), an 18 m fir dressed with baubles, garlands, a star and warm-white lights, presents under it on a velvet
# skirt, a brass fence round the dais, a toy station and a snowy tunnel on a round track (models/m_xmas.py). Where the
# tree stands (survey 2026-11-27, rays in NCWE Studio at 0.6 m): the dais clears the three vending machines on the east
# wall by 4.0..4.4 m, the Grand Lift's shaft by 4.1 m, the dock 2 checkpoint's hologram by 6.3 m, the T1 pole by 5.3 m.
# A project of its own, crystal_palace_xmas (a seasonal package: the world's other packages do not need it). The train
# (5 cars) and the four coloured strands of lights are the games' props (client/xmas.lua): the layout's r29.xmas tells
# them where; the warm strand, real lights in the canopy, at the star and three spots from the dome's frame are here.
# Deterministic: no random choices.
XMAS_C = (-14981.5, -5003.5)                    # the dais's centre (design frame)
XMAS_FLOOR = DECK_Z                             # the deck's floor
XM29 = {"centre": list(XMAS_C), "floor": XMAS_FLOOR}
_xr = _rad29(*XMAS_C)
assert 18.0 < _xr < 19.5, _xr
# the dais must clear the lift core and the east wall's vending machines (the survey's numbers)
assert XMAS_C[0] - 7.4 > -14993.0 + 4.0 and XMAS_C[0] + 7.4 < -14970.1 - 3.9
_vend29 = [o_ for o_ in p.elements.values() if o_.get("Name") == "sky deck vending"]
_vclear29 = min(_m29.hypot(_pxy29(o_)[0] - XMAS_C[0], _pxy29(o_)[1] - XMAS_C[1]) for o_ in _vend29) - 7.4 - 0.9
assert _vclear29 > 2.5, ("the dais crowds a vending machine", _vclear29)

# ---- the project
_xmas_path = os.path.join(os.path.dirname(os.path.abspath(dst)), os.path.splitext(os.path.basename(dst))[0] + "_xmas.ncwe")
_skel29x = {"SchemaVersion": 1, "Id": "29c4a1d0-5e7a-4b8e-9d21-2f6b0c9e1a29", "Name": "Crystal Palace - Christmas",
            "ArchiveProfile": p.d.get("ArchiveProfile", "vanilla-content-v1"), "Sources": {},
            "Changes": {"Modified": {}, "Added": {}, "Roads": {}, "Elements": {}, "Collisions": {},
                        "Outliner": {"Folders": {}, "Entries": {}}, "Traffic": {}, "CrowdProfiles": {}, "Elevators": {},
                        "Terrain": {}, "Materials": {}, "Notes": {}, "NavZones": {}, "NavTiles": {}}}
with open(_xmas_path, "w") as _f29:
    _j29.dump(_skel29x, _f29)
XMAS_P = Project(_xmas_path)
_MAIN29 = p
p = XMAS_P
XM29["file"] = os.path.basename(_xmas_path)
p.folder("CP Christmas tree (r29)", "#3FAF5F")
_XO = (XMAS_C[0], XMAS_C[1], XMAS_FLOOR)
XMAS_STATIC = ("cp_xmas_dais", "cp_xmas_track", "cp_xmas_decor", "cp_xmas_skirt", "cp_xmas_presents",
               "cp_xmas_tree_1", "cp_xmas_tree_2", "cp_xmas_tree_3", "cp_xmas_tree_4", "cp_xmas_ornaments",
               "cp_xmas_garland", "cp_xmas_bulbs_warm", "cp_xmas_star")
for _key in XMAS_STATIC:
    p.mesh(custom29(_key), _XO, name="christmas " + _key[8:].replace("_", " "))
# four small snowy pines on the snow (the Snow Realm's, a fifth of their size), between the track and the fence
for _k in range(4):
    _a = 45.0 + 90.0 * _k
    _x, _y = XMAS_C[0] + 6.85 * _m29.cos(_m29.radians(_a)), XMAS_C[1] + 6.85 * _m29.sin(_m29.radians(_a))
    p.mesh(custom29("cp_pine"), (_x, _y, XMAS_FLOOR + 0.30), yaw=(_a * 7.0) % 360.0, scale=0.17, name="christmas mini pine")
# the fence's collision: 24 chords round the rim, 1.1 m high (nobody walks onto the dais or into the train)
_NF = 24
for _k in range(_NF):
    _a0, _a1 = 360.0 * _k / _NF, 360.0 * (_k + 1) / _NF
    _am = _m29.radians((_a0 + _a1) / 2.0)
    _ch = 2.0 * 7.4 * _m29.sin(_m29.radians(180.0 / _NF)) + 0.12
    p.box((XMAS_C[0] + 7.3 * _m29.cos(_am), XMAS_C[1] + 7.3 * _m29.sin(_am), XMAS_FLOOR + 0.55), (0.3, _ch, 1.1),
          yaw=_m29.degrees(_am), name="christmas dais fence collision")
# the tree's trunk and the dais's top (anyone who gets in: the train's height is clear above it)
# (two squares inscribed in the round dais, turned 45 deg on each other: an octagon -- no step beyond its rim)
for _yw in (0.0, 45.0):
    p.box((XMAS_C[0], XMAS_C[1], XMAS_FLOOR + 0.15), (10.46, 10.46, 0.3), yaw=_yw, name="christmas dais collision")
p.box((XMAS_C[0], XMAS_C[1], XMAS_FLOOR + 6.0), (1.0, 1.0, 12.0), name="christmas tree trunk collision")
# lights: warm glows inside the canopy, the star's, three spots from the dome's frame onto the tree
for _k, (_z, _r, _a) in enumerate(((3.0, 1.6, 20), (5.5, 1.2, 140), (8.0, 1.0, 260), (10.5, 0.8, 30), (13.0, 0.6, 160),
                                     (15.5, 0.3, 280))):
    p.light((XMAS_C[0] + _r * _m29.cos(_m29.radians(_a)), XMAS_C[1] + _r * _m29.sin(_m29.radians(_a)), XMAS_FLOOR + 0.3 + _z),
            700, 5.5, temp=2600, name="christmas tree glow")
p.light((XMAS_C[0], XMAS_C[1], XMAS_FLOOR + 0.3 + 18.72), 1400, 7.0, color=(1.0, 0.78, 0.4), name="christmas star light")
_SPOTS29 = []
for _da in (-55.0, 0.0, 55.0):
    # on the dome's frame, 26 m out along the tree's bearing (+/- 55 deg), 4436 high, aimed at the tree's middle
    _brg = _m29.degrees(_m29.atan2(XMAS_C[1] - CY, XMAS_C[0] - CX)) + _da
    _sx, _sy = P(_brg, 26.0)
    _sz = SD_Z0 + _m29.sqrt(SD_R ** 2 - 26.0 ** 2) - 0.6
    _tx, _ty, _tz = XMAS_C[0], XMAS_C[1], XMAS_FLOOR + 8.0
    _dx, _dy, _dz = _tx - _sx, _ty - _sy, _tz - _sz
    p.light((_sx, _sy, _sz), 9000, 40, temp=3600, spot=True, yaw=_m29.degrees(_m29.atan2(-_dx, _dy)),
            pitch=_m29.degrees(_m29.atan2(_dz, _m29.hypot(_dx, _dy))), inner=9, outer=17, name="christmas tree spot")
    _SPOTS29.append([round(_sx, 3), round(_sy, 3), round(_sz, 3)])
# the train's cars and the four switched strands are the games' props (client/xmas.lua): a mesh only props use must
# still be placed in a project, or its package does not carry it -- one hidden copy each (a hundredth of its size)
# inside the dais
XMAS_PACKED = ["cp_xmas_loco", "cp_xmas_tender", "cp_xmas_car_gondola", "cp_xmas_car_coach", "cp_xmas_car_caboose",
               "cp_xmas_bulbs_red", "cp_xmas_bulbs_green", "cp_xmas_bulbs_blue", "cp_xmas_bulbs_gold"]
for _k, _key in enumerate(XMAS_PACKED):
    p.mesh(custom29(_key), (XMAS_C[0] + 1.5 + 0.3 * _k, XMAS_C[1], XMAS_FLOOR + 0.06), scale=0.01,
           name="christmas props pack " + _key[8:].replace("_", " "))

# ---- the Sky Deck dressed for Christmas (the owner, 2026-11-27: "also add giant candy canes and giant nutcracker around
# the tree area and maybe sky deck make the sky deck look more like christmas"; models/m_xmas2.py): giant candy canes
# round the dais's open side, two giant nutcrackers at its sides greeting the lifts, two more by the south gate, giant
# presents, giant baubles hanging from the dome, snow falling under it, coloured lights round its wall. Every spot is
# checked clear (the station's and the Sky Port's collision boxes and pieces, and what is placed here before it).
p.folder("CP Christmas Sky Deck (r29)", "#C8102E")
_occ29 = []                                                     # (x, y, r): what this section has placed


def _blocks29(x, y, r, z0, z1):
    """What stands within r of (x, y) between z0 and z1 (collision boxes, pieces' pivots, this section's)?"""
    for prj in (_MAIN29, SKYPORT_P, XMAS_P):
        for o_ in prj.collisions.values():
            nm_ = o_.get("Name") or ""
            if "floor" in nm_ or "ceiling" in nm_ or "dome" in nm_ or nm_.startswith("christmas sky deck"):
                continue
            cx_, cy_, cz_ = obj_pos(o_)
            h_ = o_["Shapes"][0]["HalfExtents"]
            if cz_ + h_["Z"] < z0 or cz_ - h_["Z"] > z1 or _m29.hypot(cx_ - x, cy_ - y) > 40.0:
                continue
            a_ = _m29.radians(obj_yaw(o_))
            lx_ = (x - cx_) * _m29.cos(a_) + (y - cy_) * _m29.sin(a_)
            ly_ = -(x - cx_) * _m29.sin(a_) + (y - cy_) * _m29.cos(a_)
            if _m29.hypot(max(abs(lx_) - h_["X"], 0.0), max(abs(ly_) - h_["Y"], 0.0)) < r:
                return nm_
        for o_ in list(prj.added.values()) + list(prj.elements.values()):
            nm_ = o_.get("Name") or ""
            if any(s_ in nm_ for s_ in ("floor", "runner", "ceiling", "dome", "light", "glow", "spot")) or nm_.startswith("christmas sky deck"):
                continue
            px_, py_, pz_ = obj_pos(o_)
            if z0 - 0.5 <= pz_ <= z1 and _m29.hypot(px_ - x, py_ - y) < r:
                return nm_
    for (ox_, oy_, or_) in _occ29:
        if _m29.hypot(ox_ - x, oy_ - y) < r + or_:
            return "this section's"
    return None


def _xmas_place29(key, cands, r, h, name, yaw_of, coll=None):
    """The first clear spot of cands [(x, y)]: the piece, its collision; (x, y) or None (logged)."""
    for (x_, y_) in cands:
        why_ = _blocks29(x_, y_, r, XMAS_FLOOR + 0.05, XMAS_FLOOR + h)
        if why_ is None:
            yw_ = yaw_of(x_, y_)
            p.mesh(custom29(key), (x_, y_, XMAS_FLOOR), yaw=yw_, name="christmas sky deck " + name)
            for (cx_, cy_, cz_, sx_, sy_, sz_) in (coll or [(0.0, 0.0, h / 2.0, 2 * r * 0.75, 2 * r * 0.75, h)]):
                c_, s_ = _m29.cos(_m29.radians(yw_)), _m29.sin(_m29.radians(yw_))
                p.box((x_ + cx_ * c_ - cy_ * s_, y_ + cx_ * s_ + cy_ * c_, XMAS_FLOOR + cz_), (sx_, sy_, sz_), yaw=yw_,
                      name="christmas sky deck %s collision" % name)
            _occ29.append((x_, y_, r))
            XM29.setdefault("deck", []).append({"key": key, "x": round(x_, 3), "y": round(y_, 3), "yaw": round(yw_, 2)})
            return (x_, y_)
        _log29("christmas sky deck: %s not at (%.1f, %.1f): %s" % (name, x_, y_, why_))
    _log29("christmas sky deck: no clear spot for %s" % name)
    XM29.setdefault("skipped", []).append(name)
    return None


def _ring29(a_deg, r):
    return (XMAS_C[0] + r * _m29.cos(_m29.radians(a_deg)), XMAS_C[1] + r * _m29.sin(_m29.radians(a_deg)))


def _face29(tx, ty):
    """The yaw that turns a piece's front (local +y) towards (tx, ty)."""
    return lambda x_, y_: _m29.degrees(_m29.atan2(-(tx - x_), ty - y_)) % 360.0


# two giant nutcrackers at the dais's sides, facing the lifts (the core's middle); two more by the south gate
_core29 = (CX, CY)
for _col, _ang in (("red", 132.0), ("blue", 228.0)):
    _xmas_place29("cp_xmas_nutcracker_" + _col, [_ring29(_ang + d_, r_) for r_ in (9.6, 10.2, 9.2) for d_ in (0.0, -4.0, 4.0)],
                  1.15, 5.9, "nutcracker " + _col, _face29(*_core29),
                  coll=[(0.0, 0.0, 0.24, 2.0, 2.0, 0.48), (0.0, 0.0, 3.0, 1.4, 1.1, 5.0)])
for _col, _sx in (("blue", -1.0), ("red", 1.0)):                # the south gate (dock 1's gangway at the deck's south)
    _xmas_place29("cp_xmas_nutcracker_" + _col, [(CX + _sx * d_, CY - 21.0 - e_) for d_ in (9.0, 10.5, 12.0, 7.5) for e_ in (0.0, 1.5, -1.5)],
                  1.15, 5.9, "nutcracker gate " + _col, _face29(CX, CY - 40.0),
                  coll=[(0.0, 0.0, 0.24, 2.0, 2.0, 0.48), (0.0, 0.0, 3.0, 1.4, 1.1, 5.0)])
# giant candy canes round the dais's open side (the hook leaning outwards), and a pair at the west side of the deck
for _ang in (0.0, 52.0, 104.0, 256.0, 308.0):
    _xmas_place29("cp_xmas_cane_giant", [_ring29(_ang + d_, 9.3) for d_ in (0.0, 5.0, -5.0, 10.0, -10.0)], 0.45, 4.6,
                  "candy cane", lambda x_, y_: _m29.degrees(_m29.atan2(y_ - XMAS_C[1], x_ - XMAS_C[0])) % 360.0,
                  coll=[(0.0, 0.0, 2.2, 0.36, 0.36, 4.4)])
for _sy in (-1.0, 1.0):
    _xmas_place29("cp_xmas_cane_giant", [(CX - 24.0 - e_, CY + _sy * (6.0 + d_)) for d_ in (0.0, 2.0, 4.0) for e_ in (0.0, 2.0, -2.0)],
                  0.45, 4.6, "candy cane west", lambda x_, y_: _m29.degrees(_m29.atan2(y_ - CY, x_ - CX)) % 360.0,
                  coll=[(0.0, 0.0, 2.2, 0.36, 0.36, 4.4)])
# giant presents between the canes, and by the west canes
for _ang in (26.0, 334.0, 78.0):
    _xmas_place29("cp_xmas_presents_giant", [_ring29(_ang + d_, r_) for r_ in (11.3, 12.0) for d_ in (0.0, 6.0, -6.0)], 1.5, 2.9,
                  "presents", _face29(*XMAS_C), coll=[(0.0, 0.0, 1.0, 1.7, 1.7, 2.0)])
_xmas_place29("cp_xmas_presents_giant", [(CX - 26.0 - e_, CY + d_) for d_ in (0.0, 2.0, -2.0) for e_ in (0.0, 1.5)], 1.5, 2.9,
              "presents west", _face29(CX, CY), coll=[(0.0, 0.0, 1.0, 1.7, 1.7, 2.0)])
# giant baubles hanging from the dome (each cord's top on the glass), half as big again as the model (2.5 m across on a 9 m
# cord): red, gold, green in turn; the outer ring lowest (9..10 m over the deck by the wall)
_BAUB29 = []
_bl29 = [(14.0, 40.0), (14.0, 160.0), (14.0, 280.0), (20.0, 100.0), (20.0, 220.0), (20.0, 340.0)]
_bl29 += [(26.0, 10.0 + 60.0 * k_) for k_ in range(6)] + [(30.0, 25.0 + 45.0 * k_) for k_ in range(8)]
# r37.2 (the owner, 2026-12-02: "there are some golden rods randomly placed in the admin dome remove them"): inside the
# crown (r < 18.3) the glass's sphere is cut off by the crown's ceiling (models/m_skydome.py: CEIL_Z over the springing,
# under the raised Head Admin Dome's floor), so the inner ring's cords, topped on the sphere, ran 2 m up through the
# ceiling and stood 1.8 m tall out of the dome's floor -- three gold rods. Their tops are under the ceiling now (12 mm,
# as Cloud Nine's clouds hang from it).
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath("build5.py")), "models"))
import m_skydome as _msd29x  # noqa: E402
_CEIL29X = SD_Z0 + _msd29x.CEIL_Z - 0.012
assert abs(_msd29x.R_CROWN - SD_CROWN_R) < 1e-6 and _CEIL29X < ADMIN_Z, (_CEIL29X, ADMIN_Z)
for _k, (_r, _a) in enumerate(_bl29):
    _bx, _by = P(_a, _r)
    if _m29.hypot(_bx - XMAS_C[0], _by - XMAS_C[1]) < 7.5:
        continue                                                # not over the tree
    _bz = SD_Z0 + _m29.sqrt(SD_R ** 2 - _r ** 2) - 0.05
    if _r < SD_CROWN_R:                                         # r37.2: under the crown's ceiling, not through it
        _bz = min(_bz, _CEIL29X)
    assert _bz - 1.5 * 7.85 > XMAS_FLOOR + 8.0, ("a bauble too low", _r, _a)
    p.mesh(custom29("cp_xmas_bauble_giant_" + ("red", "gold", "green")[_k % 3]), (_bx, _by, _bz), yaw=_a, scale=1.5,
           name="christmas sky deck giant bauble")
    _BAUB29.append([round(_bx, 3), round(_by, 3), round(_bz, 3)])
# snow falling under the dome (the Snow Realm's emitters: 24 m x 22.6 m), either side of the core
_SNOW29 = []
for (_dx, _dy) in ((-20.0, -11.0), (-20.0, 11.0), (24.0, -11.0), (24.0, 11.0)):
    effect("cp_snowfall", (CX + _dx, CY + _dy, XMAS_FLOOR + 16.0), yaw=0.0, name="christmas sky deck snowfall")
    _SNOW29.append([CX + _dx, CY + _dy])
# coloured lights round the dome's wall: red, green, gold, warm white in turn
_DLC29 = ((1.0, 0.12, 0.1), (0.15, 1.0, 0.25), (1.0, 0.65, 0.18), (1.0, 0.85, 0.6))
for _k in range(24):
    _lx, _ly = P(15.0 * _k + 7.5, SD_R - 1.4)
    p.light((_lx, _ly, XMAS_FLOOR + 5.4), 650, 7.0, color=_DLC29[_k % 4], name="christmas sky deck wall light")
XM29["deck_counts"] = {"nutcrackers": sum(1 for d_ in XM29.get("deck", []) if "nutcracker" in d_["key"]),
                       "canes": sum(1 for d_ in XM29.get("deck", []) if d_["key"] == "cp_xmas_cane_giant"),
                       "presents": sum(1 for d_ in XM29.get("deck", []) if d_["key"] == "cp_xmas_presents_giant"),
                       "baubles": len(_BAUB29), "snowfall": len(_SNOW29), "lights": 24}
XM29["baubles"], XM29["snowfall"] = _BAUB29, _SNOW29
_log29("christmas sky deck: %s; skipped: %s" % (XM29["deck_counts"], XM29.get("skipped", [])))
XMAS_P = p
p = _MAIN29

# ---- what the games need (client/xmas.lua via shared/station.lua): the train and the switched strands
XM29.update({
    "dais_r": 7.4, "track_r": 6.0, "rail_top": XMAS_FLOOR + 0.41, "tree_h": 18.0, "star_z": XMAS_FLOOR + 0.30 + 18.72,
    "train": [{"model": custom29(k_), "length": ln_} for k_, ln_ in (("cp_xmas_loco", 2.30), ("cp_xmas_tender", 1.20),
                                                                       ("cp_xmas_car_gondola", 1.50), ("cp_xmas_car_coach", 1.50),
                                                                       ("cp_xmas_car_caboose", 1.40))],
    "speed": 1.15,                              # m/s round the track: a lap in 33 s
    "strands": [{"color": c_, "model": custom29("cp_xmas_bulbs_" + c_)} for c_ in ("red", "green", "blue", "gold")],
    "glows": [{"color": c_, "rgb": rgb_, "x": round(XMAS_C[0] + 2.2 * _m29.cos(_m29.radians(a_)), 3),
               "y": round(XMAS_C[1] + 2.2 * _m29.sin(_m29.radians(a_)), 3), "z": round(XMAS_FLOOR + 6.0 + 1.5 * i_, 3)}
              for i_, (c_, rgb_, a_) in enumerate((("red", [1.0, 0.12, 0.08], 0), ("green", [0.15, 1.0, 0.25], 90),
                                                   ("blue", [0.25, 0.45, 1.0], 180), ("gold", [1.0, 0.65, 0.18], 270)))],
    "spots": _SPOTS29, "static": list(XMAS_STATIC), "packed": list(XMAS_PACKED),
    "headlamp": {"forward": 1.05, "up": 0.94},  # the loco's lamp, from its middle (m_xmas.loco)
    "counts": {"meshes": len(XMAS_P.added), "elements": len(XMAS_P.elements), "collisions": len(XMAS_P.collisions)},
})
R29_LAYOUT["xmas"] = XM29
_log29("the Christmas tree: a project of its own (%s): %d meshes, %d lights, %d collision boxes; the dais at (%.1f, %.1f), "
       "r %.1f m from the axis under the dome (%.1f m clear over the tree's star); vending machines %.1f m clear" % (
           XM29["file"], len(XMAS_P.added), len(XMAS_P.elements), len(XMAS_P.collisions), XMAS_C[0], XMAS_C[1], _xr,
           SD_Z0 + _m29.sqrt(SD_R ** 2 - _xr ** 2) - (XMAS_FLOOR + 0.30 + 19.6), _vclear29))
