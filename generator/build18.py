# build18 (kit r18; exec'd by build5.py after build17.py, before the shift -- design frame): THE MAINTENANCE LEVEL.
#
# The owner (2026-11-15): "add another level under cinema level that is built into the palace grey mesh this should be
# a area for maintenance it should have security panels few servers mop broom buckets sink restroom shower" -- and,
# asked: staff only (the doors stay locked for guests, a guest who gets in anyway is taken back to the Sky Deck), and
# the way down is a new stop of the Grand Lift at its bottom.
#
#   1. the Grand Lift's eighth stop, 10 m under the Palace Cinema's (design z 3908, world 14908): the elevator now
#      starts there (Position z 3908, the seven old stops keep their heights, the start floor is still the Casino
#      Ring). Its shaft runs on down to the new pit (3902.9) inside the station's stem: the front with the landing door,
#      the call panel's window and niche and r16's glass either side of the door, the sides and the back, the inside
#      skin, glowing corners, a pit floor and an underside. What the old pit left in the cabin's new way goes: its floor
#      and underside caps and the lift column's floor and plinth tiles over the shaft (all under the cinema deck); no
#      collision may stand in the cabin's path.
#   2. the maintenance level inside the grey stem under the cinema level: floor 3908, ceiling 3912.5 (just under the lift
#      column's floor). Where the lift lobby crosses the stem's thick wall (r 9..14) the station mesh is cut away (one
#      cut box). A lobby at the lift's doors with the Grand Lift's portal; a corridor south with five rooms off it:
#        security office  a wall of camera screens, the security desk (three screens), the Arasaka security consoles,
#                         wall control panels and fuse boxes, weapon lockers, a camera in the corner
#        server room      two rows of the dome's red-lit server racks, an Arasaka control panel, the station's power
#                         panel (a wall of fuse boxes and conduits), electrical cabinets
#        janitor closet   steel shelves with cleaning bottles and steel buckets, the mop in its bucket, brooms and a
#                         mop against the wall, brush and dustpan, a wet-floor sign, a steel utility sink, buckets
#        restroom         three toilet stalls, three urinals with dividers, two sink counters with mirrors, a towel rail
#        showers          four shower posts between glass screens, two shower cabins, lockers, a bench, towels
#      Every room has a real door (r17: the game's framed sliding double door, one door for everyone), locked for guests
#      (guard "maintenance"). Signs over the doors, MAINTENANCE / STAFF ONLY over the corridor, cameras, lights.
#   3. the level is a staff sector (MT "Maintenance level", guard "maintenance": eject) placed before the Grand Lift's
#      own (C0, which now reaches down to the new pit): standing in the cabin is the lift, stepping out is the level.
# Deterministic: no random choices.
import math as _m18

R18_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions), "cuts": len(CUTS),
             "doors": len(R17_LAYOUT["doors"])}
R18_LOG = []
R18_LAYOUT = {"rooms": {}, "props": {}, "doors": [], "signs": [], "lights": 0}


def _log18(*a):
    R18_LOG.append(" ".join(str(x) for x in a))


MT_Z = D1_Z - 10.0                      # 3908: the level's floor, 10 m under the Palace Cinema's stop
MT_H = 4.5
MT_CEIL = MT_Z + MT_H                   # 3912.5: its ceiling, under the lift column's floor (3912.75)
MT_DOOR_W, MT_DOOR_H = 3.0, 2.45        # every room's doorway: r17's framed double door (embedded), no transom
assert MT_CEIL < ATRIUM_FLOOR_Z - 0.2 and MT_CEIL < Z_CUT0 - 0.25

# =============================================================================================== 1. the Grand Lift
p.folder("CP Maintenance level", "#E8A33D")
_gl_old = [round(z, 4) for z in GLL["stops"]]
assert grand["Name"] == "Grand Lift" and abs(grand["Position"]["Z"] - D1_Z) < 1e-9 and len(grand["Floors"]) == 7, grand["Floors"]
_drop18 = grand["Position"]["Z"] - MT_Z
grand["Position"]["Z"] = MT_Z
for _f in grand["Floors"]:
    _f["Height"] = round(_f["Height"] + _drop18, 4)
grand["Floors"].insert(0, {"Height": 0.0, "Name": "Maintenance (staff only)", "Door": True})
grand["StartFloor"] = grand["StartFloor"] + 1          # still the Casino Ring
GL_BASE_Z = MT_Z                                      # build5_shift: the layout's grand_lift base_z (design frame)
GL18 = lift_info(grand)
LIFTS["Grand Lift"] = GL18
assert [round(z, 4) for z in GL18["stops"]] == [MT_Z] + _gl_old, (GL18["stops"], _gl_old)
_log18("Grand Lift: %d stops %s, the elevator at z %.1f, start floor %d (%s)" % (
    len(GL18["stops"]), [round(z, 1) for z in GL18["stops"]], MT_Z, grand["StartFloor"], grand["Floors"][grand["StartFloor"]]["Name"]))

# ---- the old pit out of the cabin's way
_SH = SHAFTS["Grand Lift"]
SH18_Z0 = MT_Z - GL18["below"]                     # 3902.9: the new pit
SH18_Z1 = _SH["z0"]                                # 3912.9: where the r12 shaft starts
assert abs(SH18_Z1 - (D1_Z - GL18["below"])) < 1e-6, SH18_Z1
_IN18 = (_SH["x0"] + 0.3, _SH["x1"] - 0.3, _SH["y0"] + 0.3, _SH["y1"] - 0.3)    # the shaft inside its walls
_CAB18 = (GL18["x"] + GL18["minx"], GL18["x"] + GL18["maxx"], GL18["y"] + GL18["miny"], GL18["y"] + GL18["maxy"])
_gone18 = {"pit caps": 0, "column floor": 0, "plinth": 0}
_PATH18 = (_CAB18[0] - 0.05, _CAB18[1] + 0.05, _CAB18[2] - 0.05, _CAB18[3] + 0.05)


def _tile_quad18(o):
    """A floor tile's footprint: its four corners (world x, y), turned and scaled as it lies."""
    q = o["Transform"]["Rotation"]
    qq = (0.0, 0.0, 0.0, 1.0) if q.get("IsIdentity") else (q["X"], q["Y"], q["Z"], q["W"])
    sc, pos = obj_scale(o), obj_pos(o)
    out = []
    for cx_, cy_ in ((-6.0, -6.0), (0.0, -6.0), (0.0, 0.0), (-6.0, 0.0)):
        v = _qrot16(qq, (cx_ * sc[0], cy_ * sc[1], 0.0))
        out.append((pos[0] + v[0], pos[1] + v[1]))
    return out


def _quad_hits_rect18(quad, r):
    """Does the convex quad overlap the axis rectangle r (x0, x1, y0, y1)? Separating axes: x, y and the quad's edges."""
    rect = [(r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3])]
    axes = [(1.0, 0.0), (0.0, 1.0)]
    for i_ in range(4):
        (ax_, ay_), (bx_, by_) = quad[i_], quad[(i_ + 1) % 4]
        axes.append((-(by_ - ay_), bx_ - ax_))
    for nx_, ny_ in axes:
        pa_ = [x_ * nx_ + y_ * ny_ for x_, y_ in quad]
        pb_ = [x_ * nx_ + y_ * ny_ for x_, y_ in rect]
        if max(pa_) <= min(pb_) or max(pb_) <= min(pa_):
            return False
    return True


