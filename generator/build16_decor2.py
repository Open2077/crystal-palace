# build16_decor2 (exec'd by build16_decor.py; design frame): THE NIGHTCLUB, THE STAFF AREA, THE GALLERIA.
#   E. the nightclub (L4, the "Palace" club): the Pyramid club's own effects from Dogtown -- its hologram dance floor
#      (and the pyramid one at the middle), its spotlight beams under the ceiling, the Horus club's lasers -- over the
#      red dance floor, light-beam cones from fixtures in the ceiling, coloured spots sweeping the floor
#   F. the resort's staff area (U5): lived in -- mugs, staplers and tape on the office desks, archive boxes, a coffee
#      machine and mugs in the break room, a towel cart and towel stacks, boxes of supplies at the end of the corridor
#   G. the Galleria (W2): a gallery -- the game's paintings in gilt frames all along its outer wall with picture lights,
#      and sculptures on plinths down the middle of the hall
# Particles and the lasers only play in the game (NCWE Studio does not draw them). Deterministic.
import json as _jd16
import os as _od16

p.folder("CP Nightclub (r16)", "#FF4FD8")
# =============================================================================================== E. the nightclub
CLUB_FX = "ep1\\fx\\quest\\q303\\pyramid_club\\"
CLUB_LASERS = "ep1\\quest\\main_quests\\q303\\entities\\q303_horus_club_lasers_fx.ent"
BEAM_MESH = "ep1\\lighting\\particles\\pyramid_beam.mesh"         # a 4.8 m cone, apex at its origin, along +Y
D_TH0, D_TH1, D_R0, D_R1 = DANCE
D_RM = (D_R0 + D_R1) / 2.0
CLUB_H = 12.0
CLUB16 = {"particles": 0, "beams": 0, "spots": 0, "lasers": 0}


def particle(path, pos, yaw=0.0, name="particle"):
    CLUB16["particles"] += 1
    return p._element(name, {"Kind": 1, "Resource": path, "ResourceExtension": ".particle"}, pos, yaw=yaw)


# the hologram dance floor: at both ends of the strip, the pyramid one in the middle
for _th, _fx in ((D_TH0 + 1.5, "q303_pyramid_club_hologram_dancefloor"), ((D_TH0 + D_TH1) / 2.0, "q303_pyramid_club_hologram_dancefloor_pyramid"),
                 (D_TH1 - 1.5, "q303_pyramid_club_hologram_dancefloor")):
    _x, _y = P(_th, D_RM)
    particle(CLUB_FX + _fx + ".particle", (_x, _y, FL + 0.03), yaw=_th + 90.0, name="club hologram dance floor")
# spotlight beams under the ceiling, both edges of the floor
_k = 0
_th = D_TH0 + 0.75
while _th < D_TH1 - 0.5:
    for _rr in (D_R0 + 0.6, D_R1 - 0.6):
        _x, _y = P(_th, _rr)
        particle(CLUB_FX + ("q303_pyramid_club_spotlight_beam.particle" if _k % 2 == 0 else "q303_pyramid_club_spotlight_beam_01.particle"),
                 (_x, _y, FL + CLUB_H - 0.6), yaw=_th + 90.0 + (_k * 47) % 360, name="club spotlight beam")
        _k += 1
    _th += 1.5
# the Horus club's lasers, two rigs over the floor
for _th in (D_TH0 + 3.0, D_TH1 - 3.0):
    _x, _y = P(_th, D_RM)
    p._element("club lasers", {"Kind": 6, "Resource": CLUB_LASERS, "ResourceExtension": ".ent"}, (_x, _y, FL + CLUB_H - 2.0),
               yaw=_th + 90.0)
    CLUB16["lasers"] += 1
