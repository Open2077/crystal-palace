# build20_hotel (exec'd by build20.py; design frame): C. THE HOTEL ROOMS, D. THE MINI HOLOGRAMS.
#
# C. every Grand Hotel room (500) and every suite (11): a walk-in shower (a wall shower and a rain shower between two
#    glass screens), a storage chest with towels on it, a standing lamp that lights its corner, a rug, a framed
#    painting, a towel on a rail. The rooms are r6's (build6 hotel_room): the "in" rooms on the glass side (bed head on
#    the CW wall, the TV on the CCW wall, the door near the CCW wall), the "out" rooms on the outer side (bed head on
#    the outer wall, TV and sofa by the corridor), the suites r5's (the rain shower that hung 7 m up moves into the
#    new shower).
# D. the Crystal Palace's own hologram (q203_hologram_crystal_palace: the station, 1.5 m high) on a holo projector at
#    the receptions and lobbies.
p.folder("CP Grand Hotel rooms (r20)", "#7E62C4")
HOTEL20 = R20_LAYOUT["hotel"]
CHEST20 = B + "decoration\\containers\\cases\\asian_chest\\asian_chest_a.mesh"                 # 1.08 x 0.65 x 0.65, centred
LAMP20 = B + "decoration\\lighting\\residential\\kitsch_lamp_01\\kitsch_lamp_01_standing_a.mesh"  # 1.7 m, round foot
RUG20 = B + "decoration\\textiles\\carpet\\neokitsch_carpet\\neokitsch_carpet_a.mesh"              # 2 x 2, centred
RUG_ROUND20 = B + "decoration\\textiles\\carpet\\floor_carpet_round\\floor_carpet_round_a.mesh"   # 3.9 across
RUG_LOOKS20 = ("Brown", "grey_plain", "Red_kts_pattern", "dark_grey", "cream", "Purple", "Grey_strips")
LAMP_LOOKS20 = ("on", "on_orange", "on")
TOWEL_LOOKS20 = ("default", "Black", "red")


def wpt20(s, r, d):
    """The point at radius r, d metres along the tangent from the radial line at angle s (d > 0: counter-clockwise)."""
    x, y = P(s, r)
    t = tang(s)
    return (x + t[0] * d, y + t[1] * d)


def wput20(path, s, r, d, z, yaw_local=0.0, scale=1.0, app="default", name=None):
    """Like put() but placed d metres along the tangent from the line at angle s (the walls' own frame)."""
    x, y = wpt20(s, r, d)
    return p.mesh(path, (x, y, z), yaw=s + 90.0 + yaw_local, scale=scale, app=app, name=name)


def wbox20(s, r, d, z0, z1, length, depth, name):
    x, y = wpt20(s, r, d)
    return p.box((x, y, (z0 + z1) / 2.0), (length, depth, z1 - z0), yaw=s + 90.0, name=name)


def painting20(s, r, d, zc, face_ccw, kind, scale, name):
    """A framed painting on the radial wall at angle s (its face counter-clockwise if face_ccw), centred at r, zc."""
    t = tang(s)
    n = (t[0], t[1]) if face_ccw else (-t[0], -t[1])
    x0, y0 = wpt20(s, r, d)
    canvas = CANVAS[kind][_pick[kind] % len(CANVAS[kind])]
    _pick[kind] += 1
    yaw = _m20.degrees(_m20.atan2(n[0], -n[1]))
    px, py = x0 + n[0] * (0.031 * scale + 0.01), y0 + n[1] * (0.031 * scale + 0.01)
    # named "wall art": the r13 art checks count the areas' own paintings ("<area> painting")
    p.mesh(FRAME[kind], (px, py, zc), yaw=yaw, scale=scale, app="gold", name=name + " wall art frame")
    p.mesh(canvas, (px, py, zc), yaw=yaw, scale=scale, name=name + " wall art")


