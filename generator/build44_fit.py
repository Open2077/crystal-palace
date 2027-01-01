#!/usr/bin/env python3
"""build44_fit.py (r44): what the running game showed -- the last step of a world build.

    python3 build44_fit.py <project.ncwe> [<project.ncwe> ...]

The server owner walked through r44 in the game (2027-01-01) and found three things; each was then measured over the whole palace:

  sills      "there is a large gap between opera house walkway and the elevator players can fall through ... make sure there isnt no
             gaps like that around all the elevators walkways". A landing's floor has to reach the cabin. At the North Lift's opera
             stop it ended at the shaft's front, 0.9 m short, at the Grand Lift's maintenance stop beside the door; at forty of the
             smaller lifts' stops the floor one sees did reach it and the one one stands on did not, by a hand's breadth. Every lift's
             every stop is measured here, and filled.
  seams      then the whole palace was walked, 330,000 m2 from every lift, every 10 cm (tests/walk_palace.py): where does a body fall, and
             where does it stand on nothing one can see? The Sky Residences' floors are strips laid round the Sky Port: between two
             of them a wedge stayed open, 3 m long and up to half a metre wide -- one saw it, and fell through it. A tile under each,
             and a floor (data/r44_fit.json); the penthouses had narrower ones at their pools, the spa a strip along its glass.
  close      the same walk found a way out of the opera house beside its stage, past the end of the proscenium's wall, and the floor
             open at the far end of its four galleries.
  apart      "some new object texture overlaps all through out the palace sense the new texture improvment": two things with a face
             in one plane flicker through each other. They always did -- floor tiles along a ring, a shaft's panel and the one
             behind it, a door's frame and the glass's -- but black on black nobody saw it. data/r44_fit.json says which of them steps
             back, and how far (2 to 20 mm): every pair of faces within 13 mm of each other was looked for with the game's own models
             (12,300 m2 of them nearer than 1.5 mm), which are not in this repository, and each thing moved as little as settles it.
             The wall speakers, which the new panelling (22 mm) had swallowed, come out by as much; the snacks on the refreshment
             bars stand on the counters, not in them; of trash cans that stood two or three in one place one stays; the walkways'
             signs stand 6 mm before their gantries' boards, not 1.5.
  occluders  "make sure there are no occluders in any pathway walkway elevator walkway anywhere": a module's occluder hides what is
             behind it whether the module itself can be seen or not. Those a player meets before anything that is drawn have none now
             (the same file: from every place the walk came to, whatever one sees and the game would leave out was looked for).

Idempotent: what stands at its new place already is left alone."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
from build44_walls import compact  # noqa: E402
import ncwe_package as PK  # noqa: E402
from ncwe_builder import fnv1a64, transform  # noqa: E402

FLOOR = "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_floor_a_l600.mesh"     # 6 x 6 m, its corner at the far x and y
SLIT, DEEP = 0.06, 0.5                                      # a slit the eye does not mind; from this on the floor one sees is missing too
OFF = {"Type": "None", "AutohideScale": 255}


def rot(r):
    x, y, z, w = (r or {}).get("X", 0.0), (r or {}).get("Y", 0.0), (r or {}).get("Z", 0.0), (r or {}).get("W", 1.0)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def boxes(projects):
    """every collision box: middle, half sizes, axes, and its box in the world"""
    C, H, M = [], [], []
    for _, d in projects:
        for c in d["Changes"]["Collisions"].values():
            p, m = c["Transform"]["Position"], rot(c["Transform"].get("Rotation"))
            for s in c["Shapes"]:
                o = s.get("Position") or {}
                C.append(np.array([p[k] for k in "XYZ"]) + m @ np.array([o.get(k, 0.0) for k in "XYZ"]))
                H.append([s["Size"][k] for k in "XYZ"])
                M.append(m)
    C, H, M = np.array(C), np.array(H), np.array(M)
    e = (np.abs(M) @ H[:, :, None])[:, :, 0]
    return C, H, M, C - e, C + e


def local(e, x, y):
    """a lift's own (x, y) in the world: its doors open towards its -y"""
    a = math.radians(e["Yaw"])
    return e["Position"]["X"] + x * math.cos(a) - y * math.sin(a), e["Position"]["Y"] + x * math.sin(a) + y * math.cos(a)


def stops(projects):
    """(project, lift, name, height) of every landing with a door"""
    for path, d in projects:
        for e in d["Changes"].get("Elevators", {}).values():
            for f in e["Floors"]:
                if f.get("Door", True):
                    yield d, e, f.get("Name"), e["Position"]["Z"] + (f.get("Height") or 0.0)


