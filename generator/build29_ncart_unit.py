# build29_ncart_unit (r29b; exec'd by build29_ncart.py after build29_ncart_entr.py -- design frame): THE PENTHOUSE
# LINE'S ENTRANCES, kind "unit".
#
# The owner, 2026-11-28: "the entrances to the ncart on the cinema ring is sticking out the side of the ring and is
# visible on the inner side of ring fix ... for the cinema ring ncart entrances we can remove some of the penthouses to
# fit the entrances without taking up hall space how it looks now looks hidious". r29b's first entrances there were
# booths on the promenade, their stairs running along under it (r 227..230): in the hub's open atrium, whose inner wall
# stands at r 230.5..231. Now each station's stairs rise in a shaft at its platform's CCW end, inside the station's
# own box and straight up behind the hub's inner wall (s 30..35.8, t 2.9..8.5 of the station's frame: r 234..240): a
# switchback -- ten flights of the metro kit's stairs in two lanes either side of a spine wall, a landing at each end
# -- up through the floor of the penthouse unit right over it, now a station hall (build13's PH_NCART_HALLS: the
# unit's shell with its real front door on the promenade). At the foot a real door (the game's sliding door) onto the
# platform, the turnstiles before it and EXIT over it; in the hall glass round the stairs' head and lit pylons at its
# corners, NCART's signs inside and out, benches facing the stars, palms, two chandeliers, a vending machine, the city's
# metro map and a timetable, and one of the palace's map boards (build29_maps.py puts it up).
import math as _mU

NCU_S0, NCU_S1 = 30.0, 35.8          # the shaft inside (s): its platform-side wall's face .. the station's end wall's face
NCU_LA, NCU_LB = 1.3, 1.5            # the landings at its two ends (A: the platform's side -- the stairs' foot and top)
NCU_RUN = 3.0                        # a flight: the kit's stairs, 3 m on in ten steps
NCU_T0, NCU_T1 = 2.9, 8.5            # the shaft inside (t): its track-side wall's face .. the station's back wall's face
NCU_LANE_A, NCU_LANE_B = (2.95, 5.45), (5.95, 8.45)     # the flights' lanes (2.5 m: the kit's stairs), the spine between
NCU_SKIN = 0.2                       # the shaft's own walls' thickness (a face outside too where the station sees it)
NCU_DOOR_T = (NCU_LANE_A[0] + NCU_LANE_A[1]) / 2.0     # the door at its foot: on lane A's middle (the first flight's)
NCU_LAND = MK % "stairs_platform_l250_w200_a"           # the kit's landing: 2.5 x 2 x 0.2 (x -2.5..0, y 0..2, top z 0)
NCU_LOG = []
assert abs(NCU_S0 + NCU_LA + NCU_RUN + NCU_LB - NCU_S1) < 1e-9 and NCU_S1 <= NC_BOX - 0.2 + 1e-9


def _ncu_th(x, y):
    return _mU.degrees(_mU.atan2(y - CY, x - CX))


