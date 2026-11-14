# build14_snow (exec'd by build14.py): L10 THE SNOW REALM -- ring L from the Terrarium's end wall (-3 deg) to the Arms
# Market's (51 deg), 400 m of the casino ring that was hull until now. A luxury alpine night: real falling snow
# (17 NCWE snowfall emitters over the whole length), a snow floor with drifts against the walls (custom wedges
# cp_snow_ground_1..3), snowy peaks against the outer wall under the open sky of space (cp_mountains_1..3), two igloo
# villages (six walk-in igloos, cp_igloo, furs and champagne inside), twelve snowmen in top hats and bow ties
# (cp_snowman_a/b), forty snowy pines (cp_pine), the ICE BAR (an ice counter, cp_ice_bar, with a stocked back bar),
# three steaming hot tubs of real water along the glass (cp_hot_tub), two fire-pit lounges with real flames
# (cp_fire_pit + the campfire effect), ice crystals (cp_ice_crystals) and giant glowing snowflakes (cp_snowflake_orn)
# hung under the stars. Doorways from the Terrarium and from the Arms Market (8 x 7 m, like the ring's other rooms).
p.folder("CP L10 Snow Realm", "#BFE6FF")
SN_A0, SN_A1 = TA1, MA0                 # -3 .. 51
SN_H = 22.0
SN_PATH = (420.0, 426.0)                # the main walk (kept clear)
SN = {"igloos": 0, "pines": 0, "snowmen": 0, "lights": 0, "flakes": 0, "snowfall": 0, "crystals": 0, "tubs": 0, "pits": 0}
SN_FEATURES = []                       # (kind, th, r, radius): the layout check keeps them apart and off the walk


def _feature(kind, th, r, rad):
    SN_FEATURES.append({"kind": kind, "th": round(th, 3), "r": round(r, 3), "rad": rad})


# ---- the room: floor (under the snow), the lid, the inner glass, the outer wall; the hull cut out of it
shell(FL, SN_A0, SN_A1, "mikoshi_white", ceiling="none", height=SN_H, lid=FL + SN_H, name="snow realm")
cut_ring(SN_A0, SN_A1, 412.03, 436.97, FL + 0.03, FL + 21.95, "L10 Snow Realm", step=3.0)

# ---- the two end walls get their doorways (the Terrarium's at -3, the Arms Market's at 51)
_ends = {"terrarium end wall": TA1, "arms market end wall": MA0}
_gone_sn = []
for _nm, _th in _ends.items():
    _ids = [k for k, o in p.added.items() if (o.get("Name") or "") == _nm]
    _cids = [k for k, c in p.collisions.items() if c["Name"] == _nm + " collision"]
    assert _ids and len(_cids) == 1, (_nm, len(_ids), len(_cids))
    for _k in _ids + _cids:
        p.delete(_k)
    _gone_sn.append(len(_ids))
partition(SN_A0, FL, SN_H, SN_H, door=DOOR_L, name="snow realm terrarium wall")       # CCW: snow, CW: terrarium
partition(SN_A1, FL, 12.0, SN_H, door=DOOR_L, name="snow realm arms market wall")      # CCW: market (12 m), CW: snow
# the Arms Market's three posters hung across the middle of that wall, where the doorway is now: move them inwards
_post = [k for k, o in p.added.items() if (o.get("Name") or "") in ("L9 Arms Market poster", "L9 Arms Market poster light")
         and abs(_m14.degrees(_m14.atan2(o["Transform"]["Position"]["Y"] - CY, o["Transform"]["Position"]["X"] - CX)) - MA0) < 0.6]
_post += [k for k, e in p.elements.items() if (e.get("Name") or "") == "L9 Arms Market poster light"
          and abs(_m14.degrees(_m14.atan2(e["Transform"]["Position"]["Y"] - CY, e["Transform"]["Position"]["X"] - CX)) - MA0) < 0.6]
assert len(_post) == 4, len(_post)
for _k in _post:
    p.delete(_k)
ART[:] = [a_ for a_ in ART if not (a_["area"] == "L9 Arms Market" and a_["kind"] == "poster" and
                                   abs(_m14.degrees(_m14.atan2(a_["y"] - CY, a_["x"] - CX)) - MA0) < 0.6)]
