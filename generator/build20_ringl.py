# build20_ringl (exec'd by build20.py; design frame): E. THE MEDBAY, THE PALACE CORE, THE CREW QUARTERS.
#
# Ring L's empty stretch past the Food Hall (129..210 deg; probed in NCWE Studio: no hull inside it from 130 to 186 deg,
# so no cut boxes), reached through a new doorway in the Food Hall's end wall:
#   MB  Medbay        129..141  6 m high: reception (the station's hologram, a Trauma display), a waiting lounge, a ward
#                               of ten hospital beds (IV pumps, carts, monitors), three treatment beds, the pharmacy.
#                               The resource patches up whoever walks in (crystal_palace: medbay).
#   RC  The Palace Core 141..171  21.5 m high: the station's reactor (NCX's Cynosure core, its pipes, cables and fan
#                               ring, scaled 0.26) behind a glass barrier, the steam at its foot, four generators, wall
#                               fans that turn, server racks, the engineering control desks with screens.
#   CQ  Crew quarters 171..186  staff only (guard "crew": moved back to the Sky Deck): a corridor and 20 cabins: two
#                               beds, a locker, a desk.
# The ring past 186 stays unbuilt behind the crew quarters' end wall.
p.folder("CP Ring L crew deck (r20)", "#E85D5D")
RL20 = R20_LAYOUT["ring_l"]
MB_A0, MB_A1, RC_A1, CQ_A1 = 129.0, 141.0, 171.0, 186.0
MB_H, RC_H, CQ_H = 6.0, 21.5, HZ_N
RL20.update({"medbay": [MB_A0, MB_A1], "core": [MB_A1, RC_A1], "crew": [RC_A1, CQ_A1]})

# ---- the Food Hall's end wall gets a doorway (its painting moves beside it)
_gone_end = 0
for _oid in ids_named(p.added, "food hall end wall") + ids_named(p.collisions, "food hall end wall collision"):
    p.delete(_oid)
    _gone_end += 1
assert _gone_end >= 2, _gone_end
partition(MB_A0, FL, MB_H, 12.0, door=(420.5, 428.5, 4.0), name="medbay entrance wall")
for _nm in ("L8 Food Hall painting", "L8 Food Hall painting frame", "L8 Food Hall picture light"):
    for _tbl in (p.added, p.elements):
        for _oid in ids_named(_tbl, _nm, lambda o: at_polar(o, 128.5, 129.2, 423.0, 425.0)):
            _x, _y, _z = obj_pos(_tbl[_oid])
            _th, _r = polar20(_x, _y)
            _nx, _ny = P(_th, 416.4)
            _tbl[_oid]["Transform"]["Position"]["X"], _tbl[_oid]["Transform"]["Position"]["Y"] = round(_nx, 4), round(_ny, 4)
# ---- the rooms' shells and walls
shell(FL, MB_A0, MB_A1, "mikoshi_white", ceiling="light", height=MB_H, name="medbay")
shell(FL, MB_A1, RC_A1, lambda m, r: "mikoshi_black" if 421.0 <= r < 428.0 else "default", ceiling="light", height=RC_H,
      name="core hall")
shell(FL, RC_A1, CQ_A1, lambda m, r: "mikoshi_red" if 421.0 <= r < 425.0 else "mikoshi_white", ceiling="villa", height=CQ_H,
      rows=HROWS_N, name="crew quarters")
partition(MB_A1, FL, RC_H, MB_H, door=(420.5, 428.5, 5.0), name="core entrance wall")
partition(RC_A1, FL, CQ_H, RC_H, door=(421.0, 425.0, 2.8), name="crew quarters entrance wall")
radial_wall(CQ_A1, FL, CQ_H, -1, name="crew quarters end wall")
WHITE20, CYAN20, RED20, AMBER20 = (0.85, 0.92, 1.0), (0.35, 0.85, 1.0), (1.0, 0.08, 0.06), (1.0, 0.62, 0.25)

