#!/usr/bin/env python3
"""build44_seats.py (r44): SOFAS, ARMCHAIRS AND CINEMA SEATS TO SIT ON, AND EVERY SITTER WHERE THE SEAT IS.

    python3 build44_seats.py <layout.json> <project.ncwe> [<project.ncwe> ...] --into <skyport.ncwe>

A player (2026-12-31): "Fix sofa seating alignment / clipping". The game anchors a sitting posture on the floor under the
seat's FRONT EDGE (data/r44_seats.json: measured over the 20,795 seats its own people sit on); ours stood at the models'
middles or a hand in front of them, so bodies sat inside the backs. Every seat's anchor is at its front edge now: the
benches (build373.py), the stools, the studio's armchairs, the opera, the casino (their scripts' settings) -- and the sofas,
armchairs and cinema seats of the whole palace are places to sit too (the layout's r44.sofas). Their solid boxes, which
filled the place a sitter sits in, become the back and, under the seat, the seat (as r37.3 did with the benches).

A step of its own, after fix_seats.py and fix_placement.py: those turn and move the seats last. The seats' lower boxes go to
the Sky Port's project (--into): the main one is close to Studio's 64 MiB. Idempotent: a seat whose box is split is left."""
import copy
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEAT = json.load(open(os.path.join(HERE, "data", "r44_seats.json")))
SOFAS = ("neokitsch_sofa_a.mesh", "neokitsch_sofa_b.mesh", "rich_asian_sofa_a.mesh", "bar_lounge_chair_a.mesh", "cinema_seat.mesh")
KIND = {k: i + 1 for i, k in enumerate(SOFAS)}
# armchairs that stand at a card table or a bar belong to it (crystal_palace_games seats people there; the bar serves them)
NOT = ("table chair", "bar chair", "sportsbook chair")
SPLIT = " seat collision (r44)"


def compact(d):
    return json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def yaw_of(t):
    q = t.get("Rotation") or {}
    if abs(q.get("X", 0.0)) > 1e-4 or abs(q.get("Y", 0.0)) > 1e-4:
        return None
    return math.degrees(2.0 * math.atan2(q.get("Z", 0.0), q.get("W", 1.0)))


def main():
    a = sys.argv[1:]
    into = a.pop(a.index("--into") + 1)
    a.remove("--into")
    layout_path, paths = a[0], a[1:]
    if into not in paths:
        paths.append(into)
    docs = [(p, json.loads(open(p, "rb").read().decode("utf-8-sig"))) for p in paths]
    target = next(d for p, d in docs if p == into)["Changes"]
    layout = json.load(open(layout_path))
    sx, sy, sz = layout["shift"]
    # a folder for the seats' boxes in the target project
    folders = target["Outliner"]["Folders"]
    fid = next((k for k, f in folders.items() if f["Name"] == "CP r44 Seats under the sitters"), None)
    if fid is None:
        fid = "f:" + hashlib.md5(b"CP r44 Seats under the sitters").hexdigest()
        folders[fid] = {**copy.deepcopy(next(iter(folders.values()))), "Id": fid, "Name": "CP r44 Seats under the sitters", "Parent": None, "Color": "#B08850",
                        "Order": max([f.get("Order", 0) for f in folders.values()] + [0]) + 1}
    found, split, bare, left = [], 0, {}, 0
    for path, doc in docs:
        ch = doc["Changes"]
        cells = {}
        for cid, c in ch["Collisions"].items():
            n = c.get("Name") or ""
            if ("sofa collision" in n or "chair collision" in n or "cinema seat collision" in n) and SPLIT not in n:
                q = c["Transform"]["Position"]
                cells.setdefault((int(q["X"] // 2), int(q["Y"] // 2)), []).append(cid)
        for o in list(ch["Added"].values()):
            mesh = ((o.get("Mesh") or {}).get("Path") or "").split("\\")[-1]
            if mesh not in KIND or any(w in (o.get("Name") or "") for w in NOT):
                continue
            t = o["Transform"]
            yaw = yaw_of(t)
            s = t.get("Scale") or {}
            if yaw is None or any(abs(s.get(k, 1.0) - 1.0) > 0.02 for k in "XYZ"):
                continue
            x, y, z = (t["Position"][k] for k in "XYZ")
            found.append([round(x - sx, 3), round(y - sy, 3), round(z - sz, 3), round(yaw % 360.0, 1) % 360.0, KIND[mesh]])
            bx, by, bz = SEAT[mesh]["box"]
            # the solid box that stands on it
            hit = None
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    for cid in cells.get((int(x // 2) + i, int(y // 2) + j), ()):
                        c = ch["Collisions"].get(cid)
                        if c is None:
                            continue
                        q = c["Transform"]["Position"]
                        if math.hypot(q["X"] - x, q["Y"] - y) < 0.30 and 0.0 < q["Z"] - z < 0.8:
                            hit = cid
            if hit is None:
                bare[o["Name"]] = bare.get(o["Name"], 0) + 1
                continue
            c = ch["Collisions"][hit]
            along = len(bx) == 2                            # (a sofa's back runs along x, the armchair's along y)
            cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            for k, (i0, i1, h) in enumerate(((0, 1, bz[0]), (1, 2, bz[1]))):
                u = (bx[0], bx[1]) if along else (bx[i0], bx[i1])
                v = (by[i0], by[i1]) if along else (by[0], by[1])
                mx, my = (u[0] + u[1]) / 2.0, (v[0] + v[1]) / 2.0
                n = copy.deepcopy(c)
                n["Transform"]["Position"] = {"X": round(x + mx * cs - my * sn, 4), "Y": round(y + mx * sn + my * cs, 4), "Z": round(z + h / 2.0, 4)}
                n["Transform"]["Rotation"] = copy.deepcopy(t["Rotation"])
                half = {"X": round((u[1] - u[0]) / 2.0, 4), "Y": round((v[1] - v[0]) / 2.0, 4), "Z": round(h / 2.0, 4)}
                n["Shapes"][0]["Size"] = dict(half)
                n["Shapes"][0]["HalfExtents"] = dict(half)
                if k == 0:
                    ch["Collisions"][hit] = n               # the back keeps the box's name and place
                    continue
                n["Name"] = n["Name"].replace(" collision", SPLIT)
                n["Id"] = "c:" + hashlib.md5(("seat %s %.3f %.3f %.3f" % (mesh, x, y, z)).encode()).hexdigest()
                assert n["Id"] not in target["Collisions"], ("two seats in one place", o["Name"], x, y, z)
                target["Collisions"][n["Id"]] = n
                target["Outliner"]["Entries"][n["Id"]] = {"Folder": fid}
            split += 1
    found.sort()
    assert len(found) > 2500 and split > 2400, (len(found), split)
    layout.setdefault("r44", {})["sofas"] = {"kinds": [{"mesh": k, "at": SEAT[k]["at"], "face": SEAT[k]["face"], "name": SEAT[k]["name"]} for k in SOFAS], "list": found,
                                             "split": split, "bare": sum(bare.values())}
    with open(layout_path, "w") as f:
        json.dump(layout, f, indent=1)
    for path, doc in docs:
        b = compact(doc)
        open(path, "wb").write(b)
        print("seats: %-32s %.2f MiB" % (os.path.basename(path), len(b) / 1048576.0), flush=True)
    print("seats: %d sofas, armchairs and cinema seats to sit on (%d places); %d solid boxes split into back and seat, %d had none %s" % (
        len(found), sum(len(SEAT[SOFAS[s[4] - 1]]["at"]) for s in found), split, sum(bare.values()), dict(sorted(bare.items())[:6])))


if __name__ == "__main__":
    main()
