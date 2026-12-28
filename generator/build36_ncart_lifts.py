# build36_ncart_lifts (r36; exec'd by build29_ncart.py after build29_ncart_entr.py, _hall and _unit -- design frame):
# NCART'S LIFTS. The owner (2026-12-01): "ncart station needs elevators down instead of stairs to save room and space and
# make it not look so hidious also try to hide the doors dont have them sticking out in the middle of hallways" and
# "TRAIN SYSTEM - ELEVATORS NO STAIRS".
#
# Every station's entrance is a lift now: the game's common elevator in its Arasaka look (NCWE's working lift: the cabin,
# a call panel and a landing door at both stops; the server runs it for everyone: server/lifts.lua takes the layout's
# ncart.lifts) in a shaft of the palace's own (build7's faces: Arasaka panels inside and out, the door's opening, glowing
# posts, NCART over the door, a light). No stairs, no booth with a door on its side, no turned flights: the room's floor
# is opened only for the shaft, and the lift's door is in the shaft's face against the room's wall.
#   radial  the ring lines: the lift's back against the ring's outer wall where the booth stood, its door into the room;
#           at the platform's level a lit passage from the platform's back wall straight out to its door (where the
#           stairs ran), the turnstiles in it
#   along   the Palace Line (under the Galleria Casino): its back against the casino's glass where the booth stood, its
#           door into the casino; down below it stands on the platform's back, its door onto the platform
#   hall    Grand Hotel East and West: in the NCART hall at the wing's end (its real door at the corridor's end stays),
#           against the hall's outer wall; the passage as the ring lines'
#   unit    the Penthouse Line: in the platform's end walkway against the station's end wall and back wall, its door
#           onto the platform, up in the penthouse unit that is the station's hall
# plan_entrance and build_entrance are wrapped: the stairs' plan still finds the spot (the booth's), ncl_plan puts the lift
# there (or the nearest clear spot along the wall). Logged ("build29: ncart lifts: ...").
import copy as _cL
import math as _mL
import uuid as _uL

NCL_ON = True
NCL_APP = "common_lift_appearances_neomilitary_a_arasaka_1_door"     # NCWE's catalogue: "Neomilitary Arasaka 1 door"
NCL_SPEED = 8
NCL_HALF = 1.5                 # the passage: 3 m wide (its walls' faces)
NCL_PASS_H = 3.0               # its ceiling over the platform
NCL_CAB_H = 3.6                # the cabin and its doors need this much over the top stop (the shaft's roof at least there)
NCL_LOG = []
NCL_LIFTS = []                 # the record: every lift (the layout's ncart.lifts -> station.lua -> server/lifts.lua)


def _logL(msg):
    NCL_LOG.append(msg)
    print("build29: ncart lifts: " + msg)


def _ncl_ext():
    """The shaft round the common lift (its cabin's footprint + build7's clearance and wall): (back, front, half) from
    the lift's middle -- its back face, its front face (the landing doors' wall), its sides."""
    t = TEMPLATE_LIFT["TypeInfo"]
    assert TEMPLATE_LIFT["Type"] == "common", TEMPLATE_LIFT["Type"]
    back = t["Max"]["Y"] + SHAFT_C + SHAFT_T
    front = -(t["WallY"] - FRONT_OUT)
    half = max(-t["Min"]["X"], t["Max"]["X"]) + SHAFT_C + SHAFT_T
    return back, front, half


NCL_BACK, NCL_FRONT, NCL_SIDE = _ncl_ext()


def ncl_yaw(face):
    """The lift's yaw for its doors to open along face (NCWE: they open towards the lift's local -Y)."""
    return _mL.degrees(_mL.atan2(face[0], -face[1]))