# light-beam cones from fixtures in the ceiling, tilted in towards the middle of the floor, and coloured spots
_cols = [(1.0, 0.1, 0.8), (0.1, 0.9, 1.0), (0.6, 0.2, 1.0), (1.0, 0.2, 0.5), (0.2, 0.4, 1.0), (1.0, 0.75, 0.2)]
_k = 0
_th = D_TH0 + 1.2
while _th < D_TH1 - 0.6:
    for _rr, _lean in ((D_R0 - 0.4, 1.0), (D_R1 + 0.4, -1.0)):
        _x, _y = P(_th, _rr)
        _z = FL + CLUB_H - 0.25
        # aim: from the fixture to a point on the floor's middle line a little along the ring
        _tx, _ty = P(_th + (0.6 if _k % 2 else -0.6), D_RM)
        _dx, _dy, _dz = _tx - _x, _ty - _y, FL - _z
        _yaw = _m16.degrees(_m16.atan2(-_dx, _dy))
        _pitch = _m16.degrees(_m16.atan2(_dz, _m16.hypot(_dx, _dy)))
        _len = _m16.sqrt(_dx * _dx + _dy * _dy + _dz * _dz)
        p.mesh(BEAM_MESH, (_x, _y, _z), yaw=_yaw, pitch=_pitch, scale=(0.9, _len / 4.795, 0.9), app="lightbeam",
               name="club light beam")
        CLUB16["beams"] += 1
        p.light((_x, _y, _z - 0.2), 2400, _len + 2.0, color=_cols[_k % len(_cols)], spot=True, yaw=_yaw, pitch=_pitch,
                inner=8, outer=16, name="club spot")
        CLUB16["spots"] += 1
        _k += 1
    _th += 2.0
DECOR16["nightclub"] = CLUB16
_log16("nightclub: %(particles)d Pyramid club effects (hologram dance floor, spotlight beams), %(lasers)d laser rigs, "
       "%(beams)d light-beam cones, %(spots)d coloured spots" % CLUB16)

# =============================================================================================== F. the staff area
p.folder("CP Staff area clutter (r16)", "#9AA7B8")
DEC = B + "decoration\\"
MUGS = [DEC + "dining_accessories\\tableware\\tableware_corpo\\tableware_corpo_a_mug_%s.mesh" % c for c in "ab"]
STAPLER = DEC + "tools\\office\\office_tool\\office_tool_a_stapler.mesh"
TAPE = DEC + "tools\\office\\office_tool\\office_tool_b_tape_dispenser.mesh"
COFFEE = DEC + "electronics\\appliances\\coffee_machine\\coffee_machine_d_neokitsch.mesh"
CART = {"path": DEC + "furniture\\industrial\\industrial_cart\\industrial_cart_a.mesh",
        "min": (-0.482, -0.507, -0.002), "max": (0.482, 0.496, 1.241)}
TOWELS = [DEC + "textiles\\bathwear\\towel\\towel_b_folded_pile.mesh", DEC + "textiles\\bathwear\\towel\\towel_c_folded_pile.mesh"]
TOWEL_ROLLS = DEC + "textiles\\bathwear\\towel\\towel_d_roll_pile.mesh"
BOXES = [DEC + "containers\\packaging\\cardboard_box\\cardboard_box_a_closed.mesh",
         DEC + "containers\\packaging\\cardboard_box\\cardboard_box_b_closed.mesh",
         DEC + "containers\\packaging\\cardboard_box\\cardboard_box_02_h.mesh"]
