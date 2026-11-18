# build23.py (exec'd by build5.py after build22.py, before the shift -- design frame): r23, the Terrarium.
#
# The owner (2026-11-17): "add snakes and iguanas to the terrarium that move  around add real pond water and waterfall".
#
#   B. the ponds: the water was already the game's own (r12: copies of a city pool's worldWaterPatchNode, the look
#      Arasaka Tower's own jungle pond wears); what made the ponds read as swimming pools was round it -- tiled pool
#      beds and walls, teal lights under the water, a few small stones. Now they are made like the jungle pond in
#      Arasaka Tower: the water to the brim and as flat as the game's pond (scale z 0.1), dark beds and banks, the
#      game's jungle rocks along every bank (half in the water, a collision each), plants leaning over the water, a
#      few stones out in the water and fish.
#   C. the waterfall: the old one (a combat zone waterfall sheet scaled down from the ceiling) is gone. A cliff of the
#      game's jungle rocks stands against the outer wall over the rock pool (waterfall_cliff.py), and the game's own
#      Arasaka Tower jungle waterfall (q113: the fall, its foam, the surface where it lands) pours off a ledge near its
#      top with the offsets it has in the tower. The game's waterfall sound at its foot, the tower jungle's birds in
#      the canopy.
#   A. the animals: three snakes (a Burmese python along the outer garden by the walk, an emerald tree boa round its
#      own patch of the inner garden, another crossing the walk round the big ramon tree) and four iguanas (two by the
#      gate, one on the strip between the east pond and the glass, one in the far garden). They belong to crystal_palace
#      (client/terrarium.lua): every game makes them as local props while its player is in or near the Terrarium and
#      moves them by the server's clock, so every player sees each animal in the same place at the same moment.
#      Here: their routes (terrarium_routes.json, made by plan_terrarium_routes.py) are checked against what stands in
#      the Terrarium now (terrarium_lib.py: B's and C's rocks included) -- the build stops on a route that fails --,
#      the snakes' flipbook frames (models/m_snake.py: 12 per species) are placed once out of sight under the floor (a
#      package carries a custom model only when the project places it), and what the client needs goes into the
#      layout (r23.wildlife).
import json as _j23
import math as _m23
import os as _os23
import sys as _sys23

_sys23.path.insert(0, _os23.path.dirname(_os23.path.abspath("build23.py")))
_sys23.path.insert(0, _os23.path.join(_os23.path.dirname(_os23.path.abspath("build23.py")), "models"))
import terrarium_lib as _TL  # noqa: E402
import m_snake as _snake23  # noqa: E402
import waterfall_cliff as _WF  # noqa: E402
import random as _rnd23
import itertools as _it23
from ncwe_builder import quat as _quat23  # noqa: E402

R23_LAYOUT = {}
R23_LOG = []


def _log23(line):
    R23_LOG.append(line)
    print("build23:", line)


p = _MAIN_P


def _polar23(x, y):
    return _m23.degrees(_m23.atan2(y - CY, x - CX)), _m23.hypot(x - CX, y - CY)


def _in_terrarium(x, y, z, pad=1.5, top=12.0):
    th_, r_ = _polar23(x, y)
    return TA0 - pad <= th_ <= TA1 + pad and R_IN - pad <= r_ <= R_OUT + pad and FL - 2.0 <= z <= FL + top


def _named23(table, name, top=24.0):
    return [oid_ for oid_, o_ in table.items() if o_.get("Name") == name and _in_terrarium(*obj_pos(o_), top=top)]


def _qrot23(q, v):
    x, y, z, w = q
    tx, ty, tz = 2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])
    return (v[0] + w * tx + (y * tz - z * ty), v[1] + w * ty + (z * tx - x * tz), v[2] + w * tz + (x * ty - y * tx))


def _box23(kind, pos, yaw, pitch, roll, s):
    """A rock's box in the world (its local box turned and scaled): (xmin, ymin, zmin), (xmax, ymax, zmax)."""
    mn, mx = _WF.LB[kind]
    q = _quat23(yaw, pitch, roll)
    pts = [_qrot23(q, (c_[0] * s, c_[1] * s, c_[2] * s)) for c_ in _it23.product(*zip(mn, mx))]
    return (tuple(pos[i] + min(p_[i] for p_ in pts) for i in range(3)), tuple(pos[i] + max(p_[i] for p_ in pts) for i in range(3)))


