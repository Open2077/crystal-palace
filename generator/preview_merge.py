"""preview_merge (r30): one NCWE project that shows the whole palace at once, for looking at in NCWE Studio.

Studio opens one project at a time, and the palace is several (the world, the casino, the lights, the sky port, NCART,
Christmas, the opera house). This merges what they place -- their meshes and entities (Added), lights and other elements
(Elements) and the lifts (Elevators) -- into one project. The collisions are left out (they are invisible, and with them
the file would pass the 64 MiB Studio opens), and so is the outliner, except the folders of the projects named with
--folders (each kept entry must still name something in the merged project).

The result is for viewing only: it is not exported or deployed, and saving it would make a project that has no
collisions. Its name says so.

  python3 preview_merge.py OUT.ncwe --name "Crystal Palace r30 preview (view only - do not save)" \
      --id 30b7e0a1-6c3d-4f5e-8a9b-0c1d2e3f4a30 --folders crystal_palace_theater.ncwe  P1.ncwe P2.ncwe ...
"""
import argparse
import json
import os
import sys

STUDIO_LIMIT = 64 * 1024 * 1024        # Studio refuses a bigger project file
KEYS = ("Modified", "Added", "Roads", "Elements", "Collisions", "Outliner", "Traffic", "CrowdProfiles", "Elevators",
        "Terrain", "Materials", "Notes", "NavZones", "NavTiles")
MERGED = ("Added", "Elements", "Elevators")


def log(*a):
    print("[preview_merge]", *a, flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("projects", nargs="+")
    ap.add_argument("--name", required=True)
    ap.add_argument("--id", required=True)
    ap.add_argument("--folders", action="append", default=[], help="a project (file name) whose outliner folders are kept")
    ap.add_argument("--slim", action="store_true", help="r41: leave out what Studio fills in by itself (a mesh's empty "
                    "NodeReference, Replaces and Materials, an element's null properties): the palace passed 64 MiB without it")
    a = ap.parse_args(argv)
    if "view only" not in a.name:
        sys.exit("the name must say 'view only' (this project has no collisions and must not be saved)")
    merged = {k: {} for k in KEYS}
    sources = {}
    owner = {}
    outliner_from = []
    for p in a.projects:
        d = json.load(open(p))
        ch = d["Changes"]
        counts = {}
        for k in MERGED:
            for i, v in ch.get(k, {}).items():
                if i in owner:
                    sys.exit("%s: %s %s is also in %s" % (p, k, i, owner[i]))
                owner[i] = os.path.basename(p)
                merged[k][i] = v
            counts[k] = len(ch.get(k, {}))
        skipped = {k: len(v) for k, v in ch.items() if k not in MERGED and k != "Outliner" and v}
        sources.update(d.get("Sources") or {})
        if os.path.basename(p) in a.folders:
            outliner_from.append(ch.get("Outliner") or {})
        log("%-32s %s  left out: %s" % (os.path.basename(p), counts, skipped or "-"))
    missing = set(a.folders) - {os.path.basename(p) for p in a.projects}
    if missing:
        sys.exit("--folders names projects not merged: %s" % sorted(missing))
    folders, entries = {}, {}
    for o in outliner_from:
        kept = {i: e for i, e in (o.get("Entries") or {}).items() if i in owner}
        used = {e.get("Folder") for e in kept.values()}
        for fid, f in (o.get("Folders") or {}).items():
            if fid in used:
                folders[fid] = f
        entries.update({i: e for i, e in kept.items() if e.get("Folder") in folders})
    merged["Outliner"] = {"Folders": folders, "Entries": entries}
    if a.slim:
        def _no_nulls(o):
            if isinstance(o, dict):
                return {k: _no_nulls(v) for k, v in o.items() if v is not None}
            if isinstance(o, list):
                return [_no_nulls(v) for v in o]
            return o
        slim = {}
        for i, v in merged["Added"].items():
            v = dict(v)
            for k, empty in (("NodeReference", ""), ("Replaces", []), ("Materials", [])):
                if v.get(k) == empty:
                    del v[k]
            slim[i] = v
        merged["Added"] = slim
        merged["Elements"] = _no_nulls(merged["Elements"])
    proj = {"SchemaVersion": 1, "Id": a.id, "Name": a.name, "ArchiveProfile": "vanilla-content-v1",
            "Sources": sources, "Changes": merged}
    s = json.dumps(proj, separators=(",", ":"))
    size = len(s.encode("utf-8"))
    log("merged: added %d elements %d elevators %d | outliner folders %d entries %d | %d bytes (%.2f MiB of %.0f)"
        % (len(merged["Added"]), len(merged["Elements"]), len(merged["Elevators"]), len(folders), len(entries),
           size, size / 1048576.0, STUDIO_LIMIT / 1048576.0))
    if size >= STUDIO_LIMIT:
        sys.exit("too big for Studio: %d bytes (limit %d)" % (size, STUDIO_LIMIT))
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(s)
    log("wrote", a.out)


if __name__ == "__main__":
    main()