BOX_H = [0.46, 0.426, 0.457]
STAFF16 = {"desk_items": 0, "cabinets": 0, "break_room": 0, "carts": 0, "boxes": 0, "towels": 0}
_rs = _rnd16.Random(1616)
for (_s0, _s1, _kind) in ROOMS:
    _mid16 = (_s0 + _s1) / 2.0
    if _kind == "office":
        # on the desk (its top at 0.81): a mug, a stapler, a tape dispenser
        for _path, _lx, _ly in ((MUGS[0], 0.85, 0.15), (STAPLER, -0.75, 0.2), (TAPE, -0.95, 0.05)):
            _x, _y = local(_mid16, 418.5, _lx, _ly)
            small(_path, (_x, _y, FU + 0.81 + 0.002), _mid16 + 90.0 + _rs.uniform(-30, 30), "default", "office desk item")
            STAFF16["desk_items"] += 1
        # two archive boxes stacked in the corner by the door, against the party wall
        _x, _y = P(_s0 + _m16.degrees(0.42 / 425.6), 425.6)
        if not (_pivot_near(_x, _y, FU, 0.45) or _solid_at(_x, _y, FU + 0.3)):
            _z = FU
            for _bi in (0, 2):
                p.mesh(BOXES[_bi], (_x, _y, _z), yaw=_s0 + 90.0 + _rs.uniform(-6, 6), name="office archive boxes")
                _z += BOX_H[_bi]
                STAFF16["boxes"] += 1
            _d16_add_box(p.box((_x, _y, (FU + _z) / 2.0), (0.6, 0.66, _z - FU), yaw=_s0 + 90.0, name="office archive boxes collision"))
            _note_pivot(_x, _y, FU, "office archive boxes")
            STAFF16["cabinets"] += 1
    elif _kind == "security":
        for _lx in (-0.6, 0.6):
            _x, _y = local(_s0 + 0.25, 422.75, _lx, 0.0)
            small(MUGS[1], (_x, _y, FU + 1.336 + 0.002), _rs.uniform(0, 360), "default_fluid", "security mug")
            STAFF16["desk_items"] += 1
    elif _kind == "meeting":
        for _lx in (-3.0, -1.0, 1.0, 3.0):
            _x, _y = local(_mid16, 419.5, _lx, _rs.choice((-0.35, 0.35)))
            small(MUGS[_rs.randrange(2)], (_x, _y, FU + 0.802 + 0.002), _rs.uniform(0, 360), "default", "meeting mug")
            STAFF16["desk_items"] += 1
    else:   # break room: a coffee machine and mugs on the kitchen counter (bar_run s1-1.6..s1-0.3 at r 425.4)
        _x, _y = P(_s1 - 0.55, 425.62)
        small(COFFEE, (_x, _y, FU + 1.1 + 0.002), _s1 - 0.55 + 90.0 + 180.0, "default", "break room coffee machine")
        STAFF16["break_room"] += 1
        for _k2, _dth in enumerate((-0.95, -1.05, -1.15, -1.25)):
            _x, _y = P(_s1 + _dth, 425.55 + 0.08 * (_k2 % 2))
            small(MUGS[_k2 % 2], (_x, _y, FU + 1.1 + 0.002), _rs.uniform(0, 360), "default", "break room mug")
            STAFF16["break_room"] += 1
# the corridor (r 427-438): a towel cart for the pool deck, towel stacks, boxes of supplies by the end wall
_cart_spots = [(-13.4, 433.2), (-14.2, 433.2), (-15.0, 433.6)]
for _th, _rr in _cart_spots:
    _x, _y = P(_th, _rr)
    _ok, _w = area_clear(_x, _y, _th + 90.0, 0.55, 0.55, FU, step=0.25)
    if not _ok:
        continue
    p.mesh(CART["path"], (_x, _y, FU), yaw=_th + 90.0, name="towel cart")
    _d16_add_box(p.box((_x, _y, FU + 0.62), (0.98, 1.02, 1.24), yaw=_th + 90.0, name="towel cart collision"))
    _note_pivot(_x, _y, FU, "towel cart")
    STAFF16["carts"] += 1
    for _lx, _ly, _path in ((-0.2, -0.2, TOWELS[0]), (0.2, -0.2, TOWELS[1]), (-0.2, 0.22, TOWEL_ROLLS), (0.2, 0.22, TOWELS[0])):
        _px, _py = local(_th, _rr, _lx, _ly)
        small(_path, (_px, _py, FU + 1.241), _th + 90.0, "default", "towel cart towels")
        STAFF16["towels"] += 1
    break
_box_spots = [(-12.35, 436.6), (-12.35, 435.9), (-12.7, 436.6), (-12.35, 435.2)]
for _i, (_th, _rr) in enumerate(_box_spots):
    _x, _y = P(_th, _rr)
    if _pivot_near(_x, _y, FU, 0.45) or _solid_at(_x, _y, FU + 0.3):
        continue
    _z = FU
    for _lvl in range(3 - (_i % 2)):
        _bi = (_i + _lvl) % 3
        p.mesh(BOXES[_bi], (_x, _y, _z), yaw=_th + 90.0 + _rs.uniform(-8, 8), name="supply boxes")
        _z += BOX_H[_bi]
        STAFF16["boxes"] += 1
    _d16_add_box(p.box((_x, _y, (FU + _z) / 2.0), (0.6, 0.66, _z - FU), yaw=_th + 90.0, name="supply boxes collision"))
    _note_pivot(_x, _y, FU, "supply boxes")
DECOR16["staff_area"] = STAFF16
_log16("staff area: %(desk_items)d desk items, %(cabinets)d archive-box stacks in the offices, %(break_room)d break-room pieces, "
       "%(carts)d towel cart with %(towels)d towel stacks, %(boxes)d supply boxes" % STAFF16)