# =============================================================================================== the Medbay
MBR = {}
HOSP_BED20 = B + "decoration\\furniture\\bedroom\\neomilitary_single_bed\\neomilitary_single_bed_a.mesh"   # 1.35 x 2.44
TREAT_BED20 = B + "decoration\\furniture\\lab\\lab_bed\\lab_bed_a.mesh"                                  # 0.92 x 3.0 from y 0
IV_PUMP20 = "ep1\\environment\\decoration\\unique\\quest\\q307\\hospital_iv\\hospital_iv_pump.ent"          # pivot 0.93 up
CART20 = B + "decoration\\furniture\\lab\\medical_cart\\medical_cart_a.mesh"
CABINET20 = B + "decoration\\furniture\\lab\\lab_cabinet_01\\lab_cabinet_01_%s.mesh"                       # x -2..0.1, front -Y
MEDKIT20 = B + "decoration\\medical\\accessories\\medkit\\medkit_a_stationary_base.mesh"                   # back on y 0
LAB_SCREEN20 = B + "decoration\\furniture\\lab\\workstation\\workstation_b.mesh"                            # 1.77 wide, 1.43..2.41 up
TRAUMA20 = "ep1\\environment\\decoration\\exhibition\\display_case\\display_case_projector_a.mesh"
COUNTER20 = B + "decoration\\furniture\\lab\\lab_table\\lab_table_c.mesh"                                    # 2.26 x 0.88 x 1.18
# reception: a counter facing the doorway, its screen, the Trauma display, the hologram; the waiting lounge by the glass
pp20(COUNTER20, 131.2, 431.6, FL, yaw_local=0.0, app="stainless_steel", name="medbay reception counter")
box20(131.2, 431.6, FL, FL + 1.18, 2.3, 0.9, "medbay reception counter collision")
pp20(LAB_SCREEN20, 131.2, 432.4, FL - 0.35, yaw_local=0.0, name="medbay reception screen")
pp20(TRAUMA20, 130.2, 433.6, FL, yaw_local=0.0, app="trauma", name="medbay trauma display")
lounge_view(131.0, 416.5, FL, "medbay waiting")
_G20h = _obbs20()                  # the new rooms' floors and furniture count for the holograms' spots
hologram20("MB Medbay", [P(132.1, 429.6), P(132.4, 429.6)], FL, "Crystal Palace hologram")     # by the reception, off the aisle
# the ward: six hospital beds head to the outer wall, an IV pump and a cart by each, a monitor and a medkit over it
_ward = [132.4 + 0.8 * k for k in range(10)]
for _k, _th in enumerate(_ward):
    pp20(HOSP_BED20, _th, R_OUT - 1.32, FL, yaw_local=180.0, app="hospital", name="medbay bed")
    box20(_th, R_OUT - 1.3, FL, FL + 0.62, 1.4, 2.5, "medbay bed collision")
    ent20(IV_PUMP20, _th, R_OUT - 1.0, FL + 0.93, yaw_local=180.0, lx=1.05, name="medbay iv pump")
    pp20(CART20, _th, R_OUT - 2.2, FL, yaw_local=180.0, lx=-1.15, name="medbay cart")
    put(SCREEN, _th, R_OUT - 0.12, FL + 1.75, lx=0.0, scale=(1.2 / 1.5, 1, 0.7), anchor=(-0.75, 0.05, 0), name="medbay monitor")
    pp20(MEDKIT20, _th, R_OUT - 0.01, FL + 1.1, yaw_local=0.0, lx=1.6, name="medbay medkit")
    light(_th, R_OUT - 1.8, FL + MB_H - 0.5, 700, 5.5, temp=5600, name="medbay ward light")
# treatment: three treatment beds on the glass side, a screen and a cart at each
for _th in (133.5, 135.9, 138.3):
    pp20(TREAT_BED20, _th, 419.2, FL, yaw_local=0.0, name="medbay treatment bed")
    box20(_th, 417.7, FL, FL + 0.86, 1.0, 3.0, "medbay treatment bed collision")
    pp20(LAB_SCREEN20, _th, 415.6, FL, yaw_local=0.0, lx=-0.9, name="medbay treatment screen")
    pp20(CART20, _th, 418.0, FL, yaw_local=90.0, lx=1.05, name="medbay cart")
    light(_th, 417.5, FL + MB_H - 0.5, 900, 5.0, temp=6000, name="medbay treatment light")
# the pharmacy: cabinets against the core's wall (fronts towards the room), a medkit wall
for _k, (_r, _c) in enumerate(((414.4, "a"), (416.6, "c"), (431.3, "a"), (433.5, "c"), (435.7, "a"))):
    pp20(CABINET20 % _c, MB_A1, _r + 1.0, FL, yaw_local=-90.0, lx=-1.06, name="medbay pharmacy cabinet")
    box20(MB_A1, _r, FL, FL + 1.88, 1.06, 2.1, "medbay pharmacy cabinet collision", lx=-0.53)
for _th in (130.4, 133.0, 135.6, 138.2, 140.4):
    light(_th, 424.5, FL + MB_H - 0.6, 1200, 9.0, temp=5600, name="medbay light")
