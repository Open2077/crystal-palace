# build37_frames.py (r37; exec'd by build5.py after build37_dj.py, before the shift -- design frame): EVERY OPENING
# FRAMED. The owner (2026-12-02): "fix all the edges around the whole crystal palace map some entrances and elevators for
# example the frame around it isnt properly structured often looking slopy or outright unpolished and rushed fix it needs
# to look perfect from all angles do a palace wide sweep for this issue and resolve everywhere".
#
# What was there: a lift landing's frame stacked from game pillars and wall modules scaled into slabs (r20's jambs, head
# and architrave, r22's portal columns and lintel, build7's glowing door posts -- the pillar's bevels squashed, faces
# fighting where two met); the palace's walls thin panels, so a door's own 0.53 m frame poked out of them both sides and
# its leaves slid through the wall beside it; the penthouses' and NCART halls' doors flanked by loose pylons at odd
# angles; storefront glass stacked so its frames made a dark bar floating across at the door's head.
#
# What is there now -- one model per opening, made for it (models/m_trim.py; this round writes their sizes to
# models/trim_spec.json, NCWE imports them, models/ids.json names them):
#   * every lift landing of every lift in every project (the core's lifts, the spoke and ring lifts, NCART's 24, the
#     opera's two, the Palace Core's): a surround hugging the landing door (reveal, chamfered architrave with a light
#     groove, threshold); the common lift's call panel framed in its widened jamb (a lit window). r20's jambs, head,
#     architrave and light lines and build7's door posts are gone where it stands.
#   * the Grand, North and West Lifts' portals: one model per landing's shape (the same columns' places, the same
#     collision), chamfered columns with a light line, a lintel with a recessed sign band (the letters stay in front),
#     a cove light. r22's pillar columns, wall-module lintel and light line are gone.
#   * every doorway with a sliding door (r17: embedded and narrow): a portal block that makes the wall thick round the
#     door (0.60 / 0.30 m), pockets either side for the leaves (cut short by anything standing there: another wall, a
#     piece of furniture, the next door's portal), a head block under the ceiling, light grooves on both faces, kick
#     plates; collision on the pockets. Small things on the wall there (room numbers, signs, letters, towel bars) move
#     onto the portal's face; the penthouses' and NCART halls' pylons go.
#   * every storefront: a deep surround (its lining behind the leaves' track), a transom rail at the door's head over the
#     stacked glass's frames, mullions beside the door, kick rails.
#   * every lift's shaft: the wall module's strips (its ledge and brackets squashed into odd bits round the landing doors)
#     take a plain panel of the same box, face and scale (dark seams at its top and bottom edges).
# Every opening is recorded (R37_LAYOUT["frames"]); world_checks.py checks them. Placed in each opening's own project,
# the doors' and storefronts' in the lights project (the main project is near NCWE's 64 MiB).
import collections as _c37f
import hashlib as _h37f
import json as _j37f
import math as _m37f
import os as _o37f
import re as _re37f

R37_LAYOUT = globals().get("R37_LAYOUT") or {}
F37 = {"lifts": [], "portals": [], "doors": [], "stores": [], "deleted": _c37f.Counter(), "moved": [], "removed": [],
       "pockets_cut": _c37f.Counter(), "skipped": _c37f.Counter()}
SPEC37 = {}


def _log37f(msg):
    print("build37: frames: " + msg)


def _key37(kind, params):
    """A model's key: its kind and the hash of its rounded sizes (the same sizes share one model)."""
    txt = _j37f.dumps({k: v for k, v in sorted(params.items())}, sort_keys=True)
    key = "cp_trim_%s_%s" % (kind, _h37f.sha1(txt.encode("utf-8")).hexdigest()[:6])
    if key not in SPEC37:
        SPEC37[key] = dict(params, kind=kind, key=key)
    return key


def _r3(v):
    return round(float(v), 3)


def _yaw_out37(n):
    return _m37f.degrees(_m37f.atan2(n[1], n[0])) - 90.0


PROJECTS37F = [("main", p)] + [(nm_, pj_) for nm_, pj_ in (("ncart", globals().get("NCART_P")), ("theater", globals().get("THEATER_P")),
                                                            ("casino", globals().get("CASINO_P"))) if pj_ is not None]
LIGHT_OF37 = {"Grand Lift": "cyan", "North Lift": "violet", "West Lift": "cyan", "Opera East lift": "warm",
              "Opera West lift": "warm", "Palace Core lift": "warm"}


def _near37(prj, names, xy, z0, z1, r):
    """The ids of prj's meshes named in `names` within r (plan) of xy, their z in z0..z1."""
    out = []
    for k_, o_ in prj.added.items():
        if (o_.get("Name") or "") not in names:
            continue
        q_ = o_["Transform"]["Position"]
        if z0 <= q_["Z"] <= z1 and _m37f.hypot(q_["X"] - xy[0], q_["Y"] - xy[1]) <= r:
            out.append(k_)
    return out


