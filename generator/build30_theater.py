# build30_theater (r30; exec'd by build5.py after build29_maps.py, before the shift -- design frame): THE HOLO OPERA HOUSE.
#
# The owner (2026-11-28): "i need to build a area where a giant richard knight size hologram can walk/dance around
# comfortably that is like a theater area with giant rowes and levels and balconys for seating like you would see in the
# old days i want a stage where the hologram can dance on map a area that would fit perfectly for this in the palace and
# let me know" -- and "the hologram is 30m tall i think".
#
# WHERE (survey 2026-11-28, NCWE Studio rays against the station's own mesh): north of the core, over the Penthouse
# bridges, the station is hollow from r 78 to r 210 and z 3944 to 4030 (the cone under the Casino Ring above, the
# Penthouse ring's roofs at 3931 below and beyond r 213). Its stem has a bulge (r 73 at 3986..3992) and a waist: at
# 3948.5..3956.5 the stem is inside the lift column's cut (r < 33) -- an open slot right round it. The North Lift's new
# first stop is at 3950 (build6): the Opera bridge runs straight north from its door through that slot (1 m clear of
# the stem above and below) to the opera house, 60.6 m out.
# r30b (the owner, on seeing it, 2026-11-28): "the outside of the opera house needs to be hidden ... if any of the
# outside needs to show visually anywhere at the palace make sure the outside design blends in with the rest of the
# palace structure keep the interior tho it looks fine ... maybe move it closer to the elevator core" and "the entrance
# to the opera house isnt enclosed fix remember we are in space". So: 13 m closer (TG.V_C 125: the hull's body 5.7 m
# clear of the core's spool, the wing's roof 2.4 m under its flare -- rays 2026-11-28), the outside a sealed hull of the
# station's own kind, the bridge's glass tube sealed against it round the foyer's door.
#
# WHAT (generator/models/m_theater.py, every size in models/th_geom.py; the theater frame: origin the auditorium's centre
# on the foyer's floor, +y north):
#   - the foyer (marble, gilded pilasters, three chandeliers, two bars), two square stair
#     towers to every balcony tier
#   - the auditorium: a round hall (R 42) under a painted dome with a great chandelier; the stalls (5,011 seats) on a
#     shallow cone falling 4 m to the stage, four horseshoe balcony tiers (4,128 seats), eight boxes beside the stage
#     (88 seats) -- 9,227 seats
#   - the stage: 54 m wide and 40 m high behind a gilded proscenium, 34 m deep to a starfield cyclorama, the house curtain
#     drawn and tied back, a swagged valance: room for a 30 m hologram to walk and dance (its spot: the layout's
#     r30.theater.holo)
#   - outside (r30b): a hull of the station's kind -- light-grey plating with dark ribs, light-blue window bands (as the
#     rings'), a dark base band and a dark chamfered underside with a strip of light (as the core's spool); the foyer's
#     wing in front under the spool, the hall's and the stage's body behind; the foyer's door and windows through its
#     front, where the bridge's tube is sealed on
# A project of its own (crystal_palace_theater); the bridge, the lift's stop and the sectors are the world's.
# Deterministic: no random choices.
import copy as _cL30
import math as _m30
import sys as _sys30
import uuid as _uL30

_sys30.path.insert(0, os.path.join(os.path.dirname(os.path.abspath("build5.py")), "models"))
import th_geom as TG  # noqa: E402

R30_LAYOUT = {}
R30_LOG = []


def _log30(msg):
    R30_LOG.append(msg)
    print("build30: " + msg)


assert abs(TG.Z_REF - TH_Z) < 1e-9, (TG.Z_REF, TH_Z)
_NLE30 = next(e_ for e_ in p.d["Changes"]["Elevators"].values() if e_["Name"] == "North Lift")
_NL30 = lift_info(_NLE30)
_DP30 = door_point(_NL30)                       # the North Lift's door on its shaft's front (design x, y)
X_TH = _DP30[0]
Y_TH = CY + TG.V_C
Z_TH = TG.Z_REF
assert abs(X_TH - (-15003.84)) < 0.05, X_TH
assert abs(_NL30["stops"][0] - TH_Z) < 1e-6 and len(_NL30["stops"]) == 6, _NL30["stops"]


def TP(x, y, z=0.0):
    """Theater frame -> design frame."""
    return (X_TH + x, Y_TH + y, Z_TH + z)


def _ramp30(prj, a, b, width, thick, name):
    """A collision slab whose top runs straight from a to b (3D points on the walking surface), width across."""
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    h = _m30.hypot(dx, dy)
    L = _m30.sqrt(h * h + dz * dz)
    yaw = _m30.degrees(_m30.atan2(-dx, dy))
    pitch = _m30.degrees(_m30.atan2(dz, h))
    sy, cy_ = _m30.sin(_m30.radians(yaw)), _m30.cos(_m30.radians(yaw))
    sp, cp = _m30.sin(_m30.radians(pitch)), _m30.cos(_m30.radians(pitch))
    n = (sp * sy, -sp * cy_, cp)                # the slab's up after the turn
    c = ((a[0] + b[0]) / 2.0 - n[0] * thick / 2.0, (a[1] + b[1]) / 2.0 - n[1] * thick / 2.0, (a[2] + b[2]) / 2.0 - n[2] * thick / 2.0)
    oid = prj.box(c, (width, L, thick), name=name)
    prj.collisions[oid]["Transform"] = transform(c, yaw, pitch)
    return oid


# =============================================================================================== 1. the lift's new path
# The North Lift now starts at the opera's stop, 105 m under its old first stop (the Food Hall's walkway, 4055): its
# cabin runs through the shaft's foot (the shaft stood on the plinth from 3912.9 already). Nothing may stand in its new
# way: what the walkway's start put into the cabin's footprint at 4055 (its floor tiles and box reached back to
# YB_DOOR, inside the cabin, where the cabin used to rest) is cut back to the cabin's front.
_CAB30 = [lw(_NL30, _NL30["minx"], _NL30["miny"]), lw(_NL30, _NL30["maxx"], _NL30["maxy"])]
CAB30 = (min(q_[0] for q_ in _CAB30), max(q_[0] for q_ in _CAB30), min(q_[1] for q_ in _CAB30), max(q_[1] for q_ in _CAB30))
_Z0P30, _Z1P30 = TH_Z - 0.6, SL_Z - 0.01


def _in_path30(mn, mx):
    return (mx[0] > CAB30[0] + 0.03 and mn[0] < CAB30[1] - 0.03 and mx[1] > CAB30[2] + 0.03 and mn[1] < CAB30[3] - 0.03
            and mx[2] > _Z0P30 and mn[2] < _Z1P30)


_cut30 = {"boxes": [], "tiles": []}
for _k, _c in list(p.collisions.items()):
    for _mn, _mx in coll_aabb(_c):
        if _in_path30(_mn, _mx):
            _cut30["boxes"].append(_c["Name"])
            # a walkway's floor box reaching into the cabin from the north: start it at the cabin's front
            assert _mn[1] < CAB30[3] < _mx[1] and _mx[2] <= SL_Z + 0.01, ("in the North Lift's new path", _c["Name"], _mn, _mx)
            _y0n = CAB30[3] + 0.05
            _cpos = obj_pos(_c)
            _hy = _c["Shapes"][0]["HalfExtents"]["Y"]
            _ny0, _ny1 = _y0n, _cpos[1] + _hy
            for _sh in _c["Shapes"]:
                _sh["HalfExtents"]["Y"] = round((_ny1 - _ny0) / 2.0, 4)
                _sh["Size"]["Y"] = _sh["HalfExtents"]["Y"]
            _c["Transform"]["Position"]["Y"] = round((_ny0 + _ny1) / 2.0, 4)
            break
for _k, _o in list(p.added.items()):
    _pth = (_o.get("Mesh") or {}).get("Path")
    if _pth not in ASSET_BOUNDS16:
        continue
    _mn, _mx = box_world_aabb(_o, *ASSET_BOUNDS16[_pth], scale=obj_scale(_o))
    if _in_path30(_mn, _mx):
        _cut30["tiles"].append(_o.get("Name"))
        _nm = _o.get("Name") or ""
        assert _nm.endswith(" floor") or "walkway light" in _nm or "underside" in _nm, ("a mesh in the North Lift's new path", _nm, _mn, _mx)
        if "walkway light" in _nm:
            p.delete(_k)
            continue
        # a floor tile: rebuilt from the cabin's front to its far edge (same look)
        _app = _o["Mesh"].get("Appearance") or "default"
        _x0t, _x1t, _y1t = _mn[0], _mx[0], _mx[1]
        _y0t = CAB30[3] + 0.05
        _zt = obj_pos(_o)[2]
        p.delete(_k)
        xy_put(A["AR_FLOOR"], (_x0t + _x1t) / 2.0, (_y0t + _y1t) / 2.0, _zt, scale=((_x1t - _x0t) / 6.0, (_y1t - _y0t) / 6.0, 1),
               app=_app, anchor=(-3, -3, 0.003), pitch=180.0 if "underside" in _nm else 0.0, name=_nm)
