# build5 new areas (exec'd inside build5.py after build5_extra.py), all in the design frame (the station as
# imported at x -15000 y -5000; build5_shift.py moves everything out into space at the end):
#   L6 Terrarium (ring L -30..-3)      U5 Staff area (ring U -30..-12)      T2 Head Admin Dome (glass, over the Sky Deck)
#   Sky Port: shuttle docked south of the Sky Deck, glass gangway T3, passenger cabin SH inside the shuttle
#   cinema entrance sign, sky garden roof, TV poles in every sector, sector plates, and the sector table
#   (sectors.json) that the server/client sector map and SECTORS.md are generated from.
import json as _json

OFFICE = B + "decoration\\furniture\\office\\"
JUNGLE = B + "vegetation\\jungle\\"
JWALK = B + "architecture\\city_center\\arasaka_tower\\interior\\jungle\\"
DESK_C = {"path": OFFICE + "neomilitarism_office_desk\\neomilitarism_office_desk_c.mesh", "min": (-1.356, -0.788, 0), "max": (1.35, 0.788, 0.81)}
DESK_E = {"path": OFFICE + "neomilitarism_office_desk\\neomilitarism_office_desk_e.mesh", "min": (-1.301, -0.551, 0), "max": (1.301, 0.559, 0.8)}
MEET_TABLE = {"path": OFFICE + "arasaka_office_table\\arasaka_office_table.mesh", "min": (-2.003, -0.751, 0), "max": (2.003, 0.751, 0.802)}
CHAIR_ARA = {"path": OFFICE + "arasaka_office_chair\\arasaka_office_chair_a.mesh", "min": (-0.245, -0.253, 0), "max": (0.245, 0.241, 0.95)}
CHAIR_CORPO = {"path": OFFICE + "corpo_office_chair\\corpo_office_chair_a.mesh", "min": (-0.456, -0.57, 0), "max": (0.456, 0.427, 1.195)}
CHAIR_RICH = {"path": OFFICE + "rich_office_chair\\rich_office_chair_a.mesh", "min": (-0.359, -0.389, 0), "max": (0.38, 0.389, 1.216)}
SF1_SEAT = {"path": "ep1\\environment\\decoration\\unique\\space_force_1_interior\\av_space_force_1_interior_seat_a.mesh",
            "min": (-0.488, -0.71, 0.0), "max": (0.488, 0.936, 1.507)}
CUPBOARD = {"path": OFFICE + "arasaka_office_cupboard\\arasaka_office_cupboard_a_left_a.mesh", "min": (0, 0, 0), "max": (1.003, 0.502, 1.104)}
LOBBY_DESK = {"path": B + "decoration\\furniture\\lobby\\arasaka_lobby_desk\\arasaka_lobby_desk_a.mesh", "min": (-1.844, -1.007, 0), "max": (1.739, 0.914, 0.8)}
CONSOLE = {"path": B + "decoration\\furniture\\lab\\arasaka_control_panel\\arasaka_control_panel_a.mesh", "min": (-4.501, 0, 0), "max": (0.003, 1.05, 1.336)}
RUG = {"path": B + "decoration\\textiles\\carpet\\neokitsch_carpet\\neokitsch_carpet_a.mesh", "min": (-1, -1, 0), "max": (1, 1, 0.013)}
LOCKER = {"path": B + "decoration\\furniture\\bathroom\\onsen_locker\\onsen_locker_a.mesh", "min": (-0.6, -0.19, 0), "max": (0.601, 0.233, 1.8)}
MONITOR = {"path": E + "decoration\\electronics\\devices\\old_computer_monitor\\old_monitor_thin_16_9.mesh", "min": (-0.365, -0.034, -0.208), "max": (0.365, 0.207, 0.22)}
RAMON_BIG = {"path": JUNGLE + "ramon\\ramon_big.mesh", "min": (-13.571, -12.023, -1.088), "max": (12.022, 10.842, 32.028)}
RAMON_LOW = {"path": JUNGLE + "ramon\\ramon_low.mesh", "min": (-4.445, -3.703, -0.073), "max": (3.781, 5.393, 13.702)}
XATE_BIG = {"path": JUNGLE + "xate\\xate_big.mesh", "min": (-2.014, -1.869, 0), "max": (2.064, 2.23, 6.569)}
XATE_BIG_V = {"path": JUNGLE + "xate\\xate_big_v.mesh", "min": (-2.785, -1.868, 0), "max": (2.298, 2.121, 8.937)}
XATE_MED = [{"path": JUNGLE + "xate\\xate_med_a.mesh"}, {"path": JUNGLE + "xate\\xate_med_b.mesh"}]
XATE_LOW = [{"path": JUNGLE + "xate\\xate_low_a.mesh"}, {"path": JUNGLE + "xate\\xate_low_b.mesh"}]
FERN = [{"path": JUNGLE + "fern_grass\\fern_grass_a.mesh"}, {"path": JUNGLE + "fern_grass\\fern_grass_b.mesh"}]
MORUS = [{"path": JUNGLE + "morus\\morus_a.mesh"}, {"path": JUNGLE + "morus\\morus_b.mesh"}]
CLIMBER = [{"path": JUNGLE + "climber\\climber_a.mesh"}, {"path": JUNGLE + "climber\\climber_b.mesh"}]
JW_FLOOR = {"path": JWALK + "arasaka_tower_jungle_walkway_floor_a_l600.mesh", "min": (-6, -6, -0.1), "max": (0, 0, 0.005)}
JW_LAMP = {"path": JWALK + "arasaka_tower_jungle_walkway_lamp_a.mesh", "min": (-0.796, -0.002, 0), "max": (0.796, 0.1, 0.063)}
SHUTTLE = B + "architecture\\common\\int\\int_shuttle_a\\int_shuttle_a_"
GREEN, WARM_SUN = (0.45, 1.0, 0.55), 5200


def rng(seed):
    """A tiny deterministic generator, so every build places the plants the same way."""
    state = [seed & 0xFFFFFFFF]

    def nxt():
        state[0] = (1103515245 * state[0] + 12345) & 0x7FFFFFFF
        return state[0] / 0x7FFFFFFF
    return nxt


SECTORS = []   # design-frame sector table, first match wins (written to sectors.json)


def sector(sid, name, kind, **geo):
    SECTORS.append(dict({"id": sid, "name": name, "kind": kind}, **geo))


# ================================================================== L6 Terrarium (Arasaka Tower style rainforest)
# r6: an Arasaka Tower water garden -- a lagoon along the glass that the jungle walk crosses on a raised boardwalk,
# a second pond under a second bridge, a waterfall falling from the ceiling into a rock pool by the outer wall, a
# viewing deck over the lagoon. The floor is a grid of 1.5-degree segments x TROWS bands; water cells have no
# garden floor, a sunken basin (dirty pool bed, the Arasaka estate water sheet) and walls only where land meets water.
p.folder("CP L6 Terrarium", "#3FA34D")
TA0, TA1 = -30.0, -3.0
TROWS = [412.0, 416.5, 421.5, 427.5, 432.5, 437.0]   # glass strip | inner garden | walk | outer garden | wall strip
WALK_R = 424.5
JW_BRIDGE = {"path": JWALK + "arasaka_tower_jungle_walkway_floor_a_l300_bottom_a.mesh", "min": (-3.0, -6.105, -0.604),
             "max": (0.0, 0.105, 0.008)}
WATERFALL = {"path": E + "architecture\\pacifica\\combat_zone\\boulevard_av\\combat_tower\\int_combat_tower_waterfall.mesh",
             "min": (-7.109, -10.822, -105.109), "max": (7.109, 10.822, 0.0)}
ROCK_S = [{"path": B + "terrain\\generic_rocks\\rocks_small_%s.mesh" % c} for c in "abc"]
ROCK_M = {"path": B + "terrain\\generic_rocks\\rocks_medium_a.mesh"}
POND_DEPTH, WATER_DROP = 0.55, 0.1          # basin rim = garden floor FL; water 0.1 below it
BRIDGE_Z = FL + 0.25
TEAL = (0.3, 0.95, 0.85)


def _cells(k0, k1, i0, i1):
    return {(k, i) for k in range(k0, k1 + 1) for i in range(i0, i1 + 1)}


