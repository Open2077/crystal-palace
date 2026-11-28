# build29_dome (r29; exec'd by build5.py after build28c.py, before build29_xmas.py and the shift -- design frame):
# THE SKY DECK'S GLASS DOME; THE HEAD ADMIN DOME 25 M HIGHER.
#
# The owner (2026-11-27): "also add a dome shape lobby roof at the skydeck ... you might need to raise the admin dome
# level to build a proper glass dome roof into the skydeck do everything all properly".
#
#   1. The Sky Deck's flat glass roof (4423.0, the main project's 50 pieces and their collision, the collar round the
#      shafts; the Sky Port project's 470 strips) goes. Its eight downlights stay where they hung (lights, no fixtures).
#   2. The Head Admin Dome -- its floor, glass, ribs and beams, cap, furniture, the monitoring office and its video wall,
#      the server room over the lifts and its staircase, the lifts' landings there, every light, sign, door and box --
#      rises DOME_RAISE (25.0 m): everything of the main and the lights projects within r 19.6 of the axis from 4424.5
#      up (the West Lift's shaft top, which ends under the old floor, stays).
#   3. The Grand Lift's and the North Lift's shafts carry on up 25 m: their pieces above Z_SPLIT (4423.5, between the Sky
#      Deck's doors and the dome's: no opening) rise with the dome; a piece across it stays and copies of it, stacked,
#      fill the 25 m above it (the same mesh, look and width, none taller than the piece); the same for the shafts' boxes
#      and their corner light lines. Their dome stops: 518 -> 543 (Grand Lift), 371 -> 396 (North Lift).
#   4. The core's cut (build12: a 16-sided column of cut boxes up to the dome's cap) reaches 25 m higher: the spire's foot
#      rests on the raised cap.
#   5. The dome (models/m_skydome.py): a glass hemisphere R 33 about the axis at the wall's top (4423.0) from the wall
#      (r 33) to the raised floor's rim (r 18.3 at 4450.46), the wall's 60 chords carried up, ribs over the wall's columns,
#      ring beams, LED lines; the crown under the raised floor (a band, a ceiling with gold and LED rings). Uplights at the
#      columns, lights at the crown.
#   6. The layout follows: sectors T2/T2S/T2M and the two lifts' cabins, the dome's points, the monitoring office's desks
#      and screens, the server room, the dome's landings, bins, door D700, the CCTV screens, the Grand Lift's stops.
# Deterministic: no random choices.
import copy as _cp29
import json as _j29
import math as _m29
import re as _re29

R29_LAYOUT = {}
R29_LOG = []


def _log29(msg):
    R29_LOG.append(msg)
    print("build29: " + msg)


_IDS29 = _j29.load(open(os.path.join("models", "ids.json")))
CUSTOM29_MISSING = []


def custom29(key):
    """A custom mesh's depot path from NCWE Studio's library (models/ids.json). A model not imported yet gets a stand-in
    id (<key>_000000): the world checks refuse a project that still has one."""
    cid = _IDS29["meshes"].get(key)
    if not cid:
        cid = key + "_000000"
        if key not in CUSTOM29_MISSING:
            CUSTOM29_MISSING.append(key)
    return "ncwe\\custom\\%s\\%s.mesh" % (cid, cid)


def _rad29(x, y):
    return _m29.hypot(x - CX, y - CY)


def _pz29(o):
    return o["Transform"]["Position"]["Z"]


def _pxy29(o):
    pos = o["Transform"]["Position"]
    return pos["X"], pos["Y"]


DOME_RAISE = 25.0
SD_R = R28                                    # 33.0: the lobby's radius
SD_Z0 = DECK_Z + 7.0                          # 4423.0: the wall's top, the dome's springing
SD_CROWN_R = 18.3                             # the admin dome's floor rim
SD_TOP_Z = SD_Z0 + _m29.sqrt(SD_R ** 2 - SD_CROWN_R ** 2)     # 4450.46
Z_SPLIT = 4423.5                              # the shafts: above it rises, across it is stretched by copies
Z_DOME0 = 4424.5                              # the dome's things: from here up
R_DOME = 19.6                                 # ... within this of the axis
ADMIN_Z_OLD = ADMIN_Z
assert abs(ADMIN_Z_OLD - 4426.0) < 1e-6 and abs(SD_Z0 - 4423.0) < 1e-6 and abs(SD_R - 33.0) < 1e-6
assert ADMIN_Z_OLD + DOME_RAISE - 0.6 < SD_TOP_Z < ADMIN_Z_OLD + DOME_RAISE, SD_TOP_Z
_SHAFT_RE29 = _re29.compile(r"^(Grand|North) Lift shaft")
_KEEP_RE29 = _re29.compile(r"^West Lift")
R29_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions),
             "lights": len(LIGHTS_P.added), "skyport": len(SKYPORT_P.added)}

