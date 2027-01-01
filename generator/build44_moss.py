#!/usr/bin/env python3
"""build44_moss.py (r44): sphagnum moss all round the Terrarium -- a step of a world build, after the walls.

    python3 build44_moss.py <models.zip> --layout <layout.json> --into <skyport.ncwe>

The server owner (2026-12-31): "add moss all around the terrarium to". models/m_moss.py makes the shapes (the gardens' floor bay by
bay, the living walls); this hangs them up, strews the game's own tufts of moss over them (near the walk and low on the wall, where
people look closely) and plants the troughs with the game's ferns and philodendrons. All of it goes into the Sky Port's project, as
the designed walls do: the main one is close to Studio's 64 MiB. Nothing of it is solid: one walks on the floor under it, a hand's
breadth in moss. The layout's r44.moss says what was put where (the tests measure it)."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "models")]
import m_moss as MM  # noqa: E402
import ncwe_package as PK  # noqa: E402
from ncwe_builder import fnv1a64, transform  # noqa: E402

V = "base\\environment\\vegetation\\"
TUFT = (V + "furniture\\moss\\moss_pieces_a.mesh", V + "furniture\\moss\\moss_pieces_b.mesh")
FERNS = ((V + "jungle\\fern_grass\\fern_grass_a.mesh", 1.9, 3.1), (V + "jungle\\fern_grass\\fern_grass_b.mesh", 1.7, 2.8), (V + "jungle\\philodendron\\philodendron_low_cluster.mesh", 0.75, 1.1),
         (V + "jungle\\fern_grass\\fern_grass_b.mesh", 2.2, 3.4), (V + "jungle\\philodendron\\philodendron_low.mesh", 0.8, 1.2))
GRILLE, SPEAKER = 0.09, 0.05                                # what stays clear round them


def garden(L):
    w = L["r23"]["wildlife"]
    ob = w["map"]["obstacles"]
    ways = [s["points"] for s in w["snakes"]] + [s["points"] for s in w["iguanas"]]
    trunks = [o[:3] for o in ob if "trunk" in o[3] or "xate" in o[3]]
    things = [o[:3] for o in ob if o[0] > MM.T0 and any(k in o[3] for k in ("trash", "tv pole", "lamp"))]
    return MM.Garden(w["map"]["ponds"], ways, trunks, things)


def on_the_wall(d, P0, floor):
    """what hangs on the outer wall: bay -> rectangles (x0, x1, z0, z1) of the grilles and of the speakers, read off the projects"""
    grilles, speakers = {}, {}
    for o in d:
        n = o.get("Name") or ""
        g, s = n.startswith("terrarium outer wall") and ("grille" in n or n.endswith("vent")), n.startswith("palace speaker")
        if not g and not s:
            continue
        t = o["Transform"]
        p = np.array([t["Position"][k] for k in "XYZ"]) - (*P0, floor)
        r = math.hypot(p[0], p[1])
        th = math.degrees(math.atan2(p[1], p[0]))
        if not (434.0 < r < 438.5 and MM.T0 - 0.05 <= th <= MM.T1 + 0.05 and 0 < p[2] < 22):
            continue
        k = min(MM.BAYS - 1, max(0, int((th - MM.T0) / MM.DT)))
        a = math.radians(MM.T0 + MM.DT * (k + 0.5))
        x = float(p[:2] @ (-math.sin(a), math.cos(a)))
        if g:
            if p[2] < 1.0:
                continue                                    # (the return grilles sit in the bare foot of the wall)
            w = t["Scale"]["X"]                             # (a grating's pivot is its right end, its foot)
            grilles.setdefault(k, []).append((x - w / 2, p[2], w, 1.0 * t["Scale"]["Z"]))
        else:
            speakers.setdefault(k, []).append((x - 0.13 - SPEAKER, x + 0.13 + SPEAKER, p[2] - 0.35 - SPEAKER, p[2] + 0.09 + SPEAKER))
    return grilles, speakers


def main():
    a = sys.argv[1:]
    zip_ = a[0]
    lay, into = a[a.index("--layout") + 1], a[a.index("--into") + 1]
    L = json.load(open(lay, encoding="utf-8"))
    D = json.loads(open(into, "rb").read().decode("utf-8-sig"))
    here = os.path.dirname(os.path.abspath(into))
    C = (L["station_center_design"][0] + L["shift"][0], L["station_center_design"][1] + L["shift"][1])
    floor = L["r23"]["wildlife"]["floor"] + L["shift"][2]
    g = garden(L)
    caps = json.load(open(os.path.join(HERE, "data", "r44_moss.json")))["caps"]
    up, items = [], {}
    folder = next((i for i, f in D["Changes"]["Outliner"]["Folders"].items() if f.get("Name") == "CP r44 Station"), None)

    def add(name, path, tr):
        oid = "a:" + PK.hashlib.md5(("moss %d %s" % (len(up), name)).encode()).hexdigest()
        assert oid not in D["Changes"]["Added"], name
        D["Changes"]["Added"][oid] = {"Id": oid, "Name": name, "Mesh": {"Hash": fnv1a64(path), "Path": path, "Appearance": "default"}, "Transform": tr, "NodeReference": "", "Template": None,
                                      "Replaces": [], "Materials": [], "Occluder": None, "StreamingDistance": None, "MeshEdit": None}
        if folder:
            D["Changes"]["Outliner"]["Entries"][oid] = {"Folder": folder}
        up.append(oid)

    def model(name, m, pos, yaw):
        it = MM.item(m)
        items[it.id] = it
        add(name, it.path, transform((C[0] + pos[0], C[1] + pos[1], floor + pos[2]), yaw=yaw))
        return it

    # ---- the gardens' floor
    counts = {"ground": 0, "wall": 0, "tufts": 0, "ferns": 0, "rocks": len(caps)}
    floors = []
    for k in range(MM.BAYS):
        lo, hi = MM.T0 + MM.DT * k, MM.T0 + MM.DT * (k + 1)
        mine = [c for c in caps if lo <= math.degrees(math.atan2(c["y"], c["x"])) < hi]
        m = MM.ground(k, g, mine)
        floors.append((m, (*MM.ring((lo + hi) / 2, MM.WALK), 0.0), (lo + hi) / 2 + 90.0))
        model("terrarium moss ground", *floors[-1])
        counts["ground"] += 1

    # ---- the living walls
    near = [o for p in sorted(os.listdir(here)) if p.endswith(".ncwe") and p != os.path.basename(into) and ("lights" in p or p == os.path.basename(lay).replace(".layout.json", ".ncwe"))
            for o in json.loads(open(os.path.join(here, p), "rb").read().decode("utf-8-sig"))["Changes"]["Added"].values() if (o.get("Name") or "").startswith(("terrarium outer wall", "palace speaker"))]
    grilles, speakers = on_the_wall(near, C, floor)
    assert sum(map(len, grilles.values())) == 9 and sum(map(len, speakers.values())) == 15, (grilles, speakers)
    SIGNS = {8: (0.45, MM.HALF), 9: (-MM.HALF, -0.60)}
    rng, turn = MM.Rng(77), 0
    high = [MM.wall_high(v) for v in range(4)]

    def plant(feet, pos, yaw):
        t, n = np.array([math.cos(math.radians(yaw)), math.sin(math.radians(yaw))]), np.array([-math.sin(math.radians(yaw)), math.cos(math.radians(yaw))])
        for x, y, z in feet:
            p, s0, s1 = FERNS[int(rng(0, len(FERNS) - 1e-6))]
            q = np.array(pos[:2]) + x * t + y * n
            add("terrarium moss fern", p, transform((C[0] + q[0], C[1] + q[1], floor + z), yaw=rng(-180, 180), scale=rng(s0, s1)))
            counts["ferns"] += 1

    def tufts(m, pos, yaw, flat=False):
        """the game's tufts where the model has room for them: on a wall, or flat on the ground"""
        t, n = np.array([math.cos(math.radians(yaw)), math.sin(math.radians(yaw))]), np.array([-math.sin(math.radians(yaw)), math.cos(math.radians(yaw))])
        for x, y, z, s in m.tufts:
            q = np.array(pos[:2]) + x * t + y * n
            add("terrarium moss tuft", TUFT[int(rng(0, 1.999))], transform((C[0] + q[0], C[1] + q[1], floor + z), yaw=rng(-180, 180) if flat else yaw, pitch=90.0 + rng(-6, 6) if flat else 0.0,
                                                                           roll=rng(-4, 4) if flat else rng(-180, 180), scale=s))
            counts["tufts"] += 1
    for k in range(MM.BAYS):
        th = MM.T0 + MM.DT * (k + 0.5)
        pos, yaw, wild = (*MM.ring(th, MM.WALL_R), 0.0), th + 90.0, k in (14, 15)
        holes = [(x - w / 2 - GRILLE, x + w / 2 + GRILLE, z - GRILLE, z + h + GRILLE) for x, z, w, h in grilles.get(k, [])]
        m, feet = MM.wall_low(k, holes, speakers.get(k, []), joint=k != 15, wild=wild)
        model("terrarium moss wall", m, pos, yaw)
        plant(feet, pos, yaw)
        tufts(m, pos, yaw)
        counts["wall"] += 1
        if not wild:
            if k in SIGNS:
                m, feet = MM.wall_high(k - 8, sign=SIGNS[k])
            else:
                m, feet = high[turn % 4]
                turn += 1
            model("terrarium moss wall", m, pos, yaw)
            plant(feet, pos, yaw)
            tufts(m, pos, yaw)
            counts["wall"] += 1
    m, feet = MM.wall_end((-4.31, 4.31), 8.75, [], [])
    pos, yaw = (*MM.ring(MM.T1, MM.WALK), 0.0), MM.T1 + 180.0
    model("terrarium moss wall", m, pos, yaw)
    plant(feet, pos, yaw)
    counts["wall"] += 1
    tufts(m, pos, yaw)
    for m, pos, yaw in floors:
        tufts(m, pos, yaw, flat=True)

    its = sorted(items.values(), key=lambda it: it.id)
    size = PK.write(zip_, its)
    L.setdefault("r44", {})["moss"] = dict(counts, models={it.key: it.id for it in its}, bays=MM.BAYS, troughs=[MM.Z_T1, MM.Z_T2], field=[MM.Z_LOW, MM.Z_TOP], triangles=sum(it.record["Triangles"] for it in its))
    json.dump(L, open(lay, "w", encoding="utf-8"), indent=1)
    b = json.dumps(D, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    open(into, "wb").write(b)
    print("moss: %d models (%d vertices, %d triangles, %.1f MB zipped), %d things put up" % (len(its), sum(i.record["Vertices"] for i in its), sum(i.record["Triangles"] for i in its), size / 1e6, len(up)), counts,
          "-> %s %.2f MiB" % (os.path.basename(into), len(b) / 1048576.0))


if __name__ == "__main__":
    main()