def shower20(s, wall_sign, rm, screens, name):
    """A walk-in shower against the radial wall at angle s: wall_sign +1 if the room lies counter-clockwise of the wall
    (it is the room's CW wall), -1 if clockwise. The wall shower (its back on the wall) and the rain shower over it
    centred at radius rm; screens: (r, length, shower_side) -- a glass screen along radius r from the wall, its frame
    on the side away from the shower (shower_side +1: the shower lies outwards of it, -1 inwards). Each with collision."""
    g = wall_sign
    # the wall shower panel (local x -0.225..0 off the wall, y 0..0.6 along the wall, facing local -X)
    wput20(SHOWER_PANEL, s, rm - 0.30 if g > 0 else rm + 0.30, 0.02 * g, FU + 0.3, yaw_local=180.0 if g > 0 else 0.0,
           name=name + " shower")
    # the rain shower: a 1 x 1 m plate 2.4 m up (its pivot at a corner: local x -1..0, y 0..1)
    wput20(RAIN20, s, rm + 0.5, 1.1 if g > 0 else -0.1, FU + 2.4, yaw_local=0.0, name=name + " rain shower")
    o = outw(s)
    for rr, ln, side in screens:
        f = (o[0] * side, o[1] * side)              # facing the shower: the module's frame lies behind it, outside the shower
        chord_wall(wpt20(s, rr, 0.0), wpt20(s, rr, g * ln), FU, [(GLASS, 2.2)], f, name=name + " shower screen",
                   collision=True, coll_depth=0.05)


ROOMS20 = {"in": 0, "out": 0, "suites": 0}
_rnd_h20 = _rnd20.Random(500)
for _wing in HOTEL_WINGS:
    for _k in range(_wing["pairs"]):
        _ta = _wing["lobby"] + _wing["dir"] * _wing["pitch"] * _k
        _tb = _wing["lobby"] + _wing["dir"] * _wing["pitch"] * (_k + 1)
        _s0, _s1 = min(_ta, _tb), max(_ta, _tb)
        _mid20 = (_s0 + _s1) / 2.0
        _look = _rnd_h20.randrange(len(RUG_LOOKS20))
        # ---- the "in" room (r 412..421, glass side): the shower in the corner by the corridor on the CW wall
        _w_in = chord(416.5, _s1 - _s0)
        shower20(_s0, 1, 420.27, ((419.55, 1.35, 1),), "room")            # its back: the corridor wall
        wput20(TOWEL_BAR, _s0, 420.99, 2.2, FU + 1.5, yaw_local=0.0, name="room towel bar")
        wput20(TOWEL_HANG, _s0, 420.93, 2.2, FU + 1.52, yaw_local=0.0, app=TOWEL_LOOKS20[_k % 3], name="room towel")
        wput20(CHEST20, _s0, 416.3, 3.33, FU, yaw_local=90.0, name="room storage chest")
        wbox20(_s0, 416.3, 3.33, FU, FU + 0.65, 0.65, 1.08, "room storage chest collision")
        wput20(TOWEL_FOLDED, _s0, 416.3, 3.33, FU + 0.65, yaw_local=_rnd_h20.uniform(-20, 20), name="room towels")
        wput20(LAMP20, _s1, 412.75, -0.38, FU, app=LAMP_LOOKS20[_k % 3], name="room standing lamp")
        _lx, _ly = wpt20(_s1, 412.75, -0.38)
        p.light((_lx, _ly, FU + 1.55), 420, 4.0, temp=2700, name="room lamp light")
        wput20(RUG20, _s0, 414.45, _w_in - 1.25, FU + 0.004, app=RUG_LOOKS20[_look], name="room rug")
        painting20(_s0, 416.3, 0.0, FU + 1.55, True, "land", 0.75, "room")
        ROOMS20["in"] += 1
        # ---- the "out" room (r 425..437): the shower on the CCW wall, between the door and the bed
        shower20(_s1, -1, 430.35, ((429.3, 1.4, 1), (431.4, 1.4, -1)), "room")
        wput20(TOWEL_BAR, _s1, 432.0, -0.01, FU + 1.5, yaw_local=90.0, name="room towel bar")
        wput20(TOWEL_HANG, _s1, 432.0, -0.07, FU + 1.52, yaw_local=90.0, app=TOWEL_LOOKS20[(_k + 1) % 3], name="room towel")
        put({"path": CHEST20}, _mid20, 433.55, FU, name="room storage chest")
        box_polar(_mid20, 433.55, FU, FU + 0.65, 1.08, 0.65, "room storage chest collision")
        put({"path": TOWEL_FOLDED}, _mid20, 433.55, FU + 0.65, yaw_local=_rnd_h20.uniform(-20, 20), name="room towels")
        wput20(LAMP20, _s0, 436.4, 0.38, FU, app=LAMP_LOOKS20[(_k + 2) % 3], name="room standing lamp")
        _lx, _ly = wpt20(_s0, 436.4, 0.38)
        p.light((_lx, _ly, FU + 1.55), 420, 4.0, temp=2700, name="room lamp light")
        _w_out = chord(431.0, _s1 - _s0)
        put({"path": RUG20}, _mid20, 427.0, FU + 0.004, lx=-_w_out / 2.0 + 2.0, app=RUG_LOOKS20[(_look + 3) % len(RUG_LOOKS20)],
            name="room rug")
        painting20(_s0, 431.0, 0.0, FU + 1.6, True, "land", 0.75, "room")
        ROOMS20["out"] += 1