def _rock23(kind, pos, yaw, pitch, roll, s, name, coll=True, shrink=0.8):
    """One of the game's jungle rocks; its collision a box inside its turned box (shrunk: the rock is rounder than its
    box), named '<name> collision' -- the animals keep off it by that name (terrarium_lib.obstacle_radius)."""
    oid = p.mesh(_WF.ROCK % kind, pos, yaw=yaw, pitch=pitch, roll=roll, scale=s, app=_WF.ROCK_APP, name=name)
    if coll:
        (x0, y0, z0), (x1, y1, z1) = _box23(kind, pos, yaw, pitch, roll, s)
        hx, hy = (x1 - x0) / 2.0 * shrink, (y1 - y0) / 2.0 * shrink
        p.box(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0), (2 * hx, 2 * hy, z1 - z0), name=name + " collision")
    return oid


# =============================================================================================== B. the ponds
p.folder("CP L6 Terrarium ponds (r23)", "#2E8B7A")
WATER_Z23 = FL - 0.05            # the water to the brim (it was 0.1 down)
WATER_SZ23 = 0.1                 # as flat as the game's own jungle pond in Arasaka Tower (its patches' scale z)
POND_BED_APP = "matte"           # the dark matte of the garden's own floor, for the beds and the banks
_b23 = {}

# ---- B1. the water: to the brim, flat
_wat = _named23(p.added, "terrarium pond water")
assert len(_wat) == len(POND_CELLS) == 31, (len(_wat), len(POND_CELLS))
for _oid in _wat:
    _T = p.added[_oid]["Transform"]
    _T["Position"]["Z"] = round(WATER_Z23, 4)
    _T["Scale"]["Z"] = WATER_SZ23
_b23["water"] = len(_wat)

# ---- B2. the beds: dark, no tiles
_old = _named23(p.added, "terrarium pond bed")
assert len(_old) == 31, len(_old)
for _oid in _old:
    p.delete(_oid)
for (_k, _i) in sorted(POND_CELLS):
    _s0, _s1, _e0, _e1 = cell_ext(_k, _i)
    _m, _rc, _w = (_s0 + _s1) / 2.0, (_e0 + _e1) / 2.0, _e1 - _e0
    put(A["AR_FLOOR"], _m, _rc, FL - POND_DEPTH, scale=((chord(_e1) + 0.05) / 6.0, _w / 6.0, 1), app=POND_BED_APP,
        anchor=(-3, -3, 0.003), name="terrarium pond bed")
_b23["beds"] = len(POND_CELLS)

# ---- B3. the banks: each tiled pool wall becomes a dark plane where it stood (the garden's floor tile stood on edge,
# facing the water)
_old = _named23(p.added, "terrarium pond side")
assert len(_old) >= 60, len(_old)
for _oid in _old:
    _o = p.added[_oid]
    _T = _o["Transform"]
    _q = _T["Rotation"]
    assert abs(_q["X"]) < 1e-6 and abs(_q["Y"]) < 1e-6, _o["Name"]
    _yaw = _m23.degrees(2.0 * _m23.atan2(_q["Z"], _q["W"]))
    _len, _dep = 3.0 * _T["Scale"]["Y"], _T["Scale"]["Z"]
    _X = (_m23.cos(_m23.radians(_yaw)), _m23.sin(_m23.radians(_yaw)))
    _Y = (-_X[1], _X[0])
    _x0, _y0, _z0 = obj_pos(_o)
    _sx, _sy = _x0 - 0.2 * _X[0], _y0 - 0.2 * _X[1]            # where the wall's plane started (its anchor)
    p.delete(_oid)
    p.mesh(A["AR_FLOOR"]["path"], (_sx + _len * _Y[0], _sy + _len * _Y[1], _z0), yaw=_yaw, roll=90.0,
           scale=(_dep / 6.0, _len / 6.0, 0.15), app=POND_BED_APP, name="terrarium pond side")   # thin, like r22's turned tiles
_b23["banks"] = len(_old)

# ---- B4. no swimming-pool lights under the water
_old = _named23(p.elements, "terrarium pond light")
assert len(_old) >= 10, len(_old)
for _oid in _old:
    p.delete(_oid)
_b23["pool lights removed"] = len(_old)
_old = _named23(p.added, "pond rock")
for _oid in _old:
    p.delete(_oid)
_b23["small stones removed"] = len(_old)

