# build16_collide (exec'd by build16.py; design frame): COLLISION ON THE THINGS PLAYERS WALKED THROUGH.
#
# The owner's list: "collisions on objects". NCWE's added meshes carry no collision of their own: every wall and floor
# got a box from the generator, and so did most furniture, but not all of it -- sofas, chairs, stools, beds, planters,
# palms, pianos, sculptures, kitchen units, cabinets, stands... Every piece of furniture and decor a player could walk
# into is checked: its box (the asset's own bounds, turned and scaled as it stands) is sampled at knee height on a
# 3 x 3 grid; where fewer than 5 of the 9 points are inside an existing collision box, it gets one of its own -- its
# footprint (the trunk only for palms and plants), from its foot to its top (2.4 m at most). Nothing is moved or
# removed; small things (bottles, glasses, lamps, rugs, bedding, posters, signs) are left alone.
import json as _jc16
import os as _oc16

import walkable as _wkc16

p.folder("CP Collisions (r16)", "#7CFC9A")
_BOUNDS_FILE = _oc16.path.join("models", "asset_bounds.json")      # asset -> [min, max], measured in NCWE Studio
_BOUNDS = dict(ASSET_BOUNDS16)
for _v in list(globals().values()):
    if isinstance(_v, dict) and isinstance(_v.get("path"), str) and "min" in _v and "max" in _v:
        _mn, _mx = _v["min"], _v["max"]
        if any(abs(a - b) > 1e-6 for a, b in zip(_mn, _mx)):
            _BOUNDS.setdefault(_v["path"], (tuple(_mn), tuple(_mx)))
if _oc16.path.exists(_BOUNDS_FILE):
    for _k, (_mn, _mx) in _jc16.load(open(_BOUNDS_FILE))["assets"].items():
        _BOUNDS.setdefault(_k, (tuple(_mn), tuple(_mx)))

COLL_INCLUDE = ("\\furniture\\", "\\misc\\sculptures\\", "\\misc\\music\\", "\\recreation\\", "\\small_shops\\",
                "\\weapons\\vendor\\", "\\containers\\", "\\vegetation\\", "planter", "\\misc\\various\\",
                "\\lootable_containers\\")
COLL_EXCLUDE = ("\\textiles\\", "\\food\\", "\\tableware\\", "\\signage\\", "\\painting\\", "\\posters\\", "\\frames\\",
                "ceiling_lamp", "\\q201_q203_", "orbital_station_a.mesh", "umbrella", "_roof_", "tv_frame", "tv_stand_mount",
                "\\fern_grass\\", "\\climber\\", "\\morus\\", "xate_low")     # (ground cover: walked through)
COLL_PLANT = ("\\vegetation\\",)
COLL_TRUNK = 0.35                  # a palm's or plant's box: its trunk, this wide
COLL_PLANT_MIN_H = 1.2             # (low plants -- ferns, vines, shrubs -- get none)
COLL_INSET = {"kiosk_": 0.8}       # a kiosk's roof overhangs its counter: its box stands this far in all round
COLL_MAX_H = 2.4
COLL_MIN = 0.22                    # thinner than this either way, or lower than COLL_MIN_H: left alone
COLL_MIN_H = 0.3


def _want(path):
    pl = path.lower()
    return any(s in pl for s in COLL_INCLUDE) and not any(s in pl for s in COLL_EXCLUDE)


_cands = [(k, o) for k, o in p.added.items() if _want((o.get("Mesh") or {}).get("Path") or "")]
_unknown = sorted({o["Mesh"]["Path"] for k, o in _cands if o["Mesh"]["Path"] not in _BOUNDS})
R16_LAYOUT["collide_unknown_bounds"] = _unknown
_boxes_c16 = _wkc16.boxes_of(p.collisions.values())
# a coarse grid over the boxes (5 m cells) so each test looks at a few dozen boxes, not 13 000
_GRID_C16 = {}
for _b in _boxes_c16:
    for _gx in range(int(_m16.floor(_b.lo[0] / 5.0)), int(_m16.floor(_b.hi[0] / 5.0)) + 1):
        for _gy in range(int(_m16.floor(_b.lo[1] / 5.0)), int(_m16.floor(_b.hi[1] / 5.0)) + 1):
            if (_b.hi[0] - _b.lo[0]) * (_b.hi[1] - _b.lo[1]) > 40000.0:
                continue        # (the few huge boxes go in a list of their own)
            _GRID_C16.setdefault((_gx, _gy), []).append(_b)
