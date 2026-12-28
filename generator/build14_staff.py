# build14_staff (exec'd by build14.py): THE STAFF RESIDENCES -- round the spire under the Sky Deck, inside the bowl the
# station's stacked grey discs make there (the "circle grey thing"). Measured (NCWE Studio, rays at 12 angles): from
# r 32 to r 104 nothing stands above 4382 up to the Sky Deck (4416) -- the discs' tops are at 4324 (r 58), 4343 (r 70),
# 4362 (r 82), 4366 (r 94), 4381 (r 104), and the top disc only starts at r 110. So, with no cut:
#   * a stop of the North Lift at SR_F1 (4395, "Staff Residences", between the Grand Hotel and the Sky Deck) and a
#     glass bridge north from its door to the residences' promenade;
#   * the promenade (SP): a ring r 36..42 round the spire, glass towards the lifts, a lit ceiling, a carpet, palms;
#   * the residences' lobby (SL, 70..110 deg, across from the bridge): concierge, sofas, chandeliers, the sign;
#   * eight two-floor residences (SR1..SR8, 40 deg each: 29 m wide at the door, 57 m at the glass, 40 m deep), each
#     with a supercar in the hall, a great room two floors high (fireplace, lounge, piano, chandelier), dining for ten,
#     a kitchen, a home bar, billiards, an indoor pool along the glass, a floating staircase, a study with three
#     screens, a master suite and two bedrooms -- the Penthouses' five looks in turn;
#   * a dark roof with lines of light (the Sky Deck looks down on it).
# Staff only: the bridge, the promenade, the lobby and every residence are guarded ("residences": anyone without
# crystal_palace.staff/.admin is taken back to the Sky Deck).
p.folder("CP SR Staff Residences", "#B48CFF")
SR_F2 = SR_F1 + 6.3
SR_TOP = SR_F1 + 12.6
SR_PI, SR_PO, SR_MO = 36.0, 42.0, 82.0          # promenade glass (spire side), residence fronts, residence glass
SR_PROM_H = 6.0
SR_W = 40.0
SR_LOBBY = (70.0, 110.0)
SR_HOMES = [(k + 1, SR_LOBBY[1] + SR_W * k, SR_LOBBY[1] + SR_W * (k + 1)) for k in range(8)]   # 110..150, ..., 390..430
SR_BANDS = (42.0, 52.0, 62.0, 72.0, 82.0)
SR_NSEG = 8                                     # 5 deg segments
SR_DOOR_W, SR_DOOR_H = 3.0, 2.45                # r17: a real door's opening (r15, r16: 3.2 x 4.2, a light curtain)
assert abs(SR_HOMES[-1][2] - (SR_LOBBY[0] + 360.0)) < 1e-9
SR_COUNT = {"pools": 0, "cars": 0, "beds": 0, "treads": 0, "screens": 0}
SR_STAIRS = []            # r22: each staircase's top (build13's stair_balustrade and lwall build the glass)


def _norm(a):
    return (a + 180.0) % 360.0 - 180.0


# =============================================================================================== 1. the bridge from the North Lift
SR_XC = (XB0 + XB1) / 2.0
SR_Y_END = CY + _m14.sqrt(SR_PI * SR_PI - (SR_XC - CX) ** 2) - 0.05
walkway_y("Staff Residences bridge", SR_F1, XB0, XB1, YB_DOOR, SR_Y_END, 4.5, 4.6, bill_every=1000.0)
for (_xa, _xb) in ((XB0, GLB_X - 2.85), (GLB_X + 3.45, XB1)):   # glass beside the North Lift's door (as its other walkways)
    if _xb - _xa > 0.15:
        chord_wall((_xa, YB_DOOR + 0.05), (_xb, YB_DOOR + 0.05), SR_F1, [(GLASS, 4.5)], (0.0, 1.0), name="Staff Residences bridge end glass",
                   coll_top=SR_F1 + 4.6)
plate_text("STAFF ONLY", SR_XC, SR_Y_END - 3.0, SR_F1 + 3.8, 180.0, scale=1.5, app="moth_bar_red", name="Staff Residences bridge sign")
plate_text("SR", XB1 - 0.3, YB_DOOR + 6.0, SR_F1 + 2.4, 90.0, scale=2.0, name="plate SR")

# =============================================================================================== 2. the promenade (r 36..42)
p.folder("CP SP Staff promenade", "#B48CFF")
SR_MOUTH = (_m14.degrees(_m14.acos((XB1 - CX) / SR_PI)), _m14.degrees(_m14.acos((XB0 - CX) / SR_PI)))
assert abs(P(SR_MOUTH[0], SR_PI)[0] - XB1) < 1e-6 and abs(P(SR_MOUTH[1], SR_PI)[0] - XB0) < 1e-6   # the opening is the bridge


def _sr_door(mm):
    h = _m14.degrees(SR_DOOR_W / 2.0 / SR_PO)
    return (mm - h, mm + h)


SR_DOORS = {k: _sr_door((a + b) / 2.0) for k, a, b in SR_HOMES}
_pts = {SR_LOBBY[0], SR_LOBBY[1], SR_MOUTH[0], SR_MOUTH[1]}
for k, a, b in SR_HOMES:
    _pts |= {_norm(a), _norm(b), _norm(SR_DOORS[k][0]), _norm(SR_DOORS[k][1])}
_pts = sorted(_pts)
_pts.append(_pts[0] + 360.0)
SR_SEGS = []
for lo, hi in zip(_pts, _pts[1:]):
    n_ = max(1, int(_m14.ceil((hi - lo) / 5.0 - 1e-9)))
    for i in range(n_):
        SR_SEGS.append((lo + (hi - lo) * i / n_, lo + (hi - lo) * (i + 1) / n_))
_dspans = [(_norm(lo), _norm(lo) + (hi - lo)) for lo, hi in SR_DOORS.values()]


def _in(th, spans):
    for lo, hi in spans:
        for t in (th, th + 360.0, th - 360.0):
            if lo - 1e-6 <= t <= hi + 1e-6:
                return True
    return False


