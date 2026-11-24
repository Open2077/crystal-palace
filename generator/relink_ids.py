"""Keep a project that a build did not change: point the layout at its committed copy's object IDs.

The generator gives every object a new random ID each build. A round that changes only some projects re-exports only
those; the projects it did not change stay as committed (and as shipped), and this maps every object ID the new layout
records from such a project onto the committed copy's ID for the same object -- the same object being the one with
exactly the same content (everything but its ID). Every unchanged project must match its committed copy object for
object, or nothing is written.

usage: relink_ids.py <layout.json> <new project.ncwe> <committed project.ncwe> [<new> <committed> ...]
       (the layout is rewritten in place; a line per project and the number of IDs relinked are printed)
"""
import json
import re
import sys

ID = re.compile(r"^[aecfl]:[0-9a-f]{32}$")


def load(p):
    return json.loads(open(p, "rb").read().decode("utf-8-sig"))


def sig(o):
    o = dict(o)
    o.pop("Id", None)
    me = o.get("MeshEdit")
    if isinstance(me, dict):
        me = dict(me)
        me.pop("Id", None)
        o["MeshEdit"] = me
    return json.dumps(o, sort_keys=True)


def id_map(new, old, label):
    out = {}
    for table in ("Added", "Elements", "Collisions"):
        a, b = new["Changes"][table], old["Changes"][table]
        if len(a) != len(b):
            sys.exit("%s: %s has %d objects, its committed copy %d: not the same project" % (label, table, len(a), len(b)))
        sa, sb = {}, {}
        for k, o in a.items():
            sa.setdefault(sig(o), []).append(k)
        for k, o in b.items():
            sb.setdefault(sig(o), []).append(k)
        if set(sa) != set(sb) or any(len(sa[s]) != len(sb[s]) for s in sa):
            bad = [s for s in set(sa) ^ set(sb)][:2]
            sys.exit("%s: %s differs from its committed copy beyond the IDs (e.g. %s)" % (label, table, [s[:160] for s in bad]))
        for s, ks in sa.items():
            for k_new, k_old in zip(sorted(ks), sorted(sb[s])):
                out[k_new] = k_old
    return out


def main(argv):
    layout_path, pairs = argv[1], argv[2:]
    if len(pairs) % 2 or not pairs:
        sys.exit(__doc__)
    layout = json.load(open(layout_path))
    maps = {}
    for i in range(0, len(pairs), 2):
        m = id_map(load(pairs[i]), load(pairs[i + 1]), pairs[i + 1])
        maps.update(m)
        print("relink: %s: %d objects, each matched to its committed copy" % (pairs[i + 1], len(m)))
    n = {"relinked": 0}

    def walk(x):
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items()}
        if isinstance(x, list):
            return [walk(v) for v in x]
        if isinstance(x, str) and ID.match(x) and x in maps:
            n["relinked"] += 1
            return maps[x]
        return x

    layout = walk(layout)
    with open(layout_path, "w") as f:
        json.dump(layout, f, indent=1)
    print("relink: %d ID(s) in %s now name the committed projects' objects" % (n["relinked"], layout_path))


if __name__ == "__main__":
    main(sys.argv)