# ---- the suites (U4): r5's rain shower 7 m up goes; a shower by the suite wall on the CCW wall, a chest at the bed's
# foot, a standing lamp by the glass, a round rug under the lounge, a painting
for _cid in ids_named(p.added, "rain shower", lambda o: at_polar(o, -150.0, -117.0, 423.0, 426.0)):
    p.delete(_cid)
for _k in range(11):
    _s0, _s1 = -150.0 + 3.0 * _k, -147.0 + 3.0 * _k
    _mid20 = (_s0 + _s1) / 2.0
    shower20(_s1, -1, 425.5, ((424.5, 1.5, 1), (426.55, 0.85, -1)), "suite")
    wput20(TOWEL_BAR, _s1, 423.6, -0.01, FU + 1.5, yaw_local=90.0, name="suite towel bar")
    wput20(TOWEL_HANG, _s1, 423.6, -0.07, FU + 1.52, yaw_local=90.0, name="suite towel")
    put({"path": CHEST20}, _mid20, 422.35, FU, name="suite storage chest")
    box_polar(_mid20, 422.35, FU, FU + 0.65, 1.08, 0.65, "suite storage chest collision")
    put({"path": TOWEL_FOLDED}, _mid20, 422.35, FU + 0.65, yaw_local=15.0 * (_k % 3), name="suite towels")
    wput20(LAMP20, _s1, 412.9, -0.45, FU, app="on", name="suite standing lamp")
    _lx, _ly = wpt20(_s1, 412.9, -0.45)
    p.light((_lx, _ly, FU + 1.55), 500, 4.5, temp=2700, name="suite lamp light")
    put({"path": RUG_ROUND20}, _mid20 + 0.7, 415.5, FU + 0.004, app="corpo", name="suite rug")
    painting20(_s1, 419.0, 0.0, FU + 2.2, False, "land", 1.0, "suite")
    ROOMS20["suites"] += 1
HOTEL20["rooms"] = ROOMS20
HOTEL20["per room"] = ["shower (wall shower, rain shower, 2 glass screens)", "storage chest + towels", "standing lamp + light",
                       "rug", "painting", "towel rail + towel"]
_log20("hotel: %(in)d glass-side rooms, %(out)d outer rooms, %(suites)d suites: shower, storage chest, lamp, rug, painting, towels" % ROOMS20)