for _k, _o in list(p.added.items()):
    _nm = _o.get("Name") or ""
    if _nm in ("Grand Lift shaft underside", "Grand Lift shaft pit"):
        p.delete(_k)
        _gone18["pit caps"] += 1
    elif _nm in ("lift column floor", "lift plinth", "lift plinth underside"):
        if _quad_hits_rect18(_tile_quad18(_o), _PATH18):
            p.delete(_k)
            _gone18["column floor" if _nm == "lift column floor" else "plinth"] += 1
assert _gone18["pit caps"] == 8, _gone18
# what stays in the cabin's new path (its footprint, from just under the new stop up to the cinema stop): nothing solid
_in_path = []
for _k, _c in p.collisions.items():
    for _mn, _mx in coll_aabb(_c):
        if (_mx[0] > _CAB18[0] + 0.03 and _mn[0] < _CAB18[1] - 0.03 and _mx[1] > _CAB18[2] + 0.03 and _mn[1] < _CAB18[3] - 0.03
                and _mx[2] > MT_Z - 0.6 and _mn[2] < D1_Z - 0.01):
            _in_path.append(_c["Name"])
assert not _in_path, ("collision in the cabin's new path", _in_path)
_vis_path = []
for _k, _o in p.added.items():
    _pth = (_o.get("Mesh") or {}).get("Path")
    if _pth not in ASSET_BOUNDS16:
        continue
    _mn, _mx = box_world_aabb(_o, *ASSET_BOUNDS16[_pth], scale=obj_scale(_o))
    if (_mx[0] > _CAB18[0] + 0.03 and _mn[0] < _CAB18[1] - 0.03 and _mx[1] > _CAB18[2] + 0.03 and _mn[1] < _CAB18[3] - 0.03
            and _mx[2] > MT_Z - 0.6 and _mn[2] < D1_Z - 0.02):
        _vis_path.append(_o.get("Name"))
assert not _vis_path, ("a mesh in the cabin's new path", _vis_path)
_log18("the old pit: %s out; the cabin's new path (x %.2f..%.2f y %.2f..%.2f z %.1f..%.1f) clear of collision and meshes" % (
    _gone18, _CAB18[0], _CAB18[1], _CAB18[2], _CAB18[3], MT_Z - 0.6, D1_Z))

# ---- the shaft on down to the new pit
_c4 = _SH["corners"]
_n18 = _SH["front"]
_s18 = lw({"x": 0.0, "y": 0.0, "yaw": GL18["yaw"]}, 1.0, 0.0)
_door_u18 = GL18["door_c"] - (GL18["minx"] - SHAFT_C - SHAFT_T)
_pw18 = [(u_, w_, h_, [z_ for z_ in zs_ if z_ < SH18_Z1]) for u_, w_, h_, zs_ in panel_windows(GL18, _c4["fl"], _c4["fr"])]
assert len(_pw18) == 1 and len(_pw18[0][3]) == 1, _pw18
_n0_sh = len(p.added)
shaft_face(_c4["fl"], _c4["fr"], SH18_Z0, SH18_Z1, _n18, [(_door_u18, GL18["door_w"], GL18["door_h"], [MT_Z])] + _pw18,
           A["AR_WALL"], "Grand Lift shaft front")
shaft_face(_c4["fr"], _c4["br"], SH18_Z0, SH18_Z1, _s18, [], A["AR_WALL"], "Grand Lift shaft side")
shaft_face(_c4["bl"], _c4["fl"], SH18_Z0, SH18_Z1, (-_s18[0], -_s18[1]), [], A["AR_WALL"], "Grand Lift shaft side")
shaft_face(_c4["br"], _c4["bl"], SH18_Z0, SH18_Z1, (-_n18[0], -_n18[1]), [], A["AR_WALL"], "Grand Lift shaft back")
# the call panel's niche at the new stop (panel_niches would add every floor's again)
_px18 = panel_x(GL18)
chord_wall(lw(GL18, _px18 - PANEL_WIN_W / 2.0, GL18["wall_y"] + NICHE_BACK), lw(GL18, _px18 + PANEL_WIN_W / 2.0, GL18["wall_y"] + NICHE_BACK),
           MT_Z + PANEL_Z - PANEL_WIN_H / 2.0, [(A["AR_WALL"], PANEL_WIN_H)], _n18, app="default", name="Grand Lift call panel niche",
           collision=False)
_pq18 = lw(GL18, _px18, GL18["wall_y"])
PANEL_LOG.append((GL18["name"], round(_pq18[0], 3), round(_pq18[1], 3), round(MT_Z + PANEL_Z, 3)))
_xs18, _ys18 = [q[0] for q in _c4.values()], [q[1] for q in _c4.values()]
cap(min(_xs18), min(_ys18), max(_xs18), max(_ys18), SH18_Z0, False, "Grand Lift shaft underside")
cap(min(_xs18), min(_ys18), max(_xs18), max(_ys18), SH18_Z0 + 0.02, True, "Grand Lift shaft pit")
_faces18 = [(_c4["fl"], _c4["fr"], _n18), (_c4["fr"], _c4["br"], _s18), (_c4["br"], _c4["bl"], (-_n18[0], -_n18[1])),
            (_c4["bl"], _c4["fl"], (-_s18[0], -_s18[1]))]
_lines18 = corner_lines(_c4, _faces18, SH18_Z0, SH18_Z1, "Grand Lift shaft corner light")
_shaft_new = len(p.added) - _n0_sh
# r16's glass and metal either side of the door at the new landing
_F18 = _lift_face(GL18, ["Grand Lift shaft front"], [])
R18_LANDING = []
_cut18, _back18 = landing_glass16(_F18, only=[MT_Z], out=R18_LANDING)
# the inside skin of the new stretch (every module twinned facing in, as r16 did above) and its glowing inside corners
_names18 = {"Grand Lift shaft front", "Grand Lift shaft side", "Grand Lift shaft back"}
_skin18 = [o for o in p.added.values() if (o.get("Name") or "") in _names18 and (o.get("Mesh") or {}).get("Path") == _AR["path"]
           and obj_pos(o)[2] < SH18_Z1 - 0.01]
for o in _skin18:
    _yaw, _sc, _pos = obj_yaw(o), obj_scale(o), obj_pos(o)
    _c, _s = _m18.cos(_m18.radians(_yaw)), _m18.sin(_m18.radians(_yaw))
    _lx, _ly = -_AR_LX * _sc[0], _AR_TH * _sc[1]
    p.mesh(_AR["path"], (_pos[0] + _lx * _c - _ly * _s, _pos[1] + _lx * _s + _ly * _c, _pos[2]), yaw=_yaw + 180.0,
           scale=_sc, app=o["Mesh"].get("Appearance") or "default", name="Grand Lift shaft inside")
_ccx18 = sum(q[0] for q in _c4.values()) / 4.0
_ccy18 = sum(q[1] for q in _c4.values()) / 4.0
_in_lines18 = 0
for _pa, _pb in ((_c4["fl"], _c4["fr"]), (_c4["fr"], _c4["br"]), (_c4["br"], _c4["bl"]), (_c4["bl"], _c4["fl"])):
    _mx_, _my_ = (_pa[0] + _pb[0]) / 2.0, (_pa[1] + _pb[1]) / 2.0
    _ln = _m18.hypot(_mx_ - _ccx18, _my_ - _ccy18)
    _no = ((_mx_ - _ccx18) / _ln, (_my_ - _ccy18) / _ln)
    _lf = _m18.hypot(_pb[0] - _pa[0], _pb[1] - _pa[1])
    _du = ((_pb[0] - _pa[0]) / _lf, (_pb[1] - _pa[1]) / _lf)
    _ni = (-_no[0], -_no[1])
    for _u in (_AR_TH + 0.11, _lf - _AR_TH - 0.11):
        xy_put(ARA_GLOW, _pa[0] + _du[0] * _u + _ni[0] * (_AR_TH + 0.05), _pa[1] + _du[1] * _u + _ni[1] * (_AR_TH + 0.05), SH18_Z0,
               yaw=_yaw_of(_ni), scale=(0.06, 0.25, (SH18_Z1 - SH18_Z0) / 8.0), anchor=(-1.5, 0.2, 0.0), app="emissive",
               name="Grand Lift shaft inside corner light")
        _in_lines18 += 1
