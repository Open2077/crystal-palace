# build21_games.py (exec'd by build5.py after build20_casino.py, before the shift -- design frame): THE TABLE GAMES.
#
# The owner (2026-11-17): "make real working super detailed blackjack poker and the table games scripts so players can
# walk up and play the games properly end to end build the models if needed for cards and chips etc make it real time
# interactive buttons and where each player can step up to the table and press a button to get a proper view of the
# table kind of like gtav". The play itself is resources/crystal_palace_games; this file gives it the world:
#
#   tables   every game table of the Galleria Casino (build20_casino's CAS_TABLES: blackjack, baccarat in the Baccarat
#            room, roulette, craps, Texas hold'em) and of ring L's two casino halls (build5's L2_TABLES, played
#            standing): its game, its limits (the Platinum Room, High Limit and the Private Salon play high), its mesh's
#            pose and its seats -- written into the layout (r21.games) for gen_games_lua.py.
#   spots    for each table mesh, where things go on its felt (measured in NCWE Studio from straight-down shots and
#            rays, 2026-11-17): the bet circles, the hands, the dealer's row, the shoe, the insurance line, roulette's
#            cells (the layout below), craps' line and boxes, the poker seats' cards, stacks and bets, the pot.
#   felts    the base roulette table has an empty glass board: a European layout plate (cp_roulette_layout) lies on
#            it; the Baccarat room's tables get a punto banco felt (cp_baccarat_layout) over their blackjack print.
#            r41: every blackjack table gets the house's own felt too (cp_blackjack_felt_a / _b), and the card felts
#            are raised inserts over the WHOLE felt -- the game's print floats 1.6 to 2.4 cm over the felt, so cards
#            dealt beside a bet circle hung in the air, and its seven circles never matched the four chairs. The
#            spots below are the felts' own (models/m_layouts.py); the roulette plate sits on the measured board.
#   showcase the cashier's counter shows every chip, card, die and puck the games use (the casino's package carries a
#            custom model only when the project places it).
import json as _j21
import math as _m21
import os as _os21
import sys as _sys21

_sys21.path.insert(0, _os21.path.join(_os21.path.dirname(_os21.path.abspath("build21_games.py")), "models"))
import m_layouts as _lay21  # noqa: E402

R21_LAYOUT = {"games": {}}
G21 = R21_LAYOUT["games"]
R21_LOG = []


def _log21(line):
    R21_LOG.append(line)
    print("build21:", line)


def _rot21(x, y, deg):
    c, s = _m21.cos(_m21.radians(deg)), _m21.sin(_m21.radians(deg))
    return (x * c - y * s, x * s + y * c)


def _at21(t, lx, ly):
    """A point given in a table mesh's frame (pivot-relative, the mesh's own axes) in the design frame."""
    dx, dy = _rot21(lx, ly, t["yaw"])
    return (t["x"] + dx, t["y"] + dy)


def _local21(t, x, y):
    """The inverse of _at21."""
    return _rot21(x - t["x"], y - t["y"], -t["yaw"])


def _r3(v):
    return round(v + 0.0, 3)


# ============================================================================================== 1. the felts' spots
# Every spot is in the mesh's own frame, from its pivot, metres: x right, y towards the players; z above the floor.
# The yaw of a card is the mesh-frame yaw (0 = its head towards +Y); the games resource turns it with the table.
CARD_STEP = (0.030, 0.004)      # the next card of a hand: to its reader's right, a little forward (the card's frame)
SPLIT_STEP = 0.13               # a split hand: this far to the reader's right of the one before


def _toward(a, b, d):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = _m21.hypot(dx, dy)
    return (a[0] + dx / L * d, a[1] + dy / L * d)


def _head_yaw(frm, to):
    """The yaw of a card whose head points from `frm` to `to` (its foot towards whoever sits at `frm`)."""
    return _m21.degrees(_m21.atan2(-(to[0] - frm[0]), to[1] - frm[1]))


