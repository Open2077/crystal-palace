"""Checks of the generated world project (world/crystal_palace.ncwe) for the r12 changes.

usage: world_checks.py <world.ncwe> <layout.json>
  cut-out:  (r44: the finished station's parts, cut with the boxes of generator/data/r44_boxes.json) every walkable volume -- the rooms of
            both rings, every walkway and bridge, the three wheel rooms, the lift shafts, the gangway, the shuttle
            cabin -- lies inside them (sampled every 0.5 deg / 2 m at three heights)
  water:    no water sheet is left; every pool and pond cell is a copy of the game's worldWaterPatchNode
  furnish:  vending machines and Brendan (the city's VendingMachine device), stands, Corpo Plaza pieces; nothing
            stands on a spawn or landing point or in a lift shaft
  seats:    the shuttle seat collisions are the backrests only (r11c)
  backdrop: the Earth, the Moon and the starfield are full-size meshes (r12b), stream from 10 km, inside the world range
  lifts:    (r13) the station mesh is cut away round the Grand Lift and the North Lift (a 16-sided column), the old
            core, gates and towers are gone, each lift has its own shaft with its doors open at every stop, a portal
            at every landing, the Sky Deck and dome floors close round the shafts
  fish:     (r13) ten Corpo Plaza holo fish round the rings, every swim loop clear of the rings' hull, the rims and the
            walkways
  runners:  (r13) red runners only on walkways, bridges, mezzanines, the gangway and the Sky Deck, never in a shaft
  art:      (r13) framed paintings, posters and sculptures on plinths, each inside the room it is named for
"""
import collections
import json
import math
import os
import sys

world_path, layout_path = sys.argv[1], sys.argv[2]
# r37: the lifts' shafts' wall pieces are a plain panel of the same box (generator/models/m_trim.py "shaft") in place of
# the station's wall module: the checks that count or measure the shafts' modules take either
_AR_WALL_END = "int_mlt_jp_arasaka_a_wall_a_l600.mesh"
_SHAFT_PATH37 = None
try:
    _sk37_ = ((json.load(open(layout_path)).get("r37") or {}).get("frames") or {}).get("shaft_model")
    _id37_ = (json.load(open(os.path.join(os.path.dirname(os.path.abspath(layout_path)), "..", "generator", "models",
                                          "ids.json"))).get("meshes") or {}).get(_sk37_)
    _SHAFT_PATH37 = "ncwe\\custom\\%s\\%s.mesh" % (_id37_, _id37_) if _id37_ else None
except (OSError, ValueError):
    pass


def _is_ar_wall(path):
    return bool(path) and (path.endswith(_AR_WALL_END) or path == _SHAFT_PATH37)


# r44: the walls are designed ones of our own now (generator/build44_walls.py), one model for a whole run; the modules they
# replaced are recorded in world/crystal_palace.walls.json. The checks measure rooms against the modules: a project is
# looked at with its modules back in their places and without the designed walls (those have their own section, "r44 walls").
_GEN44 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator")
_WP44 = os.path.join(os.path.dirname(os.path.abspath(world_path)), "crystal_palace.walls.json")
WALLS44 = json.load(open(_WP44)) if os.path.exists(_WP44) else {"gone": {}, "up": [], "models": {}}
_UP44 = {u_["id"] for u_ in WALLS44["up"]}


# r44: what shared a plane with something else steps back a few millimetres (generator/build44_fit.py, data/r44_fit.json). The checks
# know the places to the millimetre: they look at things where they stood before; "r44: what the running game showed" looks at the rest.
sys.path[:0] = [_GEN44]
import build44_fit as _FIT44  # noqa: E402
_fp44_ = os.path.join(_GEN44, "data", "r44_fit.json")
_MOVE44, _OFF44 = _FIT44.unpack(json.load(open(_fp44_, encoding="utf-8"))) if os.path.exists(_fp44_) else ({}, {})
_AFTER44 = {pr_: {"%s|%d %d %d" % (k_.rsplit("|", 1)[0], *(int(a_) + b_ for a_, b_ in zip(k_.rsplit("|", 1)[1].split(), v_))): v_ for k_, v_ in m_.items()}
            for pr_, m_ in _MOVE44.items()}


def _unfit(path, added):
    """every object back where it stood before build44_fit.py moved it -> how many there were"""
    m_, n_ = _AFTER44.get(os.path.basename(path)[:-5], {}), 0
    for o_ in added.values() if m_ else ():
        v_ = m_.get(_FIT44.key(o_)) if o_.get("Mesh") else None
        if v_:
            n_ += 1
            for k_, d_ in zip("XYZ", v_):
                o_["Transform"]["Position"][k_] = round(o_["Transform"]["Position"][k_] - d_ * 1e-4, 4) + 0.0
    return n_


def _load(path):
    w_ = json.loads(open(path, "rb").read().decode("utf-8-sig"))
    a_ = w_["Changes"]["Added"]
    _unfit(path, a_)
    for k_ in ("Added", "Collisions"):                                             # (what the same step put up has checks of its own, too)
        for i_ in [i_ for i_, o_ in w_["Changes"][k_].items() if _FIT44.ours(o_)]:
            del w_["Changes"][k_][i_]
    for o_ in WALLS44["gone"].get(os.path.basename(path), []):
        a_[o_["Id"]] = {"NodeReference": "", "Template": None, "Replaces": [], "Materials": [], "Occluder": {"Type": "None", "AutohideScale": 255},
                        "StreamingDistance": None, "MeshEdit": None, **o_}        # (what is not there hides nothing)
    for o_ in WALLS44.get("thin", {}).get(os.path.basename(path), []):            # (pressed flat where two stand back to back: as they were)
        a_[o_["Id"]]["Transform"] = o_["Transform"]
    for i_ in [i_ for i_ in a_ if i_ in _UP44]:
        del a_[i_]
    return w_


def _raw_count(path):
    """how many meshes a project really adds (what Studio exported), without _load()'s old modules, with the designed walls"""
    return len(json.loads(open(path, "rb").read().decode("utf-8-sig"))["Changes"]["Added"])


d = _load(world_path)
L = json.load(open(layout_path))
SX, SY, SZ = L["shift"]
CX, CY = L["ring_center_design"]
ch = d["Changes"]
added, elements, collisions = ch["Added"], ch["Elements"], ch["Collisions"]
# r28: the Sky Port (the gangways, docks 2 and 3, the round deck's floor caps, the checkpoints) is a project of its own
# too (world/crystal_palace_skyport.ncwe): the checks that look at the station as the game shows it take it in
R28 = L.get("r28") or {}
# r28c: the West Lift, a third lift in the main core (generator/build28c.py)
R28C = L.get("r28c") or {}
_WS28C = R28C.get("shaft") or {}
# r29: the Head Admin Dome 25 m higher over the Sky Deck's glass dome (generator/build29_dome.py)
R29 = L.get("r29") or {}
RAISE29 = float((R29.get("dome") or {}).get("raise", 0.0))
# r30: the Holo Opera House (generator/build30_theater.py: a project of its own, crystal_palace_theater.ncwe; the Opera
# bridge and the North Lift's stop at 3950 are the palace's), the Sky Port's docking berths (build30_cradles.py) and
# NCART's ride floor (build30_ncart_floor.py)
R30 = L.get("r30") or {}
R372 = L.get("r372") or {}          # r37.2: the walkways, the closed staircases, the dome, the desk monitors


def _in_west_shaft(x, y):
    return bool(_WS28C) and _WS28C["x0"] - 1e-6 <= x <= _WS28C["x1"] + 1e-6 and _WS28C["y0"] - 1e-6 <= y <= _WS28C["y1"] + 1e-6
SP_PATH = os.path.join(os.path.dirname(os.path.abspath(world_path)), R28["file"]) if R28.get("file") else None
spd = _load(SP_PATH) if SP_PATH and os.path.exists(SP_PATH) else None
s_added, s_elements, s_collisions = ((spd["Changes"]["Added"], spd["Changes"]["Elements"], spd["Changes"]["Collisions"]) if spd
                                     else ({}, {}, {}))
# r29: NCART is a project of its own (its lines, stations, entrances' stairs and booths, the booths' real doors)
NC29 = (R29.get("ncart") or {})
NC_PATH = os.path.join(os.path.dirname(os.path.abspath(world_path)), NC29["file"]) if NC29.get("file") else None
ncd = _load(NC_PATH) if NC_PATH and os.path.exists(NC_PATH) else None
n_added, n_elements, n_collisions = ((ncd["Changes"]["Added"], ncd["Changes"]["Elements"], ncd["Changes"]["Collisions"]) if ncd
                                     else ({}, {}, {}))
# r30: the Holo Opera House is a project of its own (crystal_palace_theater.ncwe), moved by the same shift
TH_PATH = os.path.join(os.path.dirname(os.path.abspath(world_path)), R30["file"]) if R30.get("file") else None
thd = _load(TH_PATH) if TH_PATH and os.path.exists(TH_PATH) else None
t_added, t_elements, t_collisions = ((thd["Changes"]["Added"], thd["Changes"]["Elements"], thd["Changes"]["Collisions"]) if thd
                                     else ({}, {}, {}))
fails = 0
checks = 0


def ok(name, cond, detail=None):
    global fails, checks
    checks += 1
    if not cond:
        fails += 1
    print("  %s  %s%s" % ("PASS" if cond else "FAIL", name, "" if cond or detail is None else "  -- " + str(detail)))


def design(pos):
    return pos["X"] - SX, pos["Y"] - SY, pos["Z"] - SZ


# ------------------------------------------------------------------------------------------------ cut-out
print("== station cut-out")
# r44: the hull was the game's unfinished stand-in, cut open for our rooms; the finished station stands in its place now (the
# game's own parts, five ring hulls, two belts of screens and an apron of our own: generator/build44_station.py). What the stand-in was
# cut with is what the parts leave clear: generator/data/r44_boxes.json, in the stand-in's frame.
sys.path.insert(0, os.path.join(_GEN44, "models"))
import m_ads as MA44  # noqa: E402
import m_station as MS44  # noqa: E402

CLEAR44 = json.load(open(os.path.join(_GEN44, "data", "r44_boxes.json")))
ST44 = json.load(open(os.path.join(_GEN44, "data", "r44_station.json")))
ops = CLEAR44["boxes"]
EXT = tuple(MS44.BASE)
ok("r44: the unfinished stand-in hull is gone, from every project",
   not any(str((o.get("Mesh") or {}).get("Path")).endswith("orbital_station_a.mesh") for a_ in (added, s_added, n_added, t_added) for o in a_.values()))
ok("at least 200 boxes to keep clear", len(ops) >= 200, len(ops))
ok("every one is a cut without jambs", all(o.get("op") == "cut" and o.get("Jambs") is False for o in ops))
STATION44 = [o for o in s_added.values() if (o.get("Name") or "").startswith("station: ")]
_parts44 = {o["Name"][9:]: o for o in STATION44}
ok("r44: the finished station: %d placings of the game's parts, %d ring hulls, two belts of screens and the Sky Port's apron of our own, the sheets' card"
   % (len(MS44.PARTS) - len(MS44.HULLS), len(MS44.HULLS)), len(STATION44) == len(MS44.PARTS) + 4 and
   {x_[0] for x_ in MS44.PARTS} | {"the Sky Port's apron", "the sheets' card", "screens L", "screens U"} == set(_parts44), sorted(_parts44)[:6])
_bad44 = []
_world44 = [MS44.from_op(b_) for b_ in ops]
for _p44 in MS44.PARTS:
    _o44 = _parts44[_p44[0]]
    _t44 = _o44["Transform"]
    if max(abs(_t44["Position"][k_] - v_) for k_, v_ in zip("XYZ", (EXT[0], EXT[1], EXT[2] + _p44[2]))) > 1e-3:
        _bad44.append((_p44[0], "stands at", _t44["Position"]))
    if _o44.get("StreamingDistance") != 10000.0 or (_o44.get("Occluder") or {}).get("Type") != "None":
        _bad44.append((_p44[0], "seen from", _o44.get("StreamingDistance"), _o44.get("Occluder")))
    _own44 = _p44[0] in MS44.HULLS
    if _own44 != str(_o44["Mesh"]["Path"]).startswith("ncwe\\custom\\cp_hull_"):
        _bad44.append((_p44[0], "is", _o44["Mesh"]["Path"]))
    _cut44 = ST44["cuts"].get(_p44[0])
    _me44 = ((_o44.get("MeshEdit") or {}).get("Ops")) or []
    if len(_me44) != (len(_cut44["boxes"]) + len(_cut44["extra"]) if _cut44 else 0):
        _bad44.append((_p44[0], "cuts", len(_me44)))
    for _k44, _i44 in enumerate(_cut44["boxes"] if _cut44 else []):
        _want44 = MS44.to_op(_world44[_i44], _p44)
        if max(abs(_want44[g_][k_] - _me44[_k44][g_][k_]) for g_ in ("Center", "HalfSize") for k_ in "XYZ") > 2e-3:
            _bad44.append((_p44[0], "box", _i44))
ok("r44: every part where the station has it, seen from 10 km, hiding nothing by itself, cut with the boxes measured for it", not _bad44, _bad44[:4])
# the belts of screens round the two big rings (generator/models/m_ads.py): on their rings, clear of every room, every advert the
# right way round for whoever faces it (the game's own band has half of them back to front)
_ads44 = MA44.build()
_v44 = [v_ for p_ in _ads44.parts.values() for a_ in p_[0] for v_ in a_]
_in44, _at44 = [], []
for _k44 in "LU":
    _t44 = _parts44["screens " + _k44]["Transform"]
    _yw44 = 2.0 * math.atan2(_t44["Rotation"]["Z"], _t44["Rotation"]["W"])
    if max(abs(_t44["Position"][k_] - v_) for k_, v_ in zip("XYZ", (EXT[0], EXT[1], EXT[2] + MS44.RING[_k44][0]))) > 1e-3 \
            or "\\cp_ads_band_" not in _parts44["screens " + _k44]["Mesh"]["Path"]:
        _at44.append((_k44, _t44["Position"], _parts44["screens " + _k44]["Mesh"]["Path"]))
    _c44, _s44 = math.cos(_yw44), math.sin(_yw44)
    for v_ in _v44[::3]:
        _q44 = (v_[0] * _c44 - v_[1] * _s44, v_[0] * _s44 + v_[1] * _c44, v_[2] + MS44.RING[_k44][0])
        for _c, _a, _h in _world44:
            _d44 = [_q44[i_] - _c[i_] for i_ in range(3)]
            if max(abs(d_) for d_ in _d44) < 900 and all(abs(sum(_d44[j_] * _a[i_][j_] for j_ in range(3))) < _h[i_] - 1e-3 for i_ in range(3)):
                _in44.append((_k44, [round(x_, 1) for x_ in _q44]))
ok("r44: a belt of screens round either big ring, in nobody's way", not _at44 and not _in44, (_at44[:2], _in44[:3]))
_read44 = collections.Counter()
for n_, p_ in _ads44.parts.items():
    if n_ != "ads" and not n_.startswith("ad_live_"):
        continue
    for P_, N_, U_, I_ in zip(*p_[:4]):
        (_a0, _a1, _a3), (_u0, _u1, _u3) = (P_[0], P_[1], P_[3]), (U_[0], U_[1], U_[3])
        _nn = N_[0]
        _right = (-_nn[1], _nn[0], 0.0)                     # to the right of somebody who faces the screen: up x towards them
        _du = (_u1[0] - _u0[0]) * sum((_a1[i_] - _a0[i_]) * _right[i_] for i_ in range(3))
        _dv = (_u3[1] - _u0[1]) * (_a3[2] - _a0[2])
        _read44["reads right" if _du > 0 and _dv < 0 else "back to front"] += 1
ok("r44: every advert on them reads the right way round (%d pieces)" % _read44["reads right"], _read44["reads right"] > 800 and not _read44["back to front"], dict(_read44))
ok("r44: the cuts were measured against these very boxes", ST44["boxes_sha1"] == CLEAR44["sha1"] and (L.get("r44") or {}).get("station", {}).get("boxes_sha1") == CLEAR44["sha1"])


def q_conj_rotate(q, v):
    """Rotate v by the conjugate of q (x, y, z, w): the box frame from the mesh frame."""
    x, y, z, w = -q[0], -q[1], -q[2], q[3]
    vx, vy, vz = v
    tx, ty, tz = 2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx)
    return (vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx))


BOXES = []
for o in ops:
    c, r, h = o["Center"], o["Rotation"], o["HalfSize"]
    BOXES.append(((c["X"], c["Y"], c["Z"]), (r["X"], r["Y"], r["Z"], r["W"]), (h["X"], h["Y"], h["Z"])))


def inside_cut(x, y, z):
    """A design-frame point inside any cut box (mesh space = the editor's Y-up view of game space)."""
    gx, gy, gz = x + SX - EXT[0], y + SY - EXT[1], z + SZ - EXT[2]
    v = (gx, gz, -gy)
    for c, q, h in BOXES:
        lx, ly, lz = q_conj_rotate(q, (v[0] - c[0], v[1] - c[1], v[2] - c[2]))
        if abs(lx) <= h[0] + 1e-3 and abs(ly) <= h[1] + 1e-3 and abs(lz) <= h[2] + 1e-3:
            return True
    return False


def P(th, r):
    t = math.radians(th)
    return CX + r * math.cos(t), CY + r * math.sin(t)


def ring_samples(a0, a1, r0, r1, z0, z1):
    th = a0 + 0.25
    while th <= a1 - 0.25 + 1e-9:
        for r in (r0, (r0 + r1) / 2.0, r1):
            for z in (z0, (z0 + z1) / 2.0, z1):
                x, y = P(th, r)
                yield (x, y, z)
        th += 0.5


def box_samples(x0, x1, y0, y1, z0, z1, step=2.0):
    y = y0
    while y <= y1 + 1e-9:
        for x in (x0, (x0 + x1) / 2.0, x1):
            for z in (z0, (z0 + z1) / 2.0, z1):
                yield (x, y, z)
        y += step


FL, FU = 4042.02, 4192.0
VOLUMES = [("ring L rooms (-150..-3)", ring_samples(-150, -3, 412.3, 436.7, FL + 0.3, FL + 21.6)),
           ("ring L rooms (51..129)", ring_samples(51, 129, 412.3, 436.7, FL + 0.3, FL + 21.6)),
           ("ring U rooms (-150..-12)", ring_samples(-150, -12, 412.3, 436.7, FU + 0.3, FU + 20.1)),
           ("ring U rooms and hotel (-10.5..201)", ring_samples(-10.5, 201, 412.3, 436.7, FU + 0.3, FU + 20.1)),
           ("C1 spoke walkway L", box_samples(-15001.3, -14993.7, -5411.8, -5002.6, 4055.3, 4063.6)),
           ("C2 spoke walkway U", box_samples(-15001.3, -14993.7, -5411.7, -5002.6, 4192.3, 4200.4)),
           ("C3 cinema bridge", box_samples(-15001.3, -14993.7, -5223.4, -5002.6, 3918.3, 3922.3)),
           ("C4 galleria bridge", box_samples(-15001.3, -14993.7, -5255.9, -5002.6, 4116.3, 4120.3)),
           ("C5 sky garden bridge", box_samples(-15001.3, -14993.7, -5229.9, -5002.6, 4250.3, 4254.3)),
           ("C7 north walkway L", box_samples(-15006.3, -14998.7, -4996.9, -4588.1, 4055.3, 4063.6)),
           ("C8 north walkway U", box_samples(-14999.3, -14991.7, -4989.8, -4588.1, 4192.3, 4200.4)),
           ("C8 landing", box_samples(-15006.3, -14991.7, -4996.9, -4990.2, 4192.3, 4200.4)),
           ("W1 Palace Cinema", ring_samples(-105, -75, 224.0, 270.5, 3909.0, 3951.5)),
           ("W2 Galleria", ring_samples(-105, -75, 256.5, 289.5, 4116.3, 4136.6)),
           ("W3 Sky Garden", ring_samples(-105, -75, 230.5, 262.5, 4250.3, 4277.6)),
           ("Grand Lift shaft", box_samples(-14998.0, -14994.4, -5001.8, -4998.2, 3913.0, 4431.0, step=0.9)),
           ("North Lift shaft", box_samples(-15005.6, -15002.0, -5001.3, -4997.7, 4050.0, 4431.0, step=0.9)),
           ("Sky Port gangway", box_samples(-15001.3, -14993.7, -5051.9, -5022.2, 4416.3, 4419.4)),
           ("shuttle cabin", box_samples(-15001.2, -14969.8, -5063.6, -5052.3, 4416.3, 4419.2))]
for name, pts in VOLUMES:
    pts = list(pts)
    miss = [p for p in pts if not inside_cut(*p)]
    ok("%s: %d samples inside the cut boxes" % (name, len(pts)), not miss,
       "%d outside, e.g. %s" % (len(miss), [tuple(round(c, 2) for c in m) for m in miss[:3]]))
# the cut must not reach the hull's own floor, roof or outer skin: samples just outside the rooms stay uncut
outside = [(P(-60, 438.2) + (FU + 5.0,)), (P(-60, 424.0) + (FU - 0.4,)), (P(-60, 424.0) + (FU + 21.0,)),
           (P(-120, 438.2) + (FL + 5.0,)), (P(-120, 424.0) + (FL - 0.3,)), (P(160, 424.0) + (FL + 5.0,))]   # r15: 20 deg is the Snow Realm now
ok("the hull outside the rooms (outer skin, floors, roofs, the unbuilt stretch) is left whole",
   not any(inside_cut(*p) for p in outside), [p for p in outside if inside_cut(*p)])

# ------------------------------------------------------------------------------------------------ water
print("== water")
SHEET = "base\\environment\\quests\\q113_arasaka_estate\\water_mesh_arasaka_estate_b.mesh"
PATCH = "engine\\meshes\\global_ocean_patch\\global_ocean_patch.mesh"
sheets = [o for o in added.values() if o.get("Mesh") and o["Mesh"]["Path"] == SHEET]
patches = [o for o in added.values() if (o.get("Template") or {}).get("NodeType") == "worldWaterPatchNode"]
ok("no water sheet left", not sheets, len(sheets))
_ph_patches = [o for o in patches if o["Name"].startswith(("PH", "lobby reflecting pool"))]
_r15_patches = [o for o in patches if o["Name"].startswith(("SR", "snow realm"))]
# r37.3: "remove the pools in the way in the resort we only need the big long infinity that goes all the way down" --
# the main pool and the two jacuzzis gone (their 14 cells): the infinity pool, the lap pool, the hot tubs are left
ok("67 water patches (36 pool cells, 31 terrarium pond cells) besides the penthouses' pools (r37.3: no main pool, no jacuzzis)",
   len(patches) - len(_ph_patches) - len(_r15_patches) == 67, len(patches) - len(_ph_patches) - len(_r15_patches))
names = {}
for o in patches:
    names[o["Name"]] = names.get(o["Name"], 0) + 1
ok("every pool has water", all(names.get(n, 0) > 0 for n in ("infinity pool water", "lap pool water", "hot tub water",
                                                               "terrarium pond water")), names)
ok("the resort's main pool and jacuzzis are gone (r37.3): no water, no steps, no ladders, no rims of theirs",
   not any(n_.startswith(("main pool", "jacuzzi", "polar pool")) for n_ in names)
   and not any(str(o_.get("Name", "")).startswith(("main pool", "jacuzzi")) for o_ in added.values()),
   sorted({str(o_.get("Name")) for o_ in added.values() if str(o_.get("Name", "")).startswith(("main pool", "jacuzzi"))})[:6])
ok("patches draw the swimming-pool water patch", all(o["Mesh"]["Path"] == PATCH and o["Mesh"]["Appearance"] == "swimming_pool" for o in patches))
ok("patches copy the game's pool node and leave it in the city", all(o["Replaces"] == [] for o in patches))
t0 = patches[0]["Template"] if patches else {}
ok("one template node for all", all(o["Template"] == t0 for o in patches))
ok("the template's sector is a project source", str((t0.get("Sector") or {}).get("Hash")) in (d.get("Sources") or {}))
ok("the template guards are set", t0.get("ExpectedNodes", 0) > 0 and t0.get("NodeIndex", -1) >= 0 and t0.get("PlacementIndex", -1) >= 0)
ok("patches are flat and level (r23: the Terrarium's ponds as flat as the game's own jungle pond, scale z 0.1)",
   all(abs(o["Transform"]["Scale"]["Z"] - (0.1 if o["Name"] == "terrarium pond water" else 1.0)) < 1e-6 and
       abs(o["Transform"]["Rotation"]["X"]) < 1e-6 and abs(o["Transform"]["Rotation"]["Y"]) < 1e-6 for o in patches))
R20 = L.get("r20") or {}
_INF20 = {i_["pool"] + " water": i_["water"] for i_ in (R20.get("spa") or {}).get("infinity", [])}
ok("water 0.1 m under the pool decks (r20: the infinity pools to the brim; r23: the Terrarium's ponds 0.05 m)",
   all((o["Name"] == "terrarium pond water" and abs(design(o["Transform"]["Position"])[2] - (FL - 0.05)) < 0.002) or
                                           abs(design(o["Transform"]["Position"])[2] - (FU - 0.1)) < 0.02 or
                                           (o["Name"] in _INF20 and abs(design(o["Transform"]["Position"])[2] - _INF20[o["Name"]]) < 0.005) or
                                           (o["Name"] != "terrarium pond water" and abs(design(o["Transform"]["Position"])[2] - (FL - 0.1)) < 0.02) or
                                           (o in _ph_patches and abs(design(o["Transform"]["Position"])[2] - (3918.0 - 0.1)) < 0.02) or
                                           (o["Name"].startswith("SR") and abs(design(o["Transform"]["Position"])[2] - (4395.0 - 0.1)) < 0.02) or
                                           (o["Name"] == "snow realm hot tub water" and abs(design(o["Transform"]["Position"])[2] - (FL + 0.83)) < 0.02)
                                           for o in patches))

# ------------------------------------------------------------------------------------------------ furnishing
print("== furnishing")
VEND = "base\\gameplay\\devices\\vending_machines\\vending_machine_1.ent"
LOOKS = ("vending_machines_a_", "vending_machines_b_", "vending_machines_c_", "vending_machines_d_", "vending_machines_e_",
         "vending_machines_f_", "vending_machines_i_", "vending_machines_k_", "vending_machines_o_")
vend = [e for e in elements.values() if e["Properties"].get("Resource") == VEND]
brendan = [e for e in vend if e["Properties"].get("Appearance") == "vending_machines_a_brendan"]
ok("vending machines (the city's VendingMachine device): 60 or more", len(vend) >= 60, len(vend))
ok("Brendan in 10 or more places", len(brendan) >= 10, len(brendan))
ok("every vending machine wears a vending look", all(e["Properties"].get("Appearance", "").startswith(LOOKS) for e in vend))
fish_all = [e for e in elements.values() if "flying_plaza_fish" in e["Properties"].get("Resource", "")]   # (r13: see below)
ads = [e for e in elements.values() if "digital_stand_frame" in e["Properties"].get("Resource", "")]
ok("Corpo Plaza ad stands: 20 or more", len(ads) >= 20, len(ads))
benches = [o for o in added.values() if o.get("Mesh") and o["Mesh"]["Path"].endswith("outdoor_bench_a.mesh")]
ok("Corpo Plaza benches: 20 or more, the plaza's look", len(benches) >= 20 and all(o["Mesh"]["Appearance"] == "rich" for o in benches), len(benches))
stands = [o for o in added.values() if o.get("Mesh") and o["Mesh"]["Path"].endswith("kiosk_medium_d.mesh") and "stand" in o["Name"]]
ok("snack, souvenir and coffee stands", len(stands) >= 4, len(stands))
coll_names = set(c["Name"] for c in collisions.values())
ok("benches, stands and ad stands have collision", all(n in coll_names for n in ("galleria Corpo Plaza bench collision",
                                                                               "pool deck snack stand collision",
                                                                               "NCX info board collision")))   # r25: the Sky Deck's two ad stands became NCX boards
# nothing new on a spawn/landing point or in a lift shaft
new_pts = [design(e["Transform"]["Position"]) for e in vend + ads] + [design(o["Transform"]["Position"]) for o in benches + stands]
# r13: the portals' columns and the sculptures' plinths stand on floors people walk too
new_pts += [design(o["Transform"]["Position"]) for o in added.values()
            if o["Name"].endswith(" portal column") or o["Name"].endswith(" sculpture plinth")]
marks = []
for key, p in sorted((L.get("points") or {}).items()):         # travel points, design frame [x, y, z, heading]
    if isinstance(p, list) and len(p) == 4 and abs(p[0]) > 1000:
        marks.append((key, p[0], p[1], p[2]))
for i, s in enumerate((L.get("points") or {}).get("seats") or []):
    marks.append(("shuttle seat %d" % (i + 1), s[0], s[1], 4416.05))
for k, p in sorted(((L.get("hotel") or {}).get("rooms") or {}).items()):
    marks.append(("hotel room %s" % k, p[0], p[1], p[2]))
spawn = (-14996.34 - SX, 10439.77 - SY, 15416.0 - SZ)              # r26b: in the NCX ship's cabin
marks.append(("join spawn 'here'", spawn[0], spawn[1], spawn[2]))
marks.append(("r26's join spawn on the Sky Deck", -14997.08 - SX, 10479.86 - SY, 15416.0 - SZ))
ok("spawn, travel, seat and hotel points to keep clear: 20 or more", len(marks) >= 20, len(marks))
blocked = []
for nm, mx, my, mz in marks:
    near = [p for p in new_pts if abs(p[2] - mz) < 3.0 and math.hypot(p[0] - mx, p[1] - my) < 2.5]
    if near:
        blocked.append((nm, [tuple(round(c, 1) for c in q) for q in near[:2]]))
ok("nothing new within 2.5 m of any of the %d points" % len(marks), not blocked, blocked[:4])
for nm, sx_, sy_ in (("Grand Lift", -14996.18, -5000.0), ("North Lift", -15003.82, -4999.5)):
    inside = [p for p in new_pts if math.hypot(p[0] - sx_, p[1] - sy_) < 2.3]     # the cabin (r13: portals stand 3.5 m out)
    ok("nothing new in the %s shaft" % nm, not inside, inside[:2])

# ------------------------------------------------------------------------------------------------ space backdrop
print("== space backdrop")
# The game hides a mesh at the distance its own size gives it: the Earth, the Moon and the starfield are full-size
# meshes (an NCWE mesh edit scales their vertices), not 1 m quest meshes scaled up on their nodes.
SKY = {"space_starfield": (2, (439, 439)), "space_moon": (1, (1677,)), "space_earth globe": (1, (6473,)),
       "space_earth city lights": (2, (23605, 23565))}
by_name = {}
for o in added.values():
    if o["Name"].startswith("space_"):
        by_name.setdefault(o["Name"], []).append(o)
ok("one of each backdrop mesh", all(len(by_name.get(n, [])) == 1 for n in list(SKY) + ["space_earth atmosphere"]),
   {n: len(v) for n, v in by_name.items()})
for name, (parts, counts) in SKY.items():
    o = by_name[name][0]
    me = o.get("MeshEdit") or {}
    ops = me.get("Ops") or []
    sc = o["Transform"]["Scale"]
    good = (len(ops) == 1 and ops[0].get("op") == "transform" and me.get("Id") == o["Id"]
            and (me.get("Source") or {}).get("Path") == o["Mesh"]["Path"])
    verts = ops[0].get("Vertices") if good else []
    every = good and len(verts) == parts and all(v["Part"] == i and v["Indices"] == list(range(counts[i])) for i, v in enumerate(verts))
    m = ops[0].get("Matrix", {}) if good else {}
    s_ = m.get("M11", 0)
    uniform = good and s_ > 10 and m.get("M22") == s_ and m.get("M33") == s_ and m.get("M44") == 1 and all(
        m.get("M%d%d" % (r, c), 1) == 0 for r in range(1, 5) for c in range(1, 5) if r != c)
    ok("%s: full-size mesh (x%.0f in its vertices, every vertex of %d part(s)), node unscaled" % (name, s_, parts),
       every and uniform and sc["X"] == sc["Y"] == sc["Z"] == 1, (good, every, uniform, sc))
atm = by_name["space_earth atmosphere"][0]
ok("the atmosphere shell keeps its node scale (its air is drawn around a radius in mesh units)",
   atm.get("MeshEdit") is None and atm["Transform"]["Scale"]["X"] > 1000)
streams = [o.get("StreamingDistance") for n in list(SKY) + ["space_earth atmosphere"] for o in by_name[n]] + [o.get("StreamingDistance") for o in STATION44 if "card" not in o["Name"]]
ok("backdrop and hull stream from 10 km at most (NCWE's own maximum)", all(v is not None and 0 < v <= 10000 for v in streams), streams)
earth = [by_name[n][0]["Transform"]["Position"] for n in ("space_earth globe", "space_earth city lights", "space_earth atmosphere")]
ok("the Earth's three layers share one centre", all(abs(e[k] - earth[0][k]) < 1e-3 for e in earth for k in "XYZ"))
R_ATM = by_name["space_earth atmosphere"][0]["Transform"]["Scale"]["X"] * 0.499
R_MOON = 386.2 * 0.5          # the Moon mesh is 0.985 m across, scaled x386.2
for nm, c, r in (("the Earth (atmosphere shell)", earth[0], R_ATM), ("the Moon", by_name["space_moon"][0]["Transform"]["Position"], R_MOON)):
    lo = [c[k] - r for k in "XYZ"]; hi = [c[k] + r for k in "XYZ"]
    ok("%s lies inside the world range (+-16384 m)" % nm, all(-16384 <= v <= 16384 for v in lo + hi), (lo, hi))
suns = [e for e in elements.values() if e["Name"] == "space_earth sunlight"]
ok("five sunlight spots, centred on the Earth's east-west line", len(suns) == 5 and abs(
    sum(e["Transform"]["Position"]["X"] for e in suns) / 5 - earth[0]["X"]) < 1.0, [e["Transform"]["Position"]["X"] for e in suns])

# ------------------------------------------------------------------------------------------------ lift area (r13)
print("== lift area")
GLX, GLY, NLX, NLY = -14996.18, -5000.0, -15003.82, -4999.5
# the station mesh is cut away round the lifts: everything within r 32.5 of the axis from under the pits to the dome's
# top band; the stem below, the spire above, the hub's discs further out and the cinema bridge's rim stay
col = []
for k in range(48):
    t = math.radians(7.5 * k)
    for r in (0.5, 9.0, 16.0, 24.0, 32.4):
        for z in (3913.0, 3935.0, 4060.0, 4135.0, 4205.0, 4300.0, 4380.0, 4416.5, 4441.3):
            col.append((CX + r * math.cos(t), CY + r * math.sin(t), z))
miss = [p for p in col if not inside_cut(*p)]
ok("the column round the lifts is cut away (%d samples, r <= 32.4, z 3913..4441.3)" % len(col), not miss,
   "%d outside, e.g. %s" % (len(miss), [tuple(round(c, 2) for c in m) for m in miss[:3]]))
keep = [(CX + 9.5, CY, 3905.0), (CX, CY + 9.5, 3890.0), (CX + 8.0, CY, 4450.0 + RAISE29), (CX, CY - 8.0, 4500.0),
        (CX + 45.0, CY, 4060.0), (CX - 50.0, CY, 4130.0), (CX, CY + 60.0, 4250.0), (CX + 44.0, CY, 3925.0)]
ok("the stem, the spire, the hub's discs (r >= 45) and the lower rim stay", not any(inside_cut(*p) for p in keep),
   [p for p in keep if inside_cut(*p)])
OLD = ("central lift core", "Sky Deck lift tower", "Dome lift tower", "Cinema bridge gate", "Cinema bridge lobby gate",
       "Casino walkway gate", "Casino walkway lobby gate", "Galleria bridge gate", "Galleria bridge lobby gate",
       "Resort walkway gate", "Sky garden bridge gate", "North casino walkway gate", "North casino walkway lobby gate",
       "North resort walkway gate", "Grand Lift landing sign", "North Lift landing sign")
left = sorted({o["Name"] for t in (added, elements, collisions) for o in t.values()
               if any(o["Name"] == f or o["Name"].startswith(f + " ") for f in OLD)})
ok("the old core, the spindle's gates and the two hexagonal towers are gone", not left, left[:5])
ok("the cinema bridge's gates on the hub's lower rim stay", all(any(o["Name"].startswith(f) for o in added.values())
                                                                 for f in ("Cinema bridge outer gate", "Cinema bridge inner gate")))


def yaw_of(o):
    q = o["Transform"]["Rotation"]
    return math.degrees(2.0 * math.atan2(q.get("Z", 0.0), q.get("W", 1.0))) if not q.get("IsIdentity") else 0.0


def covers(o, p, depth=0.35):
    """Does this Arasaka wall module (6.001 x 0.202 x 4.001 m, pivot at its +X end) cover the design point p?"""
    x0, y0, z0 = design(o["Transform"]["Position"])
    sc = o["Transform"]["Scale"]
    a = math.radians(yaw_of(o))
    dx, dy = p[0] - x0, p[1] - y0
    lx, ly = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
    return (-6.001 * sc["X"] - 1e-3 <= lx <= 1e-3 and -depth <= ly <= 0.202 * sc["Y"] + depth
            and z0 - 1e-3 <= p[2] <= z0 + 4.001 * sc["Z"] + 1e-3)


def covers_glass(o, p, depth=0.35):
    """Does this Arasaka glass pane (3 x 0.452 x 6 m, local x -3..0, y -0.051..0.401) cover the design point p?"""
    x0, y0, z0 = design(o["Transform"]["Position"])
    sc = o["Transform"]["Scale"]
    a = math.radians(yaw_of(o))
    dx, dy = p[0] - x0, p[1] - y0
    lx, ly = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
    return (-3.0 * sc["X"] - 1e-3 <= lx <= 1e-3 and -0.051 * sc["Y"] - depth <= ly <= 0.401 * sc["Y"] + depth
            and z0 - 1e-3 <= p[2] <= z0 + 6.0 * sc["Z"] + 1e-3)


for nm, lx, ly, yaw, stops in (("Grand Lift", GLX, GLY, 0.0, [3908.0, 3918.0, 4055.0, 4116.0, 4192.0, 4250.0, 4416.0, 4426.0 + RAISE29]),   # r18: the maintenance level
                               ("North Lift", NLX, NLY, 180.0, ([3950.0] if R30 else []) +             # r30: the opera
                                [4055.0, 4192.0, 4395.0, 4416.0, 4426.0 + RAISE29])):   # r15: the residences; r29: the dome
    front = [o for o in added.values() if o["Name"] == nm + " shaft front"]
    parts = {k: sum(1 for o in added.values() if o["Name"] == nm + " shaft " + k) for k in ("front", "side", "back", "roof", "pit")}
    ok("%s: its own shaft (front, sides, back, roof, pit)" % nm, all(v > 0 for v in parts.values()), parts)
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    loc = lambda u, v: (lx + u * c - v * s_, ly + u * s_ + v * c)
    door = [loc(-1.32, -3.51) + (z + 1.25,) for z in stops]           # the door's middle, on the shaft's front plane
    blocked = [p for p in door if any(covers(o, p) for o in front)]
    ok("%s: its doors open at all %d stops" % (nm, len(stops)), not blocked, blocked[:2])
    beside = [loc(-1.32 + 3.0, -3.51) + (z + 1.25,) for z in stops]    # 3 m beside the door: the wall
    glass_ = [o for o in added.values() if o["Name"] == nm + " landing glass"]     # r16: glass there, at every landing
    ok("%s: the shaft wall, or since r16 its landing glass, stands beside its doors" % nm,
       all(any(covers(o, p) for o in front) or any(covers_glass(o, p) for o in glass_) for p in beside))
    cols = sum(1 for o in added.values() if o["Name"] == nm + " portal column")
    por37 = sum(1 for o in added.values() if o["Name"] == nm + " portal (r37)")      # r37: one model a landing
    signs = sum(1 for o in added.values() if o["Name"].startswith(nm + " portal sign "))
    mats = sum(1 for o in added.values() if o["Name"] == nm + " landing mat")
    ok("%s: a portal at every landing (%d r37 portals, %d of r22's columns left, %d lintel letters, %d mats)" % (
       nm, por37, cols, signs, mats),
       ((cols == 2 * len(stops) and por37 == 0) or (cols == 0 and por37 == len(stops))) and mats == len(stops) and
       signs == 9 * len(stops))
    lines = sum(1 for o in added.values() if o["Name"] == nm + " shaft corner light")
    ok("%s: light lines up the shaft's four corners" % nm, lines >= 100, lines)
ends = sorted(o["Name"] for o in added.values() if o["Name"].endswith(" end wall") and o["Name"].split(" end wall")[0] in (
    "Bridge D1 (cinema)", "Spoke walkway L (casino ring)", "Bridge D2 (galleria)", "Spoke walkway U (resort ring)", "Bridge D3 (sky garden)"))
ok("the five south walkways end flush with the Grand Lift's shaft", len({n for n in ends}) == 5, sorted(set(ends)))
for nm_, need in (("lift plinth", 12), ("lift column floor", 100),     # r18: the tiles over the Grand Lift's new path went ("dome cap", 20), ("dome cap light", 4),
                  ("sky deck floor filler", 1), ("dome floor filler", 1), ("dome landing floor underside", 8)):
    n_ = sum(1 for o in added.values() if o["Name"] == nm_)
    ok("%s: %d piece(s)" % (nm_, n_), n_ >= need, n_)
heads = [design(o["Transform"]["Position"]) for o in added.values() if o["Name"].startswith(("head admin sign ", "dome staff only sign "))]
ok("the dome's HEAD ADMIN / STAFF ONLY signs hang on the Grand Lift's shaft (not in the air)",
   len(heads) == 18 and all(abs(p_[1] - (GLY - 3.51 - 0.05)) < 0.02 and p_[2] > 4430.0 for p_ in heads), heads[:2])

# ------------------------------------------------------------------------------------------------ holo fish (r13)
print("== holo fish")
# a fish swims a loop inside a box round its anchor (flying_plaza_fish_v1.ent's bounds, turned with its yaw): the
# whole box must stay out of the rings' hull (their inner noses start at r 380, z 3990-4070 and 4150-4222), out of
# the wheel rims' heights (z 4070-4150 and 4220-4300 reach r 320 / 290) and off the spokes and walkways (+-90 deg),
# and reach a ring's windows (eye level 4044 / 4194)
FISH_BOX = (-83.432, 83.298, -53.499, 53.214, -9.436, 43.006)
ok("ten Corpo Plaza holo fish", len(fish_all) == 10, len(fish_all))
angs = []
for e in fish_all:
    x, y, z = design(e["Transform"]["Position"])
    q = e["Transform"]["Rotation"]
    yaw = 0.0 if q.get("IsIdentity") else 2.0 * math.atan2(q.get("Z", 0.0), q.get("W", 1.0))
    corners = [(x + lx * math.cos(yaw) - ly * math.sin(yaw), y + lx * math.sin(yaw) + ly * math.cos(yaw))
               for lx in FISH_BOX[:2] for ly in FISH_BOX[2:4]]
    r_far = max(math.hypot(cx - CX, cy - CY) for cx, cy in corners)
    zl, zh = z + FISH_BOX[4], z + FISH_BOX[5]
    over = lambda a, b: zl < b and zh > a
    hull_clear = r_far < 380.0 or not (over(3990.0, 4070.0) or over(4150.0, 4222.0))
    rims_clear = not (over(4070.0, 4150.0) or over(4220.0, 4300.0))
    span = [math.degrees(math.atan2(cy - CY, cx - CX)) for cx, cy in corners]
    spokes_clear = all(abs(abs(a) - 90.0) > 3.0 for a in span) and not any(
        min(span) < sgn * 90.0 < max(span) for sgn in (-1.0, 1.0) if max(span) - min(span) < 180.0)
    sees = (zl <= 4044.0 <= zh) or (zl <= 4194.0 <= zh)
    angs.append(math.degrees(math.atan2(y - CY, x - CX)))
    ok("%s: its loop (r <= %.1f, z %.0f..%.0f) stays out of the rings, the rims and the walkways, in a ring's windows" % (
        e["Name"], r_far, zl, zh), hull_clear and rims_clear and spokes_clear and sees, (hull_clear, rims_clear, spokes_clear, sees))
angs.sort()
gaps = [b - a for a, b in zip(angs, angs[1:] + [angs[0] + 360.0])]
ok("the fish are spread round the station (widest gap %.0f deg, across a spoke)" % max(gaps), max(gaps) <= 65.0, [round(g) for g in gaps])

# ------------------------------------------------------------------------------------------------ red runners (r13)
print("== red runners")
runs = [o for o in list(added.values()) + list(s_added.values()) if o["Name"].endswith(" red runner")]   # r28: the Sky Port's in its project
names_ = sorted({o["Name"] for o in runs})
length = sum(max(o["Transform"]["Scale"]["X"], o["Transform"]["Scale"]["Y"]) * 6.0 for o in runs)
ok("red runners: %d runs, %.0f m (r16: four more bridges; r30: the Opera bridge's)" % (len(names_), length),
   len(names_) == 13 + (1 if R30 else 0) and length > 2600.0 + (50.0 if R30 else 0.0), names_)
ok("every runner tile wears the Mikoshi red floor", all(o["Mesh"]["Appearance"] == "mikoshi_red" for o in runs))
SECT = {s_["id"]: s_ for s_ in L["sectors"]}


def in_obox(s_, x, y):
    """r28: an oriented box (docks 2 and 3's gangways and cabins): x, y its middle, yaw, hx and hy its half sizes."""
    c_, n_ = math.cos(math.radians(s_["yaw"])), math.sin(math.radians(s_["yaw"]))
    lx, ly = (x - s_["x"]) * c_ + (y - s_["y"]) * n_, -(x - s_["x"]) * n_ + (y - s_["y"]) * c_
    return abs(lx) <= s_["hx"] and abs(ly) <= s_["hy"]


def in_box(sid, x, y, z):
    s_ = SECT[sid]
    return s_["x0"] <= x <= s_["x1"] and s_["y0"] <= y <= s_["y1"] and s_["z0"] <= z <= s_["z1"]


def in_sector(sid, x, y, z):
    s_ = SECT[sid]
    if s_["kind"] == "box":
        return in_box(sid, x, y, z)
    if s_["kind"] == "cyl":
        return math.hypot(x - s_["x"], y - s_["y"]) <= s_["r"] and s_["z0"] <= z <= s_["z1"]
    if s_["kind"] == "obox":
        return in_obox(s_, x, y) and s_["z0"] <= z <= s_["z1"]
    th = math.degrees(math.atan2(y - CY, x - CX))
    r = math.hypot(x - CX, y - CY)
    return (s_["a0"] <= th <= s_["a1"] or s_["a0"] <= th + 360.0 <= s_["a1"]) and s_["r0"] <= r <= s_["r1"] and s_["z0"] <= z <= s_["z1"]


def _in_sec(s_, x, y, z):
    if s_["kind"] == "box":
        return s_["x0"] <= x <= s_["x1"] and s_["y0"] <= y <= s_["y1"] and s_["z0"] <= z <= s_["z1"]
    if s_["kind"] == "cyl":
        return math.hypot(x - s_["x"], y - s_["y"]) <= s_["r"] and s_["z0"] <= z <= s_["z1"]
    if s_["kind"] == "obox":
        return in_obox(s_, x, y) and s_["z0"] <= z <= s_["z1"]
    th = math.degrees(math.atan2(y - CY, x - CX))
    r = math.hypot(x - CX, y - CY)
    return (s_["a0"] <= th <= s_["a1"] or s_["a0"] <= th + 360.0 <= s_["a1"]) and s_["r0"] <= r <= s_["r1"] and s_["z0"] <= z <= s_["z1"]


_NCE_SECS = [s_ for s_ in L["sectors"] if str(s_["id"]).startswith("NCE")]


def in_nce(x, y, z):
    """r29b: inside an NCART entrance (its booth over the stairs' opening, or its hall) -- the room's floor is open there
    on purpose; the r29 section checks those floors itself."""
    return any(_in_sec(s_, x, y, z) for s_ in _NCE_SECS)


def tile_centre(o):
    x, y, z = design(o["Transform"]["Position"])                      # the pivot is the tile's +X +Y corner
    sc = o["Transform"]["Scale"]
    return (x - 3.0 * sc["X"], y - 3.0 * sc["Y"], z)


off = [tuple(round(c, 1) for c in tile_centre(o)) for o in runs     # (L1, L7: the two mezzanines at the rings' glass)
       if not any(in_sector(sid, *tile_centre(o)) for sid in ("C1", "C2", "C3", "C4", "C5", "C7", "C8", "T1", "T3", "L1", "L7",
                                                              "C9", "CE", "CW", "CD", "SR") + (("OB",) if R30 else ()))]
ok("every runner tile lies on a walkway, a bridge, a mezzanine, the gangway or the Sky Deck", not off, off[:3])
in_shaft = [o["Name"] for o in runs if math.hypot(tile_centre(o)[0] - GLX, tile_centre(o)[1] - GLY) < 3.6 or
            math.hypot(tile_centre(o)[0] - NLX, tile_centre(o)[1] - NLY) < 3.6]
ok("no runner tile inside a lift shaft", not in_shaft, in_shaft[:3])

# ------------------------------------------------------------------------------------------------ art (r13)
print("== art")
paint = [o for o in added.values() if o["Name"].endswith(" painting")]
frames = [o for o in added.values() if o["Name"].endswith(" painting frame")]
posters = [o for o in added.values() if o["Name"].endswith(" poster")]
sculpt = [o for o in added.values() if o["Name"].endswith(" sculpture")]
plinths = [o for o in added.values() if o["Name"].endswith(" sculpture plinth")]
scoll = [c for c in collisions.values() if c["Name"].endswith(" sculpture collision")]
holo25 = [o for o in added.values() if o["Name"] in ("NCX Moon hologram", "NCX Mars hologram")]   # r25: over two plinths
ok("framed paintings: %d, each in its frame" % len(paint), len(paint) >= 20 and len(frames) == len(paint))
ok("frames wear the gold look (metal and default show a dark pane in Studio)", all(o["Mesh"]["Appearance"] == "gold" for o in frames))
ok("posters in the arms market: %d" % len(posters), len(posters) == 6 and all(o["Name"].startswith("L9 ") for o in posters))
ok("sculptures: %d, each on a plinth with collision (r25: and the Sky Deck's two plinths carry the Moon and Mars holograms)" % len(sculpt),
   len(sculpt) >= 8 and len(holo25) == 2 and len(plinths) == len(sculpt) + len(holo25) == len(scoll), (len(sculpt), len(holo25), len(plinths), len(scoll)))


wrong = []
per = {}
for o in paint + posters + sculpt:
    sid = o["Name"].split(" ")[0]
    x, y, z = design(o["Transform"]["Position"])
    per[sid] = per.get(sid, 0) + 1
    if sid not in SECT or not in_sector(sid, x, y, z):
        wrong.append((o["Name"], round(x, 1), round(y, 1), round(z, 1)))
ok("every piece hangs or stands inside the room it is named for", not wrong, wrong[:3])
ok("2-3 pieces per room (posters count as a set; the Galleria a gallery since r16): %s" % per,
   all(1 <= (v if sid != "L9" else v // 3) <= 4 for sid, v in per.items() if sid != "W2") and per.get("W2", 0) >= 20, per)

# ------------------------------------------------------------------------------------------------ seats
print("== shuttle seats")
seat = [c for c in collisions.values() if c["Name"] == "shuttle seats collision"]
ok("22 seat-pair collisions", len(seat) == 22, len(seat))
ok("backrests only (0.66 m deep)", all(abs(c["Shapes"][0]["Size"]["X"] - 0.33) < 1e-6 for c in seat))


# ------------------------------------------------------------------------------------------------ the Penthouses (r14)
print("== penthouses")
PHL = L.get("penthouses") or {}
MS = PHL.get("mansions") or []
NCH_ = PHL.get("ncart_halls") or []                   # r29b: five units are the Penthouse Line's station halls
NCH_UNITS = {h_["n"]: h_ for h_ in NCH_}
PF1, PF2, PTOP = (PHL.get("levels") or [0.0, 0.0, 0.0])
ok("35 mansions in the layout (PH01..PH40 but the five units that are NCART's halls: 3, 12, 21, 30, 37)",
   [m_["id"] for m_ in MS] == ["PH%02d" % k for k in range(1, 41) if k not in NCH_UNITS] and sorted(NCH_UNITS) == [3, 12, 21, 30, 37]
   and [h_["id"] for h_ in sorted(NCH_, key=lambda h_: h_["n"])] == ["NCH20", "NCH21", "NCH22", "NCH23", "NCH24"],
   ([m_["id"] for m_ in MS][:3], sorted(NCH_UNITS)))
ok("levels: ground floor at the cinema stop (3918), upper floor 6.3 m up, ceiling 12.6 m up",
   (PF1, PF2, PTOP) == (3918.0, 3924.3, 3930.6), PHL.get("levels"))
_sp = [(m_["a0"], m_["a1"]) for m_ in sorted(MS + NCH_, key=lambda m_: m_["n"])]
ok("the mansions and the halls fill -75..86 and 94..255 edge to edge (the cinema and the lobby between)",
   len(_sp) == 40 and abs(_sp[0][0] + 75.0) < 1e-6 and abs(_sp[19][1] - 86.0) < 1e-3 and abs(_sp[20][0] - 94.0) < 1e-3
   and abs(_sp[39][1] - 255.0) < 1e-3 and all(abs(_sp[i][1] - _sp[i + 1][0]) < 1e-6 for i in list(range(19)) + list(range(20, 39))),
   _sp[:2])
_w_in = [2 * 230.0 * math.sin(math.radians((b_ - a_) / 2.0)) for a_, b_ in _sp]
_w_out = [2 * 270.0 * math.sin(math.radians((b_ - a_) / 2.0)) for a_, b_ in _sp]
ok("each about 32 m wide at its door and 38 m at its glass, 40 m deep (2 floors: 2,800 m2)",
   all(31.5 < a_ < 33.0 for a_ in _w_in) and all(37.5 < b_ < 38.5 for b_ in _w_out), (round(_w_in[0], 2), round(_w_out[0], 2)))
ok("three looks out of five have an indoor pool (24 of 40 units, 22 of the 35 mansions)",
   sum(1 for m_ in MS if m_["pool"]) == 22, sum(1 for m_ in MS if m_["pool"]))

by, eby, cby = {}, {}, {}
for table, dst_ in ((added, by), (elements, eby), (collisions, cby)):
    for o in table.values():
        n_ = o["Name"]
        if n_[:2] == "PH" and n_[2:4].isdigit() and n_[4:5] == " ":
            dst_.setdefault(n_[:4], []).append((n_[5:], o))
NEED = {"floor": 15, "upper floor": 13, "upper ceiling": 20, "ceiling": 13, "glass": 20, "party wall": 8, "front wall": 9,
        "stair tread": 24, "stair landing": 1, "master bed": 1, "master bed mattress": 1, "master bed duvet": 1, "bedroom bed": 2,
        "dining table": 1, "dining chair": 10, "kitchen": 5, "fridge": 1, "kitchen island": 2, "bar stool": 6, "home bar": 3,
        "grand piano": 1, "fireplace": 1, "great room chandelier": 1, "foyer chandelier": 1, "dining chandelier": 1,
        "lounge sofa": 4, "lounge rug": 1, "sculpture": 2, "sculpture plinth": 2, "painting": 2, "painting frame": 2,
        "rain shower": 1, "toilet": 1, "wardrobe": 4, "car dais": 1, "billiard table": 1, "study desk": 1, "hall sofa": 1,
        "master suite glass": 3, "gallery railing": 6, "partition": 4}
short = []
for m_ in MS:
    have = {}
    for n_, o in by.get(m_["id"], []):
        have[n_] = have.get(n_, 0) + 1
    for key, n in NEED.items():
        if have.get(key, 0) < n:
            short.append((m_["id"], key, have.get(key, 0), n))
ok("every mansion fully furnished: %d kinds of piece, each there (floors, walls, glass, stairs, 3 beds, dining for 10, "
   "kitchen, bar, piano, fireplace, chandeliers, art, bathroom...)" % len(NEED), not short, short[:4])
ok("every pool mansion's pool holds water (3 cells), the others a sky lounge",
   all((sum(1 for n_, _ in by.get(m_["id"], []) if n_ == "pool water") == 3) == bool(m_["pool"]) and
       ((sum(1 for n_, _ in by.get(m_["id"], []) if n_ == "sky lounge sofa") == 6) != bool(m_["pool"])) for m_ in MS))
cars = {m_["id"]: [o for n_, o in eby.get(m_["id"], []) if n_ == "supercar"] for m_ in MS}
ok("a supercar on a dais in every hall (the game's decoration Caliburn, Shion, Type-66)",
   all(len(v) == 1 and v[0]["Properties"]["Resource"].startswith("base\\vehicles\\decoration\\entities\\")
       and v[0]["Properties"]["Resource"].endswith("_clean_01.ent") for v in cars.values()), [k for k, v in cars.items() if len(v) != 1])
lights_ = {m_["id"]: sum(1 for n_, o in eby.get(m_["id"], []) if o["Properties"].get("Kind") == 0) for m_ in MS}
ok("every mansion lit (15 or more lights)", all(v >= 15 for v in lights_.values()), min(lights_.values()) if lights_ else None)
for key, n in (("stair collision", 24), ("lid collision", 5), ("floor collision", 5), ("upper floor collision", 9),
               ("party wall collision", 2), ("glass collision", 5), ("supercar collision", 1), ("dining table collision", 1),
               ("kitchen collision", 1), ("home bar collision", 1), ("stair landing collision", 1)):
    bad = [m_["id"] for m_ in MS if sum(1 for n_, _ in cby.get(m_["id"], []) if n_ == key) < n]
    ok("every mansion: %s (%d or more)" % (key, n), not bad, bad[:3])


def box_parts(c):
    x, y, z = design(c["Transform"]["Position"])
    h = c["Shapes"][0]["Size"]
    return x, y, z, h["X"], h["Y"], h["Z"], math.radians(yaw_of(c))


def in_obb(c, pt, pad=0.0):
    x, y, z, hx, hy, hz, a = box_parts(c)
    dx, dy = pt[0] - x, pt[1] - y
    lx, ly = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
    return abs(lx) <= hx + pad and abs(ly) <= hy + pad and abs(pt[2] - z) <= hz + pad


GRID = {}
for c in collisions.values():
    x, y, z, hx, hy, hz, a = box_parts(c)
    rr = math.hypot(hx, hy)
    for gx in range(int((x - rr) // 10), int((x + rr) // 10) + 1):
        for gy in range(int((y - rr) // 10), int((y + rr) // 10) + 1):
            GRID.setdefault((gx, gy), []).append(c)


def hits(pt, name_ok=None):
    return [c for c in GRID.get((int(pt[0] // 10), int(pt[1] // 10)), []) if in_obb(c, pt) and (name_ok is None or name_ok(c["Name"]))]


# r20: the Galleria Casino is a project of its own (NCWE Studio's 64 MiB), next to the palace's, moved by the same shift
CAS = (L.get("r20") or {}).get("casino") or {}
CAS_PATH = os.path.join(os.path.dirname(os.path.abspath(world_path)), CAS["file"]) if CAS.get("file") else None
cd = _load(CAS_PATH) if CAS_PATH and os.path.exists(CAS_PATH) else None
c_added, c_elements, c_collisions = ((cd["Changes"]["Added"], cd["Changes"]["Elements"], cd["Changes"]["Collisions"]) if cd
                                     else ({}, {}, {}))
# r45: what that release put into the projects, as generator/build45_world.py makes it (each thing's id comes from its name and place):
# the security consoles (the palace's own project), the adverts and the neon signs (the lights'), the models' carriers (the casino's)
import build45_world as _B45  # noqa: E402
_R45 = {n_: {"Added": {}, "Elements": {}} for n_ in ("main", "lights", "casino")}
_B45.consoles(_R45["main"])
_N45 = _B45.adverts({}, _R45["lights"])[1]
_B45.carriers(_R45["casino"])
CGRID = {}
for c in c_collisions.values():
    x, y, z, hx, hy, hz, a = box_parts(c)
    rr = math.hypot(hx, hy)
    for gx in range(int((x - rr) // 10), int((x + rr) // 10) + 1):
        for gy in range(int((y - rr) // 10), int((y + rr) // 10) + 1):
            CGRID.setdefault((gx, gy), []).append(c)


# r28: the Sky Port's collision joins the palace's grid (hits, floor15): the game loads both projects
for c in s_collisions.values():
    x, y, z, hx, hy, hz, a = box_parts(c)
    rr = math.hypot(hx, hy)
    for gx in range(int((x - rr) // 10), int((x + rr) // 10) + 1):
        for gy in range(int((y - rr) // 10), int((y + rr) // 10) + 1):
            GRID.setdefault((gx, gy), []).append(c)


def hits_c(pt, name_ok=None):
    """The casino project's collision boxes at pt."""
    return [c for c in CGRID.get((int(pt[0] // 10), int(pt[1] // 10)), []) if in_obb(c, pt) and (name_ok is None or name_ok(c["Name"]))]


def L_(m, u, v):
    """A mansion's frame (u along its middle's CCW tangent, v the radius) to the design frame."""
    t = math.radians(m)
    return (CX + v * math.cos(t) - u * math.sin(t), CY + v * math.sin(t) + u * math.cos(t))


# the staircase: 24 treads 0.252 m apart up to the landing at the upper floor
bad_st = []
for m_ in MS:
    tops = sorted(round(box_parts(o)[2] + box_parts(o)[5], 3) for n_, o in cby.get(m_["id"], []) if n_ == "stair collision")
    want = [round(PF1 + 0.252 * s, 3) for s in range(1, 25)]
    if len(tops) != 24 or any(abs(a_ - b_) > 0.01 for a_, b_ in zip(tops, want)):
        bad_st.append((m_["id"], tops[:2], tops[-1:] if tops else None))
ok("every staircase: 24 rises of 0.252 m from the ground floor to the upper floor's landing", not bad_st, bad_st[:2])
# walking: standing points on the floors (a floor box just under the feet), free at knee and chest height
_FLOORISH = ("floor collision", "upper floor collision", "stair collision", "stair landing collision", "lift deck floor collision",
             "pool deck collision")


def floor_under(pt):
    return bool(hits((pt[0], pt[1], pt[2] - 0.05), lambda n: n.endswith(_FLOORISH)))


def blocked(pt):
    return [c["Name"] for c in hits(pt) if not c["Name"].endswith(_FLOORISH)]


walk_bad, floor_bad = [], []
for m_ in MS:
    m = (m_["a0"] + m_["a1"]) / 2.0
    pts = [("door", 0.0, 229.6, PF1), ("foyer", 0.0, 233.0, PF1), ("great room", 0.0, 241.5, PF1), ("by the lounge", -5.0, 250.0, PF1),
           ("stair foot", 15.2, 250.6, PF1), ("kitchen aisle", 14.5, 254.5, PF1), ("upper hall", 0.0, 234.0, PF2),
           ("CW gallery", -12.5, 250.0, PF2), ("master suite", -4.5, 266.0, PF2), ("CW bedroom", -14.8, 261.5, PF2),
           ("CCW gallery", 13.0, 256.0, PF2)]
    for nm_, u, v, z in pts:
        x, y = L_(m, u, v)
        if not floor_under((x, y, z)):
            floor_bad.append((m_["id"], nm_))
        for dz in (0.6, 1.5):
            b_ = blocked((x, y, z + dz))
            if b_:
                walk_bad.append((m_["id"], nm_, dz, b_[:2]))
ok("every mansion: a floor under each walking spot (door, foyer, great room, stair foot, kitchen, upper hall, galleries, "
   "master suite, bedroom)", not floor_bad, floor_bad[:4])
ok("every mansion: nothing in the way at knee and chest height on those spots", not walk_bad, walk_bad[:4])
void_bad = []
for m_ in MS:
    m = (m_["a0"] + m_["a1"]) / 2.0
    for u in (-6.0, 0.0, 6.0):
        for v in (243.0, 250.0, 257.0):
            x, y = L_(m, u, v)
            if hits((x, y, PF2 - 0.1), lambda n: n.endswith(("upper floor collision", "stair landing collision"))):
                void_bad.append((m_["id"], u, v))
ok("the great room is open two floors high (no upper floor over it)", not void_bad, void_bad[:3])
# the promenade: a floor all round, nothing in the way, the lid over it
pr_floor, pr_block = [], []
th = -74.75
while th < 254.8:
    for r in (225.6, 227.0, 228.6):
        x, y = P(th, r)
        if not floor_under((x, y, PF1)) and not in_nce(x, y, PF1 + 1.0):
            pr_floor.append(round(th, 2))
    lane = []
    for r in (225.6, 227.0, 228.6):
        x, y = P(th, r)
        stops_ = [n for dz in (0.6, 1.5) for n in blocked((x, y, PF1 + dz))]
        if stops_ and not all(n.endswith(("bench collision", "planter collision (r16)", "palm collision (r16)", "trash can collision"))
                              for n in stops_):
            pr_block.append((round(th, 2), r, stops_[:1]))
        lane.append(not stops_)
    if not any(lane):
        pr_block.append((round(th, 2), "no clear lane", None))
    th += 0.5
ok("the promenade: a floor from the cinema's east end wall round to its west end wall (every 0.5 deg)", not pr_floor, pr_floor[:4])
ok("the promenade: nothing in the way but its benches, planters, palms and bins -- and a clear lane at every 0.5 deg", not pr_block, pr_block[:3])
# the cinema's end walls: a doorway at the cross-aisle (r 224..229.2, up to 4.5 m), closed above; since r17 a door hangs
# in it: its 2.9 m in the middle stay clear (the door opens there), panels beside it and over it up to the doorway's top
door_bad = []
for th_w, sgn in ((-75.0, 1.0), (-105.0, -1.0)):           # the wall stands 0..0.3 m on the promenade's side of the cinema's end
    for r in (225.4, 226.6, 227.8):
        x, y = P(th_w + sgn * math.degrees(0.15 / r), r)
        for dz in (0.5, 2.0):
            b_ = blocked((x, y, PF1 + dz))
            if b_:
                door_bad.append((th_w, r, dz, b_[:1]))
        if not blocked((x, y, PF1 + 5.0)) and not hits((x, y, PF1 + 5.0)):
            door_bad.append((th_w, r, "no lintel"))
    for r in (224.5, 228.7):                                 # beside the door: its panels (their collision on one side of the line)
        pts_ = [P(th_w + k_ * math.degrees(0.15 / r), r) for k_ in (-1, 1)]
        if not any(any(n_.startswith("door side panel") for n_ in blocked((x_, y_, PF1 + 1.0))) for x_, y_ in pts_):
            door_bad.append((th_w, r, "no panel beside the door"))
ok("the cinema's end walls: a doorway at the cross-aisle onto the promenade, the wall above it, a door in it (r17)", not door_bad,
   door_bad[:3])
# the bridges and the deck round the lift shafts
br_bad = []
# (r44: a moving walkway runs down the middle of each: the way is on either side of it; its belts have their own checks)
for nm_, pts in (("north bridge", [(-14997.5 + o_, y_, PF1) for o_ in (-2.6, 2.6) for y_ in range(-4989, -4777, 3)]),
                 ("east bridge", [(x_, -5000.0 + o_, PF1) for o_ in (-2.6, 2.6) for x_ in range(-14986, -14777, 3)]),
                 ("west bridge", [(x_, -5000.0 + o_, PF1) for o_ in (-2.6, 2.6) for x_ in range(-15222, -15013, 3)]),
                 ("deck", [(-15010.0, -5006.0, PF1), (-14989.5, -5006.0, PF1), (-15009.5, -5000.0, PF1), (-14990.0, -5000.0, PF1),
                           (-15005.0, -4993.0, PF1), (-14995.0, -4993.0, PF1), (-15004.0, -5003.0, PF1)]
                  + ([(-15010.0, -5003.0, PF1), (-15010.0, -5008.5, PF1)] if R28C else []))):     # r28c: west of the West Lift
    for pt in pts:
        if nm_ == "deck" and _in_west_shaft(pt[0], pt[1]):
            continue                    # r28c: the West Lift's shaft stands on the deck's strip south of the North Lift
        if not floor_under(pt):
            br_bad.append((nm_, pt[:2], "no floor"))
        b_ = blocked((pt[0], pt[1], PF1 + 1.0))
        if b_:
            br_bad.append((nm_, pt[:2], b_[:1]))
ok("north, east and west bridges and the deck round the shafts: floor all along, nothing in the way", not br_bad, br_bad[:3])
for nm_, pts in (("the promenade (floor to lid)", ring_samples(-75, 255, 224.2, 229.8, PF1 + 0.3, PF1 + 5.7)),
                 ("the lobby and the mansions (floor to ceiling)", ring_samples(-75, 255, 230.2, 269.8, PF1 + 0.3, PTOP - 0.3)),
                 ("the promenade's view (the rim's inner skin)", ring_samples(-75, 255, 196.0, 223.4, PF1 + 0.3, PF1 + 5.7)),
                 ("the north bridge", box_samples(-15001.3, -14993.7, -4989.8, -4776.4, PF1 + 0.3, PF1 + 4.3)),
                 ("the east bridge", [(x_, y_, z_) for x_ in range(-14986, -14777, 2) for y_ in (-5003.8, -5000.0, -4996.2)
                                      for z_ in (PF1 + 0.3, PF1 + 4.3)]),
                 ("the west bridge", [(x_, y_, z_) for x_ in range(-15223, -15012, 2) for y_ in (-5003.8, -5000.0, -4996.2)
                                      for z_ in (PF1 + 0.3, PF1 + 4.3)])):
    pts = list(pts)
    miss = [q for q in pts if not inside_cut(*q)]
    ok("station cut out of %s: %d samples" % (nm_, len(pts)), not miss, [tuple(round(c, 1) for c in q) for q in miss[:2]])
gl_ = [e for e in d["Changes"]["Elevators"].values() if e.get("Name") == "Grand Lift"]
ok("the Grand Lift's stop at the cinema level is called Palace Cinema - Penthouses (r18: the second, after Maintenance)",
   len(gl_) == 1 and gl_[0]["Floors"][1]["Name"] == "Palace Cinema - Penthouses" and gl_[0]["Floors"][0]["Name"] == "Maintenance (staff only)")
ok("sectors: PP, PL, CD, C9, CE, CW, the 35 mansions' PHnn and the five halls' NCH20..NCH24",
   all(s_ in SECT for s_ in ["PP", "PL", "CD", "C9", "CE", "CW"] + ["PH%02d" % k for k in range(1, 41) if k not in NCH_UNITS]
       + ["NCH%d" % k for k in range(20, 25)]) and not any("PH%02d" % k in SECT for k in NCH_UNITS))
ok("every mansion's door point lies in its own sector",
   all(in_sector(m_["id"], m_["door"][0], m_["door"][1], m_["door"][2] + 1.0) for m_ in MS))
SHAFTS = (("the Grand Lift", -15000.01, -14992.99, -5003.51, -4997.28), ("the North Lift", -15007.01, -14999.99, -5002.22, -4995.99))
_NEWN = ("PH", "promenade", "lobby", "lift deck", "East bridge", "West bridge", "Bridge to the Penthouses", "plate C", "plate PP",
         "plate PL", "cinema end wall")
_lift_clear = []
for nm_, x0_, x1_, y0_, y1_ in SHAFTS:
    for o in list(added.values()) + list(elements.values()):
        if o["Name"].startswith(_NEWN):
            x, y, z = design(o["Transform"]["Position"])
            if x0_ + 0.1 < x < x1_ - 0.1 and y0_ + 0.1 < y < y1_ - 0.1 and 3900.0 < z < 3940.0:
                _lift_clear.append((nm_, o["Name"]))
    for c in collisions.values():
        if c["Name"].startswith(_NEWN):
            x, y, z, hx, hy, hz, a = box_parts(c)
            ex, ey = abs(hx * math.cos(a)) + abs(hy * math.sin(a)), abs(hx * math.sin(a)) + abs(hy * math.cos(a))
            if x - ex < x1_ - 0.1 and x + ex > x0_ + 0.1 and y - ey < y1_ - 0.1 and y + ey > y0_ + 0.1 and z - hz < 3940.0 and z + hz > 3900.0:
                _lift_clear.append((nm_, c["Name"]))
ok("nothing of the penthouse level inside either lift shaft (meshes, lights, collision)", not _lift_clear, _lift_clear[:3])


# ------------------------------------------------------------------------------------------------ r15 (kit r15)
# Every glass ring is sealed where a bridge meets it (r14: the north bridge's opening in the Penthouse lobby was centred
# 2.5 m off the bridge -- a hole with no floor under it, glass across the bridge's other side); the cinema level's lift
# deck is a sealed rotunda; the Snow Realm, the Staff Residences, the dome's server room and monitoring office.
print("== r15: sealed glass where the bridges arrive")
R15 = L.get("r15") or {}
ok("the layout carries the r15 areas", all(k in R15 for k in ("rotunda", "snow", "residences", "server_room", "monitoring")),
   sorted(R15))


def floor15(pt):
    return bool(hits((pt[0], pt[1], pt[2] - 0.05), lambda n: "floor collision" in n or n.endswith(
        ("tread collision", "landing collision", "stair collision", "deck collision"))))


def blockers15(pt, name_ok=None):
    return [c["Name"] for c in hits(pt) if not ("floor collision" in c["Name"] or c["Name"].endswith(
        ("tread collision", "landing collision", "stair collision", "deck collision", "lid collision", "ceiling collision")))
        and (name_ok is None or name_ok(c["Name"]))]


def ring_sealed(r_glass, z, a0, a1, step, name):
    """Along a glass ring: hub-side of the glass there is either a bridge's floor (an opening) -- and then nothing
    stands in the way -- or the glass's collision. Nothing else: no hole, no glass across a bridge."""
    holes, across = [], []
    d_ = math.degrees(0.3 / r_glass)                     # 0.3 m along the ring

    def bridge(a):                                       # a bridge's floor just inside the glass line, running on inwards
        return floor15(P(a, r_glass - 0.45) + (z,)) and floor15(P(a, r_glass - 2.5) + (z,))

    th = a0
    not_door = lambda n_: not n_.startswith("door ")       # r17: each mouth's door and the glass beside it
    while th <= a1 + 1e-9:
        wall = blockers15(P(th, r_glass - 0.15) + (z + 1.0,), not_door) or blockers15(P(th, r_glass + 0.1) + (z + 1.0,), not_door)
        if wall and bridge(th) and bridge(th - d_) and bridge(th + d_):      # well inside a bridge, not at its edge
            across.append(round(th, 2))
        if not wall and not bridge(th):
            holes.append(round(th, 2))
        th += step
    ok("%s: no hole in the glass (every opening has a bridge's floor in it)" % name, not holes, holes[:6])
    ok("%s: no glass across a bridge (its door and the glass beside the door aside, r17)" % name, not across, across[:6])


ring_sealed(224.0, 3918.0, -74.9, 254.9, 0.05, "Penthouse promenade (r 224)")
ring_sealed(36.0, 4395.0, -180.0, 179.95, 0.05, "Staff promenade (r 36)")
pl_mouth = [m_ for m_ in [(88.3372, 90.3837)]]
_n_pts = [P(th, 223.55) + (3919.0,) for th in (88.4, 89.0, 89.6, 90.3)]
ok("PL: the north bridge's floor reaches the lobby's floor across the whole opening", all(floor15(q[:2] + (3918.0,)) for q in _n_pts))

print("== r15: the Penthouse Rotunda")
RT = R15.get("rotunda") or {}
x0_, x1_, y0_, y1_ = RT.get("deck", [0, 0, 0, 0])
ok("the deck's railings are gone", not any(o["Name"] == "lift deck railing" for o in added.values()))
ok("the vault stands on the deck", sum(1 for o in added.values() if o["Name"] == "rotunda vault") == 1)
_holes, _blocked_mouths = [], []
_mouth_spans = {"south": [(-15001.5, -14993.5)], "north": [(-15001.5, -14993.5)], "west": [(-5004.0, -4996.0)], "east": [(-5004.0, -4996.0)]}
for side, coord, a_lo, a_hi, along_x, out in (("south", y0_, x0_, x1_, True, -1), ("north", y1_, x0_, x1_, True, 1),
                                              ("west", x0_, y0_, y1_, False, -1), ("east", x1_, y0_, y1_, False, 1)):
    v = a_lo + 0.2
    while v < a_hi - 0.2:
        in_mouth = any(lo + 0.15 < v < hi - 0.15 for lo, hi in _mouth_spans[side])
        on_mouth_edge = any(abs(v - lo) <= 0.15 or abs(v - hi) <= 0.15 for lo, hi in _mouth_spans[side])
        pt = (v, coord + out * 0.15, 3919.0) if along_x else (coord + out * 0.15, v, 3919.0)
        wall = blockers15(pt, lambda n_: not n_.startswith("door ") or not in_mouth)     # r17: a door in each mouth
        if in_mouth and wall:
            _blocked_mouths.append((side, round(v, 2)))
        if not in_mouth and not on_mouth_edge and not wall:
            _holes.append((side, round(v, 2)))
        v += 0.25
ok("the rotunda's glass closes all four sides, floor to 6 m", not _holes, _holes[:4])
ok("the four bridge tubes open into it unobstructed (but for the door in each mouth, r17)", not _blocked_mouths, _blocked_mouths[:4])
_lid = [c for c in collisions.values() if c["Name"] == "rotunda lid collision"]
ok("an invisible lid over the deck at 6.2 m", len(_lid) >= 4 and all(abs(box_parts(c)[2] - box_parts(c)[5] - 3924.2) < 0.05 for c in _lid))
ok("the glass over each opening (4.5..6 m)", sum(1 for o in added.values() if o["Name"] == "rotunda glass"
                                                  and abs(design(o["Transform"]["Position"])[2] - 3922.5) < 0.05) >= 4)

print("== r15: the Snow Realm")
SNOW = R15.get("snow") or {}
FLv = 4042.02
cnt = lambda nm: sum(1 for o in added.values() if o["Name"] == nm)
ecnt = lambda nm: sum(1 for o in elements.values() if o["Name"] == nm)
for nm, n in (("snow realm snow", 18), ("snow realm mountains", 9), ("snow realm igloo", 6), ("snow realm pine", 40),
              ("snow realm snowman", 12), ("snow realm hot tub", 3), ("snow realm fire pit", 2), ("snow realm ice bar", 3),
              ("snow realm snowflake", 12), ("snow realm ice crystals", 8)):
    ok("Snow Realm: %d x %s" % (n, nm), cnt(nm) == n, cnt(nm))
for nm, n in (("snow realm snowfall", 17), ("snow realm fire", 2), ("snow realm hot tub steam", 3)):
    ok("Snow Realm: %d effects %s" % (n, nm), ecnt(nm) == n and all(e["Properties"]["Kind"] == 2 and e["Properties"]["Resource"].endswith(".effect")
                                                                   for e in elements.values() if e["Name"] == nm), ecnt(nm))
_tubs = [design(o["Transform"]["Position"]) for o in added.values() if o["Name"] == "snow realm hot tub"]
_tw = [design(o["Transform"]["Position"]) for o in added.values() if o["Name"] == "snow realm hot tub water"]
ok("every hot tub holds real water", len(_tw) == 3 and all(any(math.hypot(w[0] - t_[0], w[1] - t_[1]) < 0.1 for w in _tw) for t_ in _tubs))
_cuts15 = [q for q in ring_samples(-2.9, 50.9, 412.5, 436.5, FLv + 0.3, FLv + 21.5)]
_miss15 = [q for q in _cuts15 if not inside_cut(*q)]
ok("the station mesh cut out of the Snow Realm (%d samples)" % len(_cuts15), not _miss15, _miss15[:2])
for th_d, nm in ((-3.0, "Terrarium"), (51.0, "Arms Market")):
    door_pts = [P(th_d + s, r) + (FLv + h,) for s in (-0.3, 0.0, 0.3) for r in (421.0, 424.5, 428.0) for h in (0.5, 1.4, 6.0)]
    ok("Snow Realm: the doorway to the %s is open (8 x 7 m)" % nm, not any(blockers15(q) for q in door_pts),
       [q for q in door_pts if blockers15(q)][:2])
    ok("Snow Realm: floor through the doorway to the %s" % nm, all(floor15((q[0], q[1], FLv)) for q in door_pts))
    wall_pts = [P(th_d + s * math.degrees(0.1 / r), r) + (z_,) for r, z_ in ((414.0, FLv + 2.0), (417.0, FLv + 2.0), (431.0, FLv + 2.0),
                                                                          (435.0, FLv + 2.0), (424.5, FLv + 7.6)) for s in (-1, 1)]
    ok("Snow Realm: wall beside and over the doorway to the %s" % nm, all(blockers15(q) for q in wall_pts),
       [q for q in wall_pts if not blockers15(q)][:2])
# a walk from door to door: breadth-first over 0.1 deg x 0.5 m cells, a cell open when there is floor and nothing at
# knee or chest height
_A0, _A1, _R0, _R1 = -2.9, 50.9, 412.6, 432.0
_na, _nr = int(round((_A1 - _A0) / 0.1)) + 1, int(round((_R1 - _R0) / 0.5)) + 1
_open = {}
for i in range(_na):
    for j in range(_nr):
        q = P(_A0 + 0.1 * i, _R0 + 0.5 * j)
        _open[(i, j)] = floor15(q + (FLv,)) and not blockers15(q + (FLv + 0.5,)) and not blockers15(q + (FLv + 1.4,))
_start = (0, int(round((424.5 - _R0) / 0.5)))
_seen, _todo = {_start}, [_start]
while _todo:
    i, j = _todo.pop()
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nb = (i + di, j + dj)
        if nb in _open and _open[nb] and nb not in _seen:
            _seen.add(nb)
            _todo.append(nb)
_goal = (_na - 1, int(round((424.5 - _R0) / 0.5)))
ok("Snow Realm: a clear walk from the Terrarium's door to the Arms Market's", _open[_start] and _goal in _seen,
   "%d of %d open cells reached" % (len(_seen), sum(1 for v in _open.values() if v)))
_ig_bad = []
for f in SNOW.get("features", []):
    if f["kind"] == "igloo":
        q = P(f["th"], f["r"])
        cell = (int(round((f["th"] - _A0) / 0.1)), int(round((f["r"] - _R0) / 0.5)))
        near_ = [(cell[0] + di, cell[1] + dj) for di in range(-3, 4) for dj in range(-3, 4)]   # 0.3 deg x 1.5 m round it
        if not any(_open.get(c_) and c_ in _seen for c_ in near_):
            _ig_bad.append((f["th"], f["r"]))
ok("Snow Realm: every igloo can be walked into (round its low table, solid since r16)", not _ig_bad, _ig_bad)
_feat = SNOW.get("features", [])
_clash = []
for i, a in enumerate(_feat):
    for b in _feat[i + 1:]:
        pa, pb = P(a["th"], a["r"]), P(b["th"], b["r"])
        if math.hypot(pa[0] - pb[0], pa[1] - pb[1]) < a["rad"] + b["rad"] - 0.2:
            _clash.append((a["kind"], a["th"], b["kind"], b["th"]))
ok("Snow Realm: no two features stand in each other", not _clash, _clash[:3])
ok("Snow Realm: sector L10", in_sector("L10", *(P(24.0, 424.0) + (FLv + 1.0,))))
ids15 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator", "models", "ids.json")))
_cpaths = {"ncwe\\custom\\%s\\%s.mesh" % (v, v) for v in ids15["meshes"].values()}
_used = {o["Mesh"]["Path"] for o in added.values() if o.get("Mesh") and o["Mesh"]["Path"].startswith("ncwe\\custom\\")}
ok("every custom mesh placed is one of models/ids.json (%d kinds)" % len(_used), _used and _used <= _cpaths, sorted(_used - _cpaths)[:3])
_epaths = {"ncwe\\vfx\\%s\\%s.effect" % (v, v) for v in ids15["effects"].values()}
_eused = {e["Properties"]["Resource"] for e in elements.values() if e["Properties"].get("Kind") == 2}
ok("every effect placed is one of models/ids.json", _eused and _eused <= _epaths, sorted(_eused - _epaths)[:3])

print("== r15: the Staff Residences")
RS = R15.get("residences") or {}
SR_F1_, SR_F2_ = 4395.0, 4401.3
nl_ = [e for e in d["Changes"]["Elevators"].values() if e.get("Name") == "North Lift"]
ok("the North Lift stops at the Staff Residences (4395, staff only)", len(nl_) == 1 and any(
    abs(f["Height"] + nl_[0]["Position"]["Z"] - SX * 0 - (SR_F1_ + SZ)) < 0.01 and f["Name"].startswith("Staff Residences")
    for f in nl_[0]["Floors"]), [(f["Height"], f["Name"]) for f in (nl_[0]["Floors"] if nl_ else [])])
ok("the North Lift still starts at the Sky Deck", nl_ and nl_[0]["Floors"][nl_[0]["StartFloor"]]["Name"] == "Sky Port - Sky Deck")
br = RS.get("bridge", {})
_bpts = [((br["x"][0] + br["x"][1]) / 2.0, y, SR_F1_) for y in [br["y"][0] + 1.0 + 3.0 * k for k in range(10)] if y < br["y"][1] - 0.3] if br else []
ok("the bridge from the North Lift: floor all the way, nothing in the way", _bpts and all(floor15(q) and not blockers15(q[:2] + (SR_F1_ + 1.2,))
                                                                                       for q in _bpts), len(_bpts))
_homes = RS.get("homes", [])
ok("eight residences", len(_homes) == 8, len(_homes))
_walk_bad = []
for h in _homes:
    m = (h["a0"] + h["a1"]) / 2.0
    for nm_, u, v, z in (("door", 0.0, 41.6, SR_F1_), ("foyer", 0.0, 44.0, SR_F1_), ("great room", 0.0, 58.5, SR_F1_),
                         ("dining", -13.0, 60.0, SR_F1_), ("stair foot", 12.7, 62.3, SR_F1_), ("pool side", 10.5, 73.0, SR_F1_),
                         ("upper hall", 3.0, 47.0, SR_F2_), ("landing", 12.7, 52.7, SR_F2_), ("master suite", -3.5, 74.5, SR_F2_),
                         ("CW bedroom", -20.0, 76.0, SR_F2_), ("CCW bedroom", 21.0, 76.0, SR_F2_)):
        x, y = L_(m, u, v)
        if not floor15((x, y, z)) or blockers15((x, y, z + 0.6)) or blockers15((x, y, z + 1.5)):
            _walk_bad.append((h["id"], nm_, blockers15((x, y, z + 0.6))[:1]))
ok("every residence: floor and room to stand at its door, hall, great room, dining, stairs, pool, upper hall, suite, bedrooms",
   not _walk_bad, _walk_bad[:4])
_st_bad = []
for h in _homes:
    tops = sorted(round(box_parts(c)[2] + box_parts(c)[5], 3) for c in collisions.values() if c["Name"] == h["id"] + " stair collision")
    want = [round(SR_F1_ + 0.252 * s, 3) for s in range(1, 25)]
    if len(tops) != 24 or any(abs(a_ - b_) > 0.01 for a_, b_ in zip(tops, want)):
        _st_bad.append((h["id"], len(tops)))
ok("every residence's staircase: 24 rises of 0.252 m", not _st_bad, _st_bad[:2])
for key, n in (("master bed", 1), ("bedroom bed", 2), ("supercar", 1), ("fireplace", 1), ("grand piano", 1), ("dining table", 1),
               ("kitchen", 5), ("home bar", 3), ("billiard table", 1), ("study screen", 3), ("great room chandelier", 1)):
    bad = [h["id"] for h in _homes if sum(1 for o in list(added.values()) + list(elements.values())
                                          if o["Name"] in (h["id"] + " " + key, h["id"] + " " + key + " frame")) < n]
    ok("every residence: %s (%d)" % (key, n), not bad, bad[:3])
_sr_w = [o for o in patches if o["Name"].startswith("SR") and o["Name"].endswith("pool water")]
ok("every residence's pool holds real water (8 cells each)", len(_sr_w) == 64, len(_sr_w))
_guarded = [s for s in L["sectors"] if s["id"] in ["SR", "SL", "SP"] + ["SR%d" % k for k in range(1, 9)]]
ok("sectors SR, SL, SP, SR1..SR8, all guarded (residences)", len(_guarded) == 11 and all(s.get("guard") == "residences" for s in _guarded),
   [(s["id"], s.get("guard")) for s in _guarded][:4])
_order = [s["id"] for s in L["sectors"]]
ok("the bridge's sector comes before the North Lift's (first match wins)", _order.index("SR") < _order.index("C6"))
ok("a residence's door point is in its own sector", all(in_sector(h["id"], *(L_((h["a0"] + h["a1"]) / 2.0, 0.0, 44.0) + (SR_F1_ + 1.0,)))
                                                        for h in _homes))

ADMIN_Z_ = 4426.0 + RAISE29
print("== r15: sectors (first match wins)")


def first_sector(x, y, z):
    for s in L["sectors"]:
        if s["kind"] == "box":
            if min(s["x0"], s["x1"]) <= x <= max(s["x0"], s["x1"]) and min(s["y0"], s["y1"]) <= y <= max(s["y0"], s["y1"]) \
                    and s["z0"] <= z <= s["z1"]:
                return s["id"]
        elif s["kind"] == "cyl":
            if math.hypot(x - s["x"], y - s["y"]) <= s["r"] and s["z0"] <= z <= s["z1"]:
                return s["id"]
        elif s["kind"] == "obox":
            if in_obox(s, x, y) and s["z0"] <= z <= s["z1"]:
                return s["id"]
        else:
            th = math.degrees(math.atan2(y - CY, x - CX))
            r = math.hypot(x - CX, y - CY)
            if (s["a0"] <= th <= s["a1"] or s["a0"] <= th + 360.0 <= s["a1"]) and s["r0"] <= r <= s["r1"] and s["z0"] <= z <= s["z1"]:
                return s["id"]
    return None


_pts15 = L["points"]
_want = [("the Snow Realm's point", _pts15["snow_realm"], "L10"), ("the residences' lobby point", _pts15["staff_residences"], "SL"),
         ("the server room's point", _pts15["server_room"], "T2S"), ("the operations desk", _pts15["monitor_desk"], "T2M"),
         ("the Snow Realm's Ice Bar", P(22.5, 424.0) + (FLv + 1.0,), "L10"), ("the Snow Realm by the Arms Market", P(50.0, 424.5) + (FLv + 1.0,), "L10"),
         ("the residences' bridge", (-15002.5, -4980.0, SR_F1_ + 1.0), "SR"), ("the staff promenade", P(-90.0, 39.0) + (SR_F1_ + 1.0,), "SP"),
         ("the dome floor", P(0.0, 15.0) + (ADMIN_Z_ + 1.0,), "T2"), ("the North Lift's cabin at the residences", (-15003.82, -4999.5, SR_F1_ + 1.0), "C6")]
for h in _homes:
    _want.append(("%s's great room" % h["id"], L_((h["a0"] + h["a1"]) / 2.0, 0.0, 58.5) + (SR_F1_ + 1.0,), h["id"]))
    _want.append(("%s's master suite" % h["id"], L_((h["a0"] + h["a1"]) / 2.0, -3.5, 74.5) + (SR_F2_ + 1.0,), h["id"]))
_wrong = [(nm, tuple(round(v, 1) for v in pt_[:3]), first_sector(*pt_[:3]), want) for nm, pt_, want in _want if first_sector(*pt_[:3]) != want]
ok("every new area is its own sector where a player stands (%d points)" % len(_want), not _wrong, _wrong[:4])

print("== r15: the dome's server room and monitoring office")
SV = R15.get("server_room") or {}
ADMIN_Z_ = 4426.0 + RAISE29
ok("68 red server racks in four rows, each row with its collision", cnt("server rack") == 68 and sum(
    1 for c in collisions.values() if c["Name"] == "server rack collision") == 4, cnt("server rack"))
_tread = sorted(box_parts(c)[2] + box_parts(c)[5] for c in collisions.values() if c["Name"] == "server room stair tread collision")
ok("the staircase: 40 steps of 0.2 m from the dome floor to the platform",
   len(_tread) == 40 and all(abs(z_ - (ADMIN_Z_ + 0.2 * (k + 1) * (SV["z"] - ADMIN_Z_) / 8.0)) < 0.02 for k, z_ in enumerate(_tread)),
   (len(_tread), _tread[:2]))
if (R372.get("stairs") or {}).get("spiral"):
    # r37.2: the per-step glass panels gave way to the closed frame (models/m_stairs.py: helical stringers with glass and a
    # handrail on both sides); every step's railing collision stays
    ok("railings on both sides of every step (r37.2: the closed frame's glass and handrails; the 80 railing collisions stay)",
       sum(1 for c in collisions.values() if c["Name"] == "server room stair railing collision") >= 80 and
       cnt("server room stair frame (r37.2)") == 1 and cnt("server room stair railing") == 0,
       cnt("server room stair frame (r37.2)"))
else:
    ok("railings on both sides of every step", sum(1 for o in added.values() if o["Name"] == "server room stair railing") >= 80)
_dlo, _dhi, _dh = SV.get("door", [0, 0, 0])
_door = [P((_dlo + _dhi) / 2.0 + s, SV["r"]) + (SV["z"] + h,) for s in (-3.0, 0.0, 3.0) for h in (0.5, 1.5, 2.5)] if SV else []
ok("the server room's door is open onto the landing", _door and not any(blockers15(q) for q in _door), [q for q in _door if blockers15(q)][:2])
_ring = [P(th, SV["r"] + 0.1) + (SV["z"] + z_,) for th in range(-180, 180, 5) for z_ in (0.5, 1.5, 4.0) if not (_dlo - 1.0 <= th <= _dhi + 1.0)] if SV else []
ok("glass round the rest of the room", _ring and all(blockers15(q) for q in _ring), [q for q in _ring if not blockers15(q)][:3])
ok("the platform's floor under the whole room", all(floor15(P(th, r) + (SV["z"],)) for th in range(-180, 180, 15) for r in (1.0, 5.0, 9.8)))
ok("the landing joins the last step to the door", all(floor15(P(a, 11.8) + (SV["z"],)) for a in (SV["landing"][0] + 0.5, (_dlo + _dhi) / 2.0)))
_st = {s["id"]: s for s in L["sectors"]}
ok("sectors T2S (server room) and T2M (monitoring office) come before T2, guarded like the dome",
   all(k in _st and _st[k].get("guard") == "dome" for k in ("T2S", "T2M")) and _order.index("T2S") < _order.index("T2")
   and _order.index("T2M") < _order.index("T2"))
MO = R15.get("monitoring") or {}
_uniq = []
for s in L["sectors"]:
    if s["id"] not in _uniq:
        _uniq.append(s["id"])
_scr_want = [u_ for u_ in _uniq if u_ not in ("LX", "CN", "VP", "VH", "VS", "T3B", "SHB", "T3C", "SHC", "WL", "STU")
             + (("UX", "OB") if R30 else ())        # r37.3: the Sky Studio (STU) shares the Sky Deck's (T1)        # r30: UX gave its screen to the opera house (OH), the Opera bridge shares it
             and not (u_.startswith("NC") and u_[2:3] in ("S", "R", "E"))]   # r29: the NCART's stations and car are hidden: no screens   # r28c: WL shares C0's   # r28: docks 2 and 3 share T3's and SH's   # r20: the wall is full; LX gave its screen to W2C (r21: CN shares L4's; r22: the VIP rooms W2C's)
# r28b: six screens in the middle of the fourth row are the CCTV's (CCTV1..6): penthouses PH13..PH18 gave theirs
_cctv_scr = ["CCTV%d" % i_ for i_ in range(1, 7)] if (L.get("r28b") or {}).get("cctv") else []
if _cctv_scr:
    _scr_want = [u_ for u_ in _scr_want if u_ not in ("PH13", "PH14", "PH15", "PH16", "PH17", "PH18")]
ok("the video wall: one lit screen per sector (%d), but ring L's unbuilt stretch LX (r20: its screen is the Galleria "
   "Casino's), and %d CCTV screens (r28b)" % (len(_scr_want), len(_cctv_scr)),
   cnt("monitoring screen") == len(_scr_want) + len(_cctv_scr) == len(MO.get("screens", [])) and "W2C" in _scr_want,
   (cnt("monitoring screen"), len(_scr_want), len(_cctv_scr)))
ok("every screen carries its sector's id (or CCTV n)", sorted(x["id"] for x in MO.get("screens", [])) == sorted(_scr_want + _cctv_scr))
# r37.3: "add vanta os to the monitor screens on the desk and also in security desk" -- the desks' monitors gave way to
# VantaOS stations (open77_vantaos places its terminal, a 16:9 screen, on each desk: layout r373.vantaos)
_vs373 = ((L.get("r373") or {}).get("vantaos") or {}).get("stations") or []
ok("four operator desks, their monitors given way to VantaOS stations (r37.3)",
   cnt("monitoring desk") == 4 and cnt("monitoring desk screen") == 0
   and sorted(s_["id"] for s_ in _vs373 if s_["id"].startswith("palace_monitoring_")) ==
   ["palace_monitoring_%d" % i_ for i_ in range(2, 6)], (cnt("monitoring desk"), cnt("monitoring desk screen"), len(_vs373)))
ok("the operations desk is a layout point", "monitor_desk" in (L.get("points") or {}))
_rem = [o["Name"] for o in added.values() if o["Name"] in ("dome console", "dome lounge sofa")]
ok("the old console and west lounge made way", not _rem, _rem)


# ------------------------------------------------------------------------------------------------ r16 (kit r16)
# The owner's fix list: two TV poles out of a bar and a back office, the resort's STAFF ONLY sign on its wall, the
# shuttle's hull cut out of its cabin, glass and metal at every lift landing with the core shafts lined inside, no edge
# to fall off in front of any lift door, refreshment bars, trash cans, air conditioning, vents, the nightclub's effects,
# the staff area's clutter, the Galleria's art and collision on the furniture.
print("== r16: the fixes")
R16 = L.get("r16") or {}
ok("the layout carries the r16 records", all(k in R16 for k in ("tv_poles", "staff_sign", "shuttle_cut", "landings",
   "shaft_inside", "runners", "decor", "collide")), sorted(R16))
_near = lambda o, x, y, rad: (design(o["Transform"]["Position"])[0] - x) ** 2 + (design(o["Transform"]["Position"])[1] - y) ** 2 < rad * rad
for tv in R16.get("tv_poles", []):
    fx, fy = P(*tv["from"])
    tx, ty = P(*tv["to"])
    left = [o["Name"] for o in list(added.values()) + list(elements.values()) if o["Name"].startswith(tv["name"]) and _near(o, fx, fy, 1.2)]
    there = [o["Name"] for o in list(added.values()) + list(elements.values()) if o["Name"].startswith(tv["name"]) and _near(o, tx, ty, 1.6)]
    ok("%s: nothing left where it stood (%s)" % (tv["name"], tv["why"]), not left, left[:3])
    ok("%s: the whole pole at its new spot (stand, mount, frame, 3 screens)" % tv["name"], len(there) >= 6, len(there))
    ok("%s: its new spot is clear (no other furniture's collision within 1.2 m at knee height)" % tv["name"],
       not [n for n in blockers15((tx, ty, FU + 0.6 if tv["name"].startswith("U") else FL + 0.6)) if not n.startswith(tv["name"])])
SS = R16.get("staff_sign") or {}
_sx, _sy = P(SS.get("th", 0.0), SS.get("r", 0.0))
_letters = [o for o in added.values() if o["Name"].startswith("staff only sign ") and abs(design(o["Transform"]["Position"])[2] - SS.get("z", 0)) < 0.3]
ok("STAFF ONLY: nine letters on the staff gate's lintel, %.2f m up" % (SS.get("z", 0) - FU), len(_letters) == 9 and
   all(_near(o, _sx, _sy, 2.2) for o in _letters), len(_letters))
_old = [o for o in added.values() if o["Name"].startswith("staff only sign ") and abs(design(o["Transform"]["Position"])[2] - (FU + 6.5)) < 0.05]
ok("STAFF ONLY: none left in mid-air at 6.5 m", not _old, len(_old))
SC = R16.get("shuttle_cut") or {}
_hull = [o for o in added.values() if "int_shuttle_a" in o["Mesh"]["Path"]]
_rocket16 = [o for o in added.values() if o["Mesh"]["Path"].endswith("orbital_air_rocket_ext01_chassis.mesh")]
ok("the shuttle's hull (r25: replaced by the NCX ship, whose chassis carries the cut boxes over the cabin)",
   not _hull and len(_rocket16) == 1 and len((_rocket16[0].get("MeshEdit") or {}).get("Ops") or []) == 3 and
   all(op_["op"] == "cut" for op_ in _rocket16[0]["MeshEdit"]["Ops"]), (len(_hull), len(_rocket16)))
ok("the cut runs the cabin's length (31.8 m) and height", SC and abs((SC["box"]["x"][1] - SC["box"]["x"][0]) - 31.8) < 0.3 and
   SC["box"]["z"][1] - SC["box"]["z"][0] > 2.8, SC.get("box"))

print("== r16: glass and metal at the lift landings")
LD = R16.get("landings", []) + ([(L.get("r18") or {}).get("landing")] if (L.get("r18") or {}).get("landing") else [])   # r18: the maintenance stop
ok("%d landings dressed (Grand Lift 8, North Lift %d, the north spoke lifts 2, the spoke lift 2)" % (len(LD), 6 if R30 else 5),
   len(LD) == 17 + (1 if R30 else 0) and
   sorted(set(r_["lift"] for r_ in LD)) == ["Grand Lift", "North Lift", "North spoke lifts", "Spoke lift"], len(LD))
ok("every landing: glass panes beside its door, a post at every pane edge (r20: or, at a door's edge, the door's own jamb)",
   all(r_["panes"] >= 2 and r_["posts"] + r_.get("door_edge_posts", 0) >= r_["panes"] + len(r_["zones"]) for r_ in LD),
   [(r_["lift"], r_["z"], r_["panes"], r_["posts"], r_.get("door_edge_posts")) for r_ in LD
    if not (r_["panes"] >= 2 and r_["posts"] + r_.get("door_edge_posts", 0) >= r_["panes"] + len(r_["zones"]))][:3])
_glass16 = sum(1 for o in added.values() if o["Name"] in ("Grand Lift landing glass", "North Lift landing glass",
                                                          "North spoke lifts landing glass", "Spoke lift landing glass"))
ok("the glass panes are in the world (%d)" % _glass16, _glass16 == sum(r_["panes"] for r_ in LD), (_glass16, sum(r_["panes"] for r_ in LD)))
_solid = []
_wallmods = {}
for o in added.values():
    if o["Name"].endswith("shaft front") or o["Name"] == "north spoke lifts front":
        _wallmods.setdefault(o["Name"], []).append(o)
for r_ in LD:
    for ua, ub, pa, pb in r_["zones"]:
        n_ = 12
        for k in range(1, n_):
            x_ = pa[0] + (pb[0] - pa[0]) * k / n_
            y_ = pa[1] + (pb[1] - pa[1]) * k / n_
            for dz in (0.5, 1.5, 2.3):
                # the face's own collision: just behind the face line, inside the shaft
                if not any(blockers15((x_ + dx_, y_ + dy_, r_["z"] + dz)) for dx_, dy_ in ((0, 0.1), (0, -0.1), (0.1, 0), (-0.1, 0))):
                    _solid.append((r_["lift"], r_["z"], round(x_, 2), round(y_, 2), dz))
ok("the glass is solid: the face's collision across every glass zone, floor to door top", not _solid, _solid[:4])
SI = {k: dict(v) for k, v in (R16.get("shaft_inside") or {}).items()}
_r18lift = (L.get("r18") or {}).get("lift") or {}
if "Grand Lift" in SI:       # r18: the shaft's new stretch down to the maintenance level has its own inside skin and lines
    SI["Grand Lift"]["skin"] += _r18lift.get("inside_skin", 0)
    SI["Grand Lift"]["corner_lights"] += _r18lift.get("inside_corner_lights", 0)
for _nm29, _kinds29 in ((R29.get("dome") or {}).get("shaft_copies") or {}).items():   # r29: the shafts' 25 m more
    if _nm29 in SI:
        SI[_nm29]["skin"] += _kinds29.get("inside", 0)
        SI[_nm29]["corner_lights"] += _kinds29.get("inside corner light", 0)
for nm in ("Grand Lift", "North Lift"):
    n_mods = sum(1 for o in added.values() if o["Name"] in (nm + " shaft front", nm + " shaft side", nm + " shaft back")
                 and _is_ar_wall(o["Mesh"]["Path"]))
    ok("%s: every wall panel of its shaft has its inside twin (%d)" % (nm, n_mods), cnt(nm + " shaft inside") == n_mods == SI.get(nm, {}).get("skin"),
       (cnt(nm + " shaft inside"), n_mods))
    ok("%s: glowing lines up the shaft's four inside corners" % nm, cnt(nm + " shaft inside corner light") == SI.get(nm, {}).get("corner_lights", -1) >= 100)
# the walk-off check on the finished world: every landing door, its floor, no edge into a drop
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator"))
import walkable as _wk
_wboxes = _wk.boxes_of(collisions.values(), shift=(SX, SY, SZ))
_bad_floor = []
# every landing door (r28c: the West Lift's six with them); the others' doors are shut while one is audited (r28c: the
# West Lift's doors are 4.7 m from the Grand Lift's, and its shaft would be a drop behind an open door)
_doors16 = [(r_["lift"], r_["z"], tuple(f_["door"]), tuple(f_["normal"]), f_["door_half"]) for r_ in LD for f_ in r_.get("floor", [])]
if R28C:
    _doors16 += [(R28C["lift"]["name"], f_["z"], tuple(R28C["door"]), tuple(R28C["front"]), R28C["door_half"]) for f_ in R28C["floor"]]


def _shut_door(dr_):
    _lf, _zf, (dx_, dy_), (nx_, ny_), hf_ = dr_
    a_ = math.atan2(nx_, -ny_)                      # the face's direction (-ny, nx) as a turn about z
    return _wk.Box((dx_ - nx_ * 0.2, dy_ - ny_ * 0.2, _zf + 1.3), (0.0, 0.0, math.sin(a_ / 2.0), math.cos(a_ / 2.0)),
                   (hf_ + 0.15, 0.25, 1.3), "%s landing door (shut)" % _lf)


for dr_ in _doors16:
    _shut = [_shut_door(o_) for o_ in _doors16 if o_ is not dr_ and abs(o_[1] - dr_[1]) < 3.0 and
             math.hypot(o_[2][0] - dr_[2][0], o_[2][1] - dr_[2][1]) < 15.0]
    res_ = _wk.audit_landing(_wboxes + _shut, dr_[2], dr_[3], dr_[1], dr_[4])
    if res_["start"] != "floor" or res_["edges"]:
        _bad_floor.append((dr_[0], dr_[1], dr_[2], res_["start"], res_["edges"][:2]))
_n_doors = len(_doors16)
ok("in front of every lift door (%d): floor, and no edge into a drop within 9 m (a player's reach counted)" % _n_doors,
   _n_doors == 19 + (6 if R28C else 0) + (1 if R30 else 0) and not _bad_floor, _bad_floor[:3])   # r18: + the maintenance stop; r28c: + 6; r30: + the opera

print("== r16: decor")
DC = R16.get("decor") or {}
VD = DC.get("vendors", [])
ok("seven refreshment bars, every one placed (the Sky Port's first)", len(VD) == 7 and all(v["placed"] for v in VD) and VD[0]["id"] == "SP",
   [(v["id"], v["placed"]) for v in VD])
for v in VD:
    if not v.get("placed"):
        continue
    vx, vy = P(v["th"], v["r"])
    shelf = sum(1 for o in added.values() if o["Name"] == "%s refreshment bar shelves" % v["id"])
    stock = {k: sum(1 for o in added.values() if o["Name"] == "%s refreshment bar %s" % (v["id"], k)) for k in ("bottle", "snack", "can")}
    ok("%s (%s): four stocked shelf units -- %d bottles, %d snacks, %d cans" % (v["id"], v["sign"], stock["bottle"], stock["snack"], stock["can"]),
       shelf == 4 and stock["bottle"] >= 50 and stock["snack"] >= 40 and stock["can"] >= 60, (shelf, stock))
    ok("%s: its collision, its sign, inside a sector, on the floor all round" % v["id"],
       any(c["Name"] == "%s refreshment bar collision" % v["id"] for c in collisions.values()) and
       sum(1 for o in added.values() if o["Name"].startswith("%s refreshment bar sign " % v["id"])) >= 2 * len(v["sign"].replace(" ", "")) and
       first_sector(vx, vy, v["z"] + 1.0) is not None and
       all(floor15(P(v["th"], v["r"] + dr) + (v["z"],)) for dr in (-2.6, 2.6)), v["id"])
BN = DC.get("bins") or {}
_bins = [o for o in added.values() if o["Name"] == "trash can"]
ok("trash cans: %d, each with its collision" % len(_bins), len(_bins) == len(BN.get("all", [])) - 11 >= 200 and    # (r44: eleven stood in another one)
   sum(1 for c in collisions.values() if c["Name"] == "trash can collision") == len(_bins), (len(_bins), len(BN.get("all", []))))
_bad_bins = [tuple(round(v_, 1) for v_ in design(o["Transform"]["Position"])) for o in _bins
             if not floor15(design(o["Transform"]["Position"])) or first_sector(*design(o["Transform"]["Position"])) is None]
ok("every trash can stands on a floor inside a sector", not _bad_bins, _bad_bins[:3])
AC = DC.get("ac") or {}
_acs = [o for o in added.values() if o["Name"].endswith(" air conditioner")]
ok("air conditioning: %d wall units over the beds" % len(_acs), len(_acs) == AC.get("units") >= 500, (len(_acs), AC))


def _back_on_wall(o):
    x_, y_, z_ = design(o["Transform"]["Position"])
    a_ = math.radians(yaw_of(o))
    bx, by = x_ + math.cos(a_) * 0.08, y_ + math.sin(a_) * 0.08          # 8 cm behind its back (local +X)
    return bool(blockers15((bx, by, z_ + 0.3)))


_off = [o["Name"] for o in _acs if not _back_on_wall(o)]
ok("every unit hangs on a wall (a wall's collision right behind it)", not _off, (len(_off), _off[:3]))
VT = DC.get("vents") or {}
_vents = [o for o in added.values() if o["Name"].endswith(" vent") and o["Mesh"]["Path"].endswith("vent_grating_a_l100.mesh")]
ok("vents: %d Arasaka grilles, 3 m up the hall walls" % len(_vents), len(_vents) == VT.get("vents") >= 80 and
   all(any(abs(design(o["Transform"]["Position"])[2] - (f_ + 3.0)) < 0.02 for f_ in (FL, FU, 3918.0, 4116.0, 4250.0, 4416.0)) for o in _vents),
   len(_vents))
NC = DC.get("nightclub") or {}
_club = [e for e in elements.values() if e["Name"].startswith("club ") and e["Properties"]["Kind"] in (1, 6)]
_fx = [e for e in _club if e["Properties"]["Kind"] == 1]
ok("the nightclub: the Pyramid club's hologram dance floor (3) and spotlight beams (%d), the Horus club's lasers (2)" % (len(_fx) - 3),
   sum(1 for e in _fx if "hologram_dancefloor" in e["Properties"]["Resource"]) == 3 and
   sum(1 for e in _fx if "spotlight_beam" in e["Properties"]["Resource"]) >= 8 and
   sum(1 for e in _club if e["Properties"]["Kind"] == 6 and e["Properties"]["Resource"].endswith("q303_horus_club_lasers_fx.ent")) == 2 and
   all(e["Properties"].get("ResourceExtension") == ".particle" for e in _fx), (len(_fx), NC))
ok("...all of it in the nightclub (sector L4)", all(first_sector(*design(e["Transform"]["Position"])) == "L4" for e in _club),
   [first_sector(*design(e["Transform"]["Position"])) for e in _club][:4])
ok("...with light-beam cones and coloured spots from the ceiling", cnt("club light beam") == NC.get("beams") >= 6 and
   sum(1 for e in elements.values() if e["Name"] == "club spot" and e["Properties"]["LightType"] == 1) == NC.get("spots"))
SA = DC.get("staff_area") or {}
ok("the staff area: desk items, archive boxes, a coffee machine, a towel cart with towels, boxes of supplies",
   SA.get("desk_items", 0) >= 8 and SA.get("break_room", 0) >= 3 and SA.get("carts") == 1 and SA.get("towels", 0) >= 4 and
   SA.get("boxes", 0) >= 8, SA)
GA = DC.get("galleria") or {}
_gp = [o for o in added.values() if o["Name"] == "W2 Galleria painting"]
_gs = [o for o in added.values() if o["Name"] == "W2 Galleria sculpture"]
ok("the Galleria: %d paintings and %d sculptures, all inside it" % (len(_gp), len(_gs)), len(_gp) >= 12 and len(_gs) >= 8 and
   all(first_sector(*design(o["Transform"]["Position"])) == "W2" for o in _gp + _gs), (len(_gp), len(_gs)))
# r16f: r16e hung one behind two vending machines (entities, which its check did not look at), others under the ad
# billboards' bottom edge and against a neon sign. Meshes of known size (generator/models/asset_bounds.json, measured in
# NCWE Studio) as their boxes, turned and scaled as they stand: none may reach into a frame's space (its width + 0.8 m
# either side, 0.3 m behind the wall to 2 m out, 0.2 m under it to 0.3 m over it)
_hung = GA.get("hung", [])
_AB = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator", "models", "asset_bounds.json")))["assets"]
_wall_boxes = []
for o in added.values():
    if o["Name"] in ("galleria outer wall", "galleria floor", "galleria ceiling", "galleria walkway light") or \
            o["Name"].startswith("W2 Galleria painting") or not o.get("Mesh") or o["Mesh"]["Path"] not in _AB:
        continue
    q_ = design(o["Transform"]["Position"])
    if not (4115.0 <= q_[2] <= 4131.0) or not (283.0 <= math.hypot(q_[0] - CX, q_[1] - CY) <= 295.0):
        continue
    mn_, mx_ = _AB[o["Mesh"]["Path"]]
    sc_ = o["Transform"]["Scale"]
    a_ = math.radians(yaw_of(o))
    cs_ = [(q_[0] + lx * math.cos(a_) - ly * math.sin(a_), q_[1] + lx * math.sin(a_) + ly * math.cos(a_))
           for lx in (mn_[0] * sc_["X"], mx_[0] * sc_["X"]) for ly in (mn_[1] * sc_["Y"], mx_[1] * sc_["Y"])]
    _wall_boxes.append((cs_, q_[2] + min(mn_[2], mx_[2]) * sc_["Z"], q_[2] + max(mn_[2], mx_[2]) * sc_["Z"], o["Name"]))
_ents = [(design(e["Transform"]["Position"]), e["Name"]) for e in elements.values() if e["Properties"]["Kind"] == 6]
_w2_vents = []
for o in _vents:
    q_ = design(o["Transform"]["Position"])
    a_ = math.radians(yaw_of(o))
    _w2_vents.append(((q_[0] - 0.6 * math.cos(a_), q_[1] - 0.6 * math.sin(a_)), q_[2]))   # the grille's middle (pivot at one end)
_bad_hang = []
for i_, (x0_, y0_, w_, h_, zc_, n_) in enumerate(_hung):
    t_ = (-n_[1], n_[0])
    for q_, nm_ in _ents:       # (an entity's pivot can be behind the wall's face: the vending machines' are 0.5 m in)
        dx_, dy_ = q_[0] - x0_, q_[1] - y0_
        if abs(q_[2] - 4116.0) < 3.0 and abs(dx_ * t_[0] + dy_ * t_[1]) <= w_ / 2.0 + 1.0 and -1.5 <= dx_ * n_[0] + dy_ * n_[1] <= 2.0:
            _bad_hang.append(("entity", nm_, round(x0_, 1), round(y0_, 1)))
    for (vx_, vy_), vz_ in _w2_vents:
        dx_, dy_ = vx_ - x0_, vy_ - y0_
        if (abs(dx_ * n_[0] + dy_ * n_[1]) < 0.5 and abs(dx_ * t_[0] + dy_ * t_[1]) < w_ / 2.0 + 0.6 + 0.05 and
                vz_ < zc_ + h_ / 2.0 + 0.05 and vz_ + 0.45 > zc_ - h_ / 2.0 - 0.05):
            _bad_hang.append(("vent", round(x0_, 1), round(y0_, 1)))
    for x1_, y1_, w1_, _h1, _z1, _n1 in _hung[i_ + 1:]:
        if math.hypot(x1_ - x0_, y1_ - y0_) < (w_ + w1_) / 2.0 + 0.5:
            _bad_hang.append(("painting", round(x0_, 1), round(y0_, 1)))
    for cs_, zb_, zt_, nm_ in _wall_boxes:
        if zt_ < zc_ - h_ / 2.0 - 0.2 or zb_ > zc_ + h_ / 2.0 + 0.3:
            continue
        us_ = [(cx_ - x0_) * t_[0] + (cy_ - y0_) * t_[1] for cx_, cy_ in cs_]
        vs_ = [(cx_ - x0_) * n_[0] + (cy_ - y0_) * n_[1] for cx_, cy_ in cs_]
        if max(us_) >= -w_ / 2.0 - 0.8 and min(us_) <= w_ / 2.0 + 0.8 and max(vs_) >= -0.3 and min(vs_) <= 2.0:
            _bad_hang.append(("box", nm_, round(x0_, 1), round(y0_, 1)))
    # nothing solid in front of it (r16f hung one half behind the souvenir kiosk): over its width + 0.2 m, 0.25-1.4 m
    # out, from its bottom edge to its top
    _solid_ = None
    for k_ in range(int((w_ + 0.4) / 0.3) + 1):
        u_ = -w_ / 2.0 - 0.2 + k_ * 0.3
        for v_ in (0.25, 0.6, 1.0, 1.4):
            for z_ in (zc_ - h_ / 2.0, zc_, zc_ + h_ / 2.0 - 0.05):
                b_ = blockers15((x0_ + t_[0] * u_ + n_[0] * v_, y0_ + t_[1] * u_ + n_[1] * v_, z_))
                _solid_ = _solid_ or (b_[0] if b_ else None)
    if _solid_:
        _bad_hang.append(("solid", _solid_, round(x0_, 1), round(y0_, 1)))
_r16_gp = [o for o in _gp if any(math.hypot(design(o["Transform"]["Position"])[0] - h_[0], design(o["Transform"]["Position"])[1] - h_[1]) < 0.2
                                 for h_ in _hung)]
ok("...the %d on its outer wall: none behind a vending machine or other entity, a stand, a sign or a screen, over a vent "
   "or against another" % len(_hung),
   len(_hung) == GA.get("paintings") >= 10 and len(_r16_gp) == len(_hung) and not _bad_hang, (len(_hung), len(_r16_gp), _bad_hang[:3]))
# r16f: the refreshment bars' signs have a dark board between their two faces (r16e showed each face's letters mirrored
# through the other's)
_bad_board = []
for v in VD:
    b_ = [o for o in added.values() if o["Name"] == "%s refreshment bar sign board" % v["id"]]
    if len(b_) != 1:
        _bad_board.append((v["id"], "boards", len(b_)))
        continue
    q_ = design(b_[0]["Transform"]["Position"])
    sx_, sy_, sz_ = (b_[0]["Transform"]["Scale"][k_] for k_ in ("X", "Y", "Z"))
    bx_, by_ = P(v["th"], v["r"])
    text_w = (len(v["sign"]) - 1) * 0.24 * 1.1 + 0.2
    if (math.hypot(q_[0] - bx_, q_[1] - by_) > 0.01 or sx_ * 1.04 < text_w or not (0.05 <= sy_ * 2.004 <= 0.1) or
            q_[2] > v["z"] + 3.75 or q_[2] + sz_ * 4.001 < v["z"] + 3.75 + 0.265):
        _bad_board.append((v["id"], round(math.hypot(q_[0] - bx_, q_[1] - by_), 3), round(sx_ * 1.04, 2), round(sy_ * 2.004, 3)))
ok("every refreshment bar's sign has a dark board between its two faces, behind all of its letters", not _bad_board, _bad_board)
CO = R16.get("collide") or {}
_r16c = sum(1 for c in collisions.values() if c["Name"].endswith(" collision (r16)"))
_r20b = (R20.get("spa") or {}).get("r16 bench collisions replaced", 0)   # r20: the saunas' old benches went
_r28b = ((L.get("r28") or {}).get("gone") or {}).get("sky deck bench collision (r16)", 0)   # r28: the square deck's benches
ok("collision on the furniture players walked through: %d boxes (r20: %d sauna bench boxes replaced; r28: %d of the square "
   "deck's benches gone)" % (_r16c, _r20b, _r28b),
   _r16c == CO.get("added") - _r20b - _r28b >= 4000 and CO.get("no_bounds") == 0, (_r16c, CO.get("added"), _r20b, _r28b))
_beds = [o for o in added.values() if o["Mesh"]["Path"].endswith("neokitsch_double_bed_a.mesh")]
_soft = [o["Name"] for o in _beds if not hits(design(o["Transform"]["Position"])[:2] + (design(o["Transform"]["Position"])[2] + 0.3,))]
ok("every bed (%d) is solid" % len(_beds), not _soft, (len(_soft), _soft[:3]))
RN = R16.get("runners", [])
ok("red runners on the four bridges that had none", len(RN) == 4 and all(r_["tiles"] >= 5 for r_ in RN), [(r_["name"], r_["tiles"]) for r_ in RN])


# ------------------------------------------------------------------------------------------------ r17
print("== r17: a real door in every doorway")
R17 = L.get("r17") or {}
DR_ALL = R17.get("doors") or []
DR = [dd for dd in DR_ALL if dd.get("src") != "ncart"]          # r29b: the NCART booths' doors are checked with NCART
FT = R17.get("fittings") or {}
FR = FT.get("frame") or {}
_door_els = {oid: e for oid, e in list(elements.items()) + list(s_elements.items()) if e["Properties"].get("Kind") == 5}
ok("728 doors in the layout, 728 door elements in the world (r18: the maintenance level's 5; r20: the Galleria's end walls "
   "onto the casino, D706 and D707; r21: the club's end wall onto Cloud Nine, D708; r22: the VIP rooms', D709..D711; r25: "
   "the Sky Port's hatch, D712; r28: docks 2 and 3's gates and hatches, D713..D716, in the Sky Port's project; r36: the "
   "Medbay's twelve rooms, D719..D730)",
   len(DR) == 728 and len(_door_els) == 728 and len(DR_ALL) == 728 + len([dd for dd in DR_ALL if dd.get("src") == "ncart"]),
   (len(DR), len(_door_els), len(DR_ALL)))
_kinds17 = {}
for dd in DR:
    _kinds17[dd["kind"]] = _kinds17.get(dd["kind"], 0) + 1
ok("by kind: 500 hotel rooms, 4 back offices, 11 suites, 9 staff rooms (r18: 4 on the maintenance level), 2 server rooms, 43 homes (35 Penthouses, 8 Staff "
   "Residences), 86 bedrooms, 3 saunas, 2 cinema doors, 33 gates (14 between the ring's sections, the Sky Port's, r20: the "
   "casino's two, r21: Cloud Nine's, r25: the Sky Port's hatch, r28: docks 2 and 3's gates and hatches; r29b: the five NCART "
   "halls' lounge and office doors), 20 passages (7 bridge and spoke openings, 8 bridge mouths, r29b: the five NCART halls' "
   "front doors), 3 VIP doors (r22), 12 Medbay rooms (r36)",
   _kinds17 == {"hotel room": 500, "office": 4, "suite": 11, "staff room": 9, "server room": 2, "home": 43, "bedroom": 86,
                "sauna": 3, "cinema": 2, "gate": 33, "passage": 20, "vip": 3, "medbay": 12}, _kinds17)
_bad_el = []
for dd in DR:
    e = elements.get(dd["element"]) or s_elements.get(dd["element"])    # r28: docks 2 and 3's in the Sky Port's project
    if not e:
        _bad_el.append((dd["id"], "no element"))
        continue
    pr, dp = e["Properties"], e["Properties"].get("Door") or {}
    want = FT["narrow"] if dd["fitting"] == "narrow" else (FT["glass"] if dd["glass"] else FT["solid"])
    opening, lift = "SLIDING_HORIZONTALLY", 0.0
    if dd["fitting"] == "round":        # r25: the Cynosure round door, its origin the bore's centre over the floor
        want = (L.get("r25") or {}).get("round_doors", {}).get("template")
        opening = (L.get("r25") or {}).get("round_doors", {}).get("opening")
        lift = ((L.get("r25") or {}).get("round_doors", {}).get("dims") or {}).get("centre", 0.0)
    if dd["fitting"] == "airlock":      # r27: Cynosure's airlock door (q305_airlock_doors), its pivot 0.072 over the floor
        want = ((L.get("r27") or {}).get("airlock") or {}).get("template")
        opening = ((L.get("r27") or {}).get("airlock") or {}).get("opening")
        lift = ((L.get("r27") or {}).get("airlock") or {}).get("lift", 0.0)
    pos = design(e["Transform"]["Position"])
    dyaw = (yaw_of(e) - dd["yaw"] + 180.0) % 360.0 - 180.0
    if pr.get("Resource") != want or pr.get("ResourceExtension") != ".ent":
        _bad_el.append((dd["id"], "resource", pr.get("Resource")))
    elif (dp.get("DoorType"), dp.get("InitialState"), dp.get("Opening"), dp.get("ClosesAutomatically"), dp.get("Decorative")) != \
            ("INTERACTIVE", "CLOSED", opening, False, False):
        _bad_el.append((dd["id"], "door", dp))
    elif math.hypot(pos[0] - dd["x"], pos[1] - dd["y"]) > 0.01 or abs(pos[2] - lift - dd["z"]) > 0.01 or abs(dyaw) > 0.05:
        _bad_el.append((dd["id"], "place", pos, round(dyaw, 3)))
    elif e["Name"] != "door %s %s" % (dd["id"], dd["name"]):
        _bad_el.append((dd["id"], "name", e["Name"]))
ok("every door is the game's Door device: interactive, shut, sliding, without an auto-close of its own (the server closes "
   "it), the fitting its doorway needs, named, at its doorway and turned along it", not _bad_el, _bad_el[:3])
# the fit: the panel or the frame covers the opening; a storefront's panels and every transom close the rest
_bad_fit, _bad_clear, _bad_floor, _bad_side, _bad_top = [], [], [], [], []
for dd in DR:
    W, H, z0 = dd["w"], dd["h"], dd["z"]
    ux, uy = math.cos(math.radians(dd["yaw"])), math.sin(math.radians(dd["yaw"]))
    nx, ny = dd["nx"], dd["ny"]
    cx, cy = dd["cx"], dd["cy"]
    head = 2.606 if dd["fitting"] == "narrow" else (FT.get("glass_head", FR["head"]) if dd["glass"] else FR["head"])
    if dd["fitting"] == "narrow" and not (W <= 1.45 and 1.48 >= W + 0.1):
        _bad_fit.append((dd["id"], "narrow", W))
    if dd["fitting"] == "embedded" and not (1.45 < W <= FR["outer"] - 0.05):
        _bad_fit.append((dd["id"], "embedded", W))
    if dd["fitting"] == "storefront" and not W > 3.05:
        _bad_fit.append((dd["id"], "storefront", W))
    if abs(ux * nx + uy * ny) > 1e-3:
        _bad_fit.append((dd["id"], "normal", (nx, ny)))
    # the way through stays clear of static collision (the door itself opens there), and there is floor both sides
    half = min(W / 2.0 - 0.2, 1.2)
    for k_ in (-half, 0.0, half):
        for dz in (0.5, 1.4, min(2.0, H - 0.3)):
            b_ = blockers15((cx + ux * k_, cy + uy * k_, z0 + dz))
            if "W2C" in dd["sectors"]:
                b_ = b_ + [c_["Name"] for c_ in hits_c((cx + ux * k_, cy + uy * k_, z0 + dz)) if not c_["Name"].endswith(
                    ("floor collision", "ceiling collision"))]
            if b_:
                _bad_clear.append((dd["id"], dd["name"], round(k_, 2), dz, b_[:1]))
                break
    for sg in (-1, 1):
        if not hits((cx + nx * 0.6 * sg, cy + ny * 0.6 * sg, z0 - 0.05)) and not (("W2C" in dd["sectors"] or "CN" in dd["sectors"]) and hits_c(
                (cx + nx * 0.6 * sg, cy + ny * 0.6 * sg, z0 - 0.05), lambda n_: n_.endswith("floor collision"))):
            _bad_floor.append((dd["id"], dd["name"], sg))
    def _probe(px, py, pz, prefix):
        for off in (-0.15, 0.0, 0.15):
            if any(c_["Name"].startswith(prefix) for c_ in hits((px + nx * off, py + ny * off, pz))):
                return True
        return False
    if dd["fitting"] == "storefront":
        for sg in (-1, 1):
            k_ = sg * (W / 2.0 - 0.3)
            if not _probe(cx + ux * k_, cy + uy * k_, z0 + 1.0, "door side panel"):
                _bad_side.append((dd["id"], dd["name"], sg))
    if dd["fitting"] == "airlock":      # r27: the door's own header is the doorway's; its bulkhead's lintel over it
        if not _probe(cx, cy, z0 + H + 0.6, "%s %s airlock lintel" % (dd["id"], dd["name"])):
            _bad_top.append((dd["id"], dd["name"], H))
    elif H > head + 0.03 and not _probe(cx, cy, z0 + (head + H) / 2.0, "door transom"):
        _bad_top.append((dd["id"], dd["name"], H))
ok("every opening fits its fitting: the hotel's panel (1.48 m) wider than its 1.3 m doorway, a framed door's frame (3.1 m) "
   "at least as wide as the doorway it is set into, a storefront wider", not _bad_fit, _bad_fit[:3])
ok("the way through every door is clear (no collision at 0.5, 1.4 and 2 m across its width)", not _bad_clear, _bad_clear[:3])
ok("floor on both sides of every door (r20: the casino's side in its project; r21: so is Cloud Nine's)", not _bad_floor, _bad_floor[:3])
ok("every storefront: panels from the door's frame to the doorway's sides (collision)", not _bad_side, _bad_side[:3])
ok("every door lower than its doorway: a transom over it up to the doorway's top (collision)", not _bad_top, _bad_top[:3])
_close = []
for i, a_ in enumerate(DR):
    for b_ in DR[i + 1:]:
        if abs(a_["z"] - b_["z"]) < 2.0 and math.hypot(a_["cx"] - b_["cx"], a_["cy"] - b_["cy"]) < 1.5:
            _close.append((a_["id"], b_["id"]))
ok("no two doors in one doorway", not _close, _close[:3])
# the hotel's doors carry their room numbers, and each is in front of its room
HR = (L.get("hotel") or {}).get("rooms") or {}
_bad_rooms = []
for n_ in range(1, 501):
    ds = [dd for dd in DR if dd["name"] == "room %d" % n_]
    pt = HR.get(str(n_))
    if len(ds) != 1 or not pt or math.hypot(ds[0]["cx"] - pt[0], ds[0]["cy"] - pt[1]) > 1.6:
        _bad_rooms.append(n_)
ok("the Grand Hotel: every room 1..500 has its door, named by its number, at its doorway", not _bad_rooms, _bad_rooms[:5])
# staff doors: the guarded side's guard, and only those
_GUARD_OF = {s["id"]: s.get("guard") for s in L["sectors"]}
_ORDER = ("admin", "dome", "residences", "maintenance", "staff", "vip")
_bad_guard = []
for dd in DR:
    gs = []
    for sg in (-1, 1):
        sid = first_sector(dd["cx"] + dd["nx"] * 1.2 * sg, dd["cy"] + dd["ny"] * 1.2 * sg, dd["z"] + 1.0)
        if sid and _GUARD_OF.get(sid):
            gs.append(_GUARD_OF[sid])
    want = next((g for g in _ORDER if g in gs), None)
    if want != dd.get("guard"):
        _bad_guard.append((dd["id"], dd["name"], dd.get("guard"), want))
ok("staff doors (%d): exactly the doors into a guarded sector, with the stricter guard" % sum(1 for dd in DR if dd.get("guard")),
   not _bad_guard and sum(1 for dd in DR if dd.get("guard")) == 44, _bad_guard[:3])
ok("the server room's door is the dome staff's; the casino back office's and the staff area's the staff's; the Staff "
   "Residences' the residences'; the maintenance level's five the maintenance level's",
   all(dd.get("guard") == ("maintenance" if dd["name"].startswith("maintenance ") else "dome") for dd in DR if dd["kind"] == "server room") and
   all(dd.get("guard") == ("maintenance" if dd["name"].startswith("maintenance ") else "staff") for dd in DR if dd["kind"] in ("office", "staff room")) and
   sum(1 for dd in DR if dd.get("guard") == "maintenance") == 5 and
   all(dd.get("guard") == "residences" for dd in DR if dd["name"].startswith("SR")))
ok("the light curtains the Penthouses and the Staff Residences had in their doorways are gone",
   not any(o["Name"] in ("penthouse door curtain", "staff residence door curtain") for o in added.values()))

print("== r17: the Snow Realm's glass roof")
RF = R17.get("roof") or {}
_glass = [o for o in added.values() if o["Name"] == "snow realm glass roof"]
_beams = [o for o in added.values() if o["Name"] == "snow realm glass roof beam"]
ok("108 glass panels (36 segments x 3 rows) and 37 beams", len(_glass) == 108 and len(_beams) == 37, (len(_glass), len(_beams)))
_rows = RF.get("rows") or [412.0, 420.5, 428.5, 437.0]
_miss = []
for k_ in range(36):
    m_ = RF.get("a0", -3.0) + 1.5 * (k_ + 0.5)
    for i_ in range(3):
        pc = P(m_, (_rows[i_] + _rows[i_ + 1]) / 2.0)
        # a panel's pivot is at its corner: look for a panel whose centre (pivot + its rotated offset) is here, by its box
        if not any(math.hypot(design(o["Transform"]["Position"])[0] - pc[0], design(o["Transform"]["Position"])[1] - pc[1]) < 10.0
                   for o in _glass):
            _miss.append((round(m_, 2), i_))
ok("a panel over every 1.5 deg segment and row of the realm", not _miss, _miss[:4])
_zs = sorted(set(round(design(o["Transform"]["Position"])[2], 2) for o in _glass))
FLs = 4042.02
ok("the glass 21.7 m up (0.3 m under the realm's collision lid at 22 m): above the snowfall (20.5 m) and the snowflakes",
   abs(RF.get("z", 0) - (FLs + 21.7)) < 0.01 and all(FLs + 21.7 < z_ < FLs + 22.0 for z_ in _zs) and
   all(design(e["Transform"]["Position"])[2] < FLs + 21.0 for e in elements.values() if e["Name"] in ("snow realm snowfall",)) and
   all(design(o["Transform"]["Position"])[2] < FLs + 20.0 for o in added.values() if o["Name"] == "snow realm snowflake"), _zs[:3])
_lid = [c for c in collisions.values() if c["Name"] == "snow realm lid collision"]
ok("the realm's collision lid is still there over the glass", len(_lid) >= 30, len(_lid))

# ------------------------------------------------------------------------------------------------ r18
print("== r18: the maintenance level and the Grand Lift's eighth stop")
R18 = L.get("r18") or {}
ok("the layout carries the r18 level", all(k in R18 for k in ("rooms", "level", "lift", "cut", "doors", "sector", "landing", "props",
                                                              "threshold", "entrance", "signs")), sorted(R18))
_lvl = R18.get("level") or {}
MTZ, MTC = _lvl.get("z", 0.0), _lvl.get("ceiling", 0.0)
ok("the level: its floor 10 m under the Palace Cinema's stop (3908, world 14908), its ceiling 4.5 m up, under the lift "
   "column's floor (3912.75)", MTZ == 3908.0 and MTC == 3912.5, (MTZ, MTC))
# the elevator: one more floor at the bottom, the old ones where they were
_gl = gl_[0]
ok("the Grand Lift: 8 floors, the elevator standing at the maintenance stop (world z 14908), still starting at the Casino Ring",
   len(_gl["Floors"]) == 8 and abs(_gl["Position"]["Z"] - (3908.0 + SZ)) < 1e-6 and _gl["StartFloor"] == 2
   and _gl["Floors"][2]["Name"] == "Casino Ring" and [f["Height"] for f in _gl["Floors"]] == [0.0, 10.0, 147.0, 208.0, 284.0, 342.0, 508.0, 518.0 + RAISE29]
   and all(f.get("Door", True) for f in _gl["Floors"]), [(f["Height"], f["Name"]) for f in _gl["Floors"]])
ok("the layout's grand_lift: base z 3908, eight heights and names", L["grand_lift"]["base_z"] == 3908.0 and
   len(L["grand_lift"]["floors"]) == 8 and L["grand_lift"]["names"][0] == "Maintenance (staff only)", L["grand_lift"])
LF = R18.get("lift") or {}
ok("the lift's record: stops 3908..4426, the new pit at 3902.9 (5.1 m under the stop, as at every NCWE megabuilding lift)",
   (LF.get("stops") or [None])[0] == 3908.0 and len(LF.get("stops") or []) == 8 and LF.get("pit") == 3902.9, LF.get("stops"))
# the shaft down to the new pit
_glp = {k: [o for o in added.values() if o["Name"] == "Grand Lift shaft " + k] for k in ("front", "side", "back", "pit", "underside", "inside")}
_low = {k: sum(1 for o in v if design(o["Transform"]["Position"])[2] < 3912.85) for k, v in _glp.items()}
ok("the shaft's front, sides, back and inside skin reach down to the new pit; its pit floor and underside there, none at the old one",
   all(_low[k] > 0 for k in ("front", "side", "back", "inside")) and len(_glp["pit"]) >= 1 and len(_glp["underside"]) >= 1 and
   all(abs(design(o["Transform"]["Position"])[2] - 3902.9) < 0.05 for k in ("pit", "underside") for o in _glp[k]), _low)
_front_low = [o for o in _glp["front"] if design(o["Transform"]["Position"])[2] < 3912.85]
_door_mid = (GLX - 1.32, GLY - 3.51, MTZ + 1.25)
ok("its landing door is open in the front at the new stop, the wall or the landing glass beside it",
   not any(covers(o, _door_mid) for o in _front_low) and
   any(covers(o, (GLX - 1.32 + 3.0, GLY - 3.51, MTZ + 2.9)) for o in _glp["front"]), _door_mid)


def q_rotate(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    tx, ty, tz = 2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx)
    return (vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx))


def world_aabb(o, mn, mx):
    t = o["Transform"]
    q = t["Rotation"]
    qq = (0.0, 0.0, 0.0, 1.0) if q.get("IsIdentity") else (q["X"], q["Y"], q["Z"], q["W"])
    s_, p_ = t["Scale"], design(t["Position"])
    pts = [q_rotate(qq, (cx * s_["X"], cy * s_["Y"], cz * s_["Z"])) for cx in (mn[0], mx[0]) for cy in (mn[1], mx[1]) for cz in (mn[2], mx[2])]
    return (tuple(p_[i] + min(v[i] for v in pts) for i in range(3)), tuple(p_[i] + max(v[i] for v in pts) for i in range(3)))


CAB = LF.get("cab") or [0, 0, 0, 0]
ok("the cabin's footprint (x %.2f..%.2f, y %.2f..%.2f) inside the shaft" % tuple(CAB),
   -15000.01 < CAB[0] < CAB[1] < -14992.99 and -5003.51 < CAB[2] < CAB[3] < -4997.28, CAB)
_in_path = []
for i_ in range(13):
    for j_ in range(10):
        for k_ in range(22):
            q_ = (CAB[0] + 0.05 + (CAB[1] - CAB[0] - 0.1) * i_ / 12.0, CAB[2] + 0.05 + (CAB[3] - CAB[2] - 0.1) * j_ / 9.0, 3907.45 + 0.5 * k_)
            h_ = hits(q_)
            if h_:
                _in_path.append((h_[0]["Name"], tuple(round(c, 2) for c in q_)))
ok("no collision in the cabin's new path, from under the new stop up to the cinema's (2,860 points)", not _in_path, _in_path[:3])


def tile_quad(o):
    """A floor tile's four corners (x, y), turned and scaled as it lies."""
    t = o["Transform"]
    q = t["Rotation"]
    qq = (0.0, 0.0, 0.0, 1.0) if q.get("IsIdentity") else (q["X"], q["Y"], q["Z"], q["W"])
    s_, p_ = t["Scale"], design(t["Position"])
    return [(p_[0] + v[0], p_[1] + v[1]) for v in (q_rotate(qq, (cx * s_["X"], cy * s_["Y"], 0.0))
                                                   for cx, cy in ((-6.0, -6.0), (0.0, -6.0), (0.0, 0.0), (-6.0, 0.0)))]


def quad_hits_rect(quad, r):
    rect = [(r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3])]
    axes = [(1.0, 0.0), (0.0, 1.0)] + [(-(quad[(i + 1) % 4][1] - quad[i][1]), quad[(i + 1) % 4][0] - quad[i][0]) for i in range(4)]
    for nx_, ny_ in axes:
        pa_ = [x_ * nx_ + y_ * ny_ for x_, y_ in quad]
        pb_ = [x_ * nx_ + y_ * ny_ for x_, y_ in rect]
        if max(pa_) <= min(pb_) or max(pb_) <= min(pa_):
            return False
    return True


_tiles_in = [o["Name"] for o in added.values() if o["Name"] in ("lift plinth", "lift plinth underside", "lift column floor")
             and quad_hits_rect(tile_quad(o), CAB)]
ok("no tile of the lift column's floor or the plinth left over the cabin's path (%s out)" % (LF.get("removed")), not _tiles_in, _tiles_in[:3])
_deck_cover = [(-15012.5, -14986.5, -5009.78, -4989.5), (-15002.5, -14992.5, -5224.3, -5009.78), (-15002.5, -14992.5, -4989.5, -4775.8)]
_holes = []
_kept = [world_aabb(o, (-6.0, -6.0, -0.1), (0.0, 0.0, 0.003)) for o in added.values() if o["Name"] == "lift column floor"]
for i_ in range(-60, 61):
    for j_ in range(-60, 61):
        x_, y_ = GLX + i_ * 0.25 - 3.8, GLY + j_ * 0.25
        r_ = math.hypot(x_ - CX, y_ - CY)
        if r_ > 39.5 or any(a_ <= x_ <= b_ and c_ <= y_ <= d_ for a_, b_, c_, d_ in _deck_cover):
            continue
        if not any(b_[0][0] <= x_ <= b_[1][0] and b_[0][1] <= y_ <= b_[1][1] for b_ in _kept):
            _holes.append((round(x_, 2), round(y_, 2)))
ok("the lift column's floor still whole wherever it can be seen (outside the cinema deck and its bridges)", not _holes, _holes[:3])
# the station mesh: cut where the lobby crosses the stem's wall, and nowhere else around
CUT = (R18.get("cut") or {}).get("box") or [0] * 6
ok("one cut box: x %.2f..%.2f, y %.2f..%.2f, z %.2f..%.2f" % tuple(CUT), (R18.get("cut") or {}).get("ops") == 1 and
   CUT[4] < MTZ < MTC < CUT[5] and CUT[3] > -5003.6, CUT)
_lob = list(box_samples(-15004.4, -14990.6, -5014.9, -5003.6, MTZ + 0.05, MTC + 0.2, step=0.5))
_miss = [q_ for q_ in _lob if not inside_cut(*q_)]
ok("the lobby and the corridor's first metres lie inside the cut boxes (%d samples)" % len(_lob), not _miss, _miss[:3])
_outs = [(-15006.0, -5008.0, 3910.0), (-14988.8, -5006.0, 3910.0), (-14997.5, -5008.0, 3907.5), (-15003.0, -5016.0, 3907.0)]
ok("the stem's wall stays beyond the lobby's walls and under its floor", not any(inside_cut(*q_) for q_ in _outs),
   [q_ for q_ in _outs if inside_cut(*q_)])
# the rooms: floor, ceiling, walls round each with only the doorways open
RM = R18.get("rooms") or {}
_names18 = ["lobby", "corridor", "security office", "server room", "janitor closet", "restroom", "showers"]
ok("seven spaces: the lift lobby, the corridor, the security office, the server room, the janitor closet, the restroom, the showers",
   sorted(RM) == sorted(_names18), sorted(RM))
ok("every room under the lift column's floor (within r 40 of the axis)",
   all(math.hypot(x_ - CX, y_ - CY) <= 40.0 for b_ in RM.values() for x_ in b_[:2] for y_ in b_[2:]))
_nofl = []
for nm_, (x0_, x1_, y0_, y1_) in RM.items():
    for i_ in range(1, 6):
        for j_ in range(1, 6):
            q_ = (x0_ + (x1_ - x0_) * i_ / 6.0, y0_ + (y1_ - y0_) * j_ / 6.0, MTZ)
            if not floor15(q_):
                _nofl.append((nm_, round(q_[0], 2), round(q_[1], 2)))
ok("floor collision under every room (25 points each)", not _nofl, _nofl[:3])
TH = R18.get("threshold") or [0] * 4
ok("the threshold into the cabin: floor from the shaft's front to 5 cm short of the cabin", floor15(((TH[0] + TH[1]) / 2.0, (TH[2] + TH[3]) / 2.0, MTZ))
   and abs(TH[3] - (CAB[2] - 0.05)) < 1e-6, TH)
_tiles = {nm_: (cnt("maintenance %s floor" % nm_), cnt("maintenance %s ceiling" % nm_)) for nm_ in RM}
ok("floor tiles and a ceiling over every room", all(a_ >= 1 and b_ >= 1 for a_, b_ in _tiles.values()), _tiles)
_DOORS18 = [dd for dd in DR if dd["name"].startswith("maintenance ")]
_open_at = [(dd["cx"], dd["cy"], dd["w"]) for dd in _DOORS18]


# the lift's landing door: where its real door is (r20: build20's landing record -- r18 cut the opening round NCWE's
# DoorCenter, 1.34 m beside the megabuilding lift's door; r20 moved it onto the door)
_gl18 = next((r_ for r_ in (R20.get("lifts") or {}).get("landings", []) if r_["lift"] == "Grand Lift" and abs(r_["z"] - MTZ) < 0.5), None)
if _gl18:
    _a18 = math.radians(_gl18["yaw"])
    _lx18 = (_gl18["opening"][0] + _gl18["opening"][1]) / 2.0
    GL_DOOR18 = (_gl18["x"] + _lx18 * math.cos(_a18) - _gl18["face"] * math.sin(_a18),
                 _gl18["y"] + _lx18 * math.sin(_a18) + _gl18["face"] * math.cos(_a18),
                 (_gl18["opening"][1] - _gl18["opening"][0]) / 2.0)
else:
    GL_DOOR18 = (GLX - 1.32, -5003.51, 1.45)


_CLR373 = float(((L.get("r373") or {}).get("lifts") or {}).get("clear") or 0.0)   # r37.3: 10 cm clear each side of a door


def _opening(x_, y_):
    if abs(y_ - GL_DOOR18[1]) < 0.2 and abs(x_ - GL_DOOR18[0]) < GL_DOOR18[2] + _CLR373 + 0.01:   # the lift's landing door
        return True
    if abs(y_ - (-5012.0)) < 0.2 and -15000.0 + 0.05 < x_ < -14995.0 - 0.05:          # the corridor's mouth
        return True
    return any(math.hypot(x_ - cx_, y_ - cy_) < w_ / 2.0 - 0.1 for cx_, cy_, w_ in _open_at)


_gaps, _shut = [], []
for nm_, (x0_, x1_, y0_, y1_) in RM.items():
    sides = [((x0_, y0_), (x1_, y0_), (0.0, -1.0)), ((x0_, y1_), (x1_, y1_), (0.0, 1.0)),
             ((x0_, y0_), (x0_, y1_), (-1.0, 0.0)), ((x1_, y0_), (x1_, y1_), (1.0, 0.0))]
    for (ax_, ay_), (bx_, by_), (nx_, ny_) in sides:
        L_s = math.hypot(bx_ - ax_, by_ - ay_)
        n_s = int(L_s / 0.4)
        for k_ in range(1, n_s):
            t_ = k_ / float(n_s)
            x_, y_ = ax_ + (bx_ - ax_) * t_, ay_ + (by_ - ay_) * t_
            if min(t_ * L_s, (1 - t_) * L_s) < 0.2:
                continue
            q_ = (x_ + nx_ * 0.05, y_ + ny_ * 0.05, MTZ + 1.0)
            b_ = blockers15(q_)
            if _opening(x_, y_):
                if [n for n in b_ if "maintenance" in n or "shaft" in n]:
                    _shut.append((nm_, round(x_, 2), round(y_, 2), b_[:1]))
            elif not b_:
                _gaps.append((nm_, round(x_, 2), round(y_, 2)))
ok("walls round every room (a point every 0.4 m along each side, 1 m up): solid but for the doorways", not _gaps, _gaps[:4])
ok("...and the doorways, the corridor's mouth and the lift's door open", not _shut, _shut[:3])
# the doors
ok("five doors (D701..D705): the security office, the server room, the janitor closet, the restroom, the showers -- the "
   "framed sliding double door, locked for guests (guard maintenance), the level's sector either side",
   sorted(dd["name"] for dd in _DOORS18) == sorted("maintenance " + n_ for n_ in ("security office", "server room", "janitor closet",
                                                                                   "restroom", "showers"))
   and sorted(dd["id"] for dd in _DOORS18) == ["D701", "D702", "D703", "D704", "D705"] == sorted(R18.get("doors") or [])
   and all(dd["fitting"] == "embedded" and dd["guard"] == "maintenance" and dd["sectors"] == ["MT", "MT"] and dd["z"] == MTZ
           and abs(dd["w"] - 3.0) < 1e-6 and abs(dd["h"] - 2.45) < 1e-6 for dd in _DOORS18), [(dd["id"], dd["name"]) for dd in _DOORS18])
# the sector
_si = {s_["id"]: i_ for i_, s_ in enumerate(L["sectors"])}
MTS = SECT.get("MT") or {}
ok("sector MT 'Maintenance level', guard maintenance, before the Grand Lift's (C0, now from the new pit)",
   MTS.get("guard") == "maintenance" and MTS.get("name") == "Maintenance level" and _si.get("MT", 99) < _si.get("C0", -1)
   and SECT["C0"]["z0"] <= 3902.9, (MTS, SECT["C0"]["z0"]))
_wrong = [(nm_, first_sector((b_[0] + b_[1]) / 2.0, (b_[2] + b_[3]) / 2.0, MTZ + 0.1)) for nm_, b_ in RM.items()
          if first_sector((b_[0] + b_[1]) / 2.0, (b_[2] + b_[3]) / 2.0, MTZ + 0.1) != "MT"]
ok("every room's middle, a player standing there, is the level's sector", not _wrong, _wrong)
ok("in the lift's cabin at the maintenance stop a player is in the lift (C0): only stepping out counts",
   first_sector(GLX, GLY, MTZ + 0.1) == "C0" and first_sector(GLX - 1.32, -5002.6, MTZ + 0.1) == "C0"
   and first_sector(GLX - 1.32, -5004.0, MTZ + 0.1) == "MT")
_gd = (L.get("r17") or {}).get("doors") or []
# the props the owner asked for, each in its room
_where = {"security office": ("maintenance camera screen", "maintenance security desk", "maintenance security desk screen",
                              "maintenance security console", "maintenance weapon locker"),
          "server room": ("maintenance server rack", "maintenance server room control panel", "maintenance power panel",
                          "maintenance electrical cabinet"),
          "janitor closet": ("maintenance mop", "maintenance broom", "maintenance mop bucket", "maintenance bucket",
                             "maintenance steel bucket", "maintenance cleaning bottle", "maintenance supply shelf",
                             "maintenance utility sink", "maintenance brush", "maintenance dustpan"),
          "restroom": ("maintenance toilet", "maintenance urinal", "maintenance urinal divider", "maintenance washbasin",
                       "maintenance mirror", "maintenance toilet stall wall"),
          "showers": ("maintenance shower", "maintenance shower cabin", "maintenance locker", "maintenance locker room bench",
                      "maintenance towels")}
_need = {"maintenance camera screen": 12, "maintenance security desk": 1, "maintenance security desk screen": 0,       # r37.3: VantaOS there
         "maintenance security console": 3, "maintenance weapon locker": 3, "maintenance server rack": 12,
         "maintenance server room control panel": 1, "maintenance power panel": 1, "maintenance electrical cabinet": 2,
         "maintenance mop": 2, "maintenance broom": 2, "maintenance mop bucket": 1, "maintenance bucket": 3,
         "maintenance steel bucket": 4, "maintenance cleaning bottle": 16, "maintenance supply shelf": 2, "maintenance utility sink": 1,
         "maintenance brush": 1, "maintenance dustpan": 1, "maintenance toilet": 3, "maintenance urinal": 3,
         "maintenance urinal divider": 2, "maintenance washbasin": 2, "maintenance mirror": 4, "maintenance toilet stall wall": 3,
         "maintenance shower": 4, "maintenance shower cabin": 2, "maintenance locker": 4, "maintenance locker room bench": 1,
         "maintenance towels": 2}
_cnts = {k_: cnt(k_) for k_ in _need}
ok("security panels and screens, servers, mops, brooms, buckets, sinks, toilets, urinals, showers: every one asked for",
   all(_cnts[k_] == v_ for k_, v_ in _need.items()), {k_: (_cnts[k_], v_) for k_, v_ in _need.items() if _cnts[k_] != v_})
_CENTRE = {"maintenance toilet stall wall": (1.53, 0.05)}       # pivots off the mesh: check the mesh's middle
_out = []
for room_, names_ in _where.items():
    x0_, x1_, y0_, y1_ = RM[room_]
    for o in added.values():
        if o["Name"] in names_:
            q_ = design(o["Transform"]["Position"])
            if o["Name"] in _CENTRE:
                a_ = math.radians(yaw_of(o))
                lx_, ly_ = _CENTRE[o["Name"]]
                q_ = (q_[0] + lx_ * math.cos(a_) - ly_ * math.sin(a_), q_[1] + lx_ * math.sin(a_) + ly_ * math.cos(a_), q_[2])
            if not (x0_ - 0.06 <= q_[0] <= x1_ + 0.06 and y0_ - 0.06 <= q_[1] <= y1_ + 0.06 and MTZ - 0.01 <= q_[2] <= MTC):
                _out.append((o["Name"], tuple(round(c, 2) for c in q_)))
ok("...each inside its room", not _out, _out[:3])
_panels = [design(o["Transform"]["Position"]) for o in added.values() if o["Name"] in ("maintenance security panel", "maintenance fuse box")]
ok("security panels and fuse boxes on the walls of the security office, the corridor and the lobby (%d)" % len(_panels),
   len(_panels) >= 10 and all(any(abs(q_[0] - w_) < 0.35 for w_ in (-15012.0, -15000.0, -14995.0, -14990.5)) or
                              any(abs(q_[1] - w_) < 0.35 for w_ in (-5024.0,)) for q_ in _panels), _panels[:2])
_solid18 = [c["Name"] for c in collisions.values() if c["Name"].startswith("maintenance ") and c["Name"].endswith(" collision")]
ok("collision on the furniture: desk, consoles, racks, shelves, sinks, stalls, urinals, cabins, lockers, bench (%d boxes)" % len(_solid18),
   all(any(n_.startswith(k_) for n_ in _solid18) for k_ in ("maintenance security desk", "maintenance security consoles",
                                                           "maintenance server rack", "maintenance supply shelves", "maintenance utility sink",
                                                           "maintenance washbasins", "maintenance toilet stall wall", "maintenance urinals",
                                                           "maintenance shower cabin", "maintenance lockers", "maintenance locker room bench",
                                                           "maintenance power panel", "maintenance weapon lockers")))
_lettered = {}
for o in added.values():
    if o["Name"].startswith("maintenance sign "):
        _lettered[o["Name"][-1]] = _lettered.get(o["Name"][-1], 0) + 1
_texts = [s_["text"] for s_ in R18.get("signs") or []]
ok("signs: MAINTENANCE and STAFF ONLY over the corridor, GRAND LIFT on its other side, a name over every door, POWER over "
   "the power panel, SECURITY over the camera wall",
   sorted(_texts) == sorted(["MAINTENANCE", "STAFF ONLY", "GRAND LIFT", "SECURITY", "SERVER ROOM", "JANITOR", "RESTROOM", "SHOWERS",
                             "SECURITY", "POWER"]) and sum(_lettered.values()) == sum(len(t_.replace(" ", "")) for t_ in _texts), _texts)
_l18 = [e for e in elements.values() if e["Properties"].get("Kind") == 0 and (e["Name"] or "").startswith("maintenance ")]
ok("lights in every room (%d)" % len(_l18), len(_l18) >= 15 and all(any(nm_.split()[0] in (e["Name"] or "") for e in _l18)
                                                                    for nm_ in ("lobby", "corridor", "security", "server", "janitor",
                                                                                "restroom", "showers")))
LDm = R18.get("landing") or {}
ok("the new landing: glass beside the door, its floor walkable from the door, no edge into a drop",
   LDm.get("panes", 0) >= 2 and (LDm.get("floor") or [{}])[0].get("start") == "floor" and (LDm.get("floor") or [{}])[0].get("reachable", 0) > 2000
   and not LDm.get("open"), {k_: LDm.get(k_) for k_ in ("panes", "posts", "lights", "floor")})
ok("the monitoring office's wall shows the level (MT)", any(x_["id"] == "MT" for x_ in MO.get("screens", [])))

print("== r20: signs onto their walls")
SG = R20.get("signs") or {}


def _qr(q, v):
    x, y, z, w = q
    tx, ty, tz = 2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])
    return (v[0] + w * tx + (y * tz - z * ty), v[1] + w * ty + (z * tx - x * tz), v[2] + w * tz + (x * ty - y * tx))


def _rot(o):
    r = o["Transform"]["Rotation"]
    return (0.0, 0.0, 0.0, 1.0) if r.get("IsIdentity") else (r["X"], r["Y"], r["Z"], r["W"])


def gap20(o, ymin, zc):
    """How far behind a letter's back the nearest box face is (oriented boxes, 2 mm steps), and its name."""
    q = _rot(o)
    yw = _qr(q, (0.0, 1.0, 0.0))
    p0 = design(o["Transform"]["Position"])
    b = _qr(q, (0.0, ymin * o["Transform"]["Scale"]["Y"], zc * o["Transform"]["Scale"]["Z"]))
    org = (p0[0] + b[0], p0[1] + b[1], p0[2] + b[2])
    for k in range(1, 401):
        t = 0.002 * k
        pt = (org[0] - yw[0] * t, org[1] - yw[1] * t, org[2] - yw[2] * t)
        hh = [c["Name"] for c in hits(pt)]
        if hh:
            return t, hh[0]
    return None, None


_far = []
_on = 0
for o in added.values():
    nm = o["Name"]
    if not any(nm.startswith(g + " ") for g in SG):
        continue
    pth = o["Mesh"]["Path"]
    ymin, zc = (0.0, 0.12) if "konpeki_letters_" in pth else ((-0.001, 0.0) if "ampersand" in pth else (-0.003, 0.0))
    g_, w_ = gap20(o, ymin, zc)
    if g_ is None or g_ > 0.025:
        _far.append((nm, g_, w_))
    else:
        _on += 1
ok("every letter r20 moved stands on its wall (within 2.5 cm): %d letters in %d signs" % (_on, len(SG)), not _far and _on >= 200,
   _far[:4])
ok("the GALLERIA letters were half a metre off the Galleria's wall and are on it now",
   (SG.get("galleria sign") or {}).get("moved") == 8 and (SG.get("galleria sign") or {}).get("gap_before", [0])[0] > 0.4)
ok("the big signs on the rings' outer walls too (RESORT & SPA, FOOD HALL, CASINO, SKY BAR, the hotel, the terrarium...)",
   all(k in SG for k in ("resort sign", "food hall sign", "casino sign", "sky bar sign", "hotel sign", "terrarium sign", "spa sign")))
_rs = sorted(o["Name"][len("resort sign "):] for o in added.values() if o["Name"].startswith("resort sign "))
ok("the resort's sign reads RESORT & SPA (Night City's Orbitron ampersand)", _rs == sorted(list("RESORTSPA") + ["&"]) and any(
    o["Name"] == "resort sign &" and o["Mesh"]["Path"].endswith("city_deco_font_orbitron_mesh_ampersand.mesh") for o in added.values()), _rs)

print("== r20: the Resort & Spa")
SP = R20.get("spa") or {}
SAUNAS20 = [(-115.5, -114.0), (-108.75, -107.25), (-102.0, -100.5)]


def polar20(x, y):
    return math.degrees(math.atan2(y - CY, x - CX)), math.hypot(x - CX, y - CY)


def in_polar(o, a0, a1, r0, r1):
    x, y, _ = design(o["Transform"]["Position"])
    th, r = polar20(x, y)
    return a0 <= th <= a1 and r0 <= r <= r1


_cm = lambda key: ("ncwe\\custom\\" in key)
stoves = [o for o in added.values() if o["Name"] == "sauna stove"]
ok("each sauna has a stove heaped with stones (cp_sauna_stove), steam over it, a bucket, two two-tier benches, a duckboard floor",
   len(stoves) == 3 and all(any(in_polar(o, a0, a1, 430, 437) for o in stoves) for a0, a1 in SAUNAS20)
   and all(_cm(o["Mesh"]["Path"]) and "cp_sauna_stove" in o["Mesh"]["Path"] for o in stoves)
   and ecnt("sauna steam") == 3 and cnt("sauna bucket") == 3 and cnt("sauna bench") == 6 and cnt("sauna duckboard") >= 15,
   (len(stoves), ecnt("sauna steam"), cnt("sauna bucket"), cnt("sauna bench"), cnt("sauna duckboard")))
ok("no trash can left inside a sauna (r16's four stand beside the doors)", not [o for o in added.values() if o["Name"] == "trash can" and any(
    in_polar(o, a0, a1, 430.0, 437.0) for a0, a1 in SAUNAS20)] and len(SP.get("trash cans out of the saunas") or []) == 4)
CRR = SP.get("changing room") or {}
ok("the changing rooms: 4 showers (wall shower, rain shower, glass between), 18 lockers, 2 benches with towels, the sign",
   cnt("changing room shower") == 4 and cnt("changing room rain shower") == 4 and cnt("changing room locker") == 18
   and cnt("changing room bench") == 2 and cnt("changing room towels") == 4 and CRR.get("lockers") == 18
   and sum(1 for o in added.values() if o["Name"].startswith("changing room sign ")) == len("CHANGINGROOMS"))
_dm = (CRR.get("door", [0, 0])[0] + CRR.get("door", [0, 0])[1]) / 2.0
_block = [n_ for k in range(5) for z_ in (FU + 0.5, FU + 1.5, FU + 2.2) for n_ in [c["Name"] for c in hits(P(_dm, 429.0 + 0.5 * k) + (z_,))]]
ok("the changing rooms' doorway is open (nothing solid from the spa floor into the room)", not _block, _block[:3])
_mt = [o for o in added.values() if o["Name"] == "massage table"]
ok("massage: 6 tables (cp_massage_table) each with its collision, a side table with oils, a candle and towels, screens between",
   len(_mt) == 6 and all("cp_massage_table" in o["Mesh"]["Path"] for o in _mt)
   and sum(1 for c in collisions.values() if c["Name"] == "massage table collision") == 6
   and cnt("massage side table") == 6 and cnt("massage oil") == 24 and cnt("massage candle") == 6 and cnt("massage towels") == 6
   and cnt("massage screen") == 24, (len(_mt), cnt("massage oil"), cnt("massage screen")))
ok("more lockers by the spa's entrance: 5", cnt("spa locker") == 5 and SP.get("entrance lockers") == 5)
_lw = [o for o in added.values() if o["Name"] == "lap pool water"]
_iw = [o for o in added.values() if o["Name"] == "infinity pool water"]
ok("infinity pools: the lap pool's water reaches the glass (r 412..419.5), both pools' water at the brim",
   len(_lw) == 10 and len(_iw) == 24 and all(abs(design(o["Transform"]["Position"])[2] - (FU - 0.025)) < 0.003 for o in _lw + _iw)
   and all(abs(polar20(*design(o["Transform"]["Position"])[:2])[1] - 415.75) < 0.05 for o in _lw)
   and all(abs(o["Transform"]["Scale"]["Y"] - (7.5 + 0.2) / 10.0) < 0.001 for o in _lw))
ok("no tiled pool side on the glass side of either pool; the glass runs on down into the water",
   not [o for o in added.values() if (o["Name"] == "lap pool side" and in_polar(o, -113.9, -99.1, 411.0, 412.6)) or
        (o["Name"] == "infinity pool side" and in_polar(o, -82.4, -46.6, 411.0, 412.6))]     # (the ends' tiles stay)
   and cnt("lap pool glass edge") >= 10 and cnt("infinity pool glass edge") >= 24)
ok("but a swimmer still cannot pass under the glass: a side collision behind it the whole length",
   sum(1 for c in collisions.values() if c["Name"] == "lap pool glass side collision") == 10
   and sum(1 for c in collisions.values() if c["Name"] == "infinity pool side collision") == 48)

print("== r20: the hotel rooms")
HT = (R20.get("hotel") or {}).get("rooms") or {}
_ch = [o for o in added.values() if o["Name"] in ("room storage chest", "suite storage chest")]
ok("500 rooms and 11 suites: a storage chest each, with its collision and towels on it",
   HT == {"in": 250, "out": 250, "suites": 11} and len(_ch) == 511
   and sum(1 for c in collisions.values() if c["Name"] in ("room storage chest collision", "suite storage chest collision")) == 511
   and cnt("room towels") + cnt("suite towels") == 511, (HT, len(_ch)))
ok("a walk-in shower each: wall shower, rain shower, glass screens with collision",
   cnt("room shower") + cnt("suite shower") == 511 and cnt("room rain shower") + cnt("suite rain shower") == 511
   and cnt("room shower screen") + cnt("suite shower screen") >= 500 * 1.5 + 22
   and sum(1 for c in collisions.values() if c["Name"] in ("room shower screen collision", "suite shower screen collision")) == 750 + 22)
ok("decoration each: a standing lamp lighting its corner, a rug, wall art in a gold frame, a towel on a rail",
   cnt("room standing lamp") + cnt("suite standing lamp") == 511 and ecnt("room lamp light") + ecnt("suite lamp light") == 511
   and cnt("room rug") + cnt("suite rug") == 511 and cnt("room wall art") + cnt("suite wall art") == 511
   and cnt("room wall art frame") + cnt("suite wall art frame") == 511 and cnt("room towel") + cnt("suite towel") == 511)
_sect_hotel = ("HE", "HW", "U4")
_bad_ch = [tuple(round(v_, 1) for v_ in design(o["Transform"]["Position"])) for o in _ch
           if not any(in_sector(s_, *design(o["Transform"]["Position"])[:2], design(o["Transform"]["Position"])[2] + 0.3) for s_ in _sect_hotel)]
ok("every chest stands inside the hotel (HE, HW, U4)", not _bad_ch, _bad_ch[:3])
ok("the suites' rain showers that hung 7 m up are gone", not [o for o in added.values() if o["Name"] == "rain shower"
                                                           and in_polar(o, -150, -117, 423, 426)])

print("== r20: the mini holograms")
HG = R20.get("holograms") or []
_hent = [e for e in elements.values() if e["Name"] == "Crystal Palace hologram"]
ok("the station's own hologram on a projector at %d receptions and lobbies" % len(HG),
   len(HG) >= 10 and not any(h_.get("missing") for h_ in HG) and len(_hent) == len(HG)
   and all(e["Properties"]["Resource"].endswith("q203_hologram_crystal_palace.ent") for e in _hent)
   and cnt("Crystal Palace hologram projector") == len(HG) and ecnt("Crystal Palace hologram glow") == len(HG), [h_["where"] for h_ in HG])
_hbad = [h_["where"] for h_ in HG if not in_sector(h_["where"].split()[0], h_["x"], h_["y"], h_["z"] + 0.5)]
ok("each hologram stands in the area it is named for, on its floor", not _hbad and all(floor15((h_["x"], h_["y"], h_["z"])) for h_ in HG), _hbad)

print("== r20: the Medbay, the Palace Core, the crew quarters")
RL = R20.get("ring_l") or {}
_order = [s_["id"] for s_ in L["sectors"]]
ok("sectors MB, RC and CQ, before LX; CQ guarded 'crew'", all(k in _order for k in ("MB", "RC", "CQ"))
   and _order.index("CQ") < _order.index("LX") and SECT["CQ"].get("guard") == "crew" and not SECT["MB"].get("guard")
   and not SECT["RC"].get("guard"))
ok("the monitoring office shows the three new sectors (its wall full: 100 screens)",
   all(any(x_["id"] == k for x_ in MO.get("screens", [])) for k in ("MB", "RC", "CQ")) and len(MO.get("screens", [])) == 100)
_walk = []
for k in range(0, 117):
    th_ = 128.2 + 0.375 * k
    if th_ > 171.8:
        break
    # along the middle, round the reactor's barrier on the glass side, through the crew quarters' door (r 421..425)
    pt = P(th_, 415.0 if 150.0 <= th_ <= 162.0 else (424.5 if th_ < 170.5 else 423.0))
    for z_ in (FL + 0.5, FL + 1.5):
        bl = [c["Name"] for c in hits(pt + (z_,)) if "floor collision" not in c["Name"]]
        if bl:
            _walk.append((round(th_, 2), round(z_ - FL, 1), bl[0]))
    if not floor15(pt + (FL,)):
        _walk.append((round(th_, 2), "no floor"))
ok("a walk from the Food Hall through the Medbay and the Palace Core to the crew quarters' door: floor all the way, nothing in the way",
   not _walk, _walk[:4])
ok("the Medbay (r20's, as r36 left it: the open ward's ten beds, pumps, monitors and carts gone into its patient rooms): "
   "3 treatment beds and their carts; 5 pharmacy cabinets; its sign",
   cnt("medbay bed") == 0 and ecnt("medbay iv pump") == 0 and cnt("medbay cart") == 3 and cnt("medbay monitor") == 0
   and cnt("medbay treatment bed") == 3 and cnt("medbay pharmacy cabinet") == 5
   and sum(1 for o in added.values() if o["Name"].startswith("medbay sign ")) == 6)
_core = [o for o in added.values() if o["Name"].startswith("palace core ") and "q305_cynosure_core" in o["Mesh"]["Path"]]
CR = RL.get("core") or {}
ok("the Palace Core: the reactor (4 pieces of NCX's Cynosure core, x0.26) on the floor and under the 21.5 m ceiling",
   len(_core) == 4 and all(abs(o["Transform"]["Scale"]["X"] - 0.26) < 1e-6 for o in _core)
   and all(abs(design(o["Transform"]["Position"])[2] - (FL + 21.5 * 0.26 + 0.02)) < 0.01 for o in _core)
   and FL + 21.5 * 0.26 + 0.02 - 21.5 * 0.26 >= FL and FL + 21.5 * 0.26 + 0.02 + 58.348 * 0.26 <= FL + 21.5, len(_core))
ok("a glass barrier round it (16 pieces, collision), steam at its foot, its glow",
   cnt("palace core barrier") >= 16 and sum(1 for c in collisions.values() if c["Name"] == "palace core barrier collision") == 16
   and ecnt("palace core steam") == 6 and ecnt("palace core glow") == 9)
ok("working machinery: 4 generators and 4 wall fans (devices), 10 server racks, 2 control desks, 2 consoles, 4 screens",
   ecnt("palace core generator") == 4 and ecnt("palace core wall fan") == 4 and cnt("palace core server rack") == 10
   and cnt("palace core control desk") == 2 and cnt("palace core console") == 2 and cnt("palace core screen") == 4
   and all(e["Properties"]["Resource"].endswith("factory_fan_2.ent") for e in elements.values() if e["Name"] == "palace core wall fan"))
CQ_ = RL.get("crew") or {}
ok("the crew quarters: 20 cabins, two beds, a locker and a desk with a lamp each",
   CQ_.get("cabins") == 20 and cnt("cabin bed") == 40 and cnt("cabin locker") == 20 and cnt("cabin desk") == 20
   and cnt("cabin desk lamp") == 20 and ecnt("cabin light") == 20)

print("== r20: the glass doors (plain glass double doors: no skill check)")
_GLASS_OK = "base\\gameplay\\devices\\doors\\double_door\\glass_double_door.ent"
_GLASS_OLD = "double_door_glass_k.ent"
_gd = [dd for dd in DR if dd["glass"]]
_gel = [elements.get(dd["element"]) for dd in _gd]
ok("the glass doorways (%d) hang the plain glass double door (glass_double_door.ent), the one with no keypad and no Body "
   "check" % len(_gd), FT.get("glass") == _GLASS_OK and len(_gd) >= 20 and all(
       e_ and e_["Properties"].get("Resource") == _GLASS_OK for e_ in _gel), (FT.get("glass"), len(_gd)))
ok("no door anywhere is the Cynosure bunker's keypad door (double_door_glass_k) any more",
   not [e_["Name"] for e_ in elements.values() if (e_["Properties"].get("Resource") or "").endswith(_GLASS_OLD)])
_gout = [dd["id"] for dd in _gd if abs(math.hypot(dd["x"] - dd["cx"], dd["y"] - dd["cy"]) - FT.get("glass_out", -1)) > 0.005
         or abs((dd["x"] - dd["cx"]) * dd["nx"] + (dd["y"] - dd["cy"]) * dd["ny"] - FT.get("glass_out", -1)) > 0.005]
ok("each hangs %.2f m out of its wall line on the face side (its leaves slide in front of the panels beside them), its head "
   "%.2f m" % (FT.get("glass_out", 0), FT.get("glass_head", 0)),
   not _gout and FT.get("glass_out") == 0.10 and FT.get("glass_head") == 2.51, _gout[:3])

print("== r20: the lifts' landings fitted to their doors")
LF = R20.get("lifts") or {}
LND = LF.get("landings") or []
_PIL = ((-0.52, -1.001, 0.0), (0.52, 1.003, 4.001))


def _lift_local(rec, x, y):
    a = math.radians(rec["yaw"])
    dx, dy = x - rec["x"], y - rec["y"]
    return dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)


_SPEC37 = {}
try:
    _SPEC37 = {m_["key"]: m_ for m_ in json.load(open(os.path.join(os.path.dirname(os.path.abspath(layout_path)), "..", "generator",
                                                                    "models", "trim_spec.json")))["models"]}
except (OSError, ValueError, KeyError):
    pass
_IDS37 = {}
try:
    _IDS37 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(layout_path)), "..", "generator", "models", "ids.json")))
except (OSError, ValueError):
    pass
_F37 = (L.get("r37") or {}).get("frames") or {}


def _frame37_at(rec):
    """r37: the landing's frame record (None: none there; False: one whose model does not fit the door)."""
    dl_, dr_, dh_ = rec["door"]
    for f_ in _F37.get("lifts") or []:
        if f_["project"] != "main" or f_["lift"] != rec["lift"] or abs(f_["z"] - rec["z"]) > 0.011:
            continue
        lx_, ly_ = _lift_local(rec, f_["x"], f_["y"])
        if abs(lx_ - (dl_ + dr_) / 2.0) > 0.05:
            continue
        m_ = _SPEC37.get(f_["model"]) or {}
        return (abs(m_.get("door_half", -9) - (dr_ - dl_) / 2.0) < 0.006 and abs(m_.get("a", -9) - ((dr_ - dl_) / 2.0 + 0.08)) < 0.006
                and abs(m_.get("top", -9) - (dh_ + 0.08)) < 0.006)
    return None


_jambs = {}
for o in added.values():
    if o["Name"].endswith(" landing door jamb") or o["Name"].endswith(" landing door head"):
        _jambs.setdefault(o["Name"], []).append(o)
_bad_fit20 = []
for rec in LND:
    dl, dr, dh = rec["door"]
    found = {"left": None, "right": None, "head": None}
    for o in _jambs.get(rec["lift"] + " landing door jamb", []) + _jambs.get(rec["lift"] + " landing door head", []):
        x_, y_, z_ = design(o["Transform"]["Position"])
        if abs(z_ - rec["z"]) > dh + 1.0:
            continue
        lx, ly = _lift_local(rec, x_, y_)
        hw = 0.52 * o["Transform"]["Scale"]["X"]
        if not (rec["face"] - 0.2 <= ly <= rec["door_face"] + 0.2) or abs(lx - (dl + dr) / 2.0) > (dr - dl) / 2.0 + 1.0:
            continue
        x0, x1 = lx - hw, lx + hw
        if o["Name"].endswith("head"):
            found["head"] = (round(x0, 3), round(x1, 3), round(z_ - rec["z"], 3))
        elif x1 <= dl + 0.02:
            found["left"] = round(x1, 4)
        elif x0 >= dr - 0.02:
            found["right"] = round(x0, 4)
    fr37 = _frame37_at(rec)
    if fr37 is not None:                     # r37: the landing's frame model (its spec: the door's half width, +8 cm round)
        if fr37 is False:
            _bad_fit20.append((rec["lift"], rec["z"], "r37 frame does not fit", rec["door"]))
        continue
    if found["left"] is None or abs(found["left"] - (dl - 0.01)) > 0.004 or found["right"] is None or \
            abs(found["right"] - (dr + 0.01)) > 0.004 or found["head"] is None or abs(found["head"][2] - (dh + 0.005)) > 0.004:
        _bad_fit20.append((rec["lift"], rec["z"], found, rec["door"]))
ok("every landing (%d) of every lift: lined from the wall's face to the door's own face -- r20's jambs 1 cm off its door's "
   "edges and a head 5 mm over it, or since r37 one frame model round it (its opening the door's own, 8 cm larger all round): "
   "the shaft never shows beside or over a door" % len(LND),
   len(LND) >= 23 and not _bad_fit20, _bad_fit20[:2])
ok("each landing's opening is set round its door: no more than 8 cm wider on either side and over it (the jambs and head "
   "line that gap)", all(0.0 < rec["door"][0] - rec["opening"][0] <= 0.081 and 0.0 < rec["opening"][1] - rec["door"][1] <= 0.081 and
                         0.0 < rec["opening"][2] - rec["door"][2] <= 0.081 for rec in LND),
   [(r_["lift"], r_["door"], r_["opening"]) for r_ in LND if not (0.0 < r_["door"][0] - r_["opening"][0] <= 0.081)][:2])
_appr = []
for rec in LND:
    dl, dr, dh = rec["door"]
    for f_ in (0.3, 0.9, 1.5):
        for u_ in (0.15, 0.5, 0.85):
            lx, ly = dl + (dr - dl) * u_, rec["face"] - f_
            a = math.radians(rec["yaw"])
            x_ = rec["x"] + lx * math.cos(a) - ly * math.sin(a)
            y_ = rec["y"] + lx * math.sin(a) + ly * math.cos(a)
            for dz in (0.5, 1.4):
                b_ = blockers15((x_, y_, rec["z"] + dz))
                if b_:
                    _appr.append((rec["lift"], rec["z"], f_, b_[0]))
ok("nothing stands in the way of a landing door (1.5 m out, across its width, at knee and chest height)", not _appr, _appr[:3])

print("== r20: the ventilation")
VN = R20.get("vents") or {}
MN = (VN.get("mains") or {}).get("bays") or []
_d02 = "\\ventilation_shaft_02\\ventilation_shaft_02_"
_ducts = [o for o in added.values() if _d02 in o["Mesh"]["Path"]]
_halls = sorted({b_["hall"] for b_ in MN})
ok("supply mains in %d bays of %d halls' outer walls, %d duct pieces (ventilation_shaft_02: straights, tees, fan grilles)" % (
    len(MN), len(_halls), len(_ducts)), len(MN) >= 130 and len(_ducts) == sum(b_["pieces"] for b_ in MN) and
   all(h_ in _halls for h_ in ("casino", "club", "sky lounge", "arms market", "corridor", "deck", "garden")), _halls)
_byname = {}
for o in _ducts:
    _byname.setdefault(o["Name"], []).append(o)
_pils20 = {}
for o in added.values():
    if o["Name"].endswith(" pilaster") and o["Mesh"]["Path"].endswith("int_mlt_jp_arasaka_a_column_a_h400_l100_w200.mesh"):
        x_, y_, z_ = design(o["Transform"]["Position"])
        th_ = math.degrees(math.atan2(y_ - CY, x_ - CX))
        a_ = math.radians(yaw_of(o))
        t_ = (-math.sin(math.radians(th_)), math.cos(math.radians(th_)))
        sc_ = o["Transform"]["Scale"]
        half_t = abs(math.cos(a_) * t_[0] + math.sin(a_) * t_[1]) * 0.52 * sc_["X"] + \
            abs(-math.sin(a_) * t_[0] + math.cos(a_) * t_[1]) * 1.002 * sc_["Y"]
        _pils20.setdefault(o["Name"][:-len(" pilaster")], []).append((th_, (x_, y_, z_), half_t, z_ + 4.001 * sc_["Z"]))
_bad_line, _bad_ends, _bad_cross, _bad_top = [], [], [], []
for b_ in MN:
    pcs = []
    for nm in (b_["hall"] + " duct", b_["hall"] + " duct outlet"):
        for o in _byname.get(nm, []):
            x_, y_, z_ = design(o["Transform"]["Position"])
            th_, r_ = math.degrees(math.atan2(y_ - CY, x_ - CX)), math.hypot(x_ - CX, y_ - CY)
            if b_["ends"][0] - 0.01 <= th_ <= b_["ends"][1] + 0.01 and abs(z_ - b_["floor"]) < 30:
                pcs.append((th_, r_, z_))
    if len(pcs) != b_["pieces"] - len(b_.get("outlets", [])) or any(abs(r_ - b_["r"]) > 0.002 or abs(z_ - b_["z"]) > 0.001 for _, r_, z_ in pcs):
        _bad_line.append((b_["hall"], b_["th"], len(pcs), b_["pieces"]))
    # its ends inside the pilasters' meshes, 2..4 cm in from their sides (the duct passes into the pilaster, its flange
    # hidden), and its top under theirs
    for end_, pth_ in ((b_["ends"][0], b_["th"][0]), (b_["ends"][1], b_["th"][1])):
        pil = [o for o in _pils20.get(b_["hall"], []) if abs(o[0] - pth_) < 0.01]
        if len(pil) != 1:
            _bad_ends.append((b_["hall"], b_["th"], "pilaster", len(pil)))
            continue
        _pth, (px_, py_, pz_), half_t, top_ = pil[0]
        t_ = (-math.sin(math.radians(end_)), math.cos(math.radians(end_)))
        ex_, ey_ = P(end_, b_["r"])
        along = abs((ex_ - px_) * t_[0] + (ey_ - py_) * t_[1])
        if not (half_t - 0.045 <= along <= half_t - 0.015) or b_["z"] + 0.39 > top_ + 0.001:
            _bad_ends.append((b_["hall"], b_["th"], round(end_, 3), round(half_t - along, 3)))
    # nothing solid along it, and nothing on its outlets' line
    L_m = b_["length"]
    for k in range(1, int(L_m / 0.5)):
        th_ = b_["ends"][0] + math.degrees(k * 0.5 / b_["r"])
        for dr_, dz_ in ((0.0, 0.0), (-0.3, 0.3), (0.3, -0.3)):
            b2 = [n_ for n_ in blockers15(P(th_, b_["r"] + dr_) + (b_["z"] + dz_,)) if not n_.endswith("pilaster collision")]
            if b2:
                _bad_cross.append((b_["hall"], b_["th"], round(th_, 2), b2[0]))
                break
    # under its ceiling: 1 cm over its top is free, the ceiling's (or the roof's) underside no more than 4 cm over it
    thm = (b_["ends"][0] + b_["ends"][1]) / 2.0
    top = b_["z"] + 0.39
    if blockers15(P(thm, b_["r"]) + (top + 0.01,)) or abs(b_["top"] - top) > 0.002:
        _bad_top.append((b_["hall"], b_["th"], "over its top"))
ok("every duct piece on its bay's line (radius within 2 mm, height within 1 mm): straight, level, joined end to end",
   not _bad_line, _bad_line[:3])
ok("every duct's two ends pass 2-4 cm into its pilasters (flanges hidden), under their tops", not _bad_ends, _bad_ends[:3])
ok("nothing solid crosses a duct (its axis and its section every half metre)", not _bad_cross, _bad_cross[:3])
ok("every duct's top just under its ceiling or roof (nothing in the 1 cm over it)", not _bad_top, _bad_top[:3])
_lv = {}
for b_ in MN:
    _lv.setdefault((b_["hall"], b_["floor"]), set()).add(b_["z"])
ok("each hall's mains at one height all the way along (%s)" % ", ".join("%s %.1f m" % (h_, list(z_)[0] - f_) for (h_, f_), z_ in sorted(_lv.items())),
   all(len(z_) == 1 for z_ in _lv.values()), {k_: sorted(v_) for k_, v_ in _lv.items() if len(v_) > 1})
_fans = [o for o in added.values() if o["Name"].endswith(" duct grille") and o["Mesh"]["Path"].endswith("ventilation_shaft_02_i.mesh")]
ok("an outlet with a fan grille in every bay (two in a double bay), facing into the hall",
   len(_fans) == sum(len(b_.get("outlets", [])) for b_ in MN) >= len(MN))
GRL = VN.get("grilles") or {}
_sup = [o for o in added.values() if o["Name"].endswith(" supply grille")]
_ret = [o for o in added.values() if o["Name"].endswith(" return grille")]
ok("wall grilles: %d more supply grilles 3 m up and %d return grilles 22 cm off the floor on the halls' walls" % (len(_sup), len(_ret)),
   len(_sup) == GRL.get("high") >= 150 and len(_ret) == GRL.get("low") >= 200 and
   all(any(abs(design(o["Transform"]["Position"])[2] - (f_ + 3.0)) < 0.02 for f_ in (FL, FU, 3918.0, 4116.0, 4250.0, 4416.0)) for o in _sup) and
   all(any(abs(design(o["Transform"]["Position"])[2] - (f_ + 0.22)) < 0.02 for f_ in (FL, FU, 3918.0, 4116.0, 4250.0, 4416.0)) for o in _ret),
   (len(_sup), len(_ret), GRL))


def _on_wall20(o):
    x_, y_, z_ = design(o["Transform"]["Position"])
    a_ = math.radians(yaw_of(o))
    sx_ = o["Transform"]["Scale"]["X"]
    cx_, cy_ = x_ - math.cos(a_) * sx_ / 2.0, y_ - math.sin(a_) * sx_ / 2.0       # its middle (its pivot is its end)
    nx_, ny_ = -math.sin(a_), math.cos(a_)                                         # its face (local +Y)
    zc_ = z_ + o["Transform"]["Scale"]["Z"] / 2.0
    return (bool(blockers15((cx_ - nx_ * 0.08, cy_ - ny_ * 0.08, zc_))) and
            not blockers15((cx_ + nx_ * 0.12, cy_ + ny_ * 0.12, zc_)))


_offw = [o["Name"] for o in _sup + _ret if not _on_wall20(o)]
ok("every new grille on its wall's face (the wall right behind it, nothing solid 12 cm in front)", not _offw, (len(_offw), _offw[:3]))
DF = VN.get("diffusers") or {}
_dif = [o for o in added.values() if o["Name"].endswith(" diffuser")]
_hr = [o for o in _dif if o["Name"] == "hotel room diffuser"]
ok("ceiling diffusers: %d (square in the rooms, slot diffusers in the halls)" % len(_dif),
   len(_dif) == DF.get("placed") >= 1500 and sum(1 for o in _dif if o["Name"].endswith(" slot diffuser")) >= 300, (len(_dif), DF.get("placed")))
_HW = (L.get("hotel") or {}).get("wings") or []
_bad_rooms20 = []
for wg in _HW:
    for k in range(wg["pairs"]):
        ta, tb = wg["lobby"] + wg["dir"] * wg["pitch"] * k, wg["lobby"] + wg["dir"] * wg["pitch"] * (k + 1)
        s0, s1 = min(ta, tb), max(ta, tb)
        for r0_, r1_ in ((412.0, 421.0), (425.0, 437.0)):
            n_ = 0
            for o in _hr:
                x_, y_, _z = design(o["Transform"]["Position"])
                d_ = (math.degrees(math.atan2(y_ - CY, x_ - CX)) - s0) % 360.0      # from the room's CW wall, wrap-safe
                if d_ <= s1 - s0 and r0_ <= math.hypot(x_ - CX, y_ - CY) <= r1_:
                    n_ += 1
            if n_ != 1:
                _bad_rooms20.append((wg["id"], k, r0_, n_))
ok("one in every Grand Hotel room (all 500), under its ceiling", len(_hr) == 500 and not _bad_rooms20, _bad_rooms20[:3])
_CEIL20 = {"base\\environment\\architecture\\westbrook\\north_oaks\\wbr_noa_villa_a_ceiling_l600_aa.mesh": ((-6, -6, 0), (0, 0, 0.1)),
           "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_floor_a_l600.mesh": ((-6, -6, -0.1), (0, 0, 0.003)),
           "base\\environment\\architecture\\common\\int\\int_mlt_orbital_station_a\\int_mlt_orbital_station_a_ceiling_light_l600_w600.mesh": ((0, -6, -0.061), (6.17, 0, 0.26))}
_cgrid = {}
for o in added.values():
    bd = _CEIL20.get(o["Mesh"]["Path"])
    if bd is None or not o["Name"].endswith("ceiling"):
        continue
    q = _rot(o)
    s_ = o["Transform"]["Scale"]
    pts = [_qr(q, (cx_ * s_["X"], cy_ * s_["Y"], cz_ * s_["Z"])) for cx_ in (bd[0][0], bd[1][0]) for cy_ in (bd[0][1], bd[1][1]) for cz_ in (bd[0][2], bd[1][2])]
    p0 = design(o["Transform"]["Position"])
    lo = [p0[i] + min(v[i] for v in pts) for i in range(3)]
    hi = [p0[i] + max(v[i] for v in pts) for i in range(3)]
    for gx in range(int(lo[0] // 10), int(hi[0] // 10) + 1):
        for gy in range(int(lo[1] // 10), int(hi[1] // 10) + 1):
            _cgrid.setdefault((gx, gy), []).append((lo, hi))
_float = []
for o in _dif:
    x_, y_, z_ = design(o["Transform"]["Position"])
    a_ = math.radians(yaw_of(o))
    w_ = 2.0 if o["Name"].endswith("slot diffuser") else 1.0
    cx_ = x_ - math.cos(a_) * w_ / 2.0 + math.sin(a_) * 0.5          # its middle (its pivot is a corner)
    cy_ = y_ - math.sin(a_) * w_ / 2.0 - math.cos(a_) * 0.5
    top = z_ + (0.08 if w_ == 2.0 else -0.004)                        # the slot diffuser stands on its pivot, the square hangs under it
    under = [lo for lo, hi in _cgrid.get((int(cx_ // 10), int(cy_ // 10)), []) if lo[0] <= cx_ <= hi[0] and lo[1] <= cy_ <= hi[1] and abs(lo[2] - top) < 0.012]
    if not under:
        _float.append((o["Name"], round(cx_, 1), round(cy_, 1), round(top, 2)))
ok("every diffuser flush under a ceiling tile (its top within 1.2 cm of the tile's underside, its middle under the tile)",
   not _float, (len(_float), _float[:3]))

print("== r20: the Galleria Casino (its own project)")
ok("the casino's project is there (%s): %d meshes, %d elements, %d collision boxes" % (
    CAS.get("file"), len(c_added), len(c_elements), len(c_collisions)),
   # (r37.3 records the project's counts as it leaves the generator: r37's frames in them)
   # (r45: and a carrier for each model that only a script or an entity uses)
   cd is not None and len(c_added) - len(_R45["casino"]["Added"]) == (CAS.get("objects") or {}).get("meshes", 0) + (0 if (L.get("r373") or {}).get("counts") else sum(
       1 - f_["removed"] for f_ in ((L.get("r37") or {}).get("frames") or {}).get("lifts") or [] if f_["project"] == "casino")) >= 8000 and
   len(c_collisions) == (CAS.get("objects") or {}).get("collisions") >= 1000, CAS.get("objects"))
_csize = os.path.getsize(CAS_PATH) if CAS_PATH and os.path.exists(CAS_PATH) else 0
ok("the casino's project under NCWE Studio's 64 MiB (%.2f MiB), its own id and name" % (_csize / 1048576.0),
   0 < _csize < 64 * 1048576 and cd and cd["Id"] != d["Id"] and "Casino" in cd["Name"])
ok("no Galleria Casino object left in the palace's own project",
   not any((o.get("Name") or "").startswith("galleria casino") for t_ in (added, elements, collisions) for o in t_.values()))
CA0, CA1, CF, CH = CAS["a0"], CAS["a1"], CAS["floor"], CAS["height"]
CRO, CRI = CAS["r_out"], CAS["r_in"]
CAI0, CAI1 = CAS["aisle"]
CZ = CAS["zones"]
ok("20 zones end to end from the Galleria's east end wall (-75) round to its west end wall (255 = -105), 330 degrees",
   len(CZ) == 20 and CZ[0]["a0"] == CA0 == -75.0 and CZ[-1]["a1"] == CA1 == 255.0 and all(a_["a1"] == b_["a0"] for a_, b_ in zip(CZ, CZ[1:])),
   [(z_["a0"], z_["a1"]) for z_ in CZ][:4])
_kinds = sorted({z_["kind"] for z_ in CZ})
ok("slots halls, table games, bars, a lounge, a sportsbook, a poker room, the cashier, the Platinum Room, high limit, a "
   "champagne bar, baccarat, a private salon, two foyers", all(k_ in _kinds for k_ in (
       "slots", "tables", "bar", "lounge", "sports", "poker", "cashier", "vip", "highlimit", "champagne", "baccarat", "salon",
       "foyer")), _kinds)
_ids = [s_["id"] for s_ in L["sectors"]]
_w2c = next((s_ for s_ in L["sectors"] if s_["id"] == "W2C"), None)
ok("the sector W2C (Galleria Casino) right after W2 and the VIP rooms' VP, VH, VS (r22), over the whole hall", _w2c is not None
   and _ids[_ids.index("W2") + 1:_ids.index("W2C")] == ["VP", "VH", "VS"]
   and _w2c["a0"] == CA0 and _w2c["a1"] == CA1 and _w2c["r0"] <= CRI - 1.0 and _w2c["r1"] >= CRO + 0.5 and _w2c["z0"] <= CF - 1.0
   and _w2c["z1"] >= CF + CH, _w2c)


def cth(x, y):
    """The casino's angle (-90..270) and radius of a design point."""
    t_ = math.degrees(math.atan2(y - CY, x - CX))
    return (t_ + 360.0 if t_ < -90.0 else t_), math.hypot(x - CX, y - CY)


def c_rin(th):
    return CRI


def sector_at(x, y, z):
    """The resource's first-match rule over the layout's sectors."""
    th0, r = math.degrees(math.atan2(y - CY, x - CX)), math.hypot(x - CX, y - CY)
    for s_ in L["sectors"]:
        if z < s_["z0"] or z > s_["z1"]:
            continue
        if s_["kind"] == "box":
            if s_["x0"] <= x <= s_["x1"] and s_["y0"] <= y <= s_["y1"]:
                return s_["id"]
        elif s_["kind"] == "cyl":
            if (x - s_["x"]) ** 2 + (y - s_["y"]) ** 2 <= s_["r"] ** 2:
                return s_["id"]
        elif s_["kind"] == "obox":
            if in_obox(s_, x, y):
                return s_["id"]
        elif s_["r0"] <= r <= s_["r1"]:
            t_ = th0 + 360.0 if th0 < s_["a0"] else th0
            if s_["a0"] <= t_ <= s_["a1"]:
                return s_["id"]
    return None


_VIPS = [s_ for s_ in L["sectors"] if s_.get("guard") == "vip"]


def _hall_sector(th, r):
    """r22: the VIP rooms' own sectors inside their glass, W2C everywhere else in the hall."""
    for s_ in _VIPS:
        if s_["a0"] <= th <= s_["a1"] and s_["r0"] <= r <= s_["r1"]:
            return s_["id"]
    return "W2C"


_wrong = [(round(th, 1), r) for th in [CA0 + 0.3 + 2.0 * k for k in range(165)] for r in (c_rin(th) + 0.4, 278.0, CRO - 0.4)
          if sector_at(*(P(th, r) + (CF + 1.0,))) != _hall_sector(th, r)
          and not str(sector_at(*(P(th, r) + (CF + 1.0,)))).startswith("NCE")]          # r29b: inside an NCART booth
ok("everywhere in the hall is sector W2C, but the VIP rooms (r22) (first match)", not _wrong, _wrong[:3])
_STRUCT = ("floor collision", "ceiling collision")


def blockers_c(pt):
    return [c_["Name"] for c_ in hits_c(pt) if not c_["Name"].endswith(_STRUCT)]


def floor_c(pt):
    return [c_ for c_ in hits_c((pt[0], pt[1], pt[2] - 0.05), lambda n_: n_.endswith("floor collision"))]


_pt = (L.get("points") or {}).get("casino")
ok("the travel point 'casino' in the east foyer on the aisle, on the floor, nothing in the way, facing along the aisle",
   _pt is not None and floor_c(_pt[:3]) and not blockers_c((_pt[0], _pt[1], _pt[2] + 0.5)) and
   not blockers_c((_pt[0], _pt[1], _pt[2] + 1.4)) and CAI0 < cth(_pt[0], _pt[1])[1] < CAI1 and CA0 < cth(_pt[0], _pt[1])[0] < CA0 + 3.0,
   _pt)
# the structure: floor, ceiling, outer wall, glass, the end walls -- solid all round, the floor flush with the walk level
_nofloor, _noceil, _nowall, _noglass = [], [], [], []
th = CA0 + 0.25
while th < CA1 - 0.2:
    for r in (c_rin(th) + 0.3, (c_rin(th) + CAI0) / 2.0, CAI0 + 0.5, 278.0, CAI1 - 0.5, 284.0, 289.0, CRO - 0.3):
        q = P(th, r)
        fb = floor_c(q + (CF,))
        if (not fb or not any(abs(box_parts(c_)[2] + box_parts(c_)[5] - CF) < 0.011 for c_ in fb)) and not in_nce(*(q + (CF + 1.0,))):
            _nofloor.append((round(th, 2), r))
        if not hits_c(q + (CF + CH + 0.05,), lambda n_: n_.endswith("ceiling collision")):
            _noceil.append((round(th, 2), r))
    for z in (CF + 1.0, CF + CH / 2.0, CF + CH - 0.5):
        if not hits_c(P(th, CRO + 0.12) + (z,), lambda n_: n_.endswith("outer wall collision")):
            _nowall.append((round(th, 2), z))
        if not hits_c(P(th, c_rin(th) - 0.12) + (z,), lambda n_: n_.endswith("glass collision")):
            _noglass.append((round(th, 2), z))
    th += 0.5
ok("floor collision under the whole hall, its top flush with the walk level (every 0.5 deg, 8 radii)", not _nofloor, _nofloor[:3])
ok("ceiling collision over the whole hall, %.1f m up (under the hull's band at 9 m)" % CH, not _noceil and CH <= 8.9, _noceil[:3])
ok("the outer wall solid all round (collision every 0.5 deg, low, halfway and high)", not _nowall, _nowall[:3])
ok("the glass solid all round (r %.0f)" % CRI, not _noglass, _noglass[:3])
_ew, _ewgap = [], []
for tw, sg in ((CA0, -1), (CA1, 1)):
    for r in (CRI + 0.4, 270.0, CAS["door"][0] - 0.4, CAS["door"][1] + 0.4, 288.0, CRO - 0.4):
        for z in (CF + 1.0, CF + CH - 1.0):
            if not hits_c(P(tw + sg * math.degrees(0.1 / r), r) + (z,), lambda n_: n_.startswith("galleria casino end wall")):
                _ew.append((tw, r, z))
    for r in (CAS["door"][0] + 0.4, 278.0, CAS["door"][1] - 0.4):
        for z in (CF + 0.5, CF + 3.0, CF + CAS["door"][2] - 0.3):
            b_ = blockers_c(P(tw + sg * math.degrees(0.1 / r), r) + (z,))
            if b_:
                _ewgap.append((tw, r, z, b_[:1]))
        if not hits_c(P(tw + sg * math.degrees(0.1 / r), r) + (CF + CAS["door"][2] + 1.0,), lambda n_: n_.startswith("galleria casino end wall")):
            _ew.append((tw, r, "lintel"))
ok("both end walls solid but for the doorway (r %.0f..%.0f, %.0f m high) on the aisle, a lintel over it" % tuple(CAS["door"]), not _ew, _ew[:3])
ok("the end walls' doorways open (no collision of the casino's in them)", not _ewgap, _ewgap[:3])
# the doors: the Galleria's end-wall doors (the palace's project) stand in the casino's doorways
_cdr = [dd for dd in DR if "W2C" in (dd.get("sectors") or []) and dd["kind"] != "vip"]      # r22: the VIP doors below
_bad_cd = []
for dd in _cdr:
    tt, rr = cth(dd["cx"], dd["cy"])
    if not (min(abs(tt - CA0), abs(tt - CA1)) < 0.05 and CAS["door"][0] - 0.05 <= rr - dd["w"] / 2.0 and rr + dd["w"] / 2.0 <= CAS["door"][1] + 0.05
            and dd["glass"] and dd["kind"] == "gate" and sorted(dd["sectors"]) == ["W2", "W2C"] and not dd["guard"]):
        _bad_cd.append((dd["id"], round(tt, 3), round(rr, 2), dd["w"], dd["kind"], dd["sectors"], dd["guard"]))
ok("two glass doors (gates, D706 and D707, open to everyone) in the casino's doorways: the Galleria on one side, the casino on "
   "the other", len(_cdr) == 2 and sorted(dd["id"] for dd in _cdr) == ["D706", "D707"] and not _bad_cd, (len(_cdr), _bad_cd))
# the red aisle door to door: nothing in the way, nothing standing on it
_aisle_bad = []
th = CA0 + 0.1
while th <= CA1 - 0.1:
    for r in (CAI0 + 0.3, 277.0, 278.0, 279.0, CAI1 - 0.3):
        for z in (CF + 0.5, CF + 1.4, CF + 2.0):
            b_ = blockers_c(P(th, r) + (z,)) + blockers15(P(th, r) + (z,))
            if b_:
                _aisle_bad.append((round(th, 2), r, z, b_[0]))
                break
    th += 0.25
ok("the red aisle (r %.0f..%.0f) clear door to door (every 0.25 deg, 5 radii, 0.5, 1.4 and 2 m up)" % (CAI0, CAI1), not _aisle_bad,
   (len(_aisle_bad), _aisle_bad[:3]))
_on_aisle = sorted({o["Name"] for o in c_added.values() if CAI0 + 0.05 < cth(*design(o["Transform"]["Position"])[:2])[1] < CAI1 - 0.05
                    and design(o["Transform"]["Position"])[2] < CF + 3.0 and o["Name"] not in (
                        "galleria casino hall floor", "galleria casino aisle light strip")})
ok("nothing stands on the aisle but its carpet and its light strips", not _on_aisle, _on_aisle[:5])
_red = [o for o in c_added.values() if o["Name"] == "galleria casino hall floor" and o["Mesh"]["Appearance"] == "mikoshi_red"]
ok("the aisle's carpet red door to door (%d tiles)" % len(_red), len(_red) == CAS["structure"]["segments"])
# everything inside the hall
_out = []
for t_, kind_ in ((c_added, "mesh"), (c_elements, "element"), (c_collisions, "collision")):
    for o in t_.values():
        x_, y_, z_ = design(o["Transform"]["Position"])
        th_, r_ = cth(x_, y_)
        ri_ = CRI
        if (o.get("Name") or "").startswith(("cloud nine", "medbay ", "core ", "Palace Core ", "Atelier Crystal ", "Maison Orbitale ")):
            continue                    # r21: Cloud Nine, built into this project, lies in ring L (its own checks); r36: the Medbay's
            #                             rooms and the Palace Core's engineering; r41: the clothing stores (theirs below)
        if not (CA0 - 0.05 <= th_ <= CA1 + 0.05 and ri_ - 0.8 <= r_ <= CRO + 0.8 and CF - 1.1 <= z_ <= CF + CH + 1.1):
            if not (kind_ == "mesh" and (o["Name"].endswith("hall glass") or o["Name"].endswith("end wall"))):
                _out.append((kind_, o["Name"], round(th_, 2), round(r_, 2), round(z_ - CF, 2)))
ok("every mesh, light and collision box of the casino inside its hall (but Cloud Nine's)", not _out, (len(_out), _out[:3]))
# the furniture: collision on all of it, nothing overlapping (slot banks, tables, bars, sofas, planters, benches, the
# piano, the cage, the salons' glass, the pilasters)
_FURN_C = [c_ for c_ in c_collisions.values() if not c_["Name"].endswith(_STRUCT + (
    "outer wall collision", "hall glass collision", "end wall collision", "end wall lintel collision"))
    and not c_["Name"].startswith(("medbay ", "core ", "Palace Core ", "Atelier Crystal ", "Maison Orbitale "))]   # r36: the Medbay's rooms, the Core's engineering; r41: the clothing stores (their own checks)
_fk = {}
for c_ in _FURN_C:
    _fk[c_["Name"]] = _fk.get(c_["Name"], 0) + 1
CNTC = CAS["counts"]
ok("collision on every slot bank (%d), game table (%d), bar (%d), bench (%d), planter (%d), sofa, the sportsbook's seats and bar, "
   "the cage, the pianos, the sculptures, the prize cars and their daises, the aisle's light pylons, the concierge desks" % (CNTC["slot banks"], CNTC["game tables"], CNTC["bars"], CNTC["benches"], CNTC["palms"]),
   _fk.get("galleria casino slots collision") == CNTC["slot banks"] and _fk.get("galleria casino table collision") == CNTC["game tables"]
   and _fk.get("galleria casino island bar collision", 0) + _fk.get("galleria casino champagne bar collision", 0) == CNTC["bars"]
   and _fk.get("galleria casino bench collision") == CNTC["benches"] and _fk.get("galleria casino planter collision") == CNTC["palms"]
   and _fk.get("galleria casino sportsbook seats collision") == 3 and _fk.get("galleria casino cashier counter collision") == 4
   and _fk.get("galleria casino piano collision", 0) >= 3 and _fk.get("Galleria Casino sculpture collision") == 2
   and _fk.get("galleria casino prize car collision") == _fk.get("galleria casino prize car dais collision") == CNTC.get("prize cars") == 4
   and _fk.get("galleria casino light pylon collision") == CNTC.get("light pylons") >= 150
   and _fk.get("galleria casino concierge desk collision") == 2,
   {k_: v_ for k_, v_ in sorted(_fk.items())})


def _obb2(c_):
    x, y, z, hx, hy, hz, a = box_parts(c_)
    return (x, y, z, hx, hy, hz, (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a)))


def _overlap2(A_, B_, tol=0.02):
    """Two collision boxes (yaw only) overlap by more than tol in every separating axis."""
    if A_[2] + A_[5] - tol <= B_[2] - B_[5] or B_[2] + B_[5] - tol <= A_[2] - A_[5]:
        return False
    d_ = (B_[0] - A_[0], B_[1] - A_[1])
    for ax in (A_[6], A_[7], B_[6], B_[7]):
        ra = A_[3] * abs(A_[6][0] * ax[0] + A_[6][1] * ax[1]) + A_[4] * abs(A_[7][0] * ax[0] + A_[7][1] * ax[1])
        rb = B_[3] * abs(B_[6][0] * ax[0] + B_[6][1] * ax[1]) + B_[4] * abs(B_[7][0] * ax[0] + B_[7][1] * ax[1])
        if abs(d_[0] * ax[0] + d_[1] * ax[1]) >= ra + rb - tol:
            return False
    return True


_fgrid = {}
_fb = [(_obb2(c_), c_["Name"], k_) for k_, c_ in enumerate(_FURN_C)]
for ob, nm, k_ in _fb:
    rr = math.hypot(ob[3], ob[4])
    for gx in range(int((ob[0] - rr) // 6), int((ob[0] + rr) // 6) + 1):
        for gy in range(int((ob[1] - rr) // 6), int((ob[1] + rr) // 6) + 1):
            _fgrid.setdefault((gx, gy), []).append((ob, nm, k_))
_ovl = set()
_RUNS = ("cashier counter collision", "sportsbook bar collision", "salon glass collision", "cashier glass collision")
for cell in _fgrid.values():
    for i_, (oa, na, ka) in enumerate(cell):
        for ob, nb, kb in cell[i_ + 1:]:
            if na == nb and na.endswith(_RUNS):
                continue                     # the chords of one run meet at an angle: their boxes overlap at the joins
            if ka != kb and (min(ka, kb), max(ka, kb)) not in _ovl and _overlap2(oa, ob):
                _ovl.add((min(ka, kb), max(ka, kb)))
_ovn = sorted({tuple(sorted((_fb[a_][1], _fb[b_][1]))) for a_, b_ in _ovl})
ok("no two pieces of furniture (or the salons' glass, the cage, a pilaster) overlap", not _ovl, (len(_ovl), _ovn[:4]))
if os.environ.get("CP_DEBUG_OVL"):
    for a_, b_ in sorted(_ovl):
        print("   overlap:", _fb[a_][1], round(cth(_fb[a_][0][0], _fb[a_][0][1])[0], 3), round(cth(_fb[a_][0][0], _fb[a_][0][1])[1], 2), "|", _fb[b_][1], round(cth(_fb[b_][0][0], _fb[b_][0][1])[0], 3), round(cth(_fb[b_][0][0], _fb[b_][0][1])[1], 2))

# the outer wall's rhythm: a pilaster on every segment line but where a sign, a screen or the cage is, a light bar in every
# bay's middle there, ducts between them
WS = CAS["wall_skip"]
_pil = sorted(cth(*design(o["Transform"]["Position"])[:2])[0] for o in c_added.values() if o["Name"] == "galleria casino pilaster")
_want_pil = [CA0 + 1.5 * j for j in range(1, int(round((CA1 - CA0) / 1.5))) if not any(a_ <= CA0 + 1.5 * j <= b_ for a_, b_ in WS)]
ok("%d pilasters on the segment lines (none in front of the signs, the sportsbook's screens, the cage)" % len(_pil),
   len(_pil) == len(_want_pil) == CAS["pilasters"] and all(abs(a_ - b_) < 0.001 for a_, b_ in zip(_pil, _want_pil)))
def _bar_mid(o):
    """A light bar's middle (neon_arc puts its anchor (-1.5, 0.2) -- the bar's middle, its back -- on the spot)."""
    x_, y_, z_ = design(o["Transform"]["Position"])
    a_, sx_ = math.radians(yaw_of(o)), o["Transform"]["Scale"]["X"]
    lx_, ly_ = -1.5 * sx_, 0.2
    return x_ + lx_ * math.cos(a_) - ly_ * math.sin(a_), y_ + lx_ * math.sin(a_) + ly_ * math.cos(a_)


_bars = sorted(cth(*_bar_mid(o))[0] for o in c_added.values() if o["Name"] == "galleria casino light bar")
ok("a light bar in the middle of every bay (%d) but where a sign, a screen or the cage is" % len(_bars),
   len(_bars) == CAS["light_bars"] and all(not any(a_ <= t_ <= b_ for a_, b_ in WS) for t_ in _bars) and
   all(abs(((t_ - CA0) / 1.5) % 1.0 - 0.5) < 0.02 for t_ in _bars), len(_bars))
DU = CAS["ducts"]
_cd = [o for o in c_added.values() if o["Name"] in ("galleria casino duct", "galleria casino duct outlet")]
_cf = [o for o in c_added.values() if o["Name"] == "galleria casino duct grille"]
_dl = []
for o in _cd:
    x_, y_, z_ = design(o["Transform"]["Position"])
    th_, r_ = cth(x_, y_)
    if abs(r_ - DU["r"]) > 0.002 or abs(z_ - DU["z"]) > 0.001:
        _dl.append((o["Name"], round(th_, 3), round(r_, 3), round(z_, 3)))
ok("the supply main all round the outer wall: %d bays, %d pieces on one line (radius within 2 mm, height within 1 mm), its top "
   "3 cm under the ceiling, its back 4 cm off the wall" % (len(DU["bays"]), len(_cd)),
   not _dl and len(_cd) + len(_cf) == sum(b_["pieces"] for b_ in DU["bays"]) and abs(DU["top"] - (CF + CH - 0.03)) < 0.001 and
   abs(DU["wall"] - DU["r"] - 0.39 - 0.04) < 0.001 and not DU["skipped"], (_dl[:3], DU["skipped"][:3]))
_de = []
_pset = set(round(t_, 3) for t_ in _pil)
for b_ in DU["bays"]:
    for end_, pth_, sg in ((b_["ends"][0], b_["th"][0], 1), (b_["ends"][1], b_["th"][1], -1)):
        if pth_ in (CA0, CA1):
            want = pth_ - sg * math.degrees(0.03 / DU["r"])            # 3 cm into the end wall
        elif round(pth_, 3) in _pset:
            want = pth_ + sg * math.degrees((1.002 - 0.03) / DU["r"])    # 3 cm into the pilaster
        else:
            _de.append((b_["th"], "no pilaster", pth_))
            continue
        if abs(end_ - want) > 1e-3:
            _de.append((b_["th"], round(end_, 4), round(want, 4)))
ok("each duct runs pilaster to pilaster (or into the end walls), 3 cm into them; the ring of ducts unbroken from end wall "
   "to end wall", not _de and DU["bays"][0]["th"][0] == CA0 and DU["bays"][-1]["th"][1] == CA1 and
   all(a_["th"][1] == b_["th"][0] for a_, b_ in zip(DU["bays"], DU["bays"][1:])), _de[:3])
_dx = []
for b_ in DU["bays"]:
    k = 1
    while k * 0.5 < b_["length"]:
        th_ = b_["ends"][0] + math.degrees(k * 0.5 / DU["r"])
        for dr_, dz_ in ((0.0, 0.0), (-0.3, 0.3), (0.3, -0.3)):
            b2 = [n_ for n_ in blockers_c(P(th_, DU["r"] + dr_) + (DU["z"] + dz_,)) if not n_.endswith("pilaster collision")]
            if b2:
                _dx.append((round(th_, 2), b2[0]))
                break
        k += 1
ok("nothing solid crosses the ducts (every half metre)", not _dx, _dx[:3])
ok("a tee with a fan grille facing the hall in every ~11 m (%d)" % len(_cf), len(_cf) == sum(len(b_["outlets"]) for b_ in DU["bays"]) >= len(DU["bays"]))
GR = CAS["grilles"]
_gs = [o for o in c_added.values() if o["Name"] == "galleria casino supply grille"]
_gr = [o for o in c_added.values() if o["Name"] == "galleria casino return grille"]
_gbad = []
for o in _gs + _gr:
    x_, y_, z_ = design(o["Transform"]["Position"])
    a_ = math.radians(yaw_of(o))
    w_ = o["Transform"]["Scale"]["X"]
    cx_, cy_ = x_ - math.cos(a_) * w_ / 2.0, y_ - math.sin(a_) * w_ / 2.0
    th_, r_ = cth(cx_, cy_)
    nx_, ny_ = -math.sin(a_), math.cos(a_)
    zc_ = z_ + o["Transform"]["Scale"]["Z"] / 2.0
    on_wall = bool(hits_c((cx_ - nx_ * 0.08, cy_ - ny_ * 0.08, zc_), lambda n_: n_.endswith("outer wall collision")))
    free = not blockers_c((cx_ + nx_ * 0.12, cy_ + ny_ * 0.12, zc_))
    d_pil = min([abs(math.radians(th_ - t_)) * CRO for t_ in _pil] + [99.0])
    d_bar = min([abs(math.radians(th_ - t_)) * CRO for t_ in _bars] + [99.0])
    if not on_wall or not free or d_pil < w_ / 2.0 + 1.002 + 0.05 or d_bar < w_ / 2.0 + 0.3 + 0.05:
        _gbad.append((o["Name"], round(th_, 3), on_wall, free, round(d_pil, 2), round(d_bar, 2)))
ok("supply grilles 3 m up (%d) and return grilles 22 cm up (%d) at the bays' quarter points: on the wall's face, clear of the "
   "pilasters and light bars, nothing in front" % (len(_gs), len(_gr)),
   len(_gs) == GR["supply"] >= 250 and len(_gr) == GR["return"] >= 250 and not _gbad and
   all(abs(design(o["Transform"]["Position"])[2] - (CF + 3.0)) < 0.002 for o in _gs) and
   all(abs(design(o["Transform"]["Position"])[2] - (CF + 0.22)) < 0.002 for o in _gr), (_gbad[:3], GR["supply"], GR["return"]))
# paintings at quarter points, clear of the pilasters and light bars, above the supply grilles
_pb = []
for a_ in CAS["art"]:
    if a_["kind"] != "painting":
        continue
    th_, r_ = cth(a_["x"], a_["y"])
    d_pil = min([abs(math.radians(th_ - t_)) * CRO for t_ in _pil] + [99.0])
    d_bar = min([abs(math.radians(th_ - t_)) * CRO for t_ in _bars] + [99.0])
    if d_pil < a_["w"] / 2.0 + 1.002 + 0.05 or d_bar < a_["w"] / 2.0 + 0.3 + 0.05 or a_["z"] - a_["h"] / 2.0 < CF + 3.45 + 0.3:
        _pb.append((round(th_, 3), round(d_pil, 2), round(d_bar, 2), round(a_["z"] - a_["h"] / 2.0 - CF, 2)))
ok("%d framed paintings on the outer wall between the pilasters and the light bars, above the supply grilles" % len(
    [a_ for a_ in CAS["art"] if a_["kind"] == "painting"]), not _pb and len([a_ for a_ in CAS["art"] if a_["kind"] == "painting"]) >= 12, _pb[:3])
# the ceiling: slot diffusers flush under its tiles, clear of the chandeliers
_cdif = [o for o in c_added.values() if o["Name"] == "galleria casino slot diffuser"]
_ccg = {}
for o in c_added.values():
    bd = _CEIL20.get(o["Mesh"]["Path"])
    if bd is None or not o["Name"].endswith("ceiling"):
        continue
    q = _rot(o)
    s_ = o["Transform"]["Scale"]
    pts = [_qr(q, (cx_ * s_["X"], cy_ * s_["Y"], cz_ * s_["Z"])) for cx_ in (bd[0][0], bd[1][0]) for cy_ in (bd[0][1], bd[1][1]) for cz_ in (bd[0][2], bd[1][2])]
    p0 = design(o["Transform"]["Position"])
    lo = [p0[i] + min(v[i] for v in pts) for i in range(3)]
    hi = [p0[i] + max(v[i] for v in pts) for i in range(3)]
    for gx in range(int(lo[0] // 10), int(hi[0] // 10) + 1):
        for gy in range(int(lo[1] // 10), int(hi[1] // 10) + 1):
            _ccg.setdefault((gx, gy), []).append((lo, hi))
_cfl = []
for o in _cdif:
    x_, y_, z_ = design(o["Transform"]["Position"])
    a_ = math.radians(yaw_of(o))
    cx_ = x_ - math.cos(a_) * 1.0 + math.sin(a_) * 0.5
    cy_ = y_ - math.sin(a_) * 1.0 - math.cos(a_) * 0.5
    top = z_ + 0.08
    under = [lo for lo, hi in _ccg.get((int(cx_ // 10), int(cy_ // 10)), []) if lo[0] <= cx_ <= hi[0] and lo[1] <= cy_ <= hi[1] and abs(lo[2] - top) < 0.012]
    near = [c_ for c_ in CAS["chandeliers"] if math.hypot(cx_ - P(c_[0], c_[1])[0], cy_ - P(c_[0], c_[1])[1]) < c_[2]]
    if not under or near:
        _cfl.append((round(cth(cx_, cy_)[0], 2), round(top - CF, 3), len(under), len(near)))
ok("%d slot diffusers flush under the ceiling's tiles, clear of the chandeliers" % len(_cdif),
   len(_cdif) == len(CAS["diffusers"]) >= 150 and not _cfl, (len(_cfl), _cfl[:3]))
# the furnishing, and the lights
_cnt_c = lambda nm: sum(1 for o in c_added.values() if o["Name"] == nm)
ok("%d slot machines in %d banks, %d game tables (roulette, blackjack, craps), %d bars stocked (%d bottles, %d glasses), "
   "%d chandeliers" % (CNTC["slot machines"], CNTC["slot banks"], CNTC["game tables"], CNTC["bars"], CAS["bars"]["bottles"],
                       CAS["bars"]["glasses"], CNTC["chandeliers"]),
   _cnt_c("galleria casino slots") == CNTC["slot machines"] >= 800 and _cnt_c("galleria casino table") == CNTC["game tables"] >= 80
   and CNTC["bars"] == 3 and CAS["bars"]["shelf_units"] == 12 and CAS["bars"]["bottles"] >= 300 and _cnt_c("chandelier") == CNTC["chandeliers"] >= 140)
_lights_c = [e for e in c_elements.values() if e["Properties"].get("Kind") == 0 and not e["Name"].startswith("cloud nine")
             and not e["Name"].startswith("pool lamp light")]
_cn_lights = (((L.get("r21") or {}).get("clouds") or {}).get("objects") or {}).get("lights", 0)
_po_lights = ((((L.get("r29") or {}).get("pool") or {}).get("casino_objects")) or {}).get("lights", 0)    # r29: the salon's pool table
ok("the hall lit: %d lights (chandeliers, the aisle, the tables, the bars, the wall washes and light bars)" % len(_lights_c),
   len(_lights_c) == (CAS.get("objects") or {}).get("lights") - _cn_lights - _po_lights >= 300,
   ((CAS.get("objects") or {}).get("lights"), _cn_lights, _po_lights))
_ents = [e for e in c_elements.values() if e["Properties"].get("Kind") == 6 and not e["Name"].startswith(("medbay ", "core "))]
_holo = [e for e in _ents if e["Name"] == "galleria casino hologram"]
_cars = [e for e in _ents if e["Name"] == "galleria casino prize car"]
ok("the station's hologram in both foyers, a prize car (the game's decoration supercars) in every slots hall",
   len(_holo) == 2 and len(_cars) == 4 and len(_ents) == 6 and
   all(e["Properties"]["Resource"].startswith("base\\vehicles\\decoration\\entities\\") for e in _cars), [e["Name"] for e in _ents])
_sal = [z_ for z_ in CZ if "salon" in z_]
_sb = []
for z_ in _sal:
    g0_, g1_ = z_["salon"]["glass"][:2]
    for gth, sg in ((g0_, 1), (g1_, -1)):
        if not any(abs(gth - sg * 0.1 - t_) < 0.001 for t_ in _pil):
            _sb.append((z_["title"], gth, "no pilaster"))
    m_ = (z_["a0"] + z_["a1"]) / 2.0
    for r in (z_["salon"]["glass"][2] - 0.3,):
        if blockers_c(P(m_, r) + (CF + 1.0,)):
            _sb.append((z_["title"], "opening blocked"))
        for t_ in (g0_ + 0.5, g1_ - 0.5):
            if not hits_c(P(t_, z_["salon"]["glass"][2] + 0.12) + (CF + 1.0,), lambda n_: n_.endswith("salon glass collision")):
                _sb.append((z_["title"], "no glass", t_))
ok("the Platinum Room, High Limit and the Private Salon behind glass from the aisle to the pilasters, a 5 m way in off the aisle",
   len(_sal) == 3 and not _sb, _sb[:3])
ok("the LX screen on the monitoring wall relabelled W2C (its old letters gone); r22: W2C VIP, CASINO AND VIP ROOMS",
   (CAS.get("monitoring") or {}).get("labels_replaced", 0) >= 3 and
   any(s_["id"] == "W2C" and s_["label"] == "CASINO AND VIP ROOMS" and s_.get("ids") == ["W2C", "VP", "VH", "VS"]
       for s_ in MO.get("screens", [])), CAS.get("monitoring"))


# ------------------------------------------------------------------------------------------------ r21
print("== r21: the table games' tables, seats and felts")
G21 = (L.get("r21") or {}).get("games") or {}
TB = [t_ for t_ in (G21.get("tables") or []) if t_.get("game") not in ("pool", "slots")]    # (r29's pool tables: checked
# with r29; r36's slot machines below)
KD = G21.get("kinds") or {}
_by21 = {}
for t_ in TB:
    _by21[t_["game"]] = _by21.get(t_["game"], 0) + 1
ok("253 game tables (209 in the Galleria Casino, 44 in ring L's halls): blackjack 87, poker 52, roulette 55, craps 35, "
   "baccarat 24; 1113 seats", len(TB) == 253 and sum(1 for t_ in TB if t_["where"] == "galleria") == 209 and
   _by21 == {"blackjack": 87, "poker": 52, "roulette": 55, "craps": 35, "baccarat": 24} and sum(len(t_["seats"]) for t_ in TB) == 1113,
   (_by21, sum(len(t_["seats"]) for t_ in TB)))
# r36: the slot machines played -- every machine of the Galleria Casino's slots halls a one-seat table of the games, its
# frame at the machine's face (the machine 0.311 m behind it along the yaw's way back), its seat its stool
_SL36 = [t_ for t_ in (G21.get("tables") or []) if t_.get("game") == "slots"]
_sm36g = {}
for o in c_added.values():
    if o.get("Name") in ("galleria casino slots", "galleria casino slots stool"):
        x_, y_, z_ = design(o["Transform"]["Position"])
        _sm36g.setdefault((o["Name"], int(x_ // 4), int(y_ // 4)), []).append((x_, y_, z_))


def _near36g(kind, x, y, r):
    out_ = []
    for gx_ in (int(x // 4) - 1, int(x // 4), int(x // 4) + 1):
        for gy_ in (int(y // 4) - 1, int(y // 4), int(y // 4) + 1):
            out_ += [p_ for p_ in _sm36g.get((kind, gx_, gy_), []) if math.hypot(p_[0] - x, p_[1] - y) < r]
    return out_


_slbad = []
for t_ in _SL36:
    if len(t_["seats"]) != 1 or t_["seats"][0]["type"] != "stool" or t_.get("pose") != "barsit":
        _slbad.append((t_["id"], "seat"))
        continue
    se_ = t_["seats"][0]
    if not _near36g("galleria casino slots stool", se_["x"], se_["y"], 0.05):
        _slbad.append((t_["id"], "no stool at the seat"))
    if not _near36g("galleria casino slots", t_["x"], t_["y"], 0.80):        # (the mesh's pivot: 0.75 m off its face's middle)
        _slbad.append((t_["id"], "no machine at the frame"))
_th36 = {}
for t_ in _SL36:
    _th36[t_["theme"]] = _th36.get(t_["theme"], 0) + 1
ok("r36: every slot machine played: %d one-seat tables (%s), each at its machine with its stool, std limits %s" % (
   len(_SL36), ", ".join("%s %d" % kv_ for kv_ in sorted(_th36.items())), (G21.get("limits") or {}).get("slots", {}).get("std")),
   len(_SL36) == 1536 == sum(1 for o in c_added.values() if o.get("Name") == "galleria casino slots") and not _slbad and
   set(_th36) == {"neon", "crystal", "combat", "jackpot"}, _slbad[:4])
_LIM21 = G21.get("limits") or {}
ok("limits per game and room (the Platinum Room, High Limit and the Private Salon play high)",
   all(t_["limits"] == _LIM21[t_["game"]][t_["tier"]] and (t_["tier"] == "high") == (t_["zone"] in ("vip", "highlimit", "salon"))
       for t_ in TB))
_TMESH = {"roulette": "casino_table_roulette.mesh", "bj_a": "dollhouse_casino_table_blackjack_01_a", "bj_b": "dollhouse_casino_table_blackjack_01_b",
          "craps": "dollhouse_casino_table_craps", "poker": "poker_table"}
_tgrid = {}
for src_, tbl_ in (("casino", c_added), ("main", added)):
    for o in tbl_.values():
        pth_ = ((o.get("Mesh") or {}).get("Path") or "")
        if any(v_ in pth_ for v_ in _TMESH.values()):
            x_, y_, z_ = design(o["Transform"]["Position"])
            _tgrid.setdefault((int(x_ // 10), int(y_ // 10)), []).append((src_, pth_, x_, y_, z_, yaw_of(o)))
_tbad = []
for t_ in TB:
    want = _TMESH[t_["mesh"]]
    found = [m_ for m_ in _tgrid.get((int(t_["x"] // 10), int(t_["y"] // 10)), [])
             if want in m_[1] and math.hypot(m_[2] - t_["x"], m_[3] - t_["y"]) < 0.02 and abs(m_[4] - t_["z"]) < 0.02
             and abs(((m_[5] - t_["yaw"]) + 180.0) % 360.0 - 180.0) < 0.5]
    if len(found) != 1 or found[0][0] != ("casino" if t_["where"] == "galleria" else "main"):
        _tbad.append((t_["id"], t_["mesh"], len(found)))
ok("every table's record is its mesh: the model, the pivot (2 cm) and the yaw (0.5 deg) the games lay their felt out by",
   not _tbad, (len(_tbad), _tbad[:3]))


def _rot21(x, y, deg):
    c_, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return x * c_ - y * s_, x * s_ + y * c_


def _at21(t_, lx, ly):
    dx, dy = _rot21(lx, ly, t_["yaw"])
    return t_["x"] + dx, t_["y"] + dy


_sbad, _sfloor, _sface = [], [], []
_SEAT_FREE = ("floor collision", "ceiling collision", "rug collision", "carpet collision")
for t_ in TB:
    kd = KD[t_["spots"]]
    cx_, cy_ = _at21(t_, *kd["center"])
    gal = t_["where"] == "galleria"
    for st_ in t_["seats"]:
        # the anchor the server sits the player on (config.poses: a standing player 10 cm towards the table)
        fx_, fy_ = -math.sin(math.radians(st_["yaw"])), math.cos(math.radians(st_["yaw"]))
        fwd = 0.10 if st_["type"] == "stand" else 0.0
        ax, ay = st_["x"] + fx_ * fwd, st_["y"] + fy_ * fwd
        hit_ = hits_c if gal else hits
        for zz in (0.3, 0.9, 1.5):
            b_ = [c_["Name"] for c_ in hit_((ax, ay, t_["z"] + zz)) if not c_["Name"].endswith(_SEAT_FREE)]
            if b_:
                _sbad.append((t_["id"], st_.get("n"), zz, b_[:1]))
                break
        if not hit_((ax, ay, t_["z"] - 0.05), lambda n_: n_.endswith("floor collision")):
            _sfloor.append((t_["id"], st_.get("n")))
        # facing the table's middle
        vx, vy = cx_ - st_["x"], cy_ - st_["y"]
        Lv = math.hypot(vx, vy)
        if Lv < 0.3 or (fx_ * vx + fy_ * vy) / Lv < 0.99:
            _sface.append((t_["id"], st_.get("n")))
ok("every seat's place is free to sit or stand in: no collision box at 0.3, 0.9 and 1.5 m (the tables' own boxes fit them; "
   "r21: ring L's halls' too)", not _sbad, (len(_sbad), _sbad[:3]))
ok("a floor under every seat", not _sfloor, (len(_sfloor), _sfloor[:3]))
ok("every seat faces its table's middle", not _sface, (len(_sface), _sface[:3]))
_gal_ch = {}
for o in c_added.values():
    if o["Name"] in ("galleria casino table chair", "galleria casino table stool"):
        x_, y_, _z = design(o["Transform"]["Position"])
        _gal_ch.setdefault((int(x_ // 10), int(y_ // 10)), []).append((x_, y_, o["Name"]))
_nochair = []
for t_ in TB:
    if t_["where"] != "galleria":
        continue
    for st_ in t_["seats"]:
        near_ = [c_ for c_ in _gal_ch.get((int(st_["x"] // 10), int(st_["y"] // 10)), []) if math.hypot(c_[0] - st_["x"], c_[1] - st_["y"]) < 0.01]
        want_ = "galleria casino table " + ("chair" if st_["type"] == "chair" else "stool")
        if len(near_) != 1 or near_[0][2] != want_:
            _nochair.append((t_["id"], st_.get("n"), st_["type"], len(near_)))
ok("in the Galleria Casino every seat is its chair or stool: chairs at blackjack, baccarat and poker, stools at roulette "
   "and craps (ring L's halls: played standing)", not _nochair and all(s_["type"] == "stand" for t_ in TB if t_["where"] == "ring_l"
                                                                     for s_ in t_["seats"]), (len(_nochair), _nochair[:3]))
# r41: the felts are the generator's (models/m_layouts.py): the roulette plate on the measured board, the baccarat felt and
# the house's blackjack felts raised inserts over the whole felt, each at its table's pivot. Their models by ids.json.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator", "models"))
import m_layouts as _ML41  # noqa: E402
_ids41 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator", "models", "ids.json")))["meshes"]


def _felt41(key):
    return "ncwe\\custom\\%s\\%s.mesh" % (_ids41[key], _ids41[key])


_FELTS41 = {"roulette": "cp_roulette_layout", "baccarat": "cp_baccarat_layout", "bj_a": "cp_blackjack_felt_a", "bj_b": "cp_blackjack_felt_b"}
_felt_objs = {}
for o in list(c_added.values()) + list(added.values()):
    pth_ = (o.get("Mesh") or {}).get("Path", "")
    for k_, key_ in _FELTS41.items():
        if pth_ == _felt41(key_):
            _felt_objs.setdefault(k_, []).append(o)
_lay, _bac = _felt_objs.get("roulette", []), _felt_objs.get("baccarat", [])
_bjf = _felt_objs.get("bj_a", []) + _felt_objs.get("bj_b", [])
_lbad = []
for t_ in TB:
    if t_["game"] == "roulette":
        kind_ = "roulette"
        x_, y_ = _at21(t_, *_ML41.ROULETTE["plate"])
        z_ = t_["z"] + _ML41.ROULETTE["board_z"] + 0.0005
    elif t_["game"] == "baccarat":
        kind_ = "baccarat"
        x_, y_, z_ = t_["x"], t_["y"], t_["z"] + _ML41.insert_base("bj_b")[0]
    elif t_["game"] == "blackjack":
        kind_ = t_["mesh"]
        x_, y_, z_ = t_["x"], t_["y"], t_["z"] + _ML41.insert_base(t_["mesh"])[0]
    else:
        continue
    in_casino = {id(o) for o in c_added.values()}
    m_ = [o for o in _felt_objs.get(kind_, []) if math.hypot(design(o["Transform"]["Position"])[0] - x_,
          design(o["Transform"]["Position"])[1] - y_) < 0.005 and abs(design(o["Transform"]["Position"])[2] - z_) < 0.002
          and abs(((yaw_of(o) - t_["yaw"]) + 180.0) % 360.0 - 180.0) < 0.2
          and ((id(o) in in_casino) == (t_["where"] == "galleria"))]
    if len(m_) != 1:
        _lbad.append((t_["id"], t_["game"], len(m_)))
ok("a European layout on every roulette table's glass board (%d), a punto banco felt on every baccarat table (%d) and "
   "(r41) the house's blackjack felt on every blackjack table (%d: %d of table A, %d of table B), each square to its table, "
   "in its table's project" % (len(_lay), len(_bac), len(_bjf), len(_felt_objs.get("bj_a", [])), len(_felt_objs.get("bj_b", []))),
   not _lbad and len(_lay) == 55 and len(_bac) == 24 and len(_bjf) == 87 and len(_felt_objs.get("bj_a", [])) == 50
   and G21.get("felts") == {"roulette layouts": 55, "baccarat felts": 24, "blackjack felts": 87}, (len(_lbad), _lbad[:3], G21.get("felts")))
_models = G21.get("models") or {}
_placed = {(o.get("Mesh") or {}).get("Path") for o in c_added.values()}
_unplaced = [k_ for k_, pth_ in _models.items() if pth_.startswith("ncwe\\custom\\") and pth_ not in _placed]
_npool = sum(1 for k_ in _models if k_.startswith("pool_"))      # r29: the 16 balls and the cue (inside P07)
ok("every model the games lay on the tables (%d) is placed in the casino's project, so its package carries it (the cashier's "
   "showcase; r29's pool balls and cue inside the Private Salon's table)" % len(_models),
   len(_models) - _npool == 100 and _npool in (0, 17) and not _unplaced and "roulette_dolly" in _models,      # r41: the dolly
   (_unplaced[:5], len(_models), _npool))
_cash = G21.get("cashier") or []
_cbad = [(round(c_["x"], 1), round(c_["y"], 1)) for c_ in _cash if not floor_c((c_["x"], c_["y"], c_["z"])) or
         blockers_c((c_["x"], c_["y"], c_["z"] + 0.5)) or blockers_c((c_["x"], c_["y"], c_["z"] + 1.4))]
ok("%d places at the cashier's counter for the daily chips, each on the floor with nothing in the way" % len(_cash),
   len(_cash) >= 10 and not _cbad, _cbad[:3])

print("== r21: Cloud Nine")
CNL = (L.get("r21") or {}).get("clouds") or {}
_sec = {s_["id"]: s_ for s_ in L["sectors"]}
_order21 = [s_["id"] for s_ in L["sectors"]]
ok("the sector CN (Cloud Nine) over ring L's last stretch (186..210), before LX", "CN" in _sec and _sec["CN"]["a0"] == 186.0
   and _sec["CN"]["a1"] == 210.0 and _order21.index("CN") < _order21.index("LX"), _sec.get("CN"))
_d708 = next((dd for dd in DR if dd["id"] == "D708"), None)
ok("D708 in the club's end wall: the nightclub (L4) on one side, Cloud Nine on the other", _d708 is not None
   and sorted(_d708["sectors"]) == ["CN", "L4"] and _d708["name"] == "club end wall", _d708)
_cl = [o for o in c_added.values() if o["Name"] == "cloud nine cloud"]
_CPATH = "base\\environment\\decoration\\unique\\quest\\q105\\q105_clouds_roof\\clouds_roof_ballons_"
_ceil21 = (CNL.get("clouds") or {}).get("ceiling")
_clbad = []
for o in _cl:
    x_, y_, z_ = design(o["Transform"]["Position"])
    th_, r_ = math.degrees(math.atan2(y_ - CY, x_ - CX)) % 360.0, math.hypot(x_ - CX, y_ - CY)
    if not (o["Mesh"]["Path"].startswith(_CPATH) and 186.0 <= th_ <= 210.0 and 411.0 <= r_ <= 438.0 and _ceil21 - 0.71 <= z_ <= _ceil21 + 0.001):
        _clbad.append((round(th_, 1), round(r_, 1), round(z_ - FL, 2), o["Mesh"]["Path"][-14:]))
ok("%d balloon clouds of Clouds' own VIP roof (q105, a..e; %d big) hang under the ceiling (r22: a close 2 m grid), all inside Cloud Nine" % (
    len(_cl), (CNL.get("clouds") or {}).get("big", 0)), len(_cl) == (CNL.get("clouds") or {}).get("count") >= 1000 and not _clbad,
   (len(_cl), _clbad[:3]))
_cnl = [e for e in c_elements.values() if e["Name"].startswith("cloud nine") and e["Properties"].get("Kind") == 0]
ok("lit from below in rose, lilac and sky blue: %d lights" % len(_cnl), len(_cnl) == (CNL.get("objects") or {}).get("lights") >= 60)
_nf, _nc = [], []
th = 186.4
while th < 209.7:
    for r in (412.0, 418.0, 424.5, 431.0, 437.0):
        q = P(th, r)
        if not hits_c(q + (FL - 0.05,), lambda n_: n_.endswith("floor collision")):
            _nf.append((round(th, 1), r))
        if not hits_c(q + (FL + 7.05,), lambda n_: n_.endswith("ceiling collision")):
            _nc.append((round(th, 1), r))
    th += 0.6
ok("a floor and a ceiling (7 m) over all of Cloud Nine", not _nf and not _nc, (_nf[:3], _nc[:3]))
_way = []
if _d708:
    ux_, uy_ = -math.sin(math.radians(_d708["yaw"])), math.cos(math.radians(_d708["yaw"]))
    for k_ in range(2, 12):
        for sg in (1, -1):
            px_, py_ = _d708["x"] - SX + ux_ * 0.5 * k_ * sg, _d708["y"] - SY + uy_ * 0.5 * k_ * sg
            th_ = math.degrees(math.atan2(py_ - CY, px_ - CX)) % 360.0
            inside_cn = 186.0 < th_ < 210.0
            for zz in (0.5, 1.4):
                b_ = (blockers_c if inside_cn else blockers15)((px_, py_, FL + zz))
                if b_:
                    _way.append((k_ * 0.5 * sg, zz, b_[:1]))
ok("the way through D708 clear for 5 m on both sides (the club's stage beside it, the host's desk inside)", not _way, _way[:3])
_cp = (L.get("points") or {}).get("clouds")
ok("the travel point 'clouds' just inside, on the floor, nothing in the way", _cp is not None and hits_c((_cp[0], _cp[1], _cp[2] - 0.1),
   lambda n_: n_.endswith("floor collision")) and not blockers_c((_cp[0], _cp[1], _cp[2] + 0.5)) and not blockers_c((_cp[0], _cp[1], _cp[2] + 1.4)), _cp)
_l4s = next((s_ for s_ in MO.get("screens", []) if s_["id"] == "L4"), None)
ok("the monitoring wall's nightclub screen shows Cloud Nine too (L4 CN, CLUB AND CLOUD NINE)", _l4s is not None
   and _l4s.get("ids") == ["L4", "CN"] and _l4s.get("label") == "CLUB AND CLOUD NINE", _l4s)
_cnc = (CNL.get("counts") or {})
ok("inside: the host's desk, an island bar, %d tall tables, %d lounges on rugs, %d view lounges on the glass, the piano stage"
   % (_cnc.get("tall tables", 0), _cnc.get("lounges", 0), _cnc.get("view lounges", 0)),
   _cnc.get("bars") == 1 and _cnc.get("tall tables") == 8 and _cnc.get("lounges") == 8 and _cnc.get("view lounges") == 6
   and _cnc.get("stage") == 1 and sum(1 for o in c_added.values() if o["Name"] == "cloud nine piano") == 1, _cnc)

# ============================================================================================== r22
# The owner (2026-11-17): the lifts' call buttons covered on almost every floor, the admin dome's floor cut off, the
# mansions' stairs cut off at the top (a fall through the floor), Cloud Nine's door against the glass, closer clouds,
# VIP rooms with a cloud roof -- "ensure quality control everywhere". Each fix checked on the exported world.
R22 = L.get("r22") or {}
# meshes of known size: the asset table, and two measured in NCWE Studio (asset_info, r22)
_AB22 = dict(_AB)
_AB22.update({
    "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_column_a_h400_l100_w200.mesh": [[-0.52, -1.001, 0.0], [0.52, 1.003, 4.001]],
    "base\\environment\\architecture\\common\\int\\int_mlt_orbital_station_a\\int_mlt_orbital_station_a_ceiling_light_l600_w600.mesh": [[0.0, -6.0, -0.061], [6.171, 0.0, 0.259]],
})


def _q22(t):
    r_ = t["Rotation"]
    return (0.0, 0.0, 0.0, 1.0) if r_.get("IsIdentity") else (r_["X"], r_["Y"], r_["Z"], r_["W"])


def _mesh_has(o, pt, pad=0.0):
    """Does mesh o (by its asset's box, turned and scaled as placed) hold the design point pt?"""
    b_ = _AB22.get((o.get("Mesh") or {}).get("Path"))
    if b_ is None:
        return False
    t = o["Transform"]
    q = _q22(t)
    px, py, pz = design(t["Position"])
    v = q_rotate((-q[0], -q[1], -q[2], q[3]), (pt[0] - px, pt[1] - py, pt[2] - pz))
    s_ = t["Scale"]
    lv = (v[0] / (s_["X"] or 1e-9), v[1] / (s_["Y"] or 1e-9), v[2] / (s_["Z"] or 1e-9))
    return all(b_[0][i] - pad <= lv[i] <= b_[1][i] + pad for i in range(3))


_MGRID = {}
for _tbl in (added, c_added):
    for o in _tbl.values():
        if (o.get("Mesh") or {}).get("Path") in _AB22:
            px, py, _pz = design(o["Transform"]["Position"])
            _MGRID.setdefault((int(px // 10), int(py // 10)), []).append(o)


def _meshes_at(pt, rad=1):
    gx, gy = int(pt[0] // 10), int(pt[1] // 10)
    return [o for i in range(gx - rad, gx + rad + 1) for j in range(gy - rad, gy + rad + 1) for o in _MGRID.get((i, j), [])
            if _mesh_has(o, pt)]


print("== r22: the lifts' call panels")
_PANEL_SIDE, _PANEL_Z = 0.30, 1.475
_panels = []
for e in ch["Elevators"].values():
    t_, pos_ = e["TypeInfo"], e["Position"]
    px_ = t_["DoorCenter"] + (t_["DoorWidth"] / 2.0 + _PANEL_SIDE) * (-1.0 if e.get("PanelOnLeft", True) else 1.0)
    a_ = math.radians(e["Yaw"])
    c_, s_ = math.cos(a_), math.sin(a_)
    for f in e["Floors"]:
        _panels.append({"lift": e["Name"], "floor": f["Name"], "x": pos_["X"] - SX + px_ * c_ - t_["WallY"] * s_,
                        "y": pos_["Y"] - SY + px_ * s_ + t_["WallY"] * c_, "z": pos_["Z"] - SZ + f["Height"] + _PANEL_Z,
                        "fl": pos_["Z"] - SZ + f["Height"], "out": (s_, -c_), "along": (c_, s_)})
_cover = []
for pn in _panels:
    for a_ in (-0.15, -0.05, 0.05, 0.15):              # the panel (0.24 x 0.46 m) and a hand's reach in front of it
        for u_ in (0.03, 0.15, 0.35, 0.6, 0.9):
            for dz in (-0.22, 0.0, 0.22):
                pt = (pn["x"] + pn["along"][0] * a_ + pn["out"][0] * u_, pn["y"] + pn["along"][1] * a_ + pn["out"][1] * u_,
                      pn["z"] + dz)
                hit_ = [o["Name"] for o in _meshes_at(pt)] + [c["Name"] for c in hits(pt) + hits_c(pt)]
                if hit_:
                    _cover.append((pn["lift"], pn["floor"], hit_[0]))
_cover = sorted(set(_cover))
ok("every one of the lifts' %d call panels clear: nothing in front of it within 0.9 m (r21: a portal column or a door "
   "post at 19 of them)" % len(_panels), len(_panels) == 23 + (6 if R28C else 0) + (1 if R30 else 0) and not _cover,
   _cover[:4])   # r28c: + 6; r30: + the opera
_POR = R22.get("portals") or []
_pbad = []
for e in _POR:
    (lo_, ilo_), (ihi_, hi_) = e["columns"]
    if not (ilo_ - lo_ > 0.59 and hi_ - ihi_ > 0.59 and -ilo_ >= -e["panel"] + 0.2 + 0.1 + 0.04 - 1e-3):
        _pbad.append((e["lift"], e["z"], e["columns"]))
ok("the Grand Lift's and the North Lift's portals (%d): the panel side's column outside the panel's window and its frame"
   % len(_POR), len(_POR) == 13 + (1 if R30 else 0) and not _pbad, _pbad[:3])       # r30: + the opera
# the columns themselves: on a floor, clear of every other box and mesh (r20's stood in the walkways' glass)
_colbad = []
for o in added.values():
    if not o["Name"].endswith(" portal column"):
        continue
    x0_, y0_, z0_ = design(o["Transform"]["Position"])
    # r28c: across the column's own width and depth (the West Lift's columns turn with its doors, to +x, and the panel
    # side's ends at its shaft's corner: 0.35 m wide) -- a column 0.6 x 0.45 as r22 made them samples as before
    _rq = o["Transform"]["Rotation"]
    _ya = 0.0 if _rq.get("IsIdentity") else 2.0 * math.atan2(_rq["Z"], _rq["W"])
    _hw = min(0.25, o["Transform"]["Scale"]["X"] * 1.04 / 2.0 - 0.05)
    _hd = min(0.18, o["Transform"]["Scale"]["Y"] * 2.004 / 2.0 - 0.045)
    for dx_l in (-_hw, 0.0, _hw):
        for dy_l in (-_hd, 0.0, _hd):
            dx_, dy_ = dx_l * math.cos(_ya) - dy_l * math.sin(_ya), dx_l * math.sin(_ya) + dy_l * math.cos(_ya)
            for dz_ in (0.4, 1.6, 2.8):
                pt = (x0_ + dx_, y0_ + dy_, z0_ + dz_)
                oth = [c["Name"] for c in hits(pt) if not c["Name"].endswith("portal column collision")]
                oth += [m["Name"] for m in _meshes_at(pt) if not m["Name"].endswith((" portal column", " portal lintel",
                                                                                      " shaft corner light"))
                        and not m["Name"].endswith("landing glass post")]
                if oth:
                    _colbad.append((o["Name"], round(z0_, 1), oth[0]))
            if not hits((x0_ + dx_, y0_ + dy_, z0_ - 0.05), lambda n_: "collision" in n_ and "portal" not in n_):
                _colbad.append((o["Name"], round(z0_, 1), "no floor"))
# r37: the portals are one model a landing on the columns' places (r22's columns gone): each column of the records sampled
# across its width and depth (the model's x mirrors the lift's, its +y out of the doors)
_SPEC37w = {}
try:
    _SPEC37w = {m_["key"]: m_ for m_ in json.load(open(os.path.join(os.path.dirname(os.path.abspath(layout_path)), "..",
                                                                     "generator", "models", "trim_spec.json")))["models"]}
except (OSError, ValueError, KeyError):
    pass
_por37w = [f_ for f_ in (((L.get("r37") or {}).get("frames") or {}).get("portals") or []) if f_["project"] == "main"]
_ncol37 = 0
for f_ in _por37w:
    m_ = _SPEC37w.get(f_["model"]) or {}
    D_ = float(m_.get("depth", 0.4))
    n_ = f_["front"]
    t_ = (-n_[1], n_[0])
    for xa_, xb_ in f_["cols"]:
        _ncol37 += 1
        for xm_ in (xa_ + 0.06, (xa_ + xb_) / 2.0, xb_ - 0.06):
            for ym_ in (0.06, D_ / 2.0, D_ - 0.06):
                x_ = f_["x"] - xm_ * t_[0] + ym_ * n_[0]
                y_ = f_["y"] - xm_ * t_[1] + ym_ * n_[1]
                for dz_ in (0.4, 1.6, 2.8):
                    pt = (x_, y_, f_["z"] + dz_)
                    oth = [c["Name"] for c in hits(pt) if not c["Name"].endswith("portal column collision")]
                    oth += [m["Name"] for m in _meshes_at(pt) if not m["Name"].endswith((" shaft corner light",))
                            and " portal sign " not in m["Name"]]
                    if oth:
                        _colbad.append((f_["lift"] + " portal (r37)", round(f_["z"], 1), oth[0]))
                if not hits((x_, y_, f_["z"] - 0.05), lambda n__: "collision" in n__ and "portal" not in n__):
                    _colbad.append((f_["lift"] + " portal (r37)", round(f_["z"], 1), "no floor"))
_colbad = sorted(set(_colbad))
_ncol28c = sum(len(e_["column_sides"]) for e_ in R28C.get("entrances", []))
_nold22 = sum(1 for o in added.values() if o["Name"].endswith(" portal column"))
ok("every portal column on a floor and clear of glass, walls and everything else (%d%s; r37: %d in the portals' models, "
   "%d of r22's left)" % (26 + (2 if R30 else 0), " + the West Lift's %d" % _ncol28c if R28C else "", _ncol37, _nold22),
   (_nold22 if not _por37w else _ncol37) == 26 + (2 if R30 else 0) + _ncol28c and (not _por37w or _nold22 == 0) and not _colbad,
   _colbad[:4])   # r30: + the opera's two
_bins_near = []
for o in added.values():
    if o["Name"] != "trash can":
        continue
    bx_, by_, bz_ = design(o["Transform"]["Position"])
    for pn in _panels:
        if abs(bz_ - pn["fl"]) < 0.5:
            al_ = (bx_ - pn["x"]) * pn["along"][0] + (by_ - pn["y"]) * pn["along"][1]
            ou_ = (bx_ - pn["x"]) * pn["out"][0] + (by_ - pn["y"]) * pn["out"][1]
            if abs(al_) < 0.95 and -0.2 < ou_ < 2.0:
                _bins_near.append((pn["lift"], pn["floor"], round(al_, 2), round(ou_, 2)))
ok("no trash can in front of a call panel (r21: 7)", not _bins_near, _bins_near[:3])

print("== r22: floors")
_FT = "int_mlt_jp_arasaka_a_floor_a_l600.mesh"


def _tile_quad22(o):
    t = o["Transform"]
    q = _q22(t)
    s_ = t["Scale"]
    px, py, pz = design(t["Position"])
    return [(px + v[0], py + v[1]) for v in (q_rotate(q, (cx_ * s_["X"], cy_ * s_["Y"], 0.0))
                                             for cx_, cy_ in ((-6.0, -6.0), (0.0, -6.0), (0.0, 0.0), (-6.0, 0.0)))]


def _tile_z22(o):
    t = o["Transform"]
    q = _q22(t)
    s_ = t["Scale"]
    zs = [design(t["Position"])[2] + q_rotate(q, (0.0, 0.0, cz * s_["Z"]))[2] for cz in (-0.1, 0.003)]
    return min(zs), max(zs), q_rotate(q, (0.0, 0.0, 1.0))[2]


def _quads_meet(a, b):
    for P_, Q_ in ((a, b), (b, a)):
        for i in range(4):
            ex, ey = P_[(i + 1) % 4][0] - P_[i][0], P_[(i + 1) % 4][1] - P_[i][1]
            pa = [x * -ey + y * ex for x, y in P_]
            pb = [x * -ey + y * ex for x, y in Q_]
            if max(pa) <= min(pb) + 1e-6 or max(pb) <= min(pa) + 1e-6:
                return False
    return True


_ups, _dns = [], []
for _tbl in (added, c_added):
    for o in _tbl.values():
        if (o.get("Mesh") or {}).get("Path", "").endswith(_FT):
            lo_, hi_, up_ = _tile_z22(o)
            (_ups if up_ > 0.9 else _dns).append((o, lo_, hi_, _tile_quad22(o)))
_UG = {}
for e_ in _ups:
    xs_ = [q_[0] for q_ in e_[3]]
    ys_ = [q_[1] for q_ in e_[3]]
    for i in range(int(min(xs_) // 5), int(max(xs_) // 5) + 1):
        for j in range(int(min(ys_) // 5), int(max(ys_) // 5) + 1):
            _UG.setdefault((i, j), []).append(e_)
_poke = []
for o, lo_, hi_, qd in _dns:
    xs_ = [q_[0] for q_ in qd]
    ys_ = [q_[1] for q_ in qd]
    seen_ = set()
    for i in range(int(min(xs_) // 5), int(max(xs_) // 5) + 1):
        for j in range(int(min(ys_) // 5), int(max(ys_) // 5) + 1):
            for u_ in _UG.get((i, j), []):
                if id(u_[0]) in seen_:
                    continue
                seen_.add(id(u_[0]))
                if lo_ - 0.001 < u_[2] < hi_ - 0.002 and _quads_meet(qd, u_[3]):
                    _poke.append((o["Name"], round(hi_ - u_[2], 3)))
ok("no turned-over tile (an underside, a ceiling: %d) stands up through a floor (r21: 186, as dark ridges 5-8 cm high "
   "across the dome, the walkways, the bridges, the mansions' top steps)" % len(_dns), len(_dns) > 1500 and not _poke, _poke[:4])
ok("every turned-over tile 1.5 cm thin, its face where it was (%d + %d)" % ((R22.get("thinned") or {}).get("palace", 0),
                                                                          (R22.get("thinned") or {}).get("casino", 0)),
   all(abs(o["Transform"]["Scale"]["Z"] - 0.15) < 1e-9 or o["Transform"]["Scale"]["Z"] < 0.15 for o, _l, _h, _q in _dns))
# the Head Admin Dome's floor, every 0.1 m: a tile face up and a floor box under every point but the two shafts
_SH22 = []
for e in ch["Elevators"].values():
    if e["Name"] in ("Grand Lift", "North Lift"):
        t_ = e["TypeInfo"]
        a_ = math.radians(e["Yaw"])
        _SH22.append((design(e["Position"])[:2], math.cos(a_), math.sin(a_), t_["Min"]["X"] - 0.42, t_["Max"]["X"] + 0.42,
                      t_["WallY"] - 0.10, t_["Max"]["Y"] + 0.42))


def _in_shaft22(x, y):
    for (ex_, ey_), c_, s_, xl_, xr_, yf_, yb_ in _SH22:
        lx_, ly_ = (x - ex_) * c_ + (y - ey_) * s_, -(x - ex_) * s_ + (y - ey_) * c_
        if xl_ <= lx_ <= xr_ and yf_ <= ly_ <= yb_:
            return True
    return False


_AZ = L["dome"][2]
_dome_up = [e_ for e_ in _ups if abs(e_[2] - _AZ) < 0.03 and math.hypot(sum(q_[0] for q_ in e_[3]) / 4 - CX,
                                                                          sum(q_[1] for q_ in e_[3]) / 4 - CY) < 20.0]


def _in_quad22(qd, x, y):
    sg = 0
    for i in range(4):
        ax, ay = qd[i]
        bx, by = qd[(i + 1) % 4]
        c_ = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
        s2 = 1 if c_ > 0 else -1
        if sg == 0:
            sg = s2
        elif s2 != sg:
            return False
    return True


_dn_t, _dn_c, _npts = 0, 0, 0
for i in range(-182, 183):
    for j in range(-182, 183):
        x_, y_ = CX + i * 0.1, CY + j * 0.1
        if i * i + j * j > 182 * 182 or _in_shaft22(x_, y_):
            continue
        if any(c["Name"].endswith(("shaft front collision", "shaft side collision", "shaft back collision")) or
               "column" in c["Name"] for c in hits((x_, y_, _AZ + 0.5))):
            continue
        _npts += 1
        if not any(_in_quad22(e_[3], x_, y_) for e_ in _dome_up):
            _dn_t += 1
        if not hits((x_, y_, _AZ - 0.03), lambda n_: n_.endswith("collision")):
            _dn_c += 1
ok("the Head Admin Dome's floor whole (%d points every 0.1 m): a tile and a floor box under every one but the lifts' "
   "shafts (r21: 0.83 m2 of holes where the landing strips met the round floor)" % _npts, _npts > 90000 and _dn_t == 0 and _dn_c == 0,
   (_dn_t, _dn_c))

print("== r22: the mansions' stairs")
_wboxes = _wk.boxes_of(collisions.values(), (SX, SY, SZ))


def _lxy22(m, u, v):
    t = math.radians(m)
    return (CX + v * math.cos(t) - u * math.sin(t), CY + v * math.sin(t) + u * math.cos(t))


_stair_bad = []
_PHL = L["penthouses"]
for m_ in _PHL["mansions"]:
    mm = (m_["a0"] + m_["a1"]) / 2.0
    res_ = _wk.audit_floor(_wboxes, _lxy22(mm, 15.2, 240.8), _PHL["levels"][1],
                           [_lxy22(mm, u_, v_) for u_, v_ in ((8.0, 236.0), (17.8, 236.0), (17.8, 251.0), (8.0, 251.0))])
    if res_["start"] != "floor" or res_["edges"] or res_["reachable"] < 3000:
        _stair_bad.append((m_["id"], res_["start"], res_["reachable"], res_["edges"][:1]))
_SRL = L["r15"]["residences"]
for h_ in _SRL["homes"]:
    mm = (h_["a0"] + h_["a1"]) / 2.0
    res_ = _wk.audit_floor(_wboxes, _lxy22(mm, 12.0, 52.5), _SRL["levels"][1],
                           [_lxy22(mm, u_, v_) for u_, v_ in ((6.0, 47.0), (17.0, 47.0), (17.0, 63.0), (6.0, 63.0))])
    if res_["start"] != "floor" or res_["edges"] or res_["reachable"] < 3000:
        _stair_bad.append((h_["id"], res_["start"], res_["reachable"], res_["edges"][:1]))
ok("all 43 mansions (35 Penthouses, 8 Staff Residences): from the top of the stairs the landing runs onto the upper "
   "floor, and nowhere round the stairwell can you walk off an edge (r21: a 0.2-1.8 m hole at the top of every one)",
   len(_PHL["mansions"]) == 35 and len(_SRL["homes"]) == 8 and not _stair_bad, _stair_bad[:3])
_st_tops = R22.get("stair_tops") or {}
_nbal = sum(1 for o in added.values() if o["Name"].endswith(" stair balustrade"))
if R372.get("stairs"):
    # r37.2: the stepped panels gave way to each stair's closed frame (glass on a stringer down every open side); their
    # collisions stay
    _nfr372 = sum(1 for o in added.values() if (o.get("Name") or "").endswith(" stair frame (r37.2)") and
                  (o.get("Name") or "")[:2] in ("PH", "SR"))
    _ncb372 = sum(1 for c in collisions.values() if c["Name"].endswith(" stair balustrade collision"))
    ok("glass down the stairs' open sides: r37.2's closed frames (%d: a Penthouse's one side, a Residence's both), no panel "
       "left (%d), their %d collisions kept" % (_nfr372, _nbal, _ncb372),
       _nfr372 == 43 and _nbal == 0 and _ncb372 >= 35 * 8 + 8 * 16 and _st_tops == {"penthouses": 35, "residences": 8},
       (_nfr372, _nbal, _ncb372, _st_tops))
else:
    ok("glass down the stairs' open sides: %d balustrade panels (a Penthouse's one side, a Residence's both)" % _nbal,
       _nbal >= 35 * 8 + 8 * 16 and _st_tops == {"penthouses": 35, "residences": 8}, (_nbal, _st_tops))
_ledge = []
for h_ in _SRL["homes"]:
    mm = (h_["a0"] + h_["a1"]) / 2.0
    for v_ in (55.0, 57.0, 59.0, 61.0):
        for u_ in [10.4 + 0.1 * k for k in range(32)]:
            x_, y_ = _lxy22(mm, u_, v_)
            th_ = math.degrees(math.atan2(y_ - CY, x_ - CX)) - mm
            th_ = (th_ + 180.0) % 360.0 - 180.0
            if 10.3 < th_ < 14.7 and math.hypot(u_, v_) < 61.85 and \
                    hits((x_, y_, _SRL["levels"][1] - 0.03), lambda n_: n_.endswith("upper floor collision")):
                _ledge.append((h_["id"], round(u_, 1), v_))
ok("no invisible floor over the Staff Residences' stairwells (r21: the upper floor's boxes reached 0.9 m into it)", not _ledge,
   _ledge[:3])

print("== r22: Cloud Nine and the VIP rooms")
_d708b = next((dd for dd in DR if dd["id"] == "D708"), None)
_cnd = (R22.get("cloud_nine") or {}).get("door") or []
_r708 = math.hypot(_d708b["cx"] - CX, _d708b["cy"] - CY) if _d708b else 0.0       # (the layout's doors: design frame)
ok("Cloud Nine's door (D708) between the glass and the club's stage, 2 m clear of each (r21: 0.15 m from the glass)",
   _d708b is not None and _cnd[:2] == [414.1, 415.9] and 414.8 <= _r708 <= 415.2 and
   not any(c["Name"] == "stage collision" and in_obb(c, P(-150.0 + 1.5, 416.5) + (FL + 0.6,)) for c in collisions.values()),
   (_cnd, round(_r708, 2)))
_big = [design(o["Transform"]["Position"]) for o in c_added.values() if o["Name"] == "cloud nine cloud"
        and o["Mesh"]["Path"].endswith(("ballons_a.mesh", "ballons_b.mesh"))]
_nn = []
for i_, a_ in enumerate(_big):
    best = min(math.hypot(a_[0] - b_[0], a_[1] - b_[1]) for j_, b_ in enumerate(_big) if j_ != i_)
    _nn.append(best)
_nn.sort()
ok("Cloud Nine's roof close: %d big clouds 2.0..2.8x, their nearest neighbours %.2f m away on the middle (r21: 740, 1.4..2.2x, "
   "2.4 m)" % (len(_big), _nn[len(_nn) // 2] if _nn else 0), len(_big) >= 900 and _nn and _nn[len(_nn) // 2] <= 2.2)
_VR = (R22.get("vip") or {})
_vsec = _VR.get("sectors") or []
_vbad = []
for s_ in _vsec:
    o_ = s_["out"]
    if sector_at(o_[0], o_[1], o_[2] + 1.0) != "W2C" or not hits_c((o_[0], o_[1], o_[2] - 0.1), lambda n_: n_.endswith("floor collision")):
        _vbad.append((s_["id"], "out point", o_))
    mth = (s_["a0"] + s_["a1"]) / 2.0
    if sector_at(*(P(mth, 287.0) + (CF + 1.0,))) != s_["id"]:
        _vbad.append((s_["id"], "inside"))
ok("the Platinum Room, High Limit and the Private Salon: sectors VP, VH, VS (guard vip), each with a point outside its "
   "door on the aisle to walk a guest back to", [s_["id"] for s_ in _vsec] == ["VP", "VH", "VS"] and
   all(s_["guard"] == "vip" for s_ in _vsec) and not _vbad, _vbad[:3])
_vd = [dd for dd in DR if dd["kind"] == "vip"]
ok("their glass doors D709..D711 (the casino on one side, the room on the other) open for VIP only",
   [dd["id"] for dd in _vd] == ["D709", "D710", "D711"] and all(dd["guard"] == "vip" and dd["glass"] for dd in _vd)
   and sorted(tuple(sorted(dd["sectors"])) for dd in _vd) == sorted([("VP", "W2C"), ("VH", "W2C"), ("VS", "W2C")]),
   [(dd["id"], dd["sectors"], dd["guard"]) for dd in _vd])
_vg = [c for c in c_collisions.values() if c["Name"] == "galleria casino salon glass collision"]
ok("their glass %.1f m high (r20: 3 m), with collision to the top" % _VR.get("glass_h", 0),
   len(_vg) >= 30 and all(abs(box_parts(c)[2] + box_parts(c)[5] - (CF + _VR.get("glass_h", 0))) < 0.05 for c in _vg))
_vc_bad, _vc_n = [], {}
for o in c_added.values():
    if o["Name"] != "galleria casino vip cloud":
        continue
    x_, y_, z_ = design(o["Transform"]["Position"])
    th_, r_ = cth(x_, y_)
    room = next((s_ for s_ in _vsec if s_["a0"] <= th_ <= s_["a1"]), None)
    if room is None or not (room["r0"] - 0.45 < r_ < CRO - 1.04) or not (CF + _VR.get("glass_h", 0) - 0.6 < z_ <= _VR["cloud_ceiling"] + 0.01):
        _vc_bad.append((round(th_, 2), round(r_, 2), round(z_ - CF, 2)))
    else:
        _vc_n[room["id"]] = _vc_n.get(room["id"], 0) + 1
ok("a roof of balloon clouds over each (%s), inside its glass, down to the glass's top" % _vc_n,
   set(_vc_n) == {"VP", "VH", "VS"} and min(_vc_n.values()) >= 300 and not _vc_bad, _vc_bad[:3])
_vch = [z_["title"] for z_ in CZ if z_["kind"] in ("vip", "highlimit", "salon") and z_["furniture"].get("chandeliers")]
ok("no chandelier in the VIP rooms: the clouds are their roof", not _vch, _vch)

# ============================================================================================== r23
# The owner (2026-11-17): "add snakes and iguanas to the terrarium that move  around add real pond water and waterfall".
print("== r23: the Terrarium's animals")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator"))
import terrarium_lib as _TL  # noqa: E402
_WL = (L.get("r23") or {}).get("wildlife") or {}
_sn23, _ig23 = _WL.get("snakes") or [], _WL.get("iguanas") or []
ok("the layout has the Terrarium's animals: S1 a python, S2 and S3 boas, iguanas I1..I4",
   [(s_["id"], s_["species"]) for s_ in _sn23] == [("S1", "python"), ("S2", "boa"), ("S3", "boa")] and
   [i_["id"] for i_ in _ig23] == ["I1", "I2", "I3", "I4"], ([s_["id"] for s_ in _sn23], [i_["id"] for i_ in _ig23]))
# the map the build read: every obstacle the world's Terrarium has (by its collision's name), no stale one
_TA0, _TA1 = -30.0, -3.0
_FL23 = _WL.get("floor", 0.0)
_wobst = []
for c in collisions.values():
    rad_ = _TL.obstacle_radius(c.get("Name"), c["Shapes"][0]["HalfExtents"] if c.get("Shapes") else None)
    if rad_ is None:
        continue
    x_, y_, z_ = design(c["Transform"]["Position"])
    th_, r_ = math.degrees(math.atan2(y_ - CY, x_ - CX)), math.hypot(x_ - CX, y_ - CY)
    if _TA0 - 1.5 <= th_ <= _TA1 + 1.5 and 412.0 - 1.5 <= r_ <= 437.0 + 1.5 and _FL23 - 2.0 <= z_ <= _FL23 + 12.0:
        _wobst.append((round(th_, 3), round(r_, 2), c["Name"], rad_))
for o in added.values():
    if o.get("Name") in _TL.LAMPS:
        x_, y_, z_ = design(o["Transform"]["Position"])
        th_, r_ = math.degrees(math.atan2(y_ - CY, x_ - CX)), math.hypot(x_ - CX, y_ - CY)
        if _TA0 - 1.5 <= th_ <= _TA1 + 1.5 and 412.0 - 1.5 <= r_ <= 437.0 + 1.5 and _FL23 - 2.0 <= z_ <= _FL23 + 12.0:
            _wobst.append((round(th_, 3), round(r_, 2), o["Name"], _TL.LAMP_RADIUS))
_mobst = [(o_[0], o_[1], o_[3], o_[2]) for o_ in (_WL.get("map") or {}).get("obstacles", [])]
_unmatched = list(_mobst)
_missing = []
for w_ in _wobst:
    # (r44: a sofa's box is its back now, and a lower one under the seat in the Sky Port's project: the map keeps to the whole sofa)
    _sofa23 = "sofa collision" in w_[2]
    m_ = next((m_ for m_ in _unmatched if m_[2] == w_[2] and (
        (_sofa23 and math.hypot(math.radians(m_[0] - w_[0]) * w_[1], m_[1] - w_[1]) < 0.7 and m_[3] >= w_[3] - 0.002) or
        (abs(m_[0] - w_[0]) < 0.01 and abs(m_[1] - w_[1]) < 0.02 and abs(m_[3] - w_[3]) < 0.002))), None)
    if m_ is None:
        _missing.append(w_)
    else:
        _unmatched.remove(m_)
ok("the animals' map holds every obstacle standing in the Terrarium (%d: trunks, palms, bins, poles, the banks' rocks, the "
   "stones, the waterfall's cliff, the lounge, lamps), and nothing else" % len(_wobst), not _missing and not _unmatched and len(_wobst) >= 200,
   (len(_wobst), len(_mobst), _missing[:2], _unmatched[:2]))
_rt23 = {}
for s_ in _sn23:
    _rt23[s_["id"]] = {"kind": "snake", "points": s_["points"], "body": s_["body"], "walk": s_.get("walk", False)}
for i_ in _ig23:
    _rt23[i_["id"]] = {"kind": "iguana", "points": i_["points"], "walk": i_.get("walk", False)}
_chk23 = _TL.check_all(_TL.Map(_WL["map"]), _rt23) if _WL.get("map") else {}
_bad23 = {n_: v_[2][:2] for n_, v_ in _chk23.items() if v_[2]}
ok("every route clear: snakes' heads and bodies off the ponds, the palms, the trunks, the lamps (and the walk but S3), "
   "their bodies close to their curves; iguanas' legs clear; the snakes %.1f m apart, iguanas %.1f m off their loops"
   % (_TL.SNAKE_APART, _TL.IGUANA_APART), len(_chk23) == 7 and not _bad23, _bad23)
_sp_sep = []
for s_ in _sn23:
    pts_ = [_TL.xy(th_, r_) for th_, r_ in s_["points"]]
    segs_ = [math.hypot(pts_[i][0] - pts_[i - 1][0], pts_[i][1] - pts_[i - 1][1]) for i in range(len(pts_))]
    _sp_sep.append((s_["id"], round(min(segs_), 3), round(max(segs_), 3), len(pts_)))
ok("the snakes' loops every 0.5 m (%s)" % ", ".join("%s %d points" % (a_, n_) for a_, _, _, n_ in _sp_sep),
   all(0.45 <= lo_ and hi_ <= 0.55 and n_ >= 40 for _, lo_, hi_, n_ in _sp_sep), _sp_sep)
ok("only S3 crosses the walk; the iguanas keep off it", [s_["id"] for s_ in _sn23 if s_.get("walk")] == ["S3"] and
   not any(i_.get("walk") for i_ in _ig23))
# the frames: 12 per species from the custom library, placed once out of sight under the far garden
_snk_ids = {k_: v_ for k_, v_ in ids15["meshes"].items() if k_.startswith("cp_snake_")}
_frame_paths = {}
for sp_ in ("python", "boa"):
    _frame_paths[sp_] = ["ncwe\\custom\\%s\\%s.mesh" % ((_snk_ids.get("cp_snake_%s_%d" % (sp_, k_)),) * 2) for k_ in range(12)]
ok("models/ids.json has the 24 snake frames (cp_snake_python_0..11, cp_snake_boa_0..11)", len(_snk_ids) == 24 and
   all(("cp_snake_%s_%d" % (sp_, k_)) in _snk_ids for sp_ in ("python", "boa") for k_ in range(12)), sorted(_snk_ids)[:5])
ok("each snake's frames in the layout are its species' 12 frames, in order",
   all(s_["frames"] == _frame_paths[s_["species"]] for s_ in _sn23), [s_["id"] for s_ in _sn23 if s_["frames"] != _frame_paths[s_["species"]]])
_hid = [o for o in added.values() if o.get("Name", "").startswith("terrarium snake frame")]
_hid_paths = sorted(o["Mesh"]["Path"] for o in _hid)
_hid_bad = []
for o in _hid:
    x_, y_, z_ = design(o["Transform"]["Position"])
    th_ = math.degrees(math.atan2(y_ - CY, x_ - CX))
    if abs(z_ - (_FL23 - 3.0)) > 0.01 or not (-6.0 <= th_ <= -4.0):
        _hid_bad.append((round(th_, 2), round(z_ - _FL23, 2)))
ok("the 24 frames placed once each, 3 m under the far garden (out of sight: the package carries what the project places)",
   _hid_paths == sorted(_frame_paths["python"] + _frame_paths["boa"]) and not _hid_bad, (len(_hid), _hid_bad[:3]))
_zone = _WL.get("zone") or {}
_l6 = next((s_ for s_ in L["sectors"] if s_["id"] == "L6"), {})
ok("they come out within 3 deg / 6 m / 4 m of the Terrarium (sector L6) and go beyond 5 deg / 10 m / 6 m",
   all(_zone.get(k_) == _l6.get(k_) for k_ in ("a0", "a1", "r0", "r1", "z0", "z1")) and _zone.get("near") == [3.0, 6.0, 4.0] and
   _zone.get("far") == [5.0, 10.0, 6.0], _zone)
ok("the snakes' pace: 0.15..0.4 m/s, still for a third of each cycle at most; chords from the frames (python 2.23 m, boa 1.58 m)",
   all(0.15 <= s_["speed"] <= 0.4 and 0 < s_["rest"] <= s_["cycle"] / 2.5 for s_ in _sn23) and
   all(abs(s_["chord"] - (2.234 if s_["species"] == "python" else 1.582)) < 0.01 and abs(s_["body"] - s_["chord"]) <= 0.05 for s_ in _sn23),
   [(s_["id"], s_["speed"], s_["rest"], s_["cycle"], s_["chord"], s_["body"]) for s_ in _sn23])
ok("the iguanas: darts of 0.5..2.4 m at 1.5..2.5 m/s, pauses of 1..7 s, a bask of 10..35 s every 6..8 darts",
   all(0.5 <= i_["hop"][0] < i_["hop"][1] <= 2.4 and 1.5 <= i_["dart"] <= 2.5 and 1.0 <= i_["pause"][0] < i_["pause"][1] <= 7.0 and
       10.0 <= i_["bask"][0] < i_["bask"][1] <= 35.0 and 6 <= i_["bask_every"] <= 8 for i_ in _ig23),
   [(i_["id"], i_["hop"], i_["dart"], i_["pause"], i_["bask"], i_["bask_every"]) for i_ in _ig23])
ok("the iguanas have their model: the game's iguana (.ent), checked in NCWE Studio",
   all(isinstance(i_.get("model"), str) and i_["model"].endswith(".ent") for i_ in _ig23), [i_.get("model") for i_ in _ig23])

print("== r23: the Terrarium's ponds and waterfall")
import waterfall_cliff as _WF  # noqa: E402
_W23 = FL - 0.05
_PONDS23 = (_WL.get("map") or {}).get("ponds", [])


def _pol23(x, y):
    return math.degrees(math.atan2(y - CY, x - CX)), math.hypot(x - CX, y - CY)


def _inp23(th, r, m=0.0):
    return any(a_ - m <= th <= b_ + m and c_ - m <= r <= d_ + m for a_, b_, c_, d_ in _PONDS23)


def _terr23(o, top=24.0):
    x_, y_, z_ = design(o["Transform"]["Position"])
    th_, r_ = _pol23(x_, y_)
    return -31.5 <= th_ <= -1.5 and 410.5 <= r_ <= 438.5 and FL - 3.5 <= z_ <= FL + top


def _qq23(o):
    q = o["Transform"]["Rotation"]
    return (0.0, 0.0, 0.0, 1.0) if q.get("IsIdentity") else (q["X"], q["Y"], q["Z"], q["W"])


def _yaw23(o):
    q = _qq23(o)
    return math.degrees(2.0 * math.atan2(q[2], q[3]))


_AR_FLOOR = "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_floor_a_l600.mesh"
_tm23 = [o for o in added.values() if _terr23(o)]
_beds23 = [o for o in _tm23 if o["Name"] == "terrarium pond bed"]
_banks23 = [o for o in _tm23 if o["Name"] == "terrarium pond side"]
ok("31 dark pond beds and 64 dark banks (the garden's own matte floor): no tiled pool bed or wall left in the Terrarium",
   len(_beds23) == 31 and len(_banks23) == 64 and
   all(o["Mesh"]["Path"] == _AR_FLOOR and o["Mesh"]["Appearance"] == "matte" for o in _beds23 + _banks23) and
   not any("\\pool\\pool_a_" in o["Mesh"]["Path"] for o in _tm23), (len(_beds23), len(_banks23)))
_bed_bad = []
for o in _beds23:
    S_ = o["Transform"]["Scale"]
    x0_, y0_, z0_ = design(o["Transform"]["Position"])
    c_ = q_rotate(_qq23(o), (-3.0 * S_["X"], -3.0 * S_["Y"], 0.0))
    if not _inp23(*_pol23(x0_ + c_[0], y0_ + c_[1])) or abs(z0_ + 0.003 - (FL - 0.55)) > 0.002:
        _bed_bad.append((round(z0_ - FL, 3),) + tuple(round(v_, 2) for v_ in _pol23(x0_ + c_[0], y0_ + c_[1])))
ok("each bed lies in its pond cell, 0.55 m under the garden", not _bed_bad, _bed_bad[:3])
_bank_bad = []
for o in _banks23:
    S_ = o["Transform"]["Scale"]
    x0_, y0_, z0_ = design(o["Transform"]["Position"])
    q_ = _qq23(o)
    c_ = q_rotate(q_, (-3.0 * S_["X"], -3.0 * S_["Y"], 0.0))
    n_ = q_rotate(q_, (0.0, 0.0, 1.0))
    cx_, cy_ = x0_ + c_[0], y0_ + c_[1]
    fr_ = _pol23(cx_ + 0.3 * n_[0], cy_ + 0.3 * n_[1])
    bk_ = _pol23(cx_ - 0.3 * n_[0], cy_ - 0.3 * n_[1])
    if abs(n_[2]) > 1e-3 or not _inp23(*fr_) or _inp23(*bk_) or abs(z0_ - (FL - 0.55)) > 0.01 or abs(z0_ + 6.0 * S_["X"] - FL) > 0.01:
        _bank_bad.append((round(n_[2], 3), [round(v_, 2) for v_ in fr_], [round(v_, 2) for v_ in bk_], round(z0_ - FL, 3)))
ok("every bank stands on edge from the pond's bed up to the garden's floor, its face to the water", not _bank_bad, _bank_bad[:3])
_pl23 = []
for e in elements.values():
    if e["Properties"].get("Kind") == 0 and _terr23(e):
        x_, y_, z_ = design(e["Transform"]["Position"])
        if z_ < FL - 0.05 and _inp23(*_pol23(x_, y_)):
            _pl23.append(e["Name"])
ok("no light under the ponds' water (r6's teal pool lights are gone)",
   not _pl23 and not any(e["Name"] == "terrarium pond light" for e in elements.values()), _pl23[:3])
_ROCKS23 = [o for o in _tm23 if o["Mesh"]["Path"].startswith("base\\environment\\terrain\\desert_rocks_set_a\\")]
_er23 = [o for o in _ROCKS23 if o["Name"] == "pond edge rock"]
_st23 = [o for o in _ROCKS23 if o["Name"] == "pond stone"]
_cl23 = [o for o in _ROCKS23 if o["Name"].startswith("waterfall")]
ok("the game's jungle rocks (desert_rocks_set_a, look 'jungle'): %d along the banks, %d stones out in the water, %d in the "
   "waterfall's cliff" % (len(_er23), len(_st23), len(_cl23)),
   len(_er23) >= 80 and len(_st23) >= 8 and len(_cl23) >= 50 and len(_ROCKS23) == len(_er23) + len(_st23) + len(_cl23) and
   all(o["Mesh"]["Appearance"] == "jungle" for o in _ROCKS23), (len(_er23), len(_st23), len(_cl23)))


def _rkind23(o):
    return o["Mesh"]["Path"].split("\\")[-1][len("desert_rocks_set_a_"):-5]


_half23 = []
for o in _er23 + _st23:
    z_ = design(o["Transform"]["Position"])[2]
    top_ = z_ + _WF.LB[_rkind23(o)][1][2] * o["Transform"]["Scale"]["X"] * 0.9
    if not (z_ < _W23 < top_):
        _half23.append((o["Name"], round(z_ - _W23, 2), round(top_ - _W23, 2)))
ok("the banks' rocks and the stones stand half in the water", not _half23, _half23[:3])
_rc23 = [c for c in collisions.values() if c["Name"] in ("pond edge rock collision", "pond stone collision") and _terr23(c)]
ok("a collision for each of them (players bump into them; the animals keep off them by it)",
   len(_rc23) == len(_er23) + len(_st23), (len(_rc23), len(_er23) + len(_st23)))
_glass23 = []
for o in _er23:
    x_, y_, _ = design(o["Transform"]["Position"])
    th_, r_ = _pol23(x_, y_)
    (lx0_, ly0_, _), (lx1_, ly1_, _) = _WF.LB[_rkind23(o)]
    reach_ = math.hypot(lx1_ - lx0_, ly1_ - ly0_) * o["Transform"]["Scale"]["X"] / 2.0
    if r_ < 415.0 and r_ - reach_ < 411.98:
        _glass23.append((round(th_, 2), round(r_, 2), round(reach_, 2)))
ok("no rock reaches through the glass (those by it lie wholly in the water)", not _glass23, _glass23[:3])
_pp23 = [o for o in _tm23 if o["Name"] == "pond bank plant"]
_ppbad = []
for o in _pp23:
    th_, r_ = _pol23(*design(o["Transform"]["Position"])[:2])
    if _inp23(th_, r_) or 421.0 <= r_ <= 428.0:
        _ppbad.append((round(th_, 2), round(r_, 2)))
ok("%d plants on the banks' garden side leaning over the water, none in it or on the walk" % len(_pp23),
   len(_pp23) >= 30 and not _ppbad, _ppbad[:3])
_fish23 = [e for e in elements.values() if e["Name"] == "pond fish"]
ok("5 rings of the game's aquarium fish just under the ponds' water",
   len(_fish23) == 5 and all(e["Properties"].get("Resource", "").endswith("fish_in_tank_color_medium.ent") and
                             _inp23(*_pol23(*design(e["Transform"]["Position"])[:2])) and
                             abs(design(e["Transform"]["Position"])[2] - (FL - 0.555)) < 0.002 for e in _fish23), len(_fish23))
_oldwf23 = [o["Name"] for o in _tm23 if "int_combat_tower_waterfall" in o["Mesh"]["Path"] or o["Name"] == "waterfall rock"]
ok("the old waterfall is gone (the scaled-down combat zone sheet and its three rocks)",
   not _oldwf23 and not any(c["Name"] == "waterfall rock collision" for c in collisions.values()), _oldwf23)
_fx23 = {}
for e in elements.values():
    res_ = e["Properties"].get("Resource") or ""
    if e["Properties"].get("Kind") == 1 and "\\q113\\waterfall\\" in res_:
        _fx23.setdefault(res_, []).append(e)
ok("the game's Arasaka Tower jungle waterfall: the fall, its foam and the surface it lands on (once each)",
   sorted(_fx23) == sorted([_WF.FALL, _WF.FOAM, _WF.SURFACE]) and all(len(v_) == 1 for v_ in _fx23.values()), sorted(_fx23))
if sorted(_fx23) == sorted([_WF.FALL, _WF.FOAM, _WF.SURFACE]):
    _top, _foam, _surf = (_fx23[k_][0] for k_ in (_WF.FALL, _WF.FOAM, _WF.SURFACE))
    t_, f_, s_ = (design(e["Transform"]["Position"]) for e in (_top, _foam, _surf))
    ty_ = math.radians(_yaw23(_top))
    X_ = (math.cos(ty_), math.sin(ty_))
    Y_ = (-X_[1], X_[0])
    dx_, dy_, dz_ = s_[0] - t_[0], s_[1] - t_[1], s_[2] - t_[2]
    lx_, ly_ = dx_ * X_[0] + dy_ * X_[1], dx_ * Y_[0] + dy_ * Y_[1]
    turn_ = (_yaw23(_surf) - _yaw23(_top) + 180.0) % 360.0 - 180.0
    ok("...set as in the tower: the fall and its foam together on the lip, 18.75 m over the water; the surface on the water "
       "6.51 m along the fall's -X and 1.14 m along its -Y, turned 15.76 deg",
       max(abs(a_ - b_) for a_, b_ in zip(t_, f_)) < 1e-3 and abs(_yaw23(_top) - _yaw23(_foam)) < 0.01 and
       abs(t_[2] - (_W23 + 18.75)) < 0.005 and abs(s_[2] - _W23) < 0.005 and abs(lx_ + 6.51) < 0.01 and abs(ly_ + 1.14) < 0.01
       and abs(dz_ + 18.75) < 0.005 and abs(turn_ - 15.76) < 0.02, (round(lx_, 3), round(ly_, 3), round(dz_, 3), round(turn_, 2)))
    _in_ = (-math.cos(math.radians(_WF.THW)), -math.sin(math.radians(_WF.THW)))
    _lip = _pol23(t_[0], t_[1])
    _land = _pol23(s_[0], s_[1])
    ok("the fall pours away from the outer wall (its lip %.2f m off it) and lands in the rock pool (r %.2f), %.1f m clear of the "
       "walk" % (437.0 - _lip[1], _land[1], _land[1] - 427.5),
       -(X_[0] * _in_[0] + X_[1] * _in_[1]) > 0.999 and 0.5 <= 437.0 - _lip[1] <= 1.5 and abs(_lip[0] - _WF.THW) < 0.01 and
       _inp23(*_land) and _land[1] - 427.5 >= 1.5 and -9.0 < _land[0] < -6.0, (_lip, _land))
_cc23 = [c for c in collisions.values() if c["Name"] == "waterfall cliff rock collision"]
_ccbad = []
for c in _cc23:
    cx_, cy_, cz_ = design(c["Transform"]["Position"])
    h_ = c["Shapes"][0]["HalfExtents"]
    cy0_ = math.radians(_yaw23(c))
    for sx_ in (-1, 1):
        for sy_ in (-1, 1):
            px_ = cx_ + sx_ * h_["X"] * math.cos(cy0_) - sy_ * h_["Y"] * math.sin(cy0_)
            py_ = cy_ + sx_ * h_["X"] * math.sin(cy0_) + sy_ * h_["Y"] * math.cos(cy0_)
            th_, r_ = _pol23(px_, py_)
            if not (-9.0 <= th_ <= -6.0 and 427.5 <= r_ <= 437.3):
                _ccbad.append((round(th_, 2), round(r_, 2)))
    if cz_ - h_["Z"] < FL - 0.7 or cz_ + h_["Z"] > FL + 22.0:
        _ccbad.append(("z", round(cz_ - h_["Z"] - FL, 2), round(cz_ + h_["Z"] - FL, 2)))
ok("the cliff's collision: %d boxes inside it, all within the rock pool's cells, floor to ceiling" % len(_cc23),
   len(_cc23) >= 20 and not _ccbad, _ccbad[:4])
_clbad = []
for o in _cl23:
    x_, y_, z_ = design(o["Transform"]["Position"])
    th_, r_ = _pol23(x_, y_)
    mn_, mx_ = world_aabb(o, *_WF.LB[_rkind23(o)])
    if not (-9.3 <= th_ <= -5.7 and 426.5 <= r_ <= 437.0) or mx_[2] > FL + 22.6 or z_ < FL - 3.0:
        _clbad.append((o["Name"], round(th_, 2), round(r_, 2), round(mx_[2] - FL, 2)))
ok("the cliff's rocks stand over the rock pool against the wall, none above the ceiling", not _clbad, _clbad[:3])
_snd23 = [e for e in elements.values() if e["Properties"].get("Kind") == 3 and _terr23(e)]
_ev23 = sorted(e["Properties"].get("SoundEvent") for e in _snd23)
_want23 = sorted(["amb_g_fx_water_deco_waterfall_03_slurry_dark_close", "amb_g_fx_water_deco_waterfall_02_slurry_bright_close"] +
                 ["amb_q113_arasaka_tower_jungle_bird_rnd_01"] * 3)
ok("sound: the game's waterfall emitters at the fall's foot (its roar 30 m, the splash 15 m), the tower jungle's birds over the "
   "canopy (3, 50 m): copies of the game's nodes, their sectors project sources",
   _ev23 == _want23 and all((e.get("Template") or {}).get("NodeType") == "worldStaticSoundEmitterNode" and
                            str(e["Template"]["Sector"]["Hash"]) in (d.get("Sources") or {}) and e["Template"]["ExpectedNodes"] > 0
                            for e in _snd23), _ev23)
_wfl = (L.get("r23") or {}).get("waterfall") or {}
_pdl = (L.get("r23") or {}).get("ponds") or {}
ok("the layout records the ponds and the waterfall (r23.ponds, r23.waterfall)",
   _pdl.get("water") == 31 and abs(_pdl.get("water_z", 0) - _W23) < 1e-6 and _pdl.get("water_scale_z") == 0.1 and
   _wfl.get("theta") == _WF.THW and sorted(_wfl.get("effects", [])) == sorted(x_.split("\\")[-1] for x_ in (_WF.FALL, _WF.FOAM, _WF.SURFACE)),
   (_pdl, _wfl))

# ============================================================================================== r24
# The owner (2026-11-18): "add some accent and strip lights throughout the palace" -- per-area colours, on the floor
# edges and on the bars, counters and stairs (with the railings), a subtle glow. The strips are a project of their own
# (world/crystal_palace_lights.ncwe, the resource crystal_palace_lights), planned by generator/lights24.py from the
# palace's and the casino's walls, collision boxes, counters and treads.
print("== r24: the accent strips")
import re  # noqa: E402
import hashlib  # noqa: E402
import lights24 as _L24  # noqa: E402
_R24 = L.get("r24") or {}
_LP24 = os.path.join(os.path.dirname(os.path.abspath(world_path)), _R24.get("file") or "crystal_palace_lights.ncwe")
ld = _load(_LP24) if os.path.exists(_LP24) else None
ok("the layout records the strips (r24) and their project is there (%s)" % _R24.get("file"),
   bool(_R24) and ld is not None and _R24.get("mesh") == _L24.STRIP and _R24.get("looks") == _L24.LOOK, _LP24)
if ld is not None:
    # (r36: the project also carries the palace's speakers -- checked with r36; these checks are the strips')
    # (r37: and the doors' portals and the storefronts' frames, with their collision: checked with r37)
    # (r45: and the animated adverts and the neon signs: checked with r45)
    l_added = {k_: v_ for k_, v_ in ld["Changes"]["Added"].items() if not (v_.get("Name") or "").startswith("palace speaker")
               and not (v_.get("Name") or "").endswith("(r37)") and k_ not in _R45["lights"]["Added"]}
    l_elements = {k_: v_ for k_, v_ in ld["Changes"]["Elements"].items() if k_ not in _R45["lights"]["Elements"]}
    _size24 = os.path.getsize(_LP24)
    _SG28 = sum(((L.get("r28") or {}).get("strips_gone") or {}).values())    # r28: the square deck's and gangway's floor lines
    _NG28C = ((R28C.get("strips") or {}).get("net_gone") or {})              # r28c: lines cut back round the West Lift
    _SG28C = sum(_NG28C.values())
    _NG36M = dict(((((L.get("r20") or {}).get("ring_l") or {}).get("medbay36") or {}).get("strips") or {}).get("net_gone") or {})
    for k_, v_ in ((((((L.get("r20") or {}).get("ring_l") or {}).get("core36") or {}).get("strips") or {}).get("net_gone")) or {}).items():
        _NG36M[k_] = _NG36M.get(k_, 0) + v_                                  # r36: and round the Palace Core's lift
    _SG36M = sum(_NG36M.values())                                            # r36: lines cut back out of the Medbay's rooms
    ok("the project: \"Crystal Palace - Accent Lights\", %d strips and %d glows as the layout says, no collision (but r37's "
       "door portals'), "
       "%.2f MiB" % (len(l_added), len(l_elements), _size24 / 1048576.0),
       ld.get("Name") == "Crystal Palace - Accent Lights" and ld.get("Id") == "5b1c0f6e-24a1-4c7d-9e3b-1d2f3a4b5c24" and
       len(l_added) == _R24.get("strips") - _SG28 - _SG28C - _SG36M and len(l_elements) == _R24.get("lights") and
       not [c_ for c_ in ld["Changes"]["Collisions"].values() if not (c_.get("Name") or "").endswith("(r37)")]
       and _size24 < 64 * 1048576 and not ld["Changes"]["Modified"],
       (len(l_added), len(l_elements), _R24.get("strips"), _SG28, _SG28C, _SG36M, _R24.get("lights")))

    def _strip24(v):
        """(position, tangent, normal: the strip's face, length) of a strip: its pivot at the back, local X along it."""
        t_ = v["Transform"]
        q_ = t_["Rotation"]
        a_ = 2.0 * math.atan2(q_.get("Z", 0.0), q_.get("W", 1.0))
        p_ = (t_["Position"]["X"], t_["Position"]["Y"], t_["Position"]["Z"])
        return p_, (math.cos(a_), math.sin(a_)), (-math.sin(a_), math.cos(a_)), t_["Scale"]["X"] * _L24.STRIP_L

    _KIND24 = {"accent floor line": "floor edges", "accent counter line": "counters", "accent step line": "stairs",
               "accent rail line": "railings"}
    _bad24, _kinds24 = [], {}
    for v in l_added.values():
        t_ = v["Transform"]
        q_, s_ = t_["Rotation"], t_["Scale"]
        _, _, _, len_ = _strip24(v)
        _kinds24[_KIND24.get(v.get("Name"))] = _kinds24.get(_KIND24.get(v.get("Name")), 0) + 1
        if (v.get("Mesh") or {}).get("Path") != _L24.STRIP or v["Mesh"].get("Appearance") not in _L24.LOOK.values() or \
                abs(q_.get("X", 0.0)) > 1e-6 or abs(q_.get("Y", 0.0)) > 1e-6 or s_["Y"] != 1.0 or s_["Z"] != 1.0 or \
                not (0.45 <= len_ <= _L24.MAX_PIECE + 0.01) or v.get("Name") not in _KIND24:
            _bad24.append((v.get("Name"), v["Mesh"].get("Appearance"), round(len_, 3)))
    ok("every strip is the Orbitron font's thin neon line in one of the ten subdued looks, upright, stretched along its "
       "length only (0.45..12 m): floor lines %d, counter lines %d, step lines %d, rail lines %d" % tuple(
           _kinds24.get(k_, 0) for k_ in ("floor edges", "counters", "stairs", "railings")),
       not _bad24 and _kinds24 == {k_: v_ - (_SG28 if k_ == "floor edges" else 0) - _NG28C.get(k_, 0) - _NG36M.get(k_, 0)
                                   for k_, v_ in (_R24.get("by_kind") or {}).items() if v_}, _bad24[:4] or _kinds24)

    # colours: each strip in its area's folder, in that area's colour (the casinos' bars magenta, the mansions' themes)
    _fold24 = {f_["Id"]: f_["Name"] for f_ in ld["Changes"]["Outliner"]["Folders"].values()}
    _ent24 = ld["Changes"]["Outliner"]["Entries"]
    _col_of_look = {v_: k_ for k_, v_ in _L24.LOOK.items()}
    _badc = []
    _areas24 = set()
    for oid, v in list(l_added.items()) + list(l_elements.items()):
        fn_ = _fold24.get((_ent24.get(oid) or {}).get("Folder"), "")
        m_ = re.match(r"^CP (\S+) (.*) - accent lights \(r24\)$", fn_)
        if not m_:
            _badc.append((v.get("Name"), fn_))
            continue
        sid_ = m_.group(1)
        _areas24.add(sid_)
        tm_ = re.search(r"\(([^)]+)\)$", m_.group(2))
        want_ = _L24.AREA.get(sid_) or (_L24.THEME.get(tm_.group(1)) if tm_ and re.match(r"^(PH|SR)\d+$", sid_) else None)
        if v.get("Name") == "accent counter line" and sid_ in _L24.GOLD_AREAS or \
                v.get("Name") == "accent counter glow" and sid_ in _L24.GOLD_AREAS:
            want_ = "magenta"
        if "Mesh" in v:
            got_ = _col_of_look.get(v["Mesh"].get("Appearance"))
        else:
            c_ = v["Properties"]["Color"]
            got_ = next((k_ for k_, rgb_ in _L24.RGB.items() if max(abs(c_["X"] - rgb_[0]), abs(c_["Y"] - rgb_[1]),
                                                                     abs(c_["Z"] - rgb_[2])) < 1e-6), None)
        if want_ is None or got_ != want_:
            _badc.append((v.get("Name"), sid_, want_, got_))
    # (r36: the project's other folders are the speakers', one a sector: "CP <sector> <name> - speakers (r36)")
    _accf24 = [f_ for f_ in ld["Changes"]["Outliner"]["Folders"].values()
               if re.match(r"^CP (\S+) (.*) - accent lights \(r24\)$", f_["Name"])]
    _othf24 = [f_["Name"] for f_ in ld["Changes"]["Outliner"]["Folders"].values()
               if not re.match(r"^CP (\S+) (.*) - (accent lights \(r24\)|speakers \(r36\))$", f_["Name"])
               and f_["Name"] not in ("CP Door portals (r37)", "CP Storefront frames (r37)")]
    ok("every strip and glow in its area's folder and colour (%d areas: walkways cyan, casinos gold with magenta bars, "
       "club magenta, lounges violet, Terrarium and Sky Garden green, Snow Realm ice blue, Arms Market and Core red, "
       "Food Hall and hotel warm, resort and Medbay teal, staff blue, mansions their theme)" % len(_areas24),
       not _badc and len(_areas24) == len(_accf24) and not _othf24, (_badc[:4], len(_areas24), len(_accf24), _othf24[:4]))

    # what the strips stand on and against: the palace's and the casino's walls, floors, counters, treads and railings
    _boxes24 = []
    for c in list(collisions.values()) + list(c_collisions.values()) + list(s_collisions.values()):
        b_ = _L24.box_of(c)
        if b_ is not None:
            _boxes24.append(b_)
    _gb24 = _L24.Grid(8.0)
    for b_ in _boxes24:
        _gb24.add(b_, b_.aabb())

    def _boxes_at24(x, y, z, pred, pad=0.0):
        return [b_ for b_ in _gb24.near(x - 0.05, y - 0.05, x + 0.05, y + 0.05) if pred(b_) and b_.contains(x, y, z, pad)]

    def _meshes24(paths, name_re=None):
        out_ = []
        for v in list(added.values()) + list(c_added.values()) + list(s_added.values()):
            m_ = v.get("Mesh")
            if not m_ or m_["Path"] not in paths or (name_re is not None and not name_re.search(v.get("Name") or "")):
                continue
            t_ = v["Transform"]
            q_, s_ = t_["Rotation"], t_["Scale"]
            out_.append((v.get("Name") or "", m_["Path"], (t_["Position"]["X"], t_["Position"]["Y"], t_["Position"]["Z"]),
                         (q_.get("X", 0.0), q_.get("Y", 0.0), q_.get("Z", 0.0), q_.get("W", 1.0)),
                         (s_["X"], s_["Y"], s_["Z"])))
        return out_

    # the walls' and glass walls' bodies (WALL_ASSETS: the panel at its front plane, the glass's frame its whole depth)
    _gw24 = _L24.Grid(8.0)
    if _SHAFT_PATH37:                         # r37: the lifts' shafts' plain panel: the wall module's box and face
        _L24.WALL_ASSETS[_SHAFT_PATH37] = _L24.WALL_ASSETS["base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\" + _AR_WALL_END]
    for name_, path_, pos_, q_, sc_ in _meshes24(_L24.WALL_ASSETS):
        yaw_ = _L24.yaw_of(q_)
        if yaw_ is None:
            continue
        mn_, mx_, yf_, yb_ = _L24.WALL_ASSETS[path_]
        y0_, y1_ = min(yf_, yb_) * sc_[1], max(yf_, yb_) * sc_[1]
        cl_, cw_ = (mn_[0] + mx_[0]) / 2.0 * sc_[0], (y0_ + y1_) / 2.0
        c_ = _L24.rot(cl_, cw_, yaw_)
        body_ = _L24.Box(name_, (pos_[0] + c_[0], pos_[1] + c_[1], pos_[2] + (mn_[2] + mx_[2]) / 2.0 * sc_[2]), yaw_,
                         ((mx_[0] - mn_[0]) / 2.0 * sc_[0], max(0.01, (y1_ - y0_) / 2.0), (mx_[2] - mn_[2]) / 2.0 * sc_[2]))
        _gw24.add(body_, body_.aabb())

    def _in_wall24(x, y, z):
        return any(b_.contains(x, y, z, 0.012) for b_ in _gw24.near(x - 0.05, y - 0.05, x + 0.05, y + 0.05))

    # the counters as lit: their measured meshes, and the collision boxes of counters of other meshes
    _cm24 = []
    for name_, path_, pos_, q_, sc_ in _meshes24(_L24.COUNTER_ASSETS, _L24.COUNTER_MESH_RE):
        if _L24.COUNTER_MESH_NOT.search(name_) or _L24.yaw_of(q_) is None:
            continue
        (x0_, y0_, z0_), (x1_, y1_, z1_) = _L24.COUNTER_ASSETS[path_]
        yaw_ = _L24.yaw_of(q_)
        c_ = _L24.rot((x0_ + x1_) / 2.0 * sc_[0], (y0_ + y1_) / 2.0 * sc_[1], yaw_)
        _cm24.append(_L24.Box(name_, (pos_[0] + c_[0], pos_[1] + c_[1], pos_[2] + (z0_ + z1_) / 2.0 * sc_[2]), yaw_,
                              ((x1_ - x0_) / 2.0 * sc_[0], (y1_ - y0_) / 2.0 * sc_[1], (z1_ - z0_) / 2.0 * sc_[2])))
    _cb24 = [b_ for b_ in _boxes24 if _L24.COUNTER_RE.search(b_.name) and not _L24.COUNTER_NOT.search(b_.name)
             and b_.hz >= 0.3 and not any(_L24.boxes_touch(b_, m_) for m_ in _cm24 if abs(m_.cx - b_.cx) < 40 and
                                          abs(m_.cy - b_.cy) < 40)]
    _gc24 = _L24.Grid(4.0)
    for b_ in _cm24 + _cb24:
        _gc24.add(b_, b_.aabb())
    _tr24 = []
    for name_, path_, pos_, q_, sc_ in _meshes24(_L24.TREAD_ASSETS, _L24.TREAD_RE):
        yaw_ = _L24.yaw_of(q_)
        if yaw_ is None:
            continue
        (x0_, y0_), (x1_, y1_), zt_ = _L24.TREAD_ASSETS[path_]
        c_ = _L24.rot((x0_ + x1_) / 2.0 * sc_[0], (y0_ + y1_) / 2.0 * sc_[1], yaw_)
        _tr24.append(_L24.Box(name_, (pos_[0] + c_[0], pos_[1] + c_[1], pos_[2] + zt_ * sc_[2] - 0.05), yaw_,
                              (abs(x1_ - x0_) * sc_[0] / 2.0, abs(y1_ - y0_) * sc_[1] / 2.0, 0.05)))
    if (R372.get("stairs") or {}).get("spiral"):
        # r37.2: the server room's treads are the closed frame's solid steps now (their tops where the tiles' were): the
        # treads' collision boxes stand for them
        for c_ in collisions.values():
            if c_["Name"] == "server room stair tread collision":
                bx_, by_, bz_, hx_, hy_, hz_, ba_ = box_parts(c_)          # (design: the strips are in the world's frame)
                _tr24.append(_L24.Box(c_["Name"], (bx_ + SX, by_ + SY, bz_ + SZ + hz_ - 0.05), math.degrees(ba_), (hx_, hy_, 0.05)))
    _gt24 = _L24.Grid(4.0)
    for b_ in _tr24:
        _gt24.add(b_, b_.aabb())

    _place24 = {"floor edges": [], "counters": [], "stairs": [], "railings": []}
    _strips24 = []
    for oid, v in l_added.items():
        p_, t_, n_, len_ = _strip24(v)
        kind_ = _KIND24[v["Name"]]
        _strips24.append((oid, kind_, p_, t_, n_, len_, v["Mesh"]["Appearance"]))
        bx_, by_ = p_[0] - n_[0] * 0.01, p_[1] - n_[1] * 0.01          # 1 cm behind the strip's back, mid-length
        if kind_ == "floor edges":
            fx_, fy_ = p_[0] + n_[0] * 0.1, p_[1] + n_[1] * 0.1
            on_floor_ = any(abs(b_.z1 - (p_[2] - _L24.STRIP_H / 2.0 - 0.003)) < 0.006
                            for b_ in _boxes_at24(fx_, fy_, p_[2] - 0.05, lambda b_: _L24.FLOOR_RE.search(b_.name), 0.02))
            ends_ = all(_in_wall24(bx_ + t_[0] * f_ * (len_ / 2.0 - 0.05), by_ + t_[1] * f_ * (len_ / 2.0 - 0.05), p_[2] + 0.3)
                        for f_ in (-1.0, 0.0, 1.0))
            if not (on_floor_ and ends_):
                _place24[kind_].append((oid, "floor" if not on_floor_ else "wall"))
        elif kind_ == "counters":
            hit_ = [b_ for b_ in _gc24.near(bx_ - 0.05, by_ - 0.05, bx_ + 0.05, by_ + 0.05)
                    if b_.contains(bx_, by_, p_[2], 0.002) and abs(b_.z1 - 0.045 - p_[2]) < 0.002]
            if not hit_:
                _place24[kind_].append(oid)
        elif kind_ == "stairs":
            sx_, sy_ = p_[0] - n_[0] * 0.03, p_[1] - n_[1] * 0.03
            hit_ = [b_ for b_ in _gt24.near(sx_ - 0.05, sy_ - 0.05, sx_ + 0.05, sy_ + 0.05)
                    if b_.contains2d(sx_, sy_, 0.002) and abs(b_.z1 - _L24.STRIP_H / 2.0 - 0.002 - p_[2]) < 0.002]
            if not hit_:
                _place24[kind_].append(oid)
        else:
            mx_, my_ = p_[0] + n_[0] * _L24.STRIP_D / 2.0, p_[1] + n_[1] * _L24.STRIP_D / 2.0
            hit_ = [b_ for b_ in _boxes_at24(mx_, my_, p_[2] - _L24.STRIP_H / 2.0 - 0.01, lambda b_: _L24.RAIL_RE.search(b_.name))
                    if abs(b_.z1 + _L24.STRIP_H / 2.0 - p_[2]) < 0.002]
            if not hit_:
                _place24[kind_].append(oid)
    ok("every floor line lies on a floor, its back against a wall or glass wall's face along its whole length",
       not _place24["floor edges"], _place24["floor edges"][:4])
    ok("every counter line runs under a counter's top (4.5 cm down), against its face", not _place24["counters"],
       _place24["counters"][:4])
    ok("every step line sits at a tread's nosing, its top 2 mm under the tread's", not _place24["stairs"], _place24["stairs"][:4])
    ok("every rail line lies on a railing's top", not _place24["railings"], _place24["railings"][:4])

    # nothing stands in a strip (its middle and its ends, half its depth out from its back): the game's floors and ceilings,
    # the walls' and glass walls' own boxes (thicker than their panels), counters' and desks' boxes (rougher than their
    # meshes) and the railings and treads the strips sit on aside
    def _exempt24(b_):
        return bool(_L24.NOT_OBSTACLE_RE.search(b_.name) or _L24.WALLISH_RE.search(b_.name) or
                    _L24.COUNTERISH_RE.search(b_.name) or _L24.RAIL_RE.search(b_.name) or
                    re.search(r"(stair|step|tread)", b_.name))
    _inside24 = []
    for oid, kind_, p_, t_, n_, len_, look_ in _strips24:
        for f_ in (-1.0, 0.0, 1.0):
            x_ = p_[0] + t_[0] * f_ * (len_ / 2.0 - 0.05) + n_[0] * 0.015
            y_ = p_[1] + t_[1] * f_ * (len_ / 2.0 - 0.05) + n_[1] * 0.015
            z_ = p_[2] - _L24.STRIP_H / 2.0 + 0.01 if kind_ == "floor edges" else p_[2]
            hit_ = _boxes_at24(x_, y_, z_, lambda b_: not _exempt24(b_))
            if kind_ == "floor edges":
                hit_ = [b_ for b_ in hit_ if b_.z1 > z_ + 0.005]
            if hit_:
                _inside24.append((kind_, hit_[0].name))
                break
    ok("nothing stands in a strip (no furniture, column, machine or partition through a line)", not _inside24,
       sorted(set(_inside24))[:6])

    # none inside a private room: the hotel's rooms and suites, the crew's cabins (only their corridors are lit), and no
    # floor line in the mansions (their stairs, home bars and galleries' railings are lit)
    _priv24 = {k_: tuple(v_) for k_, v_ in (_R24.get("private_corridors") or {}).items()}
    _badp = []
    for oid, kind_, p_, t_, n_, len_, look_ in _strips24:
        if kind_ != "floor edges":
            continue
        x_, y_, z_ = design({"X": p_[0] + n_[0] * 0.5, "Y": p_[1] + n_[1] * 0.5, "Z": p_[2] + 0.5})
        sid_ = first_sector(x_, y_, z_)
        r_ = math.hypot(x_ - CX, y_ - CY)
        if sid_ and (re.match(r"^(PH|SR)\d+$", sid_) or sid_ in _priv24 and not (_priv24[sid_][0] <= r_ <= _priv24[sid_][1])):
            _badp.append((sid_, round(r_, 2)))
    ok("no floor line inside a private room (hotel rooms and suites, the crew's cabins, the mansions): %s" % (
        ", ".join("%s r %.0f..%.0f" % (k_, v_[0], v_[1]) for k_, v_ in sorted(_priv24.items()))),
       not _badp and {"HE", "HW", "U4", "CQ"} <= set(_priv24), _badp[:4])

    # no two strips on one another
    _gs24 = {}
    for i_, (oid, kind_, p_, t_, n_, len_, look_) in enumerate(_strips24):
        _gs24.setdefault((int(p_[0] // 4), int(p_[1] // 4)), []).append(i_)
    _dup24 = []
    for i_, (oid, kind_, p_, t_, n_, len_, look_) in enumerate(_strips24):
        for gx_ in (-1, 0, 1):
            for gy_ in (-1, 0, 1):
                for j_ in _gs24.get((int(p_[0] // 4) + gx_, int(p_[1] // 4) + gy_), ()):
                    if j_ <= i_:
                        continue
                    _, _, q_, u_, m_, lq_, _ = _strips24[j_]
                    if m_[0] * n_[0] + m_[1] * n_[1] < 0.9999 or abs(q_[2] - p_[2]) > 0.03:
                        continue          # (back to back on the two faces of one thin panel is two lines, one a side)
                    dx_, dy_ = q_[0] - p_[0], q_[1] - p_[1]
                    if abs(dx_ * n_[0] + dy_ * n_[1]) > 0.03:
                        continue
                    along_ = abs(dx_ * t_[0] + dy_ * t_[1])
                    if along_ < (len_ + lq_) / 2.0 - 0.05:
                        _dup24.append((kind_, round(p_[0], 2), round(p_[1], 2), round(p_[2], 2)))
    ok("no two strips on one another (one line along each face, facing one way)", not _dup24, _dup24[:4])

    # the glows: each 0.3 m in front of a counter line's middle stretch, low by the counter's foot, in its colour
    _cl24 = [s_ for s_ in _strips24 if s_[1] == "counters"]
    _badg = []
    for e in l_elements.values():
        pp_ = e["Transform"]["Position"]
        pr_ = e["Properties"]
        near_ = False
        for oid, kind_, p_, t_, n_, len_, look_ in _cl24:
            dx_, dy_ = pp_["X"] - p_[0], pp_["Y"] - p_[1]
            if abs(dx_ * n_[0] + dy_ * n_[1] - 0.3) < 0.01 and abs(dx_ * t_[0] + dy_ * t_[1]) <= len_ / 2.0 + 0.07 \
                    and 0.0 < p_[2] - pp_["Z"] < 3.2 and _L24.RGB[_col_of_look[look_]] == (pr_["Color"]["X"], pr_["Color"]["Y"],
                                                                                            pr_["Color"]["Z"]):
                near_ = True
                break
        if not near_ or e.get("Name") != "accent counter glow" or pr_.get("Intensity") != 90.0 or pr_.get("Radius") != 2.2 \
                or pr_.get("Kind") != 0 or pr_.get("Shadows"):
            _badg.append((e.get("Name"), round(pp_["X"], 2), round(pp_["Y"], 2)))
    ok("every glow (%d) is a small light (90, 2.2 m, no shadows) 0.3 m in front of a counter line, in its colour, at the "
       "counter's foot (the back-bars' lines are on their shelves' tops)" % len(l_elements), not _badg, _badg[:4])

    # the package: crystal_palace_lights, exported by NCWE Studio from this very project (r36: with the speakers it carries)
    _res24 = os.path.join(os.path.dirname(os.path.abspath(world_path)), "..", "resources", "crystal_palace_lights")
    if os.path.isdir(_res24):
        _man24 = json.loads(open(os.path.join(_res24, "ncwe-export.json"), "rb").read().decode("utf-8-sig"))
        _o77 = open(os.path.join(_res24, "open77.lua")).read()
        _zip24 = os.path.join(_res24, _man24.get("package") or "dist/crystal-palace-lights.zip")
        _zb = open(_zip24, "rb").read() if os.path.exists(_zip24) else b""
        ok("the resource crystal_palace_lights %s: Studio's export of this project (%d added, %d elements), its package "
           "as its manifest says (%d bytes, sha256 %s...), preloaded as crystal_palace_lights-assets" % (
               _man24.get("version"), _man24["changes"]["Added"], _man24["changes"]["Elements"], len(_zb),
               _man24.get("sha256", "")[:12]),
           _man24.get("projectId") == ld.get("Id") and _man24.get("resource") == "crystal_palace_lights" and
           _man24["changes"]["Added"] == len(ld["Changes"]["Added"]) and _man24["changes"]["Elements"] == len(ld["Changes"]["Elements"]) and
           not _man24["changes"]["Transformed"] and not _man24["changes"]["Deleted"] and
           hashlib.sha256(_zb).hexdigest() == _man24.get("sha256") and len(_zb) == _man24.get("bytes") and
           "sourceExport" not in _man24 and re.search(r'^resource "crystal_palace_lights"$', _o77, re.M) and
           re.search(r'^version "%s"$' % re.escape(_man24.get("version", "")), _o77, re.M) and
           re.search(r'^preload_mod "%s"$' % re.escape(_man24.get("package", "")), _o77, re.M) and
           _man24.get("requiredMod") == "crystal_palace_lights-assets", _man24.get("projectId"))
    else:
        print("  (resources/crystal_palace_lights not next to the world: the package is not checked here)")

print("== r25: the NCX ship, the round doors, Orbital Air, NCX Spaceport, Brendan")
R25 = L.get("r25") or {}
_SX0, _SY0, _SZ0 = (L.get("shuttle") or [0, 0, 0])[:3]
XC25, DY025, DECK25 = -14997.5, -5022.0, 4416.0
GY25 = DY025 - (L.get("r28") or {}).get("moved", 0.0)     # r28: the gate out 11 m to the round deck's wall (y -5033)
DOOR_Y25 = _SY0 + 8.303
SHIP = R25.get("ship") or {}
ok("the layout records r25 (ship, round doors, Orbital Air, NCX, Brendans, lights)",
   all(k_ in R25 for k_ in ("ship", "round_doors", "orbital_air", "ncx", "brendans", "lights")), sorted(R25))
# -- the ship
_hull25 = [o for o in added.values() if "\\int_shuttle_a\\" in o["Mesh"]["Path"]]
_rk25 = {o["Mesh"]["Path"].rsplit("_ext01_", 1)[-1][:-5]: o for o in added.values()
         if "\\orbital_air_rocket\\entities\\meshes\\" in o["Mesh"]["Path"]}
ok("the shuttle's hull is gone; the NCX ship is the game's Orbital Air rocket: chassis, boosters, livery",
   not _hull25 and sorted(_rk25) == ["boosters", "chassis", "chassis_stickers"], (len(_hull25), sorted(_rk25)))
_tail25 = SHIP.get("tail") or (0, 0, 0)
_bad25 = []
for k_, o in _rk25.items():
    q_ = o["Transform"]["Rotation"]
    pd_ = design(o["Transform"]["Position"])
    if any(abs(pd_[i] - _tail25[i]) > 0.001 for i in range(3)) or abs(q_["Y"] + math.sqrt(0.5)) > 1e-5 or \
            abs(q_["W"] - math.sqrt(0.5)) > 1e-5 or abs(q_["X"]) > 1e-6 or abs(q_["Z"]) > 1e-6 or \
            any(abs(o["Transform"]["Scale"][a_] - 1.0) > 1e-6 for a_ in "XYZ"):
        _bad25.append((k_, pd_, q_))
ok("all three at the rocket's tail (%.1f, %.1f, %.1f), lying down (roll -90: nose west, livery north), full size" % tuple(_tail25),
   not _bad25 and abs(_tail25[2] - 4423.5) < 1e-6, _bad25[:2])


def _ship_l25(x, y, z):
    return (z - _tail25[2], y - _tail25[1], _tail25[0] - x)


_ops25 = ((_rk25.get("chassis") or {}).get("MeshEdit") or {}).get("Ops") or []


def _cut_box25(op):
    c_, h_ = op["Center"], op["HalfSize"]          # the editor's Y-up view: (x, z, -y) of the mesh's own frame
    cx_, cy_, cz_ = c_["X"], -c_["Z"], c_["Y"]
    return ((cx_ - h_["X"], cy_ - h_["Z"], cz_ - h_["Y"]), (cx_ + h_["X"], cy_ + h_["Z"], cz_ + h_["Y"]))


def _covers25(box, pts):
    lo_, hi_ = box
    return all(all(lo_[i] - 1e-6 <= pt[i] <= hi_[i] + 1e-6 for i in range(3)) for pt in pts)


_cab25 = SHIP.get("cuts", {}).get("cabin") or (0, 0, 0, 0, 0, 0)
_pas25 = SHIP.get("cuts", {}).get("passage") or (0, 0, 0, 0, 0, 0)
_corners25 = lambda b_: [_ship_l25(x_, y_, z_) for x_ in (b_[0], b_[1]) for y_ in (b_[2], b_[3]) for z_ in (b_[4], b_[5])]
ok("the chassis carries three cut boxes (no jambs, every LOD): the cabin, the airlock passage, the down fin",
   len(_ops25) == 3 and all(o_["op"] == "cut" and o_["Jambs"] is False for o_ in _ops25) and
   ((_rk25.get("chassis") or {}).get("MeshEdit") or {}).get("AllLods") is True, len(_ops25))
_cabin_pts = _corners25((-15001.5, -14969.5, -5063.9, -5056.7, 4416.0, 4419.0))   # the cabin as built (walls, floor, ceiling)
_pass_pts = _corners25((-14999.5, -14995.5, -5056.7, -5052.05, 4416.0, 4419.0))
ok("the first box holds the whole cabin (x -15001.5..-14969.5, y -5063.9..-5056.7, z 4416..4419), the second the passage",
   len(_ops25) == 3 and _covers25(_cut_box25(_ops25[0]), _cabin_pts) and _covers25(_cut_box25(_ops25[1]), _pass_pts),
   [_cut_box25(o_) for o_ in _ops25[:2]])
ok("the cabin lies in the rocket's clean core section (its z 100..132: a round hull 8.7..11.8 m in radius, measured)",
   all(99.9 <= pt[2] <= 132.1 for pt in _cabin_pts) and all(abs(pt[1]) <= 3.75 and -7.6 <= pt[0] <= -4.4 for pt in _cabin_pts))
_fin25 = _cut_box25(_ops25[2]) if len(_ops25) == 3 else ((0, 0, 0), (0, 0, 0))
ok("the third box takes off only the fin under the core (rocket x below -12 m, z 102..128)",
   _fin25[1][0] <= -11.99 and _fin25[0][2] >= 101.9 and _fin25[1][2] <= 128.1 and abs(_fin25[0][1]) <= 2.6, _fin25)
_ms25 = SHIP.get("measured") or {}
ok("the measured clearances (rays in NCWE Studio): the booster cluster 1.0 m over the residences' roof, the engine bells 0.9 m "
   "over the hull, the hull 0.69 m clear of the cabin's floor edges",
   _ms25.get("booster_over_roof", 0) > 0.5 and _ms25.get("bells_over_hull", 0) > 0.5 and _ms25.get("hull_under_cabin_edges", 0) > 0.5,
   _ms25)
_seats25 = [o for o in added.values() if o["Name"] == "shuttle seat"]
ok("the cabin is the one it was: its 44 Space Force One (NUSA) seats", len(_seats25) == 44, len(_seats25))
_sl25 = [e for e in elements.values() if (e["Name"] or "").startswith("NCX ship ")]
ok("the ship's lights: 4 floodlights on the livery, the red bay (2), nav lights (2), a beacon, 3 on its back; the shuttle's 5 gone",
   len(_sl25) == 12 and not [e for e in elements.values() if e["Name"] == "shuttle hull light"], len(_sl25))
# -- the round doors (r27: Cynosure's airlock doors stand in their place -- the r27 section checks them)
RD = R25.get("round_doors") or {}
_rdoors = [dd for dd in DR if dd["fitting"] == "round"]
_rep25 = RD.get("replaced_r27") or {}
_rleft25 = [o.get("Name") for o in list(added.values()) + list(collisions.values()) + list(elements.values())
            if re.match(r"^(D028 sky deck gate|D712 sky port hatch) (bulkhead (wall|corner|collar)|bulkhead corner \(deck face\)|"
                        r"airlock light)( collision)?$", o.get("Name") or "")
            or (o.get("Properties") or {}).get("Resource") == RD.get("template")]
ok("r25's two round doors (D028 the Sky Deck's gate, D712 the hatch at the ship: the Cynosure core door) are gone with "
   "their bulkheads, r26b's collars and their lights -- r27 stood Cynosure's airlock doors in their place",
   not _rdoors and _rep25.get("doors") == ["D028", "D712"] and RD.get("template") == "ep1\\items\\quest\\q305__cynosure_core_door.ent"
   and not _rleft25, (len(_rdoors), _rep25, _rleft25[:3]))
_left25 = [o for o in list(added.values()) + list(collisions.values()) if (o.get("Name") or "").startswith(("door side panel", "door transom"))
           and abs(design(o["Transform"]["Position"])[0] - XC25) < 4.6 and abs(design(o["Transform"]["Position"])[1] - DY025) < 0.8
           and abs(design(o["Transform"]["Position"])[2] - DECK25) < 4.0]
ok("nothing of the gate's glass storefront is left (panels, transom, their collision)", not _left25, len(_left25))
_hx25 = [dd for dd in DR if dd["id"] == "D712"]
ok("the hatch stands across the gangway 3 m short of the ship, between the gangway and itself (sector T3 both sides)",
   len(_hx25) == 1 and abs(_hx25[0]["cy"] - (DOOR_Y25 + 3.0)) < 0.01 and _hx25[0]["sectors"] == ["T3", "T3"], _hx25[:1])
ok("a lintel closes the passage's 3 m mouth up to the gangway's 3.6 m roof",
   len([o for o in added.values() if o["Name"] == "gangway end lintel"]) == 2 and
   len([c for c in collisions.values() if c["Name"] == "gangway end lintel collision"]) == 1)
# -- Orbital Air
OA = R25.get("orbital_air") or {}
_sky25 = [o for o in added.values() if o["Name"] == "Orbital Air sign (Sky Port)"]
_sp25 = OA.get("sky_entrance") or {}
_letters25 = [o for o in added.values() if o["Name"].startswith("sky port sign ")]
_ltop25 = max([design(o["Transform"]["Position"])[2] for o in _letters25] or [0]) + 0.62
_OAL25 = {"x": (-14.935, 14.924), "y": (-0.003, 0.869), "z": (-10.078, 10.105)}     # the sign's box (its letters face +y)
_hdr25 = [o for o in list(added.values()) + list(s_added.values()) if o["Name"] == "sky deck gate header"]   # r28: rebuilt in the Sky Port's project
_hz25 = (design(_hdr25[0]["Transform"]["Position"])[2], design(_hdr25[0]["Transform"]["Position"])[2] +
         4.0 * _hdr25[0]["Transform"]["Scale"]["Z"]) if len(_hdr25) == 1 else (0, 0)
ok("the sky entrance: Orbital Air's sign over the SKY PORT letters on the gate's header (3.43 x 2.32 m, facing the deck), "
   "its top 7 cm under the header's top (the deck's glass roof)",
   len(_sky25) == 1 and len(_hdr25) == 1 and abs(yaw_of(_sky25[0])) < 0.01 and abs(_hz25[1] - (DECK25 + 7.0)) < 0.01 and
   design(_sky25[0]["Transform"]["Position"])[2] + _OAL25["z"][0] * _sp25.get("scale", 0) >= _ltop25 + 0.05 and
   _hz25[1] - 0.1 <= design(_sky25[0]["Transform"]["Position"])[2] + _OAL25["z"][1] * _sp25.get("scale", 0) <= _hz25[1] - 0.05 and
   abs(design(_sky25[0]["Transform"]["Position"])[1] - (GY25 + 0.05)) < 0.001, (len(_sky25), _ltop25, _hz25))
# the header's back face: every wall panel has one face; the header now has two, back to back on the gate's line
_hb25 = [o for o in added.values() if o["Name"] == "sky deck gate header (gangway side)"]
_hbok25 = len(_hb25) == 1 and abs(abs(yaw_of(_hb25[0])) - 180.0) < 0.01 and _hb25[0]["Mesh"]["Path"] == _hdr25[0]["Mesh"]["Path"] \
    if len(_hdr25) == 1 else False
if _hbok25:
    _hp25 = design(_hb25[0]["Transform"]["Position"])
    # yaw 180: local x -6..0 runs east of the pivot, the face (local y 0.202) lies 0.202 m south of it
    _hbok25 = abs(_hp25[0] - (XC25 - 4.0)) < 0.01 and abs(_hp25[1] - 0.202 - GY25) < 0.002 and \
        abs(_hp25[2] - _hz25[0]) < 0.01 and abs(_hb25[0]["Transform"]["Scale"]["X"] * 6.0 - 8.0) < 0.01 and \
        abs(_hb25[0]["Transform"]["Scale"]["Z"] * 4.0 - (_hz25[1] - _hz25[0])) < 0.01
ok("the header's back face (the gangway's side: its letters no longer show through it), on the gate's line, the same "
   "8 x 3.4 m", _hbok25, _hb25[:1] and design(_hb25[0]["Transform"]["Position"]))
_arr25 = [o for o in added.values() if o["Name"] == "Orbital Air sign (Sky Port, arrivals)"]
_ap25 = _sp25.get("arrivals") or {}
_as25 = _ap25.get("scale", 0)
_beam25 = [o for o in list(added.values()) + list(s_added.values()) if o["Name"] == "sky port gangway roof beam" and
           abs(design(o["Transform"]["Position"])[1] - GY25) < 0.05]
_A27 = (L.get("r27") or {}).get("airlock") or {}
_gate27 = next((x_ for x_ in (_A27.get("doors") or []) if x_.get("id") == "D028"), {})
_cface27 = (_gate27.get("faces") or {}).get("chamber", DY025)
_bad25 = []
for o in _arr25:
    a_ = design(o["Transform"]["Position"])
    dx_ = abs(a_[0] - XC25)
    if abs(abs(yaw_of(o)) - 180.0) > 0.01 or abs(a_[1] - (_cface27 - 0.05)) > 0.001 or \
            dx_ - 14.935 * _as25 < 1.75 or dx_ + 14.935 * _as25 > 4.0 or \
            a_[2] + _OAL25["z"][0] * _as25 < DECK25 + 1.0 or a_[2] + _OAL25["z"][1] * _as25 > DECK25 + _A27.get("top_limit", 0):
        _bad25.append([round(v, 3) for v in a_])
ok("and for the arrivals walking up the gangway: the sign either side of the door on the bulkhead's gangway face (r27: the "
   "airlock's chamber face, 5 cm off it; 2.0 x 1.35 m), clear of the door's walls and the gangway's sides, under the roof's "
   "glass (r27: the roof beam at the gate is gone)",
   len(_arr25) == 2 and not _beam25 and abs(_cface27 - (GY25 - 1.1)) < 0.001 and not _bad25 and
   sorted(round(design(o["Transform"]["Position"])[0] - XC25, 3) for o in _arr25) == [-2.875, 2.875], _bad25)
_bills25 = OA.get("billboards") or []
_bd25 = OA.get("billboard_dims") or {}
_bb25 = []
_per25 = {}
for b_ in _bills25:
    bo_, po_, lo_ = added.get(b_["billboard"]), added.get(b_.get("panel")), added.get(b_.get("logo"))
    _per25[b_["name"]] = _per25.get(b_["name"], 0) + 1
    if not bo_ or not po_ or not lo_ or not lo_["Mesh"]["Path"].endswith("corporation_b_orbital_air.mesh") or \
            not po_["Mesh"]["Path"].endswith("int_mlt_jp_arasaka_a_wall_a_l600.mesh"):
        _bb25.append((b_["name"], "missing"))
        continue
    pb_ = bo_["Transform"]["Position"]
    yb_ = math.radians(yaw_of(bo_))
    nx_, ny_ = -math.sin(yb_), math.cos(yb_)
    s_ = bo_["Transform"]["Scale"]["X"]
    # the panel: its face's centre (the pivot's corner + half its length + its thickness along its normal)
    q_ = po_["Transform"]["Rotation"]
    qx_, qy_, qz_, qw_ = q_["X"], q_["Y"], q_["Z"], q_["W"]

    def rot_(v, qx=qx_, qy=qy_, qz=qz_, qw=qw_):
        tx, ty, tz = 2 * (qy * v[2] - qz * v[1]), 2 * (qz * v[0] - qx * v[2]), 2 * (qx * v[1] - qy * v[0])
        return (v[0] + qw * tx + (qy * tz - qz * ty), v[1] + qw * ty + (qz * tx - qx * tz), v[2] + qw * tz + (qx * ty - qy * tx))
    sc_ = po_["Transform"]["Scale"]
    L_, H_ = 6.0 * sc_["X"], 4.0 * sc_["Z"]
    c_ = rot_((-3.0 * sc_["X"], 0.202 * sc_["Y"], 2.0 * sc_["Z"]))
    pp_ = po_["Transform"]["Position"]
    fc_ = (pp_["X"] + c_[0], pp_["Y"] + c_[1], pp_["Z"] + c_[2])
    fn_ = rot_((0.0, 1.0, 0.0))
    off_ = (fc_[0] - pb_["X"]) * nx_ + (fc_[1] - pb_["Y"]) * ny_
    side_ = abs((fc_[0] - pb_["X"]) * ny_ - (fc_[1] - pb_["Y"]) * nx_)
    pl_ = lo_["Transform"]["Position"]
    loff_ = (pl_["X"] - pb_["X"]) * nx_ + (pl_["Y"] - pb_["Y"]) * ny_
    lside_ = abs((pl_["X"] - pb_["X"]) * ny_ - (pl_["Y"] - pb_["Y"]) * nx_)
    ls_ = lo_["Transform"]["Scale"]["X"]
    if abs(off_ - (0.1 * s_ + 0.015)) > 0.002 or side_ > 0.002 or abs(fc_[2] - pb_["Z"]) > 0.002 or \
            fn_[0] * nx_ + fn_[1] * ny_ < 0.9999 or abs(L_ - 5.898 * s_) > 0.002 or abs(H_ - 10.42 * s_) > 0.002 or \
            abs(loff_ - (0.1 * s_ + 0.015 + 0.03 + 0.003 * ls_)) > 0.002 or lside_ > 0.002 or \
            abs(pl_["Z"] - (pb_["Z"] + 0.9 * s_)) > 0.002 or abs(((yaw_of(lo_) - yaw_of(bo_)) + 180.0) % 360.0 - 180.0) > 0.01 or \
            abs(ls_ * (_OAL25["x"][1] - _OAL25["x"][0]) - 0.8 * 5.898 * s_) > 0.002 or \
            pl_["Z"] + _OAL25["z"][1] * ls_ > pb_["Z"] + 5.21 * s_ or pl_["Z"] + _OAL25["z"][0] * ls_ < pb_["Z"] - 5.21 * s_:
        _bb25.append((b_["name"], round(off_, 3), round(side_, 3), round(loff_, 3)))
ok("Orbital Air on %d of the %d portrait billboards: a dark panel over each one's whole face (5.9 x 10.42 m at scale 1, "
   "1.5 cm in front, the same turn), the airline's lit sign on it (4/5 of its width, 3 cm off it, over its middle)" % (
       len(_bills25), OA.get("billboards_total", 0)),
   len(_bills25) == 32 and OA.get("billboards_total") == 96 and not _bb25, _bb25[:3])
_groups25 = {}
for o in added.values():
    if o["Mesh"]["Path"].endswith("billboard_frame_a_screen_a.mesh"):
        _groups25[o["Name"]] = _groups25.get(o["Name"], 0) + 1
# (r45: the other two thirds were black screens and are gone; the animated adverts hang in their places: checked with r45)
ok("every billboard's screen that is left carries the airline's panel (r45), none twice",
   all(_per25.get(k_, 0) == v_ for k_, v_ in _groups25.items()) and
   len(set(b_["billboard"] for b_ in _bills25)) == len(_bills25), {k_: (v_, _per25.get(k_, 0)) for k_, v_ in _groups25.items()})
# r42: the three docked ships' cabins are the rocket ride's own cabin (models/m_rocket.py: windows with their shades shut,
# ribs, lights, the airline's sign and screen in one model -- the same one that flies): dock 1's in the palace's project,
# docks 2 and 3's in the Sky Port's, each dock 1's turned about the station's axis (shared/rocket.lua reckons with that)
_RK42 = (L.get("r42") or {}).get("rocket") or {}
_cab42, _seats42, _old42 = [], [], []
for i_, turn_ in enumerate(_RK42.get("docks") or []):
    t_ = s_added if i_ else added
    sfx_ = " (dock %d)" % (i_ + 1) if i_ else ""
    ca_, sa_ = math.cos(math.radians(turn_)), math.sin(math.radians(turn_))

    def _turned42(x_, y_):
        return CX + (x_ - CX) * ca_ - (y_ - CY) * sa_, CY + (x_ - CX) * sa_ + (y_ - CY) * ca_
    at_ = _RK42["cabin"]["at"]
    want_ = _turned42(at_[0], at_[1]) + (at_[2],)
    yaw_ = (_RK42["cabin"]["yaw"] + turn_) % 360.0
    for part_, key_ in (("shell", "cabin"), ("shades", "shades")):
        o_ = [q_ for q_ in t_.values() if q_["Name"] == "shuttle cabin " + part_ + sfx_]
        if len(o_) != 1 or o_[0]["Mesh"]["Path"] != _RK42["models"][key_] or \
                math.dist(design(o_[0]["Transform"]["Position"]), want_) > 0.002 or \
                abs((yaw_of(o_[0]) - yaw_ + 180.0) % 360.0 - 180.0) > 0.01:
            _cab42.append((i_ + 1, part_, len(o_), [round(v_, 3) for v_ in design(o_[0]["Transform"]["Position"])] if o_ else None, want_))
    if len([q_ for q_ in t_.values() if q_["Name"] == "shuttle airlock lintel" + sfx_]) != 1:
        _cab42.append((i_ + 1, "no lintel over the airlock"))
    # its seats: the ride's rows and columns (x to the nose's right, y to the nose)
    got_ = sorted(tuple(round(v_, 2) for v_ in design(q_["Transform"]["Position"])[:2]) for q_ in t_.values()
                  if q_["Name"] == "shuttle seat" + sfx_)
    fwd_ = (-math.sin(math.radians(yaw_)), math.cos(math.radians(yaw_)))
    rgt_ = (fwd_[1], -fwd_[0])
    exp_ = sorted((round(want_[0] + rgt_[0] * x_ + fwd_[0] * y_, 2), round(want_[1] + rgt_[1] * x_ + fwd_[1] * y_, 2))
                  for y_ in _RK42["rows"] for x_ in _RK42["cols"].values())
    if len(got_) != 44 or any(math.dist(g_, e_) > 0.03 for g_, e_ in zip(got_, exp_)):
        _seats42.append((i_ + 1, len(got_), got_[:2], exp_[:2]))
    _old42 += [q_["Name"] for q_ in t_.values() if q_["Name"].startswith("shuttle cabin ")
               and not q_["Name"].startswith(("shuttle cabin shell", "shuttle cabin shades"))]
ok("r42: the three docked ships' cabins are the ride's own (one shell and its shut shades each, where shared/rocket.lua "
   "docks), a lintel over each airlock, none of the old bare walls, screen and signs", len(_RK42.get("docks") or []) == 3
   and not _cab42 and not _old42, (_cab42[:2], sorted(set(_old42))[:4]))
ok("...44 seats in each, in the ride's rows and columns", len(_RK42.get("docks") or []) == 3 and not _seats42, _seats42[:2])
_dig25 = [o["Name"] for o in added.values() if "\\advertising\\digital\\billboards\\digital_billboard_" in o["Mesh"]["Path"]]
ok("no digital billboard anywhere (their screens wear the game's placeholder until its ad system dresses them)",
   not _dig25, _dig25[:3])
# -- NCX Spaceport on the Sky Deck
NCX = R25.get("ncx") or {}
_boards25 = {o["Name"]: o for o in added.values() if o["Name"] in ("NCX departures board", "NCX arrivals board")}
_bcol25 = [c for c in collisions.values() if c["Name"] == "NCX info board collision"]
_bases25 = [o for o in added.values() if o["Name"] == "NCX info board base"]
_dep25, _arv25 = _boards25.get("NCX departures board"), _boards25.get("NCX arrivals board")
ok("NCX's boards where the two ad stands stood, with collision: the departures timetable upright (board b on its own "
   "foot), the arrivals board (a, its upright look) on its base",
   _dep25 is not None and _arv25 is not None and
   _dep25["Mesh"]["Path"].endswith("spaceport_info_board_b.mesh") and _dep25["Mesh"]["Appearance"] == "departures" and
   abs(design(_dep25["Transform"]["Position"])[2] - DECK25) < 0.01 and
   _arv25["Mesh"]["Path"].endswith("spaceport_info_board_a.mesh") and _arv25["Mesh"]["Appearance"] == "arrivals_vertical" and
   len(_bases25) == 1 and abs(design(_bases25[0]["Transform"]["Position"])[0] - design(_arv25["Transform"]["Position"])[0]) < 0.01 and
   len(_bcol25) == 2 and [b_.get("board") for b_ in NCX.get("boards", [])] == ["b", "a"] and
   not [e for e in elements.values() if e["Name"] == "sky deck Corpo Plaza ad stand"], sorted(_boards25))
_holo25 = {o["Name"]: o for o in added.values() if o["Name"] in ("NCX Moon hologram", "NCX Mars hologram")}
_pl25 = [o for o in added.values() if o["Name"] == "T1 Sky Deck sculpture plinth"]
ok("the Moon and Mars holograms float over the Sky Deck's two plinths (the sculptures gone), lit from below",
   len(_holo25) == 2 and len(_pl25) == 2 and not [o for o in added.values() if o["Name"] == "T1 Sky Deck sculpture"] and
   all(any(math.hypot(design(h_["Transform"]["Position"])[0] - design(p_["Transform"]["Position"])[0],
                      design(h_["Transform"]["Position"])[1] - design(p_["Transform"]["Position"])[1]) < 0.01 for p_ in _pl25)
       for h_ in _holo25.values()) and
   len([e for e in elements.values() if e["Name"] in ("NCX Moon hologram glow", "NCX Mars hologram glow")]) == 2)
# -- Brendan
BR = R25.get("brendans") or []
_bm25 = {e["Id"]: e for e in elements.values() if (e["Name"] or "").endswith(" Brendan")}
_bb25 = [b_["id"] for b_ in BR if b_["element"] not in _bm25 or
         math.hypot(design(_bm25[b_["element"]]["Transform"]["Position"])[0] - b_["x"],
                    design(_bm25[b_["element"]]["Transform"]["Position"])[1] - b_["y"]) > 0.01]
ok("Brendan: the layout lists all %d Brendan machines (B01..B16) where they stand, each with its sector" % len(_bm25),
   len(BR) == 16 == len(_bm25) and [b_["id"] for b_ in BR] == ["B%02d" % (i + 1) for i in range(16)] and not _bb25 and
   all(b_.get("sector") for b_ in BR), _bb25[:3])
# -- the strips at the bulkheads (the lights project)
LT25 = R25.get("lights") or {}
if ld is not None:
    _ls25 = [o for o in ld["Changes"]["Added"].values() if o["Name"] == "accent floor line" and
             abs(design(o["Transform"]["Position"])[0] - XC25) < 4.0 and abs(design(o["Transform"]["Position"])[2] - DECK25) < 0.1 and
             (-1.3 < design(o["Transform"]["Position"])[1] - GY25 < 0.1 or abs(design(o["Transform"]["Position"])[1] - (DOOR_Y25 + 3.0)) < 0.8)]
    _at25 = sorted(round(design(o["Transform"]["Position"])[1], 3) for o in _ls25)
    _want25 = sorted(round(f_, 3) for x_ in (_A27.get("doors") or []) for f_ in (x_["faces"]["chamber"], x_["faces"]["outer"])
                     for _ in range(2))
    ok("the accent strips at the bulkheads' feet: 4 at the gate, 4 at the hatch, each on the face it faces (r27: the airlocks' "
       "two faces, 1.1 m apart)", len(_ls25) == 8 and _at25 == _want25 and len(_want25) == 8 and LT25.get("moved") == 4,
       (_at25, _want25))
# -- the package: crystal_palace_world, exported by NCWE Studio from this very project (the ship's cuts are in it)
_res25 = os.path.join(os.path.dirname(os.path.abspath(world_path)), "..", "resources", "crystal_palace_world")
if os.path.isdir(_res25):
    _man25 = json.loads(open(os.path.join(_res25, "ncwe-export.json"), "rb").read().decode("utf-8-sig"))
    _o7725 = open(os.path.join(_res25, "open77.lua")).read()
    _zip25 = os.path.join(_res25, _man25.get("package") or "dist/crystal-palace-world.zip")
    _zb25 = open(_zip25, "rb").read() if os.path.exists(_zip25) else b""
    ok("the resource crystal_palace_world %s: Studio's export of this project (%d added, %d elements), its package as its "
       "manifest says (%d bytes, sha256 %s...), preloaded as crystal_palace_world-assets" % (
           _man25.get("version"), _man25["changes"]["Added"], _man25["changes"]["Elements"], len(_zb25),
           _man25.get("sha256", "")[:12]),
       _man25.get("projectId") == d.get("Id") and _man25.get("resource") == "crystal_palace_world" and
       _man25["changes"]["Added"] == _raw_count(world_path) and _man25["changes"]["Elements"] == len(elements) and
       not _man25["changes"]["Transformed"] and not _man25["changes"]["Deleted"] and
       hashlib.sha256(_zb25).hexdigest() == _man25.get("sha256") and len(_zb25) == _man25.get("bytes") and
       "sourceExport" not in _man25 and re.search(r'^resource "crystal_palace_world"$', _o7725, re.M) and
       re.search(r'^version "%s"$' % re.escape(_man25.get("version", "")), _o7725, re.M) and
       re.search(r'^preload_mod "%s"$' % re.escape(_man25.get("package", "")), _o7725, re.M) and
       _man25.get("requiredMod") == "crystal_palace_world-assets", _man25.get("projectId"))
else:
    print("  (resources/crystal_palace_world not next to the world: the package is not checked here)")

# ============================================================================================== r26
print("== r26: the corporations on the Sky Deck")
R26 = L.get("r26") or {}
LOGOS26 = {l_["corp"]: l_ for l_ in (R26.get("logos") or [])}
DECK26 = 4416.0
COLLAR26 = R26.get("collar", 4422.98)


def _yaw26(o):
    q_ = o["Transform"]["Rotation"]
    return math.degrees(2.0 * math.atan2(q_.get("Z", 0.0), q_.get("W", 1.0)))


def _yaw_is26(o, want):
    return abs(((_yaw26(o) - want + 180.0) % 360.0) - 180.0) < 0.01


ok("the layout lists three corporations round the Sky Deck's lift core, one face each: Arasaka (the Grand Lift's south face, "
   "over its portal, facing the gate), the European Space Agency (its east face), Militech (its north face)",
   sorted(LOGOS26) == ["Arasaka", "European Space Agency", "Militech"] and
   [LOGOS26[c_]["face"] for c_ in ("Arasaka", "European Space Agency", "Militech")] == ["Grand Lift south", "Grand Lift east", "Grand Lift north"],
   sorted(LOGOS26))
_ar26 = [o for o in added.values() if o["Name"] == "Arasaka sign (Sky Deck)"]
_lint26 = [o for o in added.values() if o["Name"] == "Grand Lift portal lintel" and abs(design(o["Transform"]["Position"])[1] - (-5003.758)) < 0.01
           and abs(design(o["Transform"]["Position"])[2] - (DECK26 + 2.8)) < 0.05]       # the Sky Deck's (one per landing)
# r37: the portal is one model (its lintel's top at its landing + H) where r22's wall-module lintel stood
_top26 = [design(o_["Transform"]["Position"])[2] + 1.2 for o_ in _lint26]
_top26 += [f_["z"] + f_["H"] for f_ in (((L.get("r37") or {}).get("frames") or {}).get("portals") or [])
           if f_["project"] == "main" and f_["lift"] == "Grand Lift" and abs(f_["z"] - DECK26) < 0.05]
if len(_ar26) == 1 and "Arasaka" in LOGOS26:
    a_ = _ar26[0]
    pa_ = design(a_["Transform"]["Position"])
    s_ = a_["Transform"]["Scale"]["X"]
    back_ = pa_[1] + 0.007 * s_                      # yaw 180: its back (local y -0.007) towards +y
    ok("Arasaka: the corporation's own sign (the emblem over the name), lit red, %.2f x %.2f m, on the Grand Lift's south face "
       "(its back %.1f mm off the panel), centred over the portal, between the lintel and the roof collar" % (
           78.886 * s_, 41.183 * s_, (-5003.509 - back_) * 1000),
       a_["Mesh"]["Path"].endswith("corporation_d_arasaka.mesh") and a_["Mesh"]["Appearance"] == "emissive_red" and _yaw_is26(a_, 180.0) and
       0.0 < -5003.509 - back_ <= 0.005 and abs(pa_[0] - (-14996.5)) < 0.01 and len(_top26) == 1 and
       pa_[2] - 20.592 * s_ >= _top26[0] + 0.25 and pa_[2] + 20.592 * s_ <= COLLAR26 - 0.4 and
       -15000.01 + 0.2 <= pa_[0] - 39.443 * s_ and pa_[0] + 39.443 * s_ <= -14992.99 - 0.2, (pa_, s_))
else:
    ok("Arasaka: its sign in the project, once", False, len(_ar26))
_ml26 = [o for o in added.values() if o["Name"] == "Militech sign (Sky Deck)"]
if len(_ml26) == 1:
    m_ = _ml26[0]
    pm_ = design(m_["Transform"]["Position"])
    s_ = m_["Transform"]["Scale"]["X"]
    back_ = pm_[1] - 0.04 * s_                       # yaw 0: its back (local y -0.04) towards -y
    ok("Militech: its emblem and name (%.2f x %.2f m) on the Grand Lift's north face (its back %.1f mm off the panel), its foot "
       "%.2f m over the deck, under the roof collar" % (1.94 * s_, 2.0 * s_, (back_ + 4997.281) * 1000, pm_[2] - s_ - DECK26),
       m_["Mesh"]["Path"].endswith("q000_vr_tutorial_logo_militech.mesh") and _yaw_is26(m_, 0.0) and 0.0 < back_ + 4997.281 <= 0.005 and
       pm_[2] - s_ >= DECK26 + 1.9 and pm_[2] + s_ <= COLLAR26 - 0.4 and
       -15000.01 + 0.2 <= pm_[0] - 0.97 * s_ and pm_[0] + 0.97 * s_ <= -14992.99 - 0.2, (pm_, s_))
else:
    ok("Militech: its sign in the project, once", False, len(_ml26))
_esa26 = sorted((o for o in added.values() if o["Name"].startswith("ESA sign ")), key=lambda o: design(o["Transform"]["Position"])[1])
_eun26 = sorted((o for o in added.values() if o["Name"].startswith("European Space Agency sign ")),
                key=lambda o: design(o["Transform"]["Position"])[1])
_word26 = "".join(o["Name"][-1] for o in _esa26)
_name26 = "".join(o["Name"][-1] for o in _eun26)
_letters26 = _esa26 + _eun26
ok("the European Space Agency: \"%s\" (1.71 m letters) over \"%s\" in the station's Konpeki letters, neon blue, reading left to "
   "right for the deck's east half, each letter's back 5 mm off the Grand Lift's east face" % (_word26, _name26),
   _word26 == "ESA" and _name26 == "EUROPEANSPACEAGENCY" and
   all("konpeki_letters_" in o["Mesh"]["Path"] and o["Mesh"]["Appearance"] == "neon_blue" and _yaw_is26(o, -90.0) and
       abs(design(o["Transform"]["Position"])[0] - (-14992.986)) < 0.001 for o in _letters26) and
   all(abs(o["Transform"]["Scale"]["X"] - 7.0) < 1e-6 and abs(design(o["Transform"]["Position"])[2] - (DECK26 + 2.95)) < 0.001 for o in _esa26) and
   all(abs(o["Transform"]["Scale"]["X"] - 1.15) < 1e-6 and abs(design(o["Transform"]["Position"])[2] - (DECK26 + 2.35)) < 0.001 for o in _eun26) and
   design(_eun26[0]["Transform"]["Position"])[1] - 0.15 >= -5003.51 + 0.2 and design(_eun26[-1]["Transform"]["Position"])[1] + 0.15 <= -4997.28 - 0.2,
   (_word26, _name26))
_lights26 = [e for e in elements.values() if e["Name"] in ("Arasaka sign light", "Militech sign light", "ESA sign light")]
ok("a light in front of each sign", sorted(e["Name"] for e in _lights26) == ["Arasaka sign light", "ESA sign light", "Militech sign light"])
# nothing else stands in the signs' way: no other added mesh within 0.6 m in front of a sign's face, over its width and height
_near26 = []
for o in added.values():
    if o in _ar26 or o in _ml26 or o in _letters26:
        continue
    x_, y_, z_ = design(o["Transform"]["Position"])
    if -14998.7 <= x_ <= -14994.3 and -5004.1 <= y_ < -5003.52 and 4420.3 <= z_ <= 4422.6:
        _near26.append(o["Name"])
    if -14998.8 <= x_ <= -14994.2 and -4997.27 < y_ <= -4996.6 and 4417.9 <= z_ <= 4422.5:
        _near26.append(o["Name"])
    if -14992.98 < x_ <= -14992.3 and -5003.3 <= y_ <= -4997.5 and 4418.3 <= z_ <= 4420.7:
        _near26.append(o["Name"])
ok("nothing else stands in front of a sign (within 0.6 m of its face, over its width and height)", not _near26, _near26[:6])
# the deck's glass roof beams (along x, 0.6 m deep in z, 0.36 m in y): one runs 0.25 m in front of the Grand Lift's north
# face -- in NCWE Studio it hid Militech's top at first: a sign's top keeps 0.3 m under any beam within a metre in front
_beams26 = [design(o["Transform"]["Position"]) for o in added.values() if o["Name"] == "sky deck glass roof beam"]
_hid26 = []
for corp_, plane_, facing_, top_ in (("Arasaka", -5003.509, -1, LOGOS26.get("Arasaka", {}).get("top")),
                                     ("Militech", -4997.281, 1, LOGOS26.get("Militech", {}).get("top"))):
    for b_ in _beams26:
        if -0.2 < (b_[1] - plane_) * facing_ < 1.0 and (top_ is None or top_ > b_[2] - 0.30 - 0.3):
            _hid26.append((corp_, round(b_[1], 3), top_))
_nb26 = 8 - ((L.get("r28") or {}).get("gone") or {}).get("sky deck glass roof beam", 0)     # r28: the square's roof beams went
ok("the deck's %d glass roof beams hide no sign's top (each sign 0.3 m under a beam that runs in front of its face)" % _nb26,
   len(_beams26) == _nb26 and not _hid26, (len(_beams26), _hid26))

# ============================================================================================== r26b
print("== r26b: the round doors' bulkheads sealed round the bore")
R26B = L.get("r26b") or {}
SEAL26B = R26B.get("seal") or {}
ARW26B = "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_wall_a_l600.mesh"


def _face26b(o, xs=(-6.0, 0.0), zs=(0.0, 4.0)):
    """An Arasaka wall panel's visible face (local y 0.202, facing local +y) as it lies: its four corners (design
    frame), its normal, and how deep the panel reaches behind its face."""
    t_ = o["Transform"]
    q_ = t_["Rotation"]
    qq = (0.0, 0.0, 0.0, 1.0) if q_.get("IsIdentity") else (q_["X"], q_["Y"], q_["Z"], q_["W"])
    s_, p_ = t_["Scale"], design(t_["Position"])
    cs = []
    for lx, lz in ((xs[0], zs[0]), (xs[1], zs[0]), (xs[1], zs[1]), (xs[0], zs[1])):
        v = q_rotate(qq, (lx * s_["X"], 0.202 * s_["Y"], lz * s_["Z"]))
        cs.append((p_[0] + v[0], p_[1] + v[1], p_[2] + v[2]))
    n_ = q_rotate(qq, (0.0, 1.0, 0.0))
    return cs, n_, 0.202 * s_["Y"]


def _in_face26b(cs, x, z):
    a, b, _, d_ = cs
    ux, uz, vx, vz, wx, wz = b[0] - a[0], b[2] - a[2], d_[0] - a[0], d_[2] - a[2], x - a[0], z - a[2]
    su = (wx * ux + wz * uz) / (ux * ux + uz * uz)
    sv = (wx * vx + wz * vz) / (vx * vx + vz * vz)
    return -1e-6 <= su <= 1.000001 and -1e-6 <= sv <= 1.000001


def _dist_face26b(cs, x, z):
    """The distance in the wall's plane from (x, z) to the face's rectangle (0 inside)."""
    if _in_face26b(cs, x, z):
        return 0.0
    best = 1e9
    for i_ in range(4):
        a, b = cs[i_], cs[(i_ + 1) % 4]
        ux, uz = b[0] - a[0], b[2] - a[2]
        s_ = max(0.0, min(1.0, ((x - a[0]) * ux + (z - a[2]) * uz) / (ux * ux + uz * uz)))
        best = min(best, math.hypot(a[0] + ux * s_ - x, a[2] + uz * s_ - z))
    return best


_doors26b = R26B.get("doors") or []
_rep26b = R26B.get("replaced_r27") or {}
_c26b = [o.get("Name") for o in list(added.values()) + list(collisions.values())
         if re.search(r" bulkhead (collar|corner \(deck face\))$", o.get("Name") or "")]
ok("r26b's collars and the deck's corner slabs went with the round doors (r27): %d plates and %d slabs the layout records, "
   "none left in the project" % (_rep26b.get("collars", 0), _rep26b.get("deck_corners", 0)),
   [d_["id"] for d_ in _doors26b] == ["D028", "D712"] and
   _rep26b.get("collars") == sum(len(d_["plates"]) for d_ in _doors26b) == 84 and _rep26b.get("deck_corners") == 8 and
   not _c26b, (_rep26b, _c26b[:3]))

# ============================================================================================== r27
print("== r27: the Sky Port's two doors are Cynosure's airlock doors (q305_airlock_doors) in a thick bulkhead")
R27 = L.get("r27") or {}
A27 = R27.get("airlock") or {}
D27G = A27.get("door") or {}
F27 = A27.get("faces") or {}
LIFT27 = A27.get("lift", 0.0)
TP27 = "base\\environment\\architecture\\common\\int\\int_common_techpanel_a\\"
DW27 = TP27 + "int_common_techpanel_a_wall_door_elevator_h400_l300_a.mesh"
FW27 = TP27 + "int_common_techpanel_a_wall_h400_l200_a.mesh"
ok("the layout records r27: Cynosure's airlock door (q305_airlock_doors, sliding sideways), its pivot %.3f m over the floor, "
   "the door measured in NCWE Studio (its leaf, the grooves up its sides, the bands over and under it), the bulkhead's faces "
   "(%.3f / %.3f m from the door's plane), D028 and D712" % (LIFT27, F27.get("chamber", 0), F27.get("outer", 0)),
   A27.get("template") == "ep1\\quest\\main_quests\\q305\\entities\\q305_airlock_doors.ent" and
   A27.get("opening") == "SLIDING_HORIZONTALLY" and abs(LIFT27 - 0.072) < 1e-9 and
   all(k_ in D27G for k_ in ("leaf", "grooves", "top_band", "bottom_band", "jamb", "header", "plate")) and
   F27 == {"chamber": 0.585, "outer": -0.515} and [x_["id"] for x_ in (A27.get("doors") or [])] == ["D028", "D712"],
   sorted(A27))
_g27 = D27G.get("grooves") or {}
ok("the door's crevices as measured: the grooves %.3f m either side of its middle (%.0f cm wide, %.3f m from its plane), "
   "from %.2f to %.2f m over its pivot; the bands over (%.2f m) and under (%.2f m) its leaf, %.3f m deep" % (
       _g27.get("across", 0), 200 * _g27.get("half_width", 0), _g27.get("depth", 0), _g27.get("from", 0), _g27.get("to", 0),
       (D27G.get("top_band") or {}).get("up", 0), (D27G.get("bottom_band") or {}).get("up", 0),
       (D27G.get("top_band") or {}).get("depth", 0)),
   (D27G.get("leaf") or {}).get("half", 0) < _g27.get("across", 0) - _g27.get("half_width", 0) + 0.001 and
   _g27.get("across", 0) + _g27.get("half_width", 0) <= (D27G.get("jamb") or {}).get("across", 0) + 0.001 and
   0 < _g27.get("depth", 0) < (D27G.get("leaf") or {}).get("face", 0) and
   (D27G.get("leaf") or {}).get("top", 0) <= (D27G.get("top_band") or {}).get("up", 0) - 0.07 and
   (D27G.get("top_band") or {}).get("up", 0) + 0.08 <= (D27G.get("header") or {}).get("up", 0) + 0.001, D27G)


def _yaw27(o):
    q_ = o["Transform"]["Rotation"]
    return math.degrees(2.0 * math.atan2(q_.get("Z", 0.0), q_.get("W", 1.0)))


def _loc27(dr, p_):
    """design point -> the door's frame (a, f, h over its pivot)."""
    yr = math.radians(dr["yaw"])
    rx, ry_, fx, fy = math.cos(yr), math.sin(yr), -math.sin(yr), math.cos(yr)
    dx_, dy_ = p_[0] - dr["pivot"][0], p_[1] - dr["pivot"][1]
    return dx_ * rx + dy_ * ry_, dx_ * fx + dy_ * fy, p_[2] - dr["pivot"][2]


def _qa27(o):
    q_ = o["Transform"]["Rotation"]
    return (0.0, 0.0, 0.0, 1.0) if q_.get("IsIdentity") else (q_["X"], q_["Y"], q_["Z"], q_["W"])


def _face27(o, x0, x1):
    """A techpanel wall's face (local y 0.2) as it lies: its four corners (design) and its normal."""
    s_, p_ = o["Transform"]["Scale"], design(o["Transform"]["Position"])
    q_ = _qa27(o)
    cs = []
    for lx, lz in ((x0, 0.0), (x1, 0.0), (x1, 3.8), (x0, 3.8)):
        v = q_rotate(q_, (lx * s_["X"], 0.2 * s_["Y"], lz * s_["Z"]))
        cs.append((p_[0] + v[0], p_[1] + v[1], p_[2] + v[2]))
    return cs, q_rotate(q_, (0.0, 1.0, 0.0))


_byid27 = {dd["id"]: dd for dd in DR}
for dr in (A27.get("doors") or []):
    did = dr["id"]
    dd = _byid27.get(did) or {}
    full = "%s %s" % (did, dd.get("name", "?"))
    e = elements.get(dd.get("element"))
    pe = design(e["Transform"]["Position"]) if e else (0, 0, 0)
    ok("%s: Cynosure's airlock door at the layout's pivot (%.3f, %.3f, its floor %.3f + %.3f), turned %.0f (its chamber face, "
       "+forward, into the gangway), interactive and shut (the server's airlock opens it)" % (
           did, dr["pivot"][0], dr["pivot"][1], dr["floor"], LIFT27, dr["yaw"]),
       e is not None and e["Properties"].get("Resource") == A27.get("template") and
       e["Properties"]["Door"].get("Opening") == "SLIDING_HORIZONTALLY" and e["Properties"]["Door"].get("DoorType") == "INTERACTIVE"
       and math.hypot(pe[0] - dr["pivot"][0], pe[1] - dr["pivot"][1]) < 0.001 and abs(pe[2] - dr["floor"] - LIFT27) < 0.001
       and abs(((_yaw27(e) - dr["yaw"]) + 180.0) % 360.0 - 180.0) < 0.01 and dd.get("fitting") == "airlock" and
       abs(dd["x"] - dr["pivot"][0]) < 0.001 and abs(dd["y"] - dr["pivot"][1]) < 0.001 and abs(dd["z"] - dr["floor"]) < 0.001 and
       abs(dd["cy"] - dr["pivot"][1]) < 0.001 and abs(dd["yaw"] - dr["yaw"]) < 0.01 and
       (dr["chamber"][1] > 0.99 if did == "D712" else dr["chamber"][1] < -0.99), (did, pe, e and _yaw27(e)))
    if did == "D028":
        ok("D028: its outer face in the round deck's wall (y %.3f: r28, the gate out 11 m with the circle; the gate's header in "
           "that plane), its chamber face 1.1 m into the gangway" % GY25,
           abs(dr["faces"]["outer"] - GY25) < 1e-6 and abs(dr["faces"]["chamber"] - (GY25 - 1.1)) < 1e-6, dr["faces"])
    else:
        _end27 = [o for o in added.values() if o["Name"] == "gangway end wall"]
        _ey27 = max([design(o["Transform"]["Position"])[1] for o in _end27] or [0])
        ok("D712: on its line 3 m short of the ship (y %.3f), sector T3 both sides, the space before the ship's hatch %.2f m "
           "deep (its outer face to the gangway's end)" % (dr["pivot"][1], dr["faces"]["outer"] - (DOOR_Y25 + 0.05)),
           abs(dr["pivot"][1] - (DOOR_Y25 + 3.0)) < 1e-6 and dd.get("sectors") == ["T3", "T3"] and
           dr["faces"]["outer"] - (DOOR_Y25 + 0.05) >= 2.3, (dr["pivot"], dd.get("sectors")))
    # the walls: Cynosure's two door walls and the bulkhead's walls out to the glass, on both faces; the end caps; the top
    dws_ = [o for o in added.values() if o["Name"] == full + " airlock door wall"]
    fls_ = [o for o in added.values() if o["Name"] == full + " airlock bulkhead"]
    ends_ = [o for o in added.values() if o["Name"] == full + " airlock bulkhead end"]
    tops_ = [o for o in added.values() if o["Name"] == full + " airlock bulkhead top"]
    ok("%s: Cynosure's door walls on both faces (white, %.4f upright: 3.6 m), 4 walls out to the gangway's glass, 2 end caps, "
       "a top" % (did, A27.get("wall_scale_z", 0)),
       len(dws_) == 2 and len(fls_) == 4 and len(ends_) == 2 and len(tops_) == 1 and
       all(o["Mesh"]["Path"] == DW27 and o["Mesh"]["Appearance"] == "white" and
           abs(o["Transform"]["Scale"]["Z"] - A27.get("wall_scale_z", 0)) < 1e-4 for o in dws_) and
       all(o["Mesh"]["Path"] == FW27 and o["Mesh"]["Appearance"] == "white" for o in fls_ + ends_),
       (len(dws_), len(fls_), len(ends_), len(tops_)))
    # each face closed: every point of its plane across the gangway (|a| <= 3.99) from the floor to 3.6 m lies in a wall's
    # face facing that way -- the door walls' openings are backed by the door's round plate (radius 2 m round 1.2 m)
    _plate = D27G.get("plate") or {}
    _op = D27G.get("wall_opening") or {}
    _optop = (_op.get("top", 0) + LIFT27) * A27.get("wall_scale_z", 0) - LIFT27
    ok("%s: the door's plate (r %.1f m round %.1f m over its pivot) backs the walls' opening (+-%.2f m, %.3f m high)" % (
           did, _plate.get("radius", 0), _plate.get("centre", 0), _op.get("half", 0), _optop),
       all(math.hypot(a_, h_ - _plate.get("centre", 0)) <= _plate.get("radius", 0) for a_ in (-_op.get("half", 9), _op.get("half", 9))
           for h_ in (-LIFT27, _optop)), _optop)
    miss_ = {}
    for face, sg in (("chamber", 1.0), ("outer", -1.0)):
        rects_ = []
        for o in dws_ + fls_:
            x0, x1 = (-3.02, 0.02) if o["Mesh"]["Path"] == DW27 else (-2.02, 0.02)
            cs, n_ = _face27(o, x0, x1)
            nf_ = _loc27(dr, (dr["pivot"][0] + n_[0], dr["pivot"][1] + n_[1], dr["pivot"][2]))
            if nf_[1] * sg < 0.99999:
                continue
            lc = [_loc27(dr, c) for c in cs]
            if any(abs(c[1] - F27[face]) > 0.001 for c in lc):
                miss_.setdefault(face, []).append(("off its plane", o["Id"][-6:]))
                continue
            rects_.append((min(c[0] for c in lc), max(c[0] for c in lc), min(c[2] for c in lc), max(c[2] for c in lc)))
        for i_ in range(int(2 * 3.99 / 0.025) + 1):
            a_ = -3.99 + i_ * 0.025
            for k_ in range(int(3.6 / 0.025)):
                h_ = -LIFT27 + 0.01 + k_ * 0.025
                if not any(r_[0] - 1e-6 <= a_ <= r_[1] + 1e-6 and r_[2] - 1e-6 <= h_ <= r_[3] + 1e-6 for r_ in rects_):
                    miss_.setdefault(face, []).append((round(a_, 3), round(h_, 3)))
    ok("%s: the bulkhead closed on both faces (no see-through): every point across the gangway from the floor to 3.6 m, "
       "2.5 cm apart, in a wall's face in that face's plane" % did, not miss_, {k_: v_[:3] for k_, v_ in miss_.items()})
    # the ends and the top: from face to face
    eb_ = []
    for o in ends_:
        cs, n_ = _face27(o, -2.02, 0.02)
        lc = [_loc27(dr, c) for c in cs]
        if abs(abs(lc[0][0]) - (A27.get("half", 0) - 0.05)) > 0.002 or any(abs(c[0] - lc[0][0]) > 0.001 for c in lc) or \
                min(c[1] for c in lc) > F27["outer"] + 0.001 or max(c[1] for c in lc) < F27["chamber"] - 0.001 or \
                min(c[2] for c in lc) > -LIFT27 + 0.001 or max(c[2] for c in lc) < 3.6 - LIFT27 - 0.001:
            eb_.append([round(v, 3) for v in lc[0]])
    _tp = design(tops_[0]["Transform"]["Position"]) if tops_ else (0, 0, 0)
    ok("%s: an end cap at each glass side (its face %.2f m out, from face to face, floor to 3.6 m) and a cap over the top" % (
           did, A27.get("half", 0) - 0.05), not eb_ and len(ends_) == 2 and len(tops_) == 1 and
       tops_[0]["Mesh"]["Path"] == ARW26B and abs(_tp[2] - dr["floor"]) < 3.6 + 0.05, eb_)
    # Cynosure's dressing round the door
    want_ = {"frame": 2, "hood": 4, "air conditioning unit": 4, "panel": 2, "screen": 2, "lamp": 1, "screw panel": 27}
    got_ = {k_: len([o for o in added.values() if o["Name"] == "%s airlock %s" % (full, k_)]) for k_ in want_}
    ok("%s: Cynosure's dressing: %s" % (did, ", ".join("%d %s%s" % (v_, k_, "s" if v_ > 1 else "") for k_, v_ in got_.items())),
       got_ == want_, got_)
    top_ = []
    BOX27 = {"tech_shell_a_w200_l80_h300_ext_as.mesh": ((-2.016, -0.008, 0.0), (0.024, 0.881, 2.001)),
             "poor_airconditioner_c.mesh": ((-0.456, -0.643, -0.289), (0.0, 0.643, 0.289))}
    far_ = []
    for o in added.values():
        if not o["Name"].startswith(full + " airlock ") or o["Name"].startswith(full + " airlock bulkhead"):
            continue
        p_ = design(o["Transform"]["Position"])
        la = _loc27(dr, p_)
        if abs(la[0]) > 1.6 or abs(la[1]) > 1.0 or not -0.1 <= la[2] <= 3.6:
            far_.append((o["Name"], [round(v, 3) for v in la]))
        b_ = BOX27.get(o["Mesh"]["Path"].rsplit("\\", 1)[-1])
        if b_:
            s_, q_ = o["Transform"]["Scale"], _qa27(o)
            zt = max(q_rotate(q_, (x_ * s_["X"], y_ * s_["Y"], z_ * s_["Z"]))[2] for x_ in (b_[0][0], b_[1][0])
                     for y_ in (b_[0][1], b_[1][1]) for z_ in (b_[0][2], b_[1][2]))
            if p_[2] + zt > dr["floor"] + A27.get("top_limit", 0) + 0.002:
                top_.append((o["Name"], round(p_[2] + zt - dr["floor"], 3)))
    ok("%s: every piece round the door (within 1.6 m across, 1 m off its plane), the hoods and air conditioners under the roof's "
       "glass (%.2f m over the floor; its underside 3.58)" % (did, A27.get("top_limit", 0)), not top_ and not far_ and
       A27.get("top_limit", 0) <= 3.55, (top_[:2], far_[:2]))
    els_ = {k_: [x_ for x_ in elements.values() if x_["Name"] == "%s airlock %s" % (full, k_)]
            for k_ in ("warning sign", "caution sign", "ground vapour", "cold smoke", "door light", "face light")}
    ok("%s: the outer face's CAUTION and warning decals, its ground vapour and the cold smoke from its air conditioners "
       "(Cynosure's particles); yellow lights over the door on both faces" % did,
       [len(els_[k_]) for k_ in els_] == [1, 1, 1, 2, 2, 2] and
       all(x_["Properties"]["Kind"] == 4 and x_["Properties"]["ResourceExtension"] == ".mi"
           for x_ in els_["warning sign"] + els_["caution sign"]) and
       all(x_["Properties"]["Kind"] == 1 and x_["Properties"]["ResourceExtension"] == ".particle"
           for x_ in els_["ground vapour"] + els_["cold smoke"]) and
       all(_loc27(dr, design(x_["Transform"]["Position"]))[1] < F27["outer"] + 0.05
           for x_ in els_["warning sign"] + els_["caution sign"] + els_["cold smoke"]), {k_: len(v_) for k_, v_ in els_.items()})
    # collision: the bulkhead either side of the doorway, the jambs, over the doorway; the way through clear
    cn_ = {k_: [c for c in collisions.values() if c["Name"] == "%s airlock %s collision" % (full, k_)]
           for k_ in ("bulkhead wall", "jamb wall", "lintel")}
    blocked_, open_ = [], []
    for a_, f_, h_ in ((-2.5, 0.0, 1.0), (2.5, 0.0, 1.0), (-3.9, 0.5, 3.0), (3.9, -0.45, 0.2), (-0.85, 0.0, 1.2),
                       (0.85, 0.2, 2.0), (0.0, 0.0, 3.0), (0.0, 0.5, 3.3)):
        yr = math.radians(dr["yaw"])
        p_ = (dr["pivot"][0] + math.cos(yr) * a_ - math.sin(yr) * f_, dr["pivot"][1] + math.sin(yr) * a_ + math.cos(yr) * f_,
              dr["pivot"][2] + h_)
        if not [c_ for c_ in hits(p_) if c_["Name"].startswith(full + " airlock ")]:
            blocked_.append((a_, f_, h_))
    for a_ in (-0.6, 0.0, 0.6):
        for f_ in (-0.6, -0.3, 0.0, 0.3, 0.6):
            for h_ in (0.3, 1.0, 1.8, 2.3):
                yr = math.radians(dr["yaw"])
                p_ = (dr["pivot"][0] + math.cos(yr) * a_ - math.sin(yr) * f_,
                      dr["pivot"][1] + math.sin(yr) * a_ + math.cos(yr) * f_, dr["floor"] + h_)
                b_ = [c_["Name"] for c_ in hits(p_) if not c_["Name"].endswith(("floor collision", "ceiling collision"))]
                if b_:
                    open_.append((a_, f_, h_, b_[:1]))
    ok("%s: collision round the doorway -- the bulkhead either side (2), the jambs (2), over the door (1) -- and the way "
       "through clear of static collision (the door's own closes it)" % did,
       [len(cn_[k_]) for k_ in cn_] == [2, 2, 1] and not blocked_ and not open_, (blocked_[:3], open_[:3]))
# the steam: the server's config puts its jets in the door's grooves and bands as measured
_cfg27 = os.path.join(os.path.dirname(os.path.abspath(world_path)), "..", "resources", "crystal_palace", "shared", "config.lua")
if os.path.exists(_cfg27):
    _ct27 = open(_cfg27).read()
    _st27 = _ct27[_ct27.index("steam = {", _ct27.index("airlock = {")):]
    _st27 = _st27[:_st27.index("\n        },")]

    def _num27(block, key):
        m_ = re.search(r"\b%s = \{[^}]*\}" % block, _st27)
        m2_ = m_ and re.search(r"\b%s = (-?[0-9.]+)" % key, m_.group(0))
        return float(m2_.group(1)) if m2_ else None
    _tb, _bb = D27G.get("top_band") or {}, D27G.get("bottom_band") or {}
    _want27 = {("sides", "across"): _g27.get("across"), ("sides", "depth"): _g27.get("depth"),
               ("sides", "from"): round(_g27.get("from", 0) + LIFT27 + 0.0, 3), ("sides", "to"): round(_g27.get("to", 0) + LIFT27, 3),
               ("top", "up"): round(_tb.get("up", 0) + LIFT27, 3), ("top", "depth"): _tb.get("depth"),
               ("bottom", "up"): round(_bb.get("up", 0) + LIFT27, 3), ("bottom", "depth"): _bb.get("depth")}
    _bad27 = [(k_, _num27(*k_), v_) for k_, v_ in _want27.items() if _num27(*k_) is None or abs(_num27(*k_) - v_) > 0.0015]
    _tf, _tt = _num27("top", "from"), _num27("top", "to")
    ok("the airlock's steam (config.airlock.steam) in the door's crevices as measured: the grooves (%.3f across, %.3f deep, "
       "%.2f..%.2f m over the floor), the band over the leaf (%.3f m up) and under it (%.3f m), %.3f deep" % (
           _g27.get("across", 0), _g27.get("depth", 0), _want27[("sides", "from")], _want27[("sides", "to")],
           _want27[("top", "up")], _want27[("bottom", "up")], _tb.get("depth", 0)),
       not _bad27 and _tf is not None and _tt is not None and -_tb.get("half", 0) <= _tf < _tt <= _tb.get("half", 0) and
       'effect = "ep1\\\\fx\\\\quest\\\\q305\\\\cerberus\\\\q305_cerberus_steam_jet.effect"' in _st27 and
       re.search(r'doors = \{ D028 = \{ arrive = "front" \}, D713 = \{ arrive = "front" \}, D715 = \{ arrive = "front" \} \}',
                 _ct27) is not None, _bad27)
else:
    print("  (resources/crystal_palace not next to the world: the steam's config is not checked here)")
# the strips along the gangway's glass end at the bulkheads (none runs into one); the roof beam at the gate gone
_cross27 = []
if ld is not None:
    for v in ld["Changes"]["Added"].values():
        if v["Name"] != "accent floor line":
            continue
        p_, t_, n_, len_ = _strip24(v)
        pd_ = (p_[0] - SX, p_[1] - SY, p_[2] - SZ)
        for dr in (A27.get("doors") or []):
            y0_, y1_ = sorted((dr["faces"]["chamber"], dr["faces"]["outer"]))
            ys_ = (pd_[1] - t_[1] * len_ / 2.0, pd_[1] + t_[1] * len_ / 2.0)
            if abs(pd_[0] - XC25) <= 4.01 and abs(pd_[2] - DECK25) < 0.1 and min(ys_) < y1_ - 0.005 and max(ys_) > y0_ + 0.005:
                _cross27.append((v["Id"][-6:], dr["id"], [round(y_, 3) for y_ in ys_]))
_ss27 = (A27.get("side_strips") or {})
ok("no accent strip runs into a bulkhead: %d along the glass cut at their faces (+%d pieces); the roof beam at the gate gone "
   "(it stood in r25's thin bulkhead)" % (len(_ss27.get("cut") or []), _ss27.get("added", 0)),
   not _cross27 and len(_ss27.get("cut") or []) == 4 and _ss27.get("added") == 2 and
   not [o for o in added.values() if o["Name"] == "sky port gangway roof beam" and abs(design(o["Transform"]["Position"])[1] - DY025) < 0.05],
   _cross27[:3])

# ============================================================================================== r28
# The owner (2026-11-19): "the sky deck needs arrival entrance and desk for staff and checkpoints like ncx spaceport has
# with scanners ... extend the lobby out ... 1 or 2 more shuttles and entrances around the lobby skydeck ... make it wrap
# around in a perfect circle". The Sky Deck a circle of r 33 round the station's axis, dock 1 turned 120 and 240 degrees
# for docks 2 and 3, an NCX-style checkpoint between each dock's gate and the deck -- a project of its own
# (world/crystal_palace_skyport.ncwe, the resource crystal_palace_skyport).
print("== r28: the round Sky Deck, three docks, the arrival checkpoints")
ok("the layout records r28 and the Sky Port's project is there (%s)" % R28.get("file"), bool(R28) and spd is not None, SP_PATH)
if spd is not None:
    _sz28 = os.path.getsize(SP_PATH)
    _cnt28 = (R28.get("counts") or {}).get("skyport") or {}
    ok("the project: \"Crystal Palace - Sky Port\", %d added, %d elements, %d collision boxes, %.2f MiB" % (
        len(s_added), len(s_elements), len(s_collisions), _sz28 / 1048576.0),
       spd.get("Name") == "Crystal Palace - Sky Port" and spd.get("Id") == "7d2e5c1a-28a0-4b8e-9c31-5a3f0b2d6e28" and
       len(s_elements) - sum(1 for o_ in s_elements.values() if (o_.get("Name") or "").startswith("walkway "))
       == _cnt28.get("elements") + len(((R29.get("dome") or {}).get("clouds") or {}).get("lights") or []) and
       len(s_collisions) - sum(1 for o_ in s_collisions.values() if (o_.get("Name") or "").startswith("walkway ") or "seat collision (r44)" in (o_.get("Name") or ""))
       == _cnt28.get("collisions") and
       _sz28 < 64 * 1048576 and not spd["Changes"]["Modified"], (_cnt28, len(s_added), len(s_elements), len(s_collisions)))
    RR28 = R28.get("radius", 33.0)
    C28 = R28.get("centre") or [CX, CY]
    # the wall: every piece's line on the circle (its pivot within the module's depth of it)
    _walls28 = [o for o in s_added.values() if o["Name"] == "sky deck wall"]
    _off28 = [round(math.hypot(design(o["Transform"]["Position"])[0] - C28[0], design(o["Transform"]["Position"])[1] - C28[1]), 2)
              for o in _walls28]
    _gates28 = R28.get("gates") or []
    _ends28 = [p_ for w_ in (R28.get("wall") or []) for p_ in (w_["a"], w_["b"])]
    _onc28 = all(abs(math.hypot(p_[0] - C28[0], p_[1] - C28[1]) - RR28) < 0.01 or
                 any(math.hypot(p_[0] - g_[k_][0], p_[1] - g_[k_][1]) < 0.01 for g_ in _gates28 for k_ in ("w", "e")) for p_ in _ends28)
    ok("the round wall: %d pieces, every chord's ends on the circle of r %.1f (or at a gate's corner), every piece on its line" % (
        len(_walls28), RR28), _walls28 and _onc28 and all(RR28 - 1.5 <= r_ <= RR28 + 0.5 for r_ in _off28) and len(_gates28) == 3,
       (min(_off28 or [0]), max(_off28 or [0])))
    # the floor: everywhere between the lift core and the wall (sampled every 4 degrees at four radii), as the game has it
    _hole28 = [(a_, r_) for a_ in range(0, 360, 4) for r_ in (21.0, 25.0, 29.0, RR28 - 0.3)
               if not floor15((C28[0] + r_ * math.cos(math.radians(a_)), C28[1] + r_ * math.sin(math.radians(a_)), 4416.0))]
    ok("floor all round the round deck (every 4 degrees at r 21, 25, 29 and 32.7)", not _hole28, _hole28[:4])
    _DW28 = ("ONE", "TWO", "THREE")
    for d_ in (R28.get("docks") or []):
        n_, rot_ = d_["n"], d_["rot"]
        ix_, iy_ = d_["checkpoint"]["inward"]
        sfx_ = "" if n_ == 1 else " (dock %d)" % n_
        # the gate and the hatch: their doors in the layout, at the round wall's line on the dock's axis
        _gd = next((dd for dd in DR if dd["id"] == d_["gate"]), None)
        _hd = next((dd for dd in DR if dd["id"] == d_["hatch"]), None)
        _u_gate = None if _gd is None else -((_gd["cx"] - C28[0]) * ix_ + (_gd["cy"] - C28[1]) * iy_)
        ok("dock %d (%d deg): its gate %s and hatch %s, the gate's door on the round wall's line (%.2f m out on the dock's axis)" % (
            n_, rot_, d_["gate"], d_["hatch"], _u_gate or 0), _gd is not None and _hd is not None and
           _u_gate is not None and abs(_u_gate - R28.get("u_gate", 33.0)) < 1.2, (_gd and (_gd["cx"], _gd["cy"])))
        # the three scanner gates where the layout has them (bottom and top), on both projects' view
        _sg = [o for o in s_added.values() if o["Name"] == "checkpoint scanner gate" + sfx_]
        _bad_sg = [g_["n"] for g_ in d_["checkpoint"]["gates"] if not any(
            math.hypot(design(o["Transform"]["Position"])[0] - g_["x"], design(o["Transform"]["Position"])[1] - g_["y"]) < 0.01
            for o in _sg)]
        ok("dock %d: three scanner gates (Arasaka's security gate) where the layout says, turned with the dock" % n_,
           len(_sg) == 3 and not _bad_sg and all(abs(((yaw_of(o) - rot_) + 180.0) % 360.0 - 180.0) < 0.05 for o in _sg), (len(_sg), _bad_sg))
        # the band's letters read left to right from where they are seen: ARRIVALS / DOCK n from the lobby, SECURITY
        # from the gangway's side (r28 QA: they showed through each other when both faces stood on one line)
        def _reads(names_pred, right_):
            ls_ = [o for o in s_added.values() if names_pred(o["Name"])]
            rows_ = {}
            for o in ls_:
                p_ = design(o["Transform"]["Position"])
                rows_.setdefault(round(p_[2], 1), []).append((p_[0] * right_[0] + p_[1] * right_[1], o["Name"]))
            return [ "".join(nm_.split(" ")[-1] if not nm_.endswith(")") else nm_.split(" (dock")[0].split(" ")[-1]
                             for _, nm_ in sorted(r_)) for _, r_ in sorted(rows_.items(), reverse=True)]
        _lobby = _reads(lambda nm_: nm_.startswith("checkpoint sign (dock %d) " % n_), (-iy_, ix_))
        _arr = _reads(lambda nm_: nm_.startswith("checkpoint sign ") and not nm_.startswith("checkpoint sign (") and
                      nm_.endswith(sfx_) and len(nm_.replace(sfx_, "").split(" ")[-1]) == 1, (iy_, -ix_))
        ok("dock %d: the sign band reads ARRIVALS over DOCK %s from the lobby and SECURITY from the gangway's side" % (n_, _DW28[n_ - 1]),
           _lobby == ["ARRIVALS", "DOCK" + _DW28[n_ - 1]] and _arr == ["SECURITY"], (_lobby, _arr))
        # the staff desk: the counter and its collision, its SECURITY, the staff's point behind it
        _dk = [o for o in s_added.values() if o["Name"] == "checkpoint desk" + sfx_]
        _dc = [c_ for c_ in s_collisions.values() if c_["Name"] == "checkpoint desk collision" + sfx_]
        ok("dock %d: the staff desk (a marble counter, its collision) by the checkpoint's way out" % n_, len(_dk) == 1 and len(_dc) == 1,
           (len(_dk), len(_dc)))
    # the package: crystal_palace_skyport, exported by NCWE Studio from this very project
    _res28 = os.path.join(os.path.dirname(os.path.abspath(world_path)), "..", "resources", "crystal_palace_skyport")
    if os.path.isdir(_res28):
        _man28 = json.loads(open(os.path.join(_res28, "ncwe-export.json"), "rb").read().decode("utf-8-sig"))
        _o7728 = open(os.path.join(_res28, "open77.lua")).read()
        _zip28 = os.path.join(_res28, _man28.get("package") or "dist/crystal-palace-skyport.zip")
        _zb28 = open(_zip28, "rb").read() if os.path.exists(_zip28) else b""
        ok("the resource crystal_palace_skyport %s: Studio's export of this project (%d added, %d elements), its package as its "
           "manifest says (%d bytes, sha256 %s...), preloaded as crystal_palace_skyport-assets" % (
               _man28.get("version"), _man28["changes"]["Added"], _man28["changes"]["Elements"], len(_zb28), _man28.get("sha256", "")[:12]),
           _man28.get("projectId") == spd.get("Id") and _man28.get("resource") == "crystal_palace_skyport" and
           _man28["changes"]["Added"] == _raw_count(SP_PATH) and _man28["changes"]["Elements"] == len(s_elements) and
           not _man28["changes"]["Transformed"] and not _man28["changes"]["Deleted"] and
           hashlib.sha256(_zb28).hexdigest() == _man28.get("sha256") and len(_zb28) == _man28.get("bytes") and
           "sourceExport" not in _man28 and re.search(r'^resource "crystal_palace_skyport"$', _o7728, re.M) and
           re.search(r'^version "%s"$' % re.escape(_man28.get("version", "")), _o7728, re.M) and
           re.search(r'^preload_mod "%s"$' % re.escape(_man28.get("package", "")), _o7728, re.M) and
           _man28.get("requiredMod") == "crystal_palace_skyport-assets", _man28.get("projectId"))
    else:
        print("  (resources/crystal_palace_skyport not next to the world: the package is not checked here)")

# ------------------------------------------------------------------------------------------------ r28b: the CCTV
CC28B = (L.get("r28b") or {}).get("cctv")
if CC28B:
    print("== r28b: the palace's CCTV -- security cameras round the palace, six CCTV screens on the dome's video wall")
    _cams, _scrs = CC28B["cameras"], CC28B["screens"]
    ok("%d cameras, CAM01..CAM%02d, in %d areas (at least 12)" % (len(_cams), len(_cams), len(set(c_["sector"] for c_ in _cams))),
       [c_["id"] for c_ in _cams] == ["CAM%02d" % (i_ + 1) for i_ in range(len(_cams))] and len(_cams) >= 12 and
       len(set(c_["sector"] for c_ in _cams)) >= 12, [c_["id"] for c_ in _cams])
    # every lens has its housing: a camera mesh AHEAD m behind and DROP m above it (the docks': r28's on the bands)
    _hm = [design(o["Transform"]["Position"]) for o in added.values() if o.get("Name") == "cctv camera"]
    _hb = [design(o["Transform"]["Position"]) for o in s_added.values() if (o.get("Name") or "").startswith("checkpoint security camera")]
    _hmt = [design(o["Transform"]["Position"]) for o in added.values() if o.get("Name") == "maintenance security camera"]
    _hd28 = math.hypot(CC28B["ahead"], CC28B["drop"])
    _miss = []
    for c_ in _cams:
        pool_ = _hb if c_["mount"] == "r28 band camera" else (_hmt if c_["mount"] == "ceiling (r18)" else _hm)
        dmin_ = min((math.dist((c_["x"], c_["y"], c_["z"]), q_) for q_ in pool_), default=99.0)
        if abs(dmin_ - _hd28) > 0.01:
            _miss.append((c_["id"], round(dmin_, 3)))
    _nmt = sum(1 for c_ in _cams if c_["mount"] == "ceiling (r18)")
    ok("every camera's lens has its housing %.2f m behind and %.2f m over it (%d new cctv camera meshes; the three docks' "
       "are r28's on their sign bands, the maintenance level's %d r18's under its ceiling)" % (CC28B["ahead"], CC28B["drop"],
                                                                                               len(_hm), _nmt),
       not _miss and len(_hm) == CC28B["meshes"] == len(_cams) - 3 - _nmt and _nmt == len(_hmt) == 3, (_miss, len(_hm), _nmt))
    _bads = [(c_["id"], c_["sector"], sector_at(c_["x"], c_["y"], c_["z"])) for c_ in _cams
             if sector_at(c_["x"], c_["y"], c_["z"]) != c_["sector"]]
    ok("each lens lies in the area its camera is named for (the resource's first-match sector rule)", not _bads, _bads)
    _inside = [(c_["id"], [h_["Name"] for h_ in hits((c_["x"], c_["y"], c_["z"]))][:2]) for c_ in _cams
               if hits((c_["x"], c_["y"], c_["z"]))]
    ok("no lens inside a collision box (nothing solid where a render camera sits)", not _inside, _inside)
    _badv = [c_["id"] for c_ in _cams if not (-30.0 <= c_["pitch"] <= -5.0 and 60.0 <= c_["fov"] <= 80.0 and -180.0 <= c_["yaw"] <= 180.0)]
    ok("every view looks down into its room (pitch -5..-30 degrees, fov 60..80, yaw -180..180)", not _badv, _badv)
    # a wall camera's housing has its back to a wall: a collision box or a mesh's face within 0.3 m behind its bracket is
    # not checked here (the mounts were measured with rays in NCWE Studio); its lens looks away from the wall
    # the six screens: on the monitoring wall, its fourth row's middle six, relabelled CCTV n / LIVE, facing the desks
    _mo = L["r15"]["monitoring"]
    _desks = _mo["desks"]
    _badscr = []
    _scrs_mt = [s_ for s_ in _scrs if s_.get("wall") == "maintenance"]
    _scrs = [s_ for s_ in _scrs if s_.get("wall", "dome") == "dome"]
    for s_ in _scrs:
        t_ = math.radians(s_["th"])
        # the wall screen under the panel: its mesh's pivot is its corner, half its width (0.56 m) along the wall from the
        # middle, its bottom 0.315 m under the panel's middle
        scr_ = [o for o in added.values() if o.get("Name") == "monitoring screen" and
                abs(math.hypot(design(o["Transform"]["Position"])[0] - s_["x"], design(o["Transform"]["Position"])[1] - s_["y"]) - 0.56) < 0.01 and
                abs(design(o["Transform"]["Position"])[2] - (s_["z"] - 0.315)) < 0.01]
        lx_, ly_ = CX + (_mo["r"] - 0.04) * math.cos(t_), CY + (_mo["r"] - 0.04) * math.sin(t_)
        line_ = lambda dz_: sorted((o.get("Name") or "")[len("monitoring label "):] for o in added.values()
                                   if (o.get("Name") or "").startswith("monitoring label ") and
                                   math.hypot(design(o["Transform"]["Position"])[0] - lx_, design(o["Transform"]["Position"])[1] - ly_) < 0.6
                                   and abs(design(o["Transform"]["Position"])[2] - (s_["z"] - 0.315 + dz_)) < 0.002)
        want_id = sorted("CCTV%d" % s_["n"])
        facing_ = all((d_["x"] - s_["x"]) * s_["nx"] + (d_["y"] - s_["y"]) * s_["ny"] > 1.0 for d_ in _desks)
        if (len(scr_) != 1 or line_(-0.115) != want_id or line_(-0.2) != sorted("LIVE") or
                abs(s_["nx"] + math.cos(t_)) > 1e-5 or abs(s_["ny"] + math.sin(t_)) > 1e-5 or not facing_ or
                (s_["w"], s_["h"]) != (1.12, 0.63)):
            _badscr.append((s_["n"], len(scr_), line_(-0.115), line_(-0.2), facing_))
    ok("six CCTV screens: wall screens of the monitoring wall (1.12 x 0.63 m), each labelled CCTV n / LIVE (their penthouses' "
       "labels gone), facing the operator desks", len(_scrs) == 6 and not _badscr and
       [s_["was"] for s_ in _mo["screens"] if s_.get("was")] == ["PH13", "PH14", "PH15", "PH16", "PH17", "PH18"], _badscr)
    # r36: the maintenance level's security office -- the camera wall's middle two columns (CCTV 7..12): each panel over
    # one of the wall's screens (its face 6 cm off the west wall, facing the room and the security desk), in sector MT;
    # the walls' sectors; the level's three ceiling cameras (CAM17..19) are the CCTV's too
    print("== r36: the CCTV down in the maintenance level (its security office's camera wall, its three cameras)")
    _mwall = [design(o["Transform"]["Position"]) for o in added.values() if o.get("Name") == "maintenance camera screen"]
    _badmt = []
    for s_ in _scrs_mt:
        # the wall screen (the 1.5 m wall screen mesh, scaled 1.7/1.5 x 0.95; its pivot at its right edge, local x -1.5..0:
        # anchor (-0.75, 0.05, 0) turned by yaw -90) under the panel: its pivot 0.85 m south of the middle (the next
        # column's 0.95 m north of it), its bottom 0.475 m under it
        under_ = [q_ for q_ in _mwall if abs(q_[1] - (s_["y"] - 0.85)) < 0.02 and abs(q_[2] - (s_["z"] - 0.475)) < 0.01]
        if (len(under_) != 1 or abs(s_["x"] - (-15012.0 + 0.06)) > 1e-6 or (s_["nx"], s_["ny"]) != (1.0, 0.0) or
                (s_["w"], s_["h"]) != (1.7, 0.95) or sector_at(s_["x"] + 1.0, s_["y"], s_["z"]) != "MT"):
            _badmt.append((s_["n"], len(under_), s_["x"], sector_at(s_["x"] + 1.0, s_["y"], s_["z"])))
    _desk_mt = [design(o["Transform"]["Position"]) for o in added.values() if o.get("Name") == "maintenance security desk"]
    ok("six more CCTV screens on the maintenance security office's camera wall (CCTV 7..12, 1.7 x 0.95 m, facing east into "
       "the room and its desk, in sector MT)", [s_["n"] for s_ in _scrs_mt] == list(range(7, 13)) and not _badmt and
       len(_desk_mt) == 1 and all((_desk_mt[0][0] - s_["x"]) > 2.0 for s_ in _scrs_mt), (_badmt, [s_["n"] for s_ in _scrs_mt]))
    ok("the walls' sectors: the dome's T2/T2M/T2S, the maintenance level's MT",
       CC28B.get("walls") == {"dome": ["T2", "T2M", "T2S"], "maintenance": ["MT"]}, CC28B.get("walls"))
    _mtc = [c_ for c_ in _cams if c_["sector"] == "MT"]
    ok("the maintenance level's three cameras are the CCTV's (CAM17..19: lobby, corridor, security office), tilted down "
       "as their housings", [c_["id"] for c_ in _mtc] == ["CAM17", "CAM18", "CAM19"] and
       [c_["name"] for c_ in _mtc] == ["Maintenance lobby", "Maintenance corridor", "Maintenance security office"] and
       sum(1 for o in added.values() if o.get("Name") == "maintenance security camera" and
           not o["Transform"]["Rotation"].get("IsIdentity") and
           math.hypot(o["Transform"]["Rotation"]["X"], o["Transform"]["Rotation"]["Y"]) > 0.08) == 3, _mtc)
    # r28b.2: the CCTV view's body spots -- where a watcher's body waits by a far camera (hidden, non-solid, held still):
    # on a floor by the camera, a standing body clear of anything solid, out of the camera's picture, in the camera's own
    # area, and away from what reacts to a body (doors, Brendan, the lifts' landings, the checkpoints)
    print("== r28b.2: the CCTV view's body spots")
    _bodies = [(c_, c_.get("body")) for c_ in _cams]
    ok("every camera has a body spot (generator/cctv_bodies.json, in the layout)", all(b_ for _, b_ in _bodies),
       [c_["id"] for c_, b_ in _bodies if not b_])
    _bfloor, _bclear, _bnear, _barea = [], [], [], []
    for c_, b_ in _bodies:
        if not b_:
            continue
        under_ = [h_ for h_ in hits((b_["x"], b_["y"], b_["z"] - 0.05))]
        if not under_:
            _bfloor.append((c_["id"], b_["z"]))
        for dz_ in (0.15, 0.6, 1.1, 1.6, 1.9):
            for a_ in range(0, 360, 45):
                pt_ = (b_["x"] + 0.35 * math.cos(math.radians(a_)), b_["y"] + 0.35 * math.sin(math.radians(a_)), b_["z"] + dz_)
                hh_ = hits(pt_)
                if hh_:
                    _bclear.append((c_["id"], round(dz_, 2), hh_[0]["Name"]))
                    break
        across_ = math.hypot(b_["x"] - c_["x"], b_["y"] - c_["y"])
        if not (across_ <= 7.0 and 0.8 <= c_["z"] - b_["z"] <= 10.0):
            _bnear.append((c_["id"], round(across_, 2), round(c_["z"] - b_["z"], 2)))
        if sector_at(b_["x"], b_["y"], b_["z"] + 1.0) != c_["sector"]:
            _barea.append((c_["id"], c_["sector"], sector_at(b_["x"], b_["y"], b_["z"] + 1.0)))
    ok("each spot stands on a floor (a collision box under it)", not _bfloor, _bfloor)
    ok("a standing body fits at each spot (nothing solid within 0.35 m from 0.15 m to 1.9 m over the floor)", not _bclear, _bclear[:4])
    ok("each spot is by its camera (within 7 m across, 0.8..10 m under the lens)", not _bnear, _bnear)
    ok("each spot is in its camera's own area (its streamed room)", not _barea, _barea)

    def _framed(c_, pt_):
        h_, p_ = math.radians(c_["yaw"]), math.radians(c_["pitch"])
        f_ = (-math.sin(h_) * math.cos(p_), math.cos(h_) * math.cos(p_), math.sin(p_))
        d_ = (pt_[0] - c_["x"], pt_[1] - c_["y"], pt_[2] - c_["z"])
        ahead_ = sum(a * b for a, b in zip(d_, f_))
        if ahead_ <= 0.05:
            return False
        r_ = (math.cos(h_), math.sin(h_), 0.0)
        u_ = (f_[1] * r_[2] - f_[2] * r_[1], f_[2] * r_[0] - f_[0] * r_[2], f_[0] * r_[1] - f_[1] * r_[0])
        if u_[2] < 0:
            u_ = tuple(-v for v in u_)
        hf_ = math.tan(math.radians(c_["fov"]) / 2.0)
        return (abs(sum(a * b for a, b in zip(d_, r_))) <= ahead_ * hf_ and
                abs(sum(a * b for a, b in zip(d_, u_))) <= ahead_ * hf_ * 9.0 / 16.0)
    _bseen = [c_["id"] for c_, b_ in _bodies if b_ and (_framed(c_, (b_["x"], b_["y"], b_["z"] + 0.2)) or
                                                       _framed(c_, (b_["x"], b_["y"], b_["z"] + 1.8)))]
    ok("no spot is in its camera's picture (the watcher never sees the waiting body)", not _bseen, _bseen)
    _react = []
    for c_, b_ in _bodies:
        if not b_:
            continue
        for d_ in (L.get("r17") or {}).get("doors", []):
            dx_, dy_ = d_.get("cx", d_["x"]), d_.get("cy", d_["y"])
            if abs(b_["z"] - d_["z"]) < 4.0 and math.hypot(b_["x"] - dx_, b_["y"] - dy_) < max(3.0, d_.get("w", 2.0) / 2.0 + 1.5):
                _react.append((c_["id"], "door " + d_["id"]))
        for m_ in (L.get("r25") or {}).get("brendans", []):
            if abs(b_["z"] - m_["z"]) < 4.0 and math.hypot(b_["x"] - m_["x"], b_["y"] - m_["y"]) < 5.0:
                _react.append((c_["id"], "Brendan " + m_["id"]))
        for e_ in ch["Elevators"].values():
            ex_, ey_, ez_ = design(e_["Position"])
            for f_ in e_["Floors"]:
                if abs(b_["z"] - (ez_ + f_["Height"])) < 4.0 and math.hypot(b_["x"] - ex_, b_["y"] - ey_) < 9.0:
                    _react.append((c_["id"], "lift " + e_["Name"]))
        for dk_ in (L.get("r28") or {}).get("docks", []):
            zn_ = (dk_.get("checkpoint") or {}).get("zone")
            if zn_:
                a_ = math.radians(zn_["yaw"])
                lx_ = (b_["x"] - zn_["x"]) * math.cos(a_) + (b_["y"] - zn_["y"]) * math.sin(a_)
                ly_ = -(b_["x"] - zn_["x"]) * math.sin(a_) + (b_["y"] - zn_["y"]) * math.cos(a_)
                if abs(lx_) <= zn_["hx"] + 1.5 and abs(ly_) <= zn_["hy"] + 1.5 and zn_["z0"] - 2 <= b_["z"] <= zn_["z1"] + 2:
                    _react.append((c_["id"], "checkpoint %d" % dk_["n"]))
    ok("no spot where something reacts to a body (3 m of a door's opening, 5 m of Brendan, 9 m of a lift at its floors, "
       "1.5 m of a checkpoint's scanner zone)", not _react, _react[:4])

print("== r28c: the West Lift, a third lift in the main core")


def coll_aabb_d(c):
    """A collision box's (first shape's) axis box in the design frame."""
    x, y, z, hx, hy, hz, a = box_parts(c)
    ex, ey = abs(hx * math.cos(a)) + abs(hy * math.sin(a)), abs(hx * math.sin(a)) + abs(hy * math.cos(a))
    return [((x - ex, y - ey, z - hz), (x + ex, y + ey, z + hz))]


if R28C:
    _wl = [e for e in ch["Elevators"].values() if e.get("Name") == R28C["lift"]["name"]]
    _gl = [e for e in ch["Elevators"].values() if e.get("Name") == "Grand Lift"]
    ok("eight elevators, the West Lift one of them", len(ch["Elevators"]) == 8 and len(_wl) == 1 and len(_gl) == 1,
       (len(ch["Elevators"]), len(_wl)))
    if _wl and _gl:
        _w, _g = _wl[0], _gl[0]
        _wx, _wy, _wz = design(_w["Position"])
        ok("where the layout says, its doors to +x (yaw 90), the Grand Lift's type and speed, its panels on the left",
           abs(_wx - R28C["lift"]["x"]) < 1e-3 and abs(_wy - R28C["lift"]["y"]) < 1e-3 and abs(_wz - R28C["lift"]["base_z"]) < 1e-3
           and _w["Yaw"] == 90 and _w["TypeInfo"] == _g["TypeInfo"] and _w["Speed"] == _g["Speed"] and _w.get("PanelOnLeft") is True
           and _w.get("Shaft") is False, (_wx, _wy, _wz, _w["Yaw"]))   # r37.3: NCWE's invisible shafts off (build373 E)
        _gstops = {round(design(_g["Position"])[2] + f["Height"], 3): f["Name"] for f in _g["Floors"]}
        _wstops = [(round(_wz + f["Height"], 3), f["Name"]) for f in _w["Floors"]]
        ok("its six stops are the Grand Lift's public ones, named as the Grand Lift names them (the staff-only Maintenance "
           "and Head Admin Dome left out)", [z_ for z_, n_ in _wstops] == [3918.0, 4055.0, 4116.0, 4192.0, 4250.0, 4416.0]
           and all(_gstops.get(z_) == n_ for z_, n_ in _wstops) and all(f["Door"] for f in _w["Floors"]), _wstops)
        ok("it waits at the Sky Port - Sky Deck (start floor 5)", _w["StartFloor"] == 5 and
           _w["Floors"][5]["Name"] == "Sky Port - Sky Deck")
    _S = _WS28C
    _GS = (-15000.01, -14992.99, -5003.51, -4997.28)
    _NS = (-15007.01, -14999.99, -5002.22, -4995.99)
    ok("its shaft against the North Lift's back, 1.49 m west of the Grand Lift's, overlapping neither",
       abs(_S["y1"] - _NS[2]) < 1e-3 and abs(_GS[0] - _S["x1"] - 1.49) < 0.01 and _S["x0"] < _NS[0] and _S["x1"] < _NS[1], _S)
    ok("from the plinth (3912.9, the cinema stop less the type's 5.1 m) to the dome floor's slab (walls to 4425.98, roof "
       "4425.93)", abs(_S["z0"] - 3912.9) < 1e-6 and abs(_S["z1"] - 4425.98) < 1e-6 and abs(_S["roof"] - 4425.93) < 1e-6, _S)
    _n_mod28 = sum(1 for o in added.values() if o["Name"] in ("West Lift shaft front", "West Lift shaft side", "West Lift shaft back")
                   and _is_ar_wall(o["Mesh"]["Path"]))
    ok("every wall panel of its shaft has its inside twin (%d), glowing lines up its eight corners" % _n_mod28,
       cnt("West Lift shaft inside") == _n_mod28 == _S["skin"] and cnt("West Lift shaft corner light") == _S["corner_lights"] > 100
       and cnt("West Lift shaft inside corner light") == _S["inside_corner_lights"] > 100,
       (cnt("West Lift shaft inside"), _n_mod28, _S["skin"]))
    ok("roof, ceiling, pit and underside closed (%d, %d, %d, %d)" % tuple(cnt("West Lift shaft " + k_) for k_ in
                                                                         ("roof", "ceiling", "pit", "underside")),
       all(cnt("West Lift shaft " + k_) >= 2 for k_ in ("roof", "ceiling", "pit", "underside")))
    # the cabin's path: from the pit to a cabin's height over the Sky Deck stop, no collision box at all
    _cab = R28C["cabin"]
    _cpath = []
    for c in collisions.values():
        for mn_, mx_ in coll_aabb_d(c):
            if (mx_[0] > _cab[0] - 0.03 and mn_[0] < _cab[1] + 0.03 and mx_[1] > _cab[2] - 0.03 and mn_[1] < _cab[3] + 0.03
                    and mx_[2] > 3912.95 and mn_[2] < 4420.0):
                _cpath.append(c["Name"])
    ok("nothing solid in the cabin's path, pit to the Sky Deck stop and a cabin's height over it", not _cpath, sorted(set(_cpath))[:4])
    # at every stop: a doorway in the front, the glass beside it, the surround, the portal with its name, the sill
    _dx, _dy = R28C["door"]
    _open = []
    for z_ in (3918.0, 4055.0, 4116.0, 4192.0, 4250.0, 4416.0):
        for du_ in (-1.2, 0.0, 1.2):
            for dz_ in (0.3, 1.3, 2.3):
                pt = (_dx - 0.15, _dy + du_, z_ + dz_)
                h_ = [c_["Name"] for c_ in hits(pt)]
                if h_:
                    _open.append((z_, du_, dz_, h_[0]))
    ok("a doorway through the shaft's front at all six stops (no box across it)", not _open, _open[:3])
    _land = R28C.get("landings", [])
    ok("the glass either side of its doors at all six stops (panes over a kick plate, posts, lights)",
       len(_land) == 6 and all(r_["panes"] >= 2 for r_ in _land), [(r_["z"], r_["panes"]) for r_ in _land])
    _old28c = (cnt("West Lift landing door jamb"), cnt("West Lift landing door head"), cnt("West Lift landing door architrave"),
               cnt("West Lift landing door light line"))
    ok("each door's surround: r28c's jambs, head, architrave and glowing line (9 pieces at each of 6 stops) -- since r37 one "
       "frame model at each stop (%d), none of the old pieces left" % cnt("West Lift landing frame (r37)"),
       [r_["pieces"] for r_ in R28C.get("surround", [])] == [9] * 6 and (_old28c == (12, 6, 18, 18) or (
           _old28c == (0, 0, 0, 0) and cnt("West Lift landing frame (r37)") == 6)), _old28c)
    _letters = sorted(o["Name"][-1] for o in added.values() if o["Name"].startswith("West Lift portal sign "))
    ok("a portal at every stop: WEST LIFT over the doors (48 letters), a lintel, its light, amber lights, a landing mat",
       _letters == sorted("WESTLIFT" * 6) and ((cnt("West Lift portal lintel") >= 6 and cnt("West Lift portal light line") == 6)
                                              or (cnt("West Lift portal (r37)") == 6 and cnt("West Lift portal lintel") == 0 and
                                                  cnt("West Lift portal light line") == 0))     # r37: one model a stop
       and ecnt("West Lift portal light") == 12 and ecnt("West Lift landing light") == 6 and cnt("West Lift landing mat") == 6,
       (len(_letters), cnt("West Lift portal lintel"), cnt("West Lift portal (r37)")))
    ok("a sill between the shaft's front and the cabin at every stop, flush with the landing, 5 cm short of the cabin",
       cnt("West Lift landing sill") == 6 and sum(1 for c in collisions.values() if c["Name"] == "West Lift landing sill collision") == 6 and
       abs(R28C["sill"][0] - (_cab[1] + 0.05)) < 1e-6 and abs(R28C["sill"][1] - _S["x1"]) < 1e-6, R28C.get("sill"))
    # the walkways: their west glass ends at the shaft, their end walls start at its front, the trash cans moved on
    _wbad = []
    for c in collisions.values():
        n_ = c["Name"]
        if n_.endswith(" glass collision") and n_.startswith(("Spoke walkway", "Bridge D")):
            for mn_, mx_ in coll_aabb_d(c):
                if mx_[0] < -15001.3 and mn_[0] > -15002.1 and mx_[1] > _S["y0"] + 0.005:
                    _wbad.append(n_)
        if n_.endswith(" end wall collision") and n_.startswith(("Spoke walkway", "Bridge D")):
            for mn_, mx_ in coll_aabb_d(c):
                if abs(mn_[0] - _S["x1"]) > 0.005:
                    _wbad.append(n_)
    ok("the walkways' west glass ends at the shaft's south face, their end walls start at its front", not _wbad, _wbad[:3])
    _cans = [design(o["Transform"]["Position"]) for o in added.values() if o["Name"] == "trash can"]
    _blocking = [(round(x_, 2), round(y_, 2), round(z_, 1)) for x_, y_, z_ in _cans if _dx <= x_ <= _dx + 2.0
                 and abs(y_ - _dy) <= 2.2 and any(abs(z_ - s_) < 0.5 for s_ in (3918.0, 4055.0, 4116.0, 4192.0, 4250.0, 4416.0))]
    ok("no trash can in front of its doors (4 moved past the shaft's south face)", not _blocking and len(R28C.get("moved", [])) == 4,
       _blocking)
    _sec = [s_["id"] for s_ in L["sectors"]]
    ok("its cabin is sector WL (\"West Lift\"), right after the Grand Lift's C0", "WL" in _sec and _sec.index("WL") == _sec.index("C0") + 1)
    if ld is not None:
        _in_sh = []
        for v in l_added.values():
            p_, t_, n_, len_ = _strip24(v)
            for f_ in (-1.0, 0.0, 1.0):
                x_ = p_[0] + t_[0] * f_ * len_ / 2.0 - SX + n_[0] * 0.015
                y_ = p_[1] + t_[1] * f_ * len_ / 2.0 - SY + n_[1] * 0.015
                if _in_west_shaft(x_, y_) and 3912.0 < p_[2] - SZ < 4427.0:
                    _in_sh.append(v.get("Name"))
                    break
        ok("no accent line inside the shaft (%d cut back round it, %.1f m out)" % (R28C["strips"]["strips"], R28C["strips"]["metres_out"]),
           not _in_sh and R28C["strips"]["strips"] > 0, _in_sh[:3])

print("== r29: the Sky Deck's glass dome; the Head Admin Dome 25 m higher")
_D29 = R29.get("dome") or {}
ok("the layout records r29's dome: the admin dome raised 25 m, the glass R 33 from the wall's top (4423.0) to the crown",
   RAISE29 == 25.0 and (_D29.get("glass") or {}).get("r") == 33.0 and (_D29.get("glass") or {}).get("springing") == 4423.0,
   _D29.get("glass"))
if _D29:
    AZ29 = 4426.0 + RAISE29
    _g29 = _D29["glass"]
    ok("the glass meets the raised floor's rim (r %.1f at %.2f, the floor at %.1f)" % (_g29["crown_r"], _g29["crown_z"], AZ29),
       AZ29 - 0.6 < _g29["crown_z"] < AZ29 and abs(math.hypot(_g29["crown_r"], _g29["crown_z"] - 4423.0) - 33.0) < 1e-3)
    _roof29 = [o["Name"] for t_ in ((added, s_added) if spd is not None else (added,)) for o in t_.values()
               if o["Name"] in ("sky deck glass roof", "sky deck roof collar")]
    _roof29 += [c["Name"] for c in collisions.values() if c["Name"] == "sky deck glass roof collision"]
    ok("the flat glass roof is gone (the station's, the Sky Port's, its collision, the collar round the shafts)", not _roof29,
       len(_roof29))
    _dm29 = sorted((o["Name"], tuple(round(v, 3) for v in design(o["Transform"]["Position"])), o["Mesh"]["Path"].split("\\")[-1])
                   for o in added.values() if o["Name"].startswith("sky deck dome "))
    ok("the dome's glass, frame and crown, once each, at the axis on the wall's top", [n_ for n_, _, _ in _dm29] ==
       ["sky deck dome crown", "sky deck dome frame", "sky deck dome glass"] and all(
           pt_ == (CX, CY, 4423.0) and m_.startswith(n_.replace("sky deck dome ", "cp_skydome_")) for n_, pt_, m_ in _dm29), _dm29)
    # nothing of the old dome left between the old floor and the new one (but the shafts going on up and the West Lift's top)
    _left29 = []
    for t_ in (added, elements, collisions) + ((l_added,) if ld is not None else ()):
        for o in t_.values():
            nm_ = o.get("Name") or ""
            if nm_.startswith(("Grand Lift shaft", "North Lift shaft", "West Lift", "sky deck dome")):
                continue
            x_, y_, z_ = design(o["Transform"]["Position"])
            if 4424.5 <= z_ < AZ29 - 1.6 and math.hypot(x_ - CX, y_ - CY) < 19.6:
                _left29.append((nm_, round(z_, 2)))
    ok("nothing of the Head Admin Dome left at its old height (r < 19.6, z 4424.5..%.1f)" % (AZ29 - 1.6), not _left29, _left29[:4])
    _at29 = {}
    for nm_, z_want in (("dome floor", AZ29), ("dome cap", 4441.5 + RAISE29), ("server room floor", 4434.01 + RAISE29),
                        ("head admin desk", AZ29), ("monitoring desk", AZ29)):
        zs_ = sorted({round(design(o["Transform"]["Position"])[2], 2) for o in added.values() if o["Name"] == nm_})
        _at29[nm_] = (zs_[:2], z_want)
    ok("the dome's floor, cap, server room and desks %.0f m up (floor %.1f, cap %.1f)" % (RAISE29, AZ29, 4441.5 + RAISE29),
       all(v_[0] and abs(v_[0][0] - v_[1]) < 0.06 for v_ in _at29.values()), _at29)
    _d700 = [d_ for d_ in (R17.get("doors") or []) if d_["id"] == "D700"]
    ok("the server room's door D700 with it (layout z %.2f)" % (_d700[0]["z"] if _d700 else 0), _d700 and abs(_d700[0]["z"] - (4434.01 + RAISE29)) < 1e-3)
    for nm in ("Grand Lift", "North Lift"):
        cols29 = {}
        for o in added.values():
            if o["Name"] in (nm + " shaft front", nm + " shaft side", nm + " shaft back", nm + " shaft inside") and \
                    _is_ar_wall(o["Mesh"]["Path"]) and abs(o["Transform"]["Rotation"]["X"]) < 1e-6:
                x_, y_, z_ = design(o["Transform"]["Position"])
                key_ = (o["Name"], round(x_, 2), round(y_, 2), round(yaw_of(o)), round(o["Transform"]["Scale"]["X"], 3))
                cols29.setdefault(key_, []).append((z_, z_ + 4.001 * o["Transform"]["Scale"]["Z"]))
        gaps29, n29 = [], 0
        for key_, iv_ in cols29.items():
            iv_.sort()
            if not any(a_ <= 4423.0 + 1e-3 < b_ for a_, b_ in iv_):
                continue
            n29 += 1
            top_ = 4423.0
            for a_, b_ in iv_:
                if b_ <= top_:
                    continue
                if a_ > top_ + 0.03:
                    break
                top_ = max(top_, b_)
            if top_ < AZ29 - 0.05:
                gaps29.append((key_[0], key_[1], key_[2], round(top_, 2)))
        ok("%s: its shaft's walls go on up through the dome, every face's every column closed 4423.0..%.1f (%d columns)" % (nm, AZ29, n29),
           not gaps29 and n29 >= 12, gaps29[:3])
        lines29 = {}
        for o in added.values():
            if o["Name"] in (nm + " shaft corner light", nm + " shaft inside corner light"):
                x_, y_, z_ = design(o["Transform"]["Position"])
                lines29.setdefault((o["Name"], round(x_, 2), round(y_, 2)), []).append((z_, z_ + 8.0 * o["Transform"]["Scale"]["Z"]))
        short29 = []
        for key_, iv_ in lines29.items():
            top_ = max(b_ for _, b_ in iv_)
            iv_.sort()
            run_ = iv_[0][1]
            for a_, b_ in iv_[1:]:
                if a_ > run_ + 0.05:
                    break
                run_ = max(run_, b_)
            if run_ < 4433.95 + RAISE29 - 0.05:
                short29.append((key_, round(run_, 2), round(top_, 2)))
        ok("%s: its corner lines run on unbroken to the raised roof (%.2f)" % (nm, 4433.95 + RAISE29), not short29 and len(lines29) == 16,
           (len(lines29), short29[:2]))
    _ccut29 = [(CX + 6.0, CY, 4455.0), (CX - 6.0, CY + 3.0, 4466.2), (CX, CY - 8.5, 4462.0), (CX + 30.0, CY, 4460.0)]
    ok("the core's cut reaches the raised cap (%.2f): the spire's foot rests on it" % _D29.get("cut_top", 0),
       all(inside_cut(*p_) for p_ in _ccut29) and not inside_cut(CX + 8.0, CY, 4467.5) and abs(_D29.get("cut_top", 0) - 4466.45) < 1e-6,
       [p_ for p_ in _ccut29 if not inside_cut(*p_)])
    _gl29 = [e_ for e_ in ch["Elevators"].values() if e_["Name"] == "Grand Lift"][0]
    _nl29 = [e_ for e_ in ch["Elevators"].values() if e_["Name"] == "North Lift"][0]
    _nltop29 = 396.0 + (105.0 if R30 else 0.0)          # r30: the North Lift's foot 105 m lower, at the opera (3950)
    ok("the lifts stop at the raised dome: the Grand Lift at 543 (world %.1f), the North Lift at %.0f" % (
       _gl29["Position"]["Z"] + 543.0, _nltop29),
       _gl29["Floors"][-1]["Height"] == 518.0 + RAISE29 and _nl29["Floors"][-1]["Height"] == _nltop29 and
       abs(_gl29["Position"]["Z"] - SZ + 543.0 - AZ29) < 1e-6 and abs(_nl29["Position"]["Z"] - SZ + _nltop29 - AZ29) < 1e-6 and
       L["north_lift"]["floors"][-1] == _nltop29 and L["grand_lift"]["floors"][-1] == 543.0)
    _sec29 = {s_["id"]: (s_["z0"], s_["z1"]) for s_ in L["sectors"]}
    ok("sectors: T2 %s, T2S %s, T2M %s; T1 up to %.1f; the lifts' cabins C0, C6 to %.1f" % (
        _sec29.get("T2"), _sec29.get("T2S"), _sec29.get("T2M"), _sec29["T1"][1], _sec29["C0"][1]),
       _sec29["T2"] == (4450.0, 4470.0) and _sec29["T2M"] == (4450.0, 4459.0) and abs(_sec29["T2S"][0] - 4458.01) < 1e-6 and
       _sec29["T1"][1] == 4445.0 and _sec29["C0"][1] == 4460.0 and _sec29["C6"][1] == 4460.0)
    _pt29 = L["points"]
    ok("the dome's points: its entry %.2f, the server room %.2f, the operations desk %.2f" % (
        _pt29["dome_entry"][2], _pt29["server_room"][2], _pt29["monitor_desk"][2]),
       abs(_pt29["dome_entry"][2] - (AZ29 + 0.05)) < 1e-6 and abs(_pt29["server_room"][2] - (4434.06 + RAISE29)) < 1e-6 and
       abs(_pt29["monitor_desk"][2] - (AZ29 + 0.05)) < 1e-6 and L["dome"][2] == AZ29 and L["admin_box"][2] == AZ29)
    _mo29 = (R15.get("monitoring") or {})
    ok("the monitoring office's screens, desks and the CCTV screens with it",
       all(AZ29 < sc_["z"] < AZ29 + 6.0 for sc_ in _mo29.get("screens", [])) and all(abs(d_["z"] - AZ29) < 1e-6 for d_ in _mo29.get("desks", []))
       and all(AZ29 < sc_["z"] < AZ29 + 6.0 for sc_ in ((L.get("r28b") or {}).get("cctv") or {}).get("screens", [])
               if sc_.get("wall", "dome") == "dome"))
    _up29 = sum(1 for e_ in elements.values() if e_["Name"] == "sky deck dome uplight")
    ok("lights: %d uplights at the columns, 8 crown lights and 8 glows under the crown; the deck's 8 downlights kept" % _up29,
       _up29 == _D29.get("uplights") and _up29 >= 12 and
       sum(1 for e_ in elements.values() if e_["Name"] == "sky deck dome crown light") == 8 and
       sum(1 for e_ in elements.values() if e_["Name"] == "sky deck dome crown glow") == 8 and
       sum(1 for e_ in elements.values() if e_["Name"] == "sky deck downlight") == 8)

# ------------------------------------------------------------------------------------------------ r29: the tree, pool
def _mkey29(path):
    """a custom mesh's key from its path (ncwe\\custom\\<key>_<id>\\<key>_<id>.mesh)"""
    b_ = path.split("\\")[-1]
    return b_[:-5].rsplit("_", 1)[0] if b_.endswith(".mesh") else b_


def _scale29(o):
    sc_ = o["Transform"]["Scale"]
    return (sc_["X"], sc_["Y"], sc_["Z"])


XM29 = R29.get("xmas") or {}
print("== r29: the Christmas tree under the Sky Deck's dome (a project of its own), its train and lights")
_xp29 = os.path.join(os.path.dirname(os.path.abspath(world_path)), XM29["file"]) if XM29.get("file") else None
_xd29 = _load(_xp29) if _xp29 and os.path.exists(_xp29) else None
ok("the Christmas project is next to the world (%s)" % XM29.get("file"), _xd29 is not None, _xp29)
if _xd29 is not None:
    _xa29, _xe29, _xc29 = _xd29["Changes"]["Added"], _xd29["Changes"]["Elements"], _xd29["Changes"]["Collisions"]
    _xc = XM29["centre"]
    _xf = XM29["floor"]
    _st29 = {}
    for o in _xa29.values():
        if o.get("Mesh"):
            _st29.setdefault(_mkey29(o["Mesh"]["Path"]), []).append(o)
    _static_ok = all(len(_st29.get(k_, [])) == 1 and _scale29(_st29[k_][0]) == (1.0, 1.0, 1.0) and
                     all(abs(a_ - b_) < 1e-3 for a_, b_ in zip(design(_st29[k_][0]["Transform"]["Position"]), (_xc[0], _xc[1], _xf)))
                     for k_ in XM29["static"])
    ok("the tree's %d pieces (the dais, the track, the four tiers, ornaments, garland, warm bulbs, the star, skirt, presents) "
       "at the dais's middle" % len(XM29["static"]), _static_ok and len(XM29["static"]) == 13)
    _pk29 = XM29.get("packed") or []
    _pk_ok = []
    for k_ in _pk29:
        os_ = _st29.get(k_, [])
        if len(os_) != 1:
            _pk_ok.append((k_, len(os_)))
            continue
        dx_, dy_, dz_ = design(os_[0]["Transform"]["Position"])
        if _scale29(os_[0]) != (0.01, 0.01, 0.01) or math.hypot(dx_ - _xc[0], dy_ - _xc[1]) > 7.0 or not (_xf <= dz_ <= _xf + 0.1):
            _pk_ok.append((k_, _scale29(os_[0]), round(dz_ - _xf, 3)))
    _props29 = {_mkey29(c_["model"]) for c_ in XM29["train"]} | {_mkey29(c_["model"]) for c_ in XM29["strands"]}
    ok("packed: every mesh only the game's props use (the train's 5 cars, the 4 switched strands) is placed once, a "
       "hundredth of its size inside the dais (so the package carries it)", not _pk_ok and set(_pk29) == _props29 and len(_pk29) == 9,
       (_pk_ok, sorted(_props29 ^ set(_pk29))))
    ok("the train's models and lengths: the loco, tender, gondola, coach, caboose (%.2f m in all), %.2f m/s on a %.1f m track" % (
        sum(c_["length"] for c_ in XM29["train"]), XM29["speed"], XM29["track_r"]),
       [_mkey29(c_["model"]) for c_ in XM29["train"]] == ["cp_xmas_loco", "cp_xmas_tender", "cp_xmas_car_gondola", "cp_xmas_car_coach",
                                                          "cp_xmas_car_caboose"] and
       sum(c_["length"] for c_ in XM29["train"]) < 2 * math.pi * XM29["track_r"] / 3 and 0.5 < XM29["speed"] < 2.5)
    _pines29 = [o for k_, os_ in _st29.items() if k_ == "cp_pine" for o in os_]
    ok("four small snowy pines on the dais (a fifth of the Snow Realm's)", len(_pines29) == 4 and
       all(abs(_scale29(o)[0] - 0.17) < 1e-9 for o in _pines29))
    _cn29 = [c_["Name"] for c_ in _xc29.values()]
    ok("collision: the fence's 24 chords, the dais's top (an octagon: two squares inscribed in it), the trunk",
       _cn29.count("christmas dais fence collision") == 24 and
       _cn29.count("christmas dais collision") == 2 and _cn29.count("christmas tree trunk collision") == 1, len(_cn29))
    _en29 = [e_["Name"] for e_ in _xe29.values()]
    ok("lights: six warm glows in the canopy, the star's light, three spots from the dome's frame", _en29.count("christmas tree glow") == 6 and
       _en29.count("christmas star light") == 1 and _en29.count("christmas tree spot") == 3, sorted(set(_en29)))
    if _D29:
        _rx29 = math.hypot(_xc[0] - CX, _xc[1] - CY)
        _glass29 = 4423.0 + math.sqrt(33.0 ** 2 - (_rx29 + 0.5) ** 2)
        ok("the star (%.2f) is well under the glass over it (%.2f at r %.1f + 0.5 m)" % (XM29["star_z"] + 0.9, _glass29, _rx29),
           XM29["star_z"] + 0.9 + 5.0 < _glass29)
    ok("the tree is the dais's: its rail top %.2f, the dais r %.1f, the track r %.1f" % (XM29["rail_top"], XM29["dais_r"], XM29["track_r"]),
       abs(XM29["rail_top"] - (_xf + 0.41)) < 1e-9 and XM29["track_r"] + 0.8 < XM29["dais_r"])

PO29 = R29.get("pool") or {}
print("== r29: pool tables round the palace (8-ball), lamps, cue stands, the games' records")
ok("seven pool tables (the Sky Lounge, the nightclub, the centre's lounge, the Private Salon)", len(PO29.get("tables", [])) == 7,
   [t_["id"] for t_ in PO29.get("tables", [])])
_pp29 = {"station": (added, elements, collisions), "casino": (c_added, c_elements, c_collisions)}
_bad29 = []
_hung29 = []
for t_ in PO29.get("tables", []):
    A_, E_, C_ = _pp29[t_["project"]]
    # r36: Cloud Nine's two (sector CN) -- their lamps hang from the ceiling (cp_pool_lamp_hanging, no posts), their cues
    # on a lean rail (cp_pool_cue_rail, its collision) beyond one end of the table; the others' a floor lamp on two posts
    # and a cue stand
    hung_ = t_.get("lamp") == "hanging"
    if hung_:
        _hung29.append(t_["id"])
    tb_ = [o for o in A_.values() if o["Name"] == "pool table %s" % t_["id"]]
    lp_ = [o for o in A_.values() if o["Name"] == "pool lamp %s" % t_["id"] and
           ("\\cp_pool_lamp_hanging_" in o["Mesh"]["Path"]) == hung_]
    cs_ = [o for o in A_.values() if o["Name"] == ("pool cue rail %s" if hung_ else "pool cue stand %s") % t_["id"]]
    li_ = [e_ for e_ in E_.values() if e_["Name"] == "pool lamp light %s" % t_["id"]]
    co_ = [c_ for c_ in C_.values() if c_["Name"] in ("pool table collision %s" % t_["id"], "pool lamp post collision %s" % t_["id"],
                                                       "pool cue stand collision %s" % t_["id"], "pool cue rail collision %s" % t_["id"])]
    if not (len(tb_) == 1 and len(lp_) == 1 and len(cs_) == 1 and len(li_) == 3 and len(co_) == (2 if hung_ else 4)) or \
            hung_ != (t_.get("cues") == "rail") or hung_ != (t_.get("sector") == "CN"):
        _bad29.append((t_["id"], len(tb_), len(lp_), len(cs_), len(li_), len(co_)))
        continue
    if hung_:
        rl_ = cs_[0]
        rx_, ry_, rz_ = design(rl_["Transform"]["Position"])
        rq_ = rl_["Transform"]["Rotation"]
        if max(abs(rx_ - t_["rail"][0]), abs(ry_ - t_["rail"][1]), abs(rz_ - t_["z"])) > 1e-3 or \
                abs(((math.degrees(2.0 * math.atan2(rq_["Z"], rq_["W"])) - t_["rail"][2]) + 180.0) % 360.0 - 180.0) > 0.05 or \
                not (3.0 < math.hypot(rx_ - t_["x"], ry_ - t_["y"]) < 3.2):
            _bad29.append((t_["id"], "rail", round(rx_ - t_["x"], 2), round(ry_ - t_["y"], 2)))
    dx_, dy_, dz_ = design(tb_[0]["Transform"]["Position"])
    if abs(dx_ - t_["x"]) > 1e-3 or abs(dy_ - t_["y"]) > 1e-3 or abs(dz_ - t_["z"]) > 1e-3 or tb_[0]["Mesh"]["Appearance"] != t_["appearance"]:
        _bad29.append((t_["id"], "where", dx_ - t_["x"], dy_ - t_["y"], dz_ - t_["z"]))
    if not all(abs(design(e_["Transform"]["Position"])[2] - (t_["z"] + 1.5)) < 1e-3 for e_ in li_):
        _bad29.append((t_["id"], "lights"))
ok("each table where the layout says, with its lamp (three spots 1.5 m over the felt), cue stand and collision; r36: "
   "Cloud Nine's (%s) a lamp hung from the ceiling and a lean rail for the cues beyond the table's end" % ", ".join(_hung29),
   not _bad29 and len(_hung29) == 2, _bad29)
_gt29 = {t_["id"]: t_ for t_ in G21.get("tables", []) if t_.get("game") == "pool"}
ok("the games' records: every pool table, two standing places facing the felt, the Private Salon's for VIP members",
   set(_gt29) == {t_["id"] for t_ in PO29.get("tables", [])} and all(len(t_["seats"]) == 2 and t_["pose"] == "stand" for t_ in _gt29.values())
   and sum(1 for t_ in _gt29.values() if t_["zone"] == "salon") == sum(1 for t_ in PO29.get("tables", []) if t_["vip"]) == 1)
_pm29 = {k_: v_ for k_, v_ in (G21.get("models") or {}).items() if k_.startswith("pool_")}
_packed29 = [o for o in c_added.values() if o["Name"].startswith("pool props pack ")]
_pkeys29 = sorted(_mkey29(o["Mesh"]["Path"]) for o in _packed29)
_t1_29 = [t_ for t_ in PO29.get("tables", []) if t_["id"] == "P07"]
_near29 = _t1_29 and all(math.hypot(design(o["Transform"]["Position"])[0] - _t1_29[0]["x"], design(o["Transform"]["Position"])[1] - _t1_29[0]["y"]) < 1.0
                         and _scale29(o) == (0.01, 0.01, 0.01) for o in _packed29)
ok("packed: the 16 balls and the cue (only the game's props use them) placed once each, a hundredth of their size, inside "
   "the Private Salon's table (P07: the casino's package carries the games' models)", len(_pm29) == 17 and sorted(_mkey29(v_) for v_ in _pm29.values()) == _pkeys29 and _near29,
   (len(_pm29), _pkeys29[:3], _near29))
_allpaths29 = {o["Mesh"]["Path"] for t_ in (added, c_added, s_added) for o in t_.values() if o.get("Mesh")}
if _xd29 is not None:
    _allpaths29 |= {o["Mesh"]["Path"] for o in _xa29.values() if o.get("Mesh")}
_miss29 = sorted(k_ for k_, v_ in _pm29.items() if v_ not in _allpaths29)
_miss29 += sorted(_mkey29(c_["model"]) for c_ in XM29.get("train", []) + XM29.get("strands", []) if c_["model"] not in _allpaths29)
ok("every r29 prop model the games show is placed in a project (so its package carries it)", not _miss29, _miss29)

# ------------------------------------------------------------------------------------------------ r29b: NCART
print("== r29: NCART -- four hidden lines, 24 stations, an entrance at each (r36: a lift)")
NCL = NC29.get("lines") or []
NCS_ = NC29.get("stations") or []
NCE_ = NC29.get("entrances") or {}
ok("NCART: a project of its own, loaded", ncd is not None, NC_PATH)
ok("four lines (Palace, Ring, Resort, Penthouse) with 6, 7, 6 and 5 stations",
   [(l_["id"], len(l_["stations"])) for l_ in NCL] == [("PL", 6), ("RL", 7), ("RS", 6), ("PH", 5)],
   [(l_["id"], len(l_["stations"])) for l_ in NCL])
ok("24 stations, each with its entrance", len(NCS_) == 24 and all(s_.get("entrance") for s_ in NCS_) and len(NCE_) == 24,
   (len(NCS_), len(NCE_)))
ok("the ring lines' platforms on their outer side (under the ring rooms), the others' inner",
   all(s_["side"] == ("out" if s_["line"] in ("RL", "RS") else "in") for s_ in NCS_), [(s_["id"], s_["side"]) for s_ in NCS_][:4])
NGRID = {}
for c in n_collisions.values():
    x, y, z, hx, hy, hz, a = box_parts(c)
    rr = math.hypot(hx, hy)
    for gx in range(int((x - rr) // 10), int((x + rr) // 10) + 1):
        for gy in range(int((y - rr) // 10), int((y + rr) // 10) + 1):
            NGRID.setdefault((gx, gy), []).append(c)


def hits_n(pt, name_ok=None):
    """NCART's collision boxes at pt."""
    return [c for c in NGRID.get((int(pt[0] // 10), int(pt[1] // 10)), []) if in_obb(c, pt) and (name_ok is None or name_ok(c["Name"]))]


TGRID = {}
for c in t_collisions.values():
    x, y, z, hx, hy, hz, a = box_parts(c)
    rr = math.hypot(hx, hy)
    for gx in range(int((x - rr) // 10), int((x + rr) // 10) + 1):
        for gy in range(int((y - rr) // 10), int((y + rr) // 10) + 1):
            TGRID.setdefault((gx, gy), []).append(c)


def hits_t(pt, name_ok=None):
    """r30: the opera house's collision boxes at pt."""
    return [c for c in TGRID.get((int(pt[0] // 10), int(pt[1] // 10)), []) if in_obb(c, pt) and (name_ok is None or name_ok(c["Name"]))]


def hits_all(pt, name_ok=None):
    return hits(pt, name_ok) + hits_c(pt, name_ok) + hits_n(pt, name_ok) + hits_t(pt, name_ok)


_ncdoors = [dd for dd in DR_ALL if dd.get("src") == "ncart"]
# r36 (the owner: "ncart station needs elevators down instead of stairs ... try to hide the doors"; "TRAIN SYSTEM - ELEVATORS
# NO STAIRS"): every entrance is a lift; the Grand Hotel's two halls keep their real doors at the wings' corridors' ends
ok("r36: 2 NCART doors in the palace's door list (the Grand Hotel halls': D717, D718), passages, unguarded -- the other "
   "entrances are lifts", len(_ncdoors) == 2 and [dd["id"] for dd in _ncdoors] == ["D717", "D718"]
   and all(dd["kind"] == "passage" and not dd["guard"] for dd in _ncdoors), [dd["id"] for dd in _ncdoors][:3])
ok("each hall's door is its own (record and door list agree); no other entrance has a door",
   sorted(e_["door"] for e_ in NCE_.values() if e_.get("door")) == sorted(dd["id"] for dd in _ncdoors) and
   all((e_.get("door") is not None) == (e_["kind"] == "hall") for e_ in NCE_.values()))
_bad_nd = []
for dd in _ncdoors:
    e = n_elements.get(dd["element"])
    if not e:
        _bad_nd.append((dd["id"], "no element"))
        continue
    pr, dp = e["Properties"], e["Properties"].get("Door") or {}
    want = FT["narrow"] if dd["fitting"] == "narrow" else FT["solid"]
    pos = design(e["Transform"]["Position"])
    dyaw = (yaw_of(e) - dd["yaw"] + 180.0) % 360.0 - 180.0
    if pr.get("Resource") != want or pr.get("ResourceExtension") != ".ent" or pr.get("Kind") != 5:
        _bad_nd.append((dd["id"], "resource", pr.get("Resource")))
    elif (dp.get("DoorType"), dp.get("InitialState"), dp.get("Opening"), dp.get("ClosesAutomatically"), dp.get("Decorative")) != \
            ("INTERACTIVE", "CLOSED", "SLIDING_HORIZONTALLY", False, False):
        _bad_nd.append((dd["id"], "door", dp))
    elif math.hypot(pos[0] - dd["x"], pos[1] - dd["y"]) > 0.01 or abs(pos[2] - dd["z"]) > 0.01 or abs(dyaw) > 0.05:
        _bad_nd.append((dd["id"], "place", pos, round(dyaw, 3)))
    elif e["Name"] != "door %s %s" % (dd["id"], dd["name"]):
        _bad_nd.append((dd["id"], "name", e["Name"]))
ok("every NCART door is the game's Door device (interactive, shut, sliding, no auto-close), named, at its place", not _bad_nd,
   _bad_nd[:3])
_bad_way, _bad_fl, _bad_tr = [], [], []
_NOTWALL = lambda n_: not (n_.endswith(("floor collision", "step collision", "landing collision", "ceiling collision", "lid collision"))
                           or "floor collision" in n_)
for dd in _ncdoors:
    ux, uy = math.cos(math.radians(dd["yaw"])), math.sin(math.radians(dd["yaw"]))
    W = 1.48 if dd["fitting"] == "narrow" else 2.9
    for k_ in (-(W / 2.0 - 0.25), 0.0, W / 2.0 - 0.25):
        for dz in (0.5, 1.4, 2.0):
            pt = (dd["cx"] + ux * k_, dd["cy"] + uy * k_, dd["z"] + dz)
            b_ = [c_["Name"] for c_ in hits_all(pt) if _NOTWALL(c_["Name"])]
            if b_:
                _bad_way.append((dd["id"], round(k_, 2), dz, b_[:1]))
    for sg in (-1, 1):
        pt = (dd["cx"] + dd["nx"] * 0.7 * sg, dd["cy"] + dd["ny"] * 0.7 * sg, dd["z"] - 0.05)
        if not hits_all(pt, lambda n_: "floor collision" in n_ or n_.endswith(("landing collision", "step collision", " platform collision"))):
            _bad_fl.append((dd["id"], sg))
    if not hits_all((dd["cx"], dd["cy"], dd["z"] + (dd["h"] + 3.2) / 2.0 + 0.3)):
        _bad_tr.append(dd["id"])
ok("the way through every NCART door is clear (0.5, 1.4, 2 m up, across its width)", not _bad_way, _bad_way[:3])
ok("floor on both sides of every NCART door (the wing's corridor's, the hall's)", not _bad_fl, _bad_fl[:3])
ok("a wall over every NCART door (collision): nobody climbs over it", not _bad_tr, _bad_tr[:3])
# r36: the lifts -- NCWE's common elevator (its cabin, call panels, landing doors), one at every station, its first stop the
# platform's level, its second the room's floor over it; the server adopts each (layout.ncart.lifts: server/lifts.lua)
_nlifts = NC29.get("lifts") or []
_nelev = {e_["Name"]: e_ for e_ in ((ncd or {}).get("Changes", {}).get("Elevators", {}) or {}).values()}
_st_by = {s_["id"]: s_ for s_ in NCS_}
ok("24 NCART lifts in NCART's project (one at every station, named for it), as the layout records them",
   len(_nelev) == 24 and len(_nlifts) == 24 and sorted(l_["station"] for l_ in _nlifts) == sorted(_st_by) and
   all(l_["name"] in _nelev and NCE_.get(l_["station"], {}).get("lift") == l_["key"] for l_ in _nlifts),
   (len(_nelev), len(_nlifts)))
_bad_lf, _bad_lway, _bad_lfl, _bad_lhole, _bad_lshaft, _bad_lin, _bad_lsec = [], [], [], [], [], [], []
_LNOT = lambda n_: not (n_.endswith(("floor collision", "lid collision", "ceiling collision")) or "floor collision" in n_)
for l_ in _nlifts:
    e_ = _nelev.get(l_["name"])
    s_ = _st_by.get(l_["station"])
    E_ = NCE_.get(l_["station"]) or {}
    if not e_ or not s_:
        _bad_lf.append((l_["station"], "missing"))
        continue
    ex_, ey_, ez_ = design(e_["Position"])
    zs_ = [ez_ + f_["Height"] for f_ in e_["Floors"]]
    z_p, z_f = s_["platform"]["z"], E_["booth"][2]
    want_face = (-s_["u"][0], -s_["u"][1]) if E_.get("kind") == "unit" else (-s_["n"][0], -s_["n"][1])
    yw_ = math.radians(float(e_["Yaw"]))
    face_ = (math.sin(yw_), -math.cos(yw_))                      # the doors open towards the lift's local -y
    if (e_["Type"] != "common" or e_.get("Appearance") != l_.get("appearance") or e_.get("CabinAppearance") != l_.get("appearance")
            or e_.get("Shaft") is not False or e_.get("Speed") != l_["speed"] or e_.get("StartFloor") != 1 or len(zs_) != 2
            or abs(zs_[0] - z_p) > 0.01 or abs(zs_[1] - z_f) > 0.01 or not all(f_.get("Door", True) for f_ in e_["Floors"])
            or math.hypot(ex_ - l_["x"], ey_ - l_["y"]) > 0.01 or abs(face_[0] - want_face[0]) > 1e-3 or abs(face_[1] - want_face[1]) > 1e-3):
        _bad_lf.append((l_["station"], e_["Type"], e_.get("Appearance"), e_.get("StartFloor"), [round(z_, 2) for z_ in zs_],
                        round(z_p, 2), round(z_f, 2), [round(v_, 3) for v_ in face_]))
        continue
    dx_, dy_ = l_["door"]
    fx_, fy_ = face_
    tx_, ty_ = -fy_, fx_
    # the way out at both stops (1.2 m in front of the door, across its width, 0.5..2.2 m up): nothing in it, floor under it
    for z_s in (z_p, z_f):
        for k_ in (-0.7, 0.0, 0.7):
            for dz in (0.5, 1.4, 2.2):
                pt = (dx_ + fx_ * 1.2 + tx_ * k_, dy_ + fy_ * 1.2 + ty_ * k_, z_s + dz)
                b_ = [c_["Name"] for c_ in hits_all(pt) if _LNOT(c_["Name"])]
                if b_:
                    _bad_lway.append((l_["station"], round(z_s - z_p, 1), k_, dz, b_[:1]))
        pt = (dx_ + fx_ * 1.0, dy_ + fy_ * 1.0, z_s - 0.05)
        if not hits_all(pt, lambda n_: "floor collision" in n_ or n_.endswith((" platform collision",))):
            _bad_lfl.append((l_["station"], round(z_s - z_p, 1)))
    # the room's floor open over the shaft (no floor collision in its middle at the top stop), the cabin's way clear inside
    # the shaft from the platform to over the top stop (no collision of anyone's but the shaft's own walls)
    if hits_all((ex_, ey_, z_f - 0.3), lambda n_: "floor collision" in n_):
        _bad_lhole.append(l_["station"])
    for zz in [z_p + 0.5 + 1.0 * k_ for k_ in range(int(z_f + 3.0 - z_p))]:
        for du, dv in ((0.0, 0.0), (1.2, 1.2), (-1.2, 1.2), (1.2, -1.2), (-1.2, -1.2)):
            pt = (ex_ + tx_ * du + fx_ * dv, ey_ + ty_ * du + fy_ * dv, zz)
            b_ = [c_["Name"] for c_ in hits_all(pt) if " shaft" not in c_["Name"]]
            if b_:
                _bad_lin.append((l_["station"], round(zz - z_p, 1), du, dv, b_[:1]))
                break
    # the shaft's walls round it (collision 0.05 m outside the cabin's clearance on its sides and back), up to its roof
    for zz in (z_p + 1.2, (z_p + z_f) / 2.0, z_f + 1.2):
        for du, dv in ((2.07, 0.0), (-2.07, 0.0), (0.0, -2.07)):
            pt = (ex_ + tx_ * du + fx_ * dv, ey_ + ty_ * du + fy_ * dv, zz)
            if not hits_n(pt, lambda n_: " shaft " in n_):
                _bad_lshaft.append((l_["station"], round(zz - z_p, 1), du, dv))
    # sectors: the cabin at the top its entrance's NCE, the platform's spot in front of the way its station's NCS, the
    # room in front of the top door the room's own (not NCE)
    sb = first_sector(ex_, ey_, z_f + 1.0)
    sf = first_sector(E_["foot"][0], E_["foot"][1], E_["foot"][2] + 1.0)
    sr = first_sector(dx_ + fx_ * 2.0, dy_ + fy_ * 2.0, z_f + 1.0)
    if sb != E_["sector"] or sf != s_["sector"] or (sr == E_["sector"] and E_.get("kind") != "hall"):
        _bad_lsec.append((l_["station"], sb, sf, sr))
ok("every lift: the common elevator in NCART's Arasaka look, its shaft walls, speed 8, waiting at the top; its stops the "
   "platform's level and the room's floor, both with doors; it opens towards the room (the ring lines' and the halls': inwards; "
   "the casino's: into the casino; the penthouse halls': along the platform)", not _bad_lf, _bad_lf[:3])
ok("the way out of every lift clear at both stops (1.2 m in front of its door, across it, 0.5..2.2 m up)", not _bad_lway, _bad_lway[:3])
ok("floor in front of every lift door at both stops (the room's, the passage's or the platform's)", not _bad_lfl, _bad_lfl[:3])
ok("the room's floor open over every lift's shaft", not _bad_lhole, _bad_lhole[:3])
ok("the cabin's way clear inside every shaft (platform to 3 m over the top stop: no collision but the shaft's walls)",
   not _bad_lin, _bad_lin[:3])
ok("every shaft walled on its sides and back (collision) from the platform to over the top stop", not _bad_lshaft, _bad_lshaft[:3])
ok("sectors: the cabin at the top its entrance's NCE, the platform's spot its station's NCS, the room before the top door "
   "the room's own (first match)", not _bad_lsec, _bad_lsec[:3])
# the ring lines' and the hotel halls' passages: from the platform's back wall to the lift's door at the platform's level
_bad_pas = []
for s_ in NCS_:
    E_ = s_["entrance"]
    if E_.get("kind") not in ("radial", "hall"):
        continue
    pa_ = E_.get("passage") or {}
    if not pa_:
        _bad_pas.append((s_["id"], "no passage"))
        continue
    t0_, t1_ = pa_["t"]
    l_ = [x_ for x_ in _nlifts if x_["station"] == s_["id"]]
    sl_ = sum((x_["x"] - s_["o"][0]) * s_["u"][0] + (x_["y"] - s_["o"][1]) * s_["u"][1] for x_ in l_[:1])
    z_p = s_["platform"]["z"]
    for k_ in range(1, 9):
        tv = t0_ + (t1_ - t0_) * k_ / 9.0
        x_ = s_["o"][0] + s_["u"][0] * sl_ + s_["n"][0] * tv
        y_ = s_["o"][1] + s_["u"][1] * sl_ + s_["n"][1] * tv
        if not hits_n((x_, y_, z_p - 0.05), lambda n_: n_.endswith("lift passage floor collision")):
            _bad_pas.append((s_["id"], "floor", round(tv, 1)))
        b_ = [c_["Name"] for dz in (0.5, 1.4, 2.4) for c_ in hits_all((x_, y_, z_p + dz))]
        if b_:
            _bad_pas.append((s_["id"], "in the way", round(tv, 1), b_[:1]))
        if not hits_n((x_, y_, z_p + pa_["height"] + 0.2), lambda n_: n_.endswith("lift passage ceiling collision")):
            _bad_pas.append((s_["id"], "ceiling", round(tv, 1)))
        for sg in (-1, 1):
            xw = x_ + s_["u"][0] * sg * (pa_["half"] + 0.1)
            yw = y_ + s_["u"][1] * sg * (pa_["half"] + 0.1)
            if not hits_n((xw, yw, z_p + 1.2), lambda n_: n_.endswith("lift passage wall collision") or "wall" in n_):
                _bad_pas.append((s_["id"], "wall", sg, round(tv, 1)))
ok("the ring lines' and the halls' passages (13): walkable from the platform's back wall to the lift's door -- floor, walls, "
   "a ceiling 3 m up (collision), nothing in the way", not _bad_pas and sum(1 for s_ in NCS_ if s_["entrance"]["kind"] in
                                                                         ("radial", "hall")) == 13, _bad_pas[:3])
ok("r36: no stairs left in NCART's project (no step collision)",
   not [c_ for c_ in n_collisions.values() if c_["Name"].endswith(" stair step collision")])
_gates = sum(1 for e in n_elements.values() if e["Name"].endswith(" gate") and e["Name"].startswith("ncart "))
ok("NCART turnstiles on the way to every lift (24)", _gates == 24, _gates)
_bad_rm = [(k_, g_) for k_, v_ in NCE_.items() for g_ in (v_.get("removed") or [])
           if any(w_ in g_.lower() for w_ in ("slot", "game table", "roulette", "blackjack", "poker", "craps", "baccarat", " bar collision"))]
ok("nothing of a game's or a bar's made room for a lift", not _bad_rm, _bad_rm[:3])
# r29b (the owner, 2026-11-28: the Penthouse Line's booths and stairs "sticking out the side of the ring and ... visible on
# the inner side of ring"; "we can remove some of the penthouses to fit the entrances"): each station's entrance rises at
# its platform's end behind the hub's inner wall into a penthouse unit that is now its hall -- r36: a lift
_phst = [s_ for s_ in NCS_ if s_["line"] == "PH"]
ok("the Penthouse Line's five entrances are lifts up into station halls in penthouse units (kind unit)",
   len(_phst) == 5 and all(s_["entrance"]["kind"] == "unit" and s_["entrance"].get("hall") == "NCH" + s_["id"][2:]
                           and s_["entrance"].get("lift") for s_ in _phst), [(s_["id"], s_["entrance"]["kind"]) for s_ in _phst])
_atrium = []
for tbl_ in (n_added, n_elements, n_collisions):
    for o_ in tbl_.values():
        nm_ = (o_.get("Name") or "").lower()
        if not nm_.startswith(("ncart penthouses", "ncart penthouse lobby")) or "promenade" in nm_:
            continue
        x_, y_, z_ = design(o_["Transform"]["Position"])
        r_ = math.hypot(x_ - CX, y_ - CY)
        # under the promenade's floor the hub's inner wall (r 230.5..231) is the edge; at the hall's floor and over it
        # the promenade's outer wall (r 230: the hall's signs on its inside face)
        if (r_ < 231.5 and 3880.0 < z_ < 3917.0) or (r_ < 229.95 and z_ >= 3917.0):
            _atrium.append((nm_, round(math.hypot(x_ - CX, y_ - CY), 2), round(z_, 2)))
ok("nothing of the Penthouse Line's stations stands in the hub's open middle (under the promenade every piece 231.5 m out "
   "or more -- r36: the lifts' shafts too; at the halls' floor behind the promenade's wall, but the signs on the promenade "
   "beside the halls' doors)", not _atrium, _atrium[:3])
_prom_booth = [o_["Name"] for o_ in n_added.values() if (o_.get("Name") or "").startswith(("ncart penthouses", "ncart penthouse lobby"))
               and " booth" in o_["Name"]]
ok("no NCART booth on the penthouse promenade any more (r29b's first entrances)", not _prom_booth, _prom_booth[:3])
_hall_bad = []
_NCHL = {h_["station"]: h_ for h_ in NCH_}
for s_ in _phst:
    h_ = _NCHL.get(s_["id"])
    E_ = s_["entrance"]
    if not h_:
        _hall_bad.append((s_["id"], "no hall"))
        continue
    ox_, oy_ = s_["o"]
    ux_, uy_ = s_["u"]
    nx_, ny_ = s_["n"]
    s0_, s1_ = E_["shaft"]["s"]
    t0_, t1_ = E_["shaft"]["t"]
    for i_ in range(9):
        th_ = h_["a0"] + 0.35 + (h_["a1"] - h_["a0"] - 0.7) * i_ / 8.0
        for r_ in (231.0, 234.5, 237.0, 239.5, 244.0, 252.0, 258.0, 262.5, 267.5):
            x_, y_ = P(th_, r_)
            ss_ = (x_ - ox_) * ux_ + (y_ - oy_) * uy_
            tt_ = (x_ - ox_) * nx_ + (y_ - oy_) * ny_
            in_hole = s0_ + 0.12 < ss_ < s1_ - 0.12 and t0_ + 0.12 < tt_ < t1_ - 0.12
            near_hole = s0_ - 0.4 < ss_ < s1_ + 0.4 and t0_ - 0.4 < tt_ < t1_ + 0.4
            fl_ = floor_under((x_, y_, PF1))
            if in_hole and fl_:
                _hall_bad.append((s_["id"], "floor over the lift's shaft", round(th_, 2), r_))
            elif not near_hole and not fl_:
                _hall_bad.append((s_["id"], "no floor", round(th_, 2), r_))
    rails_ = sum(1 for o_ in n_added.values() if o_.get("Name") == "ncart %s stair head railing" % s_["name"].lower())
    if rails_:
        _hall_bad.append((s_["id"], "stair railings left", rails_))
    hd_ = [d_ for d_ in DR_ALL if d_["id"] == E_.get("hall_door")]
    if len(hd_) != 1 or hd_[0]["kind"] != "passage" or hd_[0]["name"] != h_["id"] + " entrance":
        _hall_bad.append((s_["id"], "front door", E_.get("hall_door")))
    # r36 (the owner: "COLLISION ON PLANTS IN TRAIN STATION"): every planter in the hall solid; "sTATION OFFICE - DESK IS
    # BACKWARDS - DECORATE THE STATION OFFICES": the desk's working side (local +y) towards its chair, dressed
    nm_ = "ncart %s" % s_["name"].lower()
    pots_ = [o_ for o_ in n_added.values() if o_.get("Name") == "planter" and
             (math.degrees(math.atan2(design(o_["Transform"]["Position"])[1] - CY, design(o_["Transform"]["Position"])[0] - CX))
              - h_["a0"] + 0.05) % 360.0 <= (h_["a1"] - h_["a0"]) + 0.1 and
             abs(design(o_["Transform"]["Position"])[2] - PF1) < 0.1]
    boxes_ = [c_ for c_ in n_collisions.values() if c_["Name"].startswith(nm_) and c_["Name"].endswith("planter collision")]
    if len(pots_) != 6 or len(boxes_) != 6:
        _hall_bad.append((s_["id"], "planters / their collision", len(pots_), len(boxes_)))
    desk_ = [o_ for o_ in n_added.values() if o_.get("Name") == nm_ + " office desk"]
    chair_ = [o_ for o_ in n_added.values() if o_.get("Name") == nm_ + " office chair"]
    if len(desk_) != 1 or len(chair_) != 1:
        _hall_bad.append((s_["id"], "office desk/chair", len(desk_), len(chair_)))
    else:
        dxy_ = design(desk_[0]["Transform"]["Position"])
        cxy_ = design(chair_[0]["Transform"]["Position"])
        a_ = math.radians(yaw_of(desk_[0]))
        wy_ = (-math.sin(a_), math.cos(a_))                       # the desk's local +y: its working side
        if (cxy_[0] - dxy_[0]) * wy_[0] + (cxy_[1] - dxy_[1]) * wy_[1] < 0.5:
            _hall_bad.append((s_["id"], "the desk's working side away from its chair"))
    deco_ = sum(1 for o_ in n_added.values() if (o_.get("Name") or "") in (nm_ + " office desk screen", nm_ + " office rug",
                                                                           nm_ + " office visitor chair"))
    if deco_ != 4:
        _hall_bad.append((s_["id"], "office dressing", deco_))
ok("each hall: its floor everywhere but over the lift's shaft, its real front door on the promenade, its planters solid, the "
   "station office's desk facing its chair, dressed (two screens, a rug, a visitor's chair, a palm)", not _hall_bad, _hall_bad[:4])
# r29b: the train elevator -- the four lines joined: spurs under the south walkways, a lift beside them by the core
print("== r29b: NCART's train elevator -- the spurs under the walkways, the shaft by the core")
NLF = NC29.get("lift") or {}
_sp = NLF.get("spurs") or {}
_land = NLF.get("landings") or {}
ok("four spurs (Penthouse, Ring, Palace, Resort), their landings in that order upwards",
   sorted(_sp) == ["PH", "PL", "RL", "RS"] and _land.get("PH", 0) < _land.get("RL", 0) < _land.get("PL", 0) < _land.get("RS", 0),
   _land)
_fl_bot = {}
for lid_, sp_ in _sp.items():
    _fb = [box_parts(c_) for c_ in collisions.values() if c_["Name"] == sp_["walkway"] + " floor collision"]
    _fl_bot[lid_] = min(b_[2] - b_[5] for b_ in _fb) if _fb else None
ok("each spur's top right under its walkway's floor at its landing (0.04..0.3 m under the floor's collision; r42: the "
   "landings 0.2 m lower, so the cars' roofs keep clear of the tubes' ceilings where the climb begins and ends)",
   all(_fl_bot[l_] is not None and 0.04 <= _fl_bot[l_] - (_land[l_] + 5.0) <= 0.3 for l_ in _sp),
   {l_: (_land.get(l_), _fl_bot.get(l_)) for l_ in _sp})
_st_th = {}
for s_ in NCS_:
    _st_th.setdefault(s_["line"], []).append(s_["th"])
_bad_j = []
for lid_, sp_ in _sp.items():
    j_ = sp_["junction"]
    R0_ = next(l_["r"] for l_ in NCL if l_["id"] == lid_)
    half_ = math.degrees(math.asin(45.0 / R0_))
    if j_["off"] > 0.2:
        _bad_j.append((lid_, "off its line", j_["off"]))
    for th_ in _st_th.get(lid_, []):
        if abs(((j_["th"] - th_ + 180.0) % 360.0) - 180.0) < half_ + 1.0:
            _bad_j.append((lid_, "in a station", th_))
    if abs(sp_["path"][0][2] - next(l_["z"]["deck"] for l_ in NCL if l_["id"] == lid_)) > 1e-3:
        _bad_j.append((lid_, "not at its loop's deck"))
ok("each spur leaves its loop on the loop's line, at its deck, clear of the line's stations", not _bad_j, _bad_j)
# the tube's way: nothing of the palace's (any project but NCART's own) inside it, end to end
_bad_t = {}
_grade = 0.0
for lid_, sp_ in _sp.items():
    P_ = sp_["path"]
    for i in range(len(P_) - 1):
        a_, b_ = P_[i], P_[i + 1]
        dx_, dy_ = b_[0] - a_[0], b_[1] - a_[1]
        Lh_ = math.hypot(dx_, dy_)
        if Lh_ < 1e-6:
            continue
        _grade = max(_grade, abs(b_[2] - a_[2]) / Lh_)
        nx_, ny_ = -dy_ / Lh_, dx_ / Lh_
        for k in range(int(Lh_ / 2.0) + 1):
            f_ = k / max(1, int(Lh_ / 2.0))
            x_, y_, z_ = a_[0] + dx_ * f_, a_[1] + dy_ * f_, a_[2] + (b_[2] - a_[2]) * f_
            for t_ in (-2.6, 0.0, 2.6):
                for dz_ in (0.4, 2.5, 4.6):
                    pt_ = (x_ + nx_ * t_, y_ + ny_ * t_, z_ + dz_)
                    for c_ in hits(pt_) + hits_c(pt_):
                        _bad_t.setdefault(lid_, []).append((c_["Name"], round(x_, 1), round(y_, 1), round(z_ + dz_, 1)))
ok("nothing of the palace in any spur's tube (every 2 m, 9 points across it)", not _bad_t,
   {k_: (len(v_), v_[0]) for k_, v_ in _bad_t.items()})
ok("the spurs climb at most 10 %% (%.2f %%)" % (_grade * 100.0), _grade <= 0.1 + 0.002)
_bad_u = []
for lid_, sp_ in _sp.items():
    for x_, y_, z_ in sp_["path"][sp_.get("lead_n", 0):]:        # (r42: the path begins with a lead on the loop)
        if y_ > CY - 176.0 and (abs(x_ - NLF["bay"]["x_spur"]) > 0.01 or z_ + 5.0 > _fl_bot[lid_] - 0.04):
            _bad_u.append((lid_, x_, y_, z_))
    if sp_["path"][-1][:2] != [NLF["bay"]["x_spur"], NLF["bay"]["y1"]]:
        _bad_u.append((lid_, "ends at", sp_["path"][-1]))
ok("inside r 176 (r42: the Penthouse Line's wider turn) every spur runs on the walkways' axis under its walkway's floor, to "
   "its bay's end by the shaft", not _bad_u,
   _bad_u[:3])
SHF = NLF.get("shaft") or {}
def _xy_extent(c_):
    x_, y_, z_, hx_, hy_, hz_, a_ = box_parts(c_)
    ex_ = abs(hx_ * math.cos(a_)) + abs(hy_ * math.sin(a_))
    ey_ = abs(hx_ * math.sin(a_)) + abs(hy_ * math.cos(a_))
    return x_ - ex_, x_ + ex_, y_ - ey_, y_ + ey_


_wglass = [_xy_extent(c_) for c_ in collisions.values() if c_["Name"].endswith(" glass collision") and c_["Name"].startswith(
    tuple(sp_["walkway"] for sp_ in _sp.values()))]
_wglass = [e_ for e_ in _wglass if e_[2] <= (NLF.get("shaft") or {}).get("y1", 0) and e_[3] >= (NLF.get("shaft") or {}).get("y0", 0)]
_glass_x = max([e_[1] for e_ in _wglass] or [float("inf")])
ok("the shaft beside the walkways (their glass's collision ends at x %.2f, the shaft starts at %.2f)" % (_glass_x, SHF.get("x0", 0)),
   SHF and SHF["x0"] >= _glass_x + 0.2)
ok("the shaft from under the lowest bay (%.2f) to under the resort walkway's floor (%.2f < %.2f)" % (
    SHF.get("z0", 0), SHF.get("z1", 0), _fl_bot.get("RS") or 0),
   SHF and SHF["z0"] < min(_land.values()) - 0.75 and SHF["z1"] < (_fl_bot.get("RS") or 0) + 0.95 and SHF["z1"] > max(_land.values()) + 5.0)
_bad_s = []
z_ = SHF.get("z0", 0) + 0.5
while SHF and z_ < SHF["z1"] - 0.3:
    for fx_ in (0.15, 0.5, 0.85):
        for fy_ in (0.1, 0.5, 0.9):
            pt_ = (SHF["x0"] + (SHF["x1"] - SHF["x0"]) * fx_, SHF["y0"] + (SHF["y1"] - SHF["y0"]) * fy_, z_)
            for c_ in hits(pt_) + hits_c(pt_):
                _bad_s.append((c_["Name"], round(z_, 1)))
    z_ += 2.0
ok("nothing of the palace inside the shaft (every 2 m up, 9 points across)", not _bad_s, _bad_s[:3])
_west = [o_ for o_ in n_added.values() if o_["Name"] == "ncart train elevator shaft west"]
_bad_w = []
for o_ in _west:
    zz_ = design(o_["Transform"]["Position"])[2]
    h_ = 4.001 * o_["Transform"]["Scale"]["Z"]
    for l_, zl_ in _land.items():
        if zz_ < zl_ + 5.0 - 0.01 and zz_ + h_ > zl_ - 0.75 + 0.01:
            _bad_w.append((l_, round(zz_, 2), round(h_, 2)))
ok("the shaft's west face open at every landing (the bays run into it)", _west and not _bad_w, (len(_west), _bad_w[:3]))
_tube_n = {lid_: sum(1 for o_ in n_added.values() if o_["Name"].startswith("ncart %s train elevator spur" % l_["name"].lower()))
           for lid_ in _sp for l_ in NCL if l_["id"] == lid_}
ok("each spur built (track, walls, ceiling, skin, top and underside: 8 pieces a chord at least)",
   all(v_ >= 8 * 20 for v_ in _tube_n.values()), _tube_n)
ok("the link train: one unit; the lift's speeds set", (NLF.get("train") or {}).get("units") == 1
   and all(k_ in (NLF.get("speed") or {}) for k_ in ("spur", "lift", "traverse", "dwell")), NLF.get("speed"))
# r31: the station's hull cut out of the train elevator's way -- every spur's tube, every bay and the traverser's way, the
# shaft (build31_ncart_clear.py; NCWE Studio's rays found the hull through the tubes, the bays and the shaft in r30)
CLR31 = NLF.get("clear") or {}
if CLR31:
    print("== r31: the station's hull cut out of the train elevator's way")
    _nb31 = sum(len(v_) for v_ in (CLR31.get("chords") or {}).values()) + len(CLR31.get("bays") or []) + 1 + len(CLR31.get("loops") or [])
    ok("%d cut boxes on the hull for it (%s), the last of the hull's %d" % (
        CLR31.get("cuts", 0), ", ".join("%s %d" % (k_, len(v_)) for k_, v_ in sorted((CLR31.get("chords") or {}).items())),
        len(BOXES)), CLR31.get("cuts") == _nb31 and len(BOXES) == CLR31.get("cuts_before", 0) + _nb31
       and sorted(CLR31.get("chords") or {}) == ["PH", "PL", "RL", "RS"], (CLR31.get("cuts"), _nb31, len(BOXES)))
    _miss31 = {}
    for lid_, sp_ in sorted(_sp.items()):
        P_ = sp_["path"][sp_.get("lead_n", 0):]
        for i in range(len(P_) - 1):
            a_, b_ = P_[i], P_[i + 1]
            dx_, dy_, dz_ = b_[0] - a_[0], b_[1] - a_[1], b_[2] - a_[2]
            Lh_ = math.hypot(dx_, dy_)
            if Lh_ < 1e-6:
                continue
            nx_, ny_ = -dy_ / Lh_, dx_ / Lh_
            n_ = max(1, int(Lh_ / 1.0))
            for k in range(n_ + 1):
                f_ = k / n_
                if i == len(P_) - 2 and Lh_ * (1.0 - f_) < 0.3:
                    continue                                  # the bay's end wall (the tube ends at it)
                x_, y_, z_ = a_[0] + dx_ * f_, a_[1] + dy_ * f_, a_[2] + dz_ * f_
                for t_ in (-2.6, 0.0, 2.6):
                    for h_ in (0.0, 2.5, 4.7):
                        if not inside_cut(x_ + nx_ * t_, y_ + ny_ * t_, z_ + h_):
                            _miss31.setdefault(lid_, []).append((round(x_, 1), round(y_, 1), round(z_ + h_, 1), t_))
    ok("every spur's tube inside the hull's cut, end to end (every metre, 9 points across it: wall to wall, deck to roof)",
       not _miss31, {k_: (len(v_), v_[0]) for k_, v_ in _miss31.items()})
    _bmiss31 = []
    BY_ = NLF["bay"]
    for lid_, zl_ in sorted(_land.items()):
        for fx_ in (0.0, 0.25, 0.5, 0.75, 1.0):
            for fy_ in (0.02, 0.25, 0.5, 0.75, 0.98):
                for h_ in (0.0, 2.5, 4.7):
                    pt_ = (BY_["x_spur"] - 2.6 + (SHF["x1"] - 0.2 - (BY_["x_spur"] - 2.6)) * fx_,
                           SHF["y0"] + (SHF["y1"] - SHF["y0"]) * fy_, zl_ + h_)
                    if not inside_cut(*pt_):
                        _bmiss31.append((lid_, round(pt_[0], 1), round(pt_[1], 1), round(pt_[2], 1)))
    ok("every bay and the traverser's way into the shaft inside the hull's cut (4 levels, 75 points each)", not _bmiss31,
       _bmiss31[:3])
    _smiss31 = []
    z_ = SHF["z0"] + 0.2
    while z_ < SHF["z1"] - 0.2:
        for fx_ in (0.03, 0.5, 0.97):
            for fy_ in (0.02, 0.5, 0.98):
                pt_ = (SHF["x0"] + (SHF["x1"] - SHF["x0"]) * fx_, SHF["y0"] + (SHF["y1"] - SHF["y0"]) * fy_, z_)
                if not inside_cut(*pt_):
                    _smiss31.append((round(pt_[0], 1), round(pt_[1], 1), round(z_, 1)))
        z_ += 1.0
    ok("the shaft inside the hull's cut from its pit to its head (every metre up, 9 points across)", not _smiss31,
       _smiss31[:3])
    # (r42: the tubes are built round what the cars sweep, wider where the track turns: [place, left, right] every piece)
    _wd31 = {k_: max([2.0 * CLR31["half_width"]] + [t_[1] + t_[2] for t_ in v_.get("tube") or []]) for k_, v_ in _sp.items()}
    _wide31 = [(k_, b_["chords"], b_["size"]) for k_, v_ in (CLR31.get("chords") or {}).items() for b_ in v_
               if b_["size"][1] > _wd31[k_] + 1.21 or b_["size"][2] > CLR31["z"][1] - CLR31["z"][0] + 0.81]
    ok("no spur box wider than the tube's inside by more than 1.2 m, or taller by more than 0.8 m (the turns' boxes)",
       not _wide31, (_wide31[:3], _wd31))
# r31: the platforms -- the platform screen doors along every edge, the stairs' turned last flight, the boards; the NCART
# project without occluders; the bays without fixed track (build31_ncart_psd.py, build29_ncart_entr.py, build29_ncart_lift.py)
print("== r31: NCART's platforms: the platform screen doors, the stairs' turn, the boards; no occluders; the bays' track")
_PSD_T = 2.95                                   # the glass pane (its mesh 0.452 m deep: t 2.70..3.16)
_bad_psd, _bad_door, _bad_pts, _bad_turn, _bad_gate, _bad_brd, _bad_stepT = [], [], [], [], [], [], []
_NCTR = NC29.get("train") or {}
_pitch = _NCTR.get("unit_len", 20.747) + _NCTR.get("gap", 0.5)
_poff = (_NCTR.get("back", 9.706) - _NCTR.get("front", 11.041)) / 2.0
_want_off = sorted([((_NCTR.get("units", 2) - 1) / 2.0 - u_) * _pitch + _poff + dy_ for u_ in range(_NCTR.get("units", 2))
                    for dy_ in (-6.81, -0.39)])


def _st_xy(s_, sv, tv):
    return (s_["o"][0] + s_["u"][0] * sv + s_["n"][0] * tv, s_["o"][1] + s_["u"][1] * sv + s_["n"][1] * tv)


def _st_st(s_, x, y):
    dx, dy = x - s_["o"][0], y - s_["o"][1]
    return dx * s_["u"][0] + dy * s_["u"][1], dx * s_["n"][0] + dy * s_["n"][1]


def E31_kind(s_):
    return (s_.get("entrance") or {}).get("kind")


_ts_by = {}
for c in n_collisions.values():
    if c["Name"].endswith(" stair step collision"):
        _ts_by.setdefault(c["Name"].split(" stair step collision")[0].replace(" turn", ""), []).append(c)
_els_tt = [e_ for t_ in (n_elements, elements, s_elements) for e_ in t_.values()
           if "ncart_timetable" in json.dumps(e_.get("Properties") or {})]
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator"),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator", "models")]
try:
    import m_board as _MB42       # noqa: E402  (r42: the stations' boards)
except ImportError as e_:
    _MB42 = None
    print("  (generator/models/m_board.py not loaded: %s)" % e_)
_mesh_by = {}
for o_ in n_added.values():
    _mesh_by.setdefault(o_.get("Name") or "", []).append(o_)
for s_ in NCS_:
    ps_ = s_.get("psd")
    nm_ = "ncart %s" % s_["name"].lower()
    zp_ = s_["platform"]["z"]
    if not ps_:
        _bad_psd.append((s_["id"], "no record"))
        continue
    # the collision: the whole edge, floor to 4.6 m (r34: to the ceiling, 5.7 m)
    for sv in [-35.0 + 2.5 * k_ for k_ in range(29)]:
        for dz in (0.3, 1.2, 2.4, 4.2, 5.5):
            if not hits_n(_st_xy(s_, sv, _PSD_T) + (zp_ + dz,), lambda n_: n_.endswith("platform screen collision")):
                _bad_psd.append((s_["id"], sv, dz))
                break
    # the doorways: where a standing train's passenger doors are (its middle at the platform's middle)
    got_ = sorted(round(d_ * ps_["dir"], 3) for d_ in ps_["doors"])
    if len(ps_["doors"]) != 4 or any(abs(a_ - b_) > 0.01 for a_, b_ in zip(got_, _want_off)):
        _bad_door.append((s_["id"], ps_["doors"], ps_["dir"]))
    # its glass: the runs between the doorways, none inside one -- r34: from the floor to the ceiling (5.7 m: the mesh is 6 m
    # tall, scaled 0.95), and a transom over each doorway from 2.12 m to the ceiling
    for o_ in _mesh_by.get(nm_ + " platform screen", []):
        x_, y_, z_ = design(o_["Transform"]["Position"])
        sv_, tv_ = _st_st(s_, x_, y_)
        if abs(tv_ - (_PSD_T + 0.206 - 0.401)) > 0.01:           # the mesh's pivot: its wall line less its depth (0.401)
            _bad_psd.append((s_["id"], "glass off the line", round(tv_, 3)))
        sc_ = (o_["Transform"].get("Scale") or {}).get("Z", 1.0)
        if abs(z_ - zp_) > 0.01 or abs(sc_ * 6.0 - 5.7) > 0.01:
            _bad_psd.append((s_["id"], "glass not floor to ceiling", round(z_ - zp_, 3), round(sc_ * 6.0, 3)))
    if len(_mesh_by.get(nm_ + " platform screen", [])) < 5:
        _bad_psd.append((s_["id"], "glass runs", len(_mesh_by.get(nm_ + " platform screen", []))))
    _tr_ = _mesh_by.get(nm_ + " platform screen transom", [])
    _tr_s = []
    for o_ in _tr_:
        x_, y_, z_ = design(o_["Transform"]["Position"])
        sv_, tv_ = _st_st(s_, x_, y_)
        sc_ = (o_["Transform"].get("Scale") or {}).get("Z", 1.0)
        _tr_s.append(sv_)
        if abs(tv_ - (_PSD_T + 0.206 - 0.401)) > 0.01 or abs(z_ - (zp_ + 2.12)) > 0.01 or abs(z_ + sc_ * 6.0 - (zp_ + 5.7)) > 0.01:
            _bad_psd.append((s_["id"], "a transom off its place", round(tv_, 3), round(z_ - zp_, 3), round(sc_ * 6.0, 3)))
    for d_ in ps_["doors"]:
        if not any(abs((d_ - 1.3) - sv_) < 0.01 or abs((d_ + 1.3) - sv_) < 0.01 for sv_ in _tr_s):
            _bad_psd.append((s_["id"], "no transom over the doorway at", d_))
    if len(_tr_) != len(ps_["doors"]):
        _bad_psd.append((s_["id"], "transoms", len(_tr_)))
    # the boarding point and the arrival point behind the screen, clear of the stairs' turned flight
    for what_, pt_ in (("board", s_["board"]), ("arrive", s_["arrive"])):
        sv_, tv_ = _st_st(s_, pt_[0], pt_[1])
        kp_ = (s_.get("entrance") or {}).get("keep")
        if tv_ < _PSD_T + 0.6 or (kp_ and kp_[0] - 1.0 < sv_ < kp_[1] + 1.0):
            _bad_pts.append((s_["id"], what_, round(sv_, 2), round(tv_, 2), kp_))
    # the boards: two (three at a penthouse hall), as recorded -- r42: a board of the line's own at each (models/m_board.py:
    # each game rolls its numerals behind its windows), YOU ARE HERE on this very stop, nothing in front of it
    brd_ = s_.get("boards") or []
    _nb_ = 3 if E31_kind(s_) == "unit" else 2                     # a penthouse hall's board too
    _bp_ = _mesh_by.get(nm_ + " departure board", []) + _mesh_by.get(nm_ + " hall departure board", [])
    _bh_ = _mesh_by.get(nm_ + " departure board here", []) + _mesh_by.get(nm_ + " hall departure board here", [])
    if not (len(brd_) == len(_bp_) == len(_bh_) == _nb_):
        _bad_brd.append((s_["id"], "boards", len(brd_), len(_bp_), len(_bh_)))
    for b_ in brd_:
        _m_ = [o_ for o_ in _bp_ if math.dist(design(o_["Transform"]["Position"]), b_[:3]) < 0.01 and
               abs((yaw_of(o_) - b_[3] + 180.0) % 360.0 - 180.0) < 0.01 and "\\cp_board_%s_" % s_["line"].lower() in o_["Mesh"]["Path"]]
        if len(_m_) != 1:
            _bad_brd.append((s_["id"], "no board of its line at", b_))
        fx_, fy_ = -math.sin(math.radians(b_[3])), math.cos(math.radians(b_[3]))
        if _MB42 is not None:
            stops_ = [v_.lower() for v_ in _MB42.LINES[s_["line"].lower()][2]]
            u_ = _MB42.stop_u(stops_.index(s_["name"].lower()), len(stops_)) if s_["name"].lower() in stops_ else 1e9
            w_ = (b_[0] - fy_ * u_ + fx_ * _MB42.FACE, b_[1] + fx_ * u_ + fy_ * _MB42.FACE, b_[2] + _MB42.STOP_Z)
            if not any(math.dist(design(o_["Transform"]["Position"]), w_) < 0.01 for o_ in _bh_):
                _bad_brd.append((s_["id"], "YOU ARE HERE not on its own stop", b_))
        for u_ in (-1.3, 0.0, 1.3):
            for f_ in (0.3, 0.7, 1.4):                        # (a party wall's other side: its box 0.25 m into this room)
                for z_ in (-0.7, 0.2, 0.9):
                    pt_ = (b_[0] - fy_ * u_ + fx_ * f_, b_[1] + fx_ * u_ + fy_ * f_, b_[2] + z_)
                    for c_ in hits(pt_) + hits_c(pt_) + hits_n(pt_, lambda n_: True):
                        _bad_brd.append((s_["id"], "in front of it", c_["Name"] if isinstance(c_, dict) else str(c_)))
        for t_ in (added, n_added, s_added):
            for o_ in t_.values():
                q_ = o_["Transform"]["Position"]
                if abs(q_["X"] - SX - b_[0]) > 2.0 or abs(q_["Y"] - SY - b_[1]) > 2.0 or abs(q_["Z"] - SZ - b_[2]) > 1.1 \
                        or "departure board" in o_["Name"]:
                    continue
                dx_, dy_ = q_["X"] - SX - b_[0], q_["Y"] - SY - b_[1]
                if 0.12 < dx_ * fx_ + dy_ * fy_ < 1.2 and abs(-dx_ * fy_ + dy_ * fx_) < 1.4:
                    _bad_brd.append((s_["id"], "a piece in front of it", o_["Name"]))
    # the ring lines' stairs: their last flight turned along the platform; no step comes down at the track (r36: lifts
    # now -- their turnstiles on the way to the lift: on the platform's side of the screen)
    E_ = s_.get("entrance") or {}
    if E_.get("lift"):
        gates_ = [e_ for e_ in n_elements.values() if e_.get("Name") == nm_ + " gate"]
        if len(gates_) != 1:
            _bad_gate.append((s_["id"], len(gates_)))
        else:
            gx_, gy_, _ = design(gates_[0]["Transform"]["Position"])
            gs_, gt_ = _st_st(s_, gx_, gy_)
            if gt_ < _PSD_T + 0.8:
                _bad_gate.append((s_["id"], round(gs_, 2), round(gt_, 2)))
    elif E_.get("kind") in ("radial", "hall"):
        tn_ = (E_.get("stairs") or {}).get("turn")
        if not tn_:
            _bad_turn.append((s_["id"], "not turned"))
            continue
        fh_ = math.radians(E_["foot"][3])
        fw_ = (-math.sin(fh_), math.cos(fh_))                 # the foot's heading: 0 faces +y, counter-clockwise
        if abs(fw_[0] * s_["n"][0] + fw_[1] * s_["n"][1]) > 0.02:
            _bad_turn.append((s_["id"], "the foot faces the track", round(E_["foot"][3], 1)))
        for c in _ts_by.get(nm_, []):
            x_, y_, z_, hx_, hy_, hz_, a_ = box_parts(c)
            sv_, tv_ = _st_st(s_, x_, y_)
            if tv_ < tn_["landing_t"][0] - 0.05:
                _bad_stepT.append((s_["id"], round(sv_, 2), round(tv_, 2)))
                break
        sg_ = (tn_["landing_t"][0] + tn_["landing_t"][1]) / 2.0
        for dz_ in (0.4, 1.2):
            if not hits_n(_st_xy(s_, tn_["gate_s"] - tn_["side"] * 1.5, sg_) + (tn_["landing_z"] - 0.9,),
                          lambda n_: "step collision" in n_ or "fill collision" in n_) and False:
                pass
        # the landing: walked on (its collision), nothing under it, its open edges guarded
        lt_ = tn_["landing_t"]
        sk_ = (tn_["flight_s"][0] + tn_["flight_s"][1]) / 2.0 - tn_["side"] * 2.75
        if not hits_n(_st_xy(s_, sk_, (lt_[0] + lt_[1]) / 2.0) + (tn_["landing_z"] - 0.1,),
                      lambda n_: n_.endswith("stair turn landing collision")):
            _bad_turn.append((s_["id"], "no landing collision"))
        if not hits_n(_st_xy(s_, sk_, (lt_[0] + lt_[1]) / 2.0) + (zp_ + 0.9,), lambda n_: n_.endswith("stair turn fill collision")):
            _bad_turn.append((s_["id"], "open under the landing"))
        if not hits_n(_st_xy(s_, sk_, lt_[0] - 0.03) + (tn_["landing_z"] + 0.6,),
                      lambda n_: n_.endswith("stair turn balustrade collision")):
            _bad_turn.append((s_["id"], "the landing's track edge unguarded"))
        gates_ = [e_ for e_ in n_elements.values() if e_.get("Name") == nm_ + " gate"]
        if len(gates_) != 1:
            _bad_gate.append((s_["id"], len(gates_)))
        else:
            gx_, gy_, _ = design(gates_[0]["Transform"]["Position"])
            gs_, gt_ = _st_st(s_, gx_, gy_)
            if abs(gs_ - tn_["gate_s"]) > 0.05 or gt_ < _PSD_T + 0.8:
                _bad_gate.append((s_["id"], round(gs_, 2), round(gt_, 2), tn_["gate_s"]))
ok("a platform screen along every platform's edge: its collision the whole length (s -35..35), floor to the ceiling (r34); "
   "its glass from the floor to the ceiling (5.7 m), a glass transom over every doorway (2.12 m up to the ceiling)",
   not _bad_psd and len(NCS_) == 24, _bad_psd[:3])
ok("its doorways where a standing train's four passenger doors are (two a car: %s m from its middle along its way)" %
   ", ".join("%.2f" % v_ for v_ in _want_off), not _bad_door, _bad_door[:3])
ok("every boarding and arrival point on the platform's side of the screen and clear of the stairs' turned flight",
   not _bad_pts, _bad_pts[:3])
ok("r42: the boards: two a station (three at the penthouse halls' five: 53), each its line's own board where the layout says "
   "(the numerals' props go by it), YOU ARE HERE on the station's own stop, nothing in front of any", not _bad_brd
   and sum(len(s_.get("boards") or []) for s_ in NCS_) == 53, _bad_brd[:3])
_brd42 = NC29.get("board") or {}
_num42 = sorted(o_["Mesh"]["Path"] for o_ in n_added.values() if o_["Name"].startswith("departure board numerals"))
ok("r42: none of the game's NcartTimetable devices left (they count on a clock of their own); the four strips of numerals in "
   "the package once each, for the props", not _els_tt and _num42 == sorted(
       list((_brd42.get("strips") or {}).values()) + list((_brd42.get("states") or {}).values())) and len(_num42) == 4,
   (len(_els_tt), _num42))
if _MB42 is not None:
    ok("r42: the layout's board is the model's (its windows, cells and strips: what client/ncart_board.lua rolls by)",
       _brd42.get("trackU") == list(_MB42.TRACK_U) and _brd42.get("digitU") == dict(_MB42.DIGIT_U)
       and (_brd42.get("digitZ"), _brd42.get("stateZ"), _brd42.get("pitch"), _brd42.get("spitch"), _brd42.get("yDigit"),
            _brd42.get("yState"), _brd42.get("face")) == (_MB42.DIGIT_Z, _MB42.STATE_Z, _MB42.PITCH, _MB42.SPITCH, _MB42.Y_DIGIT,
                                                          _MB42.Y_STATE, _MB42.FACE), _brd42)
ok("the ring lines' entrances (11 radial, 2 halls): r36 lifts, their passages from the platform's back wall (r31's turned "
   "stairs gone)", not _bad_turn and not _bad_stepT and
   sum(1 for s_ in NCS_ if (s_.get("entrance") or {}).get("kind") in ("radial", "hall") and (s_.get("entrance") or {}).get("lift")) == 13,
   (_bad_turn + _bad_stepT)[:3])
ok("the turnstiles on the way to each lift (one gate, on the platform's side of the screen, clear of it)", not _bad_gate, _bad_gate[:3])
_occ31 = [o_["Name"] for o_ in n_added.values() if o_.get("Occluder") != {"Type": "None", "AutohideScale": 255}]
ok("no mesh of the NCART project occludes (%d meshes)" % len(n_added), not _occ31, _occ31[:3])
_bays31 = []
for l_, zl_ in (_land if "_land" in dir() else {}).items():
    for o_ in n_added.values():
        if o_["Name"].endswith("train elevator spur track"):
            x_, y_, z_ = design(o_["Transform"]["Position"])
            bay_ = NLF.get("bay") or {}
            if abs(x_ - bay_.get("x_spur", 1e9)) < 3.5 and bay_.get("y0", 1e9) - 0.5 < y_ < bay_.get("y1", -1e9) + 0.5 and abs(z_ - zl_) < 1.0:
                _bays31.append((l_, round(x_, 2), round(y_, 2), round(z_, 2)))
ok("no fixed track in the train elevator's bays (the lift table's track moves with the car: client/ncart.lua)",
   not _bays31, _bays31[:3])
# r29: the palace's map boards (build29_maps.py, in NCART's project; the map's pictures: gen_maps.py)
print("== r29: the palace's map boards")
MPB = (R29.get("maps") or {})
_boards = MPB.get("boards") or []
_walks29 = ("C1", "C2", "C3", "C4", "C5", "C7", "C8", "C9", "CE", "CW") + (("OB",) if R30 else ())   # r30: the Opera bridge
# r37.3: "remove the map that is under the christmas tree it is overlapping props" -- the Sky Deck's first board (T1 1)
ok("%d map boards: two in each of the %d walkways and bridges (by the lifts and at the far end), one on the Sky Deck (r37.3: "
   "the one under the Christmas tree gone), one in each of the five NCART halls on the penthouse level (r29b)" % (
       len(_boards), len(_walks29)),
   len(_boards) == 6 + 2 * len(_walks29) and sum(1 for b_ in _boards if b_["sector"] == "T1") == 1
   and not any(str(o_.get("Name", "")).startswith("map T1 1 ") for t_ in (added, n_added, n_elements, s_added, s_elements)
               for o_ in t_.values())
   and sorted(b_["sector"] for b_ in _boards if b_["sector"].startswith("NCH")) == ["NCH%d" % k_ for k_ in range(20, 25)]
   and all(sum(1 for b_ in _boards if b_["sector"] == w_) == 2 for w_ in _walks29),
   sorted(set(b_["sector"] for b_ in _boards)))
_bad_b = []
for b_ in _boards:
    x_, y_, z_ = b_["x"], b_["y"], b_["z"]
    if first_sector(x_ + b_["fx"] * 1.0, y_ + b_["fy"] * 1.0, z_ + 1.0) not in (b_["sector"], "CD"):
        _bad_b.append((b_["id"], "sector", first_sector(x_ + b_["fx"] * 1.0, y_ + b_["fy"] * 1.0, z_ + 1.0)))
    if not floor_under((x_ + b_["fx"] * 0.8, y_ + b_["fy"] * 0.8, z_)):
        _bad_b.append((b_["id"], "no floor in front"))
    # (r30: the Opera bridge's two are in the opera house's project)
    if not (hits_n((x_ - b_["fx"] * 0.1, y_ - b_["fy"] * 0.1, z_ + 1.5), lambda n_: n_.endswith("map board collision")) or
            hits_t((x_ - b_["fx"] * 0.1, y_ - b_["fy"] * 0.1, z_ + 1.5), lambda n_: n_.endswith("map board collision"))):
        _bad_b.append((b_["id"], "no collision"))
    # nothing in front of it to read it from, 1.2 m out (knee and chest), the lane past it clear
    for dz_ in (0.6, 1.5):
        _q = (x_ + b_["fx"] * 1.2, y_ + b_["fy"] * 1.2, z_ + dz_)
        st_ = blocked(_q) + [c_["Name"] for c_ in hits_n(_q) + hits_t(_q)]
        if st_:
            _bad_b.append((b_["id"], "in front", st_[:1]))
_bnames = {}
for o_ in list(n_added.values()) + list(n_elements.values()) + list(t_added.values()) + list(t_elements.values()):
    nm_ = o_.get("Name") or ""
    if nm_.startswith("map "):
        k_ = nm_.split(" map")[0]
        _bnames.setdefault(k_, set()).add(nm_[len(k_):].strip())
_missing = [k_ for k_, v_ in _bnames.items() if not {"map board", "map", "map light"} <= v_ or not any(t_.startswith("map title") for t_ in v_)]
ok("every board on its floor, in its walkway (or the Sky Deck), solid, readable from 1.2 m with nothing in the way",
   not _bad_b, _bad_b[:4])
ok("every board has its panel, the metro map board on it, PALACE MAP over it and a light", len(_bnames) == len(_boards) and not _missing,
   (len(_bnames), _missing[:3]))
_lv = MPB.get("levels") or []
_res_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "crystal_palace", "ui", "maps")
ok("%d map levels (r30: the opera's), each with its picture's world box round the axis (and the picture in the resource)" % len(_lv),
   [l_["id"] for l_ in _lv] == ["cinema"] + (["opera"] if R30 else []) + ["ringL", "galleria", "ringU", "skygarden", "residences",
                                                                       "skydeck", "dome"] and all(abs((l_["bounds"][0] + l_["bounds"][2]) / 2.0 - CX) < 0.01 and abs((l_["bounds"][1] + l_["bounds"][3]) / 2.0 - CY) < 0.01
                         for l_ in _lv) and all(os.path.exists(os.path.join(_res_dir, l_["id"] + ".png")) for l_ in _lv),
   [l_["id"] for l_ in _lv])
ok("the NCART project under NCWE Studio's 64 MiB (%.2f MiB)" % (os.path.getsize(NC_PATH) / 1048576.0 if NC_PATH else 0),
   NC_PATH and os.path.getsize(NC_PATH) < 64 * 1048576)


# ------------------------------------------------------------------------------------------------ r30
if R30:
    print("== r30: the Holo Opera House (a project of its own), the Opera bridge, the North Lift's opera stop")
    TH30, BR30 = R30.get("theater") or {}, R30.get("bridge") or {}
    _thsz = os.path.getsize(TH_PATH) if TH_PATH and os.path.exists(TH_PATH) else 0
    ok("the opera house: its own project (%s), loaded, under NCWE Studio's 64 MiB (%.2f MiB)" % (R30.get("file"), _thsz / 1048576.0),
       thd is not None and 0 < _thsz < 64 * 1048576)
    _c30 = TH30.get("counts") or {}
    ok("its project as built: %d meshes, %d elements, %d collision boxes (the layout's counts)" % (
       len(t_added), len(t_elements), len(t_collisions)),
       dict(_c30, meshes=_c30.get("meshes", 0) + sum(1 - f_["removed"] for f_ in ((L.get("r37") or {}).get("frames") or {}).get("lifts")
                                                       or [] if f_["project"] == "theater")) ==
       {"meshes": len(t_added) - sum(1 for o_ in t_added.values() if o_.get("Name") == "cinema seat"), "elements": len(t_elements),   # (r44: the cinema's seats)
        "collisions": len(t_collisions) - sum(1 for o_ in t_collisions.values() if o_.get("Name") == "cinema seat collision")}, _c30)
    _fr30 = tuple(TH30.get("frame") or (0.0, 0.0, 0.0))
    _bad30 = []
    for m_ in TH30.get("models") or []:
        os_ = [o_ for o_ in t_added.values() if ("\\%s_" % m_) in ((o_.get("Mesh") or {}).get("Path") or "")]
        if len(os_) != 1 or max(abs(a_ - b_) for a_, b_ in zip(design(os_[0]["Transform"]["Position"]), _fr30)) > 1e-3:
            _bad30.append((m_, len(os_)))
    ok("its %d models (the hull, the foyer, the hall, the tiers, the proscenium, the curtains, the stage, the seats), each "
       "placed once at the theater's frame" % len(TH30.get("models") or []), len(TH30.get("models") or []) == 11 and not _bad30,
       _bad30[:3])
    _se30 = TH30.get("seats") or {}
    ok("%s seats: %s in the stalls, %s in four horseshoe tiers, %s in the boxes" % (
       _se30.get("total"), _se30.get("stalls"), _se30.get("tiers"), _se30.get("boxes")),
       _se30.get("total") == sum(_se30.get(k_, 0) for k_ in ("stalls", "tiers", "boxes")) and _se30.get("total", 0) >= 8900
       and len(TH30.get("tiers") or []) == 4, _se30)          # (r36: 8,970 -- the stalls' middle aisle took 257)
    # exact box tests (pitched slabs too) over every project the game loads there
    _tb30 = _wk.boxes_of(t_collisions.values(), (SX, SY, SZ))
    _ob30 = (_wboxes + _tb30 + _wk.boxes_of(s_collisions.values(), (SX, SY, SZ)) + _wk.boxes_of(c_collisions.values(), (SX, SY, SZ))
             + _wk.boxes_of(n_collisions.values(), (SX, SY, SZ)))
    _ix30 = _wk.BoxIndex(_ob30, 2.0)

    def _at30(pt_, pad_=0.0):
        return [b_ for b_ in _ix30.at(pt_[0], pt_[1]) if b_.contains(pt_, pad_)]

    _tierbad = []
    for tz_ in TH30.get("tiers") or []:
        n_ = sum(1 for b_ in _tb30 if b_.name == "opera tier corridor floor collision" and abs(b_.hi[2] - tz_) < 0.02)
        if n_ < 20:
            _tierbad.append((tz_, n_))
    ok("every tier's corridor has its floor at its height (%s)" % ", ".join("%.2f" % z_ for z_ in TH30.get("tiers") or []),
       TH30.get("tiers") and not _tierbad, _tierbad)
    ST30, HO30 = TH30.get("stage") or {}, TH30.get("holo") or {}
    _hz30 = HO30.get("z", 0.0)

    def _top_at30(x_, y_, z_):
        """the floor's top at (x, y) is z (within 3 cm): solid just under it, nothing just over it"""
        return bool(_at30((x_, y_, z_ - 0.03))) and not _at30((x_, y_, z_ + 0.03))

    _nofl30 = []
    if ST30:
        # behind the proscenium's wall (2 m thick) wall to wall, and under its opening (54 m) from its face
        for i_ in range(25):
            x_ = ST30["x"][0] + 1.0 + (ST30["x"][1] - ST30["x"][0] - 2.0) * i_ / 24.0
            for j_ in range(12):
                y_ = ST30["y"][0] + 2.5 + (ST30["y"][1] - ST30["y"][0] - 3.5) * j_ / 11.0
                if not _top_at30(x_, y_, _hz30):
                    _nofl30.append((round(x_, 1), round(y_, 1)))
        for i_ in range(19):
            x_ = HO30.get("x", 0.0) - (HO30.get("stage_w", 0.0) / 2.0 - 0.5) * (1.0 - i_ / 9.0)
            for y_ in (ST30["y"][0] + 0.5, ST30["y"][0] + 1.5):
                if not _top_at30(x_, y_, _hz30):
                    _nofl30.append((round(x_, 1), round(y_, 1)))
    ok("the stage: one level floor (%.1f) from the proscenium to the cyclorama, wall to wall (%.0f x %.1f m; 338 points)" % (
       _hz30, (ST30.get("x") or [0, 0])[1] - (ST30.get("x") or [0, 0])[0], (ST30.get("y") or [0, 0])[1] - (ST30.get("y") or [0, 0])[0]),
       ST30 and not _nofl30, _nofl30[:3])
    ok("the hologram's spot (%.2f, %.2f) on the stage's floor, in the middle of the opening, %.0f m from the front" % (
       HO30.get("x", 0), HO30.get("y", 0), HO30.get("y", 0) - (ST30.get("y") or [0])[0]),
       HO30 and _top_at30(HO30["x"], HO30["y"], _hz30) and abs(HO30["x"] - (ST30["x"][0] + ST30["x"][1]) / 2.0) < 0.01
       and ST30["y"][0] + 10.0 < HO30["y"] < ST30["y"][1] - 10.0 and HO30.get("height") == 30.0)
    # the owner's 30 m hologram walks and dances there: nothing solid (any project) over the opening's width and the
    # stage's depth, from the floor up 40 m (the opening's top), every 2 m
    _hw30 = HO30.get("stage_w", 0.0) / 2.0 - 0.3
    _room30, _nroom = [], 0
    if HO30 and ST30:
        x_ = HO30["x"] - _hw30
        while x_ <= HO30["x"] + _hw30 + 1e-6:
            y_ = ST30["y"][0] + 0.3
            while y_ <= ST30["y"][1] - 0.3 + 1e-6:
                z_ = _hz30 + 0.3
                while z_ <= _hz30 + HO30.get("clear_above", 0.0) - 0.3 + 1e-6:
                    _nroom += 1
                    for b_ in _at30((x_, y_, z_)):
                        _room30.append((b_.name, round(x_, 1), round(y_, 1), round(z_, 1)))
                    z_ += 2.0
                y_ += 2.0
            x_ += 2.0
    ok("room for the 30 m hologram: nothing solid over the stage, %.0f m wide, %.1f m deep and %.0f m up (%d points)" % (
       HO30.get("stage_w", 0), HO30.get("stage_d", 0), HO30.get("clear_above", 0), _nroom),
       _nroom > 5000 and not _room30 and HO30.get("clear_above", 0) >= HO30.get("height", 99) + 5.0, _room30[:3])
    _po30 = [b_ for b_ in _tb30 if b_.name == "opera proscenium over the opening collision"]
    ok("the proscenium's opening %.0f m wide and %.0f m high over the stage" % tuple(ST30.get("opening") or (0, 0)),
       len(_po30) == 1 and abs(_po30[0].lo[2] - (_hz30 + (ST30.get("opening") or [0, 0])[1])) < 0.05,
       [round(b_.lo[2], 2) for b_ in _po30])
    # nothing of the palace (or the casino's, NCART's, the Sky Port's projects) inside the round hall (R 42), up to 48 m
    _hall30 = []
    for r_ in (0.0, 10.0, 20.0, 30.0, 38.0, 41.0):
        for k_ in range(0, 360, 12 if r_ else 360):
            x_ = _fr30[0] + r_ * math.cos(math.radians(k_))
            y_ = _fr30[1] + r_ * math.sin(math.radians(k_))
            for dz_ in (2.0, 10.0, 20.0, 30.0, 40.0, 48.0):
                pt_ = (x_, y_, _fr30[2] + dz_)
                for c_ in hits(pt_) + hits_c(pt_) + hits_n(pt_):
                    _hall30.append((c_["Name"], round(x_, 1), round(y_, 1), round(pt_[2], 1)))
    ok("nothing of the palace's other projects inside the round hall (R 41, 2..48 m over the foyer's floor)", not _hall30,
       _hall30[:3])
    # the walk: from the North Lift's opera door over the bridge, through the hull's door, into the foyer -- one floor
    # at 3950, sealed (no edge into a drop: glass and the house's walls all round)
    FO30 = TH30.get("foyer") or {}
    if BR30 and FO30:
        _poly30 = [(BR30["x"][0], BR30["y"][0]), (BR30["x"][1], BR30["y"][0]), (FO30["x"][1], FO30["y"][0]),
                   (FO30["x"][1], FO30["y"][1]), (FO30["x"][0], FO30["y"][1]), (FO30["x"][0], FO30["y"][0])]
        _xm30 = (BR30["x"][0] + BR30["x"][1]) / 2.0
        _wa30 = _wk.audit_floor(_wboxes + _tb30, (NLX, BR30["y"][0] + 1.5), BR30["z"], _poly30, cell=0.25)
        _wb30 = _wk.audit_floor(_wboxes + _tb30, tuple(L["points"]["opera"][:2]), BR30["z"], _poly30, cell=0.25)
        _need30 = 0.6 * ((BR30["x"][1] - BR30["x"][0]) * (BR30["y"][1] - BR30["y"][0])
                         + (FO30["x"][1] - FO30["x"][0]) * (FO30["y"][1] - FO30["y"][0])) / 0.0625
        ok("a walk from the North Lift's door over the bridge into the foyer: one floor (%d cells of 0.25 m), the lift's door "
           "and the foyer's middle on it" % _wa30["reachable"],
           _wa30["start"] == "floor" and _wb30["start"] == "floor" and _wa30["reachable"] == _wb30["reachable"] > _need30,
           (_wa30["start"], _wa30["reachable"], _wb30["start"], _wb30["reachable"], int(_need30)))
        ok("...sealed: no edge into a drop anywhere on the bridge or in the foyer (we are in space)", not _wa30["edges"],
           _wa30["edges"][:2])
        _eg30 = []
        for xa_, xb_ in BR30.get("end_glass") or []:
            x_ = xa_ + 0.15
            while x_ < xb_ - 0.15 + 1e-6:
                for dz_ in (0.5, 2.0, 4.0):
                    if not any("glass collision" in b_.name for b_ in _at30((x_, BR30["y"][0] - 0.1, BR30["z"] + dz_))):
                        _eg30.append((round(x_, 2), dz_))
                x_ += 0.2
        ok("the bridge's start beside the shaft closed with glass on both sides (r30c: flush with the shaft's front, behind "
           "the portal's columns)", BR30.get("end_glass") and not _eg30, _eg30[:3])
        _wst30 = BR30.get("waist") or {}
        _fb30 = [b_ for b_ in _wboxes if b_.name == "Opera bridge floor collision"]
        _lb30 = [b_ for b_ in _wboxes if b_.name == "Opera bridge lid collision"]
        ok("the bridge through the stem's waist: its floor (from %.2f) over the lower flank (%.1f), its lid's collision (to "
           "%.2f) under the upper (%.1f)" % (min([b_.lo[2] for b_ in _fb30] or [0]), (_wst30.get("lower_flank") or [0])[0],
                                              max([b_.hi[2] for b_ in _lb30] or [0]), (_wst30.get("upper_flank") or [0])[0]),
           _fb30 and _lb30 and min(b_.lo[2] for b_ in _fb30) > _wst30["lower_flank"][0] + 0.5
           and max(b_.hi[2] for b_ in _lb30) < _wst30["upper_flank"][0] - 0.2)
    _nl30 = [e_ for e_ in ch["Elevators"].values() if e_["Name"] == "North Lift"]
    ok("the North Lift's first stop: the Holo Opera House at %.0f, its foot" % TH30.get("lift_stop", 0),
       len(_nl30) == 1 and abs(_nl30[0]["Position"]["Z"] - SZ - TH30.get("lift_stop", -1)) < 1e-6
       and _nl30[0]["Floors"][0]["Height"] == 0.0 and _nl30[0]["Floors"][0]["Name"] == "Holo Opera House")
    _sec30 = [s_["id"] for s_ in L["sectors"]]
    ok("sectors OB (the Opera bridge) and OH (the opera house) right after the North Lift's cabin (C6): the bridge is OB; the "
       "foyer, the hall and the stage OH",
       "OB" in _sec30 and "OH" in _sec30 and _sec30.index("OB") == _sec30.index("C6") + 1 and _sec30.index("OH") == _sec30.index("C6") + 2
       and BR30 and first_sector((BR30["x"][0] + BR30["x"][1]) / 2.0, (BR30["y"][0] + BR30["y"][1]) / 2.0, BR30["z"] + 1.0) == "OB"
       and first_sector(L["points"]["opera"][0], L["points"]["opera"][1], L["points"]["opera"][2] + 1.0) == "OH"
       and first_sector(_fr30[0], _fr30[1], _fr30[2] + 1.0) == "OH" and first_sector(HO30["x"], HO30["y"], _hz30 + 1.0) == "OH")
    _mo30 = L["r15"]["monitoring"]
    _mon30 = TH30.get("monitoring") or {}
    _oh30 = [s_ for s_ in _mo30["screens"] if s_["id"] == "OH"]
    _lab30 = ([], [])
    if _oh30:
        _t30 = math.radians(_oh30[0]["th"])
        _lx30, _ly30 = CX + (_mo30["r"] - 0.04) * math.cos(_t30), CY + (_mo30["r"] - 0.04) * math.sin(_t30)
        _lab30 = tuple(sorted((o_.get("Name") or "")[len("monitoring label "):] for o_ in added.values()
                              if (o_.get("Name") or "").startswith("monitoring label ")
                              and math.hypot(design(o_["Transform"]["Position"])[0] - _lx30, design(o_["Transform"]["Position"])[1] - _ly30) < 0.6
                              and abs(design(o_["Transform"]["Position"])[2] - (_oh30[0]["z"] + dz_)) < 0.002) for dz_ in (-0.115, -0.2))
    ok("the video wall: the opera house's screen, labelled OH / HOLO OPERA HOUSE (ring U's unbuilt stretch, UX, gave it up; "
       "the Opera bridge shares it)",
       len(_oh30) == 1 and _mon30.get("screen_from") == "UX" and _mon30.get("shared") == ["OB"]
       and abs(_oh30[0]["th"] - _mon30.get("th", 0)) < 1e-6 and not any(s_["id"] in ("UX", "OB") for s_ in _mo30["screens"])
       and _lab30[0] == sorted("OH") and _lab30[1] == sorted("HOLOOPERAHOUSE"), (_oh30, _lab30))
    _pt30 = L["points"].get("opera_stage") or [0, 0, 0, 0]
    ok("the layout's points: opera (the foyer's middle) and opera_stage (the hologram's spot, facing the hall)",
       "opera" in L["points"] and max(abs(a_ - b_) for a_, b_ in zip(_pt30[:3], (HO30["x"], HO30["y"], _hz30))) < 0.01
       and _pt30[3] == HO30.get("heading") and FO30 and FO30["x"][0] < L["points"]["opera"][0] < FO30["x"][1]
       and FO30["y"][0] < L["points"]["opera"][1] < FO30["y"][1], (_pt30, L["points"].get("opera")))

if TH30:
    # r36 (the owner, 2026-12-01: "opera house room - collision on chairs and isle down the middle / door way floors need
    # fixing I can see through them / elevators to upper floors instead of stairs / statues in the opera lobby , little
    # more decorations")
    print("== r36: the Holo Opera House -- solid seats, the middle aisle, the towers' lifts, the foyer's statues")
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator", "models"))
    import th_geom as _TG36
    _fr36 = tuple(TH30.get("frame") or (0.0, 0.0, 0.0))
    _seatc36 = [c_ for c_ in t_collisions.values() if c_["Name"] == "opera seats collision"]
    _SG36 = {}
    for c_ in _seatc36:
        x_, y_, z_, hx_, hy_, hz_, a_ = box_parts(c_)
        rr_ = math.hypot(hx_, hy_)
        for gx_ in range(int((x_ - rr_) // 4), int((x_ + rr_) // 4) + 1):
            for gy_ in range(int((y_ - rr_) // 4), int((y_ + rr_) // 4) + 1):
                _SG36.setdefault((gx_, gy_), []).append(c_)
    _bad_s36, _sitter373 = [], []
    for st_ in _TG36.all_seats():
        yw_ = math.radians(st_["yaw"])
        fx_, fy_ = -math.sin(yw_), math.cos(yw_)
        # the seat's pan under its cushion (0.3 m behind its front edge) at 0.2 m and its back (0.6 m behind) at 0.9 m:
        # inside a box (r37.3: the pans' boxes 0.40 m high, under the cushion)
        for back_, dz_ in ((0.3, 0.2), (0.6, 0.9)):
            px_, py_ = _fr36[0] + st_["x"] - fx_ * back_, _fr36[1] + st_["y"] - fy_ * back_
            pt_ = (px_, py_, _fr36[2] + st_["z"] + dz_)
            if not any(in_obb(c_, pt_) for c_ in _SG36.get((int(px_ // 4), int(py_ // 4)), [])):
                _bad_s36.append((st_["block"], st_.get("row"), round(st_["x"], 2), round(st_["y"], 2), back_))
                break
        # r37.3: where a sitter is -- the seat's middle over the cushion (0.55 m: the hips; 0.9 m: the chest) -- no box
        for back_, dz_ in ((0.25, 0.55), (0.25, 0.9), (0.1, 0.6)):
            px_, py_ = _fr36[0] + st_["x"] - fx_ * back_, _fr36[1] + st_["y"] - fy_ * back_
            pt_ = (px_, py_, _fr36[2] + st_["z"] + dz_)
            if any(in_obb(c_, pt_) for c_ in _SG36.get((int(px_ // 4), int(py_ // 4)), [])):
                _sitter373.append((st_["block"], st_.get("row"), round(st_["x"], 2), round(st_["y"], 2), back_, dz_))
                break
    ok("every seat solid (%d seats: its pan and its back inside one of the %d seats' collision boxes)" % (
       len(_TG36.all_seats()), len(_seatc36)), not _bad_s36 and len(_seatc36) == sum((TH30.get("seat_boxes") or {}).values()),
       (len(_bad_s36), _bad_s36[:3]))
    ok("r37.3: a sitter's place in every seat free (its middle over the cushion, hips to chest: the seats' boxes are its "
       "back and its pan under the cushion -- a seated body is not pushed up out of it)", not _sitter373,
       (len(_sitter373), _sitter373[:3]))
    # the middle aisle: from the stalls' doors straight down to the front aisle, 2.4 m wide, nothing in the way
    _mid36 = []
    for k_ in range(40):
        yv_ = -41.0 + (_TG36.apron_y(0.0) - _TG36.FRONT_AISLE - 0.5 + 41.0) * k_ / 39.0
        for xv_ in (-0.9, 0.0, 0.9):
            zf_ = _TG36.stall_z(xv_, yv_)
            for dz_ in (0.5, 1.4):
                b_ = [c_["Name"] for c_ in hits_t((_fr36[0] + xv_, _fr36[1] + yv_, _fr36[2] + zf_ + dz_))
                      if not c_["Name"].endswith(("floor collision", "floor (pitched) collision"))]
                if b_:
                    _mid36.append((round(xv_, 1), round(yv_, 1), dz_, b_[:1]))
    ok("the stalls' middle aisle (r36): walkable straight from the stalls' doors to the stage's front aisle (2.4 m wide: "
       "no seat in it); %d stalls seats now" % (TH30.get("seats") or {}).get("stalls", 0),
       not _mid36 and -90.0 in _TG36.STALL_AISLES and _TG36.stall_aisle_w(-90.0) >= 2.4, _mid36[:3])
    # the towers' lifts (no stairs): two, five stops each (the foyer and the tiers), their ways out clear, floor under them
    _tl36 = TH30.get("lifts") or []
    _tel36 = {e_["Name"]: e_ for e_ in ((thd or {}).get("Changes", {}).get("Elevators", {}) or {}).values()}
    _bad_tl = []
    for l_ in _tl36:
        e_ = _tel36.get(l_["name"])
        if not e_:
            _bad_tl.append((l_["name"], "missing"))
            continue
        ex_, ey_, ez_ = design(e_["Position"])
        zs_ = [ez_ + f_["Height"] for f_ in e_["Floors"]]
        want_ = [_fr36[2]] + [_fr36[2] + L_ for L_ in _TG36.TIER_L]
        yw_ = math.radians(float(e_["Yaw"]))
        fx_, fy_ = math.sin(yw_), -math.cos(yw_)
        if (len(zs_) != 5 or any(abs(a_ - b_) > 0.01 for a_, b_ in zip(zs_, want_)) or e_.get("Shaft") is not False
                or abs(fx_ * (ex_ - _fr36[0])) < 1.0 or fx_ * (ex_ - _fr36[0]) > 0):          # facing in, towards the passages
            _bad_tl.append((l_["name"], [round(z_ - _fr36[2], 2) for z_ in zs_], round(fx_, 3)))
            continue
        dx_, dy_ = l_["door"]
        for z_s in zs_:
            for dz in (0.5, 1.4, 2.2):
                b_ = [c_["Name"] for c_ in hits_all((dx_ + fx_ * 1.2, dy_ + fy_ * 1.2, z_s + dz))
                      if not c_["Name"].endswith(("floor collision", "lid collision", "ceiling collision"))]
                if b_:
                    _bad_tl.append((l_["name"], round(z_s - _fr36[2], 2), dz, b_[:1]))
            if not hits_all((dx_ + fx_ * 1.0, dy_ + fy_ * 1.0, z_s - 0.05), lambda n_: "floor collision" in n_):
                _bad_tl.append((l_["name"], round(z_s - _fr36[2], 2), "no floor before its door"))
            # and from its door to the passage's door at the chamfer: the lobby's floor all the way
    _steps36 = [c_["Name"] for c_ in t_collisions.values() if c_["Name"] in ("opera tower step collision", "opera tower landing collision")]
    ok("the towers' lifts (r36: no stairs): %s -- five stops (the foyer, the four tiers), facing the lobby, the way out clear and "
       "floored at every stop" % ", ".join(l_["name"] for l_ in _tl36),
       len(_tl36) == 2 and len(_tel36) == 2 and not _bad_tl and not _steps36, (_bad_tl[:3], len(_steps36)))
    # every tier's lobby: a walk from the lift's door to the passage's door at the chamfer, floor all the way
    _bad_lob = []
    for sx_ in (1.0, -1.0):
        for L_ in _TG36.TIER_L:
            a_ = (sx_ * (_TG36.TW_LIFT_X - _TG36.TW_SHAFT[0] - 1.0), _TG36.TW_LIFT_Y)
            b_ = (sx_ * (_TG36.TW_X0 + _TG36.TW_T + 1.4), _TG36.TW_Y1 - _TG36.TW_T - 1.4)
            for k_ in range(9):
                u_ = k_ / 8.0
                px_, py_ = _fr36[0] + a_[0] + (b_[0] - a_[0]) * u_, _fr36[1] + a_[1] + (b_[1] - a_[1]) * u_
                if not hits_t((px_, py_, _fr36[2] + L_ - 0.05), lambda n_: n_ == "opera tower lobby floor collision"):
                    _bad_lob.append((sx_, L_, k_, "no floor"))
                b2_ = [c_["Name"] for c_ in hits_t((px_, py_, _fr36[2] + L_ + 1.2))]
                if b2_:
                    _bad_lob.append((sx_, L_, k_, b2_[:1]))
    ok("every tier's lobby in both towers: floored and clear from the lift's door to the passage's door", not _bad_lob, _bad_lob[:3])
    # the foyer: two lions at the stalls' doors facing the visitors, four figures on the south wall facing the foyer, each
    # on its plinth (solid)
    _stat36 = [o_ for o_ in t_added.values() if (o_.get("Name") or "").startswith("opera foyer statue (")]
    _pl36 = [c_ for c_ in t_collisions.values() if c_["Name"] == "opera foyer statue plinth collision"]
    _bad_st36 = []
    for (px_, py_, w_, h_) in _TG36.FOYER_PLINTHS:
        on_ = [o_ for o_ in _stat36 if abs(design(o_["Transform"]["Position"])[0] - (_fr36[0] + px_)) < w_ / 2.0
               and abs(design(o_["Transform"]["Position"])[1] - (_fr36[1] + py_)) < w_ / 2.0
               and abs(design(o_["Transform"]["Position"])[2] - (_fr36[2] + h_)) < 0.01]
        if len(on_) != 1:
            _bad_st36.append((px_, py_, len(on_)))
            continue
        yw_ = math.radians(yaw_of(on_[0]))
        f_ = (math.sin(yw_), -math.cos(yw_))                      # the statues face their local -y
        want_ = (0.0, -1.0) if py_ > -55.0 else (0.0, 1.0)
        if abs(f_[0] - want_[0]) > 1e-3 or abs(f_[1] - want_[1]) > 1e-3:
            _bad_st36.append((px_, py_, "facing", [round(v_, 3) for v_ in f_]))
    ok("the foyer's statues: two lions at the stalls' doors facing the visitors, four figures on the south wall facing the "
       "foyer, each on its plinth (%d plinths solid); palms, paintings, the stanchions" % len(_pl36),
       not _bad_st36 and len(_stat36) == 6 and len(_pl36) == 6 and
       sum(1 for c_ in t_collisions.values() if c_["Name"] == "opera foyer planter collision") == 4 and
       sum(1 for o_ in t_added.values() if o_.get("Name") == "opera foyer painting") == 4 and
       sum(1 for c_ in t_collisions.values() if c_["Name"] == "opera foyer stanchions collision") == 4, _bad_st36[:3])

CR30 = R30.get("cradles") or {}
if CR30:
    print("== r30: the Sky Port's docking berths")
    _br30 = [o_ for o_ in added.values() if o_["Name"] == "sky port docking berths"]
    ok("one model for the three berths (cp_skyport_cradles), at the station's axis (%.1f, %.1f, %.1f)" % tuple(CR30["origin"]),
       len(_br30) == 1 and "\\cp_skyport_cradles_" in _br30[0]["Mesh"]["Path"]
       and max(abs(a_ - b_) for a_, b_ in zip(design(_br30[0]["Transform"]["Position"]), CR30["origin"])) < 1e-3
       and abs(CR30["origin"][0] - CX) < 1e-6 and abs(CR30["origin"][1] - CY) < 1e-6, [o_["Mesh"]["Path"] for o_ in _br30])
    _fl30 = [e_ for e_ in elements.values() if (e_.get("Name") or "").endswith(" tower flood")]
    _bc30 = [e_ for e_ in elements.values() if (e_.get("Name") or "").endswith(" tower beacon")]
    ok("its lights: a floodlight on each tower's boom over the ship and a red beacon on each tower's top (%d + %d)" % (
       len(_fl30), len(_bc30)),
       len(_fl30) == 12 and len(_bc30) == 6 and CR30.get("lights") == {"flood": 12, "beacon": 6}
       and all(e_["Properties"].get("Intensity") == 3200.0 for e_ in _fl30)
       and sorted(e_["Name"] for e_ in _bc30) == sorted("dock %d %s tower beacon" % (n_, t_) for n_ in (1, 2, 3) for t_ in ("aft", "fwd")))
    _pad30, _foot30, _walk30 = [], [], []
    for n_, dk_ in sorted(CR30["docks"].items()):
        for k_, c_ in dk_["clamps"].items():
            if not all(0.04 <= v_ <= 0.4 for v_ in c_["pad_into_hull"]):
                _pad30.append((n_, k_, c_["pad_into_hull"]))
            if not c_["footing"][0] < c_["footing"][1] < c_["pad_top"]:
                _foot30.append((n_, k_, c_["footing"], c_["pad_top"]))
        for k_, t_ in dk_["towers"].items():
            if not all(0.04 <= v_ <= 0.4 for v_ in t_["arm_into_hull"] + t_["top_into_hull"]):
                _pad30.append((n_, k_, t_["arm_into_hull"], t_["top_into_hull"]))
            if not t_["footing"][0] < t_["footing"][1]:
                _foot30.append((n_, k_, t_["footing"]))
        # nobody walks there: no clamp or tower (its foot to its top) inside a sector of the palace
        if not dk_.get("ship"):
            _walk30.append((n_, "the layout has no ship frame"))
            continue
        (px_, py_), (ax_, ay_) = dk_["ship"]["p"], dk_["ship"]["axis"]
        for k_, c_ in dk_["clamps"].items():
            t_, e_ = (float(v_) for v_ in k_.split(","))
            x_, y_ = px_ + ax_ * t_ - ay_ * e_ - SX, py_ + ay_ * t_ + ax_ * e_ - SY
            for z_ in (c_["footing"][1] + 1.0, (c_["footing"][1] + c_["pad_top"]) / 2.0, c_["pad_top"] - 0.5):
                if first_sector(x_, y_, z_ - SZ):
                    _walk30.append((n_, k_, first_sector(x_, y_, z_ - SZ)))
        for k_, t_ in dk_["towers"].items():
            x_, y_ = t_["centre"][0] - SX, t_["centre"][1] - SY
            z_ = t_["footing"][1] - SZ
            while z_ <= CR30["origin"][2] + 66.0:            # to the model's top (65.9 m over its origin)
                if first_sector(x_, y_, z_):
                    _walk30.append((n_, k_, first_sector(x_, y_, z_)))
                z_ += 3.0
    ok("every clamp's pad and every arm's and top clamp's pads bear on the ship's hull (0.04..0.4 m into it, NCWE's rays)",
       not _pad30 and sum(len(d_["clamps"]) for d_ in CR30["docks"].values()) == 15
       and sum(len(d_["towers"]) for d_ in CR30["docks"].values()) == 6, _pad30[:3])
    ok("every clamp's and tower's footing down into the station's dish (attached at both ends)", not _foot30, _foot30[:3])
    ok("nobody walks there: no clamp or tower in any of the palace's sectors (the Sky Deck, the gangways, the ships' cabins)",
       not _walk30, _walk30[:3])
    _bcol30 = [c_["Name"] for c_ in collisions.values() if any(w_ in c_["Name"].lower() for w_ in ("berth", "cradle", "clamp"))]
    ok("...and nothing solid of them (no collision)", not _bcol30, _bcol30[:3])

NF30 = NC29.get("floor") or {}
if NF30:
    print("== r30: NCART's ride floor (under every track, for the ride in the real train)")
    _rf30 = [c_ for c_ in n_collisions.values() if c_["Name"] == "ncart ride floor"]
    ok("%d ride floor boxes: %d under the loops' chords (r32: %d more under track B's), %d under the spurs' pieces, %d over "
       "the bays (as built)" % (len(_rf30), NF30.get("loop", 0), NF30.get("loopB", 0), NF30.get("spur", 0), NF30.get("bay", 0)),
       len(_rf30) == NF30.get("loop", 0) + NF30.get("loopB", 0) + NF30.get("spur", 0) + NF30.get("bay", 0)
       and NF30.get("loop") == sum(len(l_["verts"]) for l_ in NCL) and NF30.get("bay") == 4, len(_rf30))
    _rfb30 = _wk.boxes_of(_rf30, (SX, SY, SZ))
    _rix30 = _wk.BoxIndex(_rfb30, 2.0)

    import nc_track as NCT42       # noqa: E402  (r42: the way the cars run: generator/nc_track.py)

    def _rf_top(x_, y_, z_):
        """the ride floor's top at (x, y) is z (within 3 cm)"""
        return (any(b_.contains((x_, y_, z_ - 0.03)) for b_ in _rix30.at(x_, y_))
                and not any(b_.contains((x_, y_, z_ + 0.03)) for b_ in _rix30.at(x_, y_)))

    _lbad30 = []
    for l_ in NCL:
        V_, dk_ = l_["verts"], l_["z"]["deck"]
        for i_ in range(len(V_)):
            a_, b_ = V_[i_], V_[(i_ + 1) % len(V_)]
            for f_ in (0.002, 0.5, 0.998):
                x_, y_ = a_[0] + (b_[0] - a_[0]) * f_, a_[1] + (b_[1] - a_[1]) * f_
                if not _rf_top(x_, y_, dk_):
                    _lbad30.append((l_["id"], i_, f_))
        if not dk_ < l_["z"]["plat"] - 0.5:
            _lbad30.append((l_["id"], "deck", dk_, "platform", l_["z"]["plat"]))
    ok("under every chord of the four loops: the floor's top the line's deck, end to end (and under its platforms' level)",
       not _lbad30, _lbad30[:3])
    _sbad30 = []
    for lid_, sp_ in sorted((NLF.get("spurs") or {}).items()):
        # r42: where the car's middle runs (generator/nc_track.py), every metre from the turnout to the bay's stop
        for q_ in NCT42.Track(sp_["path"], False, u0=-sp_["lead"]).car([0.5 * k_ for k_ in range(int(sp_["stop"] * 2))])[0]:
            if not _rf_top(*(float(v_) for v_ in q_)):
                _sbad30.append((lid_, [round(float(v_), 2) for v_ in q_]))
    ok("under every metre of the four spurs: the floor follows the car's middle as it climbs (pitched with it, r30c; r42: along "
       "the way the cars run)", not _sbad30, (len(_sbad30), _sbad30[:3]))
    _bbad30 = []
    for lid_, zl_ in sorted((NLF.get("landings") or {}).items()):
        for dx_ in (-1.0, 0.0, 1.0):
            for dy_ in (-11.0, 0.0, 11.0):
                if not _rf_top(NLF["bay"]["x_spur"] + dx_, NLF["bay"]["y"] + dy_, zl_):
                    _bbad30.append((lid_, dx_, dy_))
    ok("over each landing's bay: a floor at the landing, where the body waits while the car rides the lift", not _bbad30,
       _bbad30[:3])
    # the ride itself: the server holds a rider's hidden body on the floor under the car (server/ncart.lua's hop: where
    # the car will be in leadS, z the floor's + 0.05; in the train elevator the bay's at the landing nearer the car).
    # Every ride from every station to every other, every 2 s: a floor just under the body, room over it.
    _sh30 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "crystal_palace", "shared")
    try:
        from lupa.lua54 import LuaRuntime as _LR30
    except ImportError:
        _LR30 = None
    if _LR30 and os.path.exists(os.path.join(_sh30, "ncart.lua")):
        _lua30 = _LR30(unpack_returned_tuples=True)
        for f_ in ("station.lua", "config.lua", "ncart.lua"):
            _lua30.execute(open(os.path.join(_sh30, f_), encoding="utf-8").read())
        _lead30 = float(_lua30.eval("CrystalPalace.config.ncart.leadS or 1.0"))
        _samp30 = _lua30.eval('''function(a, b, Tb, step, lead, k)
            local NC = CrystalPalace.ncart
            local sch, err = NC.rideSchedule(a, b, k or 1, Tb)
            if not sch then return nil, err end
            local out = {}
            local T = Tb
            while T <= sch.T1 do
                local p = NC.rideAt(sch, T + lead)
                local x, y = p.x, p.y
                if p.kind == "bay" or p.kind == "traverse" or p.kind == "lift" then x, y = NC.lift.bay.x, NC.lift.bay.y end
                out[#out + 1] = { x, y, p.floorZ, p.kind }
                T = T + step
            end
            return out, sch.T1 - Tb
        end''')
        _ids30 = sorted(_lua30.eval("CrystalPalace.ncart.stations").keys(), key=lambda s_: int(str(s_)[2:]))
        _line30 = {str(k_): str(v_.line) for k_, v_ in _lua30.eval("CrystalPalace.ncart.stations").items()}
        _rbad30, _rroom30, _nr30, _ns30, _kinds30, _long30 = [], [], 0, 0, set(), 0.0
        _nB30 = 0
        _pairs30 = [(a_, b_, 1) for a_ in _ids30 for b_ in _ids30 if a_ != b_]
        # r32: the far track's train (2, on track B) too, on its own line
        _pairs30 += [(a_, b_, 2) for a_ in _ids30 for b_ in _ids30 if a_ != b_ and _line30[a_] == _line30[b_]]
        for a_, b_, k_ in _pairs30:
            res_, dur_ = _samp30(a_, b_, 1795300000.0, 2.0, _lead30, k_)
            _nB30 += 1 if k_ == 2 and res_ is not None else 0
            if res_ is None:
                _rbad30.append((a_, b_, dur_))
                continue
            _nr30 += 1
            _long30 = max(_long30, dur_)
            for q_ in res_.values():
                x_, y_, zf_, kd_ = q_[1] - SX, q_[2] - SY, q_[3] - SZ, q_[4]
                _ns30 += 1
                _kinds30.add(kd_)
                if not _rf_top(x_, y_, zf_):
                    _rbad30.append((a_, b_, kd_, round(x_, 1), round(y_, 1), round(zf_, 2)))
                for dz_ in (0.35, 0.9, 1.7):
                    for b2_ in _at30((x_, y_, zf_ + 0.05 + dz_)) if TH30 else []:
                        _rroom30.append((a_, b_, kd_, b2_.name, round(zf_ + dz_, 1)))
        ok("every ride (%d: every station to every other; r32: %d of them on the far track's train, on its own line), every "
           "2 s (%d points, legs %s): the rider's held body on the ride's floor (the longest ride %.0f s)" % (
               _nr30, _nB30, _ns30, ",".join(sorted(_kinds30)), _long30),
           _nr30 == len(_pairs30) and _nB30 == sum(1 for p_ in _pairs30 if p_[2] == 2) and _nB30 > 100 and _ns30 > 10000
           and not _rbad30
           and {"line", "spur", "bay", "lift"} <= _kinds30, _rbad30[:3])
        ok("...with room over it (nothing solid 0.4..1.75 m over the floor, of any project)", not _rroom30,
           sorted(set(_rroom30))[:3])
    else:
        print("  (lupa or shared/ncart.lua not found: the rides are not checked against the floor here)")

# r32 (the owner, 2026-11-30: "the server is spawning multiple cars on the same track we cant have that add another track
# alongside the current to deffreinatiate between the two"): track B beside every loop, 6 m across from A (the platforms'),
# one train on each (shared/ncart.lua); its troughs, its ride floor, its way clear of everything solid of every project
if NCL and all("vertsB" in l_ for l_ in NCL):
    print("== r32: NCART's second track (B) beside every loop, one train on each")

    def _dist32(V_, x_, y_):
        best_ = 1e9
        for i_ in range(len(V_)):
            a_, b_ = V_[i_], V_[(i_ + 1) % len(V_)]
            dx_, dy_ = b_[0] - a_[0], b_[1] - a_[1]
            l2_ = dx_ * dx_ + dy_ * dy_
            t_ = max(0.0, min(1.0, ((x_ - a_[0]) * dx_ + (y_ - a_[1]) * dy_) / l2_)) if l2_ > 0 else 0.0
            best_ = min(best_, math.hypot(x_ - a_[0] - dx_ * t_, y_ - a_[1] - dy_ * t_))
        return best_

    _g32 = []
    _side32 = {s_["line"]: s_["side"] for s_ in NCS_}
    for l_ in NCL:
        VA_, VB_, tB_ = l_["verts"], l_["vertsB"], l_["tB"]
        if len(VB_) != len(VA_) or abs(abs(tB_) - 6.0) > 1e-9 or (tB_ > 0) != (_side32.get(l_["id"]) == "out"):
            _g32.append((l_["id"], "tB", tB_, len(VA_), len(VB_)))
            continue
        for i_, v_ in enumerate(VB_):
            # the mitred offset: B's vertex 6 m from both of A's chords that meet at A's vertex (their lines), on its side
            ds_ = []
            for j_ in (i_ - 1, i_):
                a_, b_ = VA_[j_ % len(VA_)], VA_[(j_ + 1) % len(VA_)]
                L_ = math.hypot(b_[0] - a_[0], b_[1] - a_[1])
                ds_.append(abs((b_[0] - a_[0]) * (v_[1] - a_[1]) - (b_[1] - a_[1]) * (v_[0] - a_[0])) / L_)
            rA_ = math.hypot(VA_[i_][0] - CX, VA_[i_][1] - CY)
            rB_ = math.hypot(v_[0] - CX, v_[1] - CY)
            if max(abs(d_ - 6.0) for d_ in ds_) > 0.01 or _dist32(VA_, v_[0], v_[1]) < 5.99 or ((rB_ < rA_) != (tB_ > 0)):
                _g32.append((l_["id"], i_, [round(d_, 3) for d_ in ds_], round(rA_, 2), round(rB_, 2)))
                break
        if l_["trains"] != 2:
            _g32.append((l_["id"], "trains", l_["trains"]))
    ok("every loop two tracks: B beside A all the way round (each of its vertices 6.00 m from both of A's chords there), inside the ring lines' loops "
       "(their platforms outside), outside the others'; two trains a line (one on each)", not _g32, _g32[:3])
    _trB32 = [o_ for o_ in n_added.values() if o_.get("Name") == "ncart trough B"]
    _trA32 = [o_ for o_ in n_added.values() if o_.get("Name") == "ncart trough"]
    _tb32 = []
    for o_ in _trB32:
        x_, y_, z_ = design(o_["Transform"]["Position"])
        ln_ = min(NCL, key=lambda l_: (abs(z_ - (l_["z"]["deck"] - 1.525)), _dist32(l_["vertsB"], x_, y_)))   # the level first
        if _dist32(ln_["vertsB"], x_, y_) > 0.02 or abs(z_ - (ln_["z"]["deck"] - 1.525)) > 0.005:
            _tb32.append((ln_["id"], round(x_, 1), round(y_, 1), round(z_, 2)))
    ok("track B's troughs: %d (the build's %d; track A's %d), each on B's line at the troughs' level" % (
       len(_trB32), sum(l_["troughsB"] for l_ in NCL), len(_trA32)),
       len(_trB32) == sum(l_["troughsB"] for l_ in NCL) and len(_trA32) == sum(l_["troughs"] for l_ in NCL) and not _tb32,
       _tb32[:3])
    if NF30:
        _lb32 = []
        for l_ in NCL:
            V_, dk_ = l_["vertsB"], l_["z"]["deck"]
            for i_ in range(len(V_)):
                a_, b_ = V_[i_], V_[(i_ + 1) % len(V_)]
                for f_ in (0.002, 0.5, 0.998):
                    x_, y_ = a_[0] + (b_[0] - a_[0]) * f_, a_[1] + (b_[1] - a_[1]) * f_
                    if not _rf_top(x_, y_, dk_):
                        _lb32.append((l_["id"], i_, f_))
        ok("the ride floor under every chord of track B (%d boxes): its top the line's deck, end to end" % NF30.get("loopB", 0),
           NF30.get("loopB") == sum(len(l_["vertsB"]) for l_ in NCL) and not _lb32, _lb32[:3])
    # the trains' way on both tracks: nothing solid of any project (the palace, the casino, the Sky Port, the opera house,
    # NCART's own) where a car goes -- every 2 m, 3 across (the car's sides and middle) x 3 up (0.4, 2.5, 4.4 m over the deck)
    if TH30:
        _way32 = {}
        _ways42 = [("%s %s" % (l_["id"], tk_), NCT42.Track(V_, True), 0.0, None, l_["z"]["deck"])
                   for l_ in NCL for tk_, V_ in (("A", l_["verts"]), ("B", l_["vertsB"]))]
        # r42: and up every spur, from the turnout to the bay
        _ways42 += [(lid_ + " spur", NCT42.Track(sp_["path"], False, u0=-sp_["lead"]), -12.0, sp_["stop"], None)
                    for lid_, sp_ in sorted(_sp.items())]
        _nc42 = 0
        for nm_, T_, u0_, u1_, dk_ in _ways42:
            u1_ = T_.L if u1_ is None else u1_
            us_ = [u0_ + 2.0 * k_ for k_ in range(int((u1_ - u0_) / 2.0) + 1)]
            mid_, fwd_, lft_, up_ = T_.car(us_)
            for i_ in range(len(us_)):
                _nc42 += 1
                for y_ in (-10.3, -7.0, -3.5, 0.0, 3.5, 7.0, 10.3):
                    # (its own section, over the deck: 1.70 m either side under its floor, 2.58 at its sills, 2.51 up to the
                    # roof's edge, 1.42 on the roof; its nose narrower)
                    for h_, w_ in ((0.4, 1.68), (0.9, 2.55), (2.5, 2.5), (3.8, 2.5), (4.3, 1.4)):
                        for t_ in ((-w_, 0.0, w_) if abs(y_) < 10.0 else (-min(w_, 2.0), 0.0, min(w_, 2.0))):
                            q_ = [float(mid_[i_][k_] + fwd_[i_][k_] * y_ + lft_[i_][k_] * t_ + up_[i_][k_] * h_) for k_ in range(3)]
                            if dk_ is not None:
                                q_[2] = dk_ + h_
                            for b2_ in _at30(q_):
                                if not b2_.name.endswith(" edge collision"):     # (the platform's own waist rail, behind the screen)
                                    _way32.setdefault(nm_, []).append((b2_.name, round(us_[i_], 1), y_, t_, h_))
        ok("the cars' way on both tracks of every loop and up every spur clear of everything solid (r42: %d cars, one every 2 m "
           "along the way they run, 105 points round each; every project)" % _nc42, not _way32,
           {k_: (len(v_), v_[0]) for k_, v_ in sorted(_way32.items())})

# ------------------------------------------------------------------------------------------------ r35
# The owner (2026-12-01): "add the cloud nine roof clouds to the skydeck glass dome roof at the top in the circle" -- Cloud
# Nine's balloon clouds hanging from the dome's crown (generator/build35_dome_clouds.py, in the Sky Port's project) --
# and "fix the candy cains having pixelated stripes ... the bowties not looking like bowties on the candy canes and
# presents": four models made again (tests/xmas_models_test.py checks their stripes and bows), so their packages too.
print("== r35: Cloud Nine's clouds in the Sky Deck dome's crown; every package carries its project's own models")
import struct  # noqa: E402
import zipfile  # noqa: E402
DC35 = (R29.get("dome") or {}).get("clouds") or {}
_SIZE35 = {"a": (0.909, 1.07), "b": (0.814, 0.881), "c": (0.379, 0.373), "d": (0.223, 0.222), "e": (0.298, 0.3)}
_DEPTH35 = {"a": 0.398, "b": 0.398, "c": 0.34, "d": 0.229, "e": 0.3}
_cl35 = [o for o in s_added.values() if o.get("Name") == "sky deck dome cloud"] if spd is not None else []
ok("the layout records the dome's clouds (%s of them, %s big, %s triangles) and the Sky Port's project has every one" % (
   DC35.get("count"), DC35.get("big"), DC35.get("triangles")), DC35 and 120 <= DC35["count"] <= 400 and len(_cl35) == DC35["count"]
   and not any(o.get("Name") == "sky deck dome cloud" for t_ in (added, c_added, n_added) for o in t_.values()), (len(_cl35), DC35.get("count")))
_bad35, _lo35, _rr35, _kinds35 = [], [], [], {}
for o in _cl35:
    m_ = re.search(r"q105_clouds_roof\\clouds_roof_ballons_([a-e])\.mesh$", o["Mesh"]["Path"])
    sc_ = _scale29(o)
    if not m_ or not (abs(sc_[0] - sc_[1]) < 1e-9 and abs(sc_[0] - sc_[2]) < 1e-9 and 0.6 <= sc_[0] <= 3.2 + 1e-9):
        _bad35.append(("mesh or scale", o["Mesh"]["Path"][-40:], sc_))
        continue
    k_ = m_.group(1)
    _kinds35[k_] = _kinds35.get(k_, 0) + 1
    x_, y_, z_ = design(o["Transform"]["Position"])
    r_ = math.hypot(x_ - CX, y_ - CY)
    rad_ = 0.5 * math.hypot(*_SIZE35[k_]) * sc_[0]
    _rr35.append((r_ - rad_, r_ + rad_))
    bottom_ = z_ - _DEPTH35[k_] * sc_[0] if k_ != "e" else z_ - 0.15 * sc_[0]
    _lo35.append(bottom_)
    if r_ - rad_ < DC35["r0"] - 1e-6 or r_ + rad_ > DC35["r1"] + 1e-6:
        _bad35.append(("reach", round(r_, 2), round(rad_, 2)))
    if z_ > DC35["ceiling"] + 1e-6 or z_ < DC35["ceiling"] - 0.75:
        _bad35.append(("hung", round(z_, 3)))
ok("every cloud one of Cloud Nine's balloons (a..e: %s) at 0.6..3.2x, its whole width in the crown's ring (r %.2f..%.2f: "
   "clear of the skirt round the shafts at 8.7 and of the glass's ring beam from 17.84), hanging from the ceiling (%.3f, its "
   "pivot 0..0.75 m under it)" % (dict(sorted(_kinds35.items())), DC35.get("r0", 0), DC35.get("r1", 0), DC35.get("ceiling", 0)),
   _cl35 and not _bad35 and DC35["r0"] >= 8.7 + 0.1 and DC35["r1"] < 17.84 and
   abs(DC35["ceiling"] - (4423.0 + 27.85 - 0.012)) < 1e-6, _bad35[:4])
# the crown's ceiling over them: the crown model at the axis, at the springing (the main project's)
_cr35 = [o for o in added.values() if "\\cp_skydome_crown_" in o.get("Mesh", {}).get("Path", "")]
ok("...under the dome's crown (cp_skydome_crown, the station's: its ceiling ring r 8.7..18.45 at +27.85 over the springing)",
   len(_cr35) == 1 and math.hypot(design(_cr35[0]["Transform"]["Position"])[0] - CX, design(_cr35[0]["Transform"]["Position"])[1] - CY) < 1e-3
   and abs(design(_cr35[0]["Transform"]["Position"])[2] - 4423.0) < 1e-3, len(_cr35))
# well over everything under the dome: the tree's star, the giant baubles (their cords go up through the clouds to the
# ceiling and the glass)
_bt35 = [design(o["Transform"]["Position"])[2] - 1.5 * (6.0 + 0.25) for o in (_xa29.values() if _xd29 is not None else [])
         if "cp_xmas_bauble_giant_" in o.get("Mesh", {}).get("Path", "")]
ok("the clouds well over the deck: the lowest cloud's foot %.2f, the giant baubles' tops at most %.2f, the tree's star %.2f "
   "(at least 4 m clear of both)" % (min(_lo35 or [0]), max(_bt35 or [0]), XM29.get("star_z", 0) + 0.9),
   _lo35 and _bt35 and min(_lo35) > max(_bt35) + 4.0 and min(_lo35) > XM29.get("star_z", 0) + 0.9 + 4.0 and
   abs(min(_lo35) - DC35.get("lowest", 0)) < 0.002, (min(_lo35 or [0]), max(_bt35 or [0])))
# in one ring all round: every 10 degrees of the ring has clouds over it at the ring's middle (no gaps but the lights')
_gap35 = []
for a_ in range(0, 360, 10):
    for rm_ in (10.5, 13.3, 16.1):
        px_, py_ = CX + rm_ * math.cos(math.radians(a_)), CY + rm_ * math.sin(math.radians(a_))
        if not any(math.hypot(design(o["Transform"]["Position"])[0] - px_, design(o["Transform"]["Position"])[1] - py_) <
                   0.5 * math.hypot(*_SIZE35[o["Mesh"]["Path"][-6]]) * _scale29(o)[0] for o in _cl35):
            _gap35.append((a_, rm_))
ok("the clouds fill the ring all round (under every point every 10 degrees at r 10.5, 13.3 and 16.1 a cloud)", not _gap35, _gap35[:6])
_li35 = [e_ for e_ in s_elements.values() if e_.get("Name") == "sky deck dome cloud light"] if spd is not None else []
_lz35 = sorted({round(design(e_["Transform"]["Position"])[2], 3) for e_ in _li35})
ok("lit from under in Cloud Nine's colours: %d lights 2 m under the ceiling (%s), as the layout says" % (len(_li35), _lz35),
   len(_li35) == len(DC35.get("lights") or []) == 28 and _lz35 == [round(DC35["ceiling"] - 2.0, 3)], len(_li35))

# every world package carries every custom model its project places (the package's archive lists each file by the
# FNV-1a 64 hash of its path): a project changed without a new export is caught here (r35: the Christmas models)
def _fnv35(s_):
    h_ = 0xcbf29ce484222325
    for b_ in s_.encode("utf-8"):
        h_ = ((h_ ^ b_) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return h_


_pk35, _hs42 = [], {}
_root35 = os.path.join(os.path.dirname(os.path.abspath(world_path)), "..", "resources")
for _res, _tabs in (("crystal_palace_world", (added,)), ("crystal_palace_casino", (c_added,)), ("crystal_palace_skyport", (s_added,)),
                    ("crystal_palace_xmas", (_xa29,) if _xd29 is not None else ()), ("crystal_palace_ncart", (n_added,)),
                    ("crystal_palace_theater", ((thd["Changes"]["Added"],) if thd else ())),
                    ("crystal_palace_lights", ((ld["Changes"]["Added"],) if ld else ()))):
    _d35 = os.path.join(_root35, _res)
    if not os.path.isdir(_d35):
        continue
    _man = json.loads(open(os.path.join(_d35, "ncwe-export.json"), "rb").read().decode("utf-8-sig"))
    _zp = os.path.join(_d35, _man.get("package") or "")
    _arc = b""
    if os.path.isfile(_zp):
        with zipfile.ZipFile(_zp) as z_:
            for n_ in z_.namelist():
                if n_.endswith(".archive"):
                    _arc += z_.read(n_)
    _cus = sorted({o["Mesh"]["Path"] for t_ in _tabs for o in t_.values() if o.get("Mesh", {}).get("Path", "").startswith("ncwe\\custom\\")})
    _miss = [_mkey29(c_) for c_ in _cus if _arc.find(struct.pack("<Q", _fnv35(c_))) < 0]
    _pk35.append((_res, _man.get("version"), len(_cus), _miss))
_hb42 = []
for _t42 in (added, c_added, s_added, n_added, _xa29 if _xd29 is not None else {}, thd["Changes"]["Added"] if thd else {},
             ld["Changes"]["Added"] if ld else {}):
    _hb42 += [(o_["Name"], o_["Mesh"]["Path"]) for o_ in _t42.values() if o_.get("Mesh", {}).get("Path")
              and o_["Mesh"].get("Hash") != _hs42.setdefault(o_["Mesh"]["Path"], _fnv35(o_["Mesh"]["Path"]))]
ok("r42: every piece's mesh by the hash of its own path, in every project (Studio's export goes by the hash)", not _hb42, _hb42[:3])
ok("every package carries its project's own models: %s" % ", ".join("%s %s (%d)" % (r_, v_, n_) for r_, v_, n_, _ in _pk35),
   len(_pk35) >= 6 and not any(m_ for _, _, _, m_ in _pk35), [(r_, m_[:4]) for r_, _, _, m_ in _pk35 if m_])

# ------------------------------------------------------------------------------------------------ r36: the palace's audio
print("== r36: the palace's speakers (corners first, close under the roof) and the dome's audio console")
R36 = L.get("r36") or {}
_ls36 = R36.get("speakers") or []
_sm36 = [o for o in ((ld["Changes"]["Added"].values()) if ld else []) if "\\cp_speaker_" in o.get("Mesh", {}).get("Path", "")]
ok("the speakers: %d cp_speaker meshes in the lights project (%s), one for each of the layout's %d, in %d sectors, %d in "
   "corners" % (len(_sm36), R36.get("speaker_mesh"), len(_ls36), len({s_["sector"] for s_ in _ls36}), R36.get("corners", 0)),
   len(_sm36) == len(_ls36) >= 800 and len({s_["sector"] for s_ in _ls36}) >= 60 and R36.get("corners", 0) >= 100 and
   all(o["Mesh"]["Path"] == R36.get("speaker_mesh") for o in _sm36) and "_000000" not in (R36.get("speaker_mesh") or "_000000"),
   (len(_sm36), len(_ls36)))
# each mesh where the layout says, upright, turned as it says (its +y into the room)
_byxy36 = {}
for o in _sm36:
    x_, y_, z_ = design(o["Transform"]["Position"])
    _byxy36.setdefault((int(x_ // 1.0), int(y_ // 1.0)), []).append(((x_, y_, z_), o))
_bad36 = []
_used36 = set()
for s_ in _ls36:
    # the mesh within 5 mm of the layout's place (the layout keeps 3 decimals)
    o = None
    for dx_ in (-1, 0, 1):
        for dy_ in (-1, 0, 1):
            for (x_, y_, z_), m_ in _byxy36.get((int(s_["x"] // 1.0) + dx_, int(s_["y"] // 1.0) + dy_), []):
                if max(abs(x_ - s_["x"]), abs(y_ - s_["y"]), abs(z_ - s_["z"])) < 0.005 and id(m_) not in _used36:
                    o = m_
    if o is None:
        _bad36.append(("missing", s_["sector"], s_["x"], s_["y"]))
        continue
    _used36.add(id(o))
    q_ = o["Transform"]["Rotation"]
    yw_ = math.degrees(2.0 * math.atan2(q_["Z"], q_["W"]))
    if abs(q_["X"]) > 1e-6 or abs(q_["Y"]) > 1e-6 or abs(((yw_ - s_["yaw"]) + 180.0) % 360.0 - 180.0) > 0.05:
        _bad36.append(("turned", s_["sector"], round(yw_, 2), s_["yaw"]))
ok("each speaker where the layout has it, upright, facing the room as the layout says", not _bad36, _bad36[:4])
# spread: no two closer than the planner's gap (the opera foyer's eight, placed by hand, 13 m and more apart)
_gap36 = (R36.get("planner") or {}).get("min_gap", 12.0)
_near36 = []
_g36 = {}
for i_, s_ in enumerate(_ls36):
    _g36.setdefault((int(s_["x"] // _gap36), int(s_["y"] // _gap36)), []).append(i_)
for i_, s_ in enumerate(_ls36):
    gx_, gy_ = int(s_["x"] // _gap36), int(s_["y"] // _gap36)
    for dx_ in (-1, 0, 1):
        for dy_ in (-1, 0, 1):
            for j_ in _g36.get((gx_ + dx_, gy_ + dy_), []):
                if j_ > i_:
                    t_ = _ls36[j_]
                    if math.sqrt((t_["x"] - s_["x"]) ** 2 + (t_["y"] - s_["y"]) ** 2 + (t_["z"] - s_["z"]) ** 2) < _gap36 - 1e-6:
                        _near36.append((s_["sector"], t_["sector"]))
ok("spread out: no two speakers closer than %.0f m" % _gap36, not _near36, _near36[:4])
# the cabinet's room (its frame: x +-0.17, y 0.02..0.37 out of the wall, z -0.40..+0.13 about the plate's middle) is clear
# of every collision box of the palace's projects (the wall it hangs on stands behind y 0)
_boxes36 = []
for _cols in (collisions, c_collisions, s_collisions, n_collisions, t_collisions):
    for c_ in _cols.values():
        q_ = c_["Transform"]["Rotation"]
        if abs(q_["X"]) > 1e-6 or abs(q_["Y"]) > 1e-6:
            continue
        p_ = design(c_["Transform"]["Position"])
        yw_ = math.degrees(2.0 * math.atan2(q_["Z"], q_["W"]))
        for sh_ in c_.get("Shapes") or []:
            if sh_.get("IsMesh"):
                continue
            he_ = sh_.get("HalfExtents") or sh_["Size"]
            sp_ = sh_.get("Position") or {"X": 0, "Y": 0, "Z": 0}
            a_ = math.radians(yw_)
            cx_ = p_[0] + sp_["X"] * math.cos(a_) - sp_["Y"] * math.sin(a_)
            cy_ = p_[1] + sp_["X"] * math.sin(a_) + sp_["Y"] * math.cos(a_)
            _boxes36.append((c_.get("Name") or "", cx_, cy_, p_[2] + sp_["Z"], yw_, he_["X"], he_["Y"], he_["Z"]))
_bg36 = {}
for b_ in _boxes36:
    r_ = math.hypot(b_[5], b_[6])
    for gx_ in range(int((b_[1] - r_) // 8), int((b_[1] + r_) // 8) + 1):
        for gy_ in range(int((b_[2] - r_) // 8), int((b_[2] + r_) // 8) + 1):
            _bg36.setdefault((gx_, gy_), []).append(b_)


def _cab_hits36(s_):
    """collision boxes reaching into the speaker's cabinet room (sampled: a 5 x 5 x 4 grid of points in it)"""
    a_ = math.radians(s_["yaw"])
    ex_, ey_ = (math.cos(a_), math.sin(a_)), (-math.sin(a_), math.cos(a_))
    out_ = set()
    for b_ in _bg36.get((int(s_["x"] // 8), int(s_["y"] // 8)), []):
        nm_, bx_, by_, bz_, byw_, hx_, hy_, hz_ = b_
        if re.search(r"(floor|ceiling|lid|roof|deck|landing)( filler| patch)? collision$", nm_):
            continue
        bb_ = math.radians(byw_)
        # the wall's own collision (and its neighbour's on the same line) is let be: a wall's box often stands proud of
        # its face (the rooms' walls: 0.3 m thick, from the face out), so a speaker on the face hangs inside it -- where
        # nobody can walk anyway (the planner's rule too: lights24.Planner.blocked)
        if re.search(r"(wall|glass|lintel|transom|side panel)( \w+)? collision$", nm_):
            ax_ = (math.cos(bb_), math.sin(bb_)) if hx_ >= hy_ else (-math.sin(bb_), math.cos(bb_))
            if abs(ax_[0] * ex_[0] + ax_[1] * ex_[1]) > math.cos(math.radians(8.0)) and \
                    abs((bx_ - s_["x"]) * ey_[0] + (by_ - s_["y"]) * ey_[1]) < min(hx_, hy_) + 0.06:
                continue
        for u_ in (-0.15, -0.075, 0.0, 0.075, 0.15):
            for v_ in (0.05, 0.13, 0.21, 0.29, 0.35):
                for w_ in (-0.38, -0.2, -0.02, 0.11):
                    px_ = s_["x"] + ex_[0] * u_ + ey_[0] * v_
                    py_ = s_["y"] + ex_[1] * u_ + ey_[1] * v_
                    pz_ = s_["z"] + w_
                    dx_, dy_ = px_ - bx_, py_ - by_
                    lu_ = dx_ * math.cos(bb_) + dy_ * math.sin(bb_)
                    lv_ = -dx_ * math.sin(bb_) + dy_ * math.cos(bb_)
                    if abs(lu_) < hx_ - 0.005 and abs(lv_) < hy_ - 0.005 and abs(pz_ - bz_) < hz_ - 0.005:
                        out_.add(nm_)
    return out_


_hit36 = [(s_["sector"], sorted(h_)[:2]) for s_ in _ls36 for h_ in [_cab_hits36(s_)] if h_]
ok("each speaker's cabinet clear of every collision box of the palace's projects but its own wall's (nothing hangs in it, "
   "it hangs in nothing)", not _hit36, (len(_hit36), _hit36[:5]))
# close under the roof: 2.45..3.75 m over its floor (the plate's middle), in the room's sector
_hgt36 = [(s_["sector"], round(s_["z"] - s_["floor_z"], 2)) for s_ in _ls36 if "floor_z" not in s_ or
          not (2.45 - 1e-6 <= s_["z"] - s_["floor_z"] <= 3.75 + 1e-6)]
_sec36 = [(s_["sector"], first_sector(s_["x"] + -math.sin(math.radians(s_["yaw"])) * 0.6,
                                       s_["y"] + math.cos(math.radians(s_["yaw"])) * 0.6, s_.get("floor_z", s_["z"] - 3.0) + 1.0))
          for s_ in _ls36 if s_["sector"] != "OH"]
_sec36 = [(a_, b_) for a_, b_ in _sec36 if a_ != b_]
ok("close under the roof (the plate 2.45..3.75 m over the floor) and in the room the layout says (%d speakers' rooms "
   "looked at)" % len(_ls36), not _hgt36 and not _sec36, (_hgt36[:4], _sec36[:4]))
ok("none in a private room, a shuttle, a gangway, a lift or a mansion",
   not [s_ for s_ in _ls36 if re.match(r"^(SH|SHB|SHC|T3|T3B|T3C|C0|C6|WL|LX|UX|NCR|PH\d+|SR\d+)$", s_["sector"])])
_bys36 = {}
for s_ in _ls36:
    _bys36[s_["sector"]] = _bys36.get(s_["sector"], 0) + 1
_want36 = ("L1", "L2", "L3", "L4", "L8", "L9", "L10", "W2", "W2C", "U1", "U2", "HE", "HW", "PP", "T1", "T2", "OH", "CN", "RC", "MB")
ok("the public halls all have speakers: %s" % ", ".join("%s %d" % (k_, _bys36.get(k_, 0)) for k_ in _want36),
   all(_bys36.get(k_, 0) >= 2 for k_ in _want36) and all(_bys36.get("NCS%d" % n_, 0) >= 3 for n_ in range(1, 25)),
   [k_ for k_ in _want36 if _bys36.get(k_, 0) < 2] + ["NCS%d" % n_ for n_ in range(1, 25) if _bys36.get("NCS%d" % n_, 0) < 3])
# ------------------------------------------------------------------------------------------------ r37: the DJ booth
# The owner (2026-12-02): "give the admin dome music booth a realistic looking proffesional dj booth design with 3 working
# native ui tv ..." -- r36's audio console gave its place to a club stage (generator/build37_dj.py, models/m_dj.py)
print("== r37: the Head Admin Dome's DJ booth (where r36's audio console stood)")
DJ37 = (L.get("r37") or {}).get("dj") or {}
_ROOT37 = os.path.join(os.path.dirname(os.path.abspath(layout_path)), "..")
try:
    _ids37 = json.load(open(os.path.join(_ROOT37, "generator", "models", "ids.json"))).get("meshes") or {}
except (OSError, ValueError):
    _ids37 = {}
_fold37 = {f_["Id"]: f_["Name"] for f_ in ch["Outliner"]["Folders"].values()}
_ent37 = ch["Outliner"]["Entries"]
if (L.get("r373") or {}).get("studio"):
    # r37.3: the booth left the dome for the Sky Studio (its checks: r37.3's)
    ok("r36's audio console is gone (its model and its collision)",
       not [o for o in added.values() if "\\cp_audio_console_" in (o.get("Mesh") or {}).get("Path", "")] and
       not [c_ for c_ in collisions.values() if c_.get("Name") == "dome audio console collision"])
else:
    _djm37 = {k_: [o for o in added.values() if (o.get("Mesh") or {}).get("Path") == v_] for k_, v_ in (DJ37.get("meshes") or {}).items()}
    _djp37 = {k_: [design(o["Transform"]["Position"]) for o in v_] for k_, v_ in _djm37.items()}
    _x37, _y37, _z37, _deck37 = DJ37.get("x", 0.0), DJ37.get("y", 0.0), DJ37.get("z", 0.0), DJ37.get("deck", 0.0)
    _want37 = {"cp_dj_riser": [(_x37, _y37, _z37)], "cp_dj_booth": [(_x37, _y37 - 0.05, _deck37)],
               "cp_dj_truss": [(_x37, _y37, _deck37)], "cp_dj_pa": [(p_[0], p_[1], _z37) for p_ in DJ37.get("pa") or []]}
    _djbad37 = []
    for k_, want_ in _want37.items():
        got_ = sorted(_djp37.get(k_) or [])
        if len(got_) != len(want_) or any(max(abs(a_ - b_) for a_, b_ in zip(g_, w_)) > 2e-3 for g_, w_ in zip(got_, sorted(want_))):
            _djbad37.append((k_, got_, want_))
        path_ = (DJ37.get("meshes") or {}).get(k_) or ""
        if not _ids37.get(k_) or path_ != "ncwe\\custom\\%s\\%s.mesh" % (_ids37[k_], _ids37[k_]):
            _djbad37.append((k_, path_, _ids37.get(k_)))
    ok("the booth's models in the main project at the layout's places: the riser, the DJ's counter, the truss with the screens' "
       "bezels, two PA stacks -- NCWE's imports (models/ids.json: %s)" % ", ".join(sorted((DJ37.get("meshes") or {}).values())),
       DJ37 and not _djbad37 and sum(len(v_) for v_ in _djm37.values()) == 5, _djbad37[:3])
    _djfold37 = {_fold37.get((_ent37.get(k_) or {}).get("Folder"), "") for k_, o in added.items()
                 if (o.get("Name") or "").startswith("dj booth ")}
    ok("all of it in one folder, \"CP T2 Head Admin Dome - DJ booth (r37)\", in the Head Admin Dome (sector %s)" %
       first_sector(_x37, _y37 - 1.0, _z37 + 1.0),
       _djfold37 == {"CP T2 Head Admin Dome - DJ booth (r37)"} and first_sector(_x37, _y37 - 1.0, _z37 + 1.0) in ("T2", "T2M"), _djfold37)
    _djc37 = collections.Counter(c_.get("Name") for c_ in collisions.values() if (c_.get("Name") or "").startswith("dj booth "))
    ok("its collision: the riser (walked on), its four steps, the counter, the two PA stacks, the truss's two towers (%s)" % dict(_djc37),
       _djc37 == {"dj booth riser collision": 1, "dj booth step collision": 4, "dj booth counter collision": 1,
                  "dj booth PA stack collision": 2, "dj booth truss tower collision": 2}, dict(_djc37))
    _djl37 = collections.Counter(e_.get("Name") for e_ in elements.values() if (e_.get("Name") or "").startswith("dj booth "))
    _djb37 = sum(1 for o in added.values() if o.get("Name") == "dj booth light beam")
    ok("its lights: four moving heads (magenta, cyan, violet, amber)%s, two key lights on the DJ, the stage's "
       "glow (%s; %d beams)" % (" (r37.2: no beam cone mesh -- it showed as a gold rod)" if R372 else " each with its beam",
                                dict(_djl37), _djb37),
       all(_djl37.get("dj booth moving head (%s)" % c_) == 1 for c_ in ("magenta", "cyan", "violet", "amber")) and
       _djl37.get("dj booth key light") == 2 and _djl37.get("dj booth stage glow") == 1 and _djb37 == (0 if R372 else 4),
       dict(_djl37))
    _op37 = DJ37.get("operator") or [0, 0, 0, 0]
    _opb37 = [c_["Name"] for du_ in (-0.25, 0.0, 0.25) for dv_ in (-0.25, 0.0, 0.25) for dz_ in (0.2, 1.0, 1.8)
              for c_ in hits((_op37[0] + du_, _op37[1] + dv_, _op37[2] + dz_))]
    ok("the DJ's spot (the point audio_console: E there opens the staff's panel) behind the counter on the deck, facing the room, "
       "clear to stand in, the deck under it", (L.get("points") or {}).get("audio_console") == _op37 and _op37[3] == 0.0 and
       abs(_op37[0] - _x37) < 1e-6 and 0.9 < _y37 - _op37[1] < 1.6 and abs(_op37[2] - (_deck37 + 0.05)) < 1e-6 and not _opb37 and
       hits((_op37[0], _op37[1], _deck37 - 0.05), lambda n_: n_ == "dj booth riser collision"), (_opb37[:3], _op37))
    ok("r36's audio console is gone (its model and its collision)",
       not [o for o in added.values() if "\\cp_audio_console_" in (o.get("Mesh") or {}).get("Path", "")] and
       not [c_ for c_ in collisions.values() if c_.get("Name") == "dome audio console collision"])
    _scr37 = DJ37.get("screens") or []
    ok("three screens on the truss facing the room: the middle one 2.56 x 1.44 m (1280 x 720), the sides 1.60 x 0.90 m "
       "(1024 x 576), 16:9, over the DJ's head, inside the truss's span",
       [s_["name"] for s_ in _scr37] == ["left", "middle", "right"] and all(abs(s_["w"] / s_["h"] - 16.0 / 9.0) < 0.01 and
       s_["face"][1] == 1.0 and abs(s_["face"][0]) < 1e-9 and s_["z"] - s_["h"] / 2.0 > _deck37 + 2.0 and
       abs(s_["x"] - _x37) + s_["w"] / 2.0 < 3.45 and s_["y"] < _op37[1] for s_ in _scr37) and
       [tuple(s_["px"]) for s_ in _scr37] == [(1024, 576), (1280, 720), (1024, 576)] and _scr37[1]["w"] == 2.56, _scr37)
    _heads37 = DJ37.get("heads") or []
    ok("its four moving heads hang under the truss's span and light the floor in front of the stage",
       len(_heads37) == 4 and all(h_["lens"][2] > _deck37 + 3.0 and h_["target"][2] == _z37 and h_["target"][1] > _y37 + 3.0
                                  for h_ in _heads37), _heads37[:1])
    _palms37 = [design(o["Transform"]["Position"]) for o in added.values() if o.get("Name") == "palm" and
                "fan_palm" in (o.get("Mesh") or {}).get("Path", "") and math.hypot(design(o["Transform"]["Position"])[0] - _x37,
                                                                                design(o["Transform"]["Position"])[1] - _y37) < 15.0
                and abs(design(o["Transform"]["Position"])[2] - (_z37 + 1.1)) < 1.5]
    ok("the dome's palm kept clear: each PA stack 4 m or more from its trunk (%d palm)" % len(_palms37),
       len(_palms37) == DJ37.get("palms_checked") >= 1 and all(math.hypot(q_[0] - p_[0], q_[1] - p_[1]) > 3.95
                                                              for q_ in _palms37 for p_ in DJ37.get("pa") or []), _palms37)
    _stl37 = ""
    try:
        _stl37 = open(os.path.join(_ROOT37, "resources", "crystal_palace", "shared", "station.lua")).read()
    except OSError:
        pass


    def _n37(v):
        t_ = ("%.3f" % v).rstrip("0").rstrip(".")
        return "0" if t_ == "-0" else t_


    ok("the station's shared file gives the games the booth (its stage and the screens, in the world): client/djbooth.lua",
       ("stage = { x = %s, y = %s, z = %s, deck = %s, w = 7.5, d = 3.3, yaw = 0 }" % (_n37(_x37 + SX), _n37(_y37 + SY), _n37(_z37 + SZ),
                                                                                      _n37(_deck37 + SZ))) in _stl37 and
       all(('{ name = "%s", x = %s, y = %s, z = %s, fx = 0, fy = 1, w = %s, h = %s, pw = %d, ph = %d }' % (
           s_["name"], _n37(round(s_["x"] + SX, 4)), _n37(round(s_["y"] + SY, 4)), _n37(round(s_["z"] + SZ, 4)), _n37(s_["w"]),
           _n37(s_["h"]), s_["px"][0], s_["px"][1])) in _stl37 for s_ in _scr37), _stl37[:0] or len(_stl37))

# ------------------------------------------------------------------------------------------------ r36: the Medbay's rooms
# The owner (2026-12-01): "MEDBAY NEEDS MORE ROOMS FOR STORAGE AND ACTUAL HOSPITAL ROOMS FROM A HOSPITAL"
print("== r36: the Medbay's rooms -- eight patient rooms, three store rooms, the operating theatre")
_MB36 = (RL.get("medbay36") or {})
_rooms36 = _MB36.get("rooms") or []
_DRM36 = {dd["id"]: dd for dd in DR_ALL if dd.get("kind") == "medbay"}
ok("twelve rooms off the corridor (r %.1f..%.1f): rooms 1..8 along the outer wall, the supplies and the pharmacy store, "
   "the equipment store and the operating theatre by the glass; each a door of the palace's, D719..D730" % tuple(_MB36.get("corridor") or (0, 0)),
   [r_["name"] for r_ in _rooms36] == ["room %d" % k_ for k_ in range(1, 9)] + ["supplies", "pharmacy store", "equipment store",
                                                                                 "operating theatre"]
   and [r_.get("door_id") for r_ in _rooms36] == ["D%03d" % k_ for k_ in range(719, 731)] and sorted(_DRM36) == ["D%03d" % k_ for k_ in range(719, 731)],
   [(r_["name"], r_.get("door_id")) for r_ in _rooms36])
_bad_md = [(i_, dd["name"], dd["fitting"], dd["guard"], dd["sectors"]) for i_, dd in _DRM36.items()
           if dd["guard"] or dd["sectors"] != ["MB", "MB"] or dd["fitting"] != ("embedded" if dd["name"] == "medbay operating theatre" else "narrow")
           or not dd["name"].startswith("medbay ")]
ok("their doors: unguarded (the Medbay is everyone's), the Medbay on both sides, the palace's narrow sliding door (the "
   "theatre's the framed double door, wide enough for a bed), named for their rooms", not _bad_md and len(_DRM36) == 12, _bad_md[:3])


def _room_of36(x, y, shrink=0.25):
    th_ = math.degrees(math.atan2(y - CY, x - CX))
    r_ = math.hypot(x - CX, y - CY)
    for rm_ in _rooms36:
        e_ = math.degrees(shrink / r_)
        if rm_["a0"] + e_ <= th_ <= rm_["a1"] - e_ and rm_["r0"] + shrink <= r_ <= rm_["r1"] - shrink:
            return rm_["name"]
    return None


def _cobj36(nm):
    return [o for o in list(c_added.values()) + list(c_elements.values()) if o.get("Name") == nm]


# every patient room: one of each, inside it
_want_pr = ("medbay patient bed", "medbay patient monitor", "medbay patient medkit", "medbay patient iv pump",
            "medbay patient iv stand", "medbay patient cart", "medbay patient curtain", "medbay patient chair",
            "medbay patient wardrobe", "medbay patient tv", "medbay bed light")
_bad_pr = []
for nm_ in _want_pr:
    objs_ = _cobj36(nm_)
    where_ = sorted(_room_of36(*design(o["Transform"]["Position"])[:2], shrink=0.0) or "?" for o in objs_)
    if where_ != sorted("room %d" % k_ for k_ in range(1, 9)):
        _bad_pr.append((nm_, where_))
_beds36 = _cobj36("medbay patient bed")
ok("each patient room: a hospital bed head to the outer wall (its hospital look), the vitals monitor and a medkit over it, "
   "an IV pump and an IV stand, a bedside cart, a privacy curtain, a visitor's chair, a wardrobe, a TV facing the bed, "
   "its lights", not _bad_pr and len(_beds36) == 8 and all(o["Mesh"]["Appearance"] == "hospital" for o in _beds36),
   _bad_pr[:3])
# solid: the beds, the chairs, the wardrobes; the walls and the ceilings (the casino's project)
_soft36 = []
for o in _beds36 + _cobj36("medbay patient wardrobe") + _cobj36("medbay surgery chair"):
    x_, y_, z_ = design(o["Transform"]["Position"])
    if not hits_c((x_, y_, z_ + 0.4)):
        _soft36.append(o["Name"])
ok("solid: every patient bed, wardrobe, the surgical chair", not _soft36, _soft36[:3])
# the walls: each room closed but for its door -- its front wall's line and party walls have collision their whole length
_open36 = []
for rm_ in _rooms36:
    rf_ = rm_["r0"] if rm_["side"] == "out" else rm_["r1"]
    da_, db_ = rm_["door"]
    n_ = 40
    for k_ in range(1, n_):
        a_ = rm_["a0"] + (rm_["a1"] - rm_["a0"]) * k_ / n_
        if da_ - 0.02 <= a_ <= db_ + 0.02:
            continue
        for dz_ in (0.5, 2.0, 4.5):
            if not hits_all(P(a_, rf_) + (FL + dz_,)):
                _open36.append((rm_["name"], "front", round(a_, 3), dz_))
                break
    for a_ in (rm_["a0"], rm_["a1"]):
        for k_ in range(1, 20):
            rr_ = rm_["r0"] + (rm_["r1"] - rm_["r0"]) * k_ / 20.0
            # across the wall's line (r20's wall onto the Core keeps its box on the Core's side of its line)
            if not any(hits_all(P(a_ + math.degrees(off_ / rr_), rr_) + (FL + 1.0,)) for off_ in (-0.12, 0.0, 0.12)):
                _open36.append((rm_["name"], "side", round(a_, 3), round(rr_, 2)))
                break
ok("each room closed but for its door: its front wall and side walls solid their whole length (the walls both-faced, "
   "their collision on their line)", not _open36, _open36[:4])
# the doorways: the way through clear, floor both sides; the first steps in clear
_dw36 = []
for rm_ in _rooms36:
    dd = _DRM36.get(rm_.get("door_id")) or {}
    if not dd:
        continue
    ux_, uy_ = math.cos(math.radians(dd["yaw"])), math.sin(math.radians(dd["yaw"]))
    for sg_ in (-1.0, 1.0):
        for dist_ in (0.0, 0.6, 1.2):
            for k_ in (-0.4, 0.0, 0.4):
                px_ = dd["cx"] + dd["nx"] * dist_ * sg_ + ux_ * k_
                py_ = dd["cy"] + dd["ny"] * dist_ * sg_ + uy_ * k_
                for dz_ in (0.5, 1.4, 2.1):
                    b_ = [c_["Name"] for c_ in hits_all((px_, py_, dd["z"] + dz_)) if not c_["Name"].endswith(
                        ("floor collision", "ceiling collision"))]
                    if b_:
                        _dw36.append((rm_["name"], sg_, dist_, k_, dz_, b_[:1]))
        if not hits((dd["cx"] + dd["nx"] * 0.6 * sg_, dd["cy"] + dd["ny"] * 0.6 * sg_, dd["z"] - 0.05), lambda n_: "floor collision" in n_):
            _dw36.append((rm_["name"], sg_, "no floor"))
ok("every room's doorway clear (0.5, 1.4, 2.1 m up, across it, and 1.2 m either side of it), floor either side", not _dw36,
   _dw36[:4])
# ceilings: each room's at its height, solid (the theatre's higher, for its booms)
_badc36 = []
for rm_ in _rooms36:
    a_ = (rm_["a0"] + rm_["a1"]) / 2.0
    pt_ = P(a_, (rm_["r0"] + rm_["r1"]) / 2.0) + (FL + rm_["ceiling"] + 0.1,)
    if not hits_c(pt_, lambda n_: n_ == "medbay room ceiling collision") or hits_c(pt_[:2] + (FL + rm_["ceiling"] - 0.2,), lambda n_: n_ == "medbay room ceiling collision"):
        _badc36.append(rm_["name"])
ok("each room's ceiling (3.4 m; the operating theatre's 4.5 m), solid", not _badc36 and
   sorted({r_["ceiling"] for r_ in _rooms36}) == [3.4, 4.5], _badc36)
# the store rooms full, the theatre fitted
_si36 = _MB36.get("store_items") or {}
_ns36 = {k_: len(_cobj36("medbay %s shelf" % k_)) for k_ in ("supplies", "pharmacy", "equipment")}
ok("the store rooms: shelves (supplies %d, pharmacy %d, equipment %d) filled board by board (%s items), cabinets, "
   "medicine fridges, wheelchairs, IV stands, the spare bed, machines" % (_ns36["supplies"], _ns36["pharmacy"], _ns36["equipment"],
                                                                          sum(_si36.values())),
   _ns36 == {"supplies": 10, "pharmacy": 5, "equipment": 8} and all(v_ >= 50 for v_ in _si36.values()) and
   len(_cobj36("medbay supplies wheelchair")) == 2 and len(_cobj36("medbay equipment wheelchair")) == 3 and
   len(_cobj36("medbay pharmacy fridge")) == 2 and len(_cobj36("medbay supplies fridge")) == 1 and
   len(_cobj36("medbay equipment spare bed")) == 1, (_ns36, _si36))
_bad_st36 = [o["Name"] for o in list(c_added.values()) if (o.get("Name") or "").startswith(("medbay supplies", "medbay pharmacy",
             "medbay equipment", "medbay surgery")) and _room_of36(*design(o["Transform"]["Position"])[:2], shrink=0.0) is None]
ok("everything of the store rooms and the theatre inside its room", not _bad_st36, _bad_st36[:4])
ok("the operating theatre: the surgical chair under four ceiling booms and lamps, the anaesthesia machine, two "
   "instrument trolleys with their trays, the scrub sink, the wall display, its sign",
   len(_cobj36("medbay surgery chair")) == 1 and len(_cobj36("medbay surgery boom")) + len(_cobj36("medbay surgery lamp arm"))
   + len(_cobj36("medbay surgery column")) + len(_cobj36("medbay surgery lamp")) == 4
   and len(_cobj36("medbay surgery anaesthesia")) == 1 and len(_cobj36("medbay surgery trolley")) == 2
   and len(_cobj36("medbay surgery scrub sink")) == 1 and len(_cobj36("medbay surgery display")) == 1)
# no furniture of the rooms overlaps another (walls and ceilings aside); nothing in the corridor
_mf36 = [c_ for c_ in c_collisions.values() if c_["Name"].startswith("medbay ") and not c_["Name"].startswith("medbay room")]
_mo36 = []
for i_, a_ in enumerate(_mf36):
    oa_ = _obb2(a_)
    for b_ in _mf36[i_ + 1:]:
        ob_ = _obb2(b_)
        if abs(oa_[0] - ob_[0]) < 8 and abs(oa_[1] - ob_[1]) < 8 and _overlap2(oa_, ob_):
            _mo36.append((a_["Name"], b_["Name"]))
ok("no two pieces of the rooms' furniture overlap", not _mo36, _mo36[:4])
_cor36 = []
for k_ in range(0, 121):
    a_ = 129.3 + (140.7 - 129.3) * k_ / 120.0
    for rr_ in (422.2, 424.5, 427.8):
        for dz_ in (0.5, 1.5):
            b_ = [c_["Name"] for c_ in hits_all(P(a_, rr_) + (FL + dz_,)) if not c_["Name"].endswith(("floor collision", "lid collision"))]
            if b_:
                _cor36.append((round(a_, 2), rr_, dz_, b_[:1]))
ok("the corridor (r 422.2..427.8) clear from the Food Hall's door to the Core's", not _cor36, _cor36[:4])
# the room's floor lines cut back (no line inside a room); the speakers keep to the corridor
_lin36 = []
for o in (ld or {}).get("Changes", {}).get("Added", {}).values():
    if o.get("Name") != "accent floor line":
        continue
    x_, y_, z_ = design(o["Transform"]["Position"])
    if not (FL - 1.0 < z_ < FL + 3.0):
        continue                         # (the crew quarters' corridor lines over it on ring U)
    q_ = o["Transform"]["Rotation"]
    a_ = 2.0 * math.atan2(q_.get("Z", 0.0), q_.get("W", 1.0))
    ln_ = o["Transform"]["Scale"]["X"] * 0.728
    for f_ in (-0.45, 0.0, 0.45):
        px_, py_ = x_ + math.cos(a_) * ln_ * f_ - math.sin(a_) * 0.1, y_ + math.sin(a_) * ln_ * f_ + math.cos(a_) * 0.1
        if _room_of36(px_, py_, shrink=0.02):
            _lin36.append((round(x_, 2), round(y_, 2)))
            break
ok("no floor line inside a room (r24's lines cut back where they now ran into the rooms: %s)" % ((_MB36.get("strips") or {}).get("net_gone")),
   not _lin36 and (_MB36.get("strips") or {}).get("strips", 0) > 0, _lin36[:3])
_spk_in36 = [s_ for s_ in (R36.get("speakers") or []) if s_["sector"] == "MB" and _room_of36(s_["x"] + -math.sin(math.radians(s_["yaw"])) * 0.5,
             s_["y"] + math.cos(math.radians(s_["yaw"])) * 0.5, shrink=0.0)]
ok("the Medbay's speakers on the corridor's walls, none inside a room (%d in the Medbay)" % sum(
   1 for s_ in (R36.get("speakers") or []) if s_["sector"] == "MB"), not _spk_in36, _spk_in36[:2])

# ------------------------------------------------------------------------------------------------ r36: the Palace Core
# The owner (2026-12-01): "THE PALACE CORE - ENGINEERING SECTION NEEDS TOO LOOK LIKE A WORKING CORE OF A SHIP WITH PIPES
# MOVING PARTS STEAM ASWEL AS LADDERS AND UPPER PARTS AND VENTS TO CRAWL THROUGH ASWEL AS DATA PANELS AND , A LINEAR
# WALKWAY THROUGH IT ASWEL AS LINEAR VENT SYSTEM AND PIPING"
print("== r36: the Palace Core's engineering -- catwalks, ladders, its lift, the crawl duct, pipes, fans, data panels")
_CO36 = RL.get("core36") or {}
_Z1, _Z2 = FL + (_CO36.get("levels") or {}).get("L1", 0), FL + (_CO36.get("levels") or {}).get("L2", 0)
_B1, _B2 = (_CO36.get("bands") or {}).get("L1", [0, 0]), (_CO36.get("bands") or {}).get("L2", [0, 0])
_SOLID36 = lambda n_: not n_.endswith(("floor collision", "deck collision", "landing collision", "ceiling collision", "lid collision"))


def _blk36(pt):
    return [c_["Name"] for c_ in hits_all(pt) if _SOLID36(c_["Name"])]


def _deck36(pt):
    """A deck's (or the floor's) top within 6 cm under pt."""
    return [c_["Name"] for c_ in hits_all((pt[0], pt[1], pt[2] - 0.06)) if c_["Name"].endswith(
        ("deck collision", "landing collision", "floor collision"))]


ok("two catwalk levels the hall's length (6 m and 12 m up), a ring round the reactor, railings, hung on rods",
   _Z1 - FL == 6.0 and _Z2 - FL == 12.0 and (_CO36.get("counts") or {}).get("deck plates", 0) >= 140 and
   (_CO36.get("counts") or {}).get("railings", 0) >= 280 and (_CO36.get("counts") or {}).get("hanger rods", 0) >= 80
   and (_CO36.get("ring") or {}).get("sides") == 24, _CO36.get("counts"))
# walk level 1 and level 2 end to end (their middles), the ring all round, the duct crouching
_w136 = []
_a0c, _a1c = _CO36.get("from", 141.1), _CO36.get("landing", 170.0)
for k_ in range(0, 301):
    a_ = _a0c + 0.2 + (_a1c - _a0c - 0.4) * k_ / 300.0
    for lvl_, zl_, band_ in (("L1", _Z1, _B1), ("L2", _Z2, _B2)):
        if lvl_ == "L2" and (_CO36.get("duct") or {}).get("a", [0, 0])[0] - 0.05 <= a_ <= (_CO36.get("duct") or {}).get("a", [0, 0])[1] + 0.05:
            continue
        pt_ = P(a_, (band_[0] + band_[1]) / 2.0)
        if not _deck36(pt_ + (zl_,)):
            _w136.append((lvl_, round(a_, 2), "no deck"))
        for dz_ in (0.5, 1.5):
            b_ = _blk36(pt_ + (zl_ + dz_,))
            if b_:
                _w136.append((lvl_, round(a_, 2), dz_, b_[:1]))
ok("level 1 and level 2 walkable end to end (deck under foot, nothing in the way at 0.5 and 1.5 m)", not _w136, _w136[:4])
_rc36 = (_CO36.get("ring") or {})
_cc36 = _rc36.get("centre") or [0, 0]
_wr36 = []
for k_ in range(96):
    ph_ = math.radians(360.0 * k_ / 96.0)
    pt_ = (_cc36[0] + math.cos(ph_) * 8.0, _cc36[1] + math.sin(ph_) * 8.0)
    if not _deck36(pt_ + (_Z1,)):
        _wr36.append((k_, "no deck"))
    for dz_ in (0.5, 1.5):
        b_ = _blk36(pt_ + (_Z1 + dz_,))
        if b_:
            _wr36.append((k_, dz_, b_[:1]))
    # its inner railing: solid at 1 m (nobody falls towards the reactor)
    pi_ = (_cc36[0] + math.cos(ph_) * 7.1, _cc36[1] + math.sin(ph_) * 7.1)
    if not any(c_["Name"] == "core reactor ring railing collision" for c_ in hits_all(pi_ + (_Z1 + 0.8,))):
        _wr36.append((k_, "no inner railing"))
ok("the ring round the reactor walkable all round (8 m from its axis), its inner railing unbroken; level 1 joins it",
   not _wr36 and not _blk36(P(156.0, 432.4) + (_Z1 + 1.0,)) and _deck36(P(156.0, 432.4) + (_Z1,)), _wr36[:4])
# the railings: level 1's inner edge closed but at the ladders and the ring; level 1's outer edge, level 2's edges closed
_gaps36 = [l_["th"] for l_ in (_CO36.get("ladders") or [])] + [156.0]
_rl36 = []
for k_ in range(0, 291):
    a_ = _a0c + 0.1 + (_a1c - _a0c - 0.2) * k_ / 290.0
    for lvl_, zl_, r_, gap_ok in (("L1 in", _Z1, _B1[0], True), ("L1 out", _Z1, _B1[1], False), ("L2 in", _Z2, _B2[0], False),
                                  ("L2 out", _Z2, _B2[1], True)):
        if lvl_.startswith("L2") and (_CO36.get("duct") or {}).get("a", [0, 0])[0] - 0.02 <= a_ <= (_CO36.get("duct") or {}).get("a", [0, 0])[1] + 0.02:
            continue
        if gap_ok and any(abs(a_ - g_) * math.pi / 180.0 * r_ < 1.6 for g_ in _gaps36):
            continue
        if not any(c_["Name"].endswith("railing collision") for c_ in hits_all(P(a_, r_) + (zl_ + 0.8,))):
            _rl36.append((lvl_, round(a_, 2)))
ok("railings along every catwalk edge (openings only at the ladders' heads and where the ring joins level 1)", not _rl36, _rl36[:4])
# the ladders: the game's climbable ones (class Ladder), at their places, nothing in the way of climbing
_lad36 = [e_ for e_ in c_elements.values() if e_.get("Name", "").startswith("core ladder ")]
_bl36 = []
for l_ in (_CO36.get("ladders") or []):
    e_ = next((e_ for e_ in _lad36 if math.hypot(design(e_["Transform"]["Position"])[0] - P(l_["th"], l_["r"])[0],
                                                    design(e_["Transform"]["Position"])[1] - P(l_["th"], l_["r"])[1]) < 0.1), None)
    if not e_ or not e_["Properties"]["Resource"].endswith("\\ladder_6m.ent"):
        _bl36.append((l_["th"], "missing"))
        continue
    # the climbing side: 0.5 m off the ladder's face, from its foot to its top, clear
    sg_ = -1.0 if l_["r"] < 433.0 and l_["z0"] < FL + 1.0 else 1.0
    for dz_ in (0.4, 1.5, 3.0, 4.5, 5.6):
        pt_ = P(l_["th"], l_["r"] + sg_ * 0.55) + (l_["z0"] + dz_,)
        b_ = [n_ for n_ in _blk36(pt_) if "railing" not in n_]
        if b_:
            _bl36.append((l_["th"], dz_, b_[:1]))
            break
ok("ladders: %d of the game's climbable ladders (floor to level 1, level 1 to level 2), their climbing side clear" % len(_lad36),
   len(_lad36) == 5 and not _bl36, _bl36[:3])
# the lift: the casino project's, three stops (the floor, level 1, level 2), a landing before its doors at each
_cl36 = (_CO36.get("lifts") or [{}])[0]
_ce36 = [e_ for e_ in (cd or {}).get("Changes", {}).get("Elevators", {}).values() if e_.get("Name") == "Palace Core lift"]
_bad_l36 = []
if len(_ce36) == 1:
    e_ = _ce36[0]
    ex_, ey_, ez_ = design(e_["Position"])
    zs_ = [ez_ + f_["Height"] for f_ in e_["Floors"]]
    if [round(z_ - FL, 2) for z_ in zs_] != [0.0, 6.0, 12.0] or e_.get("Shaft") is not False:
        _bad_l36.append(("stops", [round(z_ - FL, 2) for z_ in zs_]))
    dx_, dy_ = _cl36.get("door", [0, 0])
    fx_, fy_ = _cl36.get("face", [0, 0])
    for z_ in zs_:
        pt_ = (dx_ + fx_ * 1.0, dy_ + fy_ * 1.0)
        if not _deck36(pt_ + (z_,)):
            _bad_l36.append((round(z_ - FL, 1), "no landing"))
        for dz_ in (0.5, 1.5, 2.2):
            b_ = _blk36(pt_ + (z_ + dz_,))
            if b_:
                _bad_l36.append((round(z_ - FL, 1), dz_, b_[:1]))
                break
else:
    _bad_l36.append(("lifts", len(_ce36)))
ok("the Palace Core lift (the game's common elevator in a shaft): the floor, level 1 and level 2; a landing before its doors at "
   "each, the way out clear", not _bad_l36, _bad_l36[:3])
# the crawl duct: crouch through it (clear at 0.4 and 1.2 m, its roof under 1.7 m), the vent chamber stood up in
_du36 = _CO36.get("duct") or {}
_bd36 = []
_dr36 = _du36.get("r", 431.8)
_da0, _da1 = (_du36.get("a") or [0, 0])
for k_ in range(0, 121):
    a_ = _da0 + 0.05 + (_da1 - _da0 - 0.1) * k_ / 120.0
    pt_ = P(a_, _dr36)
    if not _deck36(pt_ + (_Z2,)):
        _bd36.append((round(a_, 2), "no floor"))
    for dz_ in (0.4, 1.2):
        b_ = _blk36(pt_ + (_Z2 + dz_,))
        if b_:
            _bd36.append((round(a_, 2), dz_, b_[:1]))
    in_j = abs(a_ - 156.0) * math.pi / 180.0 * _dr36 < 1.3
    roof_ = [c_["Name"] for c_ in hits_all(pt_ + (_Z2 + 1.62,))]
    if not in_j and not roof_:
        _bd36.append((round(a_, 2), "no roof at 1.62 m"))
    if in_j and _blk36(pt_ + (_Z2 + 2.2,)):
        _bd36.append((round(a_, 2), "the chamber low"))
    # its walls: closed either side (nobody falls out of it)
    for sg_ in (-1.0, 1.0):
        if not in_j and not hits_all(P(a_, _dr36 + sg_ * 0.84) + (_Z2 + 0.8,)):
            _bd36.append((round(a_, 2), "open side", sg_))
ok("the maintenance duct on level 2 over the reactor (%d lengths): crouch through it end to end (1.56 m clear), its sides and "
   "roof closed (its roof's underside 1.56 m over its floor), the vent chamber at its middle to stand in" % _du36.get("pieces", 0), not _bd36 and _du36.get("pieces", 0) >= 12,
   _bd36[:4])
# piping, steam, the overhead ducts, the fans, the data panels
_cn36 = lambda n_: sum(1 for o_ in c_added.values() if o_.get("Name") == n_)
_ce36n = lambda n_: sum(1 for o_ in c_elements.values() if o_.get("Name") == n_)
_fans36 = [e_ for e_ in c_elements.values() if e_.get("Name", "") in ("core ceiling fan", "core end wall fan", "core vent chamber exhaust fan")]
ok("piping: a pipe run along the outer wall (%d lengths), 4 risers to the roof (12 lengths), 4 valve manifolds venting steam; "
   "steam at the run's joints and the vent chamber (%d)" % (_cn36("core pipe run"), _ce36n("core valve manifold steam") +
                                                           _ce36n("core pipe steam") + _ce36n("core vent chamber steam")),
   _cn36("core pipe run") >= 30 and _cn36("core pipe riser") == 12 and _cn36("core valve manifold") == 4 and
   _ce36n("core valve manifold steam") == 4 and _ce36n("core pipe steam") == 4 and _ce36n("core vent chamber steam") == 1)
ok("the linear vent system: two overhead ducts the hall's length (%d lengths); moving parts: %d fans turning (6 ceiling fans, "
   "2 on the end walls, the vent chamber's exhaust fan); %d data panels" % (_cn36("core overhead duct"), len(_fans36),
                                                                           _cn36("core data panel")),
   _cn36("core overhead duct") >= 60 and len(_fans36) == 9 and _cn36("core data panel") == 12 and
   all(e_["Properties"]["Resource"].endswith(("ceiling_fan_2.ent", "factory_fan_2.ent")) for e_ in _fans36))
# r20's walk through the hall still clear in every project; the signs moved up
_wk36 = []
for k_ in range(0, 117):
    th_ = 141.4 + 0.25 * k_
    if th_ > 170.4:
        break
    pt_ = P(th_, 415.0 if 150.0 <= th_ <= 162.0 else 424.5)
    for dz_ in (0.5, 1.5):
        b_ = _blk36(pt_ + (FL + dz_,))
        if b_:
            _wk36.append((round(th_, 2), dz_, b_[:1]))
ok("the walk through the hall (r20's) clear in every project", not _wk36, _wk36[:3])
_sg36 = {}
for o_ in added.values():
    for pre_ in ("engineering sign ", "palace core sign "):
        if (o_.get("Name") or "").startswith(pre_):
            _sg36.setdefault(pre_.strip(), set()).add(round(design(o_["Transform"]["Position"])[2] - FL, 2))
ok("the ENGINEERING sign over level 1 (9.6 m), THE PALACE CORE's over the duct (16.5 m)",
   _sg36.get("engineering sign") == {9.6} and _sg36.get("palace core sign") == {16.5}, _sg36)

print("== r36: no occluder round the NCART stations -- every project's meshes near a platform or an entrance")
# build36_ncart_occl.py (last before the shift): the places (design frame) in the layout; a mesh whose node is within
# a place's radius and dz of it occludes nothing ("None"), in every project, whatever step added it
_OC36 = (R29.get("ncart") or {}).get("occluders36") or {}
_PTS36 = _OC36.get("near") or []
_DZ36 = float(_OC36.get("dz", 15.0))
_nst36 = len((R29.get("ncart") or {}).get("stations") or [])
_nen36 = len((R29.get("ncart") or {}).get("entrances") or {})
ok("the layout records the places round the stations (%d: three on each of %d platforms, %d entrances)" % (
    len(_PTS36), _nst36, _nen36), _nst36 > 0 and len(_PTS36) >= 3 * _nst36 + 3 * _nen36 and len(_PTS36) == _OC36.get("points"))


def _near_oc36(x, y, z):
    for px_, py_, pz_, r_ in _PTS36:
        if abs(z - pz_) < _DZ36 and (x - px_) ** 2 + (y - py_) ** 2 < r_ * r_:
            return True
    return False


_bad36, _cnt36, _sta36 = [], {}, {}
for _nm, _tab in (("world", added), ("casino", c_added), ("lights", (ld["Changes"]["Added"] if ld else {})),
                  ("ncart", n_added), ("skyport", s_added), ("theater", t_added),
                  ("xmas", (_xa29 if _xd29 is not None else {}))):
    _n = 0
    for o_ in _tab.values():
        if not o_.get("Mesh"):
            continue
        x_, y_, z_ = design(o_["Transform"]["Position"])
        if not _near_oc36(x_, y_, z_):
            continue
        _n += 1
        if (o_.get("Occluder") or {}).get("Type") != "None":
            _bad36.append((_nm, o_.get("Name"), o_["Mesh"]["Path"].split("\\")[-1]))
    _cnt36[_nm] = _n
# every station's platform middle and entrance door is somewhere near (the places cover each)
for s_ in (R29.get("ncart") or {}).get("stations") or []:
    pl_ = s_["platform"]
    tm_ = (pl_["t0"] + pl_["t1"]) / 2.0
    for sv_ in (pl_["s0"], 0.0, pl_["s1"]):
        x_ = s_["o"][0] + s_["u"][0] * sv_ + s_["n"][0] * tm_
        y_ = s_["o"][1] + s_["u"][1] * sv_ + s_["n"][1] * tm_
        _sta36[(s_["id"], sv_)] = _near_oc36(x_, y_, pl_["z"] + 1.0)
for k_, e_ in ((R29.get("ncart") or {}).get("entrances") or {}).items():
    for key_ in ("door_pos", "foot"):
        if e_.get(key_):
            _sta36[(k_, key_)] = _near_oc36(e_[key_][0], e_[key_][1], e_[key_][2] + 1.0)
ok("every platform (both ends and the middle) and every entrance (door, lift foot) is inside a place (%d spots)" % len(_sta36),
   bool(_sta36) and all(_sta36.values()), [k_ for k_, v_ in _sta36.items() if not v_][:4])
ok("no mesh near a station occludes, in any project (%s)" % ", ".join("%s %d" % kv_ for kv_ in _cnt36.items()),
   not _bad36 and sum(_cnt36.values()) > 10000 and _cnt36.get("world", 0) > 1000 and _cnt36.get("casino", 0) > 100, _bad36[:4])

# ------------------------------------------------------------------------------------------------ r37: every opening framed
# The owner (2026-12-02): "fix all the edges around the whole crystal palace map some entrances and elevators for example
# the frame around it isnt properly structured often looking slopy or outright unpolished and rushed ... do a palace wide
# sweep for this issue and resolve everywhere" (generator/build37_frames.py, models/m_trim.py)
print("== r37: every opening framed -- the lifts' landings and portals, the landings' glass posts, the sliding doors, "
      "the storefronts")
F37w = (L.get("r37") or {}).get("frames") or {}
try:
    _sp37 = {m_["key"]: m_ for m_ in json.load(open(os.path.join(_ROOT37, "generator", "models", "trim_spec.json")))["models"]}
except (OSError, ValueError, KeyError):
    _sp37 = {}


def _p37(key):
    i_ = _ids37.get(key)
    return "ncwe\\custom\\%s\\%s.mesh" % (i_, i_) if i_ else None


_PRJ37 = {"main": added, "ncart": ncd["Changes"]["Added"] if ncd else {}, "theater": t_added, "casino": c_added}
_ELV37 = {"main": ch["Elevators"], "ncart": ncd["Changes"]["Elevators"] if ncd else {},
          "theater": thd["Changes"]["Elevators"] if thd else {}, "casino": cd["Changes"]["Elevators"] if cd else {}}
_DOOR37 = {"megabuilding": (2.897, 2.50), "common": (1.904, 2.51)}      # the landing doors as the game's entities measure
_lbad37, _lcount37 = [], collections.Counter()
for r_ in F37w.get("lifts") or []:
    o_ = _PRJ37.get(r_["project"], {}).get(r_["id"])
    m_ = _sp37.get(r_["model"]) or {}
    w_, h_ = _DOOR37.get(r_["type"], (0.0, 0.0))
    _lcount37[r_["project"]] += 1
    if o_ is None or o_.get("Name") != r_["lift"] + " landing frame (r37)" or (o_.get("Mesh") or {}).get("Path") != _p37(r_["model"]) \
            or max(abs(a_ - b_) for a_, b_ in zip(design(o_["Transform"]["Position"]), (r_["x"], r_["y"], r_["z"]))) > 2e-3 \
            or abs(m_.get("door_half", -9) - w_ / 2.0) > 0.002 or abs(m_.get("a", -9) - (w_ / 2.0 + 0.08)) > 0.002 \
            or abs(m_.get("top", -9) - (h_ + 0.08)) > 0.002:
        _lbad37.append((r_["project"], r_["lift"], r_["z"], o_ and o_.get("Name")))
_stops37 = {k_: sum(len(e_.get("Floors") or []) for e_ in v_.values()) for k_, v_ in _ELV37.items()}
ok("every landing of every lift in every project has its frame -- one model hugging its door (the door's own opening, "
   "8 cm larger round it: reveal, chamfered architrave with its light groove, threshold; the common lift's call panel in "
   "its widened jamb): %s" % ", ".join("%s %d of %d" % (k_, _lcount37[k_], _stops37[k_]) for k_ in _PRJ37),
   not _lbad37 and all(_lcount37[k_] == _stops37[k_] for k_ in _PRJ37) and sum(_stops37.values()) >= 90, _lbad37[:3])
_left37 = [(k_, o_.get("Name")) for k_, t_ in _PRJ37.items() for o_ in t_.values()
           if re.search(r" landing door (jamb|head|architrave|light line)$", o_.get("Name") or "")]
_posts37 = []
for r_ in F37w.get("lifts") or []:
    for o_ in _PRJ37.get(r_["project"], {}).values():
        if (o_.get("Name") or "").endswith(" door post"):
            q_ = design(o_["Transform"]["Position"])
            if math.hypot(q_[0] - r_["x"], q_[1] - r_["y"]) < 3.0 and r_["z"] - 0.3 <= q_[2] <= r_["z"] + 3.8:
                _posts37.append((r_["lift"], r_["z"]))
ok("none of the stacked pieces they replace is left: r20's jambs, heads, architraves and light lines, build7's glowing "
   "door posts (%s gone)" % ", ".join("%s %d" % kv_ for kv_ in sorted((F37w.get("deleted") or {}).items())),
   not _left37 and not _posts37, (_left37[:3], _posts37[:3]))
_por37 = F37w.get("portals") or []
_pbad37 = []
for r_ in _por37:
    o_ = added.get(r_["id"])
    m_ = _sp37.get(r_["model"]) or {}
    if o_ is None or o_.get("Name") != r_["lift"] + " portal (r37)" or (o_.get("Mesh") or {}).get("Path") != _p37(r_["model"]) or \
            m_.get("cols") != r_["cols"] or not (m_.get("lint0", 0) > 2.5 and m_.get("H", 0) > m_.get("lint0", 9)):
        _pbad37.append((r_["lift"], r_["z"]))
_pc37 = collections.Counter(r_["lift"] for r_ in _por37)
ok("the Grand, North and West Lifts' portals: one model a landing (%s) -- chamfered columns on r22's places with a light "
   "line, a lintel with a recessed sign band (the letters in front), a cove light; r22's pillar columns, wall-module "
   "lintels and light lines gone (their collision kept)" % dict(_pc37),
   _pc37 == {"Grand Lift": 8, "North Lift": 6, "West Lift": 6} and not _pbad37 and
   not [o_ for o_ in added.values() if re.search(r" portal (column|lintel|light line)$", o_.get("Name") or "")] and
   sum(1 for c_ in collisions.values() if (c_.get("Name") or "").endswith("portal column collision")) >= 35, (_pbad37[:3], dict(_pc37)))
_mul37 = [o_ for t_ in _PRJ37.values() for o_ in t_.values() if (o_.get("Name") or "").endswith(" landing glass mullion (r37)")]
_mulbad37 = [o_["Name"] for o_ in _mul37 if (o_.get("Mesh") or {}).get("Path") != _p37(F37w.get("mullion_model")) or
             o_["Transform"]["Scale"]["X"] < 0.5 or o_["Transform"]["Scale"]["Z"] < 1.0]
ok("the landings' glass posts (r16's pillar squashed into a slab, a glowing trim stuck on it): %d mullions made for it, "
   "their light line in their face; no post or trim left" % len(_mul37),
   len(_mul37) == F37w.get("mullions") >= 100 and not _mulbad37 and
   not [o_ for t_ in _PRJ37.values() for o_ in t_.values() if re.search(r" landing glass (post|trim)$", o_.get("Name") or "")],
   _mulbad37[:3])
# the sliding doors: one portal block each (the wall made thick round it, pockets for its leaves, a head), in the lights project
l_all37 = ld["Changes"]["Added"] if ld else {}
l_col37 = ld["Changes"]["Collisions"] if ld else {}
_drs37 = F37w.get("doors") or []
_slide37 = [dd for dd in DR_ALL if dd.get("fitting") in ("embedded", "narrow") and not dd.get("glass")]
_glass37 = [dd["id"] for dd in DR_ALL if dd.get("fitting") in ("embedded", "narrow") and dd.get("glass")]   # the saunas' glass fronts
_dbad37 = []
_KIND37 = {"embedded": (-1.711, 1.591, 2.595, 0.30), "narrow": (-1.498, -0.005, 2.615, 0.15)}
for r_ in _drs37:
    o_ = l_all37.get(r_["portal"])
    m_ = _sp37.get(r_["model"]) or {}
    k_ = _KIND37.get(r_["fitting"])
    if o_ is None or o_.get("Name") != "door %s portal (r37)" % r_["id"] or (o_.get("Mesh") or {}).get("Path") != _p37(r_["model"]) \
            or max(abs(a_ - b_) for a_, b_ in zip(design(o_["Transform"]["Position"]), (r_["x"], r_["y"], r_["z"]))) > 2e-3 \
            or not k_ or (m_.get("x0"), m_.get("x1"), m_.get("top"), m_.get("depth")) != k_ \
            or not (m_["x_lo"] <= k_[0] - 0.05 + 1e-6 and m_["x_hi"] >= k_[1] + 0.05 - 1e-6 and m_["z_top"] >= k_[2] + 0.10 - 1e-6):
        _dbad37.append((r_["id"], o_ and o_.get("Name"), r_["model"]))
_dids37 = collections.Counter(r_["id"] for r_ in _drs37)
ok("every sliding door (%d: %d embedded, %d narrow) has its portal: the wall made thick round it (0.60 / 0.30 m), its "
   "pockets, its head, light grooves both faces, at the door's own place (the saunas' %d glass doors stand in their glass "
   "fronts: none)" % (
       len(_drs37), sum(1 for r_ in _drs37 if r_["fitting"] == "embedded"), sum(1 for r_ in _drs37 if r_["fitting"] == "narrow"),
       len(_glass37)),
   len(_drs37) == len(_slide37) >= 600 and set(_dids37) == {dd["id"] for dd in _slide37} and max(_dids37.values()) == 1 and
   not _dbad37, (_dbad37[:3], len(_drs37), len(_slide37)))
_pk37 = {r_["id"]: (r_["left"], r_["right"]) for r_ in _drs37}
_full37 = sum(1 for l_, r__ in _pk37.values() if l_ >= 1.45 and r__ >= 1.45)
_jamb37 = sum(1 for l_, r__ in _pk37.values() for w_ in (l_, r__) if w_ <= 0.06 + 1e-6)
# two doors on one wall line: their blocks never overlap (each stops at the middle between their openings)
_ov37 = []
_byz37 = {}
for r_ in _drs37:
    _byz37.setdefault(int(r_["z"] // 4), []).append(r_)
for r_ in _drs37:
    k_ = _KIND37[r_["fitting"]]
    a_ = math.radians(r_["yaw"])
    u_, v_ = (math.cos(a_), math.sin(a_)), (-math.sin(a_), math.cos(a_))
    lo_, hi_ = k_[0] - r_["left"], k_[1] + r_["right"]
    for zk_ in (int(r_["z"] // 4) - 1, int(r_["z"] // 4), int(r_["z"] // 4) + 1):
        for o_ in _byz37.get(zk_, []):
            if o_["id"] <= r_["id"] or abs(o_["z"] - r_["z"]) > 1.0 or abs(math.sin(math.radians(o_["yaw"] - r_["yaw"]))) > 0.05:
                continue
            du_ = (o_["x"] - r_["x"]) * u_[0] + (o_["y"] - r_["y"]) * u_[1]
            dv_ = abs((o_["x"] - r_["x"]) * v_[0] + (o_["y"] - r_["y"]) * v_[1])
            if dv_ > 0.4 or abs(du_) > 12.0:
                continue
            ko_ = _KIND37[o_["fitting"]]
            if math.cos(math.radians(o_["yaw"] - r_["yaw"])) > 0:
                blo_, bhi_ = du_ + ko_[0] - o_["left"], du_ + ko_[1] + o_["right"]
            else:
                blo_, bhi_ = du_ - (ko_[1] + o_["right"]), du_ - (ko_[0] - o_["left"])
            if min(hi_, bhi_) - max(lo_, blo_) > 2e-3:
                _ov37.append((r_["id"], o_["id"], round(min(hi_, bhi_) - max(lo_, blo_), 3)))
ok("their pockets: full (1.50 m) where nothing stands, cut short by a wall across them, furniture or the next door's portal "
   "(a cut pocket is 0.30 m at least, else a 5 cm jamb; two doors on one wall line meet halfway, never overlapping): %d doors "
   "with both pockets full, %d jamb sides -- %s" % (
       _full37, _jamb37, ", ".join("%s %d" % kv_ for kv_ in sorted(collections.Counter(
           re.sub(r" \(.*$", "", k_) for k_ in (F37w.get("pockets_cut") or {})).items()))),
   all(0.05 - 1e-6 <= w_ <= 1.50 + 1e-6 for lr_ in _pk37.values() for w_ in lr_) and not _ov37 and _full37 >= 50,
   (_ov37[:3], _pk37 and min(w_ for lr_ in _pk37.values() for w_ in lr_)))
_pcol37 = collections.Counter(re.match(r"^door (\S+) portal collision \(r37\)$", c_.get("Name") or "").group(1)
                              for c_ in l_col37.values() if re.match(r"^door \S+ portal collision \(r37\)$", c_.get("Name") or ""))
ok("collision on the pockets (%d boxes for %d doors), nothing else of r37's solid in the lights project" % (
   sum(_pcol37.values()), len(_pcol37)),
   len(_pcol37) >= 600 and set(_pcol37) <= set(_pk37) and all(1 <= n_ <= 2 for n_ in _pcol37.values()) and
   not [c_ for c_ in l_col37.values() if not re.match(r"^door \S+ portal collision \(r37\)$", c_.get("Name") or "")],
   dict(list(_pcol37.items())[:3]))
_st37 = F37w.get("stores") or []
_sbad37 = []
for r_ in _st37:
    o_ = l_all37.get(r_["frame"])
    m_ = _sp37.get(r_["model"]) or {}
    if o_ is None or o_.get("Name") != "door %s storefront frame (r37)" % r_["id"] or (o_.get("Mesh") or {}).get("Path") != _p37(r_["model"]) \
            or abs(m_.get("W", -9) - r_["W"]) > 0.002 or abs(m_.get("H", -9) - r_["H"]) > 0.002 or \
            m_.get("door_half") != (1.51 if r_["glass"] else 1.71):
        _sbad37.append((r_["id"], o_ and o_.get("Name")))
_stores37 = [dd for dd in DR_ALL if dd.get("fitting") == "storefront"]
ok("every storefront (%d, %d glass): a deep surround with its lining behind the leaves' track, a transom rail at the door's "
   "head over the stacked glass's frames, mullions beside the door, kick rails" % (len(_st37), sum(1 for r_ in _st37 if r_["glass"])),
   len(_st37) == len(_stores37) >= 30 and not _sbad37, _sbad37[:3])
_lf37 = [o_ for o_ in l_all37.values() if (o_.get("Name") or "").endswith("(r37)")]
_lfold37 = {f_["Id"]: f_["Name"] for f_ in (ld["Changes"]["Outliner"]["Folders"].values() if ld else [])}
_lent37 = ld["Changes"]["Outliner"]["Entries"] if ld else {}
ok("the doors' portals and the storefronts' frames in the lights project (the main one is near NCWE's 64 MiB), each in its "
   "folder", len(_lf37) == len(_drs37) + len(_st37) and all(
       _lfold37.get((_lent37.get(k_) or {}).get("Folder")) == ("CP Door portals (r37)" if " portal (r37)" in o_["Name"]
                                                              else "CP Storefront frames (r37)")
       for k_, o_ in l_all37.items() if (o_.get("Name") or "").endswith("(r37)")), len(_lf37))
_gone37 = [o_.get("Name") for o_ in added.values() if re.match(r"^(PH\d+|SR\d+|NCH\d+) .*pylon", o_.get("Name") or "")]
ok("the loose pylons beside the penthouses' and the NCART halls' doors are gone (%d), the portal stands there" % (
   F37w.get("removed") or 0), (F37w.get("removed") or 0) >= 40 and not _gone37, _gone37[:3])
# the lifts' shafts: every wall piece of every lift's shaft (round its landing doors, up the shaft, the call panels'
# niches) is the plain panel -- none of the station's wall module (its ledge and brackets squashed into strips) is left
_sk37 = F37w.get("shaft_model")
_shbad37, _shn37 = [], collections.Counter()
for _pn37, _tb37 in _PRJ37.items():
    _ln37 = [e_.get("Name") for e_ in _ELV37[_pn37].values() if e_.get("Name")]
    _pre37 = tuple(n_ + " shaft " for n_ in _ln37) + tuple(n_ + " call panel niche" for n_ in _ln37)
    for o_ in _tb37.values():
        if not (o_.get("Name") or "").startswith(_pre37):
            continue
        p_ = (o_.get("Mesh") or {}).get("Path") or ""
        if p_.endswith("int_mlt_jp_arasaka_a_wall_a_l600.mesh"):
            _shbad37.append((_pn37, o_["Name"]))
        elif p_ == _p37(_sk37):
            _shn37[_pn37] += 1
ok("every lift's shaft: its wall pieces the plain panel (%s; the station's wall module's ledge and brackets squashed into "
   "strips round the landing doors are gone), each where the module was" % ", ".join("%s %d" % kv_ for kv_ in sorted(_shn37.items())),
   _sk37 and not _shbad37 and dict(_shn37) == (F37w.get("shafts") or {}) and sum(_shn37.values()) >= 6000 and
   (_sp37.get(_sk37) or {}).get("face") == 0.2, _shbad37[:3])
_mods37 = F37w.get("models") or []
_allp37 = {(o_.get("Mesh") or {}).get("Path") for t_ in list(_PRJ37.values()) + [l_all37] for o_ in t_.values()
           if "\\cp_trim_" in ((o_.get("Mesh") or {}).get("Path") or "")}
ok("%d frame models (%s), each NCWE's import (models/ids.json), each used, none other" % (
   len(_mods37), ", ".join("%s %d" % kv_ for kv_ in sorted(collections.Counter(_sp37.get(k_, {}).get("kind") for k_ in _mods37).items()))),
   _mods37 and sorted(_mods37) == sorted(_sp37) and all(_p37(k_) for k_ in _mods37) and _allp37 == {_p37(k_) for k_ in _mods37},
   sorted(_allp37 - {_p37(k_) for k_ in _mods37})[:3])

print("== r37.2: the lifts' walkways, the closed staircases, the dome, the desk monitors")
if R372:
    _P372 = [("world", d), ("casino", cd), ("ncart", ncd), ("skyport", spd), ("theater", thd), ("xmas", _xd29), ("lights", ld)]
    # -- every lift stop's walk (the owner: "there are some collisions in the walkway of the elevators"): straight out of
    # every landing door, its width, 5 m out, from the floor to 2 m: nothing but the building (railings, glass, walls,
    # shafts, doors, portals, frames, columns, steps, platform edges and screens)
    _ST372 = ("railing", "glass", "wall", "shaft", "barrier", "portal", "frame", "door", "column", "floor", "step", "kerb",
              "mullion", "pillar", "lift", "platform screen", "edge", "landing", "bulkhead", "gate")
    _G372 = collections.defaultdict(list)
    for _pn, _dd in _P372:
        if not _dd:
            continue
        for c_ in _dd["Changes"]["Collisions"].values():
            if not c_.get("Shapes") or any(k_ in (c_.get("Name") or "").lower() for k_ in _ST372):
                continue
            bx_ = box_parts(c_)
            _G372[(int(bx_[0] // 10), int(bx_[1] // 10))].append((_pn, c_.get("Name"), bx_))
    _wbad372, _wn372 = [], 0
    for r_ in F37w.get("lifts") or []:
        _wn372 += 1
        n_ = r_["front"]
        t_ = (-n_[1], n_[0])
        hw_ = _DOOR37.get(r_["type"], (1.904, 0))[0] / 2.0 - 0.05
        for gx_ in (-1, 0, 1):
            for gy_ in (-1, 0, 1):
                for pn_, nm_, (cx_, cy_, cz_, hx_, hy_, hz_, a_) in _G372.get((int(r_["x"] // 10) + gx_, int(r_["y"] // 10) + gy_), []):
                    if cz_ + hz_ <= r_["z"] + 0.15 or cz_ - hz_ >= r_["z"] + 2.0:
                        continue
                    c0_, s0_ = math.cos(a_), math.sin(a_)
                    pts_ = [(cx_ + px_ * c0_ - py_ * s0_, cy_ + px_ * s0_ + py_ * c0_) for px_, py_ in
                            ((-hx_, -hy_), (hx_, -hy_), (hx_, hy_), (-hx_, hy_))]
                    cor_ = [(r_["x"] + u_ * t_[0] + v_ * n_[0], r_["y"] + u_ * t_[1] + v_ * n_[1]) for u_ in (-hw_, hw_) for v_ in (0.05, 5.0)]
                    sep_ = False
                    for ax_ in ((t_[0], t_[1]), (n_[0], n_[1]), (c0_, s0_), (-s0_, c0_)):
                        pb_ = [q_[0] * ax_[0] + q_[1] * ax_[1] for q_ in pts_]
                        pc_ = [q_[0] * ax_[0] + q_[1] * ax_[1] for q_ in cor_]
                        if max(pb_) <= min(pc_) or max(pc_) <= min(pb_):
                            sep_ = True
                            break
                    if not sep_:
                        _wbad372.append((r_["project"], r_["lift"], r_["z"], pn_, nm_))
    ok("every lift's walkway clear (%d landings): straight out of each landing door, its width, 5 m out, from the floor to 2 m "
       "-- nothing but the building (r37.2: the Palace Core's valve manifold stood in the NCART Palace Core lift's door, the "
       "arrivals hall's refreshment bar and its stools 3.8..6 m out of the NCART Arrivals Hall lift's)" % _wn372,
       _wn372 >= 90 and not _wbad372, _wbad372[:4])
    _BAR372 = R372.get("l1_bar") or {}
    _mv372 = _BAR372.get("moved") or {}
    ok("the L1 refreshment bar 2 m along the arrivals hall (%s), its two bins and the lights project's counter lines with it "
       "(%s)" % (_BAR372.get("shift"), _mv372),
       abs(math.hypot(*(_BAR372.get("shift") or [0, 0])) - 2.0) < 1e-3 and _mv372.get("bar", 0) > 280 and
       _mv372.get("trash can") == 2 and _mv372.get("trash can collision") == 2 and _mv372.get("accent counter line") == 8 and
       _mv372.get("accent counter glow") == 1, _mv372)
    _man372 = sorted(round(math.degrees(math.atan2(design(o_["Transform"]["Position"])[1] - CY,
                                                   design(o_["Transform"]["Position"])[0] - CX)), 1)
                     for o_ in (c_added or {}).values() if o_.get("Name") == "core valve manifold")
    ok("the Palace Core's four valve manifolds, the second at 157.8 deg (r36: 156.8, in the NCART lift's door): %s" % _man372,
       _man372 == [152.5, 155.2, 157.8, 159.5], _man372)
    # -- the staircases (the owner: "fix all the staircases ... the frame of them you can see right through it")
    _STR372 = R372.get("stairs") or {}
    _ids372 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator", "models", "ids.json")))["meshes"]
    _pth372 = lambda k_: "ncwe\\custom\\%s\\%s.mesh" % (_ids372.get(k_), _ids372.get(k_)) if _ids372.get(k_) else None
    _fbad372 = []
    _frames372 = {o_.get("Name"): o_ for o_ in added.values() if (o_.get("Name") or "").endswith(" stair frame (r37.2)")}
    for r_ in _STR372.get("straight") or []:
        o_ = _frames372.get("%s stair frame (r37.2)" % r_["id"])
        if o_ is None or (o_.get("Mesh") or {}).get("Path") != _pth372(r_["model"]) or \
                max(abs(a_ - b_) for a_, b_ in zip(design(o_["Transform"]["Position"]), (r_["x"], r_["y"], r_["z"]))) > 2e-3 or \
                abs(((yaw_of(o_) - r_["yaw"]) + 180.0) % 360.0 - 180.0) > 0.01:
            _fbad372.append((r_["id"], o_ is not None and (o_.get("Mesh") or {}).get("Path")))
        elif r_["id"].startswith("PH") and (abs(r_["wall"][0] - 2.50) > 0.01 or abs(r_["wall"][1] + 0.0701) > 0.002):
            _fbad372.append((r_["id"], "wall", r_["wall"]))
    _sp372 = _STR372.get("spiral") or {}
    _spo372 = _frames372.get("server room stair frame (r37.2)")
    ok("every staircase closed: the 35 mansions' and 8 residences' each one frame (models/m_stairs.py: a closed stringer with "
       "glass and a handrail down each open side, a riser under every nosing, a soffit, the mansions' steps carried on to "
       "the party wall -- its line measured: 2.50 m off the stair's middle, every one), the server room's spiral one (solid "
       "steps, helical stringers, glass and handrails, its landing, the platform's fascia) -- NCWE's imports (%s)" %
       ", ".join("%s %s" % (k_, _ids372.get(k_)) for k_ in ("cp_stair_ph", "cp_stair_sr", "cp_stair_spiral")),
       len(_STR372.get("straight") or []) == 43 and not _fbad372 and _spo372 is not None and
       (_spo372.get("Mesh") or {}).get("Path") == _pth372("cp_stair_spiral") and
       max(abs(a_ - b_) for a_, b_ in zip(design(_spo372["Transform"]["Position"]), (CX, CY, ADMIN_Z_))) < 2e-3 and
       len(_frames372) == 44, (_fbad372[:3], len(_frames372)))
    _gone372 = {nm_: cnt(nm_) for nm_ in ("server room stair tread", "server room stair underside", "server room stair railing",
                                          "server room landing", "server room landing underside")}
    _gone372["stair balustrade"] = sum(1 for o_ in added.values() if (o_.get("Name") or "").endswith(" stair balustrade"))
    _kept372 = collections.Counter()
    for c_ in collisions.values():
        nm_ = c_.get("Name") or ""
        for k_ in (" stair collision", " stair balustrade collision", "server room stair tread collision",
                   "server room stair railing collision", "server room landing collision"):
            if nm_.endswith(k_):
                _kept372[k_.strip()] += 1
    ok("the open pieces gone (%s), every tread's and railing's collision kept (%s)" % (_gone372, dict(_kept372)),
       not any(_gone372.values()) and _kept372["stair collision"] == 43 * 24 and
       _kept372["stair balustrade collision"] == 35 * 8 + 8 * 16 and _kept372["server room stair tread collision"] == 40 and
       _kept372["server room stair railing collision"] == 80 and _kept372["server room landing collision"] == 1,
       (_gone372, dict(_kept372)))
    # -- the Head Admin Dome
    _ceil372 = 4423.0 + 27.85 - 0.012
    _bb372 = []
    for o_ in (_xd29["Changes"]["Added"].values() if _xd29 else []):
        if "cp_xmas_bauble_giant_" in ((o_.get("Mesh") or {}).get("Path") or ""):
            q_ = design(o_["Transform"]["Position"])
            r_ = math.hypot(q_[0] - CX, q_[1] - CY)
            if r_ < 18.3 and q_[2] > _ceil372 + 1e-3:
                _bb372.append((round(r_, 2), round(q_[2], 3)))
    _nb372 = sum(1 for o_ in (_xd29["Changes"]["Added"].values() if _xd29 else [])
                 if "cp_xmas_bauble_giant_" in ((o_.get("Mesh") or {}).get("Path") or ""))
    ok("no gold rod in the Head Admin Dome: the giant baubles under the crown hang from its ceiling (%.3f; their cords stood "
       "1.8 m out of the dome's floor), no beam cone under the DJ booth's moving heads (%d of %d baubles under the crown "
       "too high, %d beams)" % (_ceil372, len(_bb372), _nb372, cnt("dj booth light beam")),
       _nb372 >= 15 and not _bb372 and cnt("dj booth light beam") == 0, _bb372[:3])
    _sofa372 = [box_parts(c_) for c_ in collisions.values() if (c_.get("Name") or "").startswith("dome view lounge sofa collision")]
    _plant372 = [box_parts(c_) for c_ in collisions.values() if (c_.get("Name") or "") == "planter collision (r16)" and
                 abs(box_parts(c_)[2] - ADMIN_Z_ - 0.55) < 0.3 and math.hypot(box_parts(c_)[0] - CX, box_parts(c_)[1] - CY) < 18.0]

    def _obb372(a_, b_):
        """2D separation of two collision boxes (box_parts), True when they overlap."""
        def axes(q_):
            return [(math.cos(q_[6]), math.sin(q_[6])), (-math.sin(q_[6]), math.cos(q_[6]))]

        def proj(q_, ax_):
            c0_, s0_ = math.cos(q_[6]), math.sin(q_[6])
            cen_ = q_[0] * ax_[0] + q_[1] * ax_[1]
            rad_ = abs(c0_ * q_[3] * ax_[0] + s0_ * q_[3] * ax_[1]) + abs(-s0_ * q_[4] * ax_[0] + c0_ * q_[4] * ax_[1])
            return cen_ - rad_, cen_ + rad_
        for ax_ in axes(a_) + axes(b_):
            a0_, a1_ = proj(a_, ax_)
            b0_, b1_ = proj(b_, ax_)
            if a1_ <= b0_ or b1_ <= a0_:
                return False
        return True
    _ov372 = [(round(math.degrees(math.atan2(a_[1] - CY, a_[0] - CX)), 1), round(math.degrees(math.atan2(b_[1] - CY, b_[0] - CX)), 1))
              for a_ in _sofa372 for b_ in _plant372 if _obb372(a_, b_)]
    ok("the dome's view lounge at -135 deg, midway between the palms at -155 and -115: no sofa in a gold planter (%d sofas, "
       "%d planters; r37: the side sofa 0.73 m into the -155 palm's)" % (len(_sofa372), len(_plant372)),
       len(_sofa372) == 3 and len(_plant372) == 4 and not _ov372, _ov372)
    # -- the desk monitors (the owner: "all the monitors on the desk through out the palace ... are backwards"): every desk
    # screen faces its desk's own chair -- the nearest working chair (not a visitor's, a lounge's, a meeting's, a bar's)
    _SCR372 = {"old_monitor_thin_16_9.mesh": (0.0, 1.0, 0.0), "monitor_device_c.mesh": (-1.0, 0.0, 0.0)}

    def _rq372(q_, v_):
        x_, y_, z_, w_ = q_
        return (v_[0] * (1 - 2 * (y_ * y_ + z_ * z_)) + v_[1] * 2 * (x_ * y_ - z_ * w_) + v_[2] * 2 * (x_ * z_ + y_ * w_),
                v_[0] * 2 * (x_ * y_ + z_ * w_) + v_[1] * (1 - 2 * (x_ * x_ + z_ * z_)) + v_[2] * 2 * (y_ * z_ - x_ * w_))
    _mons372, _chairs372 = [], []
    for _pn, _dd in _P372:
        if not _dd:
            continue
        for o_ in _dd["Changes"]["Added"].values():
            leaf_ = ((o_.get("Mesh") or {}).get("Path") or "").split("\\")[-1]
            nm_ = (o_.get("Name") or "").lower()
            if leaf_ in _SCR372:
                r0_ = o_["Transform"].get("Rotation") or {}
                q_ = (r0_.get("X", 0.0), r0_.get("Y", 0.0), r0_.get("Z", 0.0), r0_.get("W", 1.0))
                _mons372.append((o_.get("Name"), design(o_["Transform"]["Position"]), _rq372(q_, _SCR372[leaf_])))
            elif ("chair" in nm_ or "stool" in nm_) and not any(k_ in nm_ for k_ in ("visitor", "lounge", "meeting", "dining",
                                                                                      "sofa", "bar ", "table")):
                _chairs372.append(design(o_["Transform"]["Position"]))
    _mbad372 = []
    for nm_, q_, dv_ in _mons372:
        near_ = [c_ for c_ in _chairs372 if math.hypot(c_[0] - q_[0], c_[1] - q_[1]) < 2.6 and abs(c_[2] - (q_[2] - 1.0)) < 1.2]
        if not near_:
            _mbad372.append((nm_, "no chair"))
            continue
        c_ = min(near_, key=lambda c_: math.hypot(c_[0] - q_[0], c_[1] - q_[1]))
        if (c_[0] - q_[0]) * dv_[0] + (c_[1] - q_[1]) * dv_[1] <= 0.0:
            _mbad372.append((nm_, "faces away"))
    _MN372 = R372.get("monitors") or {}
    ok("every desk monitor faces its desk's chair (%d: the screen's own side measured, old_monitor_thin_16_9's +Y, "
       "monitor_device_c's -X) -- %d turned round their own footprint's middle (%s), %d facing theirs already (the hotel "
       "reception's)" % (len(_mons372), _MN372.get("turned", 0), _MN372.get("by_project"), _MN372.get("kept", 0)),
       # r37.3: the operators' 12 and the security desk's 3 gave way to VantaOS stations: 53 left
       len(_mons372) == 68 - (15 if L.get("r373") else 0) and not _mbad372 and _MN372.get("turned") == 66
       and _MN372.get("kept") == 2, _mbad372[:4])

print("== r36: every lift's floors named as NCWE Studio takes them (1..40 characters), in every project")
# (r36: the NCART Penthouse Line's lifts had 44-character names: Studio would not open the NCART project)
_ln36 = []
_nl36 = 0
for _nm, _dd in (("world", d), ("casino", cd), ("ncart", ncd), ("skyport", spd), ("theater", thd), ("xmas", _xd29), ("lights", ld)):
    if not _dd:
        continue
    for e_ in _dd["Changes"]["Elevators"].values():
        _nl36 += 1
        for f_ in e_.get("Floors") or []:
            if not (0 < len(f_.get("Name") or "") <= 40):
                _ln36.append((_nm, e_.get("Name"), f_.get("Name")))
ok("every floor of the %d lifts named, 40 characters at most" % _nl36, _nl36 > 30 and not _ln36, _ln36[:4])

# ------------------------------------------------------------------------------------------------ r37.3
# The owner (2026-12-02): "make the cctv screens render the cameras screen ... it should be stuck frozen on the mesh frame
# move the dj booth out the head admin dome ... build a super high tech futuristic elevator that is under neath the skydeck
# that brings the entire studio up to inside the skydeck wrapped in glass ... remove the pools in the way in the resort ...
# add some cool water infinity falls around the galleria casino", then: "still collison on right hand side of elevator
# entrance when walking in on all of them make a better frame around the glass for all 3 arrival dock entrance/exits with
# the scanners ... i dont see the red scanner lines ... remove the map that is under the christmas tree ... make a real food
# vendor script ... add tvs to the food venu booth mounted to the roof with stools ... add that to all the bench around the
# palace ... add vanta os to the monitor screens on the desk and also in security desk ... remove any occluders in any
# walking path" (generator/build373.py)
R373 = L.get("r373") or {}
if R373:
    print("== r37.3: the Sky Studio on the Sky Deck (the DJ booth out of the Head Admin Dome)")
    ST373 = R373.get("studio") or {}
    _ROOT373 = os.path.join(os.path.dirname(os.path.abspath(layout_path)), "..")
    try:
        _ids373 = json.load(open(os.path.join(_ROOT373, "generator", "models", "ids.json"))).get("meshes") or {}
    except (OSError, ValueError):
        _ids373 = {}

    def _p373(key):
        i_ = _ids373.get(key)
        return "ncwe\\custom\\%s\\%s.mesh" % (i_, i_) if i_ else None

    _dj373 = [o_.get("Name") for t_ in (added, elements, collisions) for o_ in t_.values()
              if (o_.get("Name") or "").startswith("dj booth ")]
    _fn373 = {f_["Name"] for f_ in ch["Outliner"]["Folders"].values()}
    ok("the Head Admin Dome's DJ booth is gone: no stage, counter, truss, PA stack, light or collision of it, no folder",
       not _dj373 and "CP T2 Head Admin Dome - DJ booth (r37)" not in _fn373, _dj373[:4])
    _sx, _sy, _syaw = ST373.get("x", 0.0), ST373.get("y", 0.0), ST373.get("yaw", 0.0)
    _deck373, _fl373s = ST373.get("deck", 0.0), ST373.get("floor", 0.0)
    _ms373 = ST373.get("meshes") or {}
    _mbad373 = [k_ for k_, v_ in _ms373.items() if v_ != _p373(k_)]
    ok("the studio's models are NCWE's imports (models/ids.json): %s" % ", ".join(sorted(_ms373)),
       len(_ms373) == 3 and not _mbad373 and ST373.get("body") == _p373("cp_studio_body"), _mbad373)

    def _at373(o_, x_, y_, z_, yaw_=None, tol=2e-3):
        q_ = design(o_["Transform"]["Position"])
        if max(abs(q_[0] - x_), abs(q_[1] - y_), abs(q_[2] - z_)) > tol:
            return False
        return yaw_ is None or abs(((yaw_of(o_) - yaw_) + 180.0) % 360.0 - 180.0) < 0.05

    _a373 = math.radians(_syaw)

    def _sw373(lx_, ly_):
        return (_sx + lx_ * math.cos(_a373) - ly_ * math.sin(_a373), _sy + lx_ * math.sin(_a373) + ly_ * math.cos(_a373))

    # r37.4: it rises -- in the world only what does not move: the pit under the deck, the call point (and its collision),
    # the model's one copy at 1 % in the pit's floor (so the package carries it); each game draws the studio itself
    _spo373 = collections.Counter(o_["Name"] for o_ in s_added.values() if (o_.get("Name") or "").startswith("sky studio"))
    _pit373 = [o_ for o_ in s_added.values() if o_.get("Name") == "sky studio pit"]
    _cp373 = [o_ for o_ in s_added.values() if o_.get("Name") == "sky studio call point"]
    _cpy373 = [o_ for o_ in s_added.values() if (o_.get("Name") or "").startswith("sky studio model")]
    _cpd376 = [o_ for o_ in s_added.values() if (o_.get("Name") or "").startswith("sky studio door model")]
    _pl373 = ST373.get("pillar") or {}
    _pt373 = (ST373.get("pit") or {}).get("top", 0.0)
    ok("r37.4: in the Sky Port's project only what does not move: its pit under the deck's floor (turned with it, %.0f), the "
       "call point beside its door (and its collision), the model's one copy at 1 %% in the pit's floor (r37.6: and its glass "
       "door's frame's); no static studio, no lights of it (%s)" % (_syaw, dict(_spo373)),
       len(_pit373) == 1 and _at373(_pit373[0], _sx, _sy, _pt373, _syaw) and _pit373[0]["Mesh"]["Path"] == _ms373.get("cp_studio_housing")
       and len(_cp373) == 1 and _at373(_cp373[0], _pl373.get("x", 0), _pl373.get("y", 0), _pl373.get("z", 0), _syaw)
       and _cp373[0]["Mesh"]["Path"] == _ms373.get("cp_studio_pillar") and len(_cpy373) == 1
       and _cpy373[0]["Mesh"]["Path"] == ST373.get("body") and abs(_cpy373[0]["Transform"]["Scale"]["X"] - 0.01) < 1e-9
       and design(_cpy373[0]["Transform"]["Position"])[2] < _pt373 - (ST373.get("pit") or {}).get("depth", 0)
       and set(_spo373) == {"sky studio pit", "sky studio call point", "sky studio model (in the package: each game's prop draws it)",
                            "sky studio bar model (in the package: each game's props draw it)",
                            "sky studio door model (in the package: each game's prop draws it)"}
       and len(_cpd376) == 1 and _cpd376[0]["Mesh"]["Path"] == _p373("cp_studio_door")
       and abs(_cpd376[0]["Transform"]["Scale"]["X"] - 0.01) < 1e-9
       and design(_cpd376[0]["Transform"]["Position"])[2] < _pt373 - (ST373.get("pit") or {}).get("depth", 0)
       and _spo373.get("sky studio bar model (in the package: each game's props draw it)") == 3
       and not any(e_.get("Name") == "sky studio light" for e_ in s_elements.values())
       and sum(1 for c_ in s_collisions.values() if c_.get("Name") == "sky studio call point collision") == 1, dict(_spo373))
    _sf373 = {({f_["Id"]: f_["Name"] for f_ in spd["Changes"]["Outliner"]["Folders"].values()}).get(
        (spd["Changes"]["Outliner"]["Entries"].get(k_) or {}).get("Folder"), "") for k_, o_ in s_added.items()
        if (o_.get("Name") or "").startswith("sky studio")} if spd else set()
    ok("all of it in one folder, \"CP Sky Deck - Sky Studio (r37.3, r37.4: it rises)\"",
       _sf373 == {"CP Sky Deck - Sky Studio (r37.3, r37.4: it rises)"}, _sf373)
    _cut373 = ST373.get("cut") or {}
    _drop373 = ST373.get("drop", 0.0)
    ok("r37.4: the deck's floor cut open over its footprint (%d tiles out, %d fillers round the hole; its collision whole), "
       "down it waits %.3f m below its up place (its roof %.0f mm proud of the deck's floor), its pit %.2f m deep"
       % (_cut373.get("tiles", 0), _cut373.get("fillers", 0), _drop373, (ST373.get("top", 0) - _drop373 + _fl373s - _deck373) * 1000,
          (ST373.get("pit") or {}).get("depth", 0)),
       _cut373.get("tiles", 0) >= 2 and _cut373.get("fillers", 0) >= 1
       and 0.0 < (_fl373s - _drop373 + ST373.get("top", 0)) - _deck373 <= 0.01
       and (ST373.get("pit") or {}).get("depth", 0) >= ST373.get("top", 0) + 0.3, _cut373)
    _hx373, _hy373 = ST373.get("w", 0.0) / 2.0, ST373.get("d", 0.0) / 2.0
    _cl373 = ST373.get("clouds") or []
    _clbad373 = []
    for c_ in _cl373:
        lx_ = (c_["x"] - _sx) * math.cos(_a373) + (c_["y"] - _sy) * math.sin(_a373)
        ly_ = -(c_["x"] - _sx) * math.sin(_a373) + (c_["y"] - _sy) * math.cos(_a373)
        if not (abs(lx_) < _hx373 - 0.2 and abs(ly_) < _hy373 - 0.2 and abs(c_["z"] - (_fl373s + ST373.get("inside", [0, 0, 0])[2] + 0.02)) < 1e-3
                and "q105_clouds_roof" in c_["model"]):
            _clbad373.append(c_)
    ok("r37.4: the larger studio (%.1f x %.1f m, %.2f m inside) with Cloud Nine's roof clouds under its ceiling (%d, inside its "
       "glass) and its own lights (%d), each game's props" % (ST373.get("w", 0), ST373.get("d", 0), ST373.get("inside", [0, 0, 0])[2],
                                                            len(_cl373), len(ST373.get("lights") or [])),
       ST373.get("w") == 12.0 and ST373.get("d") == 7.6 and len(_cl373) == 44 and not _clbad373 and len(ST373.get("lights") or []) == 6,
       _clbad373[:2])
    # r37.5: the pit is a room for riders (its floor at the studio floor's down height, walls round its glass), all under
    # the deck; the glass panes, the fence and the dancing bars in the layout
    _pf373 = [c_ for c_ in s_collisions.values() if c_.get("Name") == "sky studio pit floor collision"]
    _pw373 = [c_ for c_ in s_collisions.values() if c_.get("Name") == "sky studio pit wall collision"]
    _ptop373 = max((design(c_["Transform"]["Position"])[2] for c_ in _pw373), default=1e9)
    ok("r37.5: its pit a room for riders: a floor at the studio floor's down height (%.3f), four walls round its glass, all "
       "under the deck's floor; its glass (%d panes of the game's window glass), its fence and its 40 dancing bars in the layout"
       % (ST373.get("pit_floor", 0), len(ST373.get("panes") or [])),
       len(_pf373) == 1 and len(_pw373) == 4 and _ptop373 < _deck373 - 1.0 and len(ST373.get("panes") or []) == 15
       and "window_glass_1x1x1m_a" in (ST373.get("glass") or "") and len((ST373.get("bars") or {}).get("x") or []) == 40
       and len((ST373.get("fence") or {}).get("boxes") or []) == 10 and (ST373.get("button") or {}).get("r") == 1.6,
       (len(_pf373), len(_pw373), _ptop373, len((ST373.get("fence") or {}).get("boxes") or [])))
    # r37.6: proper collision (the glass tried for real collision behind its media wall, hidden solid boxes), its glass door,
    # six chairs (the fence's boxes: its counter, PA stacks, control post and now the chairs -- 10)
    _lf376 = ST373.get("door_leaf") or {}
    _dr376 = ST373.get("door") or {}
    ok("r37.6: its glass door -- a sliding leaf in its doorway (%.2f m wide, its glass %.0f mm thick, opening in %d ms for anyone "
       "within %.1f m), its frame NCWE's import (models/ids.json: cp_studio_door)" % (_lf376.get("w", 0),
                                                                                    (_lf376.get("glass") or {}).get("t", 0) * 1000,
                                                                                    _lf376.get("openMs", 0), _lf376.get("reach", 0)),
       _lf376.get("frame") == _p373("cp_studio_door") and _p373("cp_studio_door") is not None
       and abs((_lf376.get("x", 0) - _lf376.get("w", 0) / 2.0) - _dr376.get("x0", 0)) < 0.05
       and abs((_lf376.get("x", 0) + _lf376.get("w", 0) / 2.0) - _dr376.get("x1", 0)) < 0.05
       and abs(_lf376.get("h", 0) - _dr376.get("h", 0)) < 1e-6 and _lf376.get("slide", 0) >= _lf376.get("w", 0) - 0.01
       and 0 < _lf376.get("y", 0) < ST373.get("d", 0) / 2.0 and (_lf376.get("glass") or {}).get("t", 0) > 0.01
       and _lf376.get("reach", 0) >= 1.5 and 300 <= _lf376.get("openMs", 0) <= 1500, _lf376)
    _ch376 = ST373.get("chairs") or []
    _chbad376 = [c_ for c_ in _ch376 if not (abs(abs(c_[0]) - 5.22) < 1e-6 and -_hy373 < c_[1] < _hy373 - 1.0
                                            and abs(abs(c_[2]) - 90.0) < 1e-6 and (c_[0] < 0) == (c_[2] < 0))]
    ok("r37.6: six chairs along its side walls, facing into the room (the game's bar lounge chair), each a seat",
       len(_ch376) == 6 and not _chbad376 and "bar_lounge_chair_a.mesh" in (ST373.get("chair_mesh") or "")
       and ST373.get("chair_half") == [0.33, 0.388], _chbad376)
    _so376 = ST373.get("solids") or []
    _sow376 = collections.Counter(b_.get("what") for b_ in _so376)
    _sobad376 = [b_ for b_ in _so376 if not (abs(b_["x"]) <= _hx373 and abs(b_["y"]) <= _hy373 and b_["z"] >= 0.0
                                            and min(b_["sx"], b_["sy"], b_["sz"]) > 0.05 and b_["z"] + b_["sz"] < ST373.get("inside", [0, 0, 4])[2])]
    ok("r37.6: its hidden solid boxes (%d: %s), each inside its walls, under its ceiling" % (len(_so376), dict(_sow376)),
       len(_so376) == 13 and _sow376.get("a chair's base") == 6 and _sow376.get("the DJ's counter") == 1
       and _sow376.get("the media wall") == 1 and _sow376.get("the control post") == 1 and not _sobad376, _sobad376[:2])
    _gt376 = ST373.get("glass_test") or []
    _mw376 = next((b_ for b_ in _so376 if b_.get("what") == "the media wall"), {})
    ok("r37.6: where each game tries the glass for collision (%d spots): behind its media wall, out of sight" % len(_gt376),
       len(_gt376) == 8 and all(abs(g_[1] - (_mw376.get("y", 0) - 0.15)) < 0.01 and abs(g_[0]) < _mw376.get("sx", 0) / 2.0 - 0.3
                                and 0.0 < g_[2] < _mw376.get("z", 0) + _mw376.get("sz", 0) for g_ in _gt376), _gt376[:2])
    # the deck over its footprint: walkable both ways (the deck's floor collision whole), nothing else standing there
    _dr373 = ST373.get("door") or {}
    _in373, _nofloor373 = [], []
    for lx_ in (-5.0, -3.0, -1.0, 1.0, 3.0, 5.0):
        for ly_ in (-3.0, -1.0, 1.0, 3.0):
            x_, y_ = _sw373(lx_, ly_)
            if not hits((x_, y_, _deck373 - 0.05)):
                _nofloor373.append((lx_, ly_))
            b_ = [c_["Name"] for c_ in hits((x_, y_, _deck373 + 1.0)) if not c_["Name"].endswith(_FLOORISH)]
            if b_:
                _in373.append(("its place", lx_, ly_, b_[:1]))
    for lx_ in (_dr373.get("x0", 0) + 0.2, (_dr373.get("x0", 0) + _dr373.get("x1", 0)) / 2.0, _dr373.get("x1", 0) - 0.2):
        for ly_ in (_hy373 + 0.8, _hy373 - 0.07, _hy373 - 0.8):
            x_, y_ = _sw373(lx_, ly_)
            for dz_ in (0.5, 1.5, 2.2):
                b_ = [c_["Name"] for c_ in hits((x_, y_, _deck373 + dz_)) if not c_["Name"].endswith(_FLOORISH)]
                if b_:
                    _in373.append(("doorway", round(lx_, 2), round(ly_, 2), dz_, b_[:1]))
    ok("r37.4: its place on the deck clear to walk (no collision standing there, down or up) and its doorway open, the deck's "
       "floor under all of it", not _in373 and not _nofloor373, (_in373[:3], _nofloor373[:3]))
    # staff only: sector STU (first match before the deck), its guard; the DJ's spot inside
    _secs373 = [s_["id"] for s_ in (L.get("sectors") or [])]
    _stu373 = next((s_ for s_ in (L.get("sectors") or []) if s_["id"] == "STU"), None)
    _op373 = (L.get("points") or {}).get("audio_console") or [0, 0, 0, 0]
    ok("sector STU (the studio's inside, before the Sky Deck's T1 in the table): guard \"studio\", out in front of its door",
       _stu373 is not None and _stu373.get("guard") == "studio" and _secs373.index("STU") < _secs373.index("T1")
       and first_sector(_sx, _sy, _deck373 + 1.0) == "STU" and first_sector(*(_sw373(0.0, _hy373 + 1.6) + (_deck373 + 1.0,))) == "T1"
       and first_sector(*(tuple(_stu373["out"][:2]) + (_deck373 + 1.0,))) == "T1", (_stu373 or {}).get("out"))
    ok("the DJ's spot (the point audio_console: E there opens the staff's music panel) inside the studio, behind the counter, "
       "facing the front, on its floor; clear to stand in", first_sector(_op373[0], _op373[1], _op373[2] + 1.0) == "STU"
       and abs(_op373[2] - (_fl373s + 0.05)) < 0.02 and abs(((_op373[3] - _syaw) + 180.0) % 360.0 - 180.0) < 0.5
       and not [c_ for dz_ in (0.3, 1.0, 1.8) for c_ in hits((_op373[0], _op373[1], _op373[2] + dz_))], _op373)
    _nl373 = [r_ for r_ in ((L.get("r37") or {}).get("frames") or {}).get("lifts") or []
              if r_["lift"] == "North Lift" and abs(r_["z"] - _deck373) < 0.5]
    _walk_hit373 = []
    for r_ in _nl373:
        fx_, fy_ = r_["front"]
        for t_ in [k_ * 0.25 for k_ in range(1, 25)]:
            for u_ in (-1.45, -0.7, 0.0, 0.7, 1.45):
                x_, y_ = r_["x"] + fx_ * t_ - fy_ * u_, r_["y"] + fy_ * t_ + fx_ * u_
                lx_ = (x_ - _sx) * math.cos(_a373) + (y_ - _sy) * math.sin(_a373)
                ly_ = -(x_ - _sx) * math.sin(_a373) + (y_ - _sy) * math.cos(_a373)
                if abs(lx_) <= _hx373 + 0.3 and abs(ly_) <= _hy373 + 0.3:
                    _walk_hit373.append((round(t_, 2), u_))
    ok("the North Lift's landing walkway (6 m out of its deck door) clear of the studio", len(_nl373) == 1 and not _walk_hit373,
       _walk_hit373[:3])

    print("== r37.3: the Galleria Casino's infinity falls")
    FA373 = R373.get("falls") or {}
    _fl373 = FA373.get("falls") or []
    _fm373 = FA373.get("mesh")
    _cobj373 = {}
    for t_ in (c_added, c_elements, c_collisions):
        for o_ in t_.values():
            nm_ = o_.get("Name") or ""
            if nm_.startswith("infinity fall "):
                _cobj373.setdefault(nm_, []).append(o_)
    _fbad373 = []
    _fz373 = set()
    for f_ in _fl373:
        k_ = "infinity fall %d" % f_["n"]
        want_ = {k_: 1, k_ + " water": 1, k_ + " splash": 1, k_ + " uplight": 2, k_ + " glow": 1, k_ + " sound": 1,
                 k_ + " collision": 1, k_ + " basin collision": 1, k_ + " basin end collision": 2}
        got_ = {n_: len(_cobj373.get(n_) or []) for n_ in want_}
        if got_ != want_:
            _fbad373.append((k_, {n_: v_ for n_, v_ in got_.items() if v_ != want_[n_]}))
            continue
        m_ = _cobj373[k_][0]
        q_ = design(m_["Transform"]["Position"])
        _fz373.add(round(q_[2], 3))
        th_ = math.radians(f_["th"])
        if (m_["Mesh"]["Path"] != _fm373 or abs(q_[0] - (CX + FA373["r"] * math.cos(th_))) > 2e-3
                or abs(q_[1] - (CY + FA373["r"] * math.sin(th_))) > 2e-3
                or abs(((yaw_of(m_) - (f_["th"] - 90.0)) + 180.0) % 360.0 - 180.0) > 0.05):
            _fbad373.append((k_, "place", [round(v_, 3) for v_ in q_]))
        # the basin solid in front of the monolith; the monolith solid
        ux_, uy_ = math.cos(th_), math.sin(th_)
        if not hits_c((q_[0] + ux_ * 0.6, q_[1] + uy_ * 0.6, q_[2] + 0.5), lambda n_: n_ == k_ + " basin collision"):
            _fbad373.append((k_, "basin not solid"))
        if not hits_c((q_[0] - ux_ * 0.25, q_[1] - uy_ * 0.25, q_[2] + 3.0), lambda n_: n_ == k_ + " collision"):
            _fbad373.append((k_, "monolith not solid"))
    ok("%d falls along the casino's glass (r %.1f): each the monolith (models/m_falls.py), the game's waterfall sheet and "
       "splash, two uplights, a glow, the waterfall's sound, its collision (the monolith, the basin's front and ends)" % (
           len(_fl373), FA373.get("r", 0.0)), len(_fl373) == 25 and not _fbad373 and len(_fz373) == 1, _fbad373[:4])
    _fd373 = [math.hypot(a_["x"] - b_["x"], a_["y"] - b_["y"]) for a_ in _fl373 for b_ in _fl373 if a_["n"] < b_["n"]]
    ok("no two falls closer than 7 m (%.1f m the closest)" % (min(_fd373) if _fd373 else 0.0), _fd373 and min(_fd373) > 7.0)
    # nothing else stands in a fall's place: no other piece of the casino's within its basin and 0.35 m round it
    _fin373 = []
    for f_ in _fl373:
        th_ = math.radians(f_["th"])
        ux_, uy_ = math.cos(th_), math.sin(th_)
        tx_, ty_ = -uy_, ux_
        bx_, by_ = CX + FA373["r"] * ux_, CY + FA373["r"] * uy_
        for o_ in list(c_added.values()) + list(c_elements.values()):
            nm_ = o_.get("Name") or ""
            if nm_.startswith("infinity fall "):
                continue
            q_ = design(o_["Transform"]["Position"])
            lx_, ly_ = (q_[0] - bx_) * tx_ + (q_[1] - by_) * ty_, (q_[0] - bx_) * ux_ + (q_[1] - by_) * uy_
            if abs(lx_) < 2.8 + 0.35 and -0.65 - 0.35 < ly_ < 1.15 + 0.35 and min(_fz373 or {0}) - 0.5 < q_[2] < min(_fz373 or {0}) + 6.9:
                _fin373.append((f_["n"], nm_))
        for c_ in c_collisions.values():
            nm_ = c_.get("Name") or ""
            if nm_.startswith("infinity fall ") or re.search(r"(outer wall|glass)( \w+)? collision$", nm_):
                continue
            x_, y_, z_, hx_, hy_, hz_, a_ = box_parts(c_)
            for lx_ in (-2.6, 0.0, 2.6):
                for ly_ in (-0.3, 0.5, 1.0):
                    if in_obb(c_, (bx_ + tx_ * lx_ + ux_ * ly_, by_ + ty_ * lx_ + uy_ * ly_, min(_fz373 or {0}) + 0.5)):
                        _fin373.append((f_["n"], nm_))
    ok("nothing else in a fall's basin or round it (the casino's pieces and its collision)", not _fin373, _fin373[:4])

    print("== r37.3: the CCTV walls' pictures (anchored in the screens)")
    _cp373 = R373.get("cctv_pictures") or []
    _scr28b = {s_["n"]: s_ for s_ in ((L.get("r28b") or {}).get("cctv") or {}).get("screens") or []}
    _pic373 = {o_["Name"]: o_ for o_ in added.values() if re.match(r"cctv \d+ picture$", o_.get("Name") or "")}
    _cbad373 = []
    for c_ in _cp373:
        o_ = _pic373.get("cctv %d picture" % c_["n"])
        s_ = _scr28b.get(c_["n"])
        if o_ is None or s_ is None:
            _cbad373.append((c_["n"], "missing"))
            continue
        q_ = design(o_["Transform"]["Position"])
        a_ = math.radians(yaw_of(o_))
        if (o_["Mesh"]["Path"] != _p373(c_["mesh"]) or abs(q_[0] - (s_["x"] + s_["nx"] * 0.006)) > 2e-3
                or abs(q_[1] - (s_["y"] + s_["ny"] * 0.006)) > 2e-3 or abs(q_[2] - s_["z"]) > 2e-3
                or abs(-math.sin(a_) - s_["nx"]) > 1e-3 or abs(math.cos(a_) - s_["ny"]) > 1e-3):
            _cbad373.append((c_["n"], [round(v_, 3) for v_ in q_]))
    ok("twelve pictures, one in each CCTV screen (the dome's 1..6, the maintenance office's 7..12): the cameras' views in the "
       "mesh, 6 mm in front of its screen, facing its way -- nothing to swim as the camera moves",
       len(_cp373) == 12 == len(_pic373) and not _cbad373 and sorted(c_["n"] for c_ in _cp373) == list(range(1, 13)), _cbad373[:3])

    print("== r37.3: the lifts' doorways (\"still collison on right hand side of elevator entrance\")")
    _sh373 = []
    _nel373 = 0
    for _nm, _dd in (("world", d), ("casino", cd), ("ncart", ncd), ("skyport", spd), ("theater", thd), ("xmas", _xd29), ("lights", ld)):
        if not _dd:
            continue
        for e_ in _dd["Changes"]["Elevators"].values():
            _nel373 += 1
            if e_.get("Shaft") is not False:
                _sh373.append((_nm, e_.get("Name"), e_.get("Shaft")))
    ok("no NCWE shaft on any of the %d lifts (\"Shaft\" false: its invisible walls, cut by the type's DoorCenter, covered the "
       "megabuilding lifts' doors' right-hand 1.3 m; every shaft of the palace has its own walls)" % _nel373,
       _nel373 >= 35 and not _sh373, _sh373[:4])
    _DOOR373 = {"megabuilding": 2.897, "common": 1.904}
    _dbad373 = []
    _dn373 = 0
    for r_ in ((L.get("r37") or {}).get("frames") or {}).get("lifts") or []:
        w_ = _DOOR373.get(r_["type"])
        if w_ is None:
            continue
        fx_, fy_ = r_["front"]
        _dn373 += 1
        for t_ in (0.05, 0.4, 0.8, 1.2):
            for u_ in (-(w_ / 2.0 - 0.15), -w_ / 4.0, 0.0, w_ / 4.0, w_ / 2.0 - 0.15):
                x_, y_ = r_["x"] + fx_ * t_ - fy_ * u_, r_["y"] + fy_ * t_ + fx_ * u_
                for dz_ in (0.3, 1.0, 1.8):
                    b_ = [c_["Name"] for c_ in hits_all((x_, y_, r_["z"] + dz_))]
                    if b_:
                        _dbad373.append((r_["lift"], r_["z"], round(t_, 2), round(u_, 2), dz_, b_[:2]))
    ok("every landing doorway clear (%d landings: the door's width, 5 cm to 1.2 m out of its frame, knee to head height -- "
       "nothing solid)" % _dn373, _dn373 >= 90 and not _dbad373, (len(_dbad373), _dbad373[:4]))
    _lr373 = R373.get("lifts") or {}
    ok("the doorways cut clear 10 cm each side of a door (%d boxes cut back, %d gone)" % (
        len(_lr373.get("trimmed") or []), len(_lr373.get("dropped") or [])),
       _lr373.get("clear") == 0.1 and _lr373.get("shaft_off", 0) >= 35)

    print("== r37.3: the arrival checkpoints framed, their scanners' red curtains")
    _gl373 = [o_ for o_ in s_added.values() if (o_.get("Name") or "").startswith("checkpoint glass")]
    _glc373 = [c_ for c_ in s_collisions.values() if (c_.get("Name") or "").startswith("checkpoint glass collision")]
    _gbad373 = []
    for c_ in _glc373:
        x_, y_, z_, hx_, hy_, hz_, a_ = box_parts(c_)
        x0_, y0_ = x_ - math.cos(a_) * hx_, y_ - math.sin(a_) * hx_
        m_ = [o_ for o_ in _gl373 if _at373(o_, x0_, y0_, z_ - hz_, math.degrees(a_), tol=5e-3)]
        if len(m_) != 1 or m_[0]["Name"] != "checkpoint glass side (r37.3)" or m_[0]["Mesh"]["Path"] != _p373("cp_cp_glass"):
            _gbad373.append((c_["Name"], len(m_)))
    ok("each checkpoint's glass side (6) framed: steel posts and mullions, a graphite base, a head rail with its light -- one "
       "model along its collision, end to end; r28's stretched glass gone",
       len(_glc373) == 6 and len(_gl373) == 6 and not _gbad373
       and all(o_["Name"] == "checkpoint glass side (r37.3)" for o_ in _gl373), (_gbad373[:3], len(_gl373)))
    SC373 = R373.get("scanners") or {}
    _gates373 = SC373.get("gates") or []
    _cur373 = [o_ for o_ in s_added.values() if o_.get("Name") == "checkpoint scanner curtain"]
    _sbad373 = [g_ for g_ in _gates373 if sum(1 for o_ in _cur373 if _at373(o_, g_["x"], g_["y"], g_["z"], g_["yaw"])) != 1]
    ok("a red light curtain in every scanner gate's walk-through (%d: seven red lines post to post, the posts' red edges, "
       "lit in the model)" % len(_gates373),
       len(_gates373) == 9 == len(_cur373) and not _sbad373
       and all(o_["Mesh"]["Path"] == _p373("cp_scan_curtain") for o_ in _cur373), (len(_cur373), _sbad373[:2]))
    _gw373 = []
    for g_ in _gates373:
        a_ = math.radians(g_["yaw"])
        for dz_ in (0.5, 1.2, 1.9):
            for s_ in (-1.0, 1.0):
                x_, y_ = g_["x"] - math.sin(a_) * 0.6 * s_, g_["y"] + math.cos(a_) * 0.6 * s_
                b_ = [c_["Name"] for c_ in hits((x_, y_, g_["z"] + dz_))]
                if b_:
                    _gw373.append((round(g_["x"], 1), round(g_["y"], 1), dz_, b_[:2]))
    ok("every gate walked through: nothing solid in its walk-through (0.6 m either side of its curtain)", not _gw373, _gw373[:3])

    print("== r37.3: the Food Hall's venues (vendors, stools to sit at, televisions)")
    FO373 = R373.get("food") or {}
    _ven373 = FO373.get("venues") or []
    _vbad373 = []
    for v_ in _ven373:
        if not floor_under((v_["x"], v_["y"], v_["z"])) and not hits((v_["x"], v_["y"], v_["z"] - 0.05)):
            _vbad373.append((v_["id"], "no floor"))
        for dz_ in (0.6, 1.5):
            b_ = blocked((v_["x"], v_["y"], v_["z"] + dz_))
            if b_:
                _vbad373.append((v_["id"], "blocked", dz_, b_[:2]))
        st_ = [s_ for s_ in FO373.get("stools") or [] if s_[4] == v_["id"]]
        if len(st_) != v_["stools"]:
            _vbad373.append((v_["id"], "stools", len(st_)))
        # it faces its counter: its stools in front of it
        hx_, hy_ = -math.sin(math.radians(v_["heading"])), math.cos(math.radians(v_["heading"]))
        if st_ and sum((s_[0] - v_["x"]) * hx_ + (s_[1] - v_["y"]) * hy_ for s_ in st_) / len(st_) <= 0.3:
            _vbad373.append((v_["id"], "faces away"))
    ok("six vendors (%s): each one's order point on the hall's floor, clear to stand at, facing its counter over its stools" %
       ", ".join(v_["name"] for v_ in _ven373), [v_["id"] for v_ in _ven373] == ["sushi", "ramen", "tacos", "steakhouse",
                                                                                "noodles", "cafe"] and not _vbad373, _vbad373[:4])
    _stm373 = []
    for o_ in added.values():
        nm_ = o_.get("Name") or ""
        if nm_.endswith(" stool") and nm_[:-6] in {v_["id"] for v_ in _ven373}:
            _stm373.append((nm_[:-6],) + design(o_["Transform"]["Position"]))
    _sl373 = FO373.get("stools") or []
    _smiss373 = [s_ for s_ in _sl373 if sum(1 for m_ in _stm373 if m_[0] == s_[4] and abs(m_[1] - s_[0]) < 2e-3
                                            and abs(m_[2] - s_[1]) < 2e-3 and abs(m_[3] - s_[2]) < 2e-3) != 1]
    ok("%d stools to sit at (the counters' 14, the kiosks' 3), each a stool of the hall's" % len(_sl373),
       len(_sl373) == 51 == len(_stm373) and not _smiss373, _smiss373[:3])
    _tv373 = [e_ for e_ in elements.values() if re.match(r"(sushi|ramen|tacos|steakhouse|noodles|cafe) tv$", e_.get("Name") or "")]
    _tvb373 = []
    for e_ in _tv373:
        v_ = e_["Name"][:-3]
        q_ = design(e_["Transform"]["Position"])
        if e_["Properties"].get("Resource") != FO373.get("tv"):
            _tvb373.append((e_["Name"], "resource"))
        rods_ = [o_ for o_ in added.values() if o_.get("Name") == v_ + " tv drop rod"
                 and math.hypot(design(o_["Transform"]["Position"])[0] - q_[0], design(o_["Transform"]["Position"])[1] - q_[1]) < 0.1]
        fl_ = [o_ for o_ in added.values() if o_.get("Name") == v_ + " tv ceiling flange"
               and math.hypot(design(o_["Transform"]["Position"])[0] - q_[0], design(o_["Transform"]["Position"])[1] - q_[1]) < 0.1]
        br_ = [o_ for o_ in added.values() if o_.get("Name") == v_ + " tv bracket"
               and math.hypot(design(o_["Transform"]["Position"])[0] - q_[0], design(o_["Transform"]["Position"])[1] - q_[1]) < 0.1]
        if len(rods_) != 1 or len(fl_) != 1 or len(br_) != 1:
            _tvb373.append((e_["Name"], len(rods_), len(fl_), len(br_)))
            continue
        top_ = design(br_[0]["Transform"]["Position"])[2]
        sz_ = rods_[0]["Transform"]["Scale"]["Z"]
        fz_ = design(fl_[0]["Transform"]["Position"])[2]
        if not (0.05 < sz_ < 10.0 and abs(top_ + sz_ - fz_) < 0.01 and 2.0 < q_[2] - FO373["venues"][0]["z"] < 3.5):
            _tvb373.append((e_["Name"], round(sz_, 3), round(top_, 3), round(fz_, 3)))
        for dz_ in (0.1, 0.42, 0.8, 1.5, 3.0, 5.0, 7.0):
            b_ = [c_["Name"] for c_ in hits((q_[0], q_[1], q_[2] + dz_)) if not c_["Name"].endswith(_FLOORISH)]
            if b_:
                _tvb373.append((e_["Name"], "in", dz_, b_[:1]))
                break
        # it faces its stools
        a_ = math.radians(yaw_of(e_))
        st_ = [s_ for s_ in _sl373 if s_[4] == v_]
        if st_ and sum((s_[0] - q_[0]) * -math.cos(a_) + (s_[1] - q_[1]) * -math.sin(a_) for s_ in st_) <= 0.0:
            _tvb373.append((e_["Name"], "faces away"))
    ok("%d televisions (the game's tv_1, real channels) hung from the hall's ceiling on drop rods over the counters (two over "
       "each long counter, one over each kiosk), facing the stools" % len(_tv373), len(_tv373) == 9 and not _tvb373, _tvb373[:3])

    print("== r37.3: every bench to sit on")
    BE373 = R373.get("benches") or {}
    _bl373 = BE373.get("list") or []
    _bm373 = 0
    for _nm, _dd in (("world", d), ("casino", cd), ("ncart", ncd), ("skyport", spd), ("theater", thd), ("lights", ld)):
        if _dd:
            _bm373 += sum(1 for o_ in _dd["Changes"]["Added"].values()
                          if ((o_.get("Mesh") or {}).get("Path") or "").endswith(("outdoor_bench_a.mesh", "church_wooden_bench_a.mesh")))
    ok("every bench of the palace's (%d: the walkways', the decks', the gardens') gives two places to sit (0.55 m either side of "
       "its middle, r44: the floor at the seat's front edge)" % len(_bl373), len(_bl373) == _bm373 >= 300 and BE373.get("seats") == [-0.55, 0.55] and
       BE373.get("depth") == 0.297)

    print("== r37.3: VANTA//OS on the operators' desks and the security desk")
    _vs373 = (R373.get("vantaos") or {}).get("stations") or []
    _desks373 = [design(o_["Transform"]["Position"]) for o_ in added.values()
                 if o_.get("Name") in ("monitoring desk", "maintenance security desk")]
    _vbad373 = []
    for s_ in _vs373:
        dk_ = [q_ for q_ in _desks373 if math.hypot(q_[0] - s_["x"], q_[1] - s_["y"]) < 0.6 and abs(q_[2] - s_["z"]) < 0.01]
        if len(dk_) != 1:
            _vbad373.append((s_["id"], "desk", len(dk_)))
        mon_ = [o_ for o_ in added.values() if ((o_.get("Mesh") or {}).get("Path") or "").endswith(("old_monitor_thin_16_9.mesh",
                                                                                                      "monitor_device_c.mesh"))
                and math.hypot(design(o_["Transform"]["Position"])[0] - s_["x"], design(o_["Transform"]["Position"])[1] - s_["y"]) < 1.2
                and abs(design(o_["Transform"]["Position"])[2] - s_["z"] - 1.0) < 0.5]
        if mon_:
            _vbad373.append((s_["id"], "a monitor left", len(mon_)))
    ok("five VANTA//OS stations (the monitoring office's four operator desks, the maintenance security desk): each on its "
       "desk, its monitors gone (open77_vantaos places the console)",
       sorted(s_["id"] for s_ in _vs373) == ["palace_monitoring_%d" % k_ for k_ in range(2, 6)] + ["palace_security_1"]
       and not _vbad373, _vbad373[:3])

    print("== r37.3: no occluder in a walking path")
    _NONE373 = {"Type": "None", "AutohideScale": 255}
    _obad373 = collections.Counter()
    _oglass373 = 0
    for _nm, _dd in (("world", d), ("casino", cd), ("ncart", ncd), ("skyport", spd), ("theater", thd), ("lights", ld), ("xmas", _xd29)):
        if not _dd:
            continue
        for o_ in _dd["Changes"]["Added"].values():
            mp_ = (o_.get("Mesh") or {}).get("Path") or ""
            if mp_ and "glass" in mp_.lower() and not mp_.startswith("ncwe\\"):
                _oglass373 += 1
                if o_.get("Occluder") != _NONE373:
                    _obad373[(_nm, "glass")] += 1
            elif mp_ and o_.get("MeshEdit") and o_.get("Occluder") != _NONE373:
                _obad373[(_nm, "cut")] += 1
    OC373 = R373.get("occluders") or {}
    ok("no occluder on any of the game's glass (%d meshes) or on a cut mesh; none within 9 m of a lift's landing door or "
       "round its shaft (%d off there, %d zones)" % (_oglass373, OC373.get("lifts", 0), OC373.get("zones", 0)),
       not _obad373 and _oglass373 > 1000 and OC373.get("lifts", 0) > 1000 and OC373.get("zones", 0) >= 100, dict(_obad373))


print("== r17: the project's size")
_size = os.path.getsize(world_path)
ok("the project under NCWE Studio's 64 MiB (%d bytes, %.2f MiB)" % (_size, _size / 1048576.0), _size < 64 * 1048576)


R374 = L.get("r374") or {}
if R374.get("monitor_pics"):
    # r37.4 (the owner: "only a few tvs in admin dome are showing fix i want em all to show keep the performance low keep the
    # res low"): a picture on every sector screen of the monitoring wall -- one model, one material, one low-resolution sheet
    print("== r37.4: the monitoring wall's pictures (every sector screen shows)")
    MP374 = R374["monitor_pics"]
    try:
        _ids374 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(layout_path)), "..", "generator", "models",
                                              "ids.json"))).get("meshes") or {}
    except (OSError, ValueError):
        _ids374 = {}
    _id374 = _ids374.get("cp_monitor_wall_pics")
    _mp374 = [o_ for o_ in added.values() if o_.get("Name") == "monitoring wall pictures"]
    _sc374 = [s_ for s_ in ((L.get("r15") or {}).get("monitoring") or {}).get("screens", []) if not str(s_["id"]).startswith("CCTV")]
    ok("one model over the 94 sector screens (%d in the layout), NCWE's import, at the station's middle unturned, %d x %d "
       "pictures on a %d sheet" % (len(_sc374), MP374["tile"][0], MP374["tile"][1], MP374["sheet"]),
       len(_mp374) == 1 and _id374 and _mp374[0]["Mesh"]["Path"] == "ncwe\\custom\\%s\\%s.mesh" % (_id374, _id374)
       and MP374["screens"] == len(_sc374) == 94
       and max(abs(a_ - b_) for a_, b_ in zip(design(_mp374[0]["Transform"]["Position"]), MP374["origin"])) < 2e-3
       and abs(yaw_of(_mp374[0])) < 0.05 and MP374["tile"] == [256, 144], (len(_mp374), _id374))
    _cc374 = [o_ for o_ in added.values() if (o_.get("Name") or "").startswith("cctv ") and (o_.get("Name") or "").endswith(" picture")]
    _cbad374 = [o_["Name"] for o_ in _cc374
                if o_["Mesh"]["Path"] != "ncwe\\custom\\%s\\%s.mesh" % ((_ids374.get("cp_cctv_feed_%02d" % int(o_["Name"].split()[1])),) * 2)]
    ok("the CCTV pictures are r37.4's imports (no longer mirrored: models/uvcheck.py)", len(_cc374) == 12 and not _cbad374, _cbad374[:3])

# r39.1: every seat faces what it is for -- build5.py ends with r38's generator/fix_seats.py over every project it
# writes; fix_seats.py --check over all of them finds no seat to turn (a rebuild that skipped it would)
print("== r39.1: every seat faces what it is for (generator/fix_seats.py --check over every world project)")
import subprocess as _sp391
import tempfile as _tf391
_dir391 = os.path.dirname(os.path.abspath(world_path))
_stem391 = os.path.splitext(os.path.basename(world_path))[0]
_proj391 = [os.path.abspath(world_path)] + [os.path.join(_dir391, "%s_%s.ncwe" % (_stem391, s_))
                                            for s_ in ("casino", "lights", "skyport", "xmas", "ncart", "theater")]
_proj391 = [p_ for p_ in _proj391 if os.path.exists(p_)]
_tool391 = os.path.join(os.path.dirname(os.path.abspath(layout_path)), "..", "generator", "fix_seats.py")
_r391 = _sp391.run([sys.executable, _tool391, os.path.join(_tf391.gettempdir(), "cp_fix_seats_check"), "--check"] + _proj391,
                   capture_output=True, text=True)
_last391 = [l_ for l_ in (_r391.stdout or "").splitlines() if l_.startswith("seats turned:")]
ok("no seat to turn in the %d world projects (%s)" % (len(_proj391), _last391[-1] if _last391 else "no answer"),
   _r391.returncode == 0 and _last391 and _last391[-1].startswith("seats turned: 0 "),
   ((_r391.stdout or "")[-600:] + (_r391.stderr or "")[-600:]).strip())
ok("the seat check saw the station and its casino, NCART and opera projects (where the seats are)",
   all(os.path.join(_dir391, "%s%s.ncwe" % (_stem391, s_)) in _proj391 for s_ in ("", "_casino", "_ncart", "_theater")),
   [os.path.basename(p_) for p_ in _proj391])
# r41: the placement sweep (the owner, 2026-12-14: "fix misplaced things stuff like propers or art in the wall where it
# shouldnt be parts of the frame not aligning right around the palace"). generator/fix_placement.py measures everything
# against the wall module's real sheet (its local y = 0.2: NCWE's rays land there from both sides) and --check over
# every project finds nothing left to move; the layout carries what the sweep did.
print("== r41: nothing stands in, hangs off or pokes through a wall (generator/fix_placement.py --check over every world project)")
_tool41 = os.path.join(os.path.dirname(os.path.abspath(layout_path)), "..", "generator", "fix_placement.py")
_r41 = _sp391.run([sys.executable, _tool41, os.path.join(_tf391.gettempdir(), "cp_fix_placement_check"), "--check"] + _proj391,
                  capture_output=True, text=True)
_out41 = [l_ for l_ in (_r41.stdout or "").splitlines() if l_.startswith("fix_placement: ")]
ok("nothing to move in the %d world projects: no palm's crown in a wall, glass or ceiling, every painting and air "
   "conditioner on its wall (clear of the wall modules' rim rows), no kiosk, locker or screen in a wall, no mansion's "
   "stair through its party wall, no slab through a wall it meets edge-on (%s)" %
   (len(_proj391), _out41[-1] if _out41 else "no answer"),
   _r41.returncode == 0 and bool(_out41) and _out41[-1].endswith("check: nothing to move"),
   ((_r41.stdout or "")[-700:] + (_r41.stderr or "")[-700:]).strip())
_P41 = (L.get("r41") or {}).get("placement") or {}
_c41 = _P41.get("counts") or {}
ok("the sweep on record in the layout (r41.placement): %s -- palms fitted, things hung back on their wall, things pulled "
   "out of a wall, no staircase left to move, slabs cut back; no model left to swap (a build places the mansions' stair "
   "made again itself; the sweep run over r40's worlds swapped 35); the wall sheet at the module's y = %s" %
   (_c41, _P41.get("sheet_y")),
   _c41.get("models") in (0, 35) and _c41.get("palms", 0) >= 200 and _c41.get("hung", 0) >= 170 and _c41.get("sunk", 0) >= 18 and
   _c41.get("stairs") == 0 and _c41.get("slabs", 0) >= 800 and _P41.get("sheet_y") == 0.2, _P41)
# independent of the tool: the palms as they stand in the projects, the staircases' record
_palm41 = []
for p_ in _proj391:
    for o_ in _load(p_)["Changes"]["Added"].values():
        if (o_.get("Mesh") or {}).get("Path", "").endswith(("canary_palm_low.mesh", "fan_palm_low_a.mesh")):
            _palm41.append(o_["Transform"]["Scale"])
_small41 = [s_ for s_ in _palm41 if s_["X"] < 0.995]
ok("%d palms in the projects, %d of them fitted to their room (scaled down, never under 0.20, evenly)" %
   (len(_palm41), len(_small41)),
   len(_palm41) >= 400 and len(_small41) >= 200 and all(s_["X"] >= 0.2 - 1e-6 and s_["X"] == s_["Y"] == s_["Z"] for s_ in _small41),
   sorted(s_["X"] for s_ in _small41)[:4])
# the mansions' stair: the model made again (its steps and soffit stop 5 mm short of the party wall's sheet); measured
# here with the model's own points (generator/data/r41_points.json) against every party wall sheet beside it
_pts41 = (json.load(open(os.path.join(os.path.dirname(os.path.abspath(layout_path)), "..", "generator", "data", "r41_points.json")))
          .get("points") or {}).get("cp_stair_ph") or []
_fr41 = [o_ for o_ in added.values() if (o_.get("Name") or "").startswith("PH") and (o_.get("Name") or "").endswith(" stair frame (r37.2)")]
_pw41 = [o_ for o_ in added.values() if (o_.get("Name") or "").endswith(" party wall") and _is_ar_wall((o_.get("Mesh") or {}).get("Path"))]


def _yaw41(o_):
    r_ = o_["Transform"]["Rotation"]
    return 2.0 * math.atan2(r_["Z"], r_["W"])


_thru41, _n41 = [], 0
for f_ in _fr41:
    fp_, fy_ = f_["Transform"]["Position"], _yaw41(f_)
    cf_, sf_ = math.cos(fy_), math.sin(fy_)
    wp_ = [(fp_["X"] + cf_ * x_ - sf_ * y_, fp_["Y"] + sf_ * x_ + cf_ * y_, fp_["Z"] + z_) for x_, y_, z_ in _pts41]
    worst_ = 0.0
    for w_ in _pw41:
        p_, s_ = w_["Transform"]["Position"], w_["Transform"]["Scale"]
        if math.hypot(p_["X"] - fp_["X"], p_["Y"] - fp_["Y"]) > 16.0:
            continue
        wy_ = _yaw41(w_)
        cw_, sw_ = math.cos(wy_), math.sin(wy_)
        ys_ = []
        for x_, y_, z_ in wp_:
            dx_, dy_ = x_ - p_["X"], y_ - p_["Y"]
            lx_, ly_, lz_ = dx_ * cw_ + dy_ * sw_, -dx_ * sw_ + dy_ * cw_, z_ - p_["Z"]
            if -6.0 * s_["X"] <= lx_ <= 0.0 and 0.0 <= lz_ <= 4.0 * s_["Z"]:
                ys_.append(ly_ - 0.2 * s_["Y"])
        if ys_:
            _n41 += 1
            worst_ = max(worst_, min(max(max(ys_), 0.0), max(-min(ys_), 0.0)))
    if worst_ > 0.001:
        _thru41.append(((f_.get("Name") or "")[:4], round(worst_, 3)))
ok("the %d mansions' staircases are the model made again (%s: %d points), none of them through a party wall's sheet (%d "
   "sheet sections measured; the model before stood 0.18 m out of the wall in the mansion next door, its soffit 0.73 m)" %
   (len(_fr41), _ids372.get("cp_stair_ph"), len(_pts41), _n41),
   len(_fr41) == 35 and len(_pts41) > 300 and _n41 >= 35 * 4 and not _thru41 and _ids372.get("cp_stair_ph") != "cp_stair_ph_95c009"
   and all((o_.get("Mesh") or {}).get("Path") == _pth372("cp_stair_ph") for o_ in _fr41), _thru41[:4])
# r41: the table games looked over (the owner, 2026-12-14: "check over the casino games and get them looking right and
# working right some visually look bad"). What NCWE Studio measured on the game's tables is generator/data/r41_felts.json;
# the felts and every spot follow from it (models/m_layouts.py, build21_games.py).
print("== r41: the table games' felts fit their tables; every card, chip and marker has its place on them")
_F41 = _ML41.FELTS


def _in41(poly, x, y):
    return _ML41.inside(poly, x, y)


def _edge_dist41(poly, x, y):
    best = 9.0
    for i_ in range(len(poly)):
        (xa, ya), (xb, yb) = poly[i_], poly[(i_ + 1) % len(poly)]
        ex_, ey_ = xb - xa, yb - ya
        t = max(0.0, min(1.0, ((x - xa) * ex_ + (y - ya) * ey_) / max(1e-12, ex_ * ex_ + ey_ * ey_)))
        best = min(best, math.hypot(x - xa - t * ex_, y - ya - t * ey_))
    return best


_fit41 = {}
for k_ in ("bj_a", "bj_b"):
    out_, shape_ = _ML41.felt_outline(k_), _ML41.felt_shape(k_)
    uncovered = [p_ for p_ in out_ if not _in41(shape_, p_[0], p_[1]) and p_[1] > _F41[k_]["base_y"] + 0.001]
    over_ = max(_edge_dist41(out_, x_, y_) for x_, y_ in shape_ if y_ > _F41[k_]["base_y"] + 0.02)
    _fit41[k_] = (len(uncovered), round(over_ * 1000, 1), min(y_ for _x, y_ in shape_))
    base_, top_h = _ML41.insert_base(k_)
    _fit41[k_] += (round(base_ + top_h, 4), round(base_, 4))
ok("the card felts cover their tables' whole felt and stop on the rail's lip: table A %s, table B %s (old felt showing, mm "
   "onto the lip, the dealer's edge, the playing surface, the skirt's foot); the playing surface %.3f m clears the game's "
   "printed pads (%.3f) and the skirt's foot is under the old felt (A %.3f, B %.3f)" % (
       _fit41["bj_a"][:3], _fit41["bj_b"][:3], _ML41.INSERT_TOP, _F41["bj_b"]["pads_z"], _F41["bj_a"]["felt_z"], _F41["bj_b"]["felt_z"]),
   all(v_[0] == 0 and 2.0 <= v_[1] <= 12.0 and v_[2] > 0.0 and v_[3] == _ML41.INSERT_TOP for v_ in _fit41.values())
   and _ML41.INSERT_TOP >= max(_F41[k_]["pads_z"] for k_ in ("bj_a", "bj_b")) + 0.003
   and all(_fit41[k_][4] < _F41[k_]["felt_z"] - 0.01 for k_ in _fit41), _fit41)
_rb41 = _F41["roulette_board"]
_rs41, _rp41 = _ML41.ROULETTE["size"], _ML41.ROULETTE["plate"]
_rr41 = (_rp41[0] - _rs41[0] / 2, _rp41[0] + _rs41[0] / 2, _rp41[1] - _rs41[1] / 2, _rp41[1] + _rs41[1] / 2)
_cells41 = _ML41.roulette_cells()
ok("the roulette plate covers the table's glass board and no more than 6 mm round it (the board x %.3f..%.3f y %.3f..%.3f; "
   "the plate %.3f..%.3f, %.3f..%.3f; r21's lay 2.7 cm off and showed a blue strip), short of the wheel's bowl (x 0.47); "
   "every bet box is on the plate" % ((_rb41["x0"], _rb41["x1"], _rb41["y0"], _rb41["y1"]) + _rr41),
   _rr41[0] <= _rb41["x0"] and _rr41[1] >= _rb41["x1"] and _rr41[2] <= _rb41["y0"] and _rr41[3] >= _rb41["y1"]
   and max(_rb41["x0"] - _rr41[0], _rr41[1] - _rb41["x1"], _rb41["y0"] - _rr41[2], _rr41[3] - _rb41["y1"]) <= 0.0061
   and _rr41[1] < 0.47 and all(abs(c_[0]) <= _rs41[0] / 2 - 0.02 and abs(c_[2]) <= _rs41[0] / 2 - 0.02
                               and abs(c_[1]) <= _rs41[1] / 2 - 0.02 and abs(c_[3]) <= _rs41[1] / 2 - 0.02 for c_ in _cells41.values())
   and abs(KD["roulette"]["cells"]["n17"][0] - ((_cells41["n17"][0] + _cells41["n17"][2]) / 2 + _rp41[0])) < 0.0006, _rr41)
_CARD41 = (0.084, 0.12)
_bjbad = []
for letter_ in "ab":
    k_ = "bj_" + letter_
    kd_, B_ = KD[k_], _ML41.BLACKJACK[letter_]
    poly_ = _ML41.felt_outline(k_)
    if not (kd_["felt"] == kd_["print"] == kd_["chip_z"] == _ML41.INSERT_TOP and abs(kd_["card_z"] - _ML41.INSERT_TOP - 0.001) < 1e-9):
        _bjbad.append((k_, "heights", kd_["felt"], kd_["print"], kd_["card_z"], kd_["chip_z"]))
    for n_, (bet_, hand_, ins_, seat_) in enumerate(zip(kd_["bets"], kd_["hands"], kd_["insurance"], kd_["seats"])):
        if not _in41(poly_, bet_[0], bet_[1]) or _edge_dist41(poly_, bet_[0], bet_[1]) < _ML41.BJ_RING + 0.02:
            _bjbad.append((k_, n_ + 1, "bet circle at the edge", bet_))
        near_ = min(range(len(kd_["seats"])), key=lambda i_: math.hypot(kd_["seats"][i_]["x"] - bet_[0], kd_["seats"][i_]["y"] - bet_[1]))
        if near_ != n_ or math.hypot(seat_["x"] - bet_[0], seat_["y"] - bet_[1]) > 1.05:
            _bjbad.append((k_, n_ + 1, "bet not in front of its chair", bet_))
        if not _in41(poly_, ins_[0], ins_[1]):
            _bjbad.append((k_, n_ + 1, "insurance off the felt", ins_))
        for h_ in range(2):                      # two hands (a split) of five cards: every corner on the felt
            ox_, oy_ = _rot21(h_ * kd_["split_step"], 0.0, hand_["yaw"])
            for c_ in range(5):
                dx_, dy_ = _rot21(c_ * kd_["card_step"][0], c_ * kd_["card_step"][1], hand_["yaw"])
                for ax_, ay_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    rx_, ry_ = _rot21(ax_ * _CARD41[0] / 2, ay_ * _CARD41[1] / 2, hand_["yaw"])
                    if not _in41(poly_, hand_["x"] + ox_ + dx_ + rx_, hand_["y"] + oy_ + dy_ + ry_):
                        _bjbad.append((k_, n_ + 1, "a card over the edge", h_, c_))
        if math.hypot(hand_["x"] - bet_[0], hand_["y"] - bet_[1]) < _ML41.BJ_RING + _CARD41[1] / 2 + 0.01:
            _bjbad.append((k_, n_ + 1, "the cards on the bet circle"))
    for c_ in range(6):                           # the dealer's row
        for ax_ in (-1, 1):
            for ay_ in (-1, 1):
                if not _in41(poly_, kd_["dealer"]["x"] + kd_["dealer"]["step"] * c_ + ax_ * _CARD41[0] / 2, kd_["dealer"]["y"] + ay_ * _CARD41[1] / 2):
                    _bjbad.append((k_, "the dealer's cards over the edge", c_))
    for key_ in ("shoe", "rack"):
        if not _in41(poly_, kd_[key_][0], kd_[key_][1]):
            _bjbad.append((k_, key_ + " off the felt"))
ok("blackjack on the house's felt: four bet circles, each in front of its own chair and whole on the felt; a split's two "
   "hands of five cards, the insurance spots, the dealer's six cards, the shoe and the rack all on the felt; the cards clear "
   "of the circles; everything on the one playing surface (cards a millimetre over it)", not _bjbad, _bjbad[:5])
_kb41 = KD["baccarat"]
_bcbad = []
_poly_b = _ML41.felt_outline("bj_b")
if not (_kb41["felt"] == _kb41["print"] == _kb41["chip_z"] == _ML41.INSERT_TOP and abs(_kb41["card_z"] - _ML41.INSERT_TOP - 0.001) < 1e-9):
    _bcbad.append(("heights", _kb41["felt"], _kb41["card_z"], _kb41["chip_z"]))
for n_, bx_ in enumerate(_kb41["boxes"]):
    for key_, at_ in bx_.items():
        if not _in41(_poly_b, at_[0], at_[1]) or _edge_dist41(_poly_b, at_[0], at_[1]) < 0.03:
            _bcbad.append((n_ + 1, key_, at_))
for side_, at_ in _kb41["cards"].items():
    for dx_ in (-0.09 * 2 - 0.042, 0.10 + 0.06):
        if not _in41(_poly_b, at_[0] + dx_, at_[1] - 0.06) or not _in41(_poly_b, at_[0] + dx_, at_[1] + 0.06):
            _bcbad.append((side_, "cards over the edge", at_))
ok("baccarat on table B's whole felt: every station's boxes and pairs and the dealer's two hands on it, on the same playing "
   "surface as blackjack", not _bcbad, _bcbad[:5])
_tr41 = _F41["poker_tray"]


def _poker_ok41(x, y, margin):
    if math.hypot(max(0.0, abs(x) - 0.76), y) > 0.45 - margin:
        return False
    if y < _tr41["front_y"] + margin:
        t = min(1.0, max(0.0, (_tr41["front_y"] - y) / (_tr41["front_y"] - _tr41["back_y"])))
        if abs(x) < _tr41["half_w_front"] + (_tr41["half_w_back"] - _tr41["half_w_front"]) * t + margin:
            return False
    return True


_pkbad = []
for n_, sp_ in enumerate(KD["poker"]["seats"]):
    for k_ in (0, 1):                             # the two hole cards: every corner on the felt, clear of the tray
        dx_, dy_ = _rot21((k_ - 0.5) * 0.05, 0.0, sp_["card_yaw"])
        for ax_, ay_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            rx_, ry_ = _rot21(ax_ * _CARD41[0] / 2, ay_ * _CARD41[1] / 2, sp_["card_yaw"] + (k_ - 0.5) * 8)
            if not _poker_ok41(sp_["cards"][0] + dx_ + rx_, sp_["cards"][1] + dy_ + ry_, 0.0):
                _pkbad.append((n_ + 1, "cards", sp_["cards"]))
    for key_, rad_ in (("stack", 0.0215), ("bet", 0.0215), ("button", 0.0275)):
        if not _poker_ok41(sp_[key_][0], sp_[key_][1], rad_ + 0.005):
            _pkbad.append((n_ + 1, key_, sp_[key_]))
    for key_ in ("stack", "bet", "button"):       # and apart from one another
        for key2_ in ("stack", "bet", "button"):
            if key_ < key2_ and math.hypot(sp_[key_][0] - sp_[key2_][0], sp_[key_][1] - sp_[key2_][1]) < 0.05:
                _pkbad.append((n_ + 1, key_, key2_))
for key_ in ("pot", "deck"):
    if not _poker_ok41(KD["poker"][key_][0], KD["poker"][key_][1], 0.03):
        _pkbad.append((key_, KD["poker"][key_]))
for b_ in KD["poker"]["board"]:
    if not _poker_ok41(b_[0], b_[1], 0.06):
        _pkbad.append(("board", b_))
ok("poker: every seat's cards, stack, bet and button lie on the felt, clear of the dealer's tray (it stands %.0f cm into the "
   "felt at the notch; before, the two seats beside the dealer had their cards under its corners, a stack and a button under "
   "it and another stack on the rail); so do the pot, the deck and the board" % ((0.45 + _tr41["front_y"]) * 100), not _pkbad,
   list(dict.fromkeys(_pkbad))[:6])

print("== r41: the clothing stores and the clothing spots")
# the owner (2026-12-14): "also add proper clothing rooms and clothing stores in free space in palace" (build41_shops.py)
_CL41 = (L.get("r41") or {}).get("clothing") or {}
_IDS41 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator", "models", "ids.json")))["meshes"]


def _lib41(key):
    cid = _IDS41.get(key, key + "_000000")
    return "ncwe\\custom\\%s\\%s.mesh" % (cid, cid)


_st41 = _CL41.get("stores") or []
ok("two clothing stores in the layout: Atelier Crystal (the Galleria) and Maison Orbitale (the Grand Hotel's lobby)",
   [s_["name"] for s_ in _st41] == ["Atelier Crystal", "Maison Orbitale"], [s_.get("name") for s_ in _st41])
_want41 = {"pavilion": 1, "sign": 1, "plinth": 8, "mannequin": 8, "clothes rail": 4, "clothes on the rail": 36,
           "display table": 2, "folded clothes": 22, "cash desk": 1, "fitting room": 3, "standing mirror": 2}
_bad41 = []
for s_ in _st41:
    got_ = collections.Counter(o["Name"][len(s_["name"]) + 1:] for o in c_added.values() if o["Name"].startswith(s_["name"] + " "))
    if dict(got_) != _want41:
        _bad41.append((s_["name"], dict(got_)))
    lamps_ = sum(1 for e in c_elements.values() if e["Name"] == s_["name"] + " lamp")
    cols_ = sum(1 for c in c_collisions.values() if c["Name"].startswith(s_["name"] + " "))
    if lamps_ != 6 or cols_ < 30:
        _bad41.append((s_["name"], "lamps", lamps_, "collisions", cols_))
    if any(o["Name"].startswith(s_["name"] + " ") for o in list(added.values()) + list(n_added.values()) + list(s_added.values())):
        _bad41.append((s_["name"], "outside the casino's project"))
ok("each store (in the casino's project): its pavilion and sign, 8 mannequins on plinths, 4 clothes rails with 36 garments, "
   "2 display tables with 22 folded clothes, the cash desk, 3 fitting rooms, 2 mirrors, 6 lamps, 30+ collision boxes",
   not _bad41 and len(_st41) == 2, _bad41[:4])
_sov41 = []
for s_ in _st41:
    cs_ = [(_obb2(c_), c_["Name"]) for c_ in c_collisions.values() if c_["Name"].startswith(s_["name"] + " ")]
    for i_ in range(len(cs_)):
        for j_ in range(i_ + 1, len(cs_)):
            if _overlap2(cs_[i_][0], cs_[j_][0]):
                _sov41.append((cs_[i_][1], cs_[j_][1]))
    kinds_ = collections.Counter(c_["Name"][len(s_["name"]) + 1:] for c_ in c_collisions.values() if c_["Name"].startswith(s_["name"] + " "))
    want_ = {"plinth collision": 8, "clothes rail collision": 4, "display table collision": 2, "cash desk collision": 1,
             "fitting room bench collision": 3, "fitting room wall collision": 4, "standing mirror collision": 2,
             "back wall collision": 1, "end collision": 2, "front collision": 2, "over the door collision": 1, "roof collision": 1,
             "floor collision": 1}
    if s_["id"] == "atelier":
        want_["gap to the wall collision"] = 1
    if dict(kinds_) != want_:
        _sov41.append((s_["name"], dict(kinds_)))
ok("each store solid: its walls, front, roof and floor step, and every piece in it (plinths, rails, tables, the cash desk, the "
   "fitting rooms' walls and benches, the mirrors) a box -- no two of them in each other (they only meet)", not _sov41, _sov41[:4])
_pv41 = [o for o in c_added.values() if o["Name"].endswith(" pavilion") and o["Name"][:-9] in [s_["name"] for s_ in _st41]]
_okp41 = len(_pv41) == 2 and all(o["Mesh"]["Path"] == _lib41("cp_boutique_shell") for o in _pv41)
for s_ in _st41:
    o_ = next((o for o in _pv41 if o["Name"] == s_["name"] + " pavilion"), None)
    if o_ is None or math.dist(design(o_["Transform"]["Position"]), s_["origin"]) > 0.01 or abs(((yaw_of(o_) - s_["yaw"] + 180) % 360) - 180) > 0.05:
        _okp41 = False
ok("the pavilions are the library's cp_boutique_shell (models/ids.json), each where the layout says (its front's middle, its yaw)",
   _okp41)
_lib_used41 = {o["Mesh"]["Path"] for o in c_added.values() if o["Mesh"]["Path"].startswith("ncwe\\custom\\cp_boutique_")}
ok("every boutique model placed is in NCWE Studio's library list (no stand-in id)",
   _lib_used41 and all(not p_.endswith("_000000.mesh") and any(p_ == _lib41(k_) for k_ in _IDS41 if k_.startswith("cp_boutique_"))
                       for p_ in _lib_used41), sorted(_lib_used41))
# the free space: inside each pavilion's box nothing of any project but the store's own and the hall's floor
_in41 = []
for s_ in _st41:
    ox_, oy_, oz_ = s_["origin"]
    a_ = math.radians(s_["yaw"])
    for nm_, tbl_ in (("main", added), ("casino", c_added), ("ncart", n_added), ("skyport", s_added), ("theater", t_added)):
        for o in tbl_.values():
            if o["Name"].startswith(s_["name"] + " ") or "floor" in o["Name"]:
                continue
            x_, y_, z_ = design(o["Transform"]["Position"])
            dx_, dy_ = x_ - ox_, y_ - oy_
            lx_, ly_ = dx_ * math.cos(a_) + dy_ * math.sin(a_), -dx_ * math.sin(a_) + dy_ * math.cos(a_)
            if abs(lx_) <= s_["size"][0] / 2 + 0.2 and -0.2 <= ly_ <= s_["size"][1] + 0.2 and oz_ - 0.1 <= z_ <= oz_ + s_["size"][2]:
                _in41.append((s_["id"], nm_, o["Name"], round(lx_, 2), round(ly_, 2)))
ok("nothing else stands inside a store (no object of any project in its 14 x 8 x 3.6 m but the hall's floor)", not _in41, _in41[:6])
# what had to go: the painting behind the Atelier (and its record), the TV pole behind the Maison
_gone41 = (_CL41.get("taken_down") or [])
_g41 = ((L.get("r16") or {}).get("decor") or {}).get("galleria") or {}
_hung41 = _g41.get("hung") or []
_at41 = next((s_ for s_ in _st41 if s_["id"] == "atelier"), None)


def _behind41(x, y):
    """Is a point on the stretch of the Galleria's outer wall behind the Atelier (its frame: within its length, 0..2 m behind)?"""
    a_ = math.radians(_at41["yaw"])
    dx_, dy_ = x - _at41["origin"][0], y - _at41["origin"][1]
    lx_, ly_ = dx_ * math.cos(a_) + dy_ * math.sin(a_), -dx_ * math.sin(a_) + dy_ * math.cos(a_)
    return abs(lx_) <= _at41["size"][0] / 2 + 0.4 and _at41["size"][1] - 0.5 <= ly_ <= _at41["size"][1] + 2.0


_left41 = [o for o in added.values() if o["Name"].startswith("W2 Galleria painting") and _at41 and
           _behind41(*design(o["Transform"]["Position"])[:2])]
ok("taken down where a store's back now is: the Galleria's painting behind the Atelier with its frame (none left there; the "
   "gallery's record agrees: %d hung, none behind the store) and the TV pole behind the Maison" % len(_hung41),
   sorted({(g_["store"], g_["name"]) for g_ in _gone41}) == [("atelier", "W2 Galleria painting"), ("atelier", "W2 Galleria painting frame"),
                                                           ("maison", "U6 tv pole collision"), ("maison", "U6 tv pole tv frame a"),
                                                           ("maison", "U6 tv pole tv stand base"), ("maison", "U6 tv pole tv stand mount")]
   and not _left41 and len(_hung41) == _g41.get("paintings") and not any(_behind41(h_[0], h_[1]) for h_ in _hung41),
   (_gone41, [o["Name"] for o in _left41]))
# the clothing spots: the stores' fitting rooms, the changing room, the staff lockers, a master wardrobe in every home
_sp41 = _CL41.get("spots") or []
_kinds41 = collections.Counter(s_["kind"] for s_ in _sp41)
_homes41 = sorted(m_["id"] for m_ in ((L.get("penthouses") or {}).get("mansions") or [])) + sorted(
    h_["id"] for h_ in ((L.get("r15") or {}).get("residences") or {}).get("homes") or [])
ok("47 clothing spots: 2 stores' fitting rooms, the Resort & Spa's changing room, the staff lockers, and %d homes' master wardrobes "
   "(every penthouse and staff residence)" % _kinds41.get("home", 0),
   len(_sp41) == 47 and _kinds41 == {"store": 2, "changing": 1, "staff": 1, "home": 43} and len({s_["key"] for s_ in _sp41}) == 47
   and sorted(s_["label"].split(" ")[0] for s_ in _sp41 if s_["kind"] == "home") == sorted(_homes41), dict(_kinds41))
# each home spot stands in front of its master wardrobes, 1.2 m into the suite, clear of every piece of furniture's pivot
_far41 = []
for s_ in _sp41:
    if s_["kind"] != "home":
        continue
    sid_ = s_["label"].split(" ")[0]
    ws_ = [design(o["Transform"]["Position"]) for o in added.values() if o["Name"] == sid_ + " wardrobe"]
    near_ = min((math.hypot(w_[0] - s_["x"], w_[1] - s_["y"]) for w_ in ws_), default=99.0)
    if not (1.15 <= near_ <= 1.6) or not any(abs(w_[2] - s_["z"]) < 0.01 for w_ in ws_):
        _far41.append((s_["key"], round(near_, 2)))
ok("every home's spot is 1.2 m in front of its master wardrobes, on their floor", not _far41, _far41[:4])
# r41: the side bedrooms' wardrobes stood on the master suite's side of the party wall, half inside the suite's second
# wardrobe (0.48 m), most with their doors to the wall: now each is in its bedroom, 0.42 m off the wall, its doors to the room
_WH41 = (0.691, 0.383)                           # the wardrobe's half footprint (rich_asian_wardrobe_01_a: 1.382 x 0.765 m)


def _wbox41(o):
    x_, y_, _z = design(o["Transform"]["Position"])
    a_ = math.radians(yaw_of(o))
    return (x_, y_, (math.cos(a_), math.sin(a_)), (-math.sin(a_), math.cos(a_)))


def _wover41(A_, B_, tol=0.01):
    d_ = (B_[0] - A_[0], B_[1] - A_[1])
    for ax in (A_[2], A_[3], B_[2], B_[3]):
        ra = _WH41[0] * abs(A_[2][0] * ax[0] + A_[2][1] * ax[1]) + _WH41[1] * abs(A_[3][0] * ax[0] + A_[3][1] * ax[1])
        rb = _WH41[0] * abs(B_[2][0] * ax[0] + B_[2][1] * ax[1]) + _WH41[1] * abs(B_[3][0] * ax[0] + B_[3][1] * ax[1])
        if abs(d_[0] * ax[0] + d_[1] * ax[1]) >= ra + rb - tol:
            return False
    return True


_byh41 = collections.defaultdict(list)
for o in added.values():
    if o["Name"].endswith(" wardrobe") and o["Name"][:2] in ("PH", "SR"):
        _byh41[o["Name"][:-9]].append(_wbox41(o))
_in_w41 = [h_ for h_, ws_ in _byh41.items() for i_ in range(len(ws_)) for j_ in range(i_ + 1, len(ws_)) if _wover41(ws_[i_], ws_[j_])]
ok("no wardrobe in any home stands in another (43 homes, 4 each; each bedroom's had stood half inside the suite's second one)",
   len(_byh41) == 43 and all(len(ws_) == 4 for ws_ in _byh41.values()) and not _in_w41, sorted(set(_in_w41))[:6])

# ================================================================================================ r44
# A player (2026-12-31): "Add airport-style moving walkways", "Fix sofa seating alignment / clipping", "Improve architectural models and
# textures": the walkways, the seats, the designed walls (the finished station outside: "station cut-out", above).
print("== r44: the moving walkways")
R44 = L.get("r44") or {}
_ww44 = (R44.get("walkways") or {}).get("list") or []
ok("ten of them, %d m of belt" % (2 * sum(w_["length"] for w_ in _ww44)), len(_ww44) == 10 and all(150 < w_["length"] < 400 for w_ in _ww44))
_wbad44, _wlane44 = [], []
for w_ in _ww44:
    (ax_, ay_, az_), (dx_, dy_), n_ = w_["a"], w_["d"], int(w_["length"])
    for k_ in range(-2, n_ + 3):
        pt_ = lambda t: (ax_ + dx_ * k_ + dy_ * t, ay_ + dy_ * k_ - dx_ * t, az_)                            # noqa: E731
        for t_ in (-1.25, -0.82, -0.4, 0.4, 0.82, 1.25):
            q_ = pt_(t_)
            if not floor_under(q_):
                _wbad44.append((w_["id"], k_, t_, "no floor"))
            for h_ in (0.3, 1.0, 1.7):
                b_ = blocked((q_[0], q_[1], q_[2] + h_))
                if b_:
                    _wbad44.append((w_["id"], k_, t_, b_[:1]))
        if 0 <= k_ <= n_ and not any(floor_under(pt_(t_)) and not blocked((*pt_(t_)[:2], az_ + 1.0)) for t_ in (-2.6, 2.6)):
            _wlane44.append((w_["id"], k_))
ok("a floor under every belt, nothing in a rider's way from two metres before it to two metres after it (every metre, both belts, three heights)",
   not _wbad44, _wbad44[:4])
ok("beside every walkway one can still walk, all along it", not _wlane44, _wlane44[:4])
_hum44 = [o_ for o_ in s_elements.values() if (o_.get("Name") or "").startswith("walkway ") and o_["Name"].endswith(" hum")]
ok("they hum: one of the game's own soft machine sounds every 30 m (%d)" % len(_hum44), len(_hum44) >= 80 and
   all(o_["Properties"].get("SoundEvent") == "dev_fan_factory_17_jet_med_quiet" for o_ in _hum44), _hum44[:1])

print("== r44: the cinema")
_cin44 = [o_ for o_ in t_added.values() if o_.get("Name") == "cinema seat"]
_rc44 = (R44.get("cinema") or {})
ok("%d of the game's own cinema seats in 15 rows, no sofa left among them" % len(_cin44), len(_cin44) == _rc44.get("seats") >= 1100 and
   len(_rc44.get("rows") or []) == 30 and all(o_["Mesh"]["Path"] == _rc44["mesh"] for o_ in _cin44) and
   not any(o_.get("Name") == "cinema seat" for o_ in added.values()))
_scr44 = [design(o_["Transform"]["Position"]) for o_ in added.values() if o_.get("Name") == "CINEMA SCREEN 150ft"]
_cb44, _boxes44 = [], []
for o_ in _cin44:
    x_, y_, z_ = design(o_["Transform"]["Position"])
    a_ = math.radians(yaw_of(o_))
    r_, f_ = (math.cos(a_), math.sin(a_)), (-math.sin(a_), math.cos(a_))
    _boxes44.append((x_, y_, z_, r_, f_))
    row_ = round((PF1 - 0.45 - z_) / 0.45)
    for u_, v_ in ((-0.472, -0.723), (0.472, -0.723), (-0.472, 0.377), (0.472, 0.377)):
        rr_ = math.hypot(x_ + u_ * r_[0] + v_ * f_[0] - CX, y_ + u_ * r_[1] + v_ * f_[1] - CY)
        if not 229.0 + row_ * 1.6 <= rr_ <= 230.62 + row_ * 1.6:
            _cb44.append(("out of its row", row_, round(rr_, 2)))


def _meet44(p_, q_, slack=0.01):
    d_ = (q_[0] - p_[0], q_[1] - p_[1])
    c_ = (d_[0] - 0.173 * (q_[4][0] - p_[4][0]), d_[1] - 0.173 * (q_[4][1] - p_[4][1]))               # (the seat's middle lies behind its pivot)
    for ax in (p_[3], p_[4], q_[3], q_[4]):
        rr_ = sum(0.472 * abs(b_[3][0] * ax[0] + b_[3][1] * ax[1]) + 0.55 * abs(b_[4][0] * ax[0] + b_[4][1] * ax[1]) for b_ in (p_, q_))
        if abs(c_[0] * ax[0] + c_[1] * ax[1]) >= rr_ - slack:
            return False
    return True


_cell44 = collections.defaultdict(list)
for i_, b_ in enumerate(_boxes44):
    _cell44[(int(b_[0] // 2), int(b_[1] // 2))].append(i_)
_cm44 = [(i_, j_) for (cx_, cy_), v_ in _cell44.items() for i_ in v_ for ex_ in (-1, 0, 1) for ey_ in (-1, 0, 1) for j_ in _cell44.get((cx_ + ex_, cy_ + ey_), ())
         if j_ > i_ and abs(_boxes44[i_][2] - _boxes44[j_][2]) < 1.0 and _meet44(_boxes44[i_], _boxes44[j_])]
ok("every one within its own row, clear of the step behind it and the edge before it; none touches another", not _cb44 and not _cm44, (_cb44[:3], len(_cm44)))
# (the screen's mesh is stretched: its middle is where the seats look)
_look44 = [(b_[0] + b_[4][0] * t_, b_[1] + b_[4][1] * t_) for b_ in _boxes44[:: max(1, len(_boxes44) // 60)] for t_ in (0.0, 30.0)]
_xs44 = []
for k_ in range(0, len(_look44) - 2, 2):
    (x1_, y1_), (x2_, y2_), (x3_, y3_), (x4_, y4_) = _look44[k_], _look44[k_ + 1], _look44[0], _look44[1]
    den_ = (x1_ - x2_) * (y3_ - y4_) - (y1_ - y2_) * (x3_ - x4_)
    if k_ and abs(den_) > 60.0:
        t_ = ((x1_ - x3_) * (y3_ - y4_) - (y1_ - y3_) * (x3_ - x4_)) / den_
        _xs44.append((x1_ + t_ * (x2_ - x1_), y1_ + t_ * (y2_ - y1_)))
ok("every one faces the middle of the screen (the ways they face all meet in one point, %.1f m before the outer wall)" % (
    270.0 - math.hypot(_xs44[0][0] - CX, _xs44[0][1] - CY) if _xs44 else -1), len(_xs44) > 10 and len(_scr44) == 1 and
   all(math.hypot(x_ - _xs44[0][0], y_ - _xs44[0][1]) < 0.6 for x_, y_ in _xs44) and abs(_xs44[0][0] - CX) < 0.6, _xs44[:3])

print("== r44: the seats")
_S44 = json.load(open(os.path.join(_GEN44, "data", "r44_seats.json")))
_so44 = R44.get("sofas") or {}
_mesh44 = collections.defaultdict(list)
for a_ in (added, c_added, s_added, n_added, t_added):
    for o_ in a_.values():
        m_ = ((o_.get("Mesh") or {}).get("Path") or "").split("\\")[-1]
        if m_ in _S44:
            q_ = design(o_["Transform"]["Position"])
            _mesh44[(int(q_[0] // 1), int(q_[1] // 1))].append((m_, q_, yaw_of(o_) % 360.0, o_["Name"]))
_sb44, _in44, _np44 = [], [], 0
for x_, y_, z_, yaw_, k_ in _so44.get("list") or []:
    kind_ = _so44["kinds"][k_ - 1]
    near_ = [m_ for dx_ in (-1, 0, 1) for dy_ in (-1, 0, 1) for m_ in _mesh44.get((int(x_ // 1) + dx_, int(y_ // 1) + dy_), ())
             if m_[0] == kind_["mesh"] and math.hypot(m_[1][0] - x_, m_[1][1] - y_) < 0.01 and abs(m_[1][2] - z_) < 0.01 and abs((m_[2] - yaw_ + 180) % 360 - 180) < 0.2]
    if not near_ or kind_["at"] != _S44[kind_["mesh"]]["at"]:
        _sb44.append((x_, y_, z_, kind_["name"]))
        continue
    a_ = math.radians(yaw_)
    for u_, v_ in kind_["at"]:
        _np44 += 1
        px_, py_ = x_ + u_ * math.cos(a_) - v_ * math.sin(a_), y_ + u_ * math.sin(a_) + v_ * math.cos(a_)
        # the sitter's body: over the seat, before the back; nothing solid in it but the seat under it
        fx_ = (kind_["face"][0] * math.cos(a_) - kind_["face"][1] * math.sin(a_), kind_["face"][0] * math.sin(a_) + kind_["face"][1] * math.cos(a_))
        for back_, h_ in ((0.05, 0.62), (0.15, 0.95), (0.15, 1.2)):
            q_ = (px_ - fx_[0] * back_, py_ - fx_[1] * back_, z_ + h_)
            b_ = [c_["Name"] for c_ in hits(q_) + hits_c(q_) + hits_n(q_)]
            if b_:
                _in44.append((near_[0][3], b_[:1], h_))
ok("%d sofas, armchairs and cinema seats to sit on, each where its model stands" % len(_so44.get("list") or []), len(_so44.get("list") or []) > 2500 and not _sb44,
   (len(_sb44), _sb44[:3]))
ok("%d places on them, each at its seat's front edge, a body's room over every one" % _np44, _np44 > 4000 and len(_in44) <= 0.01 * 3 * _np44,
   (len(_in44), collections.Counter((a_, b_[0]) for a_, b_, _h in _in44).most_common(6)))

print("== r44: the designed walls")
_raw44 = {}
for f_ in sorted(set(WALLS44["gone"]) | {"crystal_palace_skyport.ncwe"}):
    _raw44[f_] = json.loads(open(os.path.join(os.path.dirname(os.path.abspath(world_path)), f_), "rb").read().decode("utf-8-sig"))["Changes"]["Added"]
    _unfit(f_, _raw44[f_])
_sk44 = _raw44["crystal_palace_skyport.ncwe"]
_still44 = [o_["Id"] for f_, v_ in WALLS44["gone"].items() for o_ in v_ if o_["Id"] in _raw44[f_]]
ok("%d walls of our own (%d models) in the Sky Port's project; the %d modules they stand for are gone from theirs" % (
    len(WALLS44["up"]), len(WALLS44["models"]), sum(len(v_) for v_ in WALLS44["gone"].values())),
   len(WALLS44["up"]) > 4000 and all(u_["id"] in _sk44 and _sk44[u_["id"]]["Mesh"]["Path"] == "ncwe\\custom\\%s\\%s.mesh" % (u_["model"], u_["model"])
                                     and u_["model"] in WALLS44["models"] for u_ in WALLS44["up"]) and not _still44, _still44[:3])
_wc44 = collections.defaultdict(list)
for u_ in WALLS44["up"]:
    if u_["how"] != "inset":
        continue
    t_ = _sk44[u_["id"]]["Transform"]
    a_ = 2.0 * math.atan2(t_["Rotation"].get("Z", 0.0), t_["Rotation"].get("W", 1.0))
    q_ = (t_["Position"]["X"], t_["Position"]["Y"], t_["Position"]["Z"], math.cos(a_), math.sin(a_), u_["w"])
    for k_ in {(int((q_[0] - q_[3] * s_) // 20), int((q_[1] - q_[4] * s_) // 20)) for s_ in [u_["w"]] + [10.0 * i_ for i_ in range(int(u_["w"] // 10) + 1)]}:
        _wc44[k_].append(q_)
_gap44 = []
for v_ in WALLS44["gone"].values():
    for o_ in v_:
        t_ = o_["Transform"]
        a_ = 2.0 * math.atan2(t_["Rotation"].get("Z", 0.0), t_["Rotation"].get("W", 1.0))
        sx_ = abs(t_["Scale"]["X"]) if isinstance(t_.get("Scale"), dict) else 1.0
        mx_, my_, mz_ = t_["Position"]["X"] - math.cos(a_) * 3.0 * sx_, t_["Position"]["Y"] - math.sin(a_) * 3.0 * sx_, t_["Position"]["Z"]
        cover_ = False
        for i_ in (-1, 0, 1):
            for j_ in (-1, 0, 1):
                for q_ in _wc44.get((int(mx_ // 20) + i_, int(my_ // 20) + j_), ()):
                    along_ = -((mx_ - q_[0]) * q_[3] + (my_ - q_[1]) * q_[4])
                    off_ = -(mx_ - q_[0]) * q_[4] + (my_ - q_[1]) * q_[3]
                    if -0.05 <= along_ <= q_[5] + 0.05 and abs(off_) < 0.03 and q_[2] - 0.05 <= mz_ + 0.05 and abs(q_[3] - math.cos(a_)) < 0.02:
                        cover_ = True
        if not cover_:
            _gap44.append((o_["Name"], round(mx_ - SX, 1), round(my_ - SY, 1), round(mz_ - SZ, 1)))
ok("where a module went, a designed wall stands in its plane", not _gap44, (len(_gap44), _gap44[:3]))
print("== r44: walls back to back")
sys.path[:0] = [_GEN44, os.path.join(_GEN44, "models")]
import numpy as _np  # noqa: E402
import build44_walls as _BW44  # noqa: E402
_dir44 = os.path.dirname(os.path.abspath(world_path))
_ms44, _moved44, _thin44 = [], [], 0
for f_ in sorted(f_ for f_ in os.listdir(_dir44) if f_.endswith(".ncwe")):
    r_ = _raw44.get(f_)
    if r_ is None:
        r_ = _raw44[f_] = json.loads(open(os.path.join(_dir44, f_), "rb").read().decode("utf-8-sig"))["Changes"]["Added"]
        _unfit(f_, r_)
    was_ = {o_["Id"]: o_["Transform"] for o_ in WALLS44.get("thin", {}).get(f_, [])}
    for i_, o_ in r_.items():
        m_ = (o_.get("Mesh") or {}).get("Path", "").split("\\")[-1].lower()
        if m_ not in _BW44.MODULE:
            continue
        t_ = o_["Transform"]
        X_, Y_, Z_ = _BW44.axes(t_["Rotation"])
        if Z_[2] < 0.9999 or min(t_["Scale"].values()) <= 0:
            continue
        P_ = _np.array([t_["Position"][k_] for k_ in "XYZ"], float)
        F_ = P_ + Y_ * 0.2016 * t_["Scale"]["Y"]
        if i_ in was_:
            _thin44 += 1
            q_ = was_[i_]
            Q_ = _np.array([q_["Position"][k_] for k_ in "XYZ"], float) + _BW44.axes(q_["Rotation"])[1] * 0.2016 * q_["Scale"]["Y"]
            if abs((Q_ - F_) @ Y_) > 0.001 or 0.2016 * t_["Scale"]["Y"] > 0.011:
                _moved44.append((o_["Name"], round(float((Q_ - F_) @ Y_), 4)))
        _ms44.append((o_["Name"], P_, X_, Y_, t_["Scale"]["X"] * _BW44.MODULE[m_][0], t_["Scale"]["Z"] * _BW44.MODULE[m_][1], F_, 0.2016 * t_["Scale"]["Y"]))
_cl44 = collections.defaultdict(list)
for k_, m_ in enumerate(_ms44):
    c_ = m_[1] - m_[2] * m_[4] / 2 + _np.array([0, 0, m_[5] / 2])
    _cl44[tuple(_np.floor(c_ / 9.0).astype(int))].append(k_)
_blade44 = []
for (a_, b_, e_), v_ in _cl44.items():
    for k_ in v_:
        n_, P_, X_, Y_, L_, H_, F_, D_ = _ms44[k_]
        if D_ < 0.011:
            continue                                         # (its edges stand 8 mm out at most)
        for j_ in (j_ for da_ in (-1, 0, 1) for db_ in (-1, 0, 1) for de_ in (-1, 0, 1) for j_ in _cl44.get((a_ + da_, b_ + db_, e_ + de_), ())):
            q_ = _ms44[j_]
            if q_[3] @ Y_ > -0.9995 or abs((q_[6] - F_) @ Y_) > 0.012:
                continue
            u_ = (q_[1] - P_) @ X_
            if min(u_ + q_[4], 0.0) - max(u_, -L_) > 0.02 and min(q_[1][2] + q_[5], P_[2] + H_) - max(q_[1][2], P_[2]) > 0.02:
                _blade44.append((n_, q_[0], P_.round(1).tolist()))
                break
ok("no wall module's edge stands out of the wall at its back: %d pressed flat, their faces where they were" % _thin44, _thin44 > 7000 and not _moved44 and not _blade44,
   (len(_moved44), _moved44[:3], len(_blade44), _blade44[:3]))

print("== r44: moss all round the Terrarium")
import build44_moss as _BM44  # noqa: E402
import m_moss as _MM44  # noqa: E402
_m44 = L["r44"]["moss"]
_mo44 = collections.defaultdict(list)
for o_ in _sk44.values():
    if (o_.get("Name") or "").startswith("terrarium moss"):
        _mo44[o_["Name"][15:]].append(o_)
ok("the moss is in the Sky Port's project: %d pieces of ground, %d of living wall, %d tufts, %d ferns in the troughs" % tuple(len(_mo44[k_]) for k_ in ("ground", "wall", "tuft", "fern")),
   len(_mo44["ground"]) == _m44["ground"] == 18 and len(_mo44["wall"]) == _m44["wall"] == 35 and len(_mo44["tuft"]) == _m44["tufts"] > 500 and len(_mo44["fern"]) == _m44["ferns"] > 150)
_want44 = {"ncwe\\custom\\%s\\%s.mesh" % (i_, i_) for i_ in _m44["models"].values()}
_have44 = {o_["Mesh"]["Path"] for k_ in ("ground", "wall") for o_ in _mo44[k_]}
ok("every model of it (%d) is hung up, and no other" % len(_want44), _want44 == _have44, (sorted(_want44 - _have44)[:2], sorted(_have44 - _want44)[:2]))
_g44 = _BM44.garden(L)
_fl44 = L["r23"]["wildlife"]["floor"]
_caps44 = json.load(open(os.path.join(_GEN44, "data", "r44_moss.json")))["caps"]
_walk44, _way44, _pond44, _bare44, _up44, _high44 = [], [], [], 0, 0, 0.0
for k_ in range(18):
    mid_ = -30.0 + 1.5 * (k_ + 0.5)
    o_, t_ = _np.array(_MM44.ring(mid_, 1.0)), _np.array([-math.sin(math.radians(mid_)), math.cos(math.radians(mid_))])
    m_ = _MM44.ground(k_, _g44, [])
    assert _MM44.item(_MM44.ground(k_, _g44, [c_ for c_ in _caps44 if mid_ - 0.75 <= math.degrees(math.atan2(c_["y"], c_["x"])) < mid_ + 0.75])).id == _m44["models"][m_.name], m_.name
    V_ = _np.concatenate([_np.concatenate(p_[0]) for p_ in m_.parts.values()])
    xy_ = 424.5 * o_ + V_[:, :1] * t_ - V_[:, 1:2] * o_
    r_, th_ = _np.hypot(xy_[:, 0], xy_[:, 1]), _np.degrees(_np.arctan2(xy_[:, 1], xy_[:, 0]))
    z_ = V_[:, 2]
    _high44 = max(_high44, float(z_.max()))
    b_ = (_np.minimum(r_ - 421.5, 427.5 - r_) > 0.25) & (z_ > 0.0)
    _walk44 += [(k_, round(float(v_), 2)) for v_ in r_[b_][:2]]
    w_ = _g44.way(xy_[:, 0], xy_[:, 1])
    b_ = (w_ < 0.12) & (z_ > 0.03)
    _way44 += [(k_, round(float(v_), 3)) for v_ in z_[b_][:2]]
    pd_ = _g44.rims(th_, r_)[0]
    b_ = (pd_ < -0.45) & (z_ > -0.05)
    _pond44 += [(k_, round(float(v_), 2)) for v_ in pd_[b_][:2]]
ok("the carpet keeps off the walk (a hand's breadth over its boards' edge), and is thin where the animals go (3 cm at most)", not _walk44 and not _way44, (_walk44[:3], _way44[:3]))
ok("...and off the ponds (their banks' moss reaches 45 cm at most); nowhere higher than half a metre (%.2f m)" % _high44, not _pond44 and _high44 < 0.55, _pond44[:3])
_th44, _r44 = _np.meshgrid(_np.arange(-29.9, -3.05, 0.1), _np.r_[_np.arange(412.5, 421.4, 0.3), _np.arange(427.7, 436.6, 0.3)])
_pd44, _, _ = _g44.rims(_th44, _r44)
_h44 = _g44.height(_th44, _r44)
ok("the gardens' floor is under moss everywhere on land (%d places looked at)" % int((_pd44 > 0.4).sum()), bool((_h44[_pd44 > 0.4] > 0.008).all()), float(_h44[_pd44 > 0.4].min()))
# the living walls: what hangs on them keeps its place
_b44 = []
_A44 = _np.array([L["ring_center_design"][0], L["ring_center_design"][1]])
_gr44, _sp44 = _BM44.on_the_wall([o_ for f_ in ("crystal_palace.ncwe", "crystal_palace_lights.ncwe") for o_ in _raw44[f_].values() if (o_.get("Name") or "").startswith(("terrarium outer wall", "palace speaker"))],
                                 (_A44[0] + SX, _A44[1] + SY), _fl44 + SZ)
for o_ in _mo44["tuft"] + _mo44["fern"]:
    q_ = _np.array([o_["Transform"]["Position"][k_] for k_ in "XYZ"]) - (_A44[0] + SX, _A44[1] + SY, _fl44 + SZ)
    r_, th_ = math.hypot(q_[0], q_[1]), math.degrees(math.atan2(q_[1], q_[0]))
    if r_ < 436.0 or q_[2] < 0.5:
        if q_[2] < 0.5 and 421.5 < r_ < 427.5:
            _b44.append(("on the walk", round(th_, 2), round(r_, 2)))
        continue
    k_ = min(17, int((th_ + 30.0) / 1.5))
    a_ = math.radians(-30.0 + 1.5 * (k_ + 0.5))
    x_ = -q_[0] * math.sin(a_) + q_[1] * math.cos(a_)
    s_ = o_["Transform"]["Scale"]["X"]
    for x0_, x1_, z0_, z1_ in [(gx_ - w_ / 2, gx_ + w_ / 2, gz_, gz_ + h_) for gx_, gz_, w_, h_ in _gr44.get(k_, [])] + _sp44.get(k_, []):
        if o_["Name"].endswith("tuft") and x0_ - 0.3 * s_ < x_ < x1_ + 0.3 * s_ and z0_ - 0.3 * s_ < q_[2] < z1_ + 0.3 * s_:
            _b44.append((k_, round(x_, 2), round(float(q_[2]), 2)))
ok("no tuft of it before a grille or a speaker of the wall (%d, %d), none on the walk" % (sum(map(len, _gr44.values())), sum(map(len, _sp44.values()))),
   sum(map(len, _gr44.values())) == 9 and sum(map(len, _sp44.values())) == 15 and not _b44, _b44[:4])
_let44 = []
for k_, x0_, x1_ in ((8, 0.45, 5.72), (9, -5.72, -0.60)):
    m_ = _MM44.wall_high(k_ - 8, sign=(x0_, x1_))[0]
    assert _MM44.item(m_).id == _m44["models"][m_.name], m_.name
    V_ = _np.concatenate([_np.concatenate(p_[0]) for n_, p_ in m_.parts.items() if n_.startswith("moss")])
    b_ = (V_[:, 0] > x0_ + 0.35) & (V_[:, 0] < x1_ - 0.35) & (V_[:, 2] > 8.9) & (V_[:, 2] < 10.05) & (V_[:, 1] > 0.02)
    _let44 += V_[b_][:2].round(2).tolist()
ok("the room's name hangs on a plate of its own: no moss before its letters", not _let44, _let44)

print("== r44: what the running game showed")
_pr44 = [(os.path.join(_dir44, f_), json.loads(open(os.path.join(_dir44, f_), "rb").read().decode("utf-8-sig"))) for f_ in sorted(os.listdir(_dir44)) if f_.endswith(".ncwe")]
_B44 = _FIT44.boxes(_pr44)
_gap44, _st44, _wide44 = [], 0, 0.0
for d_, e_, n_, z_ in _FIT44.stops(_pr44):
    _st44 += 1
    # (before the door there has to be a floor; beside it may be the shaft's wall, but then no gap a foot goes into)
    v_ = [99.0 if g_ is None else g_ for x_, g_ in _FIT44.reach(_B44, e_, z_) if g_ is not None or abs(x_) < e_["TypeInfo"]["DoorWidth"] / 2]
    _wide44 = max(_wide44, max(v_))
    if max(v_) > 0.081:
        _gap44.append((e_["Name"], n_, round(max(v_), 2)))
ok("every lift's every stop (%d): a floor from the landing up to the cabin, over its whole width (the widest slit %.0f mm)" % (_st44, 1000 * _wide44),
   _st44 == 91 and not _gap44, _gap44[:6])
_pa44 = [o_ for p_, d_ in _pr44 for k_ in ("Added", "Collisions") for o_ in d_["Changes"][k_].values() if o_["Name"].startswith("north spoke lifts partition")]
_ns44 = {e_["Name"]: e_ for d_, e_, n_, z_ in _FIT44.stops(_pr44)}
ok("between the two North spoke lifts' doorways at the upper stop a panel, and it is solid: nobody steps out of the one into the other's shaft",
   len(_pa44) == 2 and all(_ns44["North spoke lift 1"]["Position"]["X"] + 1.6 < o_["Transform"]["Position"]["X"] < _ns44["North spoke lift 2"]["Position"]["X"] - 1.6 for o_ in _pa44), len(_pa44))
_rec44 = json.load(open(_fp44_, encoding="utf-8"))
_bad44, _n44, _solid44 = [], 0, 0
for p_, d_ in _pr44:
    t_ = {k_: v_ for k_, v_ in d_["Changes"]["Added"].items() if v_["Name"].endswith(" seam")}
    c_ = {k_: v_ for k_, v_ in d_["Changes"]["Collisions"].items() if v_["Name"].endswith(" seam floor collision")}
    rows_ = _rec44["seams"].get(os.path.basename(p_)[:-5], [])
    _n44 += len(t_)
    _solid44 += len(c_)
    if len(t_) != len(rows_) or len(c_) != sum(r_[8] for r_ in rows_):
        _bad44.append((os.path.basename(p_), len(t_), len(c_), len(rows_)))
    for i_, o_ in t_.items():
        q_ = o_["Transform"]
        m_ = _FIT44.rot(q_["Rotation"])
        x_, y_ = (q_["Position"][k_] + m_[j_, 0] * -3.0 * q_["Scale"]["X"] + m_[j_, 1] * -3.0 * q_["Scale"]["Y"] for j_, k_ in enumerate("XY"))
        r_ = min(rows_, key=lambda r_: abs(r_[2] - x_) + abs(r_[3] - y_) + abs(r_[4] - q_["Position"]["Z"]))
        if abs(r_[2] - x_) + abs(r_[3] - y_) > 0.04 or not -0.0205 < q_["Position"]["Z"] - r_[4] < 0.0005:
            _bad44.append((o_["Name"], round(x_, 2), round(y_, 2), round(q_["Position"]["Z"] - r_[4], 4)))
        k_ = c_.get("c:" + i_[2:])
        if r_[8] and (k_ is None or abs(k_["Transform"]["Position"]["Z"] + k_["Shapes"][0]["Size"]["Z"] - r_[4]) > 0.0015):
            _bad44.append((o_["Name"], "no floor", k_ and k_["Transform"]["Position"]))
ok("the slits between the strips of the residences', the penthouses' and the spa's floors: a tile under every one (%d), 2 cm lower at most, and a floor where there was none (%d)" % (_n44, _solid44),
   _n44 > 200 and _solid44 > 150 and not _bad44, _bad44[:5])
_cl44 = collections.Counter(c_["Name"] for p_, d_ in _pr44 for c_ in d_["Changes"]["Collisions"].values())
ok("the opera house is shut beside its stage, behind its last row and at its galleries' ends, and nobody walks along the cinema's wall in the air (%d boxes)" % (2 * len(_FIT44.CLOSE)),
   all(_cl44[n_] == 2 * sum(c_[1] == n_ for c_ in _FIT44.CLOSE) for n_ in {c_[1] for c_ in _FIT44.CLOSE}), {c_[1]: _cl44[c_[1]] for c_ in _FIT44.CLOSE})
_can44 = [[o_["Transform"]["Position"][k_] for k_ in "XYZ"] for p_, d_ in _pr44 for o_ in d_["Changes"]["Added"].values() if o_["Name"] == "trash can"]
_sig44 = [o_["Transform"]["Scale"]["Y"] for p_, d_ in _pr44 for o_ in d_["Changes"]["Added"].values() if o_["Name"].startswith("walkway C") and " sign " in o_["Name"]]
ok("no trash can stands in another one (%d), and the walkways' signs (%d) stand 6 mm before their boards" % (len(_can44), len(_sig44)),
   len(_can44) == len({tuple(round(v_, 1) for v_ in p_) for p_ in _can44}) > 200 and len(_sig44) == 20 and all(abs(0.0465 * v_ - 0.051) < 1e-4 for v_ in _sig44), (len(_can44), _sig44[:3]))
_there44, _old44, _occ44, _spk44 = set(), [], [], 0
for p_, d_ in _pr44:
    pr_ = os.path.basename(p_)[:-5]
    for o_ in d_["Changes"]["Added"].values():
        if not o_.get("Mesh"):
            continue
        k_ = _FIT44.key(o_)
        if k_ in _AFTER44.get(pr_, {}):
            _there44.add((pr_, k_))
            _spk44 += o_["Name"].startswith("palace speaker") and max(map(abs, _AFTER44[pr_][k_])) > 100
        elif k_ in _MOVE44.get(pr_, {}):
            _old44.append(k_)
        b_ = _AFTER44.get(pr_, {}).get(k_, (0, 0, 0))
        if _FIT44.key(o_, [-v_ for v_ in b_]) in _OFF44.get(pr_, set()) and o_.get("Occluder") != _FIT44.OFF:
            _occ44.append(k_)
_sn44 = {k_: v_ for m_ in _MOVE44.values() for k_, v_ in m_.items() if "refreshment bar snack|" in k_}
ok("what shared a plane with something else has stepped back: %d things, by 23 mm at most" % len(_there44), len(_there44) == sum(map(len, _MOVE44.values())) > 20000 and not _old44 and
   max(max(map(abs, v_)) for m_ in _MOVE44.values() for k_, v_ in m_.items() if k_ not in _sn44) <= 230, (len(_there44), sum(map(len, _MOVE44.values())), _old44[:3]))
ok("the snacks on the refreshment bars stand on the counters (%d were 6 to 8 cm in them)" % sum(v_[2] > 500 for v_ in _sn44.values()), sum(500 < v_[2] < 900 for v_ in _sn44.values()) == 40, len(_sn44))
ok("the wall speakers the panelling had swallowed (%d) stand before it again" % _spk44, _spk44 > 90, _spk44)
ok("no occluder a player meets before anything that is drawn (%d taken off)" % sum(map(len, _OFF44.values())), sum(map(len, _OFF44.values())) > 900 and not _occ44, _occ44[:3])


def _clip44(a_, b_):
    """the area two convex outlines share"""
    for i_ in range(len(b_)):
        p_, q_ = b_[i_], b_[(i_ + 1) % len(b_)]
        side_ = [(q_[0] - p_[0]) * (r_[1] - p_[1]) - (q_[1] - p_[1]) * (r_[0] - p_[0]) for r_ in a_]
        out_ = []
        for j_ in range(len(a_)):
            u_, v_, su_, sv_ = a_[j_], a_[(j_ + 1) % len(a_)], side_[j_], side_[(j_ + 1) % len(a_)]
            if su_ >= 0:
                out_.append(u_)
            if (su_ > 0) != (sv_ > 0) and su_ != sv_:
                t_ = su_ / (su_ - sv_)
                out_.append((u_[0] + t_ * (v_[0] - u_[0]), u_[1] + t_ * (v_[1] - u_[1])))
        a_ = out_
        if len(a_) < 3:
            return 0.0
    return abs(sum(a_[i_][0] * a_[i_ - 1][1] - a_[i_ - 1][0] * a_[i_][1] for i_ in range(len(a_)))) / 2


# the floors' own module (9,000 of them), by its measures alone: no two of them show in one plane any more
_til44, _tg44 = [], collections.defaultdict(list)
for p_, d_ in _pr44:
    for o_ in d_["Changes"]["Added"].values():
        if (o_.get("Mesh") or {}).get("Path") != _FIT44.FLOOR:
            continue
        t_ = o_["Transform"]
        m_ = _FIT44.rot(t_["Rotation"])
        if m_[2, 2] < 0.9999:
            continue
        q_ = [tuple(t_["Position"][k_] + m_[i_, 0] * x_ * t_["Scale"]["X"] + m_[i_, 1] * y_ * t_["Scale"]["Y"] for i_, k_ in enumerate("XY")) for x_, y_ in ((-6, -6), (0, -6), (0, 0), (-6, 0))]
        _til44.append((o_["Name"], q_, t_["Position"]["Z"]))
        for gx_ in range(int(min(a_ for a_, b_ in q_) // 8), int(max(a_ for a_, b_ in q_) // 8) + 1):
            for gy_ in range(int(min(b_ for a_, b_ in q_) // 8), int(max(b_ for a_, b_ in q_) // 8) + 1):
                _tg44[(gx_, gy_, int(t_["Position"]["Z"] // 2))].append(len(_til44) - 1)
_two44, _done44 = collections.Counter(), set()
for v_ in _tg44.values():
    for i_ in range(len(v_)):
        for j_ in v_[i_ + 1:]:
            a_, b_ = _til44[v_[i_]], _til44[j_]
            if abs(a_[2] - b_[2]) < 0.0015 and (v_[i_], j_) not in _done44:
                _done44.add((v_[i_], j_))
                s_ = _clip44(a_[1], b_[1])
                if s_ > 0.05:
                    _two44[(a_[0], b_[0])] += s_
ok("the floors' tiles (%d): no two share a plane where they overlap (%.1f m2 left of 2,000, under a third one)" % (len(_til44), sum(_two44.values())), len(_til44) > 5000 and sum(_two44.values()) < 70.0, _two44.most_common(4))
print("== r45: the security consoles, the animated adverts, the neon signs")
_p45 = {"main": added, "casino": c_added, "lights": ld["Changes"]["Added"] if ld else {}}
_e45 = {"main": elements, "casino": c_elements, "lights": ld["Changes"]["Elements"] if ld else {}}
_off45 = [(n_, o_["Name"]) for n_, w_ in _R45.items() for i_, o_ in w_["Added"].items()
          if i_ not in _p45[n_] or any(_p45[n_][i_].get(k_) != o_[k_] for k_ in ("Mesh", "Transform", "Occluder"))]
_off45 += [(n_, o_["Name"]) for n_, w_ in _R45.items() for i_, o_ in w_["Elements"].items()
           if i_ not in _e45[n_] or _e45[n_][i_]["Properties"]["Resource"] != o_["Properties"]["Resource"] or _e45[n_][i_]["Transform"] != o_["Transform"]]
ok("the projects carry what build45_world.py makes, each thing where it says: %d consoles, %d cases and %d hanging pairs with %d pictures, %d neon signs, %d carriers" % (
    len(_R45["main"]["Added"]), _N45["case"], _N45["twin"], _N45["pictures"], _N45["neon"], len(_R45["casino"]["Added"])),
   not _off45 and len(_R45["main"]["Added"]) == 5 and _N45["case"] + _N45["twin"] == 121 and _N45["neon"] == 22, (len(_off45), _off45[:3]))
# a screen's mesh shows nothing of itself: every one that is left carries a panel; none of those taken out is still there
_at45 = lambda o_: tuple(o_["Transform"]["Position"][k_] for k_ in "XYZ")
_scr45 = [o_ for o_ in added.values() if o_["Mesh"]["Path"].endswith(_B45.DEAD)]
_pan45 = [_at45(o_) for o_ in added.values() if o_["Mesh"]["Path"].endswith("corporation_b_orbital_air.mesh")]
_bare45 = [o_["Name"] for o_ in _scr45 if not any(sum(abs(a_ - b_) for a_, b_ in zip(_at45(o_), q_)) < 1.2 for q_ in _pan45)]
ok("no billboard without a picture (%d of the old ones are left, each with its Orbital Air panel; 64 black ones are gone)" % len(_scr45),
   len(_scr45) == 32 and not _bare45 and not [1 for o_ in _scr45 for g_ in _B45.DATA["gone"] if sum(abs(a_ - b_) for a_, b_ in zip(_at45(o_), g_)) < 0.05], _bare45[:3])
# each picture in the middle of its case, looking the way the case does; both sides of a hanging one
_case45 = collections.defaultdict(list)
for o_ in _R45["lights"]["Added"].values():
    if o_["Name"].endswith(" case"):
        _case45[o_["Name"][:-5]].append(o_)
_loose45 = []
for o_ in _R45["lights"]["Elements"].values():
    n_ = o_["Name"]
    c_ = _case45.get(n_) or _case45.get(n_[:-2], [])
    if not any(sum(abs(a_ - b_) for a_, b_ in zip(_at45(o_), _at45(q_))) < 0.25 for q_ in c_):
        _loose45.append(n_)
ok("every animated picture hangs in a case of its own", not _loose45, _loose45[:3])
# the consoles stand where the desks' people sit down (shared/layout's vantaos stations)
_st45 = {s_["id"]: s_ for s_ in (((L.get("r373") or {}).get("vantaos") or {}).get("stations") or [])}
_con45 = {n_: (x_, y_, z_, a_) for n_, x_, y_, z_, a_ in _B45.CONSOLES}
ok("the five consoles stand at VANTA//OS's five stations", sorted(_st45) == sorted(_con45) and all(
    abs(_con45[n_][0] - SX - s_["x"]) + abs(_con45[n_][1] - SY - s_["y"]) + abs(_con45[n_][2] - SZ - s_["z"]) < 0.02 and abs(_con45[n_][3] - s_["yaw"]) < 0.01
    for n_, s_ in _st45.items()), (list(_st45.items())[:1], list(_con45.items())[:1]))
print("world checks: %d, failed %d" % (checks, fails))
sys.exit(1 if fails else 0)