# ================================================================================================ 1. the flat roof goes
_ROOF_NAMES29 = ("sky deck glass roof", "sky deck glass roof collision", "sky deck roof collar")
GONE29 = {}
for _proj, _pn in ((p, "station"), (SKYPORT_P, "skyport")):
    for _tbl, _kind in ((_proj.added, "meshes"), (_proj.elements, "elements"), (_proj.collisions, "collisions")):
        _ids = [k_ for k_, o_ in _tbl.items() if (o_.get("Name") or "") in _ROOF_NAMES29]
        for k_ in _ids:
            _proj.delete(k_)
        if _ids:
            GONE29["%s %s" % (_pn, _kind)] = len(_ids)
assert GONE29.get("station meshes", 0) >= 50 and GONE29.get("skyport meshes", 0) >= 400, GONE29
# nothing else between the wall's top and the old dome floor's underside over the deck
for _proj in (p, SKYPORT_P, LIGHTS_P):
    for _tbl in (_proj.added, _proj.collisions):
        for o_ in _tbl.values():
            x_, y_ = _pxy29(o_)
            z_ = _pz29(o_)
            if 4422.9 < z_ < 4424.4 and _rad29(x_, y_) < SD_R + 0.5:
                nm_ = o_.get("Name") or ""
                assert _SHAFT_RE29.match(nm_) or _KEEP_RE29.match(nm_), ("left over the deck", nm_, z_)
_log29("the flat roof: gone %s" % GONE29)


# ================================================================================================ 2. the dome rises
def _move_z29(o, dz):
    o["Transform"]["Position"]["Z"] = round(o["Transform"]["Position"]["Z"] + dz, 4)


MOVED29 = {}
for _proj, _pn in ((p, "station"), (LIGHTS_P, "lights"), (SKYPORT_P, "skyport")):
    for _tbl, _kind in ((_proj.added, "meshes"), (_proj.elements, "elements"), (_proj.collisions, "collisions")):
        n_ = 0
        for o_ in _tbl.values():
            nm_ = o_.get("Name") or ""
            if _SHAFT_RE29.match(nm_) or _KEEP_RE29.match(nm_):
                continue
            x_, y_ = _pxy29(o_)
            if _pz29(o_) >= Z_DOME0 and _rad29(x_, y_) < R_DOME:
                _move_z29(o_, DOME_RAISE)
                n_ += 1
        if n_:
            MOVED29["%s %s" % (_pn, _kind)] = n_
assert MOVED29.get("station meshes", 0) > 2000 and MOVED29.get("station elements", 0) > 50, MOVED29
assert MOVED29.get("lights meshes", 0) >= 40 and "skyport meshes" not in MOVED29, MOVED29
_log29("the Head Admin Dome, its server room and monitoring office: up %.1f m -- %s" % (DOME_RAISE, MOVED29))


# ================================================================================================ 3. the shafts
def _mesh_zr29(o):
    """A shaft piece's vertical extent (its mesh's local z bounds, scaled): yaw-only pieces of known meshes."""
    q = o["Transform"]["Rotation"]
    path = o["Mesh"]["Path"]
    z = _pz29(o)
    if abs(q["X"]) > 1e-6 or abs(q["Y"]) > 1e-6:
        # a turned-over floor tile (the shafts' ceilings and undersides): flat, where it lies
        assert path == A["AR_FLOOR"]["path"], ("a tilted shaft piece", o.get("Name"), path)
        return z, z, 0.0
    b = _BOUNDS29.get(path.lower())
    assert b is not None, ("no bounds for", path)
    sz = o["Transform"]["Scale"]["Z"]
    return z + b[0] * sz, z + b[1] * sz, b[1] - b[0]


_BOUNDS29 = {}
for a_ in A.values():
    if isinstance(a_, dict) and "path" in a_:
        _BOUNDS29[a_["path"].lower()] = (a_["min"][2], a_["max"][2])