POND_CELLS = (_cells(2, 3, 0, 3) | _cells(4, 8, 0, 1)        # the lagoon: under the first bridge, then along the glass
              | _cells(11, 13, 1, 3) | _cells(14, 15, 3, 4))  # the east pond under the second bridge + the waterfall pool
PLATFORM_K = 6                                              # the viewing deck over the lagoon (-21.0 .. -19.5)


def cell_of(th, r):
    k = int(math.floor((th - TA0) / DT))
    i = next((j for j in range(len(TROWS) - 1) if TROWS[j] <= r < TROWS[j + 1]), -1)
    return k, i


def cell_ext(k, i):
    """Angles and radii of a cell, the radii reaching under the glass and the outer wall like the shell's floor."""
    s0, s1 = TA0 + DT * k, TA0 + DT * (k + 1)
    e0 = TROWS[i] - (0.15 if i == 0 else 0.0)
    e1 = TROWS[i + 1] + (0.25 if i == len(TROWS) - 2 else 0.0)
    return s0, s1, e0, e1


def in_pond(th, r):
    return cell_of(th, r) in POND_CELLS


POND_BOXES = []
for (k, i) in sorted(POND_CELLS):
    s0, s1, e0, e1 = cell_ext(k, i)
    POND_BOXES.append((s0 - 0.25, s1 + 0.25, e0 - 0.8, e1 + 0.8))   # plants keep a little way off the water


def terr_floor(m, r_mid):
    return None if cell_of(m, r_mid) in POND_CELLS else "matte"


shell(FL, TA0, TA1, terr_floor, ceiling="light", height=22.0, rows=TROWS, name="terrarium")
radial_wall(TA1, FL, 22.0, -1, name="terrarium end wall")

# ponds: one basin cell per water cell, walls and collision only along the land edges
bottom = FL - POND_DEPTH
for (k, i) in sorted(POND_CELLS):
    s0, s1, e0, e1 = cell_ext(k, i)
    m, rc, w = (s0 + s1) / 2.0, (e0 + e1) / 2.0, e1 - e0
    ln = chord(e1) + 0.05
    put(A["POOL_FLOOR"], m, rc, bottom, scale=(ln / 3.0, w / 3.0, 1), anchor=(-1.5, 1.5, 0), app="pool_a_dirt",
        name="terrarium pond bed")
    put(A["WATER"], m, rc, FL - WATER_DROP, scale=(ln / 44.322, w / 68.563, 1), name="terrarium pond water")
    box_polar(m, rc, bottom - 0.5, bottom, ln + 0.1, w, "terrarium pond bed collision")
    o, t = outw(m), tang(m)
    if (k, i - 1) not in POND_CELLS:     # inner edge (towards the glass)
        pool_side(P(s0, e0), P(s1, e0), (o[0], o[1]), bottom, POND_DEPTH, "terrarium pond")
        box_polar(m, e0 - 0.15, bottom - 0.5, FL, ln + 0.2, 0.3, "terrarium pond side collision")
    if (k, i + 1) not in POND_CELLS:     # outer edge
        pool_side(P(s0, e1), P(s1, e1), (-o[0], -o[1]), bottom, POND_DEPTH, "terrarium pond")
        box_polar(m, e1 + 0.15, bottom - 0.5, FL, chord(e1 + 0.3) + 0.2, 0.3, "terrarium pond side collision")
    for (nk, edge_th, sgn) in ((k - 1, s0, 1), (k + 1, s1, -1)):
        if (nk, i) not in POND_CELLS:     # radial edge
            pool_side(P(edge_th, e0), P(edge_th, e1), (t[0] * sgn, t[1] * sgn), bottom, POND_DEPTH, "terrarium pond")
            x0, y0 = P(edge_th, rc)
            p.box((x0 - t[0] * sgn * 0.15, y0 - t[1] * sgn * 0.15, bottom + (POND_DEPTH - 0.5) / 2.0),
                  (w + 0.3, 0.3, POND_DEPTH + 0.5), yaw=edge_th, name="terrarium pond side collision")
    if (k + i) % 2 == 0:
        light(m, rc, bottom + 0.2, 650, 8, color=TEAL, name="terrarium pond light")

# the jungle walk: Arasaka walkway boards on the soil, a raised boardwalk with glass rails over the water
for k in range(int(round((TA1 - TA0) / DT))):
    s0, s1 = TA0 + DT * k, TA0 + DT * (k + 1)
    m = (s0 + s1) / 2.0
    arc = math.radians(DT) * WALK_R
    o = outw(m)
    if (k, 2) in POND_CELLS:
        for j in range(4):
            put(JW_BRIDGE, s0 + DT * (j + 0.5) / 4.0, WALK_R, BRIDGE_Z, scale=(arc / 4.0 / 3.0 + 0.01, 1.0, 1.0),
                anchor=(-1.5, -3.0, 0.008), name="jungle boardwalk")
        box_polar(m, WALK_R, BRIDGE_Z - 0.35, BRIDGE_Z, chord(WALK_R) + 0.05, 6.1, "jungle boardwalk collision")
        chord_wall(P(s0, 421.62), P(s1, 421.62), BRIDGE_Z, [(GLASS, 1.05)], (o[0], o[1]), name="boardwalk rail",
                   coll_top=BRIDGE_Z + 1.3)
        chord_wall(P(s0, 427.38), P(s1, 427.38), BRIDGE_Z, [(GLASS, 1.05)], (-o[0], -o[1]), name="boardwalk rail",
                   coll_top=BRIDGE_Z + 1.3)
        for r_l in (421.95, 427.05):
            put(JW_LAMP, m, r_l, BRIDGE_Z + 0.01, yaw_local=0.0, name="boardwalk lamp")
        light(m, WALK_R, BRIDGE_Z + 0.6, 320, 6, temp=3000, name="boardwalk glow")
    else:
        for j in range(2):
            put(JW_FLOOR, s0 + DT * (j + 0.5) / 2.0, WALK_R, FL + 0.012 + 0.004 * ((2 * k + j) % 2),
                scale=(arc / 2.0 / 6.0 + 0.01, 1.0, 1.0), anchor=(-3, -3, 0.005), name="jungle walk")
        for r_l in (421.3, 427.7):
            put(JW_LAMP, m, r_l, FL + 0.02, yaw_local=0.0, name="jungle walk lamp")
        if k % 2 == 0:
            light(m, WALK_R, FL + 0.6, 260, 6, temp=3000, name="jungle walk glow")

# the viewing deck over the lagoon, joined to the walk, rails round the water sides, a lounge facing the glass
s0, s1 = TA0 + DT * PLATFORM_K, TA0 + DT * (PLATFORM_K + 1)
DECK_S0, DECK_S1 = s0, s1
pm, p_r0, p_r1 = (s0 + s1) / 2.0, 412.7, 421.5
for j in range(4):
    put(JW_BRIDGE, s0 + DT * (j + 0.5) / 4.0, (p_r0 + p_r1) / 2.0, BRIDGE_Z,
        scale=(math.radians(DT) * p_r1 / 4.0 / 3.0 + 0.01, (p_r1 - p_r0) / 6.21, 1.0), anchor=(-1.5, -3.0, 0.008),
        name="lagoon deck")
box_polar(pm, (p_r0 + p_r1) / 2.0, BRIDGE_Z - 0.35, BRIDGE_Z, chord(p_r1) + 0.05, p_r1 - p_r0, "lagoon deck collision")
o = outw(pm)
chord_wall(P(s0, p_r0 + 0.1), P(s1, p_r0 + 0.1), BRIDGE_Z, [(GLASS, 1.05)], (o[0], o[1]), name="lagoon deck rail",
           coll_top=BRIDGE_Z + 1.3)
for (edge, sgn) in ((s0, 1), (s1, -1)):
    t = tang(edge)
    chord_wall(P(edge, p_r0), P(edge, p_r1), BRIDGE_Z, [(GLASS, 1.05)], (t[0] * sgn, t[1] * sgn), name="lagoon deck rail",
               coll_top=BRIDGE_Z + 1.3)