def reach(B, e, z, step=0.05, deep=1.6):
    """along the cabin's front, every `step`: how far before it the landing's floor begins -> [(x, distance or None)]"""
    C, H, M, lo, hi = B
    t = e["TypeInfo"]
    xs = np.arange(t["Min"]["X"] + step / 2, t["Max"]["X"], step)
    vs = np.arange(0.005, deep, 0.01)
    c = np.array([*local(e, (t["Min"]["X"] + t["Max"]["X"]) / 2, t["Min"]["Y"] - deep / 2), z])
    r = math.hypot(t["Max"]["X"] - t["Min"]["X"], deep) / 2 + 0.3
    I = np.nonzero((lo[:, 0] < c[0] + r) & (hi[:, 0] > c[0] - r) & (lo[:, 1] < c[1] + r) & (hi[:, 1] > c[1] - r) & (lo[:, 2] < z + 0.25) & (hi[:, 2] > z - 0.12))[0]
    X, V = np.meshgrid(xs, vs, indexing="ij")
    a = math.radians(e["Yaw"])
    lx, ly = X.ravel(), t["Min"]["Y"] - V.ravel()
    P = np.c_[e["Position"]["X"] + lx * math.cos(a) - ly * math.sin(a), e["Position"]["Y"] + lx * math.sin(a) + ly * math.cos(a)]
    there = np.zeros(len(P), bool)
    for i in I:                                             # is a box's top under the point, within 12 cm of the floor?
        up = M[i][2]                                        # the world's z along the box's axes
        k = int(np.argmax(np.abs(up)))
        d = np.c_[P - C[i][:2], np.full(len(P), z + 0.25 - C[i][2])]
        q = d @ M[i]
        t0 = (q[:, k] - math.copysign(H[i][k], up[k])) / up[k]           # down to the box's upper face
        at = q - t0[:, None] * up[None, :]
        o = [j for j in range(3) if j != k]
        there |= (np.abs(at[:, o]) <= H[i][o] + 1e-6).all(1) & (t0 >= -1e-6) & (t0 < 0.37)
    there = there.reshape(X.shape)
    return [(float(x), float(vs[np.argmax(row)]) if row.any() else None) for x, row in zip(xs, there)]


def sills(projects):
    """the floor from every landing up to the cabin -> what was missing where"""
    B, log = boxes(projects), []
    for d, e, name, z in list(stops(projects)):
        t, A, K = e["TypeInfo"], d["Changes"]["Added"], d["Changes"]["Collisions"]
        runs = []
        for x, v in reach(B, e, z):
            if v is None or v <= SLIT + 0.02:
                continue
            if runs and x - runs[-1][1] < 0.06 and abs(v - runs[-1][2]) < 0.03:
                runs[-1][1], runs[-1][2] = x, max(v, runs[-1][2])
            else:
                runs.append([x, x, v])
        for n, (x0, x1, v) in enumerate(runs):
            x0, x1 = max(t["Min"]["X"], x0 - 0.05), min(t["Max"]["X"], x1 + 0.05)
            y0, y1 = t["Min"]["Y"] - v - 0.03, t["Min"]["Y"] - 0.04
            key = "%s %s %.2f %d" % (e["Name"], name, z, n)
            cid = "c:" + PK.hashlib.md5(("sill " + key).encode()).hexdigest()
            x, y = local(e, (x0 + x1) / 2, (y0 + y1) / 2)
            like = next(iter(K.values()))
            K[cid] = {**json.loads(json.dumps(like)), "Id": cid, "Name": "lift sill floor collision", "Transform": transform((x, y, z - 0.25), yaw=e["Yaw"]),
                      "Shapes": [{"Kind": 0, "Position": {"X": 0, "Y": 0, "Z": 0}, "Rotation": {"IsIdentity": True, "X": 0, "Y": 0, "Z": 0, "W": 1},
                                  **{k_: {"X": round((x1 - x0) / 2, 4), "Y": round((y1 - y0) / 2, 4), "Z": 0.25} for k_ in ("Size", "HalfExtents")},
                                  "MeshHash": 0, "Preset": "World Static", "Material": "concrete.physmat", "IsMesh": False}]}
            log.append({"lift": e["Name"], "stop": name, "z": round(z, 2), "x": [round(x0, 2), round(x1, 2)], "open": round(v, 2)})
            if v > DEEP:
                seen = log[-1]["tile"] = True
        if any(r[2] > DEEP for r in runs):
            # the floor one sees: one piece, the cabin's width, from the cabin to the shaft's front (a narrower one that lies there goes)
            a, b = local(e, t["Min"]["X"], t["Min"]["Y"] - 0.02), local(e, t["Max"]["X"], t["WallY"] - 0.10)
            X0, X1, Y0, Y1 = min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])
            old = [i for i, o in A.items() if "lift threshold" in (o.get("Name") or "") and X0 - 0.5 < o["Transform"]["Position"]["X"] < X1 + 0.5
                   and Y0 - 0.5 < o["Transform"]["Position"]["Y"] < Y1 + 0.5 and abs(o["Transform"]["Position"]["Z"] - z) < 0.1]
            oid = old[0] if old else "a:" + PK.hashlib.md5(("sill %s %.2f" % (e["Name"], z)).encode()).hexdigest()
            for i in old[1:]:
                del A[i]
            A[oid] = {"Id": oid, "Name": A[oid]["Name"] if old else e["Name"] + " landing sill", "Mesh": {"Hash": fnv1a64(FLOOR), "Path": FLOOR, "Appearance": "darkgrey_ep1"},
                      "Transform": transform((X1, Y1, z + 0.001), scale=((X1 - X0) / 6.0, (Y1 - Y0) / 6.0, 1.0)), "NodeReference": "", "Template": None, "Replaces": [], "Materials": [],
                      "Occluder": dict(OFF), "StreamingDistance": None, "MeshEdit": None}
    return log