def _bj_kind(letter):
    """A blackjack table's spots, pivot-relative. r41: the house's own felt (m_layouts.BLACKJACK / bj_spots): four bet
    circles in front of the four chairs, the cards between a circle and the insurance line, everything on the felt's
    one playing surface (INSERT_TOP)."""
    B = _lay21.BLACKJACK[letter]
    sp = _lay21.bj_spots(letter)
    top = _lay21.INSERT_TOP
    return {"center": [0.0, B["center_y"]], "felt": top, "print": top, "card_z": _r3(top + 0.001), "chip_z": top,
            "seats": [{"x": _r3(x), "y": _r3(y)} for x, y in B["seats"]],
            "bets": [[_r3(x), _r3(y)] for x, y in sp["bets"]],
            "hands": [{"x": _r3(x), "y": _r3(y), "yaw": _r3(yaw)} for x, y, yaw in sp["hands"]],
            "insurance": [[_r3(x), _r3(y)] for x, y in sp["insurance"]],
            "dealer": {"x": B["dealer"][0], "y": B["dealer"][1], "step": -0.035, "yaw": 180.0},
            "shoe": [B["shoe"][0], B["shoe"][1]], "rack": [-B["shoe"][0], B["shoe"][1]],
            "card_step": list(CARD_STEP), "split_step": SPLIT_STEP}


KINDS = {}
# dollhouse_casino_table_blackjack_01_a (2.17 x 1.93; its felt 0.785, its printed pads 0.809: rays) and _b (3.07 x 1.25;
# 0.792 and 0.809), both under the house's felt since r41
KINDS["bj_a"] = _bj_kind("a")
KINDS["bj_b"] = _bj_kind("b")

# the baccarat felt over table B: its boxes from m_layouts.BACCARAT (centre-relative); r41: the same raised insert as
# the blackjack felts (the playing surface at INSERT_TOP)
_B = _lay21.BACCARAT
_bz = _lay21.INSERT_TOP
_bac_seats = KINDS["bj_b"]["seats"]


def _bac_spot(ang, rad):
    cx, cy = _B["arc_center"]
    return [_r3(cx + rad * _m21.cos(_m21.radians(ang))), _r3(cy + rad * _m21.sin(_m21.radians(ang)) + 0.623)]


KINDS["baccarat"] = {
    "center": [0.0, 0.623], "felt": _bz, "print": _bz, "card_z": _r3(_bz + 0.001), "chip_z": _r3(_bz),
    "seats": _bac_seats,
    "boxes": [{"player": _bac_spot(a, sum(_B["boxes"]["player"]) / 2), "banker": _bac_spot(a, sum(_B["boxes"]["banker"]) / 2),
               "tie": _bac_spot(a, sum(_B["boxes"]["tie"]) / 2),
               "ppair": [_r3(v) for v in _lay21.bac_pair(a, +1)[:1]] + [_r3(_lay21.bac_pair(a, +1)[1] + 0.623)],
               "bpair": [_r3(v) for v in _lay21.bac_pair(a, -1)[:1]] + [_r3(_lay21.bac_pair(a, -1)[1] + 0.623)]}
              for a in _B["seats"]],
    "cards": {"banker": [_r3(_B["cards"]["banker"][0]), _r3(_B["cards"]["banker"][1] + 0.623)],
              "player": [_r3(_B["cards"]["player"][0]), _r3(_B["cards"]["player"][1] + 0.623)]},
    "card_gap": 0.09, "shoe": [0.75, _r3(-0.50 + 0.623)], "rack": [-0.75, _r3(-0.50 + 0.623)],
}