lounge_view(pm, 415.4, BRIDGE_Z, "lagoon lounge")
light(pm, 416.5, BRIDGE_Z + 2.6, 900, 9, temp=3200, name="lagoon deck light")

# the waterfall: a sheet of water from the ceiling into the rock pool by the outer wall
WF_TH, WF_R = -7.5, 436.15
put(WATERFALL, WF_TH, WF_R, FL + 22.0, yaw_local=0.0, scale=(4.2 / 14.217, 0.06, (22.0 + WATER_DROP) / 105.109),
    anchor=(0.0, 10.822, 0.0), name="terrarium waterfall")
light(WF_TH, 434.8, FL + 1.6, 1500, 11, color=(0.55, 0.9, 1.0), name="waterfall splash light")
light(WF_TH, 435.2, FL + 16.0, 1200, 12, temp=6200, name="waterfall light")
for (th_, r_, sc, yl) in ((-8.6, 435.4, 0.28, 30.0), (-6.4, 435.6, 0.24, 200.0), (-7.6, 433.6, 0.18, 120.0)):
    put(ROCK_M, th_, r_, bottom - 0.2, yaw_local=yl, scale=sc, app="darker", name="waterfall rock")
    box_polar(th_, r_, bottom, FL + 1.2, 2.6 * sc / 0.28, 2.4 * sc / 0.28, "waterfall rock collision")

# rocks along the water's edge (half in the water); along the walk only every other cell, never at the deck
R = rng(66)
for (k, i) in sorted(POND_CELLS):
    s0, s1, e0, e1 = cell_ext(k, i)
    for (ni, r_edge, th_lo, th_hi) in ((i - 1, e0 + 0.5, s0, s1), (i + 1, e1 - 0.5, s0, s1)):
        if (k, ni) in POND_CELLS or ni < 0:
            continue
        if ni == 2 and (k % 2 or k == PLATFORM_K):
            continue
        n = 1 + int(R() * 2.2)
        for _ in range(n):
            th_ = th_lo + 0.15 + R() * (th_hi - th_lo - 0.3)
            put(ROCK_S[int(R() * 3) % 3], th_, r_edge + (R() - 0.5) * 0.6, FL - 0.45, yaw_local=R() * 360,
                scale=0.28 + 0.22 * R(), app="dark", name="pond rock")

# canopy: big ramon trees, lower ones between, all on land
for th_, r_, s_ in ((-29.0, 434.0, 0.55), (-15.75, 418.4, 0.5), (-4.2, 431.8, 0.6)):
    put(RAMON_BIG, th_, r_, FL, yaw_local=(th_ * 53) % 360, scale=s_, name="ramon tree")
    box_polar(th_, r_, FL, FL + 6.0, 1.4, 1.4, "tree trunk collision")
    light(th_, r_, FL + 1.0, 900, 10, color=GREEN, name="tree uplight")
for th_, r_ in ((-28.8, 416.0), (-22.5, 434.4), (-19.6, 431.0), (-17.5, 434.6), (-12.2, 434.6), (-10.5, 414.6),
                (-9.8, 434.9), (-7.8, 416.4), (-4.4, 416.6), (-24.8, 434.4)):
    if in_pond(th_, r_):
        continue
    put(RAMON_LOW, th_, r_, FL, yaw_local=(th_ * 71) % 360, scale=0.95, name="ramon")
    box_polar(th_, r_, FL, FL + 4.0, 0.9, 0.9, "tree trunk collision")
KEEP_CLEAR = POND_BOXES + [(DECK_S0 - 0.3, DECK_S1 + 0.3, 411.0, 422.5),      # the lagoon deck
                           (-29.5, -27.6, 411.0, 438.0)]                         # the gate
# mid canopy: four bands of xate palms (6.5-10 m), jittered, so the walk runs through a green tunnel
th = TA0 + 1.0
while th < TA1 - 0.8:
    for r_ in (414.4, 419.2, 429.8, 434.6):
        t_, rr = th + (R() - 0.5) * 0.5, r_ + (R() - 0.5) * 1.2
        if not in_box(t_, rr, KEEP_CLEAR):
            a = XATE_BIG_V if R() < 0.4 else XATE_BIG
            put(a, t_, rr, FL, yaw_local=R() * 360, scale=0.9 + 0.35 * R(), name="xate palm")
    th += 1.15
# undergrowth: medium and low xate, ferns and morus off the walk, the water, the deck and the gate
for i in range(620):
    th_ = TA0 + 0.6 + R() * (TA1 - TA0 - 1.2)
    edge = R()
    r_ = (419.2 + 1.3 * R()) if edge < 0.22 else ((428.5 + 1.3 * R()) if edge < 0.44 else 412.8 + R() * 23.6)
    if 420.6 < r_ < 428.4 or in_box(th_, r_, KEEP_CLEAR):
        continue
    roll = R()
    if roll < 0.22:
        a, s = XATE_MED[i % 2], 1.2 + 0.9 * R()
    elif roll < 0.46:
        a, s = XATE_LOW[i % 2], 2.2 + 1.6 * R()
    elif roll < 0.74:
        a, s = FERN[i % 2], 3.0 + 2.2 * R()
    else:
        a, s = MORUS[i % 2], 3.2 + 2.2 * R()
    put(a, th_, r_, FL, yaw_local=R() * 360, scale=s, name="undergrowth")
for i in range(40):   # climbers creeping over the soil at the walls
    th_ = TA0 + 0.8 + R() * (TA1 - TA0 - 1.6)
    r_ = 435.4 if i % 2 == 0 else 413.4
    if in_pond(th_, r_):
        continue
    put(CLIMBER[i % 2], th_, r_, FL, yaw_local=R() * 360, scale=1.6 + R(), name="climber")
# light: a warm sun from the ceiling panels, green bounce low down
for th_ in (-27.0, -21.0, -15.0, -9.0, -4.5):
    light(th_, WALK_R, FL + 19.5, 5200, 28, temp=WARM_SUN, name="terrarium sun")
for th_ in (-25.0, -17.0, -10.0, -5.0):
    for r_ in (416.0, 433.0):
        light(th_, r_, FL + 2.5, 700, 11, color=GREEN, name="jungle bounce")
sign_polar("TERRARIUM", -16.5, R_OUT - 0.5, FL + 9.0, 4.0, app=GLOW, name="terrarium sign")
light(-16.5, 433.0, FL + 10.0, 1500, 12, temp=4200, name="terrarium sign light")

# ================================================================== U5 Staff area (offices behind the pool deck)
p.folder("CP U5 Staff area", "#7A8CA3")
SA0, SA1, SH_ = -30.0, -12.0, 6.0
shell(FU, SA0, SA1, lambda m, r: "mikoshi_white" if r >= 427.0 else "default", ceiling="villa", height=SH_, rows=HROWS,
      name="staff")
radial_wall(SA1, FU, SH_, -1, name="staff end wall")
pilasters(FU, SA0, SA1, SH_, skip=[(-25.7, -23.9)], name="staff pilaster", light_every=2, temp=4000)
strip_arc(FU, SA0, SA1, 431.5, name="staff corridor light")
ROOMS = [(-30.0, -27.0, "security"), (-27.0, -24.0, "office"), (-24.0, -21.0, "office"), (-21.0, -17.0, "meeting"),
         (-17.0, -12.0, "break room")]
