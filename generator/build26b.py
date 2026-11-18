# build26b (kit r26b; exec'd by build5.py after build26.py, before the shift -- design frame): THE ROUND DOORS'
# BULKHEADS SEALED ROUND THE BORE.
#
# The owner (2026-11-18, in game on r26): "fix the air lock doors edges where the wall connects to it they arent
# connecting and you can see through to the other side".
#
# r25's bulkhead (round_door25) leaves an octagonal opening of 1.12 m apothem round the Cynosure door's bore (1.09 m):
# the walls stop at x = +-1.12 and z = centre + 1.12, four slanted slabs cut the corners, and nothing stands in the wall's
# plane between the bore and that octagon -- a ring 3 cm wide at the octagon's sides and 12 cm at its eight vertices
# (1.21 m out). NCWE Studio's rays (2026-11-18, D028): from the gangway at r 1.10..1.20 they cross the wall's plane and
# end on the door's deck-side flare 0.35..0.4 m behind it, whose back the game does not draw -- the other side shows
# through. The four corner slabs face the gangway only; from the deck, behind the door's green disc, their backs show
# the gangway too.
#
# The seal, for both round doors (D028 the Sky Deck's gate, D712 the ship's hatch), on both faces of the bulkhead:
#   * a collar round the bore in the wall's plane: 24 plates per face (Arasaka wall panel, its relief 1.6 cm deep),
#     each a 15-degree sector's rectangle from 1.08 m (a chord 1 cm inside the bore's rim) to 1.32 m out, alternate
#     plates 8 mm apart in depth so their overlaps never share a plane (2.0 and 2.8 cm proud of the wall's face);
#     together they cover every point between 1.09 m and 1.30 m all round (asserted below, and by the world checks
#     from the project's own transforms);
#   * on the deck's face, four corner slabs where the gangway's face has them (1 cm proud, facing the deck).
# No collision: the way through the bore stays as it was (the plates reach 1 cm inside its rim at most); the walls' collision
# already stands round it.
import math as _m26b

R26B_LAYOUT = {}
R26B_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions)}


def _log26b(msg):
    print("build26b: " + msg)


SEAL26B = {"r_in": 1.080,          # the plates' inner edge: a chord 1 cm inside the bore's rim (1.09)
           "r_out": 1.32,          # ... their outer edge, over the walls and the corner slabs (the octagon's vertices: 1.21)
           "plates": 24,           # per face: one per 15 degrees
           "faces": (0.020, 0.028),  # the two layers' faces, this far proud of the wall's plane
           "depth": 0.08,          # the panel's relief scaled to 1.6 cm (the full panel's is 0.2 m)
           "corner_proud": 0.010, "corner_depth": 0.04,
           "check": (1.090, 1.30)}  # every point between these radii is covered, all round, above the floor
_PL26B = SEAL26B["plates"]
_HALF26B = _m26b.pi / _PL26B                      # half a sector (7.5 degrees)
# (the project keeps a scale to 4 decimals: a plate is as long as its stored scale makes it)
_L26B = round(round((2.0 * SEAL26B["r_out"] * _m26b.tan(_HALF26B) + 0.02) / 6.0, 4) * 6.0, 4)   # 0.3678: its sector to r_out, 1 cm more
_H26B = round(round((SEAL26B["r_out"] - SEAL26B["r_in"]) / 4.0, 4) * 4.0, 4)                     # 0.24


