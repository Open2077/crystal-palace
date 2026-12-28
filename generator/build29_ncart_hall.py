# build29_ncart_hall (r29b; exec'd by build29_ncart.py with build29_ncart_entr.py -- design frame): THE GRAND HOTEL'S
# NCART HALLS.
#
# The Grand Hotel's wings (ring U, -10.5..84 and 96..201 deg) are rooms wall to wall: no booth can stand in them. At
# each wing's far end the ring is open (between the staff area's end wall and the east wing's, -11.97..-10.53; between
# the west wing's end wall and the suites', -158.97..-150.03 -- nothing was ever built there). Grand Hotel East and West
# stand under those gaps; each gap gets a small NCART hall: the ring's floor, glass, outer wall and ceiling in the
# wing's own finish, walls on its ends, a real door (the framed double door, interact to open) at the end of the wing's
# corridor, and the stairs coming up in the middle of the hall behind a glass balustrade -- lit, signed, two benches.
# The wing's end wall gets the door's opening (its piece over the corridor rebuilt round it, its collision cut).
import math as _mH

NCH_ROWS = [412.0, 421.0, 425.0, 437.0]


def _adiff(a, b):
    return (a - b + 180.0) % 360.0 - 180.0
       # the wing's floor rows (glass-side rooms | corridor | outer rooms)
NCH_DOOR = DOOR_SOLID                          # the framed double sliding door (r17's "embedded" fitting)
NCH_DOOR_HEAD = FRAME_HEAD + 0.13              # the opening's top: the frame's head (2.58)


def plan_hall(LN, S, spec, z_p, z_f):
    """Grand Hotel East / West: the stairs straight out from the platform (as on the ring lines), coming up in the hall
    over the gap -- in its middle, a 2.5 m walk from the outer wall."""
    H = z_f - z_p
    s_k = 0.0
    t_wall = _t_at_r(S, s_k, spec["face_r"])
    t_end = t_wall - 0.12
    t_top = t_end - NCE_TOP
    sec = nce_sections(H, t_top - 4.0, 1.04)
    assert sec is not None, ("ncart: no room for the hall's stairs", S.name)
    n, zs, la, run = sec
    slope = 2.0 * zs / 3.0
    return {"kind": "hall", "s_k": s_k, "n": n, "zs": zs, "land_after": la, "run": run, "slope": slope,
            "t_foot": t_top - run, "t_top": t_top, "t_end": t_end, "t_op": t_top - nce_open_len(n, zs, la), "t_wall": t_wall,
            "gap": (s_k - NCE_HALF - 0.2, s_k + NCE_HALF + 0.2), "remove": [], "removed_names": [],
            "turn": nce_turn_side(s_k)}                         # r31: the last flight's way along the platform


def _arc_floor(a0, a1, rows, z, nm, app="mikoshi_white", ceiling=False):
    """One chord piece per row over a0..a1 (the hall is narrow): the floor (or the ceiling) of the ring there."""
    am = (a0 + a1) / 2.0
    for r_lo, r_hi in zip(rows, rows[1:]):
        e_lo = r_lo - (0.15 if r_lo == rows[0] else 0.0)
        e_hi = r_hi + (0.25 if r_hi == rows[-1] else 0.0)
        ln = 2.0 * e_hi * _mH.sin(_mH.radians(a1 - a0) / 2.0) + 0.04
        w = e_hi - e_lo
        if ceiling:
            put(A["VILLA_CEIL"], am, (e_lo + e_hi) / 2.0, z, scale=(ln / 6.0, w / 6.0, 1), name=nm, anchor=(-3, -3, 0.0))
        else:
            put(A["AR_FLOOR"], am, (e_lo + e_hi) / 2.0, z, scale=(ln / 6.0, w / 6.0, 1), app=app, name=nm, anchor=(-3, -3, 0.003))