wall_posters(MA0, +1, 415.0, FL, "L9 Arms Market")
for _th, _toward, _here, _there in ((SN_A0, +1, "TERRARIUM", "SNOW REALM"), (SN_A1, -1, "ARMS MARKET", "SNOW REALM")):
    _t = tang(_th)
    for _side, _txt, _z in ((_toward, _here, FL + 7.9), (-_toward, _there, FL + 7.9)):
        _x, _y = P(_th, 424.5)
        _x, _y = _x + _t[0] * _side * 0.16, _y + _t[1] * _side * 0.16
        plate_text(_txt, _x, _y, _z, _th if _side > 0 else _th + 180.0, scale=2.2, app=GLOW, name="snow realm door sign")
    for _sg in (-1.0, 1.0):
        light(_th + _toward * 0.25, 424.5 + _sg * 3.2, FL + 6.4, 900, 8, temp=3000, name="snow realm door light")

# ---- the snow floor and the mountains
for _k in range(18):
    _mid = SN_A0 + 1.5 + 3.0 * _k
    p.mesh(custom("cp_snow_ground_%d" % (1 + _k % 3))["path"], (CX, CY, FL), yaw=_mid, name="snow realm snow")
for _k in range(9):
    _mid = SN_A0 + 3.0 + 6.0 * _k
    p.mesh(custom("cp_mountains_%d" % (1 + (_k * 2) % 3))["path"], (CX, CY, FL), yaw=_mid, name="snow realm mountains")


# ---- helpers: a model in a local frame round a polar spot; box collisions in that frame
def _frame(th, r, yl):
    x, y = P(th, r)
    return x, y, th + 90.0 + yl


def _lbox(fr, lx, ly, z0, z1, sx, sy, lyaw, name):
    x, y = frame_pt(fr[0], fr[1], fr[2], lx, ly)
    p.box((x, y, (z0 + z1) / 2.0), (sx, sy, z1 - z0), yaw=fr[2] + lyaw, name=name)


IGLOO = custom("cp_igloo")


def igloo(th, r, yl, k):
    """A walk-in igloo (its tunnel along local +Y) with furs, a low table, champagne and a warm lamp."""
    fr = _frame(th, r, yl)
    p.mesh(IGLOO["path"], (fr[0], fr[1], FL), yaw=fr[2], name="snow realm igloo")
    n, rr = 14, 3.32
    for i in range(n):                                   # the wall: 14 pieces, the doorway open
        a = 360.0 * (i + 0.5) / n
        if 62.0 < a < 118.0:
            continue
        lx, ly = rr * _m14.cos(_m14.radians(a)), rr * _m14.sin(_m14.radians(a))
        _lbox(fr, lx, ly, FL, FL + 2.5, 2 * rr * _m14.sin(_m14.pi / n) + 0.12, 0.42, a - 90.0, "snow realm igloo collision")
    for sx in (-1.0, 1.0):                               # the tunnel's sides
        _lbox(fr, sx * 1.0, 3.95, FL, FL + 2.4, 0.36, 2.9, 0.0, "snow realm igloo collision")
    x, y = frame_pt(fr[0], fr[1], fr[2], 0.0, -0.3)
    xy_put(RUG, x, y, FL + 0.11, yaw=fr[2], scale=(2.4, 2.4, 1.0), app="cream", name="snow realm igloo fur")
    xy_put(A["LOW_TABLE"], x, y, FL + 0.1, yaw=fr[2], name="snow realm igloo table")
    for j, (path, looks, _w) in enumerate((BOTTLES[2],)):
        small(path, (x, y, FL + 0.1 + 0.45), fr[2] + 20.0, looks[k % len(looks)], "snow realm igloo champagne")
    for dx in (-0.25, 0.25):
        gx, gy = frame_pt(x, y, fr[2], dx, 0.2)
        small(GLASSES[2][0], (gx, gy, FL + 0.1 + 0.45), fr[2], GLASSES[2][1][0], "snow realm igloo glass")
    p.light((x, y, FL + 2.0), 900, 7, temp=2600, name="snow realm igloo lamp")
    mx, my = frame_pt(fr[0], fr[1], fr[2], 0.0, 4.9)
    p.light((mx, my, FL + 2.6), 500, 5, temp=2700, name="snow realm igloo door light")
    _feature("igloo", th, r, 3.7)
    SN["igloos"] += 1


