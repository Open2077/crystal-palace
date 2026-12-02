# build36_slots (r36; exec'd by build5.py after build29_pool.py, before the shift -- design frame): THE SLOT MACHINES
# PLAYED. The owner (2026-12-01): "make new slot machine games fully working end to end".
#
# Every machine of the Galleria Casino's slots halls (build20_casino's SLOT_UNITS: banks of eight, back to back, a stool
# before each) becomes a one-seat table of the games (crystal_palace_games: game "slots", r21.games.tables): its frame
# at the machine's face (yaw: the face's way, towards the stool), its seat the stool (the bar posture, facing the
# machine), its game by its look (shared/slots.lua: default NEON SEVENS, mid CRYSTAL FORTUNE, combat_zone COMBAT ZONE,
# combat_zone_b NIGHT CITY JACKPOT). Nothing is placed: the machines and stools are r20's.
import math as _m36

G36 = R21_LAYOUT["games"]
THEME36 = {"default": "neon", "mid": "crystal", "combat_zone": "combat", "combat_zone_b": "jackpot"}
FACE36 = 0.311          # the machine's face off the bank's middle (its mesh: y 0.298..0.609 off a pivot 0.298 back)
STOOL36 = 1.05          # the stool off the bank's middle (slot_bank)
G36["kinds"]["slots"] = {"center": [0.0, 0.0], "felt": 1.30, "print": 1.30, "chip_z": 1.0,
                         "seats": [{"x": 0.0, "y": STOOL36 - FACE36}], "screen": [0.0, 0.05, 1.30]}
G36["limits"]["slots"] = {"std": [10, 2000], "high": [100, 10000]}
_units36 = sorted(SLOT_UNITS, key=lambda u_: (round(u_["th"], 3), round(u_["r"], 3), u_["lx"], u_["side"]))
_by36 = {}
for _k36, _u in enumerate(_units36):
    _fx, _fy = c_local(_u["th"], _u["r"], _u["lx"], _u["side"] * FACE36)
    _sx, _sy = c_local(_u["th"], _u["r"], _u["lx"], _u["side"] * STOOL36)
    _zone = next(z_ for z_ in CZONES if z_[0] <= _u["th"] < z_[1])
    _theme = THEME36[_u["look"]]
    _by36[_theme] = _by36.get(_theme, 0) + 1
    _yaw = _face_yaw(_u["th"], (0.0, float(_u["side"])))            # the face's way: towards the stool
    _syaw = _face_yaw(_u["th"], (0.0, -float(_u["side"])))          # the sitter faces the machine
    G36["tables"].append({
        "id": "S%03d" % (_k36 + 1), "game": "slots", "mesh": "slot_machine", "spots": "slots", "where": "galleria",
        "zone": _zone[2], "room": _zone[3].title(), "x": _fx, "y": _fy, "z": C_F, "yaw": _yaw, "tier": "std",
        "limits": G36["limits"]["slots"]["std"], "pose": "barsit", "look": _u["look"], "theme": _theme,
        "seats": [{"n": 1, "x": _sx, "y": _sy, "yaw": _syaw, "type": "stool"}]})
    # the seat's local frame agrees with the kind's (the stool straight in front of the face)
    _dx, _dy = _sx - _fx, _sy - _fy
    _a = _m36.radians(_yaw)
    assert abs((-_dx * _m36.sin(_a) + _dy * _m36.cos(_a)) - (STOOL36 - FACE36)) < 1e-6, ("slot frame", _k36)
_log36 = globals().get("_log29") or print
_log36("slots: %d machines played (%s) -- one-seat tables S001-S%03d in the Galleria Casino's slots halls" % (
    len(_units36), ", ".join("%s %d" % kv for kv in sorted(_by36.items())), len(_units36)))
