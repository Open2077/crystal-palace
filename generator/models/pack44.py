"""pack44 (r44): every model r44 brings, as one zip for the editor's library.

  python3 pack44.py <library folder> <station_parts.npz> <sheets folder> <out.zip>

  - the palace's models made before r44, dressed in real surfaces (rewear.py; read from the library: <library>/<old id>)
  - the five ring hulls round the rooms (m_station.py; the boxes of data/r44_boxes.json, which a world build writes)
  - the belts of screens round the two big rings, the Sky Port's apron, the moving walkways, the card that carries the surface sheets' materials
  - the surface sheets themselves (m_hulltex.py draws them into <sheets folder> when they are not there)
Writes the new ids into ids.json; data/r44_from.json keeps the ids the dressed models were made from, so a second run dresses
the same originals. Then: python3 ../ncwe_library.py out.zip <CustomMeshes> <Materials> on the PC, and a world build. The walls
are made by that build (build44_walls.py), in a zip of their own."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import m_ads  # noqa: E402
import m_apron  # noqa: E402
import m_hulltex  # noqa: E402
import m_station as MS  # noqa: E402
import m_walkway  # noqa: E402
import rewear  # noqa: E402
import wear  # noqa: E402
from meshkit import Material, Mesh  # noqa: E402
from ncwe_package import Item, material, sha_name, write  # noqa: E402

DATA = os.path.join(HERE, "..", "data")


def card():
    """a square metre of every sheet: what is worn by something is exported"""
    m = Mesh("cp_matcard")
    for i, k in enumerate(wear.SHEETS):
        m.add(Material(k, (0.5, 0.5, 0.5)), [(i, 0, 0), (i + 0.9, 0, 0), (i + 0.9, 0, 0.9), (i, 0, 0.9)], [(0, -1, 0)] * 4, [[0, 1, 2], [0, 2, 3]], [(0, 1), (1, 1), (1, 0), (0, 0)])
    return Item("cp_matcard", m, {k: material(k) for k in wear.SHEETS})


def slots_of(m):
    return {k.split("\0")[0]: wear.slot_wear(k.split("\0")[0]) for k in m.parts}


def sheets(folder):
    """the pictures' files, drawn when one is missing or is not the one data/r44_sheets.json names"""
    f = os.path.join(DATA, "r44_sheets.json")
    have = json.load(open(f)) if os.path.exists(f) else {}
    out = []
    for key in m_hulltex.SHEETS:
        names = have.get(key) or {}
        files = {t: os.path.join(folder, "%s_%s.png" % (key, t)) for t in names}
        if not names or any(not os.path.exists(p) or sha_name(p) != names[t] for t, p in files.items()):
            m_hulltex.draw(folder, keys=(key,))
            names = json.load(open(f))[key]
            files = {t: os.path.join(folder, "%s_%s.png" % (key, t)) for t in names}
        out += list(files.values())
    return out


def main():
    lib, parts, folder, out = sys.argv[1:5]
    q = os.path.join(HERE, "ids.json")
    ids = json.load(open(q, encoding="utf-8"))
    f = os.path.join(DATA, "r44_from.json")
    src = json.load(open(f)) if os.path.exists(f) else {}
    items = []
    for key, i in ids["meshes"].items():
        if rewear.LEAVE.match(key) or key.startswith(("cp_hull_", "cp_walkway_", "cp_matcard", "cp_skyport_apron", "cp_ads_band")):
            continue
        it, log = rewear.dress(key, os.path.join(lib, src.get(key, i)))
        if all(v == wear.KEEP for v in log.values()):
            continue
        src.setdefault(key, i)
        items.append(it)
    n = len(items)
    sys.argv = [sys.argv[0], parts, os.devnull]
    items += MS.main()
    for m in (m_apron.build(), m_ads.build()):
        items.append(Item(m.name, m, slots_of(m)))
    items += [card()] + m_walkway.items()
    ids["meshes"].update({it.key: it.id for it in items})
    json.dump(ids, open(q, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(src, open(f, "w"), indent=1)
    pics = sheets(folder)
    size = write(out, items, pics)
    print("pack44: %d models dressed, %d new ones, %d pictures of %d sheets: %.1f MB" % (n, len(items) - n, len(pics), len(wear.SHEETS), size / 1e6))


if __name__ == "__main__":
    main()