# ---- B5. the banks' rocks and plants, stones out in the water, fish
_R23 = _rnd23.Random(2323)
EDGE_SKIP = [(DECK_S0 - 0.25, DECK_S1 + 0.25)]            # the lagoon deck stands over these banks
PLANTS23 = [  # the plants round Arasaka Tower's jungle pond, at the sizes they have there (path, scale range)
    (JUNGLE + "philodendron\\philodendron_low_cluster.mesh", 0.85, 1.1),
    (JUNGLE + "philodendron\\philodendron_low.mesh", 0.9, 1.1),
    (JUNGLE + "philodendron\\philodendron_med.mesh", 0.75, 0.95),
    (JUNGLE + "xate\\xate_low_a.mesh", 0.9, 1.1),
    (JUNGLE + "xate\\xate_low_b.mesh", 0.9, 1.1),
    (B + "vegetation\\grass\\malva\\malva_round_big.mesh", 1.1, 1.3),
    (B + "vegetation\\grass\\malva\\malva_single_med.mesh", 1.15, 1.3),
    (B + "vegetation\\grass\\lawn\\lawn_cir_1m_grass.mesh", 0.95, 1.25),
]
FISH23 = "base\\environment\\decoration\\containers\\tanks\\fish_tank_a\\fish_in_tank_color_medium.ent"


def _skip_th(th):
    return any(a_ <= th <= b_ for a_, b_ in EDGE_SKIP)


def _banks23():
    """Every bank where a pond meets the garden: (kind, fixed, lo, hi, into the water (+1/-1), (k, i), what is beyond).
    kind 'r': along the ring at radius fixed, from angle lo to hi; 'th': across it at angle fixed, radii lo..hi."""
    out = []
    for (k_, i_) in sorted(POND_CELLS):
        s0_, s1_, e0_, e1_ = cell_ext(k_, i_)
        if (k_, i_ - 1) not in POND_CELLS:
            out.append(("r", e0_, s0_, s1_, +1, (k_, i_), "glass" if i_ == 0 else "garden"))
        if (k_, i_ + 1) not in POND_CELLS:
            out.append(("r", e1_, s0_, s1_, -1, (k_, i_), "wall" if i_ == len(TROWS) - 2 else "garden"))
        if (k_ - 1, i_) not in POND_CELLS:
            out.append(("th", s0_, e0_, e1_, +1, (k_, i_), "garden"))
        if (k_ + 1, i_) not in POND_CELLS:
            out.append(("th", s1_, e0_, e1_, -1, (k_, i_), "garden"))
    return out


def _on_walk(r0_, r1_):
    return r1_ > _TL.WALK_SHY[0] and r0_ < _TL.WALK_SHY[1]


