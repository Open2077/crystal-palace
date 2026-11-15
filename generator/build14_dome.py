# build14_dome (exec'd by build14.py): THE HEAD ADMIN DOME'S SERVER ROOM AND MONITORING OFFICE.
#   * the server room (T2S): a round platform (r 10.4) on top of the two lift shafts (their roofs at 4433.95), glass
#     all round, 6.2 m to a dark ceiling under the dome's cap; inside, four rows of red-lit server racks (68,
#     cp_server_rack: smoked-glass doors, red LEDs) either side of a command aisle with the command desk (three
#     screens) and the Arasaka control panel; red light everywhere. A curved staircase (40 steps of 0.2 m, glass
#     railings both sides) climbs round the outside of the platform from beside the Grand Lift's exit to a landing at
#     its door; four columns carry the platform; its underside glows red over the dome.
#   * the monitoring office (T2M) in the dome itself, west: a curved video wall of lit screens, one per sector of the
#     palace, each with the sector's id and name under it, four operator desks with three screens each. The live
#     staff monitor (crystal_palace: who is in which sector, refreshed every few seconds) runs for staff at the
#     operations desk or anywhere with /cp_monitor.
p.folder("CP T2 Server Room", "#C8102E")
SRV_Z = SH_Z1 + 0.06
SRV_R = 10.4
SRV_CEIL = SRV_Z + 6.2
assert SRV_CEIL < DOME_CAP_Z - 0.6, SRV_CEIL
assert DOME_R ** 2 - (SRV_CEIL - ADMIN_Z) ** 2 > (SRV_R + 0.5) ** 2      # the glass sphere clears the room's top edge
SRV_DOOR_TH, SRV_DOOR_W, SRV_DOOR_H = 13.0, 2.4, 2.45      # r17: a real door's height (r15, r16: 3.0)
RED = (1.0, 0.07, 0.05)
DM = {"racks": 0, "steps": 0, "rails": 0, "screens": 0, "desks": 0}


def arc_wall_n(a0, a1, r, z0, rows, face_out, step, app="default", name="wall", collision=True, coll_top=None):
    """arc_wall in pieces of at most `step` degrees (arc_wall's 1.61 deg pieces suit the rings, not a 10 m room)."""
    n = max(1, int(_m14.ceil((a1 - a0) / step - 1e-9)))
    for i in range(n):
        s0, s1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        o = outw((s0 + s1) / 2.0)
        f = (o[0], o[1]) if face_out else (-o[0], -o[1])
        chord_wall(P(s0, r), P(s1, r), z0, rows, f, app=app, name=name, collision=collision, coll_top=coll_top)


# ---- what makes way: the old console and the west lounge (the monitoring office takes the west), the palms where
# the staircase climbs (-20) and the desks go (155), the cap's light (inside the server room now)
_dome_gone = []
for _k, _o in list(p.added.items()):
    _nm = _o.get("Name") or ""
    if _nm in ("dome console", "dome console chair", "dome console screen", "dome lounge sofa", "dome lounge table", "dome lounge rug"):
        _dome_gone.append(_k)
    elif _nm in ("palm", "planter"):
        _pos = _o["Transform"]["Position"]
        if abs(_pos["Z"] - ADMIN_Z) < 2.5:
            for _th in (155.0, -20.0):
                _x, _y = P(_th, 14.0)
                if _m14.hypot(_pos["X"] - _x, _pos["Y"] - _y) < 1.5:
                    _dome_gone.append(_k)
for _k, _c in list(p.collisions.items()):
    if _c["Name"] == "dome console collision":
        _dome_gone.append(_k)
for _k, _e in list(p.elements.items()):
    if (_e.get("Name") or "") in ("dome console glow",) or ((_e.get("Name") or "") == "dome cap light"):
        _dome_gone.append(_k)
assert len(_dome_gone) >= 16, len(_dome_gone)
for _k in _dome_gone:
    p.delete(_k)

# ---- the platform: floor, underside, collision, four columns
polar_disc(SRV_Z, SRV_R, "darkgrey_ep1", True, "server room floor", r_mid=3.0)
polar_disc(SRV_Z - 0.3, SRV_R, "matte", False, "server room underside", r_mid=3.0)
for _k in range(24):
    _mm = -180.0 + 15.0 * (_k + 0.5)
    box_polar(_mm, SRV_R / 2.0, SRV_Z - 0.3, SRV_Z, chord(SRV_R, 15.0) + 0.1, SRV_R, "server room floor collision")