# ================================================================================================ 1. lift landings
_lift_n37 = 0
for _pn, _prj in PROJECTS37F:
    for _e in list(_prj.d["Changes"]["Elevators"].values()):
        _L = lift_info(_e)
        _typ = _e.get("Type")
        _n = lw({"x": 0.0, "y": 0.0, "yaw": _L["yaw"]}, 0.0, -1.0)
        _t = (-_n[1], _n[0])                                    # the lift's local +x
        _dxy = door_point(_L)
        _a = _L["door_w"] / 2.0 + SHAFT_GAP
        _top = _L["door_h"] + SHAFT_GAP
        _depth = _L["door_face_y"] - (_L["wall_y"] - FRONT_OUT)
        _u_panel = panel_x(_L) - _L["door_c"]
        _col = LIGHT_OF37.get(_L["name"], "cyan")
        _params = {"a": _r3(_a), "top": _r3(_top), "depth": _r3(_depth), "door_half": _r3(_L["door_w"] / 2.0), "light": _col}
        if abs(_u_panel) - PANEL_WIN_W / 2.0 < _a + 0.15 + 0.02:      # the call panel inside the surround's reach
            _params.update({"panel": _r3(-_u_panel), "panel_w": PANEL_WIN_W, "panel_h": PANEL_WIN_H, "panel_z": PANEL_Z,
                            "panel_back": _r3(FRONT_OUT)})
        _key = _key37("lift", _params)
        _old = (_L["name"] + " landing door jamb", _L["name"] + " landing door head", _L["name"] + " landing door architrave",
                _L["name"] + " landing door light line", _L["name"] + " door post")
        _yaw = _yaw_out37(_n)
        for _z in _L["stops"]:
            _gone = _near37(_prj, set(_old), _dxy, _z - 0.3, _z + _L["door_h"] + 1.2, _a + 1.6)
            for _k in _gone:
                F37["deleted"][_prj.added[_k].get("Name").replace(_L["name"] + " ", "")] += 1
                _prj.delete(_k)
            _oid = _prj.mesh(custom29(_key), (_dxy[0], _dxy[1], _z), yaw=_yaw, name=_L["name"] + " landing frame (r37)")
            F37["lifts"].append({"project": _pn, "lift": _L["name"], "type": _typ, "z": _r3(_z), "x": _r3(_dxy[0]),
                                 "y": _r3(_dxy[1]), "front": [_r3(_n[0]), _r3(_n[1])], "yaw": _r3(_yaw), "model": _key,
                                 "removed": len(_gone), "panel": _params.get("panel"), "id": _oid})
            _lift_n37 += 1
_log37f("%d lift landings framed (%s); removed %s" % (_lift_n37, dict(_c37f.Counter((r_["project"], r_["type"]) for r_ in F37["lifts"])),
                                                     dict(F37["deleted"])))

# ================================================================================================ 2. the lifts' portals
_PIL37 = PILASTER["path"]
_portal_n37 = 0
for _pn, _prj in PROJECTS37F:
    for _e in list(_prj.d["Changes"]["Elevators"].values()):
        _L = lift_info(_e)
        _n = lw({"x": 0.0, "y": 0.0, "yaw": _L["yaw"]}, 0.0, -1.0)
        _t = (-_n[1], _n[0])
        _dxy = door_point(_L)
        _yaw = _yaw_out37(_n)
        for _z in _L["stops"]:
            _cols = [k_ for k_ in _near37(_prj, {_L["name"] + " portal column"}, _dxy, _z - 0.3, _z + 0.3, 7.0)
                     if _prj.added[k_]["Mesh"]["Path"] == _PIL37]
            if not _cols:
                continue
            _lints = _near37(_prj, {_L["name"] + " portal lintel"}, _dxy, _z, _z + 8.0, 9.0)
            _lines = _near37(_prj, {_L["name"] + " portal light line"}, _dxy, _z, _z + 8.0, 7.0)
            cols_u, H = [], None
            for k_ in _cols:
                o_ = _prj.added[k_]
                q_, sc_ = obj_pos(o_), obj_scale(o_)
                uc_ = (q_[0] - _dxy[0]) * _t[0] + (q_[1] - _dxy[1]) * _t[1]
                w_ = sc_[0] * 1.04
                cols_u.append((uc_ - w_ / 2.0, uc_ + w_ / 2.0))
                H = sc_[2] * 4.001
                D = sc_[1] * 2.004
            # the lintel's span and its underside, from its wall modules (their ends along the face)
            us_, zs_ = [], []
            for k_ in _lints:
                o_ = _prj.added[k_]
                q_, sc_, yw_ = obj_pos(o_), obj_scale(o_), obj_yaw(o_)
                mlen_ = -A["AR_WALL"]["min"][0] * sc_[0]
                c_, s_ = _m37f.cos(_m37f.radians(yw_)), _m37f.sin(_m37f.radians(yw_))
                for lx_ in (-mlen_, 0.0):
                    ex_, ey_ = q_[0] + lx_ * c_, q_[1] + lx_ * s_
                    us_.append((ex_ - _dxy[0]) * _t[0] + (ey_ - _dxy[1]) * _t[1])
                zs_.append(q_[2])
            span = (min(us_ + [c_[0] for c_ in cols_u]), max(us_ + [c_[1] for c_ in cols_u]))
            lint0 = (min(zs_) - _z) if zs_ else (_L["door_h"] + 0.3)
            # the model's x mirrors the lift's u (its +y is out of the doors)
            params = {"cols": sorted([[_r3(-b_), _r3(-a_)] for a_, b_ in cols_u]), "span": [_r3(-span[1]), _r3(-span[0])],
                      "H": _r3(H), "lint0": _r3(lint0), "depth": _r3(D), "light": LIGHT_OF37.get(_L["name"], "cyan")}
            key = _key37("portal", params)
            for k_ in _cols + _lints + _lines:
                F37["deleted"][_prj.added[k_].get("Name").replace(_L["name"] + " ", "")] += 1
                _prj.delete(k_)
            oid = _prj.mesh(custom29(key), (_dxy[0], _dxy[1], _z), yaw=_yaw, name=_L["name"] + " portal (r37)")
            F37["portals"].append({"project": _pn, "lift": _L["name"], "z": _r3(_z), "x": _r3(_dxy[0]), "y": _r3(_dxy[1]),
                                   "front": [_r3(_n[0]), _r3(_n[1])], "yaw": _r3(_yaw), "model": key, "cols": params["cols"],
                                   "span": params["span"], "H": params["H"], "lint0": params["lint0"], "id": oid})
            _portal_n37 += 1
