# build36_medbay.py (r36; exec'd by build5.py after the opera and the clouds, before build36_audio -- design frame):
# THE MEDBAY'S ROOMS.
#
# The owner (2026-12-01): "MEDBAY NEEDS MORE ROOMS FOR STORAGE AND ACTUAL HOSPITAL ROOMS FROM A HOSPITAL".
#
# r20's Medbay (build20_ringl: ring L 129..141, r 412..437, 6 m high) was one open hall: the reception, a waiting lounge
# by the glass, a ward of ten beds along the outer wall, three treatment beds, the pharmacy's cabinets. Now it is a
# hospital wing off a corridor (r 421.5..428.5, the walk from the Food Hall to the Palace Core stays where it was):
#   * eight private patient rooms along the outer wall (132.6..138.6, 0.75 degrees each, about 5.6 x 8.5 m): a
#     hospital bed head to the wall, the vitals monitor and a medkit over it, an IV pump and an IV stand with its bags,
#     a bedside cart with a monitor on it, a privacy curtain on its rail, a visitor's armchair turned to the bed, a
#     wardrobe, a TV on the wall facing the bed, a ceiling at 3.4 m with its lights, the room's number over its door;
#     the open ward's ten beds go (they were r20's, in the palace's project)
#   * three store rooms: SUPPLIES (138.6..139.8, shelves of boxes and kits, lockers, wheelchairs, IV stands),
#     PHARMACY (139.8..141, r20's three cabinets against the Core's wall, shelves, a counter, medicine fridges),
#     EQUIPMENT (by the glass, 138.9..139.9: machines, wheelchairs, IV stands, a spare bed, shelves)
#   * an OPERATING THEATRE by the glass (139.9..141): the surgical chair under ceiling booms, the anaesthesia machine,
#     instrument trolleys, a scrub sink, a wall display, r20's two cabinets against the Core's wall, a 4.5 m ceiling
#   * a real door in each room's doorway (the palace's narrow sliding door; the theatre's the framed double door, wide
#     enough for a bed): D719..D730, kind "medbay", unguarded (the Medbay is everyone's)
# The palace's project is near NCWE Studio's 64 MiB, so the rooms are built in the casino's project (as Cloud Nine and
# the pool tables were); the doors and what goes are the palace's. The walls are both-faced with one collision box on
# their line. The speakers (build36_audio, next) keep to the corridor: the rooms are private (_priv24).
import math as _m36m

R36M_LOG = []


def _log36m(*a):
    R36M_LOG.append(" ".join(str(x) for x in a))


_M36 = p
assert _M36 is _MAIN_P, "build36_medbay runs with the palace's project current"
_c36m0 = {"meshes": len(CASINO_P.added), "elements": len(CASINO_P.elements), "collisions": len(CASINO_P.collisions),
          "lights": CASINO_P.count["lights"]}
