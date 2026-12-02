# build36_core.py (r36; exec'd by build5.py after build36_medbay, before build36_audio -- design frame): THE PALACE CORE'S
# ENGINEERING.
#
# The owner (2026-12-01): "THE PALACE CORE - ENGINEERING SECTION NEEDS TOO LOOK LIKE A WORKING CORE OF A SHIP WITH PIPES
# MOVING PARTS STEAM ASWEL AS LADDERS AND UPPER PARTS AND VENTS TO CRAWL THROUGH ASWEL AS DATA PANELS AND , A LINEAR
# WALKWAY THROUGH IT ASWEL AS LINEAR VENT SYSTEM AND PIPING".
#
# r20's Palace Core (build20_ringl: ring L 141..171, r 412..437, 21.5 m high: the reactor -- NCX's Cynosure core -- in its
# glass barrier, four generators with turning wall fans, server racks, the engineering desks) gets its engine room:
#   * UPPER PARTS: two steel catwalks the whole length of the hall along its outer side, level 1 (6 m up, r 432.8..434.8)
#     and level 2 (12 m up, r 430.8..432.8, set in so a ladder stands on level 1 against its edge), hung from the roof on
#     rods; a ring catwalk round the reactor at level 1 (8 m from its axis, 1.8 m wide) joined to level 1 -- the linear
#     walkway through the core, past the reactor at arm's length; railings on every edge
#   * LADDERS: the game's climbable ladders, from the floor to level 1 (three) and from level 1 to level 2 (two); and a
#     lift (the game's common elevator in the palace's shaft, as NCART's: floor, level 1, level 2) at the crew
#     quarters' end so every level is reached without climbing (the layout's coreLifts: server/lifts.lua runs it)
#   * VENTS TO CRAWL THROUGH: level 2 has no deck over the reactor (151.4..160.6): a maintenance duct (1.56 x 1.56 m clear:
#     crouch) runs there, its two halves meeting in a vent chamber over the reactor with an exhaust fan turning in its
#     open side; heavy mouths with hazard stripes and their grille doors swung open at both ends
#   * PIPING: a run of four pipes along the whole outer wall over the generators and racks, four risers from it to the roof
#     beside the generators (valves, gauges); four valve manifolds on the floor by the reactor venting steam
#   * LINEAR VENT SYSTEM: two overhead ducts the length of the hall under the roof, a grille in every length
#   * MOVING PARTS: ceiling fans turning over the floor, the vent chamber's exhaust fan, two more wall fans high on the
#     end walls (the game's Fan devices)
#   * STEAM: the manifolds' vents, the pipe run's joints
#   * DATA PANELS: twelve engineering data panels on the outer wall along both levels
# The ENGINEERING sign moves up over level 1, THE PALACE CORE's over level 2's duct. Built in the casino's project (the
# palace's is near NCWE Studio's 64 MiB); the two signs (r20's) are the palace's.
import copy as _c36c
import math as _m36c
import uuid as _u36c

R36C_LOG = []


def _log36c(*a):
    R36C_LOG.append(" ".join(str(x) for x in a))


_M36C = p
assert _M36C is _MAIN_P, "build36_core runs with the palace's project current"
_c36c0 = {"meshes": len(CASINO_P.added), "elements": len(CASINO_P.elements), "collisions": len(CASINO_P.collisions),
          "lights": CASINO_P.count["lights"]}
Z1C, Z2C = FL + 6.0, FL + 12.0                    # the levels' decks (their tops)
L1_R0, L1_R1 = 432.8, 434.8
L2_R0, L2_R1 = 430.8, 432.8
CEIL_C = FL + RC_H
CC36 = P(CORE_TH, CORE_R)                          # the reactor's axis
RING_R0, RING_R1, RING_N = 7.1, 8.9, 24
DUCT_R = (L2_R0 + L2_R1) / 2.0
DUCT_A0, DUCT_A1 = 151.4, 160.6
JUNC_HALF = 1.5
LADDERS_F1 = (146.0, 152.8, 165.9)                 # floor -> level 1 (against level 1's inner edge)
LADDERS_12 = (148.6, 164.0)                        # level 1 -> level 2 (on level 1, against level 2's outer edge)
RAIL_OUT = 0.04

GRADE36 = B + "architecture\\common\\catwalk\\catwalk_a_grade_w200_l400_ab.mesh"     # x 0..4, y -2..0, its top at +0.02
RAIL36 = B + "architecture\\common\\catwalk\\catwalk_a_railing_l300_a.mesh"          # x 0.03..2.97, 1.1 high
LADDER36 = "base\\gameplay\\devices\\ladder\\ladder_6m.ent"                          # back on y 0, rungs to -y, 7.09 high
CEIL_FAN36 = "base\\gameplay\\devices\\home_appliances\\fans\\ceiling_fan_2.ent"     # hangs 0.92 under its pivot
PIPES36, RISER36, MANI36 = custom29("cp_core_pipes_6"), custom29("cp_core_riser_6"), custom29("cp_core_manifold")
PANEL36, DUCT36 = custom29("cp_core_data_panel"), custom29("cp_core_duct_6")
CRAWL36, CRAWL_END36, JUNC36, ROD36 = (custom29("cp_crawl_duct_4"), custom29("cp_crawl_duct_end"),
                                        custom29("cp_crawl_junction"), custom29("cp_core_rod"))
AMBER36, COOL36C, CYAN36 = (1.0, 0.62, 0.25), (0.75, 0.9, 1.0), (0.35, 0.85, 1.0)
CNT36 = {}


def _n36(k, v=1):
    CNT36[k] = CNT36.get(k, 0) + v


def _ang36c(r, d):
    return _m36c.degrees(d / r)


