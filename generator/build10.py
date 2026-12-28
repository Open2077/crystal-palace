# build10 (kit r12; exec'd by build5.py after build9.py, before the space backdrop and the shift -- design frame):
#   1. the station mesh (orbital_station_a, "crystal_palace_exterior") cut out of every walkable volume -- the rooms
#      of both rings, every walkway and bridge, the three wheel rooms, the lift shafts, the gangway and the shuttle
#      cabin. The station's spokes, spoke/ring junctions and wheel rims crossed the walkways and stood inside the
#      cinema, the lobbies and the hotel: NCWE mesh-edit cut boxes (CutBoxOp, no jambs) remove exactly what lies
#      inside each box; triangles crossing a box are clipped along its faces. The edit lives in the project
#      (MeshEdit on the exterior object), the export writes the edited mesh.
#   2. real water: every water sheet (the q113 sheet wore global_water_patch.mt on a plain mesh node, which the game
#      does not draw as water) becomes a project copy of a game worldWaterPatchNode -- a rooftop pool's
#      global_ocean_patch (10 x 10 m, look "swimming_pool") -- one per pool cell, scaled to the cell. The game
#      node is copied with every property (NCWE node template), the original pool in the city stays.
#   3. furnishing: VendingMachine devices (vending_machine_1.ent, the city's own) in every lobby, the food hall, the
#      pool deck, the spa, the staff break room, the three wheel rooms, the Sky Deck and rest stops along every
#      walkway and bridge; Brendan (look vending_machines_a_brendan) in many of them; snack and souvenir stands;
#      Corpo Plaza decor -- the plaza's benches (outdoor_bench_a "rich"), digital ad stands, ficus trees and the
#      two giant holographic fish of the Corpo Plaza roundabout swimming in the station's core.
# Deterministic: no random choices.
import json
import math as _m

from ncwe_builder import fnv1a64

R10_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions)}
R10_LOG = []

# =============================================================================================== 1. station cut-out
EXT_ID = "a:43e3e87ae3e84f5981348e685286694d"
EXT = p.added[EXT_ID]
EXT_POS = (EXT["Transform"]["Position"]["X"], EXT["Transform"]["Position"]["Y"], EXT["Transform"]["Position"]["Z"])
assert EXT["Mesh"]["Path"].endswith("orbital_station_a.mesh"), "the exterior object changed"
assert EXT["Transform"]["Rotation"].get("IsIdentity", False) and EXT["Transform"]["Scale"]["X"] == 1, "cut boxes assume an unturned, unscaled station"


def _gtv(v):            # NCWE: game (x east, y north, z up) -> the editor's Y-up view space
    return (v[0], v[2], -v[1])


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(a):
    n = _m.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / n, a[1] / n, a[2] / n)


def _quat_rows(xr, yr, nr):
    """System.Numerics Quaternion.CreateFromRotationMatrix for the matrix whose rows are xr, yr, nr (then Normalize)."""
    m11, m12, m13 = xr
    m21, m22, m23 = yr
    m31, m32, m33 = nr
    tr = m11 + m22 + m33
    if tr > 0.0:
        s = _m.sqrt(tr + 1.0)
        w = s * 0.5
        s = 0.5 / s
        q = ((m23 - m32) * s, (m31 - m13) * s, (m12 - m21) * s, w)
    elif m11 >= m22 and m11 >= m33:
        s = _m.sqrt(1.0 + m11 - m22 - m33)
        inv = 0.5 / s
        q = (0.5 * s, (m12 + m21) * inv, (m13 + m31) * inv, (m23 - m32) * inv)
    elif m22 > m33:
        s = _m.sqrt(1.0 + m22 - m11 - m33)
        inv = 0.5 / s
        q = ((m21 + m12) * inv, 0.5 * s, (m32 + m23) * inv, (m31 - m13) * inv)
    else:
        s = _m.sqrt(1.0 + m33 - m11 - m22)
        inv = 0.5 / s
        q = ((m31 + m13) * inv, (m32 + m23) * inv, 0.5 * s, (m12 - m21) * inv)
    n = _m.sqrt(sum(c * c for c in q))
    return tuple(c / n for c in q)