R_F36, R_FI36 = 428.5, 421.5          # the outer rooms' front wall, the inner rooms'
CEIL36, CEIL_OR36 = 3.4, 4.5         # the rooms' ceilings over the floor (the theatre's higher: its booms)
DOOR36_W, DOOR36_H = 1.3, 2.6        # the palace's narrow door (as the Grand Hotel's rooms'), its panel 1.48 m
OR_DOOR36_W, OR_DOOR36_H = 2.9, 2.45  # the framed double door (clear 2.9 x 2.45 m)
MED36 = "base\\environment\\decoration\\electronics\\medical\\"
IV_STAND36 = MED36 + "machine_iv_stand\\machine_iv_stand_b.mesh"                 # 1.1 x 1.07 x 1.95, bags at the top
IV_STAND_A36 = MED36 + "machine_iv_stand\\machine_iv_stand_a.mesh"               # 1.36 high
DEV_A36 = MED36 + "neo_milit_medical_device\\neo_milit_medical_device_a.mesh"   # 0.4 x 0.36 x 0.29, on a cart
DEV_C36 = MED36 + "neo_milit_medical_device\\neo_milit_medical_device_c.mesh"   # 0.54 x 0.71 x 0.62
DEV_D36 = MED36 + "neo_milit_medical_device\\neo_milit_medical_device_d.mesh"   # 1.36 x 0.9 x 0.8, a device case
BOOM_E36 = MED36 + "neo_milit_medical_device\\neo_milit_medical_device_e.mesh"  # a ceiling boom, 3.58 down
BOOM_F36 = MED36 + "neo_milit_medical_device\\neo_milit_medical_device_f.mesh"  # a ceiling boom, 2.84 down
LARGE_A36 = MED36 + "medical_electronic_large\\medical_electronic_largel_a.mesh"  # 1.19 x 0.74 x 0.8 (anaesthesia)
BOOM_B36 = MED36 + "medical_electronic_large\\medical_electronic_largel_b.mesh"   # a ceiling arm, 2.32 down, 1.94 out (+Y)
BOOM_C36 = MED36 + "medical_electronic_large\\medical_electronic_largel_c.mesh"   # a ceiling column, 2.76 down
SMALL_A36 = MED36 + "medical_electronic_small\\medical_electronic_small_merged_a.mesh"  # 0.5 x 0.38 x 0.18
SMALL_E36 = MED36 + "medical_electronic_small\\medical_electronic_small_merged_e.mesh"  # 0.53 x 0.5 x 0.63
WALL_SCREEN36 = MED36 + "labroom_device\\labroom_device_a_screen_300.mesh"       # 3 x 0.48 x 1.6, x 0..3, front +Y
SURG_CHAIR36 = B + "decoration\\furniture\\lab\\lab_bed\\lab_bed_b.mesh"         # the reclining surgical chair, y 0.08..2.42
SINK36 = B + "decoration\\furniture\\lab\\morgue_sink\\morgue_sink_a.mesh"        # 2.43 x 0.83, back on y 0, -Y out
LOCKER36 = B + "decoration\\furniture\\lab\\lab_locker_set_a\\lab_set_a_locker_%s.mesh"  # x 0..2, y 0..0.7, 1.1 high
FRIDGE36 = B + "gameplay\\lootable_containers\\lootable_ripperdoc_freezer\\lootable_ripperdoc_freezer_medium_neomilitary_a.mesh"
SHELF36 = B + "decoration\\furniture\\industrial\\industrial_shelf\\industrial_shelf_i.mesh"     # 0.7 x 1.27 x 2.05
SHELF36_LEVELS = (0.137, 0.616, 1.094, 1.572, 2.05)   # its boards' tops (rays in Studio, 2026-12-01)
CURTAIN36 = B + "decoration\\textiles\\curtains\\industrial_curtain\\industrial_curtain_b.mesh"  # 4.07 long (+X), 3.03 high
WHEELCHAIR36 = B + "decoration\\misc\\shops\\int_medical_deco\\wheelchair_deco.mesh"           # 0.71 x 1.16
BOX_G36 = B + "decoration\\containers\\packaging\\cardboard_box\\cardboard_box_01_g.mesh"      # 0.27 x 1.03 x 0.33
BOX_A36 = B + "decoration\\containers\\packaging\\cardboard_box\\cardboard_box_a_closed.mesh"  # 0.53 x 0.61 x 0.46
BOX_I36 = B + "decoration\\containers\\packaging\\cardboard_box\\cardboard_box_01_i.mesh"      # 0.54 x 0.53 x 0.79
KIT_D36 = B + "decoration\\medical\\accessories\\medkit\\medkit_d_mobile_closed.mesh"          # 0.13 x 0.13 x 0.28
KIT_B36 = B + "decoration\\medical\\accessories\\medkit\\medkit_b_home_base.mesh"              # 0.46 x 0.33, z -0.12..0.12
CONT_B36 = B + "decoration\\medical\\accessories\\medical_container\\medical_container_b.mesh"  # 0.36 x 0.25 x 0.06
TRAY36 = B + "decoration\\medical\\accessories\\medical_container\\medical_container_f_tray.mesh"
CLOTH36 = B + "decoration\\medical\\accessories\\medical_container\\medical_container_f_surgical_cloth_a.mesh"
TOOLS36 = [B + "decoration\\medical\\accessories\\surgical_tool\\surgical_tool_%s.mesh" % k_
           for k_ in ("f_scalpel", "b_tongs", "d_scissors", "a_syringe")]
WHITE36, COOL36 = 4600, 6200


def _ang36(r, d):
    """The angle d metres of arc make at radius r (degrees)."""
    return _m36m.degrees(d / r)


def _half36(s0, s1, r):
    return r * _m36m.radians((s1 - s0) / 2.0)


def _wall36(pa, pb, z0, h, face, name):
    """A wall from pa to pb, both faces (face: one side's normal), and one collision box 0.2 m thick on its line."""
    rows = wall_rows(A["AR_WALL"], h, 5.0)
    chord_wall(pa, pb, z0, rows, face, name=name, collision=False)
    chord_wall(pa, pb, z0, rows, (-face[0], -face[1]), name=name, collision=False)
    L_ = _m36m.hypot(pb[0] - pa[0], pb[1] - pa[1])
    p.box(((pa[0] + pb[0]) / 2.0, (pa[1] + pb[1]) / 2.0, z0 + h / 2.0), (L_, 0.2, h),
          yaw=_m36m.degrees(_m36m.atan2(pb[1] - pa[1], pb[0] - pa[0])), name=name + " collision")


DW36 = []      # the rooms' doorways, given doors once the rooms stand


def _front36(s0, s1, r, door, corr, name, door_name):
    """A room's front wall along r from s0 to s1 with its doorway door = (da, db, height); corr: +1 when the corridor is
    outwards of the wall (the rooms by the glass), -1 inwards (the rooms along the outer wall)."""
    da, db, dh = door
    md = (da + db) / 2.0
    o = outw(md)
    f = (o[0] * corr, o[1] * corr)
    n0 = len(p.added)
    _wall36(P(s0, r), P(da, r), FL, MB_H, f, name)
    _wall36(P(db, r), P(s1, r), FL, MB_H, f, name)
    _wall36(P(da, r), P(db, r), FL + dh, MB_H - dh, f, name + " lintel")
    DW36.append({"src": "medbay", "name": door_name, "pa": P(da, r), "pb": P(db, r), "z0": FL, "h": dh, "face": f,
                 "ids": list(p.added)[n0:]})


