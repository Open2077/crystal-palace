#!/usr/bin/env python3
"""r41: the palace-wide placement sweep -- put back what stands in, hangs off or pokes through a wall, in every world
project at once.

    python3 fix_placement.py <out-dir> <project.ncwe> [<project.ncwe> ...] [--layout crystal_palace.layout.json]
                             [--report placement-report.json] [--check]

Reads all the projects given (a wall can be in another project than the thing that crosses it) and writes each project
it changed to <out-dir>/<same file name>, compact as the generator writes it. --check changes nothing and exits 1 when
anything would still move (the tests and build5.py run it). --layout: the layout file whose record of the staircases
(r372.stairs) follows the stairs moved, and that gets the sweep's counts (r41.placement); it is rewritten in place.
Needs no game files: the meshes' boxes come from models/asset_bounds.json and data/r41_bounds.json (measured in NCWE
Studio), the stair model's points from data/r41_points.json.

The owner (2026-12-14): "go over the crystal palace fully in ncwe and fix misplaced things stuff like propers or art in
the wall where it shouldnt be parts of the frame not aligning right around the palace".

What was measured in NCWE Studio (rays, r41): the palace's wall module (int_mlt_jp_arasaka_a_wall_a_l600 and its
2 m sister) is ONE THIN SHEET at its local y = 0.2, seen from both sides -- not the 0.2 m slab its box (y 0..0.202)
suggests. The builders did not agree on that: some put things against the sheet, some against the box's other face,
some against the box's middle. So things hung 7 to 33 cm off their wall, and floors, landings and a stair's stringer ran
17 to 47 cm through a wall into the room behind it. The rules, each one measured against the sheets:

  palms      a palm's crown (the box's upper two thirds; 0.85 of its half-width counts) must clear every wall sheet and
             glass wall beside it and the ceiling or floor slab over its trunk: a palm that does not is scaled down,
             about its foot, until it does (never under 0.20: a potted palm). Its trunk's collision shrinks with it.
  hung       paintings (frame, canvas, picture light) and wall air conditioners hang the kind's own distance off the
             sheet behind them (1.2 cm, 3 cm): one further off, up to 45 cm, is pushed back onto its wall, turned to
             the wall's own direction when it is up to 12 degrees off it (a flat frame on a curving wall touches at
             its nearer corners). The wall module has rims along its top and bottom edges on one side, 0.2 m deep: a
             frame a rim row would cut is moved up or down clear of it (up to 25 cm), or hangs in front of the rims.
  sunk       kiosks, lockers and folding screens whose back is behind the sheet they stand against come out to the
             kind's own distance (12 cm, 1 cm, 2 cm) with their collisions and lights.
  models     a model made again for this sweep takes its old import's place (REIMPORTED; models/ids.json names the new
             one): the mansions' stair, whose steps and soffit were carried "into the wall's middle" and stood 0.18 to
             0.73 m out of the wall in the mansion next door -- m_stairs.py now stops them 5 mm short of the sheet.
  stairs     a guard: a mansion's stair whose own points still run through a party wall is moved out of it, with its
             treads, landing, glass, collisions and accent lines (the model's points decide, not its box).
  slabs      a floor or ceiling tile that runs through a sheet it meets edge-on (within 10 degrees) is cut back to the
             sheet: its scale along that side, its origin when that side is the origin's. A tile lying across a sheet
             it is not parallel to keeps its skew wedge (cutting it would open a gap).
Everything is idempotent: a second run moves nothing.
"""
import collections
import itertools
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = {"int_mlt_jp_arasaka_a_wall_a_l600.mesh": (6.0, 4.0), "int_mlt_jp_arasaka_a_wall_a_h200_l600.mesh": (6.0, 2.0)}
SHEET_Y = 0.2                       # the sheet's place in the module's box (measured: rays from both sides land there)
GLASS = "int_mlt_jp_arasaka_a_glass_wall_a_h600_l600.mesh"
PALMS = {"canary_palm_low.mesh", "fan_palm_low_a.mesh"}
CROWN_PART = 0.85                   # how much of the crown's box half-width is leaves that show
CROWN_FROM = 0.35                   # the crown starts this far up the palm
PALM_MIN = 0.20
PALM_CLEAR, CEIL_CLEAR = 0.05, 0.25
HUNG = {"rich_painting_frame_a.mesh": ("+y", 0.012), "rich_painting_frame_d.mesh": ("+y", 0.012),
        "rich_airconditioner_a.mesh": ("+x", 0.03)}