def partition(projects):
    """the two North spoke lifts open into one vestibule, 1 m deep, behind their landing's glass: at the upper stop one could step out of
    the one's door and sideways into the other's open shaft. A panel between them, from the landing's glass to the railing."""
    d = next(d for p, d in projects if os.path.basename(p) == "crystal_palace.ncwe")
    L = {e["Name"]: e for e in d["Changes"]["Elevators"].values()}
    e, f = L["North spoke lift 1"], L["North spoke lift 2"]
    z = e["Position"]["Z"] + e["Floors"][1]["Height"]
    x, y0, y1, h = 2.92, -3.31, -2.58, 2.58                 # (behind the glass's post; up to the lintel)
    assert abs(f["Position"]["X"] - e["Position"]["X"] - 7.62) < 0.05 and e["Yaw"] == f["Yaw"] == 0, (e["Position"], f["Position"])
    like = next(o for o in d["Changes"]["Added"].values() if (o.get("Name") or "") == "North spoke lift 2 call panel niche")
    oid, cid = ("%s%s" % (k, PK.hashlib.md5(b"north spoke lifts partition").hexdigest()) for k in ("a:", "c:"))
    px, py = e["Position"]["X"] + x, e["Position"]["Y"]
    # the shaft's panel (6 x 0.2016 x 4 m, its foot at the far x, its face towards +y), on edge: its length runs along y, 10 cm thick
    d["Changes"]["Added"][oid] = {**json.loads(json.dumps(like)), "Id": oid, "Name": "north spoke lifts partition", "Transform": transform((px + 0.05, py + y1, z), yaw=90.0, scale=((y1 - y0) / 6.0, 0.1 / 0.2016, h / 4.0))}
    k = next(iter(d["Changes"]["Collisions"].values()))
    d["Changes"]["Collisions"][cid] = {**json.loads(json.dumps(k)), "Id": cid, "Name": "north spoke lifts partition collision", "Transform": transform((px, py + (y0 + y1) / 2, z + h / 2)),
                                       "Shapes": [{"Kind": 0, "Position": {"X": 0, "Y": 0, "Z": 0}, "Rotation": {"IsIdentity": True, "X": 0, "Y": 0, "Z": 0, "W": 1},
                                                   **{k_: {"X": 0.05, "Y": round((y1 - y0) / 2, 4), "Z": h / 2} for k_ in ("Size", "HalfExtents")},
                                                   "MeshHash": 0, "Preset": "World Static", "Material": "concrete.physmat", "IsMesh": False}]}