sign_polar("MEDBAY", 131.2, R_OUT - 0.5, FL + 3.2, 3.2, app=GLOW, name="medbay sign")
MBR.update({"beds": len(_ward), "treatment": 3, "cabinets": 5})
RL20["medbay_props"] = MBR

# =============================================================================================== the Palace Core
CORE_S = 0.26
CORE_TH, CORE_R = 156.0, 424.5
CORE_DIR = "ep1\\environment\\quests\\q305_cynosure_core\\"
_cx, _cy = P(CORE_TH, CORE_R)
CORE_Z = FL + 21.5 * CORE_S + 0.02                   # the core's foot (local z -21.5) on the floor
CORE_YAW = CORE_TH + 90.0                            # local -Y (its cables' side) along the ring, clockwise
for _piece in ("q305_cynosure_core_a", "q305_cynosure_core_pipes_a", "q305_cynosure_core_cables_a", "q305_cynosure_core_fan_a"):
    p.mesh(CORE_DIR + _piece + ".mesh", (_cx, _cy, CORE_Z), yaw=CORE_YAW, scale=CORE_S, name="palace core " + _piece.split("_")[-2])
# collision: the core (a 9 m column) and a glass barrier round it at 6.5 m, 1.2 m high
p.box((_cx, _cy, FL + 10.4), (9.0, 9.0, 20.8), yaw=CORE_YAW, name="palace core collision")
_n_bar = 16
for _k in range(_n_bar):
    _a0, _a1 = 360.0 * _k / _n_bar, 360.0 * (_k + 1) / _n_bar
    _pa = (_cx + 6.5 * _m20.cos(_m20.radians(_a0)), _cy + 6.5 * _m20.sin(_m20.radians(_a0)))
    _pb = (_cx + 6.5 * _m20.cos(_m20.radians(_a1)), _cy + 6.5 * _m20.sin(_m20.radians(_a1)))
    _am = _m20.radians((_a0 + _a1) / 2.0)
    chord_wall(_pa, _pb, FL, [(GLASS, 1.2)], (_m20.cos(_am), _m20.sin(_am)), name="palace core barrier", collision=True,
               coll_top=FL + 1.3)
for _k in range(6):                                  # steam at its foot, inside the barrier
    _a = _m20.radians(60.0 * _k + 30.0)
    effect("cp_tub_steam", (_cx + 5.4 * _m20.cos(_a), _cy + 5.4 * _m20.sin(_a), FL + 0.15), name="palace core steam")
for _z, _i in ((FL + 3.0, 9000), (FL + 10.0, 12000), (FL + 17.0, 9000)):
    for _k in range(3):
        _a = _m20.radians(120.0 * _k + (_z * 7) % 120)
        p.light((_cx + 6.0 * _m20.cos(_a), _cy + 6.0 * _m20.sin(_a), _z), _i, 16.0, color=CYAN20, name="palace core glow")
for _k in range(8):
    _a = _m20.radians(45.0 * _k)
    p.light((_cx + 6.9 * _m20.cos(_a), _cy + 6.9 * _m20.sin(_a), FL + 1.35), 220, 2.5, color=RED20, name="palace core barrier light")
# the generators along the outer wall, the wall fans over them (devices: they turn), server racks between
GEN20 = "base\\gameplay\\devices\\masters\\fuse_box\\generator.ent"       # 2.9 x 1.9 x 1.7
FAN20 = "base\\gameplay\\devices\\home_appliances\\fans\\factory_fan_2.ent"  # 2.4 across, 0.4 deep
RACK20 = custom("cp_server_rack")
for _th in (144.5, 147.5, 164.5, 167.5):
    ent20(GEN20, _th, R_OUT - 1.25, FL, yaw_local=0.0, app="generator_power_generator", name="palace core generator")
    box20(_th, R_OUT - 1.25, FL, FL + 1.75, 2.95, 1.9, "palace core generator collision")
    _fx, _fy = P(_th, R_OUT - 0.45)
    p._element("palace core wall fan", {"Kind": 6, "Resource": FAN20, "Appearance": "default", "ResourceExtension": ".ent"},
               (_fx, _fy, FL + 9.0), yaw=_th + 90.0, pitch=90.0)
    p.count["entities"] += 1
    light(_th, R_OUT - 2.0, FL + 3.5, 900, 6.0, color=AMBER20, name="palace core generator light")
_racks = 0
for _a0 in (149.6, 160.4):
    for _j in range(5):
        _th = _a0 + 0.2 * _j
        pp20(RACK20["path"], _th, R_OUT - 0.65, FL, yaw_local=0.0, name="palace core server rack")
        _racks += 1
    box20(_a0 + 0.4, R_OUT - 0.65, FL, FL + 2.35, chord(R_OUT - 0.65, 0.8) + 0.85, 1.2, "palace core server racks collision")