def _party36(th, r0, r1, name):
    """A wall across the ring at angle th from r0 to r1, both faces, its collision on its line."""
    t = tang(th)
    _wall36(P(th, r0), P(th, r1), FL, MB_H, t, name)


def _ceiling36(s0, s1, r0, r1, z, name):
    m = (s0 + s1) / 2.0
    w = chord(max(r0, r1), s1 - s0) + 0.04
    put(A["VILLA_CEIL"], m, (r0 + r1) / 2.0, z, scale=(w / 6.0, abs(r1 - r0) / 6.0 + 0.01, 1), anchor=(-3, -3, 0),
        name=name + " ceiling")
    box20(m, (r0 + r1) / 2.0, z, z + 0.25, w, abs(r1 - r0), name + " ceiling collision")


def _shelf_items36(x, y, yaw, seed, levels=(0, 1, 2, 3, 4), name="medbay shelf"):
    """Fill one industrial shelf (its middle at x, y; yaw: the shelf's own, length along its local Y) board by board."""
    c_, s_ = _m36m.cos(_m36m.radians(yaw)), _m36m.sin(_m36m.radians(yaw))

    def at(lx_, ly_):
        return (x + lx_ * c_ - ly_ * s_, y + lx_ * s_ + ly_ * c_)
    n_ = 0
    for lv in levels:
        z_ = FL + SHELF36_LEVELS[lv] + 0.002
        kind = (seed * 3 + lv * 5) % 6
        if lv == 4:                       # the top: bigger boxes
            for ly_, pth in ((-0.33, BOX_A36), (0.33, BOX_A36 if seed % 2 else BOX_I36)):
                p.mesh(pth, (*at(0.0, ly_), z_), yaw=yaw + 90.0 * ((seed + lv) % 2), name=name + " box")
                n_ += 1
            continue
        if kind == 0:                     # a long box
            p.mesh(BOX_G36, (*at(0.0, 0.0), z_), yaw=yaw, name=name + " box")
            n_ += 1
        elif kind == 1:                   # first-aid kits in a row
            for ly_ in (-0.45, -0.22, 0.0, 0.22, 0.45):
                p.mesh(KIT_D36, (*at(0.05, ly_), z_), yaw=yaw + 180.0, name=name + " kit")
                n_ += 1
        elif kind == 2:                   # trays of supplies, two high
            for ly_ in (-0.36, 0.0, 0.36):
                for k_ in range(2):
                    p.mesh(CONT_B36, (*at(0.0, ly_), z_ + 0.06 * k_), yaw=yaw + 90.0, name=name + " tray")
                    n_ += 1
        elif kind == 3:                   # monitors and pumps
            for ly_ in (-0.3, 0.3):
                p.mesh(DEV_A36, (*at(0.0, ly_), z_), yaw=yaw + 90.0, name=name + " device")
                n_ += 1
        elif kind == 4:                   # medical cases
            for ly_ in (-0.3, 0.3):
                p.mesh(KIT_B36, (*at(0.0, ly_), z_ + 0.124), yaw=yaw + 90.0, name=name + " case")
                n_ += 1
        else:                             # small electronics, a box
            p.mesh(SMALL_A36, (*at(0.0, -0.32), z_), yaw=yaw + 90.0, name=name + " device")
            p.mesh(BOX_G36, (*at(0.0, 0.25), z_), yaw=yaw, scale=(1.0, 0.55, 1.0), name=name + " box")
            n_ += 2
    return n_


def _shelf_run36(pts, seed0, name):
    """Shelves at the points (x, y, yaw: their middles, their length along their local Y); one collision box per shelf.
    Returns the items' count."""
    n_ = 0
    for k_, (x, y, yaw) in enumerate(pts):
        p.mesh(SHELF36, (x, y, FL), yaw=yaw, name=name)
        p.box((x, y, FL + 1.03), (0.72, 1.29, 2.06), yaw=yaw, name=name + " collision")
        n_ += _shelf_items36(x, y, yaw, seed0 + k_, name=name)
    return n_


def _wall_line36(th, r0, r1, d, n_, length=1.29):
    """n_ points along the radial wall at th, d metres off it (d > 0: counter-clockwise), from r0 towards r1, each
    `length` apart (the first half a length in)."""
    out = []
    sg = 1.0 if r1 > r0 else -1.0
    for k_ in range(n_):
        out.append(wpt20(th, r0 + sg * (length * (k_ + 0.5)), d) + (th + 90.0,))
    return out


