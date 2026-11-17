# build16_fix (exec'd by build16.py; design frame): the fixes.
p.folder("CP Fixes (r16)", "#FF5A5A")
_NOT_SOLID = ("floor", "ceiling", "roof", "carpet", "runner", "light", "lamp", "strip", "glow", "wall", "glass", "lid",
              "underside", "mat", "water", "rug", "fur", "beam", "rail", "line", "frame", "hull", "cut", "sky", "space")


def _solid_name(n):
    n = (n or "").lower()
    return not any(w in n for w in _NOT_SOLID)


def spot_clear(x, y, F, rad=1.4, ignore_prefix=None):
    """Nothing standing within rad (m) of (x, y) on the floor F: no solid object's pivot (furniture, poles, plants,
    machines) and no collision box reaching into F+0.2..F+2.6 -- floors and ceilings do not count."""
    for o in p.added.values():
        n = o.get("Name") or ""
        if ignore_prefix and n.startswith(ignore_prefix):
            continue
        ox, oy, oz = obj_pos(o)
        if abs(oz - F) < 3.0 and (ox - x) ** 2 + (oy - y) ** 2 < rad * rad and _solid_name(n):
            return False, n
    for e in p.elements.values():
        if e["Properties"].get("Kind") != 6:      # entities only (vending machines, TVs, cars)
            continue
        n = e.get("Name") or ""
        if ignore_prefix and n.startswith(ignore_prefix):
            continue
        ex, ey, ez = obj_pos(e)
        if abs(ez - F) < 3.0 and (ex - x) ** 2 + (ey - y) ** 2 < rad * rad:
            return False, n
    for c in p.collisions.values():
        n = c.get("Name") or ""
        if ignore_prefix and n.startswith(ignore_prefix):
            continue
        for mn, mx in coll_aabb(c):
            if mx[2] < F + 0.2 or mn[2] > F + 2.6:
                continue
            qx, qy = min(max(x, mn[0]), mx[0]), min(max(y, mn[1]), mx[1])
            if (qx - x) ** 2 + (qy - y) ** 2 < rad * rad:
                return False, n
    return True, None


# =============================================================================================== A. two TV poles
# "TVs are inside the bars" and "U2": the U2 pole at -57 deg (r5) stands in the middle of the pool bar build9 put
# there in r11 -- its stand rises out of the back-bar. The L2 pole at -123.5 deg stands in the casino back office (LB),
# against its lounge sofa. Both move to the open floor nearby; the other 51 poles touch nothing (checked offline).
TV_MOVES = [   # name, floor, old (th, r), candidates (th, r) in order of preference, why
    ("U2 tv pole", FU, (-57.0, 428.5), [(-59.4, 431.0), (-60.2, 431.0), (-54.6, 431.0), (-61.0, 429.0)],
     "inside the pool bar's back-bar"),
    ("L2 tv pole", FL, (-123.5, 432.5), [(-120.8, 432.5), (-121.6, 432.0), (-119.6, 431.5)],
     "in the casino back office, against its sofa"),
]
TV_MOVED = []
for _name, _F, (_th0, _r0), _cands, _why in TV_MOVES:
    _x0, _y0 = P(_th0, _r0)
    _gone = 0
    for _tbl in (p.added, p.elements, p.collisions):
        for _k in [k for k, o in _tbl.items() if (o.get("Name") or "").startswith(_name)
                   and (obj_pos(o)[0] - _x0) ** 2 + (obj_pos(o)[1] - _y0) ** 2 < 1.6 ** 2 and abs(obj_pos(o)[2] - _F) < 4.5]:
            p.delete(_k)
            _gone += 1
    assert _gone == 8, (_name, _gone)       # base, mount, frame, 3 TVs, collision, glow
    _tvpick16 = None
    # the preferred spots first, then a scan away from the old spot (deterministic): the first clear one wins
    _scan = list(_cands) + [(_th0 + _sg * 0.4 * _k, _rr) for _k in range(3, 40) for _sg in (1, -1)
                             for _rr in (_r0 + 1.0, _r0, _r0 - 1.0, _r0 + 2.0)]
    for _th, _r in _scan:
        _ok, _what = spot_clear(*P(_th, _r), _F, rad=1.5, ignore_prefix=_name)
        if _ok:
            _tvpick16 = (round(_th, 2), _r)
            break
        if (_th, _r) in _cands:
            _log16("tv pole %s: (%.1f, %.1f) taken by %s" % (_name, _th, _r, _what))
    assert _tvpick16, "no free spot for " + _name
    tv_pole_polar(_tvpick16[0], _tvpick16[1], _F, name=_name)
    TV_MOVED.append({"name": _name, "from": [_th0, _r0], "to": list(_tvpick16), "why": _why, "parts_removed": _gone})
    _log16("%s moved from (%.1f, %.1f) [%s] to (%.1f, %.1f)" % (_name, _th0, _r0, _why, _tvpick16[0], _tvpick16[1]))