def _dir36(a, b):
    L_ = _m36c.hypot(b[0] - a[0], b[1] - a[1])
    return ((b[0] - a[0]) / L_, (b[1] - a[1]) / L_), L_


def _yaw36(d):
    return _m36c.degrees(_m36c.atan2(d[1], d[0]))


def _segs36(a0, a1, step):
    n_ = max(1, int(_m36c.ceil((a1 - a0) / step - 1e-9)))
    return [(a0 + (a1 - a0) * k_ / n_, a0 + (a1 - a0) * (k_ + 1) / n_) for k_ in range(n_)]


# ---------------------------------------------------------------------------------------------- decks, railings, rods
def deck36(pa_in, pb_in, width, z_top, name, k, lift=0.0):
    """A grating plate from its inner edge's chord pa_in -> pb_in (counter-clockwise: the plate lies to its right, out to
    `width`), its top at z_top; one collision box under it."""
    d, L_ = _dir36(pa_in, pb_in)
    Lp = L_ + width * 0.02 + 0.03
    off = 0.002 * (k % 2) + lift
    p.mesh(GRADE36, (pa_in[0] - d[0] * 0.015, pa_in[1] - d[1] * 0.015, z_top - 0.02 + off), yaw=_yaw36(d),
           scale=(Lp / 4.0, width / 2.0, 1.0), app="Black", name=name)
    nx, ny = d[1], -d[0]                                         # the right of the chord (outwards)
    cx, cy = (pa_in[0] + pb_in[0]) / 2.0 + nx * width / 2.0, (pa_in[1] + pb_in[1]) / 2.0 + ny * width / 2.0
    p.box((cx, cy, z_top - 0.125), (Lp, width, 0.25), yaw=_yaw36(d), name=name + " collision")
    _n36("deck plates")


def rail36(pa, pb, z_top, name):
    """A railing from pa to pb on a deck whose top is z_top (one 3 m module stretched), its collision box 1.1 m high."""
    d, L_ = _dir36(pa, pb)
    if L_ < 0.3:
        return
    p.mesh(RAIL36, (pa[0], pa[1], z_top), yaw=_yaw36(d), scale=(L_ / 3.0, 1.0, 1.0), app="Black", name=name)
    p.box(((pa[0] + pb[0]) / 2.0, (pa[1] + pb[1]) / 2.0, z_top + 0.55), (L_ + 0.04, 0.1, 1.1), yaw=_yaw36(d), name=name + " collision")
    _n36("railings")


def rail_arc36(a0, a1, r, z_top, name, gaps=(), step=0.4):
    """Railings along radius r from a0 to a1 (chords of about `step` degrees), leaving gaps = [(angle, half metres)]."""
    pieces = [(a0, a1)]
    for gc, gh in gaps:
        ga, gb = gc - _ang36c(r, gh), gc + _ang36c(r, gh)
        nxt = []
        for s0, s1 in pieces:
            if gb <= s0 or ga >= s1:
                nxt.append((s0, s1))
                continue
            if ga > s0:
                nxt.append((s0, ga))
            if gb < s1:
                nxt.append((gb, s1))
        pieces = nxt
    for s0, s1 in pieces:
        for t0, t1 in _segs36(s0, s1, step):
            rail36(P(t0, r), P(t1, r), z_top, name)


def rod36(x, y, z0, z1, name):
    p.mesh(ROD36, (x, y, z0), scale=(1.0, 1.0, round(z1 - z0, 4)), name=name)
    _n36("hanger rods")


def band36(a0, a1, r0, r1, z_top, name, step=0.4, lift=0.0):
    for k_, (t0, t1) in enumerate(_segs36(a0, a1, step)):
        deck36(P(t0, r0), P(t1, r0), r1 - r0, z_top, name, k_, lift=lift)


# =============================================================================================== 1. r20's signs move up
_mv36 = {"engineering sign": 0, "palace core sign": 0}
for _o in _M36C.added.values():
    _nm = _o.get("Name") or ""
    if _nm.startswith("engineering sign "):
        _o["Transform"]["Position"]["Z"] = round(_o["Transform"]["Position"]["Z"] + 3.6, 4)
        _mv36["engineering sign"] += 1
    elif _nm.startswith("palace core sign "):
        _o["Transform"]["Position"]["Z"] = round(_o["Transform"]["Position"]["Z"] + 3.5, 4)
        _mv36["palace core sign"] += 1
assert _mv36 == {"engineering sign": 11, "palace core sign": 13}, _mv36

p = CASINO_P
p.folder("CP Palace Core engineering (r36)", "#E8A33D")

# =============================================================================================== 2. the lift (crew end)
CORE_LIFT_APP = "common_lift_appearances_neomilitary_a_arasaka_1_door"
_RL = (L1_R0 + L1_R1) / 2.0                       # its middle's radius (433.8): its doors on level 1's middle
_TL = RC_A1 - _ang36c(_RL, NCL_BACK + 0.12)        # its back 0.12 m off the crew quarters' wall
_lx, _ly = P(_TL, _RL)
_face36 = (-tang(_TL)[0], -tang(_TL)[1])          # its doors open clockwise, towards the catwalks
_lid36 = "l:" + _u36c.uuid4().hex
_le36 = _c36c.deepcopy(TEMPLATE_LIFT)
_lfl36 = [{"Height": 0.0, "Name": "Palace Core", "Door": True}, {"Height": round(Z1C - FL, 3), "Name": "Palace Core - level 1", "Door": True},
          {"Height": round(Z2C - FL, 3), "Name": "Palace Core - level 2", "Door": True}]
