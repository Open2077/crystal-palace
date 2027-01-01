# build28 (kit r28a; exec'd by build5.py after build27.py, before the shift -- design frame): THE SKY DECK A PERFECT
# CIRCLE, THREE DOCKS 120 DEGREES APART, NCX SPACEPORT ARRIVAL CHECKPOINTS WITH SCANNERS AND A STAFF DESK AT EACH.
#
# The owner (2026-11-19): "the sky deck needs arrival entrance and desk for staff and checkpoints like ncx spaceport has
# with scanners that scan the arrival players maybe extend the lobby out some also i need 1 or 2 more shuttles and
# entrances around the lobby skydeck for arrivals same as we got it now maybe clone it and extend off what we have make
# it wrap around in a perfect circle around the skydeck lobby". Asked: 3 docks 120 degrees apart; scan and log (a light
# sweep, a sound, a "scan complete" readout, each scan listed for staff at the desk and in the staff monitor, never
# blocking anyone).
#
#   1. The lobby: the Sky Deck's 44 m square becomes a circle 66 m across round the lift core (r 33.0 about the station's
#      axis): its square walls, columns, glass roof, benches, edge lights and glows go (main project); the square's floor
#      stays and four caps of floor (and of glass roof) fill the circle round it; a glass wall (its base and top bands
#      as before) on 60 chords, columns every 18 degrees, benches facing space, edge lights and glows round it. What stood
#      against the square's walls (the vending machines and Brendan, the snack stand, the trash cans, the planters, the
#      T1 plates) moves out to the new wall, square to it.
#   2. Dock 1 (the one that was there, south): its airlock gate (D028, Cynosure's door in its bulkhead, r27) moves out
#      11.0 m to the circle (its deck face on it), with the SKY PORT portal and the Orbital Air signs over it; its gangway
#      is built again from the gate to the ship (19 m instead of 30: the chamber between the two airlock doors is 14.3 m).
#      The ship, its cabin, the hatch (D712) and the rest stay where they were.
#   3. Docks 2 and 3: the whole of dock 1 -- the NCX ship with its cut-outs (the Orbital Air rocket, its boosters and
#      livery), the cabin and its 44 seats, the hatch and the gate with all of Cynosure's dressing, the gangway, the signs,
#      the lights -- turned 120 and 240 degrees about the station's axis (rays in NCWE Studio, 2026-11-24: the cabins'
#      and gangways' volumes there are clear; the ground under each ship -- the residences' roofs, the station's dish --
#      is where it is under dock 1, to within 5 cm: the clearances measured for dock 1 hold). Doors D713/D714 (dock 2's
#      gate and hatch) and D715/D716 (dock 3's): airlocks like D028/D712. Sectors T3B/SHB and T3C/SHC (oriented boxes).
#   4. The checkpoint at each gate, inside the lobby (NCX Spaceport's International and Translunar checkpoint: measured
#      2026-11-24 at -3601.8 384.5 37.7): the gangway's glass sides carry on into the lobby as the checkpoint's walls;
#      three walk-through scanner gates (the arasaka security gate's frame, as NCX's) across it with the spaceport's
#      weapon lockers between them, queue poles with red ropes into the three lanes, hatched floor marks, security
#      cameras, a sign band over the gates (orbitron letters, NCX's "spaceport" look); the staff desk beside it (a dark
#      marble reception counter, monitors with Orbital Air's screens, a keyboard, an Arasaka chair, a SECURITY sign).
#      The resource scans whoever walks through a gate (server/scanners.lua): R28_LAYOUT["docks"][i]["checkpoint"].
# Everything new goes into a project of its own, crystal_palace_skyport (the station's project is at 61.5 of NCWE
# Studio's 64 MiB); what changes in the station's project are deletions and moves.
# Deterministic: no random choices.
import copy as _cp28
import json as _j28
import math as _m28
import math as _m      # noqa: F811 -- build12's helpers (runner) use the global _m; build22/23 left a loop value in it

R28_LAYOUT = {"radius": None, "docks": []}
R28_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions),
             "lights_strips": len(LIGHTS_P.added), "doors": len(R17_LAYOUT["doors"])}
R28_LOG = []


def _log28(msg):
    R28_LOG.append(msg)
    print("build28: " + msg)


def _r28(v, n=4):
    v = round(float(v), n)
    return 0.0 if v == 0 else v


def _pos28(o):
    q = o["Transform"]["Position"]
    return (q["X"], q["Y"], q["Z"])


def _q28(o):
    q = o["Transform"]["Rotation"]
    return (q.get("X", 0.0), q.get("Y", 0.0), q.get("Z", 0.0), q.get("W", 1.0))


