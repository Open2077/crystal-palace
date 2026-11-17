# build16_decor (exec'd by build16.py; design frame): THE DECOR FROM THE OWNER'S LIST.
#   A. food and drink vendors: a refreshment bar (counters all round, a back-bar of cabinets with shelves stocked with
#      drinks, snacks and cans, stools, lamps, its name in lights) on every level that had none -- the Sky Port first
#   B. trash cans: beside the benches, at every lift landing, at every refreshment bar, along the promenades
#   C. air conditioning: a wall unit over the head of every bed (hotel rooms, penthouses, residences, staff rooms)
#   D. vents: Arasaka air grilles high on the long walls of the public halls
# (E. the nightclub, F. the staff area's clutter and G. the Galleria's art follow in build16_decor2.py.)
# Everything checks its spot first: nothing stands in a wall, a doorway, a walkway or another object. Deterministic.
import random as _rnd16

import walkable as _wkd16

p.folder("CP Decor (r16)", "#E0B05A")
DECOR16 = {}
_BOX_D16 = _wkd16.boxes_of(p.collisions.values())
_GRID_D16, _HUGE_D16 = {}, []
for _b in _BOX_D16:
    if (_b.hi[0] - _b.lo[0]) * (_b.hi[1] - _b.lo[1]) > 40000.0:
        _HUGE_D16.append(_b)
        continue
    for _gx in range(int(_m16.floor(_b.lo[0] / 4.0)), int(_m16.floor(_b.hi[0] / 4.0)) + 1):
        for _gy in range(int(_m16.floor(_b.lo[1] / 4.0)), int(_m16.floor(_b.hi[1] / 4.0)) + 1):
            _GRID_D16.setdefault((_gx, _gy), []).append(_b)


def _d16_add_box(cid):
    """Keep the grid current: a collision box this stage adds blocks the next placements too."""
    for b in _wkd16.boxes_of([p.collisions[cid]]):
        for gx in range(int(_m16.floor(b.lo[0] / 4.0)), int(_m16.floor(b.hi[0] / 4.0)) + 1):
            for gy in range(int(_m16.floor(b.lo[1] / 4.0)), int(_m16.floor(b.hi[1] / 4.0)) + 1):
                _GRID_D16.setdefault((gx, gy), []).append(b)
    return cid


def _solid_at(x, y, z):
    for b in _GRID_D16.get((int(_m16.floor(x / 4.0)), int(_m16.floor(y / 4.0))), ()):
        if b.contains((x, y, z)):
            return True
    return any(b.contains((x, y, z)) for b in _HUGE_D16)


def _floor_at(x, y, F):
    return _solid_at(x, y, F - 0.05) and not _solid_at(x, y, F + 0.3)


_PIVOTS16 = {}
for _o in p.added.values():
    _n = _o.get("Name") or ""
    if not _solid_name(_n):
        continue
    _q = obj_pos(_o)
    _PIVOTS16.setdefault((int(_m16.floor(_q[0] / 4.0)), int(_m16.floor(_q[1] / 4.0))), []).append((_q, _n))
for _e in p.elements.values():
    if _e["Properties"].get("Kind") == 6:
        _q = obj_pos(_e)
        _PIVOTS16.setdefault((int(_m16.floor(_q[0] / 4.0)), int(_m16.floor(_q[1] / 4.0))), []).append((_q, _e.get("Name") or ""))


def _pivot_near(x, y, F, rad):
    for gx in range(int(_m16.floor((x - rad) / 4.0)), int(_m16.floor((x + rad) / 4.0)) + 1):
        for gy in range(int(_m16.floor((y - rad) / 4.0)), int(_m16.floor((y + rad) / 4.0)) + 1):
            for (q, n) in _PIVOTS16.get((gx, gy), ()):
                if abs(q[2] - F) < 3.0 and (q[0] - x) ** 2 + (q[1] - y) ** 2 < rad * rad:
                    return n
    return None


def _note_pivot(x, y, z, name):
    _PIVOTS16.setdefault((int(_m16.floor(x / 4.0)), int(_m16.floor(y / 4.0))), []).append(((x, y, z), name))


