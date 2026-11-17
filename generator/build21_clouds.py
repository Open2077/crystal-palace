# build21_clouds.py (exec'd by build5.py after build21_games.py, before the shift -- design frame): CLOUD NINE.
#
# The owner (2026-11-17): "find some ring space not modeled in the interior and make a cloud area with the in game cloud
# meshes from the clouds place in cyberpunk 2077 the vip bar area has clouds on the roof you can add make those the roof".
#
# Ring L's last unbuilt stretch, 186..210 deg: between the crew quarters' end wall (186, build20_ringl) and the
# nightclub's end wall (210 = -150, build5). Probed in NCWE Studio on r20h (2026-11-17): no hull inside it above the
# floor (the hull's bottom slopes 11..2 m under it), so no cut. Cloud Nine is the nightclub's VIP lounge:
#   the way in   a door (D708) in the club's end wall, by the glass beside the DJ stage (r 412.15..413.95: the stage
#                fills 414..435 and the outer side has pilasters)
#   the roof     Clouds' own VIP roof (Japantown, q105_clouds_roof): its balloon clouds a..e, hundreds of them in drifts
#                under a dark ceiling 7 m up, lit from below in rose, lilac and blue
#   inside       a host desk at the door, an island bar in the middle, plush lounges on rugs, view lounges along the
#                glass onto the hub, tall tables, a piano stage at the far end, neon CLOUD NINE on the outer wall
# It is built into the casino's project (the palace's own is near Studio's 64 MiB); the door, the sector and the
# monitoring wall's label are the palace's. Deterministic: seeded choices only.
import math as _m21c
import random as _rnd21c

CN_A0, CN_A1 = 186.0, 210.0
CN_H = 7.0
CN_DOOR = (412.15, 413.95, 2.8)          # (r_a, r_b, height): the club's end wall's doorway
CLOUDS = "base\\environment\\decoration\\unique\\quest\\q105\\q105_clouds_roof\\clouds_roof_ballons_%s.mesh"
# the balloons' own looks (asset_info): a default/var1/dollhouse_blue_light/combat, b default/dollhouse_pink_light,
# c default/var1/dollhouse_pink_light/combat, d default/combat, e default/dollhouse_pink_lighter
CLOUD_APPS = {"a": ("default", "var1", "dollhouse_blue_light"), "b": ("default", "dollhouse_pink_light"),
              "c": ("default", "var1", "dollhouse_pink_light"), "d": ("default",), "e": ("default", "dollhouse_pink_lighter")}
CLOUD_SIZE = {"a": (0.909, 1.07), "b": (0.814, 0.881), "c": (0.379, 0.373), "d": (0.223, 0.222), "e": (0.298, 0.3)}
LILAC, ROSE21, SKY21 = (0.78, 0.55, 1.0), (1.0, 0.42, 0.66), (0.42, 0.66, 1.0)
CN = R21_LAYOUT.setdefault("clouds", {})
CN.update({"a0": CN_A0, "a1": CN_A1, "floor": FL, "height": CN_H, "door": list(CN_DOOR)})

# ---------------------------------------------------------------------------------------------- the palace's side
# the sector (first match: before LX, whose whole ring it would otherwise be)
_lx21 = next(i for i, s_ in enumerate(SECTORS) if s_["id"] == "LX")
SECTOR21 = dict(id="CN", name="Cloud Nine", kind="ring", a0=CN_A0, a1=CN_A1, r0=410.5, r1=438.5, z0=FL - 2.0,
                z1=FL + CN_H + 1.0)
