#!/usr/bin/env python3
"""r38: turn the palace's seats to face what they are for -- in every world project at once.

    python3 fix_seats.py <out-dir> <project.ncwe> [<project.ncwe> ...] [--geometry seat_geometry.json]
                         [--report seats-report.json] [--check]

Reads all the projects given (a seat's table can be in another project) and writes each project it changed to
<out-dir>/<same file name>, compact as the generator writes it (ncwe_trim.compact: byte for byte the input but for
the seats and their collisions). --check changes nothing and exits 1 when any seat would turn (for the tests).

The seats' fronts and the tables' footprints come from seat_geometry.json (derived from the meshes: each seat mesh's
front, the way its backrest faces away from; each table-like mesh's 2D convex hull), so this needs no game files.

What faces what:
  bar_lounge_chair_a   its front is the mesh's +X (the round back is on -X). Every builder placed it as if its front
                       were +Y like the other chairs, so every one is turned a quarter clockwise (-90 degrees).
  chairs, stools,      face the nearest table, counter, desk, kiosk, slot machine or game table standing on the same
  office chairs,       floor whose footprint is within 1.6 m of the seat's middle (2.4 m for a sofa): a seat looking
  sofas                more than 40 degrees away from it turns to look at the footprint's nearest point (its middle
                       when the seat is tucked under it), by a whole quarter or half turn when that lands within 15
                       degrees (the builder's own angle kept). A sofa only turns round to a table it has its back to.
  loungers             one with its back to the nearest pool or hot tub (within 8 m, the water at its floor) turns
                       round.
  the rest             as built: benches (their walkway, platform or view), the cinema's and the opera's seats (the
                       screen, the stage), the shuttles' seats (the cabin's front), the wheelchairs (props).
A seat's collision boxes ("<seat name> collision ...", within 1 m of it) turn with it, about the seat's own origin.
"""
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TURN_TOLERANCE = 40.0          # degrees a seat may look away from its table before it is turned
SNAP = 15.0                    # a quarter / half turn is used when it lands this close
REACH = {"seat": 1.6, "sofa": 2.4}
WATER_REACH = 8.0
SAME_FLOOR = 0.75              # metres between the seat's and the table's bottoms
FIXED_TURN = {"bar_lounge_chair_a.mesh": -90.0}


def compact(d):
    return json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def mesh_name(path):
    return path.split("\\")[-1].lower()


def kind_of(name):
    if name in FIXED_TURN:
        return "fixed"
    if "deck_chair" in name or "lounger" in name:
        return "lounger"
    if "wheelchair" in name or "bench" in name or "_th_seats_" in name or "interior_seat" in name:
        return None
    if "sofa" in name or "couch" in name:
        return "sofa"
    if "chair" in name or "stool" in name:
        return "seat"
    return None


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def qmat(q):
    x, y, z, w = q
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def rot_of(t):
    r = t["Rotation"]
    return (float(r.get("X", 0.0)), float(r.get("Y", 0.0)), float(r.get("Z", 0.0)), float(r.get("W", 1.0)))


def pos_of(t):
    p = t["Position"]
    return np.array([float(p.get("X", 0.0)), float(p.get("Y", 0.0)), float(p.get("Z", 0.0))])


def scale_of(t):
    s = t.get("Scale") or {}
    return np.array([float(s.get("X", 1.0)), float(s.get("Y", 1.0)), float(s.get("Z", 1.0))])


def clean(v, places):
    return round(float(v), places) + 0.0          # never -0.0


def set_rot(t, q):
    x, y, z, w = (clean(v, 7) for v in q)
    ident = abs(x) < 1e-7 and abs(y) < 1e-7 and abs(z) < 1e-7 and abs(abs(w) - 1.0) < 1e-7
    r = t["Rotation"]
    r["IsIdentity"] = bool(ident)
    r["X"], r["Y"], r["Z"], r["W"] = x, y, z, w


def yaw_q(deg):
    h = math.radians(deg) / 2
    return (0.0, 0.0, math.sin(h), math.cos(h))


def angle(f, v):
    return math.degrees(math.atan2(f[0] * v[1] - f[1] * v[0], f[0] * v[0] + f[1] * v[1]))


def polygon_near(p, poly):
    """(distance, nearest point, inside) of a 2D point to a convex polygon (any winding)."""
    n = len(poly)
    best = None
    signs = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ab = b - a
        L = ab @ ab
        t = 0.0 if L <= 0 else min(1.0, max(0.0, (p - a) @ ab / L))
        q = a + t * ab
        d = float(np.linalg.norm(p - q))
        if best is None or d < best[0]:
            best = (d, q)
        signs.append(ab[0] * (p - a)[1] - ab[1] * (p - a)[0])
    inside = all(s >= 0 for s in signs) or all(s <= 0 for s in signs)
    return (0.0 if inside else best[0]), best[1], inside