def pine(th, r, scale, k):
    x, y = P(th, r)
    p.mesh(custom("cp_pine")["path"], (x, y, FL), yaw=(th * 53.0 + k * 41.0) % 360.0, scale=scale, name="snow realm pine")
    p.box((x, y, FL + 2.0), (0.7 * scale, 0.7 * scale, 4.0), yaw=th, name="snow realm pine collision")
    _feature("pine", th, r, 0.5 * scale)
    SN["pines"] += 1


def snowman(th, r, yl, k):
    put(custom("cp_snowman_a" if k % 2 == 0 else "cp_snowman_b"), th, r, FL + 0.05, yaw_local=yl, name="snow realm snowman")
    box_polar(th, r, FL, FL + 2.2, 1.3, 1.3, "snow realm snowman collision")
    _feature("snowman", th, r, 0.65)
    SN["snowmen"] += 1


def crystals(th, r, k):
    put(custom("cp_ice_crystals"), th, r, FL + 0.05, yaw_local=(k * 67.0) % 360.0, name="snow realm ice crystals")
    box_polar(th, r, FL, FL + 2.6, 1.1, 1.1, "snow realm ice crystals collision")
    light(th, r, FL + 1.2, 500, 5, color=(0.45, 0.8, 1.0), name="snow realm crystal glow")
    _feature("crystals", th, r, 0.8)
    SN["crystals"] += 1


def fire_lounge(th, r, label):
    put(custom("cp_fire_pit"), th, r, FL + 0.05, name="snow realm fire pit")
    box_polar(th, r, FL, FL + 0.5, 2.3, 2.3, "snow realm fire pit collision")
    x, y = P(th, r)
    effect("cp_firepit_fire", (x, y, FL + 0.3), yaw=0.0, name="snow realm fire")
    p.light((x, y, FL + 1.3), 2200, 12, color=(1.0, 0.55, 0.22), name="snow realm fire light")
    p.light((x, y, FL + 3.5), 900, 9, color=(1.0, 0.62, 0.3), name="snow realm fire light")
    for a in (0.0, 90.0, 180.0, 270.0):                # four sofas facing the fire, furs under them
        lx, ly = 3.35 * _m14.cos(_m14.radians(a)), 3.35 * _m14.sin(_m14.radians(a))
        fr = _frame(th, r, 0.0)
        sx, sy = frame_pt(fr[0], fr[1], fr[2], lx, ly)
        p.mesh(A["SOFA_NK"]["path"], (sx, sy, FL + 0.08), yaw=fr[2] + a + 90.0, name="snow realm lounge sofa")   # facing the fire
        rx, ry = frame_pt(fr[0], fr[1], fr[2], lx * 0.82, ly * 0.82)
        xy_put(RUG, rx, ry, FL + 0.12, yaw=fr[2] + a, scale=(1.4, 2.2, 1.0), app="cream", name="snow realm lounge fur")
    for a in (45.0, 135.0, 225.0, 315.0):              # side tables with drinks between the sofas
        fr = _frame(th, r, 0.0)
        tx, ty = frame_pt(fr[0], fr[1], fr[2], 3.6 * _m14.cos(_m14.radians(a)), 3.6 * _m14.sin(_m14.radians(a)))
        xy_put(TABLE_LOW, tx, ty, FL + 0.08, yaw=fr[2] + a, name="snow realm lounge table")
        small(GLASSES[0][0], (tx, ty, FL + 0.08 + 0.80), a, GLASSES[0][1][0], "snow realm lounge glass")   # bar_table_a: 0.8 m
    _feature("fire lounge", th, r, 4.4)
    SN["pits"] += 1