_le36.update({"Id": _lid36, "Name": "Palace Core lift", "Position": {"X": round(_lx, 4), "Y": round(_ly, 4), "Z": round(FL, 4)},
              "Yaw": round(ncl_yaw(_face36), 3), "Floors": _lfl36, "Appearance": CORE_LIFT_APP, "CabinAppearance": CORE_LIFT_APP,
              "Speed": 6, "StartFloor": 0, "PanelOnLeft": True, "Shaft": True})
p.d["Changes"]["Elevators"][_lid36] = _le36
p.outliner["Entries"][_lid36] = {"Folder": p.folder_id, "Color": None, "Order": 0, "Label": None, "Hidden": False,
                                 "Locked": False, "IsEmpty": False}
_LL = lift_info(_le36)
_ox = SHAFT_C + SHAFT_T
_xl, _xr, _yb, _yf = _LL["minx"] - _ox, _LL["maxx"] + _ox, _LL["maxy"] + _ox, _LL["wall_y"] - FRONT_OUT
_lc = {k_: lw(_LL, *v_) for k_, v_ in {"fl": (_xl, _yf), "fr": (_xr, _yf), "br": (_xr, _yb), "bl": (_xl, _yb)}.items()}
_lz0, _lz1 = min(_LL["stops"]), min(max(_LL["stops"]) + _LL["above"], CEIL_C - 0.02)
assert _lz1 - max(_LL["stops"]) >= NCL_CAB_H - 1e-6
_ln = lw({"x": 0.0, "y": 0.0, "yaw": _LL["yaw"]}, 0.0, -1.0)
_lsv = lw({"x": 0.0, "y": 0.0, "yaw": _LL["yaw"]}, 1.0, 0.0)
shaft_face(_lc["fl"], _lc["fr"], _lz0, _lz1, _ln, [(_LL["door_c"] - _xl, _LL["door_w"], _LL["door_h"], _LL["stops"])] +
           panel_windows(_LL, _lc["fl"], _lc["fr"]), A["AR_WALL"], "Palace Core lift shaft front", inner=True)
panel_niches(_LL)
shaft_face(_lc["fr"], _lc["br"], _lz0, _lz1, _lsv, [], A["AR_WALL"], "Palace Core lift shaft side", inner=True)
shaft_face(_lc["bl"], _lc["fl"], _lz0, _lz1, (-_lsv[0], -_lsv[1]), [], A["AR_WALL"], "Palace Core lift shaft side", inner=True)
shaft_face(_lc["br"], _lc["bl"], _lz0, _lz1, (-_ln[0], -_ln[1]), [], A["AR_WALL"], "Palace Core lift shaft back", inner=True)
ncl_cap(_LL, _xl, _xr, _yf, _yb, _lz1, True, "Palace Core lift shaft roof")
ncl_cap(_LL, _xl, _xr, _yf, _yb, _lz1 - 0.02, False, "Palace Core lift shaft ceiling")
landing_dress(_LL, "CORE", glow_col=AMBER36)
_ldp = door_point(_LL)
_TF = min(polar20(*_lc["fl"])[0], polar20(*_lc["fr"])[0])          # the shaft's front (its doors' wall), as an angle
_shaft_r = sorted(polar20(*v_)[1] for v_ in _lc.values())
CORE_LIFTS36 = [{"key": "core", "name": "Palace Core lift", "x": round(_lx, 4), "y": round(_ly, 4), "yaw": round(_LL["yaw"], 3),
                 "speed": 6, "start": 0, "floors": [round(z_, 3) for z_ in _LL["stops"]], "names": [f_["Name"] for f_ in _lfl36],
                 "door": [round(_ldp[0], 3), round(_ldp[1], 3)], "face": [round(_ln[0], 6), round(_ln[1], 6)],
                 "shaft": [[round(v_[0], 3), round(v_[1], 3)] for v_ in _lc.values()], "z0": round(_lz0, 3), "z1": round(_lz1, 3),
                 "appearance": CORE_LIFT_APP}]
_log36c("the lift: Palace Core lift at %.3f deg r %.2f (its front at %.3f, its shaft r %.2f..%.2f), stops %s" % (
    _TL, _RL, _TF, _shaft_r[0], _shaft_r[-1], [round(z_ - FL, 2) for z_ in _LL["stops"]]))

# =============================================================================================== 3. the catwalks
_A0 = MB_A1 + _ang36c(433.8, 0.35)                 # 0.35 m off the Medbay's wall
_LAND0 = _TF - _ang36c(434.0, 2.8)                 # the landings: 2.8 m before the lift's doors
_DW0, _DW1 = DUCT_A0 - _ang36c(DUCT_R, 0.3), DUCT_A1 + _ang36c(DUCT_R, 0.3)     # level 2 stops at the ducts' mouths
p.folder("CP Palace Core catwalks (r36)", "#E8A33D")
band36(_A0, _LAND0, L1_R0, L1_R1, Z1C, "core level 1 deck")
band36(_A0, DUCT_A0, L2_R0, L2_R1, Z2C, "core level 2 deck")          # (under the ducts' mouths too)
band36(DUCT_A1, _LAND0, L2_R0, L2_R1, Z2C, "core level 2 deck")
# the landings in front of the lift: level 1's from its band out to the doors, level 2's from its band out to them
_LR0_1, _LR1 = _shaft_r[0] + 0.02, 435.7
band36(_LAND0, _TF - _ang36c(434.0, 0.02), _LR0_1, _LR1, Z1C, "core level 1 landing", step=1.0, lift=0.004)
band36(_LAND0, _TF - _ang36c(434.0, 0.02), L2_R0, _LR1, Z2C, "core level 2 landing", step=1.0, lift=0.004)
# railings: level 1 (its inner edge open at the ladders' heads, level 2's ladders' feet and the ring), level 2 (its outer
# edge open at the ladders' heads), the ends, the landings' edges
_ring_gap = (CORE_TH, RING_R1 * _m36c.tan(_m36c.radians(180.0 / RING_N)) + 0.1)
_g1 = [(a_, 0.6) for a_ in LADDERS_F1] + [(a_, 0.6) for a_ in LADDERS_12] + [_ring_gap]
rail_arc36(_A0, _LAND0, L1_R0, Z1C, "core level 1 railing", gaps=_g1)
rail_arc36(_A0, _LAND0, L1_R1, Z1C, "core level 1 railing")
rail36(P(_A0, L1_R0), P(_A0, L1_R1), Z1C, "core level 1 railing")
for _a0, _a1 in ((_A0, DUCT_A0), (DUCT_A1, _LAND0)):
    rail_arc36(_a0, _a1, L2_R0, Z2C, "core level 2 railing")
    rail_arc36(_a0, _a1, L2_R1, Z2C, "core level 2 railing", gaps=[(a_, 0.6) for a_ in LADDERS_12 if _a0 < a_ < _a1])