_log30("the North Lift from %.1f: its cabin's new path (x %.2f..%.2f y %.2f..%.2f z %.1f..%.1f): %d boxes cut back (%s), "
       "%d tiles rebuilt (%s)" % (TH_Z, CAB30[0], CAB30[1], CAB30[2], CAB30[3], _Z0P30, _Z1P30, len(_cut30["boxes"]),
                                  sorted(set(_cut30["boxes"])), len(_cut30["tiles"]), sorted(set(_cut30["tiles"]))))
# again: nothing left in the path
_left30 = [c_["Name"] for c_ in p.collisions.values() for mn_, mx_ in coll_aabb(c_) if _in_path30(mn_, mx_)]
_left30 += [o_.get("Name") for o_ in p.added.values() if (o_.get("Mesh") or {}).get("Path") in ASSET_BOUNDS16 and
            _in_path30(*box_world_aabb(o_, *ASSET_BOUNDS16[o_["Mesh"]["Path"]], scale=obj_scale(o_)))]
assert not _left30, ("still in the North Lift's new path", _left30)

# =============================================================================================== 2. the Opera bridge
# built by build30_bridge.py (after build14: the landings' checks and dressing after it see its floor and glass)
assert R30B_LAYOUT["x"][0] == round(BR30_X0, 3) and R30B_LAYOUT["y"][1] == round(BR30_Y1, 3), (R30B_LAYOUT, BR30_X0, BR30_Y1)
R30_LAYOUT["bridge"] = R30B_LAYOUT

# =============================================================================================== 3. the opera house
_th_path = os.path.join(os.path.dirname(os.path.abspath(dst)), os.path.splitext(os.path.basename(dst))[0] + "_theater.ncwe")
_skel30 = {"SchemaVersion": 1, "Id": "30a7e5c2-41d9-4f6b-8c3e-7b2d9a1f0e30", "Name": "Crystal Palace - Holo Opera House",
           "ArchiveProfile": p.d.get("ArchiveProfile", "vanilla-content-v1"), "Sources": {},
           "Changes": {"Modified": {}, "Added": {}, "Roads": {}, "Elements": {}, "Collisions": {},
                       "Outliner": {"Folders": {}, "Entries": {}}, "Traffic": {}, "CrowdProfiles": {}, "Elevators": {},
                       "Terrain": {}, "Materials": {}, "Notes": {}, "NavZones": {}, "NavTiles": {}}}
with open(_th_path, "w") as _f30:
    _j29.dump(_skel30, _f30)
THEATER_P = Project(_th_path)
_MAIN30 = p
p = THEATER_P
R30_LAYOUT["file"] = os.path.basename(_th_path)
TH_STREAM = 170.0                                # the inside's models stream in within this of the hall's middle
TH_MODELS = ("cp_th_exterior", "cp_th_foyer", "cp_th_hall", "cp_th_tiers", "cp_th_proscenium", "cp_th_curtains", "cp_th_stage",
             "cp_th_seats_stalls_a", "cp_th_seats_stalls_b", "cp_th_seats_tiers_a", "cp_th_seats_tiers_b")
p.folder("CP Opera house (r30)", "#B8860B")
_O30 = TP(0.0, 0.0, 0.0)
for _key in TH_MODELS:
    _oid = p.mesh(custom29(_key), _O30, name="opera " + _key[6:].replace("_", " "))
    if _key != "cp_th_exterior":
        p.added[_oid]["StreamingDistance"] = TH_STREAM

# ---- the great chandelier under the oculus, three in the foyer, one down each stair tower's well
CHAND_AB = "ep1\\environment\\architecture\\pacifica\\combat_zone\\boulevard_av\\combat_tower\\int_combat_tower_chandelier_ab.mesh"
CHAND_AA = "ep1\\environment\\architecture\\pacifica\\combat_zone\\boulevard_av\\combat_tower\\int_combat_tower_chandelier_aa.mesh"
_ch30 = p.mesh(CHAND_AB, TP(0.0, 0.0, 48.0), scale=1.4, name="opera great chandelier")
p.added[_ch30]["StreamingDistance"] = TH_STREAM
for _xc in (-16.0, 0.0, 16.0):
    _c = p.mesh(CHAND_AB, TP(_xc, -54.0, TG.FOYER_TOP), scale=0.85, name="opera foyer chandelier")
    p.added[_c]["StreamingDistance"] = TH_STREAM
# r36: the towers are the lifts' lobbies: a small chandelier in each lobby over its middle, west of the lift's doors
_LOB30 = [0.0] + list(TG.TIER_L)
for _sx in (1.0, -1.0):
    for _k, _zl in enumerate(_LOB30):
        _zc = (TG.TIER_L[_k] - TG.TW_LOBBY_T) if _k < len(TG.TIER_L) else TG.TW_TOP
        _c = p.mesh(CHAND_AA, TP(_sx * 35.6, -37.5, _zc), scale=0.55, name="opera lift lobby chandelier")
        p.added[_c]["StreamingDistance"] = TH_STREAM

# ---- the foyer's bars (one at each end: counters facing the foyer, a back-bar of cabinets and shelves on the end wall,
# stools, lamps) and lounges of velvet sofas round low tables
for _sx in (1.0, -1.0):
    _xb = _sx * 39.6
    bar_line(TP(_xb, -60.0)[:2], TP(_xb, -50.0)[:2], Z_TH, (-_sx, 0.0), name="opera foyer bar counter")
    for _k in range(5):
        _yb = -59.0 + 2.0 * _k
        p.mesh(CAB_BOTTOM["path"], TP(_sx * 43.0, _yb, 0.0), yaw=90.0 * _sx, name="opera foyer bar back-bar")
        p.mesh(CAB_TOP["path"], TP(_sx * 43.0, _yb, 1.0), yaw=90.0 * _sx, name="opera foyer bar shelves")
        p.mesh(BAR_STOOL["path"], TP(_sx * 38.4, _yb + 0.4, 0.0), yaw=(_k * 41) % 360, app="metal", name="opera foyer bar stool")
        p.mesh(BAR_STOOL["path"], TP(_sx * 38.4, _yb + 1.4, 0.0), yaw=(_k * 53) % 360, app="metal", name="opera foyer bar stool")
    for _yl in (-58.0, -52.0):
        p.mesh(BAR_LAMP["path"], TP(_sx * 40.0, _yl, 3.4), yaw=90.0, name="opera foyer bar lamp")
    p.box(TP(_sx * 40.0, -55.0, 0.55), (1.4, 10.4, 1.1), name="opera foyer bar collision")
    p.box(TP(_sx * 42.9, -55.0, 1.2), (1.4, 10.4, 2.4), name="opera foyer back-bar collision")
    for _yl, _xl in ((-60.0, 27.0), (-48.0, 27.0)):
        for _d, _ry in ((2.3, 180.0), (-2.3, 0.0)):
            p.mesh(A["SOFA_NK"]["path"], TP(_sx * _xl, _yl + _d, 0.0), yaw=_ry, name="opera foyer lounge sofa")
        p.mesh(A["LOW_TABLE"]["path"], TP(_sx * _xl, _yl, 0.0), name="opera foyer lounge table")
        p.box(TP(_sx * _xl, _yl, 0.4), (3.2, 6.2, 0.8), name="opera foyer lounge collision")
_log30("the foyer: three chandeliers, two bars (5 back-bar cabinets, 10 stools each), four lounges")