# casino_table_roulette (base): the layout plate on its glass board (1.017 up), the wheel in its bowl (0.919, the spin
# mesh's pivot 0.93); pockets counted counter-clockwise from the wheel's -X (the plain pocket there: 0)
_R = _lay21.ROULETTE
ROU_PLATE = _R["plate"]                # the plate's middle, pivot-relative (r41: the measured board's middle)
ROU_Z = _R["board_z"] + 0.0005         # the plate's underside
_rz = _r3(ROU_Z + _R["thick"])
KINDS["roulette"] = {
    "center": [-0.03, -0.136], "felt": _rz, "print": _rz, "chip_z": _rz,
    "seats": [{"x": -0.85, "y": 1.25}, {"x": 0.1, "y": 1.25}, {"x": 1.05, "y": 1.25}],
    "cells": {k: [_r3((c[0] + c[2]) / 2.0 + ROU_PLATE[0]), _r3((c[1] + c[3]) / 2.0 + ROU_PLATE[1])]
              for k, c in _lay21.roulette_cells().items()},
    "seat_offset": [[-0.022, 0.018], [0.0, -0.022], [0.022, 0.018]],    # each seat's chips in a cell, apart
    "wheel": {"x": 0.959, "y": 0.090, "z": 0.930, "model": "base\\environment\\decoration\\recreation\\games\\casino_table_roulette\\casino_table_roulette_spin.mesh",
              "track_r": 0.33, "track_z": 0.063, "pocket_r": 0.165, "pocket_z": 0.045, "zero_deg": 180.0,
              "order": [0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10, 5, 24, 16, 33, 1, 20, 14, 31, 9,
                        22, 18, 29, 7, 28, 12, 35, 3, 26]},
    "marker": [0.0, 0.0],
}

# dollhouse_casino_table_craps: the felt 0.728 in its tub (rays); the layout read off a straight-down shot (233 px/m);
# its top half (+Y) mirrored below. The stools stand on its -X side (build20_casino turns it so).
CRAPS_TOP = {"pass": [(-0.556, 1.10), (-0.556, 0.55)], "odds": [(-0.62, 1.10), (-0.62, 0.55)],
             "dontpass": [(-0.42, 0.90), (-0.42, 0.50)], "field": [(-0.15, 0.80), (-0.15, 0.62)]}
CRAPS_NUM = {4: 0.858, 5: 0.734, 6: 0.622, 8: 0.504, 9: 0.386, 10: 0.272}
_cz = 0.7285
_cr = []
for _k in range(4):
    _top = _k < 2
    _sg = 1.0 if _top else -1.0
    _i = _k if _top else 3 - _k
    _spot = {key: [_r3(v[_i][0]), _r3(_sg * v[_i][1])] for key, v in CRAPS_TOP.items()}
    _spot["place"] = {str(n): [_r3(0.36 + 0.10 * (_i)), _r3(_sg * y_)] for n, y_ in CRAPS_NUM.items()}
    _spot["any7"] = [0.184, _r3(-0.058 + 0.05 * (_k - 1.5))]
    _spot["anycraps"] = [-0.546, _r3(-0.03 + 0.05 * (_k - 1.5))]
    _spot["hard"] = {"4": [_r3(0.045 + 0.012 * (_k - 1.5)), -0.153], "10": [_r3(-0.094 + 0.012 * (_k - 1.5)), -0.153],
                     "6": [_r3(-0.094 + 0.012 * (_k - 1.5)), 0.082], "8": [_r3(0.045 + 0.012 * (_k - 1.5)), 0.082]}
    _cr.append(_spot)
KINDS["craps"] = {
    "center": [0.0, 0.0], "felt": _cz, "print": _cz, "chip_z": _cz,
    "seats": [{"x": -1.5, "y": 1.5}, {"x": -1.5, "y": 0.5}, {"x": -1.5, "y": -0.5}, {"x": -1.5, "y": -1.5}],
    "spots": _cr,
    "puck": {"off": [0.38, 0.989], "on": {str(n): [0.40, y_] for n, y_ in CRAPS_NUM.items()}},
    "dice": {"x0": 0.45, "x1": 0.62, "y0": -0.20, "y1": 0.20, "from_x": -0.60},
}