def _ncu_adiff(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def plan_unit(LN, S, spec, z_p, z_f):
    """The shaft at the platform's +s end; its hall the unit over it (checked: the shaft wholly inside the unit, clear
    of its party walls, behind the hub's inner wall; nothing of the palace's in its way)."""
    H = z_f - z_p
    n = 2 * max(1, int(round(H / (4.0 * 0.97))))             # an even number of flights: the top arrives at end A
    zs = H / (2.0 * n)
    assert zs <= NCE_ZS_MAX + 1e-9, ("ncart: the shaft's flights too steep", S.name, n, zs)
    assert spec.get("end", 1) == 1, ("ncart: kind unit builds at the platform's +s end", S.name)
    well = (NCU_S0 - NCU_SKIN, NC_BOX, NCU_T0 - NCU_SKIN, NC_BACK_T + 0.3)   # its footprint with its walls (s0, s1, t0, t1)
    units = [k_ for k_, v_ in PH_NCART_HALLS.items() if v_[0] == S.id]
    assert len(units) == 1, ("ncart: no penthouse unit kept for the station's hall", S.id)
    k_u, a_u, b_u = PH_MANSIONS[units[0] - 1]
    m_u = (a_u + b_u) / 2.0
    clear = []
    for s_ in (well[0], well[1]):
        for t_ in (well[2], well[3]):
            x_, y_ = S.xy(s_, t_)
            th_ = m_u + _ncu_adiff(_ncu_th(x_, y_), m_u)
            r_ = _mU.hypot(x_ - CX, y_ - CY)
            c_ = min(th_ - a_u, b_u - th_) * _mU.pi / 180.0 * r_
            clear.append((round(c_, 2), round(r_, 2)))
            assert c_ >= 1.5 and R_PO + 3.0 <= r_ <= R_MO - 3.0, ("ncart: the shaft not well inside its unit", S.name, s_, t_,
                                                                   round(c_, 2), round(r_, 2))
    shaft = nce_box_obb(S, well[0], well[1], well[2], well[3])
    # (the west bridge's glass roof beams lie on their side, 212 m long: nce_conflicts takes such a piece for a ball
    # that big round its pivot -- they run at z 3921.7..3922.3 from the promenade's mouth to the core, nowhere near)
    hits = nce_conflicts(_MAINN, shaft, z_p - 0.5, z_f - 0.25, skip=("ncart", "crystal_palace_exterior", "bridge glass roof beam"))
    assert not hits, ("ncart: something of the palace's in the shaft", S.name, [h_[1] for h_ in hits][:6])
    around = nce_box_obb(S, well[0] - 2.5, well[1] + 0.6, well[2] - 0.8, well[3] + 0.8)
    hits_h = nce_conflicts(_MAINN, around, z_f + 0.05, z_f + 2.5, skip=("ncart", "party wall", "front wall", "bridge glass roof beam"))
    assert not hits_h, ("ncart: something in the hall round the stairs' head", S.name, [h_[1] for h_ in hits_h][:6])
    return {"kind": "unit", "n": n, "zs": zs, "slope": 2.0 * zs / NCU_RUN, "run": NCU_RUN * n + NCU_LA + NCU_LB,
            "land_after": list(range(1, n)), "well": well, "unit": units[0], "unit_a": (a_u, b_u),
            "clear": min(clear), "gap": (NC_BOX, NC_BOX), "remove": [], "removed_names": []}


def ncu_landing(F, a0, a1, c0, c1, z, nm):
    """The kit's landing slab over along a0..a1, across c0..c1 of frame F, its top at z (a face under it too), and its
    collision. Laid like the kit's stairs (local -y along F.a): local x along +b, local y along -a -> pivot (a1, c1)."""
    px, py = F.xy(a1, c1)
    p.mesh(NCU_LAND, (px, py, z), yaw=F.syaw, scale=((c1 - c0) / 2.5, (a1 - a0) / 2.0, 1.0), name=nm)
    cx_, cy_ = F.xy((a0 + a1) / 2.0, (c0 + c1) / 2.0)
    p.box((cx_, cy_, z - 0.3), (a1 - a0, c1 - c0, 0.6), yaw=F.byaw, name=nm + " collision")


def ncu_door(S, s_mid, t_c, z, outn, nm):
    """The real door (the game's sliding door, r17's narrow fitting) in the shaft's platform-side wall, its opening's
    middle at (s_mid, t_c) -- the wall runs along t there."""
    u_ = S.N
    off = -(DOOR_NARROW["panel"][0] + DOOR_NARROW["panel"][1]) / 2.0
    cx_, cy_ = S.xy(s_mid, t_c)
    pos = (cx_ + u_[0] * off, cy_ + u_[1] * off, z)
    yaw = _mU.degrees(_mU.atan2(u_[1], u_[0]))
    did = "D%03d" % (len(R17_LAYOUT["doors"]) + 1)
    oid = p._element("door %s ncart %s" % (did, S.name.lower()), {"Kind": 5, "Resource": NCE_DOOR, "Appearance": "",
                                                                  "ResourceExtension": ".ent", "Door": dict(DOOR_PROPS)},
                     pos, yaw=yaw)
    rec = {"id": did, "name": "ncart %s" % S.name.lower(), "src": "ncart", "kind": "passage", "fitting": "narrow",
           "glass": False, "x": round(pos[0], 3), "y": round(pos[1], 3), "z": round(z, 3), "cx": round(cx_, 3),
           "cy": round(cy_, 3), "yaw": round(yaw, 3), "w": NCE_DOOR_W, "h": round(NCE_DOOR_H, 3), "nx": round(outn[0], 5),
           "ny": round(outn[1], 5), "guard": None, "sectors": ["NCS" + S.id[2:], "NCE" + S.id[2:]], "element": oid}
    R17_LAYOUT["doors"].append(rec)
    NCE["doors"].append(did)
    return rec


def ncu_planter_box(m, u, v, z, name):
    """r36 (the owner: "COLLISION ON PLANTS IN TRAIN STATION"): a planter (lpalm's: 2 x 2 x 1.1 m, at its polar spot,
    turned with it) is solid now."""
    th_, r_ = to_polar(m, u, v)
    x_, y_ = P(th_, r_)
    p.box((x_, y_, z + 0.55), (1.95, 1.95, 1.1), yaw=th_ + 90.0, name=name)


def build_unit(LN, S, E, nm):
    z_p, z_f, zs, n = E["z_p"], E["z_f"], E["zs"], E["n"]
    U_, N_ = S.U, S.N
    mU, mN = (-U_[0], -U_[1]), (-N_[0], -N_[1])
    z_c = LN["z"]["ceil"]
    col = _hexE(LN["color"])
    FS = _AxE(S.xy(0.0, 0.0), U_)                                    # along = s, across = t
    tA = (NCU_LANE_A[0] + NCU_LANE_A[1]) / 2.0
    tB = (NCU_LANE_B[0] + NCU_LANE_B[1]) / 2.0
    FA = _AxE(S.xy(0.0, tA), U_)                                     # lane A: climbing +s (along = s)
    FB = _AxE(S.xy(0.0, tB), mU)                                     # lane B: climbing -s (along = -s)
    s_a1 = NCU_S0 + NCU_LA                                           # end A's landings: NCU_S0 .. s_a1
    s_b0 = s_a1 + NCU_RUN                                            # end B's: s_b0 .. NCU_S1
    if E.get("lift"):
        # r36: a lift instead of the stairs (build36_ncart_lifts.py): in the platform's end walkway against the end wall
        # and the back wall, its door towards the platform; up in the hall (the unit over it)
        lift_x, lift_rm, cut = ncl_unit_lift(LN, S, E, nm)
        hall = build_unit_hall(LN, S, E, nm, col)
        lo, hi, t_lo, t_hi = E["well"]
        sid = ncl_sectors(S, E, [(lo, hi, t_lo, t_hi, z_p - 0.5, z_f + NCL_CAB_H)], "NCART %s entrance" % S.name)
        rec_ = lift_x["lift_rec"]
        out = {"kind": "unit", "sector": sid, "hall": hall["sector"], "unit": E["unit"], "door": None, "lift": rec_["key"],
               "hall_door": hall["door"], "door_pos": hall["door_pos"],
               "booth": [rec_["x"], rec_["y"], round(z_f, 3), round(heading_of(rec_["face"]), 2)],
               "foot": lift_x["foot"], "exit": lift_x["exit"], "shaft": lift_x["shaft"],
               "map_board": hall["map_board"], "board": hall["board"], "gap": [NC_BOX, NC_BOX],
               "keep": [round(E["keep"][0], 3), round(E["keep"][1], 3)], "removed": lift_rm, "floor_cut": cut,
               "rise": round(z_f - z_p, 3), "moved": 0.0}
        _logE("%s %s: r36: a lift in the platform's end walkway up into the hall in unit %d (%s), the hall's front door %s; "
              "floor cut: %d" % (S.id, S.name, E["unit"], hall["sector"], hall["door"], len(cut)))
        return out
    # ---- the hall's floor opened over the stairs' head (end A's top landing is the hall's floor itself)
    hole = nce_box_obb(S, s_a1, NCU_S1, NCU_T0, NCU_T1)
    cut = nce_cut_floor(_MAINN, hole, z_f, S.name)
    nce_cut_strips(hole, z_f, S.name)
    # ---- the flights: odd ones up lane A towards +s, even ones up lane B back towards -s; landings between
    z_top = z_p
    for k in range(1, n + 1):
        z0 = z_p + (k - 1) * 2.0 * zs
        if k % 2:
            _run, a_top, z_top = nce_flight(FA, s_a1, 0.0, z0, 1, zs, (), nm, rails=True)
            assert abs(a_top - s_b0) < 1e-6
        else:
            _run, a_top, z_top = nce_flight(FB, -s_b0, 0.0, z0, 1, zs, (), nm, rails=True)
            assert abs(a_top + s_a1) < 1e-6
        if k < n:
            s0_, s1_ = (s_b0, NCU_S1) if k % 2 else (NCU_S0, s_a1)
            ncu_landing(FS, s0_, s1_, NCU_T0, NCU_T1, z_top, nm + " stair landing")
            nce_light(FS, (s0_ + s1_) / 2.0, (NCU_T0 + NCU_T1) / 2.0, z_top + 2.75, nm + " stair lamp", intensity=600, radius=6.0)
    assert abs(z_top - z_f) < 1e-6, (S.name, z_top, z_f)
    nce_light(FS, (NCU_S0 + s_a1) / 2.0, tA, z_p + 2.6, nm + " stair foot lamp", intensity=800, radius=7)
    # under the hall's floor over the top landing: a ceiling (the hall's floor tile shows only its top)
    nce_slope_ceiling(FS, NCU_S0, s_a1, z_f - 0.12, z_f - 0.12, NCU_T0, NCU_T1, nm + " stair head soffit")
    # ---- the shaft's walls (the kit's tiles inside, collision behind them), up to 1 cm under the hall's floor
    zb, zt = z_p - 0.6, z_f - 0.01
    nce_wall(S.xy(NCU_S0, NCU_T0), S.xy(NCU_S1, NCU_T0), zb, zt - zb, N_, nm + " stair wall")
    nce_wall(S.xy(NCU_S1, NCU_T0 - NCU_SKIN), S.xy(NCU_S0 - NCU_SKIN, NCU_T0 - NCU_SKIN), zb, z_c + 0.3 - zb, mN,
             nm + " stair wall outside", collision=False)
    nce_wall(S.xy(NCU_S1, NCU_T1), S.xy(NCU_S0, NCU_T1), z_c + 0.2, zt - z_c - 0.2, mN, nm + " stair wall")   # over the back wall
    nce_wall(S.xy(NCU_S1, NCU_T0), S.xy(NCU_S1, NCU_T1), z_c + 0.1, zt - z_c - 0.1, mU, nm + " stair end wall")  # over the end wall
    nce_wall(S.xy(NCU_S1, NCU_T0), S.xy(NCU_S1, 3.05), zb, z_c + 0.2 - zb, mU, nm + " stair end wall", collision=False)
    # the platform's side: the doorway onto the platform over lane A, its two faces, reveals and head
    dt0, dt1 = NCU_DOOR_T - NCE_DOOR_W / 2.0 - 0.02, NCU_DOOR_T + NCE_DOOR_W / 2.0 + 0.02
    for t0_, t1_ in ((NCU_T0 - NCU_SKIN, dt0), (dt1, NCU_T1)):
        nce_wall(S.xy(NCU_S0, t0_), S.xy(NCU_S0, t1_), zb, zt - zb, U_, nm + " stair wall")
        nce_wall(S.xy(NCU_S0 - NCU_SKIN, t1_), S.xy(NCU_S0 - NCU_SKIN, t0_), zb, z_c + 0.3 - zb, mU, nm + " stair front",
                 collision=False)
    nce_wall(S.xy(NCU_S0, dt0), S.xy(NCU_S0, dt1), z_p + NCE_DOOR_H, zt - z_p - NCE_DOOR_H, U_, nm + " stair wall")
    nce_wall(S.xy(NCU_S0 - NCU_SKIN, dt1), S.xy(NCU_S0 - NCU_SKIN, dt0), z_p + NCE_DOOR_H, z_c + 0.3 - z_p - NCE_DOOR_H, mU,
             nm + " stair front", collision=False)
    for t_, f_ in ((dt0, N_), (dt1, mN)):
        nce_wall(S.xy(NCU_S0 - NCU_SKIN, t_), S.xy(NCU_S0, t_), z_p, NCE_DOOR_H, f_, nm + " stair door reveal", collision=False)
    nce_slope_ceiling(FS, NCU_S0 - NCU_SKIN, NCU_S0, z_p + NCE_DOOR_H, z_p + NCE_DOOR_H, dt0, dt1, nm + " stair door head")
    # the spine between the lanes (both faces; collision once), its two ends
    sp0, sp1 = NCU_LANE_A[1], NCU_LANE_B[0]
    nce_wall(S.xy(s_a1, sp0), S.xy(s_b0, sp0), z_p - 0.1, zt - z_p + 0.1, mN, nm + " stair spine")
    nce_wall(S.xy(s_b0, sp1), S.xy(s_a1, sp1), z_p - 0.1, zt - z_p + 0.1, N_, nm + " stair spine")
    for s_, f_ in ((s_a1, mU), (s_b0, U_)):
        nce_wall(S.xy(s_, sp0), S.xy(s_, sp1), z_p - 0.1, zt - z_p + 0.1, f_, nm + " stair spine end", collision=False)
    # ---- the door at the foot (onto the platform), the turnstiles before it, the line's colour over it
    door = ncu_door(S, NCU_S0 - NCU_SKIN / 2.0, NCU_DOOR_T, z_p, mU, nm)
    gx, gy = S.xy(NCU_S0 - 1.2, NCU_DOOR_T + 0.23)                  # the gate's middle at its local x -0.23 (local x along t)
    p._element(nm + " gate", {"Kind": 6, "Resource": NC_GATE, "Appearance": "default", "ResourceExtension": ".ent"},
               (gx, gy, z_p), yaw=(S.yaw + 90.0) % 360.0)
    sx_, sy_ = S.xy(NCU_S0 - NCU_SKIN - 0.012, NCU_DOOR_T)
    p.mesh(NC_SIGN, (sx_, sy_, z_p + NCE_DOOR_H + 0.52), yaw=(_mU.degrees(_mU.atan2(mU[1], mU[0])) - 90.0) % 360.0, scale=0.3,
           name=nm + " stair door ncart sign")
    p.light((sx_ + mU[0] * 0.6, sy_ + mU[1] * 0.6, z_p + NCE_DOOR_H + 0.25), 260, 3.5, color=col, name=nm + " stair door lamp")
    # ---- the hall (the unit over it): glass round the stairs' head, lit pylons at its corners, signs, furniture, light
    hall = build_unit_hall(LN, S, E, nm, col)
    # ---- the sector (inserted first: the stairs and their head are the entrance's), the record
    lo, hi, t_lo, t_hi = E["well"]
    cxs, cys = S.xy((lo + hi) / 2.0, (t_lo + t_hi) / 2.0)
    sec = {"id": "NCE" + S.id[2:], "name": "NCART %s entrance" % S.name, "kind": "obox", "x": round(cxs, 3), "y": round(cys, 3),
           "yaw": round(S.yaw, 3), "hx": round((hi - lo) / 2.0, 3), "hy": round((t_hi - t_lo) / 2.0, 3),
           "z0": round(z_p - 0.5, 3), "z1": round(z_f + 3.0, 3)}
    SECTORS.insert(0, sec)
    bx, by = S.xy((NCU_S0 + s_a1) / 2.0, tB)
    fx, fy = S.xy(NCU_S0 - 2.2, NCU_DOOR_T)
    out = {"kind": "unit", "sector": sec["id"], "hall": hall["sector"], "unit": E["unit"], "door": door["id"], "door_t": NCU_DOOR_T,
           "hall_door": hall["door"], "door_pos": hall["door_pos"],
           "booth": [round(bx, 3), round(by, 3), round(z_f, 3), round(heading_of(mU), 2)],
           "foot": [round(fx, 3), round(fy, 3), round(z_p, 3), round(heading_of(U_), 2)],
           "stairs": {"sections": n, "steps": n * 10, "rise": round(E["H"], 3),
                      "slope_deg": round(_mU.degrees(_mU.atan(E["slope"])), 1), "landings": n - 1, "run": round(E["run"], 2),
                      "switchback": True},
           "shaft": {"s": [NCU_S0, NCU_S1], "t": [NCU_T0, NCU_T1], "r_min": round(min(
               _mU.hypot(S.xy(s_, t_)[0] - CX, S.xy(s_, t_)[1] - CY) for s_ in (lo, hi) for t_ in (t_lo, t_hi)), 3)},
           "map_board": hall["map_board"], "board": hall["board"], "gap": [NC_BOX, NC_BOX], "removed": [], "floor_cut": cut}
    _logE("%s %s: the stairs in a shaft at the platform's CCW end (s %.1f..%.1f, r %.1f..; %d flights, %d steps, %.1f deg, "
          "%d landings) up into the hall in unit %d (%s: %.1f m clear of its party walls), its door %s at the foot, the "
          "hall's front door %s; floor cut: %d" % (
              S.id, S.name, NCU_S0, NCU_S1, out["shaft"]["r_min"], n, n * 10, out["stairs"]["slope_deg"], n - 1, E["unit"],
              hall["sector"], E["clear"][0], door["id"], hall["door"], len(cut)))
    return out


def build_unit_hall(LN, S, E, nm, col):
    """The station hall in the penthouse unit over the stairs: its dressing (NCART's project)."""
    z_f = E["z_f"]
    a_u, b_u = E["unit_a"]
    m = (a_u + b_u) / 2.0
    sid = PH_HALL_SID(E["unit"])
    p.folder("CP NCART %s %s hall %s (r29b)" % (LN["name"], S.id, sid), LN["color"])
    U_, N_ = S.U, S.N
    s_a1 = NCU_S0 + NCU_LA
    # glass round the opening (the top landing open to the hall; lane B open at the top of its last flight)
    rails = [((s_a1, NCU_T0), (NCU_S1, NCU_T0), (-N_[0], -N_[1])),                       # the track's side
             ((s_a1, NCU_T1), (NCU_S1, NCU_T1), N_),                                     # the core's side
             ((NCU_S1, NCU_T0), (NCU_S1, NCU_T1), U_),                                   # the far end
             ((s_a1, NCU_T0), (s_a1, NCU_LANE_B[0]), (-U_[0], -U_[1])),                 # over lane A and the spine
             ((s_a1, (NCU_LANE_A[1] + NCU_LANE_B[0]) / 2.0), (s_a1 + NCU_RUN, (NCU_LANE_A[1] + NCU_LANE_B[0]) / 2.0),
              (N_[0], N_[1]))]                                                        # on the spine: the wells apart
    for (sa, ta), (sb, tb), f_ in ([] if E.get("lift") else rails):       # (r36: a lift's shaft has no opening round it)
        chord_wall(S.xy(sa, ta), S.xy(sb, tb), z_f, [(GLASS_RAIL, RAIL_H)], f_, name=nm + " stair head railing",
                   coll_top=z_f + RAIL_H + 0.1)
    # the line's colour lamps low at the footprint's corners (r29b: no posts -- in Studio they stood as black poles)
    lo, hi, t_lo, t_hi = E["well"]
    for s_, t_ in ((lo - 0.15, t_lo - 0.15), (lo - 0.15, t_hi + 0.15), (hi + 0.15, t_lo - 0.15), (hi + 0.15, t_hi + 0.15)):
        x_, y_ = S.xy(s_, t_)
        p.light((x_, y_, z_f + 0.5), 320, 3.0, color=col, name=nm + " stair head corner lamp")
    for s_ in ((lo - 2.0,) if E.get("lift") else (lo + 1.5, hi - 1.5)):     # r36: before the lift's door
        x_, y_ = S.xy(s_, (t_lo + t_hi) / 2.0)
        p.light((x_, y_, z_f + 3.6), 900, 8.0, temp=5600, name=nm + (" lift light" if E.get("lift") else " stair head light"))
    # signs: NCART inside over the front door (and the line, the station), NCART on the promenade beside the door
    o_ = outw(m)
    hx_, hy_ = lxy(m, 0.0, R_PO + 0.05)
    p.mesh(NC_SIGN, (hx_, hy_, z_f + 4.3), yaw=(_mU.degrees(_mU.atan2(o_[1], o_[0])) - 90.0) % 360.0, scale=0.6,
           name=nm + " hall ncart sign")
    plate_text(LN["name"].upper(), hx_ + o_[0] * 0.02, hy_ + o_[1] * 0.02, z_f + 3.55, heading_of(o_), scale=0.45,
               app=GLOW, name=nm + " hall line sign")
    plate_text(S.name.upper(), hx_ + o_[0] * 0.02, hy_ + o_[1] * 0.02, z_f + 3.15, heading_of(o_), scale=0.3,
               app=GLOW, name=nm + " hall name sign")
    gx_, gy_ = lxy(m, PH_DOOR_W / 2.0 + 1.9, R_PO - 0.05)
    p.mesh(NC_SIGN, (gx_, gy_, z_f + 2.25), yaw=(_mU.degrees(_mU.atan2(-o_[1], -o_[0])) - 90.0) % 360.0, scale=0.4,
           name=nm + " promenade ncart sign")
    plate_text(S.name.upper(), gx_ - o_[0] * 0.02, gy_ - o_[1] * 0.02, z_f + 1.7, heading_of((-o_[0], -o_[1])), scale=0.24,
               app=GLOW, name=nm + " promenade name sign")
    p.light((gx_ - o_[0] * 0.8, gy_ - o_[1] * 0.8, z_f + 2.6), 300, 4.0, color=col, name=nm + " promenade ncart lamp")
    # the floor: a runner from the door, a rug under the benches
    polar_tile(m - _mU.degrees(0.8 / 231.0), m + _mU.degrees(0.8 / 231.0), R_PO + 0.1, R_PO + 3.4, z_f + 0.006, "floor",
               "mikoshi_red", nm + " hall runner")
    lput(RUG, m, 0.0, 262.5, z_f + 0.005, scale=(5.6, 2.4, 1.0), app="default", name=nm + " hall rug")
    # benches (the platform's) in two pairs facing the glass, back to back with two facing the stairs
    for u_ in (-4.6, 4.6):
        for v_, f_v in ((262.5, 1.0), (259.9, -1.0)):
            for du in (-1.08, 1.08):
                x_, y_ = lxy(m, u_ + du, v_)
                fw = lface(m, 0.0, f_v)
                p.mesh(NC_BENCH, (x_, y_, z_f), yaw=_mU.degrees(_mU.atan2(-fw[0], fw[1])) % 360.0, app="darkgrey_ep1",
                       name=nm + " hall bench")
        lbox(m, u_, 261.2, z_f, z_f + 0.9, 4.4, 3.4, nm + " hall bench collision")
    # palms in planters, chandeliers, the line's colour along the party walls
    for u_, v_, big in ((-11.5, 246.0, False), (11.5, 246.0, False), (-9.4, 268.4, True), (9.4, 268.4, True)):
        lpalm(m, u_, v_, z_f, big=big)
        ncu_planter_box(m, u_, v_, z_f, nm + " hall planter collision")
    # the two glass rooms in the corners on the glass (build13: the shell's): the lounge (CW), the station office (CCW)
    v1_, v2_ = a_u + (b_u - a_u) / PH_NSEG, a_u + (b_u - a_u) * (PH_NSEG - 1) / PH_NSEG
    lput(PH_A["RICH_SOFA"], m, -15.0, 264.6, z_f, yaw=180.0, name=nm + " lounge sofa")
    lput(A["LOW_TABLE"], m, -15.0, 266.3, z_f, name=nm + " lounge table")
    lput(RUG, m, -15.0, 265.6, z_f + 0.005, scale=(2.2, 2.0, 1.0), app="default", name=nm + " lounge rug")
    for du in (-2.3, 2.3):
        lput(PH_A["CHAIR"], m, -15.0 + du, 266.4, z_f, yaw=90.0 if du < 0 else -90.0, name=nm + " lounge chair")
    lpalm(m, -17.2, 268.35, z_f, big=False)                # r42: both corner planters clear of the windows
    ncu_planter_box(m, -17.2, 268.35, z_f, nm + " lounge planter collision")
    llight(m, -15.0, 265.5, z_f + 3.4, 900, 8, temp=3200, name=nm + " lounge light")
    # r36 (the owner: "sTATION OFFICE - DESK IS BACKWARDS - DECORATE THE STATION OFFICES"): the desk's working side (its
    # local +y, as the server room's and the maintenance office's) towards its chair, outwards -- it stood the other way
    # round, the chair at its back; dressed: two screens and a rug, a visitor's chair, a palm in the corner by the glass
    lput(DESK_C, m, 15.0, 264.8, z_f, yaw=180.0, name=nm + " office desk")
    lbox(m, 15.0, 264.8, z_f, z_f + 0.81, 2.7, 1.58, nm + " office desk collision")
    lput(CHAIR_RICH, m, 15.0, 265.9, z_f, yaw=0.0, name=nm + " office chair")
    for du_ in (-0.42, 0.42):                 # the screens' faces (local -y) towards the chair
        lput(MONITOR, m, 15.0 + du_, 264.6, z_f + 0.81 + 0.21, yaw=(-12.0 if du_ < 0 else 12.0), name=nm + " office desk screen")
    lput(RUG, m, 15.0, 265.3, z_f + 0.004, scale=(1.9, 1.5, 1.0), app="default", name=nm + " office rug")
    lput(CHAIR_ARA, m, 15.0, 263.55, z_f, yaw=180.0, name=nm + " office visitor chair")
    lpalm(m, 13.0, 268.25, z_f, big=False)
    ncu_planter_box(m, 13.0, 268.25, z_f, nm + " office planter collision")
    llight(m, 15.0, 264.6, z_f + 1.6, 160, 2.2, temp=3000, name=nm + " office desk glow")
    put(PH_A["GLASS_CAB"], b_u - _mU.degrees(0.48 / 262.6), 262.6, z_f, yaw_local=90.0, name=nm + " office cabinet")
    put(PH_A["WARDROBE"], b_u - _mU.degrees(0.45 / 267.6), 267.6, z_f, yaw_local=90.0, name=nm + " office lockers")
    llight(m, 15.0, 265.0, z_f + 3.4, 900, 8, temp=4800, name=nm + " office light")
    for th_d, sg, txt in ((v1_, 1.0, "LOUNGE"), (v2_, -1.0, "STATION OFFICE")):
        t_ = tang(th_d)
        x_, y_ = P(th_d, 262.5)
        plate_text(txt, x_ + t_[0] * sg * 0.06, y_ + t_[1] * sg * 0.06, z_f + 2.85, heading_of((t_[0] * sg, t_[1] * sg)),
                   scale=0.3, app=GLOW, name=nm + " hall room sign")
    lchand(m, 0.0, 249.0, PH_TOP, 0.55, nm + " hall", inten=2600, temp=3400)
    lchand(m, 0.0, 262.0, PH_TOP, 0.45, nm + " hall", inten=2000, temp=3400)
    for th_, sg in ((a_u, 1.0), (b_u, -1.0)):
        t_ = tang(th_)
        for v_ in (240.0, 252.0, 264.0):
            x_, y_ = P(th_, v_)
            p.light((x_ + t_[0] * sg * 0.6, y_ + t_[1] * sg * 0.6, z_f + 0.4), 500, 5.0, color=col, name=nm + " hall wall glow")
    # on the CW party wall: a vending machine, the palace's map board; on the CCW one: the city's metro map, a departure board
    ta, tb_ = tang(a_u), tang(b_u)
    look = VEND_LOOKS[(len(NC_REC) + 3) % len(VEND_LOOKS)]
    vw, vb, vf = body(look)
    vx, vy = P(a_u, 245.5)
    p.entity(VEND, (vx + ta[0] * (vb + 0.03), vy + ta[1] * (vb + 0.03), z_f), yaw=heading_of(ta), app=look, name=nm + " hall vending machine")
    cvx, cvy = vx + ta[0] * (vb + vf + 0.03) / 2.0, vy + ta[1] * (vb + vf + 0.03) / 2.0
    p.box((cvx, cvy, z_f + 1.0), (vb + vf + 0.03, vw, 2.0), yaw=_mU.degrees(_mU.atan2(ta[1], ta[0])), name=nm + " hall vending machine collision")
    mbx, mby = P(a_u, 252.0)
    board = {"x": round(mbx + ta[0] * 0.25, 3), "y": round(mby + ta[1] * 0.25, 3), "z": round(z_f, 3), "fx": round(ta[0], 6),
             "fy": round(ta[1], 6), "sector": sid, "where": "NCART hall (%s)" % S.name}
    mx_, my_ = P(b_u, 244.5)
    p._element(nm + " hall route map", {"Kind": 6, "Resource": NC_MAP, "Appearance": "default", "ResourceExtension": ".ent"},
               (mx_ - tb_[0] * 0.01, my_ - tb_[1] * 0.01, z_f + 1.35), yaw=_mU.degrees(_mU.atan2(tb_[1], tb_[0])) % 360.0)
    tx_, ty_ = P(b_u, 248.3)
    # r31: the hall has a station board too (r42: the line's departure board; each game rolls the times)
    hall_board = nc_board_at(LN["id"], S.name, tx_ - tb_[0] * 0.005, ty_ - tb_[1] * 0.005, z_f + NC_BOARD_Z, (-tb_[0], -tb_[1]),
                             nm + " hall")
    # the hall's front door (build13's doorway, a real door since r17): its record, a point in front of it outside
    hdoor = [d_ for d_ in R17_LAYOUT["doors"] if d_.get("name") == sid + " entrance"]
    assert len(hdoor) == 1, ("ncart: the hall's front door", sid, len(hdoor))
    ox_, oy_ = lxy(m, 0.0, R_PO - 1.2)
    return {"sector": sid, "door": hdoor[0]["id"], "map_board": board, "board": hall_board,
            "door_pos": [round(ox_, 3), round(oy_, 3), round(z_f, 3), round(heading_of(o_), 2)]}