_SH["z0"] = SH18_Z0
_log18("Grand Lift shaft down to %.2f: %d pieces (%d corner lights), glass at the new landing (%d modules cut, %d put back, "
       "%s), inside skin %d, inside corner lights %d" % (SH18_Z0, _shaft_new, _lines18, _cut18, _back18,
                                                          {k: R18_LANDING[0][k] for k in ("panes", "posts", "lights")}, len(_skin18), _in_lines18))

# =============================================================================================== 2. the level
# the plan (design frame): the lobby before the lift's doors, the corridor south, three rooms east, two west
X_W, X_CW, X_CE, X_JE, X_E = -15012.0, -15000.0, -14995.0, -14987.0, -14983.0
Y_N, Y_JR, Y_SV, Y_RH, Y_S = -5012.0, -5018.0, -5024.0, -5028.0, -5036.0
LB_X0, LB_X1, LB_Y0, LB_Y1 = -15004.5, -14990.5, Y_N, _SH["y0"]
ROOMS18 = {
    "lobby": (LB_X0, LB_X1, LB_Y0, LB_Y1),
    "corridor": (X_CW, X_CE, Y_S, Y_N),
    "security office": (X_W, X_CW, Y_SV, Y_N),
    "server room": (X_W, X_CW, Y_S, Y_SV),
    "janitor closet": (X_CE, X_JE, Y_JR, Y_N),
    "restroom": (X_CE, X_E, Y_RH, Y_JR),
    "showers": (X_CE, X_E, Y_S, Y_RH),
}
FLOOR18 = {"restroom": "mikoshi_white", "showers": "mikoshi_white"}
for _nm, (_x0, _x1, _y0, _y1) in ROOMS18.items():
    _far = max(_m18.hypot(x_ - CX, y_ - CY) for x_ in (_x0, _x1) for y_ in (_y0, _y1))
    assert _far <= ATRIUM_FLOOR_R, (_nm, _far)       # under the lift column's floor everywhere
    R18_LAYOUT["rooms"][_nm] = [_x0, _x1, _y0, _y1]
R18_LAYOUT["level"] = {"z": MT_Z, "ceiling": MT_CEIL, "door": [MT_DOOR_W, MT_DOOR_H]}

# ---- the station mesh: cut away where the lobby crosses the stem's wall (r 9..14), floor to the column cut
_cuts0_18 = len(CUTS)
CUT18 = (LB_X0 - 0.7, LB_X1 + 0.1, Y_N - 3.0, _SH["y0"] + 0.06, MT_Z - 0.03, Z_CUT0 + 0.01)   # west: the wall pokes 0.1 m into the office
cut_y(*CUT18, "maintenance lobby")
R18_LAYOUT["cut"] = {"box": [round(v, 3) for v in CUT18], "ops": len(CUTS) - _cuts0_18}

# ---- floors, the threshold into the lift, ceilings, collision
_floor_ids18 = []


def slab18(x0, x1, y0, y1, z, up, app, name):
    """Arasaka floor tiles (at most 6 m) exactly over [x0,x1]x[y0,y1]: walking side up at z, or turned over (a ceiling)."""
    nx_ = max(1, int(_m18.ceil((x1 - x0) / 6.0 - 1e-9)))
    ny_ = max(1, int(_m18.ceil((y1 - y0) / 6.0 - 1e-9)))
    w_, h_ = (x1 - x0) / nx_, (y1 - y0) / ny_
    for i_ in range(nx_):
        for j_ in range(ny_):
            xy_put(A["AR_FLOOR"], x0 + w_ * (i_ + 0.5), y0 + h_ * (j_ + 0.5), z + (0.004 if up else -0.004),
                   scale=(w_ / 6.0 + 0.004, h_ / 6.0 + 0.004, 1), app=app, anchor=(-3, -3, 0.003), pitch=0.0 if up else 180.0,
                   name=name)
    return nx_ * ny_


_tiles18 = {"floor": 0, "ceiling": 0}
for _nm, (_x0, _x1, _y0, _y1) in ROOMS18.items():
    _tiles18["floor"] += slab18(_x0, _x1, _y0, _y1, MT_Z, True, FLOOR18.get(_nm, "darkgrey_ep1"), "maintenance %s floor" % _nm)
    _tiles18["ceiling"] += slab18(_x0, _x1, _y0, _y1, MT_CEIL, False, "matte", "maintenance %s ceiling" % _nm)
    _floor_ids18.append(p.box_minmax((_x0, _y0, MT_Z - 0.5), (_x1, _y1, MT_Z), name="maintenance %s floor collision" % _nm))
# the threshold between the shaft's front and the cabin (as every landing's walkway reaches it): floor up to 5 cm from the cab
_dxy18 = door_point(GL18)
_TH18 = (_dxy18[0] - 1.6, _dxy18[0] + 1.6, _SH["y0"], _CAB18[2] - 0.05)
assert _TH18[3] > _TH18[2] + 0.5, _TH18
slab18(_TH18[0], _TH18[1], _TH18[2], _TH18[3], MT_Z, True, "darkgrey_ep1", "maintenance lift threshold")
_floor_ids18.append(p.box_minmax((_TH18[0], _TH18[2], MT_Z - 1.0), (_TH18[1], _TH18[3], MT_Z), name="maintenance lift threshold floor collision"))
R18_LAYOUT["threshold"] = [round(v, 3) for v in _TH18]
_log18("level: %d rooms, %d floor tiles, %d ceiling tiles, %d floor collision boxes (threshold y %.2f..%.2f, the cab from %.2f)" % (
    len(ROOMS18), _tiles18["floor"], _tiles18["ceiling"], len(_floor_ids18), _TH18[2], _TH18[3], _CAB18[2]))

# ---- walls
WALL18 = A["AR_WALL"]
DOORWAYS18 = []
_walls18 = {"pieces": 0, "collisions": 0, "doorways": 0}