def area_clear(cx, cy, yaw, hx, hy, F, step=0.5):
    """A rectangle (centre, yaw, half sizes) on the floor F: floor under all of it, nothing solid from 0.3 to 2.2 m up,
    no furniture standing in it. Returns (ok, why)."""
    c, s = _m16.cos(_m16.radians(yaw)), _m16.sin(_m16.radians(yaw))
    nx, ny = max(2, int(_m16.ceil(2 * hx / step)) + 1), max(2, int(_m16.ceil(2 * hy / step)) + 1)
    for i in range(nx):
        for j in range(ny):
            lx, ly = -hx + 2 * hx * i / (nx - 1), -hy + 2 * hy * j / (ny - 1)
            x, y = cx + lx * c - ly * s, cy + lx * s + ly * c
            if not _solid_at(x, y, F - 0.05):
                return False, "no floor at (%.1f, %.1f)" % (x, y)
            for z in (F + 0.3, F + 1.2, F + 2.2):
                if _solid_at(x, y, z):
                    return False, "solid at (%.1f, %.1f, +%.1f)" % (x, y, z - F)
    n = _pivot_near(cx, cy, F, max(hx, hy) + 0.3)
    if n:
        return False, "furniture: " + n
    return True, None


# =============================================================================================== A. refreshment bars
# island_bar (build6) gives the counters, the back-bar, stools, lamps and lights; its shelves get stocked here: drinks
# in the odd bays, snacks and cans in the even ones; snack packs and glasses on the counters; the name in lights over
# both long sides. Each bar is placed where the first clear spot is, searching out from a preferred spot.
SNACKS = [B + "decoration\\food\\packaged_food\\synthetic_snack\\synthetic_snack_%s.mesh" % c for c in "abcdefghijklmn"]
CANS = [B + "decoration\\food\\drinks\\soda_can\\soda_can_%s.mesh" % c for c in "bc"]
VENDORS = [   # id, sign, floor, preferred (th, r), search (th0, th1, r0, r1), why
    ("SP", "SKY PORT CAFE", DECK_Z, (180.0, 13.0), (165.0, 195.0, 11.5, 16.0), "the Sky Port: travellers' food and drink"),
    ("L1", "REFRESHMENTS", FL, (-90.0, 424.5), (-95.0, -85.0, 417.0, 431.0), "the arrivals hall on ring L"),
    ("U1", "REFRESHMENTS", FU, (-87.5, 421.0), (-95.0, -85.0, 416.0, 428.0), "the resort lobby on ring U"),
    ("U6", "REFRESHMENTS", FU, (92.5, 421.0), (85.0, 95.0, 416.0, 428.0), "the Grand Hotel lobby"),
    ("W2", "GALLERIA CAFE", D2_Z, (-90.0, 262.0), (-102.0, -78.0, 258.0, 286.0), "the Galleria"),
    ("W3", "GARDEN CAFE", D3_Z, (-90.0, 240.0), (-102.0, -78.0, 233.0, 260.0), "the Sky Garden"),
    ("PL", "REFRESHMENTS", D1_Z, (90.0, 236.0), (86.5, 93.5, 232.0, 268.0), "the Penthouse lobby (the cinema level)"),
]
VA, VB = 3.2, 1.5                 # the bar's half length and half width (counters included)
V_CLEAR = 1.4                     # free floor all round (stools 0.9 m out, then room to walk)
SIGN_BOARD_T = 0.07               # the board between the sign's two faces: thickness, bottom and top over the floor
SIGN_BOARD_Z0, SIGN_BOARD_Z1 = 3.70, 4.06
VENDOR16 = []