_log37f("%d lift portals rebuilt (%s)" % (_portal_n37, dict(_c37f.Counter(r_["lift"] for r_ in F37["portals"]))))


# ================================================================================================ 2b. the landings' glass posts
# r16's posts between a landing's glass panes (a pillar squashed into a 0.10 m slab) and the glowing line on each: one
# mullion made for it now, scaled along its height only, its light line in its face
_MUL_KEY37 = _key37("mullion", {"w": 0.10, "d": 0.24, "light": "cyan"})
_ARA_GLOW37 = ARA_GLOW["path"]
_mul_n37 = 0
for _pn, _prj in PROJECTS37F:
    _trims = [(k_, o_) for k_, o_ in _prj.added.items() if (o_.get("Name") or "").endswith(" landing glass trim")
              and o_["Mesh"]["Path"] == _ARA_GLOW37]
    for _k, _o in list(_prj.added.items()):
        if not (_o.get("Name") or "").endswith(" landing glass post") or _o["Mesh"]["Path"] != _PIL37:
            continue
        q_, sc_, yw_ = obj_pos(_o), obj_scale(_o), obj_yaw(_o)
        w_, h_ = sc_[0] * 1.04, sc_[2] * 4.001
        oid = _prj.mesh(custom29(_MUL_KEY37), q_, yaw=yw_, scale=(w_ / 0.10, sc_[1] * 2.004 / 0.24, h_),
                        name=_o.get("Name").replace(" landing glass post", " landing glass mullion (r37)"))
        F37["deleted"]["landing glass post"] += 1
        _prj.delete(_k)
        _mul_n37 += 1
    for _k, _o in _trims:
        if _k in _prj.added:
            F37["deleted"]["landing glass trim"] += 1
            _prj.delete(_k)
_log37f("%d landing glass posts made mullions (their glowing trims in them)" % _mul_n37)
F37["mullions"] = _mul_n37

# ================================================================================================ 3. the doors' portals
class _OB37(object):
    """An oriented box: centre (x, y, z), yaw (degrees), half extents (hx, hy, hz)."""

    def __init__(self, name, c, yaw, he, kind="box", oid=None):
        self.name, self.c, self.yaw, self.he, self.kind, self.oid = name, c, yaw, he, kind, oid
        self.u = (_m37f.cos(_m37f.radians(yaw)), _m37f.sin(_m37f.radians(yaw)))
        self.v = (-self.u[1], self.u[0])


def _ob_touch(a, b, pad=0.0):
    """Two oriented boxes overlap (separating axes in plan, then z)."""
    if abs(a.c[2] - b.c[2]) >= a.he[2] + b.he[2] + pad:
        return False
    d = (b.c[0] - a.c[0], b.c[1] - a.c[1])
    for ax in (a.u, a.v, b.u, b.v):
        ra = abs(a.he[0] * (a.u[0] * ax[0] + a.u[1] * ax[1])) + abs(a.he[1] * (a.v[0] * ax[0] + a.v[1] * ax[1]))
        rb = abs(b.he[0] * (b.u[0] * ax[0] + b.u[1] * ax[1])) + abs(b.he[1] * (b.v[0] * ax[0] + b.v[1] * ax[1]))
        if abs(d[0] * ax[0] + d[1] * ax[1]) >= ra + rb + pad:
            return False
    return True


STRUCT_PATHS37 = set(_L24a.WALL_ASSETS) | {a_["path"] for a_ in (A.get("AR_WALL"), A.get("AR_WALL2"), A.get("AR_FLOOR"), GLASS,
                                                                     PILASTER) if isinstance(a_, dict) and "path" in a_}