# the engineering desks at the medbay end, facing the core: two big workstations, Arasaka consoles, live screens
WORK20 = B + "decoration\\furniture\\lab\\workstation\\workstation_a.mesh"          # 4.4 x 1.4 x 3.0
CONSOLE20 = B + "decoration\\furniture\\lab\\arasaka_control_panel\\arasaka_control_panel_%s.mesh"
for _r in (417.0, 432.0):
    pp20(WORK20, 143.0, _r, FL, yaw_local=-90.0, app="black", name="palace core control desk")
    box20(143.0, _r, FL, FL + 1.1, 1.45, 4.4, "palace core control desk collision")
for _k, _r in enumerate((417.0, 432.0)):                           # a console in front of each desk (the aisle stays clear)
    pp20(CONSOLE20 % ("c", "d")[_k], 143.9, _r, FL, yaw_local=-90.0, name="palace core console")
    box20(143.9, _r, FL, FL + 1.2, 0.9, 1.6, "palace core console collision")
for _r in (415.5, 418.6, 430.4, 433.5):                             # screens on the wall behind the desks
    put(SCREEN, MB_A1 + _m20.degrees(0.04 / _r), _r, FL + 3.0, yaw_local=-90.0, scale=(2.4 / 1.5, 1, 1.3), anchor=(-0.75, 0.05, 0),
        name="palace core screen")
hologram20("RC Palace Core", [P(144.6, 419.0), P(145.2, 419.0)], FL, "Crystal Palace hologram")
for _th in (142.5, 147.0, 151.5, 160.5, 165.0, 169.5):
    light(_th, 424.5, FL + RC_H - 1.0, 2600, 18.0, temp=6500, name="core hall light")
sign_polar("THE PALACE CORE", CORE_TH, R_OUT - 0.5, FL + 13.0, 4.0, app=GLOW, name="palace core sign")
sign_polar("ENGINEERING", 143.6, R_OUT - 0.5, FL + 6.0, 2.6, app=GLOW, name="engineering sign")
sign_polar("DANGER", CORE_TH - 1.6, R_OUT - 0.5, FL + 4.2, 1.8, app="moth_bar_red", name="core danger sign")
sign_polar("DANGER", CORE_TH + 1.6, R_OUT - 0.5, FL + 4.2, 1.8, app="moth_bar_red", name="core danger sign")
RL20["core"] = {"th": CORE_TH, "r": CORE_R, "scale": CORE_S, "z": round(CORE_Z, 3), "barrier_r": 6.5, "generators": 4, "fans": 4,
                "racks": _racks, "desks": 2, "consoles": 2, "screens": 4}

# =============================================================================================== the crew quarters
p.folder("CP Ring L crew deck (r20)", "#E85D5D")
DESK20 = B + "decoration\\furniture\\lab\\lab_table\\lab_table_b.mesh"                            # 1.03 x 0.89 x 1.2
LAMP_DESK20 = B + "decoration\\lighting\\residential\\arasaka_hotel_lamp\\arasaka_hotel_lamp_f.mesh"
_cq_pairs = 10
_cq_pitch = (CQ_A1 - RC_A1) / _cq_pairs
_cabins = 0
for _k in range(_cq_pairs):
    _s0, _s1 = RC_A1 + _cq_pitch * _k, RC_A1 + _cq_pitch * (_k + 1)
    _mid20 = (_s0 + _s1) / 2.0
    for _row, _rw, _sg in (("in", 421.0, 1), ("out", 425.0, -1)):
        _db = _s1 - _m20.degrees(0.4 / _rw)
        _da = _db - _m20.degrees(1.2 / _rw)
        arc_wall_door(_s0, _s1, _rw, FL, CQ_H, ((_sg, True), (-_sg, False)), door=(_da, _db, 2.6), name="cabin front wall")
    if _k < _cq_pairs - 1:
        for _r0_, _r1_ in ((412.0, 421.0), (425.0, 437.0)):
            radial_face(_s1, _r0_, _r1_, FL, CQ_H, -1, collision=True, name="cabin party wall")
            radial_face(_s1, _r0_, _r1_, FL, CQ_H, +1, collision=False, name="cabin party wall")
    for _row, (_rb, _rlock, _rdesk, _yb) in (("in", (415.0, 419.9, 413.2, 0.0)), ("out", (434.6, 426.4, 433.2, 180.0))):
        # the beds along the CW wall, a locker by the door, a desk with a lamp at the window (or the outer wall)
        for _d in (0.85, 2.55):                       # two crew beds side by side against the CW wall
            wput20(HOSP_BED20, _s0, _rb, _d, FL, yaw_local=_yb, name="cabin bed")
            wbox20(_s0, _rb, _d, FL, FL + 0.62, 1.4, 2.5, "cabin bed collision")
        wput20(ONSEN_LOCKER, _s1, _rlock, -0.245, FL, yaw_local=-90.0, name="cabin locker")
        wput20(DESK20, _s1, _rdesk, -1.0, FL, yaw_local=0.0, name="cabin desk")
        wput20(LAMP_DESK20, _s1, _rdesk, -0.8, FL + 1.2, yaw_local=0.0, app="gold", name="cabin desk lamp")
        _lx2, _ly2 = wpt20(_s0, (_rb + _rdesk) / 2.0, 2.4)
        p.light((_lx2, _ly2, FL + CQ_H - 0.4), 600, 5.0, temp=3200, name="cabin light")
        _cabins += 1
    if _k % 2 == 0:
        light(_s1, 423.0, FL + CQ_H - 0.4, 900, 8.0, temp=3600, name="crew corridor light")
