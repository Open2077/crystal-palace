#!/usr/bin/env python3
"""walkmap.py (r45): the palace's walking map -- what people find their way by, where the game itself has none.

    python3 generator/walkmap/walkmap.py --ncwe <NCWE-CE's sources> --dotnet <dotnet 10> --wolvenkit "<WolvenKit's console program>" [--out world/walkmap]

The idea, the zones' first list and the change NCWE needed for it (Open2077/NCWE-CE#13) are glitchbunny0's (issue #7). The steps: a body walks out of every
lift through all seven projects (tests/walk_palace.py): its floors say at which heights there is something to walk on. In a flat box round each of those
levels the map is worked out from every collision of the projects by the game's own measures (Program.cs, NCWE-CE's code: squares of 32.4 m, a person 1.8 m
high and 0.6 m wide, steps up to 0.6 m), what nobody can walk to is dropped, the rest is written as navigation sectors with a streaming block of its own.

Writes crystal_palace_walk.archive, .archive.xl (the game's loader reads the block's path there) and tiles.npz (the map's triangles, for tests/walkmap_test.py).
No project changes: the map lies over them. After a change to any collision run it again."""
import argparse
import glob
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import uuid

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path[:0] = [os.path.join(ROOT, "tests"), os.path.join(ROOT, "generator")]
PROJECT = "5d3b1a52-77f0-4f0e-9a55-3f0c5b1e7a02"           # fixed: the sectors' paths come from it
NAME = "crystal_palace_walk"
MOST = 440.0                                                # a zone's longest side (NCWE takes 600 m)
LEAST = 8.0                                                 # m2: a smaller piece is the top of a table, a planter, a plinth
FLOOR, ROOF = 14880.0, 15480.0                              # every square counts its heights from the same depth


def levels(P):
    """the heights one walks at, from the walk's square metres: [low, high, west, south, east, north]"""
    z = np.sort(np.unique(np.round(P[:, 2], 1)))
    cut = np.split(z, np.where(np.diff(z) > 1.3)[0] + 1)
    out = []
    for band in cut:
        q = P[(P[:, 2] > band[0] - 0.06) & (P[:, 2] < band[-1] + 0.06)]
        out.append([band[0] - 0.6, band[-1] + 0.65, q[:, 0].min() - 6, q[:, 1].min() - 6, q[:, 0].max() + 6, q[:, 1].max() + 6])
    return out


def fingerprint(projects):
    """of every collision of the projects: a map belongs to the world it was worked out from"""
    h = hashlib.sha256()
    for path, project in projects:
        h.update(os.path.basename(path).encode())
        h.update(json.dumps(project["Changes"]["Collisions"], sort_keys=True).encode())
    return h.hexdigest()