PLANT37 = _re37f.compile(r"(palm|plant|tree|fern|bush|bonsai|flower|vegetation)", _re37f.I)
SPEAKER_BOX37 = ((-0.13, 0.0, -0.35), (0.13, 0.34, 0.09))      # models/m_audio.py's cp_speaker, from its wall plate


def _mesh_ob37(k, o):
    """A mesh's oriented box from its asset's bounds (None if unknown or tilted); a plant's pot only, a speaker's cabinet."""
    path_ = (o.get("Mesh") or {}).get("Path") or ""
    if obj_tilted(o):
        return None
    if "\\cp_speaker_" in path_:
        b_ = SPEAKER_BOX37
    else:
        b_ = ASSET_BOUNDS16.get(path_)
    if not b_:
        return None
    if PLANT37.search(o.get("Name") or "") or "\\vegetation\\" in path_:
        q_ = obj_pos(o)
        return _OB37(o.get("Name") or "", (q_[0], q_[1], q_[2] + 0.5), obj_yaw(o), (0.45, 0.45, 0.5), "mesh", k)
    (mn_, mx_), sc_, q_, yw_ = b_, obj_scale(o), obj_pos(o), obj_yaw(o)
    lc_ = [((mn_[i] + mx_[i]) / 2.0) * sc_[i] for i in range(3)]
    he_ = [abs(mx_[i] - mn_[i]) / 2.0 * abs(sc_[i]) for i in range(3)]
    c_, s_ = _m37f.cos(_m37f.radians(yw_)), _m37f.sin(_m37f.radians(yw_))
    return _OB37(o.get("Name") or "", (q_[0] + lc_[0] * c_ - lc_[1] * s_, q_[1] + lc_[0] * s_ + lc_[1] * c_, q_[2] + lc_[2]), yw_,
                 he_, "mesh", k)


# the walls' modules and other structure: never "in the way" (the portal is built round them)
STRUCT37 = _re37f.compile(r"(wall|floor|ceiling|lintel|glass|roof|door side panel|door transom|underside|skirting|beam|"
                          r"column|pillar|carpet|runner|rug|mat\b|kick plate|frame \(r37\)|strip|edge light|diffuser)", _re37f.I)
SMALL37 = _re37f.compile(r"(number|plate|letters?\b|sign|directions|towel|hook|badge|logo|switch|keypad|light$|lamp|art|"
                         r"poster|frame|clock|plaque|holo)", _re37f.I)
GONE37 = _re37f.compile(r"^(penthouse door pylon|staff residence door pylon|ncart hall door pylon)$")
DOOR_KIND37 = {
    # the door's frame in its own axes (asset_info): the opening hugs it; pockets the leaves slide into
    "embedded": {"x0": -1.711, "x1": 1.591, "top": 2.595, "depth": 0.30, "pocket": 1.50, "head": 0.45},
    "narrow": {"x0": -1.498, "x1": -0.005, "top": 2.615, "depth": 0.15, "pocket": 1.50, "head": 0.40},
}
POCKET_MIN37 = 0.30          # a pocket cut shorter than this keeps only a jamb this wide

_obs_coll37 = []
for _pn, _prj in PROJECTS37F + [("lights", LIGHTS_P)]:
    for _k, _c in _prj.collisions.items():
        nm_ = _c.get("Name") or ""
        if _L24a.NOT_OBSTACLE_RE.search(nm_):
            continue
        if _c["Transform"]["Rotation"].get("IsIdentity") is False and obj_tilted(_c):
            continue
        for sh_ in _c["Shapes"]:
            h_, sp_ = sh_["HalfExtents"], sh_["Position"]
            q_ = obj_pos(_c)
            yw_ = obj_yaw(_c)
            c_, s_ = _m37f.cos(_m37f.radians(yw_)), _m37f.sin(_m37f.radians(yw_))
            _obs_coll37.append(_OB37(nm_, (q_[0] + sp_["X"] * c_ - sp_["Y"] * s_, q_[1] + sp_["X"] * s_ + sp_["Y"] * c_,
                                           q_[2] + sp_["Z"]), yw_, (h_["X"], h_["Y"], h_["Z"]), "coll", _k))
# (the head's probe also sees ceilings, lids, roofs and the floors above: every collision box over the opening)
_over_coll37 = []
for _pn, _prj in PROJECTS37F:
    for _k, _c in _prj.collisions.items():
        nm_ = _c.get("Name") or ""
        if not _L24a.NOT_OBSTACLE_RE.search(nm_) or obj_tilted(_c):
            continue
        for sh_ in _c["Shapes"]:
            h_, sp_ = sh_["HalfExtents"], sh_["Position"]
            q_, yw_ = obj_pos(_c), obj_yaw(_c)
            c_, s_ = _m37f.cos(_m37f.radians(yw_)), _m37f.sin(_m37f.radians(yw_))
            _over_coll37.append(_OB37(nm_, (q_[0] + sp_["X"] * c_ - sp_["Y"] * s_, q_[1] + sp_["X"] * s_ + sp_["Y"] * c_,
                                            q_[2] + sp_["Z"]), yw_, (h_["X"], h_["Y"], h_["Z"]), "coll", _k))