# poker_table_device: the felt 0.745 (a stadium: straight sides y +-0.45 for |x| <= 0.76, round ends), the rail 0.768;
# seven players clockwise from the dealer's left, the dealer at the notch (0, -1.25)
POKER_SEATS = [(-1.0, -1.25), (-1.95, 0.0), (-1.0, 1.25), (0.0, 1.25), (1.0, 1.25), (1.95, 0.0), (1.0, -1.25)]


def _stadium_edge(sx, sy):
    """Where the line from a seat to the table's middle meets the felt's edge."""
    lo, hi = 0.0, 1.0
    for _ in range(40):
        t = (lo + hi) / 2.0
        x, y = sx * (1 - t), sy * (1 - t)
        ax = max(0.0, abs(x) - 0.76)
        inside = (ax * ax + y * y) <= 0.45 * 0.45
        if inside:
            hi = t
        else:
            lo = t
    return (sx * (1 - hi), sy * (1 - hi))


# r41: the dealer's tray stands over the felt at the notch (data/r41_felts.json: rays). The two seats beside the
# dealer aimed their cards at the table's middle -- under the tray's corners, and seat 7's stack and seat 1's button
# lay under the tray itself. They aim past it now, and every spot is checked: on the felt, clear of the tray.
_TRAY = _lay21.FELTS["poker_tray"]
POKER_AIM = {0: (-0.45, 0.0), 6: (0.45, 0.0)}


def _poker_on_felt(x, y, margin):
    ax = max(0.0, abs(x) - 0.76)
    if _m21.hypot(ax, y) > 0.45 - margin:
        return False
    if y < _TRAY["front_y"] + margin:                       # beside or under the tray
        t = min(1.0, max(0.0, (_TRAY["front_y"] - y) / (_TRAY["front_y"] - _TRAY["back_y"])))
        hw = _TRAY["half_w_front"] + (_TRAY["half_w_back"] - _TRAY["half_w_front"]) * t
        if abs(x) < hw + margin:
            return False
    return True


def _poker_fit(pt, towards, margin):
    """The spot moved towards `towards` a centimetre at a time until it lies on the felt, `margin` from its edge and
    from the tray."""
    x, y = pt
    for _ in range(60):
        if _poker_on_felt(x, y, margin):
            return [_r3(x), _r3(y)]
        x, y = _toward((x, y), towards, 0.01)
    raise AssertionError(("a poker spot with no place on the felt", pt, towards))


_ps = []
for _pk, (sx, sy) in enumerate(POKER_SEATS):
    tx, ty = POKER_AIM.get(_pk, (0.0, 0.0))
    # where the seat's way to its aim meets the felt's edge
    lo, hi = 0.0, 1.0
    for _ in range(40):
        t = (lo + hi) / 2.0
        x, y = sx + (tx - sx) * t, sy + (ty - sy) * t
        if _m21.hypot(max(0.0, abs(x) - 0.76), y) <= 0.45:
            hi = t
        else:
            lo = t
    ex, ey = sx + (tx - sx) * hi, sy + (ty - sy) * hi
    L = _m21.hypot(tx - sx, ty - sy)
    ix, iy = (tx - sx) / L, (ty - sy) / L        # inwards
    rx, ry = -iy, ix                             # to the sitter's left (facing inwards): the stack's side
    yaw = _head_yaw((sx, sy), (tx, ty))
    bet = (ex + ix * 0.25, ey + iy * 0.25)
    _ps.append({"x": sx, "y": sy,
                "cards": _poker_fit((ex + ix * 0.12 - rx * 0.03, ey + iy * 0.12 - ry * 0.03), bet, 0.085), "card_yaw": _r3(yaw),
                "stack": _poker_fit((ex + ix * 0.07 + rx * 0.13, ey + iy * 0.07 + ry * 0.13), bet, 0.045),
                "bet": _poker_fit(bet, (0.0, 0.0), 0.045),
                "button": _poker_fit((ex + ix * 0.10 - rx * 0.16, ey + iy * 0.10 - ry * 0.16), bet, 0.045)})