_spc = {"segments": len(SR_SEGS), "doors": 0, "mouth": 0, "lobby": 0}
_SR_MOUTH_IDS = []      # r17: the mouth's lintel pieces (the mouth gets a door)
for s0, s1 in SR_SEGS:
    sm = (s0 + s1) / 2.0
    in_door, in_mouth, in_lobby = _in(sm, _dspans), _in(sm, [SR_MOUTH]), _in(sm, [SR_LOBBY])
    polar_tile(s0, s1, SR_PI - 0.15, SR_PO + 0.25, SR_F1, "floor", "mikoshi_white", "staff promenade floor")
    polar_tile(s0, s1, 38.2, 39.8, SR_F1 + 0.006, "floor", "mikoshi_red", "staff promenade carpet")
    polar_tile(s0, s1, SR_PI - 0.15, SR_PO + 0.1, SR_F1 + SR_PROM_H, "light", "dim", "staff promenade ceiling")
    polar_tile(s0, s1, SR_PI - 0.15, SR_PO + 0.1, SR_F1 + SR_PROM_H + 1.06, "floor", "darkgrey_ep1", "staff promenade roof")
    o = outw(sm)
    if in_mouth:
        _spc["mouth"] += 1
        n0 = len(p.added)
        chord_wall(P(s0, SR_PI), P(s1, SR_PI), SR_F1 + 4.5, wall_rows(A["AR_WALL"], SR_PROM_H - 4.5, 5.0), (o[0], o[1]),
                   name="staff promenade lintel")
        _SR_MOUTH_IDS.extend(_new_ids(n0))
    else:
        chord_wall(P(s0, SR_PI), P(s1, SR_PI), SR_F1, [(GLASS, SR_PROM_H)], (o[0], o[1]), name="staff promenade glass", collision=False)
    if in_lobby:
        _spc["lobby"] += 1
    elif in_door:
        _spc["doors"] += 1
        chord_wall(P(s0, SR_PO), P(s1, SR_PO), SR_F1 + SR_DOOR_H, wall_rows(A["AR_WALL"], SR_PROM_H - SR_DOOR_H, 5.0), (-o[0], -o[1]),
                   name="staff promenade wall")
    else:
        chord_wall(P(s0, SR_PO), P(s1, SR_PO), SR_F1, wall_rows(A["AR_WALL"], SR_PROM_H, 5.0), (-o[0], -o[1]), name="staff promenade wall",
                   collision=False)
    # the residences' facade over the promenade's roof, seen from the Sky Deck
    chord_wall(P(s0, SR_PO), P(s1, SR_PO), SR_F1 + SR_PROM_H, wall_rows(AR_WALL_LONG, SR_TOP - SR_F1 - SR_PROM_H, 4.2), (-o[0], -o[1]),
               name="staff residences facade", collision=False)


def _sr_runs(r, solid, name, sgn):
    run = []
    for s0, s1 in SR_SEGS + [(None, None)]:
        ok_ = s0 is not None and solid((s0 + s1) / 2.0) and (not run or (s1 - run[0][0]) <= 6.0)
        if ok_:
            run.append((s0, s1))
            continue
        if run:
            a0_, a1_ = run[0][0], run[-1][1]
            box_polar((a0_ + a1_) / 2.0, r + sgn * 0.15, SR_F1, SR_F1 + SR_PROM_H, chord(r, a1_ - a0_) + 0.05, 0.3, name)
        run = [(s0, s1)] if (s0 is not None and solid((s0 + s1) / 2.0)) else []


_sr_runs(SR_PI, lambda th: not _in(th, [SR_MOUTH]), "staff promenade glass collision", -1.0)
_sr_runs(SR_PO, lambda th: not _in(th, _dspans) and not _in(th, [SR_LOBBY]), "staff promenade wall collision", +1.0)
for i in range(72):
    a0_, a1_ = -180.0 + 5.0 * i, -175.0 + 5.0 * i
    mm_ = (a0_ + a1_) / 2.0
    box_polar(mm_, (SR_PI + SR_PO) / 2.0, SR_F1 - 1.0, SR_F1, chord(SR_PO + 0.3, 5.0) + 0.1, SR_PO - SR_PI + 0.6, "staff promenade floor collision")
    box_polar(mm_, (SR_PI + SR_PO) / 2.0, SR_F1 + SR_PROM_H, SR_F1 + SR_PROM_H + 1.0, chord(SR_PO + 0.3, 5.0) + 0.1,
              SR_PO - SR_PI + 0.6, "staff promenade lid collision")
for i in range(36):
    light(-175.0 + 10.0 * i, 39.0, SR_F1 + SR_PROM_H - 0.8, 1000, 8, temp=3000, name="staff promenade light")
_sp_plants = 0
for i in range(24):
    th_ = -177.5 + 15.0 * i
    if _in(th_, [(SR_MOUTH[0] - 4.0, SR_MOUTH[1] + 4.0)]):
        continue
    if i % 2 == 0:
        continue    # r36: no palm in the staff promenade (the owner: "remove the trees in the penthouse walkways next to
                    # cinema and staff penthouses those trees dont fit in the hallway"); the benches stay
    else:
        x_, y_ = P(th_, SR_PI + 1.05)
        p.mesh(CP_BENCH["path"], (x_, y_, SR_F1), yaw=th_ - 90.0, app="rich", name="staff promenade bench")
        p.box((x_, y_, SR_F1 + 0.5), (2.0, 0.6, 1.0), yaw=th_ - 90.0, name="staff promenade bench collision")
    _sp_plants += 1
