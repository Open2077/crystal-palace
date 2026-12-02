# build20_casino.py (exec'd by build5.py after build20.py, before the shift -- design frame): THE GALLERIA CASINO.
#
# The owner (2026-11-17): "make a huge high end corporate luxury super detailed fully furnished casino all the way
# around the galleria ring to the galleria do everything properly end to end".
#
# The Galleria fills 30 degrees of the D2 rim (-105..-75); the casino fills the other 330, from the Galleria's east end
# wall (-75) round to its west end wall (255 = -105): about 1.5 km of hall, 29 m wide, 8.5 m high. Both end walls have a
# doorway on the casino's main aisle (build5_extra: CASINO_DOOR) with a glass double door in it (build17's, placed
# here: D706, D707).
#
# It is a project of its own, crystal_palace_casino.ncwe: NCWE Studio opens projects of at most 64 MiB and the palace
# is at 60. It is built here with the palace's own helpers -- the global p IS the casino project while this file
# builds it -- in the design frame, and moved by the same shift as the palace (build5_shift).
#
# The rim's hollow, surveyed with rays in Studio (r20): no bulkhead anywhere round the ring; the hull's floor 13-19 m
# under the walk level (D2_Z), its roof at +19..+24; its inner skin at r 255-262 (a band at +9..+13 m comes out to r
# 272.6 between 152.5 and 207.5 deg); its outer skin past r 295. So the casino stands in it without a cut in the hull
# (whose main part has only 1,285 of the game's 65,535 vertices left): r 265..294, 8.5 m high -- under the band.
#
#   structure   floor (white marble, the red main aisle r 276..280 door to door), dark ceiling, the outer wall with
#               pilasters and light bars, glass onto the station's hub, all with collision; the end walls' casino faces
#   zones       four slots halls (rows of banks, a prize car on a dais in each), table games in pits, a poker room, a
#               baccarat room, three bars (island bars stocked like the palace's), a lounge with a piano, the Platinum
#               Room, High Limit and a private salon behind glass, a sportsbook (three video walls), the cashier's cage,
#               both foyers (the station's hologram, a sculpture, palms, a concierge desk)
#   everywhere  chandeliers over the aisle and the zones, light pylons and strips along the aisle, lounges and benches
#               at the glass, palms, paintings, neon signs, the palace's ventilation (ducts between the pilasters, slot
#               diffusers, grilles)
# Deterministic: no random choice but seeded ones.
import json as _jC
import math as _mC
import random as _rndC

CAS20 = R20_LAYOUT.setdefault("casino", {})
C_A0, C_A1 = -75.0, 255.0                     # the Galleria's east and west end walls
C_F, C_H = D2_Z, 8.5                          # under the hull's band (+9 m)
C_RO = 294.0                                  # the outer wall's line
C_RI = 265.0                                  # the glass
C_RI_WIDE = C_RI
C_AISLE = (276.0, 280.0)                      # the red main aisle, door to door (the doorways: CASINO_DOOR)
C_PIL_H = C_H                                 # pilasters floor to ceiling
C_LIGHTBAR_H = 6.6                            # light bars stop under the ducts
C_SIGN_Z = 5.25                               # the zones' neon signs on the outer wall
C_CHAND = 0.45                                # the chandeliers' scale (8.9 m at 1: 4 m tall, the lowest 4.5 m up)
assert CASINO_DOOR[0] <= C_AISLE[0] and C_AISLE[1] <= CASINO_DOOR[1]


def c_rin(th):
    return C_RI


# ---------------------------------------------------------------------------------------------- the main project's side
# the sector (first match: after the Galleria's), and the monitoring wall's screen for it (the wall is full: the
# unbuilt stretch of ring L, where nobody can stand, hands its screen to the casino)
_w2 = next(i for i, s_ in enumerate(SECTORS) if s_["id"] == "W2")
SECTORS.insert(_w2 + 1, dict(id="W2C", name="Galleria Casino", kind="ring", a0=C_A0, a1=C_A1, r0=C_RI_WIDE - 1.5, r1=C_RO + 1.0,
                             z0=C_F - 2.0, z1=C_F + C_H + 1.0))
_mo20 = R15_LAYOUT["monitoring"]
_lx_scr = next(s_ for s_ in _mo20["screens"] if s_["id"] == "LX")
_lx_z = _lx_scr["z"] - 0.22
_lx_x, _lx_y = P(_lx_scr["th"], MO_R - 0.04)
# the screen's two label lines (plate_text: one "monitoring label <letter>" mesh a letter, the id 0.115 m and the name
# 0.2 m under the screen's bottom, at most 22 letters: 0.5 m either side; the next screen is 1.24 m away)
_gone_labels = [k for k, o in p.added.items() if (o.get("Name") or "").startswith("monitoring label ") and
                _mC.hypot(obj_pos(o)[0] - _lx_x, obj_pos(o)[1] - _lx_y) < 0.6 and
                min(abs(obj_pos(o)[2] - (_lx_scr["z"] - 0.115)), abs(obj_pos(o)[2] - (_lx_scr["z"] - 0.2))) < 0.002]
assert 2 <= len(_gone_labels) <= 24, ("the LX screen's labels", len(_gone_labels))
_gone_text = "".join(p.added[k]["Name"][-1] for k in sorted(_gone_labels, key=lambda k: (-obj_pos(p.added[k])[2],
                     (obj_pos(p.added[k])[0] - _lx_x) * _mC.cos(_mC.radians(_lx_scr["th"] + 90.0)) +
                     (obj_pos(p.added[k])[1] - _lx_y) * _mC.sin(_mC.radians(_lx_scr["th"] + 90.0)))))
for k in _gone_labels:
    p.delete(k)
p.folder("CP T2 Monitoring office", "#4FA3FF")
plate_text("W2C", _lx_x, _lx_y, _lx_z + 0.105, _lx_scr["th"] + 90.0, scale=0.34, app=GLOW, name="monitoring label")
plate_text("GALLERIA CASINO", _lx_x, _lx_y, _lx_z + 0.02, _lx_scr["th"] + 90.0, scale=0.2, app=GLOW, name="monitoring label")
_lx_scr.update({"id": "W2C", "label": "GALLERIA CASINO"})
CAS20["monitoring"] = {"screen_from": "LX", "labels_replaced": len(_gone_labels), "old_letters": _gone_text}
NEW_POINTS["casino"] = tuple(list(P(C_A0 + 1.2, 278.0)) + [C_F + 0.05, C_A0 + 1.2])     # facing along the aisle
# the doors in the Galleria's end walls (build17 left them for now): glass double doors, the Galleria on one side and
# the casino on the other, D706 and D707
_cdoors = [place_door17(d_) for d_ in DEFERRED17 if d_["name"] == "galleria end wall"]
assert len(_cdoors) == 2 and all(sorted(map(str, e_["sectors"])) == ["W2", "W2C"] for e_ in _cdoors), \
    [(e_["id"], e_["sectors"]) for e_ in _cdoors]
CAS20["doors"] = [{k_: e_[k_] for k_ in ("id", "name", "kind", "fitting", "glass", "x", "y", "z", "w", "h", "sectors")} for e_ in _cdoors]

# ---------------------------------------------------------------------------------------------- the casino project
_MAIN_P = p
_casino_path = os.path.join(os.path.dirname(os.path.abspath(dst)), os.path.splitext(os.path.basename(dst))[0] + "_casino.ncwe")
_skel = {"SchemaVersion": 1, "Id": "c2a51e0d-4b7e-4f0e-9a3c-7c1a5e8d2f60", "Name": "Crystal Palace - Galleria Casino",
         "ArchiveProfile": p.d.get("ArchiveProfile", "vanilla-content-v1"), "Sources": {},
         "Changes": {"Modified": {}, "Added": {}, "Roads": {}, "Elements": {}, "Collisions": {},
                     "Outliner": {"Folders": {}, "Entries": {}}, "Traffic": {}, "CrowdProfiles": {}, "Elevators": {},
                     "Terrain": {}, "Materials": {}, "Notes": {}, "NavZones": {}, "NavTiles": {}}}
with open(_casino_path, "w") as _f:
    _jC.dump(_skel, _f)