R16_LAYOUT["tv_poles"] = TV_MOVED

# =============================================================================================== B. STAFF ONLY on its wall
# r5's plate stood 6.5 m up in the middle of the walkway at -30.6 deg, facing the core: in mid-air, edge-on to anyone
# walking along the ring. The staff section (U5) is entered from U2 through the staff gate at -30 deg (a doorway
# r 420.4..428.6, 6 m high, with a lintel above it): the sign goes on the lintel's U2 face, centred over the doorway.
_old_sign = [k for k, o in p.added.items() if (o.get("Name") or "").startswith("staff only sign ")
             and abs(obj_pos(o)[2] - (FU + 6.5)) < 0.05]
assert len(_old_sign) == 9, len(_old_sign)       # S T A F F O N L Y
for _k in _old_sign:
    p.delete(_k)
_lintel = [o for o in p.added.values() if (o.get("Name") or "") == "staff gate wall lintel"
           and abs(obj_pos(o)[2] - (FU + 6.0)) < 0.05]
assert len(_lintel) == 1, len(_lintel)
SIGN_TH, SIGN_R, SIGN_Z = -30.0, 424.5, FU + 6.25
_gx, _gy = P(SIGN_TH, SIGN_R)
_cw = (_m16.sin(_m16.radians(SIGN_TH)), -_m16.cos(_m16.radians(SIGN_TH)))      # towards U2 (clockwise)
SIGN_OFF = 0.26                                                                   # the lintel is 0.2 m thick
plate_text("STAFF ONLY", _gx + _cw[0] * SIGN_OFF, _gy + _cw[1] * SIGN_OFF, SIGN_Z, SIGN_TH + 180.0, scale=1.8,
           app="moth_bar_red", name="staff only sign")
p.light((_gx + _cw[0] * 1.2, _gy + _cw[1] * 1.2, SIGN_Z - 0.3), 300, 3.0, color=(1.0, 0.2, 0.2), name="staff only sign light")
R16_LAYOUT["staff_sign"] = {"th": SIGN_TH, "r": SIGN_R, "z": SIGN_Z, "offset": SIGN_OFF, "faces": "U2"}
_log16("STAFF ONLY moved from mid-air (-30.6 deg, 6.5 m) onto the staff gate's lintel (-30 deg, %.2f m, facing U2)" % (SIGN_Z - FU))

# =============================================================================================== C. the shuttle cabin
# The passenger cabin was built inside the docked shuttle (the game's int_shuttle_a: hull, frame, shields, wings),
# and the hull's own bulkheads crossed it: from the front rows, looking back, a black bulkhead filled the aisle (the
# mesh is one-sided: from the back rows it does not show). The hull meshes get NCWE cut boxes (as the station's hull
# in build10): everything of theirs inside the cabin -- 0.1 m in from its walls, floor and ceiling -- is removed;
# the hull outside stays as it was.
CAB_CUT = {"x": (SX0 - CAB[1] - 0.1, SX0 - CAB[0] + 0.1), "y": (SY0 - CAB[3] + 0.15, SY0 - CAB[2] - 0.15),
           "z": (SZ0 + 0.02, SZ0 + CABIN_H - 0.02)}