_HUGE_C16 = [_b for _b in _boxes_c16 if (_b.hi[0] - _b.lo[0]) * (_b.hi[1] - _b.lo[1]) > 40000.0]


def _inside_any(pt):
    for _b in _GRID_C16.get((int(_m16.floor(pt[0] / 5.0)), int(_m16.floor(pt[1] / 5.0))), ()) :
        if _b.contains(pt):
            return True
    return any(_b.contains(pt) for _b in _HUGE_C16)


COLLIDE16 = {"checked": 0, "covered": 0, "added": 0, "skipped_small": 0, "skipped_tilted": 0, "no_bounds": 0, "by_asset": {}}
for _k, _o in _cands:
    _path = _o["Mesh"]["Path"]
    if _path not in _BOUNDS:
        COLLIDE16["no_bounds"] += 1
        continue
    if obj_tilted(_o):
        COLLIDE16["skipped_tilted"] += 1
        continue
    COLLIDE16["checked"] += 1
    _mn, _mx = _BOUNDS[_path]
    _sc = obj_scale(_o)
    _yaw = obj_yaw(_o)
    _pos = obj_pos(_o)
    _lx0, _lx1 = sorted((_mn[0] * _sc[0], _mx[0] * _sc[0]))
    _ly0, _ly1 = sorted((_mn[1] * _sc[1], _mx[1] * _sc[1]))
    _lz0, _lz1 = sorted((_mn[2] * _sc[2], _mx[2] * _sc[2]))
    if any(s in _path.lower() for s in COLL_PLANT):     # a palm or plant: its trunk round its pivot
        if _lz1 - _lz0 < COLL_PLANT_MIN_H:
            COLLIDE16["skipped_small"] += 1
            continue
        _lx0, _lx1, _ly0, _ly1 = -COLL_TRUNK / 2.0, COLL_TRUNK / 2.0, -COLL_TRUNK / 2.0, COLL_TRUNK / 2.0
    for _key, _ins in COLL_INSET.items():
        if _key in _path.lower():
            _lx0, _lx1, _ly0, _ly1 = _lx0 + _ins, _lx1 - _ins, _ly0 + _ins, _ly1 - _ins
    if (_lx1 - _lx0) < COLL_MIN or (_ly1 - _ly0) < COLL_MIN or (_lz1 - _lz0) < COLL_MIN_H:
        COLLIDE16["skipped_small"] += 1
        continue
    _c, _s = _m16.cos(_m16.radians(_yaw)), _m16.sin(_m16.radians(_yaw))
    _zt = _pos[2] + _lz0 + min(0.5, (_lz1 - _lz0) / 2.0)
    _hits = 0
    for _fx in (0.2, 0.5, 0.8):
        for _fy in (0.2, 0.5, 0.8):
            _ax, _ay = _lx0 + (_lx1 - _lx0) * _fx, _ly0 + (_ly1 - _ly0) * _fy
            if _inside_any((_pos[0] + _ax * _c - _ay * _s, _pos[1] + _ax * _s + _ay * _c, _zt)):
                _hits += 1
    if _hits >= 5:
        COLLIDE16["covered"] += 1
        continue
    _h = min(COLL_MAX_H, _lz1 - _lz0)
    _cx, _cy = (_lx0 + _lx1) / 2.0, (_ly0 + _ly1) / 2.0
    p.box((_pos[0] + _cx * _c - _cy * _s, _pos[1] + _cx * _s + _cy * _c, _pos[2] + _lz0 + _h / 2.0),
          (_lx1 - _lx0, _ly1 - _ly0, _h), yaw=_yaw, name=(_o.get("Name") or "object") + " collision (r16)")
    COLLIDE16["added"] += 1
    _an = _path.split("\\")[-1][:-5]
    COLLIDE16["by_asset"][_an] = COLLIDE16["by_asset"].get(_an, 0) + 1
R16_LAYOUT["collide"] = COLLIDE16
_log16("collisions: %d objects checked, %d already solid, %d boxes added, %d too small, %d tilted, %d without bounds "
       "(%d assets)" % (COLLIDE16["checked"], COLLIDE16["covered"], COLLIDE16["added"], COLLIDE16["skipped_small"],
                        COLLIDE16["skipped_tilted"], COLLIDE16["no_bounds"], len(_unknown)))
p.folder("CP Fixes (r16)", "#FF5A5A")