def _stock_vendor(name, seed):
    """Drinks, snacks and cans on the shelves of the bar `name`; snacks and glasses on its counters."""
    rnd = _rnd16.Random(seed)
    shelves = sorted((oid for oid, o in p.added.items() if o.get("Name") == name + " shelves"),
                     key=lambda oid: tuple(round(v, 2) for v in frame_of(oid)[0]))
    counters = sorted((oid for oid, o in p.added.items() if o.get("Name") == name + " counter"),
                      key=lambda oid: tuple(round(v, 2) for v in frame_of(oid)[0]))
    n = {"bottles": 0, "snacks": 0, "cans": 0, "glasses": 0}
    for u, oid in enumerate(shelves):
        fr = frame_of(oid)
        for i, bx in enumerate(BAY_X):
            levels = LEVELS_ODD if i % 2 == 0 else LEVELS_EVEN + (TUMBLER_LEVEL,)
            for lv in levels:
                if i % 2 == 0:            # drinks
                    picks = [BOTTLES[rnd.randrange(len(BOTTLES))] for _ in range(2)]
                    if picks[0][2] + picks[1][2] > 0.27:
                        picks = picks[:1]
                    xs = [bx] if len(picks) == 1 else [bx - 0.075, bx + 0.075]
                    for (path, looks, _w), x in zip(picks, xs):
                        small(path, at_local(fr, x, SHELF_Y, lv + 0.003), fr[1] + rnd.uniform(-20.0, 20.0),
                              looks[rnd.randrange(len(looks))], name + " bottle")
                        n["bottles"] += 1
                elif lv == TUMBLER_LEVEL or (u + i) % 2:    # cans in a row
                    for x in (bx - 0.1, bx, bx + 0.1):
                        small(CANS[rnd.randrange(len(CANS))], at_local(fr, x, SHELF_Y, lv + 0.003), fr[1] + rnd.uniform(0, 360),
                              "default", name + " can")
                        n["cans"] += 1
                else:                     # snack packs standing face out, the pivot at their top edge
                    for x in (bx - 0.085, bx + 0.085):
                        small(SNACKS[rnd.randrange(len(SNACKS))], at_local(fr, x, SHELF_Y + 0.02, lv + 0.153), fr[1] + 180.0,
                              "default", name + " snack")
                        n["snacks"] += 1
    for c_i, oid in enumerate(counters):
        fr = frame_of(oid)
        path, looks = GLASSES[rnd.randrange(len(GLASSES))]
        small(path, at_local(fr, 0.36, 0.5 + rnd.uniform(-0.1, 0.1), 1.1 + 0.002), rnd.uniform(0.0, 360.0),
              looks[rnd.randrange(len(looks))], name + " glass")
        n["glasses"] += 1
        for ly in (1.25, 1.45):
            small(SNACKS[rnd.randrange(len(SNACKS))], at_local(fr, 0.12, ly, 1.1 + 0.152), fr[1] + 90.0, "default",
                  name + " snack")
            n["snacks"] += 1
    return len(shelves), len(counters), n


for _vid, _sign, _F, (_pth, _pr), (_t0, _t1, _r0, _r1), _why in VENDORS:
    # candidates nearest the preferred spot first (0.5 deg x 0.5 m grid)
    _cands = []
    _th = _t0
    while _th <= _t1 + 1e-9:
        _rr = _r0
        while _rr <= _r1 + 1e-9:
            _d = _m16.hypot(_m16.radians(_th - _pth) * _pr, _rr - _pr)
            _cands.append((_d, round(_th, 3), round(_rr, 3)))
            _rr += 0.5
        _th += 0.5 if _pr > 100 else 2.0
    _cands.sort()
    _vpick16, _why_not = None, []
    for _d, _th, _rr in _cands:
        _x, _y = P(_th, _rr)
        _ok, _w = area_clear(_x, _y, _th + 90.0, VA + V_CLEAR, VB + V_CLEAR, _F)
        if _ok:
            _vpick16 = (_th, _rr)
            break
        if len(_why_not) < 3:
            _why_not.append("(%.1f, %.1f) %s" % (_th, _rr, _w))
    if not _vpick16:
        _log16("vendor %s: NO CLEAR SPOT in %s (%s)" % (_vid, _why, "; ".join(_why_not)))
        VENDOR16.append({"id": _vid, "placed": False, "why_not": _why_not})
        continue
    _vname = "%s refreshment bar" % _vid
    island_bar(_vpick16[0], _vpick16[1], _F, a=VA, b=VB, lamp="yellow", sign=False, light_col=(1.0, 0.75, 0.4), name=_vname)
    for _c in [k for k, c in p.collisions.items() if c.get("Name") == _vname + " collision"]:
        _d16_add_box(_c)
    for _side, _face in ((-1, "in"), (1, "out")):
        plate_polar(_sign, _vpick16[0], _vpick16[1] + 0.06 * _side, _F + 3.75, facing=_face, scale=1.1,
                    app="horus_club_letters_emissive", name=_vname + " sign")
    # a dark board between the two faces (r16f): the letters are lit 3D shapes, so without it each face showed the
    # other's letters mirrored through the gaps (seen in Studio on r16e's SKY PORT CAFE). The letters stand 0.06 m
    # either side of the bar's middle and 0.044 m deep; the board is 0.07 m thick, from just under them to just over.
    _bw = (len(_sign) - 1) * 0.24 * 1.1 + 0.5
    _bx, _by = P(_vpick16[0], _vpick16[1])
    p.mesh(PILASTER["path"], (_bx, _by, _F + SIGN_BOARD_Z0), yaw=_vpick16[0] + 90.0,
           scale=(_bw / 1.04, SIGN_BOARD_T / 2.004, (SIGN_BOARD_Z1 - SIGN_BOARD_Z0) / 4.001), name=_vname + " sign board")
    _ns, _nc, _stock = _stock_vendor(_vname, 1600 + len(VENDOR16))
    _vx, _vy = P(_vpick16[0], _vpick16[1])
    _note_pivot(_vx, _vy, _F, _vname)
    VENDOR16.append({"id": _vid, "placed": True, "th": _vpick16[0], "r": _vpick16[1], "z": _F, "sign": _sign, "where": _why,
                     "shelf_units": _ns, "counters": _nc, "stock": _stock})
    _log16("vendor %s at (%.1f deg, %.1f m) %s: %d shelf units, %d counters, %s" % (
        _vid, _vpick16[0], _vpick16[1], _why, _ns, _nc, _stock))