CAB_CUT["x"] = (min(CAB_CUT["x"]), max(CAB_CUT["x"]))
CAB_CUT["x"] = (CAB_CUT["x"][0] + 0.2, CAB_CUT["x"][1] - 0.2)      # inside the front and rear walls
assert abs(CAB_CUT["x"][0] - (-15001.4)) < 0.2 and abs(CAB_CUT["x"][1] - (-14969.6)) < 0.2, CAB_CUT
_cab_c = ((CAB_CUT["x"][0] + CAB_CUT["x"][1]) / 2.0, (CAB_CUT["y"][0] + CAB_CUT["y"][1]) / 2.0,
          (CAB_CUT["z"][0] + CAB_CUT["z"][1]) / 2.0)
_cab_h = ((CAB_CUT["x"][1] - CAB_CUT["x"][0]) / 2.0, (CAB_CUT["y"][1] - CAB_CUT["y"][0]) / 2.0,
          (CAB_CUT["z"][1] - CAB_CUT["z"][0]) / 2.0)


def _r4_16(v):
    v = round(v, 4)
    return 0.0 if v == 0 else v


SHUTTLE_CUT = []
for _k, _o in sorted(p.added.items(), key=lambda kv: kv[1].get("Name") or ""):
    _path = ((_o.get("Mesh") or {}).get("Path") or "")
    if "\\int_shuttle_a\\" not in _path and "int_shuttle_a_" not in _path:
        continue
    assert _o.get("MeshEdit") is None, _o["Name"] + " already carries a mesh edit"
    _pos, _yaw, _sc = obj_pos(_o), obj_yaw(_o), obj_scale(_o)
    assert all(abs(s - 1.0) < 1e-6 for s in _sc), _o["Name"] + ": scaled"
    assert abs(((_yaw - SYAW) + 540.0) % 360.0 - 180.0) < 0.01, (_o["Name"], _yaw)
    # the cabin box in the mesh's own (game) frame, then NCWE's Y-up editor frame (build10's _gtv)
    _dx, _dy, _dz = _cab_c[0] - _pos[0], _cab_c[1] - _pos[1], _cab_c[2] - _pos[2]
    _c, _s = _m16.cos(_m16.radians(-_yaw)), _m16.sin(_m16.radians(-_yaw))
    _lx, _ly = _dx * _c - _dy * _s, _dx * _s + _dy * _c
    _view = _gtv((_lx, _ly, _dz))
    _hx = abs(_cab_h[0] * _c) + abs(_cab_h[1] * _s)
    _hy = abs(_cab_h[0] * _s) + abs(_cab_h[1] * _c)
    _o["MeshEdit"] = {"Id": _k, "Name": _o["Name"], "Source": dict(_o["Mesh"]), "SourceFingerprint": None,
                      "Ops": [{"op": "cut", "Center": {"X": _r4_16(_view[0]), "Y": _r4_16(_view[1]), "Z": _r4_16(_view[2])},
                               "Rotation": {"IsIdentity": True, "X": 0.0, "Y": 0.0, "Z": 0.0, "W": 1.0},
                               "HalfSize": {"X": _r4_16(_hx), "Y": _r4_16(_cab_h[2]), "Z": _r4_16(_hy)},
                               "Jambs": False}],
                      "AllLods": True}
    SHUTTLE_CUT.append(_o["Name"])
assert len(SHUTTLE_CUT) >= 4, SHUTTLE_CUT
R16_LAYOUT["shuttle_cut"] = {"box": CAB_CUT, "meshes": SHUTTLE_CUT}
_log16("shuttle cabin: %d hull meshes cut inside x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (
    len(SHUTTLE_CUT), CAB_CUT["x"][0], CAB_CUT["x"][1], CAB_CUT["y"][0], CAB_CUT["y"][1], CAB_CUT["z"][0], CAB_CUT["z"][1]))