def _r4(v):
    return round(v + 0.0, 4)


CUTS = []


def station_cut(center, depth_dir, width, height, depth, name):
    """A cut box (design frame): centre, depth along the horizontal depth_dir, width along depth_dir turned +90 deg
    (counter-clockwise from above), height along z -- NCWE's cut_opening with up = +z and the normal given."""
    d = (center[0] + SHIFT_PREVIEW[0] - EXT_POS[0], center[1] + SHIFT_PREVIEW[1] - EXT_POS[1], center[2] + SHIFT_PREVIEW[2] - EXT_POS[2])
    cv = _gtv(d)
    nv = _unit(_gtv((depth_dir[0], depth_dir[1], 0.0)))
    xv = _unit(_cross((0.0, 1.0, 0.0), nv))
    yv = _unit(_cross(nv, xv))
    q = _quat_rows(xv, yv, nv)
    ident = abs(q[0]) < 1e-9 and abs(q[1]) < 1e-9 and abs(q[2]) < 1e-9 and abs(q[3] - 1.0) < 1e-9
    CUTS.append({"op": "cut", "Center": {"X": _r4(cv[0]), "Y": _r4(cv[1]), "Z": _r4(cv[2])},
                 "Rotation": {"IsIdentity": ident, "X": _r4(q[0]), "Y": _r4(q[1]), "Z": _r4(q[2]), "W": _r4(q[3])},
                 "HalfSize": {"X": _r4(width / 2.0), "Y": _r4(height / 2.0), "Z": _r4(max(0.01, depth / 2.0))},
                 "Jambs": False})
    R10_LOG.append(("cut", name, round(center[0], 2), round(center[1], 2), round(center[2], 2), round(width, 2),
                    round(height, 2), round(depth, 2)))


# the exterior already sits where the shift puts it (base-station.ncwe holds it in the shifted frame) or in the
# design frame: SHIFT_PREVIEW turns a design point into the frame the exterior's position is in
SHIFT_PREVIEW = (0.0, 15500.0, 11000.0) if EXT_POS[2] > 10000.0 else (0.0, 0.0, 0.0)


def cut_ring(a0, a1, r0, r1, z0, z1, name, step=3.0):
    n = max(1, int(_m.ceil((a1 - a0) / step - 1e-9)))
    d = (a1 - a0) / n
    for k in range(n):
        th = a0 + d * (k + 0.5)
        x, y = P(th, (r0 + r1) / 2.0)
        station_cut((x, y, (z0 + z1) / 2.0), tang(th), r1 - r0, z1 - z0, 2.0 * r1 * _m.sin(_m.radians(d / 2.0)) + 0.05,
                    "%s %.1f" % (name, th))


def cut_y(x0, x1, y0, y1, z0, z1, name):
    station_cut(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0), (0.0, 1.0), x1 - x0, z1 - z0, y1 - y0, name)


# the rooms of both rings (built stretches only), between the inner glass (r 412) and the outer wall (r 437),
# from just above the floor to just under the ceiling -- the hull's own floor, roof and inner side stay
for a0_, a1_ in ((-150.0, -3.0), (51.0, 129.0)):
    cut_ring(a0_, a1_, 412.03, 436.97, FL + 0.03, FL + 21.95, "ring L")
for a0_, a1_ in ((-150.0, -12.0), (-10.5, 201.0)):
    cut_ring(a0_, a1_, 412.03, 436.97, FU + 0.03, FU + 20.45, "ring U")
