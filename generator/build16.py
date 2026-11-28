# build16 (kit r16; exec'd by build5.py after build14.py, before the shift -- design frame): THE OWNER'S FIX LIST.
#
# The owner (2026-11-14) sent a list of fixes for the palace ("some things already done just skip"), then: "all of it",
# hotel containers as personal storage, the shuttle's view blocked "inside the cabin", synced doors, and for the lifts
# "open sides at the landings". This round (r16) is the fixes and the decor; the Sky Garden ring is r17, the systems
# (doors, storage, map, NPCs, the NCX shuttle) r18.
#
#   build16_fix.py      the TV pole standing in the U2 pool bar and the one in the L2 staff room moved out; the resort's
#                       STAFF ONLY sign (6.5 m up in mid-air) onto the staff gate's lintel; the docked shuttle's hull
#                       cut out of the passenger cabin (its bulkheads stood in the cabin and blocked the view to the
#                       back); every Grand Lift and North Lift landing closed beside its door with glass in metal frames
#                       (the shaft faces had open strips and a strip without collision beside every door); the
#                       carpet from each penthouse bridge to the promenade's carpet
#   build16_decor.py    trash cans, AC units and vents, vendor counters stocked with food and drink (one at the Sky
#                       Port), the nightclub's dance floor and spotlights (the Pyramid club's own effects), the resort
#                       staff section dressed, new art in the Galleria
#   build16_collide.py  collision boxes for the solid things players walked through (sofas, tables, counters, beds...)
# Deterministic: no random choices outside fixed seeds.
import json as _json16
import math as _m16

from ncwe_builder import rotated_bounds as _rb16

R16_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions)}
R16_LOG = []
R16_LAYOUT = {}


def _log16(*a):
    R16_LOG.append(" ".join(str(x) for x in a))


def obj_pos(o):
    t = o["Transform"]["Position"]
    return (t["X"], t["Y"], t["Z"])


def obj_tilted(o):
    q = o["Transform"]["Rotation"]
    return not q.get("IsIdentity") and (abs(q["X"]) > 1e-5 or abs(q["Y"]) > 1e-5)


def obj_yaw(o):
    q = o["Transform"]["Rotation"]
    if q.get("IsIdentity"):
        return 0.0
    assert not obj_tilted(o), "a tilted object: %s" % o.get("Name")
    return _m16.degrees(2.0 * _m16.atan2(q["Z"], q["W"]))


def _qrot16(q, v):
    """Rotate v by the unit quaternion q (x, y, z, w)."""
    x, y, z, w = q
    ux, uy, uz = v
    tx, ty, tz = 2 * (y * uz - z * uy), 2 * (z * ux - x * uz), 2 * (x * uy - y * ux)
    return (ux + w * tx + (y * tz - z * ty), uy + w * ty + (z * tx - x * tz), uz + w * tz + (x * ty - y * tx))


def box_world_aabb(o, mn, mx, scale=(1.0, 1.0, 1.0), offset=(0.0, 0.0, 0.0)):
    """World axis box of an object's local box (any rotation: the 8 corners turned by its quaternion)."""
    q = o["Transform"]["Rotation"]
    qq = (0.0, 0.0, 0.0, 1.0) if q.get("IsIdentity") else (q["X"], q["Y"], q["Z"], q["W"])
    pos = obj_pos(o)
    xs, ys, zs = [], [], []
    for cx in (mn[0], mx[0]):
        for cy in (mn[1], mx[1]):
            for cz in (mn[2], mx[2]):
                v = _qrot16(qq, ((cx + offset[0]) * scale[0], (cy + offset[1]) * scale[1], (cz + offset[2]) * scale[2]))
                xs.append(pos[0] + v[0]); ys.append(pos[1] + v[1]); zs.append(pos[2] + v[2])
    return ((min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs)))


def obj_scale(o):
    s = o["Transform"]["Scale"]
    return (s["X"], s["Y"], s["Z"])


def coll_aabb(c):
    """World boxes (min, max) of a collision's box shapes (any rotation of the node; shapes unrotated in it)."""
    out = []
    for sh in c["Shapes"]:
        h, sp = sh["HalfExtents"], sh["Position"]
        out.append(box_world_aabb(c, (-h["X"], -h["Y"], -h["Z"]), (h["X"], h["Y"], h["Z"]),
                                  offset=(sp["X"], sp["Y"], sp["Z"])))
    return out


# what is known of every asset's bounds: the generator's own asset tables, then models/asset_bounds.json (measured)
import os as _os16
ASSET_BOUNDS16 = {}
for _v in list(globals().values()):
    if isinstance(_v, dict) and isinstance(_v.get("path"), str) and "min" in _v and "max" in _v:
        _mn, _mx = _v["min"], _v["max"]
        if any(abs(a - b) > 1e-6 for a, b in zip(_mn, _mx)):
            ASSET_BOUNDS16.setdefault(_v["path"], (tuple(_mn), tuple(_mx)))
if _os16.path.exists(_os16.path.join("models", "asset_bounds.json")):
    for _k, (_mn, _mx) in _json16.load(open(_os16.path.join("models", "asset_bounds.json")))["assets"].items():
        ASSET_BOUNDS16.setdefault(_k, (tuple(_mn), tuple(_mx)))
# r29c: a custom mesh's entry is kept under the id it had when it was measured, but every re-import in NCWE Studio gives
# the mesh a new id (models/ids.json): the same bounds serve its current path, so the vents, the collisions and the
# NCART entrances' planner keep seeing it (r29b's re-imports had left eleven of them unknown)
import re as _re16
_ids16 = _json16.load(open(_os16.path.join("models", "ids.json")))["meshes"] \
    if _os16.path.exists(_os16.path.join("models", "ids.json")) else {}
_alias16 = []
for _k, _b in list(ASSET_BOUNDS16.items()):
    _mm = _re16.match(r"ncwe\\custom\\(.+)_[0-9a-f]{6}\\", _k)
    if _mm and _mm.group(1) in _ids16:
        _cur = "ncwe\\custom\\%s\\%s.mesh" % (_ids16[_mm.group(1)], _ids16[_mm.group(1)])
        if _cur not in ASSET_BOUNDS16:
            ASSET_BOUNDS16[_cur] = _b
            _alias16.append(_mm.group(1))
print("build16: bounds: %d custom mesh(es) measured under an older id, now under their current one: %s"
      % (len(_alias16), ", ".join(sorted(_alias16)) or "none"))

exec(open("build16_fix.py").read())
exec(open("build16_decor.py").read())
exec(open("build16_collide.py").read())

R16_INFO = {"net": {key: (len(t) - R16_START[key]) for key, t in (("meshes", p.added), ("elements", p.elements),
                                                                   ("collisions", p.collisions))}}
R16_LAYOUT["info"] = R16_INFO
print("build16:", "; ".join(R16_LOG), "| net change", R16_INFO)