for _th in (45.0, 135.0, -135.0, -45.0):
    _x, _y = P(_th, 9.6)
    xy_put(PILASTER, _x, _y, ADMIN_Z, yaw=_th, scale=(0.45 / 1.04, 0.45 / 2.004, (SRV_Z - 0.3 - ADMIN_Z) / 4.001), name="server room column")
    p.box((_x, _y, (ADMIN_Z + SRV_Z) / 2.0), (0.45, 0.45, SRV_Z - ADMIN_Z), yaw=_th, name="server room column collision")
for _k in range(8):                                    # the red glow under the platform
    light(-157.5 + 45.0 * _k, 9.0, SRV_Z - 1.0, 900, 8, color=RED, name="server room underglow")

# ---- the room: glass round it, the door to the landing, a dark ceiling with lines of light
_d_half = _m14.degrees(SRV_DOOR_W / 2.0 / SRV_R)
_dlo, _dhi = SRV_DOOR_TH - _d_half, SRV_DOOR_TH + _d_half
arc_wall_n(_dhi, _dlo + 360.0, SRV_R, SRV_Z, [(GLASS, SRV_CEIL - SRV_Z)], False, 10.0, name="server room glass", coll_top=SRV_CEIL)
_n0_14 = len(p.added)
arc_wall_n(_dlo, _dhi, SRV_R, SRV_Z + SRV_DOOR_H, [(A["AR_WALL"], SRV_CEIL - SRV_Z - SRV_DOOR_H)], False, 7.0, name="server room lintel",
           collision=False)
_o14d = outw(SRV_DOOR_TH)
DOORWAYS.append({"src": "server room", "name": "server room", "pa": P(_dlo, SRV_R), "pb": P(_dhi, SRV_R), "z0": SRV_Z,
                 "h": SRV_DOOR_H, "face": (_o14d[0], _o14d[1]), "ids": _new_ids(_n0_14)})
polar_disc(SRV_CEIL, SRV_R, "matte", False, "server room ceiling", r_mid=3.0)
for _k in range(24):
    _mm = -180.0 + 15.0 * (_k + 0.5)
    box_polar(_mm, SRV_R / 2.0, SRV_CEIL, SRV_CEIL + 0.5, chord(SRV_R, 15.0) + 0.1, SRV_R, "server room ceiling collision")
for _y in (-5.3, 5.3):                                # light lines over the two hot aisles, red
    xy_put(ORB_LIGHT, CX, CY + _y, SRV_CEIL - 0.02, scale=(15.0 / 6.17, 0.3 / 6.0, 1), anchor=(3.085, -3.0, -0.061),
           app="default", name="server room light line")
xy_put(ORB_LIGHT, CX, CY, SRV_CEIL - 0.02, scale=(16.0 / 6.17, 1.2 / 6.0, 1), anchor=(3.085, -3.0, -0.061), app="default",
       name="server room light line")

# ---- the racks: four rows either side of the command aisle (y -3.6..3.6); the inner rows face the aisle, the outer
# rows face the glass (the hot aisles between them)
RACK = custom("cp_server_rack")
_rows = [(+3.6 + 0.575, 180.0), (-3.6 - 0.575, 0.0), (+7.0 - 0.575, 0.0), (-7.0 + 0.575, 180.0)]
SRV_ROWS = []
for _yc, _yaw in _rows:
    _far = abs(_yc) + 0.575
    _half = _m14.sqrt(SRV_R ** 2 - _far ** 2) - 1.4
    _n = int(2 * _half / 0.82)
    _x0 = -(_n - 1) * 0.82 / 2.0
    for _i in range(_n):
        p.mesh(RACK["path"], (CX + _x0 + 0.82 * _i, CY + _yc, SRV_Z), yaw=_yaw, name="server rack")
        DM["racks"] += 1
    p.box((CX, CY + _yc, SRV_Z + 1.2), (_n * 0.82, 1.15, 2.4), name="server rack collision")
    for _i in range(0, _n, 3):
        p.light((CX + _x0 + 0.82 * _i, CY + _yc + (-1.4 if _yc > 0 else 1.4) * (1 if abs(_yc) < 5 else -1), SRV_Z + 2.8), 600, 5,
                color=RED, name="server room red light")
    SRV_ROWS.append({"y": round(_yc, 3), "yaw": _yaw, "racks": _n, "x": [round(_x0, 3), round(-_x0, 3)]})