ROCK_KINDS23 = (("small_a", 0.38, 0.78, 0.68), ("w220_h110", 0.5, 0.9, 0.2), ("ledge_a", 0.55, 0.85, 0.12))
_nrock = _nplant = 0
for (_kind, _fix, _lo, _hi, _into, _cell, _beyond) in _banks23():
    if _beyond == "wall":
        continue                                        # the waterfall's cliff stands there (C)
    if _kind == "r":
        if _on_walk(_fix - 0.01, _fix + 0.01):
            continue                                    # the walk's own edge
        _L = _m23.radians(_hi - _lo) * _fix
    else:
        if _on_walk(_lo, _hi):
            continue                                    # the boardwalk's ends
        _L = _hi - _lo
    _u = _R23.uniform(0.3, 1.0)
    while _u < _L - 0.3:
        if _kind == "r":
            _th = _lo + _m23.degrees(_u / _fix)
            _r_edge = _fix
        else:
            _th = _fix
            _r_edge = _lo + _u
        if _skip_th(_th) or (_kind == "th" and (_r_edge < R_IN + 0.9 or _r_edge > R_OUT - 0.6)):
            _u += 1.0
            continue
        _pick = _R23.random()
        _acc = 0.0
        for (_rk, _s0r, _s1r, _wt) in ROCK_KINDS23:
            _acc += _wt
            if _pick <= _acc:
                break
        _s = _R23.uniform(_s0r, _s1r) * (0.75 if _beyond == "glass" else 1.0)
        if _beyond == "garden" and _R23.random() < 0.18:
            _s *= 1.4                                   # now and then a bigger one
        (_lx0, _ly0, _lz0), (_lx1, _ly1, _lz1) = _WF.LB[_rk]
        _half = _m23.hypot(_lx1 - _lx0, _ly1 - _ly0) * _s / 2.0 + 0.04     # its reach round its middle
        if _beyond == "glass":
            _off = 0.15 + _half                         # all in the water: the glass is right there
        else:
            _off = _R23.uniform(-0.2, 0.3)              # astride the bank, mostly over the water
        if _kind == "r":
            _rr = _r_edge + _into * _off
            _tt = _th
        else:
            _rr = _r_edge
            _tt = _th + _into * _m23.degrees(_off / _r_edge)
        _x, _y = P(_tt, _rr)
        _hgt = (_lz1 - _lz0) * _s
        _z = WATER_Z23 - _hgt * _R23.uniform(0.38, 0.6)   # half in the water
        _rock23(_rk, (_x, _y, _z), _R23.uniform(0, 360), _R23.uniform(-14, 14), _R23.uniform(-14, 14), _s, "pond edge rock")
        _nrock += 1
        # a plant on the garden side, leaning over the water
        if _beyond == "garden" and _R23.random() < 0.62:
            _pa, _ps0, _ps1 = PLANTS23[_R23.randrange(len(PLANTS23))]
            _d = _R23.uniform(0.35, 0.85)
            if _kind == "r":
                _px, _py = P(_th + _R23.uniform(-0.12, 0.12), _r_edge - _into * _d)
            else:
                _px, _py = P(_th - _into * _m23.degrees(_d / _r_edge), _r_edge + _R23.uniform(-0.6, 0.6))
            _pth, _pr = _polar23(_px, _py)
            if not _on_walk(_pr - 0.3, _pr + 0.3) and not in_pond(_pth, _pr) and not _skip_th(_pth):
                p.mesh(_pa, (_px, _py, FL), yaw=_R23.uniform(0, 360), scale=_R23.uniform(_ps0, _ps1), name="pond bank plant")
                _nplant += 1
        # along the glass fewer, in twos and threes now and then, so they do not line the glass like a kerb
        if _beyond == "glass":
            _u += _R23.uniform(0.7, 1.1) if _R23.random() < 0.35 else _R23.uniform(2.2, 4.2)
        else:
            _u += _R23.uniform(1.0, 2.2)
_b23["bank rocks"], _b23["bank plants"] = _nrock, _nplant
# stones out in the water (not under the boardwalks or the deck), half drowned
_nst = 0
for (_th, _r, _s) in ((-26.1, 414.6, 0.7), (-24.9, 419.6, 0.55), (-23.0, 413.7, 0.6), (-22.1, 418.2, 0.75), (-17.6, 414.4, 0.65),
                      (-18.2, 419.4, 0.5), (-25.4, 430.4, 0.6), (-12.9, 417.9, 0.6), (-10.1, 419.8, 0.7), (-12.0, 431.1, 0.55), (-10.4, 429.6, 0.65)):
    assert in_pond(_th, _r) and not _on_walk(_r - 1.0, _r + 1.0) and not _skip_th(_th), (_th, _r)
    _x, _y = P(_th, _r)
    _rock23("small_a", (_x, _y, WATER_Z23 - 1.42 * _s * 0.62), _R23.uniform(0, 360), _R23.uniform(-10, 10), _R23.uniform(-10, 10), _s,
            "pond stone")
    _nst += 1
_b23["stones"] = _nst
# fish: rings of the game's aquarium fish, just under the water
_nf = 0
for (_th, _r) in ((-25.6, 416.9), (-21.75, 414.4), (-18.6, 418.6), (-11.7, 419.4), (-12.3, 429.9)):
    assert in_pond(_th, _r) and not _on_walk(_r - 0.8, _r + 0.8) and not _skip_th(_th), (_th, _r)
    _x, _y = P(_th, _r)
    p.entity(FISH23, (_x, _y, FL - POND_DEPTH - 0.005), yaw=_R23.uniform(0, 360), name="pond fish")
    _nf += 1
_b23["fish"] = _nf
_log23("ponds: %s" % ", ".join("%s %d" % kv for kv in _b23.items()))

# =============================================================================================== C. the waterfall
p.folder("CP L6 Terrarium waterfall (r23)", "#5FA8D3")
_c23 = {}
_old = _named23(p.added, "terrarium waterfall") + _named23(p.added, "waterfall rock") + _named23(p.collisions, "waterfall rock collision")
assert len(_old) == 7, len(_old)
for _oid in _old:
    p.delete(_oid)