def wall18(pa, pb, faces, name, doors=()):
    """A wall pa->pb (axis-aligned), floor to ceiling. faces: the unit normals of its visible sides (one against the
    hull or the void, two between rooms). doors: [(u0, u1, src, doorway name)] along pa->pb, MT_DOOR_H high, the wall
    carried on over each. Collision: per solid run, behind the only face or centred on a two-faced wall."""
    dx_, dy_ = pb[0] - pa[0], pb[1] - pa[1]
    L_ = _m18.hypot(dx_, dy_)
    d_ = (dx_ / L_, dy_ / L_)
    at = lambda u: (pa[0] + d_[0] * u, pa[1] + d_[1] * u)
    n0 = len(p.added)
    doors = sorted(doors)
    cuts_ = [0.0] + [v for (u0, u1, _s, _n) in doors for v in (u0, u1)] + [L_]
    solid = [(a_, b_) for a_, b_ in zip(cuts_[0::2], cuts_[1::2]) if b_ - a_ > 0.02]
    for f_ in faces:
        for ua, ub in solid:
            chord_wall(at(ua), at(ub), MT_Z, wall_rows(WALL18, MT_H, 5.0), f_, name=name, collision=False)
        for (u0, u1, _s, _n) in doors:
            chord_wall(at(u0), at(u1), MT_Z + MT_DOOR_H, wall_rows(WALL18, MT_H - MT_DOOR_H, 5.0), f_, name=name + " lintel",
                       collision=False)
    for ua, ub in solid:
        c_ = at((ua + ub) / 2.0)
        if len(faces) == 1:
            c_, th_ = (c_[0] - faces[0][0] * 0.15, c_[1] - faces[0][1] * 0.15), 0.3
        else:
            th_ = 0.2
        p.box((c_[0], c_[1], MT_Z + MT_H / 2.0), (ub - ua, th_, MT_H), yaw=_m18.degrees(_m18.atan2(d_[1], d_[0])),
              name=name + " collision")
        _walls18["collisions"] += 1
    ids_ = list(p.added)[n0:]
    _walls18["pieces"] += len(ids_)
    for (u0, u1, src, dn) in doors:
        assert abs((u1 - u0) - MT_DOOR_W) < 1e-6, (dn, u0, u1)
        DOORWAYS18.append({"src": src, "name": dn, "pa": at(u0), "pb": at(u1), "z0": MT_Z, "h": MT_DOOR_H,
                           "face": faces[0], "ids": ids_})
        _walls18["doorways"] += 1


_N, _S, _E, _W = (0.0, 1.0), (0.0, -1.0), (1.0, 0.0), (-1.0, 0.0)      # the way a face looks
wall18((LB_X0, LB_Y1), (_SH["x0"], LB_Y1), [_S], "maintenance lobby north wall")
wall18((_SH["x1"], LB_Y1), (LB_X1, LB_Y1), [_S], "maintenance lobby north wall")
wall18((LB_X0, LB_Y0), (LB_X0, LB_Y1), [_E], "maintenance lobby west wall")
wall18((LB_X1, LB_Y0), (LB_X1, LB_Y1), [_W], "maintenance lobby east wall")
wall18((X_W, Y_N), (LB_X0, Y_N), [_S], "maintenance security office north wall")
wall18((LB_X0, Y_N), (X_CW, Y_N), [_N, _S], "maintenance lobby south wall")
wall18((X_CE, Y_N), (LB_X1, Y_N), [_N, _S], "maintenance lobby south wall")
wall18((LB_X1, Y_N), (X_JE, Y_N), [_S], "maintenance janitor closet north wall")
wall18((X_CW, Y_S), (X_CW, Y_N), [_E, _W], "maintenance corridor west wall",
       doors=[(3.5, 6.5, "server room", "maintenance server room"), (17.5, 20.5, "staff room", "maintenance security office")])
wall18((X_CE, Y_S), (X_CE, Y_N), [_W, _E], "maintenance corridor east wall",
       doors=[(2.5, 5.5, "staff room", "maintenance showers"), (11.5, 14.5, "staff room", "maintenance restroom"),
              (19.5, 22.5, "staff room", "maintenance janitor closet")])
wall18((X_W, Y_S), (X_W, Y_N), [_E], "maintenance west wall")
wall18((X_W, Y_SV), (X_CW, Y_SV), [_N, _S], "maintenance security office south wall")
wall18((X_CE, Y_JR), (X_JE, Y_JR), [_N, _S], "maintenance janitor closet south wall")
wall18((X_JE, Y_JR), (X_E, Y_JR), [_S], "maintenance restroom north wall")
wall18((X_JE, Y_JR), (X_JE, Y_N), [_W], "maintenance janitor closet east wall")
wall18((X_E, Y_S), (X_E, Y_JR), [_W], "maintenance east wall")
wall18((X_CE, Y_RH), (X_E, Y_RH), [_N, _S], "maintenance restroom south wall")
wall18((X_W, Y_S), (X_E, Y_S), [_N], "maintenance south wall")
# the corridor's mouth: a lintel over it from 3 m, both faces (no collision: over everyone's head)
for _f in (_N, _S):
    chord_wall((X_CW, Y_N), (X_CE, Y_N), MT_Z + 3.0, [(WALL18, MT_H - 3.0)], _f, name="maintenance corridor mouth lintel", collision=False)
_log18("walls: %(pieces)d pieces, %(collisions)d collision boxes, %(doorways)d doorways" % _walls18)

# ---- the Grand Lift's portal at the new landing
lift_entrance(GL18, MT_Z, "GRAND LIFT", CYAN, MT_H, "Maintenance level")
R18_LAYOUT["entrance"] = ENTRANCES[-1]

# =============================================================================================== props
PROPS18 = {}
DEC18 = B + "decoration\\"


def prop(path, x, y, z, yaw=0.0, scale=1.0, app="default", name="maintenance prop", pitch=0.0, roll=0.0):
    PROPS18[name] = PROPS18.get(name, 0) + 1
    return p.mesh(path, (x, y, z), yaw=yaw, pitch=pitch, roll=roll, scale=scale, app=app, name=name)


def solid18(x0, y0, x1, y1, z1, name):
    """Collision for furniture: an axis box from the floor to z1 above it."""
    return p.box_minmax((min(x0, x1), min(y0, y1), MT_Z), (max(x0, x1), max(y0, y1), MT_Z + z1), name=name + " collision")


def ceil_light(x, y, lx, ly, name):
    """A light panel in the ceiling, lx along x by ly along y."""
    xy_put(ORB_LIGHT, x, y, MT_CEIL - 0.02, scale=(lx / 6.17, ly / 6.0, 1), anchor=(3.085, -3.0, -0.061), app="default", name=name)


def lamp(x, y, z, inten, rad, name, temp=None, color=None):
    R18_LAYOUT["lights"] += 1
    return p.light((x, y, z), inten, rad, temp=temp, color=color, name=name)


def sign18(text, x, y, z, yaw, scale=1.0, app=GLOW, name="maintenance sign"):
    plate_text(text, x, y, z, yaw, scale=scale, app=app, name=name)
    R18_LAYOUT["signs"].append({"text": text, "x": round(x, 3), "y": round(y, 3), "z": round(z, 3), "yaw": yaw, "scale": scale})