for _txt, _z, _sc, _app in (("CREW QUARTERS", FL + 3.45, 1.1, GLOW), ("STAFF ONLY", FL + 3.05, 0.9, "moth_bar_red")):
    _t = tang(RC_A1)
    _px, _py = P(RC_A1, 423.0)
    plate_text(_txt, _px - _t[0] * 0.06, _py - _t[1] * 0.06, _z, RC_A1 + 180.0, scale=_sc, app=_app, name="crew quarters sign")
RL20["crew"] = {"a0": RC_A1, "a1": CQ_A1, "pairs": _cq_pairs, "cabins": _cabins}

# =============================================================================================== sectors and the monitoring wall
_lxi = next(i for i, s_ in enumerate(SECTORS) if s_["id"] == "LX")
SECTORS20 = [dict(id="MB", name="Medbay", kind="ring", a0=MB_A0, a1=MB_A1, r0=410.5, r1=438.5, z0=FL - 2.0, z1=FL + MB_H + 1.0),
             dict(id="RC", name="The Palace Core", kind="ring", a0=MB_A1, a1=RC_A1, r0=410.5, r1=438.5, z0=FL - 2.0, z1=FL + RC_H + 0.4),
             dict(id="CQ", name="Crew quarters", kind="ring", a0=RC_A1, a1=CQ_A1, r0=410.5, r1=438.5, z0=FL - 2.0, z1=FL + CQ_H + 1.0,
                  guard="crew")]
for _k, _s in enumerate(SECTORS20):
    SECTORS.insert(_lxi + _k, _s)
RL20["sectors"] = [s_["id"] for s_ in SECTORS20]
p.folder("CP T2 Monitoring office", "#4FA3FF")
_mo = R15_LAYOUT["monitoring"]
_scr = _mo["screens"]
for _s in SECTORS20:
    _i = len(_scr)
    assert _i < _mo["cols"] * _mo["rows"], ("the monitoring wall is full", _i)
    _c, _rw_ = _i % _mo["cols"], _i // _mo["cols"]
    _th = _scr[0]["th"] + _c * (_scr[1]["th"] - _scr[0]["th"])
    _zs = _scr[_rw_ * _mo["cols"]]["z"]
    put(SCREEN, _th, _mo["r"], _zs, yaw_local=0.0, scale=(1.12 / 1.5, 1, 0.63), anchor=(-0.75, 0.05, 0), app="default_dim",
        name="monitoring screen")
    _lx_, _ly_ = P(_th, _mo["r"] - 0.04)
    plate_text(_s["id"], _lx_, _ly_, _zs - 0.115, _th + 90.0, scale=0.34, app=GLOW, name="monitoring label")
    plate_text(_s["name"].upper(), _lx_, _ly_, _zs - 0.2, _th + 90.0, scale=0.2, app=GLOW, name="monitoring label")
    _scr.append({"id": _s["id"], "th": round(_th, 3), "z": round(_zs, 3), "label": _s["name"].upper()})
p.folder("CP Ring L crew deck (r20)", "#E85D5D")
_log20("ring L crew deck: Medbay %.0f..%.0f (%d beds, 3 treatment beds), the Palace Core %.0f..%.0f (reactor x%.2f, %d racks), "
       "crew quarters %.0f..%.0f (%d cabins); sectors %s before LX; monitoring wall %d screens" % (
           MB_A0, MB_A1, len(_ward), MB_A1, RC_A1, CORE_S, _racks, RC_A1, CQ_A1, _cabins, RL20["sectors"], len(_scr)))