# ---- lights. The hall: the great chandelier's glow, eight under the cove washing the ceiling, the tiers' corridors,
# the boxes; the stage: a warm wash from the fly bars, six spots from the hall's ceiling on the hologram's place, the
# footlights; the foyer, the towers, the passages; outside (r30b): floods up the hull
p.folder("CP Opera lights (r30)", "#FFD27F")
_L30 = {"hall": 0, "stage": 0, "foyer": 0, "towers": 0, "outside": 0}
p.light(TP(0.0, 0.0, 38.5), 9000, 55, temp=2700, name="opera great chandelier light")
_L30["hall"] += 1
for _k in range(8):
    _a = _m30.radians(22.5 + 45.0 * _k)
    _x, _y = 37.5 * _m30.cos(_a), 37.5 * _m30.sin(_a)
    if _y > TG.Y_P - 2.0:
        continue
    p.light(TP(_x, _y, TG.WALL_TOP - 0.6), 2600, 26, temp=2900, name="opera cove light")
    _L30["hall"] += 1
for _t, _Lz in enumerate(TG.TIER_L):
    for _k in range(9):
        _a = _m30.radians(TG.TIER_A0 + (TG.TIER_A1 - TG.TIER_A0) * (_k + 0.5) / 9.0)
        p.light(TP(40.4 * _m30.cos(_a), 40.4 * _m30.sin(_a), _Lz + 3.2), 700, 9, temp=2700, name="opera tier corridor light")
        _L30["hall"] += 1
    for _sx in (1.0, -1.0):
        p.light(TP(_sx * 31.0, 23.5, _Lz + 2.6), 500, 6, temp=2600, name="opera box light")
        _L30["hall"] += 1
for _x, _y in ((-20.0, -20.0), (20.0, -20.0), (0.0, -30.0), (-28.0, 2.0), (28.0, 2.0)):
    p.light(TP(_x, _y, 3.0), 900, 14, temp=2800, name="opera stalls light")
    _L30["hall"] += 1
# the stage: spots from the ceiling's front ring onto the hologram's middle (15 m up), a warm wash, the footlights
_hx, _hy, _hz = TG.HOLO[0], TG.HOLO[1], TG.Z_STAGE + 15.0
for _x, _y in ((-18.0, 10.0), (18.0, 10.0), (-8.0, 14.0), (8.0, 14.0), (-28.0, -4.0), (28.0, -4.0)):
    _z = TG.ceil_z(_m30.hypot(_x, _y)) - 0.8
    _dx, _dy, _dz = _hx - _x, _hy - _y, _hz - _z
    p.light(TP(_x, _y, _z), 26000, 75, temp=4200, spot=True, yaw=_m30.degrees(_m30.atan2(-_dx, _dy)),
            pitch=_m30.degrees(_m30.atan2(_dz, _m30.hypot(_dx, _dy))), inner=10, outer=20, name="opera stage spot")
    _L30["stage"] += 1
for _x in (-24.0, -12.0, 0.0, 12.0, 24.0):
    for _y in (34.0, 48.0):
        p.light(TP(_x, _y, 40.0), 2200, 24, temp=3000, name="opera stage wash")
        _L30["stage"] += 1
for _x in (-20.0, -10.0, 0.0, 10.0, 20.0):
    p.light(TP(_x, TG.apron_y(_x) + 0.6, TG.Z_STAGE + 0.4), 450, 6, temp=2900, name="opera footlight")
    _L30["stage"] += 1
p.light(TP(0.0, TG.CYC_Y - 3.0, 2.0), 1800, 22, color=(0.45, 0.5, 1.0), name="opera cyclorama glow")
_L30["stage"] += 1
# the foyer and the towers
for _xc in (-16.0, 0.0, 16.0):
    p.light(TP(_xc, -54.0, 12.0), 2400, 18, temp=2700, name="opera foyer chandelier light")
    _L30["foyer"] += 1
for _sx in (1.0, -1.0):
    p.light(TP(_sx * 40.0, -55.0, 3.6), 700, 8, temp=2600, name="opera foyer bar light")
    p.light(TP(_sx * 27.0, -54.0, 4.0), 600, 9, temp=2700, name="opera foyer lounge light")
    _L30["foyer"] += 2
    for _zl in _LOB30:                       # r36: a light in each of the lifts' lobbies
        p.light(TP(_sx * 35.6, -37.5, _zl + 4.2), 900, 10, temp=2700, name="opera lift lobby light")
        _L30["towers"] += 1
# outside (r30b): soft floods up the hull's sides and back from below its base band (the window bands glow by themselves)
for _sx in (1.0, -1.0):
    for _yy in (-54.0, -20.0, 15.0, 45.0):
        p.light(TP(_sx * (TG.HULL_HW + 6.0), _yy, -9.0), 7000, 38, temp=5600, spot=True, yaw=90.0 * _sx, pitch=62.0, inner=25,
                outer=50, name="opera hull flood")
        _L30["outside"] += 1
for _xx in (-24.0, 24.0):
    p.light(TP(_xx, TG.HULL_Y1 + 6.0, -9.0), 7000, 38, temp=5600, spot=True, yaw=0.0, pitch=62.0, inner=25, outer=50,
            name="opera hull flood")
    _L30["outside"] += 1
_log30("lights: %s" % _L30)

# ---- the name on the hull's front over the bridge's tube, facing the core (r30b)
plate_text("HOLO OPERA HOUSE", X_TH, Y_TH + TG.HULL_Y0 - 0.02, Z_TH + 8.4, 180.0, scale=4.0,
           app="horus_club_letters_emissive", name="opera sign")

# =============================================================================================== 4. collision
# Walk everywhere the models let you walk, nowhere else: floors under every floor, stepped rows, stair steps one box
# each (the game climbs 0.21 m), walls round every room, parapets and balustrades 1.35 m high, the stalls' cone as
# pitched slabs (it is straight along every line from RC). Seats have none (walk along the rows).
p.folder("CP Opera collision (r30)", "#7F7F7F")
_C30 = {}


def _cb(name, *a, **kw):
    _C30[name] = _C30.get(name, 0) + 1
    return p.box(*a, name="opera " + name + " collision", **kw)


def _cbmm(name, mn, mx, yaw=0.0):
    c = ((mn[0] + mx[0]) / 2.0, (mn[1] + mx[1]) / 2.0, (mn[2] + mx[2]) / 2.0)
    return _cb(name, TP(*c), (abs(mx[0] - mn[0]), abs(mx[1] - mn[1]), abs(mx[2] - mn[2])), yaw=yaw)


def _ring30(name, r0, r1, a0, a1, z0, z1, step=6.0, gaps=()):
    """Boxes along a ring r0..r1 from a0 to a1 degrees (chords every `step`, a little long so they meet), z0..z1;
    gaps: [(a, b)] left open."""
    cuts = sorted([a0, a1] + [v for g in gaps for v in g])
    spans = []
    s = a0
    for g0, g1 in sorted(gaps):
        if g0 > s:
            spans.append((s, g0))
        s = max(s, g1)
    if a1 > s:
        spans.append((s, a1))
    for (sa, sb) in spans:
        n = max(1, int(_m30.ceil((sb - sa) / step - 1e-9)))
        for k in range(n):
            ta, tb = sa + (sb - sa) * k / n, sa + (sb - sa) * (k + 1) / n
            tm = _m30.radians((ta + tb) / 2.0)
            half = _m30.radians((tb - ta) / 2.0)
            chord = 2.0 * r1 * _m30.sin(half) + 0.06
            rm = (r0 * _m30.cos(half) + r1) / 2.0
            depth = r1 - r0 * _m30.cos(half)
            _cb(name, TP(rm * _m30.cos(tm), rm * _m30.sin(tm), (z0 + z1) / 2.0), (chord, depth, z1 - z0),
                yaw=_m30.degrees(tm) + 90.0)


# ---- the foyer (r30b: no porch -- the bridge's tube is sealed against the hull; its floor runs on through the door)
_cbmm("foyer floor", (-TG.FOYER_X, TG.HULL_Y0, -1.0), (TG.FOYER_X, TG.Y_F1, 0.0))
# its front wall (the hull's: the bridge's door in its middle), its ends, its back wall (doors into the stalls and the
# towers); the front wall's box is the wall itself, behind its face (r30b: it stood 0.4 m into the room)
for (x0, x1) in ((-TG.FOYER_X, -TG.DOOR_MAIN_HW), (TG.DOOR_MAIN_HW, TG.FOYER_X)):
    _cbmm("foyer front wall", (x0, TG.HULL_Y0, 0.0), (x1, TG.Y_F0, TG.FOYER_TOP))
_cbmm("foyer front wall", (-TG.DOOR_MAIN_HW, TG.HULL_Y0, TG.DOOR_MAIN_H), (TG.DOOR_MAIN_HW, TG.Y_F0, TG.FOYER_TOP))
for _sx in (1.0, -1.0):
    _cbmm("foyer end wall", (_sx * (TG.FOYER_X - 0.4) if _sx > 0 else -TG.FOYER_X, TG.Y_F0, 0.0),
          (TG.FOYER_X if _sx > 0 else -(TG.FOYER_X - 0.4), TG.Y_F1, TG.FOYER_TOP))