# walkways and bridges: wall to wall (the glass stands at x CX0-0.4 / CX1+0.4), floor to the glass roof
cut_y(CX0 - 0.1, CX1 + 0.1, -5412.1, Y_DOOR - 0.1, SPOKE_L_Z + 0.03, SPOKE_L_Z + 8.9, "C1 spoke walkway L")
cut_y(CX0 - 0.1, CX1 + 0.1, -5412.0, Y_DOOR - 0.1, SPOKE_U_Z + 0.03, SPOKE_U_Z + 8.7, "C2 spoke walkway U")
cut_y(CX0 - 0.1, CX1 + 0.1, -5223.6, Y_DOOR - 0.1, D1_Z + 0.03, D1_Z + 4.6, "C3 cinema bridge")
cut_y(CX0 - 0.1, CX1 + 0.1, -5256.1, Y_DOOR - 0.1, D2_Z + 0.03, D2_Z + 4.6, "C4 galleria bridge")
cut_y(CX0 - 0.1, CX1 + 0.1, -5230.1, Y_DOOR - 0.1, D3_Z + 0.03, D3_Z + 4.6, "C5 sky garden bridge")
cut_y(-15006.6, -14998.4, YB_DOOR + 0.1, -4587.9, SPOKE_L_Z + 0.03, SPOKE_L_Z + 8.9, "C7 north walkway L")
cut_y(-14999.6, -14991.4, -4990.05, -4587.9, SPOKE_U_Z + 0.03, SPOKE_U_Z + 8.7, "C8 north walkway U")
cut_y(-15006.6, -14991.4, YB_DOOR + 0.1, -4990.0, SPOKE_U_Z + 0.03, SPOKE_U_Z + 8.7, "C8 north walkway U landing")
# the three wheel rooms (inside the wheel rims D1/D2/D3)
cut_ring(-105.0, -75.0, 223.6, 270.9, 3908.55, 3951.9, "W1 Palace Cinema")
cut_ring(-105.0, -75.0, 256.1, 289.9, D2_Z + 0.03, D2_Z + 20.9, "W2 Galleria")
cut_ring(-105.0, -75.0, 230.1, 262.9, D3_Z + 0.03, D3_Z + 27.9, "W3 Sky Garden")
# the lift shafts (the cabins run through the station's spire) -- inside the core's own shaft walls
cut_y(GL_X - 2.2, GL_X + 2.2, GL_Y - 2.2, GL_Y + 2.2, D1_Z - 5.5, ADMIN_Z + 6.0, "C0 Grand Lift shaft")
cut_y(GLB_X - 2.2, GLB_X + 2.2, GLB_Y - 2.2, GLB_Y + 2.2, SPOKE_L_Z - 6.0, ADMIN_Z + 6.0, "C6 North Lift shaft")
# the Sky Port gangway and the shuttle's passenger cabin
cut_y(CX0 - 0.1, CX1 + 0.1, -5052.1, DY0 + 0.1, DECK_Z + 0.03, DECK_Z + 3.7, "T3 gangway")
cut_y(-15001.4, -14969.6, -5063.8, -5052.1, DECK_Z + 0.03, DECK_Z + 3.4, "SH shuttle cabin")
EXT["MeshEdit"] = {"Id": EXT_ID, "Name": EXT["Name"], "Source": dict(EXT["Mesh"]), "SourceFingerprint": None,
                   "Ops": CUTS, "AllLods": False}
print("build10: station cut-out:", len(CUTS), "cut boxes on", EXT["Name"])

# =============================================================================================== 2. real water
WATER_SHEET = A["WATER"]["path"]
PATCH_MESH = "engine\\meshes\\global_ocean_patch\\global_ocean_patch.mesh"   # 10 x 10 m, pivot at its centre
PATCH_SECTOR = {"Hash": 8799360691361539726,
                "Path": "base\\worlds\\03_night_city\\_compiled\\default\\exterior_0_-1_2_0.streamingsector",
                "Fingerprint": "D34B351B44B8AC9D8FF13B6E7C919BF003E72BDB13E971B83C3C9FE5758B4419"}
# a rooftop pool south of the city centre (game 1.69 -14.26 135.72): worldWaterPatchNode, look "swimming_pool"
PATCH_TEMPLATE = {"Sector": PATCH_SECTOR, "NodeIndex": 3, "PlacementIndex": 10, "InstanceIndex": -1,
                  "PlacementId": 2491128012656, "NodeType": "worldWaterPatchNode", "ExpectedNodes": 526,
                  "ExpectedInstances": 0}