# =============================================================================================== D. glass and metal at the lift landings
# The owner: "every lift level gets glass and metallic walls", and for what that means, "open sides at the landings".
# (r16's first look at the landings, offline, had the wall module the wrong way round and saw open strips beside every
# door. In the editor the faces are closed: the walls are there, with their collision. What is true: every landing
# face is the same plain dark panel, and the core's two shafts are a single skin of panels facing out -- from inside
# a shaft you look straight through its walls.)
# Now at every landing of every lift whose shaft is built of Arasaka panels (the Grand Lift, the North Lift, the two
# north spoke lifts, the south spoke lift; the ring elevators already run in glass), the face either side of the door,
# from the floor to the top of the door opening, is glass in a metal frame: the panels there are cut out (the rows
# above and below stay), glass panes go in flush with the face (the face's collision stays, so the glass is solid),
# dark metal posts stand at their edges and between them with a glowing line down each, a kick plate runs under them
# and a light inside the shaft shows the lift's car through them. The call panel's column stays as it was. So that the
# glass looks into a shaft, not through it, the core's shafts get their inside skin (every panel twinned facing in, as
# build7's single shafts have) and glowing lines up their four inside corners. Then, at every landing, the floor in
# front of the door is checked for edges into a drop (walkable.py, the closed door counted as solid): small holes
# are plugged, anything bigger is reported.
import walkable as _wk16

p.folder("CP Lift landings (r16)", "#9AD7FF")
D_KICK, D_POST_W, D_POST_D, D_PANE_MAX = 0.15, 0.10, 0.24, 1.6
D_MIN_ZONE = 0.25                 # narrower than this between two cuts: a metal post fills it
D_HOLE_MAX = 2.0                  # a void (m^2) fully ringed by floor and walls is plugged; anything else is reported
_AR = A["AR_WALL"]
_AR_LX, _AR_TH, _AR_H = -_AR["min"][0], _AR["max"][1], _AR["max"][2] - _AR["min"][2]


def _yaw_of(nrm):
    return _m16.degrees(_m16.atan2(nrm[1], nrm[0])) - 90.0


def _piece_span(o, fl, d):
    """A wall module's span along a face (u from fl along the unit d) and its z range."""
    yaw, sc, pos = obj_yaw(o), obj_scale(o), obj_pos(o)
    c, s = _m16.cos(_m16.radians(yaw)), _m16.sin(_m16.radians(yaw))
    us = [((pos[0] + lx * c) - fl[0]) * d[0] + ((pos[1] + lx * s) - fl[1]) * d[1] for lx in (-_AR_LX * sc[0], 0.0)]
    return (min(us), max(us)), (pos[2], pos[2] + _AR_H * sc[2])


def _cut_copy(o, z_a, z_b):
    """The same module cut to z_a..z_b (x, y, yaw, width, appearance and name kept)."""
    pos, sc = obj_pos(o), obj_scale(o)
    return p.mesh(o["Mesh"]["Path"], (pos[0], pos[1], z_a), yaw=obj_yaw(o), scale=(sc[0], sc[1], (z_b - z_a) / _AR_H),
                  app=o["Mesh"].get("Appearance") or "default", name=o.get("Name"))


def _spec(label, fl, fr, nrm, doors, panels, outer, inner, door_half):
    dx, dy = fr[0] - fl[0], fr[1] - fl[1]
    Lf = _m16.hypot(dx, dy)
    return {"label": label, "fl": fl, "fr": fr, "n": nrm, "d": (dx / Lf, dy / Lf), "L": Lf, "doors": doors,
            "panels": panels, "outer": outer, "inner": inner, "door_half": door_half}


def _lift_face(L, outer, inner):
    ox = SHAFT_C + SHAFT_T
    xl, xr, yf = L["minx"] - ox, L["maxx"] + ox, L["wall_y"] - FRONT_OUT
    fl, fr = lw(L, xl, yf), lw(L, xr, yf)
    nrm = lw({"x": 0.0, "y": 0.0, "yaw": L["yaw"]}, 0.0, -1.0)
    return _spec(L["name"], fl, fr, nrm, [(L["door_c"] - xl, L["door_w"], L["door_h"], L["stops"])],
                 panel_windows(L, fl, fr), outer, inner, (L["door_w"] - 0.1) / 2.0)