# the outer wall's grilles and vent behind the cliff go (the rock covers that stretch of the wall)
_behind = []
for _oid, _o in p.added.items():
    _n = _o.get("Name") or ""
    if _n in ("terrarium outer wall supply grille", "terrarium outer wall return grille", "terrarium outer wall vent"):
        _x, _y, _z = obj_pos(_o)
        _th, _r = _polar23(_x, _y)
        if abs(_th - _WF.THW) <= 1.6 and _r > 434.0 and FL - 1.0 <= _z <= FL + 23.0:
            _behind.append((_oid, _n))
for _oid, _n in _behind:
    p.delete(_oid)
    if _n.endswith("supply grille"):
        GRILLES20["high"] -= 1
    elif _n.endswith("return grille"):
        GRILLES20["low"] -= 1
    else:
        VENT16["vents"] -= 1
_c23["wall grilles behind the cliff removed"] = len(_behind)


def _wf_xy(t, n):
    return _WF.frame_to_xy(t, n, CX, CY)


assert abs(_WF.THW - (TA0 + DT * 15.0)) < 1e-9 and (14, 3) in POND_CELLS and (15, 4) in POND_CELLS
_ncl = 0
_cliff_rocks, _cliff_plants = _WF.cliff()
for _rk in _cliff_rocks:
    _x, _y = _wf_xy(_rk["t"], _rk["n"])
    _rock23(_rk["kind"], (_x, _y, WATER_Z23 + _rk["h"]), _WF.frame_yaw(_rk["yaw"]), _rk["pitch"], _rk["roll"], _rk["s"],
            _rk["name"], coll=False)
    _ncl += 1
for _pl in _cliff_plants:                                # ferns and philodendrons on the ledges
    _x, _y = _wf_xy(_pl["t"], _pl["n"])
    p.mesh(_pl["path"], (_x, _y, WATER_Z23 + _pl["h"]), yaw=_pl["yaw"], scale=_pl["s"], name="waterfall cliff plant")
_nbox = 0
for (_t0, _t1, _n0, _n1, _h0, _h1) in _WF.collision_boxes(_cliff_rocks):
    _x, _y = _wf_xy((_t0 + _t1) / 2.0, (_n0 + _n1) / 2.0)
    p.box((_x, _y, WATER_Z23 + (_h0 + _h1) / 2.0), (_t1 - _t0, _n1 - _n0, _h1 - _h0), yaw=_WF.THW + 90.0,
          name="waterfall cliff rock collision")
    _nbox += 1
_fx = []
for (_res, _t, _n, _h, _turn) in _WF.effects():
    _x, _y = _wf_xy(_t, _n)
    p._element(_res.split("\\")[-1][:-9].replace("_", " "), {"Kind": 1, "Resource": _res, "ResourceExtension": ".particle"},
               (_x, _y, WATER_Z23 + _h), yaw=_WF.THW + _turn)
    _fx.append(_res.split("\\")[-1])
# light: the splash lit from beside, the lip from below
_ls = _named23(p.elements, "waterfall splash light") + _named23(p.elements, "waterfall light")
assert len(_ls) == 2, len(_ls)
for _oid in _ls:
    p.delete(_oid)
_x, _y = _wf_xy(_WF.SIDE, _WF.N_TOP + _WF.RUN + 1.2)
p.light((_x, _y, WATER_Z23 + 1.4), 1400, 11, temp=6500, name="waterfall splash light")
_x, _y = _wf_xy(0.0, _WF.N_TOP + 3.2)
p.light((_x, _y, WATER_Z23 + _WF.DROP - 3.0), 1300, 12, temp=6200, name="waterfall light")
# sound: the game's own waterfall emitters (copies of city waterfall nodes: their events, reach and settings) at the
# fall's foot, the Arasaka Tower jungle's birds over the canopy
SOUND_SECTORS23 = {
    "exterior_-23_0_-1_0": {"Hash": 9409754007937646654, "Path": "base\\worlds\\03_night_city\\_compiled\\default\\exterior_-23_0_-1_0.streamingsector",
                            "Fingerprint": "930603AA17A4E42591806D776D166BDD30116FEA817087CD4E0FB312873E7BE9"},
    "exterior_-23_2_5_0": {"Hash": 5643873766754700843, "Path": "base\\worlds\\03_night_city\\_compiled\\default\\exterior_-23_2_5_0.streamingsector",
                           "Fingerprint": "8B17525E363D8FF11798DCF98D592FDC38A92A56273163AE1FC89E06CB80B71D"},
}
SOUNDS23 = {   # event: (sector, node index, placement index, placement id, expected nodes, reach)
    "amb_g_fx_water_deco_waterfall_03_slurry_dark_close": ("exterior_-23_0_-1_0", 229, 241, 2484728990864, 397, 30),
    "amb_g_fx_water_deco_waterfall_02_slurry_bright_close": ("exterior_-23_0_-1_0", 212, 224, 2488644303536, 397, 15),
    "amb_q113_arasaka_tower_jungle_bird_rnd_01": ("exterior_-23_2_5_0", 127, 134, 2488599948160, 269, 50),
}