def _arc_line36(th0, th1, r, n_, length=1.29):
    """n_ points along radius r from angle th0 towards th1 (degrees), each `length` of arc apart."""
    out = []
    sg = 1.0 if th1 > th0 else -1.0
    for k_ in range(n_):
        a_ = th0 + sg * _ang36(r, length * (k_ + 0.5))
        out.append(P(a_, r) + (a_,))
    return out


# =============================================================================================== 1. the open ward goes
_gone36 = {}
for _nm, _tbl in (("medbay bed", _M36.added), ("medbay bed collision", _M36.collisions), ("medbay iv pump", _M36.elements),
                  ("medbay monitor", _M36.added), ("medbay medkit", _M36.added), ("medbay ward light", _M36.elements),
                  ("medbay cart", _M36.added)):
    for _oid in ids_named(_tbl, _nm, lambda o: polar20(*obj_pos(o)[:2])[1] > 425.0 and MB_A0 < polar20(*obj_pos(o)[:2])[0] < MB_A1):
        _M36.delete(_oid)
        _gone36[_nm] = _gone36.get(_nm, 0) + 1
assert _gone36 == {"medbay bed": 10, "medbay bed collision": 10, "medbay iv pump": 10, "medbay monitor": 10,
                   "medbay medkit": 10, "medbay ward light": 10, "medbay cart": 10}, _gone36
_log36m("the open ward out of the palace's project: %s" % ", ".join("%d %s" % (v_, k_) for k_, v_ in _gone36.items()))

# =============================================================================================== 2. the rooms
p = CASINO_P
p.folder("CP Medbay rooms (r36)", "#5FD3C8")
ROOMS36 = []
_OUT36 = [("room %d" % (k_ + 1), 132.6 + 0.75 * k_, 132.6 + 0.75 * (k_ + 1), "patient") for k_ in range(8)]
_OUT36 += [("supplies", 138.6, 139.8, "supplies"), ("pharmacy store", 139.8, MB_A1, "pharmacy")]
_IN36 = [("equipment store", 138.9, 139.9, "equipment"), ("operating theatre", 139.9, MB_A1, "surgery")]
# the walls: the outer rooms' front wall and their party walls (the first room's CW wall too; the last room's CCW wall
# is r20's wall onto the Core), the same by the glass
for _nm, _s0, _s1, _kind in _OUT36:
    if _kind == "surgery":
        continue
    _db = _s1 - _ang36(R_F36, 0.3)
    _da = _db - _ang36(R_F36, DOOR36_W)
    _front36(_s0, _s1, R_F36, (_da, _db, DOOR36_H), -1, "medbay room front wall", "medbay " + _nm)
    ROOMS36.append({"name": _nm, "kind": _kind, "side": "out", "a0": _s0, "a1": _s1, "r0": R_F36, "r1": R_OUT,
                    "door": [round(_da, 4), round(_db, 4)], "ceiling": CEIL36})
for _th in [132.6] + [s1_ for _, _, s1_, _ in _OUT36[:-1]]:
    _party36(_th, R_F36, R_OUT, "medbay room party wall")
for _nm, _s0, _s1, _kind in _IN36:
    if _kind == "surgery":
        _mid = (_s0 + _s1) / 2.0
        _da, _db = _mid - _ang36(R_FI36, OR_DOOR36_W / 2.0), _mid + _ang36(R_FI36, OR_DOOR36_W / 2.0)
        _dh, _ceil = OR_DOOR36_H, CEIL_OR36
    else:
        _db = _s1 - _ang36(R_FI36, 0.3)
        _da = _db - _ang36(R_FI36, DOOR36_W)
        _dh, _ceil = DOOR36_H, CEIL36
    _front36(_s0, _s1, R_FI36, (_da, _db, _dh), +1, "medbay room front wall", "medbay " + _nm)
    ROOMS36.append({"name": _nm, "kind": _kind, "side": "in", "a0": _s0, "a1": _s1, "r0": R_IN, "r1": R_FI36,
                    "door": [round(_da, 4), round(_db, 4)], "ceiling": _ceil})
for _th in (138.9, 139.9):
    _party36(_th, R_IN, R_FI36, "medbay room party wall")
# the theatre's front wall meets r20's wall onto the Core in that wall's 8 m opening (420.5..428.5): a jamb closes it
_party36(MB_A1, 420.4, R_FI36, "medbay room party wall")
for _rm in ROOMS36:
    _ceiling36(_rm["a0"], _rm["a1"], _rm["r0"], _rm["r1"], FL + _rm["ceiling"], "medbay room")