p = Project(_casino_path)
CASINO_P = p
_rC = _rndC.Random(2020)
CAS20.update({"a0": C_A0, "a1": C_A1, "floor": C_F, "height": C_H, "r_out": C_RO, "r_in": C_RI, "aisle": list(C_AISLE),
              "door": list(CASINO_DOOR), "zones": [], "file": os.path.basename(_casino_path)})
CNT = {}


def _logC(line):
    R20_LOG.append(line)
    print("build20:", line)


PAINT_SPOTS = []         # the quarter points the paintings hang at (the grilles keep 3 m up under them)
SIGN_SPANS = []          # the outer wall's stretches the zones' signs take: no painting there
# the palace's record lists the helpers add to (doorways, art): what the casino adds is moved into its own layout
_REC0 = {"DOORWAYS": len(DOORWAYS), "ART": len(ART)}


def _c(key, n=1):
    CNT[key] = CNT.get(key, 0) + n


def c_local(th, r, lx, ly):
    x, y = P(th, r)
    t, o = tang(th), outw(th)
    return (x + t[0] * lx - o[0] * ly, y + t[1] * lx - o[1] * ly)


def arc_len(r, a0, a1):
    return _mC.radians(a1 - a0) * r


def th_at(th0, r, d):
    """The angle d metres along the ring (at radius r) from th0."""
    return th0 + _mC.degrees(d / r)


def c_box(th, r, z0, z1, length, depth, name, lx=0.0, ly=0.0, yaw_local=0.0):
    """A collision box at polar (th, r) shifted like put(): length along the tangent (turned by yaw_local), depth
    across it."""
    x, y = c_local(th, r, lx, ly)
    return p.box((x, y, (z0 + z1) / 2.0), (length, depth, z1 - z0), yaw=th + 90.0 + yaw_local, name=name)


def c_chord_box(s0, s1, r, off, depth, z0, z1, name):
    """A collision box along the straight chord P(s0, r)..P(s1, r), its middle `off` inwards of the chord."""
    a, b = P(s0, r), P(s1, r)
    o = outw((s0 + s1) / 2.0)
    L = _mC.hypot(b[0] - a[0], b[1] - a[1])
    return p.box(((a[0] + b[0]) / 2.0 - o[0] * off, (a[1] + b[1]) / 2.0 - o[1] * off, (z0 + z1) / 2.0), (L, depth, z1 - z0),
                 yaw=_mC.degrees(_mC.atan2(b[1] - a[1], b[0] - a[0])), name=name)


def c_glass_run(th0, th1, r, h, face_in, name):
    """A low glass wall h high along the arc th0..th1 at radius r (chords of at most 1.5 deg), facing inwards (to the
    station) if face_in, with collision."""
    n = max(1, int(_mC.ceil((th1 - th0) / 1.5 - 1e-9)))
    for k in range(n):
        s0, s1 = th0 + (th1 - th0) * k / n, th0 + (th1 - th0) * (k + 1) / n
        o = outw((s0 + s1) / 2.0)
        face = (-o[0], -o[1]) if face_in else (o[0], o[1])
        chord_wall(P(s0, r), P(s1, r), C_F, [(GLASS, h)], face, name=name)
    _c(name)


def c_glass_radial(th, r0, r1, h, toward, name):
    t = tang(th)
    chord_wall(P(th, r0), P(th, r1), C_F, [(GLASS, h)], (t[0] * toward, t[1] * toward), name=name)


def c_sign(text, th, z, scale, app=GLOW, name="galleria casino sign"):
    """Neon letters on the outer wall's face, read from the hall (r20: their backs on the wall)."""
    sign_polar(text, th, C_RO * _mC.cos(_mC.radians(0.75)) - 0.006, z, scale, app=app, facing="in", name=name)
    return sign_skip(text, th, scale, r=C_RO - 0.5, pad=0.6)


def c_painting(th, z_c, scale, area, kind="tall"):
    """A framed painting on the outer wall near angle th, its middle z_c up (gold frame, a picture light). It hangs at
    the nearer quarter point of its bay: the bay's middle has the light bar, its ends the pilasters (2 m wide), so a
    quarter point has 2.5 m of bare wall (the supply grille under it is 3..3.45 m up)."""
    s0 = C_A0 + 1.5 * _mC.floor((th - C_A0) / 1.5)
    t_ = 0.25 if th - s0 < 0.75 else 0.75
    if any(lo - 0.45 <= s0 + 1.5 * t_ <= hi + 0.45 for lo, hi in SIGN_SPANS):
        return
    a, b = P(s0, C_RO), P(s0 + 1.5, C_RO)
    x0, y0 = a[0] + (b[0] - a[0]) * t_, a[1] + (b[1] - a[1]) * t_
    o = outw(s0 + 0.75)
    assert FRAME_W[kind] * scale <= 2.0 and z_c - FRAME_H[kind] * scale / 2.0 >= 3.75 and \
        z_c + FRAME_H[kind] * scale / 2.0 <= C_H - 0.03 - 2 * DUCT_HALF - 0.3, "a painting too big for its spot"
    frame_at(x0, y0, (-o[0], -o[1]), C_F, kind, scale, "gold", area, z_c=C_F + z_c)
    PAINT_SPOTS.append(round(s0 + 1.5 * t_, 4))
    _c("paintings")


def c_light(th, r, z, inten, rad, temp=None, color=None, name="galleria casino light"):
    light(th, r, z, inten, rad, temp=temp, color=color, name=name)
    _c("lights")


# ============================================================================================== 1. the hall itself
p.folder("CP Galleria Casino - hall", "#C9A227")
_floor_app = lambda m, r: "mikoshi_red" if C_AISLE[0] < r < C_AISLE[1] else "mikoshi_white"
shell(C_F, C_A0, C_A1, _floor_app, ceiling="dark", height=C_H, rows=[C_RI, C_AISLE[0], C_AISLE[1], C_RO], inner="glass",
      name="galleria casino hall", r_in=C_RI, r_out=C_RO)
# the end walls' casino faces (the Galleria's faces are build5_extra's), the same doorway
radial_wall(C_A0, C_F, C_H, +1, r0=C_RI, r1=C_RO, door=CASINO_DOOR, name="galleria casino end wall")
radial_wall(C_A1, C_F, C_H, -1, r0=C_RI, r1=C_RO, door=CASINO_DOOR, name="galleria casino end wall")
CAS20["structure"] = {"segments": int(round((C_A1 - C_A0) / DT))}

# ============================================================================================== 2. the zones
# (from the east foyer round to the west foyer; zone ends on the 1.5 deg grid of the walls)
CZONES = [(-75.0, -67.5, "foyer", "THE CRYSTAL CASINO"), (-67.5, -42.0, "slots", "SLOTS"), (-42.0, -30.0, "bar", "DIAMOND BAR"),
          (-30.0, -6.0, "tables", "TABLE GAMES"), (-6.0, 12.0, "vip", "PLATINUM ROOM"), (12.0, 36.0, "slots", "SLOTS"),
          (36.0, 48.0, "lounge", "STARLIGHT LOUNGE"), (48.0, 66.0, "sports", "SPORTSBOOK"), (66.0, 90.0, "poker", "POKER ROOM"),
          (90.0, 102.0, "cashier", "CASHIER"), (102.0, 126.0, "slots", "SLOTS"), (126.0, 138.0, "bar", "GOLD BAR"),
          (138.0, 148.5, "tables", "TABLE GAMES"), (148.5, 166.5, "highlimit", "HIGH LIMIT"),
          (166.5, 178.5, "champagne", "CHAMPAGNE BAR"), (178.5, 196.5, "baccarat", "BACCARAT"),
          (196.5, 211.5, "salon", "PRIVATE SALON"), (211.5, 235.5, "slots", "SLOTS"), (235.5, 247.5, "tables", "TABLE GAMES"),
          (247.5, 255.0, "foyer", "THE CRYSTAL CASINO")]