p.d.setdefault("Sources", {})[str(PATCH_SECTOR["Hash"])] = dict(PATCH_SECTOR)
WATER_DONE = {}
for oid, o in p.added.items():
    if not o.get("Mesh") or o["Mesh"]["Path"] != WATER_SHEET:
        continue
    sc = o["Transform"]["Scale"]
    ln, w = sc["X"] * 44.322, sc["Y"] * 68.563      # the sheet's cell: tangent length x radial width
    o["Mesh"] = {"Hash": fnv1a64(PATCH_MESH), "Path": PATCH_MESH, "Appearance": "swimming_pool"}
    o["Transform"]["Scale"] = {"X": round(ln / 10.0, 5), "Y": round((w + 0.2) / 10.0, 5), "Z": 1}   # tucked 0.1 m under each side
    o["Template"] = json.loads(json.dumps(PATCH_TEMPLATE))
    o["Replaces"] = []
    o["Occluder"] = {"Type": "None", "AutohideScale": 255}
    WATER_DONE[o["Name"]] = WATER_DONE.get(o["Name"], 0) + 1
assert sum(WATER_DONE.values()) >= 67, WATER_DONE      # r37.3: 67 (the resort's main pool and jacuzzis gone: 14 cells)
print("build10: water patches:", WATER_DONE)

# =============================================================================================== 3. furnishing
p.folder("CP Furnishing (r12)", "#FFB347")
VEND = "base\\gameplay\\devices\\vending_machines\\vending_machine_1.ent"
BRENDAN = "vending_machines_a_brendan"
# (look, width, back, front): the body's box with the front on local +Y (asset_info per look)
BODY = {"a": (1.75, 0.784, 0.771), "b": (1.79, 0.577, 0.578), "c": (2.04, 0.551, 0.601), "d": (1.41, 0.592, 0.570),
        "e": (1.48, 0.712, 0.707), "f": (1.28, 0.620, 0.620), "i": (1.08, 0.292, 0.331), "k": (1.29, 0.365, 0.424),
        "o": (1.21, 0.414, 0.501)}
VEND_LOOKS = ["vending_machines_c_nicola", "vending_machines_f_holobites", "vending_machines_k_tiancha",
              "vending_machines_d_moonchies", "vending_machines_o_chromanticore", "vending_machines_c_cirrus",
              "vending_machines_i_leelou", "vending_machines_b_sojasil", "vending_machines_e_moonchies",
              "vending_machines_k_nicola", "vending_machines_f_burrito", "vending_machines_d_cirrus",
              "vending_machines_i_moonchies", "vending_machines_o_nicola", "vending_machines_b_cirrus",
              "vending_machines_c_chromanticore", "vending_machines_f_sojasil", "vending_machines_e_chromanticore"]
_LOOK = [0]
COUNTS = {"vending": 0, "brendan": 0, "stand": 0, "bench": 0, "ad stand": 0, "tree": 0, "fish": 0, "palm": 0}
FURN = []   # (kind, name, x, y, z, yaw) design frame -- for the notes and the checks


def next_look():
    look = VEND_LOOKS[_LOOK[0] % len(VEND_LOOKS)]
    _LOOK[0] += 1
    return look


def body(look):
    return BODY[look.split("_")[2][0]]


def vend_xy(x, y, F, yaw, look=None, name="vending machine"):
    """A vending machine (the city's VendingMachine device) standing at (x, y) -- its back's middle --
    facing yaw (0 = +y)."""
    look = look or next_look()
    w, back, front = body(look)
    fx, fy = -_m.sin(_m.radians(yaw)), _m.cos(_m.radians(yaw))
    px, py = x + fx * back, y + fy * back            # the pivot is `back` metres in front of the back
    p.entity(VEND, (px, py, F), yaw=yaw, app=look, name=name)
    kind = "brendan" if look == BRENDAN else "vending"
    COUNTS[kind] += 1
    FURN.append((kind, name, round(px, 2), round(py, 2), round(F, 2), round(yaw, 1)))
    return w