# =============================================================================================== 3. the patient rooms
_n_patient = 0
for _rm in ROOMS36:
    if _rm["kind"] != "patient":
        continue
    _s0, _s1 = _rm["a0"], _rm["a1"]
    _m = (_s0 + _s1) / 2.0
    _num = int(_rm["name"].split()[-1])
    # the bed, head to the outer wall, the vitals monitor and a medkit over it
    pp20(HOSP_BED20, _m, R_OUT - 1.32, FL, yaw_local=180.0, app="hospital", name="medbay patient bed")
    box20(_m, R_OUT - 1.3, FL, FL + 0.62, 1.4, 2.5, "medbay patient bed collision")
    put(SCREEN, _m, R_OUT - 0.12, FL + 1.75, lx=0.0, scale=(1.2 / 1.5, 1, 0.7), anchor=(-0.75, 0.05, 0), name="medbay patient monitor")
    pp20(MEDKIT20, _m, R_OUT - 0.02, FL + 1.1, yaw_local=0.0, lx=-1.25, name="medbay patient medkit")
    # the IV pump on the clockwise side, the IV stand with its bags on the other, a bedside cart with a monitor on it
    ent20(IV_PUMP20, _m, R_OUT - 1.0, FL + 0.93, yaw_local=0.0, lx=-1.05, name="medbay patient iv pump")
    pp20(IV_STAND36, _m, R_OUT - 0.95, FL, yaw_local=180.0, lx=1.35, name="medbay patient iv stand")
    pp20(CART20, _m, R_OUT - 2.45, FL, yaw_local=90.0, lx=1.15, name="medbay patient cart")
    pp20(DEV_A36, _m, R_OUT - 2.45, FL + 0.809, yaw_local=-90.0, lx=1.15, name="medbay patient cart monitor")
    # the privacy curtain beside the bed (from the outer wall inwards, its rail under the ceiling)
    pp20(CURTAIN36, _m, R_OUT - 0.25, FL + CEIL36 - 3.10, yaw_local=90.0, lx=-1.95, name="medbay patient curtain")
    # the visitor's armchair turned to the bed, the wardrobe on the clockwise wall by the door wall, the TV facing the bed
    pp20(LOUNGE_CHAIR["path"], _m, 432.9, FL, yaw_local=-35.0, lx=1.95, name="medbay patient chair")
    box20(_m, 432.9, FL, FL + 0.7, 0.75, 0.75, "medbay patient chair collision", lx=1.95)
    wput20(ONSEN_LOCKER, _s0, 429.55, 0.245, FL, yaw_local=90.0, name="medbay patient wardrobe")
    wbox20(_s0, 429.55, 0.21, FL, FL + 1.8, 0.42, 1.2, "medbay patient wardrobe collision")
    put(SCREEN, _m, R_F36 + 0.12, FL + 1.55, yaw_local=180.0, lx=-1.3, scale=(1.3 / 1.5, 1, 0.8), anchor=(-0.75, 0.05, 0),
        name="medbay patient tv")
    # the lights under the room's ceiling, the number over the door (the corridor's side)
    light(_m, 432.0, FL + CEIL36 - 0.3, 900, 6.0, temp=WHITE36, name="medbay room light")
    light(_m, R_OUT - 1.4, FL + CEIL36 - 0.3, 450, 3.5, temp=3600, name="medbay bed light")
    _dm = (_rm["door"][0] + _rm["door"][1]) / 2.0
    plate_polar("ROOM %d" % _num, _dm, R_F36 - 0.14, FL + 3.0, facing="in", scale=0.9, app=GLOW, name="medbay room number")
    _n_patient += 1