def _sound23(event, pos, name):
    sec_, node_, place_, pid_, exp_, reach_ = SOUNDS23[event]
    S_ = SOUND_SECTORS23[sec_]
    p.d.setdefault("Sources", {})[str(S_["Hash"])] = dict(S_)
    oid_ = p._element(name, {"Kind": 3, "Radius": reach_, "SoundEvent": event}, pos)
    p.elements[oid_]["Template"] = {"Sector": dict(S_), "NodeIndex": node_, "PlacementIndex": place_, "InstanceIndex": -1,
                                    "PlacementId": pid_, "NodeType": "worldStaticSoundEmitterNode", "ExpectedNodes": exp_,
                                    "ExpectedInstances": 0}
    return oid_


_x, _y = _wf_xy(0.0, _WF.N_TOP + _WF.RUN - 1.0)
_sound23("amb_g_fx_water_deco_waterfall_03_slurry_dark_close", (_x, _y, WATER_Z23 + 2.5), "waterfall sound")
_x, _y = _wf_xy(_WF.SIDE, _WF.N_TOP + _WF.RUN)
_sound23("amb_g_fx_water_deco_waterfall_02_slurry_bright_close", (_x, _y, WATER_Z23 + 0.6), "waterfall splash sound")
_nb = 0
for _th in (-25.5, -16.5, -8.0):
    _x, _y = P(_th, 424.5)
    _sound23("amb_q113_arasaka_tower_jungle_bird_rnd_01", (_x, _y, FL + 9.0), "terrarium birds")
    _nb += 1
_c23.update({"cliff rocks": _ncl, "cliff plants": len(_cliff_plants), "cliff collisions": _nbox, "effects": len(_fx),
             "sounds": 2 + _nb})
_log23("waterfall: %s (%s)" % (", ".join("%s %d" % kv for kv in _c23.items()), ", ".join(_fx)))
R23_LAYOUT["waterfall"] = {"theta": _WF.THW, "wall": _WF.R_WALL, "water_z": WATER_Z23, "drop": _WF.DROP, "run": _WF.RUN,
                           "side": _WF.SIDE, "turn": _WF.SURF_TURN, "lip": _WF.N_TOP, "effects": _fx}
R23_LAYOUT["ponds"] = dict(_b23, water_z=WATER_Z23, water_scale_z=WATER_SZ23)
p = _MAIN_P

# =============================================================================================== A. the animals
# ---- A1. the map: what the animals keep off, read off the Terrarium as it stands (polar about the rings' axis)
TERR_BOUNDS = [TA0 + 0.6, TA1 - 0.4, R_IN + 0.8, R_OUT - 0.7]   # the gate's and the end wall's doors, the glass, the wall

_obst = []
for _c in p.collisions.values():
    _rad = _TL.obstacle_radius(_c.get("Name"), _c["Shapes"][0]["HalfExtents"] if _c.get("Shapes") else None)
    if _rad is None:
        continue
    _x, _y, _z = obj_pos(_c)
    if _in_terrarium(_x, _y, _z):
        _th, _r = _polar23(_x, _y)
        _obst.append([round(_th, 4), round(_r, 3), _rad, _c["Name"]])
for _o in p.added.values():
    if _o.get("Name") in _TL.LAMPS:
        _x, _y, _z = obj_pos(_o)
        if _in_terrarium(_x, _y, _z):
            _th, _r = _polar23(_x, _y)
            _obst.append([round(_th, 4), round(_r, 3), _TL.LAMP_RADIUS, _o["Name"]])
_obst.sort()
_ponds = [[TA0 + DT * k_, TA0 + DT * (k_ + 1), TROWS[i_], TROWS[i_ + 1]] for (k_, i_) in sorted(POND_CELLS)]
WILD_MAP = {"bounds": TERR_BOUNDS, "ponds": _ponds, "walk": list(_TL.WALK_SHY), "obstacles": _obst}
_kinds = {}
for _o in _obst:
    _k = ("rock" if _o[3].lower().endswith(("rock collision", "stone collision")) else
          next((k_ for k_, _ in _TL.RADII if k_ in _o[3].lower()), "lamp"))
    _kinds[_k] = _kinds.get(_k, 0) + 1