def vend_wall(th, r_wall, F, look=None, name="vending machine", facing="in"):
    """Against a curved wall at radius r_wall: 'in' = the outer wall (front towards the core), 'out' = an inner
    wall (front away from the core)."""
    x, y = P(th, r_wall - 0.04 if facing == "in" else r_wall + 0.04)
    yaw = th + 90.0 if facing == "in" else th - 90.0
    return vend_xy(x, y, F, yaw, look, name)


def vend_row(ths, r_wall, F, looks, name, facing="in"):
    for th_, look in zip(ths, looks):
        vend_wall(th_, r_wall, F, look, name + (" Brendan" if look == BRENDAN else ""), facing)


# Corpo Plaza pieces
CP_BENCH = {"path": B + "decoration\\furniture\\outdoor\\outdoor_bench\\outdoor_bench_a.mesh", "min": (-1.0, -0.3, 0.0), "max": (1.0, 0.298, 1.1)}
CP_ADSTAND = "base\\gameplay\\devices\\advertising\\digital\\digital_stand_frame\\digital_stand_frame_3x4_a.ent"
CP_FICUS = {"path": B + "vegetation\\trees\\ficus\\ficus_big_slim.mesh", "min": (-3.655, -3.889, -0.311), "max": (4.329, 4.724, 10.043)}
CP_FISH = "base\\prefabs\\environment\\architecture\\city_center\\corporate_plaza\\cct_cpz_roundabout_a\\flying_plaza_fish_v1.ent"
STAND = {"path": B + "decoration\\small_shops\\kiosks\\kiosk_medium\\kiosk_medium_d.mesh", "min": (-2.635, -0.85, -0.009), "max": (2.635, 2.725, 3.181)}
STAND_UMBRELLA = {"path": B + "decoration\\small_shops\\kiosks\\kiosk_medium\\kiosk_umbrella_a.mesh", "min": (-1.595, -2.142, -0.025), "max": (3.402, 2.142, 0.567)}


def _fwd(yaw):
    return -_m.sin(_m.radians(yaw)), _m.cos(_m.radians(yaw))


def bench_xy(x, y, F, yaw, name="Corpo Plaza bench"):
    """The Corpo Plaza bench (seat facing yaw), centred at (x, y)."""
    p.mesh(CP_BENCH["path"], (x, y, F), yaw=yaw, app="rich", name=name)
    p.box((x, y, F + 0.55), (2.0, 0.6, 1.1), yaw=yaw, name=name + " collision")
    COUNTS["bench"] += 1
    FURN.append(("bench", name, round(x, 2), round(y, 2), round(F, 2), round(yaw, 1)))


def adstand_xy(x, y, F, yaw, name="Corpo Plaza ad stand"):
    p.entity(CP_ADSTAND, (x, y, F), yaw=yaw, app="random", name=name)
    p.box((x, y, F + 1.16), (1.13, 0.34, 2.32), yaw=yaw, name=name + " collision")
    COUNTS["ad stand"] += 1
    FURN.append(("ad stand", name, round(x, 2), round(y, 2), round(F, 2), round(yaw, 1)))


def ficus_xy(x, y, F, yaw=0.0, name="Corpo Plaza ficus"):
    p.mesh(CP_FICUS["path"], (x, y, F), yaw=yaw, name=name)
    p.box((x, y, F + 2.0), (0.9, 0.9, 4.0), yaw=yaw, name=name + " collision")
    COUNTS["tree"] += 1
    FURN.append(("tree", name, round(x, 2), round(y, 2), round(F, 2), round(yaw, 1)))