for k, a, b in SR_HOMES:
    mm_ = (a + b) / 2.0
    th_t = PH_THEMES[(k - 1) % len(PH_THEMES)]
    for sgn in (-1.0, 1.0):
        put(ARA_GLOW, mm_ + sgn * (_m14.degrees((SR_DOOR_W / 2.0 + 0.55) / SR_PO)), SR_PO - 0.06, SR_F1 + 0.1,
            scale=(0.2, 1.0, (SR_DOOR_H + 0.4) / 8.0), anchor=(-1.5, 0.2, 0.0), app="emissive", name="staff residence door pylon")
    plate_polar("SR %d" % k, mm_, SR_PO - 0.08, SR_F1 + SR_DOOR_H + 0.75, facing="in", scale=1.35, app=GLOW, name="staff residence door number")
    lo, hi = SR_DOORS[k]
    xa, ya = P(lo, SR_PO)
    xb, yb = P(hi, SR_PO)
    light_curtain(xa, ya, xb, yb, SR_F1, _m14.hypot(xb - xa, yb - ya) + 0.05, SR_DOOR_H, "ep1_yellow_a_dim", "staff residence door curtain")
    light(mm_, SR_PO - 1.4, SR_F1 + SR_DOOR_H + 0.3, 800, 6, color=th_t["accent"], name="staff residence door light")
plate_polar("STAFF RESIDENCES", (SR_MOUTH[0] + SR_MOUTH[1]) / 2.0, SR_PI + 0.12, SR_F1 + 5.05, facing="out", scale=1.0, app=GLOW,
            name="staff promenade sign")
plate_polar("NORTH LIFT", (SR_MOUTH[0] + SR_MOUTH[1]) / 2.0, SR_PI + 0.12, SR_F1 + 4.65, facing="out", scale=0.8, app=GLOW,
            name="staff promenade lift sign")
_log14("staff promenade: %(segments)d pieces, %(doors)d door pieces, %(mouth)d bridge-mouth pieces, %(lobby)d open to the lobby" % _spc)
_o14 = outw((SR_MOUTH[0] + SR_MOUTH[1]) / 2.0)     # r17: a door in the bridge mouth
DOORWAYS.append({"src": "mouth", "name": "staff promenade bridge mouth", "pa": P(SR_MOUTH[0], SR_PI), "pb": P(SR_MOUTH[1], SR_PI),
                 "z0": SR_F1, "h": 4.5, "face": (_o14[0], _o14[1]), "ids": list(_SR_MOUTH_IDS)})

# =============================================================================================== 3. the lobby (70..110)
p.folder("CP SL Staff Residences lobby", "#B48CFF")
SL_M = (SR_LOBBY[0] + SR_LOBBY[1]) / 2.0
_sl_edges = [SR_LOBBY[0] + (SR_LOBBY[1] - SR_LOBBY[0]) * i / 8 for i in range(9)]
for i in range(8):
    s0, s1 = _sl_edges[i], _sl_edges[i + 1]
    for r0, r1 in zip(SR_BANDS, SR_BANDS[1:]):
        polar_tile(s0, s1, r0 - (0.1 if r0 == SR_PO else 0.0), r1 + (0.25 if r1 == SR_MO else 0.0), SR_F1, "floor", "mikoshi_white",
                   "staff lobby floor", collision=(SR_F1 - 1.0, SR_F1))
    polar_tile(s0, s1, SR_PO, SR_MO + 0.1, SR_TOP, "light", "default", "staff lobby ceiling", collision=(SR_TOP, SR_TOP + 1.0))
    polar_tile(s0, s1, SR_PO, SR_MO + 0.1, SR_TOP + 1.06, "floor", "darkgrey_ep1", "staff residences roof")
    o = outw((s0 + s1) / 2.0)
    chord_wall(P(s0, SR_MO), P(s1, SR_MO), SR_F1, [(GLASS, 6.3), (GLASS, 6.3)], (-o[0], -o[1]), name="staff lobby glass")
arc_wall(SR_LOBBY[0], SR_LOBBY[1], SR_PO + 0.02, SR_F1 + SR_PROM_H, wall_rows(AR_WALL_LONG, SR_TOP - SR_F1 - SR_PROM_H, 4.2), True,
         name="staff lobby front wall", collision=False)          # the lobby's side of the wall over the promenade
radial_wall(SR_LOBBY[0], SR_F1, SR_TOP - SR_F1, +1, r0=SR_PO, r1=SR_MO, name="staff lobby wall", a=AR_WALL_LONG)
radial_wall(SR_LOBBY[1], SR_F1, SR_TOP - SR_F1, -1, r0=SR_PO, r1=SR_MO, name="staff lobby wall", a=AR_WALL_LONG)
polar_tile(SL_M - 0.6, SL_M + 0.6, SR_PO, 72.0, SR_F1 + 0.006, "floor", "mikoshi_red", "staff lobby carpet")
lput(LOBBY_DESK, SL_M, 0.0, 74.5, SR_F1, yaw=0.0, name="staff lobby concierge desk")
lbox(SL_M, 0.0, 74.5, SR_F1, SR_F1 + 1.0, 3.7, 1.9, "staff lobby concierge desk collision")
lput(CHAIR_RICH, SL_M, 0.0, 76.0, SR_F1, yaw=0.0, name="staff lobby concierge chair")
for dx in (-0.45, 0.45):
    lput(MONITOR, SL_M, dx, 74.75, SR_F1 + 1.02 + 0.21, yaw=0.0, name="staff lobby monitor")
sign_polar("STAFF RESIDENCES", SL_M, SR_MO - 0.6, SR_F1 + 7.8, 2.4, app=GLOW, facing="in", name="staff lobby sign")
for u_ in (-10.0, 10.0):
    lchand(SL_M, u_, 60.0, SR_TOP, 0.75, "staff lobby", inten=2600)
    lpalm(SL_M, u_ * 1.5, 46.0, SR_F1, big=True)
    lpalm(SL_M, u_ * 2.0, 78.35, SR_F1, big=True)       # r42: clear of the window
