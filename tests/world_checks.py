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
ok("81 water patches (50 pool cells, 31 terrarium pond cells)", len(patches) == 81, len(patches))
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
                                           abs(design(o["Transform"]["Position"])[2] - (FL - 0.1)) < 0.02 for o in patches))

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
fish = [e for e in elements.values() if "flying_plaza_fish" in e["Properties"].get("Resource", "")]
ok("Corpo Plaza's two holographic fish swim in the core", len(fish) == 2, len(fish))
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
for e in fish:
    x, y, z = design(e["Transform"]["Position"])
    r = math.hypot(x - CX, y - CY)
    ok("%s swims between the rims and the rings (r %.0f)" % (e["Name"], r), 300.0 <= r <= 360.0 and 4100 < z < 4200)
# nothing new on a spawn/landing point or in a lift shaft
new_pts = [design(e["Transform"]["Position"]) for e in vend + ads] + [design(o["Transform"]["Position"]) for o in benches + stands]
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
    inside = [p for p in new_pts if math.hypot(p[0] - sx_, p[1] - sy_) < 3.0]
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

# ------------------------------------------------------------------------------------------------ seats
print("== shuttle seats")
seat = [c for c in collisions.values() if c["Name"] == "shuttle seats collision"]
ok("22 seat-pair collisions", len(seat) == 22, len(seat))
ok("backrests only (0.66 m deep)", all(abs(c["Shapes"][0]["Size"]["X"] - 0.33) < 1e-6 for c in seat))

print("world checks: %d, failed %d" % (checks, fails))
sys.exit(1 if fails else 0)