# =============================================================================================== 4. the store rooms
_items36 = {}
for _rm in ROOMS36:
    _s0, _s1, _m = _rm["a0"], _rm["a1"], (_rm["a0"] + _rm["a1"]) / 2.0
    if _rm["kind"] == "supplies":
        # shelves along the outer wall and down the clockwise wall; lockers and the fridge on the counter-clockwise wall
        _ro = R_OUT - 0.42
        _n = _shelf_run36(_arc_line36(_s0 + _ang36(_ro, 0.3), _s1, _ro, 6), 11, "medbay supplies shelf")
        _n += _shelf_run36(_wall_line36(_s0, R_OUT - 0.85, R_F36, 0.37, 4), 23, "medbay supplies shelf")
        for _k, (_r, _c) in enumerate(((431.4, "a"), (433.5, "b"))):        # base cabinets, 2 m each, along the wall
            wput20(LOCKER36 % _c, _s1, _r + 1.0, -0.02, FL, yaw_local=90.0, name="medbay supplies cabinet")   # doors +Y
            wbox20(_s1, _r, -0.36, FL, FL + 1.1, 0.72, 2.0, "medbay supplies cabinet collision")
            for _j, _dr in enumerate((-0.55, 0.0, 0.55)):                # kits on top
                _px, _py = wpt20(_s1, _r + _dr, -0.36)
                p.mesh(KIT_B36 if _j % 2 else KIT_D36, (_px, _py, FL + 1.1 + (0.124 if _j % 2 else 0.0)), yaw=_s1 + 90.0,
                       name="medbay supplies kit")
                _n += 1
        wput20(FRIDGE36, _s1, 435.8, -0.27, FL, yaw_local=-90.0, name="medbay supplies fridge")
        wbox20(_s1, 435.8, -0.25, FL, FL + 0.81, 0.5, 0.62, "medbay supplies fridge collision")
        # wheelchairs and IV stands parked in the middle, boxes on the floor
        for _k, _lx in enumerate((-1.2, -0.45)):
            pp20(WHEELCHAIR36, _m, 431.2, FL, yaw_local=0.0, lx=_lx, app="white", name="medbay supplies wheelchair")
        for _k, _lx in enumerate((0.9, 1.9)):
            pp20(IV_STAND_A36, _m, 431.4, FL, yaw_local=0.0, lx=_lx, name="medbay supplies iv stand")
        for _k, (_lx, _z) in enumerate(((-2.2, 0.0), (-1.6, 0.0), (-1.9, 0.46))):     # two boxes, a third on them
            pp20(BOX_A36 if _k < 2 else BOX_I36, _m, 433.4, FL + _z, yaw_local=10.0 * _k, lx=_lx, name="medbay supplies box")
        box20(_m, 433.4, FL, FL + 1.25, 1.3, 0.7, "medbay supplies box collision", lx=-1.9)
        light(_m, 433.0, FL + CEIL36 - 0.3, 900, 6.5, temp=WHITE36, name="medbay room light")
        _items36["supplies"] = _n
        plate_polar("SUPPLIES", (_rm["door"][0] + _rm["door"][1]) / 2.0, R_F36 - 0.14, FL + 3.0, facing="in", scale=0.9,
                    app=GLOW, name="medbay room sign")
    elif _rm["kind"] == "pharmacy":
        # r20's three cabinets stand against the Core's wall (431.3..435.7); shelves along the outer wall from the
        # clockwise wall, a counter in the middle with kits, two medicine fridges and lockers on the clockwise wall
        _ro = R_OUT - 0.42
        _n = _shelf_run36(_arc_line36(_s0 + _ang36(_ro, 0.3), _s1, _ro, 5), 37, "medbay pharmacy shelf")
        pp20(COUNTER20, _m, 432.4, FL, yaw_local=0.0, lx=-0.6, app="stainless_steel", name="medbay pharmacy counter")
        box20(_m, 432.4, FL, FL + 1.18, 2.3, 0.9, "medbay pharmacy counter collision", lx=-0.6)
        for _j, _lx in enumerate((-1.5, -1.0, -0.5, 0.05, 0.4)):
            pp20((KIT_D36, CONT_B36, KIT_B36, CONT_B36, KIT_D36)[_j], _m, 432.4, FL + 1.184 + (0.124 if _j == 2 else 0.0),
                 yaw_local=0.0, lx=_lx, name="medbay pharmacy kit")
        for _k, _r in enumerate((429.6, 430.3)):
            wput20(FRIDGE36, _s0, _r, 0.27, FL, yaw_local=90.0, name="medbay pharmacy fridge")
        wbox20(_s0, 429.95, 0.25, FL, FL + 0.81, 0.5, 1.3, "medbay pharmacy fridge collision")
        wput20(LOCKER36 % "c", _s0, 431.0, 0.02, FL, yaw_local=-90.0, name="medbay pharmacy cabinet")      # doors +Y
        wbox20(_s0, 432.0, 0.36, FL, FL + 1.1, 0.72, 2.0, "medbay pharmacy cabinet collision")
        light(_m, 433.0, FL + CEIL36 - 0.3, 900, 6.5, temp=WHITE36, name="medbay room light")
        _items36["pharmacy"] = _n
        plate_polar("PHARMACY", (_rm["door"][0] + _rm["door"][1]) / 2.0, R_F36 - 0.14, FL + 3.0, facing="in", scale=0.9,
                    app=GLOW, name="medbay room sign")
    elif _rm["kind"] == "equipment":
        # by the glass: shelves down both side walls, machines on the floor, wheelchairs, IV stands, a spare bed
        _n = _shelf_run36(_wall_line36(_s0, R_FI36 - 1.6, R_IN, 0.37, 4), 51, "medbay equipment shelf")
        _n += _shelf_run36(_wall_line36(_s1, R_FI36 - 1.6, R_IN, -0.37, 4), 59, "medbay equipment shelf")
        for _k, (_pth, _r, _lx) in enumerate(((DEV_D36, 415.2, -0.6), (LARGE_A36, 415.2, 0.9), (DEV_C36, 417.0, 1.1))):
            pp20(_pth, _m, _r, FL, yaw_local=0.0, lx=_lx, name="medbay equipment machine")
        box20(_m, 415.2, FL, FL + 0.82, 3.0, 1.0, "medbay equipment machine collision", lx=0.15)
        for _k, _lx in enumerate((-1.15, -0.4, 0.35)):
            pp20(WHEELCHAIR36, _m, 418.9, FL, yaw_local=180.0, lx=_lx, app="white", name="medbay equipment wheelchair")
        for _k, _lx in enumerate((-1.25, 0.0)):
            pp20(IV_STAND_A36, _m, 417.1, FL, yaw_local=0.0, lx=_lx, name="medbay equipment iv stand")
        pp20(TREAT_BED20, _m, 413.0, FL, yaw_local=90.0, lx=1.5, name="medbay equipment spare bed")    # along the glass
        box20(_m, 413.0, FL, FL + 0.86, 3.05, 0.95, "medbay equipment spare bed collision")
        light(_m, 416.5, FL + CEIL36 - 0.3, 900, 6.5, temp=WHITE36, name="medbay room light")
        _items36["equipment"] = _n
        plate_polar("EQUIPMENT", (_rm["door"][0] + _rm["door"][1]) / 2.0, R_FI36 + 0.14, FL + 3.0, facing="out", scale=0.9,
                    app=GLOW, name="medbay room sign")