rail36(P(_A0, L2_R0), P(_A0, L2_R1), Z2C, "core level 2 railing")
for _z, _r0 in ((Z1C, _LR0_1), (Z2C, L2_R0)):
    rail_arc36(_LAND0, _TF, _LR1, _z, "core landing railing", step=1.0)
    if _z == Z1C:
        rail36(P(_LAND0, L1_R1), P(_LAND0, _LR1), _z, "core landing railing")
        rail36(P(_LAND0, _LR0_1), P(_LAND0, L1_R0), _z, "core landing railing")
        rail_arc36(_LAND0, _TF, _LR0_1, _z, "core landing railing", step=1.0)
    else:
        rail36(P(_LAND0, L2_R1), P(_LAND0, _LR1), _z, "core landing railing")
        rail_arc36(_LAND0, _TF, L2_R0, _z, "core landing railing", step=1.0)
        rail36(P(_TF, L2_R0), P(_TF, _shaft_r[0]), _z, "core landing railing")       # to the shaft's corner
# the rods the catwalks hang from (to the roof), every ~1.5 degrees on both edges
DUCT_LINES36 = (419.0, 429.9)                     # the overhead ducts' lines (no rod through them)
def _clear_of_ladders36(a, r):
    return all(_m36c.hypot(*(lambda q_, w_: (q_[0] - w_[0], q_[1] - w_[1]))(P(a, r), P(la_, r))) > 0.6
               for la_ in LADDERS_F1 + LADDERS_12)


for _k, _a in enumerate([_A0 + 0.05 + 1.5 * k_ for k_ in range(40)]):
    if _a > _LAND0:
        break
    for _r, _z in ((433.0, Z1C), (434.65, Z1C)):
        if not _clear_of_ladders36(_a, _r):
            continue
        _x, _y = P(_a, _r)
        rod36(_x, _y, _z, CEIL_C, "core level 1 hanger")
    if not (_DW0 - 0.3 < _a < _DW1 + 0.3):
        for _r in (L2_R0 + 0.15, L2_R1 - 0.15):
            if not _clear_of_ladders36(_a, _r):
                continue
            _x, _y = P(_a, _r)
            rod36(_x, _y, Z2C, CEIL_C, "core level 2 hanger")

# ---- the ring round the reactor (level 1), its outermost side on level 1's band
p.folder("CP Palace Core reactor ring (r36)", "#E8A33D")
_half_in = RING_R0 * _m36c.tan(_m36c.radians(180.0 / RING_N))
_half_out = RING_R1 * _m36c.tan(_m36c.radians(180.0 / RING_N))
_phi_out = _m36c.degrees(_m36c.atan2(CC36[1] - CY, CC36[0] - CX))     # outwards from the station's axis
RING36 = []
for _k in range(RING_N):
    _phi = _phi_out + 360.0 * _k / RING_N
    _u = (_m36c.cos(_m36c.radians(_phi)), _m36c.sin(_m36c.radians(_phi)))
    _t = (-_u[1], _u[0])
    _pa = (CC36[0] + _u[0] * RING_R0 - _t[0] * _half_out, CC36[1] + _u[1] * RING_R0 - _t[1] * _half_out)
    _pb = (CC36[0] + _u[0] * RING_R0 + _t[0] * _half_out, CC36[1] + _u[1] * RING_R0 + _t[1] * _half_out)
    # (deck36 lays the plate to the right of pa -> pb: from the ring's inner edge outwards when pa -> pb runs
    # counter-clockwise round the reactor)
    deck36(_pa, _pb, RING_R1 - RING_R0, Z1C, "core reactor ring deck", _k, lift=0.004 if _k == 0 else 0.0)
    for _rr, _hh in ((RING_R0, _half_in), (RING_R1, _half_out)):
        if _rr == RING_R1 and _k in (0,):
            continue                                             # its outermost side opens onto level 1
        rail36((CC36[0] + _u[0] * _rr + _t[0] * _hh, CC36[1] + _u[1] * _rr + _t[1] * _hh),
               (CC36[0] + _u[0] * _rr - _t[0] * _hh, CC36[1] + _u[1] * _rr - _t[1] * _hh), Z1C, "core reactor ring railing")
    _rx, _ry = CC36[0] + _u[0] * (RING_R1 - 0.15), CC36[1] + _u[1] * (RING_R1 - 0.15)
    _rr_ = polar20(_rx, _ry)[1]
    if _k not in (0, 1, RING_N - 1) and all(abs(_rr_ - dl_) > 0.6 for dl_ in DUCT_LINES36):
        rod36(_rx, _ry, Z1C, CEIL_C, "core reactor ring hanger")
    RING36.append(round(_phi, 2))