def ncl_conflicts(prj, S, s_l, t_l, z_f, face_s):
    """What of the room stands in the shaft's footprint (its middle at (s_l, t_l), its doors along -N, or -U when face_s)
    or in the 1.6 m before its door, over the room's floor. r42: and what cannot be moved out of the way as far as 2.8 m
    from the door (a casino table's last chair stood 1.57 m before two doors): the lift comes up beside it instead."""
    if face_s:
        foot = nce_box_obb(S, s_l - NCL_FRONT, s_l + NCL_BACK, t_l - NCL_SIDE, t_l + NCL_SIDE)
        way = nce_box_obb(S, s_l - NCL_FRONT - 1.6, s_l - NCL_FRONT, t_l - 1.1, t_l + 1.1)
        far = nce_box_obb(S, s_l - NCL_FRONT - 2.8, s_l - NCL_FRONT - 1.6, t_l - 1.1, t_l + 1.1)
    else:
        foot = nce_box_obb(S, s_l - NCL_SIDE, s_l + NCL_SIDE, t_l - NCL_FRONT, t_l + NCL_BACK)
        way = nce_box_obb(S, s_l - 1.1, s_l + 1.1, t_l - NCL_FRONT - 1.6, t_l - NCL_FRONT)
        far = nce_box_obb(S, s_l - 1.1, s_l + 1.1, t_l - NCL_FRONT - 2.8, t_l - NCL_FRONT - 1.6)
    skip = ("outer wall", "ncart", "casino hall glass", "party wall", "front wall", "bridge glass roof beam")
    hits = nce_conflicts(prj, foot, z_f + 0.05, z_f + NCL_CAB_H, skip=skip)
    hits += nce_conflicts(prj, way, z_f + 0.05, z_f + 2.2, skip=skip)
    hits += [(h_[0], h_[1], False) + tuple(h_[3:]) for h_ in nce_conflicts(prj, far, z_f + 0.05, z_f + 2.2, skip=skip)
             if not h_[2] or "casino table" in h_[1] or "casino slot" in h_[1]]       # (a game's seats stay where they are)
    return foot, hits


def ncl_ceiling(prj, foot, z_f):
    """The lowest underside of the room's collision over the shaft's footprint more than 2 m over its floor (a ceiling, a
    floor above, a beam), or None."""
    low = None
    R = _mL.hypot(foot[2], foot[3]) + 40.0
    for k, o in prj.collisions.items():
        x, y, z = obj_pos(o)
        if abs(x - foot[0]) > R or abs(y - foot[1]) > R:
            continue
        b = _obbE(o)
        if b[6] < z_f + 2.0 or not _obb_hit(foot, b[:6]):
            continue
        if low is None or b[6] < low:
            low = b[6]
    return low


