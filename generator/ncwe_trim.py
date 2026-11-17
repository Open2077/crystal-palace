"""Make an NCWE project file smaller without changing what it is (r20).

NCWE Studio refuses a project file over 64 MiB ("change-set limit"). Studio writes every property of every record,
also the ones at their default value; it reads a missing property as that default. Two levels:

  1  the Outliner's entries (one per object: its folder, plus Color null, Order 0, Label null, Hidden false,
     Locked false, IsEmpty false): only the folder is kept when the rest is at the default (about 82 bytes an entry,
     85k entries in r18);
  2  also the records' own null / 0 properties: an added mesh's StreamingDistance, MeshEdit, Template and Occluder
     when null, a collision's AttachedTo null and CookedSector 0, an element's NativePopulationId 0 and Template null.

Only a value equal to the default of its type is dropped (null, false, 0 -- never "" or [], which read back as null).
Checked on r18 (66,730,490 -> 54,562,675 bytes): Studio opened the level-2 file with the same 60,689 meshes, 4,456
elements, 20,009 collisions and 118 folders, and its open77 export held the same 101 files as world 1.0.17's (every
SHA-1 in the archive's index the same; only the files' timestamps and the index CRC differ), the same .xl byte for byte.
"""
import json
import sys

OUTLINER_DEFAULTS = (("Color", None), ("Order", 0), ("Label", None), ("Hidden", False), ("Locked", False),
                     ("IsEmpty", False))
RECORD_DEFAULTS = {
    "Added": (("StreamingDistance", None), ("MeshEdit", None), ("Template", None), ("Occluder", None)),
    "Collisions": (("AttachedTo", None), ("CookedSector", 0)),
    "Elements": (("NativePopulationId", 0), ("Template", None)),
}


def _is_default(v, dv):
    if dv is None:
        return v is None
    return type(v) is type(dv) and v == dv


def trim(d, level=1):
    """Drop default-valued properties in place; returns {what: count}."""
    out = {}
    ch = d["Changes"]
    n = 0
    for e in ch.get("Outliner", {}).get("Entries", {}).values():
        for k, dv in OUTLINER_DEFAULTS:
            if k in e and _is_default(e[k], dv):
                del e[k]
                n += 1
    out["outliner"] = n
    if level >= 2:
        for sec, fields in RECORD_DEFAULTS.items():
            n = 0
            for o in ch.get(sec, {}).values():
                for k, dv in fields:
                    if k in o and _is_default(o[k], dv):
                        del o[k]
                        n += 1
            out[sec.lower()] = n
    return out


def compact(d):
    return json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


if __name__ == "__main__":
    src, dst, level = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1
    with open(src, "rb") as f:
        raw = f.read()
    d = json.loads(raw)
    res = trim(d, level)
    data = compact(d)
    with open(dst, "wb") as f:
        f.write(data)
    print("trim level %d: %s; %d -> %d bytes (%.2f MiB, %.2f MiB under 64)" % (
        level, res, len(raw), len(data), len(data) / 1048576.0, 64 - len(data) / 1048576.0))