RACK18 = custom("cp_server_rack")
PANEL_A18 = B + "decoration\\electronics\\devices\\circuit_device\\hardware_control_panel_a.mesh"
PANEL_B18 = B + "decoration\\electronics\\devices\\circuit_device\\hardware_control_panel_b.mesh"
CONSOLE_C18 = DEC18 + "furniture\\lab\\arasaka_control_panel\\arasaka_control_panel_c.mesh"
CONSOLE_D18 = DEC18 + "furniture\\lab\\arasaka_control_panel\\arasaka_control_panel_d.mesh"
CONSOLE_F18 = DEC18 + "furniture\\lab\\arasaka_control_panel\\arasaka_control_panel_f.mesh"
FUSE_WALL18 = DEC18 + "electronics\\attachments\\fuse_box_large\\fuse_box_large_a.mesh"
FUSE_BOX18 = DEC18 + "electronics\\attachments\\fuse_box_small\\fuse_box_small_a.mesh"
CABINET18 = DEC18 + "public_utility\\generator\\electrical_box\\electrical_box_a.mesh"
CAMERA18 = DEC18 + "electronics\\security\\corpo_security_camera\\corpo_security_camera_a_indoor.mesh"
WLOCKER18 = B + "gameplay\\weapon_locker_neomilitary\\weapon_locker_neomilitary_a.mesh"
SHELF18 = DEC18 + "furniture\\industrial\\industrial_shelf\\industrial_shelf_c.mesh"
SHELF18_BOARDS = (0.085, 0.575, 1.055)          # the tops of the shelf's lower three boards over its feet
BOTTLES18 = [DEC18 + "sanitation\\cleaning\\bottle_disinfectant\\bottle_disinfectant_%s.mesh" % k for k in ("a", "c", "e")]
CLEAN18 = DEC18 + "sanitation\\cleaning\\cleaning_tool_a_%s.mesh"
BUCKET18 = DEC18 + "containers\\buckets\\bucket\\bucket_%s.mesh"
UTIL_SINK18 = DEC18 + "furniture\\lab\\morgue_sink\\morgue_sink_a.mesh"
TOILET18 = DEC18 + "furniture\\bathroom\\rich_toilet\\rich_toilet_a.mesh"
URINAL18 = DEC18 + "furniture\\bathroom\\urinals_1\\urinals_1_a_neomil.mesh"
URINAL_WALL18 = DEC18 + "furniture\\bathroom\\urinals_1\\urinals_1_a_neomil_wall.mesh"
SINK18 = B + "architecture\\common\\int\\int_mlt_office_bathroom_a\\int_mlt_office_bathroom_sink_a_l200.mesh"
MIRROR18 = DEC18 + "furniture\\bathroom\\mirror\\mirror_a.mesh"
STALL18 = B + "architecture\\common\\int\\int_mlt_orbital_station_a\\int_mlt_orbital_station_a_cubicle_wall.mesh"
SHOWER18 = DEC18 + "furniture\\bathroom\\neomilitary_industrial_shower\\neomilitary_industrial_shower_a.mesh"
CABIN18 = DEC18 + "furniture\\bathroom\\neomilitary_industrial_shower\\neomilitary_industrial_shower_b.mesh"
TOWEL_RACK18 = DEC18 + "furniture\\bathroom\\towel_rack\\towel_rack_%s.mesh"
BENCH18 = B + "architecture\\japan_town\\scavengers\\gym\\gym_lockeroom_bench_long.mesh"
TOWEL18 = DEC18 + "textiles\\bathwear\\towel\\towel_b_folded_pile.mesh"
BLUE18, RED18, AMBER18 = (0.45, 0.72, 1.0), (1.0, 0.07, 0.05), (1.0, 0.62, 0.25)

# ---- the lobby
ceil_light(-14997.5, -5008.2, 6.0, 0.6, "maintenance lobby ceiling light")
lamp(-15001.8, -5008.0, MT_Z + 3.6, 650, 8, "maintenance lobby light", temp=5200)
lamp(-14993.2, -5008.0, MT_Z + 3.6, 650, 8, "maintenance lobby light", temp=5200)
for _y in (-5007.6, -5009.4):           # fuse boxes on the east wall
    prop(FUSE_BOX18, LB_X1 - 0.005, _y, MT_Z + 1.45, yaw=90.0, name="maintenance fuse box")
R18_LAYOUT["cameras"] = []        # r36: the level's three security cameras (their mounts) for the CCTV (build28b)


def cam18(x, y, yaw, area, pitch):
    """A security camera under the ceiling: its bracket (the mesh's local +x end) along yaw, its lens the other way,
    tilted down by pitch degrees (r36: roll = pitch, as build28b's; it hung level before). Its mount goes to the
    layout: build28b makes it one of the CCTV's cameras ("MAKE SCREENS WORK FOR CAMERAS DOWN HERE TOO")."""
    prop(CAMERA18, x, y, MT_CEIL - 0.02, yaw=yaw, roll=pitch, name="maintenance security camera")
    R18_LAYOUT["cameras"].append({"area": area, "x": round(x, 3), "y": round(y, 3), "z": round(MT_CEIL - 0.02, 3),
                                  "yaw": round(yaw, 3), "pitch": pitch})


cam18(LB_X0 + 0.45, Y_N + 0.45, _m18.degrees(_m18.atan2(_dxy18[1] - (Y_N + 0.45), _dxy18[0] - (LB_X0 + 0.45))) - 180.0,
      "lobby", -24.0)
sign18("MAINTENANCE", -14997.5, Y_N + 0.06, MT_Z + 3.55, 0.0, scale=1.25)
sign18("STAFF ONLY", -14997.5, Y_N + 0.06, MT_Z + 3.12, 0.0, scale=0.9, app="moth_bar_red")
sign18("GRAND LIFT", -14997.5, Y_N - 0.06, MT_Z + 3.5, 180.0, scale=1.0)

# ---- the corridor
for _y0, _y1 in ((Y_S + 0.5, -5024.0), (-5024.0, Y_N - 0.5)):
    ceil_light(-14997.5, (_y0 + _y1) / 2.0, 0.5, _y1 - _y0, "maintenance corridor ceiling light")
for _y in (-5015.0, -5022.0, -5029.0, -5034.5):
    lamp(-14997.5, _y, MT_Z + 3.7, 520, 7, "maintenance corridor light", temp=4800)
# glowing strips along both sides of the floor, broken at the doorways
_strips18 = 0
for _x, _runs in ((X_CW + 0.35, ((Y_S, -5032.5), (-5029.5, -5018.5), (-5015.5, Y_N))),
                  (X_CE - 0.35, ((Y_S, -5033.5), (-5030.5, -5024.5), (-5021.5, -5016.5), (-5013.5, Y_N)))):
    for _a, _b in _runs:
        if _b - _a < 1.0:
            continue
        strip_xy(_x, (_a + _b) / 2.0, MT_Z, along_y=True, length=_b - _a - 0.4, name="maintenance corridor floor light")
        _strips18 += 1
# panels and boxes on the walls between the doors
prop(FUSE_BOX18, X_CW + 0.005, -5023.6, MT_Z + 1.5, yaw=-90.0, name="maintenance fuse box")
prop(FUSE_BOX18, X_CW + 0.005, -5022.4, MT_Z + 1.5, yaw=-90.0, name="maintenance fuse box")
prop(PANEL_A18, X_CW + 0.127, -5026.4, MT_Z + 1.55, yaw=0.0, name="maintenance security panel")
prop(PANEL_B18, X_CE - 0.005, -5027.5, MT_Z + 1.55, yaw=180.0, name="maintenance security panel")
prop(PANEL_B18, X_CE - 0.005, -5019.0, MT_Z + 1.55, yaw=180.0, name="maintenance security panel")
cam18(-14997.5, Y_S + 0.45, -90.0, "corridor", -14.0)
prop(CLEAN18 % "wet_sign_a", X_CE - 0.7, -5025.2, MT_Z, yaw=30.0, name="maintenance wet floor sign")
# the signs over the doors (corridor side)
for _txt, _x, _y, _yaw in (("SECURITY", X_CW + 0.06, -5017.0, -90.0), ("SERVER ROOM", X_CW + 0.06, -5031.0, -90.0),
                           ("JANITOR", X_CE - 0.06, -5015.0, 90.0), ("RESTROOM", X_CE - 0.06, -5023.0, 90.0),
                           ("SHOWERS", X_CE - 0.06, -5032.0, 90.0)):
    sign18(_txt, _x, _y, MT_Z + MT_DOOR_H + 0.2, _yaw, scale=1.0)