# =============================================================================================== G. the Galleria
p.folder("CP Galleria art (r16)", "#E0B0FF")
GAL16 = {"paintings": 0, "sculptures": 0, "skipped": []}
# the outer wall's face, module by module (its chords stand inside r 290): where a ray from the axis at th meets it
_gal_faces = []
for _o in p.added.values():
    if (_o.get("Name") or "") != "galleria outer wall" or abs(obj_pos(_o)[2] - D2_Z) > 0.05 or obj_tilted(_o):
        continue
    _pos, _yw, _sc = obj_pos(_o), obj_yaw(_o), obj_scale(_o)
    _c, _s = _m16.cos(_m16.radians(_yw)), _m16.sin(_m16.radians(_yw))
    _a = (_pos[0] - _AR_TH * _s, _pos[1] + _AR_TH * _c)                                   # local (0, 0.202)
    _b = (_pos[0] - _AR_LX * _sc[0] * _c - _AR_TH * _s, _pos[1] - _AR_LX * _sc[0] * _s + _AR_TH * _c)
    _gal_faces.append((_a, _b))
assert len(_gal_faces) >= 15, len(_gal_faces)


def _gal_face_at(th):
    """The point where the ray from the axis at th crosses the outer wall's face (None between modules)."""
    dx, dy = _m16.cos(_m16.radians(th)), _m16.sin(_m16.radians(th))
    for a, b in _gal_faces:
        ex, ey = b[0] - a[0], b[1] - a[1]
        den = dx * ey - dy * ex
        if abs(den) < 1e-9:
            continue
        ax, ay = a[0] - CX, a[1] - CY
        t_ = (ax * ey - ay * ex) / den
        u_ = (ax * dy - ay * dx) / den
        if t_ > 0 and -0.001 <= u_ <= 1.001:
            return (CX + dx * t_, CY + dy * t_)
    return None



# what stands or hangs along the outer wall, taken now (the vents went up after the pivot index was made). Meshes of
# known size (the generator's asset tables, models/asset_bounds.json) as their boxes, turned and scaled as they stand
# -- the ad billboards hang 3 to 13 m up with their pivots in the middle, the neon signs are 2.3 m wide: pivots alone
# let r16g hang paintings under the billboards and against a neon. Others by their pivot, with 1 m to spare. And the
# entities (r16e hung a painting behind two vending machines): by pivot, which can stand 0.5 m behind the wall's face.
_GAL_SKIP = ("galleria outer wall", "galleria floor", "galleria ceiling", "galleria walkway light")
_GB16 = dict(ASSET_BOUNDS16)
for _v in list(globals().values()) + list(A.values()):
    if isinstance(_v, dict) and isinstance(_v.get("path"), str) and "min" in _v and "max" in _v:
        _GB16.setdefault(_v["path"], (tuple(_v["min"]), tuple(_v["max"])))
for _k, (_mn, _mx) in _jd16.load(open(_od16.path.join("models", "asset_bounds.json")))["assets"].items():
    _GB16.setdefault(_k, (tuple(_mn), tuple(_mx)))
_GAL_BOX, _GAL_OBJ = [], []       # (world box, name); (pivot, name, extra reach along the wall, reach behind its face)
for _o2 in p.added.values():
    _nm2 = _o2.get("Name") or ""
    _q2 = obj_pos(_o2)
    _r2 = _m16.hypot(_q2[0] - CX, _q2[1] - CY)
    if _nm2 in _GAL_SKIP or not (D2_Z - 1.0 <= _q2[2] <= D2_Z + 15.0) or not (283.0 <= _r2 <= 295.0):
        continue
    _p2 = (_o2.get("Mesh") or {}).get("Path")
    if _p2 in _GB16:
        _GAL_BOX.append((box_world_aabb(_o2, _GB16[_p2][0], _GB16[_p2][1], scale=obj_scale(_o2)), _nm2))
    elif _q2[2] <= D2_Z + 6.0:
        _GAL_OBJ.append((_q2, _nm2, 1.0, -0.4))
for _e2 in p.elements.values():
    _q2 = obj_pos(_e2)
    if _e2["Properties"].get("Kind") == 6 and D2_Z - 0.5 <= _q2[2] <= D2_Z + 6.0 and _m16.hypot(_q2[0] - CX, _q2[1] - CY) >= 283.0:
        _GAL_OBJ.append((_q2, _e2.get("Name") or "entity", 1.1, -1.5))
