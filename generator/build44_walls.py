#!/usr/bin/env python3
"""build44_walls.py (r44): the palace's walls, designed -- the last step of a world build.

    python3 build44_walls.py <models.zip> <walls.json> <project.ncwe> [<project.ncwe> ...] --into <skyport.ncwe> [--report f]

Every wall was one flat module of the game put up thirteen thousand times (models/m_walls.py says which). This reads the
finished projects (after fix_seats.py and fix_placement.py, which know that module), finds the runs the modules make -- one
plane, edge to edge, the lintels over the doors with them -- and puts up one designed wall per run:

  inset   the outer walls of the halls, the casinos, the markets, the spa, the train elevator's shaft and spurs: the modules
          are taken out of their project and the new wall stands exactly where they stood, its relief behind their front
  onlay   walls between rooms: the modules stay (each is what hides the rooms behind it from the renderer; a model of ours
          cannot) and the new wall is 22 mm of panelling in front of them

A wall between two rooms is two modules back to back, their faces in one plane: each one's body, 20 cm deep, stood in the other
room, and though its back is never drawn its edges were -- dark blades across the neighbour's wall at every joint. thin() presses
those modules flat (8 mm), their faces where they were.

The new walls go into the Sky Port's project, as the station outside does: the main one is close to Studio's 64 MiB. models.zip
gets their models (ncwe_library.py installs it); walls.json records what was taken out and what was put up: the tests put the
modules back before they measure anything against a wall. Idempotent: a project without the modules' runs gives nothing."""
import collections
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "models")]
import m_walls as MW  # noqa: E402
import ncwe_package as PK  # noqa: E402
from ncwe_builder import fnv1a64, transform  # noqa: E402

MODULE = {"int_mlt_jp_arasaka_a_wall_a_l600.mesh": (6.0, 4.0), "int_mlt_jp_arasaka_a_wall_a_h200_l600.mesh": (6.0, 2.0)}
STREAM = None                                               # (the editor picks the distance by a wall's own size)
# a wall's name (without " lintel") -> design, its options, inset or onlay. First match; no match: the module stays as it is
H = "hall"
RULES = [
    (r"(arrivals|north hall|core hall) outer wall", H, {"scheme": "arasaka"}, "inset"), (r"(resort lobby|hotel lobby|pool deck|sky garden) outer wall", H, {"scheme": "resort"}, "inset"),
    (r"galleria outer wall", H, {"scheme": "galleria"}, "inset"), (r"cinema outer wall", H, {"scheme": "cinema"}, "inset"), (r"cinema (inner|end) wall", H, {"scheme": "cinema"}, "onlay"),
    (r"(arrivals|north hall) (west|east) wall|core entrance wall|terrarium gate wall|snow realm arms market wall", H, {"scheme": "arasaka"}, "onlay"),
    (r"galleria end wall", H, {"scheme": "galleria"}, "onlay"), (r"sky garden end wall", H, {"scheme": "resort"}, "onlay"),
    (r"promenade wall|lobby wall over the promenade", H, {"scheme": "resort"}, "onlay"),
    (r"(casino|sky lounge|club|cloud nine|galleria casino hall) outer wall", "salon", {}, "inset"), (r"(club|sky lounge|cloud nine) (entrance|end) wall|galleria casino end wall", "salon", {}, "onlay"),
    (r"(arms market|food hall) outer wall", "market", {}, "inset"),
    (r"spa outer wall", "stone", {}, "inset"), (r"spa entrance wall|hotel spa wall", "stone", {}, "onlay"),
    (r"(room|PH\d+|SR\d+|NCH\d+) (party wall|partition)|NCH\d+ (office|lounge)|party wall|suite wall|hotel( wing)? (outer|end) wall|lobby wall|staff lobby wall|hotel (east|west) wing door", "room", {}, "onlay"),
    (r"(room|PH\d+|SR\d+|NCH\d+) front wall|corridor wall|staff promenade wall|staff residences facade|changing room (front|end) wall|staff lobby front wall|ncart grand hotel (west|east) hall (outer|end) wall",
     "passage", {}, "onlay"),
    (r"medbay (outer|entrance|room party|room front|end) wall", "clinic", {}, "onlay"),
    (r"(staff (outer|room|corridor|party|end|gate)|crew quarters( (outer|end|entrance))?|cabin (front|party)|office( (front|end))?) wall|office partition|maintenance .*wall|north spoke lifts (back|side|front)( inside)?|"
     r"monitoring wall", "works", {}, "onlay"),
    (r"ncart train elevator shaft (east|west|south|north)", "core", {}, "inset"), (r"ncart .*spur( bay end)? skin", "skin", {}, "inset")]
RULES = [(re.compile("(?:%s)$" % a), b, c, d) for a, b, c, d in RULES]
VARIANTS = {"hall": 3, "salon": 3, "stone": 2, "market": 2}        # how many cuts of the same stone take turns along a ring


def rule(name):
    base = re.sub(r" lintel$", "", name)
    for rx, design, kw, how in RULES:
        if rx.match(base):
            return base, design, kw, how
    return None