DECOR16["vendors"] = VENDOR16

# =============================================================================================== B. trash cans
BIN = {"path": B + "decoration\\garbage\\bins\\entropy_trashbin\\entropy_trashbin_a.mesh",
       "min": (-0.241, -0.179, 0.0), "max": (0.241, 0.164, 0.848)}
BIN_GAP = 6.0                      # no two bins closer than this
BINS16 = []


def _bin_spot_ok(x, y, F):
    if not _floor_at(x, y, F):
        return False
    for dx, dy in ((0, 0), (0.3, 0), (-0.3, 0), (0, 0.25), (0, -0.25)):
        for z in (F + 0.3, F + 0.8):
            if _solid_at(x + dx, y + dy, z):
                return False
    if _pivot_near(x, y, F, 0.6):
        return False
    return all((x - bx) ** 2 + (y - by) ** 2 >= BIN_GAP ** 2 or abs(bz - F) > 3.0 for bx, by, bz, _w in BINS16)


def place_bin(x, y, F, yaw, why):
    if not _bin_spot_ok(x, y, F):
        return False
    p.mesh(BIN["path"], (x, y, F), yaw=yaw, name="trash can")
    _d16_add_box(p.box((x, y, F + 0.43), (0.5, 0.36, 0.86), yaw=yaw, name="trash can collision"))
    _note_pivot(x, y, F, "trash can")
    BINS16.append((x, y, F, why))
    return True


# beside the benches (at one end, a step clear of it)
_benches = sorted(((obj_pos(o), obj_yaw(o), o.get("Name") or "") for o in p.added.values()
                   if ("bench" in (o.get("Name") or "").lower() or "bench" in o["Mesh"]["Path"].lower())
                   and "_bench" in o["Mesh"]["Path"] and not obj_tilted(o)), key=lambda t: (round(t[0][2], 1), round(t[0][0], 2), round(t[0][1], 2)))
for (_bx, _by, _bz), _byaw, _bn in _benches:
    _c, _s = _m16.cos(_m16.radians(_byaw)), _m16.sin(_m16.radians(_byaw))
    for _sg in (1.0, -1.0):
        _x, _y = _bx + _c * 1.55 * _sg, _by + _s * 1.55 * _sg
        if place_bin(_x, _y, _bz, _byaw, "bench: " + _bn):
            break