HUNG_REACH = 0.45                   # further off than this it is not on that wall at all
HUNG_SLACK = 0.03
SUNK = {"kiosk_medium_d.mesh": ("-y", 0.12, 0.20), "onsen_locker_a.mesh": ("+y", 0.01, 0.015),
        "rich_asian_screen_01_a.mesh": ("+x", 0.02, 0.015)}     # back axis, where it belongs, how far in before it moves
STAIR = "cp_stair_ph"               # the penthouse stair's model key (models/ids.json names its mesh)
REIMPORTED = {"cp_stair_ph_95c009.mesh": "cp_stair_ph"}     # an old import's mesh -> the model key whose import replaces it
STAIR_CLEAR = 0.005
SLAB_MIN_CUT = 0.045                # a 3 cm lip is a step's nosing, not a slab through a wall
SLAB_MAX_CUT = 0.5                  # more than this through a wall is how two structures meet: left for a person
SLAB_PARALLEL = math.cos(math.radians(10.0))
SG = np.array(list(itertools.product((-1.0, 1.0), repeat=3)))
LOG = []


def log(msg):
    LOG.append(msg)
    print("fix_placement: " + msg, flush=True)


def compact(d):
    return json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def mesh_name(path):
    return path.split("\\")[-1].lower()


def quat_R(r):
    x, y, z, w = r["X"], r["Y"], r["Z"], r["W"]
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def vec(p):
    return np.array([p["X"], p["Y"], p["Z"]], dtype=float)


def put(p, v, digits=4):
    p["X"], p["Y"], p["Z"] = (round(float(v[0]), digits), round(float(v[1]), digits), round(float(v[2]), digits))


class Obj:
    """One placed mesh: where it is, its box in the world (when its mesh's bounds are known)."""
    __slots__ = ("proj", "id", "rec", "name", "mesh", "pos", "R", "scale", "b", "c", "h", "lo", "hi")

    def __init__(self, proj, rec, bounds):
        self.proj, self.rec, self.id, self.name = proj, rec, rec["Id"], rec.get("Name") or ""
        self.mesh = mesh_name(rec["Mesh"]["Path"])
        self.b = bounds.get(self.mesh)
        self.refresh()

    def refresh(self):
        t = self.rec["Transform"]
        self.pos, self.R, self.scale = vec(t["Position"]), quat_R(t["Rotation"]), vec(t["Scale"])
        if self.b is None:
            self.c = self.h = self.lo = self.hi = None
            return
        mn, mx = np.array(self.b[0]) * self.scale, np.array(self.b[1]) * self.scale
        mn, mx = np.minimum(mn, mx), np.maximum(mn, mx)
        self.h = (mx - mn) / 2.0
        self.c = self.pos + self.R @ ((mn + mx) / 2.0)
        ext = np.abs(self.R) @ self.h
        self.lo, self.hi = self.c - ext, self.c + ext

    def corners(self):
        return self.c + (SG * self.h) @ self.R.T


class Grid:
    def __init__(self, objs, cell=8.0):
        self.cell, self.g = cell, collections.defaultdict(list)
        for o in objs:
            for k in self.cells(o.lo, o.hi):
                self.g[k].append(o)

    def cells(self, lo, hi):
        c = self.cell
        rng = [range(int(math.floor(lo[i] / c)), int(math.floor(hi[i] / c)) + 1) for i in range(3)]
        if len(rng[0]) * len(rng[1]) * len(rng[2]) > 6000:
            return []
        return itertools.product(*rng)

    def near(self, lo, hi):
        seen, out = set(), []
        for k in self.cells(lo, hi):
            for o in self.g.get(k, ()):
                if id(o) not in seen:
                    seen.add(id(o))
                    out.append(o)
        return out


def axis_of(o, spec):
    """A unit vector in the world for '+x', '-y'... of the object's own frame."""
    return (1.0 if spec[0] == "+" else -1.0) * o.R[:, "xyz".index(spec[1])]


def sheet_rect(w):
    length, height = SHEET[w.mesh]
    x0, x1 = sorted((-length * w.scale[0], 0.0))
    return x0, x1, 0.0, height * w.scale[2], SHEET_Y * w.scale[1]


def sheet_behind(o, back, sheets, reach=1.2, edge=0.05):
    """The wall sheet the object's back looks at (its middle inside the sheet's rectangle): (gap, sheet). gap > 0: the
    back is clear of the sheet by that much; < 0: it is that far through it."""
    best = None
    back_pt = o.c + back * float(np.abs(o.R.T @ back) @ o.h)
    for w in sheets.near(o.lo - reach, o.hi + reach):
        n = w.R[:, 1]
        if abs(n @ back) < 0.94:
            continue
        x0, x1, z0, z1, face = sheet_rect(w)
        l = (o.c - w.pos) @ w.R
        if not (x0 - edge <= l[0] <= x1 + edge and z0 - edge <= l[2] <= z1 + edge):
            continue
        side = 1.0 if l[1] < face else -1.0
        if (n @ back) * side < 0:
            continue
        gap = (face - (back_pt - w.pos) @ n) * side
        if gap > reach:
            continue
        if best is None or abs(gap) < abs(best[0]):
            best = (float(gap), w)
    return best