_TWD30 = (TG.TW_X0 + TG.TW_T, TG.TW_X0 + TG.TW_T + TG.TW_LAND)
_bw = [(-TG.FOYER_X, -_TWD30[1], 0.0, TG.FOYER_TOP), (-_TWD30[0], -TG.DOOR_MAIN_HW, 0.0, TG.FOYER_TOP),
       (TG.DOOR_MAIN_HW, _TWD30[0], 0.0, TG.FOYER_TOP), (_TWD30[1], TG.FOYER_X, 0.0, TG.FOYER_TOP),
       (-TG.DOOR_MAIN_HW, TG.DOOR_MAIN_HW, TG.DOOR_MAIN_H, TG.FOYER_TOP), (-_TWD30[1], -_TWD30[0], 3.0, TG.FOYER_TOP),
       (_TWD30[0], _TWD30[1], 3.0, TG.FOYER_TOP)]
for (x0, x1, z0, z1) in _bw:
    _cbmm("foyer back wall", (x0, TG.Y_F1 - 0.4, z0), (x1, TG.Y_F1, z1))
for _xc in (-22.0, -10.0, 10.0, 22.0):
    _cbmm("foyer column", (_xc - 1.0, -55.0, 0.0), (_xc + 1.0, -53.0, TG.FOYER_TOP))
# the doors into the stalls: the passage through the foyer's wall to the round wall (its floor, its sides)
_y_in30 = -_m30.sqrt(TG.R_IN ** 2 - TG.DOOR_MAIN_HW ** 2)
_cbmm("stalls door floor", (-TG.DOOR_MAIN_HW, TG.Y_F1 - 0.4, -1.0), (TG.DOOR_MAIN_HW, _y_in30 + 0.8, 0.0))
for _sx in (1.0, -1.0):
    _cbmm("stalls door side", (_sx * TG.DOOR_MAIN_HW if _sx > 0 else -TG.DOOR_MAIN_HW - 0.4, TG.Y_F1 - 0.4, 0.0),
          (_sx * TG.DOOR_MAIN_HW + (0.4 if _sx > 0 else 0.0), _y_in30 + 0.3, TG.DOOR_MAIN_H))

# ---- the stalls: pitched slabs from RHO_F to RHO_B along lines out of RC (every 5 degrees), level in front, level at
# the back
_n_sl = 0
for _k in range(35):
    _phi = _m30.radians(-177.5 + 5.0 * _k)
    _ux, _uy = _m30.cos(_phi), _m30.sin(_phi)
    _a = (TG.RC[0] + _ux * TG.RHO_F, TG.RC[1] + _uy * TG.RHO_F, TG.Z_SF)
    _b = (TG.RC[0] + _ux * TG.RHO_B, TG.RC[1] + _uy * TG.RHO_B, 0.0)
    _w = 2.0 * TG.RHO_B * _m30.tan(_m30.radians(2.6)) + 0.2
    _ramp30(p, TP(*_a), TP(*_b), _w, 0.6, "opera stalls floor collision")
    _n_sl += 1
_C30["stalls floor (pitched)"] = _n_sl
_cbmm("stalls front floor", (-33.0, 4.0, TG.Z_SF - 0.6), (33.0, TG.Y_P, TG.Z_SF))
_cbmm("stalls back aisle floor", (-17.0, -TG.R_IN - 0.5, -0.6), (17.0, TG.RC[1] - TG.RHO_B + 0.3, 0.0))

# ---- the round wall (R 42 .. 43) from the stalls' floor to its top: open at the doors from the foyer and the towers
_ops30 = [(270.0 - _m30.degrees(_m30.asin(TG.DOOR_MAIN_HW / TG.R_IN)), 270.0 + _m30.degrees(_m30.asin(TG.DOOR_MAIN_HW / TG.R_IN)),
           -1.0, TG.DOOR_MAIN_H)]
for _a in TG.TOWER_DOOR_A:
    _hw = _m30.degrees((TG.TOWER_DOOR_W / 2.0) / TG.R_IN)
    for _Lz in TG.TIER_L:
        _ops30.append((_a - _hw, _a + _hw, _Lz, _Lz + TG.TOWER_DOOR_H))
_DA0 = _m30.degrees(_m30.atan2(TG.Y_P, -_m30.sqrt(TG.R_IN ** 2 - TG.Y_P ** 2)))
_DA1 = 360.0 + _m30.degrees(_m30.atan2(TG.Y_P, _m30.sqrt(TG.R_IN ** 2 - TG.Y_P ** 2)))
_zl = [-4.5] + sorted(set(z for _, _, z0, z1 in _ops30 for z in (z0, z1) if z > -1.0)) + [TG.WALL_TOP]
for _j in range(len(_zl) - 1):
    _za, _zb = _zl[_j], _zl[_j + 1]
    _gaps = [(o0, o1) for o0, o1, z0, z1 in _ops30 if z0 <= (_za + _zb) / 2.0 <= z1]
    _ring30("round wall", TG.R_IN, TG.R_WB, _DA0, _DA1, _za, _zb, step=6.0, gaps=_gaps)

# ---- the tiers: corridors, stepped rows between the aisles, the aisles' steps, the parapets, the boxes
_hal30 = _m30.degrees((TG.TIER_AISLE_W / 2.0) / (TG.R_FR + TG.PAR_T + TG.ROWS_T * TG.ROW_D / 2.0))
_aisles30 = [(a - _hal30, a + _hal30) for a in TG.TIER_AISLES]
for _Lz in TG.TIER_L:
    _ring30("tier corridor floor", TG.R_COR - 0.05, TG.R_IN + 0.3, TG.TIER_A0, TG.TIER_A1, _Lz - 0.5, _Lz)
    for _k in range(TG.ROWS_T):
        _r0, _r1 = TG.tier_row_r(_k)
        _zr = TG.tier_row_z(_Lz, _k)
        _ring30("tier row floor", _r0 - 0.03, _r1 + 0.03, TG.TIER_A0, TG.TIER_A1, _zr - 0.5, _zr, gaps=_aisles30)
    for (_ga, _gb) in _aisles30:
        _am = _m30.radians((_ga + _gb) / 2.0)
        for _j in range(8):
            _rs0 = TG.R_FR + TG.PAR_T + 0.575 * _j
            _zs = _Lz - TG.RISE_T * TG.ROWS_T + 0.21 * _j
            _rm = _rs0 + 0.2875
            _cb("tier aisle step", TP(_rm * _m30.cos(_am), _rm * _m30.sin(_am), _zs - 0.25), (TG.TIER_AISLE_W + 0.1, 0.6, 0.5),
                yaw=_m30.degrees(_am) + 90.0)
    _zf = _Lz - TG.RISE_T * TG.ROWS_T
    _ring30("tier parapet", TG.R_FR - 0.05, TG.R_FR + TG.PAR_T, TG.TIER_A0, TG.TIER_A1, _zf - 0.2, _zf + 1.35)
    for _sx in (1.0, -1.0):
        # the box: its floor in strips across the wedge, its parapet, the rail between it and the tier's end
        _poly = TG.box_poly(_sx)
        for _q in range(8):
            _ya, _yb = 20.0 + 0.75 * _q, 20.0 + 0.75 * (_q + 1)
            _xr = min(27.51 + 1.377 * (_ya - 20.0), _m30.sqrt(TG.R_IN ** 2 - _yb ** 2)) if _ya < 24.7 else _m30.sqrt(TG.R_IN ** 2 - _yb ** 2)
            _xr = max(_xr, 27.6)
            if _sx > 0:
                _cbmm("box floor", (27.4, _ya, _Lz - 0.5), (_xr, _yb, _Lz))
            else:
                _cbmm("box floor", (-_xr, _ya, _Lz - 0.5), (-27.4, _yb, _Lz))
        _cbmm("box parapet", ((27.4 if _sx > 0 else -27.85), 19.9, _Lz), ((27.85 if _sx > 0 else -27.4), TG.Y_P, _Lz + 1.35))
        # the rail between the box and the tier's rows (the corridor runs on into the box: its way in)
        _ae = _m30.radians(36.0 if _sx > 0 else 144.0)
        _rm = (TG.R_FR + TG.R_COR) / 2.0
        _cb("box rail", TP(_rm * _m30.cos(_ae), _rm * _m30.sin(_ae), _Lz + 0.0), (TG.R_COR - TG.R_FR, 0.3, 2.7),
            yaw=_m30.degrees(_ae))