_n_bench = len(BINS16)
# at every lift landing: beside the portal, out of the way of the door -- r22: and of the call panels (r16..r21 stood
# one under the Grand Lift's or the North Lift's panel at 7 stops): outside a portal's columns, the panel's far side
# first, and never within 0.75 m (along the face) of a panel's window
_BIN_PANEL = 0.75
_bin_skips = []
for _F_ in LANDING_FACES:
    for _u, _w, _h, _zs in _F_["doors"]:
        _dxy = (_F_["fl"][0] + _F_["d"][0] * _u, _F_["fl"][1] + _F_["d"][1] * _u)
        for _z0 in _zs:
            _ent = [e_ for e_ in ENTRANCES if e_["lift"] == _F_["label"] and abs(e_["z"] - _z0) < 1e-6]
            if _ent:
                (_lo, _), (_, _hi) = _ent[0]["columns"]
                _far = 1.0 if _ent[0]["panel"] < 0.0 else -1.0
                _spots = [((_hi if _far > 0 else _lo) + _far * 0.55, 0.6), ((_hi if _far > 0 else _lo) + _far * 0.55, 0.95),
                          ((_lo if _far > 0 else _hi) - _far * 0.55, 0.6), ((_lo if _far > 0 else _hi) - _far * 0.55, 0.95)]
            else:
                _spots = [(2.65, 0.6), (-2.65, 0.6), (2.65, 0.95), (-2.65, 0.95), (4.4, 0.6), (-4.4, 0.6)]
            for _along, _out in _spots:
                if any(abs(_u + _along - _pu) < _BIN_PANEL + _pw / 2.0 for _pu, _pw, _ph, _pzs in _F_["panels"]):
                    _bin_skips.append((_F_["label"], round(_z0, 2), _along))
                    continue
                _x = _dxy[0] + _F_["d"][0] * _along + _F_["n"][0] * _out
                _y = _dxy[1] + _F_["d"][1] * _along + _F_["n"][1] * _out
                if place_bin(_x, _y, _z0, _yaw_of(_F_["n"]), "landing: %s %.1f" % (_F_["label"], _z0)):
                    break
DECOR16["bins_panel_skips"] = _bin_skips
_n_land = len(BINS16) - _n_bench
# at every refreshment bar: both ends, past the stools
for _v in VENDOR16:
    if not _v["placed"]:
        continue
    for _lx in (VA + 1.25, -(VA + 1.25)):
        _x, _y = local(_v["th"], _v["r"], _lx, 0.9)
        place_bin(_x, _y, _v["z"], _v["th"] + 90.0, "vendor " + _v["id"])
_n_vend = len(BINS16) - _n_bench - _n_land
# along the promenades of rings L and U: every 3 deg near the inner glass, in the public sectors
_PUBLIC_RING = [s for s in SECTORS if s.get("kind") == "ring" and not s.get("guard") and s["r0"] >= 400.0
                and s["id"] not in ("LX", "UX", "HE", "HW")]
for _s in sorted(_PUBLIC_RING, key=lambda s: (s["z0"], s["a0"])):
    _F = FL if _s["z0"] < 4100.0 else FU
    _th = _s["a0"] + 1.5
    while _th < _s["a1"] - 1.0:
        for _rr in (413.6, 414.4, 415.4):
            if place_bin(*P(_th, _rr), _F, _th + 90.0, "promenade " + _s["id"]):
                break
        _th += 3.0
_n_prom = len(BINS16) - _n_bench - _n_land - _n_vend
DECOR16["bins"] = {"benches": _n_bench, "landings": _n_land, "vendors": _n_vend, "promenades": _n_prom,
                   "all": [[round(x, 2), round(y, 2), round(z, 2), w] for x, y, z, w in BINS16]}
_log16("trash cans: %d (benches %d, lift landings %d, refreshment bars %d, promenades %d)" % (
    len(BINS16), _n_bench, _n_land, _n_vend, _n_prom))

# =============================================================================================== C. air conditioning
# A split unit (rich_airconditioner_a: 1.84 m wide, 0.55 high, 0.37 deep, its back at local x 0) on the wall over the
# head of every bed, 2.35 m up: the wall is found by walking from the bed's middle towards its head (the frame's +Y)
# until a collision box that stands from 1.5 to 2.9 m up is met (3 m at most).
AC_WALL = {"path": B + "decoration\\electronics\\appliances\\rich_airconditioner\\rich_airconditioner_a.mesh",
           "min": (-0.37, -0.922, 0.0), "max": (0.003, 0.922, 0.548)}
