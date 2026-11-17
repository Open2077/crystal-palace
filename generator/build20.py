# build20 (kit r20; exec'd by build5.py after build18.py, before the shift -- design frame): THE OWNER'S r20 LIST.
#
# The owner (2026-11-15), for the Crystal Palace:
#   "w2 - signs not attached to walls"   the Galleria's GALLERIA letters stood half a metre in front of its wall. So did
#                                        every big sign on the rings' outer walls (r5 built them 0.5 m out), the kiosk
#                                        neons (0.27 m) and the hotel's room numbers (0.14 m). A. below: every letter
#                                        with a wall behind it is moved onto that wall (measured with a ray, each letter).
#   Resort & Spa: "showers changing room area, improved sauna with hot stones + steam, massage tables and oil bottles
#                 (keep them generic), more lockers, infinity pools, RESORT & SPA"            -> B.
#   Hotel rooms: "shower, storage container, more decoration (lighting, wall props, floor clutter)"   -> C. (build20_hotel)
#   "mini hologram"                                                                           -> D. (build20_hotel)
#   "MEDBAY / STAFF QUARTERS / CORE OF THE SHIP WITH WORKING STUFF"                           -> E. (build20_ringl)
#   "Lifts: a whole glass dome lobby like the cinema/penthouses"                              -> next (r21)
# Custom models: models/m_spa.py (the massage table, the sauna stove with its stones, the bucket, the two-tier bench,
# the duckboard, the wood panels). Deterministic: no random choices (the clutter uses fixed seeds).
import math as _m20
import random as _rnd20

R20_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions), "cuts": len(CUTS),
             "doors": len(R17_LAYOUT["doors"])}
R20_LOG = []
R20_LAYOUT = {"signs": {}, "spa": {}, "hotel": {}, "holograms": [], "ring_l": {}, "domes": []}


def _log20(*a):
    R20_LOG.append(" ".join(str(x) for x in a))


def polar20(x, y):
    return _m20.degrees(_m20.atan2(y - CY, x - CX)), _m20.hypot(x - CX, y - CY)


def pp20(path, th, r, z, yaw_local=0.0, lx=0.0, ly=0.0, scale=1.0, app="default", name=None, pitch=0.0):
    """A mesh at polar (th, r) like put(): yaw_local 0 = local +Y inwards (to the station core), 180 = outwards,
    90 = +Y clockwise, -90 = +Y counter-clockwise; lx along the CCW tangent, ly inwards."""
    return put({"path": path, "min": (0, 0, 0), "max": (0, 0, 0)}, th, r, z, yaw_local=yaw_local, lx=lx, ly=ly,
               scale=scale, app=app, name=name, pitch=pitch)


def ent20(resource, th, r, z, yaw_local=0.0, lx=0.0, ly=0.0, app="default", name=None):
    x, y = P(th, r)
    t, o = tang(th), outw(th)
    x, y = x + t[0] * lx - o[0] * ly, y + t[1] * lx - o[1] * ly
    return p.entity(resource, (x, y, z), yaw=th + 90.0 + yaw_local, app=app, name=name)


def box20(th, r, z0, z1, length, depth, name, lx=0.0, ly=0.0, yaw_local=0.0):
    """A collision box at polar (th, r) shifted like pp20: length along the tangent, depth along the radius."""
    x, y = P(th, r)
    t, o = tang(th), outw(th)
    x, y = x + t[0] * lx - o[0] * ly, y + t[1] * lx - o[1] * ly
    return p.box((x, y, (z0 + z1) / 2.0), (length, depth, z1 - z0), yaw=th + 90.0 + yaw_local, name=name)


def ids_named(table, name, pred=None):
    out = []
    for oid, o in table.items():
        if o.get("Name") == name and (pred is None or pred(o)):
            out.append(oid)
    return out


def at_polar(o, a0, a1, r0, r1, z0=-1e9, z1=1e9):
    x, y, z = obj_pos(o)
    th, r = polar20(x, y)
    return a0 <= th <= a1 and r0 <= r <= r1 and z0 <= z <= z1


# ---------------------------------------------------------------------------------------------- oriented-box rays
class _Obb20:
    __slots__ = ("c", "q", "qi", "h", "name", "cid")