_BOUNDS29[ARA_GLOW["path"].lower()] = (ARA_GLOW["min"][2], ARA_GLOW["max"][2])
SHAFT29 = {"moved": 0, "kept": 0, "stretched": 0, "copies": 0, "boxes_moved": 0, "boxes_stretched": 0, "box_copies": 0,
           "lights_moved": 0}
_new_pieces29 = []
for oid_, o_ in list(p.added.items()):
    if not _SHAFT_RE29.match(o_.get("Name") or ""):
        continue
    z0_, z1_, h0_ = _mesh_zr29(o_)
    if z0_ >= Z_SPLIT - 1e-6:
        _move_z29(o_, DOME_RAISE)
        SHAFT29["moved"] += 1
    elif z1_ <= Z_SPLIT + 1e-6:
        SHAFT29["kept"] += 1
    else:
        # across the split: stays; copies of it fill [z1, z1 + DOME_RAISE], none taller than the piece itself
        SHAFT29["stretched"] += 1
        n_ = max(1, int(_m29.ceil(DOME_RAISE / (z1_ - z0_) - 1e-9)))
        h_ = DOME_RAISE / n_
        sz_ = h_ / h0_
        b_ = _BOUNDS29[o_["Mesh"]["Path"].lower()]
        for k_ in range(n_):
            c_ = _cp29.deepcopy(o_)
            base_ = z1_ + h_ * k_
            c_["Transform"]["Scale"]["Z"] = round(sz_, 6)
            c_["Transform"]["Position"]["Z"] = round(base_ - b_[0] * sz_, 4)
            _new_pieces29.append((c_, o_))
SHAFT_COPIES29 = {}            # lift -> piece kind -> copies (the world checks count the shafts' pieces)
for c_, src_ in _new_pieces29:
    nid_ = "a:" + uuid.uuid4().hex
    c_["Id"] = nid_
    p.added[nid_] = c_
    p._entry(nid_, None)
    SHAFT29["copies"] += 1
    _lift, _kind = _re29.match(r"^((?:Grand|North) Lift) shaft (.*)$", src_["Name"]).groups()
    SHAFT_COPIES29.setdefault(_lift, {}).setdefault(_kind, 0)
    SHAFT_COPIES29[_lift][_kind] += 1
for oid_, o_ in list(p.collisions.items()):
    if not _SHAFT_RE29.match(o_.get("Name") or ""):
        continue
    sh_ = o_["Shapes"]
    assert len(sh_) == 1 and abs(sh_[0]["Position"]["Z"]) < 1e-6, o_.get("Name")
    hz_ = sh_[0]["HalfExtents"]["Z"]
    zc_ = _pz29(o_)
    if zc_ - hz_ >= Z_SPLIT - 1e-6:
        _move_z29(o_, DOME_RAISE)
        SHAFT29["boxes_moved"] += 1
    elif zc_ + hz_ > Z_SPLIT + 1e-6:
        SHAFT29["boxes_stretched"] += 1
        c_ = _cp29.deepcopy(o_)
        nid_ = "c:" + uuid.uuid4().hex
        c_["Id"] = nid_
        for s_ in c_["Shapes"]:
            s_["HalfExtents"]["Z"] = round(DOME_RAISE / 2.0, 4)
            s_["Size"]["Z"] = round(DOME_RAISE / 2.0, 4)
        c_["Transform"]["Position"]["Z"] = round(zc_ + hz_ + DOME_RAISE / 2.0, 4)
        p.collisions[nid_] = c_
        p._entry(nid_, None)
        SHAFT29["box_copies"] += 1
for o_ in p.elements.values():
    if _SHAFT_RE29.match(o_.get("Name") or "") and _pz29(o_) >= Z_SPLIT:
        _move_z29(o_, DOME_RAISE)
        SHAFT29["lights_moved"] += 1
assert SHAFT29["stretched"] >= 20 and SHAFT29["moved"] >= 30 and SHAFT29["boxes_stretched"] >= 4, SHAFT29
_log29("the Grand and North Lifts' shafts 25 m taller: %s" % SHAFT29)

# their stops at the dome
_ELEV29 = {e_["Name"]: e_ for e_ in p.d["Changes"]["Elevators"].values()}
STOPS29 = {}
for _nm, _fi in (("Grand Lift", 7), ("North Lift", 5)):          # r30: the North Lift's opera stop is its first
    _fl = _ELEV29[_nm]["Floors"][_fi]
    assert _fl["Name"].startswith("Head Admin Dome"), (_nm, _fl["Name"])
    _old = _fl["Height"]
    _fl["Height"] = round(_old + DOME_RAISE, 4)
    STOPS29[_nm] = [_old, _fl["Height"]]