SECTORS.insert(_lx21, SECTOR21)
# the door in the club's end wall (build17 left it for now): D708, the club on one side, Cloud Nine on the other
p = _MAIN_P
p.folder("CP L3 Nightclub", "#DE6FB4")
_cn_rec = [d_ for d_ in DEFERRED17 if d_["name"] == "club end wall"]
assert len(_cn_rec) == 1, [d_["name"] for d_ in DEFERRED17]
_cn_door = place_door17(_cn_rec[0])
assert sorted(map(str, _cn_door["sectors"])) == ["CN", "L4"], (_cn_door["id"], _cn_door["sectors"])
CN["door_id"] = _cn_door["id"]
CN["door_rec"] = {k_: _cn_door[k_] for k_ in ("id", "name", "kind", "fitting", "glass", "x", "y", "z", "w", "h", "sectors")}
# a neon sign over the door on the club's side: CLOUD NINE (the club's end wall faces +1: its letters face the club)
_sx21, _sy21 = P(CN_A1 + _m21c.degrees(0.26 / 413.0), (CN_DOOR[0] + CN_DOOR[1]) / 2.0)     # in front of the wall's face
plate_text("CLOUD NINE", _sx21, _sy21, FL + CN_DOOR[2] + 0.25, CN_A1, scale=0.32, app=GLOW, name="cloud nine door sign")
# the monitoring wall is full (100 screens): the nightclub's screen shows Cloud Nine too
_mo21 = R15_LAYOUT["monitoring"]
_l4 = next(s_ for s_ in _mo21["screens"] if s_["id"] == "L4")
_l4x, _l4y = P(_l4["th"], MO_R - 0.04)
_l4_gone = [k for k, o in p.added.items() if (o.get("Name") or "").startswith("monitoring label ") and
            _m21c.hypot(obj_pos(o)[0] - _l4x, obj_pos(o)[1] - _l4y) < 0.6 and
            min(abs(obj_pos(o)[2] - (_l4["z"] - 0.115)), abs(obj_pos(o)[2] - (_l4["z"] - 0.2))) < 0.002]
assert 3 <= len(_l4_gone) <= 30, ("the L4 screen's labels", len(_l4_gone))
for k in _l4_gone:
    p.delete(k)
p.folder("CP T2 Monitoring office", "#4FA3FF")
plate_text("L4 CN", _l4x, _l4y, _l4["z"] - 0.115, _l4["th"] + 90.0, scale=0.34, app=GLOW, name="monitoring label")
plate_text("CLUB AND CLOUD NINE", _l4x, _l4y, _l4["z"] - 0.2, _l4["th"] + 90.0, scale=0.2, app=GLOW, name="monitoring label")
_l4.update({"ids": ["L4", "CN"], "label": "CLUB AND CLOUD NINE"})
CN["monitoring"] = {"screen": "L4", "labels_replaced": len(_l4_gone)}
NEW_POINTS["clouds"] = tuple(list(P(CN_A1 - 0.6, (CN_DOOR[0] + CN_DOOR[1]) / 2.0)) + [FL + 0.05, CN_A1 - 0.6 + 180.0])

# ---------------------------------------------------------------------------------------------- the lounge (casino project)
p = CASINO_P
_cn0 = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions), "lights": p.count["lights"]}
_rCN = _rnd21c.Random(2109)
_DW0 = len(DOORWAYS)
CNT21 = {}


def _k21(key, n=1):
    CNT21[key] = CNT21.get(key, 0) + n


p.folder("CP Cloud Nine (r21)", "#F2A7D6")
shell(FL, CN_A0, CN_A1, lambda m, r: "mikoshi_white", ceiling="dark", height=CN_H, name="cloud nine")
radial_wall(CN_A0, FL, CN_H, +1, name="cloud nine end wall")
radial_wall(CN_A1, FL, CN_H, -1, door=CN_DOOR, name="cloud nine entrance wall")
del DOORWAYS[_DW0:]                     # the doorway's door is the club's record (D708): not a second one here
_k21("shell segments", int(round((CN_A1 - CN_A0) / DT)))

# ---- the roof: drifts of balloon clouds hanging from the ceiling
# a jittered grid (2.4 m), each cell a big cloud (a or b, 1.4..2.2x) and one or two small ones round it; each hangs
# from just under the ceiling, a little lower or higher (about 2.8 M triangles in all: the balloons have no LODs)
_ceil = FL + CN_H - 0.012
_cells = []
_th_step = _m21c.degrees(2.4 / 424.5)
_th = CN_A0 + 0.45
while _th < CN_A1 - 0.45:
    _r = R_IN + 0.9
    while _r < R_OUT - 0.9:
        _cells.append((_th + _rCN.uniform(-0.3, 0.3) * _th_step, _r + _rCN.uniform(-0.45, 0.45)))
        _r += 2.4
    _th += _th_step