def ncl_plan(LN, S, E):
    """The lift's place from the stairs' and booth's plan (plan_entrance): E gets 'lift' and the platform's gap, well,
    keep and lintel for it."""
    kind, z_p, z_f = E["kind"], E["z_p"], E["z_f"]
    prj = nce_room(E["spec"])
    if kind == "unit":
        # against the station's end wall (NCU_S1, its face) and its back wall (NC_BACK_T): its door towards the platform
        s_l, t_l = NCU_S1 - NCL_BACK - 0.02, NC_BACK_T - NCL_SIDE - 0.02
        assert s_l - NCL_FRONT >= NCU_S0 - 0.01 and t_l - NCL_SIDE >= NCU_T0 - 0.2, ("ncart lifts: the unit's lift", S.name)
        foot, hits = ncl_conflicts(prj, S, s_l, t_l, z_f, True)
        assert not [h_ for h_ in hits if not h_[2]], ("ncart lifts: something in the unit's way", S.name, hits[:4])
        best, s0 = (s_l, t_l, foot, hits), s_l
    else:
        NCE_GRID[id(prj)] = _nce_index(prj)
        try:
            if kind in ("radial", "hall"):
                s0, lim = E["s_k"], NC_PLAT_HALF - NCL_HALF - 1.0       # the passage stays on the platform's span
            else:
                assert E["spec"]["face"] == "glass", ("ncart lifts: kind along is the casino's", S.name)
                s0, lim = (E["k0"] + E["k1"]) / 2.0, NC_PLAT_HALF - NCL_SIDE - 1.0
            best, tried = None, []
            for k_ in range(0, 49):
                for sg in ((1,) if k_ == 0 else (1, -1)):
                    s_l = s0 + sg * 0.25 * k_
                    if abs(s_l) > lim:
                        continue
                    if kind == "along":     # its back on the casino's glass (curving away: the nearer of its two ends)
                        tb = min(_t_at_r(S, s_l - NCL_SIDE, E["spec"]["face_r"]), _t_at_r(S, s_l + NCL_SIDE, E["spec"]["face_r"])) - 0.04
                    else:                   # its back on the ring's (the hall's) outer wall
                        tb = min(_t_at_r(S, s_l - NCL_SIDE, E["spec"]["face_r"]), _t_at_r(S, s_l + NCL_SIDE, E["spec"]["face_r"])) - 0.12
                    t_l = tb - NCL_BACK
                    foot, hits = ncl_conflicts(prj, S, s_l, t_l, z_f, False)
                    hard = [h_ for h_ in hits if not h_[2]]
                    if hard:
                        tried.append((round(s_l, 2), hard[0][1]))
                        continue
                    best = (s_l, t_l, foot, hits)
                    break
                if best is not None:
                    break
            assert best is not None, ("ncart lifts: no spot for %s's lift: %s" % (S.name, tried[:8]))
        finally:
            NCE_GRID.clear()
    s_l, t_l, foot, hits = best
    ceil = ncl_ceiling(prj, foot, z_f) if kind != "hall" else None
    lift = {"s": s_l, "t": t_l, "foot": foot, "remove": [h_[0] for h_ in hits if h_[2]],
            "removed_names": sorted(set(h_[1] for h_ in hits if h_[2])), "moved": round(s_l - s0, 2), "ceiling": ceil}
    if kind == "unit":
        lift["face"] = (-S.U[0], -S.U[1])
        s_f = s_l - NCL_FRONT
        lift["front"] = s_f
        E["well"] = (s_f, s_l + NCL_BACK, t_l - NCL_SIDE, t_l + NCL_SIDE)
        E["gap"] = (NC_BOX, NC_BOX)
        E["keep"] = (s_f - 3.0, NC_BOX)
        E["lintel"] = None
    else:
        lift["face"] = (-S.N[0], -S.N[1])
        t_f = t_l - NCL_FRONT
        lift["front"] = t_f
        if kind == "along":
            assert NC_PLAT_T0 + 3.5 < t_f < NC_BACK_T - 0.5, ("ncart lifts: the casino's lift on the platform's back", S.name, t_f)
            E["gap"] = (s_l - NCL_SIDE, s_l + NCL_SIDE)
            E["well"] = (s_l - NCL_SIDE, s_l + NCL_SIDE, t_f, t_l + NCL_BACK)
            E["keep"] = (s_l - NCL_SIDE - 1.0, s_l + NCL_SIDE + 1.0)
            E["lintel"] = None
        else:
            assert t_f > NC_BACK_T + 2.5, ("ncart lifts: the passage too short", S.name, t_f)
            E["gap"] = (s_l - NCL_HALF, s_l + NCL_HALF)
            E["well"] = None
            E["keep"] = (s_l - NCL_HALF - 1.0, s_l + NCL_HALF + 1.0)
            E["lintel"] = NCL_PASS_H
    E["lift"] = lift
    return E


def ncl_cap(L, x0, x1, y0, y1, z, up, name):
    """A slab over the shaft's footprint (lift-local x0..x1, y0..y1) at z, turned with the lift: the Arasaka floor tile, its
    finished side up (a pit's floor, the roof) or down (the shaft's ceiling)."""
    cx, cy = lw(L, (x0 + x1) / 2.0, (y0 + y1) / 2.0)
    xy_put(A["AR_FLOOR"], cx, cy, z, yaw=L["yaw"], scale=((x1 - x0) / 6.0 + 0.01, (y1 - y0) / 6.0 + 0.01, 1),
           app="mikoshi_white" if up else "matte", anchor=(-3, -3, 0.003), pitch=0 if up else 180, name=name)


NCL_NAME_MAX = 40          # NCWE Studio refuses a lift whose floor's name is longer (it then will not open the project)