assert _ELEV29["Grand Lift"] is grand, "the Grand Lift's elevator is not build5's"
NORTH_INFO["lift"]["floors"][5] = _ELEV29["North Lift"]["Floors"][5]["Height"]
R18_LAYOUT["lift"]["stops"] = [(s_ + DOME_RAISE if abs(s_ - ADMIN_Z_OLD) < 1e-6 else s_) for s_ in R18_LAYOUT["lift"]["stops"]]
_log29("the dome's stops: %s" % STOPS29)

# ================================================================================================ 4. the core's cut
_cut_names29 = [e_[1] for e_ in R10_LOG if isinstance(e_, tuple) and e_ and e_[0] == "cut"]
assert len(_cut_names29) == len(CUTS), (len(_cut_names29), len(CUTS))
CUT29 = 0
for i_, nm_ in enumerate(_cut_names29):
    if nm_.startswith("L0 lift column "):
        c_ = CUTS[i_]
        # the editor's Y is the game's z (build10 _gtv): the box's top rises DOME_RAISE, its foot stays
        c_["Center"]["Y"] = _r4(c_["Center"]["Y"] + DOME_RAISE / 2.0)
        c_["HalfSize"]["Y"] = _r4(c_["HalfSize"]["Y"] + DOME_RAISE / 2.0)
        CUT29 += 1
assert CUT29 == N_CUT, CUT29
assert EXT["MeshEdit"]["Ops"] is CUTS
R12_INFO["cut"]["z"] = [Z_CUT0, Z_CUT1 + DOME_RAISE]
_log29("the core's cut: its %d boxes up to %.2f (the spire's foot on the raised cap)" % (CUT29, Z_CUT1 + DOME_RAISE))

# ================================================================================================ 5. the dome itself
p.folder("CP Sky Deck dome (r29)", "#9AD0FF")
SD_ORIGIN = (CX, CY, SD_Z0)
for _key in ("cp_skydome_glass", "cp_skydome_frame", "cp_skydome_crown"):
    p.mesh(custom29(_key), SD_ORIGIN, name="sky deck dome " + _key.split("_")[-1])
# uplights at the wall's columns (the ribs' feet), washing the ribs; the crown's lights
_UP29 = 0
for _j in range(0, NSEG28, 3):
    _a = PHI0_28 + 360.0 * _j / NSEG28
    if _in_gate28(_a, margin=4.0):
        continue
    _x, _y = P(_a, SD_R - 0.9)
    # a spot at the column's top pointing up the rib: pitch about the local x; yaw turns local +y outwards
    p.light((_x, _y, SD_Z0 - 0.3), 2600, 18, color=(0.7, 0.86, 1.0), spot=True, pitch=55.0, yaw=_a + 90.0,
            inner=12, outer=28, name="sky deck dome uplight")
    _UP29 += 1
for _k in range(8):
    _a = PHI0_28 + 45.0 * _k
    _x, _y = P(_a, 15.0)
    p.light((_x, _y, ADMIN_Z_OLD + DOME_RAISE - 1.4), 5200, 30, temp=4300, spot=True, pitch=-90.0,
            inner=30, outer=58, name="sky deck dome crown light")
    _x, _y = P(_a + 22.5, 17.6)
    p.light((_x, _y, ADMIN_Z_OLD + DOME_RAISE - 1.0), 900, 7, color=(0.62, 0.84, 1.0), name="sky deck dome crown glow")
_log29("the dome: glass, frame and crown (models cp_skydome_*), %d uplights, 8 crown lights, 8 crown glows" % _UP29)

# ================================================================================================ 6. the layout follows
for _s in SECTORS:
    if _s["id"] in ("T2", "T2S", "T2M"):
        _s["z0"] = round(_s["z0"] + DOME_RAISE, 2)
        _s["z1"] = round(_s["z1"] + DOME_RAISE, 2)
    elif _s["id"] in ("C0", "C6"):
        _s["z1"] = round(_s["z1"] + DOME_RAISE, 2)
    elif _s["id"] == "T1":
        # the deck's sector reaches up into the dome (nobody stands up there; the tree's top is in it)
        _s["z1"] = round(SD_Z0 + 22.0, 2)