# ---- the proscenium, the stage, the stage house
_xw30 = _m30.sqrt(TG.R_IN ** 2 - TG.Y_P ** 2)
for _sx in (1.0, -1.0):
    _cbmm("proscenium side", ((TG.OPEN_HW if _sx > 0 else -_xw30 - 1.0), TG.Y_P, -4.5),
          ((_xw30 + 1.0 if _sx > 0 else -TG.OPEN_HW), TG.Y_P + TG.PROS_T, TG.WALL_TOP + 8.0))
_cbmm("proscenium over the opening", (-TG.OPEN_HW, TG.Y_P, TG.OPEN_TOP), (TG.OPEN_HW, TG.Y_P + TG.PROS_T, TG.CEIL_TOP))
_cbmm("stage floor", (-TG.SH_IN, TG.Y_P, TG.Z_STAGE - 2.0), (TG.SH_IN, TG.SH_YB, TG.Z_STAGE))
for _k in range(30):
    _x0, _x1 = -30.0 + 2.0 * _k, -30.0 + 2.0 * (_k + 1)
    _ya = min(TG.apron_y(_x0), TG.apron_y(_x1))
    if TG.Y_P - _ya < 0.05:
        continue
    _cbmm("stage apron", (_x0, _ya, TG.Z_SF - 0.6), (_x1, TG.Y_P, TG.Z_STAGE))
for _sx in (1.0, -1.0):
    _cbmm("stage house side wall", ((TG.SH_IN if _sx > 0 else -TG.SH_HW), TG.Y_P, TG.Z_STAGE),
          ((TG.SH_HW if _sx > 0 else -TG.SH_IN), TG.SH_Y1, TG.SH_TOP))
    # the steps up to the stage either side of the apron (as the model: six risers)
    _xa, _xb = sorted((_sx * TG.STAGE_STEPS_X[0], _sx * TG.STAGE_STEPS_X[1]))
    _yt = TG.apron_y(_sx * sum(TG.STAGE_STEPS_X) / 2.0)
    _zlo = TG.stall_z(_sx * sum(TG.STAGE_STEPS_X) / 2.0, _yt - 1.9)
    _rise = (TG.Z_STAGE - _zlo) / 6.0
    for _j in range(6):
        _y1s = _yt - 0.3 * (5 - _j)
        _cbmm("stage step", (_xa, _y1s - 0.3, _zlo + _rise * _j - 0.2), (_xb, _y1s + 0.02, _zlo + _rise * (_j + 1)))
_cbmm("stage house back wall", (-TG.SH_HW, TG.SH_YB, TG.Z_STAGE), (TG.SH_HW, TG.SH_Y1, TG.SH_TOP))

# ---- the towers (the west one the east's mirror image): floor, walls with their doors, (r36) a lobby floor at every tier
# round the lift's shaft, the passages to the tiers
for _sx in (1.0, -1.0):
    def X(x, sx=_sx):
        return sx * x

    def bmm(name, mn, mx, sx=_sx):
        xs = sorted((sx * mn[0], sx * mx[0]))
        return _cbmm(name, (xs[0], mn[1], mn[2]), (xs[1], mx[1], mx[2]))
    _xi0, _xi1 = TG.TW_X0 + TG.TW_T, TG.TW_X1 - TG.TW_T
    _yi0, _yi1 = TG.TW_Y0 + TG.TW_T, TG.TW_Y1 - TG.TW_T
    bmm("tower floor", (_xi0, TG.TW_Y0 - 0.5, -1.0), (_xi1, _yi1, 0.0))
    bmm("tower ceiling", (_xi0, _yi0, TG.TW_TOP), (_xi1, _yi1, TG.TW_TOP + 0.5))
    bmm("tower wall", (TG.TW_X0, TG.TW_Y0, 0.0), (_TWD30[0], _yi0, TG.TW_TOP))
    bmm("tower wall", (_TWD30[1], TG.TW_Y0, 0.0), (TG.TW_X1, _yi0, TG.TW_TOP))
    bmm("tower wall", (_TWD30[0], TG.TW_Y0, 3.0), (_TWD30[1], _yi0, TG.TW_TOP))
    bmm("tower wall", (_xi1, TG.TW_Y0, 0.0), (TG.TW_X1, TG.TW_Y1, TG.TW_TOP))
    bmm("tower wall", (_xi0 + 1.7, _yi1, 0.0), (TG.TW_X1, TG.TW_Y1, TG.TW_TOP))
    bmm("tower wall", (TG.TW_X0, TG.TW_Y0, 0.0), (_xi0, _yi1 - 1.7, TG.TW_TOP))
    # the chamfer at the NW corner: a wall between the passages' doors
    _cm = (_xi0 + 0.85, _yi1 - 0.85)
    _chz = [0.0] + [z for L_ in TG.TIER_L for z in (L_, L_ + TG.TOWER_DOOR_H)] + [TG.TW_TOP]
    for _j in range(0, len(_chz) - 1, 2):
        _za, _zb = _chz[_j], _chz[_j + 1]
        _cb("tower chamfer", TP(X(_cm[0]), _cm[1], (_za + _zb) / 2.0), (2.5, 0.3, _zb - _za), yaw=45.0 * _sx)
    # r36 (the owner: "elevators to upper floors instead of stairs"): no spiral -- each tier a lobby floor round the lift's
    # shaft (the shaft's walls carry their own collision: the lifts below)
    for _Lz in TG.TIER_L:
        for (_bx0, _bx1, _by0, _by1) in TG.tower_lobby_rects():
            bmm("tower lobby floor", (_bx0, _by0, _Lz - TG.TW_LOBBY_T), (_bx1, _by1, _Lz))
    # the passages: floor and both sides, from the chamfer to the round wall's back
    _ux, _uy = TG.passage_axis()
    _ux, _uy = -_ux, -_uy
    _plen = _m30.hypot(*_cm) - TG.R_WB + 1.2
    _pc = (_cm[0] + _ux * _plen / 2.0, _cm[1] + _uy * _plen / 2.0)
    _pyaw = _m30.degrees(_m30.atan2(-_ux, _uy))
    for _Lz in TG.TIER_L:
        _cb("tower passage floor", TP(X(_pc[0]), _pc[1], _Lz - 0.25), (TG.TOWER_DOOR_W + 0.2, _plen + 0.4, 0.5), yaw=_pyaw * _sx)
        for _sg in (1.0, -1.0):
            _off = (TG.TOWER_DOOR_W / 2.0 + 0.15) * _sg
            _cb("tower passage side", TP(X(_pc[0] + (-_uy) * _off), _pc[1] + _ux * _off, _Lz + TG.TOWER_DOOR_H / 2.0),
                (0.3, _plen, TG.TOWER_DOOR_H), yaw=_pyaw * _sx)
        _cb("tower passage ceiling", TP(X(_pc[0]), _pc[1], _Lz + TG.TOWER_DOOR_H + 0.25), (TG.TOWER_DOOR_W + 0.6, _plen, 0.5),
            yaw=_pyaw * _sx)
# ---- r36 (the owner: "opera house room - collision on chairs"): the seats are solid -- every run of seats (a row between
# two aisles) a row of boxes over its seats' footprint (their front edges to their backs, 1.1 m up: no walking through
# the chairs, nor over them), in chords of at most 3 m along its arc; each of the boxes' rows one box
def _seat_runs30(seats):
    runs, cur = [], []
    for st_ in seats:
        cur.append(st_)
        if st_.get("last"):
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    return runs