KINDS["poker"] = {
    "center": [0.0, 0.0], "felt": 0.745, "print": 0.745, "card_z": 0.7465, "chip_z": 0.745,
    "seats": _ps, "dealer": [0.0, -1.25],
    "board": [[_r3(-0.20 + 0.10 * k), 0.0] for k in range(5)], "board_yaw": 0.0,
    "pot": [0.0, -0.20], "deck": [0.10, -0.30],          # r41: the deck in front of the tray (it was under its edge)
}
G21["kinds"] = KINDS

# ============================================================================================== 2. the tables
LIMITS = {   # chips: (minimum bet, maximum bet) -- high: the Platinum Room, High Limit, the Private Salon
    "blackjack": {"std": [10, 1000], "high": [100, 10000]},
    "baccarat": {"std": [10, 2000], "high": [100, 20000]},
    "roulette": {"std": [5, 2000], "high": [25, 10000]},
    "craps": {"std": [10, 2000], "high": [100, 10000]},
    "poker": {"std": [25, 50], "high": [100, 200]},          # the blinds
}
HIGH_ZONES = ("vip", "highlimit", "salon")
TABLES21 = []


def _seat_list(t, kind_spots, seats_design):
    """The table's seats in its mesh frame, sorted the way the game deals (by the spot list), each with its world
    spot (design frame) and the yaw a sitter faces."""
    out = []
    for k, sp in enumerate(kind_spots):
        x, y = _at21(t, sp["x"], sp["y"])
        rec = {"n": k + 1, "lx": sp["x"], "ly": sp["y"], "x": x, "y": y}
        if seats_design is not None:          # a real chair or stool stands there: match it (within 0.3 m)
            near = min(seats_design, key=lambda s_: _m21.hypot(s_["x"] - x, s_["y"] - y))
            assert _m21.hypot(near["x"] - x, near["y"] - y) < 0.3, ("a seat without its chair", t["id"], k, near, x, y)
            rec.update({"x": near["x"], "y": near["y"], "type": near["type"]})
        cx, cy = _at21(t, *KINDS[t["spots"]]["center"])
        rec["yaw"] = _m21.degrees(_m21.atan2(-(cx - rec["x"]), cy - rec["y"]))     # facing the table's middle
        out.append(rec)
    return out


_n = 0
for rec in sorted(CAS_TABLES, key=lambda r_: (r_["th"], r_["r"])):
    _n += 1
    game = {"roulette": "roulette", "blackjack": "blackjack", "craps": "craps", "poker": "poker", "poker_rich": "poker",
            "blackjack_b": "baccarat" if rec["zone"] == "baccarat" else "blackjack"}[rec["kind"]]
    spots = {"bj_a": "bj_a", "bj_b": "bj_b", "roulette": "roulette", "craps": "craps", "poker": "poker"}[rec["mesh"]]
    if game == "baccarat":
        spots = "baccarat"
    t = {"id": "G%03d" % _n, "game": game, "mesh": rec["mesh"], "spots": spots, "where": "galleria",
         "zone": rec["zone"], "room": rec["zone_title"].title(), "x": rec["x"], "y": rec["y"], "z": rec["z"], "yaw": rec["yaw"],
         "tier": "high" if rec["zone"] in HIGH_ZONES else "std"}
    t["limits"] = LIMITS[game][t["tier"]]
    seats_design = [s_ for s_ in rec["seats"] if not s_["dealer"]]
    t["seats"] = _seat_list(t, KINDS[spots]["seats"], seats_design)
    t["pose"] = "chair" if game in ("blackjack", "baccarat", "poker") else "barsit"
    TABLES21.append(t)