assert _kinds.get("trunk", 0) >= 10 and _kinds.get("xate", 0) >= 40 and _kinds.get("lamp", 0) >= 30 and _kinds.get("rock", 0) >= 60, _kinds
_log23("the map: %d obstacles (%s), %d pond cells" % (len(_obst), ", ".join("%s %d" % kv for kv in sorted(_kinds.items())),
                                                      len(_ponds)))

# ---- A2. the routes, checked against the map
ROUTES = _j23.load(open("terrarium_routes.json"))
_routes = ROUTES["routes"]
_mp = _TL.Map(WILD_MAP)
_checked = _TL.check_all(_mp, _routes)
_bad = {n_: v_ for n_, v_ in _checked.items() if v_[2]}
PLANNING23 = _os23.environ.get("CP_R23_PLAN") == "1"     # the planning pass: build the map, keep going
if _bad:
    for n_, (k_, L_, probs_) in sorted(_bad.items()):
        print("build23: route %s (%s) FAILS: %d problems, first %s" % (n_, k_, len(probs_), probs_[:5]))
    if PLANNING23:
        _log23("PLANNING PASS: %d routes fail against this map -- run plan_terrarium_routes.py on this layout, then build "
               "again" % len(_bad))
if _bad and not PLANNING23:
    raise SystemExit("build23: %d of the Terrarium animals' routes fail against the Terrarium as it stands -- run "
                     "plan_terrarium_routes.py on this build's layout, then build again" % len(_bad))
_log23(("routes (PLANNING PASS, %d failing): " % len(_bad) if _bad else "routes clear: ") + ", ".join("%s %s %.1f m" % (n_, v_[0], v_[1]) for n_, v_ in sorted(_checked.items())))

# ---- A3. the snakes' frames, out of sight under the floor (so the package carries them)
SNAKE_FRAMES = _snake23.FRAMES
SPECIES23 = {
    "python": {"name": "Burmese python"},
    "boa": {"name": "emerald tree boa"},
}
for _sp, _d in SPECIES23.items():
    _spec = _snake23.SPECIES[_sp]
    _d["length"] = _spec["length"]
    _d["lam"] = _spec["lam"]
    _tails = []
    for _k in range(SNAKE_FRAMES):
        _s, _xs, _ys = _snake23.centerline(_spec, 2 * _m23.pi * _k / SNAKE_FRAMES)
        _tails.append(_m23.hypot(float(_xs[-1]), float(_ys[-1])))
    _d["chord"] = round(sum(_tails) / len(_tails), 3)       # head tip to tail tip, straight
    _d["frames"] = [custom("cp_snake_%s_%d" % (_sp, _k))["path"] for _k in range(SNAKE_FRAMES)]
_hidden = 0
p.folder("CP L6 Terrarium animals (r23)", "#3FA34D")
for _n, (_sp, _d) in enumerate(sorted(SPECIES23.items())):
    for _k, _path in enumerate(_d["frames"]):
        _th = TA1 - 1.2 - 0.12 * _k                     # under the far garden, a row per species, 3 m down
        _x, _y = P(_th, 431.0 + 2.5 * _n)
        p.mesh(_path, (_x, _y, FL - 3.0), yaw=_th + 90.0, name="terrarium snake frame (out of sight: the package carries it)")
        _hidden += 1
_log23("snake frames: %d placed out of sight 3 m under the far garden; chords %s" % (
    _hidden, ", ".join("%s %.3f m" % (s_, d_["chord"]) for s_, d_ in sorted(SPECIES23.items()))))