# ---- the security office (x -15012..-15000, y -5024..-5012; its door in the east wall at y -5017)
# the camera wall (west): 4 x 3 screens, its name over them
_scr18 = 0
R18_LAYOUT["camera_wall"] = []    # r36: the wall's screens (their faces: middle, normal, size) for the CCTV (build28b)
for _ci, _yc in enumerate((-5015.3, -5017.1, -5018.9, -5020.7)):
    for _ri, _zb in enumerate((0.9, 1.9, 2.9)):
        xy_put(SCREEN, X_W + 0.06, _yc, MT_Z + _zb, yaw=-90.0, scale=(1.7 / 1.5, 1, 0.95), anchor=(-0.75, 0.05, 0),
               app="default" if (_ci + _ri) % 3 == 0 else "default_dim", name="maintenance camera screen")
        R18_LAYOUT["camera_wall"].append({"col": _ci, "row": _ri, "x": round(X_W + 0.06, 3), "y": _yc,
                                          "z": round(MT_Z + _zb + 0.475, 3), "nx": 1.0, "ny": 0.0, "w": 1.7, "h": 0.95})
        _scr18 += 1
sign18("SECURITY", X_W + 0.08, -5018.0, MT_Z + 3.95, -90.0, scale=0.9)
lamp(X_W + 1.6, -5018.0, MT_Z + 2.4, 500, 6, "maintenance camera wall glow", color=BLUE18)
# the security desk facing the screens: three screens, its chair east of it
_sdx, _sdy = -15008.2, -5018.0
xy_put(DESK_C, _sdx, _sdy, MT_Z, yaw=-90.0, name="maintenance security desk")
p.box((_sdx, _sdy, MT_Z + 0.4), (1.6, 2.8, 0.8), name="maintenance security desk collision")
xy_put(CHAIR_CORPO, _sdx + 1.2, _sdy, MT_Z, yaw=90.0, name="maintenance security chair")
for _dy in (-0.75, 0.0, 0.75):
    xy_put(MONITOR, _sdx + 0.25, _sdy + _dy, MT_Z + 0.81 + 0.21, yaw=90.0, name="maintenance security desk screen")
# the Arasaka security consoles along the north wall, facing in, two chairs
# r36 (the owner: "MAINTENANCE LEVER - SCREENS BACKWARDS IN SECURITY"): the two low consoles (arasaka_control_panel_c,
# x -2.0..0, y 0..0.76 about their pivot) stood at yaw 180 with their fronts to the wall and their vented backs to the
# room; at yaw 0 their fronts face the room (south) -- the same x span, their backs on the wall. The tall one (_d, its
# screens) was right.
prop(CONSOLE_C18, -15011.7 + 2.004, Y_N - 0.77, MT_Z, yaw=0.0, name="maintenance security console")
prop(CONSOLE_C18, -15009.65 + 2.004, Y_N - 0.77, MT_Z, yaw=0.0, name="maintenance security console")
prop(CONSOLE_D18, -15007.6, Y_N - 0.05, MT_Z, yaw=180.0, name="maintenance security console")
solid18(-15011.72, Y_N - 1.36, -15005.58, Y_N, 1.3, "maintenance security consoles")
for _x in (-15010.7, -15008.65):
    xy_put(CHAIR_CORPO, _x, Y_N - 1.75, MT_Z, yaw=0.0, name="maintenance security chair")
# control panels, fuse boxes and weapon lockers on the south wall
for _x in (-15011.0, -15009.8):
    prop(PANEL_A18, _x, Y_SV + 0.127, MT_Z + 1.6, yaw=90.0, name="maintenance security panel")
for _x in (-15008.2, -15007.2):
    prop(FUSE_BOX18, _x, Y_SV + 0.005, MT_Z + 1.45, yaw=0.0, name="maintenance fuse box")
for _x in (-15005.6, -15005.0, -15004.4):          # their fronts (local +x) to the room (north)
    prop(WLOCKER18, _x, Y_SV + 0.263, MT_Z, yaw=90.0, name="maintenance weapon locker")
solid18(-15005.9, Y_SV, -15004.1, Y_SV + 0.52, 2.0, "maintenance weapon lockers")
cam18(X_CW - 0.45, Y_SV + 0.45, -45.0, "security office", -26.0)
ceil_light(-15006.0, -5015.2, 5.0, 0.6, "maintenance security office ceiling light")
ceil_light(-15006.0, -5021.0, 5.0, 0.6, "maintenance security office ceiling light")
lamp(-15006.0, -5015.5, MT_Z + 3.7, 600, 8, "maintenance security office light", temp=5200)
lamp(-15006.0, -5021.0, MT_Z + 3.7, 600, 8, "maintenance security office light", temp=5200)

# ---- the server room (x -15012..-15000, y -5036..-5024; its door in the east wall at y -5031)
SRV18_ROWS = ((-5026.4, 180.0), (-5031.6, 0.0))      # (y, yaw): the racks' fronts face the aisle between the rows
_rx0 = X_W + 0.8 + 0.41
_racks18 = 0
for _ry, _ryaw in SRV18_ROWS:
    for _i in range(6):
        p.mesh(RACK18["path"], (_rx0 + 0.82 * _i, _ry, MT_Z), yaw=_ryaw, name="maintenance server rack")
        _racks18 += 1
    p.box((_rx0 + 0.82 * 2.5, _ry, MT_Z + 1.2), (6 * 0.82, 1.15, 2.4), name="maintenance server rack collision")
    for _i in (1, 4):
        lamp(_rx0 + 0.82 * _i, _ry + (1.3 if _ryaw == 0.0 else -1.3), MT_Z + 2.8, 600, 5, "maintenance server room red light", color=RED18)
PROPS18["maintenance server rack"] = _racks18
prop(CONSOLE_F18, -15004.5, Y_SV - 0.01, MT_Z, yaw=180.0, name="maintenance server room control panel")
solid18(-15004.51, Y_SV - 1.32, -15002.49, Y_SV, 1.34, "maintenance server room control panel")
xy_put(CHAIR_CORPO, -15003.5, Y_SV - 2.1, MT_Z, yaw=0.0, name="maintenance server room chair")
prop(FUSE_WALL18, -15006.0, Y_S + 0.145, MT_Z + 1.76, yaw=0.0, name="maintenance power panel")
solid18(-15009.05, Y_S, -15002.95, Y_S + 0.72, 3.5, "maintenance power panel")
for _y in (-5034.9, -5033.85):
    prop(CABINET18, X_CW - 0.25, _y, MT_Z, yaw=0.0, name="maintenance electrical cabinet")
solid18(X_CW - 0.49, -5035.38, X_CW, -5033.37, 1.75, "maintenance electrical cabinets")
sign18("POWER", -15006.0, Y_S + 0.06, MT_Z + 3.7, 0.0, scale=0.8, app="moth_bar_red")
for _y in (-5026.4 - 2.3, -5031.6 + 2.3):
    ceil_light(-15007.5, _y, 7.0, 0.4, "maintenance server room ceiling light")
lamp(-15003.5, -5029.0, MT_Z + 3.4, 600, 7, "maintenance server room light", temp=5600)