# the command aisle: the command desk (three screens, a corporate chair), the Arasaka control panel, a red rug
_cdx, _cdy = CX - 4.2, CY
xy_put(RUG, _cdx + 2.6, _cdy, SRV_Z + 0.005, scale=(4.6, 2.2, 1.0), app="Red_kts_pattern", name="server room rug")
xy_put(DESK_C, _cdx, _cdy, SRV_Z, yaw=90.0, name="server room command desk")      # its user on the west, facing the door
p.box((_cdx, _cdy, SRV_Z + 0.4), (1.6, 2.8, 0.8), name="server room command desk collision")
xy_put(CHAIR_CORPO, _cdx - 1.2, _cdy, SRV_Z, yaw=-90.0, name="server room command chair")
for _dy in (-0.75, 0.0, 0.75):
    xy_put(MONITOR, _cdx - 0.25, _cdy + _dy, SRV_Z + 0.81 + 0.21, yaw=-90.0, name="server room command screen")
DM["desks"] += 1
xy_put(CONSOLE, CX + 2.5, CY, SRV_Z, yaw=90.0, anchor=(-2.25, 0.0, 0.0), name="server room control panel")
p.box((CX + 2.0, CY, SRV_Z + 0.65), (1.1, 4.6, 1.3), name="server room control panel collision")
for _dy in (-1.2, 1.2):
    xy_put(CHAIR_CORPO, CX + 0.9, CY + _dy, SRV_Z, yaw=-90.0, name="server room panel chair")
p.light((_cdx, _cdy, SRV_Z + 3.0), 800, 6, temp=5200, name="server room desk light")
p.light((CX + 2.0, CY, SRV_Z + 3.0), 800, 6, color=(1.0, 0.2, 0.15), name="server room panel light")
plate_text("SERVER ROOM", CX + 7.6, CY, SRV_Z + 3.45, -90.0, scale=1.4, app=GLOW, name="server room sign")
plate_text("ARASAKA", CX - 8.9, CY, SRV_Z + 3.2, -90.0, scale=2.0, app="moth_bar_red", name="server room sign")

# ---- the staircase: 40 steps of 0.2 m round the platform (r 10.7..13.0), from -56 deg up to the landing at its door
ST_N, ST_RISE, ST_R0, ST_R1 = 40, (SRV_Z - ADMIN_Z) / 40.0, 10.7, 13.0
ST_DA = _m14.degrees(0.32 / ((ST_R0 + ST_R1) / 2.0))
ST_A0 = -56.0
ST_A1 = ST_A0 + ST_N * ST_DA
for _s in range(1, ST_N + 1):
    _a0, _a1 = ST_A0 + (_s - 1) * ST_DA, ST_A0 + _s * ST_DA
    _z = ADMIN_Z + ST_RISE * _s
    polar_tile(_a0, _a1, ST_R0, ST_R1, _z, "floor", "darkgrey_ep1", "server room stair tread", collision=(_z - 0.3, _z))
    polar_tile(_a0, _a1, ST_R0, ST_R1, _z - 0.3, "dark", "dim", "server room stair underside")
    _mm = (_a0 + _a1) / 2.0
    for _r, _out in ((ST_R1, False), (ST_R0, True)):
        _o = outw(_mm)
        _f = (_o[0], _o[1]) if _out else (-_o[0], -_o[1])
        chord_wall(P(_a0, _r), P(_a1, _r), _z, [(GLASS_RAIL, RAIL_H)], _f, name="server room stair railing", coll_top=_z + RAIL_H + 0.1)
        DM["rails"] += 1
    if _s % 4 == 0:
        light(_mm, (ST_R0 + ST_R1) / 2.0, _z + 0.25, 260, 3, color=RED, name="server room stair light")
    DM["steps"] += 1
