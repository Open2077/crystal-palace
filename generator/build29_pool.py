# build29_pool (r29; exec'd by build5.py after build29_xmas.py, before the shift -- design frame): POOL TABLES IN THE
# PALACE'S CHILL AREAS.
#
# The owner (2026-11-27): "add pool table to crystal palace around the palace in convenient chill areas" -- asked:
# playable 8-ball now. Seven tables, each the game's billiard table (billiard_table_a: 3.17 x 1.75 m, its felt 0.800 m
# up, the cushions' noses at x +-1.39, y +-0.67 -- rays in NCWE Studio, 2026-11-27), its long side along the ring, under
# a free-standing brass lamp with three warm shades (models/m_pool.py; three spots under them), a cue stand at one end:
#   the Sky Lounge (L5) two, the nightclub's quiet end by its bar (L4) two, Cloud Nine (CN) two, the casino's Private
#   Salon (VS, VIP) one. r36 (the owner: "CLOUD 9 POOL TABLE - BAR TO LEAN ON FOR THE CUES TO REST AGAINST, MAKE THE
#   LAMPS HANG FROM THE CEILING INSTEAD"): Cloud Nine's two hang from its ceiling (cp_pool_lamp_hanging, no posts) and
#   their cues lean on a rail beyond one end of the table (cp_pool_cue_rail) instead of the floor stand.
# Where (the spots found by a sweep of every collision box at 0.12..2.2 m over the floor and the floor's own boxes under
# the table, 2026-11-27): each table with 1.35 m clear round it (cue and player; a 5.9 x 4.5 m box) on floor everywhere
# under it; the nightclub's away from its dance floor (DANCE, -145.5..-136.5 deg), the casino's off its red aisle.
# The games (crystal_palace_games, server/pool.lua) read r21.games: a "pool" kind (the table's frame: the felt, the balls,
# the seats -- two players stand at the long sides' middles), the tables (game "pool", friendly: no chips), the models.
# Deterministic: no random choices.
POOL_TABLE = B + "decoration\\recreation\\sports\\billiard_table\\billiard_table_a.mesh"
POOL_BOX = ((-1.585, -0.875, 0.0), (1.585, 0.875, 0.837))
POOL_CLEAR = (5.9, 4.5)
POOL_SPOTS = (
    # id, sector, where, project, theta, r, floor, appearance, vip
    ("P01", "L5", "Sky Lounge", "station", -45.0, 424.5, ZL, "default", False),
    ("P02", "L5", "Sky Lounge", "station", -36.0, 424.5, ZL, "default", False),
    ("P03", "L4", "Nightclub", "station", -135.05, 424.5, ZL, "nkt_red_gold", False),
    ("P04", "L4", "Nightclub", "station", -133.55, 424.5, ZL, "nkt_red_gold", False),
    ("P05", "CN", "Cloud Nine", "station", 189.0, 424.5, CN["floor"], "nkt_red_gold", False),
    ("P06", "CN", "Cloud Nine", "station", 201.25, 424.5, CN["floor"], "nkt_red_gold", False),
    ("P07", "VS", "Private Salon", "casino", 205.9, 286.25, D2_Z, "nkt_red_gold", True),
)
assert all(not (DANCE[0] - 1.0 <= s_[4] <= DANCE[1] + 1.0) for s_ in POOL_SPOTS if s_[1] == "L4"), "a pool table on the dance floor"
assert all(not (C_AISLE[0] - 2.5 < s_[5] < C_AISLE[1] + 2.5) for s_ in POOL_SPOTS if s_[3] == "casino"), "on the casino's aisle"


def _yaw_of29(q):
    x, y, z, w = q["X"], q["Y"], q["Z"], q["W"]
    return _m29.degrees(_m29.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))