_clouds = []
for _th, _r in _cells:
    _big = "a" if _rCN.random() < 0.4 else "b"
    _sc = _rCN.uniform(1.4, 2.2)
    _app = _rCN.choice(CLOUD_APPS[_big])
    _drop = _rCN.uniform(0.0, 0.35)
    put({"path": CLOUDS % _big}, _th, _r, _ceil - _drop, yaw_local=_rCN.uniform(0, 360), scale=_sc, app=_app,
        name="cloud nine cloud")
    _clouds.append((_big, _th, _r, _sc))
    for _j in range(_rCN.choice((1, 2, 2))):
        _sm = _rCN.choice("ccdee")
        _ang = _rCN.uniform(0, 2 * _m21c.pi)
        _d = _rCN.uniform(0.6, 1.0) * _sc
        _lx, _ly = _d * _m21c.cos(_ang), _d * _m21c.sin(_ang)
        _rr = _r - _ly
        if not (R_IN + 0.25 < _rr < R_OUT - 0.25):
            continue
        put({"path": CLOUDS % _sm}, _th, _r, _ceil - _rCN.uniform(0.0, 0.5), yaw_local=_rCN.uniform(0, 360),
            scale=_rCN.uniform(1.0, 1.8), app=_rCN.choice(CLOUD_APPS[_sm]), lx=_lx, ly=_ly, name="cloud nine cloud")
        _clouds.append((_sm, _th, _rr, 1.0))
_k21("clouds", len(_clouds))
CN["clouds"] = {"count": len(_clouds), "big": sum(1 for c_ in _clouds if c_[0] in "ab"), "cells": len(_cells),
                "ceiling": _ceil}
# the light under them: rose, lilac and sky in turn, every 6 m in three rows
_lk = 0
_th = CN_A0 + 0.5
while _th < CN_A1 - 0.4:
    for _r in (416.0, 424.5, 433.0):
        light(_th, _r, FL + CN_H - 1.6, 1100, 7.5, color=(ROSE21, LILAC, SKY21)[_lk % 3], name="cloud nine cloud light")
        _lk += 1
    _th += _m21c.degrees(6.0 / 424.5)
_k21("lights", _lk)

# ---- the way in: the host's desk by the door, a sign on the outer wall
_hd = CN_A1 - 1.0
o_ = outw(_hd)
bar_line(P(_hd - 0.25, 416.6), P(_hd + 0.25, 416.6), FL, (-o_[0], -o_[1]), app="purple", name="cloud nine host desk")
box_polar(_hd, 416.9, FL, FL + 1.1, chord(416.6, 0.5) + 0.1, 0.7, "cloud nine host desk collision")
light(_hd, 416.0, FL + 3.0, 600, 5, color=ROSE21, name="cloud nine host light")
sign_polar("CLOUD NINE", (CN_A0 + CN_A1) / 2.0, R_OUT - 0.5, FL + 4.6, 3.0, app=GLOW, facing="in", name="cloud nine sign")
_k21("signs")

# ---- the island bar in the middle, tall tables round it
_bm = 199.0
island_bar(_bm, 424.5, FL, a=4.2, b=1.7, lamp="purple", sign=False, light_col=ROSE, name="cloud nine bar")
_k21("bars")
for _side in (-1, 1):
    for _j in range(2):
        _tt = _bm + _side * (_m21c.degrees((4.2 + 2.2 + 1.9 * _j) / 424.5))
        for _rt in (421.0, 428.0):
            put(TABLE_TALL, _tt, _rt, FL, app="violet", name="cloud nine tall table")
            for _d in (0.95, -0.95):
                put(LOUNGE_CHAIR, _tt, _rt, FL, yaw_local=0.0 if _d > 0 else 180.0, ly=_d, app="violet", name="cloud nine chair")
            box_polar(_tt, _rt, FL, FL + 1.1, 1.3, 1.3, "cloud nine tall table collision")
            _k21("tall tables")

# ---- lounges on rugs (two rows between the bar and the walls), view lounges along the glass
_lounge_ths = [206.0, 203.0, 195.0, 192.0]
for _lt in _lounge_ths:
    for _rl in (420.0, 429.5):
        put(RUG, _lt, _rl, FL + 0.004, scale=(2.7, 1.9, 1.0), app=_rCN.choice(("red_pastel", "cream", "Purple")),
            name="cloud nine rug")
        lounge(_lt, _rl, FL, yaw_local=90.0, name="cloud nine lounge")
        for _d in (2.3, -2.3):            # the two sofas (along the ring, either side of the table)
            _x, _y = P(_lt, _rl)
            _t = tang(_lt)
            p.box((_x + _t[0] * _d, _y + _t[1] * _d, FL + 0.45), (0.95, 3.5, 0.9), yaw=_lt + 90.0, name="cloud nine sofa collision")
        _k21("lounges")