_SEAT_H30 = 1.1
# r37.3 (the owner: "at the opera house when users sit down they are sitting down above the chair like a foot or two in the
# air"): a seated body sits where the seat is -- so a seat's box no longer fills it. Each run's seats: their backs (the
# last 0.22 m of the seat, the backrest) 1.1 m up as before, their pans under the cushion only (0.40 m: the cushion's top
# is at 0.51): no walking through a row, and nothing solid where a sitter's hips, back and thighs are
_PAN_H30, _BACK_D30 = 0.40, 0.22
_nsc30 = {"stalls": 0, "tiers": 0, "boxes": 0}
for _blk, _seats, _cen in (("stalls", TG.stall_seats(), TG.RC), ("tiers", TG.tier_seats(), (0.0, 0.0))):
    for _run in _seat_runs30(_seats):
        _a0 = _m30.atan2(_run[0]["y"] - _cen[1], _run[0]["x"] - _cen[0])
        _angs = [_a0 + ((_m30.atan2(st_["y"] - _cen[1], st_["x"] - _cen[0]) - _a0 + _m30.pi) % (2 * _m30.pi) - _m30.pi)
                 for st_ in _run]
        _rs = _m30.hypot(_run[0]["x"] - _cen[0], _run[0]["y"] - _cen[1])        # the seats' front edges
        _half = (TG.SEAT_W / 2.0) / _rs
        _lo, _hi = min(_angs) - _half, max(_angs) + _half
        _r0, _r1 = _rs, _rs + TG.SEAT_DEPTH
        _n = max(1, int(_m30.ceil((_hi - _lo) * _r1 / 3.0 - 1e-9)))
        _z = _run[0]["z"]
        _rb = _r1 - _BACK_D30                       # where the backrest begins
        for _k in range(_n):
            _ta, _tb = _lo + (_hi - _lo) * _k / _n, _lo + (_hi - _lo) * (_k + 1) / _n
            _tm, _hh = (_ta + _tb) / 2.0, (_tb - _ta) / 2.0
            for (_ra, _rz, _h) in ((_rb, _r1, _SEAT_H30), (_r0, _rb, _PAN_H30)):      # the backs, then the pans
                _chord = 2.0 * _rz * _m30.sin(_hh) + 0.02
                _rm = (_ra * _m30.cos(_hh) + _rz) / 2.0
                _dep = _rz - _ra * _m30.cos(_hh)
                _cb("seats", TP(_cen[0] + _rm * _m30.cos(_tm), _cen[1] + _rm * _m30.sin(_tm), _z + _h / 2.0),
                    (_chord, _dep, _h), yaw=_m30.degrees(_tm) + 90.0)
                _nsc30[_blk] += 1
for _run in _seat_runs30(TG.box_seats()):          # the boxes: two short straight rows each, the seats turned 65 degrees
    # r37.3: each seat its own two boxes, turned with it, 0.6 m wide: its back (0.48..0.75 m behind its front edge, 1.1 m
    # up) and its pan (0.05 m in front of its front edge to 0.48 m behind, 0.40 m up)
    for st_ in _run:
        _yw = _m30.radians(st_["yaw"])
        _f30 = (-_m30.sin(_yw), _m30.cos(_yw))
        for (_d0, _d1, _h) in ((-0.75, -0.7 + _BACK_D30, _SEAT_H30), (-0.7 + _BACK_D30, 0.05, _PAN_H30)):
            _dm = (_d0 + _d1) / 2.0
            _cb("seats", TP(st_["x"] + _f30[0] * _dm, st_["y"] + _f30[1] * _dm, st_["z"] + _h / 2.0), (0.6, _d1 - _d0, _h),
                yaw=st_["yaw"])
            _nsc30["boxes"] += 1
_log30("r36: the seats solid: %s boxes (stalls' and tiers' runs in chords, the boxes' rows)" % _nsc30)

# ---- r36 (the owner: "elevators to upper floors instead of stairs"): a lift in each tower (NCWE's common elevator in a
# hotel look) against its outer wall, its doors towards the lobby -- the passages' side -- at the foyer's level and at
# every tier, in a shaft of the palace's own (build7's faces), its landings dressed (glowing posts, OPERA over the door, a
# light); the server runs them for everyone (the layout's theater.lifts: server/lifts.lua)
TH_LIFT_APP = "common_lift_appearances_neomilitary_a_hotel_1_door"       # NCWE's catalogue: "Neomilitary hotel 1 door"
assert abs(NCL_FRONT - TG.TW_SHAFT[0]) < 1e-6 and abs(NCL_BACK - TG.TW_SHAFT[1]) < 1e-6 and abs(NCL_SIDE - TG.TW_SHAFT[2]) < 1e-6, \
    ("the towers' shafts were sized for the common lift", NCL_FRONT, NCL_BACK, NCL_SIDE, TG.TW_SHAFT)
TH_LIFTS = []
p.folder("CP Opera lifts (r36)", "#C8D2DC")
for _sx, _side in ((1.0, "East"), (-1.0, "West")):
    _lx, _ly, _ = TP(_sx * TG.TW_LIFT_X, TG.TW_LIFT_Y, 0.0)
    _face = (-_sx, 0.0)
    _yaw = _m30.degrees(_m30.atan2(_face[0], -_face[1]))
    _lid = "l:" + _uL30.uuid4().hex
    _e = _cL30.deepcopy(TEMPLATE_LIFT)
    _fl = [{"Height": 0.0, "Name": "Opera foyer", "Door": True}] + \
          [{"Height": round(L_, 3), "Name": "Opera tier %d" % (k_ + 1), "Door": True} for k_, L_ in enumerate(TG.TIER_L)]
    _e.update({"Id": _lid, "Name": "Opera %s lift" % _side, "Position": {"X": round(_lx, 4), "Y": round(_ly, 4), "Z": round(Z_TH, 4)},
               "Yaw": round(_yaw, 3), "Floors": _fl, "Appearance": TH_LIFT_APP, "CabinAppearance": TH_LIFT_APP, "Speed": 6,
               "StartFloor": 0, "PanelOnLeft": True, "Shaft": True})
    p.d["Changes"]["Elevators"][_lid] = _e
    p.outliner["Entries"][_lid] = {"Folder": p.folder_id, "Color": None, "Order": 0, "Label": None, "Hidden": False,
                                   "Locked": False, "IsEmpty": False}
    _L = lift_info(_e)
    _ox = SHAFT_C + SHAFT_T
    _xl, _xr, _yb, _yf = _L["minx"] - _ox, _L["maxx"] + _ox, _L["maxy"] + _ox, _L["wall_y"] - FRONT_OUT
    _c = {k_: lw(_L, *v_) for k_, v_ in {"fl": (_xl, _yf), "fr": (_xr, _yf), "br": (_xr, _yb), "bl": (_xl, _yb)}.items()}
    _z0 = min(_L["stops"])
    _z1 = min(max(_L["stops"]) + _L["above"], Z_TH + TG.TW_TOP - 0.02)
    assert _z1 - max(_L["stops"]) >= NCL_CAB_H - 1e-6, ("opera lift: no room over its top stop", _side, _z1 - max(_L["stops"]))
    _n = lw({"x": 0.0, "y": 0.0, "yaw": _L["yaw"]}, 0.0, -1.0)
    _sv = lw({"x": 0.0, "y": 0.0, "yaw": _L["yaw"]}, 1.0, 0.0)
    shaft_face(_c["fl"], _c["fr"], _z0, _z1, _n, [(_L["door_c"] - _xl, _L["door_w"], _L["door_h"], _L["stops"])] +
               panel_windows(_L, _c["fl"], _c["fr"]), A["AR_WALL"], _L["name"] + " shaft front", inner=True)
    panel_niches(_L)
    shaft_face(_c["fr"], _c["br"], _z0, _z1, _sv, [], A["AR_WALL"], _L["name"] + " shaft side", inner=True)
    shaft_face(_c["bl"], _c["fl"], _z0, _z1, (-_sv[0], -_sv[1]), [], A["AR_WALL"], _L["name"] + " shaft side", inner=True)
    shaft_face(_c["br"], _c["bl"], _z0, _z1, (-_n[0], -_n[1]), [], A["AR_WALL"], _L["name"] + " shaft back", inner=True)
    ncl_cap(_L, _xl, _xr, _yf, _yb, _z1, True, _L["name"] + " shaft roof")
    ncl_cap(_L, _xl, _xr, _yf, _yb, _z1 - 0.02, False, _L["name"] + " shaft ceiling")
    ncl_cap(_L, _xl, _xr, _yf, _yb, _z0 - 0.03, True, _L["name"] + " shaft pit floor")
    landing_dress(_L, "OPERA", glow_col=(1.0, 0.78, 0.45))
    _dp = door_point(_L)
    TH_LIFTS.append({"key": "opera_" + _side.lower(), "name": _L["name"], "x": round(_lx, 4), "y": round(_ly, 4),
                     "yaw": round(_yaw, 3), "speed": 6, "start": 0, "floors": [round(z_, 3) for z_ in _L["stops"]],
                     "names": [f_["Name"] for f_ in _fl], "door": [round(_dp[0], 3), round(_dp[1], 3)],
                     "face": [round(_n[0], 6), round(_n[1], 6)], "shaft": [[round(v_[0], 3), round(v_[1], 3)] for v_ in _c.values()],
                     "z0": round(_z0, 3), "z1": round(_z1, 3), "appearance": TH_LIFT_APP})