# ---- the janitor closet (x -14995..-14987, y -5018..-5012; its door in the west wall at y -5015)
_shx = X_JE - 0.333 - 0.02
_shelf18 = 0
for _sy in (Y_N - 0.75, Y_N - 2.05):
    prop(SHELF18, _shx, _sy, MT_Z, yaw=0.0, name="maintenance supply shelf")
    _shelf18 += 1
    for _bi, _bz in enumerate(SHELF18_BOARDS):
        for _j, _oy in enumerate((-0.42, -0.14, 0.14, 0.42)):
            if _bi == 0:            # the bottom board: steel buckets; the two above: cleaning bottles
                if _j in (0, 2):
                    prop(BUCKET18 % "c", _shx, _sy + _oy + 0.14, MT_Z + _bz, yaw=15.0 * _j, app="steel", name="maintenance steel bucket")
                continue
            prop(BOTTLES18[(_j + _bi) % 3], _shx - 0.05, _sy + _oy, MT_Z + _bz, yaw=10.0 * _j, name="maintenance cleaning bottle")
solid18(_shx - 0.34, Y_N - 2.69, X_JE, Y_N - 0.1, 2.05, "maintenance supply shelves")
prop(UTIL_SINK18, -14990.4, Y_JR + 0.01, MT_Z, yaw=180.0, name="maintenance utility sink")
solid18(-14991.62, Y_JR, -14989.18, Y_JR + 0.84, 0.95, "maintenance utility sink")
prop(CLEAN18 % "mop_bucket_a", -14992.7, -5017.15, MT_Z, yaw=15.0, name="maintenance mop bucket")
prop(CLEAN18 % "mop_a", -14992.85, -5017.2, MT_Z + 0.06, yaw=15.0, name="maintenance mop")
solid18(-14993.05, -5017.42, -14992.35, -5016.88, 0.82, "maintenance mop bucket")
for _x, _what in ((-14993.4, "broom_a"), (-14993.75, "broom_a"), (-14994.1, "mop_a")):
    prop(CLEAN18 % _what, _x, Y_N - 0.25, MT_Z, yaw=0.0, pitch=-8.0, name="maintenance " + _what.split("_")[0])
prop(CLEAN18 % "brush_a", -14992.9, Y_N - 0.55, MT_Z, yaw=20.0, name="maintenance brush")
prop(CLEAN18 % "dustpan_a", -14992.4, Y_N - 0.5, MT_Z, yaw=-10.0, name="maintenance dustpan")
prop(BUCKET18 % "a", -14988.6, -5016.6, MT_Z, yaw=0.0, name="maintenance bucket")
prop(BUCKET18 % "a", -14988.6, -5016.6, MT_Z + 0.13, yaw=40.0, name="maintenance bucket")
prop(BUCKET18 % "b", -14989.3, -5017.35, MT_Z, yaw=20.0, name="maintenance bucket")
prop(CLEAN18 % "wet_sign_a", -14994.2, -5017.4, MT_Z, yaw=-20.0, name="maintenance wet floor sign")
ceil_light(-14991.0, -5015.0, 3.0, 0.6, "maintenance janitor closet ceiling light")
lamp(-14991.0, -5015.0, MT_Z + 3.6, 500, 6, "maintenance janitor closet light", temp=4200)

# ---- the restroom (x -14995..-14983, y -5028..-5018; its door in the west wall at y -5023)
_stall_y = (-5019.75, -5021.5, -5023.25)          # the partitions; stalls between them and the north wall
for _y in _stall_y:
    prop(STALL18, X_E + 0.205, _y + 0.05, MT_Z, yaw=180.0, app="ep1_black_a", name="maintenance toilet stall wall")
    p.box_minmax((X_E - 2.86, _y - 0.06, MT_Z), (X_E, _y + 0.06, MT_Z + 3.45), name="maintenance toilet stall wall collision")
for _ya, _yb in ((Y_JR, _stall_y[0]), (_stall_y[0], _stall_y[1]), (_stall_y[1], _stall_y[2])):
    _yc = (_ya + _yb) / 2.0
    prop(TOILET18, X_E - 0.01, _yc, MT_Z, yaw=90.0, app="neomilitary", name="maintenance toilet")
    solid18(X_E - 0.62, _yc - 0.21, X_E, _yc + 0.21, 0.53, "maintenance toilet")
for _x in (-14984.2, -14985.2, -14986.2):
    prop(URINAL18, _x, Y_RH + 0.01, MT_Z, yaw=0.0, name="maintenance urinal")
for _x in (-14984.7, -14985.7):
    prop(URINAL_WALL18, _x, Y_RH + 0.01, MT_Z, yaw=0.0, name="maintenance urinal divider")
solid18(-14986.4, Y_RH, -14984.0, Y_RH + 0.36, 1.3, "maintenance urinals")
for _x in (-14990.0, -14988.0):        # two sink counters on the north wall, the basins' fronts south
    prop(SINK18, _x, Y_JR - 0.001, MT_Z + 0.88, yaw=180.0, name="maintenance washbasin")
solid18(-14992.0, Y_JR - 0.97, -14988.0, Y_JR, 0.88, "maintenance washbasins")
for _x in (-14991.5, -14990.5, -14989.5, -14988.5):
    prop(MIRROR18, _x, Y_JR - 0.01, MT_Z + 1.85, yaw=180.0, name="maintenance mirror")
prop(TOWEL_RACK18 % "c", X_CE + 0.005, -5019.4, MT_Z + 1.2, yaw=-90.0, name="maintenance towel rail")
ceil_light(-14990.5, -5020.0, 5.0, 0.6, "maintenance restroom ceiling light")
ceil_light(-14986.0, -5025.5, 4.0, 0.6, "maintenance restroom ceiling light")
lamp(-14990.5, -5021.0, MT_Z + 3.6, 550, 7, "maintenance restroom light", temp=5000)
lamp(-14985.5, -5025.0, MT_Z + 3.6, 450, 6, "maintenance restroom light", temp=5000)

# ---- the showers (x -14995..-14983, y -5036..-5028; their door in the west wall at y -5032)
_post_y = (-5029.0, -5030.7, -5032.4, -5034.1)
for _y in _post_y:
    prop(SHOWER18, X_E - 0.21, _y, MT_Z, yaw=90.0, name="maintenance shower")
for _y in (-5029.85, -5031.55, -5033.25):
    chord_wall((X_E, _y), (X_E - 1.6, _y), MT_Z, [(GLASS, 2.2)], (0.0, 1.0), name="maintenance shower screen", collision=True,
               coll_top=MT_Z + 2.2)
for _x in (-14987.4, -14989.5):
    prop(CABIN18, _x, Y_S + 0.66, MT_Z, yaw=0.0, name="maintenance shower cabin")
    solid18(_x - 0.86, Y_S, _x + 0.96, Y_S + 1.31, 2.45, "maintenance shower cabin")
for _x in (-14993.9, -14992.7, -14991.5, -14990.3):
    xy_put(LOCKER, _x, Y_RH - 0.2, MT_Z, yaw=180.0, name="maintenance locker")
solid18(-14994.5, Y_RH - 0.44, -14989.7, Y_RH, 1.8, "maintenance lockers")
prop(BENCH18, -14992.1, -5029.4, MT_Z, yaw=90.0, name="maintenance locker room bench")
solid18(-14994.1, -5029.65, -14990.1, -5029.15, 0.45, "maintenance locker room bench")
for _x in (-14993.3, -14991.0):
    prop(TOWEL18, _x, -5029.4, MT_Z + 0.45, yaw=0.0, name="maintenance towels")
for _y in (-5029.0, -5035.0):
    prop(TOWEL_RACK18 % "a", X_CE + 0.005, _y, MT_Z + 1.3, yaw=-90.0, name="maintenance towel rack")