_GAL_PLACED = []                  # (x, y, width) of the paintings hung so far
GAL_SIDE = 0.8                    # bare wall between a frame and a sign, a screen, a stand beside it (m)
GAL_MIN_GAP = 3.5                 # bare wall between two frames, at least (m)


def _gal_box_in_way(bb, x0, y0, n, t, w, h, zc):
    """Does a world box reach into the frame's space: its width + GAL_SIDE either side, from 0.3 m behind the wall's face
    to 2 m out, from 0.2 m under its bottom edge to 0.3 m over its top?"""
    (x_0, y_0, z_0), (x_1, y_1, z_1) = bb
    if z_1 < zc - h / 2.0 - 0.2 or z_0 > zc + h / 2.0 + 0.3:
        return False
    us, vs = [], []
    for cx_ in (x_0, x_1):
        for cy_ in (y_0, y_1):
            us.append((cx_ - x0) * t[0] + (cy_ - y0) * t[1])
            vs.append((cx_ - x0) * n[0] + (cy_ - y0) * n[1])
    return max(us) >= -w / 2.0 - GAL_SIDE and min(us) <= w / 2.0 + GAL_SIDE and max(vs) >= -0.3 and min(vs) <= 2.0


def _gal_front_solid(x0, y0, n, t, w, h, zc):
    """Anything solid in front of a frame -- a kiosk, a stand, a machine: their collision boxes, sampled over its width
    + 0.2 m either side, 0.25 to 1.4 m out from the wall, from its bottom edge to its top (a bench below is fine).
    (A pivot alone says nothing of size: r16f hung a painting half behind the 5.5 m souvenir kiosk.)"""
    u = -w / 2.0 - 0.2
    while u <= w / 2.0 + 0.2 + 1e-9:
        for v in (0.25, 0.6, 1.0, 1.4):
            for z in (zc - h / 2.0, zc, zc + h / 2.0 - 0.05):
                if _solid_at(x0 + t[0] * u + n[0] * v, y0 + t[1] * u + n[1] * v, z):
                    return True
        u += 0.3
    return False


def _gal_busy(x0, y0, n, t, w, h, zc):
    """What keeps a frame w x h centred zc at (x0, y0) off the wall: something solid in front of it, something standing
    or hung within its width + 0.5 m and 2 m out from the wall, or another of these paintings closer than GAL_MIN_GAP.
    None if the wall is bare there."""
    if _gal_front_solid(x0, y0, n, t, w, h, zc):
        return "solid in front"
    for bb, nm in _GAL_BOX:
        if _gal_box_in_way(bb, x0, y0, n, t, w, h, zc):
            return nm
    for q, nm, extra, behind in _GAL_OBJ:
        dx, dy = q[0] - x0, q[1] - y0
        if abs(dx * t[0] + dy * t[1]) <= w / 2.0 + 0.5 + extra and behind <= dx * n[0] + dy * n[1] <= 2.0:
            return nm
    for px, py, pw in _GAL_PLACED:
        if _m16.hypot(px - x0, py - y0) < (pw + w) / 2.0 + GAL_MIN_GAP:
            return "another painting"
    return None


# r16f: the stretches of bare wall, found by a scan rather than a fixed rhythm (r16e's every-1.9-deg spots left gaps
# and hung frames against the billboards, neons and kiosks). The widest frames first, each stretch shared out evenly,
# then the smaller kinds in what is left. Hung a little lower than elsewhere (centre 1.9 m; the tall ones 2.15 m) so the
# landscape and square ones clear the ad billboards that start 3 m up.
GAL_KINDS = (("land", 1.6, 1.9), ("square", 1.25, 1.9), ("tall", 1.15, 2.15))     # kind, scale, centre over the floor
GAL_TH0, GAL_TH1, GAL_STEP = -104.6, -75.4, 0.05      # the scan along the outer wall (deg; 0.05 deg = 0.25 m)
GAL_GAP = 5.0                                          # bare wall between two frames in one stretch (m)