def _boxes29(projects, floor, cx, cy, reach=25.0):
    """The collision boxes near (cx, cy): (x, y, z0, z1, hx, hy, yaw)."""
    out = []
    for prj in projects:
        for o in prj.collisions.values():
            pos = o["Transform"]["Position"]
            if abs(pos["X"] - cx) > reach + 10 or abs(pos["Y"] - cy) > reach + 10:
                continue
            yaw = _yaw_of29(o["Transform"]["Rotation"])
            for s_ in o["Shapes"]:
                h = s_["HalfExtents"]
                sp = s_["Position"]
                c, si = _m29.cos(_m29.radians(yaw)), _m29.sin(_m29.radians(yaw))
                bx, by = pos["X"] + sp["X"] * c - sp["Y"] * si, pos["Y"] + sp["X"] * si + sp["Y"] * c
                bz = pos["Z"] + sp["Z"]
                out.append((bx, by, bz - h["Z"], bz + h["Z"], h["X"], h["Y"], yaw + _yaw_of29(s_["Rotation"])))
    return out


def _corners29(cx, cy, hx, hy, yaw):
    c, s = _m29.cos(_m29.radians(yaw)), _m29.sin(_m29.radians(yaw))
    return [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]


def _overlap29(A, Bq):
    for poly in (A, Bq):
        for i in range(4):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % 4]
            nx, ny = y2 - y1, x1 - x2
            pa = [nx * px + ny * py for px, py in A]
            pb = [nx * px + ny * py for px, py in Bq]
            if max(pa) < min(pb) or max(pb) < min(pa):
                return False
    return True


def _local29(x, y, yaw, lx, ly):
    c, s = _m29.cos(_m29.radians(yaw)), _m29.sin(_m29.radians(yaw))
    return x + lx * c - ly * s, y + lx * s + ly * c


POOL29 = {"tables": [], "models": {}}
# the casino's project before the tables (r20 and r21 recorded its totals; the checks count what each round added)
_c0_29 = {"meshes": len(CASINO_P.added), "elements": len(CASINO_P.elements), "collisions": len(CASINO_P.collisions),
          "lights": CASINO_P.count["lights"]}