# ---- A4. how each animal moves (client/terrarium.lua)
# A snake: its head moves at `speed` m/s round its loop, but each `cycle` seconds it lies still for `rest` of them, at
# a moment of the cycle drawn from its seed and the cycle's number (so it stops at a different place every time). Its
# frame is round(12 x distance / lam) mod 12: the wave stands on the ground while the snake moves through it.
SNAKES23 = {
    "S1": {"species": "python", "speed": 0.22, "cycle": 120.0, "rest": 40.0, "seed": 2301},
    "S2": {"species": "boa", "speed": 0.28, "cycle": 90.0, "rest": 30.0, "seed": 2302},
    "S3": {"species": "boa", "speed": 0.30, "cycle": 100.0, "rest": 35.0, "seed": 2303},
}
# An iguana: darts of `hop` metres at `dart` m/s round its polygon (a quick turn first, `turn` s), each followed by a
# pause of `pause` seconds; every `bask_every`-th pause is a long bask of `bask` seconds. Its whole round is drawn once
# from its seed, so its round repeats and every game agrees where it is.
IGUANA_ENT = "base\\characters\\entities\\player\\photo_mode\\iguana\\iguana_photomode.ent"   # the game's iguana (photo mode's)
IGUANA_APP = ""
IGUANA_YAW = 0.0           # degrees from the way it goes to the model's yaw (its head lies along local +X)
IGUANAS23 = {
    "I1": {"seed": 2311, "dart": 1.9, "hop": [0.6, 2.2], "pause": [1.5, 6.0], "bask": [12.0, 30.0], "bask_every": 7, "turn": 0.3},
    "I2": {"seed": 2312, "dart": 1.7, "hop": [0.5, 1.8], "pause": [1.8, 7.0], "bask": [15.0, 35.0], "bask_every": 6, "turn": 0.3},
    "I3": {"seed": 2313, "dart": 2.1, "hop": [0.7, 2.4], "pause": [1.2, 5.0], "bask": [10.0, 25.0], "bask_every": 8, "turn": 0.25},
    "I4": {"seed": 2314, "dart": 1.8, "hop": [0.6, 2.0], "pause": [1.5, 6.0], "bask": [12.0, 30.0], "bask_every": 7, "turn": 0.3},
}
assert sorted(list(SNAKES23) + list(IGUANAS23)) == sorted(_routes), (sorted(_routes), sorted(SNAKES23), sorted(IGUANAS23))
_l6 = next(s_ for s_ in SECTORS if s_["id"] == "L6")
assert (_l6["a0"], _l6["a1"]) == (TA0, TA1), _l6
_snakes, _iguanas = [], []
for _id, _m in sorted(SNAKES23.items()):
    _rt = _routes[_id]
    assert _rt["kind"] == "snake" and abs(_rt["body"] - SPECIES23[_m["species"]]["chord"]) <= 0.12, (_id, _rt["body"])
    _sp = SPECIES23[_m["species"]]
    _snakes.append(dict(id=_id, species=_m["species"], name=_sp["name"], frames=_sp["frames"], length=_sp["length"],
                        chord=_sp["chord"], lam=_sp["lam"], speed=_m["speed"], cycle=_m["cycle"], rest=_m["rest"],
                        seed=_m["seed"], points=_rt["points"], body=_rt["body"], walk=bool(_rt.get("walk")),
                        loop=round(_checked[_id][1], 3)))
for _id, _m in sorted(IGUANAS23.items()):
    _rt = _routes[_id]
    assert _rt["kind"] == "iguana", _id
    _iguanas.append(dict(id=_id, model=IGUANA_ENT, appearance=IGUANA_APP, yaw_offset=IGUANA_YAW, points=_rt["points"],
                         walk=bool(_rt.get("walk")), loop=round(_checked[_id][1], 3), **_m))
R23_LAYOUT["wildlife"] = {
    "floor": FL,                                   # the Terrarium's soil (design z)
    "soil_dz": 0.006,                              # an animal stands this far over the soil ...
    "walk": {"r0": 421.45, "r1": 427.55, "dz": 0.018},   # ... and this far over it on the jungle walk's boards
    "park_dz": -2.5,                               # a snake's frame not shown waits this far under the floor
    "zone": {"a0": _l6["a0"], "a1": _l6["a1"], "r0": _l6["r0"], "r1": _l6["r1"], "z0": _l6["z0"], "z1": _l6["z1"],
             "near": [3.0, 6.0, 4.0], "far": [5.0, 10.0, 6.0]},   # come in within near (deg, m, m), go at beyond far
    "snakes": _snakes,
    "iguanas": _iguanas,
    "map": WILD_MAP,
}
_log23("animals: %s; %s" % (
    ", ".join("%s %s %.1f m at %.2f m/s" % (s_["id"], s_["species"], s_["loop"], s_["speed"]) for s_ in _snakes),
    ", ".join("%s %.1f m" % (i_["id"], i_["loop"]) for i_ in _iguanas)))
if IGUANA_ENT is None:
    _log23("WARNING: no iguana model yet (IGUANA_ENT) -- the iguanas stay out until it is set")
p = _MAIN_P