_grid37 = _c37f.defaultdict(list)
_ogrid37 = _c37f.defaultdict(list)
G37 = 8.0
for _ob in _over_coll37:
    r_ = _m37f.hypot(_ob.he[0], _ob.he[1])
    if r_ > 60.0:
        continue
    for gx_ in range(int(_m37f.floor((_ob.c[0] - r_) / G37)), int(_m37f.floor((_ob.c[0] + r_) / G37)) + 1):
        for gy_ in range(int(_m37f.floor((_ob.c[1] - r_) / G37)), int(_m37f.floor((_ob.c[1] + r_) / G37)) + 1):
            _ogrid37[(gx_, gy_)].append(_ob)
for _ob in _obs_coll37:
    r_ = _m37f.hypot(_ob.he[0], _ob.he[1])
    for gx_ in range(int(_m37f.floor((_ob.c[0] - r_) / G37)), int(_m37f.floor((_ob.c[0] + r_) / G37)) + 1):
        for gy_ in range(int(_m37f.floor((_ob.c[1] - r_) / G37)), int(_m37f.floor((_ob.c[1] + r_) / G37)) + 1):
            if (gx_ - int(_m37f.floor(_ob.c[0] / G37))) ** 2 + (gy_ - int(_m37f.floor(_ob.c[1] / G37))) ** 2 <= 400:
                _grid37[(gx_, gy_)].append(_ob)
_mgrid37 = _c37f.defaultdict(list)
_MOBJ37 = {}
for _pn, _prj in PROJECTS37F + [("lights", LIGHTS_P)]:
    for _k, _o in _prj.added.items():
        if _pn == "lights" and "\\cp_speaker_" not in ((_o.get("Mesh") or {}).get("Path") or ""):
            continue                                    # (the lights project: its speakers only -- the strips are trim)
        if (_o.get("Mesh") or {}).get("Path") in STRUCT_PATHS37:
            continue
        q_ = obj_pos(_o)
        _MOBJ37[_k] = _o
        _mgrid37[(int(_m37f.floor(q_[0] / G37)), int(_m37f.floor(q_[1] / G37)))].append(_k)


def _around37(grid, x, y, r=8.0):
    out, seen = [], set()
    gx_, gy_ = int(_m37f.floor(x / G37)), int(_m37f.floor(y / G37))
    k_ = int(_m37f.ceil(r / G37))
    for i_ in range(gx_ - k_, gx_ + k_ + 1):
        for j_ in range(gy_ - k_, gy_ + k_ + 1):
            for it_ in grid.get((i_, j_), ()):
                if id(it_) not in seen:
                    seen.add(id(it_))
                    out.append(it_)
    return out


def _wall_own37(ob, d):
    """A box of the door's own wall: lying along the opening's line, its middle within 0.5 m of it."""
    du_ = abs(_m37f.sin(_m37f.radians(ob.yaw - d["yaw"])))
    if du_ > 0.12 and abs(du_ - 1.0) > 0.12:
        return False
    along_ = ob.he[0] if du_ <= 0.12 else ob.he[1]
    across_ = ob.he[1] if du_ <= 0.12 else ob.he[0]
    off_ = abs((ob.c[0] - d["x"]) * d["v"][0] + (ob.c[1] - d["y"]) * d["v"][1])
    return along_ >= across_ and off_ <= 0.5 + across_ * 0.0 and across_ <= 0.36


_doors37 = []
for _rec in R17_LAYOUT["doors"]:
    if _rec["fitting"] not in DOOR_KIND37 or _rec.get("glass"):
        if _rec["fitting"] in DOOR_KIND37:
            F37["skipped"]["glass door (a sauna's)"] += 1
        continue
    _K = DOOR_KIND37[_rec["fitting"]]
    _yw = _rec["yaw"]
    _u = (_m37f.cos(_m37f.radians(_yw)), _m37f.sin(_m37f.radians(_yw)))
    _v = (-_u[1], _u[0])
    _doors37.append({"rec": _rec, "K": _K, "x": _rec["x"], "y": _rec["y"], "z": _rec["z"], "yaw": _yw, "u": _u, "v": _v,
                     "left": _K["pocket"], "right": _K["pocket"], "z_top": _K["top"] + _K["head"], "why": {}})


def _block37(d, x_a, x_b, z0, z1, pad=0.0):
    """The door's block x_a..x_b (its own axes), z0..z1, as an oriented box."""
    xm_ = (x_a + x_b) / 2.0
    return _OB37("portal", (d["x"] + d["u"][0] * xm_, d["y"] + d["u"][1] * xm_, d["z"] + (z0 + z1) / 2.0), d["yaw"],
                 ((x_b - x_a) / 2.0 + pad, d["K"]["depth"] + pad, (z1 - z0) / 2.0))