def ncl_floor_name(*forms):
    """The first of the names that NCWE takes (40 characters at most); the last one cut if none does."""
    for f_ in forms:
        if 0 < len(f_) <= NCL_NAME_MAX:
            return f_
    return forms[-1][:NCL_NAME_MAX].rstrip()


def ncl_lift(LN, S, E, top_name, z_cap):
    """The lift (NCWE's elevator: its cabin's floor at the platform's level) and its shaft (build7's faces) from the
    platform up to its roof (the top stop + the type's room above it, or z_cap under a lower ceiling)."""
    lf = E["lift"]
    z_p, z_f = E["z_p"], E["z_f"]
    cx, cy = S.xy(lf["s"], lf["t"])
    yaw = ncl_yaw(lf["face"])
    lid = "l:" + _uL.uuid4().hex
    e = _cL.deepcopy(TEMPLATE_LIFT)
    e.update({"Id": lid, "Name": "NCART %s lift" % S.name, "Position": {"X": round(cx, 4), "Y": round(cy, 4), "Z": round(z_p, 4)},
              "Yaw": round(yaw, 3),
              "Floors": [{"Height": 0.0, "Name": ncl_floor_name("NCART %s - %s" % (LN["name"], S.name),
                                                                "%s - %s" % (LN["name"], S.name), "NCART %s" % S.name),
                          "Door": True},
                         {"Height": round(z_f - z_p, 3), "Name": ncl_floor_name(top_name, top_name.replace(" (NCART ", " ("),
                                                                                    top_name.split(" (")[0]), "Door": True}],
              "Appearance": NCL_APP, "CabinAppearance": NCL_APP, "Speed": NCL_SPEED, "StartFloor": 1, "PanelOnLeft": True,
              "Shaft": True})
    p.d["Changes"]["Elevators"][lid] = e
    p.outliner["Entries"][lid] = {"Folder": p.folder_id, "Color": None, "Order": 0, "Label": None, "Hidden": False,
                                  "Locked": False, "IsEmpty": False}
    L = lift_info(e)
    ox = oy = SHAFT_C + SHAFT_T
    xl, xr, yb, yf = L["minx"] - ox, L["maxx"] + ox, L["maxy"] + oy, L["wall_y"] - FRONT_OUT
    c = {k: lw(L, *v) for k, v in {"fl": (xl, yf), "fr": (xr, yf), "br": (xr, yb), "bl": (xl, yb)}.items()}
    z0 = min(L["stops"])
    z1 = min(max(L["stops"]) + L["above"], z_cap)
    assert z1 - z_f >= NCL_CAB_H - 1e-6, ("ncart lifts: no room over the top stop for the cabin", S.name, round(z1 - z_f, 2))
    n = lw({"x": 0.0, "y": 0.0, "yaw": L["yaw"]}, 0.0, -1.0)
    s = lw({"x": 0.0, "y": 0.0, "yaw": L["yaw"]}, 1.0, 0.0)
    wall = A["AR_WALL"]
    shaft_face(c["fl"], c["fr"], z0, z1, n, [(L["door_c"] - xl, L["door_w"], L["door_h"], L["stops"])] +
               panel_windows(L, c["fl"], c["fr"]), wall, L["name"] + " shaft front", inner=True)
    panel_niches(L)
    shaft_face(c["fr"], c["br"], z0, z1, s, [], wall, L["name"] + " shaft side", inner=True)
    shaft_face(c["bl"], c["fl"], z0, z1, (-s[0], -s[1]), [], wall, L["name"] + " shaft side", inner=True)
    shaft_face(c["br"], c["bl"], z0, z1, (-n[0], -n[1]), [], wall, L["name"] + " shaft back", inner=True)
    ncl_cap(L, xl, xr, yf, yb, z1, True, L["name"] + " shaft roof")
    ncl_cap(L, xl, xr, yf, yb, z1 - 0.02, False, L["name"] + " shaft ceiling")
    ncl_cap(L, xl, xr, yf, yb, z0 - 0.03, True, L["name"] + " shaft pit floor")
    landing_dress(L, "NCART", glow_col=_hexE(LN["color"]))
    dp = door_point(L)
    rec = {"key": "ncart_" + S.id.lower(), "name": L["name"], "station": S.id, "line": LN["id"], "kind": E["kind"],
           "x": round(cx, 4), "y": round(cy, 4), "yaw": round(yaw, 3), "speed": NCL_SPEED, "start": 1,
           "floors": [round(z_p, 3), round(z_f, 3)], "names": [f_["Name"] for f_ in e["Floors"]],
           "door": [round(dp[0], 3), round(dp[1], 3)], "face": [round(n[0], 6), round(n[1], 6)],
           "shaft": [[round(v_[0], 3), round(v_[1], 3)] for v_ in (c["fl"], c["fr"], c["br"], c["bl"])], "z0": round(z0, 3),
           "z1": round(z1, 3), "appearance": NCL_APP}
    NCL_LIFTS.append(rec)
    return L, rec