# =============================================================================================== 5. the operating theatre
_or = next(r_ for r_ in ROOMS36 if r_["kind"] == "surgery")
_s0, _s1 = _or["a0"], _or["a1"]
_m = (_s0 + _s1) / 2.0 - 0.12                      # the room's middle, off r20's cabinets on the Core's wall
_rc = 416.6
pp20(SURG_CHAIR36, _m, _rc + 1.25, FL, yaw_local=0.0, name="medbay surgery chair")      # its head towards the glass
box20(_m, _rc + 0.05, FL, FL + 0.95, 1.0, 2.6, "medbay surgery chair collision")
_zc = FL + CEIL_OR36
pp20(BOOM_E36, _m, _rc - 1.3, _zc, yaw_local=0.0, lx=1.35, name="medbay surgery boom")
box20(_m, _rc - 1.45, FL + 0.9, FL + 2.2, 1.4, 0.7, "medbay surgery boom collision", lx=1.9)
pp20(BOOM_B36, _m, _rc + 0.2, _zc, yaw_local=-90.0, lx=-2.45, name="medbay surgery lamp arm")
pp20(BOOM_C36, _m, _rc + 1.9, _zc, yaw_local=0.0, lx=1.55, name="medbay surgery column")
box20(_m, _rc + 1.9, FL + 1.7, _zc, 1.0, 0.5, "medbay surgery column collision", lx=1.6)
pp20(BOOM_F36, _m, _rc - 0.4, _zc, yaw_local=0.0, lx=-1.3, name="medbay surgery lamp")
box20(_m, _rc - 0.35, FL + 1.6, _zc, 0.75, 0.95, "medbay surgery lamp collision", lx=-1.3)
pp20(LARGE_A36, _m, _rc - 2.6, FL, yaw_local=0.0, lx=-1.0, name="medbay surgery anaesthesia")
box20(_m, _rc - 2.6, FL, FL + 0.8, 1.25, 0.8, "medbay surgery anaesthesia collision", lx=-1.0)
for _k, (_lx, _r) in enumerate(((1.4, _rc + 0.6), (-1.35, _rc + 1.6))):           # instrument trolleys with their trays
    pp20(CART20, _m, _r, FL, yaw_local=90.0, lx=_lx, name="medbay surgery trolley")
    pp20(TRAY36, _m, _r, FL + 0.809, yaw_local=90.0, lx=_lx, name="medbay surgery tray")
    pp20(CLOTH36, _m, _r - 0.12, FL + 0.82, yaw_local=90.0, lx=_lx, name="medbay surgery cloth")
    for _j, _tl in enumerate(TOOLS36):
        pp20(_tl, _m, _r + 0.12, FL + 0.83, yaw_local=90.0 + 15.0 * _j, lx=_lx - 0.15 + 0.1 * _j, name="medbay surgery tool")
pp20(DEV_D36, _m, _rc - 2.4, FL, yaw_local=90.0, lx=1.9, name="medbay surgery cabinet")
box20(_m, _rc - 2.4, FL, FL + 0.82, 0.95, 1.4, "medbay surgery cabinet collision", lx=1.9)
# the scrub sink on the clockwise wall by the door, the wall display on the Core's wall over r20's cabinets
wput20(SINK36, _s0, 419.6, 0.01, FL, yaw_local=90.0, name="medbay surgery scrub sink")    # its back on the wall, -Y in
wbox20(_s0, 419.6, 0.42, FL, FL + 1.1, 0.85, 2.45, "medbay surgery scrub sink collision")
wput20(WALL_SCREEN36, _s1, 417.1, -0.02, FL + 2.15, yaw_local=90.0, name="medbay surgery display")
for _z, _i in ((FL + CEIL_OR36 - 0.4, 2600), ):
    light(_m, _rc, _z, _i, 8.0, temp=COOL36, name="medbay surgery light")
light(_m, _rc - 3.0, FL + CEIL_OR36 - 0.4, 900, 5.0, temp=COOL36, name="medbay surgery light")
light(_m, _rc + 3.0, FL + CEIL_OR36 - 0.4, 900, 5.0, temp=COOL36, name="medbay surgery light")
plate_polar("OPERATING THEATRE", (_or["door"][0] + _or["door"][1]) / 2.0, R_FI36 + 0.14, FL + 3.2, facing="out", scale=0.8,
            app=GLOW, name="medbay room sign")

# =============================================================================================== 6. the doors (palace's project)
p = _M36
_d36 = []
for _d in DW36:
    _d36.append(place_door17(_d))