# the head: under whatever is above (a ceiling, a stair, a duct) -- probed with the collision boxes over the opening
for _d in _doors37:
    _K = _d["K"]
    _probe = _block37(_d, _K["x0"] - 0.2, _K["x1"] + 0.2, _K["top"] + 0.05, _K["top"] + _K["head"] + 0.6)
    _lim = _K["top"] + _K["head"]
    for _ob in _around37(_ogrid37, _d["x"], _d["y"]) + _around37(_grid37, _d["x"], _d["y"]):
        if _ob.c[2] - _ob.he[2] <= _d["z"] + _K["top"] + 0.02 or _wall_own37(_ob, _d):
            continue
        if _ob_touch(_probe, _ob):
            _lim = min(_lim, _ob.c[2] - _ob.he[2] - _d["z"] - 0.02)
    # (a ceiling's collision is a "ceiling" box, left out of the obstacles: its meshes' faces are under it)
    for _k in _around37(_mgrid37, _d["x"], _d["y"], 6.0):
        _o = _MOBJ37.get(_k)
        if _o is None or not _re37f.search(r"ceiling|underside", _o.get("Name") or "", _re37f.I):
            continue
        _ob = _mesh_ob37(_k, _o)
        if _ob is None or _ob.c[2] - _ob.he[2] <= _d["z"] + _K["top"] + 0.02:
            continue
        if _ob_touch(_probe, _ob):
            _lim = min(_lim, _ob.c[2] - _ob.he[2] - _d["z"] - 0.01)
    _d["z_top"] = max(_K["top"] + 0.12, _lim)
    if _lim < _K["top"] + _K["head"] - 1e-6:
        F37["pockets_cut"]["head lowered under what is above"] += 1


def _pocket37(d, side, w):
    x_a, x_b = (d["K"]["x0"] - w, d["K"]["x0"]) if side == "left" else (d["K"]["x1"], d["K"]["x1"] + w)
    return _block37(d, x_a, x_b, 0.06, d["z_top"] - 0.02)


# the pockets: as long as the leaves need, cut short by walls across them, furniture and the like
for _d in _doors37:
    _cand = [ob_ for ob_ in _around37(_grid37, _d["x"], _d["y"]) if not _wall_own37(ob_, _d)
             and not (ob_.name.startswith("door ") and ob_.kind == "coll")]
    _mesh_obs = []
    for _k in _around37(_mgrid37, _d["x"], _d["y"], 6.0):
        _o = _MOBJ37.get(_k)
        if _o is None:
            continue
        nm_ = _o.get("Name") or ""
        if STRUCT37.search(nm_) or GONE37.match(nm_):
            continue
        _ob = _mesh_ob37(_k, _o)
        if _ob is not None:
            _mesh_obs.append(_ob)
    _d["mesh_obs"] = _mesh_obs
    for _side in ("left", "right"):
        _w = _d[_side]
        while _w > 0.0:
            _blk = _pocket37(_d, _side, _w)
            _hit = next((ob_ for ob_ in _cand if _ob_touch(_blk, ob_)), None)
            if _hit is None:
                _hit = next((ob_ for ob_ in _mesh_obs if not (SMALL37.search(ob_.name) and max(ob_.he) < 0.6) and
                             _ob_touch(_blk, ob_)), None)
            if _hit is None:
                break
            _d["why"][_side] = _hit.name
            _w = round(_w - 0.05, 3)
        if _w < POCKET_MIN37:
            _w = 0.06 if _w < 0.06 else _w
        if _w < _d[_side] - 1e-6:
            F37["pockets_cut"]["%s (%s)" % ("short" if _w >= POCKET_MIN37 else "jamb only", _d["why"].get(_side, "?"))] += 1
        _d[_side] = max(0.06, _w)

# neighbours on one wall line: their blocks never overlap (each stops at the middle between their openings)
for _i, _d in enumerate(_doors37):
    for _o in _doors37[_i + 1:]:
        if abs(_o["z"] - _d["z"]) > 1.0 or abs(_m37f.sin(_m37f.radians(_o["yaw"] - _d["yaw"]))) > 0.05:
            continue
        _du = (_o["x"] - _d["x"]) * _d["u"][0] + (_o["y"] - _d["y"]) * _d["u"][1]
        _dv = abs((_o["x"] - _d["x"]) * _d["v"][0] + (_o["y"] - _d["y"]) * _d["v"][1])
        if _dv > 0.4 or abs(_du) > 12.0:
            continue
        _same = _m37f.cos(_m37f.radians(_o["yaw"] - _d["yaw"])) > 0
        # each one's extent along d's axis
        a_lo, a_hi = _d["K"]["x0"] - _d["left"], _d["K"]["x1"] + _d["right"]
        if _same:
            b_lo, b_hi = _du + _o["K"]["x0"] - _o["left"], _du + _o["K"]["x1"] + _o["right"]
        else:
            b_lo, b_hi = _du - (_o["K"]["x1"] + _o["right"]), _du - (_o["K"]["x0"] - _o["left"])
        if a_hi <= b_lo or b_hi <= a_lo:
            continue
        # they overlap: meet at the middle between the two openings' facing edges
        if _du > 0:
            ea_ = _d["K"]["x1"]
            eb_ = (_du + _o["K"]["x0"]) if _same else (_du - _o["K"]["x1"])
            mid_ = (ea_ + eb_) / 2.0
            _d["right"] = max(0.06, mid_ - ea_)
            w_o = max(0.06, eb_ - mid_)
            if _same:
                _o["left"] = min(_o["left"], w_o)
            else:
                _o["right"] = min(_o["right"], w_o)
        else:
            ea_ = _d["K"]["x0"]
            eb_ = (_du + _o["K"]["x1"]) if _same else (_du - _o["K"]["x0"])
            mid_ = (ea_ + eb_) / 2.0
            _d["left"] = max(0.06, ea_ - mid_)
            w_o = max(0.06, mid_ - eb_)
            if _same:
                _o["right"] = min(_o["right"], w_o)
            else:
                _o["left"] = min(_o["left"], w_o)
        F37["pockets_cut"]["met the next door's portal"] += 1