for idx, (s0, s1, kind) in enumerate(ROOMS):
    m = (s0 + s1) / 2.0
    o = outw(m)
    n0 = len(p.added)
    for fsign, nm in ((-1, "staff room wall"), (1, "staff corridor wall")):   # wall at r 427, door in the middle
        f = (o[0] * fsign, o[1] * fsign)
        chord_wall(P(s0, 427.0), P(m - 0.17, 427.0), FU, [(A["AR_WALL"], SH_)], f, name=nm, collision=(fsign == 1))
        chord_wall(P(m + 0.17, 427.0), P(s1, 427.0), FU, [(A["AR_WALL"], SH_)], f, name=nm, collision=(fsign == 1))
        # r17: the doorway 2.45 m high, a real door's (it was 3.0)
        chord_wall(P(m - 0.17, 427.0), P(m + 0.17, 427.0), FU + 2.45, [(A["AR_WALL2"], SH_ - 2.45)], f, name=nm,
                   collision=False)
    box_polar(m, 427.15, FU + 2.45, FU + SH_, chord(427.0, 0.34) + 0.1, 0.3, "staff lintel collision")
    DOORWAYS.append({"src": "staff room", "name": "staff %s" % kind, "pa": P(m - 0.17, 427.0), "pb": P(m + 0.17, 427.0),
                     "z0": FU, "h": 2.45, "face": (o[0], o[1]), "ids": _new_ids(n0)})
    if idx > 0:
        radial_wall(s0, FU, SH_, +1, r1=427.0, name="staff party wall")
        radial_wall(s0, FU, SH_, -1, r1=427.0, name="staff party wall")
    light(m, 419.5, FU + SH_ - 0.5, 1400, 10, temp=4000, name="staff room light")
    if kind == "security":   # a wall of monitors on the gate wall, a long console in front, two operators
        # r42: 3.85 m further in. The gate (the storefront r 420.5..428.5, its door r 423..426) is in this very wall: the
        # outer four monitors hung over its glass and its door, the console stood across the way in
        for row in range(2):
            for r_c in (414.15, 416.65, 419.15):
                put(SCREEN, s0 + 0.03, r_c, FU + 1.6 + 1.25 * row, yaw_local=-90.0, scale=(2.4 / 1.5, 1, 1.05),
                    anchor=(-0.75, 0.05, 0), name="security monitor")
        put(CONSOLE, s0 + 0.25, 418.9, FU, yaw_local=-90.0, name="security console")
        box_polar(s0 + 0.32, 416.65, FU, FU + 1.3, 1.1, 4.6, "security console collision")
        for r_c in (415.65, 417.65):
            put(CHAIR_CORPO, s0 + 0.62, r_c, FU, yaw_local=90.0, name="security chair")
        light(s0 + 0.5, 416.65, FU + 2.2, 500, 6, color=(0.3, 0.7, 1.0), name="monitor glow")
    elif kind == "office":
        put(DESK_C, m, 418.5, FU, yaw_local=0.0, name="office desk")          # legroom (+Y) towards the glass
        box_polar(m, 418.5, FU, FU + 0.8, 2.8, 1.6, "office desk collision")
        put(CHAIR_RICH, m, 416.7, FU, yaw_local=180.0, name="office chair")   # back to the glass, facing the door
        for lx in (-0.7, 0.7):
            put(CHAIR_ARA, m, 420.6, FU, yaw_local=0.0, lx=lx, name="visitor chair")
        put(MONITOR, m, 418.9, FU + 0.81 + 0.21, yaw_local=180.0, name="office monitor")
        put(CUPBOARD, m + 1.1, 426.2, FU, yaw_local=0.0, name="office cupboard")
        lounge(m - 1.05, 422.0, FU, 90.0, "office lounge")
        palm(s0 + 0.4, 413.6, FU)
    elif kind == "meeting":
        for lx in (-2.0, 2.0):
            put(MEET_TABLE, m, 419.5, FU, yaw_local=0.0, lx=lx, name="meeting table")
        box_polar(m, 419.5, FU, FU + 0.8, 8.0, 1.5, "meeting table collision")
        for lx in (-3.0, -1.0, 1.0, 3.0):
            put(CHAIR_ARA, m, 418.4, FU, yaw_local=180.0, lx=lx, name="meeting chair")
            put(CHAIR_ARA, m, 420.6, FU, yaw_local=0.0, lx=lx, name="meeting chair")
        put(SCREEN, s1 - 0.03, 419.5, FU + 1.4, yaw_local=90.0, scale=(4.0 / 1.5, 1, 2.2), anchor=(-0.75, 0.05, 0),
            name="meeting screen")
    else:   # break room: lounge, kitchen bar, TV, a rug
        put(RUG, m, 418.5, FU + 0.004, scale=(4.6, 3.0, 1.0), app="grey_plain", name="break room rug")
        lounge(m - 0.9, 418.5, FU, 0.0, "break lounge")
        lounge(m + 1.2, 418.5, FU, 0.0, "break lounge")
        bar_run(s1 - 1.6, s1 - 0.3, 425.4, FU, app="Metal", name="break kitchen")
        put(SCREEN, s1 - 0.03, 418.0, FU + 1.4, yaw_local=90.0, scale=(3.0 / 1.5, 1, 1.7), anchor=(-0.75, 0.05, 0),
            name="break room tv")
        palm(s0 + 0.4, 413.6, FU, big=True)
# corridor: reception desk at the gate, lockers along the outer wall, plants, lights
put(LOBBY_DESK, -28.6, 431.5, FU, yaw_local=90.0, name="staff reception desk")
box_polar(-28.6, 431.5, FU, FU + 0.8, 2.0, 3.6, "staff reception collision")
put(CHAIR_CORPO, -28.1, 431.5, FU, yaw_local=90.0, name="staff reception chair")
for k in range(10):
    put(LOCKER, -25.5 + 1.2 * k * (180 / math.pi) / 436.0, 436.4, FU, yaw_local=0.0, name="staff locker")
box_polar(-25.5 + 0.5 * 1.2 * 9 * (180 / math.pi) / 436.0, 436.4, FU, FU + 1.8, 12.4, 0.45, "staff lockers collision")
for th_ in (-16.0, -13.0):
    palm(th_, 434.0, FU)
for k in range(4):
    light(-28.0 + 4.5 * k, 432.0, FU + SH_ - 0.5, 1200, 11, temp=4000, name="staff corridor light")

# ================================================================== T2 Head Admin Dome (staff only, on top of the palace)
# r6: a glass dome around the station's spire, above the Sky Deck: a round floor (r 18.3 m) at ADMIN_Z and a
# spherical glass shell (R 18 m) from the floor up to where it meets the spire (r ~7.5 m). The Grand Lift's top stop
# opens into it. Staff only: anyone without crystal_palace.staff/.admin is taken back to the Sky Deck.
p.folder("CP T2 Head Admin Dome", "#C9A227")
DOME_R, DOME_FLOOR_R, DOME_IN_R = 18.0, 18.3, 7.0
DOME_SEG = 10.0                                    # floor segments (degrees)
AX0, AX1, AY0, AY1 = CX - DOME_R, CX + DOME_R, CY - DOME_R, CY + DOME_R   # bounding box (layout json, plates)
AH = DOME_R


def _qrot(q, v):
    """Rotate vector v by quaternion q (x, y, z, w)."""
    x, y, z, w = q
    vx, vy, vz = v
    tx, ty, tz = 2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx)
    return (vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx))


from ncwe_builder import quat as _quat
# floor: two bands of polar tiles from inside the spire to under the glass, white marble look; the underside is
# turned over (matte) so the Sky Deck sees a ceiling through its glass roof, never the furniture
for k in range(int(360 / DOME_SEG)):
    m = -180.0 + DOME_SEG * (k + 0.5)
    mm = 0.006 * (k % 2)
    for (r_lo, r_hi) in ((DOME_IN_R, 12.8), (12.8, DOME_FLOOR_R)):
        r_c, w = (r_lo + r_hi) / 2.0, r_hi - r_lo
        ln = chord(r_hi, DOME_SEG) + 0.06
        put(A["AR_FLOOR"], m, r_c, ADMIN_Z + mm, scale=(ln / 6.0, w / 6.0, 1), app="mikoshi_white", anchor=(-3, -3, 0.003),
            name="dome floor")
        put(A["AR_FLOOR"], m, r_c, ADMIN_Z - 0.03 - mm, scale=(ln / 6.0, w / 6.0, 1), app="matte", anchor=(-3, -3, 0.003),
            pitch=180, name="dome floor underside")
    box_polar(m, (DOME_IN_R + DOME_FLOOR_R) / 2.0, ADMIN_Z - 1.0, ADMIN_Z, chord(DOME_FLOOR_R, DOME_SEG) + 0.1,
              DOME_FLOOR_R - DOME_IN_R, "dome floor collision")