def hot_tub(th, r, k):
    put(custom("cp_hot_tub"), th, r, FL + 0.05, name="snow realm hot tub")
    L_, W_, t_ = 3.4, 2.5, 0.22
    fr = _frame(th, r, 0.0)
    for lx, ly, sx, sy in ((0.0, -(W_ - t_) / 2, L_, t_), (0.0, (W_ - t_) / 2, L_, t_), (-(L_ - t_) / 2, 0.0, t_, W_), ((L_ - t_) / 2, 0.0, t_, W_)):
        _lbox(fr, lx, ly, FL, FL + 1.0, sx, sy, 0.0, "snow realm hot tub collision")
    _lbox(fr, 0.0, 0.0, FL, FL + 0.21, L_ - 2 * t_, W_ - 2 * t_, 0.0, "snow realm hot tub floor collision")
    put(A["WATER"], th, r, FL + 0.05 + 0.78, scale=((L_ - 2 * t_) / 44.322, (W_ - 2 * t_) / 68.563, 1), name="snow realm hot tub water")
    x, y = P(th, r)
    effect("cp_tub_steam", (x, y, FL + 0.9), yaw=fr[2], name="snow realm hot tub steam")
    p.light((x, y, FL + 0.55), 700, 5, color=(0.3, 0.9, 1.0), name="snow realm hot tub glow")
    p.light((x, y, FL + 4.0), 800, 8, temp=3000, name="snow realm hot tub light")
    for dl in (-1.1, 1.1):                               # two loungers facing the tub, a champagne table between
        put(A["DECK_CHAIR"], th + _m14.degrees(dl / r), r + 4.3, FL + 0.08, yaw_local=0.0, app="white", name="snow realm lounger")
    put(A["LOW_TABLE"], th, r + 4.5, FL + 0.08, name="snow realm lounger table")
    tx, ty = P(th, r + 4.5)
    small(BOTTLES[2][0], (tx, ty, FL + 0.08 + 0.45), 10.0 * k, BOTTLES[2][1][k % len(BOTTLES[2][1])], "snow realm champagne")
    _feature("hot tub", th, r, 2.2)
    SN["tubs"] += 1


# ---- the layout (angles in deg, radii in m; the walk is r 420..426)
for k, (th, r) in enumerate(((-1.3, 416.4), (-1.3, 430.0))):
    snowman(th, r, 90.0, k)                       # greeting people from the Terrarium
# igloo village A
for k, (th, r, yl) in enumerate(((2.6, 427.6, 0.0), (5.9, 418.3, 180.0), (9.3, 427.6, 0.0))):
    igloo(th, r, yl, k)
# fire lounge 1
fire_lounge(14.5, 423.0, "west")
# the Ice Bar
IB_TH, IB_R = 22.5, 428.2
for k, th in enumerate((IB_TH - 0.94, IB_TH, IB_TH + 0.94)):
    put(custom("cp_ice_bar"), th, IB_R, FL + 0.05, yaw_local=0.0, name="snow realm ice bar")
    box_polar(th, IB_R, FL, FL + 1.18, 7.1, 1.15, "snow realm ice bar collision")
    light(th, IB_R, FL + 4.2, 1200, 10, color=(0.35, 0.72, 1.0), name="snow realm ice bar light")
_shelves = []
for k in range(6):
    th = IB_TH + _m14.degrees((k - 2.5) * 2.02 / 430.9)
    put(CAB_BOTTOM, th, 430.9, FL + 0.05, yaw_local=0.0, anchor=(-1.0, 0.0, 0.0), name="snow realm back bar")
    _shelves.append(put(CAB_TOP, th, 430.9, FL + 1.05, yaw_local=0.0, anchor=(-1.0, 0.0, 0.0), name="snow realm back bar shelves"))
box_polar(IB_TH, 430.95, FL, FL + 2.9, 12.3, 0.7, "snow realm back bar collision")
_sn_bottles = 0
for u, oid in enumerate(_shelves):
    fr_ = frame_of(oid)
    rnd_ = random.Random(1500 + u)
    for i, bx in enumerate(BAY_X):
        levels = LEVELS_ODD if i % 2 == 0 else LEVELS_EVEN
        for lv_i, lv in enumerate(levels):
            path, looks, _w = BOTTLES[rnd_.randrange(len(BOTTLES))]
            small(path, at_local(fr_, bx, SHELF_Y, lv + 0.003), fr_[1] + rnd_.uniform(-25.0, 25.0),
                  looks[rnd_.randrange(len(looks))], "snow realm back bar bottle")
            _sn_bottles += 1