# =============================================================================================== D. the mini holograms
p.folder("CP Holograms (r20)", "#7FD8FF")
HOLO20 = "base\\quest\\main_quests\\epilogue\\q203\\entities\\q203_hologram_crystal_palace.ent"   # 0.9 x 0.9 x 1.5
HOLO_BASE20 = B + "decoration\\electronics\\devices\\holographic_projector\\holographic_projector_a.mesh"  # 0.58 x 0.72 x 0.22
_G20h = _obbs20()


def clear20(x, y, F, rad=0.75):
    """Floor under (x, y) and nothing solid within rad of it from 0.3 m to 2.2 m up (the oriented boxes)."""
    def solid(px, py, pz):
        for b in _G20h.get((int(_m20.floor(px / 4.0)), int(_m20.floor(py / 4.0))), ()):
            lo = _qrot16(b.qi, (px - b.c[0], py - b.c[1], pz - b.c[2]))
            if abs(lo[0]) <= b.h[0] and abs(lo[1]) <= b.h[1] and abs(lo[2]) <= b.h[2]:
                return True
        return False
    if not solid(x, y, F - 0.05):
        return False
    for k in range(8):
        a = _m20.radians(45.0 * k)
        for rr in (0.0, rad):
            for z in (F + 0.3, F + 1.2, F + 2.2):
                if solid(x + rr * _m20.cos(a), y + rr * _m20.sin(a), z):
                    return False
    return True


def hologram20(where, cands, F, name):
    """The first clear spot of cands ((x, y) design points): the projector and the station's hologram on it."""
    for x, y in cands:
        if clear20(x, y, F):
            p.mesh(HOLO_BASE20, (x, y, F), yaw=0.0, app="blue_emiter", name=name + " projector")
            p.entity(HOLO20, (x, y, F + 0.217), yaw=0.0, name=name)
            p.light((x, y, F + 1.2), 260, 3.0, color=(0.45, 0.8, 1.0), name=name + " glow")
            p.box((x, y, F + 0.11), (0.62, 0.76, 0.22), name=name + " projector collision")
            R20_LAYOUT["holograms"].append({"where": where, "x": round(x, 3), "y": round(y, 3), "z": round(F, 3)})
            return True
    R20_LAYOUT["holograms"].append({"where": where, "missing": True})
    return False


def _ring_cands(ths, rs):
    return [P(th, r) for r in rs for th in ths]


HOLO_SPOTS20 = [
    ("U1 Resort lobby", _ring_cands((-92.0, -91.6, -94.0, -88.8), (429.0, 427.5, 425.5)), FU),
    ("U6 Grand Hotel lobby", _ring_cands((91.2, 94.0, 90.8, 89.5), (429.0, 427.5, 425.5)), FU),
    ("L1 Arrivals hall", _ring_cands((-91.5, -88.5, -92.5), (424.5, 422.5, 426.5)), FL),
    ("L7 North Hall", _ring_cands((88.5, 91.5, 87.5, 92.5), (424.5, 422.5, 426.5)), FL),
    ("W2 Galleria", _ring_cands((-91.2, -88.8, -92.5, -87.5), (266.0, 264.5, 268.0)), D2_Z),
    ("W3 Sky Garden", _ring_cands((-92.0, -88.0, -93.0), (245.0, 247.0, 243.0)), D3_Z),
    ("PL Penthouse lobby", _ring_cands((88.0, 92.0, 87.2, 92.8), (258.0, 256.0, 260.0)), D1_Z),
    ("T1 Sky Port", [(-14986.0, -4990.0), (-15012.0, -4990.0), (-14986.0, -5010.0), (-15012.0, -5010.0), (-14982.0, -4985.0)], DECK_Z),
]
for _where, _cands, _F in HOLO_SPOTS20:
    hologram20(_where, _cands, _F, "Crystal Palace hologram")
_log20("holograms: %d placed (%s)" % (sum(1 for h in R20_LAYOUT["holograms"] if not h.get("missing")),
                                      ", ".join(h["where"] + (" MISSING" if h.get("missing") else "") for h in R20_LAYOUT["holograms"])))