# placed: the model (pockets and head rounded to 5 cm), collision on the pockets, small things moved onto its faces
_fd37f = LIGHTS_P.folder("CP Door portals (r37)", "#9AA8B8")
for _d in _doors37:
    _K = _d["K"]
    _wl, _wr = round(_d["left"] / 0.05) * 0.05, round(_d["right"] / 0.05) * 0.05
    _wl, _wr = max(0.05, min(_wl, _d["left"] + 1e-6)), max(0.05, min(_wr, _d["right"] + 1e-6))
    _zt = _K["top"] + max(0.10, _m37f.floor((_d["z_top"] - _K["top"]) / 0.05 + 1e-6) * 0.05)
    _params = {"x0": _K["x0"], "x1": _K["x1"], "top": _K["top"], "x_lo": _r3(_K["x0"] - _wl), "x_hi": _r3(_K["x1"] + _wr),
               "z_top": _r3(_zt), "depth": _K["depth"], "light": "cyan"}
    _key = _key37("door", _params)
    _oid = LIGHTS_P.mesh(custom29(_key), (_d["x"], _d["y"], _d["z"]), yaw=_d["yaw"], name="door %s portal (r37)" % _d["rec"]["id"],
                         folder=_fd37f)
    for _xa, _xb in ((_K["x0"] - _wl, _K["x0"]), (_K["x1"], _K["x1"] + _wr)):
        if _xb - _xa >= 0.05:
            _ob = _block37(_d, _xa, _xb, 0.0, _K["top"])
            LIGHTS_P.box(_ob.c, (2 * _ob.he[0], 2 * _ob.he[1], 2 * _ob.he[2]), yaw=_d["yaw"],
                         name="door %s portal collision (r37)" % _d["rec"]["id"], folder=_fd37f)
    # small things on the wall inside the block's outline: onto its face (along the side they are on)
    _outline = _block37(_d, _K["x0"] - _wl, _K["x1"] + _wr, 0.0, _zt, pad=0.0)
    for _ob in _d["mesh_obs"]:
        if not (SMALL37.search(_ob.name) and max(_ob.he) < 0.6):
            continue
        _o = _MOBJ37.get(_ob.oid)
        if _o is None or not _ob_touch(_outline, _ob) or "\\cp_speaker_" in ((_o.get("Mesh") or {}).get("Path") or ""):
            continue
        _side = 1.0 if (_ob.c[0] - _d["x"]) * _d["v"][0] + (_ob.c[1] - _d["y"]) * _d["v"][1] >= 0 else -1.0
        # its extent toward the wall (along v)
        _ext = abs(_ob.he[0] * (_ob.u[0] * _d["v"][0] + _ob.u[1] * _d["v"][1])) + abs(_ob.he[1] * (_ob.v[0] * _d["v"][0] + _ob.v[1] * _d["v"][1]))
        _near = _side * ((_ob.c[0] - _d["x"]) * _d["v"][0] + (_ob.c[1] - _d["y"]) * _d["v"][1]) - _ext
        _shift = (_K["depth"] + 0.006) - _near
        if _shift <= 0.0:
            continue
        _q = _o["Transform"]["Position"]
        _q["X"] = round(_q["X"] + _d["v"][0] * _side * _shift, 4)
        _q["Y"] = round(_q["Y"] + _d["v"][1] * _side * _shift, 4)
        F37["moved"].append((_d["rec"]["id"], _ob.name, round(_shift, 3)))
    F37["doors"].append({"id": _d["rec"]["id"], "name": _d["rec"]["name"], "fitting": _d["rec"]["fitting"],
                         "x": _r3(_d["x"]), "y": _r3(_d["y"]), "z": _r3(_d["z"]), "yaw": _r3(_d["yaw"]), "model": _key,
                         "left": _r3(_wl), "right": _r3(_wr), "z_top": _r3(_zt), "depth": _K["depth"],
                         "why": dict(_d["why"]), "portal": _oid})
# the pylons beside the penthouses' and NCART halls' doors: the portal stands there now
for _k, _o in list(p.added.items()):
    if GONE37.match(_o.get("Name") or ""):
        F37["removed"].append(_o.get("Name"))
        p.delete(_k)