def ncl_room_cut(S, E, prj, nm):
    """The room's floor opened for the shaft only (its tiles and collision round it), the accent strips under it cut,
    what stood there and may move made room."""
    lf = E["lift"]
    # a palm that makes room takes its planter along (its leaves reach the shaft, its pot may stand clear of it), and the
    # planter's collision
    ids = list(lf["remove"])
    for k in lf["remove"]:
        o = prj.added.get(k)
        if o is None or (o.get("Name") or "") != "palm":
            continue
        x, y, z = obj_pos(o)
        for tbl in (prj.added, prj.collisions):
            for k2, o2 in tbl.items():
                n2 = (o2.get("Name") or "")
                if k2 in ids or not (n2 == "planter" or n2.endswith("planter collision")):
                    continue
                b2 = _obbE(o2)                  # (the pot's middle: its pivot is at a corner)
                if _mL.hypot(b2[0] - x, b2[1] - y) < 0.3 and z - 1.8 < b2[6] < z + 0.2:
                    ids.append(k2)
    rm = nce_remove(prj, ids, S.name)
    cut = nce_cut_floor(prj, lf["foot"], E["z_f"], S.name)
    o = lf["foot"]
    nce_cut_strips((o[0], o[1], o[2] + 0.05, o[3] + 0.05, o[4], o[5]), E["z_f"], S.name)
    return rm, cut