_log30("r36: the lifts: %s (%d stops each: the foyer and the four tiers), in the towers instead of the stairs" % (
    ", ".join(l_["name"] for l_ in TH_LIFTS), len(TG.TIER_L) + 1))

# ---- r36 (the owner: "statues in the opera lobby , little more decorations"): the statues on their plinths (the foyer's
# model has the plinths, the runner and the stanchions): two lions at the stalls' doors looking at the visitors, four
# figures on the south wall between the windows facing the foyer; potted palms; paintings on the north wall; the name
# over the stalls' doors; their collision
p.folder("CP Opera foyer dressing (r36)", "#B8860B")
TH_STATUES = {"lion": ("ep1\\environment\\architecture\\pacifica\\combat_zone\\statues\\statue_lion_a.mesh", 0.16, (-2.157, -0.042)),
              "lady": ("ep1\\environment\\architecture\\pacifica\\combat_zone\\statues\\statue_lady_with_ball.mesh", 2.1, (-0.001, 0.001)),
              "water": ("ep1\\environment\\architecture\\pacifica\\combat_zone\\statues\\statue_water_woman_a.mesh", 1.7, (0.0, -0.143))}
_ST30 = []
for (_px, _py, _w, _h) in TG.FOYER_PLINTHS:
    _kind = "lion" if _w > 2.0 else ("water" if abs(_px) > 26.0 else "lady")
    _path, _sc, (_ocx, _ocy) = TH_STATUES[_kind]
    _f = (0.0, -1.0) if _py > -55.0 else (0.0, 1.0)            # the lions face the visitors (south), the figures the foyer
    _syaw = _m30.degrees(_m30.atan2(_f[0], -_f[1]))             # (the statues face their local -y)
    _ca, _sa = _m30.cos(_m30.radians(_syaw)), _m30.sin(_m30.radians(_syaw))
    _qx, _qy = _px - (_ocx * _sc * _ca - _ocy * _sc * _sa), _py - (_ocx * _sc * _sa + _ocy * _sc * _ca)   # its bounds centred
    _o = p.mesh(_path, TP(_qx, _qy, _h), yaw=_syaw, scale=_sc, name="opera foyer statue (%s)" % _kind)
    p.added[_o]["StreamingDistance"] = TH_STREAM
    _cbmm("foyer statue plinth", (_px - _w / 2.0 - 0.05, _py - _w / 2.0 - 0.05, 0.0), (_px + _w / 2.0 + 0.05, _py + _w / 2.0 + 0.05, _h + 1.6))
    p.light(TP(_px + _f[0] * 2.2, _py + _f[1] * 2.2, _h + 3.8), 900, 7.0, temp=3200, spot=True, yaw=_m30.degrees(_m30.atan2(_f[0], -_f[1])),
            pitch=-55.0, inner=20, outer=40, name="opera foyer statue light")
    _ST30.append({"kind": _kind, "x": round(X_TH + _px, 3), "y": round(Y_TH + _py, 3), "z": Z_TH + _h, "facing": list(_f)})
# the stanchions' ropes: a thin box along each run (posts and ropes 0.9 m up)
for (_ya, _yb) in TG.FOYER_STANCHION_RUNS:
    for _sx in (1.0, -1.0):
        _cbmm("foyer stanchions", (_sx * TG.FOYER_STANCHION_X - 0.06, _ya - 0.17, 0.0), (_sx * TG.FOYER_STANCHION_X + 0.06, _yb + 0.17, 1.0))
# potted palms (their pots solid), north by the lions and south by the bridge's door
for (_px, _py) in ((-18.5, -46.3), (18.5, -46.3), (-11.0, -62.3), (11.0, -62.3)):
    _ox_, _oy_, _oz_ = TP(_px, _py, 0.0)
    xy_put(A["PLANTER"], _ox_, _oy_, _oz_, anchor=(0.915, 0.915, 0.0), app="gold_like", name="opera foyer planter")
    xy_put(PALM_LOW_F, _ox_, _oy_, _oz_ + 1.1, yaw=(_px * 37.0) % 360.0, name="opera foyer palm")
    _cbmm("foyer planter", (_px - 1.0, _py - 1.0, 0.0), (_px + 1.0, _py + 1.0, 1.1))
# paintings on the north wall (its face at the foyer's inner face, facing south), over the lounges and beside the doors
# (build12's frame_at: its picker was overwritten by build23 -- the canvases here are picked in turn from the end of the list)
for _k, _px in enumerate((-27.5, -12.5, 12.5, 27.5)):
    _fx_, _fy_, _ = TP(_px, TG.Y_F1 - 0.4, 0.0)
    _cv = CANVAS["land"][-1 - _k]
    _pyaw = _m30.degrees(_m30.atan2(0.0, 1.0))                    # local -Y (the canvas's face) along (0, -1)
    _sc = 2.0
    _ppx, _ppy = _fx_, _fy_ - (0.031 * _sc + 0.01)
    p.mesh(FRAME["land"], (_ppx, _ppy, Z_TH + 5.6), yaw=_pyaw, scale=_sc, app="gold", name="opera foyer painting frame")
    p.mesh(_cv, (_ppx, _ppy, Z_TH + 5.6), yaw=_pyaw, scale=_sc, name="opera foyer painting")
    p.light((_fx_, _fy_ - 1.6, Z_TH + 5.6 + FRAME_H["land"] * _sc / 2.0 + 0.6), 420, 4.5, temp=3000, name="opera foyer picture light")
# the name over the stalls' doors, in the foyer's gold letters
_nx_, _ny_, _ = TP(0.0, TG.Y_F1 - 0.4 - 0.05, 0.0)
plate_text("HOLO OPERA HOUSE", _nx_, _ny_, Z_TH + TG.DOOR_MAIN_H + 1.2, 180.0, scale=1.6, app="horus_club_letters_emissive",
           name="opera foyer name")
_log30("r36: the foyer dressed: %d statues on plinths (%s), 4 palms, 4 paintings, the stanchions, the name over the doors" % (
    len(_ST30), ", ".join(sorted(set(s_["kind"] for s_ in _ST30)))))
_log30("collision: %d boxes %s" % (sum(_C30.values()), dict(sorted(_C30.items()))))

THEATER_P = p
p = _MAIN30

# =============================================================================================== 5. sectors, points, layout
# the bridge after the North Lift's cabin (in the cabin is the lift), then the opera house
_c6_30 = next(i_ for i_, s_ in enumerate(SECTORS) if s_["id"] == "C6")
SECTORS.insert(_c6_30 + 1, dict(id="OB", name="Opera bridge", kind="box", x0=BR30_X0 - 0.8, x1=BR30_X1 + 0.8, y0=BR30_Y0 - 0.2,
                                y1=BR30_Y1 + 0.5, z0=TH_Z - 2.0, z1=TH_Z + 7.0))
SECTORS.insert(_c6_30 + 2, dict(id="OH", name="Holo Opera House", kind="box", x0=X_TH - TG.FOYER_X - 2.0, x1=X_TH + TG.FOYER_X + 2.0,
                                y0=BR30_Y1 + 0.5, y1=Y_TH + TG.SH_Y1 + 2.0, z0=Z_TH + TG.UNDER_Z - 1.0, z1=Z_TH + 64.0))
# the video wall's screen for them (the wall is full: as ring L's unbuilt stretch gave its screen to the Galleria Casino in
# r20, ring U's -- UX, where nobody can stand -- gives its screen to the opera house; the Opera bridge shares it, as the
# West Lift shares the Grand Lift's and the Clouds the Nightclub's)
_mo30 = R15_LAYOUT["monitoring"]
_ux30 = next(s_ for s_ in _mo30["screens"] if s_["id"] == "UX")
_ux30x, _ux30y = P(_ux30["th"], MO_R - 0.04)
_ux30gone = [k_ for k_, o_ in p.added.items() if (o_.get("Name") or "").startswith("monitoring label ") and
             _m30.hypot(obj_pos(o_)[0] - _ux30x, obj_pos(o_)[1] - _ux30y) < 0.6 and
             min(abs(obj_pos(o_)[2] - (_ux30["z"] - 0.115)), abs(obj_pos(o_)[2] - (_ux30["z"] - 0.2))) < 0.002]
