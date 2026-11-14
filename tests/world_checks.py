"""Checks of the generated world project (world/crystal_palace.ncwe) for the r12 changes.

usage: world_checks.py <world.ncwe> <layout.json>
  cut-out:  the station mesh (orbital_station_a) carries NCWE cut boxes, and every walkable volume -- the rooms of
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
import json
import math
import sys

world_path, layout_path = sys.argv[1], sys.argv[2]
d = json.loads(open(world_path, "rb").read().decode("utf-8-sig"))
L = json.load(open(layout_path))
SX, SY, SZ = L["shift"]
CX, CY = L["ring_center_design"]
ch = d["Changes"]
added, elements, collisions = ch["Added"], ch["Elements"], ch["Collisions"]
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
ext = [o for o in added.values() if o.get("Mesh") and o["Mesh"]["Path"].endswith("orbital_station_a.mesh")]
ok("one station mesh", len(ext) == 1, len(ext))
ext = ext[0]
me = ext.get("MeshEdit") or {}
ops = me.get("Ops") or []
ok("the station mesh carries a mesh edit", bool(me) and me.get("Id") == ext["Id"])
ok("the edit's source is the station mesh", (me.get("Source") or {}).get("Path") == ext["Mesh"]["Path"])
ok("at least 200 cut boxes", len(ops) >= 200, len(ops))
ok("every op is a cut without jambs", all(o.get("op") == "cut" and o.get("Jambs") is False for o in ops))
ept = ext["Transform"]["Position"]
EXT = (ept["X"], ept["Y"], ept["Z"])
ok("the station is unturned and unscaled", ext["Transform"]["Rotation"].get("IsIdentity") and ext["Transform"]["Scale"]["X"] == 1)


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
           (P(-120, 438.2) + (FL + 5.0,)), (P(-120, 424.0) + (FL - 0.3,)), (P(20, 424.0) + (FL + 5.0,))]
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
ok("81 water patches (50 pool cells, 31 terrarium pond cells) besides the penthouses' pools",
   len(patches) - len(_ph_patches) == 81, len(patches) - len(_ph_patches))
names = {}
for o in patches:
    names[o["Name"]] = names.get(o["Name"], 0) + 1
ok("every pool has water", all(names.get(n, 0) > 0 for n in ("infinity pool water", "main pool water", "jacuzzi water",
                                                               "lap pool water", "hot tub water", "terrarium pond water")), names)
ok("patches draw the swimming-pool water patch", all(o["Mesh"]["Path"] == PATCH and o["Mesh"]["Appearance"] == "swimming_pool" for o in patches))
ok("patches copy the game's pool node and leave it in the city", all(o["Replaces"] == [] for o in patches))
t0 = patches[0]["Template"] if patches else {}
ok("one template node for all", all(o["Template"] == t0 for o in patches))
ok("the template's sector is a project source", str((t0.get("Sector") or {}).get("Hash")) in (d.get("Sources") or {}))
ok("the template guards are set", t0.get("ExpectedNodes", 0) > 0 and t0.get("NodeIndex", -1) >= 0 and t0.get("PlacementIndex", -1) >= 0)
ok("patches are flat and level", all(abs(o["Transform"]["Scale"]["Z"] - 1) < 1e-6 and abs(o["Transform"]["Rotation"]["X"]) < 1e-6
                                     and abs(o["Transform"]["Rotation"]["Y"]) < 1e-6 for o in patches))
ok("water 0.1 m under the pool decks", all(abs(design(o["Transform"]["Position"])[2] - (FU - 0.1)) < 0.02 or
                                           abs(design(o["Transform"]["Position"])[2] - (FL - 0.1)) < 0.02 or
                                           (o in _ph_patches and abs(design(o["Transform"]["Position"])[2] - (3918.0 - 0.1)) < 0.02)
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
                                                                               "sky deck Corpo Plaza ad stand collision")))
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
spawn = (-14997.08 - SX, 10479.86 - SY, 15416.0 - SZ)
marks.append(("join spawn 'here'", spawn[0], spawn[1], spawn[2]))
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
streams = [o.get("StreamingDistance") for n in list(SKY) + ["space_earth atmosphere"] for o in by_name[n]] + [ext.get("StreamingDistance")]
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
keep = [(CX + 9.5, CY, 3905.0), (CX, CY + 9.5, 3890.0), (CX + 8.0, CY, 4450.0), (CX, CY - 8.0, 4500.0),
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


for nm, lx, ly, yaw, stops in (("Grand Lift", GLX, GLY, 0.0, [3918.0, 4055.0, 4116.0, 4192.0, 4250.0, 4416.0, 4426.0]),
                               ("North Lift", NLX, NLY, 180.0, [4055.0, 4192.0, 4416.0, 4426.0])):
    front = [o for o in added.values() if o["Name"] == nm + " shaft front"]
    parts = {k: sum(1 for o in added.values() if o["Name"] == nm + " shaft " + k) for k in ("front", "side", "back", "roof", "pit")}
    ok("%s: its own shaft (front, sides, back, roof, pit)" % nm, all(v > 0 for v in parts.values()), parts)
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    loc = lambda u, v: (lx + u * c - v * s_, ly + u * s_ + v * c)
    door = [loc(-1.32, -3.51) + (z + 1.25,) for z in stops]           # the door's middle, on the shaft's front plane
    blocked = [p for p in door if any(covers(o, p) for o in front)]
    ok("%s: its doors open at all %d stops" % (nm, len(stops)), not blocked, blocked[:2])
    beside = [loc(-1.32 + 3.0, -3.51) + (z + 1.25,) for z in stops]    # 3 m beside the door: the wall
    ok("%s: the shaft wall stands beside its doors" % nm, all(any(covers(o, p) for o in front) for p in beside))
    cols = sum(1 for o in added.values() if o["Name"] == nm + " portal column")
    signs = sum(1 for o in added.values() if o["Name"].startswith(nm + " portal sign "))
    mats = sum(1 for o in added.values() if o["Name"] == nm + " landing mat")
    ok("%s: a portal at every landing (%d columns, %d lintel letters, %d mats)" % (nm, cols, signs, mats),
       cols == 2 * len(stops) and mats == len(stops) and signs == 9 * len(stops))
    lines = sum(1 for o in added.values() if o["Name"] == nm + " shaft corner light")
    ok("%s: light lines up the shaft's four corners" % nm, lines >= 100, lines)
ends = sorted(o["Name"] for o in added.values() if o["Name"].endswith(" end wall") and o["Name"].split(" end wall")[0] in (
    "Bridge D1 (cinema)", "Spoke walkway L (casino ring)", "Bridge D2 (galleria)", "Spoke walkway U (resort ring)", "Bridge D3 (sky garden)"))
ok("the five south walkways end flush with the Grand Lift's shaft", len({n for n in ends}) == 5, sorted(set(ends)))
for nm_, need in (("lift plinth", 20), ("lift column floor", 100), ("dome cap", 20), ("dome cap light", 4),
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
runs = [o for o in added.values() if o["Name"].endswith(" red runner")]
names_ = sorted({o["Name"] for o in runs})
length = sum(max(o["Transform"]["Scale"]["X"], o["Transform"]["Scale"]["Y"]) * 6.0 for o in runs)
ok("red runners: %d runs, %.0f m" % (len(names_), length), len(names_) == 9 and length > 2000.0, names_)
ok("every runner tile wears the Mikoshi red floor", all(o["Mesh"]["Appearance"] == "mikoshi_red" for o in runs))
SECT = {s_["id"]: s_ for s_ in L["sectors"]}


def in_box(sid, x, y, z):
    s_ = SECT[sid]
    return s_["x0"] <= x <= s_["x1"] and s_["y0"] <= y <= s_["y1"] and s_["z0"] <= z <= s_["z1"]


def in_sector(sid, x, y, z):
    s_ = SECT[sid]
    if s_["kind"] == "box":
        return in_box(sid, x, y, z)
    if s_["kind"] == "cyl":
        return math.hypot(x - s_["x"], y - s_["y"]) <= s_["r"] and s_["z0"] <= z <= s_["z1"]
    th = math.degrees(math.atan2(y - CY, x - CX))
    r = math.hypot(x - CX, y - CY)
    return (s_["a0"] <= th <= s_["a1"] or s_["a0"] <= th + 360.0 <= s_["a1"]) and s_["r0"] <= r <= s_["r1"] and s_["z0"] <= z <= s_["z1"]


def tile_centre(o):
    x, y, z = design(o["Transform"]["Position"])                      # the pivot is the tile's +X +Y corner
    sc = o["Transform"]["Scale"]
    return (x - 3.0 * sc["X"], y - 3.0 * sc["Y"], z)


off = [tuple(round(c, 1) for c in tile_centre(o)) for o in runs     # (L1, L7: the two mezzanines at the rings' glass)
       if not any(in_sector(sid, *tile_centre(o)) for sid in ("C1", "C2", "C3", "C4", "C5", "C7", "C8", "T1", "T3", "L1", "L7"))]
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
ok("framed paintings: %d, each in its frame" % len(paint), len(paint) >= 20 and len(frames) == len(paint))
ok("frames wear the gold look (metal and default show a dark pane in Studio)", all(o["Mesh"]["Appearance"] == "gold" for o in frames))
ok("posters in the arms market: %d" % len(posters), len(posters) == 6 and all(o["Name"].startswith("L9 ") for o in posters))
ok("sculptures: %d, each on a plinth with collision" % len(sculpt), len(sculpt) >= 8 and len(plinths) == len(sculpt) == len(scoll))


wrong = []
per = {}
for o in paint + posters + sculpt:
    sid = o["Name"].split(" ")[0]
    x, y, z = design(o["Transform"]["Position"])
    per[sid] = per.get(sid, 0) + 1
    if sid not in SECT or not in_sector(sid, x, y, z):
        wrong.append((o["Name"], round(x, 1), round(y, 1), round(z, 1)))
ok("every piece hangs or stands inside the room it is named for", not wrong, wrong[:3])
ok("2-3 pieces per room (posters count as a set): %s" % per,
   all(1 <= (v if sid != "L9" else v // 3) <= 4 for sid, v in per.items()), per)

# ------------------------------------------------------------------------------------------------ seats
print("== shuttle seats")
seat = [c for c in collisions.values() if c["Name"] == "shuttle seats collision"]
ok("22 seat-pair collisions", len(seat) == 22, len(seat))
ok("backrests only (0.66 m deep)", all(abs(c["Shapes"][0]["Size"]["X"] - 0.33) < 1e-6 for c in seat))


# ------------------------------------------------------------------------------------------------ the Penthouses (r14)
print("== penthouses")
PHL = L.get("penthouses") or {}
MS = PHL.get("mansions") or []
PF1, PF2, PTOP = (PHL.get("levels") or [0.0, 0.0, 0.0])
ok("40 mansions in the layout, PH01..PH40", [m_["id"] for m_ in MS] == ["PH%02d" % k for k in range(1, 41)],
   [m_["id"] for m_ in MS][:3])
ok("levels: ground floor at the cinema stop (3918), upper floor 6.3 m up, ceiling 12.6 m up",
   (PF1, PF2, PTOP) == (3918.0, 3924.3, 3930.6), PHL.get("levels"))
_sp = [(m_["a0"], m_["a1"]) for m_ in MS]
ok("the mansions fill -75..86 and 94..255 edge to edge (the cinema and the lobby between)",
   len(_sp) == 40 and abs(_sp[0][0] + 75.0) < 1e-6 and abs(_sp[19][1] - 86.0) < 1e-3 and abs(_sp[20][0] - 94.0) < 1e-3
   and abs(_sp[39][1] - 255.0) < 1e-3 and all(abs(_sp[i][1] - _sp[i + 1][0]) < 1e-6 for i in list(range(19)) + list(range(20, 39))),
   _sp[:2])
_w_in = [2 * 230.0 * math.sin(math.radians((b_ - a_) / 2.0)) for a_, b_ in _sp]
_w_out = [2 * 270.0 * math.sin(math.radians((b_ - a_) / 2.0)) for a_, b_ in _sp]
ok("each about 32 m wide at its door and 38 m at its glass, 40 m deep (2 floors: 2,800 m2)",
   all(31.5 < a_ < 33.0 for a_ in _w_in) and all(37.5 < b_ < 38.5 for b_ in _w_out), (round(_w_in[0], 2), round(_w_out[0], 2)))
ok("three looks out of five have an indoor pool (24 of 40)", sum(1 for m_ in MS if m_["pool"]) == 24)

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
        if not floor_under((x, y, PF1)):
            pr_floor.append(round(th, 2))
        for dz in (0.6, 1.5):
            b_ = blocked((x, y, PF1 + dz))
            if b_ and not all(n.endswith(("bench collision",)) for n in b_):
                pr_block.append((round(th, 2), r, b_[:1]))
    th += 0.5
ok("the promenade: a floor from the cinema's east end wall round to its west end wall (every 0.5 deg)", not pr_floor, pr_floor[:4])
ok("the promenade: nothing in the way but its benches", not pr_block, pr_block[:3])
# the cinema's end walls: open at the cross-aisle (r 224..229.2, up to 4.5 m), closed above
door_bad = []
for th_w, sgn in ((-75.0, 1.0), (-105.0, -1.0)):           # the wall stands 0..0.3 m on the promenade's side of the cinema's end
    for r in (224.8, 226.6, 228.6):
        x, y = P(th_w + sgn * math.degrees(0.15 / r), r)
        for dz in (0.5, 2.0, 4.0):
            b_ = blocked((x, y, PF1 + dz))
            if b_:
                door_bad.append((th_w, r, dz, b_[:1]))
        if not blocked((x, y, PF1 + 5.0)) and not hits((x, y, PF1 + 5.0)):
            door_bad.append((th_w, r, "no lintel"))
ok("the cinema's end walls: a doorway at the cross-aisle onto the promenade, the wall above it", not door_bad, door_bad[:3])
# the bridges and the deck round the lift shafts
br_bad = []
for nm_, pts in (("north bridge", [(-14997.5, y_, PF1) for y_ in range(-4989, -4777, 3)]),
                 ("east bridge", [(x_, -5000.0, PF1) for x_ in range(-14986, -14777, 3)]),
                 ("west bridge", [(x_, -5000.0, PF1) for x_ in range(-15222, -15013, 3)]),
                 ("deck", [(-15010.0, -5006.0, PF1), (-14989.5, -5006.0, PF1), (-15009.5, -5000.0, PF1), (-14990.0, -5000.0, PF1),
                           (-15005.0, -4993.0, PF1), (-14995.0, -4993.0, PF1), (-15004.0, -5003.0, PF1)])):
    for pt in pts:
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
ok("the Grand Lift's first stop is called Palace Cinema - Penthouses",
   len(gl_) == 1 and gl_[0]["Floors"][0]["Name"] == "Palace Cinema - Penthouses")
ok("sectors: PP, PL, CD, C9, CE, CW and PH01..PH40",
   all(s_ in SECT for s_ in ["PP", "PL", "CD", "C9", "CE", "CW"] + ["PH%02d" % k for k in range(1, 41)]))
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


print("world checks: %d, failed %d" % (checks, fails))
sys.exit(1 if fails else 0)