class World:
    def __init__(self, paths, bounds):
        self.docs, self.objs, self.by_proj = {}, [], collections.defaultdict(list)
        for p in paths:
            name = os.path.basename(p)
            d = json.loads(open(p, "rb").read().decode("utf-8-sig"))
            self.docs[name] = d
            for rec in d["Changes"]["Added"].values():
                o = Obj(name, rec, bounds)
                self.objs.append(o)
                self.by_proj[name].append(o)
        self.changed = set()
        self.index()

    def index(self):
        boxed = [o for o in self.objs if o.c is not None]
        self.sheets = Grid([o for o in boxed if o.mesh in SHEET])
        self.walls = Grid([o for o in boxed if o.mesh in SHEET or o.mesh == GLASS])
        self.slabs = Grid([o for o in boxed if ("floor" in o.mesh or "ceiling" in o.mesh) and "lamp" not in o.mesh
                           and o.h[2] < 0.5 and abs(o.R[2, 2]) > 0.99])

    def touch(self, o):
        self.changed.add(o.proj)
        o.refresh()

    def collisions(self, proj):
        return self.docs[proj]["Changes"]["Collisions"].values()

    def elements(self, proj):
        return self.docs[proj]["Changes"]["Elements"].values()

    def riders(self, o, shift, names, done, pad=0.15):
        """The accent lines of the kinds named that lie on the object (any project: the lights project draws them)
        move with it, each once (done: the ones a neighbouring piece of the same group already took along)."""
        if o.c is None:
            return 0
        if getattr(self, "_acc", None) is None:
            self._acc = [m for m in self.objs if m.name.startswith("accent ")]
            self._accp = np.array([m.pos for m in self._acc]) if self._acc else np.zeros((0, 3))
        if not len(self._acc):
            return 0
        l = np.abs((self._accp - o.c) @ o.R) - (o.h + pad)
        n = 0
        for k in np.nonzero((l <= 0).all(axis=1))[0]:
            m = self._acc[k]
            if m.name not in names or m.id in done:
                continue
            done.add(m.id)
            put(m.rec["Transform"]["Position"], m.pos + shift)
            self.touch(m)
            n += 1
        return n

    def move_with(self, o, shift, coll_reach=0.35, light_re=None, light_reach=1.5):
        """Collisions named for the object standing on it, and lights named light_re near it, move with it."""
        n = 0
        base = o.name.lower()
        for c in self.collisions(o.proj):
            cn = (c.get("Name") or "").lower()
            if not cn.startswith(base) or "collision" not in cn:
                continue
            p = vec(c["Transform"]["Position"])
            if abs(p[0] - o.pos[0]) <= coll_reach and abs(p[1] - o.pos[1]) <= coll_reach and abs(p[2] - o.pos[2]) < 4.5:
                put(c["Transform"]["Position"], p + shift)
                n += 1
        if light_re is not None:
            for e in self.elements(o.proj):
                if not light_re.search(e.get("Name") or ""):
                    continue
                p = vec(e["Transform"]["Position"])
                if abs(p[0] - o.pos[0]) <= light_reach and abs(p[1] - o.pos[1]) <= light_reach and abs(p[2] - o.pos[2]) < 4.5:
                    put(e["Transform"]["Position"], p + shift)
                    n += 1
        return n