for _k in range(6):
    _phi = _m36c.radians(_phi_out + 60.0 * _k + 30.0)
    p.light((CC36[0] + _m36c.cos(_phi) * 8.0, CC36[1] + _m36c.sin(_phi) * 8.0, Z1C + 2.4), 500, 6.0, color=CYAN36,
            name="core reactor ring light")

# ---- the ladders (the game's: climbable) -- floor to level 1 against its inner edge, level 1 to level 2 against its edge
p.folder("CP Palace Core ladders (r36)", "#E8A33D")
LADDERS36 = []
for _a in LADDERS_F1:
    _x, _y = P(_a, L1_R0 - 0.01)
    p.entity(LADDER36, (_x, _y, FL), yaw=_a - 90.0, app="ladder_6m_military", name="core ladder floor to level 1")
    LADDERS36.append({"th": _a, "r": L1_R0, "z0": round(FL, 3), "z1": round(Z1C, 3)})
for _a in LADDERS_12:
    _x, _y = P(_a, L2_R1 + 0.01)
    p.entity(LADDER36, (_x, _y, Z1C), yaw=_a + 90.0, app="ladder_6m_military", name="core ladder level 1 to level 2")
    LADDERS36.append({"th": _a, "r": L2_R1, "z0": round(Z1C, 3), "z1": round(Z2C, 3)})

# =============================================================================================== 4. the crawl duct
p.folder("CP Palace Core maintenance duct (r36)", "#E8A33D")
_JW, _JE = CORE_TH - _ang36c(DUCT_R, JUNC_HALF), CORE_TH + _ang36c(DUCT_R, JUNC_HALF)
_zd = Z2C - 0.06                                   # the duct's outside bottom (its grated floor on level 2's deck height)
DREC36 = {"pieces": 0, "runs": []}


def _duct_run36(a_from, a_to, name):
    """Duct lengths along radius DUCT_R from a_from to a_to (either way); returns the first piece's yaw."""
    n_ = max(1, int(_m36c.ceil(abs(a_to - a_from) * _m36c.pi / 180.0 * DUCT_R / 4.0 - 1e-6)))
    first = None
    for k_ in range(n_):
        t0, t1 = a_from + (a_to - a_from) * k_ / n_, a_from + (a_to - a_from) * (k_ + 1) / n_
        pa, pb = P(t0, DUCT_R), P(t1, DUCT_R)
        d, L_ = _dir36(pa, pb)
        yw = _yaw36(d)
        first = yw if first is None else first
        p.mesh(CRAWL36, (pa[0], pa[1], _zd), yaw=yw, scale=(L_ / 4.0 + 0.004, 1.0, 1.0), name=name)
        cx, cy = (pa[0] + pb[0]) / 2.0, (pa[1] + pb[1]) / 2.0
        nx, ny = -d[1], d[0]
        p.box((cx, cy, _zd - 0.09), (L_ + 0.01, 1.8, 0.3), yaw=yw, name=name + " floor collision")
        p.box((cx, cy, _zd + 1.685), (L_ + 0.01, 1.8, 0.13), yaw=yw, name=name + " roof collision")
        for sg in (-1.0, 1.0):
            p.box((cx + nx * 0.84 * sg, cy + ny * 0.84 * sg, _zd + 0.875), (L_ + 0.01, 0.12, 1.75), yaw=yw, name=name + " wall collision")
        DREC36["pieces"] += 1
    DREC36["runs"].append({"from": round(a_from, 3), "to": round(a_to, 3), "pieces": n_})
    return first


_yw_w = _duct_run36(DUCT_A0, _JW, "core maintenance duct")
_yw_e = _duct_run36(DUCT_A1, _JE, "core maintenance duct")
for _a, _yw in ((DUCT_A0, _yw_w), (DUCT_A1, _yw_e)):
    _x, _y = P(_a, DUCT_R)
    p.mesh(CRAWL_END36, (_x, _y, _zd + 0.004), yaw=_yw, name="core maintenance duct mouth")
    _fx, _fy = -_m36c.cos(_m36c.radians(_yw)), -_m36c.sin(_m36c.radians(_yw))      # out of the mouth
    for _sg in (-1.0, 1.0):                         # the mouth's jambs and head
        _nx, _ny = -_fy, _fx
        p.box((_x + _fx * 0.15 + _nx * 0.89 * _sg, _y + _fy * 0.15 + _ny * 0.89 * _sg, _zd + 0.9), (0.3, 0.22, 1.8), yaw=_yw,
              name="core maintenance duct mouth collision")
    p.box((_x + _fx * 0.15, _y + _fy * 0.15, _zd + 1.735), (0.3, 2.0, 0.23), yaw=_yw, name="core maintenance duct mouth collision")
    _px, _py = _x + _fx * 0.33, _y + _fy * 0.33
    plate_text("DUCT", _px, _py, _zd + 2.05, _m36c.degrees(_m36c.atan2(_fy, _fx)) - 90.0, scale=0.8, app="moth_bar_red",
               name="core maintenance duct sign")
# the vent chamber over the reactor: openings for the two halves, an exhaust fan turning in its side towards the reactor
_jx, _jy = P(CORE_TH, DUCT_R)
_jyaw = CORE_TH - 90.0                              # its +x clockwise, its +y outwards: its fan side (-y) faces the reactor
p.mesh(JUNC36, (_jx, _jy, _zd), yaw=_jyaw, name="core vent chamber")
_ju, _jv = (_m36c.cos(_m36c.radians(_jyaw)), _m36c.sin(_m36c.radians(_jyaw))), outw(CORE_TH)