def zones(bands):
    for n, (low, high, x0, y0, x1, y1) in enumerate(bands):
        nx, ny = math.ceil((x1 - x0) / MOST), math.ceil((y1 - y0) / MOST)
        for i in range(nx):
            for j in range(ny):
                name = "level %02d at %.0f m, %d.%d" % (n + 1, low, i, j)
                a = (x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)
                b = (x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * (j + 1) / ny)
                yield {"id": "n:" + uuid.uuid5(uuid.NAMESPACE_URL, "crystal-palace/walkmap/" + name).hex, "name": name, "kind": "Rebuild",
                       "low": [round(v, 3) for v in (*a, low)], "high": [round(v, 3) for v in (*b, high)]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for a in ("--ncwe", "--dotnet", "--wolvenkit"):
        ap.add_argument(a, required=True)
    ap.add_argument("--out", default=os.path.join(ROOT, "world", "walkmap"))
    ap.add_argument("--keep", help="a folder for the build and the map's loose files")
    a = ap.parse_args()
    import walk_palace
    paths = sorted(glob.glob(os.path.join(ROOT, "world", "*.ncwe")))
    projects = [(p, json.loads(open(p, "rb").read().decode("utf-8-sig"))) for p in paths]
    _, P, said = walk_palace.walk(projects)
    print(said)
    bands = levels(P)
    for low, high, x0, y0, x1, y1 in bands:
        print("  %.1f .. %.1f  x %.0f..%.0f  y %.0f..%.0f" % (low, high, x0, x1, y0, y1))
    tmp = a.keep or tempfile.mkdtemp(prefix="walkmap_")
    os.makedirs(tmp, exist_ok=True)
    P.astype("<f4").tofile(os.path.join(tmp, "ground.bin"))
    json.dump({"project": PROJECT, "floor": FLOOR, "roof": ROOF, "least": LEAST, "ground": os.path.join(tmp, "ground.bin"), "zones": list(zones(bands))}, open(os.path.join(tmp, "zones.json"), "w"), indent=1)
    src, files = os.path.join(tmp, "build"), os.path.join(tmp, NAME)
    os.makedirs(src, exist_ok=True)
    for f in ("Program.cs", "NavigationExport.csproj"):
        shutil.copy(os.path.join(HERE, f), src)
    feed = open(os.path.join(a.ncwe, "NuGet.Config"), encoding="utf-8").read().replace("vendor/wolvenkit/feed", os.path.abspath(os.path.join(a.ncwe, "vendor", "wolvenkit", "feed")))
    open(os.path.join(src, "NuGet.Config"), "w", encoding="utf-8").write(feed)
    dotnet = a.dotnet.split()
    subprocess.run(dotnet + ["build", "NavigationExport.csproj", "-c", "Release", "-v", "q", "-nologo", "-p:NCWE=" + os.path.abspath(a.ncwe), "-o", "out"], cwd=src, check=True, stdout=subprocess.DEVNULL)
    shutil.rmtree(files, ignore_errors=True)
    r = subprocess.run(dotnet + [os.path.join(src, "out", "NavigationExport.dll"), os.path.join(tmp, "zones.json"), files] + paths, text=True, capture_output=True)
    print("\n".join(ln for ln in r.stdout.strip().split("\n") if "Walk towards polygon center" not in ln))
    if r.returncode:
        sys.exit(r.stderr[-3000:])
    told = json.load(open(os.path.join(files, "tiles.json")))
    os.rename(os.path.join(files, "tiles.json"), os.path.join(tmp, "tiles.json"))
    V, T, K = [], [], []
    for t in told["tiles"]:
        v, n = np.array(t["v"], "<f8").reshape(-1, 3), np.array(t["t"], "<i4").reshape(-1, 6)
        T.append(np.c_[n[:, :3] + sum(len(x) for x in V), n[:, 3:]])
        K.append(np.full(len(n), len(V)))
        V.append(v)
    subprocess.run(a.wolvenkit.split() + ["pack", files, "-o", tmp, "-v", "Minimal"], check=True, stdout=subprocess.DEVNULL)
    os.makedirs(a.out, exist_ok=True)
    shutil.copy(os.path.join(tmp, NAME + ".archive"), os.path.join(a.out, NAME + ".archive"))
    np.savez_compressed(os.path.join(a.out, "tiles.npz"), v=np.concatenate(V).astype("<f4"), t=np.concatenate(T).astype("<i4"), tile=np.concatenate(K).astype("<i4"),
                        key=np.array([[t["x"], t["y"]] for t in told["tiles"]], "<i4"), sectors=np.array([s["low"] + s["high"] for s in told["sectors"]], "<f4"),
                        world=fingerprint(projects), archive=hashlib.sha256(open(os.path.join(a.out, NAME + ".archive"), "rb").read()).hexdigest())
    json.dump({"streaming": {"blocks": [told["block"]]}}, open(os.path.join(a.out, NAME + ".archive.xl"), "w"), indent=2)
    print("%s.archive: %d bytes, block %s" % (NAME, os.path.getsize(os.path.join(a.out, NAME + ".archive")), told["block"]))


if __name__ == "__main__":
    main()