assert [d_["id"] for d_ in _d36] == ["D%03d" % (719 + k_) for k_ in range(len(DW36))] and len(DW36) == 12, \
    [d_["id"] for d_ in _d36]
assert all(d_["kind"] == "medbay" and not d_.get("guard") and d_["sectors"] == ["MB", "MB"] for d_ in _d36), \
    [(d_["id"], d_["kind"], d_.get("guard"), d_["sectors"]) for d_ in _d36]
for _rm, _d in zip(ROOMS36, _d36):
    _rm["door_id"] = _d["id"]
    _rm["fitting"] = _d["fitting"]

# =============================================================================================== 7. the accent lights
# r24's floor lines ran along the ward's outer wall, the Core's wall and the glass: inside the rooms now (private: the
# strip planner lights no private room's floor), so the lines are cut back to where they leave the rooms (pieces under
# build24's 0.6 m go), as r28c cut them round the West Lift
STRIPS36 = {"strips": 0, "removed": 0, "pieces": 0, "metres_out": 0.0, "net_gone": {}}


def _in_room36(x, y):
    th_, r_ = polar20(x, y)
    for rm_ in ROOMS36:
        e_ = _ang36(r_, 0.05)
        lo_, hi_ = (rm_["r0"] - 0.3, rm_["r1"]) if rm_["side"] == "in" else (rm_["r0"], rm_["r1"] + 0.3)
        if rm_["a0"] + e_ <= th_ <= rm_["a1"] - e_ and lo_ <= r_ <= hi_:
            return True
    return False


_KIND36 = {"accent floor line": "floor edges", "accent counter line": "counters", "accent step line": "stairs",
           "accent rail line": "railings"}
for _k, _o in list(LIGHTS_P.added.items()):
    if (_o.get("Mesh") or {}).get("Path") != _L24.STRIP:
        continue
    _pp = obj_pos(_o)
    if abs(_pp[2] - FL) > 3.0:
        continue
    _th, _r = polar20(_pp[0], _pp[1])
    if not (MB_A0 < _th < MB_A1 + 0.5 and R_IN - 2.0 < _r < R_OUT + 2.0):
        continue
    _qq = _quat28c(_o)
    _t, _nn = _qrot16(_qq, (1.0, 0.0, 0.0)), _qrot16(_qq, (0.0, 1.0, 0.0))
    _ln = _L24.STRIP_L * obj_scale(_o)[0]
    _steps = max(2, int(_m36m.ceil(_ln / 0.02)))
    _keep = []
    for _i in range(_steps + 1):
        _sv = -_ln / 2.0 + _ln * _i / _steps
        _bad = any(_in_room36(_pp[0] + _t[0] * _sv + _nn[0] * _off, _pp[1] + _t[1] * _sv + _nn[1] * _off) for _off in (0.015, 0.1))
        _keep.append((_sv, not _bad))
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
    STRIPS36["strips"] += 1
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
        STRIPS36["pieces"] += 1
        _kept += _b - _a
    _kd = _KIND36[_o.get("Name")]
    STRIPS36["net_gone"][_kd] = STRIPS36["net_gone"].get(_kd, 0) + 1 - sum(1 for _a, _b in _runs if _b - _a >= _L24.MIN_PIECE)
    LIGHTS_P.delete(_k)
    STRIPS36["removed"] += 1
    STRIPS36["metres_out"] = round(STRIPS36["metres_out"] + _ln - _kept, 2)
assert STRIPS36["strips"] > 0, STRIPS36
_log36m("accent lights: %d line(s) that now ran inside the rooms cut back: %d piece(s) kept, %.2f m of line out (net %s)" % (
    STRIPS36["strips"], STRIPS36["pieces"], STRIPS36["metres_out"], STRIPS36["net_gone"]))

# the speakers (build36_audio) keep to the corridor: the rooms either side of it are private
_priv24["MB"] = (R_FI36 - 0.5, R_F36 + 0.5)
CAS20["objects"] = {"meshes": len(CASINO_P.added), "elements": len(CASINO_P.elements), "collisions": len(CASINO_P.collisions),
                    "lights": CASINO_P.count["lights"]}
RL20["medbay36"] = {"rooms": ROOMS36, "front_out": R_F36, "front_in": R_FI36, "corridor": [R_FI36, R_F36],
                    "gone": _gone36, "patient_rooms": _n_patient, "store_items": _items36, "strips": STRIPS36,
                    "doors": [d_["id"] for d_ in _d36],
                    "casino_objects": {k_: CAS20["objects"][k_] - _c36m0[k_] for k_ in _c36m0}}
_log36m("rooms: %d patient rooms, %s; doors %s..%s; the casino's project +%s" % (
    _n_patient, ", ".join("%s (%d items)" % (k_, v_) for k_, v_ in _items36.items()) + ", the operating theatre",
    _d36[0]["id"], _d36[-1]["id"], RL20["medbay36"]["casino_objects"]))
for _l in R36M_LOG:
    print("build36_medbay:", _l)