def _jbox(lx, ly, z0, z1, sx, sy, nm):
    p.box((_jx + _ju[0] * lx + _jv[0] * ly, _jy + _ju[1] * lx + _jv[1] * ly, _zd + (z0 + z1) / 2.0), (sx, sy, z1 - z0), yaw=_jyaw,
          name="core vent chamber " + nm + " collision")


_jbox(0.0, 0.0, -0.24, 0.06, 3.0, 3.0, "floor")
_jbox(0.0, 0.0, 2.48, 2.6, 3.0, 3.0, "roof")
_jbox(0.0, 1.44, 0.0, 2.6, 3.0, 0.12, "wall")
_jbox(0.0, -1.44, 0.0, 2.6, 3.0, 0.12, "grille")          # the fan's side: its opening closed by the fan's guard
for _sx in (-1.0, 1.0):
    _jbox(_sx * 1.44, 0.0, 1.62, 2.6, 0.12, 3.0, "wall")
    for _sy in (-1.0, 1.0):
        _jbox(_sx * 1.44, _sy * 1.14, 0.0, 1.62, 0.12, 0.72, "wall")
_fr = DUCT_R - JUNC_HALF - 0.45
_fx, _fy = P(CORE_TH, _fr)
p._element("core vent chamber exhaust fan", {"Kind": 6, "Resource": FAN20, "Appearance": "default", "ResourceExtension": ".ent"},
           (_fx, _fy, _zd + 1.35), yaw=CORE_TH + 90.0, pitch=90.0)
p.count["entities"] += 1
p.light((_jx, _jy, _zd + 2.2), 300, 3.5, color=CYAN36, name="core vent chamber light")
for _a0, _a1 in ((DUCT_A0, _JW), (_JE, DUCT_A1)):
    for _k in range(1, 4):
        _x, _y = P(_a0 + (_a1 - _a0) * _k / 4.0, DUCT_R)
        p.light((_x, _y, _zd + 1.3), 180, 3.0, color=AMBER36, name="core maintenance duct light")
for _a in (DUCT_A0 + 0.6, (DUCT_A0 + _JW) / 2.0, _JW - 0.3, _JE + 0.3, (DUCT_A1 + _JE) / 2.0, DUCT_A1 - 0.6):
    for _r in (DUCT_R - 0.75, DUCT_R + 0.75):
        _x, _y = P(_a, _r)
        rod36(_x, _y, _zd + 1.75, CEIL_C, "core maintenance duct hanger")
_effect_steam = 0
effect("cp_tub_steam", (_fx, _fy, _zd + 0.3), name="core vent chamber steam")
_effect_steam += 1

# =============================================================================================== 5. pipes, risers, manifolds
p.folder("CP Palace Core piping (r36)", "#E8A33D")
_PIPE_Z = FL + 2.6
_P_END = _TF - _ang36c(436.5, 0.35)                 # the run stops before the lift's shaft
PIPING36 = {"run": 0, "risers": 0, "manifolds": 0}


def _wall_chord(a):
    """The outer wall's chord (its face, a 1.5-degree module from MB_A0's grid) at angle a: (A, B, a0, a1)."""
    k_ = int(_m36c.floor((a - MB_A0) / DT))
    s0 = MB_A0 + DT * k_
    return P(s0, R_OUT), P(s0 + DT, R_OUT), s0, s0 + DT


def _on_wall(a):
    """The outer wall's face at angle a (a point on its chord) and the chord's counter-clockwise direction."""
    A_, B_, s0, s1 = _wall_chord(a)
    f = (a - s0) / (s1 - s0)
    d, _ = _dir36(A_, B_)
    return (A_[0] + (B_[0] - A_[0]) * f, A_[1] + (B_[1] - A_[1]) * f), d


_a = MB_A1 + 0.02
while _a < _P_END - 0.01:
    _A_, _B_, _s0, _s1 = _wall_chord(_a + 1e-6)
    _b = min(_s1, _P_END)
    _qa, _d = _on_wall(_a)
    _qb, _ = _on_wall(_b - 1e-9) if _b < _s1 else (_B_, None)
    _Lw = _m36c.hypot(_qb[0] - _qa[0], _qb[1] - _qa[1])
    _np = max(1, int(_m36c.ceil(_Lw / 6.0 - 1e-6)))
    for _k in range(_np):
        _px, _py = _qa[0] + (_qb[0] - _qa[0]) * _k / _np, _qa[1] + (_qb[1] - _qa[1]) * _k / _np
        p.mesh(PIPES36, (_px, _py, _PIPE_Z), yaw=_yaw36(_d), scale=(_Lw / _np / 6.0 + 0.002, 1.0, 1.0), name="core pipe run")
        PIPING36["run"] += 1
    _a = _b
# risers beside the generators, from the run to the roof
for _g in (144.5, 147.5, 164.5, 167.5):
    _a = _g + _ang36c(437.0, 2.0)
    _q, _d = _on_wall(_a)
    for _z in (_PIPE_Z + 0.7, _PIPE_Z + 6.7, _PIPE_Z + 12.7):
        p.mesh(RISER36, (_q[0], _q[1], _z), yaw=_yaw36(_d), name="core pipe riser")
    PIPING36["risers"] += 1
# steam from the run's joints
for _a in (149.0, 153.8, 158.2, 163.0):
    _q, _d = _on_wall(_a)
    _nx, _ny = -_d[1], _d[0]
    effect("cp_tub_steam", (_q[0] + _nx * 0.3, _q[1] + _ny * 0.3, _PIPE_Z + 0.7), name="core pipe steam")
    _effect_steam += 1