MID, AXIS = -15003.84, -15000.0                             # the opera house's middle, and the palace's
TIERS = (14958.75, 14965.75, 14972.75, 14979.75)            # the opera's galleries' floors
# a way out, or through the floor, that the walk found: (project, name, centre, size, yaw, what it is mirrored at)
OPERA = "crystal_palace_theater"
CLOSE = [(OPERA, "opera proscenium end collision", (-15039.77, 10652.0, 14971.75), (4.14, 2.0, 52.5), 0.0, MID),               # from the stage past the proscenium's end
         (OPERA, "opera stalls back floor collision", (-15016.3, 10586.05, 14949.71), (10.6, 1.8, 0.5), 0.0, MID),             # behind the last row: a metre of floor one saw and fell through
         (OPERA, "opera foyer front wall lining collision", (-15027.84, 10561.2, 14960.0), (40.0, 0.4, 20.0), 0.0, MID),       # the wall one sees stands 40 cm before the one one met
         ("crystal_palace", "cinema end wall ledge collision", (-15060.51, 10271.88, 14919.25), (11.2, 0.5, 2.5), 74.6, AXIS)]  # the penthouse's floor stuck out of the cinema's wall: a ledge in the air
CLOSE += [(OPERA, "opera tier end floor collision", (-14971.15, 10649.25, z - 0.25), (3.1, 2.9, 0.5), 0.0, MID) for z in TIERS]
CLOSE += [(OPERA, "opera box rail end collision", (-15032.5, 10646.2, z + 0.425), (0.7, 0.7, 1.85), 0.0, MID) for z in TIERS]


def solid(d, cid, name, pos, size, yaw=0.0):
    """one collision box, like the others of its project"""
    k = next(iter(d["Changes"]["Collisions"].values()))
    d["Changes"]["Collisions"][cid] = {**json.loads(json.dumps(k)), "Id": cid, "Name": name, "Transform": transform(pos, yaw=yaw),
                                       "Shapes": [{"Kind": 0, "Position": {"X": 0, "Y": 0, "Z": 0}, "Rotation": {"IsIdentity": True, "X": 0, "Y": 0, "Z": 0, "W": 1},
                                                   **{k_: {a_: round(v_ / 2, 4) for a_, v_ in zip("XYZ", size)} for k_ in ("Size", "HalfExtents")},
                                                   "MeshHash": 0, "Preset": "World Static", "Material": "concrete.physmat", "IsMesh": False}]}


def close(projects):
    P = {os.path.basename(p)[:-5]: d for p, d in projects}
    for pr, name, c, size, yaw, mid in CLOSE:
        for m, x, y in (("", c[0], yaw), (" mirrored", 2 * mid - c[0], -yaw)):
            solid(P[pr], "c:" + PK.hashlib.md5(("close %s %.2f%s" % (name, c[2], m)).encode()).hexdigest(), name, (x, c[1], c[2]), size, y)
    return 2 * len(CLOSE)


def seams(projects, rec):
    """a tile under every slit between two strips of a floor, of the floor's own look, and a floor to stand on"""
    n = 0
    for path, d in projects:
        for name, look, x, y, z, yaw, length, width, stand in rec.get("seams", {}).get(os.path.basename(path)[:-5], []):
            h = PK.hashlib.md5(("seam %s %.3f %.3f %.2f" % (name, x, y, z)).encode()).hexdigest()
            a = math.radians(yaw)
            c, s = math.cos(a), math.sin(a)
            d["Changes"]["Added"].setdefault("a:" + h, {
                "Id": "a:" + h, "Name": name + " seam", "Mesh": {"Hash": fnv1a64(FLOOR), "Path": FLOOR, "Appearance": look},
                "Transform": transform((x + c * length / 2 - s * width / 2, y + s * length / 2 + c * width / 2, z), yaw=yaw, scale=(length / 6.0, width / 6.0, 1.0)),
                "NodeReference": "", "Template": None, "Replaces": [], "Materials": [], "Occluder": dict(OFF), "StreamingDistance": None, "MeshEdit": None})
            if stand:
                solid(d, "c:" + h, name + " seam floor collision", (x, y, z - 0.25), (length, width, 0.5), yaw)
            n += 1
    return n


def ours(o):
    """did this step put it there? (the checks that count a project's things leave these out)"""
    n = o.get("Name") or ""
    return n.endswith((" seam", " seam floor collision")) or n in ("lift sill floor collision", "North Lift landing sill") or n.startswith("north spoke lifts partition") or n in {c[1] for c in CLOSE}