def build_hall(LN, S, E, nm):
    spec = E["spec"]
    z_p, z_f = E["z_p"], E["z_f"]
    a0, a1 = spec["gap"]
    th_d = spec["door_th"]
    toward_d = -1 if abs(th_d - a1) < 1e-6 else 1          # the door's wall faces into the hall
    th_o = a0 if toward_d < 0 else a1                      # the hall's other end
    toward_o = -toward_d
    HZ = HZ_N
    # the hall's shell: floor (in rows, the wing's), ceiling, the glass on the core's side, the outer wall both faces
    p.folder("CP NCART %s %s %s hall (r29b)" % (LN["name"], S.id, S.name), LN["color"])
    _arc_floor(a0, a1, NCH_ROWS, z_f, nm + " hall floor")
    for r_lo, r_hi in zip(NCH_ROWS, NCH_ROWS[1:]):
        am = (a0 + a1) / 2.0
        e_lo, e_hi = r_lo - (0.15 if r_lo == NCH_ROWS[0] else 0.0), r_hi + (0.25 if r_hi == NCH_ROWS[-1] else 0.0)
        ln = 2.0 * e_hi * _mH.sin(_mH.radians(a1 - a0) / 2.0) + 0.04
        cx_, cy_ = P(am, (e_lo + e_hi) / 2.0)
        p.box((cx_, cy_, z_f - 0.5), (ln, e_hi - e_lo, 1.0), yaw=am + 90.0, name=nm + " hall floor collision")
        p.box((cx_, cy_, z_f + HZ + 0.5), (ln, e_hi - e_lo, 1.0), yaw=am + 90.0, name=nm + " hall ceiling collision")
    _arc_floor(a0, a1, NCH_ROWS, z_f + HZ, nm + " hall ceiling", ceiling=True)
    chord_wall(P(a0, R_IN), P(a1, R_IN), z_f, wall_rows(GLASS, HZ, 6.0), outw((a0 + a1) / 2.0), name=nm + " hall glass")
    chord_wall(P(a1, R_IN - 0.02), P(a0, R_IN - 0.02), z_f, wall_rows(GLASS, HZ, 6.0), (-outw((a0 + a1) / 2.0)[0], -outw((a0 + a1) / 2.0)[1]),
               name=nm + " hall glass", collision=False)
    inw = (-outw((a0 + a1) / 2.0)[0], -outw((a0 + a1) / 2.0)[1])
    chord_wall(P(a0, 436.97), P(a1, 436.97), z_f, wall_rows(A["AR_WALL"], HZ, 5.0), inw, name=nm + " hall outer wall")
    chord_wall(P(a1, 437.2), P(a0, 437.2), z_f - 0.5, wall_rows(A["AR_WALL"], HZ + 1.0, 5.0), outw((a0 + a1) / 2.0),
               name=nm + " hall outer wall", collision=False)
    # the ends: the far end a plain wall; the door's end the door (r17's embedded fitting) in the corridor's line
    radial_wall(th_o, z_f, HZ, toward_o, name=nm + " hall end wall")
    ra, rb = spec["door_r"]
    rm_ = (ra + rb) / 2.0
    da, db = rm_ - FRAME_OUTER / 2.0, rm_ + FRAME_OUTER / 2.0
    radial_wall(th_d + toward_d * 0.012, z_f, HZ, toward_d, door=(da, db, NCH_DOOR_HEAD), name=nm + " hall end wall")
    # the wing's end wall: its piece over the corridor rebuilt round the door's opening, its collision cut
    t_ = tang(th_d)
    wing_face = (t_[0] * -toward_d, t_[1] * -toward_d)
    gone = []
    for k, o in list(_MAINN.added.items()):
        if spec["door_wall"] not in (o.get("Name") or ""):
            continue
        x, y, z = obj_pos(o)
        if abs(_adiff(_mH.degrees(_mH.atan2(y - CY, x - CX)), th_d)) > 0.15 or abs(z - z_f) > 0.5:
            continue
        r_ = _mH.hypot(x - CX, y - CY)
        # its span along the wall, from its own box (r42: it was guessed from its pivot, which end of the piece that is
        # depends on the way it faces: at the west wing the piece beside the doorway went, and the doorway stayed walled up)
        mn_, mx_ = ASSET_BOUNDS16[o["Mesh"]["Path"]]
        w_, u__ = _mH.radians(obj_yaw(o)), outw(th_d)
        ends_ = [(x - CX + _mH.cos(w_) * lx_ * obj_scale(o)[0]) * u__[0] + (y - CY + _mH.sin(w_) * lx_ * obj_scale(o)[0]) * u__[1]
                 for lx_ in (mn_[0], mx_[0])]
        lo_, hi_ = min(ends_), max(ends_)
        assert 0.5 < hi_ - lo_ < 7.0 and abs(min(abs(r_ - lo_), abs(r_ - hi_))) < 0.05, ("the wing's wall piece", lo_, hi_, r_)
        if hi_ > da and lo_ < db:
            gone.append((k, lo_, hi_, r_))
    assert gone, ("ncart: the wing's end wall over the corridor not found", spec["door_wall"], th_d)
    for k, lo_, hi_, r_ in gone:
        _MAINN.delete(k)
    lo_all, hi_all = min(g_[1] for g_ in gone), max(g_[2] for g_ in gone)
    pm = p
    globals()["p"] = _MAINN
    _MAINN.folder("CP NCART hall doors (r29b)", "#6BD36B")
    if da - lo_all > 0.05:
        chord_wall(P(th_d, lo_all), P(th_d, da), z_f, wall_rows(A["AR_WALL"], HZ, 5.0), wing_face, name=spec["door_wall"], collision=False)
    if hi_all - db > 0.05:
        chord_wall(P(th_d, db), P(th_d, hi_all), z_f, wall_rows(A["AR_WALL"], HZ, 5.0), wing_face, name=spec["door_wall"], collision=False)
    chord_wall(P(th_d, da), P(th_d, db), z_f + NCH_DOOR_HEAD, wall_rows(A["AR_WALL"], HZ - NCH_DOOR_HEAD, 5.0), wing_face,
               name=spec["door_wall"] + " lintel", collision=False)
    globals()["p"] = pm
    hole = (lambda c_, d_: (c_[0], c_[1], 0.25, (db - da) / 2.0 + 0.05, d_[0], d_[1]))(P(th_d, rm_), tang(th_d))
    cut_boxes = 0
    for k, o in list(_MAINN.collisions.items()):
        if spec["door_wall"] not in (o.get("Name") or ""):
            continue
        b = _obbE(o)
        if b[7] < z_f + 0.2 or b[6] > z_f + NCH_DOOR_HEAD - 0.1:
            continue
        if not _obb_hit(hole, b[:6]):
            continue
        h = o["Shapes"][0]["HalfExtents"]
        x, y, z = obj_pos(o)
        hx0, hx1, hy0, hy1, ax, ay = _local_rect(o, hole)
        yaw_ = _mH.degrees(_mH.atan2(ax[1], ax[0]))
        _MAINN.delete(k)
        for fx0, fx1 in ((-h["X"], max(-h["X"], hx0)), (min(h["X"], hx1), h["X"])):
            if fx1 - fx0 > 0.02:
                lx = (fx0 + fx1) / 2.0
                _MAINN.box((x + ax[0] * lx, y + ax[1] * lx, z), (fx1 - fx0, 2 * h["Y"], 2 * h["Z"]), yaw=yaw_, name=o.get("Name"))
        lx = (max(-h["X"], hx0) + min(h["X"], hx1)) / 2.0
        top_lo = z_f + NCH_DOOR_HEAD
        top_hi = z + h["Z"]
        if top_hi - top_lo > 0.05:
            _MAINN.box((x + ax[0] * lx, y + ax[1] * lx, (top_lo + top_hi) / 2.0), (min(h["X"], hx1) - max(-h["X"], hx0), 2 * h["Y"], top_hi - top_lo),
                       yaw=yaw_, name=o.get("Name") + " lintel")
        cut_boxes += 1
    # the real door (both faces' openings line up: the hall's wall 1.2 cm in from the wing's)
    dx_, dy_ = P(th_d + toward_d * 0.006, rm_)
    u_ = outw(th_d)                                          # its local x along the opening (outwards)
    yaw = _mH.degrees(_mH.atan2(u_[1], u_[0]))
    did = "D%03d" % (len(R17_LAYOUT["doors"]) + 1)
    oid = p._element("door %s ncart %s" % (did, S.name.lower()), {"Kind": 5, "Resource": NCH_DOOR, "Appearance": "",
                                                                  "ResourceExtension": ".ent", "Door": dict(DOOR_PROPS)},
                     (dx_, dy_, z_f), yaw=yaw)
    into = (t_[0] * toward_d, t_[1] * toward_d)
    door = {"id": did, "pos": (dx_, dy_, z_f), "c": (dx_, dy_), "yaw": yaw, "out": (-into[0], -into[1]), "element": oid}
    R17_LAYOUT["doors"].append({
        "id": did, "name": "ncart %s" % S.name.lower(), "src": "ncart", "kind": "passage", "fitting": "embedded",
        "glass": False, "x": round(dx_, 3), "y": round(dy_, 3), "z": round(z_f, 3), "cx": round(dx_, 3), "cy": round(dy_, 3),
        "yaw": round(yaw, 3), "w": round(FRAME_OUTER, 3), "h": round(NCH_DOOR_HEAD, 3), "nx": round(-into[0], 5),
        "ny": round(-into[1], 5), "guard": None,
        "sectors": [(sector_of(dx_ - into[0] * 1.5, dy_ - into[1] * 1.5, z_f + 1.0) or {}).get("id"), "NCE" + S.id[2:]],
        "element": oid})
    NCE["doors"].append(did)
    if E.get("lift"):
        # r36: a lift instead of the stairs (build36_ncart_lifts.py): against the hall's outer wall, its door into the hall;
        # the passage to it from the platform
        p.folder("CP NCART %s %s %s hall (r29b)" % (LN["name"], S.id, S.name), LN["color"])
        lift_boxes, lift_x, lift_rm, cut = ncl_hall_lift(LN, S, E, nm, HZ)
    else:
        # the stairs: as the ring lines' -- from the platform straight out, coming up in the hall
        F = _AxE(S.xy(0.0, 0.0), S.N)
        half, c = NCE_HALF, -E["s_k"]
        p.folder("CP NCART %s %s %s hall (r29b)" % (LN["name"], S.id, S.name), LN["color"])
        hole_s = nce_box_obb(S, E["s_k"] - half, E["s_k"] + half, E["t_op"], E["t_top"])
        cut = nce_cut_floor(p, hole_s, z_f, S.name)
        run, a_top, z_top, TB = nce_turned_bottom(S, E, F, c, z_p, nm)      # r31: the last flight turned along the platform
        assert abs(z_top - z_f) < 1e-6
        t_b = NC_BACK_T + 0.2
        for sg in (-1, 1):
            nce_wall(F.xy(NC_BACK_T, c + sg * half), F.xy(E["t_top"] + 0.02, c + sg * half), z_p - 0.6, z_f - 0.08 - (z_p - 0.6),
                     (-F.b[0] * sg, -F.b[1] * sg), nm + " stair wall")
        nce_floor_rect(F, NC_BACK_T, E["t_top"], c - half, c + half, z_p - 0.04, nm + " stair well floor", collision=False)
        nce_wall(F.xy(E["t_top"] + 0.02, c - half - 0.02), F.xy(E["t_top"] + 0.02, c + half + 0.02), z_p - 0.6,
                 z_f - 0.08 - (z_p - 0.6), (-F.a[0], -F.a[1]), nm + " stair end wall")
        _ceiling_over(F, run, c - half, c + half, t_b - 0.25, E["t_op"], nm)
        z_c8 = z_p + (NC_BACK_T - E["t_foot"]) * E["slope"] + NCE_HEAD
        nce_wall(S.xy(E["s_k"] - half - NCE_SKIN, NC_BACK_T), S.xy(E["s_k"] + half + NCE_SKIN, NC_BACK_T), z_c8 - 0.05,
                 LN["z"]["ceil"] + 0.35 - z_c8, (-S.N[0], -S.N[1]), nm + " stair lintel", collision=False)
        for k_ in range(8):
            a_l = E["t_foot"] + 4.5 + 6.0 * k_                    # r31: from the landing up
            zl = z_p + (a_l - E["t_foot"]) * E["slope"] + NCE_HEAD - 0.35
            if a_l > E["t_top"] or zl > z_f - 0.4:
                break
            nce_light(F, a_l, c, zl, nm + " stair lamp", intensity=650, radius=6.5)
        # round the opening: a glass balustrade (both sides and the near end), the stairs' sides on the floor
        for (ta, ca_), (tb, cb_) in (((E["t_op"], c - half), (E["t_top"], c - half)), ((E["t_op"], c + half), (E["t_top"], c + half)),
                                     ((E["t_op"], c - half), (E["t_op"], c + half))):
            pa, pb = F.xy(ta, ca_), F.xy(tb, cb_)
            dv = _unitN((pb[0] - pa[0], pb[1] - pa[1]))
            chord_wall(pa, pb, z_f, wall_rows(GLASS_RAIL, RAIL_H, RAIL_H), (-dv[1], dv[0]), name=nm + " hall balustrade",
                       collision=True, coll_depth=0.08)
    # the hall's furniture: the NCART sign facing the door, the line's colour, benches, plants, light
    cxh, cyh = P((a0 + a1) / 2.0, 424.0)
    sxy = P(th_o, 423.0)
    face_o = (tang(th_o)[0] * toward_o, tang(th_o)[1] * toward_o)
    p.mesh(NC_SIGN, (sxy[0] + face_o[0] * 0.03, sxy[1] + face_o[1] * 0.03, z_f + 3.0),
           yaw=(_mH.degrees(_mH.atan2(face_o[1], face_o[0])) - 90.0) % 360.0, scale=0.6, name=nm + " hall ncart sign")
    plate_text(S.name.upper(), sxy[0] + face_o[0] * 0.05, sxy[1] + face_o[1] * 0.05, z_f + 2.45, heading_of(face_o), scale=0.45,
               app=GLOW, name=nm + " hall name sign")
    for r_b in (414.6, 432.4):
        bx_, by_ = P(th_o + toward_o * _mH.degrees(0.45 / r_b), r_b)
        p.mesh(NC_BENCH, (bx_, by_, z_f), yaw=(_mH.degrees(_mH.atan2(face_o[1], face_o[0])) - 90.0) % 360.0,
               app="darkgrey_ep1", name=nm + " hall bench")
        p.box((bx_, by_, z_f + 0.5), (2.0, 0.6, 1.0), yaw=_mH.degrees(_mH.atan2(face_o[1], face_o[0])) + 90.0,
              name=nm + " hall bench collision")
    for r_l in (416.0, 424.0, 432.0):
        lx_, ly_ = P((a0 + a1) / 2.0, r_l)
        p.light((lx_, ly_, z_f + HZ - 0.4), 1700, 10, temp=4800, name=nm + " hall light")
    lc = _hexE(LN["color"])
    for r_l in (421.5, 424.5):
        lx_, ly_ = P(th_d + toward_d * _mH.degrees(0.6 / r_l), r_l)
        p.light((lx_, ly_, z_f + 2.9), 220, 3.5, color=lc, name=nm + " hall door lamp")
    nce_cut_strips((dx_, dy_, FRAME_OUTER / 2.0 + 0.05, 0.6, outw(th_d)[0], outw(th_d)[1]), z_f, S.name)
    if E.get("lift"):
        # the record and the sectors (the hall; the passage and the shaft under it)
        sec = {"id": "NCE" + S.id[2:], "name": "NCART %s hall" % S.name, "kind": "ring", "a0": round(min(a0, a1), 3),
               "a1": round(max(a0, a1), 3), "r0": 410.5, "r1": 438.5, "z0": round(z_f - 1.0, 3), "z1": round(z_f + HZ + 0.3, 3)}
        SECTORS.insert(0, sec)
        ncl_sectors(S, E, lift_boxes, "NCART %s hall's lift" % S.name)
        ox, oy = dx_ - into[0] * 1.2, dy_ - into[1] * 1.2
        rec_ = lift_x["lift_rec"]
        out = {"kind": "hall", "sector": sec["id"], "door": did, "lift": rec_["key"],
               "door_pos": [round(ox, 3), round(oy, 3), round(z_f, 3), round(heading_of(into), 2)],
               "booth": [rec_["x"], rec_["y"], round(z_f, 3), round(heading_of(rec_["face"]), 2)],
               "foot": lift_x["foot"], "exit": lift_x["exit"], "passage": lift_x["passage"],
               "keep": [round(E["keep"][0], 3), round(E["keep"][1], 3)],
               "gap": [round(E["gap"][0], 3), round(E["gap"][1], 3)], "removed": lift_rm, "floor_cut": cut,
               "rise": round(z_f - z_p, 3), "moved": E["lift"]["moved"],
               "hall": {"a0": a0, "a1": a1, "door_wall_pieces": len(gone), "door_wall_boxes_cut": cut_boxes}}
        _logE("%s %s: a hall over the gap %.2f..%.2f deg (the wing's corridor's end wall: %d piece(s) rebuilt round the door %s, "
              "%d collision box(es) cut); r36: its lift against the hall's outer wall" % (
                  S.id, S.name, a0, a1, len(gone), did, cut_boxes))
        return out
    nce_gate(S, TB["s_gate"], TB["t_mid"], z_p, nm, along_s=True)       # r31: at the turned flight's foot
    # the record and the sector (the hall and the stairs under it)
    fx, fy = S.xy(TB["s_foot"] + TB["turn"] * 0.6, TB["t_mid"])
    bx, by = S.xy(E["s_k"], (E["t_top"] + E["t_end"]) / 2.0)
    ox, oy = dx_ - into[0] * 1.2, dy_ - into[1] * 1.2
    sec = {"id": "NCE" + S.id[2:], "name": "NCART %s hall" % S.name, "kind": "ring", "a0": round(min(a0, a1), 3),
           "a1": round(max(a0, a1), 3), "r0": 410.5, "r1": 438.5, "z0": round(z_f - 1.0, 3), "z1": round(z_f + HZ + 0.3, 3)}
    t_b = NC_BACK_T + 0.2
    sec_st = {"id": sec["id"], "name": "NCART %s hall's stairs" % S.name, "kind": "obox",
              "x": round(S.xy(E["s_k"], (t_b + E["t_top"]) / 2.0)[0], 3), "y": round(S.xy(E["s_k"], (t_b + E["t_top"]) / 2.0)[1], 3),
              "yaw": round(S.yaw, 3), "hx": round(NCE_HALF + NCE_SKIN, 3), "hy": round((E["t_top"] - t_b) / 2.0, 3),
              "z0": round(z_p - 0.5, 3), "z1": round(z_f - 1.0, 3)}
    SECTORS.insert(0, sec)
    SECTORS.insert(1, sec_st)
    out = {"kind": "hall", "sector": sec["id"], "door": did,
           "door_pos": [round(ox, 3), round(oy, 3), round(z_f, 3), round(heading_of(into), 2)],
           "booth": [round(bx, 3), round(by, 3), round(z_f, 3), round(heading_of((-S.N[0], -S.N[1])), 2)],
           "foot": [round(fx, 3), round(fy, 3), round(z_p, 3), round(heading_of(TB["foot_way"]), 2)],
           "keep": [round(TB["keep"][0], 3), round(TB["keep"][1], 3)],
           "stairs": {"sections": E["n"], "steps": E["n"] * 10, "rise": round(E["H"], 3),
                      "slope_deg": round(_mH.degrees(_mH.atan(E["slope"])), 1), "landings": len(E["land_after"]),
                      "run": round(E["run"], 2),
                      "turn": {"side": TB["turn"], "landing_t": [round(TB["t0"], 3), round(TB["t1"], 3)],
                               "landing_z": round(TB["z1"], 3), "gate_s": round(TB["s_gate"], 3),
                               "flight_s": [round(min(TB["s_foot"], E["s_k"] + TB["turn"] * 1.25), 3),
                                            round(max(TB["s_foot"], E["s_k"] + TB["turn"] * 1.25), 3)]}},
           "gap": [round(E["gap"][0], 3), round(E["gap"][1], 3)], "removed": [], "floor_cut": cut,
           "hall": {"a0": a0, "a1": a1, "door_wall_pieces": len(gone), "door_wall_boxes_cut": cut_boxes}}
    _logE("%s %s: a hall over the gap %.2f..%.2f deg (the wing's corridor's end wall: %d piece(s) rebuilt round the door %s, "
          "%d collision box(es) cut); the stairs come up in it (%d steps, %.1f deg)" % (
              S.id, S.name, a0, a1, len(gone), did, cut_boxes, E["n"] * 10, out["stairs"]["slope_deg"]))
    return out
