# build25 (kit r25; exec'd by build5.py after build24.py, before the shift -- design frame): THE NCX SHIP AT THE SKY
# PORT, THE CYNOSURE ROUND DOORS, ORBITAL AIR ALL OVER THE PALACE, NCX SPACEPORT FITTINGS, BRENDAN'S MACHINES.
#
# The owner (2026-11-18): "add more orbital air signs and add one to the sky entrance add some ncx spaceport assets there
# ... the cynosure bunkers sealed circle doorlock doors to the sky port entrance where arrivals will go through when
# arriving from spaceship also the current spaceship doesnt look like the in game space ship i was asking for the one
# from the ncx spaceport ... model the interior of one with the nusa chairs like the current interior is"
#
#   1. The ship: the game's own Orbital Air rocket from NCX Spaceport (Phantom Liberty's launcher: core stage, the three
#      booster cluster, the red capsule bay, the Orbital Air livery) docked full size beside the Sky Deck, lying along
#      the Sky Port (nose west, livery towards the deck), in place of the space shuttle (int_shuttle_a) that stood there.
#      Its clean core section (rocket z 100..132 m, a round hull 8.7..11.8 m in radius, measured with rays in NCWE
#      Studio) is exactly the passenger cabin's length: the cabin -- the 44 Space Force One (NUSA) seats, walls, floor,
#      ceiling, screen, lights -- stays where it was, now inside the rocket, the axis 7.5 m over its floor. NCWE cut
#      boxes clear the rocket's mesh out of the cabin and the airlock passage to the gangway (as r16 did for the shuttle),
#      and take off the one fin that pointed down at the Staff Residences' roof. Measured clearances: the booster
#      cluster >= 1.0 m over the residences' roof (4408.66), the engine bells >= 0.9 m over the station's hull, the hull
#      >= 0.69 m clear of the cabin's floor edges. Lights: floodlights on the livery, the red bay lit, nav lights, a
#      beacon.
#   2. Two sealed round doors (Phantom Liberty's Cynosure core vault door, q305__cynosure_core_door: the lock-ring door in
#      its round frame) where arrivals walk from the ship to the Sky Deck: the hatch across the gangway at the ship's end
#      (D712, new) and the Sky Deck's gate (D028, the 8 m glass storefront before). Each stands in a bulkhead that closes
#      the gangway's whole section round an octagonal opening: arrivals see the door's lock rings, the deck and the
#      gangway see the green frame. They are station doors like the others (crystal_palace syncs them).
#   3. Orbital Air: its lit 3-D sign at the sky entrance -- over the SKY PORT letters for the deck, and either side of
#      the round door for the arrivals walking up the gangway (the gate's header gets its back face: before, its letters
#      showed through it mirrored) -- every third of the palace's 96 portrait ad billboards turned into an Orbital Air
#      billboard (a dark panel over the frame's face, the airline's lit sign on it), its sign on the cabin's screen and
#      on the cabin wall. (The airline's digital billboards are not used: as plain meshes they show a placeholder.)
#   4. NCX Spaceport on the Sky Deck: the spaceport's departures board (b, upright timetable) and arrivals board (a,
#      on its base) in place of the two ad stands by the gate, and the spaceport's Moon and Mars holograms over the two
#      plinths (in place of the two sculptures).
#   5. Brendan: every Brendan vending machine (16) recorded (R25_LAYOUT["brendans"] -> station.lua): the resource makes
#      them talk (server/brendan.lua, client/brendan.lua).
import math as _m25

R25_LAYOUT = {}
R25_LOG = []
R25_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions),
             "doors": len(R17_LAYOUT["doors"])}


def _log25(msg):
    R25_LOG.append(msg)
    print("build25: " + msg)


def _pos25(o):
    q = o["Transform"]["Position"]
    return (q["X"], q["Y"], q["Z"])


def _yaw25(o):
    q = o["Transform"]["Rotation"]
    assert abs(q.get("X", 0.0)) < 1e-6 and abs(q.get("Y", 0.0)) < 1e-6, (o.get("Name"), q)
    return _m25.degrees(2.0 * _m25.atan2(q.get("Z", 0.0), q.get("W", 1.0)))


def _sc25(o):
    s = o["Transform"]["Scale"]
    return (s["X"], s["Y"], s["Z"])


def _r25(v, n=4):
    v = round(float(v), n)
    return 0.0 if v == 0 else v