lchand(SL_M, 0.0, 66.0, SR_TOP, 0.55, "staff lobby", inten=1800)
for u_ in (-11.0, 11.0):
    lput(A["SOFA_NK"], SL_M, u_, 70.0, SR_F1, yaw=180.0, name="staff lobby sofa")
    lput(A["SOFA_NK_B"], SL_M, u_ - 2.6, 72.0, SR_F1, yaw=-90.0, name="staff lobby sofa")
    lput(A["SOFA_NK_B"], SL_M, u_ + 2.6, 72.0, SR_F1, yaw=90.0, name="staff lobby sofa")
    lput(A["LOW_TABLE"], SL_M, u_, 72.0, SR_F1, name="staff lobby table")
    lput(RUG, SL_M, u_, 72.0, SR_F1 + 0.005, scale=(3.0, 3.0, 1.0), app="Purple", name="staff lobby rug")
for u_ in (-4.0, 4.0):
    x_, y_ = lxy(SL_M, u_, 50.5)
    sculpture(x_, y_, SR_F1, "arasaka" if u_ < 0 else "arasaka_a", SL_M + 90.0, "SL")
for side, th_w in ((+1, SR_LOBBY[0]), (-1, SR_LOBBY[1])):
    t_ = tang(th_w)
    x0_, y0_ = P(th_w + side * 0.05, 62.0)
    frame_at(x0_, y0_, (t_[0] * side, t_[1] * side), SR_F1, "land", 2.4, "gold", "SL", z_c=SR_F1 + 4.4)
for u_ in (-14.0, 0.0, 14.0):
    llight(SL_M, u_, 56.0, SR_F1 + 9.0, 1600, 16, temp=3000, name="staff lobby light")
llight(SL_M, 0.0, 80.0, SR_F1 + 2.0, 900, 10, color=(0.55, 0.3, 1.0), name="staff lobby glass glow")
plate_polar("SL", SR_LOBBY[0] + 0.6, SR_PO + 0.12, SR_F1 + 2.4, facing="out", scale=2.0, name="plate SL")

# =============================================================================================== 4. the eight residences
SR_LAYOUT = {"levels": [SR_F1, SR_F2, SR_TOP], "radii": [SR_PI, SR_PO, SR_MO], "lobby": list(SR_LOBBY), "mouth": list(SR_MOUTH),
             "homes": []}