# the manifolds on the floor, their valves towards the reactor (or the glass side's walk), venting steam
# r37.2 (the owner, 2026-12-02: "there are some collisions in the walkway of the elevators"): the second stood at 156.8,
# square in the NCART Palace Core lift's landing door (r36: its box 0.05 m off the door); 157.8 is 2.4 m past the
# lift's shaft along the outer wall, clear of its walkway
MANI_SPOTS36 = ((155.2, 432.0), (157.8, 432.0), (152.5, 419.5), (159.5, 419.5))
for _a, _r in MANI_SPOTS36:
    _x, _y = P(_a, _r)
    _yw = _a - 90.0                                 # its +y outwards: its valves (-y) face inwards
    p.mesh(MANI36, (_x, _y, FL), yaw=_yw, name="core valve manifold")
    _ux, _uy = _m36c.cos(_m36c.radians(_yw)), _m36c.sin(_m36c.radians(_yw))
    _vx, _vy = -_uy, _ux
    p.box((_x + _ux * 0.1 - _vx * 0.12, _y + _uy * 0.1 - _vy * 0.12, FL + 0.82), (2.0, 0.62, 1.64), yaw=_yw,
          name="core valve manifold collision")
    effect("cp_tub_steam", (_x + _ux * 0.95, _y + _uy * 0.95, FL + 1.66), name="core valve manifold steam")
    _effect_steam += 1
    PIPING36["manifolds"] += 1

# =============================================================================================== 6. the overhead ducts
p.folder("CP Palace Core ventilation (r36)", "#E8A33D")
DUCTS36 = 0
for _r in DUCT_LINES36:
    _a0, _a1 = MB_A1 + _ang36c(_r, 0.3), RC_A1 - _ang36c(_r, 0.3)
    _n = max(1, int(_m36c.ceil((_a1 - _a0) * _m36c.pi / 180.0 * _r / 6.0 - 1e-6)))
    for _k in range(_n):
        _pa, _pb = P(_a0 + (_a1 - _a0) * _k / _n, _r), P(_a0 + (_a1 - _a0) * (_k + 1) / _n, _r)
        _d, _L = _dir36(_pa, _pb)
        p.mesh(DUCT36, (_pa[0], _pa[1], CEIL_C - 0.5), yaw=_yaw36(_d), scale=(_L / 6.0 + 0.003, 1.0, 1.0), name="core overhead duct")
        DUCTS36 += 1

# =============================================================================================== 7. moving parts
p.folder("CP Palace Core fans (r36)", "#E8A33D")
FANS36 = []
for _a in (143.5, 147.5, 151.5, 160.5, 164.5, 168.5):
    _x, _y = P(_a, 416.0)
    p.entity(CEIL_FAN36, (_x, _y, CEIL_C - 0.02), yaw=_a, name="core ceiling fan")
    FANS36.append(("ceiling", _a))
for _th, _yw in ((MB_A1 + _ang36c(424.5, 0.45), MB_A1), (RC_A1 - _ang36c(424.5, 0.45), RC_A1 - 180.0)):
    _x, _y = P(_th, 424.5)
    p._element("core end wall fan", {"Kind": 6, "Resource": FAN20, "Appearance": "default", "ResourceExtension": ".ent"},
               (_x, _y, FL + 15.5), yaw=_yw, pitch=90.0)
    p.count["entities"] += 1
    FANS36.append(("end wall", round(_th, 3)))
FANS36.append(("vent chamber", CORE_TH))

# =============================================================================================== 8. the data panels and lights
p.folder("CP Palace Core data panels (r36)", "#E8A33D")
PANELS36 = []
for _a, _z in [(a_, Z1C + 0.9) for a_ in (142.6, 146.0, 151.0, 153.2, 158.8, 161.0, 166.0, 169.2)] + \
              [(a_, Z2C + 0.9) for a_ in (145.3, 150.0, 162.0, 167.0)]:
    _q, _d = _on_wall(_a)
    p.mesh(PANEL36, (_q[0], _q[1], _z), yaw=_yaw36(_d), name="core data panel")
    _nx, _ny = -_d[1], _d[0]
    p.light((_q[0] + _nx * 0.6, _q[1] + _ny * 0.6, _z + 0.8), 160, 2.5, color=CYAN36, name="core data panel glow")
    PANELS36.append({"th": _a, "z": round(_z - FL, 2)})
for _a in [a_ for a_ in _segs36(_A0, _LAND0, 2.0)]:
    _m = (_a[0] + _a[1]) / 2.0
    _x, _y = P(_m, (L1_R0 + L1_R1) / 2.0)
    p.light((_x, _y, Z1C + 2.5), 600, 6.0, color=AMBER36, name="core level 1 light")
    if not (_DW0 < _m < _DW1):
        _x, _y = P(_m, (L2_R0 + L2_R1) / 2.0)
        p.light((_x, _y, Z2C + 2.5), 600, 6.0, temp=6000, name="core level 2 light")

# =============================================================================================== 9. the accent lights
# the floor lines that the lift's shaft now stands on (along the crew quarters' wall) are cut back to its sides
STRIPS36C = {"strips": 0, "removed": 0, "pieces": 0, "metres_out": 0.0, "net_gone": {}}
_lu = lw({"x": 0.0, "y": 0.0, "yaw": _LL["yaw"]}, 1.0, 0.0)
_lv = lw({"x": 0.0, "y": 0.0, "yaw": _LL["yaw"]}, 0.0, 1.0)


def _in_lift36(x, y):
    dx, dy = x - _LL["x"], y - _LL["y"]
    lx, ly = dx * _lu[0] + dy * _lu[1], dx * _lv[0] + dy * _lv[1]
    return _xl - 0.15 <= lx <= _xr + 0.15 and _yf - 0.15 <= ly <= _yb + 0.35