for _k in ("dome_entry", "monitor_desk", "server_room"):
    NEW_POINTS[_k] = list(NEW_POINTS[_k])
    NEW_POINTS[_k][2] = round(NEW_POINTS[_k][2] + DOME_RAISE, 4)
_mo29 = R15_LAYOUT["monitoring"]
for _d in _mo29["desks"]:
    _d["z"] = round(_d["z"] + DOME_RAISE, 4)
_mo29["operations_desk"] = list(_mo29["operations_desk"])
_mo29["operations_desk"][2] = round(_mo29["operations_desk"][2] + DOME_RAISE, 4)
for _sc in _mo29["screens"]:
    _sc["z"] = round(_sc["z"] + DOME_RAISE, 4)
_sr29 = R15_LAYOUT["server_room"]
_sr29["z"] = round(_sr29["z"] + DOME_RAISE, 4)
_sr29["ceiling"] = round(_sr29["ceiling"] + DOME_RAISE, 4)
_sr29["command_desk"] = [_sr29["command_desk"][0], _sr29["command_desk"][1], round(_sr29["command_desk"][2] + DOME_RAISE, 4)]
_bins29 = R16_LAYOUT["decor"]["bins"]["all"]
for _i, _b in enumerate(_bins29):
    if Z_DOME0 <= _b[2] < Z_DOME0 + 25.0 and _rad29(_b[0], _b[1]) < R_DOME:
        _bins29[_i] = [_b[0], _b[1], round(_b[2] + DOME_RAISE, 4)] + [
            (s_.replace("%.1f" % ADMIN_Z_OLD, "%.1f" % (ADMIN_Z_OLD + DOME_RAISE)) if isinstance(s_, str) else s_)
            for s_ in _b[3:]]
for _l in R16_LAYOUT["landings"]:
    if abs(_l["z"] - ADMIN_Z_OLD) < 1e-6:
        _l["z"] = round(_l["z"] + DOME_RAISE, 4)
        _l["band"] = [round(v_ + DOME_RAISE, 4) for v_ in _l["band"]]
for _d in R17_LAYOUT["doors"]:
    if Z_DOME0 <= _d["z"] < Z_DOME0 + 25.0 and _rad29(_d["x"], _d["y"]) < R_DOME:
        _d["z"] = round(_d["z"] + DOME_RAISE, 4)
        R29_LAYOUT.setdefault("doors_raised", []).append(_d["id"])
for _l in R20_LAYOUT["lifts"]["landings"]:
    if abs(_l["z"] - ADMIN_Z_OLD) < 1e-6:
        _l["z"] = round(_l["z"] + DOME_RAISE, 4)
for _l in R22_LAYOUT["portals"]:
    if abs(_l["z"] - ADMIN_Z_OLD) < 1e-6:
        _l["z"] = round(_l["z"] + DOME_RAISE, 4)
for _sc in R28B_LAYOUT["cctv"]["screens"]:
    if Z_DOME0 <= _sc["z"] < Z_DOME0 + 25.0 and _rad29(_sc["x"], _sc["y"]) < R_DOME:
        _sc["z"] = round(_sc["z"] + DOME_RAISE, 4)
ADMIN_Z = ADMIN_Z_OLD + DOME_RAISE          # the layout's dome and admin box (build5_shift)
assert R29_LAYOUT.get("doors_raised") == ["D700"], R29_LAYOUT.get("doors_raised")

R29_LAYOUT["dome"] = {
    "raise": DOME_RAISE, "admin_z": [ADMIN_Z_OLD, ADMIN_Z], "glass": {"r": SD_R, "springing": SD_Z0, "crown_r": SD_CROWN_R,
                                                                     "crown_z": round(SD_TOP_Z, 3), "rows": 10, "chords": 60},
    "roof_gone": GONE29, "moved": MOVED29, "shafts": SHAFT29, "shaft_copies": SHAFT_COPIES29, "stops": STOPS29,
    "cut_top": Z_CUT1 + DOME_RAISE, "uplights": _UP29, "split": Z_SPLIT, "from": Z_DOME0, "r_dome": R_DOME,
}
_log29("the layout: sectors T2/T2S/T2M +%.0f m, T1 up to %.1f, the dome's points, desks, screens, landings, D700, CCTV "
       "screens" % (DOME_RAISE, SD_Z0 + 22.0))