def _gal_at(th, kind, scale, zc_over):
    """(x0, y0, n, w, h, zc, why): a frame of this kind at th on the outer wall's face, and what is in its way."""
    w, h = FRAME_W[kind] * scale, FRAME_H[kind] * scale
    zc = D2_Z + zc_over
    fp = _gal_face_at(th)
    if fp is None:
        return None, None, None, w, h, zc, "no wall"
    n = (-_m16.cos(_m16.radians(th)), -_m16.sin(_m16.radians(th)))               # inwards, off the outer wall
    return fp[0], fp[1], n, w, h, zc, _gal_busy(fp[0], fp[1], n, tang(th), w, h, zc)


_scan = [GAL_TH0 + i * GAL_STEP for i in range(int(round((GAL_TH1 - GAL_TH0) / GAL_STEP)) + 1)]
for _kind, _scale, _zc_over in GAL_KINDS:
    _free = [_gal_at(_t, _kind, _scale, _zc_over)[6] is None for _t in _scan]
    _runs, _i = [], 0
    while _i < len(_scan):                              # runs of centres where this kind fits
        if not _free[_i]:
            _i += 1
            continue
        _j = _i
        while _j + 1 < len(_scan) and _free[_j + 1]:
            _j += 1
        _runs.append((_scan[_i], _scan[_j]))
        _i = _j + 1
    _w = FRAME_W[_kind] * _scale
    for _a, _b in _runs:
        _span = _m16.radians(_b - _a) * 289.0
        _k = 1 + int(_span // (_w + GAL_GAP))           # as many as the stretch holds, GAL_GAP apart at least
        for _q in range(_k):
            _t = (_a + _b) / 2.0 if _k == 1 else _a + (_b - _a) * _q / (_k - 1)
            _x0, _y0, _n, _w, _h, _zc, _why = _gal_at(_t, _kind, _scale, _zc_over)
            if _why is not None:                        # (a frame just hung in this stretch is closer than allowed)
                continue
            frame_at(_x0, _y0, _n, D2_Z, _kind, _scale, "gold", "W2 Galleria", z_c=_zc)
            _GAL_PLACED.append((_x0, _y0, _w))
            GAL16.setdefault("hung", []).append([round(_x0, 3), round(_y0, 3), round(_w, 3), round(_h, 3),
                                                 round(_zc, 3), [round(_n[0], 4), round(_n[1], 4)]])
            GAL16["paintings"] += 1
# where no frame of any kind fits (for the log): the stretches of wall the scan found taken, by what took them
_prev = None
for _t in _scan:
    _why = _gal_at(_t, "tall", 1.15, 2.15)[6]
    if _why not in (None, "another painting") and _why != _prev:
        GAL16["skipped"].append([round(_t, 2), _why])
    _prev = _why if _why not in (None, "another painting") else None
# sculptures down the middle of the hall, where it is clear
_skeys = ["exotic_a", "crane_a", "arasaka", "organic_b", "exotic_b", "crane_b", "arasaka_a", "organic_a"]
_sk = 0
_th = -102.0
while _th <= -78.0:
    for _rr in (276.0, 277.5, 274.5):
        _x, _y = P(_th, _rr)
        _ok, _why = area_clear(_x, _y, _th + 90.0, 1.4, 1.4, D2_Z, step=0.35)
        if _ok:
            sculpture(_x, _y, D2_Z, _skeys[_sk % len(_skeys)], _th + 90.0, "W2 Galleria")
            for _c in [k for k, c in p.collisions.items() if c.get("Name") == "W2 Galleria sculpture collision"
                       and abs(c["Transform"]["Position"]["X"] - _x) < 0.01 and abs(c["Transform"]["Position"]["Y"] - _y) < 0.01]:
                _d16_add_box(_c)
            _note_pivot(_x, _y, D2_Z, "W2 Galleria sculpture")
            GAL16["sculptures"] += 1
            _sk += 1
            break
    _th += 3.0
DECOR16["galleria"] = GAL16
_kinds16 = {}
for _x0, _y0, _w, _h, _zc, _n in GAL16.get("hung", []):
    _kinds16[_w] = _kinds16.get(_w, 0) + 1
_log16("Galleria: %d paintings on the outer wall's bare stretches (widths %s), the wall taken by: %s; "
       "%d sculptures on plinths" % (GAL16["paintings"], ", ".join("%d x %.2f m" % (v, k) for k, v in sorted(_kinds16.items())),
                                     ", ".join(sorted({b for a, b in GAL16["skipped"]})) or "nothing", GAL16["sculptures"]))