_ng = _n
for rec in sorted(L2_TABLES, key=lambda r_: (r_["th"], r_["r"])):
    _n += 1
    mesh = {"roulette": "roulette", "blackjack": "bj_a", "craps": "craps"}[rec["kind"]]
    x, y = P(rec["th"], rec["r"])
    t = {"id": "L%03d" % (_n - _ng), "game": rec["kind"], "mesh": mesh, "spots": mesh, "where": "ring_l",
         "zone": "l2_" + rec["hall"], "room": "Casino (%s hall)" % rec["hall"], "x": x, "y": y, "z": rec["z"], "yaw": rec["yaw"],
         "tier": "std"}
    t["limits"] = LIMITS[t["game"]]["std"]
    t["seats"] = _seat_list(t, KINDS[mesh]["seats"], None)
    for s_ in t["seats"]:
        s_["type"] = "stand"
    t["pose"] = "stand"
    TABLES21.append(t)
G21["tables"] = TABLES21
G21["limits"] = LIMITS
_by = {}
for t in TABLES21:
    _by[t["game"]] = _by.get(t["game"], 0) + 1
_log21("table games: %d tables (%d in the Galleria Casino, %d in ring L's halls): %s; %d seats" % (
    len(TABLES21), _ng, len(TABLES21) - _ng, ", ".join("%s %d" % kv for kv in sorted(_by.items())),
    sum(len(t["seats"]) for t in TABLES21)))

# ============================================================================================== 3. the felts
LAYOUT_PATH = custom("cp_roulette_layout")["path"]
BACCARAT_PATH = custom("cp_baccarat_layout")["path"]
BJ_FELT_PATH = {"bj_a": custom("cp_blackjack_felt_a")["path"], "bj_b": custom("cp_blackjack_felt_b")["path"]}   # r41
_placed = {"roulette layouts": 0, "baccarat felts": 0, "blackjack felts": 0}
_fC = CASINO_P.folder("CP Galleria Casino - table games (r21)", "#C9A227")
_fM = _MAIN_P.folder("CP L2 Casino", "#D9C24A")
for t in TABLES21:
    if t["game"] == "roulette":
        prj = CASINO_P if t["where"] == "galleria" else _MAIN_P
        x, y = _at21(t, *ROU_PLATE)
        prj.mesh(LAYOUT_PATH, (x, y, t["z"] + ROU_Z), yaw=t["yaw"], name="roulette layout %s" % t["id"],
                 folder=_fC if prj is CASINO_P else _fM)
        _placed["roulette layouts"] += 1
    elif t["game"] == "baccarat":         # r41: an insert over table B's whole felt, at the table's pivot
        CASINO_P.mesh(BACCARAT_PATH, (t["x"], t["y"], t["z"] + _lay21.insert_base("bj_b")[0]), yaw=t["yaw"],
                      name="baccarat felt %s" % t["id"], folder=_fC)
        _placed["baccarat felts"] += 1
    elif t["game"] == "blackjack":        # r41: the house's blackjack felt on every blackjack table
        prj = CASINO_P if t["where"] == "galleria" else _MAIN_P
        prj.mesh(BJ_FELT_PATH[t["mesh"]], (t["x"], t["y"], t["z"] + _lay21.insert_base(t["mesh"])[0]), yaw=t["yaw"],
                 name="blackjack felt %s" % t["id"], folder=_fC if prj is CASINO_P else _fM)
        _placed["blackjack felts"] += 1
G21["felts"] = _placed

# ============================================================================================== 4. the cashier's showcase
# On the cage's counter (bar counter 01: 1.1 m high, its top from 0.08 to 0.52 m in front of the counter's line), in
# its middle two chords: every chip stack, the whole deck fanned in two rows, the dice, the ball, the button, the pucks.
MODELS21 = {}
for _v in (1, 5, 25, 100, 500, 1000, 5000):
    for _c_ in range(1, 6):
        MODELS21["chip_%d_%d" % (_v, _c_)] = custom("cp_chip_%d_%d" % (_v, _c_))["path"]