def stand_xy(x, y, F, yaw, name="stand", umbrella=False):
    """kiosk_medium_d, an open counter stand: (x, y) is the middle of its back, the counter faces yaw."""
    fx, fy = _fwd(yaw)
    px, py = x + fx * 0.85, y + fy * 0.85
    p.mesh(STAND["path"], (px, py, F), yaw=yaw, name=name)
    cx, cy = px + fx * 0.94, py + fy * 0.94           # the footprint's middle (local y -0.85..2.73)
    p.box((cx, cy, F + 1.6), (5.27, 3.58, 3.2), yaw=yaw, name=name + " collision")
    if umbrella:
        # (its awning is its long side, local +x: out over the counter. r42: it was turned the other way and stuck 1.6 m out
        # of the pool deck's outer wall)
        p.mesh(STAND_UMBRELLA["path"], (px + fx * 0.9, py + fy * 0.9, F + 3.2), yaw=yaw + 90.0, name=name + " umbrella")
    p.light((cx + fx * 1.2, cy + fy * 1.2, F + 2.7), 520, 6, temp=3600, name=name + " light")
    COUNTS["stand"] += 1
    FURN.append(("stand", name, round(px, 2), round(py, 2), round(F, 2), round(yaw, 1)))


def palm_xy(x, y, F, name="palm"):
    xy_put(A["PLANTER"], x, y, F, anchor=(0.915, 0.915, 0.0), name="planter")
    xy_put(PALM_LOW_F, x, y, F + 1.1, name=name)
    p.box((x, y, F + 0.55), (2.0, 2.0, 1.1), name="planter collision")
    COUNTS["palm"] += 1


def polar_xy(th, r):
    return P(th, r)


def bench_polar(th, r, F, face="in", name="Corpo Plaza bench"):
    x, y = P(th, r)
    yaw = th + 90.0 if face == "in" else th - 90.0 if face == "out" else th + 180.0 if face == "cw" else th
    bench_xy(x, y, F, yaw, name)


def adstand_polar(th, r, F, face="in", name="Corpo Plaza ad stand"):
    x, y = P(th, r)
    yaw = th + 90.0 if face == "in" else th - 90.0 if face == "out" else th + 180.0 if face == "cw" else th
    adstand_xy(x, y, F, yaw, name)


def stand_wall(th, r_wall, F, name, umbrella=False):
    x, y = P(th, r_wall - 0.05)
    stand_xy(x, y, F, th + 90.0, name, umbrella)


# --- ring lobbies: Brendan between two machines in a free wall bay (pilasters every 1.5 deg, 2 m wide, r 436.5)
vend_row((-86.58, -86.25, -85.92), R_OUT, FL, [next_look(), BRENDAN, next_look()], "arrivals vending")
vend_row((-85.22, -84.88, -84.54), R_OUT, FU, [next_look(), BRENDAN, next_look()], "resort lobby vending")   # ring U: a palm stands at -86
vend_row((85.92, 86.25, 86.58), R_OUT, FL, [next_look(), BRENDAN, next_look()], "north hall vending")
vend_row((90.3, 90.65, 91.0), R_OUT, FU, [next_look(), BRENDAN, next_look()], "hotel lobby vending")   # beside the lift; a palm stands at 87.5
# --- the food hall: free bays between the kiosks and the kitchens along the outer wall
vend_row((100.95, 101.38), R_OUT, FL, [BRENDAN, next_look()], "food hall vending")
vend_row((112.95, 113.55), R_OUT, FL, [next_look(), next_look()], "food hall vending")
vend_row((123.45, 124.05), R_OUT, FL, [next_look(), next_look()], "food hall vending")
# --- the pool deck: between the infinity pool's end and the Sky Bar; a snack stand under an umbrella
vend_row((-43.08, -42.75, -42.42), R_OUT, FU, [next_look(), BRENDAN, next_look()], "pool deck vending")   # bay -43.5..-42
stand_wall(-44.25, R_OUT, FU, "pool deck snack stand", umbrella=True)                                     # bay -45..-43.5
# --- the spa: water and juice by the entrance; the staff break room
vend_row((-97.0, -96.7), R_OUT, FU, ["vending_machines_c_cirrus", "vending_machines_b_cirrus"], "spa vending")
vend_row((-14.55, -14.05), R_OUT, FU, [next_look(), next_look()], "staff break room vending")   # bay -15..-13.5