AC16 = {"beds": 0, "units": 0, "no_wall": 0}
_beds = sorted(((obj_pos(o), obj_yaw(o), o.get("Name") or "") for o in p.added.values()
                if o["Mesh"]["Path"] == A["BED_NK"]["path"] and not obj_tilted(o)),
               key=lambda t: (round(t[0][2], 1), round(t[0][0], 2), round(t[0][1], 2)))
for (_bx, _by, _bz), _byaw, _bn in _beds:
    AC16["beds"] += 1
    _hx, _hy = -_m16.sin(_m16.radians(_byaw)), _m16.cos(_m16.radians(_byaw))     # the head: the frame's +Y
    _hit = None
    _t = 0.6
    while _t <= 3.0:
        _x, _y = _bx + _hx * _t, _by + _hy * _t
        if _solid_at(_x, _y, _bz + 1.6) and _solid_at(_x, _y, _bz + 2.9):
            _hit = _t
            break
        _t += 0.05
    if _hit is None:
        AC16["no_wall"] += 1
        continue
    # back off to the wall's face (the first free point before the hit) and hang the unit there, facing the bed
    _t = _hit - 0.05
    _x, _y = _bx + _hx * _t, _by + _hy * _t
    p.mesh(AC_WALL["path"], (_x, _y, _bz + 2.35), yaw=_byaw + 90.0, name=_bn + " air conditioner")
    AC16["units"] += 1
DECOR16["ac"] = AC16
_log16("air conditioning: %d units over %d beds (%d beds with no wall found behind the head)" % (
    AC16["units"], AC16["beds"], AC16["no_wall"]))

# =============================================================================================== D. vents
# An Arasaka grille (vent_grating_a, 1 x 1 m, as 1.2 x 0.45 m) on every third module of the long walls of the public
# halls, 3 m up, on the wall's face; a module with anything else on it near there (a pilaster, a screen, a sign, art)
# is skipped.
VENT = {"path": B + "architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_vent_grating_a_l100.mesh",
        "min": (-1.0, -0.05, -0.002), "max": (0.0, 0.05, 0.999)}
VENT_W, VENT_H, VENT_Z = 1.2, 0.45, 3.0
VENT_WALLS = ("casino outer wall", "pool deck outer wall", "promenade wall", "food hall outer wall",
              "arms market outer wall", "arrivals outer wall", "resort lobby outer wall", "north hall outer wall",
              "hotel lobby outer wall", "club outer wall", "sky lounge outer wall", "spa outer wall",
              "galleria outer wall", "corridor wall", "snow realm outer wall", "terrarium outer wall")
_FLOORS16 = (FL, FU, D1_Z, D2_Z, D3_Z, DECK_Z)
_vent_mods = []
for _k, _o in p.added.items():
    if (_o.get("Name") or "") not in VENT_WALLS or _o["Mesh"]["Path"] != _AR["path"] or obj_tilted(_o):
        continue
    _pz, _sc = obj_pos(_o)[2], obj_scale(_o)
    if not any(abs(_pz - f) < 0.06 for f in _FLOORS16) or _AR_H * _sc[2] < VENT_Z + VENT_H + 0.2 or _AR_LX * _sc[0] < 2.5:
        continue
    _vent_mods.append(_o)
_ALLPIV16 = {}
for _k2, _o2 in p.added.items():
    _q2 = obj_pos(_o2)
    _ALLPIV16.setdefault((int(_m16.floor(_q2[0] / 4.0)), int(_m16.floor(_q2[1] / 4.0))), []).append((_q2, _k2))