_main_pool29 = p
_pool_projects29 = {"station": p, "casino": CASINO_P}
for _id, _sec, _where, _proj, _th, _r, _fl, _app, _vip in POOL_SPOTS:
    _x, _y = P(_th, _r)
    _yaw = _th + 90.0
    _prj = _pool_projects29[_proj]
    # the spot must still be free (a later change round it would show here): no box in the clearance at 0.12..2.2 m,
    # floor under the table's nine points
    _bx = _boxes29((p, CASINO_P, SKYPORT_P), _fl, _x, _y)
    _fp = _corners29(_x, _y, POOL_CLEAR[0] / 2.0, POOL_CLEAR[1] / 2.0, _yaw)
    _hit = [b_ for b_ in _bx if b_[3] > _fl + 0.12 and b_[2] < _fl + 2.2 and _overlap29(_fp, _corners29(b_[0], b_[1], b_[4], b_[5], b_[6]))]
    assert not _hit, ("pool table %s: something in its way" % _id, _hit[:3])
    _floors = [b_ for b_ in _bx if abs(b_[3] - _fl) < 0.12]
    for _u in (-1.6, 0.0, 1.6):
        for _v in (-0.9, 0.0, 0.9):
            _px, _py = _local29(_x, _y, _yaw, _u, _v)
            assert any(_overlap29(_corners29(_px, _py, 0.01, 0.01, 0.0), _corners29(b_[0], b_[1], b_[4], b_[5], b_[6]))
                       for b_ in _floors), ("pool table %s: no floor under %.2f %.2f" % (_id, _u, _v))
    _prj.folder("CP Pool tables (r29)", "#3FA36B")
    _prj.mesh(POOL_TABLE, (_x, _y, _fl), yaw=_yaw, app=_app, name="pool table %s" % _id)
    _prj.box((_x, _y, _fl + 0.42), (3.17, 1.75, 0.84), yaw=_yaw, name="pool table collision %s" % _id)
    _hung = _sec == "CN"        # r36: Cloud Nine's lamps hang from its ceiling (7 m), its cues rest on a lean rail
    if _hung:
        _prj.mesh(custom29("cp_pool_lamp_hanging"), (_x, _y, _fl), yaw=_yaw, name="pool lamp %s" % _id)
    else:
        _prj.mesh(custom29("cp_pool_lamp"), (_x, _y, _fl), yaw=_yaw, name="pool lamp %s" % _id)
        for _sx in (-1.0, 1.0):     # the lamp's posts: a slim box each (nobody walks through them)
            _qx, _qy = _local29(_x, _y, _yaw, _sx * 1.95, 0.0)
            _prj.box((_qx, _qy, _fl + 1.1), (0.08, 0.08, 2.2), yaw=_yaw, name="pool lamp post collision %s" % _id)
    for _lx in (-0.95, 0.0, 0.95):
        _qx, _qy = _local29(_x, _y, _yaw, _lx, 0.0)
        _prj.light((_qx, _qy, _fl + 1.50), 1100, 4.0, temp=3000, spot=True, pitch=-90.0, inner=35, outer=62,
                   name="pool lamp light %s" % _id)
    _rail = None
    if _hung:
        # r36: the cue rail beyond one end of the table, across it, the cues' side to the table: the first end whose
        # 1.9 x 0.6 m footprint is clear (0.12..1.5 m over the floor) with floor under it
        for _ex in (-1.0, 1.0):
            _rx, _ry = _local29(_x, _y, _yaw, _ex * 3.10, 0.0)
            _ryaw = _yaw + (90.0 if _ex < 0 else -90.0)
            _rcx, _rcy = _local29(_rx, _ry, _ryaw, 0.0, -0.13)            # the footprint's middle (rail and cues)
            _rfp = _corners29(_rcx, _rcy, 0.98, 0.30, _ryaw)
            if any(b_[3] > _fl + 0.12 and b_[2] < _fl + 1.5 and _overlap29(_rfp, _corners29(b_[0], b_[1], b_[4], b_[5], b_[6]))
                   for b_ in _bx):
                continue
            if not all(any(_overlap29(_corners29(px_, py_, 0.01, 0.01, 0.0), _corners29(b_[0], b_[1], b_[4], b_[5], b_[6]))
                           for b_ in _floors) for px_, py_ in _rfp):
                continue
            _rail = (_rx, _ry, _ryaw)
            break
        assert _rail, ("pool table %s: no room for its cue rail at either end" % _id)
        _prj.mesh(custom29("cp_pool_cue_rail"), (_rail[0], _rail[1], _fl), yaw=_rail[2], name="pool cue rail %s" % _id)
        _rcx, _rcy = _local29(_rail[0], _rail[1], _rail[2], 0.0, -0.13)
        _prj.box((_rcx, _rcy, _fl + 0.55), (1.9, 0.6, 1.1), yaw=_rail[2], name="pool cue rail collision %s" % _id)
    else:
        _sx_, _sy_ = _local29(_x, _y, _yaw, -2.55, -0.9)
        _prj.mesh(custom29("cp_pool_cue_stand"), (_sx_, _sy_, _fl), yaw=_yaw + 90.0, name="pool cue stand %s" % _id)
        _prj.box((_sx_, _sy_, _fl + 0.5), (0.45, 0.25, 1.0), yaw=_yaw + 90.0, name="pool cue stand collision %s" % _id)
    _seats = []
    for _k, (_lx, _ly) in enumerate(((0.0, -1.25), (0.0, 1.25))):
        _qx, _qy = _local29(_x, _y, _yaw, _lx, _ly)
        _seats.append({"n": _k + 1, "lx": _lx, "ly": _ly, "x": _qx, "y": _qy, "type": "stand",
                       "yaw": _m29.degrees(_m29.atan2(-(_x - _qx), _y - _qy))})
    POOL29["tables"].append({"id": _id, "sector": _sec, "where": _where, "project": _proj, "x": _x, "y": _y, "z": _fl,
                             "yaw": _yaw, "appearance": _app, "vip": _vip, "lamp": "hanging" if _hung else "floor",
                             "cues": "rail" if _hung else "stand",
                             "rail": [round(_rail[0], 4), round(_rail[1], 4), round(_rail[2], 3)] if _rail else None})
    R21_LAYOUT["games"]["tables"].append({
        "id": _id, "game": "pool", "mesh": "billiard_table_a", "spots": "pool", "where": _where.lower(),
        "zone": "salon" if _vip else "pool", "room": _where, "x": _x, "y": _y, "z": _fl, "yaw": _yaw, "tier": "std",
        "limits": [0, 0], "pose": "stand", "seats": _seats})