_land_a0, _land_a1 = ST_A1, _dhi + 1.5
polar_tile(_land_a0, _land_a1, SRV_R - 0.05, ST_R1, SRV_Z, "floor", "darkgrey_ep1", "server room landing", collision=(SRV_Z - 0.3, SRV_Z))
polar_tile(_land_a0, _land_a1, SRV_R - 0.05, ST_R1, SRV_Z - 0.3, "dark", "dim", "server room landing underside")
arc_wall_n(_land_a0, _land_a1, ST_R1, SRV_Z, [(GLASS_RAIL, RAIL_H)], False, 6.0, name="server room landing railing", coll_top=SRV_Z + RAIL_H + 0.1)
_t1 = tang(_land_a1)
chord_wall(P(_land_a1, SRV_R), P(_land_a1, ST_R1), SRV_Z, [(GLASS_RAIL, RAIL_H)], (-_t1[0], -_t1[1]), name="server room landing railing",
           coll_top=SRV_Z + RAIL_H + 0.1)
# the signs stay where they hung over the r15 door (3.0 m): on the wall over the real door now
plate_polar("SERVER ROOM", SRV_DOOR_TH, SRV_R + 0.12, SRV_Z + 3.55, facing="out", scale=1.1, app=GLOW, name="server room door sign")
plate_polar("STAFF ONLY", SRV_DOOR_TH, SRV_R + 0.12, SRV_Z + 3.18, facing="out", scale=0.8, app="moth_bar_red",
            name="server room door sign")
light(SRV_DOOR_TH, 11.6, SRV_Z + 3.4, 700, 6, color=RED, name="server room door light")
_sp = P(SRV_DOOR_TH, SRV_R - 1.0)
NEW_POINTS["server_room"] = (_sp[0], _sp[1], SRV_Z + 0.05, SRV_DOOR_TH + 90.0)   # facing the hub
R15_LAYOUT["server_room"] = {"z": SRV_Z, "r": SRV_R, "ceiling": SRV_CEIL, "door": [_dlo, _dhi, SRV_DOOR_H], "rows": SRV_ROWS,
                             "stairs": {"a0": ST_A0, "a1": ST_A1, "r": [ST_R0, ST_R1], "steps": ST_N, "rise": ST_RISE},
                             "landing": [_land_a0, _land_a1], "command_desk": [_cdx, _cdy, SRV_Z]}

# =============================================================================================== the monitoring office
p.folder("CP T2 Monitoring office", "#4FA3FF")
MO_A0, MO_A1, MO_R = 116.0, 204.0, 16.7
# the sectors it shows: the new ones first go in (the server room and this office, before the dome's own)
_t2 = next(i for i, s_ in enumerate(SECTORS) if s_["id"] == "T2")
SECTORS[_t2:_t2] = [dict(id="T2S", name="Server Room", kind="cyl", x=CX, y=CY, r=SRV_R + 0.4, z0=SRV_Z - 1.0, z1=SRV_CEIL + 0.5, guard="dome"),
                    dict(id="T2M", name="Monitoring office", kind="ring", a0=MO_A0, a1=MO_A1, r0=11.0, r1=DOME_R + 0.6, z0=ADMIN_Z - 1.0,
                         z1=ADMIN_Z + 8.0, guard="dome")]
_names = {}
for s_ in SECTORS:       # an id may cover several boxes (CD: six round the shafts), always under one name
    assert _names.setdefault(s_["id"], s_["name"]) == s_["name"], s_["id"]
MO_SECTORS = [s_ for i_, s_ in enumerate(SECTORS) if s_["id"] not in [q["id"] for q in SECTORS[:i_]]]   # one screen per id
_SCR_W, _SCR_H, _PITCH_U, _PITCH_Z, _Z0 = 1.12, 0.63, 1.24, 0.95, ADMIN_Z + 0.7
_cols = int(_m14.floor(_m14.radians(MO_A1 - MO_A0) * MO_R / _PITCH_U))
_rows_n = int(_m14.ceil(len(MO_SECTORS) / float(_cols)))
assert _rows_n <= 6, (_rows_n, _cols, len(MO_SECTORS))
assert DOME_R ** 2 - (_Z0 + (_rows_n - 1) * _PITCH_Z + _SCR_H - ADMIN_Z) ** 2 > (MO_R + 0.1) ** 2, "the top row meets the glass"
_span = _cols * _PITCH_U / MO_R
_th0 = (MO_A0 + MO_A1) / 2.0 - _m14.degrees(_span) / 2.0
arc_wall_n(MO_A0 - 1.0, MO_A1 + 1.0, MO_R + 0.18, ADMIN_Z, [(A["AR_WALL"], _Z0 + _rows_n * _PITCH_Z - ADMIN_Z + 0.2)], False, 4.0,
           app="default", name="monitoring wall", collision=True)