def slab26b(cface, dl, dh, nf, L, H, depth, name):
    """An Arasaka wall panel L x H whose visible face is centred on cface, running along dl, rising along dh, facing nf
    (the face chord_wall and slab25 give it), its relief `depth` of the full panel's. No collision. Returns its id and
    the face's four corners."""
    a = A["AR_WALL"]
    thick = a["max"][1] * depth
    L, H = round(L / 6.0, 4) * 6.0, round(H / 4.0, 4) * 4.0       # as long and high as the stored scale makes it
    if _dot25(_cross25(dl, nf), dh) < 0:
        dl = (-dl[0], -dl[1], -dl[2])
    piv = tuple(cface[i] - (dl[i] * (-L / 2.0) + nf[i] * thick + dh[i] * (H / 2.0)) for i in range(3))
    q = _quat_basis25(dl, nf, dh)
    k = p.mesh(a["path"], piv, scale=(L / 6.0, depth, H / 4.0), name=name)
    p.added[k]["Transform"]["Rotation"] = {"IsIdentity": False, "X": _r25(q[0], 7), "Y": _r25(q[1], 7),
                                           "Z": _r25(q[2], 7), "W": _r25(q[3], 7)}
    corners = [tuple(round(cface[i] + dl[i] * sl * L / 2.0 + dh[i] * sh * H / 2.0, 4) for i in range(3))
               for sl, sh in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return k, corners


def seal_round_door26b(rd, name):
    """The collar (both faces) and the deck's corner slabs for the round door whose bulkhead stands at y = rd['plane']."""
    y_line, cx, floor = rd["plane"], XC, DECK_Z
    zc = floor + ROUND25["centre"]
    r_in, r_out = SEAL26B["r_in"], SEAL26B["r_out"]
    r_c = (r_in + r_out) / 2.0
    plates, skipped = [], 0
    for face, ny in (("gangway", -1.0), ("deck", 1.0)):
        nf = (0.0, ny, 0.0)
        for k in range(_PL26B):
            th = 2.0 * _HALF26B * k
            o = (_m26b.cos(th), 0.0, _m26b.sin(th))
            t = (-o[2], 0.0, o[0])
            # a plate wholly under the floor is left out (the floor covers it)
            top = max(zc + o[2] * r + t[2] * s * _L26B / 2.0 for r in (r_in, r_out) for s in (-1, 1))
            if top < floor + 0.01:
                skipped += 1
                continue
            proud = SEAL26B["faces"][k % 2]
            c = (cx + o[0] * r_c, y_line + ny * proud, zc + o[2] * r_c)
            kid, corners = slab26b(c, t, o, nf, _L26B, _H26B, SEAL26B["depth"], "%s bulkhead collar" % name)
            plates.append({"id": kid, "face": face, "angle": round(_m26b.degrees(th), 2), "proud": proud,
                           "corners": corners})
    # the deck's corner slabs: where the gangway's face has them (round_door25), 1 cm proud of the deck's face
    A_ = ROUND25["apothem"]
    corners = []
    for al in (45.0, 135.0, 225.0, 315.0):
        o = (_m26b.cos(_m26b.radians(al)), 0.0, _m26b.sin(_m26b.radians(al)))
        t = (-o[2], 0.0, o[0])
        c = (cx + o[0] * (A_ + 0.3), y_line + SEAL26B["corner_proud"], zc + o[2] * (A_ + 0.3))
        kid, cs = slab26b(c, t, o, (0.0, 1.0, 0.0), 1.1, 0.6, SEAL26B["corner_depth"], "%s bulkhead corner (deck face)" % name)
        corners.append({"id": kid, "angle": al, "corners": cs})
    return plates, corners, skipped


def _covered26b(plates, cx, zc, face, r, th):
    """Is the point at radius r, angle th (round the bore's centre, in the wall's plane) inside a plate of `face`?"""
    px, pz = cx + r * _m26b.cos(th), zc + r * _m26b.sin(th)
    for pl in plates:
        if pl["face"] != face:
            continue
        a, b, _, d = pl["corners"]
        ux, uz = b[0] - a[0], b[2] - a[2]          # along the plate
        vx, vz = d[0] - a[0], d[2] - a[2]          # across it (radially)
        wx, wz = px - a[0], pz - a[2]
        su = (wx * ux + wz * uz) / (ux * ux + uz * uz)
        sv = (wx * vx + wz * vz) / (vx * vx + vz * vz)
        if -1e-6 <= su <= 1 + 1e-6 and -1e-6 <= sv <= 1 + 1e-6:
            return True
    return False


p.folder("CP Doors", "#C9A86A")
R26B_LAYOUT["seal"] = dict(SEAL26B, plate_l=_L26B, plate_h=_H26B)
R26B_LAYOUT["doors"] = []
for _rd in R25_LAYOUT["round_doors"]["doors"]:
    _nm = {"D028": "D028 sky deck gate", "D712": "D712 sky port hatch"}[_rd["id"]]
    _plates, _corners, _skip = seal_round_door26b(_rd, _nm)
    _zc = DECK_Z + ROUND25["centre"]
    # every point between check radii, all round (every half degree, above the floor), on each face: in a plate
    _miss = []
    for _face in ("gangway", "deck"):
        for _i in range(720):
            _th = _m26b.radians(_i * 0.5)
            for _j in range(0, 42):
                _r = SEAL26B["check"][0] + _j * 0.005
                if _r > SEAL26B["check"][1] + 1e-9:
                    break
                if _zc + _r * _m26b.sin(_th) < DECK_Z + 0.01:
                    continue
                if not _covered26b(_plates, XC, _zc, _face, _r, _th):
                    _miss.append((_face, round(_i * 0.5, 1), round(_r, 3)))
    assert not _miss, ("the collar leaves points uncovered", _rd["id"], _miss[:8], len(_miss))
    _per = {f: sum(1 for x in _plates if x["face"] == f) for f in ("gangway", "deck")}
    assert _per["gangway"] == _per["deck"] and _per["gangway"] >= 18, _per
    R26B_LAYOUT["doors"].append({"id": _rd["id"], "plane": _rd["plane"], "x": XC, "zc": _zc, "floor": DECK_Z,
                                 "plates": _plates, "corners": _corners, "skipped": _skip})
    _log26b("%s (the %s): the bulkhead sealed round the bore -- %d collar plates on the gangway's face, %d on the "
            "deck's (r %.3f..%.2f, %d under the floor left out), 4 corner slabs on the deck's face; every point r "
            "%.3f..%.2f covered on both faces" % (_rd["id"], _nm[5:], _per["gangway"], _per["deck"], SEAL26B["r_in"],
                                                  SEAL26B["r_out"], _skip, SEAL26B["check"][0], SEAL26B["check"][1]))
R26B_LAYOUT["added"] = {"meshes": len(p.added) - R26B_START["meshes"], "elements": len(p.elements) - R26B_START["elements"],
                        "collisions": len(p.collisions) - R26B_START["collisions"]}
assert R26B_LAYOUT["added"]["collisions"] == 0 and R26B_LAYOUT["added"]["elements"] == 0, R26B_LAYOUT["added"]
_log26b("+%d meshes (no collision, no elements)" % R26B_LAYOUT["added"]["meshes"])