def _cross25(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot25(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _quat_basis25(c0, c1, c2):
    """Rotation whose matrix has columns c0, c1, c2 (the images of local x, y, z) -> (x, y, z, w)."""
    m00, m10, m20 = c0
    m01, m11, m21 = c1
    m02, m12, m22 = c2
    tr = m00 + m11 + m22
    if tr > 0:
        s = _m25.sqrt(tr + 1.0) * 2.0
        return ((m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, 0.25 * s)
    if m00 > m11 and m00 > m22:
        s = _m25.sqrt(1.0 + m00 - m11 - m22) * 2.0
        return (0.25 * s, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s)
    if m11 > m22:
        s = _m25.sqrt(1.0 + m11 - m00 - m22) * 2.0
        return ((m01 + m10) / s, 0.25 * s, (m12 + m21) / s, (m02 - m20) / s)
    s = _m25.sqrt(1.0 + m22 - m00 - m11) * 2.0
    return ((m02 + m20) / s, (m12 + m21) / s, 0.25 * s, (m10 - m01) / s)


def _qrot25(q, v):
    """Rotate v by the unit quaternion q = (x, y, z, w)."""
    x, y, z, w = q
    t = (2.0 * (y * v[2] - z * v[1]), 2.0 * (z * v[0] - x * v[2]), 2.0 * (x * v[1] - y * v[0]))
    return (v[0] + w * t[0] + (y * t[2] - z * t[1]), v[1] + w * t[1] + (z * t[0] - x * t[2]),
            v[2] + w * t[2] + (x * t[1] - y * t[0]))


# ================================================================================================ 1. the NCX ship
p.folder("CP Sky Port", "#5FB3FF")
_hull25 = sorted(k for k, o in p.added.items() if "\\int_shuttle_a\\" in ((o.get("Mesh") or {}).get("Path") or ""))
assert len(_hull25) == 10, ("the shuttle's hull meshes", len(_hull25))
_hlights25 = sorted(k for k, o in p.elements.items() if o.get("Name") == "shuttle hull light")
assert len(_hlights25) == 5, ("the shuttle's hull lights", len(_hlights25))
for _k in _hull25 + _hlights25:
    p.delete(_k)

ROCKET25 = "ep1\\vehicles\\special\\orbital_air_rocket\\entities\\meshes\\orbital_air_rocket_ext01_%s.mesh"
SHIP_TAIL_X = SX0 + 136.0        # the rocket's own origin (its tail, z 0): -14869.5
SHIP_Y = SY0                     # its axis over the cabin's middle line
SHIP_Z = SZ0 + 7.5               # 4423.5: its axis, 7.5 m over the cabin's floor
SHIP_ROLL = -90.0                # lying down: its z (length) to world -X (nose west), its x up, its y (livery) north
SHIP_Q = (0.0, -_m25.sqrt(0.5), 0.0, _m25.sqrt(0.5))


def ship_w(xl, yl, zl):
    """Rocket-local (x up, y north, z along it from the tail) -> world (design frame)."""
    return (SHIP_TAIL_X - zl, SHIP_Y + yl, SHIP_Z + xl)


def ship_l(x, y, z):
    """World (design frame) -> rocket-local (x, y, z)."""
    return (z - SHIP_Z, y - SHIP_Y, SHIP_TAIL_X - x)


# the transform matches the rotation NCWE writes for roll -90 (ncwe_builder.quat) and maps the rocket's axes as above
_qchk = transform((0, 0, 0), 0.0, 0.0, SHIP_ROLL)["Rotation"]
assert abs(_qchk["Y"] - SHIP_Q[1]) < 1e-6 and abs(_qchk["W"] - SHIP_Q[3]) < 1e-6, _qchk
for _v, _want in (((1, 0, 0), (0, 0, 1)), ((0, 1, 0), (0, 1, 0)), ((0, 0, 1), (-1, 0, 0))):
    _got = _qrot25(SHIP_Q, _v)
    assert all(abs(_got[i] - _want[i]) < 1e-9 for i in range(3)), (_v, _got)
# the cabin's ends sit at the core's clean section, rocket z 100 (east end) and 132 (west end, the screen wall)
assert abs(ship_l(SX0 - CAB[0], SY0, SZ0)[2] - 100.0) < 1e-6 and abs(ship_l(SX0 - CAB[1], SY0, SZ0)[2] - 132.0) < 1e-6


def _cut25(lo, hi):
    """An NCWE cut box over rocket-local lo..hi (x, y, z), in the editor's Y-up view space (build10's _gtv)."""
    c = tuple((lo[i] + hi[i]) / 2.0 for i in range(3))
    v = _gtv(c)
    return {"op": "cut", "Center": {"X": _r25(v[0]), "Y": _r25(v[1]), "Z": _r25(v[2])},
            "Rotation": {"IsIdentity": True, "X": 0.0, "Y": 0.0, "Z": 0.0, "W": 1.0},
            "HalfSize": {"X": _r25((hi[0] - lo[0]) / 2.0), "Y": _r25((hi[2] - lo[2]) / 2.0), "Z": _r25((hi[1] - lo[1]) / 2.0)},
            "Jambs": False}


def _box_l25(x0, x1, y0, y1, z0, z1):
    """A world (design) box -> its rocket-local min / max."""
    a, b = ship_l(x0, y0, z0), ship_l(x1, y1, z1)
    return tuple(min(a[i], b[i]) for i in range(3)), tuple(max(a[i], b[i]) for i in range(3))


# the cabin (walls 0.15 m beyond its sides, the floor's tiles, the ceiling's), the airlock passage north to the gangway
CABIN_BOX25 = (SX0 - CAB[1] - 0.1, SX0 - CAB[0] + 0.1, SY0 - CAB[3] - 0.15, SY0 - CAB[2] + 0.15, SZ0 - 0.05, SZ0 + CABIN_H + 0.15)
PASSAGE_BOX25 = (SX0 + 6.0 - 0.15, SX0 + 10.0 + 0.15, SY0 + 3.5, SY0 + 10.0, SZ0 - 0.05, SZ0 + CABIN_H + 0.15)
FIN_LOCAL25 = ((-20.0, -2.5, 102.0), (-12.0, 2.5, 128.0))       # the fin that pointed down at the residences' roof
_cuts25 = [_cut25(*_box_l25(*CABIN_BOX25)), _cut25(*_box_l25(*PASSAGE_BOX25)), _cut25(*FIN_LOCAL25)]
SHIP_PARTS25 = {}
for _part, _nm in (("chassis", "NCX ship chassis"), ("boosters", "NCX ship boosters"),
                   ("chassis_stickers", "NCX ship Orbital Air livery")):
    _k = p.mesh(ROCKET25 % _part, (SHIP_TAIL_X, SHIP_Y, SHIP_Z), roll=SHIP_ROLL, name=_nm)
    SHIP_PARTS25[_part] = _k
_oc = p.added[SHIP_PARTS25["chassis"]]
_oc["MeshEdit"] = {"Id": SHIP_PARTS25["chassis"], "Name": _oc["Name"], "Source": dict(_oc["Mesh"]), "SourceFingerprint": None,
                   "Ops": _cuts25, "AllLods": True}
# lights: floodlights on the livery (north side, between the hull and the deck), the red capsule bay, nav lights, beacon
for _x in (-15032.0, -15012.0, -14962.0, -14938.0):
    p.light((_x, SY0 + 15.5, SZ0 + 1.2), 2200, 20, temp=5200, name="NCX ship floodlight")
for _dy in (-6.5, 6.5):
    p.light((SHIP_TAIL_X - 148.0, SY0 + _dy, SHIP_Z), 900, 8, color=(1.0, 0.32, 0.2), name="NCX ship bay light")
p.light(ship_w(0.0, -4.2, 170.0), 700, 4, color=(1.0, 0.12, 0.12), name="NCX ship nav light (port)")
p.light(ship_w(0.0, 4.2, 170.0), 700, 4, color=(0.15, 1.0, 0.3), name="NCX ship nav light (starboard)")
p.light(ship_w(23.0, 0.0, 14.0), 900, 6, temp=7000, name="NCX ship beacon")
for _zl in (60.0, 116.0, 150.0):         # its back, lit for the dome's and the deck's view from above
    p.light(ship_w(14.0, 6.0, _zl), 1500, 16, temp=4600, name="NCX ship top light")
R25_LAYOUT["ship"] = {"rocket": ROCKET25 % "chassis", "parts": sorted(SHIP_PARTS25), "tail": (SHIP_TAIL_X, SHIP_Y, SHIP_Z),
                      "roll": SHIP_ROLL, "length": 176.4, "cabin_core_z": (100.0, 132.0),
                      "cuts": {"cabin": CABIN_BOX25, "passage": PASSAGE_BOX25, "fin_local": FIN_LOCAL25},
                      "removed": {"hull": len(_hull25), "hull_lights": len(_hlights25)},
                      "measured": {"booster_over_roof": 1.0, "bells_over_hull": 0.9, "hull_under_cabin_edges": 0.69}}
_log25("the NCX ship: the Orbital Air rocket (%s) tail at %.1f, axis y %.1f z %.1f, roll %.0f; %d shuttle hull meshes and %d "
       "hull lights gone; the chassis cut out of the cabin %s, the passage %s and the down fin" % (
           ", ".join(sorted(SHIP_PARTS25)), SHIP_TAIL_X, SHIP_Y, SHIP_Z, SHIP_ROLL, len(_hull25), len(_hlights25),
           tuple(round(v, 2) for v in CABIN_BOX25), tuple(round(v, 2) for v in PASSAGE_BOX25)))

# ================================================================================================ 2. the round doors
CYNO25 = "ep1\\items\\quest\\q305__cynosure_core_door.ent"
ROUND25 = {"centre": 0.95,      # the bore's centre over the floor (its bottom 0.14 m under the floor: the floor runs through)
           "bore": 1.09,        # the bore's radius (rays in Studio)
           "apothem": 1.12,     # the bulkhead's octagonal opening, just round the bore
           "disc": 2.33,        # the frame's green disc (+y side of the door)
           "wall_off": 0.3}     # the bulkhead's plane this far on the disc's side of the door's origin
DOOR_PROPS25 = dict(DOOR_PROPS, Opening="HINGED_SIDE_TWO")     # the template's own opening (its record)
OPEN_W25 = round(2.0 * ROUND25["apothem"], 2)                  # 2.24
OPEN_H25 = round(ROUND25["centre"] + ROUND25["apothem"], 2)     # 2.07


def slab25(cface, dl, dh, nf, L, H, name):
    """An Arasaka wall panel L x H whose front face is centred on cface, running along dl, rising along dh, facing nf
    (world unit vectors). No collision."""
    a = A["AR_WALL"]
    thick = a["max"][1]
    if _dot25(_cross25(dl, nf), dh) < 0:
        dl = (-dl[0], -dl[1], -dl[2])
    piv = tuple(cface[i] - (dl[i] * (-L / 2.0) + nf[i] * thick + dh[i] * (H / 2.0)) for i in range(3))
    q = _quat_basis25(dl, nf, dh)
    k = p.mesh(a["path"], piv, scale=(L / 6.0, 1.0, H / 4.0), name=name)
    p.added[k]["Transform"]["Rotation"] = {"IsIdentity": False, "X": _r25(q[0], 7), "Y": _r25(q[1], 7),
                                           "Z": _r25(q[2], 7), "W": _r25(q[3], 7)}
    return k


def round_door25(cx, y_line, floor, half_w, height, name):
    """A bulkhead across a north-south passage at y_line (x cx-half_w .. cx+half_w, floor .. floor+height) round an
    octagonal opening, and the round door in it: the door's green disc faces north, its lock rings south.
    Returns (the door element, its origin)."""
    A_ = ROUND25["apothem"]
    zc = floor + ROUND25["centre"]
    n = (0.0, 1.0)
    pieces = 0
    pieces += fill((cx - half_w, y_line), (cx - A_, y_line), floor, height, n, False, name + " bulkhead wall")
    pieces += fill((cx + A_, y_line), (cx + half_w, y_line), floor, height, n, False, name + " bulkhead wall")
    pieces += fill((cx - A_, y_line), (cx + A_, y_line), zc + A_, floor + height - (zc + A_), n, False, name + " bulkhead wall")
    # the octagon's four slanted sides (on the lock-ring face; the disc covers them on the other), 1 cm proud
    for al in (45.0, 135.0, 225.0, 315.0):
        o = (_m25.cos(_m25.radians(al)), 0.0, _m25.sin(_m25.radians(al)))
        t = (-o[2], 0.0, o[0])
        c = (cx + o[0] * (A_ + 0.3), y_line - 0.01, zc + o[2] * (A_ + 0.3))
        slab25(c, t, o, (0.0, -1.0, 0.0), 1.1, 0.6, name + " bulkhead corner")
        pieces += 1
    pos = (cx, y_line - ROUND25["wall_off"], zc)
    oid = p._element("door %s" % name, {"Kind": 5, "Resource": CYNO25, "Appearance": "", "ResourceExtension": ".ent",
                                         "Door": dict(DOOR_PROPS25)}, pos, yaw=0.0)
    # amber warning lights either side (the airlock), a cold light on the disc
    p.light((cx, y_line - 1.6, floor + 3.1), 500, 4.5, color=(1.0, 0.55, 0.15), name=name + " airlock light")
    p.light((cx, y_line + 1.4, floor + 2.9), 450, 4.5, color=(0.55, 0.85, 1.0), name=name + " airlock light")
    return oid, pos, pieces


p.folder("CP Doors", "#C9A86A")
# -- D028: the Sky Deck's gate (an 8 m glass storefront) becomes the round door in a bulkhead
_d028 = next(d for d in R17_LAYOUT["doors"] if d["id"] == "D028")
assert _d028["name"] == "sky deck gate" and _d028["fitting"] == "storefront" and abs(_d028["cy"] - DY0) < 0.05, _d028
p.delete(_d028["element"])
_gone25 = []
for _tab in (p.added, p.collisions):
    for _k, _o in list(_tab.items()):
        _nm = _o.get("Name") or ""
        if _nm.startswith("door side panel") or _nm.startswith("door transom"):
            _q = _pos25(_o)
            if abs(_q[0] - XC) <= 4.6 and abs(_q[1] - DY0) <= 0.8 and DECK_Z - 0.5 <= _q[2] <= DECK_Z + 4.0:
                _gone25.append(_k)
assert len(_gone25) == 7, ("the gate's storefront panels (4) and their collision (3)", len(_gone25))
for _k in _gone25:
    p.delete(_k)
_el, _pos, _np = round_door25(XC, DY0, DECK_Z, (CX1 - CX0) / 2.0, 3.6, "D028 sky deck gate")
_d028.update({"fitting": "round", "glass": False, "x": round(_pos[0], 3), "y": round(_pos[1], 3), "z": round(DECK_Z, 3),
              "cx": round(XC, 3), "cy": round(DY0, 3), "yaw": 0.0, "w": OPEN_W25, "h": OPEN_H25, "nx": 0.0, "ny": 1.0,
              "element": _el})
ROUND_DOORS25 = [{"id": "D028", "pieces": _np, "plane": DY0}]
# -- D712: the hatch across the gangway at the ship's end (3 m short of it: the lock rings face the airlock)
HATCH_Y25 = DOOR_Y + 3.0
assert len(R17_LAYOUT["doors"]) == 711, len(R17_LAYOUT["doors"])
_el, _pos, _np = round_door25(XC, HATCH_Y25, DECK_Z, (CX1 - CX0) / 2.0, 3.6, "D712 sky port hatch")
_s1, _s2 = sector_of(XC, HATCH_Y25 + 1.2, DECK_Z + 1.0), sector_of(XC, HATCH_Y25 - 1.2, DECK_Z + 1.0)
R17_LAYOUT["doors"].append({
    "id": "D712", "name": "sky port hatch", "src": "hatch", "kind": "gate", "fitting": "round", "glass": False,
    "x": round(_pos[0], 3), "y": round(_pos[1], 3), "z": round(DECK_Z, 3), "cx": round(XC, 3), "cy": round(HATCH_Y25, 3),
    "yaw": 0.0, "w": OPEN_W25, "h": OPEN_H25, "nx": 0.0, "ny": 1.0, "guard": None,
    "sectors": [_s1["id"] if _s1 else None, _s2["id"] if _s2 else None], "element": _el})
ROUND_DOORS25.append({"id": "D712", "pieces": _np, "plane": HATCH_Y25})
# the gangway's end: a lintel over the passage's 3 m mouth up to the gangway's 3.6 m roof (the shuttle's door frame
# closed it before)
fill((XC - 2.0, DOOR_Y + 0.05), (XC + 2.0, DOOR_Y + 0.05), SZ0 + CABIN_H, 3.6 - CABIN_H, (0.0, 1.0), False,
     "gangway end lintel")
# r24's accent strips (the lights project): the four at the gate stood against the storefront's glass (one inside the
# new bulkhead, one 0.5 m out on the gangway's floor); they go to the bulkhead's two faces, and the hatch's bulkhead
# gets the same four (the gangway's cyan look)
import copy as _cp25
_gate24 = sorted((k for k, o in LIGHTS_P.added.items() if o.get("Name") == "accent floor line"
                  and abs(_pos25(o)[0] - XC) < 4.0 and abs(_pos25(o)[1] - DY0) < 0.8 and abs(_pos25(o)[2] - DECK_Z) < 0.1),
                 key=lambda k: (_pos25(LIGHTS_P.added[k])[0], _yaw25(LIGHTS_P.added[k])))
assert len(_gate24) == 4, ("the strips at the Sky Deck's gate", len(_gate24))
_strip_m25 = 0.0
for _k in _gate24:
    _o = LIGHTS_P.added[_k]
    _o["Transform"]["Position"]["Y"] = round(DY0, 4)
    _c = _cp25.deepcopy(_o)
    _nid = "a:" + uuid.uuid4().hex
    _c["Id"] = _nid
    _c["Transform"]["Position"]["Y"] = round(HATCH_Y25, 4)
    LIGHTS_P.added[_nid] = _c
    if _k in LIGHTS_P.outliner["Entries"]:
        LIGHTS_P.outliner["Entries"][_nid] = dict(LIGHTS_P.outliner["Entries"][_k])
    _strip_m25 += _c["Transform"]["Scale"]["X"] * 0.728
R24_LAYOUT["strips"] += 4
R24_LAYOUT["by_kind"]["floor edges"] += 4
R24_LAYOUT["metres"] = round(R24_LAYOUT["metres"] + _strip_m25, 1)
_col25 = next((c_ for c_, look_ in _L24.LOOK.items() if look_ == LIGHTS_P.added[_gate24[0]]["Mesh"]["Appearance"]), None)
if _col25 in R24_LAYOUT["by_colour"]:
    R24_LAYOUT["by_colour"][_col25] += 4
R25_LAYOUT["lights"] = {"moved": len(_gate24), "added": 4, "plane": DY0, "hatch_plane": HATCH_Y25, "colour": _col25,
                        "metres": round(_strip_m25, 2)}
R25_LAYOUT["round_doors"] = {"template": CYNO25, "opening": DOOR_PROPS25["Opening"], "dims": dict(ROUND25),
                             "open_w": OPEN_W25, "open_h": OPEN_H25, "doors": ROUND_DOORS25,
                             "removed": {"storefront_pieces": len(_gone25)}}
_log25("round doors: D028 (the Sky Deck gate, its storefront's %d pieces gone) and D712 (the hatch at y %.2f), %s, "
       "bulkheads of %s pieces, opening %.2f x %.2f m" % (len(_gone25), HATCH_Y25, CYNO25.split("\\")[-1],
                                                          "/".join(str(d["pieces"]) for d in ROUND_DOORS25), OPEN_W25, OPEN_H25))

# ================================================================================================ 3. Orbital Air
p.folder("CP Orbital Air (r25)", "#22D8E2")
OA_LOGO25 = "base\\environment\\decoration\\advertising\\signage\\corporation\\corporation_b_orbital_air.mesh"
OA_LOGO_DIM = {"x": (-14.935, 14.924), "y": (-0.003, 0.869), "z": (-10.078, 10.105)}    # its letters face +y
# The airline's digital billboards (digital_billboard_*_orbital_air.mesh) are NOT used: their screen wears
# digital_billboards_rating_temp.mi, a placeholder (magenta, a yellow band) that the game's ad system dresses at run time
# -- placed as plain meshes they show the placeholder (seen in NCWE Studio, r25 QA). The airline's own sign (its lit
# letters, corporation_b_orbital_air.mesh) is what the palace shows instead, on a dark panel where it covers an ad.
# -- the sky entrance: over the SKY PORT letters on the gate's header, facing the deck
_hdr25 = [k for k, o in p.added.items() if o.get("Name") == "sky deck gate header"]
assert len(_hdr25) == 1, ("the gate's header", len(_hdr25))
_ht25 = p.added[_hdr25[0]]["Transform"]
assert _ht25["Rotation"].get("IsIdentity") and abs(_ht25["Position"]["X"] - (XC + 4.0)) < 0.01 and \
    abs(_ht25["Position"]["Y"] - (DY0 - A["AR_WALL"]["max"][1])) < 0.01 and abs(_ht25["Position"]["Z"] - (DECK_Z + 3.6)) < 0.01 and \
    abs(_ht25["Scale"]["X"] * 6.0 - 8.0) < 0.01 and abs(_ht25["Scale"]["Z"] * 4.0 - 3.4) < 0.01, _ht25
HEADER_TOP25 = DECK_Z + 7.0       # the header's top: the deck's glass roof
SIGN_S25 = 0.115
SIGN_Z25 = DECK_Z + 5.77          # 3.43 x 2.32 m: 4420.61 .. 4422.93, 7 cm under the header's top (the glass roof)
p.mesh(OA_LOGO25, (XC, DY0 + 0.05, SIGN_Z25), yaw=0.0, scale=SIGN_S25, name="Orbital Air sign (Sky Port)")
p.light((XC, DY0 + 2.8, DECK_Z + 6.2), 450, 6, color=(0.55, 0.9, 1.0), name="Orbital Air sign light")
# -- the header had one face (the deck's): from the gangway its letters showed through it, mirrored. Its back face: an
#    Arasaka panel facing the gangway, back to back with it as every bulkhead is.
p.folder("CP Sky Port", "#5FB3FF")
chord_wall((XC - 4.0, DY0), (XC + 4.0, DY0), DECK_Z + 3.6, [(A["AR_WALL"], 3.4)], (0.0, -1.0),
           name="sky deck gate header (gangway side)", collision=False)
p.folder("CP Orbital Air (r25)", "#22D8E2")
# -- for the arrivals walking up the gangway from the ship: the airline's sign either side of the round door, on the
#    bulkhead's gangway face, clear of the door's lock rings (1.6 m out) and under the gangway's roof beam (its foot
#    2.75 m over the deck). (Over the beam the header shows only through the gangway's glass roof: r25 QA in Studio.)
_beam25 = [o for o in p.added.values() if o.get("Name") == "sky port gangway roof beam" and
           abs(_pos25(o)[1] - DY0) < 0.05]
assert len(_beam25) == 1, ("the gangway's roof beam at the gate", len(_beam25))
BEAM_FOOT25 = DECK_Z + 2.749      # its box: 0.6 m deep, centred 3.05 m over the deck (QA: z 4418.749 .. 4419.351)
assert abs(_pos25(_beam25[0])[2] - (DECK_Z + 3.05)) < 0.01, _pos25(_beam25[0])
ARR_S25 = 0.067                   # 2.0 x 1.35 m
ARR_Z25 = DECK_Z + 1.95           # 1.27 .. 2.63 m over the deck
ARR_DX25 = 2.875                  # their centres: between the lock rings and the gangway's sides (4 m out)
ARR25 = []
for _sx in (-1.0, 1.0):
    _ak = p.mesh(OA_LOGO25, (XC + _sx * ARR_DX25, DY0 - 0.05, ARR_Z25), yaw=180.0, scale=ARR_S25,
                 name="Orbital Air sign (Sky Port, arrivals)")
    ARR25.append({"x": XC + _sx * ARR_DX25, "y": DY0 - 0.05, "z": ARR_Z25, "id": _ak})
assert ARR_Z25 + OA_LOGO_DIM["z"][1] * ARR_S25 < BEAM_FOOT25 - 0.1
# -- every third portrait ad billboard (each walkway, bridge and ring in turn) becomes the airline's: a dark panel over
#    the frame's whole face (1.5 cm in front of it) and the airline's lit sign on it, 4/5 of its width, over its middle
BILL_ASSET25 = "billboard_frame_a_screen_a.mesh"
BILL_DIM25 = {"w": 5.898, "h": 10.42, "face": 0.1}      # billboard_frame_a_screen_a: x +-2.949, y +-0.1 (its face +y), z +-5.21
OA_PANEL_OFF25 = 0.015
OA_BILL_LOGO25 = 0.8 * BILL_DIM25["w"] / (OA_LOGO_DIM["x"][1] - OA_LOGO_DIM["x"][0])     # the sign's scale per unit of the frame's
_bills25 = {}
for _k, _o in p.added.items():
    if ((_o.get("Mesh") or {}).get("Path") or "").endswith(BILL_ASSET25):
        _bills25.setdefault(_o.get("Name") or "?", []).append(_k)
_nb25 = sum(len(v) for v in _bills25.values())
assert _nb25 == 96, ("portrait ad billboards", _nb25)
OA_BILLS25 = []
for _nm in sorted(_bills25):
    _ks = _bills25[_nm]

    def _ang25(k):
        q = _pos25(p.added[k])
        return (round(_m25.degrees(_m25.atan2(q[1] - CY, q[0] - CX)), 3), round(q[2], 2), round(q[0], 2), round(q[1], 2))
    _ks.sort(key=_ang25)
    for _i, _k in enumerate(_ks):
        if _i % 3 != 1:
            continue
        _o = p.added[_k]
        _q, _yw, _s = _pos25(_o), _yaw25(_o), _sc25(_o)
        assert abs(_s[0] - _s[1]) < 1e-6 and abs(_s[0] - _s[2]) < 1e-6, (_nm, _s)
        _nx, _ny = -_m25.sin(_m25.radians(_yw)), _m25.cos(_m25.radians(_yw))
        _tx, _ty = _m25.cos(_m25.radians(_yw)), _m25.sin(_m25.radians(_yw))
        _f = BILL_DIM25["face"] * _s[0] + OA_PANEL_OFF25          # the panel's face, from the frame's pivot
        _pk = slab25((_q[0] + _nx * _f, _q[1] + _ny * _f, _q[2]), (_tx, _ty, 0.0), (0.0, 0.0, 1.0), (_nx, _ny, 0.0),
                     round(BILL_DIM25["w"] * _s[0], 4), round(BILL_DIM25["h"] * _s[0], 4), _nm + " (Orbital Air panel)")
        _ls = round(OA_BILL_LOGO25 * _s[0], 5)
        _lf = _f + 0.03 - OA_LOGO_DIM["y"][0] * _ls                 # the sign's back 3 cm off the panel
        _lk = p.mesh(OA_LOGO25, (_q[0] + _nx * _lf, _q[1] + _ny * _lf, _q[2] + 0.9 * _s[0]), yaw=_yw, scale=_ls,
                     name=_nm + " (Orbital Air)")
        OA_BILLS25.append({"billboard": _k, "panel": _pk, "logo": _lk, "name": _nm, "x": round(_q[0], 3),
                           "y": round(_q[1], 3), "z": round(_q[2], 3), "yaw": round(_yw, 3), "scale": _s[0],
                           "logo_scale": _ls})
# -- the cabin (r42: one model, models/m_rocket.py -- floor, walls with their windows, bins, ceiling, the front screen --
#    and its shades, shut: outside is the hull; the same model flies round a rider, client/rocket.lua): its origin under
#    its middle, its nose the ship's (world -X)
CABIN25 = (SX0 - (CAB[0] + CAB[1]) / 2.0, SY0, SZ0)
CABIN_YAW25 = 90.0
_cs25 = p.mesh(custom("cp_shuttle_cabin")["path"], CABIN25, yaw=CABIN_YAW25, name="shuttle cabin shell")
_ch25 = p.mesh(custom("cp_shuttle_shades")["path"], CABIN25, yaw=CABIN_YAW25, name="shuttle cabin shades")
# over the portal, from the airlock's passage (3 m high, the portal 2.36): a dark plate on the cabin wall's far side
slab25((SX0 + 8.0, SY0 + 3.76, SZ0 + 2.36 + (CABIN_H - 2.36) / 2.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), 4.0, CABIN_H - 2.36,
       "shuttle airlock lintel")
# the hatch's leaf and the engines' fire are only ever each game's props: a copy of each at 1 % in dock 1's hull, so the
# package has them
for _i25, _key25 in enumerate(("cp_shuttle_leaf", "cp_rocket_flame")):
    p.mesh(custom(_key25)["path"], (CABIN25[0] + 0.5 * _i25, CABIN25[1] - 5.2, CABIN25[2] + 1.0), yaw=CABIN_YAW25, scale=0.01,
           name="rocket ride model (in the package: each game's props draw it)")
R25_LAYOUT["orbital_air"] = {"sky_entrance": {"x": XC, "y": DY0 + 0.05, "z": SIGN_Z25, "scale": SIGN_S25,
                                              "header_top": HEADER_TOP25,
                                              "arrivals": {"signs": ARR25, "scale": ARR_S25, "beam_foot": BEAM_FOOT25}},
                             "billboards": OA_BILLS25, "billboards_total": _nb25,
                             "billboard_dims": BILL_DIM25, "panel_offset": OA_PANEL_OFF25,
                             "cabin": {"shell": _cs25, "shades": _ch25, "at": CABIN25, "yaw": CABIN_YAW25}}
_log25("Orbital Air: the signs at the Sky Port's gate (%.2f x %.2f m over it facing the deck, two %.2f x %.2f m beside the "
       "round door facing the gangway), %d of the %d portrait billboards" % (
           (OA_LOGO_DIM["x"][1] - OA_LOGO_DIM["x"][0]) * SIGN_S25, (OA_LOGO_DIM["z"][1] - OA_LOGO_DIM["z"][0]) * SIGN_S25,
           (OA_LOGO_DIM["x"][1] - OA_LOGO_DIM["x"][0]) * ARR_S25, (OA_LOGO_DIM["z"][1] - OA_LOGO_DIM["z"][0]) * ARR_S25,
           len(OA_BILLS25), _nb25))

# ================================================================================================ 4. NCX Spaceport on the Sky Deck
p.folder("CP Sky Port", "#5FB3FF")
NCX_BOARD25 = "ep1\\environment\\decoration\\advertising\\signage\\spaceport\\spaceport_info_board_a.mesh"
NCX_BOARD_B25 = "ep1\\environment\\decoration\\advertising\\signage\\spaceport\\spaceport_info_board_b.mesh"
NCX_BASE25 = "ep1\\environment\\decoration\\advertising\\signage\\spaceport\\spaceport_info_board_addon_base_a.mesh"
# The two boards' screens, seen in NCWE Studio (r25 QA): board a's "departures" is the landscape timetable turned on
# its side (and "default" too, "horizontal" blank); its "arrivals_vertical" is upright. Board b (its own foot, 1.68 x
# 4.89 m) "departures" is the upright departures timetable (Crystal Palace among its destinations). So: departures on
# board b, arrivals on board a on its base.
NCX_MOON25 = "ep1\\environment\\decoration\\advertising\\holograms\\spaceport\\moon_holo.mesh"
NCX_MARS25 = "ep1\\environment\\decoration\\advertising\\holograms\\spaceport\\mars_holo.mesh"
# -- the departures and arrivals boards stand where the two Corpo Plaza ad stands stood by the gate
_stands25 = sorted((k for k, o in p.elements.items() if o.get("Name") == "sky deck Corpo Plaza ad stand"),
                   key=lambda k: _pos25(p.elements[k])[0])
_standc25 = [k for k, o in p.collisions.items() if o.get("Name") == "sky deck Corpo Plaza ad stand collision"]
assert len(_stands25) == 2 and len(_standc25) == 2, (len(_stands25), len(_standc25))
NCX_BOARDS25 = []
for _k, (_app, _what) in zip(_stands25, (("departures", "departures"), ("arrivals_vertical", "arrivals"))):
    _q = _pos25(p.elements[_k])
    if _what == "departures":
        p.mesh(NCX_BOARD_B25, (_q[0], _q[1], DECK_Z), yaw=0.0, app=_app, name="NCX %s board" % _what)
        p.box((_q[0], _q[1], DECK_Z + 2.45), (1.75, 0.42, 4.9), name="NCX info board collision")
        _mesh = "b"
    else:
        p.mesh(NCX_BASE25, (_q[0], _q[1], DECK_Z), yaw=0.0, name="NCX info board base")
        p.mesh(NCX_BOARD25, (_q[0], _q[1], DECK_Z + 0.173), yaw=0.0, app=_app, name="NCX %s board" % _what)
        p.box((_q[0], _q[1], DECK_Z + 2.1), (2.05, 0.4, 4.2), name="NCX info board collision")
        _mesh = "a"
    p.light((_q[0], _q[1] + 1.3, DECK_Z + 3.3), 500, 4, color=(0.55, 0.85, 1.0), name="NCX info board glow")
    NCX_BOARDS25.append({"what": _what, "appearance": _app, "board": _mesh, "x": round(_q[0], 3), "y": round(_q[1], 3)})
for _k in _stands25 + _standc25:
    p.delete(_k)
# -- the Moon and Mars holograms over the two plinths (the sculptures go; the plinths and their collision stay)
_sculpt25 = sorted((k for k, o in p.added.items() if o.get("Name") == "T1 Sky Deck sculpture"),
                   key=lambda k: _pos25(p.added[k])[0])
assert len(_sculpt25) == 2, len(_sculpt25)
NCX_HOLOS25 = []
HOLO_S25 = 0.75
for _k, (_mesh, _what, _col) in zip(_sculpt25, ((NCX_MOON25, "Moon", (0.6, 0.8, 1.0)), (NCX_MARS25, "Mars", (1.0, 0.45, 0.25)))):
    _q = _pos25(p.added[_k])
    _zc = _q[2] + 0.25 + 2.3 * HOLO_S25          # its foot 0.25 m over the plinth's top
    p.mesh(_mesh, (_q[0], _q[1], _zc), yaw=0.0, scale=HOLO_S25, name="NCX %s hologram" % _what)
    p.light((_q[0], _q[1], _q[2] + 0.35), 900, 6, color=_col, name="NCX %s hologram glow" % _what)
    NCX_HOLOS25.append({"what": _what, "x": round(_q[0], 3), "y": round(_q[1], 3), "z": round(_zc, 3), "scale": HOLO_S25})
    p.delete(_k)
R25_LAYOUT["ncx"] = {"boards": NCX_BOARDS25, "holograms": NCX_HOLOS25}
_log25("NCX Spaceport on the Sky Deck: %s boards, %s holograms" % (
    " and ".join(b["what"] for b in NCX_BOARDS25), " and ".join(h["what"] for h in NCX_HOLOS25)))

# ================================================================================================ 5. Brendan's machines
_br25 = []
for _k, _o in p.elements.items():
    _nm = _o.get("Name") or ""
    if _nm.endswith(" Brendan"):
        _q = _pos25(_o)
        _s = sector_of(_q[0], _q[1], _q[2] + 1.0)
        _br25.append({"name": _nm[:-len(" Brendan")], "x": round(_q[0], 3), "y": round(_q[1], 3), "z": round(_q[2], 3),
                      "yaw": round(_yaw25(_o), 2), "sector": _s["id"] if _s else None, "element": _k})
_br25.sort(key=lambda b: (b["z"], b["name"], b["x"], b["y"]))
for _i, _b in enumerate(_br25):
    _b["id"] = "B%02d" % (_i + 1)
assert len(_br25) == 16, ("Brendan machines", len(_br25))
R25_LAYOUT["brendans"] = _br25
_log25("Brendan: %d machines (%s)" % (len(_br25), ", ".join("%s %s" % (b["id"], b["name"]) for b in _br25)))

R25_LAYOUT["counts"] = {"meshes": len(p.added) - R25_START["meshes"], "elements": len(p.elements) - R25_START["elements"],
                        "collisions": len(p.collisions) - R25_START["collisions"],
                        "doors": len(R17_LAYOUT["doors"]) - R25_START["doors"]}
_log25("net: %+d meshes, %+d elements, %+d collisions, %+d door(s): %d doors" % (
    R25_LAYOUT["counts"]["meshes"], R25_LAYOUT["counts"]["elements"], R25_LAYOUT["counts"]["collisions"],
    R25_LAYOUT["counts"]["doors"], len(R17_LAYOUT["doors"])))