ceil_light(-14989.0, -5030.5, 6.0, 0.6, "maintenance showers ceiling light")
ceil_light(-14989.0, -5034.0, 6.0, 0.6, "maintenance showers ceiling light")
lamp(-14987.0, -5031.5, MT_Z + 3.6, 550, 7, "maintenance showers light", temp=5600)
lamp(-14992.0, -5033.0, MT_Z + 3.6, 450, 6, "maintenance showers light", temp=5600)
R18_LAYOUT["props"] = dict(sorted(PROPS18.items()))
_log18("props: %d screens, %d racks, %d shelves, %d corridor strips, %d signs, %d lights; %s" % (
    _scr18, _racks18, _shelf18, _strips18, len(R18_LAYOUT["signs"]), R18_LAYOUT["lights"], R18_LAYOUT["props"]))

# =============================================================================================== 3. the sector, the doors
_c0i = next(i for i, s_ in enumerate(SECTORS) if s_["id"] == "C0")
assert SECTORS[_c0i]["kind"] == "cyl" and SECTORS[_c0i]["z0"] > MT_Z, SECTORS[_c0i]
SECTORS[_c0i]["z0"] = round(SH18_Z0 - 0.5, 3)          # the lift's own sector reaches down to the new pit
SECTOR18 = dict(id="MT", name="Maintenance level", kind="box", x0=X_W - 1.0, x1=X_E + 0.5, y0=Y_S - 0.5, y1=round(_SH["y0"] + 0.5, 3),
                z0=MT_Z - 2.0, z1=MT_CEIL + 0.1, guard="maintenance")
SECTORS.insert(_c0i, SECTOR18)
assert SECTOR18["y1"] < _CAB18[2] - 0.5        # the cabin stays the lift's (C0): a guest is taken back only on stepping out
R18_LAYOUT["sector"] = SECTOR18
# the Head Admin Dome's monitoring office shows one screen per sector (r15): the new sector's goes in the free slot after
# the last one, with its id and name under it
p.folder("CP T2 Monitoring office", "#4FA3FF")
_mo = R15_LAYOUT["monitoring"]
_scr = _mo["screens"]
_i18 = len(_scr)
assert _i18 < _mo["cols"] * _mo["rows"] and len(_scr) > _mo["cols"], (_i18, _mo["cols"], _mo["rows"])
_c18, _r18 = _i18 % _mo["cols"], _i18 // _mo["cols"]
_th18 = _scr[0]["th"] + _c18 * (_scr[1]["th"] - _scr[0]["th"])
_zs18 = _scr[_r18 * _mo["cols"]]["z"]                 # the screen's bottom in that row (r15: the row's z + 0.22)
put(SCREEN, _th18, _mo["r"], _zs18, yaw_local=0.0, scale=(1.12 / 1.5, 1, 0.63), anchor=(-0.75, 0.05, 0), app="default_dim",
    name="monitoring screen")
_lx18, _ly18 = P(_th18, _mo["r"] - 0.04)
plate_text("MT", _lx18, _ly18, _zs18 - 0.115, _th18 + 90.0, scale=0.34, app=GLOW, name="monitoring label")
plate_text("MAINTENANCE LEVEL", _lx18, _ly18, _zs18 - 0.2, _th18 + 90.0, scale=0.2, app=GLOW, name="monitoring label")
_scr.append({"id": "MT", "th": round(_th18, 3), "z": round(_zs18, 3), "label": "MAINTENANCE LEVEL"})
p.folder("CP Maintenance level", "#E8A33D")

# the doors (r17's fittings and records): the level's floor boxes go into build17's floor grid first
for _cid in _floor_ids18:
    for (_mn, _mx) in coll_aabb(p.collisions[_cid]):
        for _gx in range(int(_m18.floor(_mn[0] / _CELL17)), int(_m18.floor(_mx[0] / _CELL17)) + 1):
            for _gy in range(int(_m18.floor(_mn[1] / _CELL17)), int(_m18.floor(_mx[1] / _CELL17)) + 1):
                _cgrid.setdefault((_gx, _gy), []).append((_mn, _mx, p.collisions[_cid]["Name"]))
GUARD_ORDER = ("admin", "dome", "residences", "maintenance", "staff")
p.folder("CP Doors", "#C9A86A")
for _d in DOORWAYS18:
    _rec = place_door17(_d)
    assert _rec["fitting"] == "embedded" and _rec["guard"] == "maintenance" and _rec["sectors"] == ["MT", "MT"], _rec
    assert abs(_rec["z"] - MT_Z) < 1e-6 and abs(_rec["h"] - MT_DOOR_H) < 1e-6, _rec
    R18_LAYOUT["doors"].append(_rec["id"])
p.folder("CP Maintenance level", "#E8A33D")
_log18("sector MT before C0 (C0 now from %.1f); %d doors %s..%s, all guarded 'maintenance'" % (
    SECTORS[_c0i + 1]["z0"], len(R18_LAYOUT["doors"]), R18_LAYOUT["doors"][0], R18_LAYOUT["doors"][-1]))

# =============================================================================================== checks
# the floor in front of the new landing door: walked from the door, edges into a drop plugged or reported (as r16 did)
_boxes18 = _wk16.boxes_of(p.collisions.values())
(_du18, _dw18, _dh18, _dzs18), = _F18["doors"]
_dxy18b = (_F18["fl"][0] + _F18["d"][0] * _du18, _F18["fl"][1] + _F18["d"][1] * _du18)
_aud18 = _wk16.audit_landing(_boxes18, _dxy18b, _F18["n"], MT_Z, _F18["door_half"])
assert _aud18["start"] == "floor", _aud18
_plug18, _open18 = [], []
for _g in _aud18["edges"]:
    if not _g["open"] and _g["area"] <= D_HOLE_MAX:
        p.box_minmax((_g["x"][0] - 0.05, _g["y"][0] - 0.05, MT_Z - 0.3), (_g["x"][1] + 0.05, _g["y"][1] + 0.05, MT_Z),
                     name="Grand Lift landing floor patch collision")
        _plug18.append(_g)
    else:
        _open18.append(_g)
assert not _open18, ("open edges at the maintenance landing", _open18)
R18_LANDING[0]["floor"] = [{"door": [round(_dxy18b[0], 4), round(_dxy18b[1], 4)], "normal": list(_F18["n"]), "door_half": _F18["door_half"],
                            "reachable": _aud18["reachable"], "start": _aud18["start"]}]
if _plug18:
    R18_LANDING[0]["plugged"] = _plug18
R18_LAYOUT["landing"] = R18_LANDING[0]
R18_LAYOUT["lift"] = {"stops": [round(z, 3) for z in GL18["stops"]], "start": grand["StartFloor"], "pit": round(SH18_Z0, 3),
                      "door": [round(_dxy18[0], 3), round(_dxy18[1], 3)], "cab": [round(v, 3) for v in _CAB18], "removed": _gone18,
                      "shaft_pieces": _shaft_new, "inside_skin": len(_skin18), "inside_corner_lights": _in_lines18}
_log18("the new landing: %d floor cells reachable from the door, %d hole(s) plugged, no open edge" % (_aud18["reachable"], len(_plug18)))

R18_END = {"meshes": len(p.added) - R18_START["meshes"], "elements": len(p.elements) - R18_START["elements"],
           "collisions": len(p.collisions) - R18_START["collisions"], "cuts": len(CUTS) - R18_START["cuts"],
           "doors": len(R17_LAYOUT["doors"]) - R18_START["doors"]}
R18_LAYOUT["added"] = R18_END
_log18("r18 adds %(meshes)d meshes, %(elements)d elements, %(collisions)d collisions, %(cuts)d cut box(es), %(doors)d doors" % R18_END)
for _l in R18_LOG:
    print("build18:", _l)