def _obbs20():
    out = []
    for cid, c in p.collisions.items():
        rq = c["Transform"]["Rotation"]
        tq = (0.0, 0.0, 0.0, 1.0) if rq.get("IsIdentity") else (rq["X"], rq["Y"], rq["Z"], rq["W"])
        tp = obj_pos(c)
        for s in c["Shapes"]:
            if s.get("Kind", 0) != 0:
                continue
            sr = s["Rotation"]
            sq = (0.0, 0.0, 0.0, 1.0) if sr.get("IsIdentity") else (sr["X"], sr["Y"], sr["Z"], sr["W"])
            o = _qrot16(tq, (s["Position"]["X"], s["Position"]["Y"], s["Position"]["Z"]))
            b = _Obb20()
            b.c = (tp[0] + o[0], tp[1] + o[1], tp[2] + o[2])
            ax, ay, az, aw = tq
            bx, by, bz, bw = sq
            b.q = (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                   aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
            b.qi = (-b.q[0], -b.q[1], -b.q[2], b.q[3])
            he = s.get("HalfExtents") or s["Size"]
            b.h = (he["X"], he["Y"], he["Z"])
            b.name, b.cid = c["Name"], cid
            out.append(b)
    grid = {}
    for b in out:
        rad = _m20.sqrt(b.h[0] ** 2 + b.h[1] ** 2 + b.h[2] ** 2)
        for gx in range(int(_m20.floor((b.c[0] - rad) / 4.0)), int(_m20.floor((b.c[0] + rad) / 4.0)) + 1):
            for gy in range(int(_m20.floor((b.c[1] - rad) / 4.0)), int(_m20.floor((b.c[1] + rad) / 4.0)) + 1):
                grid.setdefault((gx, gy), []).append(b)
    return grid


def ray20(grid, o, d, maxd):
    """The nearest box face along o + t d, 0 <= t <= maxd: (t, box) or None."""
    cells = set()
    n = max(2, int(maxd / 2.0) + 2)
    for k in range(n + 1):
        t = maxd * k / n
        cells.add((int(_m20.floor((o[0] + d[0] * t) / 4.0)), int(_m20.floor((o[1] + d[1] * t) / 4.0))))
    best = None
    seen = set()
    for cc in cells:
        for b in grid.get(cc, ()):
            if id(b) in seen:
                continue
            seen.add(id(b))
            lo = _qrot16(b.qi, (o[0] - b.c[0], o[1] - b.c[1], o[2] - b.c[2]))
            ld = _qrot16(b.qi, d)
            t0, t1, ok = -1e9, 1e9, True
            for k in range(3):
                if abs(ld[k]) < 1e-12:
                    if abs(lo[k]) > b.h[k]:
                        ok = False
                        break
                else:
                    a_, b_ = (-b.h[k] - lo[k]) / ld[k], (b.h[k] - lo[k]) / ld[k]
                    if a_ > b_:
                        a_, b_ = b_, a_
                    t0, t1 = max(t0, a_), min(t1, b_)
                    if t0 > t1:
                        ok = False
                        break
            if ok and t1 >= 0.0 and t0 <= maxd:
                tt = max(t0, 0.0)
                if best is None or tt < best[0]:
                    best = (tt, b)
    return best


# =============================================================================================== B. the Resort & Spa
p.folder("CP Resort & Spa (r20)", "#4F8FE0")
SPA20 = R20_LAYOUT["spa"]
FB20 = B + "decoration\\furniture\\"
ONSEN_LOCKER = FB20 + "bathroom\\onsen_locker\\onsen_locker_a.mesh"          # 1.2 x 0.42 x 1.8, doors on local -Y
SHOWER_PANEL = FB20 + "bathroom\\neokitsh_shower\\neokitsch_shower_b.mesh"    # on a wall at local x 0, facing -X
RAIN20 = A["RAIN_SHOWER"]["path"]                                            # 1 x 1 plate hanging under its corner
TOWEL_BAR = FB20 + "bathroom\\towel_rack\\towel_rack_c.mesh"                  # 0.89 m bar, back on local y 0
TOWEL_HANG = B + "decoration\\textiles\\bathwear\\towel\\towel_a_hanging.mesh"
TOWEL_ROLLS = B + "decoration\\textiles\\bathwear\\towel\\towel_d_roll_pile.mesh"
TOWEL_FOLDED = B + "decoration\\textiles\\bathwear\\towel\\towel_b_folded_pile.mesh"
LOCKER_BENCH = B + "architecture\\japan_town\\scavengers\\gym\\gym_lockeroom_bench_long.mesh"   # 0.5 x 4 x 0.45
SCREEN_PANEL = FB20 + "living_room\\rich_asian_screen_01\\rich_asian_screen_01_a.mesh"         # x -0.865..0, 2.25 high
OILS = [B + "decoration\\apparel\\cosmetics\\grooming_product\\grooming_product_%s.mesh" % c for c in "acdefg"] + \
       [B + "decoration\\apparel\\cosmetics\\perfume_bottle\\perfume_bottle_%s.mesh" % c for c in "abc"]
CANDLES = [B + "decoration\\lighting\\candles\\candle\\candle_%s.mesh" % c for c in "abc"]
SIDE_TABLE = A["LOW_TABLE"]["path"]                                          # 1.43 x 1.43 x 0.45, centred
WARM20 = (1.0, 0.72, 0.45)

# ---- the trash cans r16 stood inside the saunas, where their stoves go: out onto the spa floor beside the sauna doors


def move_can20(cid, nx, ny):
    """Move a trash can and its collision box (found by position) to (nx, ny)."""
    x, y, _z = obj_pos(p.added[cid])
    for c in ids_named(p.collisions, "trash can collision"):
        cx, cy, _ = obj_pos(p.collisions[c])
        if abs(cx - x) < 0.05 and abs(cy - y) < 0.05:
            p.collisions[c]["Transform"]["Position"]["X"], p.collisions[c]["Transform"]["Position"]["Y"] = round(nx, 4), round(ny, 4)
            break
    else:
        raise AssertionError("no collision under the trash can at (%.2f, %.2f)" % (x, y))
    p.added[cid]["Transform"]["Position"]["X"], p.added[cid]["Transform"]["Position"]["Y"] = round(nx, 4), round(ny, 4)


_moved_cans = []
for _th0, _th1 in SAUNAS:
    _mid = (_th0 + _th1) / 2.0
    for _j, _cid in enumerate(ids_named(p.added, "trash can", lambda o: at_polar(o, _th0, _th1, 430.0, 437.0))):
        _side = -1 if _j % 2 == 0 else 1                     # beside the door (2.45 m wide), 1.2 m off its edge
        _nth = _mid + _side * _m20.degrees((1.25 + 1.2) / 429.0)
        move_can20(_cid, *P(_nth, 429.2))
        _moved_cans.append([round(_nth, 3), 429.2])
SPA20["trash cans out of the saunas"] = _moved_cans

# ---- 1. the saunas: a stove heaped with hot stones (steam over them), a two-tier bench, a bucket, wood inside
STOVE20, BENCH20, BUCKET20 = custom("cp_sauna_stove"), custom("cp_sauna_bench"), custom("cp_sauna_bucket")
DUCK20, PANEL20 = custom("cp_duckboard"), custom("cp_wood_panel")
SPA20["saunas"] = []
for _k, (_th0, _th1) in enumerate(SAUNAS):
    _mid = (_th0 + _th1) / 2.0
    _w = chord(433.5, _th1 - _th0)
    # r5's two benches go (the two-tier benches take their place along the back wall)
    for _cid in ids_named(p.added, "sauna bench", lambda o: at_polar(o, _th0, _th1, 430.0, 437.0)):
        p.delete(_cid)
    for _cid in ids_named(p.collisions, "sauna bench collision (r16)", lambda o: at_polar(o, _th0, _th1, 430.0, 437.0)):
        p.delete(_cid)
        SPA20["r16 bench collisions replaced"] = SPA20.get("r16 bench collisions replaced", 0) + 1
    # a duckboard floor over the whole room, wood on the back wall
    _nd = int(round((_w - 0.1) / 2.0))                     # duckboard tiles about 2 x 2 m (slats 22 cm)
    for _i in range(_nd):
        for _j in range(3):
            pp20(DUCK20["path"], _mid, 430.15 + (6.8 / 3.0) * (_j + 0.5), FU + 0.005, lx=-(_w - 0.1) / 2.0 + (_w - 0.1) * (_i + 0.5) / _nd,
                 scale=((_w - 0.1) / _nd, 6.8 / 3.0, 1.0), name="sauna duckboard")
    _np = max(1, int(round(_w / 2.0)))
    for _j in range(_np):
        _lx = -_w / 2.0 + _w * (_j + 0.5) / _np
        pp20(PANEL20["path"], _mid, R_OUT - 0.035, FU, yaw_local=0.0, lx=_lx, scale=(_w / _np + 0.01, 1.0, 3.0),
             name="sauna wood wall")
    # two two-tier benches along the back wall either side of the stove (3 m each), the stove in the middle
    for _lx in (-_w / 2.0 + 1.75, _w / 2.0 - 1.75):
        pp20(BENCH20["path"], _mid, R_OUT - 0.05, FU, yaw_local=0.0, lx=_lx, name="sauna bench")
        box20(_mid, R_OUT - 0.05 - 0.30, FU, FU + 0.90, 3.0, 0.60, "sauna bench collision", lx=_lx)       # the seat
        box20(_mid, R_OUT - 0.05 - 0.875, FU, FU + 0.45, 3.0, 0.55, "sauna bench collision", lx=_lx)      # the step
    pp20(STOVE20["path"], _mid, R_OUT - 0.75, FU, yaw_local=0.0, name="sauna stove")
    box20(_mid, R_OUT - 0.75, FU, FU + 1.0, 0.70, 0.70, "sauna stove collision")
    effect("cp_tub_steam", (P(_mid, R_OUT - 0.75)[0], P(_mid, R_OUT - 0.75)[1], FU + 1.05), name="sauna steam")
    pp20(BUCKET20["path"], _mid, R_OUT - 1.45, FU, lx=0.55, name="sauna bucket")
    light(_mid, R_OUT - 0.75, FU + 1.25, 900, 4.0, color=(1.0, 0.45, 0.12), name="sauna stove glow")
    SPA20["saunas"].append({"mid": round(_mid, 3), "width": round(_w, 2)})

# ---- 2. the changing rooms: x -100.3..-97.6, r 430..437, 3.6 m high, the doorway towards the spa
CR0, CR1, CR_R0, CR_H = -100.3, -97.6, 430.0, 3.6
CR_DOOR = (-99.95, -99.55, 2.6)                     # 3.0 m wide, clear of the palm at -98
_segs_cr = [(CR0 + (CR1 - CR0) * k / 4.0, CR0 + (CR1 - CR0) * (k + 1) / 4.0) for k in range(4)]
for _s0, _s1 in _segs_cr:
    _door = CR_DOOR if _s0 <= CR_DOOR[0] and CR_DOOR[1] <= _s1 else None
    if _door is None and not (_s1 <= CR_DOOR[0] or _s0 >= CR_DOOR[1]):
        _door = (max(_s0, CR_DOOR[0]), min(_s1, CR_DOOR[1]), CR_DOOR[2])
    arc_wall_door(_s0, _s1, CR_R0, FU, CR_H, ((-1, True), (1, False)), door=_door, name="changing room front wall")
for _th, _tw in ((CR0, 1), (CR1, -1)):
    radial_face(_th, CR_R0, R_OUT, FU, CR_H, _tw, collision=True, name="changing room end wall")
    radial_face(_th, CR_R0, R_OUT, FU, CR_H, -_tw, collision=False, name="changing room end wall")
_crm = (CR0 + CR1) / 2.0
_crw = chord(436.0, CR1 - CR0)
for _j in range(3):
    _lx = -_crw / 2.0 + _crw * (_j + 0.5) / 3.0
    put(A["VILLA_CEIL"], _crm, 433.5, FU + CR_H, lx=_lx, scale=(_crw / 3.0 / 6.0 + 0.01, 7.0 / 6.0, 1), anchor=(-3, -3, 0),
        name="changing room ceiling")
# the showers along the CW end wall (4 stalls between glass screens), the lockers along the back wall and the CCW end
_cr_lockers = 0
_shower_r = [431.4, 432.9, 434.4, 435.9]
for _k, _r in enumerate(_shower_r):
    pp20(SHOWER_PANEL, CR0, _r, FU + 0.3, yaw_local=180.0, lx=0.02, ly=0.30, name="changing room shower")   # on the end wall
    pp20(RAIN20, CR0, _r + 0.5, FU + 2.45, yaw_local=0.0, lx=1.05, name="changing room rain shower")
    light(CR0, _r, FU + 2.3, 300, 2.5, temp=4500, name="changing room shower light")
for _r in (430.7, 432.15, 433.65, 435.15, 436.65):          # the screens between the stalls, 1.3 m out from the end wall
    _a, _b = P(CR0, _r), P(CR0 + _m20.degrees(1.3 / _r), _r)
    _oi = outw(CR0)
    chord_wall(_a, _b, FU, [(GLASS, 2.2)], (-_oi[0], -_oi[1]), name="changing room shower screen", collision=True,
               coll_depth=0.05)
for _j in range(4):
    pp20(DUCK20["path"], CR0, 431.4 + 1.5 * _j, FU + 0.004, lx=0.65, scale=(1.3, 1.5, 1.0), name="changing room shower floor")
_lk_n = int((_crw - 3.2) // 1.22)
for _j in range(_lk_n):                                    # the back wall, from the showers to the CCW end
    _lx = -_crw / 2.0 + 2.2 + 1.22 * (_j + 0.5)
    pp20(ONSEN_LOCKER, _crm, R_OUT - 0.245, FU, yaw_local=180.0, lx=_lx, name="changing room locker")
    _cr_lockers += 1
box20(_crm, R_OUT - 0.22, FU, FU + 1.8, 1.22 * _lk_n, 0.44, "changing room lockers collision", lx=-_crw / 2.0 + 2.2 + 0.61 * _lk_n)
for _r in (431.0, 432.25, 433.5, 434.75):                  # the CCW end wall
    pp20(ONSEN_LOCKER, CR1, _r, FU, yaw_local=-90.0, lx=-0.245, name="changing room locker")
    _cr_lockers += 1
box20(CR1, 432.9, FU, FU + 1.8, 0.44, 5.0, "changing room lockers collision", lx=-0.22)
for _lx in (-1.0, 3.2):                                    # two benches down the middle, towels on them
    pp20(LOCKER_BENCH, _crm, 433.6, FU, yaw_local=90.0, lx=_lx, name="changing room bench")
    box20(_crm, 433.6, FU, FU + 0.45, 4.0, 0.5, "changing room bench collision", lx=_lx)
    pp20(TOWEL_FOLDED, _crm, 433.6, FU + 0.45, lx=_lx - 1.4, yaw_local=10.0, name="changing room towels")
    pp20(TOWEL_ROLLS, _crm, 433.6, FU + 0.45, lx=_lx + 1.5, yaw_local=-15.0, name="changing room towels")
for _lx in (-_crw / 2.0 + 3.0, _crw / 2.0 - 2.4):          # towel bars on the front wall, inside
    pp20(TOWEL_BAR, _crm, CR_R0 + 0.02, FU + 1.55, yaw_local=180.0, lx=_lx, name="changing room towel bar")
    pp20(TOWEL_HANG, _crm, CR_R0 + 0.08, FU + 1.56, yaw_local=180.0, lx=_lx - 0.2, name="changing room towel")
    pp20(TOWEL_HANG, _crm, CR_R0 + 0.08, FU + 1.56, yaw_local=180.0, lx=_lx + 0.22, app="Black", name="changing room towel")
for _lx in (-_crw / 4.0, _crw / 4.0):
    light(_crm, 433.5, FU + CR_H - 0.4, 800, 6.0, temp=3600, name="changing room light")
plate_polar("CHANGING ROOMS", (CR_DOOR[0] + CR_DOOR[1]) / 2.0, CR_R0 - 0.06, FU + 3.0, facing="in", scale=1.0, app=GLOW,
            name="changing room sign")
SPA20["changing room"] = {"a0": CR0, "a1": CR1, "r0": CR_R0, "r1": R_OUT, "height": CR_H, "door": list(CR_DOOR),
                          "showers": len(_shower_r), "lockers": _cr_lockers}

# ---- 3. massage: two treatment bays on the outer row (between the tub and sauna 2, between sauna 2 and tub 2),
# three tables each between folding screens, a side table with oils, towels and candles by each
MASSAGE20 = custom("cp_massage_table")
SPA20["massage"] = []
_rng20 = _rnd20.Random(2020)
for _b0, _b1 in ((-111.0, -108.75), (-107.25, -105.0)):
    _bm = (_b0 + _b1) / 2.0
    _bw = chord(434.0, _b1 - _b0)
    _pitch = _bw / 3.0
    for _j in range(3):
        _lx = -_bw / 2.0 + _pitch * (_j + 0.5)
        pp20(MASSAGE20["path"], _bm, 434.2, FU, yaw_local=180.0, lx=_lx, name="massage table")      # head to the wall
        box20(_bm, 434.2, FU, FU + 0.80, 0.76, 2.0, "massage table collision", lx=_lx)
        _st = _lx + 1.25                                                                       # its side table
        pp20(SIDE_TABLE, _bm, 435.6, FU, lx=_st, scale=(0.42, 0.42, 1.25), name="massage side table")
        box20(_bm, 435.6, FU, FU + 0.56, 0.62, 0.62, "massage side table collision", lx=_st)
        for _i in range(4):
            pp20(OILS[_rng20.randrange(len(OILS))], _bm, 435.6 + _rng20.uniform(-0.18, 0.18), FU + 0.565,
                 lx=_st + _rng20.uniform(-0.2, 0.2), yaw_local=_rng20.uniform(0, 360), name="massage oil")
        pp20(CANDLES[_j % len(CANDLES)], _bm, 435.45, FU + 0.565, lx=_st - 0.18, name="massage candle")
        pp20(TOWEL_ROLLS, _bm, 435.75, FU + 0.565, lx=_st + 0.1, name="massage towels")
        light(_bm, 434.5, FU + 2.6, 380, 3.5, color=WARM20, name="massage light")
    for _j in range(4):                                     # screens: between the tables and at both ends
        _lx = -_bw / 2.0 + _pitch * _j
        if _j in (0, 3):
            _lx += 0.35 if _j == 0 else -0.35
        for _i in range(3):                                 # three panels, a folding screen 2.6 m deep from the wall
            pp20(SCREEN_PANEL, _bm, R_OUT - 0.1 - 0.86 * _i, FU, yaw_local=90.0, lx=_lx, name="massage screen")
        box20(_bm, R_OUT - 1.4, FU, FU + 2.25, 0.08, 2.6, "massage screen collision", lx=_lx)
    plate_polar("MASSAGE", _bm, R_OUT - 0.06, FU + 3.3, facing="in", scale=1.3, app=GLOW, name="massage sign")
    SPA20["massage"].append({"a0": _b0, "a1": _b1, "tables": 3})

# ---- 4. more lockers: a row on the spa side of the entrance wall, between the glass and the doorway
_lk2 = 0
for _r in (413.6, 414.85, 416.1, 417.35, 418.6):
    pp20(ONSEN_LOCKER, -96.0, _r, FU, yaw_local=-90.0, lx=-0.245, name="spa locker")
    _lk2 += 1
box20(-96.0, 416.1, FU, FU + 1.8, 0.44, 6.25, "spa lockers collision", lx=-0.22)
SPA20["entrance lockers"] = _lk2


# ---- 5. infinity pools: the lap pool reaches the glass, both pools' water up to the brim, the glass runs on down
# into the water (no tiled side, no lip on the glass side): from the deck the water meets the window
def _patch20(th, r0, r1, s0, s1, z, name):
    ln, w = chord(r1, s1 - s0) + 0.04, r1 - r0
    oid = pp20(PATCH_MESH, th, (r0 + r1) / 2.0, z, scale=(round(ln / 10.0, 5), round((w + 0.2) / 10.0, 5), 1), app="swimming_pool",
               name=name)
    o = p.added[oid]
    o["Template"] = json.loads(json.dumps(PATCH_TEMPLATE))
    o["Replaces"] = []
    o["Occluder"] = {"Type": "None", "AutohideScale": 255}
    return oid


INF_WATER_Z = FU - 0.025
SPA20["infinity"] = []
# the lap pool's deck strip along the glass (r 411.85..413.5) becomes pool: its floor and floor collision go
_strip_ids = ids_named(p.added, "spa floor", lambda o: at_polar(o, LAP[0] - 0.05, LAP[1] + 0.05, 411.5, 412.3, FU - 0.01, FU + 0.01))
_strip_coll = ids_named(p.collisions, "spa floor collision", lambda o: at_polar(o, LAP[0], LAP[1], 412.3, 413.0))
assert len(_strip_coll) == 10, ("the lap pool's glass strip collision", len(_strip_coll))
for _oid in _strip_ids + _strip_coll:
    p.delete(_oid)
# the lap pool's tiled side and side collision at r 413.5 go; its water is rebuilt from the glass
for _oid in ids_named(p.added, "lap pool side", lambda o: at_polar(o, LAP[0] - 0.1, LAP[1] + 0.1, 413.0, 413.9)):
    p.delete(_oid)
for _oid in ids_named(p.collisions, "lap pool side collision", lambda o: at_polar(o, LAP[0], LAP[1], 413.0, 413.9)):
    p.delete(_oid)
for _oid in ids_named(p.added, "lap pool water"):
    p.delete(_oid)
_bot = FU - 1.4
for _s0, _s1 in segs(LAP[0], LAP[1]):
    _mid20 = (_s0 + _s1) / 2.0
    _patch20(_mid20, R_IN, LAP[3], _s0, _s1, INF_WATER_Z, "lap pool water")
    put(A["POOL_FLOOR"], _mid20, (R_IN + 413.5) / 2.0, _bot, scale=((chord(413.5, _s1 - _s0) + 0.04) / 3.0, (413.5 - R_IN) / 3.0, 1),
        anchor=(-1.5, 1.5, 0), name="lap pool floor")
    box_polar(_mid20, (R_IN + 413.5) / 2.0, _bot - 0.5, _bot, chord(413.5) + 0.2, 413.5 - R_IN, "lap pool bottom collision")
    box_polar(_mid20, R_IN - 0.15, _bot - 0.5, FU + 0.3, chord(R_IN) + 0.2, 0.3, "lap pool glass side collision")
for _th, _tw in ((LAP[0], 1), (LAP[1], -1)):               # the pool's ends across the new strip
    _t = tang(_th)
    pool_side(P(_th, R_IN), P(_th, 413.5), (_t[0] * _tw, _t[1] * _tw), _bot, 1.4, "lap pool")
    _x0, _y0 = P(_th, (R_IN + 413.5) / 2.0)
    p.box((_x0 - _t[0] * _tw * 0.15, _y0 - _t[1] * _tw * 0.15, _bot + 0.45), (413.5 - R_IN, 0.3, 1.9), yaw=_th,
          name="lap pool end collision")
SPA20["infinity"].append({"pool": "lap pool", "a0": LAP[0], "a1": LAP[1], "r0": R_IN, "r1": LAP[3], "water": round(INF_WATER_Z, 3)})
# the pool deck's infinity pool (U2): its tiled glass side goes, its water rises to the brim
for _oid in ids_named(p.added, "infinity pool side", lambda o: at_polar(o, INF[0] - 0.1, INF[1] + 0.1, 411.5, 412.4)):
    p.delete(_oid)
for _oid in ids_named(p.added, "infinity pool water"):
    p.added[_oid]["Transform"]["Position"]["Z"] = round(INF_WATER_Z, 4)
SPA20["infinity"].append({"pool": "infinity pool", "a0": INF[0], "a1": INF[1], "r0": INF[2], "r1": INF[3], "water": round(INF_WATER_Z, 3)})
# the glass runs on down into both pools, to their floors: from the deck the water meets the window
for _pool, (_a0, _a1, _d) in (("lap pool", (LAP[0], LAP[1], 1.4)), ("infinity pool", (INF[0], INF[1], 1.2))):
    for _s0, _s1 in segs(_a0, _a1):
        _o = outw((_s0 + _s1) / 2.0)
        chord_wall(P(_s0, R_IN), P(_s1, R_IN), FU - _d, [(GLASS, _d)], (_o[0], _o[1]), name=_pool + " glass edge",
                   collision=False)
    for _k, (_s0, _s1) in enumerate(segs(_a0, _a1)):        # a soft line of light along the waterline at the glass
        if _k % 2 == 0:
            light((_s0 + _s1) / 2.0, R_IN + 0.6, FU - 0.35, 500, 5.0, color=(0.35, 0.8, 1.0), name=_pool + " edge light")
# r16's two trash cans at the infinity pool's corners stood half in the water: a step out onto the deck
_cans_inf = 0
for _cid in ids_named(p.added, "trash can", lambda o: at_polar(o, INF[0] - 0.3, INF[1] + 0.3, INF[2], INF[3])):
    _x, _y, _z = obj_pos(p.added[_cid])
    _th, _r = polar20(_x, _y)
    _nth = INF[0] - 0.35 if _th < (INF[0] + INF[1]) / 2.0 else INF[1] + 0.35
    move_can20(_cid, *P(_nth, _r))
    _cans_inf += 1
SPA20["trash cans off the pool"] = _cans_inf

# ---- 6. RESORT & SPA: the lobby's sign reads RESORT & SPA (the Konpeki letters have no ampersand: Night City's
# Orbitron one, its height matched)
for _oid in [k for k, o in p.added.items() if (o.get("Name") or "").startswith("resort sign ")]:
    p.delete(_oid)
AMP20 = B + "decoration\\advertising\\signage\\city_deco_font\\city_deco_font_orbitron_mesh_ampersand.mesh"


def sign_amp20(text, th_center, r, z, scale, app=GLOW, amp_app="yellow", name="sign"):
    """sign_polar with '&' (Night City's Orbitron ampersand, as tall as the Konpeki capitals)."""
    amp_scale = 0.244 * scale / 0.35 * 1.15                 # the Orbitron glyph sits a little short of the capitals
    widths = {ch: (0.39 * amp_scale + 0.3 if ch == "&" else (0.16 * scale if ch == " " else 0.19 * scale + 0.3)) for ch in set(text)}
    total = sum(widths[ch] for ch in text)
    th = th_center + _m20.degrees(total / r) / 2.0
    for ch in text:
        step = widths[ch]
        mid = th - _m20.degrees(step / 2.0 / r)
        if ch == "&":
            pp20(AMP20, mid, r, z + 0.122 * scale, scale=amp_scale, app=amp_app, name=name + " &")
        elif ch != " ":
            put({"path": LETTER % ch.lower(), "min": (0, 0, 0), "max": (0, 0, 0)}, mid, r, z, scale=scale, app=app,
                name=name + " " + ch)
        th -= _m20.degrees(step / r)


sign_amp20("RESORT & SPA", -90.5, R_OUT - 0.5, FU + 9.0, 5, name="resort sign")
SPA20["sign"] = "RESORT & SPA"
_log20("spa: %d saunas with stoves, steam, two-tier benches; changing rooms %.1f..%.1f (%d showers, %d lockers); %d massage bays; "
       "%d lockers by the entrance; infinity edges on %s; RESORT & SPA" % (
           len(SPA20["saunas"]), CR0, CR1, len(_shower_r), _cr_lockers, len(SPA20["massage"]), _lk2,
           ", ".join(i["pool"] for i in SPA20["infinity"])))

exec(open("build20_hotel.py").read())       # C. the hotel rooms, D. the mini holograms
exec(open("build20_ringl.py").read())       # E. the Medbay, the crew quarters and the Palace Core
exec(open("build20_lifts.py").read())       # F. (2026-11-17) the lifts' landings fitted to their real doors

# =============================================================================================== A. signs onto their walls
# Last, so the signs r20 adds go too: every Konpeki letter, ampersand and kiosk neon that stands upright with a room's
# outer wall within 0.8 m behind it moves back onto that wall (0.006 m off it): the GALLERIA letters and every big
# sign r5..r6 built 0.5 m out from the rings' and wheel rooms' outer walls. The wall is found with a ray from the
# middle of the letter's back, against the project's collision boxes (an outer wall's box face is its face: chord_wall).
_G20 = _obbs20()
SIGN_SHAPES = (("konpeki_letters_", 0.0, 0.12), ("city_deco_font_orbitron_mesh_ampersand", -0.001, 0.0),
               ("neon_blue_moon.mesh", -0.003, 0.0))
SIGNS20 = {}
R20_OWN_SIGNS = ("changing room sign", "massage sign")
for _oid, _o in p.added.items():
    _pth = (_o.get("Mesh") or {}).get("Path", "")
    _shape = next((s for s in SIGN_SHAPES if s[0] in _pth), None)
    if _shape is None:
        continue
    _q = _o["Transform"]["Rotation"]
    _qq = (0.0, 0.0, 0.0, 1.0) if _q.get("IsIdentity") else (_q["X"], _q["Y"], _q["Z"], _q["W"])
    _zw = _qrot16(_qq, (0.0, 0.0, 1.0))
    if _zw[2] < 0.99:
        continue
    _s = _o["Transform"]["Scale"]["Y"]
    _yw = _qrot16(_qq, (0.0, 1.0, 0.0))
    _p0 = obj_pos(_o)
    _back = _qrot16(_qq, (0.0, _shape[1] * _s, _shape[2] * _o["Transform"]["Scale"]["Z"]))
    _org = (_p0[0] + _back[0] - _yw[0] * 0.001, _p0[1] + _back[1] - _yw[1] * 0.001, _p0[2] + _back[2])
    _hit = ray20(_G20, _org, (-_yw[0], -_yw[1], -_yw[2]), 0.8)
    _grp = " ".join((_o.get("Name") or "?").split(" ")[:-1])
    _rec = SIGNS20.setdefault(_grp, {"letters": 0, "moved": 0, "gap_before": [], "wall": None})
    _rec["letters"] += 1
    # only the walls built as one face on a line (the rooms' outer walls, r20's new rooms): their face is the box's face.
    # The monitoring office's labels stand on its screens, the room numbers and plates where r6..r18 put them.
    if _hit is None or not (_hit[1].name.endswith("outer wall collision") or _grp in R20_OWN_SIGNS):
        continue
    _gap = _hit[0]
    _rec["gap_before"].append(round(_gap, 3))
    _rec["wall"] = _hit[1].name
    if _gap > 0.012:
        _mv = _gap - 0.006
        _pos = _o["Transform"]["Position"]
        _pos["X"], _pos["Y"] = round(_pos["X"] - _yw[0] * _mv, 4), round(_pos["Y"] - _yw[1] * _mv, 4)
        _rec["moved"] += 1
for _grp, _rec in SIGNS20.items():
    if _rec["moved"]:
        R20_LAYOUT["signs"][_grp] = {"letters": _rec["letters"], "moved": _rec["moved"], "wall": _rec["wall"],
                                     "gap_before": [min(_rec["gap_before"]), max(_rec["gap_before"])]}
_moved20 = sum(r["moved"] for r in SIGNS20.values())
_log20("signs onto their walls: %d letters in %d signs moved back (the Galleria's: %s)" % (
    _moved20, len(R20_LAYOUT["signs"]), R20_LAYOUT["signs"].get("galleria sign")))

exec(open("build20_vents.py").read())       # G. (2026-11-17) the palace's ventilation: supply mains, grilles, diffusers

R20_END = {"meshes": len(p.added) - R20_START["meshes"], "elements": len(p.elements) - R20_START["elements"],
           "collisions": len(p.collisions) - R20_START["collisions"], "cuts": len(CUTS) - R20_START["cuts"],
           "doors": len(R17_LAYOUT["doors"]) - R20_START["doors"]}
R20_LAYOUT["added"] = R20_END
_log20("r20 adds %(meshes)d meshes, %(elements)d elements, %(collisions)d collisions, %(cuts)d cut box(es), %(doors)d doors" % R20_END)
for _l in R20_LOG:
    print("build20:", _l)