class World:
    def __init__(self, paths, geometry):
        self.paths = paths
        self.docs = [json.loads(open(p, "rb").read()) for p in paths]
        self.geo = geometry
        self.seat_geo = {k.lower(): v for k, v in geometry["seats"].items()}
        self.tgt_geo = {k.lower(): v for k, v in geometry["targets"].items()}
        self.targets = []                               # (name, kind, hull world (n,2), bottom z, middle (2,))
        self.cells = {}
        for doc in self.docs:
            for rec in doc["Changes"].get("Added", {}).values():
                mesh = (rec.get("Mesh") or {}).get("Path", "").lower()
                g = self.tgt_geo.get(mesh)
                if not g:
                    continue
                t = rec["Transform"]
                R = qmat(rot_of(t)) * scale_of(t)[None, :]
                P = pos_of(t)
                h = np.array(g["hull"], dtype="f8")
                w = (R @ np.c_[h, np.zeros(len(h))].T).T[:, :2] + P[:2]
                bottom = P[2] + (R @ np.array([0.0, 0.0, g["zmin"]]))[2]
                top = P[2] + (R @ np.array([0.0, 0.0, g["zmax"]]))[2]
                k = len(self.targets)
                self.targets.append((rec.get("Name", ""), g["kind"], w, bottom, top, w.mean(0)))
                lo, hi = w.min(0), w.max(0)
                for cx in range(int(math.floor(lo[0] / 4)), int(math.floor(hi[0] / 4)) + 1):
                    for cy in range(int(math.floor(lo[1] / 4)), int(math.floor(hi[1] / 4)) + 1):
                        self.cells.setdefault((cx, cy), []).append(k)

    def quarter_turn_due(self, doc):
        """Whether this project's FIXED_TURN chairs still need their quarter turn: of those standing at a table, more
        look 90 degrees past it than straight at it (run twice, the second run turns nothing)."""
        due = done = 0
        for rec in doc["Changes"].get("Added", {}).values():
            mesh = (rec.get("Mesh") or {}).get("Path", "").lower()
            name = mesh_name(mesh)
            g = self.seat_geo.get(mesh)
            if name not in FIXED_TURN or g is None:
                continue
            t = rec["Transform"]
            q = rot_of(t)
            R = qmat(q) * scale_of(t)[None, :]
            P = pos_of(t)
            f3 = qmat(q) @ np.array([g["front"][0], g["front"][1], 0.0])
            f = f3[:2] / np.linalg.norm(f3[:2])
            mid = P[:2]                  # the seat turns about its origin: aiming from it keeps a second run still
            _, _, info = self.aim("seat", f, mid, P)
            if "error" not in info:
                continue
            if abs(info["error"]) <= TURN_TOLERANCE:
                done += 1
            elif abs(info["error"] - FIXED_TURN[name]) <= TURN_TOLERANCE:
                due += 1
        return due >= done, due, done

    def near(self, p, reach):
        seen = set()
        for cx in range(int(math.floor((p[0] - reach) / 4)), int(math.floor((p[0] + reach) / 4)) + 1):
            for cy in range(int(math.floor((p[1] - reach) / 4)), int(math.floor((p[1] + reach) / 4)) + 1):
                for k in self.cells.get((cx, cy), ()):
                    if k not in seen:
                        seen.add(k)
                        yield k

    def decide(self, rec, fixed_on=True):
        """(delta degrees or None, why, details) for one Added record. fixed_on: the project's chairs of FIXED_TURN
        meshes still need their quarter turn (see quarter_turn_due)."""
        mesh = (rec.get("Mesh") or {}).get("Path", "").lower()
        g = self.seat_geo.get(mesh)
        name = mesh_name(mesh)
        kind = kind_of(name)
        if g is None or kind is None:
            return None, "as built", {}
        if kind == "fixed" and not fixed_on:
            return None, "already turned", {}
        t = rec["Transform"]
        q = rot_of(t)
        R = qmat(q) * scale_of(t)[None, :]
        P = pos_of(t)
        f3 = qmat(q) @ np.array([g["front"][0], g["front"][1], 0.0])
        if np.linalg.norm(f3[:2]) < 1e-6:
            return None, "no front", {}
        f = f3[:2] / np.linalg.norm(f3[:2])
        mid = P[:2]                  # the seat turns about its origin: aiming from it keeps a second run still
        if kind == "fixed":
            return FIXED_TURN[name], "quarter turn (front is +X)", {}
        return self.aim(kind, f, mid, P)

    def aim(self, kind, f, mid, P):
        want_water = kind == "lounger"
        reach = WATER_REACH if want_water else REACH["sofa" if kind == "sofa" else "seat"]
        best = None
        for k in self.near(mid, reach):
            tname, tkind, hull, bottom, top, tmid = self.targets[k]
            if (tkind == "water") != want_water:
                continue
            if want_water:
                if not (P[2] - 1.6 <= top <= P[2] + 0.6):
                    continue
            elif abs(bottom - P[2]) > SAME_FLOOR:
                continue
            d, q2, inside = polygon_near(mid, hull)
            if d <= reach and (best is None or d < best[0]):
                best = (d, q2, inside, tname, tmid)
        if best is None:
            return None, "nothing to face", {}
        d, q2, inside, tname, tmid = best
        v = (tmid if inside or d < 0.05 else q2) - mid
        if np.linalg.norm(v) < 1e-6:
            return None, "on its target", {}
        v = v / np.linalg.norm(v)
        err = angle(f, v)
        info = {"target": tname, "distance": round(d, 2), "error": round(err, 1)}
        if want_water:
            if abs(err) > 100:
                return 180.0 if err > 0 else -180.0, "back to the water", info
            return None, "faces the water", info
        if abs(err) <= TURN_TOLERANCE:
            return None, "faces it", info
        if kind == "sofa" and abs(err) < 150:
            return None, "a sofa beside a table", info
        snap = round(err / 90.0) * 90.0
        if abs(err - snap) <= SNAP:
            return snap, "turned by the quarter", info
        return round(err, 2), "turned to it", info


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    opts = {a.split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else True) for a in argv[1:] if a.startswith("--")}
    if len(args) < 2:
        print(__doc__)
        return 2
    out_dir, paths = args[0], args[1:]
    geometry = json.load(open(opts.get("--geometry", os.path.join(HERE, "seat_geometry.json"))))
    W = World(paths, geometry)
    report = []
    changed = set()
    for pi, doc in enumerate(W.docs):
        ch = doc["Changes"]
        cols = ch.get("Collisions", {})
        by_name = {}
        for cid, c in cols.items():
            by_name.setdefault(c.get("Name", ""), []).append(cid)
        fixed_on, due, done = W.quarter_turn_due(doc)
        if due or done:
            print("%s: chairs of %s at a table: %d still to turn, %d turned already -> %s" % (
                os.path.basename(W.paths[pi]), ", ".join(FIXED_TURN), due, done,
                "the quarter turn applies" if fixed_on else "the quarter turn is NOT applied again"))
        for rid, rec in ch.get("Added", {}).items():
            delta, why, info = W.decide(rec, fixed_on)
            if delta is None:
                continue
            t = rec["Transform"]
            P = pos_of(t)
            qz = yaw_q(delta)
            old = rot_of(t)
            set_rot(t, qmul(qz, old))
            # its collision boxes: named after it, within 1 m
            sname = rec.get("Name", "")
            mine = []
            for cname, ids in by_name.items():
                if cname.startswith(sname + " collision") or cname.startswith(sname + " seat collision"):
                    for cid in ids:
                        cp = pos_of(cols[cid]["Transform"])
                        if np.linalg.norm(cp[:2] - P[:2]) < 1.0 and abs(cp[2] - P[2]) < 1.5:
                            mine.append((float(np.linalg.norm(cp[:2] - P[:2])), cid))
            mine.sort()
            turned = []
            if mine:
                # the nearest one, and any other at the same distance (a seat with two boxes)
                for dist, cid in mine:
                    if dist > mine[0][0] + 0.35:
                        break
                    ct = cols[cid]["Transform"]
                    cp = pos_of(ct)
                    Rz = qmat(qz)
                    np_ = P + Rz @ (cp - P)
                    ct["Position"]["X"], ct["Position"]["Y"], ct["Position"]["Z"] = (clean(np_[0], 4), clean(np_[1], 4),
                                                                                    clean(np_[2], 4))
                    set_rot(ct, qmul(qz, rot_of(ct)))
                    turned.append(cid)
            changed.add(pi)
            report.append(dict(project=os.path.basename(W.paths[pi]), id=rid, name=sname,
                               mesh=mesh_name((rec.get("Mesh") or {}).get("Path", "")),
                               at=[round(float(x), 2) for x in P], turn=round(float(delta), 2), why=why,
                               collisions=len(turned), **info))
    groups = {}
    for r in report:
        key = (r["project"], re.sub(r"\d+", "#", r["name"]), r["mesh"], r["why"])
        groups.setdefault(key, []).append(r)
    for key in sorted(groups, key=lambda k: -len(groups[k])):
        rs = groups[key]
        turns = sorted({r["turn"] for r in rs})
        print("%-28s %-40s %-28s %-26s %4d  turns %s  collisions %d" % (key[0][:28], key[1][:40], key[2][:28], key[3][:26],
              len(rs), turns if len(turns) <= 4 else "%d values" % len(turns), sum(r["collisions"] for r in rs)))
    no_col = [r for r in report if r["collisions"] == 0]
    print("seats turned: %d in %d project(s); without a collision box: %d" % (len(report), len(changed), len(no_col)))
    if "--report" in opts:
        json.dump(report, open(opts["--report"], "w"), indent=0)
    if "--check" in opts:
        return 1 if report else 0
    os.makedirs(out_dir, exist_ok=True)
    for pi in sorted(changed):
        dest = os.path.join(out_dir, os.path.basename(W.paths[pi]))
        assert os.path.abspath(dest) != os.path.abspath(W.paths[pi]), "writing over the input"
        data = compact(W.docs[pi])
        open(dest, "wb").write(data)
        print("wrote %s (%d bytes)" % (dest, len(data)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