def residence(k, a, b):
    sid = "SR%d" % k
    th = PH_THEMES[(k + 1) % len(PH_THEMES)]
    m = (a + b) / 2.0
    edges = [a + (b - a) * i / SR_NSEG for i in range(SR_NSEG + 1)]
    p.folder("CP %s Staff Residence %d" % (sid, k), "#B48CFF")
    F1, F2, TOP = SR_F1, SR_F2, SR_TOP
    pa0, pa1 = m - 6.0, m + 6.0                    # the pool: 12 deg along the glass, r 74.5..80.5
    PR0, PR1 = 74.5, 80.5

    def void(i, j):     # upper-floor cells left open: the great room (segments 2..5, bands 1..2) and the stairwell
        return (2 <= i <= 5 and j in (1, 2)) or (i == 6 and j == 1)

    for i in range(SR_NSEG):
        s0, s1 = edges[i], edges[i + 1]
        for j, (r0, r1) in enumerate(zip(SR_BANDS, SR_BANDS[1:])):
            r1x = r1 + (0.25 if j == 3 else 0.0)
            r0x = r0 - (0.1 if j == 0 else 0.0)
            if j < 3:
                polar_tile(s0, s1, r0x, r1x, F1, "floor", th["floor"], sid + " floor")
            if not void(i, j):
                polar_tile(s0, s1, r0x, r1x, F2, "floor", th["floor"], sid + " upper floor")
                polar_tile(s0, s1, r0x, r1x, F2 - PH_SLAB, "dark" if th["ceil"] == "dark" else th["ceil"], "dim", sid + " ceiling")
            polar_tile(s0, s1, r0x, r1x, TOP, th["ceil"], "dim", sid + " upper ceiling")
            polar_tile(s0, s1, r0x, r1x, TOP + 1.06, "floor", "darkgrey_ep1", "staff residences roof")
        mm_, ln_ = (s0 + s1) / 2.0, chord(SR_MO + 0.25, s1 - s0) + 0.05
        box_polar(mm_, (SR_PO - 0.1 + 72.0) / 2.0, F1 - 1.0, F1, ln_, 72.0 - SR_PO + 0.1, sid + " floor collision")
        # r22: a box a band, as long as the band's outer edge (one box a run, as long as the glass's, stood up to 0.9 m
        # into the open cells beside it: an invisible ledge beside the stairs); next to an open cell the band is cut in
        # four, so a box reaches at most 0.14 m past the line between the two
        for j in range(4):
            if void(i, j):
                continue
            lo_ = SR_BANDS[j] - (0.1 if j == 0 else 0.0)
            hi_ = SR_BANDS[j + 1] + (0.25 if j == 3 else 0.0)
            nsub = 4 if ((i > 0 and void(i - 1, j)) or (i < SR_NSEG - 1 and void(i + 1, j))) else 1
            for q_ in range(nsub):
                a_, b_ = lo_ + (hi_ - lo_) * q_ / nsub, lo_ + (hi_ - lo_) * (q_ + 1) / nsub
                box_polar(mm_, (a_ + b_) / 2.0, F2 - PH_SLAB, F2, chord(b_, s1 - s0) + 0.05, b_ - a_, sid + " upper floor collision")
        box_polar(mm_, (SR_PO + SR_MO) / 2.0, TOP, TOP + 1.0, ln_, SR_MO - SR_PO + 0.3, sid + " lid collision")
    # the band along the glass: floor round the pool, the pool
    for lo, hi in ((a, pa0), (pa1, b)):
        polar_tile(lo, hi, 72.0, SR_MO + 0.25, F1, "floor", th["floor"], sid + " floor", collision=(F1 - 1.0, F1))
    for r0, r1 in ((72.0, PR0), (PR1, SR_MO + 0.25)):
        polar_tile(pa0, pa1, r0, r1, F1, "floor", th["trim"], sid + " pool deck", collision=(F1 - 1.0, F1))
    polar_pool(pa0, pa1, PR0, PR1, F1, depth=1.25, light_color=th["accent"], light_every=2, name=sid + " pool")
    SR_COUNT["pools"] += 1
    # walls: party walls, the front (inside face, the door in the middle), two storeys of glass, upper partitions
    radial_wall(a, F1, TOP - F1, +1, r0=SR_PO, r1=SR_MO, name=sid + " party wall", a=AR_WALL_LONG)
    radial_wall(b, F1, TOP - F1, -1, r0=SR_PO, r1=SR_MO, name=sid + " party wall", a=AR_WALL_LONG)
    dlo, dhi = SR_DOORS[k]
    n0 = len(p.added)
    for lo, hi in ((a, dlo), (dhi, b)):
        arc_wall(lo, hi, SR_PO + 0.02, F1, wall_rows(AR_WALL_LONG, TOP - F1, 4.2), True, name=sid + " front wall")
    arc_wall(dlo, dhi, SR_PO + 0.02, F1 + SR_DOOR_H, wall_rows(AR_WALL_LONG, TOP - F1 - SR_DOOR_H, 4.2), True, name=sid + " front wall")
    _o14 = outw((dlo + dhi) / 2.0)
    DOORWAYS.append({"src": "residence", "name": sid + " entrance", "pa": P(dlo, SR_PO + 0.02), "pb": P(dhi, SR_PO + 0.02),
                     "z0": F1, "h": SR_DOOR_H, "face": (_o14[0], _o14[1]), "ids": _new_ids(n0)})
    arc_wall(a, b, SR_MO, F1, [(GLASS, 6.3), (GLASS, 6.3)], False, name=sid + " glass")
    v1, v2 = edges[2], edges[6]
    for th_p in (v1, v2):                          # bedroom partitions on the upper floor, r 72..82, a door each
        for tw in (+1, -1):
            radial_wall(th_p, F2, TOP - F2, tw, r0=72.0, r1=SR_MO, door=(73.0, 76.0, 2.45), name=sid + " partition", a=AR_WALL_LONG)
    arc_wall(v1, v2, 72.0, F2, [(GLASS, TOP - F2)], True, name=sid + " master suite glass")
    # railings round the great room and the stairwell on the upper floor
    t1, t2 = tang(v1), tang(edges[6])
    arc_wall(v1, edges[6], 52.0, F2, [(GLASS_RAIL, RAIL_H)], False, name=sid + " gallery railing", coll_top=F2 + RAIL_H + 0.1)
    chord_wall(P(v1, 52.0), P(v1, 72.0), F2, [(GLASS_RAIL, RAIL_H)], (-t1[0], -t1[1]), name=sid + " gallery railing", coll_top=F2 + RAIL_H + 0.1)
    chord_wall(P(edges[6], 62.0), P(edges[6], 72.0), F2, [(GLASS_RAIL, RAIL_H)], (t2[0], t2[1]), name=sid + " gallery railing",
               coll_top=F2 + RAIL_H + 0.1)
    arc_wall(edges[6], edges[7], 62.0, F2, [(GLASS_RAIL, RAIL_H)], True, name=sid + " gallery railing", coll_top=F2 + RAIL_H + 0.1)
    # the floating staircase: up from the great room towards the front, in the stairwell's cell
    # r22 (the owner, 2026-11-17: "the resident mansions staircase are cutoff at the top leaving players where they can
    # fall threw the floor"): the landing stopped at v 52 while the upper floor (segment 6's tile and box, square to its
    # middle, 12.5 deg off the frame's) ends at v 50.2..51.0: a hole of 1.0-1.8 m between the top step and the floor; the
    # cell narrows towards the front, so the stair (u 11.0..14.4) stuck out of it at the top, through the glass on its
    # CCW side. Now the stair stands in the cell at the top (u 10.2..13.6), the landing runs on 0.3 m under the floor's
    # edge (2 mm under the floor), glass stands on every edge where the upper floor meets the stairwell, and down both of
    # the stair's open sides (stepped panels).
    NST = 25
    rise = (F2 - F1) / NST
    U0_ST, U1_ST = 10.2, 13.6
    v_bot, v_top = 61.5, 53.5
    run_ = (v_bot - v_top) / (NST - 1)
    uc = (U0_ST + U1_ST) / 2.0
    for s in range(1, NST):
        z_s = F1 + rise * s
        vc = v_bot - run_ * (s - 0.5)
        lput(A["AR_FLOOR"], m, uc, vc, z_s, scale=((U1_ST - U0_ST) / 6.0, (run_ + 0.01) / 6.0, 2.0), app=th["trim"],
             anchor=(-3, -3, 0.003), name=sid + " stair tread")
        lbox(m, uc, vc, z_s - 0.3, z_s, U1_ST - U0_ST, run_ + 0.02, sid + " stair collision")
        SR_COUNT["treads"] += 1
    seg6 = (edges[6] + edges[7]) / 2.0                 # segment 6's middle: its band-0 tile and box are square to it
    _k6 = _m14.radians(seg6 - m)
    edge_v = lambda u_: (SR_BANDS[1] - u_ * _m14.sin(_k6)) / _m14.cos(_k6)     # the upper floor's edge (band 0 | 1) at u
    _t7 = _m14.tan(_m14.radians(edges[7] - m))         # edges[7]'s line: u = v * _t7
    U_LAND = U1_ST + 1.0                               # the landing reaches past edges[7]'s line, over segment 7's floor
    assert U_LAND > v_top * _t7 + 0.2, (U_LAND, v_top * _t7)
    v_land = edge_v(U_LAND) - 0.3
    lput(A["AR_FLOOR"], m, (U0_ST + U_LAND) / 2.0, (v_land + v_top) / 2.0, F2 - 0.002,
         scale=((U_LAND - U0_ST) / 6.0, (v_top - v_land) / 6.0, 1), app=th["floor"], anchor=(-3, -3, 0.003), name=sid + " stair landing")
    lbox(m, (U0_ST - 0.02 + U_LAND) / 2.0, (v_land + v_top) / 2.0, F2 - PH_SLAB, F2, U_LAND - (U0_ST - 0.02), v_top - v_land,
         sid + " stair landing collision")
    _ga = (52.0 * _m14.sin(_m14.radians(edges[6] - m)), 52.0 * _m14.cos(_m14.radians(edges[6] - m)))   # the gallery's corner
    _ea = (U0_ST - 0.02, edge_v(U0_ST - 0.02))
    lwall(m, _ga[0], _ga[1], _ea[0], _ea[1], F2, RAIL_H, (0.0, -1.0), a=GLASS_RAIL, name=sid + " gallery railing", target=RAIL_H,
          coll_top=F2 + RAIL_H + 0.1)
    lwall(m, _ea[0], _ea[1], _ea[0], v_top, F2, RAIL_H, (1.0, 0.0), a=GLASS_RAIL, name=sid + " stair railing", target=RAIL_H,
          coll_top=F2 + RAIL_H + 0.1)
    _u7 = v_top * _t7                                  # the landing's back edge meets edges[7]'s line here
    lwall(m, U1_ST + 0.02, v_top + 0.02, _u7, v_top + 0.02, F2, RAIL_H, (0.0, -1.0), a=GLASS_RAIL, name=sid + " stair railing",
          target=RAIL_H, coll_top=F2 + RAIL_H + 0.1)
    _r7 = _m14.hypot(_u7, v_top + 0.02)
    t3 = tang(edges[7])
    chord_wall(P(edges[7], _r7), P(edges[7], 62.0), F2, [(GLASS_RAIL, RAIL_H)], (-t3[0], -t3[1]), name=sid + " gallery railing",
               coll_top=F2 + RAIL_H + 0.1)
    stair_balustrade(m, U0_ST - 0.02, v_top, v_bot, F1, rise, run_, NST, (1.0, 0.0), sid)
    stair_balustrade(m, U1_ST + 0.02, v_top, v_bot, F1, rise, run_, NST, (-1.0, 0.0), sid)
    SR_STAIRS.append({"id": sid, "landing_v": [round(v_land, 3), v_top], "landing_u": [U0_ST, U_LAND],
                      "edge_v": [round(edge_v(U0_ST), 3), round(edge_v(U_LAND), 3)], "edges7_r": round(_r7, 3)})
    llight(m, uc, 57.5, F2 + 3.5, 900, 9, temp=th["temp"], name=sid + " stair light")
    # ground floor: the hall with a supercar on a dais, the foyer
    lput(A["AR_FLOOR"], m, -9.0, 47.0, F1 + 0.12, scale=(7.0 / 6.0, 5.2 / 6.0, 2.2), app=th["trim"], anchor=(-3, -3, 0.003),
         name=sid + " car dais")
    lbox(m, -9.0, 47.0, F1, F1 + 0.12, 7.0, 5.2, sid + " car dais collision")
    car, dz = PH_CARS[th["car"]]
    x_, y_ = lxy(m, -9.0, 47.0)
    p.entity(car, (x_, y_, F1 + 0.12 + dz), yaw=m + 90.0 + 60.0, name=sid + " supercar")
    lbox(m, -9.0, 47.0, F1 + 0.12, F1 + 1.4, 2.3, 5.0, sid + " supercar collision", yaw=60.0)
    SR_COUNT["cars"] += 1
    for u_ in (-11.5, -6.5):
        llight(m, u_, 47.0, F2 - 1.2, 900, 7, temp=5000, name=sid + " car spot")
    lput(RUG, m, 0.0, 45.6, F1 + 0.005, scale=(2.6, 2.6, 1.0), app=th["rug"], name=sid + " foyer rug")
    for u_, key in ((-3.9, th["sculpt"][0]), (3.9, th["sculpt"][1])):
        x_, y_ = lxy(m, u_, 48.5)
        sculpture(x_, y_, F1, key, m + 90.0, sid)
    lchand(m, 0.0, 45.6, F2 - PH_SLAB, 0.32, sid + " foyer", inten=1300, temp=th["temp"])
    # the great room: fireplace, lounge, piano, chandelier, palms
    lput(PH_A["FIREPLACE"], m, 0.0, 55.5, F1 + 0.285, name=sid + " fireplace")
    llight(m, 0.0, 55.5, F1 + 0.9, 1400, 8, color=(1.0, 0.55, 0.2), name=sid + " fire glow")
    sofa = PH_A["RICH_SOFA"] if th["sofa"] == "rich" else A["SOFA_NK"]
    LC = 63.0
    for (u_, v_, yaw_) in ((0.0, LC - 2.6, 180.0), (0.0, LC + 2.6, 0.0), (-3.0, LC, -90.0), (3.0, LC, 90.0)):
        lput(sofa, m, u_, v_, F1, yaw=yaw_, name=sid + " lounge sofa")
    lput(RUG, m, 0.0, LC, F1 + 0.005, scale=(3.4, 3.4, 1.0), app=th["rug"], name=sid + " lounge rug")
    for u_ in (-0.85, 0.85):
        lput(A["LOW_TABLE"], m, u_, LC, F1, name=sid + " lounge table")
    lput(PIANO, m, -6.5, 56.0, F1, yaw=35.0, name=sid + " grand piano")
    lbox(m, -6.5, 56.0, F1, F1 + 1.0, 2.0, 2.4, sid + " grand piano collision", yaw=35.0)
    lchand(m, 0.0, LC, TOP, 0.55, sid + " great room", inten=2600, temp=th["temp"])
    for u_, v_ in ((-8.0, 53.5), (8.0, 53.5), (-9.6, 70.5), (9.6, 70.5)):
        lpalm(m, u_, v_, F1, big=(v_ > 60))
    for u_ in (-6.5, 6.5):
        llight(m, u_, 62.0, F1 + 8.5, 1500, 14, temp=th["temp"], name=sid + " great room light")
        llight(m, u_ * 1.9, 61.0, F1 + 0.6, 700, 7, color=th["accent"], name=sid + " accent light")
    # dining (CW side, under the upper floor)
    DU, DV = -15.5, 60.0
    lput(A["MARBLE_TABLE"], m, DU, DV, F1, yaw=90.0, name=sid + " dining table")
    lbox(m, DU, DV, F1, F1 + 0.9, 2.8, 7.4, sid + " dining table collision")
    for dv in (-2.6, -0.9, 0.9, 2.6):
        lput(PH_A["CHAIR"], m, DU + 1.95, DV + dv, F1, yaw=90.0, name=sid + " dining chair")
        lput(PH_A["CHAIR"], m, DU - 1.95, DV + dv, F1, yaw=-90.0, name=sid + " dining chair")
    lput(PH_A["CHAIR"], m, DU, DV - 4.35, F1, yaw=180.0, name=sid + " dining chair")
    lput(PH_A["CHAIR"], m, DU, DV + 4.35, F1, yaw=0.0, name=sid + " dining chair")
    lchand(m, DU, DV, F2 - PH_SLAB, 0.3, sid + " dining", inten=1200, temp=th["temp"])
    put(PH_A["GLASS_CAB"], a + _m14.degrees(0.48 / 55.0), 55.0, F1, yaw_local=-90.0, name=sid + " display cabinet")
    # kitchen (CCW side, along the party wall), the island, stools
    for i in range(5):
        r_ = 64.0 + 1.401 * i
        put(PH_A["KITCHEN"], b - _m14.degrees(0.03 / r_), r_, F1, yaw_local=90.0, app="rich_wood", name=sid + " kitchen")
    box_polar(b - _m14.degrees(0.5 / 67.5), 67.5, F1, F1 + 1.05, 7.1, 1.0, sid + " kitchen collision", yaw_local=90.0)
    put(PH_A["FRIDGE"], b - _m14.degrees(0.45 / 71.4), 71.4, F1, yaw_local=90.0, app="marble", name=sid + " fridge")
    ku = 67.0 * _m14.tan(_m14.radians(SR_W / 2.0)) - 4.2
    for dv in (0.0, 1.7):
        lput(PH_A["ISLAND"], m, ku, 66.2 + dv, F1, yaw=180.0, app="rich_wood", name=sid + " kitchen island")
    lbox(m, ku + 0.35, 67.9, F1, F1 + 1.0, 0.8, 3.4, sid + " kitchen island collision")
    for dv in (0.6, 1.7, 2.8):
        lput(BAR_STOOL, m, ku - 0.6, 66.2 + dv, F1, name=sid + " bar stool")
    llight(m, ku + 1.0, 68.0, F2 - 1.0, 1100, 9, temp=4000, name=sid + " kitchen light")
    # by the glass: pool loungers, billiards (CW corner), the home bar (CW side)
    for u_ in (-6.0, -2.0, 2.0, 6.0):
        lput(A["DECK_CHAIR"], m, u_, 71.0, F1, yaw=180.0, name=sid + " pool lounger")
    lput(PH_A["BILLIARD"], m, -17.5, 76.0, F1, yaw=90.0, name=sid + " billiard table")
    lbox(m, -17.5, 76.0, F1, F1 + 0.86, 1.8, 3.2, sid + " billiard table collision")
    llight(m, -17.5, 76.0, F1 + 3.0, 900, 6, temp=3400, name=sid + " billiard light")
    for i in range(3):
        lput(A["BAR"], m, -21.5, 64.5 + 2.0 * i, F1, yaw=0.0, app="default", name=sid + " home bar")
    lbox(m, -21.2, 67.5, F1, F1 + 1.1, 0.7, 6.0, sid + " home bar collision")
    for dv in (1.0, 3.0, 5.0):
        lput(BAR_STOOL, m, -20.2, 64.5 + dv, F1, name=sid + " bar stool")
    llight(m, -21.0, 67.5, F1 + 3.2, 800, 6, color=th["accent"], name=sid + " bar light")
    llight(m, 0.0, 78.0, F1 + 5.0, 1300, 13, temp=th["temp"], name=sid + " glass light")
    lpalm(m, 15.0, 78.5, F1, big=True)
    # upper floor: the hall and the study (front), the galleries, the master suite and two bedrooms (rear)
    lput(sofa, m, 0.0, 44.4, F2, yaw=180.0, name=sid + " hall sofa")
    lput(A["LOW_TABLE"], m, 0.0, 46.0, F2, name=sid + " hall table")
    lput(RUG, m, 0.0, 44.8, F2 + 0.005, scale=(2.2, 2.2, 1.0), app=th["rug"], name=sid + " hall rug")
    lput(DESK_C, m, -9.0, 46.4, F2, yaw=0.0, name=sid + " study desk")
    lput(CHAIR_RICH, m, -9.0, 47.5, F2, yaw=0.0, name=sid + " study chair")
    for dx in (-0.75, 0.0, 0.75):
        lput(MONITOR, m, -9.0 + dx, 46.65, F2 + 0.81 + 0.21, yaw=0.0, name=sid + " study screen")
        SR_COUNT["screens"] += 1
    lput(PH_A["GLASS_CAB"], m, -12.5, 42.6, F2, yaw=180.0, name=sid + " study cabinet")
    for u_ in (-4.8, 4.8):
        x0_, y0_ = lxy(m, u_, SR_PO + 0.02)
        o_ = outw(m)
        frame_at(x0_, y0_, (o_[0], o_[1]), F2, "land", 1.5, "gold", sid, z_c=F2 + 2.4)
    for u_ in (-7.0, 7.0):
        llight(m, u_, 46.0, F2 + 4.6, 1000, 10, temp=th["temp"], name=sid + " hall light")
    lpalm(m, -14.0, 64.0, F2)
    llight(m, -14.0, 63.0, F2 + 4.6, 800, 9, temp=th["temp"], name=sid + " gallery light")
    llight(m, 17.0, 66.0, F2 + 4.6, 800, 9, temp=th["temp"], name=sid + " gallery light")
    bed(m, 76.2, F2, yaw_local=0.0, duvet_app=th["duvet"], name=sid + " master bed")
    lput(RUG, m, 0.0, 76.6, F2 + 0.005, scale=(2.4, 2.4, 1.0), app=th["rug"], name=sid + " master rug")
    lput(sofa, m, 0.0, 80.4, F2, yaw=180.0, name=sid + " master sofa")
    for v_ in (78.0, 79.5):
        put(PH_A["WARDROBE"], v1 + _m14.degrees(0.45 / v_), v_, F2, yaw_local=-90.0, name=sid + " wardrobe")
    lwall(m, 7.4, 73.6, 7.4, 80.2, F2, 2.0, (-1.0, 0.0), a=A["AR_WALL2"], name=sid + " bathroom screen", target=2.0)
    lput(A["RAIN_SHOWER"], m, 9.9, 78.6, TOP - 0.05, name=sid + " rain shower")
    lput(PH_A["TOILET"], m, 10.6, 72.45, F2, yaw=180.0, name=sid + " toilet")
    llight(m, 0.0, 76.0, F2 + 4.8, 1100, 10, temp=th["temp"], name=sid + " master light")
    llight(m, 9.5, 77.0, F2 + 4.2, 700, 6, temp=4200, name=sid + " bathroom light")
    SR_COUNT["beds"] += 1
    for side, wall_th, yl in ((-1, a, 90.0), (+1, b, -90.0)):   # the two side bedrooms, head against the party wall
        r_b = 77.2
        th_b = wall_th - side * _m14.degrees((1.414 + 0.12) / r_b)
        bed(th_b, r_b, F2, yaw_local=yl, duvet_app=th["duvet"], name=sid + " bedroom bed")
        SR_COUNT["beds"] += 1
        # r41: in the bedroom, against its party wall with the master suite (it stood on the suite's side, half inside
        # the suite's second wardrobe, its doors to the wall)
        thw = (v1 if side < 0 else v2) + side * _m14.degrees(0.42 / 80.4)
        put(PH_A["WARDROBE"], thw, 80.4, F2, yaw_local=-90.0 * side, name=sid + " wardrobe")   # r41: its doors to the bedroom
        light(wall_th - side * _m14.degrees(4.5 / r_b), r_b, F2 + 4.6, 800, 8, temp=th["temp"], name=sid + " bedroom light")
    SR_LAYOUT["homes"].append({"id": sid, "a0": a, "a1": b, "theme": th["name"], "door": [round(dlo, 3), round(dhi, 3)],
                               "pool": [pa0, pa1, PR0, PR1], "stairs": {"u": [U0_ST, U1_ST], "v": [v_bot, v_top]},
                               "car": th["car"]})