# --- the wheel rooms (W1 cinema, W2 galleria, W3 sky garden): r of their walls
W2_RI, W2_RO, W3_RI, W3_RO, W1_RI = 256.0, 290.0, 230.0, 263.0, 223.5
# Galleria: Brendan and two machines on the outer wall facing the bridge; souvenir stands either side; Corpo
# Plaza ficus trees flanking the way in, benches along the promenade, ad stands at the bridge
vend_row((-90.5, -90.0, -89.5), W2_RO, D2_Z, [next_look(), BRENDAN, next_look()], "galleria vending")
stand_wall(-93.3, W2_RO, D2_Z, "galleria souvenir stand")
stand_wall(-86.6, W2_RO, D2_Z, "galleria souvenir stand")
for th_ in (-91.6, -87.3):
    x_, y_ = P(th_, 281.0)
    ficus_xy(x_, y_, D2_Z, yaw=th_ * 7.0, name="galleria Corpo Plaza ficus")
for th_ in (-94.0, -92.4, -86.5, -84.9):
    bench_polar(th_, 268.5, D2_Z, face="in", name="galleria Corpo Plaza bench")
for th_ in (-90.75, -88.05):
    adstand_polar(th_, 259.2, D2_Z, face="in", name="galleria Corpo Plaza ad stand")
# Sky Garden: Brendan and two machines on the outer wall, a coffee stand, ficus trees and benches
vend_row((-89.25, -88.6, -87.95), W3_RO, D3_Z, [next_look(), BRENDAN, next_look()], "sky garden vending")   # clear of the palm at -90.25
stand_wall(-91.9, W3_RO, D3_Z, "sky garden coffee stand")   # the centre bay has no pilasters
for th_, r_ in ((-98.0, 241.5), (-93.0, 241.0), (-86.0, 241.0), (-82.0, 241.5)):
    x_, y_ = P(th_, r_)
    ficus_xy(x_, y_, D3_Z, yaw=th_ * 5.0, name="sky garden Corpo Plaza ficus")
for th_ in (-99.5, -96.5, -83.5, -80.5):
    bench_polar(th_, 252.0, D3_Z, face="in", name="sky garden Corpo Plaza bench")
# Palace Cinema: along the back wall of the top cross-aisle, either side of the way in
vend_row((-94.2, -93.65), W1_RI, D1_Z, [next_look(), BRENDAN], "cinema vending", facing="out")
vend_row((-84.6, -84.05), W1_RI, D1_Z, [next_look(), next_look()], "cinema vending", facing="out")

# --- the Sky Deck (arrival): Brendan and machines against the west glass, machines against the east glass,
# Corpo Plaza ad stands either side of the gangway gate, palms in the north corners
for y_, look in ((-5008.0, None), (-5005.5, BRENDAN), (-5003.0, None)):
    vend_xy(DX0 + 1.5, y_, DECK_Z, -90.0, look or next_look(), "sky deck vending" + (" Brendan" if look else ""))
for y_ in (-5008.0, -5005.5, -5003.0):
    vend_xy(DX1 - 1.5, y_, DECK_Z, 90.0, next_look(), "sky deck vending")
adstand_xy(XC - 6.6, DY0 + 4.0, DECK_Z, -90.0, "sky deck Corpo Plaza ad stand")
adstand_xy(XC + 6.6, DY0 + 4.0, DECK_Z, 90.0, "sky deck Corpo Plaza ad stand")
for x_ in (DX0 + 3.2, DX1 - 3.2):
    palm_xy(x_, DY1 - 6.0, DECK_Z, name="sky deck palm")
stand_xy(XC, DY1 - 0.6, DECK_Z, 180.0, "sky deck snack stand")   # north edge, between the benches