_view_ths = [CN_A0 + 1.6 + 3.1 * k for k in range(6)]          # 187.6 .. 203.1: the way in stays clear
for _vt in _view_ths:
    lounge_view(_vt, 416.5, FL, "cloud nine view lounge")
    box_polar(_vt, 416.5, FL, FL + 0.9, 3.5, 0.95, "cloud nine view sofa collision")
    for _sd in (1, -1):
        _x, _y = P(_vt, 416.5)
        _t, _o = tang(_vt), outw(_vt)
        _cx, _cy = _x + _t[0] * _sd * 2.7 - _o[0] * 1.8, _y + _t[1] * _sd * 2.7 - _o[1] * 1.8
        p.box((_cx, _cy, FL + 0.45), (0.95, 3.5, 0.9), yaw=_vt + 90.0, name="cloud nine view sofa collision")
    _k21("view lounges")

# ---- the piano stage at the far end (against the crew quarters' wall): 0.45 m up, r 419..430, 0.9 deg; a dance rug
_st0, _st1 = CN_A0, CN_A0 + 0.9
_sr0, _sr1, _sh = 419.0, 430.0, 0.45
_sm = (_st0 + _st1) / 2.0
put(A["AR_FLOOR"], _sm, (_sr0 + _sr1) / 2.0, FL + _sh, scale=(chord(_sr1, _st1 - _st0) / 6.0, (_sr1 - _sr0) / 6.0, 1),
    app="mikoshi_white", anchor=(-3, -3, 0.003), name="cloud nine stage floor")
box_polar(_sm, (_sr0 + _sr1) / 2.0, FL, FL + _sh, chord(_sr1, _st1 - _st0), _sr1 - _sr0, "cloud nine stage collision")
chord_wall(P(_st1, _sr0), P(_st1, _sr1), FL, [(A["AR_WALL2"], _sh)], tang(_st1), name="cloud nine stage front", collision=False)
_o0, _o1 = outw(_sm), outw(_sm)
chord_wall(P(_st0, _sr0), P(_st1, _sr0), FL, [(A["AR_WALL2"], _sh)], (-_o0[0], -_o0[1]), name="cloud nine stage side", collision=False)
chord_wall(P(_st0, _sr1), P(_st1, _sr1), FL, [(A["AR_WALL2"], _sh)], (_o1[0], _o1[1]), name="cloud nine stage side", collision=False)
put(PIANO, _sm, 424.5, FL + _sh, yaw_local=-90.0, name="cloud nine piano")
box_polar(_sm, 424.5, FL + _sh, FL + _sh + 1.1, 2.5, 2.1, "cloud nine piano collision")
put(RUG, _st1 + 0.75, 424.5, FL + 0.004, scale=(2.8, 4.0, 1.0), app="Purple", name="cloud nine dance rug")
for _r in (420.5, 424.5, 428.5):
    light(_sm, _r, FL + CN_H - 0.8, 1400, 8, color=LILAC, name="cloud nine stage light")
_k21("stage")
CN["counts"] = dict(CNT21)
CN["parts"] = {"bar": _bm, "lounges": _lounge_ths, "view_lounges": _view_ths, "stage": [_st0, _st1], "host_desk": _hd}
# what Cloud Nine added to the casino's project, and the project's new totals (r20 recorded them before r21's additions)
CN["objects"] = {"meshes": len(p.added) - _cn0["meshes"], "elements": len(p.elements) - _cn0["elements"],
                 "collisions": len(p.collisions) - _cn0["collisions"], "lights": p.count["lights"] - _cn0["lights"]}
CAS20["objects"] = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions),
                    "lights": p.count["lights"]}
p = _MAIN_P
_log21("Cloud Nine (ring L %.0f..%.0f, %.0f m high): %d clouds (%d big) in %d drifts, %d lights, door %s from the club; %s" % (
    CN_A0, CN_A1, CN_H, len(_clouds), CN["clouds"]["big"], len(_cells), _lk, CN["door_id"], dict(CNT21)))