_N1, _N2 = LIFTS["North spoke lift 1"], LIFTS["North spoke lift 2"]
_nb_fl, _nb_fr = (NB_X0, NB_YF), (NB_X1, NB_YF)
LANDING_FACES = [
    _lift_face(GLL, ["Grand Lift shaft front"], []),
    _lift_face(NLL, ["North Lift shaft front"], []),
    _spec("North spoke lifts", _nb_fl, _nb_fr, (0.0, -1.0),
          [(door_point(_N1)[0] - NB_X0, _N1["door_w"], _N1["door_h"], _N1["stops"]),
           (door_point(_N2)[0] - NB_X0, _N2["door_w"], _N2["door_h"], _N2["stops"])],
          panel_windows(_N1, _nb_fl, _nb_fr) + panel_windows(_N2, _nb_fl, _nb_fr),
          ["north spoke lifts front"], ["north spoke lifts front inside"], (_N1["door_w"] - 0.1) / 2.0),
    _lift_face(LIFTS["Spoke lift"], ["Spoke lift shaft front"], ["Spoke lift shaft front inside"]),
]
assert all(abs(F_["n"][0]) < 1e-6 or abs(F_["n"][1]) < 1e-6 for F_ in LANDING_FACES), "a face not on the axes"

LANDINGS16 = []
_pieces_cut = _pieces_back = 0