def axes(r):
    x, y, z, w = r["X"], r["Y"], r["Z"], r["W"]
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.array([1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)]), np.array([2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)]), \
        np.array([2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)])


def pieces(projects):
    """the modules that are walls: one record each"""
    out = []
    for pi, (path, d) in enumerate(projects):
        for oid, o in d["Changes"]["Added"].items():
            m = (o.get("Mesh") or {}).get("Path", "").split("\\")[-1].lower()
            if m not in MODULE:
                continue
            r = rule(o.get("Name") or "")
            if r is None:
                continue
            t = o["Transform"]
            X, Y, Z = axes(t["Rotation"])
            s = t["Scale"]
            if Z[2] < 0.9999 or abs(s["Y"] - 1.0) > 1e-3 or s["X"] <= 0 or s["Z"] <= 0:
                continue                                    # leaning, mirrored or thinned: not a plain wall
            P = np.array([t["Position"][k] for k in "XYZ"], float)
            out.append(dict(p=pi, id=oid, base=r[0], design=r[1], kw=r[2], how=r[3], P=P, X=X, Y=Y, yaw=math.degrees(math.atan2(X[1], X[0])), L=s["X"] * MODULE[m][0], H=s["Z"] * MODULE[m][1],
                            t=float(P[:2] @ X[:2]), n=float(P[:2] @ Y[:2])))
    return out


def runs(ps, slack=0.06):
    """pieces of one wall: same project and name, one plane, touching"""
    g = collections.defaultdict(list)
    for q in ps:
        g[(q["p"], q["base"], round(q["yaw"] % 360.0 * 20) % 7200)].append(q)
    out = []
    for key in sorted(g):
        left = sorted(g[key], key=lambda q: (q["n"], q["P"][2], q["t"]))
        while left:
            todo, run = [left.pop(0)], []
            while todo:
                a = todo.pop()
                run.append(a)
                keep = []
                for b in left:
                    touch = abs(a["n"] - b["n"]) < 0.03 and min(a["t"], b["t"]) - max(a["t"] - a["L"], b["t"] - b["L"]) > -slack and \
                        min(a["P"][2] + a["H"], b["P"][2] + b["H"]) - max(a["P"][2], b["P"][2]) > -slack
                    (todo if touch else keep).append(b)
                left = keep
            out.append(run)
    return out


def snap(v, s, tol=0.06):
    """v, or the value near it that is there already: edges that were meant to meet do"""
    for q in s:
        if abs(q - v) < tol:
            return q
    s.append(v)
    return v


def shape(run):
    """a run in its own frame -> (its right end's foot, yaw, rects to the millimetre)"""
    a = run[0]
    t1, z0 = max(q["t"] for q in run), min(q["P"][2] for q in run)
    xs, zs = [], [0.0]
    rects = []
    for q in sorted(run, key=lambda q: (q["P"][2], -q["t"])):
        x1, z = q["t"] - t1, q["P"][2] - z0
        r = (snap(x1 - q["L"], xs), snap(x1, xs), snap(z, zs), snap(z + q["H"], zs))
        if r[1] - r[0] > 0.02 and r[3] - r[2] > 0.02:
            rects.append(tuple(round(v, 3) + 0.0 for v in r))
    foot = a["P"][:2] + a["X"][:2] * (t1 - a["t"])
    return np.array([foot[0], foot[1], z0]), a["yaw"], sorted(set(rects))


THIN, DEEP = 0.04, 0.2016                                   # a pressed module's depth in its own, and that (metres)


def thin(projects):
    """presses flat every module whose face lies in the face of another that looks the other way -> {project: [its old transform]}"""
    ms = []
    for pi, (path, d) in enumerate(projects):
        for oid, o in d["Changes"]["Added"].items():
            m = (o.get("Mesh") or {}).get("Path", "").split("\\")[-1].lower()
            if m not in MODULE:
                continue
            t = o["Transform"]
            X, Y, Z = axes(t["Rotation"])
            s = t["Scale"]
            if Z[2] < 0.9999 or min(s.values()) <= 0 or s["Y"] < 0.5:
                continue
            P = np.array([t["Position"][k] for k in "XYZ"], float)
            L, H = s["X"] * MODULE[m][0], s["Z"] * MODULE[m][1]
            ms.append((pi, oid, P, X, Y, L, H, P + Y * DEEP * s["Y"], P - X * L / 2 + np.array([0, 0, H / 2])))
    cells = collections.defaultdict(list)
    for i, m in enumerate(ms):
        cells[tuple(np.floor(m[8] / 9.0).astype(int))].append(i)
    flat = set()
    for i, (_, _, P, X, Y, L, H, F, c) in enumerate(ms):
        a, b, e = np.floor(c / 9.0).astype(int)
        for da in (-1, 0, 1):
            for db in (-1, 0, 1):
                for de in (-1, 0, 1):
                    for j in cells.get((a + da, b + db, e + de), ()):
                        q = ms[j]
                        if i == j or q[4] @ Y > -0.9995 or abs((q[7] - F) @ Y) > 0.012:
                            continue
                        u = sorted(((q[2] - P) @ X, (q[2] - P) @ X + q[5]))         # (it runs the other way)
                        if min(u[1], 0.0) - max(u[0], -L) > 0.02 and min(q[2][2] + q[6], P[2] + H) - max(q[2][2], P[2]) > 0.02:
                            flat.add(i)
    out = collections.defaultdict(list)
    for i in sorted(flat):
        pi, oid, P, X, Y = ms[i][:5]
        o = projects[pi][1]["Changes"]["Added"][oid]
        t = o["Transform"]
        out[os.path.basename(projects[pi][0])].append({"Id": oid, "Transform": json.loads(json.dumps(t))})
        by = Y * DEEP * t["Scale"]["Y"] * (1 - THIN)
        for k, v in zip("XYZ", by):
            t["Position"][k] = round(t["Position"][k] + float(v), 4) + 0.0
        t["Scale"]["Y"] = round(t["Scale"]["Y"] * THIN, 5)
    return out