def _wall_busy(wall, fx, fy, c, s, nx, ny, floor_z, z):
    """Anything on that stretch of wall? Objects of known size: their box against the grille's (0.15 m margin);
    others: a pivot within the grille's width + 2.6 m along the wall (a 4 m canvas is centred up to 2 m away)."""
    wid = wall["Id"]
    vx0, vx1 = fx + c * (-VENT_W / 2.0 - 0.15), fx + c * (VENT_W / 2.0 + 0.15)
    vy0, vy1 = fy + s * (-VENT_W / 2.0 - 0.15), fy + s * (VENT_W / 2.0 + 0.15)
    vb = ((min(vx0, vx1, vx0 + nx * 0.4, vx1 + nx * 0.4) - 0.05, min(vy0, vy1, vy0 + ny * 0.4, vy1 + ny * 0.4) - 0.05, z - 0.15),
          (max(vx0, vx1, vx0 + nx * 0.4, vx1 + nx * 0.4) + 0.05, max(vy0, vy1, vy0 + ny * 0.4, vy1 + ny * 0.4) + 0.05, z + VENT_H + 0.15))
    for gx in range(int(_m16.floor((fx - 6.0) / 4.0)), int(_m16.floor((fx + 6.0) / 4.0)) + 1):
        for gy in range(int(_m16.floor((fy - 6.0) / 4.0)), int(_m16.floor((fy + 6.0) / 4.0)) + 1):
            for q, k in _ALLPIV16.get((gx, gy), ()):
                if k == wid or k not in p.added:
                    continue
                o = p.added[k]
                n = o.get("Name") or ""
                path = o["Mesh"]["Path"]
                if n == wall.get("Name") and path == _AR["path"]:
                    continue                    # the wall itself, its other modules
                if path in ASSET_BOUNDS16 and not obj_tilted(o):
                    mn, mx = ASSET_BOUNDS16[path]
                    a, b = box_world_aabb(o, mn, mx, scale=obj_scale(o))
                    if a[0] <= vb[1][0] and b[0] >= vb[0][0] and a[1] <= vb[1][1] and b[1] >= vb[0][1] and a[2] <= vb[1][2] and b[2] >= vb[0][2]:
                        return True
                    continue
                if not (floor_z - 0.5 <= q[2] <= z + VENT_H + 1.0):
                    continue
                dx, dy = q[0] - fx, q[1] - fy
                along, out = dx * c + dy * s, dx * nx + dy * ny
                if abs(along) <= VENT_W / 2.0 + 2.6 and -0.3 <= out <= 1.0:
                    return True
    return False


_vent_mods.sort(key=lambda o: (o.get("Name"), round(obj_pos(o)[2], 1), round(obj_pos(o)[0], 2), round(obj_pos(o)[1], 2)))
VENT16 = {"modules": len(_vent_mods), "vents": 0, "skipped": 0}
for _i, _o in enumerate(_vent_mods):
    if _i % 3:
        continue
    _pos, _yaw, _sc = obj_pos(_o), obj_yaw(_o), obj_scale(_o)
    _c, _s = _m16.cos(_m16.radians(_yaw)), _m16.sin(_m16.radians(_yaw))
    _lxc = -_AR_LX * _sc[0] / 2.0                                   # the module's middle along the wall
    _nx, _ny = -_s, _c                                              # the face's normal (local +Y)
    _fx = _pos[0] + _lxc * _c - _AR_TH * _s                         # the face, at the middle
    _fy = _pos[1] + _lxc * _s + _AR_TH * _c
    _z = _pos[2] + VENT_Z
    # in front of it: room (no collision), and nothing else on that stretch of wall (any mesh whose pivot lies within
    # the grille's width + 0.6 m either side, up to 1 m out from the face, from the floor to 1 m over the grille)
    if _solid_at(_fx + _nx * 0.6, _fy + _ny * 0.6, _z + 0.2) or _wall_busy(_o, _fx, _fy, _c, _s, _nx, _ny, _pos[2], _z):
        VENT16["skipped"] += 1
        continue
    _vx = _fx + _nx * 0.055 + (VENT_W / 2.0) * _c                   # pivot: the grille's local x 0 end
    _vy = _fy + _ny * 0.055 + (VENT_W / 2.0) * _s
    p.mesh(VENT["path"], (_vx, _vy, _z), yaw=_yaw, scale=(VENT_W, 1.0, VENT_H), name=(_o.get("Name") or "wall") + " vent")
    VENT16["vents"] += 1
DECOR16["vents"] = VENT16
_log16("vents: %d grilles on %d hall-wall modules (%d skipped: something on the wall or in front)" % (
    VENT16["vents"], VENT16["modules"], VENT16["skipped"]))

exec(open("build16_decor2.py").read())
R16_LAYOUT["decor"] = DECOR16
p.folder("CP Fixes (r16)", "#FF5A5A")