for k, a, b in SR_HOMES:
    residence(k, a, b)
SR_LAYOUT["stair_tops"] = SR_STAIRS          # r22

# =============================================================================================== 5. a glow over the roof
p.folder("CP SR Staff Residences", "#B48CFF")
for k, a, b in SR_HOMES + [(0, SR_LOBBY[0], SR_LOBBY[1])]:     # two rings of light on the roof, seen from the Sky Deck
    for r_ in (SR_PO + 1.0, SR_MO - 1.0):
        for i in range(8):
            s0 = a + (b - a) * i / 8
            put(ORB_LIGHT, s0 + (b - a) / 16.0, r_, SR_TOP + 1.09, scale=(chord(r_, (b - a) / 8.0) / 6.17, 0.35 / 6.0, 1),
                anchor=(3.085, -3.0, -0.061), pitch=180.0, name="staff residences roof light")
for i in range(9):
    light(SR_LOBBY[0] + 40.0 * i + 20.0, 62.0, SR_TOP + 4.0, 1200, 26, color=(0.55, 0.35, 1.0), name="staff residences roof glow")

# =============================================================================================== 6. sectors (staff only)
_sr_sectors = []
_sr_sectors.append(dict(id="SR", name="Staff Residences bridge", kind="box", x0=XB0 - 1.0, x1=XB1 + 1.0, y0=YB_DOOR + 0.5,
                        y1=SR_Y_END + 0.3, z0=SR_F1 - 2.0, z1=SR_F1 + 6.0, guard="residences"))