def landing_glass16(F_, only=None, out=None):
    """The glass, posts and lights either side of the doors of one lift face: at every stop (r16), or only at the
    stops in `only` (r18: the Grand Lift's maintenance stop). Records go to `out` (default LANDINGS16).
    Returns (wall modules cut, cut copies put back above/below)."""
    out = LANDINGS16 if out is None else out
    n_cut = n_back = 0
    fl, d, nrm, Lf = F_["fl"], F_["d"], F_["n"], F_["L"]
    at = lambda u, fl=fl, d=d: (fl[0] + d[0] * u, fl[1] + d[1] * u)
    holes = [(u - w / 2.0 - SHAFT_GAP, u + w / 2.0 + SHAFT_GAP) for u, w, h, zs in F_["doors"]]
    holes += [(u - (w + 2.0 * SHAFT_GAP) / 2.0, u + (w + 2.0 * SHAFT_GAP) / 2.0) for u, w, h, zs in F_["panels"]]
    cuts = sorted({0.0, Lf} | {max(0.0, min(Lf, v)) for hl in holes for v in hl})
    zones, slivers = [], []
    for ua, ub in zip(cuts, cuts[1:]):
        um = (ua + ub) / 2.0
        if ub - ua < 0.005 or any(a_ <= um <= b_ for a_, b_ in holes):
            continue
        (zones if ub - ua >= D_MIN_ZONE else slivers).append((ua, ub))
    names_out, names_in = set(F_["outer"]), set(F_["inner"])
    face_pieces = [(k, o) for k, o in p.added.items() if (o.get("Name") or "") in (names_out | names_in)
                   and (o.get("Mesh") or {}).get("Path") == _AR["path"]]
    stops = sorted({z for u, w, h, zs in F_["doors"] for z in zs})
    if only is not None:          # r18: one new stop of a face dressed after the fact
        stops = [z for z in stops if any(abs(z - q) < 1e-6 for q in only)]
        assert len(stops) == len(only), (F_["label"], only, stops)
    door_h = max(h for u, w, h, zs in F_["doors"])
    band_h = door_h + SHAFT_GAP
    for z0 in stops:
        z1 = z0 + band_h
        rec = {"lift": F_["label"], "z": z0, "band": [z0, round(z1, 3)], "zones": [], "slivers": [], "cut": 0,
               "panes": 0, "posts": 0, "lights": 0, "door_edge_posts": 0}
        for ua, ub in zones:
            hit = []
            for k, o in face_pieces:
                if k not in p.added:
                    continue
                (pa_, pb_), (za, zb) = _piece_span(o, fl, d)
                if pa_ >= ua - 0.03 and pb_ <= ub + 0.03 and za < z1 - 0.01 and zb > z0 + 0.01:
                    hit.append((k, o, za, zb, (o.get("Name") or "") in names_out))
            outer_hit = [h_ for h_ in hit if h_[4]]
            assert outer_hit, "%s %.2f: no wall in the zone %.2f..%.2f" % (F_["label"], z0, ua, ub)
            for k, o, za, zb, _out in hit:
                if za < z0 - 0.01:
                    _cut_copy(o, za, z0)
                    n_back += 1
                if zb > z1 + 0.01:
                    _cut_copy(o, z1, zb)
                    n_back += 1
                p.delete(k)
                rec["cut"] += 1
            n_cut += len(hit)
            # glass panes over a kick plate, flush with the face (its collision box stays)
            n_p = max(1, int(_m16.ceil((ub - ua) / D_PANE_MAX - 1e-9)))
            w_p = (ub - ua) / n_p
            for j in range(n_p):
                chord_wall(at(ua + w_p * j), at(ua + w_p * (j + 1)), z0 + D_KICK, [(GLASS, band_h - D_KICK)], nrm,
                           name=F_["label"] + " landing glass", collision=False)
            chord_wall(at(ua), at(ub), z0, [(_AR, D_KICK)], nrm, name=F_["label"] + " landing glass kick plate",
                       collision=False)
            rec["panes"] += n_p
            # the frame: posts at the ends (kept inside the zone) and between the panes, a glowing line down each --
            # (r20) but not at an end that is a landing door's edge: the door's own surround stands there (build20)
            door_edges = [v for u_, w_, h_, zs_ in F_["doors"] for v in (u_ - w_ / 2.0 - SHAFT_GAP, u_ + w_ / 2.0 + SHAFT_GAP)]
            for j in range(n_p + 1):
                u = ua + w_p * j
                if j in (0, n_p) and any(abs(u - e_) < 0.002 for e_ in door_edges):
                    rec["door_edge_posts"] += 1          # (the door's jamb, build20, stands where this post stood)
                    continue
                if j == 0:
                    u += D_POST_W / 2.0
                elif j == n_p:
                    u -= D_POST_W / 2.0
                q = at(u)
                xy_put(PILASTER, q[0], q[1], z0, yaw=_yaw_of(nrm), scale=(D_POST_W / 1.04, D_POST_D / 2.004, band_h / 4.001),
                       name=F_["label"] + " landing glass post")
                g = (q[0] + nrm[0] * (D_POST_D / 2.0 + 0.005), q[1] + nrm[1] * (D_POST_D / 2.0 + 0.005))
                xy_put(ARA_GLOW, g[0], g[1], z0 + D_KICK, yaw=_yaw_of(nrm), scale=(0.02, 0.1, (band_h - D_KICK - 0.05) / 8.0),
                       anchor=(-1.5, 0.2, 0.0), app="emissive", name=F_["label"] + " landing glass trim")
                rec["posts"] += 1
            if ub - ua > 1.0:
                m_ = at((ua + ub) / 2.0)
                p.light((m_[0] - nrm[0] * 0.7, m_[1] - nrm[1] * 0.7, z0 + 2.0), 260, 4.5, temp=6000,
                        name=F_["label"] + " shaft landing light")
                rec["lights"] += 1
            qa_, qb_ = at(ua), at(ub)
            rec["zones"].append([round(ua, 3), round(ub, 3), [round(qa_[0], 3), round(qa_[1], 3)], [round(qb_[0], 3), round(qb_[1], 3)]])
        for ua, ub in slivers:          # a slit between two cuts: one metal post fills it over the band
            q = at((ua + ub) / 2.0)
            xy_put(PILASTER, q[0], q[1], z0, yaw=_yaw_of(nrm), scale=((ub - ua + 0.04) / 1.04, D_POST_D / 2.004, band_h / 4.001),
                   name=F_["label"] + " landing glass post")
            rec["slivers"].append([round(ua, 3), round(ub, 3)])
            rec["posts"] += 1
        out.append(rec)
    return n_cut, n_back