for _k, _o in list(LIGHTS_P.added.items()):
    if (_o.get("Mesh") or {}).get("Path") != _L24.STRIP:
        continue
    _pp = obj_pos(_o)
    if abs(_pp[2] - FL) > 1.0 or _m36c.hypot(_pp[0] - _LL["x"], _pp[1] - _LL["y"]) > 20.0:
        continue
    _qq = _quat28c(_o)
    _t, _nn = _qrot16(_qq, (1.0, 0.0, 0.0)), _qrot16(_qq, (0.0, 1.0, 0.0))
    _ln_ = _L24.STRIP_L * obj_scale(_o)[0]
    _steps = max(2, int(_m36c.ceil(_ln_ / 0.02)))
    _keep = []
    for _i in range(_steps + 1):
        _sv = -_ln_ / 2.0 + _ln_ * _i / _steps
        _keep.append((_sv, not any(_in_lift36(_pp[0] + _t[0] * _sv + _nn[0] * _off, _pp[1] + _t[1] * _sv + _nn[1] * _off)
                                   for _off in (0.015, 0.1))))
    if all(k_ for _sv, k_ in _keep):
        continue
    _runs, _run = [], None
    for _sv, k_ in _keep:
        if k_:
            _run = [_sv, _sv] if _run is None else [_run[0], _sv]
        elif _run is not None:
            _runs.append(_run)
            _run = None
    if _run is not None:
        _runs.append(_run)
    STRIPS36C["strips"] += 1
    _kept = 0.0
    for _a, _b in _runs:
        if _b - _a < _L24.MIN_PIECE:
            continue
        _cm = (_a + _b) / 2.0
        _nid = LIGHTS_P.mesh(_L24.STRIP, (_pp[0] + _t[0] * _cm, _pp[1] + _t[1] * _cm, _pp[2]), scale=1.0,
                             app=_o["Mesh"].get("Appearance") or "default", name=_o.get("Name"),
                             folder=LIGHTS_P.outliner["Entries"][_k]["Folder"])
        _no = LIGHTS_P.added[_nid]
        _no["Transform"]["Rotation"] = _c28c.deepcopy(_o["Transform"]["Rotation"])
        _sc0 = obj_scale(_o)
        _no["Transform"]["Scale"] = {"X": _r28c((_b - _a) / _L24.STRIP_L, 6), "Y": _sc0[1], "Z": _sc0[2]}
        STRIPS36C["pieces"] += 1
        _kept += _b - _a
    _kd = _KIND36[_o.get("Name")]
    STRIPS36C["net_gone"][_kd] = STRIPS36C["net_gone"].get(_kd, 0) + 1 - sum(1 for _a, _b in _runs if _b - _a >= _L24.MIN_PIECE)
    LIGHTS_P.delete(_k)
    STRIPS36C["removed"] += 1
    STRIPS36C["metres_out"] = round(STRIPS36C["metres_out"] + _ln_ - _kept, 2)

# r22's rule: every turned-over floor tile 1.5 cm thin, its face where it was (the lift shaft's ceiling)
_thin36c = _thin_flipped(CASINO_P)
assert _thin36c[1] == 0, _thin36c
p = _M36C
CAS20["objects"] = {"meshes": len(CASINO_P.added), "elements": len(CASINO_P.elements), "collisions": len(CASINO_P.collisions),
                    "lights": CASINO_P.count["lights"]}
RL20["core36"] = {
    "levels": {"L1": round(Z1C - FL, 3), "L2": round(Z2C - FL, 3)}, "bands": {"L1": [L1_R0, L1_R1], "L2": [L2_R0, L2_R1]},
    "from": round(_A0, 4), "landing": round(_LAND0, 4), "lift_front": round(_TF, 4), "landing_r": [round(_LR0_1, 3), _LR1],
    "ring": {"centre": [round(CC36[0], 3), round(CC36[1], 3)], "r": [RING_R0, RING_R1], "sides": RING_N, "phi_out": round(_phi_out, 3)},
    "duct": {"r": DUCT_R, "a": [DUCT_A0, DUCT_A1], "junction": [round(_JW, 4), round(_JE, 4)], "pieces": DREC36["pieces"],
             "runs": DREC36["runs"], "z": round(_zd, 3), "clear": [1.56, 1.56]},
    "ladders": LADDERS36, "lifts": CORE_LIFTS36, "piping": PIPING36, "overhead_ducts": DUCTS36, "fans": FANS36,
    "panels": PANELS36, "steam": _effect_steam, "manifolds": [list(m_) for m_ in MANI_SPOTS36], "counts": CNT36,
    "signs_moved": _mv36, "strips": STRIPS36C, "thinned": _thin36c[0],
    "casino_objects": {k_: CAS20["objects"][k_] - _c36c0[k_] for k_ in _c36c0}}
_log36c("catwalks: level 1 and level 2 (%d deck plates, %d railings, %d hanger rods), the reactor ring (%d sides); %d ladders; "
        "the maintenance duct (%d lengths, the vent chamber at %.1f with its exhaust fan); piping: %d run lengths, %d risers, "
        "%d manifolds; %d overhead duct lengths; %d fans; %d data panels; %d steam vents; strips cut %s; the casino's "
        "project +%s" % (CNT36.get("deck plates", 0), CNT36.get("railings", 0), CNT36.get("hanger rods", 0), RING_N,
                         len(LADDERS36), DREC36["pieces"], CORE_TH, PIPING36["run"], PIPING36["risers"],
                         PIPING36["manifolds"], DUCTS36, len(FANS36), len(PANELS36), _effect_steam, STRIPS36C["net_gone"],
                         RL20["core36"]["casino_objects"]))
for _l in R36C_LOG:
    print("build36_core:", _l)