# r6c: the landings between the lift doors and the round floor (inside the spire, r < DOME_IN_R): r6b left them out, so
# the Grand Lift's top stop opened over the Sky Deck's glass roof. One strip south of the Grand Lift's door line, one
# north of the North Lift's; the shafts stay open between them.
def dome_strip_hw(ya, yb):
    """r22: a landing strip's half width -- the round floor's inner edge at the strip's side nearest the axis (r21 and
    before took it at the strip's middle: each strip's inner corners stopped short of the circle, holes of up to
    0.8 x 0.4 m where it met the round floor). The round floor's tiles are chords: their inner corners reach 7.03 m."""
    d_ = 0.0 if ya <= CY <= yb else min(abs(ya - CY), abs(yb - CY))
    return math.sqrt(max((DOME_IN_R + 0.06) ** 2 - d_ ** 2, 0.0)) + 0.1


for (y0_, y1_) in ((CY - DOME_IN_R, HY0), (HY1, CY + DOME_IN_R)):
    for j in range(4):
        ya, yb = y0_ + (y1_ - y0_) * j / 4.0, y0_ + (y1_ - y0_) * (j + 1) / 4.0
        ym = (ya + yb) / 2.0
        hw = dome_strip_hw(ya, yb)
        # r22: 2 and 4 mm under the round floor's tiles (0 and 6 mm up), which now overlap them more
        xy_put(A["AR_FLOOR"], CX, ym, ADMIN_Z - 0.002 - 0.002 * (j % 2), scale=(2 * hw / 6.0, (yb - ya) / 6.0 + 0.01, 1),
               app="mikoshi_white", anchor=(-3, -3, 0.003), name="dome landing floor")
        p.box((CX, ym, ADMIN_Z - 0.5), (2 * hw, yb - ya, 1.0), name="dome landing floor collision")
# the glass: frameless panes on a sphere of radius DOME_R centred on the floor at the axis, six bands; the pane
# count halves as the bands shrink (48, 48, 48, 32, 32, 16) so every seam lands on one of 16 meridian ribs; ring
# beams at the band edges. The panes are cut to the band's lower (wider) edge and overlap a little higher up.
DOME_GLASS = {"path": B + "architecture\\common\\windows\\window_generic\\window_glass_1x1x1m_a.mesh"}
DOME_BANDS = (0.0, 11.0, 22.0, 33.0, 44.0, 55.0, 66.0)
DOME_PANELS = (48, 48, 48, 32, 32, 16)


def _sph(th, f, r=DOME_R):
    c_t, s_t, c_f, s_f = math.cos(math.radians(th)), math.sin(math.radians(th)), math.cos(math.radians(f)), math.sin(math.radians(f))
    return (CX + r * c_f * c_t, CY + r * c_f * s_t, ADMIN_Z + r * s_f)


def _frame_ypr(xa, ya, za):
    """yaw, pitch, roll (quat = Rz(yaw) Rx(pitch) Ry(roll)) of the frame whose local X, Y, Z axes are xa, ya, za."""
    yaw = math.degrees(math.atan2(-ya[0], ya[1]))
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, ya[2]))))
    roll = math.degrees(math.atan2(-xa[2], za[2]))
    return yaw, pitch, roll


def dome_beam(a, b, out, width=0.16, depth=0.16, name="dome rib"):
    """An Arasaka column stretched from a to b, its depth along `out` (the sphere's outward normal there)."""
    d = [b[i] - a[i] for i in range(3)]
    L = math.sqrt(sum(c * c for c in d))
    z_ = [c / L for c in d]
    dot = sum(out[i] * z_[i] for i in range(3))
    y_ = [out[i] - dot * z_[i] for i in range(3)]
    ny = math.sqrt(sum(c * c for c in y_))
    y_ = [c / ny for c in y_]
    x_ = [y_[1] * z_[2] - y_[2] * z_[1], y_[2] * z_[0] - y_[0] * z_[2], y_[0] * z_[1] - y_[1] * z_[0]]
    yaw, pitch, roll = _frame_ypr(x_, y_, z_)
    p.mesh(PILASTER["path"], a, yaw=yaw, pitch=pitch, roll=roll, scale=(width / 1.04, depth / 2.0, L / 4.001), name=name)


for b_ in range(len(DOME_PANELS)):
    f0, f1 = DOME_BANDS[b_], DOME_BANDS[b_ + 1]
    fm, n = (f0 + f1) / 2.0, DOME_PANELS[b_]
    h = 2.0 * DOME_R * math.sin(math.radians((f1 - f0) / 2.0)) + 0.04
    w = 2.0 * DOME_R * math.cos(math.radians(f0)) * math.sin(math.pi / n) + 0.02
    dist = DOME_R * math.cos(math.radians((f1 - f0) / 2.0))
    for j in range(n):
        th = -180.0 + 360.0 / n * (j + 0.5)
        centre = _sph(th, fm, dist)
        q = _quat(th - 90.0, fm, 0.0)                  # local +Y -> outward normal, +Z -> up the meridian
        off = _qrot(q, (0.0, 0.0, h / 2.0))
        p.mesh(DOME_GLASS["path"], (centre[0] - off[0], centre[1] - off[1], centre[2] - off[2]), yaw=th - 90.0, pitch=fm,
               scale=(w, 0.03, h), app="not_tinted", name="dome glass")   # r6c: clear, not the tinted default
for j in range(16):                                    # meridian ribs, just outside the glass
    th = -180.0 + 22.5 * j
    for b_ in range(len(DOME_PANELS)):
        f0, f1 = DOME_BANDS[b_], DOME_BANDS[b_ + 1]
        out = [math.cos(math.radians((f0 + f1) / 2)) * math.cos(math.radians(th)),
               math.cos(math.radians((f0 + f1) / 2)) * math.sin(math.radians(th)), math.sin(math.radians((f0 + f1) / 2))]
        dome_beam(_sph(th, f0, DOME_R + 0.08), _sph(th, f1, DOME_R + 0.08), out, name="dome rib")
for f in DOME_BANDS[:-1]:                              # ring beams at the band edges (the foot ring heavier)
    nr = 48 if f <= 22.0 else (32 if f <= 44.0 else 16)
    for j in range(nr):
        t0, t1 = -180.0 + 360.0 / nr * j, -180.0 + 360.0 / nr * (j + 1)
        tm = (t0 + t1) / 2.0
        out = [math.cos(math.radians(f)) * math.cos(math.radians(tm)), math.cos(math.radians(f)) * math.sin(math.radians(tm)),
               math.sin(math.radians(f))]
        wd = 0.32 if f == 0.0 else 0.14
        dome_beam(_sph(t0, f, DOME_R + 0.08), _sph(t1, f, DOME_R + 0.08), out, width=wd, depth=wd, name="dome ring beam")
# a glowing strip inside the foot of the glass, collision all round (nobody reaches the curved glass higher up)
for k in range(36):
    m = -180.0 + 10.0 * (k + 0.5)
    box_polar(m, DOME_R - 0.35, ADMIN_Z, ADMIN_Z + 3.2, chord(DOME_R - 0.35, 10.0) + 0.1, 0.3, "dome glass collision")
strip_arc(ADMIN_Z, -180.0, 180.0, DOME_R - 0.9, every=2.0, name="dome edge light")
# the head admin's desk faces the room from the north, the Earth behind it
put(DESK_C, 90.0, 13.2, ADMIN_Z, yaw_local=180.0, name="head admin desk")
box_polar(90.0, 13.2, ADMIN_Z, ADMIN_Z + 0.8, 2.8, 1.6, "head admin desk collision")
put(CHAIR_RICH, 90.0, 14.4, ADMIN_Z, yaw_local=0.0, name="head admin chair")
for dx in (-0.45, 0.45):
    put(MONITOR, 90.0, 13.45, ADMIN_Z + 0.81 + 0.21, yaw_local=0.0, lx=dx, name="head admin monitor")
for dx in (-1.3, 1.3):
    put(CHAIR_ARA, 90.0, 11.6, ADMIN_Z, yaw_local=180.0, lx=dx, name="head admin visitor chair")