for F_ in LANDING_FACES:
    _c16, _b16 = landing_glass16(F_)
    _pieces_cut += _c16
    _pieces_back += _b16

# the core's shafts: their inside skin and glowing inside corners
INSIDE16 = {}
for _nm in ("Grand Lift", "North Lift"):
    _sh = SHAFTS[_nm]
    _names = {_nm + " shaft front", _nm + " shaft side", _nm + " shaft back"}
    assert not any((o.get("Name") or "") == _nm + " shaft inside" for o in p.added.values()), "inside skin twice"
    _src = [o for o in p.added.values() if (o.get("Name") or "") in _names and (o.get("Mesh") or {}).get("Path") == _AR["path"]]
    for o in _src:
        _yaw, _sc, _pos = obj_yaw(o), obj_scale(o), obj_pos(o)
        _c, _s = _m16.cos(_m16.radians(_yaw)), _m16.sin(_m16.radians(_yaw))
        _lx, _ly = -_AR_LX * _sc[0], _AR_TH * _sc[1]
        # the same slab turned round: its finished side on the shaft's inside
        p.mesh(_AR["path"], (_pos[0] + _lx * _c - _ly * _s, _pos[1] + _lx * _s + _ly * _c, _pos[2]), yaw=_yaw + 180.0,
               scale=_sc, app=o["Mesh"].get("Appearance") or "default", name=_nm + " shaft inside")
    _c4 = _sh["corners"]
    _faces = []
    _ccx = sum(q[0] for q in _c4.values()) / 4.0
    _ccy = sum(q[1] for q in _c4.values()) / 4.0
    for _pa, _pb in ((_c4["fl"], _c4["fr"]), (_c4["fr"], _c4["br"]), (_c4["br"], _c4["bl"]), (_c4["bl"], _c4["fl"])):
        _mx, _my = (_pa[0] + _pb[0]) / 2.0, (_pa[1] + _pb[1]) / 2.0
        _ln = _m16.hypot(_mx - _ccx, _my - _ccy)
        _faces.append((_pa, _pb, ((_mx - _ccx) / _ln, (_my - _ccy) / _ln)))     # outward normal of the face
    _nseg = max(1, int(_m16.ceil((_sh["z1"] - _sh["z0"]) / GLOW_SEG - 1e-9)))
    _hseg = (_sh["z1"] - _sh["z0"]) / _nseg
    _lines = 0
    for _pa, _pb, _no in _faces:
        _dx, _dy = _pb[0] - _pa[0], _pb[1] - _pa[1]
        _lf = _m16.hypot(_dx, _dy)
        _du = (_dx / _lf, _dy / _lf)
        _ni = (-_no[0], -_no[1])
        for _u in (_AR_TH + 0.11, _lf - _AR_TH - 0.11):
            _x = _pa[0] + _du[0] * _u + _ni[0] * (_AR_TH + 0.05)
            _y = _pa[1] + _du[1] * _u + _ni[1] * (_AR_TH + 0.05)
            for _k in range(_nseg):
                xy_put(ARA_GLOW, _x, _y, _sh["z0"] + _hseg * _k, yaw=_yaw_of(_ni), scale=(0.06, 0.25, _hseg / 8.0),
                       anchor=(-1.5, 0.2, 0.0), app="emissive", name=_nm + " shaft inside corner light")
                _lines += 1
    INSIDE16[_nm] = {"skin": len(_src), "corner_lights": _lines}