assert CZONES[0][0] == C_A0 and CZONES[-1][1] == C_A1 and all(a[1] == b[0] for a, b in zip(CZONES, CZONES[1:]))
C_OUT0, C_OUT1 = C_AISLE[1] + 0.8, C_RO - 1.04 - 0.7          # the outer band's furniture (in from the pilasters)
C_SALON_R = C_OUT0 - 0.2      # the salons' glass, its face to the aisle
C_VIEW_R = C_RI + 4.4         # the lounges facing the glass (their side sofas reach 0.8 m from it)
C_SLOT_ROWS = (268.4, 273.0, 283.6, 289.0)     # double rows of slot banks: two by the glass, two in the outer band
C_SLOT_PITCH = 1.75                            # deg between the banks (8.3..8.9 m: 6 m of machines, the rest a gap)
C_PIT = (284.0, 286.5, 289.0)                  # a table pit: the inner row, its middle (the dealers'), the outer row
C_IN_TABLES = 271.0                            # the table row by the glass
WALL_SKIP = []           # angles on the outer wall taken by signs, screens and the cage: no pilaster, light bar or grille
NO_LOW_GRILLE = []       # angles where things stand against the wall
CHAND_SPOTS = []         # (th, r, radius): chandeliers, the diffusers keep clear
SLOT_LOOKS = ("default", "mid", "combat_zone", "combat_zone_b")
STOOL_APPS = ("metal", "Black")
POKER_T = {"path": B + "decoration\\recreation\\games\\poker_table_device\\poker_table_device.mesh"}     # 2.99 x 1.55
BJ_B = {"path": B + "decoration\\recreation\\games\\dollhouse_casino_table_black_jack\\dollhouse_casino_table_blackjack_01_b.mesh"}
CAR_KEYS = ("caliburn", "shion", "type66", "caliburn")


def c_chandelier(th, r, scale, lit):
    chandelier(th, r, C_F + C_H, scale, 1800, lit=lit)
    CHAND_SPOTS.append((th, r, 4.47 * scale + 0.5))
    _c("chandeliers")
    if lit:
        _c("lights")


SLOT_UNITS = []         # r36: every machine -- its bank's (th, r), its middle along the bank, the side its face is on, its look


def slot_bank(th, r, look, name="galleria casino slots"):
    """Two rows of four machines back to back along the ring (6 m), a stool before each, collision.
    r36: each machine goes into SLOT_UNITS (the slot games: build36_slots.py)."""
    for m_ in range(4):
        lx = -3.0 + 1.5 * m_
        put(A["SLOTS"], th, r, C_F, yaw_local=0, lx=lx + 1.5, ly=-0.298, app=look, name=name)
        put(A["SLOTS"], th, r, C_F, yaw_local=180, lx=lx, ly=0.298, app=look, name=name)
        for side in (1, -1):
            put(BAR_STOOL, th, r, C_F, yaw_local=0.0 if side > 0 else 180.0, lx=lx + 0.75, ly=side * 1.05,
                app=STOOL_APPS[m_ % 2], name=name + " stool")
            SLOT_UNITS.append({"th": th, "r": r, "lx": lx + 0.75, "side": side, "look": look})
    c_box(th, r, C_F, C_F + 2.3, 6.0, 1.3, name + " collision")
    _c("slot machines", 8)
    _c("slot banks")


# the tables: (asset, its box's middle off the pivot along local +Y, the box, the seats (lx, ly local, chairs or stools))
CAS_TABLES = []          # r21: every game table -- its mesh's pose and its seats -- for the table games (build21_games.py)


def _face_yaw(th, d_frame):
    """The world yaw (0 = +Y, counter-clockwise) of a direction given in the frame at th (+X CCW, +Y inwards)."""
    t, o = tang(th), outw(th)
    vx, vy = t[0] * d_frame[0] - o[0] * d_frame[1], t[1] * d_frame[0] - o[1] * d_frame[1]
    return _mC.degrees(_mC.atan2(-vx, vy))


def game_table(th, r, kind, side, name="galleria casino table"):
    """A table centred on (th, r), its players' side inwards (side +1, towards the glass) or outwards (-1): stools or
    chairs on that side, collision round it. kind: roulette, blackjack, blackjack_b, craps, poker, poker_rich.
    r21: blackjack and baccarat players sit on chairs (the chair posture fits a table at chair height), roulette and
    craps players on stools (the bar posture: those tables stand at bar height); craps turns its pass line (the mesh's
    -X side) to the stools; the table and its seats go into CAS_TABLES."""
    s = side
    face = 0.0 if s > 0 else 180.0              # yaw_local: the table's local +Y towards the players
    seats = []
    seat_type = "stool"
    mesh_yaw_local = face
    ly_pivot = 0.0
    if kind == "roulette":                      # x -1.577..1.516, y -0.943..0.672 (the wheel's housing on -y)
        put(A["ROULETTE"], th, r, C_F, yaw_local=face, name=name)
        c_box(th, r, C_F, C_F + 1.1, 3.2, 1.7, name + " collision", ly=-s * 0.136)
        seats = [(lx, 1.25) for lx in (-0.85, 0.1, 1.05)]
        mesh = "roulette"
    elif kind in ("blackjack", "blackjack_b"):  # the dealer's straight edge on the pivot, the players' curve on +y
        a, c_, w_, pts = ((A["BLACKJACK"], 0.966, 2.2, ((-1.45, 0.85), (-0.66, 2.1), (0.66, 2.1), (1.45, 0.85))) if kind == "blackjack"
                          else (BJ_B, 0.623, 3.1, ((-1.8, 0.75), (-0.8, 1.6), (0.8, 1.6), (1.8, 0.75))))
        put(a, th, r, C_F, yaw_local=face, ly=-s * c_, app="warm" if kind == "blackjack_b" else "default", name=name)
        c_box(th, r, C_F, C_F + 0.85, w_, 2.0 * c_ + 0.04, name + " collision")
        seats = [(lx, ly - c_) for lx, ly in pts]
        seat_type = "chair"
        ly_pivot = -s * c_
        mesh = "bj_a" if kind == "blackjack" else "bj_b"
    elif kind == "craps":                       # x -1.035..1.034, y -1.978..1.978: the long side along the ring
        mesh_yaw_local = 90.0 if s < 0 else 270.0
        put(A["CRAPS"], th, r, C_F, yaw_local=mesh_yaw_local, app="warm", name=name)
        c_box(th, r, C_F, C_F + 1.15, 4.0, 2.1, name + " collision")
        seats = [(lx, 1.5) for lx in (-1.5, -0.5, 0.5, 1.5)]
        mesh = "craps"
    else:                                       # the poker table: x -1.496..1.496, y -0.777..0.777, eight chairs
        put(POKER_T, th, r, C_F, yaw_local=face, app="rich" if kind == "poker_rich" else "default", name=name)
        c_box(th, r, C_F, C_F + 0.85, 3.05, 1.6, name + " collision")
        chairs = []
        for lx in (-1.0, 0.0, 1.0):
            for sg in (1, -1):
                put(LOUNGE_CHAIR, th, r, C_F, yaw_local=0.0 if sg * s > 0 else 180.0, lx=lx, ly=sg * s * 1.25, name=name + " chair")
                chairs.append((lx, sg * s * 1.25, sg == -1 and lx == 0.0))    # the mesh's -Y middle chair: the dealer's
        for sg in (1, -1):      # (LOUNGE_CHAIR faces its local -y)
            put(LOUNGE_CHAIR, th, r, C_F, yaw_local=-90.0 if sg > 0 else 90.0, lx=sg * 1.95, name=name + " chair")
            chairs.append((sg * 1.95, 0.0, False))
        _c("game tables")
        _rec_table(th, r, kind, s, "poker", face, 0.0,
                   [(lx, ly, "chair", dealer) for lx, ly, dealer in chairs])
        return
    for lx, ly in seats:
        if seat_type == "chair":                # a casino armchair facing the table (LOUNGE_CHAIR faces its local -y)
            dx, dy = -lx * s, -ly * s
            yl = _mC.degrees(_mC.atan2(dx, -dy))
            put(LOUNGE_CHAIR, th, r, C_F, yaw_local=yl, lx=lx * s, ly=ly * s, name=name + " chair")
        else:
            put(BAR_STOOL, th, r, C_F, lx=lx * s, ly=ly * s, app="Black", name=name + " stool")
    _c("game tables")
    _rec_table(th, r, kind, s, mesh, mesh_yaw_local, ly_pivot, [(lx * s, ly * s, seat_type, False) for lx, ly in seats])