# ---------------------------------------------------------------------------------------------------------- models
def fnv1a64(text):
    h = 0xcbf29ce484222325
    for b_ in text.encode("utf-8"):
        h = ((h ^ b_) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return h


def swap_models(W, apply, report, ids, bounds):
    n = 0
    for o in W.objs:
        key = REIMPORTED.get(o.mesh)
        lib = (ids or {}).get(key) if key else None
        if not lib or lib + ".mesh" == o.mesh:
            continue
        n += 1
        report["models"].append({"id": o.id, "project": o.proj, "name": o.name, "from": o.mesh, "to": lib + ".mesh"})
        if not apply:
            continue
        path = "ncwe\\custom\\%s\\%s.mesh" % (lib, lib)
        o.rec["Mesh"]["Path"], o.rec["Mesh"]["Hash"] = path, fnv1a64(path)
        o.mesh = lib + ".mesh"
        o.b = bounds.get(o.mesh)
        W.touch(o)
    return n


# ----------------------------------------------------------------------------------------------------------- palms
def fit_palms(W, apply, report):
    n = 0
    for o in W.objs:
        if o.mesh not in PALMS or o.c is None:
            continue
        b, s = o.b, float(max(o.scale))
        r0 = 0.5 * max(b[1][0] - b[0][0], b[1][1] - b[0][1])
        h0 = b[1][2]
        rad, height = CROWN_PART * r0 * s, h0 * s
        top, crown_lo = o.pos[2] + height, o.pos[2] + CROWN_FROM * height
        # the nearest wall or glass beside the crown
        dist, wall = 9e9, None
        lo = np.array([o.pos[0] - r0 * s, o.pos[1] - r0 * s, crown_lo])
        hi = np.array([o.pos[0] + r0 * s, o.pos[1] + r0 * s, top])
        for w in W.walls.near(lo, hi):
            if w.hi[2] < crown_lo or w.lo[2] > top:
                continue
            if w.mesh in SHEET:
                x0, x1, _, _, face = sheet_rect(w)
                l = (o.pos - w.pos) @ w.R
                d = math.hypot(max(x0 - l[0], 0.0, l[0] - x1), l[1] - face)
            else:                                           # glass: its box
                l = np.abs((o.pos - w.c) @ w.R) - w.h
                d = math.hypot(max(l[0], 0.0), max(l[1], 0.0))
            if d < dist:
                dist, wall = d, w
        # the lowest slab over the trunk
        ceil, slab = None, None
        for c in W.slabs.near(np.array([o.pos[0] - 0.2, o.pos[1] - 0.2, o.pos[2] + 1.0]),
                              np.array([o.pos[0] + 0.2, o.pos[1] + 0.2, top + 0.5])):
            l = np.abs((np.array([o.pos[0], o.pos[1], c.c[2]]) - c.c) @ c.R) - c.h
            if l[0] <= 0 and l[1] <= 0 and c.lo[2] > o.pos[2] + 1.0 and (ceil is None or c.lo[2] < ceil):
                ceil, slab = float(c.lo[2]), c
        want = s
        why = []
        if dist - PALM_CLEAR < rad:
            want = min(want, (dist - PALM_CLEAR) / (CROWN_PART * r0))
            why.append("%.2f m from %s" % (dist, wall.name))
        if ceil is not None and top > ceil - CEIL_CLEAR:
            want = min(want, (ceil - CEIL_CLEAR - o.pos[2]) / h0)
            why.append("%.2f m under %s" % (ceil - o.pos[2], slab.name))
        want = max(PALM_MIN, want)
        if want >= s - 0.01:
            continue
        n += 1
        report["palms"].append({"id": o.id, "project": o.proj, "name": o.name, "mesh": o.mesh, "at": o.pos.round(3).tolist(),
                                "scale": [round(s, 3), round(want, 3)], "why": why})
        if not apply:
            continue
        sc = o.rec["Transform"]["Scale"]
        sc["X"] = sc["Y"] = sc["Z"] = round(want, 4)
        # the trunk's collision: shorter with the palm (never under 0.7 m tall), about the palm's foot
        for c in W.collisions(o.proj):
            cn = (c.get("Name") or "").lower()
            if "palm collision" not in cn:
                continue
            p = vec(c["Transform"]["Position"])
            if abs(p[0] - o.pos[0]) > 0.06 or abs(p[1] - o.pos[1]) > 0.06 or not (0.0 <= p[2] - o.pos[2] < 3.0):
                continue
            k = max(want / s, 0.35)
            for sh in c.get("Shapes") or []:
                for key in ("Size", "HalfExtents"):
                    if sh.get(key):
                        sh[key]["Z"] = round(float(sh[key]["Z"]) * k, 4)
            put(c["Transform"]["Position"], [p[0], p[1], o.pos[2] + (p[2] - o.pos[2]) * k])
        W.touch(o)
    return n


# ------------------------------------------------------------------------------------------- hung on a wall / sunk
PICTURE_LIGHT = re.compile(r"picture light$")
HUNG_TURN = (0.5, 12.0)             # degrees a hung thing may be off its wall's own direction and still be turned to it


def back_points(o, back):
    """The middle and the four corners of the object's back face (the face its back axis points out of)."""
    k = int(np.argmax(np.abs(o.R.T @ back)))
    sgn = 1.0 if (o.R[:, k] @ back) > 0 else -1.0
    i, j = [a for a in range(3) if a != k]
    pts = [o.c + o.R[:, k] * sgn * o.h[k]]
    for si, sj in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        pts.append(pts[0] + o.R[:, i] * si * o.h[i] + o.R[:, j] * sj * o.h[j])
    return pts


def clearance(o, back, sheets, reach=1.6, edge=0.02):
    """How far the object's back face is from the wall sheets behind it, along its back axis: the least over the
    face's middle and corners (a wall that bends or curves is met at a corner first). None: no sheet behind it."""
    best = None
    for w in sheets.near(o.lo - reach, o.hi + reach):
        n = w.R[:, 1]
        den = float(back @ n)
        if abs(den) < 0.5:
            continue
        x0, x1, z0, z1, face = sheet_rect(w)
        p0 = w.pos + n * face
        for p in back_points(o, back):
            t = float((p0 - p) @ n) / den
            if abs(t) > reach:
                continue
            l = (p + back * t - w.pos) @ w.R
            if x0 - edge <= l[0] <= x1 + edge and z0 - edge <= l[2] <= z1 + edge:
                if best is None or t < best[0]:
                    best = (t, w)
    return best


def turn_about(rec, centre, deg):
    """Turn a placed mesh by deg about the vertical through centre."""
    t = rec["Transform"]
    r = t["Rotation"]
    h = math.radians(deg) / 2.0
    cz, sz = math.cos(h), math.sin(h)
    x, y, z, w = r["X"], r["Y"], r["Z"], r["W"]
    r["X"], r["Y"] = round(cz * x - sz * y, 7), round(cz * y + sz * x, 7)
    r["Z"], r["W"] = round(cz * z + sz * w, 7), round(cz * w - sz * z, 7)
    r["IsIdentity"] = False
    p = vec(t["Position"]) - centre
    c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    put(t["Position"], centre + np.array([c * p[0] - s_ * p[1], s_ * p[0] + c * p[1], p[2]]))


RIM_DEPTH = 0.2                     # the wall module's rims (its top and bottom edges, on its -y side) stand this far out
RIM_CLEAR = 0.06                    # a hung thing keeps this far above or below a row of rims
RIM_SHIFT = 0.25                    # it may be moved up or down this far to get clear of one


def rim_rows(o, back, sheets):
    """Heights of the wall's rim rows (the joints of its stacked modules) that cross the object's height, where the
    object hangs on the modules' rim side."""
    rows = set()
    z0, z1 = o.lo[2], o.hi[2]
    for w in sheets.near(o.lo - 0.5, o.hi + 0.5):
        n = w.R[:, 1]
        if back @ n < 0.9:                                   # its back must look along the module's +y: the rim side
            continue
        x0, x1, _, zt, face = sheet_rect(w)
        cs = (o.corners() - w.pos) @ w.R
        if min(cs[:, 0].max(), x1) - max(cs[:, 0].min(), x0) < 0.05:
            continue
        if not (-0.6 < cs[:, 1].max() - face < 0.02):
            continue
        for zj in (w.pos[2], w.pos[2] + zt):
            if z0 + 0.01 < zj < z1 - 0.01:
                rows.add(round(float(zj), 3))
    return sorted(rows)


def hung_plan(o, rule, W):
    """Where a hung thing belongs: (turn, lift, gap it should have, gap it has, its wall) or None."""
    back = axis_of(o, rule[0])
    first = sheet_behind(o, back, W.sheets, reach=HUNG_REACH + 0.05)
    if first is None or first[0] > HUNG_REACH or first[0] < -0.02:
        return None
    wall = first[1]
    nrm = wall.R[:, 1] * (1.0 if wall.R[:, 1] @ back > 0 else -1.0)
    off = math.degrees(math.atan2(back[0] * nrm[1] - back[1] * nrm[0], back[0] * nrm[0] + back[1] * nrm[1]))
    turn = off if HUNG_TURN[0] < abs(off) <= HUNG_TURN[1] else 0.0
    rows = rim_rows(o, nrm if turn else back, W.sheets)
    lift, want = 0.0, rule[1]
    if rows:
        z0, z1 = o.lo[2], o.hi[2]
        ways = sorted((abs(d), d) for zj in rows for d in (zj - RIM_CLEAR - z1, zj + RIM_CLEAR - z0))
        ok = [d for a, d in ways if a <= RIM_SHIFT and not any(z0 + d + 0.01 < zj < z1 + d - 0.01 for zj in rows)]
        if ok:
            lift = ok[0]
        else:
            want = RIM_DEPTH + 0.01                          # in front of the rims
    return turn, lift, want, first[0], wall


def snap_hung(W, apply, report):
    n = 0
    canv = collections.defaultdict(list)
    for o in W.objs:
        if o.mesh.startswith("rich_painting_a"):
            canv[(o.proj, tuple(np.round(o.pos, 2)))].append(o)
    for o in W.objs:
        rule = HUNG.get(o.mesh)
        if rule is None or o.c is None:
            continue
        plan = hung_plan(o, rule, W)
        if plan is None:
            continue
        turn, lift, want, have, wall = plan
        back = axis_of(o, rule[0])
        hit = clearance(o, back, W.sheets, reach=HUNG_REACH + 0.3)
        gap = hit[0] if hit is not None else have
        far = have > want + HUNG_SLACK                       # further off its wall than its kind hangs
        near = want > rule[1] and gap < want - 0.02          # among the rims it has to stand in front of
        if not (far or near or abs(lift) > 0.005 or (turn and have > rule[1] + HUNG_SLACK)):
            continue
        n += 1
        report["hung"].append({"id": o.id, "project": o.proj, "name": o.name, "mesh": o.mesh, "wall": wall.name,
                               "gap": [round(have, 3), round(want, 3)], "turned": round(turn, 2), "lifted": round(lift, 3),
                               "at": o.pos.round(3).tolist()})
        if not apply:
            continue
        mates = canv.get((o.proj, tuple(np.round(o.pos, 2))), [])
        centre = o.c.copy()
        old = o.pos.copy()
        if turn:
            for m in [o] + mates:
                turn_about(m.rec, centre, turn)
                W.touch(m)
            back = axis_of(o, rule[0])
            hit = clearance(o, back, W.sheets, reach=HUNG_REACH + 0.3)
            gap = hit[0] if hit is not None else want
        shift = back * (gap - want) + np.array([0.0, 0.0, lift])
        o.pos = old                                           # the collisions and lights are found where it was
        W.move_with(o, shift, light_re=PICTURE_LIGHT if "painting" in o.mesh else None)
        o.refresh()
        for m in [o] + mates:
            put(m.rec["Transform"]["Position"], m.pos + shift)
            W.touch(m)
    return n


SUNK_LIGHT = {"kiosk_medium_d.mesh": re.compile(r"(stand|kiosk) light$")}


def pull_sunk(W, apply, report):
    n = 0
    for o in W.objs:
        rule = SUNK.get(o.mesh)
        if rule is None or o.c is None:
            continue
        back = axis_of(o, rule[0])
        if sheet_behind(o, back, W.sheets, reach=1.6) is None:
            continue
        hit = clearance(o, back, W.sheets, reach=1.6)
        if hit is None:
            continue
        gap, wall = hit
        if gap >= -rule[2]:
            continue
        shift = -back * (rule[1] - gap)
        n += 1
        report["sunk"].append({"id": o.id, "project": o.proj, "name": o.name, "mesh": o.mesh, "wall": wall.name,
                               "gap": [round(gap, 3), rule[1]], "at": o.pos.round(3).tolist()})
        if not apply:
            continue
        W.move_with(o, shift, light_re=SUNK_LIGHT.get(o.mesh), light_reach=3.0)
        put(o.rec["Transform"]["Position"], o.pos + shift)
        W.touch(o)
    return n


# ---------------------------------------------------------------------------------------------------------- stairs
def stair_cut(o, pts, sheets):
    """How far the stair's own points run through a wall sheet (inside the sheet's rectangle): (depth, the way out)."""
    P = o.pos + (pts * o.scale) @ o.R.T
    best = (0.0, None, None)
    for w in sheets.near(o.lo, o.hi):
        x0, x1, z0, z1, face = sheet_rect(w)
        l = (P - w.pos) @ w.R
        inside = (l[:, 0] >= x0) & (l[:, 0] <= x1) & (l[:, 2] >= z0) & (l[:, 2] <= z1)
        if not inside.any():
            continue
        y = l[inside, 1] - face
        behind, front = float(max(y.max(), 0.0)), float(max(-y.min(), 0.0))
        cut = min(behind, front)
        if cut > best[0]:
            # the stair's body is on the side that holds more of it: move towards it
            best = (cut, (-1.0 if behind < front else 1.0) * w.R[:, 1], w)
    return best


def move_stairs(W, apply, report, points, stair_mesh):
    n = 0
    if stair_mesh is None or STAIR not in points:
        return 0
    pts = np.array(points[STAIR], dtype=float)
    for o in W.objs:
        if o.mesh != stair_mesh or o.c is None:
            continue
        cut, way, wall = stair_cut(o, pts, W.sheets)
        if cut <= 0.02:
            continue
        shift = way * (cut + STAIR_CLEAR)
        unit = o.name.split(" ")[0]                           # "PH10"
        group = [m for m in W.by_proj[o.proj] if m.name.startswith(unit + " stair") and np.linalg.norm(m.pos[:2] - o.pos[:2]) < 14.0]
        n += 1
        report["stairs"].append({"id": o.id, "project": o.proj, "name": o.name, "wall": wall.name, "through": round(cut, 3),
                                 "moved": len(group), "shift": shift.round(4).tolist()})
        if not apply:
            continue
        for c in W.collisions(o.proj):
            cn = c.get("Name") or ""
            if cn.startswith(unit + " stair"):
                p = vec(c["Transform"]["Position"])
                if np.linalg.norm(p[:2] - o.pos[:2]) < 14.0:
                    put(c["Transform"]["Position"], p + shift)
        for e in W.elements(o.proj):
            en = e.get("Name") or ""
            if en.startswith(unit + " stair"):
                p = vec(e["Transform"]["Position"])
                if np.linalg.norm(p[:2] - o.pos[:2]) < 14.0:
                    put(e["Transform"]["Position"], p + shift)
        done = set()
        for m in group:
            W.riders(m, shift, ("accent step line", "accent rail line"), done)
        for m in group:
            put(m.rec["Transform"]["Position"], m.pos + shift)
            W.touch(m)
        W._accp = None if not getattr(W, "_acc", None) else np.array([m.pos for m in W._acc])
    return n


# ----------------------------------------------------------------------------------------------------------- slabs
def is_slab(o):
    return (o.c is not None and ("floor" in o.mesh or "ceiling" in o.mesh) and "lamp" not in o.mesh and o.h[2] < 0.5
            and abs(o.R[2, 2]) > 0.99 and o.scale[0] > 0 and o.scale[1] > 0)


def cut_slabs(W, apply, report):
    n = 0
    for o in W.objs:
        if not is_slab(o):
            continue
        for _ in range(3):
            best = None
            cs = o.corners()
            for w in W.sheets.near(o.lo, o.hi):
                x0, x1, z0, z1, face = sheet_rect(w)
                nrm = w.R[:, 1]
                l = (cs - w.pos) @ w.R
                ox = min(l[:, 0].max(), x1) - max(l[:, 0].min(), x0)
                oz = min(l[:, 2].max(), z1) - max(l[:, 2].min(), z0)
                if ox < 0.12 or oz < SLAB_MIN_CUT:
                    continue
                y = l[:, 1] - face
                if y.max() <= SLAB_MIN_CUT or -y.min() <= SLAB_MIN_CUT:
                    continue
                if oz < 0.5 * min(2.0 * o.h[2], 0.1):                 # the wall stands on the slab or hangs under it
                    continue
                far = 1.0 if y.max() < -y.min() else -1.0          # the side with less of the slab is cut off
                a = 0 if abs(o.R[:, 0] @ nrm) > abs(o.R[:, 1] @ nrm) else 1
                if abs(o.R[:, a] @ nrm) < SLAB_PARALLEL:
                    continue
                d = y * far                                          # > 0: through the sheet
                # the slab's end on the far side: which end of its axis a
                la = (cs - o.pos) @ o.R[:, a]
                end_hi = la[d.argmax()] > (la.max() + la.min()) / 2.0
                edge = d[np.isclose(la, la.max() if end_hi else la.min(), atol=1e-6)]
                depth = float(edge.min()) if edge.max() - edge.min() > 0.03 else float(edge.max())
                if depth <= SLAB_MIN_CUT or depth > SLAB_MAX_CUT:
                    continue
                if best is None or depth > best[0]:
                    best = (depth, a, end_hi, w, float(abs(o.R[:, a] @ nrm)))
            if best is None:
                break
            depth, a, end_hi, wall, cosang = best
            take = (depth + 0.002) / cosang
            mn, mx = o.b[0][a], o.b[1][a]
            ext = (mx - mn) * o.scale[a]
            if take >= 0.7 * ext:
                break
            n += 1
            report["slabs"].append({"id": o.id, "project": o.proj, "name": o.name, "wall": wall.name, "through": round(depth, 3),
                                    "at": o.pos.round(3).tolist()})
            if not apply:
                break
            s_new = o.scale[a] * (ext - take) / ext
            keep = mn if end_hi else mx                              # the end that stays where it is
            pos = o.pos + o.R[:, a] * keep * (o.scale[a] - s_new)
            o.rec["Transform"]["Scale"]["XYZ"[a]] = round(float(s_new), 5)
            put(o.rec["Transform"]["Position"], pos)
            W.touch(o)
    return n


RULES = (("models", None), ("palms", fit_palms), ("hung", snap_hung), ("sunk", pull_sunk), ("stairs", None), ("slabs", cut_slabs))


def run(paths, bounds, points, stair_mesh, apply, ids=None):
    W = World(paths, bounds)
    report = collections.OrderedDict((k, []) for k, _ in RULES)
    counts = collections.OrderedDict()
    for key, fn in RULES:
        if key == "models":
            counts[key] = swap_models(W, apply, report, ids, bounds)
        elif key == "stairs":
            counts[key] = move_stairs(W, apply, report, points, stair_mesh)
        else:
            counts[key] = fn(W, apply, report)
        if apply and counts[key]:
            W.index()
        log("%-7s %5d %s" % (key, counts[key], "moved" if apply else "to move"))
    return W, report, counts


def patch_layout(path, W, counts, stair_mesh):
    """The layout's record of the staircases follows the frames (design coordinates), and r41.placement says what the
    sweep did. Counts of 0 (a second run) leave the first run's counts standing."""
    L = json.load(open(path))
    sx, sy, sz = L["shift"]
    frames = {o.name: o for o in W.objs if o.mesh == stair_mesh}
    moved = 0
    for r in ((L.get("r372") or {}).get("stairs") or {}).get("straight") or []:
        o = frames.get("%s stair frame (r37.2)" % r.get("id"))
        if o is None:
            continue
        x, y = round(float(o.pos[0] - sx), 4), round(float(o.pos[1] - sy), 4)
        if abs(x - r["x"]) > 2e-3 or abs(y - r["y"]) > 2e-3:
            r["r41_from"] = [r["x"], r["y"]]
            r["x"], r["y"] = x, y
            moved += 1
    rec = L.setdefault("r41", {}).setdefault("placement", {})
    if any(counts.values()) or "counts" not in rec:
        rec["counts"] = dict(counts)
    rec["sheet_y"] = SHEET_Y
    rec["rules"] = {"palm_min_scale": PALM_MIN, "crown_part": CROWN_PART, "hung": {k: v[1] for k, v in HUNG.items()},
                    "sunk": {k: v[1] for k, v in SUNK.items()}, "rim_depth": RIM_DEPTH, "rim_clear": RIM_CLEAR,
                    "slab_cut": [SLAB_MIN_CUT, SLAB_MAX_CUT]}
    with open(path, "w") as f:
        json.dump(L, f, indent=1)
    log("layout %s: %d stair record(s) follow their frames; r41.placement %s" % (path, moved, rec["counts"]))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    opt = {"--bounds": os.path.join(HERE, "models", "asset_bounds.json"), "--more-bounds": os.path.join(HERE, "data", "r41_bounds.json"),
           "--points": os.path.join(HERE, "data", "r41_points.json"), "--report": None, "--layout": None}
    for k in list(opt):
        if k in argv:
            i = argv.index(k)
            opt[k] = argv[i + 1]
            del argv[i:i + 2]
    check = "--check" in argv
    argv = [a for a in argv if a not in ("--check", "--verbose")]
    if len(argv) < 2:
        sys.exit(__doc__)
    out_dir, paths = argv[0], argv[1:]
    bounds = {mesh_name(p): v for p, v in json.load(open(opt["--more-bounds"]))["assets"].items()}
    bounds.update({mesh_name(p): v for p, v in json.load(open(opt["--bounds"]))["assets"].items()})
    pts = json.load(open(opt["--points"]))
    points = pts.get("points") or {}
    stair_mesh, ids = None, {}
    try:
        ids = json.load(open(os.path.join(HERE, "models", "ids.json"))).get("meshes") or {}
        lib = ids.get(STAIR)
        stair_mesh = (lib + ".mesh") if lib else None
        if stair_mesh and STAIR in points:
            P = np.array(points[STAIR], dtype=float)
            bounds.setdefault(stair_mesh, [P.min(0).tolist(), P.max(0).tolist()])
    except (OSError, ValueError):
        pass
    log("%d projects, %d mesh boxes, stair model %s; %s" % (len(paths), len(bounds), stair_mesh, "check only" if check else "fixing"))
    W, report, counts = run(paths, bounds, points, stair_mesh, apply=not check, ids=ids)
    total = sum(counts.values())
    if opt["--report"]:
        json.dump({"counts": counts, "moved": report, "log": LOG}, open(opt["--report"], "w"), indent=1)
    if check:
        if total:
            log("CHECK FAILED: %d thing(s) would still move: %s" % (total, dict(counts)))
            return 1
        log("check: nothing to move")
        return 0
    if opt["--layout"]:
        patch_layout(opt["--layout"], W, counts, stair_mesh)
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(W.changed):
        with open(os.path.join(out_dir, name), "wb") as f:
            f.write(compact(W.docs[name]))
        log("wrote %s" % os.path.join(out_dir, name))
    log("done: %s" % dict(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