for k in range(9):                                     # stools along the ice counter
    th = IB_TH + (k - 4) * 0.3
    put(BAR_STOOL, th, IB_R - 1.35, FL + 0.08, name="snow realm bar stool")
    if k % 2 == 0:
        x_, y_ = P(th, IB_R - 0.25)
        small(GLASSES[k % len(GLASSES)][0], (x_, y_, FL + 0.05 + 1.12 + 0.002), k * 40.0, GLASSES[k % len(GLASSES)][1][0],
              "snow realm ice bar glass")
for k, th in enumerate((IB_TH - 1.6, IB_TH, IB_TH + 1.6)):  # tall tables in front of the bar
    put(TABLE_TALL, th, 423.4, FL + 0.08, app="cyan", name="snow realm bar table")
    for dl in (-0.75, 0.75):
        put(BAR_STOOL, th + _m14.degrees(dl / 423.4), 423.4, FL + 0.08, name="snow realm bar stool")
crystals(IB_TH - 2.05, 428.4, 0)
crystals(IB_TH + 2.05, 428.4, 1)
sign_polar("ICE BAR", IB_TH, 431.6, FL + 5.4, 3.0, app=GLOW, facing="in", name="snow realm ice bar sign")
light(IB_TH, 427.0, FL + 2.8, 900, 8, temp=3200, name="snow realm ice bar warm light")
_feature("ice bar", IB_TH, 428.6, 11.0)
# the hot springs along the glass
for k, th in enumerate((28.2, 30.9, 33.6)):
    hot_tub(th, 416.9, k)
# igloo village B
for k, (th, r, yl) in enumerate(((37.3, 418.3, 180.0), (40.6, 427.6, 0.0), (44.0, 418.3, 180.0))):
    igloo(th, r, yl, 3 + k)
# fire lounge 2
fire_lounge(47.6, 424.4, "east")
for k, (th, r) in enumerate(((50.0, 416.4), (50.0, 430.0))):
    snowman(th, r, -90.0, k + 1)                  # greeting people from the Arms Market
# more snowmen along the walk
for k, (th, r, yl) in enumerate(((4.3, 421.0, 90.0), (7.7, 426.8, -90.0), (17.6, 420.6, 0.0), (26.6, 425.9, 180.0),
                                 (35.0, 421.9, 0.0), (38.9, 427.2, -90.0), (42.3, 422.0, 90.0), (45.0, 427.6, 0.0))):
    snowman(th, r, yl, k)
# ice crystals round the realm
for k, (th, r) in enumerate(((0.6, 420.1), (11.9, 415.6), (17.9, 430.2), (27.0, 420.6), (35.2, 430.3), (46.0, 419.6))):
    crystals(th, r, k + 2)
# the pines: groves against the mountains and along the glass (small enough not to reach it)
PINES = [(0.9, 430.6, 1.1), (4.6, 431.0, 1.25), (7.6, 430.9, 1.15), (11.0, 431.2, 1.3), (13.4, 431.0, 1.2),
         (16.2, 430.8, 1.0), (18.6, 431.2, 1.25), (26.4, 431.1, 1.2), (28.5, 431.0, 1.3), (31.5, 430.8, 1.1),
         (34.2, 431.1, 1.25), (36.6, 430.9, 1.2), (38.9, 431.2, 1.0), (42.4, 430.8, 1.3), (45.1, 431.0, 1.15),
         (49.4, 430.8, 1.05), (1.0, 415.2, 0.8), (3.6, 414.8, 0.85), (8.0, 415.0, 0.9), (13.0, 415.0, 0.85),
         (16.0, 415.2, 0.8), (19.2, 415.0, 0.9), (25.8, 415.0, 0.85), (35.6, 415.0, 0.8), (39.0, 414.9, 0.85),
         (42.4, 415.1, 0.9), (46.0, 415.2, 0.85), (49.6, 415.0, 0.8), (2.2, 433.2, 1.4), (6.2, 433.4, 1.45),
         (9.9, 433.3, 1.35), (14.9, 433.4, 1.5), (20.3, 433.5, 1.4), (24.8, 433.4, 1.45), (29.9, 433.3, 1.35),
         (33.0, 433.5, 1.5), (37.8, 433.3, 1.4), (41.4, 433.4, 1.45), (44.1, 433.5, 1.35), (48.0, 433.3, 1.5)]