def tidy(projects):
    """of trash cans in one place one stays; the walkways' signs stand clear of their boards"""
    cans, signs = 0, 0
    for _, d in projects:
        seen, A, K = [], d["Changes"]["Added"], d["Changes"]["Collisions"]
        for i, c in list(K.items()):
            p = c["Transform"]["Position"]
            if c["Name"] == "trash can collision":
                if any(abs(p["X"] - q["X"]) + abs(p["Y"] - q["Y"]) + abs(p["Z"] - q["Z"]) < 0.05 for q in seen):
                    del K[i]
                else:
                    seen.append(p)
        seen = []
        for i, o in list(A.items()):
            n, p = o.get("Name") or "", o["Transform"]["Position"]
            if n == "trash can":
                if any(abs(p["X"] - q["X"]) + abs(p["Y"] - q["Y"]) + abs(p["Z"] - q["Z"]) < 0.05 for q in seen):
                    del A[i]
                    cans += 1
                else:
                    seen.append(p)
            elif n.startswith("walkway C") and " sign " in n and o["Transform"]["Scale"]["Y"] == 1.0:
                # its two plates stand 1.0 m along the module's own y, 46.5 mm either side of it, the gantry's board 45
                f = 0.051 / 0.0465
                y = rot(o["Transform"]["Rotation"])[:, 1] * (1.0 - f)
                for k, v in zip("XYZ", y):
                    p[k] = round(p[k] + float(v), 4) + 0.0
                o["Transform"]["Scale"]["Y"] = round(f, 4)
                signs += 1
    return cans, signs


def key(o, d=(0, 0, 0)):
    """an object by what does not change from one build to the next: its name, its model, its place (0.1 mm)"""
    p = o["Transform"]["Position"]
    return "%s|%s|%d %d %d" % (o.get("Name") or "", o["Mesh"]["Path"].split("\\")[-1][:-5], *(round(p[k] * 1e4) + round(v) for k, v in zip("XYZ", d)))


def unpack(rec):
    """data/r44_fit.json's rows: {project: {key before: (dx, dy, dz) in 0.1 mm}}, {project: {key}} of the occluders to take off"""
    move, off = {}, {}
    for what, out in (("move", move), ("occluders", off)):
        for pr, names in rec[what].items():
            out[pr] = {} if what == "move" else set()
            for nm, rows in names.items():
                for r in rows:
                    k = "%s|%d %d %d" % (nm, *r[:3])
                    if what == "move":
                        out[pr][k] = tuple(r[3:6])
                    else:
                        out[pr].add(k)
    return move, off


def fit(projects, rec):
    move, off = unpack(rec)
    done = {"moved": 0, "there": 0, "occluders": 0}
    for path, d in projects:
        pr = os.path.basename(path)[:-5]
        mv, oc = move.get(pr, {}), off.get(pr, set())
        after = {"%s|%d %d %d" % (k.rsplit("|", 1)[0], *(int(a) + b for a, b in zip(k.rsplit("|", 1)[1].split(), v))) for k, v in mv.items()}
        for o in d["Changes"]["Added"].values():
            if not o.get("Mesh"):
                continue
            k = key(o)
            if k in oc and o.get("Occluder") != OFF:
                o["Occluder"] = dict(OFF)
                done["occluders"] += 1
            if k in mv:
                p = o["Transform"]["Position"]
                for a, v in zip("XYZ", mv[k]):
                    p[a] = round(p[a] + v * 1e-4, 4) + 0.0
                done["moved"] += 1
            elif k in after:
                done["there"] += 1
    return done


def main():
    paths = [a for a in sys.argv[1:] if a.endswith(".ncwe")]
    projects = [(p, json.loads(open(p, "rb").read().decode("utf-8-sig"))) for p in paths]
    rec = json.load(open(os.path.join(HERE, "data", "r44_fit.json"), encoding="utf-8"))
    cans, signs = tidy(projects)
    log = sills(projects)
    partition(projects)
    print("build44_fit: %d slits in the floors closed, %d ways out; %d trash cans stood in another one, %d signs off their boards" % (seams(projects, rec), close(projects), cans, signs))
    print("build44_fit: sills at %d places of %d stops: %s" % (len(log), sum(1 for _ in stops(projects)), ", ".join(
        sorted({"%s / %s (%.2f m)" % (r["lift"], r["stop"], r["open"]) for r in log if r["open"] > DEEP})) or "none deep"))
    done = fit(projects, rec)
    print("build44_fit: %(moved)d objects stepped back (%(there)d stood there already), %(occluders)d occluders off" % done)
    for p, d in projects:
        open(p, "wb").write(compact(d))


if __name__ == "__main__":
    main()