_log37f("%d door portals (%s); pockets cut: %s; %d small things moved onto a portal's face; %d pylons removed; skipped %s" % (
    len(F37["doors"]), dict(_c37f.Counter(r_["fitting"] for r_ in F37["doors"])), dict(F37["pockets_cut"]), len(F37["moved"]),
    len(F37["removed"]), dict(F37["skipped"])))

# ================================================================================================ 4. storefronts
_fd37s = LIGHTS_P.folder("CP Storefront frames (r37)", "#9AA8B8")
for _rec in R17_LAYOUT["doors"]:
    if _rec["fitting"] != "storefront":
        continue
    _n = (_rec["nx"], _rec["ny"])
    _glass = bool(_rec.get("glass"))
    _params = {"W": _r3(_rec["w"]), "H": _r3(_rec["h"]), "door_half": 1.51 if _glass else 1.71,
               "head": GLASS_HEAD if _glass else 2.60, "front": 0.015, "back": 0.52 if _glass else 0.15,
               "light": "cyan"}
    _key = _key37("store", _params)
    _yaw = _yaw_out37(_n)
    _oid = LIGHTS_P.mesh(custom29(_key), (_rec["cx"], _rec["cy"], _rec["z"]), yaw=_yaw,
                         name="door %s storefront frame (r37)" % _rec["id"], folder=_fd37s)
    F37["stores"].append({"id": _rec["id"], "name": _rec["name"], "x": _rec["cx"], "y": _rec["cy"], "z": _rec["z"],
                          "yaw": _r3(_yaw), "W": _rec["w"], "H": _rec["h"], "glass": _glass, "model": _key, "frame": _oid})
_log37f("%d storefront frames (%d glass)" % (len(F37["stores"]), sum(1 for r_ in F37["stores"] if r_["glass"])))

# ================================================================================================ 5. the lifts' shafts
# Every lift's shaft was the station's wall module scaled into strips -- round each landing door (7.6 cm to 2 m wide), up
# the shaft between the landings, round the call panel's niche: the module's ledge, brackets and seam lines squashed into
# odd bits beside the new frames (the NCART halls' and the opera's lift towers worst). Each of those pieces takes the plain
# panel (models/m_trim.py "shaft": the same slab and box, its face where the module's is, a dark seam at its top and
# bottom): the same place, turn and scale, so nothing moves and the collision stays as it is.
from ncwe_builder import fnv1a64 as _fnv37  # noqa: E402

_SHAFT_KEY37 = _key37("shaft", {"w": 6.001, "h": 4.001, "face": 0.2, "seam": 0.008})
_SHAFT_PATH37 = custom29(_SHAFT_KEY37)
_AR37 = A["AR_WALL"]["path"]
F37["shafts"] = _c37f.Counter()
for _pn, _prj in PROJECTS37F:
    _lifts37 = [e_.get("Name") for e_ in _prj.d["Changes"]["Elevators"].values() if e_.get("Name")]
    _pre37 = tuple(n_ + " shaft " for n_ in _lifts37) + tuple(n_ + " call panel niche" for n_ in _lifts37)
    for _k, _o in _prj.added.items():
        if (_o.get("Mesh") or {}).get("Path") != _AR37 or not (_o.get("Name") or "").startswith(_pre37):
            continue
        _o["Mesh"] = {"Hash": _fnv37(_SHAFT_PATH37), "Path": _SHAFT_PATH37, "Appearance": "default"}
        F37["shafts"][_pn] += 1
_log37f("the lifts' shafts: %d wall pieces made the plain panel (%s)" % (sum(F37["shafts"].values()), dict(F37["shafts"])))

# ---- the models' spec (models/m_trim.py makes them; NCWE imports them under these keys)
_spec_path37 = _o37f.path.join("models", "trim_spec.json")
_spec37 = {"_note": "r37: written by build37_frames.py -- every frame model's sizes; python3 models/m_trim.py "
                    "models/trim_spec.json models/glb makes them", "models": [SPEC37[k_] for k_ in sorted(SPEC37)]}
_txt37 = _j37f.dumps(_spec37, indent=1, sort_keys=True)
if not _o37f.path.exists(_spec_path37) or open(_spec_path37).read() != _txt37:
    open(_spec_path37, "w").write(_txt37)
    _log37f("models/trim_spec.json written: %d models" % len(SPEC37))
R37_LAYOUT["frames"] = {"lifts": F37["lifts"], "portals": F37["portals"], "doors": F37["doors"], "stores": F37["stores"],
                        "mullions": F37.get("mullions", 0), "mullion_model": _MUL_KEY37,
                        "deleted": dict(F37["deleted"]), "moved": F37["moved"], "removed": len(F37["removed"]),
                        "pockets_cut": dict(F37["pockets_cut"]), "models": sorted(SPEC37),
                        "shafts": dict(F37["shafts"]), "shaft_model": _SHAFT_KEY37}
_log37f("%d frame models in all: %s" % (len(SPEC37), dict(_c37f.Counter(v_["kind"] for v_ in SPEC37.values()))))
