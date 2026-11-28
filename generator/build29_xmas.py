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
p.box((XMAS_C[0], XMAS_C[1], XMAS_FLOOR + 0.15), (14.4, 14.4, 0.3), name="christmas dais collision")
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