put(RUG, 90.0, 13.0, ADMIN_Z + 0.004, scale=(3.4, 2.6, 1.0), app="Red_kts_pattern", name="head admin rug")
p.light((P(90.0, 13.0)[0], P(90.0, 13.0)[1], ADMIN_Z + 3.0), 1300, 7, temp=3400, name="head admin desk light")
# staff operations console to the north-west, two chairs
put(CONSOLE, 140.0, 15.6, ADMIN_Z, yaw_local=0.0, anchor=(-2.25, 0.0, 0.0), name="dome console")
box_polar(140.0, 15.1, ADMIN_Z, ADMIN_Z + 1.3, 4.6, 1.1, "dome console collision")
for dx in (-1.1, 1.1):
    put(CHAIR_CORPO, 140.0, 13.7, ADMIN_Z, yaw_local=180.0, lx=dx, name="dome console chair")
for row in range(2):
    for dx in (-1.6, 1.6):
        put(SCREEN, 140.0, 16.6, ADMIN_Z + 1.35 + 1.85 * row, yaw_local=0.0, lx=dx, scale=(3.0 / 1.5, 1, 1.7),
            anchor=(-0.75, 0.05, 0), name="dome console screen")
p.light((P(140.0, 14.5)[0], P(140.0, 14.5)[1], ADMIN_Z + 2.4), 700, 7, color=(0.3, 0.7, 1.0), name="dome console glow")
# meeting table to the east (towards the Moon), eight chairs
put(MEET_TABLE, 10.0, 12.6, ADMIN_Z, yaw_local=0.0, name="dome meeting table")
box_polar(10.0, 12.6, ADMIN_Z, ADMIN_Z + 0.8, 4.0, 1.5, "dome meeting table collision")
for dx in (-1.25, 0.0, 1.25):
    put(CHAIR_ARA, 10.0, 11.45, ADMIN_Z, yaw_local=180.0, lx=dx, name="dome meeting chair")
    put(CHAIR_ARA, 10.0, 13.75, ADMIN_Z, yaw_local=0.0, lx=dx, name="dome meeting chair")
for dx in (-2.45, 2.45):
    put(CHAIR_ARA, 10.0, 12.6, ADMIN_Z, yaw_local=-90.0 if dx < 0 else 90.0, lx=dx, name="dome meeting chair")
put(RUG, 10.0, 12.6, ADMIN_Z + 0.004, scale=(3.4, 2.4, 1.0), app="dark_grey", name="dome meeting rug")
# lounges to the west and south-west, facing out at space and the Earth
lounge(180.0, 13.0, ADMIN_Z, yaw_local=90.0, name="dome lounge")
put(RUG, 180.0, 13.0, ADMIN_Z + 0.004, scale=(2.6, 3.4, 1.0), app="Red_kts_pattern", name="dome lounge rug")
# r37.2 (the owner, 2026-12-02: "there is a chair overlapping with a tree in admin dome"): at -140 the view lounge's
# side sofa stood 0.9 m inside the -155 palm's gold planter; at -135 it sits midway between the palms at -155 and -115,
# both its side sofas 0.38 m clear of their planters
lounge_view(-135.0, 15.2, ADMIN_Z, name="dome view lounge")
# palms in gold planters round the room
for th_ in (45.0, 115.0, 155.0, -155.0, -115.0, -20.0):   # fan palms, far enough in that no frond meets the glass
    palm(th_, 14.0, ADMIN_Z, big=False)
# HEAD ADMIN on the spire facing the lift exit, STAFF ONLY beside it (r8: above the lift tower's 4.4 m band, whose
# doorway carries the lift's name)
plate_polar("HEAD ADMIN", -62.0, 8.35, ADMIN_Z + 6.0, facing="out", scale=2.4, app=GLOW, name="head admin sign")
plate_polar("STAFF ONLY", -62.0, 8.35, ADMIN_Z + 5.0, facing="out", scale=1.5, app="moth_bar_red", name="dome staff only sign")
# light: warm lights hung round the spire, cool uplights washing the glass from its foot (the dome glows from outside)
for k in range(8):
    th_ = -180.0 + 45.0 * k + 22.5
    x, y = P(th_, 11.8)
    p.light((x, y, ADMIN_Z + 4.6), 1600, 12, temp=3800, name="dome light")
for k in range(12):
    th_ = -180.0 + 30.0 * k
    x, y = P(th_, DOME_R - 0.7)
    p.light((x, y, ADMIN_Z + 0.4), 800, 8, temp=6500, name="dome glass uplight")
DOME_ENTRY = P(-62.0, 9.6) + (ADMIN_Z + 0.05, -62.0 - 90.0)   # outside the spire where the lift lets people out, facing in

# ================================================================== Sky Port: the docked shuttle, its gangway and cabin
p.folder("CP Sky Port", "#5FB3FF")
SX0, SY0, SZ0, SYAW = XC - 8.0, -5060.3, DECK_Z, 180.0   # shuttle origin; yaw 180: nose to -X, door side to +Y
DOOR_Y = SY0 + 8.303                                       # outer face of the hull door frame (local y -8.303)


def sh(lx, ly):
    """Shuttle local -> world (yaw 180)."""
    return (SX0 - lx, SY0 - ly)


for part in ("hull_frame", "hull_body", "hull_wings", "hull_cockpit", "cockpit_hull_a", "cockpit_windows_a", "hull_module",
             "hull_shields", "hull_thrusters", "hull_door_frame"):
    p.mesh(SHUTTLE + part + ".mesh", (SX0, SY0, SZ0), yaw=SYAW, name="shuttle " + part)
for (lx, ly, lz, col) in ((-60.0, 12.0, 2.0, (1.0, 0.2, 0.2)), (-60.0, -12.0, 2.0, (0.2, 1.0, 0.3)), (10.0, 0.0, 8.0, (1, 1, 1)),
                         (-30.0, -14.0, 6.0, (1, 1, 1)), (-30.0, 14.0, 6.0, (1, 1, 1))):
    x, y = sh(lx, ly)
    p.light((x, y, SZ0 + lz), 2600 if col == (1, 1, 1) else 1200, 24, color=col, name="shuttle hull light")
# passenger cabin inside the hull: x -36..-4, y -3.6..3.6 (local), side passage to the door x -10..-6, y -8.3..-3.6
CAB = (-36.0, -4.0, -3.6, 3.6)
CABIN_H = 3.0


def cab_floor(lx0, lx1, ly0, ly1, app, name, seen=True):
    n = max(1, int(math.ceil((lx1 - lx0) / 6.0)))
    for i in range(n if seen else 0):
        a, b = lx0 + (lx1 - lx0) * i / n, lx0 + (lx1 - lx0) * (i + 1) / n
        cx, cy = sh((a + b) / 2.0, (ly0 + ly1) / 2.0)
        xy_put(A["AR_FLOOR"], cx, cy, SZ0 + 0.004 * (i % 2), scale=((b - a) / 6.0 + 0.01, (ly1 - ly0) / 6.0 + 0.01, 1), app=app,
               anchor=(-3, -3, 0.003), name=name + " floor")
        xy_put(A["VILLA_CEIL"], cx, cy, SZ0 + CABIN_H, scale=((b - a) / 6.0 + 0.01, (ly1 - ly0) / 6.0 + 0.01, 1),
               anchor=(-3, -3, 0), name=name + " ceiling")
    wx, wy = sh((lx0 + lx1) / 2.0, (ly0 + ly1) / 2.0)
    p.box((wx, wy, SZ0 - 0.5), (lx1 - lx0, ly1 - ly0, 1.0), name=name + " floor collision")
    p.box((wx, wy, SZ0 + CABIN_H + 0.5), (lx1 - lx0, ly1 - ly0, 1.0), name=name + " ceiling collision")


def cab_wall(pa, pb, face, name):
    """The collision of a cabin wall (what is seen is the cabin's one model: build25.py)."""
    L_ = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
    p.box(((pa[0] + pb[0]) / 2 - face[0] * 0.15, (pa[1] + pb[1]) / 2 - face[1] * 0.15, SZ0 + CABIN_H / 2), (L_, 0.3, CABIN_H),
          yaw=math.degrees(math.atan2(pb[1] - pa[1], pb[0] - pa[0])), name=name + " collision", preset="World Static")