def ncl_passage(LN, S, E, nm):
    """The ring lines' and the hotel halls': from the platform's back wall straight out to the lift's door at the
    platform's level -- the kit's floor (walkable), tiled walls, a tiled ceiling NCL_PASS_H up (and its collision), lamps,
    the turnstiles near its mouth."""
    lf = E["lift"]
    z_p = E["z_p"]
    F = _AxE(S.xy(0.0, 0.0), S.N)                       # along = t (away from the track), across = -s
    c = -lf["s"]
    t0, t1 = NC_BACK_T, lf["front"] + 0.02
    nce_floor_rect(F, t0, t1, c - NCL_HALF, c + NCL_HALF, z_p, nm + " lift passage floor")
    for sg in (-1, 1):
        pa, pb = F.xy(t0, c + sg * NCL_HALF), F.xy(lf["front"] + 0.05, c + sg * NCL_HALF)
        nce_wall(pa, pb, z_p - 0.6, NCL_PASS_H + 0.9, (-F.b[0] * sg, -F.b[1] * sg), nm + " lift passage wall")
    nce_slope_ceiling(F, t0, t1, z_p + NCL_PASS_H, z_p + NCL_PASS_H, c - NCL_HALF, c + NCL_HALF, nm + " lift passage ceiling")
    cx_, cy_ = F.xy((t0 + t1) / 2.0, c)
    p.box((cx_, cy_, z_p + NCL_PASS_H + 0.2), (t1 - t0, 2.0 * NCL_HALF, 0.4), yaw=F.byaw, name=nm + " lift passage ceiling collision")
    L_ = lf["front"] - t0
    nl = max(1, int(L_ // 5.0))
    for k_ in range(nl):
        nce_light(F, t0 + (k_ + 0.5) * L_ / nl, c, z_p + NCL_PASS_H - 0.3, nm + " lift passage lamp", intensity=700, radius=6.5)
    nce_gate(S, lf["s"], NC_BACK_T + 1.3, z_p, nm)
    return {"t": [round(t0, 3), round(lf["front"], 3)], "half": NCL_HALF, "height": NCL_PASS_H, "lamps": nl,
            "gate": [round(lf["s"], 3), round(NC_BACK_T + 1.3, 3)]}


def ncl_sectors(S, E, boxes, name):
    """The entrance's sector NCE..: an oriented box (station frame) for each (s_lo, s_hi, t_lo, t_hi, z0, z1) -- the
    passage at the platform's level, the shaft up to the cabin at the top stop -- first in the list (first match: the
    room round them stays the room's). -> the id"""
    sid = "NCE" + S.id[2:]
    for k_, (s_lo, s_hi, t_lo, t_hi, z0, z1) in enumerate(boxes):
        c_ = S.xy((s_lo + s_hi) / 2.0, (t_lo + t_hi) / 2.0)
        SECTORS.insert(k_, {"id": sid, "name": name if k_ == 0 else name + " (%d)" % (k_ + 1), "kind": "obox",
                            "x": round(c_[0], 3), "y": round(c_[1], 3), "yaw": round(S.yaw, 3),
                            "hx": round((s_hi - s_lo) / 2.0, 3), "hy": round((t_hi - t_lo) / 2.0, 3),
                            "z0": round(z0, 3), "z1": round(z1, 3)})
    return sid


def ncl_record(S, E, kind, sec_id, rec, rm, cut, extra):
    """The entrance's record (the layout's ncart.entrances, station.lua's door): the lift, where its doors open (door_pos:
    1.2 m in front of the top stop's door, facing it), the cabin's middle at the top (booth), the platform's spot in front
    of the way to it (foot), the platform's gap and keep, EXIT's place."""
    lf = E["lift"]
    n = rec["face"]
    dx_, dy_ = rec["door"]
    out = {"kind": kind, "lift": rec["key"], "sector": sec_id, "door": None,
           "door_pos": [round(dx_ + n[0] * 1.2, 3), round(dy_ + n[1] * 1.2, 3), round(E["z_f"], 3), round(heading_of((-n[0], -n[1])), 2)],
           "booth": [rec["x"], rec["y"], round(E["z_f"], 3), round(heading_of(n), 2)],
           "gap": [round(E["gap"][0], 3), round(E["gap"][1], 3)],
           "keep": [round(E["keep"][0], 3), round(E["keep"][1], 3)], "removed": rm, "floor_cut": cut,
           "rise": round(E["z_f"] - E["z_p"], 3), "moved": lf["moved"]}
    out.update(extra)
    return out


def build_lift_radial(LN, S, E, nm):
    prj = nce_room(E["spec"])
    lf = E["lift"]
    rm, cut = ncl_room_cut(S, E, prj, nm)
    z_cap = E["z_f"] + 5.7 if lf["ceiling"] is None else min(E["z_f"] + 5.7, lf["ceiling"] - 0.02)
    L, rec = ncl_lift(LN, S, E, "%s (NCART %s)" % (E["spec"].get("to", "The Palace").title(), S.name), z_cap)
    pas = ncl_passage(LN, S, E, nm)
    sid = ncl_sectors(S, E, [(lf["s"] - NCL_HALF - 0.2, lf["s"] + NCL_HALF + 0.2, NC_BACK_T + 0.2, lf["front"], E["z_p"] - 0.5,
                              E["z_p"] + NCL_PASS_H + 0.6),
                             (lf["s"] - NCL_SIDE, lf["s"] + NCL_SIDE, lf["front"], lf["t"] + NCL_BACK, E["z_p"] - 0.5,
                              E["z_f"] + NCL_CAB_H)], "NCART %s entrance" % S.name)
    fx, fy = S.xy(lf["s"], NC_BACK_T - 1.0)
    ex, ey = S.xy(lf["s"], NC_BACK_T - 0.03)
    out = ncl_record(S, E, "radial", sid, rec, rm, cut, {
        "passage": pas,
        "foot": [round(fx, 3), round(fy, 3), round(E["z_p"], 3), round(heading_of(S.N), 2)],
        "exit": [round(ex, 3), round(ey, 3), round(E["z_p"] + 3.75, 3), round(heading_of((-S.N[0], -S.N[1])), 2)]})
    _logL("%s %s: a lift against the outer wall (s %.2f%s), its door into the room, %.2f m up from the platform; a passage "
          "%.1f m long from the platform's back wall to its door; %d thing(s) made room (%s); floor cut: %d" % (
              S.id, S.name, lf["s"], "" if not lf["moved"] else ", %.2f m along from the booth's spot" % lf["moved"],
              E["z_f"] - E["z_p"], lf["front"] - NC_BACK_T, len(rm), ", ".join(sorted(set(rm)))[:120], len(cut)))
    return out


def build_lift_along(LN, S, E, nm):
    prj = nce_room(E["spec"])
    lf = E["lift"]
    rm, cut = ncl_room_cut(S, E, prj, nm)
    z_cap = E["z_f"] + 5.7 if lf["ceiling"] is None else min(E["z_f"] + 5.7, lf["ceiling"] - 0.02)
    L, rec = ncl_lift(LN, S, E, "Galleria Casino (NCART %s)" % S.name, z_cap)
    nce_gate(S, lf["s"], lf["front"] - 1.6, E["z_p"], nm)            # the turnstiles on the platform before its door
    sid = ncl_sectors(S, E, [(lf["s"] - NCL_SIDE, lf["s"] + NCL_SIDE, lf["front"], lf["t"] + NCL_BACK, E["z_p"] - 0.5,
                              E["z_f"] + NCL_CAB_H)], "NCART %s entrance" % S.name)
    fx, fy = S.xy(lf["s"], lf["front"] - 2.8)
    dx_, dy_ = rec["door"]
    out = ncl_record(S, E, "along", sid, rec, rm, cut, {
        "foot": [round(fx, 3), round(fy, 3), round(E["z_p"], 3), round(heading_of(S.N), 2)],
        "exit": [round(dx_ - S.N[0] * 0.03, 3), round(dy_ - S.N[1] * 0.03, 3), round(E["z_p"] + 4.45, 3),
                 round(heading_of((-S.N[0], -S.N[1])), 2)]})
    _logL("%s %s: a lift against the casino's glass (s %.2f%s), its door into the casino; down below on the platform's "
          "back, its door onto the platform (%.2f m of it in front); %.2f m up; %d thing(s) made room (%s); floor cut: %d" % (
              S.id, S.name, lf["s"], "" if not lf["moved"] else ", %.2f m along from the booth's middle" % lf["moved"],
              lf["front"] - NC_PLAT_T0, E["z_f"] - E["z_p"], len(rm), ", ".join(sorted(set(rm)))[:120], len(cut)))
    return out


def ncl_hall_lift(LN, S, E, nm, HZ):
    """build_hall's lift (the hall's shell, door and dressing are build_hall's): the hall's floor opened for the shaft,
    the lift against the hall's outer wall, the passage to it from the platform. -> (sector, record parts, cut)"""
    lf = E["lift"]
    rm, cut = ncl_room_cut(S, E, p, nm)              # the hall's floor and its collision are NCART's own
    L, rec = ncl_lift(LN, S, E, "Grand Hotel (NCART %s)" % S.name, E["z_f"] + HZ - 0.05)
    pas = ncl_passage(LN, S, E, nm)
    sec_boxes = [(lf["s"] - NCL_HALF - 0.2, lf["s"] + NCL_HALF + 0.2, NC_BACK_T + 0.2, lf["front"], E["z_p"] - 0.5,
                  E["z_p"] + NCL_PASS_H + 0.6),
                 (lf["s"] - NCL_SIDE, lf["s"] + NCL_SIDE, lf["front"], lf["t"] + NCL_BACK, E["z_p"] - 0.5, E["z_f"] - 1.0)]
    fx, fy = S.xy(lf["s"], NC_BACK_T - 1.0)
    ex, ey = S.xy(lf["s"], NC_BACK_T - 0.03)
    extra = {"passage": pas, "lift_rec": rec,
             "foot": [round(fx, 3), round(fy, 3), round(E["z_p"], 3), round(heading_of(S.N), 2)],
             "exit": [round(ex, 3), round(ey, 3), round(E["z_p"] + 3.75, 3), round(heading_of((-S.N[0], -S.N[1])), 2)]}
    _logL("%s %s: a lift in the hall against its outer wall (s %.2f), its door into the hall, %.2f m up; a passage %.1f m "
          "long from the platform's back wall; floor cut: %d" % (S.id, S.name, lf["s"], E["z_f"] - E["z_p"],
                                                                  lf["front"] - NC_BACK_T, len(cut)))
    return sec_boxes, extra, rm, cut


def ncl_unit_lift(LN, S, E, nm):
    """build_unit's lift: the hall's (the penthouse unit's) floor opened for the shaft, the lift in the platform's end
    walkway, the turnstiles before its door. -> (record parts, cut)"""
    lf = E["lift"]
    rm, cut = ncl_room_cut(S, E, _MAINN, nm)
    z_cap = E["z_f"] + 5.7 if lf["ceiling"] is None else min(E["z_f"] + 5.7, lf["ceiling"] - 0.02)
    L, rec = ncl_lift(LN, S, E, "Penthouse hall (NCART %s)" % S.name, z_cap)
    nce_gate(S, lf["front"] - 1.6, lf["t"], E["z_p"], nm, along_s=True)    # across the way to its door
    s_f = lf["front"]
    fx, fy = S.xy(s_f - 2.8, lf["t"])
    dx_, dy_ = rec["door"]
    mU = (-S.U[0], -S.U[1])
    extra = {"lift_rec": rec,
             "foot": [round(fx, 3), round(fy, 3), round(E["z_p"], 3), round(heading_of(S.U), 2)],
             "exit": [round(dx_ + mU[0] * 0.03, 3), round(dy_ + mU[1] * 0.03, 3), round(E["z_p"] + 4.45, 3), round(heading_of(mU), 2)],
             "shaft": {"s": [round(s_f, 3), round(lf["s"] + NCL_BACK, 3)], "t": [round(lf["t"] - NCL_SIDE, 3), round(lf["t"] + NCL_SIDE, 3)],
                       "r_min": round(min(_mL.hypot(S.xy(s_, t_)[0] - CX, S.xy(s_, t_)[1] - CY)
                                          for s_ in (s_f, lf["s"] + NCL_BACK) for t_ in (lf["t"] - NCL_SIDE, lf["t"] + NCL_SIDE)), 3)}}
    _logL("%s %s: a lift in the platform's end walkway (s %.2f..%.2f, against the end wall and the back wall), its door "
          "towards the platform, %.2f m up into the hall; floor cut: %d" % (
              S.id, S.name, s_f, lf["s"] + NCL_BACK, E["z_f"] - E["z_p"], len(cut)))
    return extra, rm, cut


# ---- the wrappers: the stairs' plan finds the spot, the lift goes there; the build dispatches on kind
_ncl_plan_stairs = plan_entrance
_ncl_build_stairs = build_entrance


def plan_entrance(LN, S):
    E = _ncl_plan_stairs(LN, S)
    return ncl_plan(LN, S, E) if NCL_ON else E


def build_entrance(LN, S, E):
    if not E.get("lift"):
        return _ncl_build_stairs(LN, S, E)
    nm = "ncart %s" % S.name.lower()
    p.folder("CP NCART %s %s %s entrance (r36 lift)" % (LN["name"], S.id, S.name), LN["color"])
    if E["kind"] == "radial":
        out = build_lift_radial(LN, S, E, nm)
    elif E["kind"] == "along":
        out = build_lift_along(LN, S, E, nm)
    elif E["kind"] == "unit":
        out = build_unit(LN, S, E, nm)           # its lift: ncl_unit_lift
    else:
        out = build_hall(LN, S, E, nm)           # its lift: ncl_hall_lift
    NCE["stations"][S.id] = out
    return out