_LETTERS = set("abcdefghijklmnopqrstuvwxyz0123456789- ")
MO_SCREENS = []
for _i, _s in enumerate(MO_SECTORS):
    _c, _r = _i % _cols, _i // _cols
    _th = _th0 + _m14.degrees((_c + 0.5) * _PITCH_U / MO_R)
    _z = _Z0 + (_rows_n - 1 - _r) * _PITCH_Z
    put(SCREEN, _th, MO_R, _z + 0.22, yaw_local=0.0, scale=(_SCR_W / 1.5, 1, _SCR_H), anchor=(-0.75, 0.05, 0),
        app="default_dim", name="monitoring screen")
    _x, _y = P(_th, MO_R - 0.04)
    # two lines under each screen: the sector's id, and its name cut at a word (at most 22 letters)
    _words, _name = "".join(ch for ch in _s["name"].lower() if ch in _LETTERS).split(), ""
    for _w in _words:
        if len((_name + " " + _w).strip()) > 22:
            break
        _name = (_name + " " + _w).strip()
    plate_text(_s["id"], _x, _y, _z + 0.105, _th + 90.0, scale=0.34, app=GLOW, name="monitoring label")
    plate_text(_name.upper(), _x, _y, _z + 0.02, _th + 90.0, scale=0.2, app=GLOW, name="monitoring label")
    MO_SCREENS.append({"id": _s["id"], "th": round(_th, 3), "z": round(_z + 0.22, 3), "label": _name.upper()})
    DM["screens"] += 1
plate_polar("PALACE OPERATIONS", (MO_A0 + MO_A1) / 2.0, MO_R - 0.05, _Z0 + _rows_n * _PITCH_Z + 0.08, facing="in", scale=0.9, app=GLOW,
            name="monitoring sign")
for _k in range(9):
    light(MO_A0 + 4.0 + 10.0 * _k, 15.2, ADMIN_Z + 3.0, 650, 7, color=(0.45, 0.72, 1.0), name="monitoring wall glow")
# four operator desks facing the wall, three screens each; the middle-left one is the operations desk
MO_DESKS = []
for _k, _th in enumerate((141.0, 153.0, 165.0, 177.0)):
    put(DESK_C, _th, 14.2, ADMIN_Z, yaw_local=0.0, name="monitoring desk")
    box_polar(_th, 14.2, ADMIN_Z, ADMIN_Z + 0.8, 2.8, 1.6, "monitoring desk collision")
    put(CHAIR_CORPO, _th, 13.0, ADMIN_Z, yaw_local=180.0, name="monitoring chair")
    for _dx in (-0.75, 0.0, 0.75):
        put(MONITOR, _th, 13.95, ADMIN_Z + 0.81 + 0.21, yaw_local=180.0, lx=_dx, name="monitoring desk screen")
    p.light((P(_th, 13.8)[0], P(_th, 13.8)[1], ADMIN_Z + 2.6), 500, 5, temp=5600, name="monitoring desk light")
    _dx_, _dy_ = P(_th, 13.6)
    MO_DESKS.append({"th": _th, "x": round(_dx_, 3), "y": round(_dy_, 3), "z": ADMIN_Z})
    DM["desks"] += 1
put(RUG, 159.0, 13.8, ADMIN_Z + 0.004, scale=(9.5, 2.6, 1.0), app="dark_grey", name="monitoring rug")
NEW_POINTS["monitor_desk"] = (MO_DESKS[1]["x"], MO_DESKS[1]["y"], ADMIN_Z + 0.05, 153.0 + 90.0)
R15_LAYOUT["monitoring"] = {"a0": MO_A0, "a1": MO_A1, "r": MO_R, "cols": _cols, "rows": _rows_n, "screens": MO_SCREENS,
                            "desks": MO_DESKS, "operations_desk": NEW_POINTS["monitor_desk"]}
_log14("dome: %d old pieces out; server room %s; monitoring wall %d x %d for %d sectors" % (len(_dome_gone), DM, _cols, _rows_n,
                                                                                         len(MO_SECTORS)))