assert 2 <= len(_ux30gone) <= 24, ("the UX screen's labels", len(_ux30gone))
for k_ in _ux30gone:
    p.delete(k_)
p.folder("CP T2 Monitoring office", "#4FA3FF")
plate_text("OH", _ux30x, _ux30y, _ux30["z"] - 0.115, _ux30["th"] + 90.0, scale=0.34, app=GLOW, name="monitoring label")
plate_text("HOLO OPERA HOUSE", _ux30x, _ux30y, _ux30["z"] - 0.2, _ux30["th"] + 90.0, scale=0.2, app=GLOW, name="monitoring label")
_ux30.update({"id": "OH", "label": "HOLO OPERA HOUSE"})
_MON30 = {"screen_from": "UX", "shared": ["OB"], "labels_replaced": len(_ux30gone), "th": _ux30["th"], "z": _ux30["z"]}
_log30("the video wall: ring U's unbuilt stretch (UX) hands its screen to the opera house (OH; the Opera bridge shares it): "
       "%d old label letters out" % len(_ux30gone))
NEW_POINTS["opera"] = (X_TH, Y_TH - 54.0, Z_TH + 0.05, 0.0)                          # the foyer's middle, facing the stalls' doors
NEW_POINTS["opera_stage"] = (X_TH + TG.HOLO[0], Y_TH + TG.HOLO[1], Z_TH + TG.Z_STAGE, 180.0)   # the hologram's spot, facing the hall
# =============================================================================================== 6. the palace's map (r29)
# The opera house is a level of the palace's map of its own (the North Lift's stop; client/maps.lua opens the map at the
# level whose heights the player stands in, first match): the Penthouses and Cinema level now ends 10 m under the opera's
# floor (nothing of it is higher: the penthouses' upper floors are at 3924.3), the opera's level runs to its sector's top
# (under the Casino Ring's, 4020). Its picture is sized as build29_maps.py sizes every level's. Two map boards on the
# Opera bridge as in every walkway and bridge (by the lift and by the house, against the glass on alternate sides),
# in the opera's project (the palace's own is near NCWE Studio's 64 MiB).
_ML30 = R29_LAYOUT["maps"]["levels"]
_cin30 = next(l_ for l_ in _ML30 if l_["id"] == "cinema")
_cin30["z1"] = TH_Z - 10.0
_OPL30 = {"id": "opera", "name": "Holo Opera House", "z0": TH_Z - 10.0, "z1": Z_TH + 64.0, "floor": TH_Z}
_ML30.insert(_ML30.index(_cin30) + 1, _OPL30)
assert [l_["id"] for l_ in _ML30][:3] == ["cinema", "opera", "ringL"] and _OPL30["z1"] < _ML30[2]["z0"], _ML30[:3]
_MB30 = R29_LAYOUT["maps"]["boards"]
_FACE30 = TG.BRIDGE_W / 2.0 - 0.4                  # the board's face from the bridge's axis (its back 0.2 m from the glass)
_brfl30 = [c_ for c_ in _MAIN30.collisions.values() if c_.get("Name") == "Opera bridge floor collision"]
assert len(_brfl30) == 1, ("map board: the Opera bridge's floor", len(_brfl30))
p = THEATER_P
p.folder("CP Opera map boards (r30)", "#7FD3FF")
_mbl30 = []
for end_, side_ in (("core", 1.0), ("far", -1.0)):
    start_, step_ = (BR30_Y0, 1.0) if end_ == "core" else (BR30_Y1, -1.0)
    placed_, tried_ = None, []
    for k_ in range(0, 40):
        y_ = start_ + step_ * (9.0 + k_ * 1.0)
        x_ = X_TH + side_ * _FACE30
        fx_, fy_ = -side_, 0.0
        bl_ = _map_blockers(x_, y_, 0.0, -side_, MAP_BOARD_W / 2.0 + 0.3, 0.6, TH_Z + 0.1, TH_Z + MAP_BOARD_H, side_, 0.0)
        bl_ += [o_.get("Name") for o_ in list(THEATER_P.added.values()) + list(THEATER_P.elements.values())
                if abs(obj_pos(o_)[0] - x_) < 2.5 and abs(obj_pos(o_)[1] - y_) < MAP_BOARD_W / 2.0 + 0.6
                and TH_Z - 0.5 <= obj_pos(o_)[2] <= TH_Z + MAP_BOARD_H + 1.0]
        if bl_:
            tried_.append("%.0f: %s" % (y_, bl_[0]))
            continue
        placed_ = (x_, y_, fx_, fy_)
        break
    assert placed_, ("map board: no spot on the Opera bridge", end_, tried_[:6])
    x_, y_, fx_, fy_ = placed_
    map_board(x_, y_, TH_Z, fx_, fy_, "map OB %s" % end_)
    _mb30 = {"id": "M%02d" % (len(_MB30) + 1), "where": "Opera bridge (%s end)" % ("the lift's" if end_ == "core" else "the opera's"),
             "x": round(x_, 3), "y": round(y_, 3), "z": TH_Z, "fx": fx_, "fy": fy_, "sector": "OB"}
    _MB30.append(_mb30)
    MAP_BOARDS.append(dict(_mb30))
    _mbl30.append("%s at y %.1f (%s)" % (end_, y_, "east" if side_ > 0 else "west"))
p = _MAIN30
for lv_ in (_cin30, _OPL30):
    lv_["bounds"] = _map_level_bounds(lv_, _MB30)
_log30("the palace's map: the opera's level %.0f..%.0f (box %.0f m), the cinema's now to %.0f; map boards on the Opera bridge: %s"
       % (_OPL30["z0"], _OPL30["z1"], _OPL30["bounds"][2] - _OPL30["bounds"][0], _cin30["z1"], "; ".join(_mbl30)))

_seats30 = {"stalls": len(TG.stall_seats()), "tiers": len(TG.tier_seats()), "boxes": len(TG.box_seats())}
_seats30["total"] = sum(_seats30.values())
R30_LAYOUT["theater"] = {
    "frame": [round(X_TH, 4), round(Y_TH, 4), Z_TH], "models": list(TH_MODELS), "stream": TH_STREAM,
    "holo": {"x": round(X_TH + TG.HOLO[0], 3), "y": round(Y_TH + TG.HOLO[1], 3), "z": Z_TH + TG.Z_STAGE, "heading": 180.0,
             "height": 30.0, "clear_above": TG.OPEN_TOP - TG.Z_STAGE, "stage_w": 2 * TG.OPEN_HW, "stage_d": TG.CYC_Y - TG.Y_P},
    "stage": {"x": [round(X_TH - TG.SH_IN, 3), round(X_TH + TG.SH_IN, 3)], "y": [round(Y_TH + TG.Y_P, 3), round(Y_TH + TG.CYC_Y, 3)],
              "z": Z_TH + TG.Z_STAGE, "opening": [2 * TG.OPEN_HW, TG.OPEN_TOP - TG.Z_STAGE]},
    "seats": _seats30, "tiers": [Z_TH + z_ for z_ in TG.TIER_L], "stalls_z": [Z_TH + TG.Z_SF, Z_TH],
    "foyer": {"x": [round(X_TH - TG.FOYER_X, 3), round(X_TH + TG.FOYER_X, 3)], "y": [round(Y_TH + TG.Y_F0, 3), round(Y_TH + TG.Y_F1, 3)],
              "z": Z_TH},
    "lift_stop": TH_Z, "lights": _L30, "collisions": dict(_C30), "monitoring": _MON30,
    # r36: the towers' lifts (server/lifts.lua runs them: station.lua's theaterLifts), the foyer's statues, the seats' boxes
    "lifts": TH_LIFTS, "statues": _ST30, "seat_boxes": dict(_nsc30),
    "counts": {"meshes": len(THEATER_P.added), "elements": len(THEATER_P.elements), "collisions": len(THEATER_P.collisions)},
}
_log30("the Holo Opera House: a project of its own (%s): %d meshes, %d elements, %d collision boxes; %s seats; the hologram's spot "
       "(%.2f, %.2f, %.2f) design, %.0f m clear over it; the bridge %.1f m from the North Lift's door" % (
           R30_LAYOUT["file"], len(THEATER_P.added), len(THEATER_P.elements), len(THEATER_P.collisions), _seats30,
           R30_LAYOUT["theater"]["holo"]["x"], R30_LAYOUT["theater"]["holo"]["y"], R30_LAYOUT["theater"]["holo"]["z"],
           TG.OPEN_TOP - TG.Z_STAGE, BR30_Y1 - BR30_Y0))