def _rec_table(th, r, kind, s, mesh, mesh_yaw_local, ly_pivot, seats):
    """CAS_TABLES gets the table: its mesh's pivot and yaw, its zone, and each seat's spot (design frame) with the yaw
    a sitter faces (the table's middle)."""
    px, py = c_local(th, r, 0.0, ly_pivot)
    zone = next(z_ for z_ in CZONES if z_[0] <= th < z_[1])
    recs = []
    for lx, ly, st, dealer in seats:
        x, y = c_local(th, r, lx, ly)
        recs.append({"x": x, "y": y, "yaw": _face_yaw(th, (-lx, -ly)), "type": st, "dealer": bool(dealer)})
    CAS_TABLES.append({"kind": kind, "mesh": mesh, "th": th, "r": r, "side": s, "x": px, "y": py, "z": C_F,
                       "yaw": th + 90.0 + mesh_yaw_local, "zone": zone[2], "zone_title": zone[3], "seats": recs})


def table_pit(th_c, kinds, n, name="galleria casino table"):
    """A pit: n tables in each of two rows (C_PIT), their players outside, the dealers' side to the pit's middle, a
    carpet under it, a chandelier and warm lights over it."""
    pitch = 5.2 if any(k_.startswith("poker") for k_ in kinds) else 4.6
    d = _mC.degrees(pitch / C_PIT[1])
    ths = [th_c + (j - (n - 1) / 2.0) * d for j in range(n)]
    for j, th in enumerate(ths):
        game_table(th, C_PIT[0], kinds[j % len(kinds)], +1, name)           # players towards the aisle
        game_table(th, C_PIT[2], kinds[(j + 1) % len(kinds)], -1, name)     # players towards the wall
    put(RUG, th_c, C_PIT[1], C_F + 0.004, scale=(n * pitch / 2.0 + 0.6, 4.4, 1.0), app="Red_kts_pattern", name=name + " pit carpet")
    c_chandelier(th_c, C_PIT[1], C_CHAND, lit=True)
    for th in ths[::2]:
        c_light(th + d / 2.0, C_PIT[1], C_F + 4.6, 900, 8, temp=2900, name="galleria casino table light")
    _c("pits")
    return ths