def _qmul28(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def _qyaw28(deg):
    h = _m28.radians(deg) / 2.0
    return (0.0, 0.0, _m28.sin(h), _m28.cos(h))


def _set_rot28(o, q):
    n = _m28.sqrt(sum(c * c for c in q))
    q = tuple(c / n for c in q)
    if q[3] < 0:                                       # one sign for the same rotation (deterministic output)
        q = tuple(-c for c in q)
    ident = abs(q[3] - 1.0) < 1e-9 and all(abs(c) < 1e-9 for c in q[:3])
    o["Transform"]["Rotation"] = {"IsIdentity": ident, "X": _r28(q[0], 7), "Y": _r28(q[1], 7), "Z": _r28(q[2], 7),
                                  "W": _r28(q[3], 7)}


def _yaw_of28(o):
    x, y, z, w = _q28(o)
    assert abs(x) < 1e-5 and abs(y) < 1e-5, (o.get("Name"), x, y)
    return _m28.degrees(2.0 * _m28.atan2(z, w))


def rot_xy28(x, y, deg, about=(CX, CY)):
    a = _m28.radians(deg)
    dx, dy = x - about[0], y - about[1]
    return (about[0] + dx * _m28.cos(a) - dy * _m28.sin(a), about[1] + dx * _m28.sin(a) + dy * _m28.cos(a))


def move_obj28(o, dxyz=(0.0, 0.0, 0.0), dyaw=0.0, about=None):
    """Turn an object dyaw degrees about the vertical through `about` (default: its own pivot), then shift it."""
    q = o["Transform"]["Position"]
    x, y = q["X"], q["Y"]
    if dyaw and about is not None:
        x, y = rot_xy28(x, y, dyaw, about)
    q["X"], q["Y"], q["Z"] = _r28(x + dxyz[0]), _r28(y + dxyz[1]), _r28(q["Z"] + dxyz[2])
    if dyaw:
        _set_rot28(o, _qmul28(_qyaw28(dyaw), _q28(o)))


def _find28(table, name, n=None, where=None):
    ks = sorted(k for k, o in table.items() if o.get("Name") == name and (where is None or where(o)))
    if n is not None:
        assert len(ks) == n, (name, len(ks), n)
    return ks


# ================================================================================================ the plan
R28 = 33.0                       # the lobby's radius about the station's axis
U_GATE28 = 33.0                  # each gate's deck face, this far out along its dock's axis
DU28 = U_GATE28 - (CY - DY0)     # 11.0: dock 1's gate moves this far south
DOCK_ROT28 = (0.0, 120.0, 240.0)
DOCK_DOORS28 = (("D028", "D712"), ("D713", "D714"), ("D715", "D716"))
DOCK_SECTORS28 = (("T3", "SH"), ("T3B", "SHB"), ("T3C", "SHC"))
NSEG28 = 60                      # the wall's chords: 6 degrees each ...
PHI0_28 = 3.0                    # ... from 3 degrees (the grid turns with the docks: 120 = 20 x 6)
GW28 = 0.45                      # the gangway's glass: its outer face this far out from its inner face
assert abs(DU28 - 11.0) < 1e-9 and abs((CX0 + CX1) / 2.0 - XC) < 1e-9 and abs(XC - (CX + 2.5)) < 1e-9
R28_LAYOUT["radius"] = R28
R28_LAYOUT["centre"] = [CX, CY]


def dock_frame28(k):
    """Dock k's frame: its axis (outward unit), its across (unit, +90 deg), the gangway's middle line's offset (2.5 m)."""
    a = _m28.radians(DOCK_ROT28[k])
    u = (_m28.sin(a), -_m28.cos(a))              # dock 1: (0, -1), south
    v = (_m28.cos(a), _m28.sin(a))               # dock 1: (1, 0), east
    return u, v


def dock_pt28(k, uu, vv):
    """A point of dock k: uu out along its axis from the station's axis, vv across (dock 1: x - CX)."""
    u, v = dock_frame28(k)
    return (CX + u[0] * uu + v[0] * vv, CY + u[1] * uu + v[1] * vv)


assert all(abs(a - b) < 1e-9 for a, b in zip(dock_pt28(0, 33.0, 2.5), (XC, DY0 - DU28)))

# ================================================================================================ 1. the square goes
p.folder("CP Sky Deck", "#9AD0FF")
GONE28 = {}


def _gone28(table, name, n, where=None):
    ks = _find28(table, name, n, where)
    for k_ in ks:
        p.delete(k_)
    GONE28[name] = GONE28.get(name, 0) + len(ks)
    return ks


_deck_z = lambda o: abs(_pos28(o)[2] - DECK_Z) < 8.0       # noqa: E731
_gone28(p.added, "sky deck wall", 100)
_gone28(p.collisions, "sky deck wall collision", 5)
_gone28(p.added, "sky deck column", 15)
_gone28(p.added, "sky deck gate header", 1)
_gone28(p.collisions, "sky deck gate header collision", 1)
_gone28(p.added, "sky deck glass roof beam", 8)
_gone28(p.added, "sky deck edge light", 28)
_gone28(p.elements, "sky deck glow", 12)
_gone28(p.added, "sky deck bench", 12)
_gone28(p.collisions, "sky deck bench collision (r16)", 12)
# the glass roof stays over the square (its panels and collision); the circle gets caps round it (section 4)
SQ_ROOF28 = _find28(p.added, "sky deck glass roof", 47)
SQ_FLOOR28 = _find28(p.added, "sky deck floor", 20)
# the gangway is built again from the gate's new line (section 3): its floor, glass, roof, beams, strips, lights and
# collision go, and the red runner (deck and gangway: section 3 lays it again)
_gone28(p.added, "sky port gangway floor", 5)
_gone28(p.added, "sky port gangway glass", 8)
_gone28(p.added, "sky port gangway light strip", 5)
_gone28(p.added, "sky port gangway roof", 10)
_gone28(p.added, "sky port gangway roof beam", 5)          # r27 took the one at the gate (6 before)
_gone28(p.elements, "sky port gangway light", 4)
_gone28(p.collisions, "sky port gangway floor collision", 1)
_gone28(p.collisions, "sky port gangway glass collision", 2)
_gone28(p.collisions, "sky port gangway roof collision", 1)
_gone28(p.added, "Sky Port red runner", 8)
_log28("the square deck's perimeter and dock 1's gangway gone: %s" % ", ".join(
    "%s %d" % (k_, v_) for k_, v_ in sorted(GONE28.items())))

# ---- r24's accent strips: the four at the gate's faces (r27) move with the gate (section 2); those that followed the
# square's walls and the gangway's glass between the two doors go (section 3 lays new ones along the new gangway); the
# hatch's, those beyond it and the end wall's stay
GATE_STRIPS28 = sorted(s_["id"] for s_ in R27_LAYOUT["airlock"]["strips"] if s_["door"] == "D028")
assert len(GATE_STRIPS28) == 4 and all(k_ in LIGHTS_P.added for k_ in GATE_STRIPS28), GATE_STRIPS28
_sq_edge28 = lambda x, y: min(abs(x - DX0), abs(x - DX1), abs(y - DY0), abs(y - DY1))   # noqa: E731
STRIPS_GONE28 = {"T1 square": 0, "T3 gangway": 0}
STRIP_TEMPLATE28 = {}
for _k in sorted(LIGHTS_P.added):
    _o = LIGHTS_P.added[_k]
    if _o.get("Name") != "accent floor line" or _k in GATE_STRIPS28:
        continue
    _x, _y, _z = _pos28(_o)
    if abs(_z - DECK_Z) > 0.1:
        continue
    if DX0 - 0.5 <= _x <= DX1 + 0.5 and DY0 - 0.5 <= _y <= DY1 + 0.5 and _sq_edge28(_x, _y) < 1.6 and \
            not (CX0 - 0.6 <= _x <= CX1 + 0.6 and _y < DY0 + 1.6):
        LIGHTS_P.delete(_k)
        STRIPS_GONE28["T1 square"] += 1
    elif CX0 - 0.6 <= _x <= CX1 + 0.6 and HATCH_Y25 + 0.6 < _y < DY0 + 1.6:
        _side = "west" if abs(_x - CX0) < 0.01 else ("east" if abs(_x - CX1) < 0.01 else None)
        assert _side, (_k, _x, _y)                           # only the glass sides' lines lie between the doors
        STRIP_TEMPLATE28.setdefault(_side, _cp28.deepcopy(_o))
        LIGHTS_P.delete(_k)
        STRIPS_GONE28["T3 gangway"] += 1
assert STRIPS_GONE28["T3 gangway"] == 6 and sorted(STRIP_TEMPLATE28) == ["east", "west"], STRIPS_GONE28
_log28("accent strips gone (the lights project): %s; the gate's four move with it" % STRIPS_GONE28)

# ================================================================================================ 2. dock 1's gate moves out
# everything of the gate: Cynosure's door and its bulkhead and dressing (r27), the gangway-side header (r25), the SKY
# PORT portal (r5: its pylons, letters, light) and the Orbital Air signs over it and on its chamber face (r25)
GATE28 = {"added": [], "elements": [], "collisions": []}
_gate_names28 = ("D028 sky deck gate airlock ", "door D028 sky deck gate")
for _tab, _key in ((p.added, "added"), (p.elements, "elements"), (p.collisions, "collisions")):
    for _k in sorted(_tab):
        _nm = _tab[_k].get("Name") or ""
        if _nm.startswith(_gate_names28[0]) or _nm == _gate_names28[1]:
            GATE28[_key].append(_k)
for _nm, _n in (("sky deck gate header (gangway side)", 1), ("sky port pylon", 2), ("Orbital Air sign (Sky Port)", 1),
                ("Orbital Air sign (Sky Port, arrivals)", 2)):
    GATE28["added"] += _find28(p.added, _nm, _n)
GATE28["added"] += [k_ for k_ in sorted(p.added) if (p.added[k_].get("Name") or "").startswith("sky port sign ")]
GATE28["elements"] += _find28(p.elements, "sky port sign light", 1) + _find28(p.elements, "Orbital Air sign light", 1)
assert len([k_ for k_ in GATE28["added"] if p.added[k_]["Name"].startswith("sky port sign ")]) == 7      # SKY PORT
_r27g = R27_LAYOUT["airlock"]["doors"][0]
assert _r27g["id"] == "D028"
_want_gate28 = _r27g["added"]
_have28 = {"meshes": sum(1 for k_ in GATE28["added"] if p.added[k_]["Name"].startswith(_gate_names28[0])),
           "elements": sum(1 for k_ in GATE28["elements"] if p.elements[k_]["Name"].startswith(_gate_names28[0]) or
                           p.elements[k_]["Name"] == _gate_names28[1]),
           "collisions": len(GATE28["collisions"])}
assert _have28 == _want_gate28, (_have28, _want_gate28)
for _key, _tab in (("added", p.added), ("elements", p.elements), ("collisions", p.collisions)):
    for _k in GATE28[_key]:
        _y0 = _pos28(_tab[_k])[1]
        assert DY0 - 1.5 <= _y0 <= DY0 + 2.9, (_tab[_k]["Name"], _y0)       # all of it at the old gate
        move_obj28(_tab[_k], (0.0, -DU28, 0.0))
_d028_28 = next(d_ for d_ in R17_LAYOUT["doors"] if d_["id"] == "D028")
for _f in ("y", "cy"):
    _d028_28[_f] = round(_d028_28[_f] - DU28, 3)
for _dr in R27_LAYOUT["airlock"]["doors"]:
    if _dr["id"] == "D028":
        _dr["pivot"][1] = round(_dr["pivot"][1] - DU28, 4)
        for _f in ("chamber", "outer"):
            _dr["faces"][_f] = round(_dr["faces"][_f] - DU28, 4)
for _s in R25_LAYOUT["orbital_air"]["sky_entrance"]["arrivals"]["signs"]:
    _s["y"] = round(_s["y"] - DU28, 4)
R25_LAYOUT["orbital_air"]["sky_entrance"]["y"] = round(R25_LAYOUT["orbital_air"]["sky_entrance"]["y"] - DU28, 4)
R25_LAYOUT["orbital_air"]["sky_entrance"]["moved_r28"] = {"by": -DU28, "face": DY0 - DU28}
for _k in GATE_STRIPS28:                                      # r27's accent strips on the gate's two faces
    move_obj28(LIGHTS_P.added[_k], (0.0, -DU28, 0.0))
for _s in R27_LAYOUT["airlock"]["strips"]:
    if _s["door"] == "D028":
        _s["y"] = round(_s["y"] - DU28, 4)
GATE_FACE28 = DY0 - DU28                                     # -5033.0: the gate's deck face
assert abs(_d028_28["y"] - (GATE_FACE28 - 0.515)) < 0.002, _d028_28
_log28("dock 1's gate (D028) out %.1f m to the circle: %d meshes, %d elements, %d collision boxes moved; its deck face at "
       "y %.3f, its chamber face at %.3f" % (DU28, len(GATE28["added"]), len(GATE28["elements"]), len(GATE28["collisions"]),
                                             GATE_FACE28, GATE_FACE28 - 1.1))

# ================================================================================================ 3. the Sky Port's project
# everything new from here goes into a project of its own, as the casino (r20) and the accent lights (r24) did
_MAIN28 = p
_skyport_path = os.path.join(os.path.dirname(os.path.abspath(dst)), os.path.splitext(os.path.basename(dst))[0] + "_skyport.ncwe")
_skel28 = {"SchemaVersion": 1, "Id": "7d2e5c1a-28a0-4b8e-9c31-5a3f0b2d6e28", "Name": "Crystal Palace - Sky Port",
           "ArchiveProfile": p.d.get("ArchiveProfile", "vanilla-content-v1"), "Sources": {},
           "Changes": {"Modified": {}, "Added": {}, "Roads": {}, "Elements": {}, "Collisions": {},
                       "Outliner": {"Folders": {}, "Entries": {}}, "Traffic": {}, "CrowdProfiles": {}, "Elevators": {},
                       "Terrain": {}, "Materials": {}, "Notes": {}, "NavZones": {}, "NavTiles": {}}}
with open(_skyport_path, "w") as _f28:
    _j28.dump(_skel28, _f28)
SKYPORT_P = Project(_skyport_path)
p = SKYPORT_P                                    # the build helpers place into the global p
R28_LAYOUT["file"] = os.path.basename(_skyport_path)


def _since28(n0):
    """The ids of p's objects added since the snapshot n0 = (added, elements, collisions)."""
    return (list(p.added)[n0[0]:], list(p.elements)[n0[1]:], list(p.collisions)[n0[2]:])


def _snap28():
    return (len(p.added), len(p.elements), len(p.collisions))


# ---- dock 1's new pieces (the gangway, the deck face's header, the checkpoint and its desk, the runner): built here in
# dock 1's frame (its axis -y, across +x), then turned with the rest of dock 1 for docks 2 and 3 (section 4)
p.folder("CP Sky Port dock 1 (r28)", "#5FB3FF")
DOCK1_NEW28 = _snap28()
# -- the gangway again, from the gate's deck face to the ship's door (r5's glass tube: floor, glass, roof and beams,
# strips, lights, collision); its roof beam on the gate's line goes (it would stand out of the deck face: r27)
glass_tube(CX0, CX1, GATE_FACE28, DOOR_Y, DECK_Z, wall_h=3.6, name="sky port gangway")
_beam28 = [k_ for k_ in p.added if p.added[k_].get("Name") == "sky port gangway roof beam" and
           abs(_pos28(p.added[k_])[1] - GATE_FACE28) < 0.01]
assert len(_beam28) == 1, len(_beam28)
p.delete(_beam28[0])
GANGWAY28 = {"from": GATE_FACE28, "to": DOOR_Y, "length": round(GATE_FACE28 - DOOR_Y, 3)}
# -- r24's accent strips along the glass between the two airlock doors (2 cm short of their faces), as the old ones
_gate_ch28 = GATE_FACE28 - 1.1                                # the gate's chamber face (r27: 1.1 m deep bulkhead)
_hatch_ch28 = next(d_ for d_ in R27_LAYOUT["airlock"]["doors"] if d_["id"] == "D712")["faces"]["chamber"]
_ya28, _yb28 = _hatch_ch28 + 0.02, _gate_ch28 - 0.02
_n28 = max(1, int(_m28.ceil((_yb28 - _ya28) / _L24.MAX_PIECE - 1e-9)))
SIDE_STRIPS28 = []
for _side, _tpl in sorted(STRIP_TEMPLATE28.items()):
    for _i in range(_n28):
        _c0, _c1 = _ya28 + (_yb28 - _ya28) * _i / _n28, _ya28 + (_yb28 - _ya28) * (_i + 1) / _n28
        _o = _cp28.deepcopy(_tpl)
        _nid = "a:" + uuid.uuid4().hex
        _o["Id"] = _nid
        _o["Transform"]["Position"]["Y"] = _r28((_c0 + _c1) / 2.0)
        _o["Transform"]["Scale"]["X"] = _r28((_c1 - _c0) / _L24.STRIP_L)
        p.added[_nid] = _o
        p._entry(_nid, None)
        SIDE_STRIPS28.append(_nid)
# -- the deck face's header over the gate, out to the gangway's glass outer faces (the old one spanned the gate only)
chord_wall((CX0 - GW28, GATE_FACE28), (CX1 + GW28, GATE_FACE28), DECK_Z + 3.6, [(A["AR_WALL"], 3.4)], (0.0, 1.0),
           name="sky deck gate header", coll_top=DECK_Z + 7.0)
# -- the red runner: from the ship's door up the gangway and through the checkpoint's middle lane (dock 1 also on to
# the Grand Lift's mat: section 6)
RUN_END_U28 = 23.6
runner(XC - RUN_W / 2.0, XC + RUN_W / 2.0, DOOR_Y + 0.1, CY - RUN_END_U28, DECK_Z, "Sky Port red runner")   # (r28 QA: not the global _h, which later builds reuse)

# ---- the checkpoint (NCX Spaceport's International and Translunar checkpoint, -3601.8 384.5 37.7: the arasaka security
# gate's frame, the spaceport's weapon lockers between the lanes, queue poles with red ropes, red hatching, cameras).
# Dock 1's frame: u out along its axis (world -y), w across from the gangway's middle line (world +x).
SG_BOTTOM28 = "base\\environment\\decoration\\electronics\\security\\arasaka_security_gate\\arasaka_security_gate_a_bottom.mesh"
SG_TOP28 = "base\\environment\\decoration\\electronics\\security\\arasaka_security_gate\\arasaka_security_gate_a_top.mesh"
LOCKER28 = "base\\environment\\gameplay\\weapon_locker_neomilitary\\weapon_locker_neomilitary_a.mesh"
POLE_B28 = "base\\environment\\decoration\\public_utility\\fences\\queue_pole\\queue_pole_b.mesh"   # pole + 1.664 m rope (-x)
POLE_A28 = "base\\environment\\decoration\\public_utility\\fences\\queue_pole\\queue_pole_a.mesh"
HATCH28 = "base\\environment\\decoration\\decals\\mesh_decal_lines\\mesh_decal_lines_diag_w300_l300_a.mesh"  # -3..0 x -3..0
DESK28 = "base\\environment\\architecture\\common\\int\\int_nkt_jp_corridor_a\\int_nkt_jp_corridor_a_reception_desk_l300_a.mesh"
MONITOR28 = "base\\environment\\decoration\\electronics\\devices\\monitor_device\\monitor_device_c.mesh"
KEYB28 = "base\\environment\\decoration\\electronics\\hardware\\wide_keyboard\\wide_keyboard.mesh"
CHAIR28 = "base\\environment\\decoration\\furniture\\office\\arasaka_office_chair\\arasaka_office_chair_a.mesh"
CAMERA28 = "base\\environment\\decoration\\electronics\\security\\corpo_security_camera\\corpo_security_camera_a_indoor.mesh"
ORB28 = "base\\environment\\decoration\\advertising\\signage\\city_deco_font\\city_deco_font_orbitron_mesh_%s.mesh"
ORB_STEP28 = 0.46                     # an orbitron letter is 0.39 m wide (asset info), its pivot in its middle, its back at y 0
CP28 = {
    "row_u": 26.6,                    # the scanner gates' middle plane
    "gates_w": (-2.95, 0.0, 2.95),    # their middles (frames 1.9 m wide, 0.8 deep, 4.03 tall)
    "frame": {"half": 0.95, "half_depth": 0.40, "height": 4.03, "post": 0.40},   # the posts either side (QA: Studio rays)
    "walls_w": 4.0,                   # the checkpoint's glass walls: the gangway's glass lines carried into the lobby
    "walls_u": (25.6, U_GATE28),
    "lanes_u": (27.25, 31.95),        # the queue poles' run (the lockers' fronts at 26.88; the gate's dressing to 32.4)
    "dividers_w": (-1.475, 1.475),
    "band": {"z0": 4.05, "h": 1.0, "half_t": 0.12},   # the sign band over the gates (on their tops at 4.03), 0.24 m thick
    "desk": {"u": (21.0, 24.0), "w": (6.2, 7.0), "h": 1.1},    # the staff desk (a marble counter, 3 m)
    "staff": {"u": 22.5, "w": 7.75},  # where the staff stand behind it
    "mat": {"u": (25.6, 32.45), "w": (-4.0, 4.0)},
}


def cpxy28(u, w):
    """Dock 1's checkpoint frame -> world (design)."""
    return (XC + w, CY - u)


# r28 QA: each letter's width (asset info, x size at scale 1; the pivot in its middle): set proportionally, an I is narrow.
# One look for all of them: "default" (the font's cyan) -- y, k, v, w and h have no "spaceport" look and showed cyan
# among the pale others
ORB_W28 = {"a": 0.387, "c": 0.384, "d": 0.386, "e": 0.358, "h": 0.392, "i": 0.093, "k": 0.388, "l": 0.388, "n": 0.387,
           "o": 0.384, "r": 0.388, "s": 0.384, "t": 0.384, "u": 0.384, "v": 0.511, "w": 0.585, "y": 0.445}
ORB_GAP28, ORB_SPACE28, ORB_APP28 = 0.075, 0.25, "default"


def orb_layout28(text, scale=1.0):
    """[(letter, offset of its middle from the text's middle)] along the reading direction."""
    adv = [(ORB_SPACE28 if ch == " " else ORB_W28.get(ch.lower(), 0.39)) for ch in text]
    total = sum(adv) + ORB_GAP28 * (len(text) - 1)
    out, at = [], -total / 2.0
    for ch, a_ in zip(text, adv):
        if ch != " ":
            out.append((ch, (at + a_ / 2.0) * scale))
        at += a_ + ORB_GAP28
    return out


def orbitron28(text, x, y, z, yaw, scale=1.0, app=ORB_APP28, name="sign"):
    """Orbitron letters standing on a face through (x, y) that faces yaw (0: +y), read by someone facing the face, centred
    on (x, y); their backs on the face."""
    ids = []
    for ch, off in orb_layout28(text, scale):
        ox, oy = _rot(-off, 0.0, yaw)
        ids.append(p.mesh(ORB28 % ch.lower(), (x + ox, y + oy, z), yaw=yaw, scale=scale, app=app, name="%s %s" % (name, ch)))
    return ids


CHECK28 = {"gates": [], "lockers": 0, "poles": 0, "hatches": 0, "cameras": 0}
# -- the dark floor of the checkpoint (an Arasaka floor tile, darkgrey_ep1, 8 mm over the deck; the runner 1 cm)
_mu, _mw = CP28["mat"]["u"], CP28["mat"]["w"]
_mx, _my = cpxy28((_mu[0] + _mu[1]) / 2.0, (_mw[0] + _mw[1]) / 2.0)
xy_put(A["AR_FLOOR"], _mx, _my, DECK_Z + 0.008, scale=((_mw[1] - _mw[0]) / 6.0, (_mu[1] - _mu[0]) / 6.0, 1),
       app="darkgrey_ep1", anchor=(-3, -3, 0.003), name="checkpoint floor")
# -- the glass walls (the gangway's glass lines on into the lobby), 3.6 m like the gangway's
_wu0, _wu1 = CP28["walls_u"]
for _sg in (-1.0, 1.0):
    _pa, _pb = cpxy28(_wu1, _sg * CP28["walls_w"]), cpxy28(_wu0, _sg * CP28["walls_w"])
    chord_wall(_pa, _pb, DECK_Z, [(GLASS_LONG, 3.6)], (-_sg, 0.0), name="checkpoint glass", coll_top=DECK_Z + 3.7)
# -- the scanner gates: NCX's arasaka security gate frame (bottom 3.0 m + top 1.03 m), passing along the dock's axis
_F = CP28["frame"]
for _i, _w in enumerate(CP28["gates_w"]):
    _x, _y = cpxy28(CP28["row_u"], _w)
    p.mesh(SG_BOTTOM28, (_x, _y, DECK_Z), yaw=0.0, name="checkpoint scanner gate")
    p.mesh(SG_TOP28, (_x, _y, DECK_Z + 3.0), yaw=0.0, name="checkpoint scanner gate top")
    for _sg in (-1.0, 1.0):                                  # its two posts
        _px, _py = cpxy28(CP28["row_u"], _w + _sg * (_F["half"] - _F["post"] / 2.0))
        p.box((_px, _py, DECK_Z + 1.5), (_F["post"], 2.0 * _F["half_depth"], 3.0), name="checkpoint scanner gate collision")
    p.light((_x, _y, DECK_Z + 3.75), 900, 4.5, color=(0.85, 0.95, 1.0), spot=True, pitch=-90.0, inner=25, outer=55,
            name="checkpoint scanner light")
    for _sg in (-1.0, 1.0):                                  # NCX's red lights low on the posts, both faces
        _lx, _ly = cpxy28(CP28["row_u"] + _sg * 0.55, _w)
        p.light((_lx, _ly, DECK_Z + 0.6), 260, 2.2, color=(1.0, 0.12, 0.08), name="checkpoint scanner glow")
    CHECK28["gates"].append({"n": _i + 1, "x": _r28(_x), "y": _r28(_y), "z": DECK_Z, "w": _w,
                             "half_open": round(_F["half"] - _F["post"], 3), "half_depth": _F["half_depth"]})
# -- the lockers between the gates and at the ends (the spaceport's, facing the arrivals: yaw 180 = world -y = +u)
_lk_w = []
for _a, _b in ((CP28["gates_w"][0] + _F["half"], CP28["gates_w"][1] - _F["half"]),
               (CP28["gates_w"][1] + _F["half"], CP28["gates_w"][2] - _F["half"])):
    _lk_w += [_a + 0.2525, _b - 0.2525]
for _w in _lk_w:
    _x, _y = cpxy28(CP28["row_u"], _w)
    p.mesh(LOCKER28, (_x, _y, DECK_Z), yaw=180.0, name="checkpoint locker")
    CHECK28["lockers"] += 1
for _a, _b in ((CP28["gates_w"][0] + _F["half"], CP28["gates_w"][1] - _F["half"]),
               (CP28["gates_w"][1] + _F["half"], CP28["gates_w"][2] - _F["half"])):
    _bx, _by = cpxy28(CP28["row_u"], (_a + _b) / 2.0)
    p.box((_bx, _by, DECK_Z + 1.0), (_b - _a, 0.6, 2.0), name="checkpoint locker collision")
# -- the queue lanes: two dividers of poles and red ropes from the lockers' fronts out towards the gate
_lu0, _lu1 = CP28["lanes_u"]
_np = int(_m28.ceil((CP28["lanes_u"][1] - CP28["lanes_u"][0]) / 1.664 - 1e-9)) + 1   # ropes no longer than the pole's own
for _w in CP28["dividers_w"]:
    for _j in range(_np):
        _u = _lu0 + (_lu1 - _lu0) * _j / (_np - 1)
        _x, _y = cpxy28(_u, _w)
        if _j < _np - 1:                                     # its rope along its -x: towards +u (world -y): yaw 90
            p.mesh(POLE_B28, (_x, _y, DECK_Z), yaw=90.0, scale=(((_lu1 - _lu0) / (_np - 1)) / 1.664, 1.0, 1.0),
                   name="checkpoint queue pole")
        else:
            p.mesh(POLE_A28, (_x, _y, DECK_Z), yaw=0.0, name="checkpoint queue pole")
        p.box((_x, _y, DECK_Z + 0.5), (0.25, 0.25, 1.0), name="checkpoint queue pole collision")
        CHECK28["poles"] += 1
# -- red hatching in front of the lockers (NCX's), on the dark floor
for _a, _b in ((CP28["gates_w"][0] + _F["half"], CP28["gates_w"][1] - _F["half"]),
               (CP28["gates_w"][1] + _F["half"], CP28["gates_w"][2] - _F["half"])):
    _x, _y = cpxy28(CP28["row_u"] + 0.30, _b)                 # the decal's pivot: its max corner (local 0, 0)
    p.mesh(HATCH28, (_x, _y, DECK_Z + 0.012), yaw=0.0, scale=((_b - _a) / 3.0, 1.2 / 3.0, 1.0), app="road_markings_red",
           name="checkpoint floor hatching")
    CHECK28["hatches"] += 1
# -- the sign band over the gates: SECURITY towards the arrivals; the lobby's face (ARRIVALS, DOCK n) per dock (section 5)
_bz0, _bh = DECK_Z + CP28["band"]["z0"], CP28["band"]["h"]
_ba, _bb = cpxy28(CP28["row_u"], -CP28["walls_w"]), cpxy28(CP28["row_u"], CP28["walls_w"])
# r28 QA: two boards half_t either side of the gates' plane (an AR_WALL board shows one face, at its line; with both on
# the one line each side's letters showed through the other), closed below and at the ends
_bt = CP28["band"]["half_t"]
BAND_FACE28 = {"arrivals": CP28["row_u"] + _bt, "lobby": CP28["row_u"] - _bt}    # u of each board's face
for _u, _fc in ((BAND_FACE28["arrivals"], (0.0, -1.0)), (BAND_FACE28["lobby"], (0.0, 1.0))):
    chord_wall(cpxy28(_u, -CP28["walls_w"]), cpxy28(_u, CP28["walls_w"]), _bz0, [(A["AR_WALL"], _bh)], _fc,
               name="checkpoint sign band", collision=False)
for _sg in (-1.0, 1.0):                                       # the ends, facing out along w
    chord_wall(cpxy28(BAND_FACE28["lobby"], _sg * CP28["walls_w"]), cpxy28(BAND_FACE28["arrivals"], _sg * CP28["walls_w"]),
               _bz0, [(A["AR_WALL"], _bh)], (_sg, 0.0), name="checkpoint sign band end", collision=False)
_ux, _uy = cpxy28(CP28["row_u"], 0.0)                         # the underside: an Arasaka tile turned over, matte
xy_put(A["AR_FLOOR"], _ux, _uy, _bz0, scale=(2.0 * CP28["walls_w"] / 6.0, 2.0 * _bt / 6.0, 1), app="matte",
       anchor=(-3, -3, 0.003), pitch=180, name="checkpoint sign band underside")
_sx, _sy = cpxy28(BAND_FACE28["arrivals"] + 0.01, 0.0)
orbitron28("SECURITY", _sx, _sy, _bz0 + _bh / 2.0, 180.0, scale=1.1, name="checkpoint sign")
p.light(cpxy28(CP28["row_u"] + 1.6, 0.0) + (_bz0 + 0.2,), 700, 5, color=(0.6, 0.85, 1.0), name="checkpoint sign light")
# -- cameras on the band's arrival face, watching the lanes (decor; r28b's cameras are the live ones)
for _w in (-3.6, 3.6):
    _x, _y = cpxy28(BAND_FACE28["arrivals"] + 0.05, _w)
    p.mesh(CAMERA28, (_x, _y, _bz0 + 0.02), yaw=90.0, roll=-20.0, name="checkpoint security camera")
    CHECK28["cameras"] += 1

# ---- the staff desk beside the checkpoint's way out: a dark marble counter along the dock's axis, its front to the
# lanes; monitors, a keyboard, an Arasaka chair behind it; SECURITY on its front
_du, _dw = CP28["desk"]["u"], CP28["desk"]["w"]
_dpx, _dpy = cpxy28(_du[0], _dw[1])                           # the counter's pivot: local (0, 0): its +u end, back
p.mesh(DESK28, (_dpx, _dpy, DECK_Z), yaw=90.0, app="marble_dark", name="checkpoint desk")
_dcx, _dcy = cpxy28((_du[0] + _du[1]) / 2.0, (_dw[0] + _dw[1]) / 2.0)
p.box((_dcx, _dcy, DECK_Z + 0.55), (_dw[1] - _dw[0], _du[1] - _du[0], 1.1), name="checkpoint desk collision")
for _u in (_du[0] + 0.78, _du[1] - 0.78):                     # two monitors facing the staff (+w: yaw 0, their face +x)
    _x, _y = cpxy28(_u, _dw[0] + 0.32)
    p.mesh(MONITOR28, (_x, _y, DECK_Z + CP28["desk"]["h"] + 0.33), yaw=0.0, app="device", name="checkpoint desk monitor")
_x, _y = cpxy28((_du[0] + _du[1]) / 2.0, _dw[0] + 0.58)
p.mesh(KEYB28, (_x, _y, DECK_Z + CP28["desk"]["h"] + 0.024), yaw=90.0, name="checkpoint desk keyboard")
_x, _y = cpxy28(CP28["staff"]["u"], CP28["staff"]["w"] - 0.15)
p.mesh(CHAIR28, (_x, _y, DECK_Z), yaw=90.0, name="checkpoint desk chair")
_fx, _fy = cpxy28((_du[0] + _du[1]) / 2.0, _dw[0])
orbitron28("SECURITY", _fx, _fy, DECK_Z + 0.68, 90.0, scale=0.55, name="checkpoint desk sign")
p.light(cpxy28(CP28["staff"]["u"], _dw[1] + 0.2) + (DECK_Z + 3.2,), 800, 5, temp=3800, name="checkpoint desk light")
CHECK28["desk"] = {"counter": {"u": list(_du), "w": list(_dw), "h": CP28["desk"]["h"]},
                   "staff": list(cpxy28(CP28["staff"]["u"], CP28["staff"]["w"]))}
DOCK1_NEW_IDS28 = _since28(DOCK1_NEW28)
_log28("dock 1's new pieces: the gangway again (%.2f m, gate to ship), %d accent strips, the deck face's header, the runner, "
       "the checkpoint (%d scanner gates, %d lockers, %d queue poles, %d hatchings, %d cameras, the sign band) and the staff "
       "desk: %d meshes, %d elements, %d collision boxes" % (
           GANGWAY28["length"], len(SIDE_STRIPS28), len(CHECK28["gates"]), CHECK28["lockers"], CHECK28["poles"],
           CHECK28["hatches"], CHECK28["cameras"], len(DOCK1_NEW_IDS28[0]), len(DOCK1_NEW_IDS28[1]), len(DOCK1_NEW_IDS28[2])))

# ================================================================================================ 4. docks 2 and 3
# ---- dock 1, all of it: in the station's project (the ship, its cabin, the hatch, the gate, the signs, the plates) and
# the lights project (the strips at the doors' faces, beyond the hatch and at the end wall), and the new pieces above
_M = _MAIN28
# the gangway's T3 plate stood where the lobby now is: into the new gangway with the gate
for _k in _find28(_M.added, "plate T3 3", 1) + _find28(_M.added, "plate T3 T", 1):
    move_obj28(_M.added[_k], (0.0, -DU28, 0.0))
DOCK1_NAMES28 = {
    "added": ["NCX ship chassis", "NCX ship boosters", "NCX ship Orbital Air livery", "shuttle cabin shell",
              "shuttle cabin shades", "shuttle seat", "shuttle airlock floor", "shuttle airlock ceiling",
              "shuttle airlock wall", "shuttle airlock lintel", "gangway end wall", "gangway end lintel", "plate SH H", "plate SH S",
              "plate T3 3", "plate T3 T"],
    "elements": ["NCX ship floodlight", "NCX ship bay light", "NCX ship nav light (port)", "NCX ship nav light (starboard)",
                 "NCX ship beacon", "NCX ship top light", "shuttle cabin light", "shuttle airlock light", "shuttle reading light"],
    "collisions": ["shuttle cabin floor collision", "shuttle cabin ceiling collision", "shuttle airlock floor collision",
                   "shuttle airlock ceiling collision", "shuttle cabin wall collision", "shuttle cabin front wall collision",
                   "shuttle cabin rear wall collision", "shuttle airlock wall collision", "shuttle seats collision",
                   "gangway end wall collision", "gangway end lintel collision"],
}
DOCK1_WANT28 = {"NCX ship chassis": 1, "NCX ship boosters": 1, "NCX ship Orbital Air livery": 1, "shuttle seat": 44,
                "shuttle seats collision": 22, "NCX ship floodlight": 4, "NCX ship top light": 3, "shuttle reading light": 8,
                "shuttle cabin light": 5, "gangway end wall": 2, "gangway end lintel": 2}
DOCK1_28 = {"added": [], "elements": [], "collisions": []}
for _key, _tab in (("added", _M.added), ("elements", _M.elements), ("collisions", _M.collisions)):
    for _nm in DOCK1_NAMES28[_key]:
        _ks = [k_ for k_ in sorted(_tab) if _tab[k_].get("Name") == _nm and 4405.0 < _pos28(_tab[k_])[2] < 4450.0 and
               _pos28(_tab[k_])[1] < CY - 25.0]
        assert _ks, _nm
        if _nm in DOCK1_WANT28:
            assert len(_ks) == DOCK1_WANT28[_nm], (_nm, len(_ks))
        DOCK1_28[_key] += _ks
    for _k in sorted(_tab):                                   # the two airlock doors and all their dressing (r27)
        _nm = _tab[_k].get("Name") or ""
        if _nm.startswith(("D028 sky deck gate airlock ", "D712 sky port hatch airlock ")) or \
                _nm in ("door D028 sky deck gate", "door D712 sky port hatch"):
            DOCK1_28[_key].append(_k)
DOCK1_28["added"] += [k_ for k_ in GATE28["added"] if k_ not in DOCK1_28["added"]]
DOCK1_28["elements"] += [k_ for k_ in GATE28["elements"] if k_ not in DOCK1_28["elements"]]
for _key in DOCK1_28:
    assert len(set(DOCK1_28[_key])) == len(DOCK1_28[_key]), _key
_strips_d1 = sorted(k_ for k_, o_ in LIGHTS_P.added.items() if o_.get("Name") == "accent floor line" and
                    CX0 - 0.6 <= _pos28(o_)[0] <= CX1 + 0.6 and DOOR_Y - 0.5 <= _pos28(o_)[1] <= GATE_FACE28 + 0.1 and
                    abs(_pos28(o_)[2] - DECK_Z) < 0.1)
assert len(_strips_d1) == 4 + 4 + 2 + 2, len(_strips_d1)     # gate faces, hatch faces, beyond the hatch, the end wall
_lo = min(_pos28(_M.added[k_])[0] for k_ in DOCK1_28["added"])
_ship = _M.added[_find28(_M.added, "NCX ship chassis", 1)[0]]
assert _ship.get("MeshEdit") and _ship["MeshEdit"]["Id"] == _find28(_M.added, "NCX ship chassis", 1)[0]
for _c in DOCK1_28["collisions"]:
    assert not _M.collisions[_c].get("AttachedTo"), _M.collisions[_c].get("Name")


def rename28(name, k):
    """Dock k's name for one of dock 1's objects."""
    if k == 0:
        return name
    g, h = DOCK_DOORS28[k]
    out = name.replace("D028 sky deck gate", "%s sky deck gate %d" % (g, k + 1)).replace(
        "D712 sky port hatch", "%s sky port hatch %d" % (h, k + 1))
    return out if out != name else "%s (dock %d)" % (name, k + 1)


CLONES28 = {1: {}, 2: {}}                                     # dock -> {dock 1's id: its copy's id}


def clone28(src, k, deg, folder):
    """Copies of dock 1's objects (src: [(table, id)]) turned deg about the station's axis, into p (the Sky Port's
    project), renamed for dock k."""
    out = CLONES28[k]
    for tab, k_ in src:
        o = _cp28.deepcopy(tab[k_])
        nid = k_[:2] + uuid.uuid4().hex
        o["Id"] = nid
        o["Name"] = rename28(o.get("Name") or "", k)
        move_obj28(o, dyaw=deg, about=(CX, CY))
        if o.get("MeshEdit"):
            o["MeshEdit"]["Id"] = nid
            o["MeshEdit"]["Name"] = o["Name"]
        dst = p.added if nid.startswith("a:") else (p.elements if nid.startswith("e:") else p.collisions)
        dst[nid] = o
        p._entry(nid, folder)
        out[k_] = nid
    return out


_src28 = ([(_M.added, k_) for k_ in DOCK1_28["added"]] + [(_M.elements, k_) for k_ in DOCK1_28["elements"]] +
          [(_M.collisions, k_) for k_ in DOCK1_28["collisions"]] + [(LIGHTS_P.added, k_) for k_ in _strips_d1] +
          [(p.added, k_) for k_ in DOCK1_NEW_IDS28[0]] + [(p.elements, k_) for k_ in DOCK1_NEW_IDS28[1]] +
          [(p.collisions, k_) for k_ in DOCK1_NEW_IDS28[2]])
for _k in (1, 2):
    _fold = p.folder("CP Sky Port dock %d (r28)" % (_k + 1), "#5FB3FF")
    clone28(_src28, _k, DOCK_ROT28[_k], _fold)
_n_src = len(_src28)
assert len(CLONES28[1]) == len(CLONES28[2]) == _n_src
_log28("docks 2 and 3: dock 1 turned 120 and 240 degrees about the station's axis -- %d objects each (the ship with its "
       "cut-outs, the cabin and its 44 seats, both airlock doors with Cynosure's dressing, the gangway, the checkpoint, the "
       "desk, %d accent strips, the signs and lights)" % (_n_src, len(_strips_d1) + len(SIDE_STRIPS28)))

# ================================================================================================ 5. the round lobby
p.folder("CP Sky Deck lobby (r28)", "#9AD0FF")


def _ang28(x, y):
    return _m28.degrees(_m28.atan2(y - CY, x - CX))


def _norm_a28(a, lo=-180.0):
    while a < lo:
        a += 360.0
    while a >= lo + 360.0:
        a -= 360.0
    return a


# ---- the wall: 60 chords from 3 degrees, the gates' corners in place of the vertices between them
GATES28 = []
for _k in range(3):
    _gw = dock_pt28(_k, U_GATE28, CX0 - GW28 - CX)            # the gangway's glass outer faces on the gate's line
    _ge = dock_pt28(_k, U_GATE28, CX1 + GW28 - CX)
    GATES28.append({"dock": _k + 1, "w": _gw, "e": _ge, "aw": _ang28(*_gw), "ae": _ang28(*_ge)})


def _in_gate28(a, margin=0.0):
    for g in GATES28:
        lo, hi = g["aw"] - margin, g["ae"] + margin
        if 0.0 <= _norm_a28(a - lo, 0.0) <= _norm_a28(hi - lo, 0.0):
            return g
    return None


_pts28 = [(_norm_a28(PHI0_28 + 360.0 * j_ / NSEG28), P(PHI0_28 + 360.0 * j_ / NSEG28, R28), "v")
          for j_ in range(NSEG28) if not _in_gate28(PHI0_28 + 360.0 * j_ / NSEG28)]
for _g in GATES28:
    _pts28 += [(_norm_a28(_g["aw"]), _g["w"], "gw%d" % _g["dock"]), (_norm_a28(_g["ae"]), _g["e"], "ge%d" % _g["dock"])]
_pts28.sort(key=lambda t: t[0])
WALL28 = []                                                    # (a, b, inward normal, kind)
for _i in range(len(_pts28)):
    _a0, _pa, _ka = _pts28[_i]
    _a1, _pb, _kb = _pts28[(_i + 1) % len(_pts28)]
    if _ka.startswith("gw") and _kb == "ge" + _ka[2:]:
        continue                                               # the gate: its bulkhead and the headers fill it
    _dx, _dy = _pb[0] - _pa[0], _pb[1] - _pa[1]
    _L = _m28.hypot(_dx, _dy)
    _n = (-_dy / _L, _dx / _L)                                 # left of a CCW walk: inwards
    assert (CX - _pa[0]) * _n[0] + (CY - _pa[1]) * _n[1] > 0, (_ka, _kb)
    WALL28.append((_pa, _pb, _n, _ka + "-" + _kb, _L))
    chord_wall(_pa, _pb, DECK_Z, DECK_WALL, _n, name="sky deck wall", coll_top=DECK_Z + 7.0)
assert len(WALL28) == NSEG28 - sum(1 for j_ in range(NSEG28) if _in_gate28(PHI0_28 + 360.0 * j_ / NSEG28)) + 3, len(WALL28)
_short28 = min(w_[4] for w_ in WALL28)
assert _short28 > 0.8, ("a wall piece too short", _short28)
# columns at every third vertex (18 degrees), not near a gate
COLS28 = 0
for _j in range(0, NSEG28, 3):
    _a = PHI0_28 + 360.0 * _j / NSEG28
    if _in_gate28(_a, margin=4.0):
        continue
    _x, _y = P(_a, R28)
    xy_put(PILASTER, _x, _y, DECK_Z, yaw=_a - 90.0, scale=(1.0, 0.5, 7.0 / 4.001), name="sky deck column")
    COLS28 += 1


def wall_at28(a):
    """The wall chord at angle a: (its distance from the axis, its outward normal)."""
    for (pa, pb, n, kind, L) in WALL28:
        a0, a1 = _ang28(*pa), _ang28(*pb)
        if 0.0 <= _norm_a28(a - a0, 0.0) <= _norm_a28(a1 - a0, 0.0):
            return (pa[0] - CX) * -n[0] + (pa[1] - CY) * -n[1], (-n[0], -n[1]), kind
    raise AssertionError("no wall at %.2f" % a)


# ---- the floor: the square's tiles stay; four caps fill the circle round them (strips square to each side, none
# deeper than the circle at its deeper end; their outer ends stay under the wall, at most 0.3 m past the circle), with
# undersides and collision. Above them the same strips of glass roof.
def _caps28():
    """The caps as rectangles (x0, x1, y0, y1): N and S over the square's width, W and E over the circle's whole height."""
    out = []
    sides = (("S", (DX0 - CX, DX1 - CX), CY - DY0), ("N", (DX0 - CX, DX1 - CX), DY1 - CY),
             ("W", None, CX - DX0), ("E", None, DX1 - CX))
    for nm, span, d in sides:
        half = _m28.sqrt(R28 * R28 - d * d)
        s0, s1 = (max(-half, span[0]), min(half, span[1])) if span else (-half, half)
        cuts, s = [s0], s0
        while s < s1 - 1e-6:                                   # strips: <= 3 m, the circle's depth varies <= 0.3 m
            step = 3.0
            while step > 0.05:
                e = min(s1, s + step)
                dd = lambda t: _m28.sqrt(max(0.0, R28 * R28 - t * t)) - d   # noqa: E731
                if abs(dd(s) - dd(e)) <= 0.30:
                    break
                step *= 0.8
            s = min(s1, s + step)
            cuts.append(s)
        for a, b in zip(cuts, cuts[1:]):
            dep = max(_m28.sqrt(max(0.0, R28 * R28 - t * t)) for t in (a, b, min(max(0.0, a), b))) - d
            if dep < 0.02:
                continue
            if nm == "S":
                out.append((nm, CX + a, CX + b, DY0 - dep, DY0 + 0.01))
            elif nm == "N":
                out.append((nm, CX + a, CX + b, DY1 - 0.01, DY1 + dep))
            elif nm == "W":
                out.append((nm, DX0 - dep, DX0 + 0.01, CY + a, CY + b))
            else:
                out.append((nm, DX1 - 0.01, DX1 + dep, CY + a, CY + b))
    return out


def clear_pane28(cx, cy, z, psi, lu, lv, name="sky deck glass roof"):
    """r28 QA: a frameless pane of clear glass (the dome's: a 1 m cube, its pivot in its bottom face's middle) laid flat,
    centred on (cx, cy), its plane at z; lu along (cos psi, sin psi), lv along (-sin psi, cos psi). The Arasaka glass
    module's dark frames, over strips this narrow, read as a pergola of beams."""
    ox, oy = _rot(0.0, lv / 2.0, psi)                         # pitch -90: the pane's local +z runs along +v
    return p.mesh(DOME_GLASS["path"], (cx - ox, cy - oy, z), yaw=psi, pitch=-90.0, scale=(lu, 0.03, lv), app="not_tinted",
                  name=name)


CAPS28 = _caps28()
for _i, (_nm, _x0, _x1, _y0, _y1) in enumerate(CAPS28):
    _cx, _cy, _w, _h = (_x0 + _x1) / 2.0, (_y0 + _y1) / 2.0, _x1 - _x0, _y1 - _y0
    xy_put(A["AR_FLOOR"], _cx, _cy, DECK_Z + 0.003 * (_i % 2), scale=(_w / 6.0 + 0.0017, _h / 6.0 + 0.0017, 1),
           app="mikoshi_white", anchor=(-3, -3, 0.003), name="sky deck floor")
    xy_put(A["AR_FLOOR"], _cx, _cy, DECK_Z - 0.03, scale=(_w / 6.0, _h / 6.0, 1), app="matte", anchor=(-3, -3, 0.003),
           pitch=180, name="sky deck floor underside")
    p.box((_cx, _cy, DECK_Z - 0.5), (_w, _h, 1.0), name="sky deck floor collision")
    _nu = max(1, int(_m28.ceil(max(_w, _h) / 6.0 - 1e-9)))     # the glass roof over it, in panels of <= 6 m
    for _j in range(_nu):
        if _w >= _h:
            _px, _py, _lu, _lv = _x0 + _w * (_j + 0.5) / _nu, _cy, _w / _nu, _h
        else:
            _px, _py, _lu, _lv = _cx, _y0 + _h * (_j + 0.5) / _nu, _w, _h / _nu
        clear_pane28(_px, _py, DECK_Z + 7.0, 0.0, _lu, _lv)
# every point of the circle off the square is under a cap (a 0.25 m grid), and no cap reaches 0.35 m past the circle
_miss28 = 0
for _ix in range(-140, 141):
    for _iy in range(-140, 141):
        _x, _y = CX + _ix * 0.25, CY + _iy * 0.25
        if (_x - CX) ** 2 + (_y - CY) ** 2 > (R28 - 0.05) ** 2 or (DX0 <= _x <= DX1 and DY0 <= _y <= DY1):
            continue
        if not any(c_[1] <= _x <= c_[2] and c_[3] <= _y <= c_[4] for c_ in CAPS28):
            _miss28 += 1
assert _miss28 == 0, ("floor missing", _miss28)
_over28 = max(max(_m28.hypot(x_ - CX, y_ - CY) for x_ in (c_[1], c_[2]) for y_ in (c_[3], c_[4])) for c_ in CAPS28) - R28
assert _over28 < 0.35, _over28
# the gates' corners: a patch of floor and roof between the circle and each gate's line
for _k in range(3):
    _gx, _gy = dock_pt28(_k, U_GATE28 - 1.0, 2.5)
    _wd = (CX1 + GW28) - (CX0 - GW28)
    xy_put(A["AR_FLOOR"], _gx, _gy, DECK_Z + 0.0015, yaw=DOCK_ROT28[_k], scale=(_wd / 6.0, 2.0 / 6.0, 1), app="mikoshi_white",
           anchor=(-3, -3, 0.003), name="sky deck floor")
    p.box((_gx, _gy, DECK_Z - 0.5), (_wd, 2.0, 1.0), yaw=DOCK_ROT28[_k], name="sky deck floor collision")
    clear_pane28(_gx, _gy, DECK_Z + 7.0 - 0.004, DOCK_ROT28[_k], _wd, 2.0)

# ---- round the wall: benches facing space between the docks, edge strips, glows
_mid28 = [_norm_a28(-90.0 + DOCK_ROT28[k_] + 60.0) for k_ in range(3)]    # midway between the docks: -30, 90, 210
BENCHES28 = 0
for _am in _mid28:
    for _da in (-9.0, 0.0, 9.0):
        _a = _am + _da
        _h, _no, _ = wall_at28(_a)
        _x, _y = P(_a, (_h - 2.2) / max(0.5, _m28.cos(_m28.radians(_a - _m28.degrees(_m28.atan2(_no[1], _no[0]))))))
        xy_put(BENCH, _x, _y, DECK_Z, yaw=_m28.degrees(_m28.atan2(_no[1], _no[0])) - 90.0, name="sky deck bench")
        p.box((_x, _y, DECK_Z + 0.55), (2.0, 0.66, 1.1), yaw=_m28.degrees(_m28.atan2(_no[1], _no[0])) - 90.0,
              name="sky deck bench collision")
        BENCHES28 += 1
_skips28 = [(_norm_a28(g_["aw"]) - 3.0, _norm_a28(g_["aw"]) + _norm_a28(g_["ae"] - g_["aw"], 0.0) + 3.0) for g_ in GATES28]
_skips28 = [(a_, b_) if a_ >= -180.0 else (a_ + 360.0, b_ + 360.0) for a_, b_ in _skips28]
_skips28 += [(a_ - 360.0, b_ - 360.0) for a_, b_ in _skips28 if b_ > 180.0] + [(a_ + 360.0, b_ + 360.0) for a_, b_ in _skips28 if a_ < -180.0]
strip_arc(DECK_Z, -180.0, 180.0, R28 - 1.2, every=6.0, skip=_skips28, name="sky deck edge light")   # every: degrees
GLOWS28 = 0
for _j in range(24):
    _a = -180.0 + 15.0 * (_j + 0.5)
    if any(lo_ <= _a <= hi_ for lo_, hi_ in _skips28):
        continue
    p.light(P(_a, R28 - 1.6) + (DECK_Z + 0.5,), 450, 7, color=(CYAN, MAGENTA)[_j % 2], name="sky deck glow")
    GLOWS28 += 1

# ---- each checkpoint's lobby face: ARRIVALS over DOCK ONE / TWO / THREE (orbitron, NCX's look)
_DOCK_WORD28 = ("ONE", "TWO", "THREE")
for _k in range(3):
    for _txt, _dz in (("ARRIVALS", 0.74), ("DOCK " + _DOCK_WORD28[_k], 0.26)):
        for _ch, _off in orb_layout28(_txt, 0.9):
            _x1, _y1 = cpxy28(BAND_FACE28["lobby"] - 0.01, 0.0)  # dock 1's: 1 cm off the band's lobby face (+y), yaw 0
            _ox, _oy = _rot(-_off, 0.0, 0.0)
            _x, _y = rot_xy28(_x1 + _ox, _y1 + _oy, DOCK_ROT28[_k])
            p.mesh(ORB28 % _ch.lower(), (_x, _y, DECK_Z + CP28["band"]["z0"] + _dz), yaw=DOCK_ROT28[_k], scale=0.9,
                   app=ORB_APP28, name="checkpoint sign (dock %d) %s" % (_k + 1, _ch))
    _lx, _ly = rot_xy28(*cpxy28(CP28["row_u"] - 1.6, 0.0), DOCK_ROT28[_k])
    p.light((_lx, _ly, DECK_Z + CP28["band"]["z0"] + 0.2), 700, 5, color=(0.6, 0.85, 1.0), name="checkpoint sign light")
# dock 1's runner on from the checkpoint to the Grand Lift's mat (r13's line)
runner(XC - RUN_W / 2.0, XC + RUN_W / 2.0, CY - RUN_END_U28, GL_MAT_Y, DECK_Z, "Sky Port red runner")
_log28("the lobby: a circle of r %.1f (%d wall pieces, the shortest %.2f m; %d columns), %d floor caps with their glass roof "
       "(none past the circle by more than %.2f m), 3 gate patches, %d benches, %d glows" % (
           R28, len(WALL28), _short28, COLS28, len(CAPS28), _over28, BENCHES28, GLOWS28))

# ================================================================================================ 6. back against the wall
# what stood against the square's walls (the station's project) goes out to the circle's wall: the same gap to it, square
# to it (turned by the angle between the old wall and the new chord)
_M = _MAIN28
SIDES28 = (((1.0, 0.0), DX0, "x"), ((-1.0, 0.0), DX1, "x"), ((0.0, 1.0), DY0, "y"), ((0.0, -1.0), DY1, "y"))


def _side28(x, y):
    best = None
    for n, c, ax in SIDES28:
        g = (x - c) if ax == "x" else (y - c)
        g = g * (n[0] if ax == "x" else n[1])
        if best is None or g < best[1]:
            best = (n, g)
    return best


MOVED28 = []


KEEP_OUT28 = {"u": (20.4, U_GATE28 + 0.6), "w": (-4.9, 8.9)}      # each checkpoint, its desk, its gate's way


def free_angle28(a, r, margin=3.0):
    """a, or the nearest angle at radius r clear of every dock's checkpoint (its keep-out box) by margin degrees."""
    for k_ in range(3):
        axis = _m28.degrees(_m28.atan2(dock_frame28(k_)[0][1], dock_frame28(k_)[0][0]))
        vs = [w_ + 2.5 for w_ in KEEP_OUT28["w"]]
        lo = axis + _m28.degrees(_m28.atan2(vs[0], _m28.sqrt(max(1.0, r * r - vs[0] * vs[0]))))
        hi = axis + _m28.degrees(_m28.atan2(vs[1], _m28.sqrt(max(1.0, r * r - vs[1] * vs[1]))))
        if 0.0 <= _norm_a28(a - (lo - margin), 0.0) <= (hi - lo) + 2.0 * margin:
            to_lo, to_hi = _norm_a28(a - (lo - margin)), _norm_a28((hi + margin) - a)
            return _norm_a28(lo - margin) if abs(to_lo) <= abs(to_hi) else _norm_a28(hi + margin)
    return a


def relocate28(group, ref, what):
    """group: [(table, id)]; ref: its reference point (design xy)."""
    n_old, gap = _side28(*ref)
    assert 0.0 <= gap < 4.6, (what, ref, gap)
    a = free_angle28(_ang28(*ref), R28 - gap)
    h, nout, kind = wall_at28(a)
    assert "-" in kind, (what, kind)                           # a piece of wall (the gates' openings are none)
    na = _m28.degrees(_m28.atan2(nout[1], nout[0]))
    r_new = (h - gap) / _m28.cos(_m28.radians(a - na))
    tgt = P(a, r_new)
    dpsi = _norm_a28(_m28.degrees(_m28.atan2(-nout[1], -nout[0])) - _m28.degrees(_m28.atan2(n_old[1], n_old[0])))
    for tab, k_ in group:
        move_obj28(tab[k_], (tgt[0] - ref[0], tgt[1] - ref[1], 0.0), dyaw=dpsi, about=ref)
    MOVED28.append({"what": what, "from": [_r28(ref[0], 3), _r28(ref[1], 3)], "to": [_r28(tgt[0], 3), _r28(tgt[1], 3)],
                    "turned": _r28(dpsi, 2), "gap": _r28(gap, 3), "objects": len(group),
                    "along_wall": _r28(_norm_a28(a - _ang28(*ref)), 2)})
    return tgt


_deck28 = lambda o: abs(_pos28(o)[2] - DECK_Z) < 3.5 and DX0 - 0.2 <= _pos28(o)[0] <= DX1 + 0.2 and \
    DY0 - 0.2 <= _pos28(o)[1] <= DY1 + 0.2                                                       # noqa: E731
for _nm in ("sky deck vending", "sky deck vending Brendan"):
    for _k in _find28(_M.elements, _nm, None, _deck28):
        relocate28([(_M.elements, _k)], _pos28(_M.elements[_k])[:2], _nm)
_vend28 = [m_ for m_ in MOVED28 if m_["what"].startswith("sky deck vending")]
assert len(_vend28) == 6, len(_vend28)
for _b in R25_LAYOUT["brendans"]:
    if _b["element"] in _M.elements and _M.elements[_b["element"]].get("Name") == "sky deck vending Brendan":
        _o = _M.elements[_b["element"]]
        _b.update({"x": _r28(_pos28(_o)[0], 3), "y": _r28(_pos28(_o)[1], 3), "yaw": _r28(_yaw_of28(_o), 2), "moved_r28": True})
_st = _find28(_M.added, "sky deck snack stand", 1)[0]
relocate28([(_M.added, _st)] + [(_M.collisions, k_) for k_ in _find28(_M.collisions, "sky deck snack stand collision", 1)] +
           [(_M.elements, k_) for k_ in _find28(_M.elements, "sky deck snack stand light", 1)],
           _pos28(_M.added[_st])[:2], "sky deck snack stand")
# r44 (a player: "Fix sofa seating alignment / clipping"): one of the deck's new benches stood inside the stand where it went
for _pp in {id(_M): _M, id(p): p}.values():
    for _tab, _nm in ((_pp.added, "sky deck bench"), (_pp.collisions, "sky deck bench collision")):
        for _k in [k_ for k_, o_ in _tab.items() if o_.get("Name") == _nm and
                   _m28.hypot(_pos28(o_)[0] - _pos28(_M.added[_st])[0], _pos28(o_)[1] - _pos28(_M.added[_st])[1]) < 2.0]:
            _pp.delete(_k)
            BENCHES28 -= 1 if _nm == "sky deck bench" else 0


def _nearest28(tab, name, xy, rad):
    ks = [k_ for k_ in tab if tab[k_].get("Name") == name and _m28.hypot(_pos28(tab[k_])[0] - xy[0],
                                                                         _pos28(tab[k_])[1] - xy[1]) < rad]
    assert len(ks) == 1, (name, xy, len(ks))
    return ks[0]


_cans28 = [k_ for k_ in _find28(_M.added, "trash can", None, _deck28) if _side28(*_pos28(_M.added[k_])[:2])[1] < 2.6]
for _k in _cans28:
    _xy = _pos28(_M.added[_k])[:2]
    relocate28([(_M.added, _k), (_M.collisions, _nearest28(_M.collisions, "trash can collision", _xy, 0.6))], _xy, "trash can")
for _k in _find28(_M.added, "planter", 2, _deck28):
    _xy = _pos28(_M.added[_k])[:2]
    _grp = [(_M.added, _k), (_M.collisions, _nearest28(_M.collisions, "planter collision", _xy, 1.6)),
            (_M.added, _nearest28(_M.added, "sky deck palm", _xy, 1.6)),
            (_M.collisions, _nearest28(_M.collisions, "sky deck palm collision (r16)", _xy, 1.6))]
    relocate28(_grp, _xy, "sky deck planter and palm")
_pl = _find28(_M.added, "plate T1 1", 1) + _find28(_M.added, "plate T1 T", 1)
_pxy = tuple((_pos28(_M.added[_pl[0]])[i_] + _pos28(_M.added[_pl[1]])[i_]) / 2.0 for i_ in range(2))
relocate28([(_M.added, k_) for k_ in _pl], _pxy, "plate T1")
MOVED28.sort(key=lambda m_: (m_["what"], m_["from"]))
_log28("moved out to the new wall: %s" % ", ".join("%s (%d objects, turned %.1f)" % (m_["what"], m_["objects"], m_["turned"])
                                                   for m_ in MOVED28))

# ---- nothing of the deck in a checkpoint, its desk or a gate's way (the station's project and this one)


def _in_checkpoint28(x, y):
    for k_ in range(3):
        u_, v_ = dock_frame28(k_)
        uu = (x - CX) * u_[0] + (y - CY) * u_[1]
        ww = (x - CX) * v_[0] + (y - CY) * v_[1] - 2.5
        if KEEP_OUT28["u"][0] <= uu <= KEEP_OUT28["u"][1] and KEEP_OUT28["w"][0] <= ww <= KEEP_OUT28["w"][1]:
            return k_ + 1
    return None


_mine28 = set(DOCK1_28["added"]) | set(DOCK1_28["elements"]) | set(DOCK1_28["collisions"])
_bad28 = []
for _tab in (_M.added, _M.elements, _M.collisions):
    for _k, _o in _tab.items():
        if _k in _mine28:
            continue
        _x, _y, _z = _pos28(_o)
        if "floor" in (_o.get("Name") or "") or (_k.startswith("e:") and (_o.get("Properties") or {}).get("Kind") == 0):
            continue                                           # the floor goes under it; lights may shine on it
        if DECK_Z - 0.6 <= _z <= DECK_Z + 3.5 and _m28.hypot(_x - CX, _y - CY) < R28 + 0.5 and _in_checkpoint28(_x, _y):
            _bad28.append((_o.get("Name"), round(_x, 2), round(_y, 2), round(_z, 2), _in_checkpoint28(_x, _y)))
assert not _bad28, ("the deck's things in a checkpoint", _bad28[:12])

# ================================================================================================ 7. sectors, doors, layout
# ---- sectors: T1 the circle; T3 (dock 1's gangway) from the gate's new line; docks 2 and 3's gangways and cabins as
# oriented boxes (kind "obox": x, y the middle, yaw, hx, hy the half sizes along its own x, y), before T1
_si = {s_["id"]: i_ for i_, s_ in enumerate(SECTORS)}
_t1, _t3, _sh = SECTORS[_si["T1"]], SECTORS[_si["T3"]], SECTORS[_si["SH"]]
assert _t1["kind"] == "box" and _t3["kind"] == "box" and _sh["kind"] == "box"
assert _si["SH"] < _si["T3"] < _si["T1"], _si
SECTORS[_si["T1"]] = {"id": "T1", "name": "Sky Port and Sky Deck", "kind": "cyl", "x": CX, "y": CY, "r": R28 + 0.6,
                      "z0": _t1["z0"], "z1": _t1["z1"]}
_t3["y1"] = round(GATE_FACE28, 3)
_t3["name"] = "Sky Port gangway (dock 1)"
_sh["name"] = "Shuttle cabin (dock 1)"
_new_secs28 = []
for _k in (1, 2):
    for _base, _sid, _nm in ((_t3, DOCK_SECTORS28[_k][0], "Sky Port gangway (dock %d)" % (_k + 1)),
                             (_sh, DOCK_SECTORS28[_k][1], "Shuttle cabin (dock %d)" % (_k + 1))):
        _mx, _my = rot_xy28((_base["x0"] + _base["x1"]) / 2.0, (_base["y0"] + _base["y1"]) / 2.0, DOCK_ROT28[_k])
        _new_secs28.append({"id": _sid, "name": _nm, "kind": "obox", "x": _r28(_mx, 3), "y": _r28(_my, 3),
                            "yaw": DOCK_ROT28[_k], "hx": _r28((_base["x1"] - _base["x0"]) / 2.0, 3),
                            "hy": _r28((_base["y1"] - _base["y0"]) / 2.0, 3), "z0": _base["z0"], "z1": _base["z1"]})
SECTORS[_si["T3"] + 1:_si["T3"] + 1] = _new_secs28
assert [s_["id"] for s_ in SECTORS].index("T1") > [s_["id"] for s_ in SECTORS].index("SHC")
for _k in (1, 2):                                             # each cloned sector holds what its original held
    for _px, _py in ((XC, CY - 45.0), (XC + 3.5, CY - 51.0), (XC + 10.0, SY0), (XC + 25.0, SY0 - 3.0)):
        _s0 = sector_of(_px, _py, DECK_Z + 1.0)
        _qx, _qy = rot_xy28(_px, _py, DOCK_ROT28[_k])
        _s1 = sector_of(_qx, _qy, DECK_Z + 1.0)
        _want = {"T3": DOCK_SECTORS28[_k][0], "SH": DOCK_SECTORS28[_k][1]}[_s0["id"]]
        assert _s1 and _s1["id"] == _want, (_k, _px, _py, _s0["id"], _s1 and _s1["id"])

# ---- doors: D028 moved (its sectors stay T1 | T3); D713..D716 the copies of D028 and D712 at docks 2 and 3
_byid28 = {d_["id"]: d_ for d_ in R17_LAYOUT["doors"]}
assert not any(i_ in _byid28 for i_ in ("D713", "D714", "D715", "D716"))
_d1g, _d1h = _byid28["D028"], _byid28["D712"]
for _d in (_d1g, _d1h):
    _f = (-_m28.sin(_m28.radians(_d["yaw"])), _m28.cos(_m28.radians(_d["yaw"])))
    _s1 = sector_of(_d["x"] + _f[0] * 1.2, _d["y"] + _f[1] * 1.2, _d["z"] + 1.0)
    _s2 = sector_of(_d["x"] - _f[0] * 1.2, _d["y"] - _f[1] * 1.2, _d["z"] + 1.0)
    assert sorted([_s1["id"], _s2["id"]]) == sorted(_d["sectors"]), (_d["id"], _s1["id"], _s2["id"], _d["sectors"])
NEW_DOORS28 = []
for _k in (1, 2):
    for _src, _nid, _nm in ((_d1g, DOCK_DOORS28[_k][0], "sky deck gate %d" % (_k + 1)),
                            (_d1h, DOCK_DOORS28[_k][1], "sky port hatch %d" % (_k + 1))):
        _d = _cp28.deepcopy(_src)
        _x, _y = rot_xy28(_src["x"], _src["y"], DOCK_ROT28[_k])
        _cx_, _cy_ = rot_xy28(_src["cx"], _src["cy"], DOCK_ROT28[_k])
        _yaw = _norm_a28(_src["yaw"] + DOCK_ROT28[_k])
        _nx, _ny = rot_xy28(_src["nx"], _src["ny"], DOCK_ROT28[_k], about=(0.0, 0.0))
        _el = CLONES28[_k][_src["element"]]
        assert p.elements[_el]["Properties"]["Kind"] == 5 and p.elements[_el]["Name"] == "door %s %s" % (_nid, _nm), \
            p.elements[_el]["Name"]
        _f = (-_m28.sin(_m28.radians(_yaw)), _m28.cos(_m28.radians(_yaw)))
        _s1 = sector_of(_x + _f[0] * 1.2, _y + _f[1] * 1.2, _src["z"] + 1.0)
        _s2 = sector_of(_x - _f[0] * 1.2, _y - _f[1] * 1.2, _src["z"] + 1.0)
        _d.update({"id": _nid, "name": _nm, "x": _r28(_x, 3), "y": _r28(_y, 3), "cx": _r28(_cx_, 3), "cy": _r28(_cy_, 3),
                   "yaw": _r28(_yaw, 2), "nx": _r28(_nx, 6), "ny": _r28(_ny, 6), "element": _el, "dock": _k + 1,
                   "sectors": sorted([_s1["id"] if _s1 else None, _s2["id"] if _s2 else None], key=lambda s_: str(s_))})
        _want = sorted(DOCK_SECTORS28[_k][0] if s_ == "T3" else ("T1" if s_ == "T1" else s_) for s_ in _src["sectors"])
        assert sorted(_d["sectors"]) == _want, (_nid, _d["sectors"], _want)
        R17_LAYOUT["doors"].append(_d)
        NEW_DOORS28.append(_d)
_d1g["dock"], _d1h["dock"] = 1, 1

# ---- the layout: the docks, their checkpoints (world positions per dock, design frame) and desks
for _k in range(3):
    _dr28 = DOCK_ROT28[_k]          # (not _rot: build5_helpers' _rot(vx, vy, deg) is a global later builds call)
    _gates = []
    for _g in CHECK28["gates"]:
        _x, _y = rot_xy28(_g["x"], _g["y"], _dr28)
        _gates.append({"n": _g["n"], "x": _r28(_x, 3), "y": _r28(_y, 3), "z": DECK_Z, "yaw": _norm_a28(_dr28),
                       "half_open": _g["half_open"], "half_depth": _g["half_depth"]})
    _zx, _zy = rot_xy28(*cpxy28((CP28["walls_u"][0] + CP28["walls_u"][1]) / 2.0, 0.0), _dr28)
    _stx, _sty = rot_xy28(*CHECK28["desk"]["staff"], _dr28)
    _dkx, _dky = rot_xy28(*cpxy28(sum(CP28["desk"]["u"]) / 2.0, sum(CP28["desk"]["w"]) / 2.0), _dr28)
    R28_LAYOUT["docks"].append({
        "n": _k + 1, "rot": _dr28, "gate": DOCK_DOORS28[_k][0], "hatch": DOCK_DOORS28[_k][1],
        "gangway": DOCK_SECTORS28[_k][0], "cabin": DOCK_SECTORS28[_k][1],
        "checkpoint": {"gates": _gates, "zone": {"x": _r28(_zx, 3), "y": _r28(_zy, 3), "yaw": _norm_a28(_dr28),
                                                  "hx": CP28["walls_w"], "hy": _r28((CP28["walls_u"][1] - CP28["walls_u"][0]) / 2.0, 3),
                                                  "z0": DECK_Z - 0.5, "z1": DECK_Z + 4.0},
                       "inward": [_r28(-dock_frame28(_k)[0][0], 6), _r28(-dock_frame28(_k)[0][1], 6)]},
        "desk": {"x": _r28(_dkx, 3), "y": _r28(_dky, 3), "z": DECK_Z, "staff": [_r28(_stx, 3), _r28(_sty, 3)],
                 "radius": 2.6},
    })
R28_LAYOUT.update({
    "u_gate": U_GATE28, "moved": DU28, "gangway": GANGWAY28, "segments": NSEG28, "phi0": PHI0_28,
    "wall": [{"a": [_r28(w_[0][0], 3), _r28(w_[0][1], 3)], "b": [_r28(w_[1][0], 3), _r28(w_[1][1], 3)], "kind": w_[3]}
             for w_ in WALL28],
    "gates": [{"dock": g_["dock"], "w": [_r28(g_["w"][0], 3), _r28(g_["w"][1], 3)], "e": [_r28(g_["e"][0], 3), _r28(g_["e"][1], 3)]}
              for g_ in GATES28],
    "caps": [list(c_) for c_ in CAPS28], "columns": COLS28, "benches": BENCHES28, "glows": GLOWS28,
    "checkpoint": {k_: (list(v_) if isinstance(v_, tuple) else v_) for k_, v_ in CP28.items()},
    "gone": GONE28, "strips_gone": STRIPS_GONE28, "moved_out": MOVED28,
    "doors_new": [d_["id"] for d_ in NEW_DOORS28], "sectors_new": [s_["id"] for s_ in _new_secs28],
    "clones": {"per_dock": len(_src28), "ship": [CLONES28[k_][_find28(_M.added, "NCX ship chassis", 1)[0]] for k_ in (1, 2)]},
})

# ================================================================================================ 8. back to the station
SKYPORT_P = p
p = _MAIN28
R28_LAYOUT["counts"] = {
    "station": {"meshes": len(p.added) - R28_START["meshes"], "elements": len(p.elements) - R28_START["elements"],
                "collisions": len(p.collisions) - R28_START["collisions"]},
    "lights": len(LIGHTS_P.added) - R28_START["lights_strips"],
    "skyport": {"meshes": len(SKYPORT_P.added), "elements": len(SKYPORT_P.elements),
                "collisions": len(SKYPORT_P.collisions)},
    "doors": len(R17_LAYOUT["doors"]) - R28_START["doors"],
}
_log28("sectors T1 (the circle) and %s; doors %s; the Sky Port's project: %d meshes, %d elements, %d collision boxes; the "
       "station's: %+d meshes, %+d elements, %+d collisions; the lights': %+d" % (
           ", ".join(s_["id"] for s_ in _new_secs28), ", ".join(d_["id"] for d_ in NEW_DOORS28),
           len(SKYPORT_P.added), len(SKYPORT_P.elements), len(SKYPORT_P.collisions),
           R28_LAYOUT["counts"]["station"]["meshes"], R28_LAYOUT["counts"]["station"]["elements"],
           R28_LAYOUT["counts"]["station"]["collisions"], R28_LAYOUT["counts"]["lights"]))