# --- rest stops along the walkways and bridges, between two light pylons (every 16 m on both walls), away from
# the ad billboards and TV poles: two machines (or Brendan and one), a Corpo Plaza bench, an ad stand
def rest_stop(x_wall, side, yc, F, brendan=False, name="rest stop"):
    """side +1: the stop stands on the west wall (x_wall = the west glass), facing east; -1: the east wall."""
    yaw = -90.0 if side > 0 else 90.0
    xb = x_wall + side * 0.75                           # backs 0.75 m off the glass (the floor light strip shows)
    vend_xy(xb, yc - 3.2, F, yaw, next_look(), name + " vending")
    vend_xy(xb, yc - 0.6, F, yaw, BRENDAN if brendan else next_look(), name + (" Brendan" if brendan else " vending"))
    bench_xy(xb + side * 0.32, yc + 2.0, F, yaw, name + " Corpo Plaza bench")
    adstand_xy(xb + side * 0.2, yc + 4.4, F, yaw, name + " Corpo Plaza ad stand")


WX0, WX1 = CX0, CX1   # walkway walls (south spoke walkways and the bridges)
for F_, nm in ((SPOKE_L_Z, "C1"), (SPOKE_U_Z, "C2")):
    rest_stop(WX0, +1, -5066.6, F_, brendan=True, name=nm + " rest stop")
    rest_stop(WX1, -1, -5162.0, F_, name=nm + " rest stop")
    rest_stop(WX0, +1, -5242.6, F_, name=nm + " rest stop")
    rest_stop(WX1, -1, -5354.0, F_, brendan=(nm == "C1"), name=nm + " rest stop")
for F_, nm in ((D1_Z, "C3"), (D2_Z, "C4"), (D3_Z, "C5")):
    rest_stop(WX0, +1, -5066.6, F_, brendan=(nm == "C4"), name=nm + " rest stop")
    rest_stop(WX1, -1, -5194.0, F_, name=nm + " rest stop")
# north walkways: pylons at y -4988.9 - 16k (C7 east wall) / -4973.5 - 16k (C7 west wall); C8 at -4982.5 - 16k
rest_stop(-15006.5, +1, -4949.5, SPOKE_L_Z, brendan=True, name="C7 rest stop")
rest_stop(-14998.5, -1, -4836.9, SPOKE_L_Z, name="C7 rest stop")
rest_stop(-15006.5, +1, -4773.5, SPOKE_L_Z, name="C7 rest stop")
rest_stop(-14998.5, -1, -4644.9, SPOKE_L_Z, name="C7 rest stop")
rest_stop(-14999.5, +1, -4942.5, SPOKE_U_Z, brendan=True, name="C8 rest stop")
rest_stop(-14991.5, -1, -4829.9, SPOKE_U_Z, name="C8 rest stop")
rest_stop(-14999.5, +1, -4766.5, SPOKE_U_Z, name="C8 rest stop")
rest_stop(-14991.5, -1, -4637.9, SPOKE_U_Z, name="C8 rest stop")

# --- Corpo Plaza's two giant holographic fish, swimming in the station's core between the rims and the rings
# (166 x 107 x 52 m paths): one in front of the pool deck and the east casino, one in front of the food hall and
# the hotel's west wing. Their long axis runs along the ring.
for th_, nm in ((-60.0, "core holo fish (pool deck side)"), (115.0, "core holo fish (food hall side)")):
    x_, y_ = P(th_, 350.0)
    p.entity(CP_FISH, (x_, y_, 4155.0), yaw=th_ + 90.0, app="default", name="Corpo Plaza " + nm)
    COUNTS["fish"] += 1
    FURN.append(("fish", nm, round(x_, 2), round(y_, 2), 4155.0, round(th_ + 90.0, 1)))

R10_SUMMARY = {"cuts": len(CUTS), "water": sum(WATER_DONE.values()), "counts": dict(COUNTS),
               "added": len(p.added) - R10_START["meshes"], "elements": len(p.elements) - R10_START["elements"],
               "collisions": len(p.collisions) - R10_START["collisions"]}
print("build10:", R10_SUMMARY)