_sr_sectors.append(dict(id="SL", name="Staff Residences lobby", kind="ring", a0=SR_LOBBY[0], a1=SR_LOBBY[1], r0=SR_PO - 0.2, r1=SR_MO + 1.0,
                        z0=SR_F1 - 2.0, z1=SR_TOP + 1.0, guard="residences"))
for k, a, b in SR_HOMES:
    a0_ = _norm(a)
    _sr_sectors.append(dict(id="SR%d" % k, name="Staff Residence %d (%s)" % (k, PH_THEMES[(k + 1) % len(PH_THEMES)]["name"]),
                            kind="ring", a0=a0_, a1=a0_ + SR_W, r0=SR_PO - 0.2, r1=SR_MO + 1.0, z0=SR_F1 - 2.0, z1=SR_TOP + 1.0,
                            guard="residences"))
_sr_sectors.append(dict(id="SP", name="Staff promenade", kind="ring", a0=-180.0, a1=180.0, r0=SR_PI - 0.5, r1=SR_PO - 0.2,
                        z0=SR_F1 - 2.0, z1=SR_F1 + SR_PROM_H + 1.0, guard="residences"))
# first match wins: these go before the North Lift's cylinder (C6), so a player stepping off the lift is on the bridge
_c6 = next(i for i, s_ in enumerate(SECTORS) if s_["id"] == "C6")
SECTORS[_c6:_c6] = _sr_sectors
_sp = P(90.0, 48.0)
NEW_POINTS["staff_residences"] = (_sp[0], _sp[1], SR_F1 + 0.05, 0.0)       # heading 0: outwards at 90 deg
R15_LAYOUT["residences"] = SR_LAYOUT
R15_LAYOUT["residences"].update({"bridge": {"x": [XB0, XB1], "y": [YB_DOOR, SR_Y_END], "z": SR_F1}, "counts": dict(SR_COUNT)})
_log14("staff residences: %d homes %s, lobby, promenade, bridge to y %.2f, %d sectors" % (len(SR_HOMES), SR_COUNT, SR_Y_END,
                                                                                       len(_sr_sectors)))