def compact(d):
    return json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def main():
    a = sys.argv[1:]
    report = a.pop(a.index("--report") + 1) if "--report" in a else None
    into = a.pop(a.index("--into") + 1)
    a = [v for v in a if v not in ("--report", "--into")]
    zip_, rec_, paths = a[0], a[1], a[2:]
    if into not in paths:
        paths.append(into)
    projects = [(p, json.loads(open(p, "rb").read().decode("utf-8-sig"))) for p in paths]
    target = next(d for p, d in projects if p == into)
    ps = pieces(projects)
    rs = runs(ps)
    made, up, gone, tally = {}, [], collections.defaultdict(list), collections.Counter()
    folder = None
    for fid, f in target["Changes"]["Outliner"]["Folders"].items():
        if f.get("Name") == "CP r44 Station":
            folder = fid
    along = collections.Counter()
    for run in rs:
        q = run[0]
        foot, yaw, rects = shape(run)
        if not rects:
            continue
        k = (q["p"], q["base"], round(foot[2], 1))
        turn = along[k] % VARIANTS.get(q["design"], 1)      # (runs come in the order of their direction: round a ring)
        along[k] += 1
        key = (q["design"], tuple(sorted(q["kw"].items())), q["how"], turn, tuple(rects))
        if key not in made:
            made[key] = MW.item(q["design"], rects, q["how"] == "onlay", turn=turn, **q["kw"])
        it = made[key]
        oid = "a:" + PK.hashlib.md5(("wall %s %.2f %.2f %.2f %.1f" % (q["base"], *foot, yaw)).encode()).hexdigest()
        assert oid not in target["Changes"]["Added"], ("two walls in one place", q["base"], foot)
        target["Changes"]["Added"][oid] = {
            "Id": oid, "Name": q["base"] + " (r44)", "Mesh": {"Hash": fnv1a64(it.path), "Path": it.path, "Appearance": "default"}, "Transform": transform(foot, yaw=yaw),
            "NodeReference": "", "Template": None, "Replaces": [], "Materials": [], "Occluder": None, "StreamingDistance": STREAM, "MeshEdit": None}
        if folder:
            target["Changes"]["Outliner"]["Entries"][oid] = {"Folder": folder}
        up.append({"id": oid, "name": q["base"], "design": q["design"], "how": q["how"], "model": it.id, "modules": len(run), "w": round(-rects[0][0], 3) if rects else 0})
        tally[(q["design"], q["how"])] += 1
        if q["how"] == "inset":
            for z in run:
                d = projects[z["p"]][1]
                o = d["Changes"]["Added"].pop(z["id"])
                d["Changes"]["Outliner"]["Entries"].pop(z["id"], None)
                gone[os.path.basename(projects[z["p"]][0])].append({"Id": o["Id"], "Name": o["Name"], "Mesh": o["Mesh"], "Transform": o["Transform"]})
    flat = thin(projects)
    items = sorted({it.id: it for it in made.values()}.values(), key=lambda it: it.id)
    size = PK.write(zip_, items)
    json.dump({"_note": "written by build44_walls.py: the wall modules taken out of each project, those pressed flat (as they were), the designed walls put up", "gone": gone, "thin": flat, "up": up, "models": {it.id: it.record["Triangles"] for it in items}},
              open(rec_, "w"), separators=(",", ":"))
    for p, d in projects:
        b = compact(d)
        open(p, "wb").write(b)
        print("walls: %-32s %.2f MiB" % (os.path.basename(p), len(b) / 1048576.0), flush=True)
    print("walls: %d modules back to back pressed flat" % sum(map(len, flat.values())), {k: len(v) for k, v in flat.items()}, flush=True)
    print("walls: %d modules in %d runs: %d taken out; %d models (%.1f MB, %d triangles the largest)" %
          (len(ps), len(rs), sum(map(len, gone.values())), len(items), size / 1e6, max([it.record["Triangles"] for it in items] or [0])), dict(tally))
    if report:
        json.dump({"runs": up}, open(report, "w"), indent=1)


if __name__ == "__main__":
    main()
