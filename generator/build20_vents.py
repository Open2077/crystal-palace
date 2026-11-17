# build20_vents.py (exec'd by build20.py last, after A -- design frame): G. THE PALACE'S VENTILATION.
#
# The owner (2026-11-17): "we need more ventelation vents throughout the whole palace and ventilation shafts properly
# aligned to look like a real corporate exotic luxury space station casino resort".
#
# First a spatial index of every project mesh whose bounds are known (an oriented box per mesh: its local box, scaled
# and turned like the mesh), so each vent can find the wall it sits on, the ceiling over it and anything in its way.
import json as _jG
import math as _mG
import os as _osG

VENT20 = R20_LAYOUT.setdefault("vents", {})


# ---------------------------------------------------------------------------------------------- the mesh index
class _ObbG:
    __slots__ = ("c", "q", "qi", "h", "name", "oid", "path", "lo", "hi", "ax")


# what the index leaves out: the station hull and the sky (they are everywhere), water patches
_SKIP_G = ("orbital_station_a.mesh", "q201_q203_starfield", "global_ocean_patch", "space_", "q201_q203_earth")


def _mesh_obb(oid, o, mn, mx):
    t = o["Transform"]
    rq = t["Rotation"]
    q = (0.0, 0.0, 0.0, 1.0) if rq.get("IsIdentity") else (rq["X"], rq["Y"], rq["Z"], rq["W"])
    s = (t["Scale"]["X"], t["Scale"]["Y"], t["Scale"]["Z"])
    lc = ((mn[0] + mx[0]) / 2.0 * s[0], (mn[1] + mx[1]) / 2.0 * s[1], (mn[2] + mx[2]) / 2.0 * s[2])
    wc = _qrot16(q, lc)
    b = _ObbG()
    b.c = (t["Position"]["X"] + wc[0], t["Position"]["Y"] + wc[1], t["Position"]["Z"] + wc[2])
    b.q, b.qi = q, (-q[0], -q[1], -q[2], q[3])
    b.h = (abs((mx[0] - mn[0]) / 2.0 * s[0]), abs((mx[1] - mn[1]) / 2.0 * s[1]), abs((mx[2] - mn[2]) / 2.0 * s[2]))
    b.name, b.oid, b.path = o.get("Name") or "", oid, o["Mesh"]["Path"]
    b.ax = (_qrot16(q, (1.0, 0.0, 0.0)), _qrot16(q, (0.0, 1.0, 0.0)), _qrot16(q, (0.0, 0.0, 1.0)))
    r = [abs(b.ax[0][k]) * b.h[0] + abs(b.ax[1][k]) * b.h[1] + abs(b.ax[2][k]) * b.h[2] for k in range(3)]
    b.lo = (b.c[0] - r[0], b.c[1] - r[1], b.c[2] - r[2])
    b.hi = (b.c[0] + r[0], b.c[1] + r[1], b.c[2] + r[2])
    return b


def _build_mix():
    grid, unknown, n = {}, {}, 0
    for oid, o in p.added.items():
        path = (o.get("Mesh") or {}).get("Path", "")
        if any(s in path for s in _SKIP_G):
            continue
        bd = ASSET_BOUNDS16.get(path)
        if bd is None:
            unknown[path] = unknown.get(path, 0) + 1
            continue
        b = _mesh_obb(oid, o, bd[0], bd[1])
        if (b.hi[0] - b.lo[0]) * (b.hi[1] - b.lo[1]) > 160000.0:
            continue                                            # nothing that big is furniture or a wall
        n += 1
        for gx in range(int(_mG.floor(b.lo[0] / 4.0)), int(_mG.floor(b.hi[0] / 4.0)) + 1):
            for gy in range(int(_mG.floor(b.lo[1] / 4.0)), int(_mG.floor(b.hi[1] / 4.0)) + 1):
                grid.setdefault((gx, gy), []).append(b)
    return grid, unknown, n


_MIX, _MIX_UNKNOWN, _MIX_N = _build_mix()
VENT20["index"] = {"meshes": _MIX_N, "unknown_paths": len(_MIX_UNKNOWN), "unknown_meshes": sum(_MIX_UNKNOWN.values())}
if _osG.environ.get("CP_DUMP_UNKNOWN"):
    with open(_osG.environ["CP_DUMP_UNKNOWN"], "w") as _f:
        _jG.dump(sorted(_MIX_UNKNOWN.items(), key=lambda kv: -kv[1]), _f, indent=1)
_log20("vents: index of %(meshes)d meshes (%(unknown_meshes)d meshes of %(unknown_paths)d assets without known bounds)"
       % VENT20["index"])


def _grid_add(grid, b):
    for gx in range(int(_mG.floor(b.lo[0] / 4.0)), int(_mG.floor(b.hi[0] / 4.0)) + 1):
        for gy in range(int(_mG.floor(b.lo[1] / 4.0)), int(_mG.floor(b.hi[1] / 4.0)) + 1):
            grid.setdefault((gx, gy), []).append(b)