for _s in "shdc":
    for _r in "a23456789tjqk":
        MODELS21["card_%s%s" % (_r, _s)] = custom("cp_card_%s%s" % (_r, _s))["path"]
MODELS21["card_back"] = custom("cp_card_back")["path"]
for _k in range(1, 7):
    MODELS21["die_%d" % _k] = custom("cp_die_%d" % _k)["path"]
for _k in ("roulette_ball", "dealer_button", "puck_on", "puck_off", "roulette_dolly"):     # r41: the dolly
    MODELS21[_k] = custom("cp_" + _k)["path"]
MODELS21["wheel"] = KINDS["roulette"]["wheel"]["model"]
G21["models"] = MODELS21

_zc = next(z_ for z_ in CAS20["zones"] if z_["kind"] == "cashier")
_c0, _c1 = _zc["cage"]
_rc = C_RO - 2.6
_TOP = C_F + 1.1


def _counter_spot(th, depth):
    """The counter's top at angle th, `depth` m in front of its line (towards the hall)."""
    x, y = P(th, _rc)
    o = outw(th)
    return (x - o[0] * depth, y - o[1] * depth)


_show = 0
p = CASINO_P
p.folder("CP Galleria Casino - Cashier", "#E3C16F")
_m0 = (_c0 + _c1) / 2.0
_dl = _m21.degrees(1.0 / _rc)          # a metre along the counter
_items = []
for _vi, _v in enumerate((1, 5, 25, 100, 500, 1000, 5000)):          # the chip racks: a column per value
    for _c_ in range(1, 6):
        _items.append(("chip_%d_%d" % (_v, _c_), _m0 - 2.6 * _dl + (_vi * 0.28 + (_c_ - 1) * 0.055) * _dl, 0.22, 0.0))
_deck = [("card_%s%s" % (_r, _s)) for _s in "shdc" for _r in "a23456789tjqk"] + ["card_back"]
for _k, _key in enumerate(_deck):                                    # the deck: two overlapping rows
    _row = 0 if _k < 27 else 1
    _i = _k if _row == 0 else _k - 27
    _items.append((_key, _m0 + 0.6 * _dl + _i * 0.034 * _dl, 0.16 if _row == 0 else 0.36, 0.0003 * _i))
for _k in range(1, 7):
    _items.append(("die_%d" % _k, _m0 + 1.7 * _dl + (_k - 1) * 0.05 * _dl, 0.30, 0.0))
for _k, _key in enumerate(("roulette_ball", "dealer_button", "puck_on", "puck_off", "roulette_dolly")):
    _items.append((_key, _m0 + 2.2 * _dl + _k * 0.09 * _dl, 0.30, 0.0))
for _key, _th, _d, _dz in _items:
    _x, _y = _counter_spot(_th, _d)
    _yaw = _th + 90.0 + (180.0 if _key.startswith("card") else 0.0)    # the cards read from the hall
    p.mesh(MODELS21[_key], (_x, _y, _TOP + _dz), yaw=_yaw, name="galleria casino cashier showcase")
    _show += 1
p = _MAIN_P
G21["showcase"] = {"items": _show, "cage": [round(_c0, 3), round(_c1, 3)], "top": _TOP}
# where a guest stands at the cage's counter (the customer side, every 2 m): the cashier's window for the daily chips
_cash = []
_th = _c0 + _m21.degrees(1.0 / _rc)
while _th < _c1 - _m21.degrees(0.9 / _rc):
    _x, _y = _counter_spot(_th, 0.95)
    _cash.append({"x": _x, "y": _y, "z": C_F})
    _th += _m21.degrees(2.0 / _rc)
G21["cashier"] = _cash
_log21("felts: %d roulette layouts, %d baccarat felts, %d blackjack felts; the cashier's showcase: %d pieces" % (
    _placed["roulette layouts"], _placed["baccarat felts"], _placed["blackjack felts"], _show))