for k, (th, r, sc) in enumerate(PINES):
    pine(th, r, sc, k)
# giant snowflakes under the stars, each with its own blue light
for k in range(12):
    th = -0.5 + 4.5 * k
    r = 419.0 if k % 2 == 0 else 428.5
    z = FL + 13.5 + 2.5 * (k % 3)
    put(custom("cp_snowflake_orn"), th, r, z, yaw_local=90.0, scale=1.4, name="snow realm snowflake")
    light(th, r, z - 1.0, 900, 9, color=(0.55, 0.85, 1.0), name="snow realm snowflake light")
    SN["flakes"] += 1
# the sign over the realm, twice
for th in (6.0, 45.5):
    sign_polar("SNOW REALM", th, 431.9, FL + 11.5, 4.2, app=GLOW, facing="in", name="snow realm sign")
    light(th, 428.0, FL + 12.0, 1500, 12, temp=6500, name="snow realm sign light")
# moonlight from high up, a blue fill near the snow, warm lanterns along the walk
for k in range(18):
    th = SN_A0 + 1.5 + 3.0 * k
    light(th, 424.0, FL + 19.0, 2400, 24, temp=7600, name="snow realm moonlight")
    SN["lights"] += 1
for k in range(9):
    light(SN_A0 + 3.0 + 6.0 * k, 424.0, FL + 3.0, 600, 12, color=(0.45, 0.65, 1.0), name="snow realm blue fill")
    SN["lights"] += 1
for k in range(24):
    th = SN_A0 + 1.2 + 2.25 * k
    r = SN_PATH[0] + 0.3 if k % 2 == 0 else SN_PATH[1] + 1.0
    light(th, r, FL + 0.6, 380, 6, temp=2600, name="snow realm lantern light")
    SN["lights"] += 1
# the snowfall: 17 emitters, 24 m long and 22.6 m across, 20.5 m up, end to end along the walk
for k in range(17):
    th = SN_A0 + (k + 0.5) * (SN_A1 - SN_A0) / 17.0
    x, y = P(th, 424.5)
    effect("cp_snowfall", (x, y, FL + 20.5), yaw=th + 90.0, name="snow realm snowfall")
    SN["snowfall"] += 1

sector("L10", "Snow Realm", "ring", a0=SN_A0, a1=SN_A1, r0=410.5, r1=438.5, z0=ZL - 2.0, z1=ZL + 24.0)
# first match wins: L10 goes before LX (ring L's unbuilt stretch, the whole ring), which would otherwise claim it
_l10 = SECTORS.pop()
assert _l10["id"] == "L10"
_lx = next(i for i, s_ in enumerate(SECTORS) if s_["id"] == "LX")
SECTORS[_lx:_lx] = [_l10]
_sp = P(SN_A0 + 1.2, 424.5)
NEW_POINTS["snow_realm"] = (_sp[0], _sp[1], FL + 0.05, SN_A0 + 1.2)        # heading: along the ring, CCW
R15_LAYOUT["snow"] = {"a0": SN_A0, "a1": SN_A1, "floor": FL, "height": SN_H, "walk": list(SN_PATH), "features": SN_FEATURES,
                      "doors": {"terrarium": SN_A0, "arms_market": SN_A1, "radii": list(DOOR_L[:2]), "height": DOOR_L[2]},
                      "counts": dict(SN), "bottles": _sn_bottles}
_log14("snow realm: %s, %d back-bar bottles, end walls replaced (%s pieces), posters moved, 18 snow wedges, 9 mountain wedges" % (
    SN, _sn_bottles, "+".join(str(n) for n in _gone_sn)))