# r42 (the owner, 2026-12-28: "make the rocket ride acutual rocket ride"): the cabin that is seen is one model
# (models/m_rocket.py: cp_shuttle_cabin and its window shades, placed by build25.py) -- the same one that flies round a
# rider (client/rocket.lua) -- so here only its collision, its seats and its lights
cab_floor(CAB[0], CAB[1], CAB[2], CAB[3], "default", "shuttle cabin", seen=False)
cab_floor(-10.0, -6.0, -8.25, CAB[2], "default", "shuttle airlock")
W2 = [(A["AR_WALL"], CABIN_H)]
# walls (face into the cabin); the door side (local -y) leaves the airlock opening x -10..-6
cab_wall(sh(CAB[0], CAB[3]), sh(CAB[1], CAB[3]), (0.0, 1.0), "shuttle cabin wall")   # local +y = world south wall
cab_wall(sh(CAB[0], CAB[2]), sh(-10.0, CAB[2]), (0.0, -1.0), "shuttle cabin wall")  # local -y = world north wall
cab_wall(sh(-6.0, CAB[2]), sh(CAB[1], CAB[2]), (0.0, -1.0), "shuttle cabin wall")
cab_wall(sh(CAB[0], CAB[2]), sh(CAB[0], CAB[3]), (-1.0, 0.0), "shuttle cabin rear wall")   # local -x end
cab_wall(sh(CAB[1], CAB[2]), sh(CAB[1], CAB[3]), (1.0, 0.0), "shuttle cabin front wall")   # local +x end
chord_wall(sh(-10.0, -8.25), sh(-10.0, CAB[2]), SZ0, W2, (-1.0, 0.0), name="shuttle airlock wall")
chord_wall(sh(-6.0, -8.25), sh(-6.0, CAB[2]), SZ0, W2, (1.0, 0.0), name="shuttle airlock wall")
# seats: r6 -- the real space-plane passenger seats (Space Force One's cabin seat: tall reclined back, leg rest),
# 11 rows of four facing the nose (local +x; the seat faces its local +Y, so yaw 90 points it at world -X), 2.1 m
# aisle down the middle
SEATS = []
for row in range(11):
    lx = -33.8 + 2.0 * row
    for ly in (-2.6, -1.55, 1.55, 2.6):
        x, y = sh(lx, ly)
        xy_put(SF1_SEAT, x, y, SZ0, yaw=SYAW - 90.0, name="shuttle seat")
        SEATS.append((round(x, 3), round(y, 3)))
    for side in (-1, 1):   # one collision block per pair of seats, so nobody walks through the backs
        # r11c: the backrest only (0.66 m deep, 0.49 m towards the tail) -- the chair posture sits in the seat
        x, y = sh(lx - 0.38, side * 2.075)
        p.box((x, y, SZ0 + 0.6), (0.66, 2.05, 1.2), yaw=SYAW, name="shuttle seats collision")
CABIN_LIGHTS = (-33.0, -27.0, -21.0, -15.0, -8.0)          # (the same five fly with the cabin: client/rocket.lua)
for lx in CABIN_LIGHTS:
    x, y = sh(lx, 0.0)
    p.light((x, y, SZ0 + CABIN_H - 0.4), 650, 7, temp=3200, name="shuttle cabin light")
ax, ay = sh(-8.0, -6.0)
p.light((ax, ay, SZ0 + 2.4), 600, 6, color=CYAN, name="shuttle airlock light")
# gangway from the Sky Deck gate to the door, with an end wall that leaves the 4 m door open
glass_tube(CX0, CX1, DY0, DOOR_Y, DECK_Z, wall_h=3.6, name="sky port gangway")
for (xa, xb) in ((CX0, XC - 2.0), (XC + 2.0, CX1)):
    chord_wall((xa, DOOR_Y + 0.05), (xb, DOOR_Y + 0.05), DECK_Z, [(A["AR_WALL"], 3.6)], (0.0, 1.0), name="gangway end wall")
# Sky Port portal over the gate: glowing pylons and the SKY PORT letters, facing the lift door
for x in (CX0 - 0.45, CX1 + 0.45):
    xy_put(ARA_GLOW, x, DY0 + 0.3, DECK_Z, yaw=0.0, scale=(0.25, 1.0, 4.4 / 8.0), anchor=(-1.5, 0.2, 0.0), app="emissive",
           name="sky port pylon")
plate_text("SKY PORT", XC, DY0 + 0.35, DECK_Z + 3.9, 0.0, scale=2.6, app=GLOW, name="sky port sign")
p.light((XC, DY0 + 2.0, DECK_Z + 4.2), 1200, 10, temp=4200, name="sky port sign light")
SKYPORT_ARRIVAL = (XC, DY0 + 6.0, DECK_Z + 0.05, 180.0)              # cp_go: on the deck, facing the gangway
CABIN_SPOT = sh(-20.0, 0.0) + (SZ0 + 0.05, 90.0)                       # the shuttle aisle, facing the nose (-X)

# ================================================================== roofs still open: the Sky Garden
p.folder("CP D3 Sky Garden", "#5BBF6A")
roof_polar(-105, -75, D3_Z + 26.2, CR, name="sky garden glass roof")

# ================================================================== cinema entrance sign (the screen itself stays clean)
p.folder("CP D1 Palace Cinema", "#E35D6A")
plate_text("PALACE CINEMA", XC, -5223.2, D1_Z + 3.55, 0.0, scale=1.9, app=GLOW, name="cinema entrance sign")   # r7: r 224
p.light((XC, -5221.0, D1_Z + 3.9), 900, 8, temp=3000, name="cinema entrance sign light")

# ================================================================== TV poles: Night City style ad screens in every sector
p.folder("CP TV poles", "#FF8A3D")
for th_, r_ in ((-91.2, 433.5), (-87.3, 433.5)):
    tv_pole_polar(th_, r_, FL, name="L1 tv pole")
    tv_pole_polar(th_, r_, FU, name="U1 tv pole")
for a0 in (-129.0, -84.0):
    for j in (2, 10):
        tv_pole_polar(a0 + 2.75 * j, 432.5, FL, name=("L2" if a0 < -100 else "L3") + " tv pole")
for th_ in (-144.5, -132.0):
    tv_pole_polar(th_, 433.0, FL, name="L4 tv pole")
tv_pole_polar(-49.6, 424.0, FL, name="L5 tv pole")
tv_pole_polar(-34.6, 430.0, FL, name="L5 tv pole")
for r_ in (416.5, 432.5):
    tv_pole_polar(-28.6, r_, FL, face="ccw", vertical=True, scale=1.0, name="L6 tv pole")
for th_ in (-81.0, -57.0, -49.0, -32.6):
    tv_pole_polar(th_, 428.5, FU, name="U2 tv pole")
for th_ in (-112.0, -101.5):
    tv_pole_polar(th_, 425.5, FU, h=3.2, scale=0.7, name="U3 tv pole")
for th_ in (-148.0, -119.0):
    tv_pole_polar(th_, 430.5, FU, face="ccw" if th_ < -130 else "cw", h=3.0, scale=0.65, name="U4 tv pole")
tv_pole_polar(-13.8, 421.0, FU, h=3.0, scale=0.6, name="U5 tv pole")
for th_ in (-102.6, -77.4):   # r7: on the top cross-aisle (the rows below it step down towards the screen)
    tv_pole_polar(th_, 226.6, D1_Z, name="W1 tv pole")
for th_ in (-101.0, -97.0, -83.0, -79.0):
    tv_pole_polar(th_, 273.2, D2_Z, face="ccw", name="W2 tv pole")
for th_ in (-92.75, -86.5):
    tv_pole_polar(th_, 246.5, D3_Z, name="W3 tv pole")
for k, y in enumerate((-5110.0, -5210.0, -5310.0)):
    x = CX0 + 1.0 if k % 2 == 0 else CX1 - 1.0
    tv_pole(x, y, SPOKE_L_Z, 0.0, h=4.6, vertical=True, scale=1.1, name="C1 tv pole")
    tv_pole(x, y, SPOKE_U_Z, 0.0, h=4.4, vertical=True, scale=1.1, name="C2 tv pole")
for x in (DX0 + 4.0, DX1 - 4.0):
    tv_pole(x, DY0 + 6.0, DECK_Z, 0.0, h=4.2, name="T1 tv pole")