def _build_cix():
    """The collision boxes as the same oriented boxes (each box shape of each collision)."""
    grid = {}
    for cid, c in p.collisions.items():
        rq = c["Transform"]["Rotation"]
        tq = (0.0, 0.0, 0.0, 1.0) if rq.get("IsIdentity") else (rq["X"], rq["Y"], rq["Z"], rq["W"])
        tp = obj_pos(c)
        for sh in c["Shapes"]:
            if sh.get("Kind", 0) != 0:
                continue
            sr = sh["Rotation"]
            sq = (0.0, 0.0, 0.0, 1.0) if sr.get("IsIdentity") else (sr["X"], sr["Y"], sr["Z"], sr["W"])
            o = _qrot16(tq, (sh["Position"]["X"], sh["Position"]["Y"], sh["Position"]["Z"]))
            he = sh.get("HalfExtents") or sh["Size"]
            ax, ay, az, aw = tq
            bx, by, bz, bw = sq
            q = (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                 aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
            b = _ObbG()
            b.c = (tp[0] + o[0], tp[1] + o[1], tp[2] + o[2])
            b.q, b.qi = q, (-q[0], -q[1], -q[2], q[3])
            b.h = (he["X"], he["Y"], he["Z"])
            b.name, b.oid, b.path = c.get("Name") or "", cid, "collision"
            b.ax = (_qrot16(q, (1.0, 0.0, 0.0)), _qrot16(q, (0.0, 1.0, 0.0)), _qrot16(q, (0.0, 0.0, 1.0)))
            r = [abs(b.ax[0][k]) * b.h[0] + abs(b.ax[1][k]) * b.h[1] + abs(b.ax[2][k]) * b.h[2] for k in range(3)]
            b.lo = (b.c[0] - r[0], b.c[1] - r[1], b.c[2] - r[2])
            b.hi = (b.c[0] + r[0], b.c[1] + r[1], b.c[2] + r[2])
            if (b.hi[0] - b.lo[0]) * (b.hi[1] - b.lo[1]) > 160000.0:
                continue
            _grid_add(grid, b)
    return grid


_CIX = _build_cix()
# the elements a vent must keep clear of: entities (doors, devices, holograms: a column 1 m round, 3 m up from where
# they stand) and lights (a point)
_EIX = {}
for _eid, _e in p.elements.items():
    _k = _e["Properties"].get("Kind")
    if _k not in (0, 6):
        continue
    _q = obj_pos(_e)
    _EIX.setdefault((int(_mG.floor(_q[0] / 4.0)), int(_mG.floor(_q[1] / 4.0))), []).append(
        (_q, _k, _e.get("Name") or "", _eid))


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _sat(ca, aa, ha, b):
    """Does the oriented box (centre ca, unit axes aa, half sizes ha) overlap the index box b? (separating axes)"""
    d = (b.c[0] - ca[0], b.c[1] - ca[1], b.c[2] - ca[2])
    axes = list(aa) + list(b.ax)
    for i in range(3):
        for j in range(3):
            cr = _cross(aa[i], b.ax[j])
            if _dot(cr, cr) > 1e-10:
                axes.append(cr)
    for L in axes:
        ra = ha[0] * abs(_dot(aa[0], L)) + ha[1] * abs(_dot(aa[1], L)) + ha[2] * abs(_dot(aa[2], L))
        rb = b.h[0] * abs(_dot(b.ax[0], L)) + b.h[1] * abs(_dot(b.ax[1], L)) + b.h[2] * abs(_dot(b.ax[2], L))
        if abs(_dot(d, L)) > ra + rb + 1e-6:
            return False
    return True


def overlaps(grid, c, axes, h, skip=None):
    """The index boxes (of grid: _MIX or _CIX) that the oriented box (c, axes, h) overlaps; skip(b) leaves one out."""
    r = [abs(axes[0][k]) * h[0] + abs(axes[1][k]) * h[1] + abs(axes[2][k]) * h[2] for k in range(3)]
    lo, hi = (c[0] - r[0], c[1] - r[1], c[2] - r[2]), (c[0] + r[0], c[1] + r[1], c[2] + r[2])
    out, seen = [], set()
    for gx in range(int(_mG.floor(lo[0] / 4.0)), int(_mG.floor(hi[0] / 4.0)) + 1):
        for gy in range(int(_mG.floor(lo[1] / 4.0)), int(_mG.floor(hi[1] / 4.0)) + 1):
            for b in grid.get((gx, gy), ()):
                if id(b) in seen:
                    continue
                seen.add(id(b))
                if b.hi[0] < lo[0] or b.lo[0] > hi[0] or b.hi[1] < lo[1] or b.lo[1] > hi[1] or b.hi[2] < lo[2] or b.lo[2] > hi[2]:
                    continue
                if skip is not None and skip(b):
                    continue
                if _sat(c, axes, h, b):
                    out.append(b)
    return out


def elements_near(c, axes, h, pad=0.5):
    """Entities (a column 1 m round, 3 m tall) and lights within pad of the oriented box."""
    r = [abs(axes[0][k]) * h[0] + abs(axes[1][k]) * h[1] + abs(axes[2][k]) * h[2] for k in range(3)]
    out = []
    for gx in range(int(_mG.floor((c[0] - r[0] - 2.0) / 4.0)), int(_mG.floor((c[0] + r[0] + 2.0) / 4.0)) + 1):
        for gy in range(int(_mG.floor((c[1] - r[1] - 2.0) / 4.0)), int(_mG.floor((c[1] + r[1] + 2.0) / 4.0)) + 1):
            for q, k, nm, eid in _EIX.get((gx, gy), ()):
                rad, z0, z1 = (0.5 + pad, q[2], q[2] + 3.0) if k == 6 else (pad, q[2], q[2])
                # the element's column against the box, in the box's frame
                d = (q[0] - c[0], q[1] - c[1])
                lx = d[0] * axes[0][0] + d[1] * axes[0][1]
                ly = d[0] * axes[1][0] + d[1] * axes[1][1]
                if abs(lx) > h[0] + rad or abs(ly) > h[1] + rad:
                    continue
                if z1 < c[2] - h[2] - pad or z0 > c[2] + h[2] + pad:
                    continue
                out.append((nm, eid))
    return out


def ray_mix(grid, o, d, maxd, keep=None):
    """The nearest box of grid along o + t d (0 <= t <= maxd) that keep(b) accepts: (t, b) or None."""
    cells = set()
    n = max(2, int(maxd / 2.0) + 2)
    for k in range(n + 1):
        t = maxd * k / n
        cells.add((int(_mG.floor((o[0] + d[0] * t) / 4.0)), int(_mG.floor((o[1] + d[1] * t) / 4.0))))
    best, seen = None, set()
    for cc in cells:
        for b in grid.get(cc, ()):
            if id(b) in seen:
                continue
            seen.add(id(b))
            if keep is not None and not keep(b):
                continue
            lo = _qrot16(b.qi, (o[0] - b.c[0], o[1] - b.c[1], o[2] - b.c[2]))
            ld = _qrot16(b.qi, d)
            t0, t1, ok = -1e9, 1e9, True
            for k in range(3):
                if abs(ld[k]) < 1e-12:
                    if abs(lo[k]) > b.h[k]:
                        ok = False
                        break
                else:
                    a_, b_ = (-b.h[k] - lo[k]) / ld[k], (b.h[k] - lo[k]) / ld[k]
                    if a_ > b_:
                        a_, b_ = b_, a_
                    t0, t1 = max(t0, a_), min(t1, b_)
                    if t0 > t1:
                        ok = False
                        break
            if ok and t1 >= 0.0 and t0 <= maxd:
                tt = max(t0, 0.0)
                if best is None or tt < best[0]:
                    best = (tt, b)
    return best


def _flat(b):
    """A ceiling-like box: thin and level, broad."""
    return (b.hi[2] - b.lo[2]) <= 0.6 and max(b.hi[0] - b.lo[0], b.hi[1] - b.lo[1]) >= 1.5


def _frame_th(th):
    """Unit axes of the polar frame at angle th: along the CCW tangent, outwards, up."""
    t, o = tang(th), outw(th)
    return ((t[0], t[1], 0.0), (o[0], o[1], 0.0), (0.0, 0.0, 1.0))


def _names(hits, n=4):
    out = []
    for h in hits:
        nm = h.name if isinstance(h, _ObbG) else h[0]
        if nm not in out:
            out.append(nm)
    return out[:n]


p.folder("CP Ventilation (r20)", "#7FA7C9")

# =============================================================================================== G1. the supply mains
# A sleek duct (the station-grade ventilation_shaft_02 set: a 0.78 m rounded-square section with flanges and clamps,
# black in the guest halls) runs along every hall's outer wall in each bay between two of its pilasters, its top
# just under the ceiling (or the wall's top under a glass roof), its back 4 cm off the wall. It is fitted to the bay:
# both ends pass 3 cm into the pilasters (the duct runs on through them like a chase, its flanges hidden), its
# pieces are scaled alike so the joints share one line along the whole hall. In the middle of each bay a tee turns an outlet into the room, a fan
# grille on its end. A bay with anything in the duct's way (a sign, a screen, a lamp, a lift, a door) is left bare.
D02 = B + "decoration\\public_utility\\vents\\ventilation_shaft_02\\ventilation_shaft_02_%s.mesh"
DUCT_PIECES = {"a": (D02 % "a", 1.98), "b": (D02 % "b", 0.66), "g": (D02 % "g", 1.32)}
DUCT_FAN = D02 % "i"                  # a fan grille, 0.78 square, 0.2 deep along its +Y
DUCT_HALF = 0.39
DUCT_GAP_WALL, DUCT_GAP_TOP, DUCT_EMBED = 0.04, 0.03, 0.03
DUCT_TEE_OUT = 0.66                   # the tee's branch port, from the duct's axis
DUCT_TECH = ("staff pilaster",)       # back-of-house halls: the plain (beige) finish
MAINS20 = VENT20.setdefault("mains", {"bays": [], "skipped": []})
_pil20 = {}
for _oid, _o in p.added.items():
    _n = _o.get("Name") or ""
    if _o["Mesh"]["Path"] != PILASTER["path"] or not _n.endswith(" pilaster") or obj_tilted(_o):
        continue
    _x, _y, _z = obj_pos(_o)
    _th, _r = polar20(_x, _y)
    if _r < 200.0:
        continue
    _pil20.setdefault((_n, round(_z, 2), round(_r, 1)), []).append((_th, _oid, _o))


def _duct_mix(L):
    """The bay's pieces: one unit per ~11 m (a wide bay, where a pilaster was left out, takes two), each unit k 'a'
    and m 'b' either side of a tee; all scaled alike along the duct (0.88..1.18): the fewest pieces, then the scale
    nearest 1. Returns the sequence and the scale, or None."""
    units = max(1, int(round(L / 11.0)))
    best = None
    for k in range(0, 8):
        for m in (0, 1):
            nat = units * (2 * k * 1.98 + 2 * m * 0.66 + 1.32)
            s = L / nat
            if not 0.88 <= s <= 1.18:
                continue
            cost = units * (2 * k + 2 * m + 1) + 4.0 * abs(s - 1.0)
            if best is None or cost < best[2]:
                best = ((["a"] * k + ["b"] * m + ["g"] + ["b"] * m + ["a"] * k) * units, s, cost)
    return None if best is None else best[:2]


def _half_along(oid, th):
    """A pilaster's half width along the wall's tangent at th (from its own oriented box)."""
    o = p.added[oid]
    b = _mesh_obb(oid, o, *ASSET_BOUNDS16[o["Mesh"]["Path"]])
    t = tang(th)
    return sum(abs(b.ax[k][0] * t[0] + b.ax[k][1] * t[1]) * b.h[k] for k in range(3))


def _wall_face(th, z, r_from, maxd=3.5, spread=0.2):
    """The outer wall's face at angle th and height z, seen from radius r_from: its radius (the median of three rays,
    th and th +- spread degrees: a bay's middle can fall on the seam between two wall modules), or None."""
    hits = []
    for a in (th - spread, th, th + spread):
        o = P(a, r_from)
        d = outw(a)
        hit = ray_mix(_MIX, (o[0], o[1], z), (d[0], d[1], 0.0), maxd,
                      keep=lambda b: "wall" in b.name and "pilaster" not in b.name)
        if hit is not None:
            hits.append(r_from + hit[0])
    if not hits:
        return None
    hits.sort()
    return hits[len(hits) // 2]


for (_gname, _gz, _gr), _plist in sorted(_pil20.items()):
    _plist.sort(key=lambda t: t[0])
    _tech = _gname in DUCT_TECH
    for (_th0, _id0, _o0), (_th1, _id1, _o1) in zip(_plist, _plist[1:]):
        _bay = {"hall": _gname[:-len(" pilaster")], "th": [round(_th0, 3), round(_th1, 3)]}
        if _th1 - _th0 > 3.05:
            continue                                            # not neighbours: a doorway, a lift, a partition
        _thm = (_th0 + _th1) / 2.0
        _top_p = _gz + 4.001 * obj_scale(_o0)[2]
        # the ceiling (or roof beam) over the bay by the wall, else the pilasters' top
        _probe = P(_thm, _gr - 0.9)
        _up = ray_mix(_MIX, (_probe[0], _probe[1], _gz + 2.6), (0.0, 0.0, 1.0), _top_p - _gz - 2.6 + 0.6,
                      keep=lambda b: _flat(b) and "pilaster" not in b.name)
        _ceil = min(_top_p, _gz + 2.6 + _up[0]) if _up else _top_p
        _ztop = _ceil - DUCT_GAP_TOP
        _zc = _ztop - DUCT_HALF
        if _zc - DUCT_HALF < _gz + 3.2:
            MAINS20["skipped"].append(dict(_bay, why="too low (%.2f m)" % (_ceil - _gz)))
            continue
        _rf = _wall_face(_thm, _zc, _gr - 2.0)
        if _rf is None or _rf < _gr - 0.6:
            MAINS20["skipped"].append(dict(_bay, why="no wall behind"))
            continue
        _rc = _rf - DUCT_GAP_WALL - DUCT_HALF
        # the pilasters' half width along the wall (build5 turns them: their 2 m side runs along the wall, 1.04 m out)
        _wp0, _wp1 = _half_along(_id0, _th0), _half_along(_id1, _th1)
        _ths = _th0 + _mG.degrees((_wp0 - DUCT_EMBED) / _rc)
        _the = _th1 - _mG.degrees((_wp1 - DUCT_EMBED) / _rc)
        _L = _mG.radians(_the - _ths) * _rc
        _mix = _duct_mix(_L)
        if _mix is None:
            MAINS20["skipped"].append(dict(_bay, why="bay too short (%.2f m)" % _L))
            continue
        _seq, _s = _mix
        # what is in the way: the duct's box (between the pilasters' faces, wall to 5 cm in front of it), the outlet's
        # (the box: the duct's own section, 3 cm more on the room side and above and below, none on the wall side --
        # the light bars on the wall stand 2 cm proud of it, the duct's back 4 cm off it)
        _ax = _frame_th(_thm)
        _sag = _rc * (1.0 - _mG.cos(_mG.radians(_the - _ths) / 2.0))
        _r_in, _r_out = _rc - DUCT_HALF - 0.03 - _sag, _rc + DUCT_HALF - 0.005
        _cm = P(_thm, (_r_in + _r_out) / 2.0)
        _box_c = (_cm[0], _cm[1], _zc)
        _box_h = (_L / 2.0 - 0.06, (_r_out - _r_in) / 2.0, DUCT_HALF + 0.02)
        _out_h = (0.5, 0.35, 0.45)
        _outs, _pos = [], 0.0
        for _pc in _seq:
            if _pc == "g":
                _outs.append(P(_ths + _mG.degrees((_pos + 0.66 * _s) / _rc), _rc - DUCT_TEE_OUT - 0.1))
            _pos += DUCT_PIECES[_pc][1] * _s
        _skip = lambda b, _ids=(_id0, _id1): (b.oid in _ids or b.lo[2] >= _ztop - 0.01 or b.name.endswith("pilaster collision") or
                                             ("wall" in b.name and _mG.hypot(b.c[0] - CX, b.c[1] - CY) > _rf - 0.25))
        _hits = overlaps(_MIX, _box_c, _ax, _box_h, _skip) + overlaps(_CIX, _box_c, _ax, _box_h, _skip)
        for _oc in _outs:
            _hits += overlaps(_MIX, (_oc[0], _oc[1], _zc), _ax, _out_h, _skip) + overlaps(_CIX, (_oc[0], _oc[1], _zc), _ax, _out_h, _skip)
        _hits += elements_near(_box_c, _ax, _box_h, pad=0.3)
        if _hits:
            MAINS20["skipped"].append(dict(_bay, why="in the way: " + ", ".join(_names(_hits))))
            continue
        _app = "default" if _tech else "black"
        _pos = 0.0
        _ids = []
        for _pc in _seq:
            _path, _len = DUCT_PIECES[_pc]
            _mid = _ths + _mG.degrees((_pos + _len * _s / 2.0) / _rc)
            _x, _y = P(_mid, _rc)
            if _pc == "g":
                _ids.append(p.mesh(_path, (_x, _y, _zc), yaw=_mid + 180.0, scale=(1.0, _s, 1.0), app=_app,
                                   name=_bay["hall"] + " duct outlet"))
                _gx, _gy = P(_mid, _rc - DUCT_TEE_OUT)
                _ids.append(p.mesh(DUCT_FAN, (_gx, _gy, _zc), yaw=_mid + 90.0, app=_app, name=_bay["hall"] + " duct grille"))
                _bay.setdefault("outlets", []).append([round(_gx, 3), round(_gy, 3), round(_zc, 3)])
            else:
                _ids.append(p.mesh(_path, (_x, _y, _zc), yaw=_mid, scale=(1.0, _s, 1.0), app=_app, name=_bay["hall"] + " duct"))
            _pos += _len * _s
        _bay.update({"r": round(_rc, 3), "z": round(_zc, 3), "top": round(_ztop, 3), "wall": round(_rf, 3),
                     "ends": [round(_ths, 4), round(_the, 4)], "length": round(_L, 3), "scale": round(_s, 4),
                     "pieces": len(_ids), "finish": _app, "floor": _gz})
        MAINS20["bays"].append(_bay)
_mh = {}
for _b in MAINS20["bays"]:
    _mh[_b["hall"]] = _mh.get(_b["hall"], 0) + 1
_why = {}
for _b in MAINS20["skipped"]:
    _w = _b["why"].split(":")[0]
    _why[_w] = _why.get(_w, 0) + 1
_log20("vents: supply mains in %d bays (%s), %d pieces; %d bays left bare (%s)" % (
    len(MAINS20["bays"]), ", ".join("%s %d" % kv for kv in sorted(_mh.items())), sum(b["pieces"] for b in MAINS20["bays"]),
    len(MAINS20["skipped"]), ", ".join("%s %d" % kv for kv in sorted(_why.items()))))

# =============================================================================================== G2. the wall grilles
# r16 put an Arasaka grille 3 m up on every third module of the public halls' long walls ("<wall> vent"). Now every
# module of those walls that is bare there gets one ("<wall> supply grille"), and under each supply grille a long low
# one sits 22 cm off the floor ("<wall> return grille"), wherever nothing stands against the wall: furniture, a slot
# machine, a door, a light bar, a sign.
GR_HIGH = (VENT_W, VENT_H, VENT_Z)           # 1.2 x 0.45, 3 m up (r16's)
GR_LOW = (1.6, 0.26, 0.22)                   # 1.6 x 0.26, 22 cm up
GRILLES20 = VENT20.setdefault("grilles", {"modules": 0, "high": 0, "low": 0, "had": 0, "blocked_high": 0, "blocked_low": 0})
_have_vent = {}
for _oid, _o in p.added.items():
    if _o["Mesh"]["Path"] == VENT["path"]:
        _q = obj_pos(_o)
        _have_vent.setdefault((int(_mG.floor(_q[0] / 4.0)), int(_mG.floor(_q[1] / 4.0))), []).append(_q)


def _vent_at(x, y, z, rad=0.9):
    for gx in range(int(_mG.floor((x - rad) / 4.0)), int(_mG.floor((x + rad) / 4.0)) + 1):
        for gy in range(int(_mG.floor((y - rad) / 4.0)), int(_mG.floor((y + rad) / 4.0)) + 1):
            for q in _have_vent.get((gx, gy), ()):
                if abs(q[2] - z) < 0.5 and _mG.hypot(q[0] - x, q[1] - y) < rad + 0.7:
                    return True
    return False


def _grille_free(wall_oid, wall_name, fx, fy, c, s, nx, ny, floor_z, w, h, z0):
    """Room for a grille w x h whose bottom is z0 on this wall's face: nothing within 0.15 m of it on the wall,
    nothing up to 0.6 m in front of it (the floor and the wall itself apart), no entity or light within 0.3 m."""
    axes = ((c, s, 0.0), (nx, ny, 0.0), (0.0, 0.0, 1.0))
    zb = max(z0 - 0.15, floor_z + 0.05)
    zt = z0 + h + 0.15
    cen = (fx + nx * 0.31, fy + ny * 0.31, (zb + zt) / 2.0)
    half = (w / 2.0 + 0.15, 0.3, (zt - zb) / 2.0)
    skip = lambda b: (b.oid == wall_oid or (b.name == wall_name and b.path == _AR["path"]) or
                      b.name.startswith(wall_name + " collision") or b.hi[2] <= floor_z + 0.05)
    hits = overlaps(_MIX, cen, axes, half, skip) + overlaps(_CIX, cen, axes, half, skip)
    hits += elements_near(cen, axes, half, pad=0.3)
    return not hits


_mods20 = []
for _oid, _o in p.added.items():
    _n = _o.get("Name") or ""
    if _n not in VENT_WALLS or _o["Mesh"]["Path"] != _AR["path"] or obj_tilted(_o):
        continue
    _pz, _sc = obj_pos(_o)[2], obj_scale(_o)
    if not any(abs(_pz - f) < 0.06 for f in _FLOORS16) or _AR_H * _sc[2] < VENT_Z + VENT_H + 0.2 or _AR_LX * _sc[0] < 2.5:
        continue
    _mods20.append((_oid, _o))
_mods20.sort(key=lambda t: (t[1].get("Name"), round(obj_pos(t[1])[2], 1), round(obj_pos(t[1])[0], 2), round(obj_pos(t[1])[1], 2)))
GRILLES20["modules"] = len(_mods20)
for _oid, _o in _mods20:
    _n = _o.get("Name")
    _pos, _yaw, _sc = obj_pos(_o), obj_yaw(_o), obj_scale(_o)
    _c, _s = _mG.cos(_mG.radians(_yaw)), _mG.sin(_mG.radians(_yaw))
    _lxc = -_AR_LX * _sc[0] / 2.0
    _nx, _ny = -_s, _c
    _fx = _pos[0] + _lxc * _c - _AR_TH * _s
    _fy = _pos[1] + _lxc * _s + _AR_TH * _c
    _high = _vent_at(_fx, _fy, _pos[2] + VENT_Z)
    if _high:
        GRILLES20["had"] += 1
    elif _solid_at(_fx + _nx * 0.6, _fy + _ny * 0.6, _pos[2] + VENT_Z + 0.2) or \
            not _grille_free(_oid, _n, _fx, _fy, _c, _s, _nx, _ny, _pos[2], GR_HIGH[0], GR_HIGH[1], _pos[2] + GR_HIGH[2]):
        GRILLES20["blocked_high"] += 1
    else:
        _vx = _fx + _nx * 0.055 + (GR_HIGH[0] / 2.0) * _c
        _vy = _fy + _ny * 0.055 + (GR_HIGH[0] / 2.0) * _s
        p.mesh(VENT["path"], (_vx, _vy, _pos[2] + GR_HIGH[2]), yaw=_yaw, scale=(GR_HIGH[0], 1.0, GR_HIGH[1]), name=_n + " supply grille")
        GRILLES20["high"] += 1
        _high = True
    if not _high:
        continue
    if not _grille_free(_oid, _n, _fx, _fy, _c, _s, _nx, _ny, _pos[2], GR_LOW[0], GR_LOW[1], _pos[2] + GR_LOW[2]):
        GRILLES20["blocked_low"] += 1
        continue
    _vx = _fx + _nx * 0.055 + (GR_LOW[0] / 2.0) * _c
    _vy = _fy + _ny * 0.055 + (GR_LOW[0] / 2.0) * _s
    p.mesh(VENT["path"], (_vx, _vy, _pos[2] + GR_LOW[2]), yaw=_yaw, scale=(GR_LOW[0], 1.0, GR_LOW[1]), name=_n + " return grille")
    GRILLES20["low"] += 1
_log20("vents: wall grilles on %(modules)d hall-wall modules: %(high)d new supply grilles 3 m up (%(had)d modules had one, "
       "%(blocked_high)d busy), %(low)d return grilles low on the wall (%(blocked_low)d busy)" % GRILLES20)

# =============================================================================================== G3. the ceiling diffusers
# Ceiling diffusers in the rooms and halls: a square four-way diffuser in the rooms (every Grand Hotel room, the suites,
# penthouses, residences, offices, cabins, the Medbay, the maintenance level), a long slot diffuser in the halls, in a
# grid square to the ceiling's tiles. Each spot is checked: the ceiling found right over it (a ray), no wall reaching
# up within 0.35 m of the diffuser, nothing hanging there (a lamp, a light, a sign, a beam), the room below at least
# 2 m deep. A spot that is not free is moved up to 1.5 m (half-metre steps, nearest first); two diffusers stand at
# least DIFF_GAP apart (the tiles are laid in strips and overlap).
DIFF_SQ = B + "architecture\\common\\int\\int_common_a\\int_common_a_ceiling_tiles_a_vent_l100_w100_a.mesh"      # x,y -1..0; hangs under its pivot
DIFF_LIN = B + "architecture\\common\\int\\int_common_techpanel_a\\int_common_techpanel_a_ceiling_vent_l200_w100_a.mesh"  # x -2..0, y -1..0; over its pivot
AR_FLOOR_PATH = A["AR_FLOOR"]["path"]
CEIL_PATHS = (A["VILLA_CEIL"]["path"], AR_FLOOR_PATH, ORB_LIGHT["path"])
CEIL_ROOMS = ("hotel ceiling", "office ceiling", "staff ceiling", "crew quarters ceiling", "spa ceiling",
              "changing room ceiling", "lobby ceiling", "staff lobby ceiling", "medbay ceiling", "server room ceiling")
CEIL_PROMENADES = ("staff promenade ceiling", "promenade ceiling")
CEIL_BIG_ROOMS = ("PH", "SR")                     # the penthouses' and residences' ceilings: "PH07 ceiling", "SR3 upper ceiling"
CEIL_HALLS = ("casino ceiling", "club ceiling", "arms market ceiling", "sky lounge ceiling", "food hall ceiling",
              "core hall ceiling", "arrivals ceiling", "north hall ceiling", "galleria ceiling", "cinema ceiling",
              "terrarium ceiling")
DIFF_STEP = {"room": 6.5, "big": 16.0, "hall": 8.0, "promenade": 12.0}   # the grid's step (m), by the ceiling's kind
DIFF_GAP = {"room": 4.5, "big": 13.0, "hall": 6.5, "promenade": 11.0}    # the least distance between two diffusers
CEIL_OWN = ("ceiling collision", "lid collision", "roof collision")
DIFF20 = VENT20.setdefault("diffusers", {"tiles": 0, "placed": 0, "hotel_rooms": 0, "by_ceiling": {}, "skipped": {},
                                         "moved": 0, "blockers": {}})
_DIFF_AT = {}


def _ceil_kind(name):
    if "light" in name or "shaft" in name or not name.endswith("ceiling"):
        return None
    if name in CEIL_HALLS:
        return "hall"
    if name in CEIL_PROMENADES:
        return "promenade"
    if name in CEIL_ROOMS or name.startswith("maintenance "):
        return "room"
    if name[:2] in CEIL_BIG_ROOMS and name[2:3].isdigit():
        return "big"
    return None


def _ceiling_over(x, y, z_from, maxd=25.0):
    """The ceiling right over (x, y) from z_from up: (its underside's z, its box), or None."""
    hit = ray_mix(_MIX, (x, y, z_from), (0.0, 0.0, 1.0), maxd,
                  keep=lambda b: _flat(b) and b.path in CEIL_PATHS and "light" not in b.name)
    return None if hit is None else (z_from + hit[0], hit[1])


def _own_ceiling(surf):
    return lambda b: ((_flat(b) and b.lo[2] >= surf - 0.03) or
                      (b.path == "collision" and any(k in b.name for k in CEIL_OWN) and b.hi[2] >= surf - 0.05))


def _diff_spot_free(x, y, surf, ex, ey, w, d, label):
    axes = ((ex[0], ex[1], 0.0), (ey[0], ey[1], 0.0), (0.0, 0.0, 1.0))
    cen = (x, y, surf - 0.3)
    half = (w / 2.0 + 0.35, d / 2.0 + 0.35, 0.3)
    own = _own_ceiling(surf)
    hits = overlaps(_MIX, cen, axes, half, own) + overlaps(_CIX, cen, axes, half, own)
    if hits:
        bl = DIFF20["blockers"].setdefault(label, {})
        for h in hits[:2]:
            bl[h.name] = bl.get(h.name, 0) + 1
        return "in the way"
    if elements_near(cen, axes, half, pad=0.2):
        return "a light"
    dn = ray_mix(_MIX, (x, y, surf - 0.05), (0.0, 0.0, -1.0), 2.0, keep=lambda b: not own(b))
    dc = ray_mix(_CIX, (x, y, surf - 0.05), (0.0, 0.0, -1.0), 2.0, keep=lambda b: not own(b))
    if dn is not None or dc is not None:
        return "no room below"
    return None


def _diff_near(x, y, z, rad):
    for gx in range(int(_mG.floor((x - rad) / 4.0)), int(_mG.floor((x + rad) / 4.0)) + 1):
        for gy in range(int(_mG.floor((y - rad) / 4.0)), int(_mG.floor((y + rad) / 4.0)) + 1):
            for q in _DIFF_AT.get((gx, gy), ()):
                if abs(q[2] - z) < 1.0 and _mG.hypot(q[0] - x, q[1] - y) < rad:
                    return True
    return False


_SEARCH = sorted(((i * 0.5, j * 0.5) for i in range(-3, 4) for j in range(-3, 4)), key=lambda t: (t[0] ** 2 + t[1] ** 2, t))


def diffuser(x, y, surf, ex, ey, kind, label, app, min_gap):
    """Put one diffuser at (x, y) under the ceiling at surf (or the nearest free spot within 1.5 m), its axes ex, ey."""
    w, d = (2.0, 1.0) if kind == "hall" else (1.0, 1.0)
    why = None
    for du, dv in _SEARCH:
        px, py = x + ex[0] * du + ey[0] * dv, y + ex[1] * du + ey[1] * dv
        if _diff_near(px, py, surf, min_gap):
            return "too close to another"
        why = _diff_spot_free(px, py, surf, ex, ey, w, d, label)
        if why is None:
            break
    if why is not None:
        return why
    if (du, dv) != (0.0, 0.0):
        DIFF20["moved"] += 1
    qx = px + ex[0] * w / 2.0 + ey[0] * d / 2.0                    # the corner pivot: the box spans -w..0, -d..0
    qy = py + ex[1] * w / 2.0 + ey[1] * d / 2.0
    yaw = _mG.degrees(_mG.atan2(ex[1], ex[0]))
    if kind == "hall":
        p.mesh(DIFF_LIN, (qx, qy, surf - 0.082), yaw=yaw, app=app, name=label + " slot diffuser")
    else:
        p.mesh(DIFF_SQ, (qx, qy, surf + 0.003), yaw=yaw, app=app, name=label + " diffuser")
    _DIFF_AT.setdefault((int(_mG.floor(px / 4.0)), int(_mG.floor(py / 4.0))), []).append((px, py, surf))
    DIFF20["placed"] += 1
    DIFF20["by_ceiling"][label] = DIFF20["by_ceiling"].get(label, 0) + 1
    return None


def _diff_skip_count(why):
    DIFF20["skipped"][why] = DIFF20["skipped"].get(why, 0) + 1


# ---- the Grand Hotel: one in every room, on the room's middle line, between its light and the window / the bed's foot
for _wg in HOTEL_WINGS:
    _sg = _wg["dir"]
    for _k in range(_wg["pairs"]):
        _ta = _wg["lobby"] + _sg * _wg["pitch"] * _k
        _tb = _wg["lobby"] + _sg * _wg["pitch"] * (_k + 1)
        _mid20 = (_ta + _tb) / 2.0
        for _rr in (414.6, 433.4):
            _x, _y = P(_mid20, _rr)
            _c = _ceiling_over(_x, _y, FU + 1.0, 6.0)
            if _c is None:
                _diff_skip_count("no ceiling")
                continue
            _t, _o = tang(_mid20), outw(_mid20)
            _w = diffuser(_x, _y, _c[0], _t, _o, "room", "hotel room", "white", 2.0)
            if _w:
                _diff_skip_count(_w)
            else:
                DIFF20["hotel_rooms"] += 1

# ---- every other ceiling: a grid square to its tiles
_tiles20 = []
for _oid, _o in p.added.items():
    _n = _o.get("Name") or ""
    _kind = _ceil_kind(_n)
    if _kind is None or _o["Mesh"]["Path"] not in CEIL_PATHS:
        continue
    _b = _mesh_obb(_oid, _o, *ASSET_BOUNDS16[_o["Mesh"]["Path"]])
    if abs(_b.ax[2][2]) < 0.999:                                   # level tiles only
        continue
    _tiles20.append((_n, _kind, _b))
_tiles20.sort(key=lambda t: (t[0], round(t[2].c[2], 2), round(t[2].c[0], 2), round(t[2].c[1], 2)))
DIFF20["tiles"] = len(_tiles20)
for _n, _kind, _b in _tiles20:
    _step = DIFF_STEP[_kind]
    _surf = _b.lo[2]
    _ex, _ey = _b.ax[0], _b.ax[1]
    _lx, _ly = 2.0 * _b.h[0], 2.0 * _b.h[1]
    _nx_, _ny_ = max(1, int(round(_lx / _step))), max(1, int(round(_ly / _step)))
    _app = "black" if _b.path == AR_FLOOR_PATH else "white"
    _label = _n[:-len(" ceiling")].replace(" upper", "")
    for _i in range(_nx_):
        for _j in range(_ny_):
            _u = -_b.h[0] + (_i + 0.5) * _lx / _nx_
            _v = -_b.h[1] + (_j + 0.5) * _ly / _ny_
            _px = _b.c[0] + _ex[0] * _u + _ey[0] * _v
            _py = _b.c[1] + _ex[1] * _u + _ey[1] * _v
            _c = _ceiling_over(_px, _py, _surf - 1.0, 1.5)
            if _c is None or _c[1].oid != _b.oid and abs(_c[0] - _surf) > 0.05:
                _diff_skip_count("under another ceiling")
                continue
            _w = diffuser(_px, _py, _surf, (_ex[0], _ex[1]), (_ey[0], _ey[1]), _kind, _label, _app, DIFF_GAP[_kind])
            if _w:
                _diff_skip_count(_w)
_byk = {}
for _k2, _v2 in DIFF20["by_ceiling"].items():
    _grp = ("penthouses" if _k2.startswith("PH") else "staff residences" if _k2.startswith("SR") else _k2)
    _byk[_grp] = _byk.get(_grp, 0) + _v2
_log20("vents: %d ceiling diffusers (%d in the Grand Hotel's rooms; on %d ceiling tiles: %s); %d moved up to 1.5 m to a free "
       "spot; spots left out: %s" % (
           DIFF20["placed"], DIFF20["hotel_rooms"], DIFF20["tiles"], ", ".join("%s %d" % kv for kv in sorted(_byk.items()) if kv[1]),
           DIFF20["moved"], ", ".join("%s %d" % kv for kv in sorted(DIFF20["skipped"].items()))))