def pits_along(a0, a1, kinds, n=4):
    """As many pits of n tables as fit between a0 and a1 (5 m between them), and the angles of their tables."""
    pitch = 5.2 if any(k_.startswith("poker") for k_ in kinds) else 4.6
    span = _mC.degrees((n * pitch + 5.0) / C_PIT[1])
    k = max(1, int((a1 - a0 - 0.6) // span))
    ths = []
    for i in range(k):
        ths += table_pit(a0 + (a1 - a0) * (i + 0.5) / k, kinds, n)
    return ths


def lounge_set(th, r, name):
    """Two sofas face to face across a low table, a rug under them, collision for the sofas."""
    put(RUG, th, r, C_F + 0.004, scale=(3.4, 2.6, 1.0), app=("Red_kts_pattern", "dark_grey", "Purple")[int(abs(th) * 10) % 3],
        name=name + " rug")
    lounge(th, r, C_F, yaw_local=0.0, name=name)
    for d in (2.3, -2.3):
        c_box(th, r, C_F, C_F + 0.9, 3.5, 0.95, name + " sofa collision", ly=d)
    _c("lounges")


def view_lounge(th, r, name):
    lounge_view(th, r, C_F, name)
    c_box(th, r, C_F, C_F + 0.9, 3.5, 0.95, name + " sofa collision")
    for side in (1, -1):
        c_box(th, r, C_F, C_F + 0.9, 0.95, 3.5, name + " sofa collision", lx=side * 2.7, ly=1.8)
    _c("lounges")


def c_palm(th, r, big=False):
    palm(th, r, C_F, big=big)
    c_box(th, r, C_F, C_F + 1.1, 1.9, 1.9, "galleria casino planter collision")
    _c("palms")


def c_bench(th, r):
    """The Corpo Plaza bench facing the glass (the station's hub), with collision."""
    x, y = P(th, r)
    p.mesh(CP_BENCH["path"], (x, y, C_F), yaw=th + 90.0, app="rich", name="galleria casino bench")     # bench_polar's "in"
    p.box((x, y, C_F + 0.55), (2.0, 0.6, 1.1), yaw=th + 90.0, name="galleria casino bench collision")
    _c("benches")


def bar_tables(th, r, name):
    """A tall table with two lounge chairs."""
    put(TABLE_TALL, th, r, C_F, name=name + " table")
    for d in (1.0, -1.0):
        put(LOUNGE_CHAIR, th, r, C_F, yaw_local=0.0 if d > 0 else 180.0, ly=d * 0.95, name=name + " chair")   # (faces its -y)
    c_box(th, r, C_F, C_F + 1.1, 1.3, 1.3, name + " table collision")
    _c("bar tables")


def glass_side(a0, a1, every=6.0, lounges=False):
    """Along the glass: view lounges (or benches) facing it, palms between."""
    th = a0 + every / 2.0
    k = 0
    while th < a1 - 1.0:
        if lounges:
            view_lounge(th, C_VIEW_R, "galleria casino glass lounge")
        else:
            c_bench(th, C_RI + 1.6)
        if th + every / 2.0 < a1 - 1.0:
            c_palm(th + every / 2.0, C_RI + 2.4)
        th += every
        k += 1


def prize_car(th, r, key, name="galleria casino prize car"):
    """A supercar (the game's decoration Caliburn, Shion, Type-66) on a dark dais, turned to the aisle, two spots."""
    car, dz = PH_CARS[key]
    put(A["AR_FLOOR"], th, r, C_F + 0.12, scale=(7.6 / 6.0, 5.4 / 6.0, 2.2), app="darkgrey_ep1", anchor=(-3, -3, 0.003),
        name=name + " dais")
    c_box(th, r, C_F, C_F + 0.12, 7.6, 5.4, name + " dais collision")
    x, y = P(th, r)
    p.entity(car, (x, y, C_F + 0.12 + dz), yaw=th + 90.0 + 30.0, name=name)
    c_box(th, r, C_F + 0.12, C_F + 1.4, 2.3, 5.0, name + " collision", yaw_local=30.0)      # the car's length: its local y
    for lx in (-2.6, 2.6):
        c_light(th_at(th, r, lx), r, C_F + 6.2, 1100, 7, temp=5200, name=name + " spot")
    _c("prize cars")


def zone_slots(a0, a1, z):
    m = (a0 + a1) / 2.0
    gap = (m - 1.7, m + 1.7)                   # the prize car's dais between the outer rows (7.6 m, and 1.5 m round it)
    k = 0
    for r_ in C_SLOT_ROWS:
        th = a0 + 1.4
        while th <= a1 - 1.4 + 1e-6:
            if not (r_ > C_AISLE[1] and gap[0] < th < gap[1]):
                slot_bank(th, r_, SLOT_LOOKS[k % 4])
                k += 1
            th += C_SLOT_PITCH
    prize_car(m, (C_SLOT_ROWS[2] + C_SLOT_ROWS[3]) / 2.0, CAR_KEYS[int((m + 75.0) // 90.0) % len(CAR_KEYS)])
    th = a0 + 1.4 + C_SLOT_PITCH / 2.0
    j = 0
    while th < a1 - 1.4:
        for r_ in ((C_SLOT_ROWS[0] + C_SLOT_ROWS[1]) / 2.0, (C_SLOT_ROWS[2] + C_SLOT_ROWS[3]) / 2.0):
            if j % 2 == 0:
                c_light(th, r_, C_F + 5.2, 1200, 10, color=(VIOLET, MAGENTA, CYAN)[(j // 2) % 3], name="galleria casino slots glow")
        if j % 3 == 1 and not (gap[0] - 2.0 < th < gap[1] + 2.0):
            c_chandelier(th, (C_SLOT_ROWS[2] + C_SLOT_ROWS[3]) / 2.0, C_CHAND, lit=False)
            c_chandelier(th, (C_SLOT_ROWS[0] + C_SLOT_ROWS[1]) / 2.0, C_CHAND, lit=False)
        th += C_SLOT_PITCH
        j += 1


def zone_tables(a0, a1, z, kinds=("roulette", "blackjack", "craps", "blackjack_b"), inner=("roulette", "blackjack", "blackjack_b")):
    ths = pits_along(a0, a1, kinds)
    for j, th in enumerate(ths):            # a row by the glass too, players towards the aisle
        game_table(th, C_IN_TABLES, (inner or kinds)[(j + 2) % len(inner or kinds)], -1)
    for th in [a0 + 3.0 + 6.0 * i for i in range(int((a1 - a0) // 6.0) + 1) if a0 + 3.0 + 6.0 * i < a1 - 1.5]:
        c_bench(th, C_RI + 1.6)
    th = a0 + 2.0
    while th < a1 - 1.0:
        c_chandelier(th, C_IN_TABLES, C_CHAND, lit=True)
        th += 6.0
    z["tables"] = CNT.get("game tables", 0)


def zone_bar(a0, a1, z, champagne=False):
    m = (a0 + a1) / 2.0
    nm = "galleria casino champagne bar" if champagne else "galleria casino island bar"
    island_bar(m, C_PIT[1], C_F, a=4.6, b=1.9, lamp="yellow" if champagne else "purple", sign=False,
               light_col=GOLD if champagne else VIOLET, name=nm)
    _c("bars")
    for side in (-1, 1):                     # tall tables round the bar, lounges beyond them
        for j in range(3):
            th = m + side * (1.9 + 1.25 * j)
            for r_ in (C_PIT[0] - 0.8, C_PIT[2] + 0.8):
                bar_tables(th, r_, nm)
        lounge_set(m + side * 5.3, C_PIT[1], "galleria casino bar lounge")
    for th in (m - 1.6, m + 1.6, m - 4.4, m + 4.4):
        c_chandelier(th, C_PIT[1], C_CHAND, lit=abs(th - m) < 2.0)
    glass_side(a0, a1, every=3.0, lounges=True)
    for th in (a0 + 1.1, a0 + 3.4, a1 - 3.4, a1 - 1.1):
        c_painting(th, 5.4, 1.3, "Galleria Casino")
    z["bar"] = nm


def zone_lounge(a0, a1, z):
    m = (a0 + a1) / 2.0
    for th in (m - 4.8, m - 1.6, m + 1.6, m + 4.8):              # two rows, staggered (sofas would meet between them)
        lounge_set(th, 284.4, "galleria casino lounge")
    for th in (m - 3.2, m + 3.2):
        lounge_set(th, 289.4, "galleria casino lounge")
    put(PIANO, m, 289.4, C_F, yaw_local=180.0, name="galleria casino piano")
    c_box(m, 289.4, C_F, C_F + 1.1, 2.1, 2.5, "galleria casino piano collision")
    put(RUG, m, 289.4, C_F + 0.004, scale=(1.8, 1.8, 1.0), app="Purple", name="galleria casino piano rug")
    c_light(m, 289.4, C_F + 4.5, 700, 6.0, temp=2600, name="galleria casino piano light")
    for th in (m - 4.8, m - 1.6, m + 1.6, m + 4.8):
        c_chandelier(th, 286.9, C_CHAND, lit=True)
    glass_side(a0, a1, every=3.0, lounges=True)
    for th in (a0 + 0.9, a0 + 3.4, a1 - 3.4, a1 - 0.9):
        c_painting(th, 5.4, 1.3, "Galleria Casino")
    z["lounges"] = CNT.get("lounges", 0)


VIP_GLASS_H = C_LIGHTBAR_H - 0.2           # r22: the VIP rooms' glass, up to the light bars (the ducts run above)
VIP_CLOUD_CEIL = C_F + 7.7                  # r22: their cloud roof hangs from here (the ducts and diffusers above it)
VIP_DOORWAYS = []                           # r22: their doorways, given doors by build22 (D709..D711, the palace's)
VIP_ROOMS = []                              # r22: the rooms (glass, opening, clouds) for the sectors and the checks


def zone_salon(a0, a1, z, title, kinds, piano=False):
    """Glass round the outer band (from the aisle's edge to the pilasters' faces, a 5 m way in off the aisle),
    inside: a row of tables, sofas by the wall, a piano, rugs.
    r22 (the owner, 2026-11-17: "make vip areas in the casinos with the clouds as the roof"): the Platinum Room, High
    Limit and the Private Salon are VIP rooms -- their glass 6.4 m high (r20: 3 m), a glass door in the way in (VIP
    only: build22), and Clouds' balloon clouds for a roof (cloud_roof) where r20 hung chandeliers."""
    m = (a0 + a1) / 2.0
    gap = _mC.degrees(2.5 / C_SALON_R)
    g0, g1 = a0 + 0.1, a1 - 0.1              # the end glass meets the pilasters on the zone's ends (their faces)
    c_glass_run(g0, m - gap, C_SALON_R, VIP_GLASS_H, True, "galleria casino salon glass")
    c_glass_run(m + gap, g1, C_SALON_R, VIP_GLASS_H, True, "galleria casino salon glass")
    c_glass_radial(g0, C_SALON_R, C_RO - 1.04, VIP_GLASS_H, +1, "galleria casino salon glass")      # to the pilaster's face
    c_glass_radial(g1, C_SALON_R, C_RO - 1.04, VIP_GLASS_H, -1, "galleria casino salon glass")
    _o = outw(m)
    VIP_DOORWAYS.append({"src": "vip", "name": title.lower() + " door", "pa": P(m - gap, C_SALON_R), "pb": P(m + gap, C_SALON_R),
                         "z0": C_F, "h": VIP_GLASS_H, "face": (-_o[0], -_o[1]), "ids": [], "room": title})
    n = max(3, int((g1 - g0) / 2.6))
    ths = [g0 + (g1 - g0) * (j + 0.5) / n for j in range(n)]
    for j, th in enumerate(ths):
        game_table(th, 285.2, kinds[j % len(kinds)], +1)
        put(RUG, th, 285.2, C_F + 0.004, scale=(2.4, 2.0, 1.0), app="Red_kts_pattern", name="galleria casino salon rug")
    for th in ths[:-1]:
        th_l = th + (ths[1] - ths[0]) / 2.0
        if piano and abs(th_l - m) < (ths[1] - ths[0]) * 0.6:
            put(PIANO, th_l, 290.0, C_F, yaw_local=180.0, name="galleria casino piano")
            c_box(th_l, 290.0, C_F, C_F + 1.1, 2.1, 2.5, "galleria casino piano collision")
            put(RUG, th_l, 290.0, C_F + 0.004, scale=(1.6, 1.6, 1.0), app="Purple", name="galleria casino piano rug")
        else:
            lounge_set(th_l, 289.8, "galleria casino salon lounge")
    # the cloud roof (r22): inside the glass (its inner face 0.45 m in) and clear of the duct along the outer wall
    _rv = _rndC.Random(int(round(a0 * 10.0)) + 2201)
    _cl, _tri = cloud_roof(g0 + 0.12, g1 - 0.12, C_SALON_R + 0.5, C_RO - 1.04 - 0.1, VIP_CLOUD_CEIL, _rv,
                           "galleria casino vip cloud")      # inside the glass (0.45 m thick) and the pilasters' faces
    _c("vip clouds", len(_cl))
    _lk = 0
    th = g0 + 1.2
    while th < g1 - 1.0:
        for r_ in (284.0, 289.0):
            c_light(th, r_, C_F + 5.6, 900, 8, color=(GOLD, ROSE, CLOUD_LILAC)[_lk % 3], name="galleria casino vip cloud light")
            _lk += 1
        th += _mC.degrees(6.0 / 286.5)
    c_light(m, 287.4, C_F + 3.4, 800, 9, color=GOLD, name="galleria casino salon glow")
    glass_side(a0, a1, every=4.5, lounges=True)
    for th in (g0 + 1.0, g1 - 1.0):
        c_painting(th, 5.4, 1.3, "Galleria Casino")
    z["salon"] = {"glass": [round(g0, 3), round(g1, 3), round(C_SALON_R, 3)], "opening": [round(m - gap, 3), round(m + gap, 3)],
                  "tables": n, "glass_h": VIP_GLASS_H, "clouds": len(_cl), "cloud_triangles": _tri, "cloud_lights": _lk}
    VIP_ROOMS.append({"title": title, "kind": z["kind"], "a0": a0, "a1": a1, "glass": [g0, g1, C_SALON_R, C_RO - 1.04],
                      "opening": [m - gap, m + gap], "m": m, "clouds": len(_cl), "cloud_triangles": _tri})


def zone_sports(a0, a1, z):
    m = (a0 + a1) / 2.0
    for d, w, h, zb in ((-3.0, 7.2, 4.05, 1.9), (0.0, 9.6, 5.4, 1.4), (3.0, 7.2, 4.05, 1.9)):     # three video walls
        th = m + d
        put(SCREEN, th, C_RO * _mC.cos(_mC.radians(0.75)) - 0.12, C_F + zb, scale=(w / 1.5, 1, h), anchor=(-0.75, 0.05, 0),
            name="galleria casino sportsbook screen")
        WALL_SKIP.append((th - _mC.degrees(w / 2.0 / C_RO) - 0.5, th + _mC.degrees(w / 2.0 / C_RO) + 0.5))
        c_light(th, 288.0, C_F + 5.6, 900, 9, color=CYAN, name="galleria casino sportsbook glow")
    for row, r_ in enumerate((282.6, 284.8, 287.0)):         # seats facing the screens
        n_ = 10 + 2 * row
        for j in range(n_):
            th = m + (j - (n_ - 1) / 2.0) * _mC.degrees(1.45 / r_)
            put(LOUNGE_CHAIR, th, r_, C_F, yaw_local=0.0, name="galleria casino sportsbook chair")     # facing the screens
        c_box(m, r_, C_F, C_F + 0.9, n_ * 1.45, 0.9, "galleria casino sportsbook seats collision")
    for k in range(4):                                         # a bar by the glass, 2-degree chords
        s0, s1 = m - 4.0 + 2.0 * k, m - 2.0 + 2.0 * k
        bar_run(s0, s1, 271.6, C_F, app="default", name="galleria casino sportsbook bar")     # (with its collision)
    for j in range(12):
        put(BAR_STOOL, m - 3.6 + j * (7.2 / 11.0), 270.4, C_F, app="Black", name="galleria casino sportsbook stool")
    for th in (a0 + 1.5, a0 + 4.5, a1 - 4.5, a1 - 1.5):
        bar_tables(th, 284.8, "galleria casino sportsbook")
    for th in (a0 + 1.6, a1 - 1.6):
        c_chandelier(th, 286.6, C_CHAND, lit=True)
    glass_side(a0, m - 5.0, every=4.0)
    glass_side(m + 5.0, a1, every=4.0)
    z["screens"] = 3


def zone_cashier(a0, a1, z):
    m = (a0 + a1) / 2.0
    c0, c1 = m - 4.0, m + 4.0
    r_c = C_RO - 2.6
    for k in range(4):                    # the cage: the counter in 2-degree chords, glass on its top, lockers behind
        s0, s1 = c0 + 2.0 * k, c0 + 2.0 * (k + 1)
        o = outw((s0 + s1) / 2.0)
        bar_line(P(s0, r_c), P(s1, r_c), C_F, (-o[0], -o[1]), name="galleria casino cashier counter")
        chord_wall(P(s0, r_c), P(s1, r_c), C_F + 1.1, [(GLASS, 2.1)], (-o[0], -o[1]), name="galleria casino cashier glass")
        c_chord_box(s0, s1, r_c, 0.22, 0.95, C_F, C_F + 1.1, "galleria casino cashier counter collision")
    for j in range(8):
        put(LOCKER, c0 + (c1 - c0) * (j + 0.5) / 8.0, C_RO - 0.45, C_F, yaw_local=0.0, name="galleria casino cashier locker")
    for j in range(4):
        c_light(c0 + (c1 - c0) * (j + 0.5) / 4.0, r_c, C_F + 3.0, 700, 6, color=GOLD, name="galleria casino cashier glow")
    WALL_SKIP.append((c0 - 0.3, c1 + 0.3))
    NO_LOW_GRILLE.append((c0 - 0.3, c1 + 0.3))
    for th in (a0 + 1.4, a1 - 1.4):
        lounge_set(th, 286.6, "galleria casino cashier lounge")
    for th in (m - 4.5, m + 4.5):
        c_chandelier(th, 285.0, C_CHAND, lit=True)
    glass_side(a0, a1, every=3.5, lounges=True)
    z["cage"] = [round(c0, 3), round(c1, 3)]


def zone_foyer(a0, a1, z):
    m = (a0 + a1) / 2.0
    door_side = a0 if a0 == C_A0 else a1
    inward = 1.0 if door_side == C_A0 else -1.0
    # the station's own hologram on a projector, a sculpture, palms either side of the doorway, a concierge desk,
    # sofas, two big chandeliers
    hx, hy = P(m, 286.6)
    p.mesh(HOLO_BASE20, (hx, hy, C_F), yaw=0.0, app="blue_emiter", name="galleria casino hologram projector")
    p.entity(HOLO20, (hx, hy, C_F + 0.217), yaw=0.0, name="galleria casino hologram")
    p.light((hx, hy, C_F + 1.2), 300, 3.5, color=(0.45, 0.8, 1.0), name="galleria casino hologram glow")
    p.box((hx, hy, C_F + 0.11), (0.62, 0.76, 0.22), name="galleria casino hologram projector collision")
    sx, sy = P(m, 270.4)
    sculpture(sx, sy, C_F, "arasaka", m + 90.0, "Galleria Casino")
    for r_ in (272.3, 283.7):
        c_palm(door_side + inward * 1.0, r_, big=True)
    dk = m + inward * 2.2                    # the concierge desk, its customers' side to the aisle
    o = outw(dk)
    d_ = _mC.degrees(1.5 / 290.4)
    bar_line(P(dk - d_, 290.4), P(dk + d_, 290.4), C_F, (-o[0], -o[1]), name="galleria casino concierge desk")
    c_chord_box(dk - d_, dk + d_, 290.4, 0.22, 0.95, C_F, C_F + 1.1, "galleria casino concierge desk collision")
    c_light(dk, 289.6, C_F + 3.2, 600, 5, temp=3000, name="galleria casino concierge light")
    lounge_set(m - inward * 1.4, 286.4, "galleria casino foyer lounge")      # between the hologram and the doorway's palms
    for th in (m - 1.6, m + 1.6):
        c_chandelier(th, 278.0, 0.55, lit=True)
    z["hologram"] = [round(hx, 3), round(hy, 3)]


ZONE_FN = {"slots": zone_slots, "tables": zone_tables, "bar": zone_bar, "lounge": zone_lounge, "sports": zone_sports,
           "cashier": zone_cashier, "foyer": zone_foyer,
           "champagne": lambda a0, a1, z: zone_bar(a0, a1, z, champagne=True),
           "poker": lambda a0, a1, z: zone_tables(a0, a1, z, kinds=("poker_rich", "poker")),
           "baccarat": lambda a0, a1, z: zone_tables(a0, a1, z, kinds=("blackjack_b", "poker_rich"), inner=("blackjack_b",)),
           "vip": lambda a0, a1, z: zone_salon(a0, a1, z, "PLATINUM ROOM", ("poker_rich", "roulette"), piano=True),
           "highlimit": lambda a0, a1, z: zone_salon(a0, a1, z, "HIGH LIMIT", ("roulette", "blackjack", "craps")),
           "salon": lambda a0, a1, z: zone_salon(a0, a1, z, "PRIVATE SALON", ("poker_rich",), piano=True)}
_SIGN_SCALE = {"foyer": 3.6, "slots": 4.4}
for _a0, _a1, _kind, _title in CZONES:
    p.folder("CP Galleria Casino - %s" % _title.title(), "#E3C16F")
    _z = {"a0": _a0, "a1": _a1, "kind": _kind, "title": _title}
    _cnt0 = dict(CNT)
    _sc = _SIGN_SCALE.get(_kind, 3.2 if len(_title) <= 12 else 2.8)
    _zs = C_SIGN_Z if _kind != "sports" else 6.95
    if _kind == "sports":
        _sc = 2.4
    _span = sign_skip(_title, (_a0 + _a1) / 2.0, _sc, r=C_RO - 0.5, pad=0.6)
    SIGN_SPANS.append(_span)
    ZONE_FN[_kind](_a0, _a1, _z)
    WALL_SKIP.append(c_sign(_title, (_a0 + _a1) / 2.0, C_F + _zs, _sc, app=GLOW if _kind != "vip" else "neon_yellow"))
    _z["furniture"] = {k_: v_ - _cnt0.get(k_, 0) for k_, v_ in CNT.items() if v_ != _cnt0.get(k_, 0)}
    CAS20["zones"].append(_z)

# ============================================================================================== 3. the aisle
# chandeliers over the red aisle every 3 deg (on the segment lines, every other one lit), a warm downlight between
# the lit ones, a light strip either side of the carpet, glowing pylons on its edges between the chandeliers
p.folder("CP Galleria Casino - aisle", "#B33A3A")
_zone_of = lambda th: next(z_ for z_ in CZONES if z_[0] <= th <= z_[1])
_th, _k = C_A0 + 3.0, 0
while _th < C_A1 - 2.0:
    if _zone_of(_th)[2] != "foyer":
        c_chandelier(_th, (C_AISLE[0] + C_AISLE[1]) / 2.0, C_CHAND, lit=(_k % 2 == 0))
        if _k % 2 == 1:
            c_light(_th, (C_AISLE[0] + C_AISLE[1]) / 2.0, C_F + 5.0, 1000, 11, temp=2800, name="galleria casino aisle light")
    _k += 1
    _th += 3.0
_door_gap = [(C_A0 - 0.1, C_A0 + 1.6), (C_A1 - 1.6, C_A1 + 0.1)]
_n0 = len(p.added)
for _r in (C_AISLE[0] + 0.12, C_AISLE[1] - 0.12):
    strip_arc(C_F, C_A0, C_A1, _r, every=3.0, skip=_door_gap, name="galleria casino aisle light strip")
_c("aisle light strips", len(p.added) - _n0)
_SALONS = [(z_[0] - 0.5, z_[1] + 0.5) for z_ in CZONES if z_[2] in ("vip", "highlimit", "salon")]
_th = C_A0 + 4.5
while _th < C_A1 - 4.0:
    _zk = _zone_of(_th)[2]
    if _zk not in ("foyer",):
        # (ARA_GLOW: x -3..0, y -0.4..0.2 -- at 0.1 x 0.5: 0.3 x 0.3 m, 3 m tall; its +y face, the anchor's, to the aisle)
        for _rf, _yl, _sg in ((C_AISLE[0] - 0.3, 180.0, -1.0), (C_AISLE[1] + 0.3, 0.0, 1.0)):
            if _sg > 0 and any(lo <= _th <= hi for lo, hi in _SALONS):
                continue                          # the salons' glass stands there
            put(ARA_GLOW, _th, _rf, C_F, yaw_local=_yl, scale=(0.1, 0.5, 3.0 / 8.0), anchor=(-1.5, 0.2, 0.0), app="emissive",
                name="galleria casino light pylon")
            c_box(_th, _rf + _sg * 0.15, C_F, C_F + 3.0, 0.4, 0.4, "galleria casino light pylon collision")
            _c("light pylons")
    _th += 3.0

# ============================================================================================== 4. the outer wall
# pilasters on the segment lines (none in front of a sign, a screen or the cage), a light bar in every bay's middle,
# the palace's supply mains (build20_vents G1: the ventilation_shaft_02 duct, black, its top 3 cm under the ceiling,
# its back 4 cm off the wall, both ends 3 cm into the pilasters -- or into the end walls -- a tee in each ~11 m with a
# fan grille facing the hall), a supply grille 3 m up at both quarter points of each bay and a return grille 22 cm up
# under it (none where something stands against the wall)
p.folder("CP Galleria Casino - walls and ventilation", "#7FA7C9")
_skip_w = sorted(WALL_SKIP)
pilasters(C_F, C_A0, C_A1, C_PIL_H, skip=_skip_w, name="galleria casino pilaster", light_every=3, temp=2700, r_out=C_RO)
_n0 = len(p.added)
neon_arc(C_F, C_LIGHTBAR_H, C_A0, C_A1, C_RO, skip=_skip_w, light_every=4, colors=(GOLD, VIOLET), name="galleria casino light bar")
CAS20["light_bars"] = len(p.added) - _n0
_pils = [C_A0 + DT * j for j in range(1, int(round((C_A1 - C_A0) / DT)))]
_pils = [t_ for t_ in _pils if not any(lo <= t_ <= hi for lo, hi in _skip_w)]
CAS20["pilasters"] = len(_pils)
_rf = C_RO * _mC.cos(_mC.radians(DT / 2.0))          # the wall's face in a bay's middle (its modules are 1.5 deg chords)
_rc = _rf - DUCT_GAP_WALL - DUCT_HALF
_ztop = C_F + C_H - DUCT_GAP_TOP
_zc = _ztop - DUCT_HALF
assert _zc - DUCT_HALF > C_F + C_LIGHTBAR_H + 0.3
_ends = [(C_A0, 0.0)] + [(t_, 1.002) for t_ in _pils] + [(C_A1, 0.0)]    # (angle, half width along the wall)
_ducts, _duct_skip = [], []
for (_t0, _w0), (_t1, _w1) in zip(_ends, _ends[1:]):
    _ths = _t0 + _mC.degrees((_w0 - DUCT_EMBED) / _rc)
    _the = _t1 - _mC.degrees((_w1 - DUCT_EMBED) / _rc)
    _L = _mC.radians(_the - _ths) * _rc
    _mix = _duct_mix(_L)
    if _mix is None:
        _duct_skip.append([round(_t0, 3), round(_t1, 3), round(_L, 3)])
        continue
    _seq, _s = _mix
    _pos, _n0, _outs = 0.0, len(p.added), []
    for _pc in _seq:
        _path, _len = DUCT_PIECES[_pc]
        _mid = _ths + _mC.degrees((_pos + _len * _s / 2.0) / _rc)
        _x, _y = P(_mid, _rc)
        if _pc == "g":
            p.mesh(_path, (_x, _y, _zc), yaw=_mid + 180.0, scale=(1.0, _s, 1.0), app="black", name="galleria casino duct outlet")
            _gx, _gy = P(_mid, _rc - DUCT_TEE_OUT)
            p.mesh(DUCT_FAN, (_gx, _gy, _zc), yaw=_mid + 90.0, app="black", name="galleria casino duct grille")
            _outs.append([round(_gx, 3), round(_gy, 3), round(_zc, 3)])
        else:
            p.mesh(_path, (_x, _y, _zc), yaw=_mid, scale=(1.0, _s, 1.0), app="black", name="galleria casino duct")
        _pos += _len * _s
    _ducts.append({"th": [round(_t0, 3), round(_t1, 3)], "ends": [round(_ths, 4), round(_the, 4)], "length": round(_L, 3),
                   "pieces": len(p.added) - _n0, "outlets": _outs, "scale": round(_s, 4)})
CAS20["ducts"] = {"r": round(_rc, 3), "z": round(_zc, 3), "top": round(_ztop, 3), "wall": round(_rf, 3), "bays": _ducts,
                  "skipped": _duct_skip}
_gr = {"supply": 0, "return": 0}
_grilles = []
for _j in range(int(round((C_A1 - C_A0) / DT))):
    _t0 = C_A0 + DT * _j
    _a, _b = P(_t0, C_RO), P(_t0 + DT, C_RO)
    _o = outw(_t0 + DT / 2.0)
    _nx, _ny = -_o[0], -_o[1]                                   # the wall's face normal, into the hall
    _yaw = _mC.degrees(_mC.atan2(_ny, _nx)) - 90.0              # the grille's local +Y (its face) along it
    _cs, _sn = _mC.cos(_mC.radians(_yaw)), _mC.sin(_mC.radians(_yaw))
    for _q in (0.25, 0.75):
        _th = _t0 + DT * _q
        if any(lo - 0.3 <= _th <= hi + 0.3 for lo, hi in _skip_w) or _j == 0 and _q == 0.25 or \
                _j == int(round((C_A1 - C_A0) / DT)) - 1 and _q == 0.75:
            continue                                            # a sign, a screen, the cage; the doorways' corners
        _fx, _fy = _a[0] + (_b[0] - _a[0]) * _q, _a[1] + (_b[1] - _a[1]) * _q
        for _w, _h, _z, _nm in ((GR_HIGH[0], GR_HIGH[1], GR_HIGH[2], "galleria casino supply grille"),
                                (GR_LOW[0], GR_LOW[1], GR_LOW[2], "galleria casino return grille")):
            if _nm == "galleria casino return grille" and any(lo <= _th <= hi for lo, hi in NO_LOW_GRILLE):
                continue
            _vx = _fx + _nx * 0.055 + (_w / 2.0) * _cs
            _vy = _fy + _ny * 0.055 + (_w / 2.0) * _sn
            p.mesh(VENT["path"], (_vx, _vy, C_F + _z), yaw=_yaw, scale=(_w, 1.0, _h), name=_nm)
            _gr["supply" if "supply" in _nm else "return"] += 1
            _grilles.append([round(_th, 4), "supply" if "supply" in _nm else "return", round(C_F + _z, 3)])
CAS20["grilles"] = dict(_gr, at=_grilles)


# ceiling slot diffusers in the middle of every other segment, over the inner band (the wide stretches) and over
# the outer band by the wall, black on the dark ceiling, flush with its tiles (shell() lays alternate segments' tiles
# 6 mm apart), clear of the chandeliers
def c_ceil_surf(th):
    assert C_A0 <= th < C_A1, th
    return C_F + C_H + 0.006 * (int(_mC.floor((th - C_A0) / DT)) % 2)


_df = []
for _r in (C_RI + 4.8, C_RO - 3.4):
    _th = C_A0 + DT / 2.0 + DT
    while _th < C_A1 - DT:
        _x, _y = P(_th, _r)
        if not any(_mC.hypot(_x - P(ct, cr)[0], _y - P(ct, cr)[1]) < crad + 1.0 for ct, cr, crad in CHAND_SPOTS):
            _t, _o = tang(_th), outw(_th)
            _qx, _qy = _x + _t[0] * 1.0 - _o[0] * 0.5, _y + _t[1] * 1.0 - _o[1] * 0.5     # the corner pivot (x -2..0, y -1..0)
            _sf = c_ceil_surf(_th)
            p.mesh(DIFF_LIN, (_qx, _qy, _sf - 0.082), yaw=_th + 90.0, app="black", name="galleria casino slot diffuser")
            _df.append([round(_th, 4), round(_r, 3), round(_sf, 4)])
        _th += 2.0 * DT
CAS20["diffusers"] = _df

# ============================================================================================== 5. the bars stocked
# build9's dressing for the casino's two island bars: bottles on the back-bar's shelves (one or two a bay, champagne
# in the champagne bar), tumblers on the top shelves, glasses and a bottle on the counters
_SH = {"galleria casino island bar shelves", "galleria casino champagne bar shelves"}
_CO = {"galleria casino island bar counter", "galleria casino champagne bar counter"}
_shelves = sorted((k for k, o in p.added.items() if o.get("Name") in _SH and o["Mesh"]["Path"] == CAB_TOP["path"]),
                  key=lambda k: tuple(round(v, 2) for v in frame_of(k)[0]))
_counters = sorted((k for k, o in p.added.items() if o.get("Name") in _CO and o["Mesh"]["Path"] == COUNTER_PATH),
                   key=lambda k: tuple(round(v, 2) for v in frame_of(k)[0]))
_CHAMP = [b_ for b_ in BOTTLES if "champagne" in b_[0]]
_nb = _ng = 0
for _u, _oid in enumerate(_shelves):
    _fr = frame_of(_oid)
    _rnd = _rndC.Random(5100 + _u)
    _bn = p.added[_oid]["Name"].replace(" shelves", "")
    _pool = _CHAMP * 3 + BOTTLES if "champagne" in _bn else BOTTLES
    for _i, _bx in enumerate(BAY_X):
        for _lv_i, _lv in enumerate(LEVELS_ODD if _i % 2 == 0 else LEVELS_EVEN):
            _nstock = 2 if (_i + _lv_i + _u) % 3 else 1
            _picks = [_pool[_rnd.randrange(len(_pool))] for _ in range(_nstock)]
            if _nstock == 2 and _picks[0][2] + _picks[1][2] > 0.27:
                _picks = _picks[:1]
            _xs = [_bx] if len(_picks) == 1 else [_bx - 0.075, _bx + 0.075]
            for (_path, _looks, _w), _x in zip(_picks, _xs):
                small(_path, at_local(_fr, _x, SHELF_Y, _lv + 0.003), _fr[1] + _rnd.uniform(-25.0, 25.0),
                      _looks[_rnd.randrange(len(_looks))], _bn + " bottle")
                _nb += 1
        if _i % 2 == 1:
            for _x in (_bx - 0.09, _bx, _bx + 0.09):
                small(TUMBLER[0], at_local(_fr, _x, SHELF_Y, TUMBLER_LEVEL + 0.003), _fr[1] + _rnd.uniform(0.0, 90.0),
                      TUMBLER[1][_rnd.randrange(len(TUMBLER[1]))], _bn + " glass")
                _ng += 1
for _ci, _oid in enumerate(_counters):
    _fr = frame_of(_oid)
    _rnd = _rndC.Random(7900 + _ci)
    _bn = p.added[_oid]["Name"].replace(" counter", "")
    for _ly in (0.45 + _rnd.uniform(-0.1, 0.1), 1.5 + _rnd.uniform(-0.1, 0.1)):
        _path, _looks = GLASSES[2] if "champagne" in _bn else GLASSES[_rnd.randrange(len(GLASSES))]
        small(_path, at_local(_fr, 0.36 + _rnd.uniform(-0.04, 0.04), _ly, 1.1 + 0.002), _rnd.uniform(0.0, 360.0),
              _looks[_rnd.randrange(len(_looks))], _bn + " glass")
        _ng += 1
    if _ci % 3 == 1:
        _path, _looks, _w = COUNTER_BOTTLES[_rnd.randrange(len(COUNTER_BOTTLES))]
        small(_path, at_local(_fr, 0.06, 1.0, 1.1 + 0.002), _rnd.uniform(0.0, 360.0), _looks[0], _bn + " bottle")
        _nb += 1
CAS20["bars"] = {"shelf_units": len(_shelves), "counters": len(_counters), "bottles": _nb, "glasses": _ng}

# ============================================================================================== done: the palace is p again
CAS20["counts"] = dict(sorted(CNT.items()))
CAS20["wall_skip"] = [[round(a_, 3), round(b_, 3)] for a_, b_ in _skip_w]
CAS20["no_low_grille"] = [[round(a_, 3), round(b_, 3)] for a_, b_ in NO_LOW_GRILLE]
CAS20["paintings"] = PAINT_SPOTS
CAS20["chandeliers"] = [[round(a_, 4), round(b_, 3), round(c_, 3)] for a_, b_, c_ in CHAND_SPOTS]
CAS20["doorways"] = DOORWAYS[_REC0["DOORWAYS"]:]
CAS20["art"] = ART[_REC0["ART"]:]
del DOORWAYS[_REC0["DOORWAYS"]:]
del ART[_REC0["ART"]:]
CAS20["objects"] = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions),
                    "lights": p.count["lights"]}
CASINO_P = p
p = _MAIN_P
_logC("casino: %d zones round the D2 rim (%.0f..%.0f deg, r %.0f..%.0f, %.1f m high); %d slot machines in %d banks, %d game "
       "tables, %d bars (%d bottles, %d glasses), %d lounges, %d benches, %d palms, %d paintings, %d chandeliers; %d pilasters, "
       "%d light bars, ducts in %d bays (%d pieces, %d outlets), %d supply + %d return grilles, %d slot diffusers; the project: "
       "%d meshes, %d lights, %d collisions -> %s" % (
           len(CZONES), C_A0, C_A1, C_RI_WIDE, C_RO, C_H, CNT.get("slot machines", 0), CNT.get("slot banks", 0),
           CNT.get("game tables", 0), CNT.get("bars", 0), _nb, _ng, CNT.get("lounges", 0), CNT.get("benches", 0),
           CNT.get("palms", 0), CNT.get("paintings", 0), CNT.get("chandeliers", 0), len(_pils), CAS20["light_bars"],
           len(_ducts), sum(d_["pieces"] for d_ in _ducts), sum(len(d_["outlets"]) for d_ in _ducts), _gr["supply"],
           _gr["return"], len(_df), len(CASINO_P.added), CASINO_P.count["lights"], len(CASINO_P.collisions),
           os.path.basename(_casino_path)))