p = _main_pool29
# the balls and the cue are the games' props (client/props.lua): a mesh only props use must still be placed in a
# project, or its package does not carry it. The games' models travel in the casino's package (r21: the cashier's
# showcase), so one hidden set (a hundredth of their size) goes inside the Private Salon's table (P07, the casino's)
_t07 = [t_ for t_ in POOL29["tables"] if t_["project"] == "casino"]
assert len(_t07) == 1 and _t07[0]["id"] == "P07", "the hidden set goes with the casino's own pool table"
_t07 = _t07[0]
CASINO_P.folder("CP Pool tables (r29)", "#3FA36B")
POOL29["packed"] = []
for _k, _key in enumerate(["cp_pool_ball_%d" % n_ for n_ in range(16)] + ["cp_pool_cue"]):
    _qx, _qy = _local29(_t07["x"], _t07["y"], _t07["yaw"], -0.8 + 0.1 * _k, 0.0)
    CASINO_P.mesh(custom29(_key), (_qx, _qy, _t07["z"] + 0.35), yaw=_t07["yaw"], scale=0.01, name="pool props pack " + _key[8:])
    POOL29["packed"].append(_key)
POOL29["packed_in"] = "P07"
POOL29["casino_objects"] = {"meshes": len(CASINO_P.added) - _c0_29["meshes"], "elements": len(CASINO_P.elements) - _c0_29["elements"],
                            "collisions": len(CASINO_P.collisions) - _c0_29["collisions"],
                            "lights": CASINO_P.count["lights"] - _c0_29["lights"]}
CAS20["objects"] = {"meshes": len(CASINO_P.added), "elements": len(CASINO_P.elements), "collisions": len(CASINO_P.collisions),
                    "lights": CASINO_P.count["lights"]}
# the kind: the table's frame for the games (the felt, the balls' rest height, the cushions, the pockets, the seats)
R21_LAYOUT["games"]["kinds"]["pool"] = {
    "center": [0.0, 0.0], "felt": 0.800, "print": 0.800, "chip_z": 0.800, "ball_r": 0.0285, "noses": [1.39, 0.67],
    "seats": [{"x": 0.0, "y": -1.25}, {"x": 0.0, "y": 1.25}], "lamp_z": 1.5}
R21_LAYOUT["games"]["limits"]["pool"] = {"std": [0, 0], "high": [0, 0]}
for _n in range(16):
    R21_LAYOUT["games"]["models"]["pool_ball_%d" % _n] = custom29("cp_pool_ball_%d" % _n)
R21_LAYOUT["games"]["models"]["pool_cue"] = custom29("cp_pool_cue")
POOL29["models"] = {"balls": 16, "cue": custom29("cp_pool_cue")}
R29_LAYOUT["pool"] = POOL29
_log29("pool: %d tables (%s), each under a lamp with three spots, a cue stand, collision; the games' pool kind, 16 balls "
       "and a cue" % (len(POOL29["tables"]), ", ".join("%s %s" % (t_["id"], t_["sector"]) for t_ in POOL29["tables"])))