# ================================================================== sector table + plates
sector("T2", "Head Admin Dome", "cyl", x=CX, y=CY, r=DOME_R + 0.6, z0=ADMIN_Z - 1.0, z1=ADMIN_Z + DOME_R + 1.0, guard="dome")
cab_pts = [sh(CAB[0], CAB[2]), sh(CAB[1], CAB[3]), sh(-10.0, -8.3), sh(-6.0, CAB[2])]
sector("SH", "Shuttle cabin", "box", x0=min(q[0] for q in cab_pts), x1=max(q[0] for q in cab_pts),
       y0=min(q[1] for q in cab_pts), y1=max(q[1] for q in cab_pts), z0=SZ0 - 1.0, z1=SZ0 + CABIN_H + 0.5)
sector("T3", "Sky Port gangway", "box", x0=CX0 - 0.5, x1=CX1 + 0.5, y0=DOOR_Y - 0.2, y1=DY0, z0=DECK_Z - 1.0, z1=DECK_Z + 4.5)
sector("T1", "Sky Port and Sky Deck", "box", x0=DX0 - 0.5, x1=DX1 + 0.5, y0=DY0, y1=DY1 + 0.5, z0=DECK_Z - 1.0, z1=DECK_Z + 7.5)
sector("C0", "Grand Lift", "cyl", x=GL_X, y=GL_Y, r=5.0, z0=D1_Z - 6.0, z1=ADMIN_Z + 9.0)
sector("C1", "Spoke walkway (casino ring)", "box", x0=CX0 - 1.0, x1=CX1 + 1.0, y0=-5420.5, y1=Y_DOOR + 0.5, z0=SPOKE_L_Z - 2.0, z1=SPOKE_L_Z + 11.0)
sector("C2", "Spoke walkway (resort ring)", "box", x0=CX0 - 1.0, x1=CX1 + 1.0, y0=-5412.5, y1=Y_DOOR + 0.5, z0=SPOKE_U_Z - 2.0, z1=SPOKE_U_Z + 10.0)
sector("C3", "Bridge to the Palace Cinema", "box", x0=CX0 - 1.0, x1=CX1 + 1.0, y0=-5224.3, y1=Y_DOOR + 0.5, z0=D1_Z - 2.0, z1=D1_Z + 6.0)
sector("C4", "Bridge to the Galleria", "box", x0=CX0 - 1.0, x1=CX1 + 1.0, y0=-5258.0, y1=Y_DOOR + 0.5, z0=D2_Z - 2.0, z1=D2_Z + 6.0)
sector("C5", "Bridge to the Sky Garden", "box", x0=CX0 - 1.0, x1=CX1 + 1.0, y0=-5231.5, y1=Y_DOOR + 0.5, z0=D3_Z - 2.0, z1=D3_Z + 6.0)
sector("W1", "Palace Cinema", "ring", a0=-105.0, a1=-75.0, r0=223.5, r1=271.0, z0=D1_Z - 9.5, z1=D1_Z + 34.0)
sector("W2", "Galleria", "ring", a0=-105.0, a1=-75.0, r0=256.0, r1=290.0, z0=D2_Z - 2.0, z1=D2_Z + 21.0)
sector("W3", "Sky Garden", "ring", a0=-105.0, a1=-75.0, r0=230.0, r1=263.0, z0=D3_Z - 2.0, z1=D3_Z + 28.0)
RING_L_SECTORS = [("L4", "Nightclub", -150.0, -129.0), ("L2", "West casino", -129.0, -96.0), ("L1", "Arrivals hall", -96.0, -84.0),
                  ("L3", "East casino", -84.0, -51.0), ("L5", "Sky Lounge", -51.0, -30.0), ("L6", "Terrarium", -30.0, -3.0)]
RING_U_SECTORS = [("U4", "Hotel suites", -150.0, -117.0), ("U3", "Spa", -117.0, -96.0), ("U1", "Resort lobby", -96.0, -84.0),
                  ("U2", "Pool deck and Sky Bar", -84.0, -30.0), ("U5", "Staff area", -30.0, -12.0)]
for sid, nm, a0, a1 in RING_L_SECTORS:
    sector(sid, nm, "ring", a0=a0, a1=a1, r0=410.5, r1=438.5, z0=ZL - 2.0, z1=ZL + 24.0)
for sid, nm, a0, a1 in RING_U_SECTORS:
    sector(sid, nm, "ring", a0=a0, a1=a1, r0=410.5, r1=438.5, z0=ZU - 2.0, z1=ZU + 24.0, **({"guard": "staff"} if sid == "U5" else {}))
sector("LX", "Ring L (unbuilt stretch)", "ring", a0=-180.0, a1=180.0, r0=410.5, r1=438.5, z0=ZL - 2.0, z1=ZL + 24.0)
sector("UX", "Ring U (unbuilt stretch)", "ring", a0=-180.0, a1=180.0, r0=410.5, r1=438.5, z0=ZU - 2.0, z1=ZU + 24.0)

# sector plates: each room shows its own id beside its doors, read from inside the room
p.folder("CP Sector plates", "#40C4FF")
PLATE_Z = 3.2


def wall_plate(sid, th_wall, side, F, r=416.2):
    """side +1: the room is on the CCW side of the wall at th_wall; -1: on the CW side."""
    t = tang(th_wall)
    x, y = P(th_wall, r)
    x, y = x + t[0] * side * 0.14, y + t[1] * side * 0.14
    plate_text(sid, x, y, F + PLATE_Z, th_wall if side > 0 else th_wall + 180.0, scale=2.2, name="plate " + sid)


for th_w, cw_id, ccw_id in ((-129.0, "L4", "L2"), (-96.0, "L2", "L1"), (-84.0, "L1", "L3"), (-51.0, "L3", "L5"), (-30.0, "L5", "L6")):
    wall_plate(cw_id, th_w, -1, FL)
    wall_plate(ccw_id, th_w, +1, FL)
for th_w, cw_id, ccw_id in ((-117.0, "U4", "U3"), (-96.0, "U3", "U1"), (-84.0, "U1", "U2"), (-30.0, "U2", "U5")):
    wall_plate(cw_id, th_w, -1, FU, r=416.2 if th_w != -117.0 else 428.6)
    wall_plate(ccw_id, th_w, +1, FU, r=416.2 if th_w != -117.0 else 428.6)
plate_polar("STAFF ONLY", -30.6, 424.5, FU + 6.5, facing="in", scale=1.8, app="moth_bar_red", name="staff only sign")
plate_text("W1", XC + 3.2, -5223.2, D1_Z + 2.2, 0.0, scale=2.0, name="plate W1")
plate_text("W2", XC + 3.2, -5256.7, D2_Z + 2.2, 0.0, scale=2.0, name="plate W2")
plate_text("W3", XC + 3.2, -5230.2, D3_Z + 2.2, 0.0, scale=2.0, name="plate W3")
for sid, F_, y_ in (("C1", SPOKE_L_Z, -5404.0), ("C2", SPOKE_U_Z, -5404.0), ("C3", D1_Z, -5010.0), ("C4", D2_Z, -5010.0),
                    ("C5", D3_Z, -5010.0)):
    plate_text(sid, CX1 - 0.3, y_, F_ + 2.4, 90.0, scale=2.0, name="plate " + sid)
plate_text("T1", DX1 - 0.4, -5000.0, DECK_Z + 2.4, 90.0, scale=2.2, name="plate T1")
plate_polar("T2", -40.0, 16.9, ADMIN_Z + 2.4, facing="in", scale=2.2, name="plate T2")
plate_text("T3", CX1 - 0.3, -5030.0, DECK_Z + 2.4, 90.0, scale=1.6, name="plate T3")
x_, y_ = sh(CAB[0] + 0.15, 0.0)
plate_text("SH", x_, y_, SZ0 + 2.0, SYAW - 90.0, scale=1.6, name="plate SH")

NEW_POINTS = {   # design-frame points the server needs (shifted in build5_shift.py)
    "skyport_arrival": SKYPORT_ARRIVAL, "cabin_spot": CABIN_SPOT, "seats": SEATS[:8],
    "old_arrival": (-15018.5, -5423.6, 4042.42, 0.0), "dome_entry": DOME_ENTRY,
}