# the floor in front of every landing door: edges into a drop
_boxes16 = _wk16.boxes_of(p.collisions.values())
_plugged = _open = 0
for F_ in LANDING_FACES:
    for u, w, h, zs in F_["doors"]:
        dxy = (F_["fl"][0] + F_["d"][0] * u, F_["fl"][1] + F_["d"][1] * u)
        for z0 in zs:
            res = _wk16.audit_landing(_boxes16, dxy, F_["n"], z0, F_["door_half"])
            rec = next(r for r in LANDINGS16 if r["lift"] == F_["label"] and abs(r["z"] - z0) < 1e-6)
            rec.setdefault("floor", []).append({"door": [round(dxy[0], 4), round(dxy[1], 4)], "normal": list(F_["n"]),
                                                "door_half": F_["door_half"], "reachable": res["reachable"],
                                                "start": res["start"]})
            assert res["start"] == "floor", "%s %.2f: no floor in front of the door (%s)" % (F_["label"], z0, res["start"])
            for g in res["edges"]:
                if not g["open"] and g["area"] <= D_HOLE_MAX:
                    p.box_minmax((g["x"][0] - 0.05, g["y"][0] - 0.05, z0 - 0.3), (g["x"][1] + 0.05, g["y"][1] + 0.05, z0),
                                 name=F_["label"] + " landing floor patch collision")
                    rec.setdefault("plugged", []).append(g)
                    _plugged += 1
                else:
                    rec.setdefault("open", []).append(g)
                    _open += 1
                    _log16("OPEN EDGE at %s %.2f: x %.2f..%.2f y %.2f..%.2f (%.2f m2, open %s)" % (
                        F_["label"], z0, g["x"][0], g["x"][1], g["y"][0], g["y"][1], g["area"], g["open"]))
R16_LAYOUT["landings"] = LANDINGS16
R16_LAYOUT["shaft_inside"] = INSIDE16
_log16("lift landings: %d landings, %d glass zones (%d panes, %d posts), %d slivers posted, %d wall modules cut (%d "
       "put back above/below), shaft insides %s, %d floor holes plugged, %d open edges" % (
           len(LANDINGS16), sum(len(r["zones"]) for r in LANDINGS16), sum(r["panes"] for r in LANDINGS16),
           sum(r["posts"] for r in LANDINGS16), sum(len(r["slivers"]) for r in LANDINGS16), _pieces_cut, _pieces_back,
           INSIDE16, _plugged, _open))
p.folder("CP Fixes (r16)", "#FF5A5A")

# =============================================================================================== E. runners to the promenades
# r13 put a red runner down every walkway and bridge from the lifts' landing mats; r14's three penthouse bridges and
# r15's Staff Residences bridge came later and had none. Each now gets one, from the rotunda's mouth (the North Lift's
# landing mat) to its promenade's carpet ring.
p.folder("CP Red runners (r13)", "#C0182C")
_h16 = RUN_W / 2.0
_ph_carpet_r = 226.2               # the penthouse promenade's carpet ring: r 226.2..227.8 (build13)
_sr_carpet_r = 38.2                # the staff promenade's carpet ring: r 38.2..39.8 (build14_staff)
_yn = CY + _m16.sqrt(_ph_carpet_r ** 2 - (XC - CX) ** 2) + 0.05
_xe = CX + _m16.sqrt(_ph_carpet_r ** 2 - (-5000.0 - CY) ** 2) + 0.05
_xw = CX - _m16.sqrt(_ph_carpet_r ** 2 - (-5000.0 - CY) ** 2) - 0.05
_ysr = CY + _m16.sqrt(_sr_carpet_r ** 2 - ((XB0 + XB1) / 2.0 - CX) ** 2) + 0.05
_mew = (MOUTH_EW[0] + MOUTH_EW[1]) / 2.0
RUN16 = [
    runner(XC - _h16, XC + _h16, DK_Y1, _yn, PH_F1, "Bridge to the Penthouses red runner"),
    runner(DK_X1, _xe, _mew - _h16, _mew + _h16, PH_F1, "East bridge red runner"),
    runner(_xw, DK_X0, _mew - _h16, _mew + _h16, PH_F1, "West bridge red runner"),
    runner((XB0 + XB1) / 2.0 - _h16, (XB0 + XB1) / 2.0 + _h16, NL_MAT_Y, _ysr, SR_F1, "Staff Residences bridge red runner"),
]
R16_LAYOUT["runners"] = RUNS[-4:]
_log16("runners: 4 bridges, %d tiles" % sum(RUN16))
p.folder("CP Fixes (r16)", "#FF5A5A")
