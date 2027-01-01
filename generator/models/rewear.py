"""rewear (r44): the models that are already in NCWE Studio's library, dressed in real surfaces (wear.py).

  python3 rewear.py <library folder> <out.zip> [--ids ids.json] [--write-ids]

Reads <library>/<id>/{custom.json,geometry.bin,textures}, keeps every model's geometry, glass, glow and pictures, gives the
flat parts a surface of the game and metre UVs, and writes the new models (new ids: made from what is in them) as one zip
for ncwe_library.py. Playing cards, chips, dice, the snakes' skins and the boards' digits have pictures or are tiny: left."""
import json
import os
import re
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wear as W  # noqa: E402
from ncwe_package import Item, write  # noqa: E402

LEAVE = re.compile(r"cp_(card_|chip_|die_|snake_|pool_ball_|cctv_|puck_|board_(strip|state|here)|roulette_ball|dealer_button|studio_bar|scan_|rocket_flame|monitor_wall|snowflake)")
# a model's part that wears one of the palace's own sheets instead: the lifts' shafts, the opera house outside
OWN = {("cp_trim_shaft_78f759", "lift core panel"): "core", ("cp_th_exterior", "th_hull"): "plate_e", ("cp_th_exterior", "th_hull_roof"): "plate_a",
       ("cp_th_exterior", "th_hull_under"): "plate_c", ("cp_th_exterior", "th_hull_band"): "band", ("cp_skyport_cradles", "cr_pier"): "plate_a"}


def read(folder):
    """a library item -> (record, [(material index, P, N, U, I)]) in the game's frame (z up)"""
    rec = json.load(open(os.path.join(folder, "custom.json"), encoding="utf-8-sig"))
    b = open(os.path.join(folder, "geometry.bin"), "rb").read()
    assert b[:4] == b"NCEO", folder
    _v, n = struct.unpack_from("<II", b, 4)
    o, out = 12, []
    for _ in range(n):
        mi, nv, ni = struct.unpack_from("<III", b, o)
        o += 12
        P = np.frombuffer(b, "<f4", nv * 3, o).reshape(-1, 3).astype(float)
        o += nv * 12
        N = np.frombuffer(b, "<f4", nv * 3, o).reshape(-1, 3).astype(float)
        o += nv * 12 + nv * 16
        U = np.frombuffer(b, "<f4", nv * 2, o).reshape(-1, 2).astype(float)
        o += nv * 8
        I = np.frombuffer(b, "<u4", ni, o).reshape(-1, 3).astype(np.int64)
        o += ni * 4
        out.append((mi, np.c_[P[:, 0], -P[:, 2], P[:, 1]], np.c_[N[:, 0], -N[:, 2], N[:, 1]], U, I))
    assert o == len(b), (folder, o, len(b))
    return rec, out


def dress(key, folder):
    rec, subs = read(folder)
    m, wear, tex, log = W._Arrays(), {}, {}, {}
    for mi, P, N, U, I in subs:
        mat = dict(rec["Materials"][mi])
        name = mat["Name"]
        own = OWN.get((key, name))
        s = W.KEEP if mat["Kind"] != "Standard" or mat["BaseColorTexture"] or mat["EmissiveEV"] else W.surface_of(name)
        if own == "core":                                       # one panel of the shaft: 6 x 4 m, the sheet's own size
            lo, hi = P.min(0), P.max(0)                         # (u to the right of whoever looks at it, from either side)
            uv = np.c_[np.where(N[:, 1] > 0, hi[0] - P[:, 0], P[:, 0] - lo[0]) / 6.0, 1.0 - (P[:, 2] - lo[2]) / 4.0]
            side = np.abs(N).argmax(1)
            uv = np.where((side == 1)[:, None], uv, np.c_[P[:, 0] + P[:, 1], -P[:, 2]] / 6.0)
            m.put(name, P, N, uv, I)
            wear[name] = W.K.material("", "Instance", color=(0.1, 0.1, 0.11), rough=0.5, metal=0.3, base=W.sheet_path("core"), params=[("BaseColorScale", "Vector", (1.0, 1.0, 1.0, 1.0))])
        elif own:
            src, uv, J = W.box_uv(P, I, W.SHEETS[W.TONES[own][0]][1])
            m.put(name, P[src], N[src], uv, J)
            wear[name] = W.slot_wear(own)
        elif s == W.KEEP:
            m.put(name, P, N, U, I)
            wear[name] = mat
            for k in ("BaseColorTexture", "RoughnessTexture", "MetalnessTexture", "NormalTexture", "EmissiveTexture"):
                if mat[k]:
                    tex[mat[k]] = os.path.join(folder, "textures", mat[k])
        else:
            c = mat["BaseColor"]
            r, tile = W.instance(s, (c["X"], c["Y"], c["Z"]), mat["Roughness"], mat["Metalness"])
            src, uv, J = W.box_uv(P, I, tile)
            m.put(name, P[src], N[src], uv, J)
            wear[name] = r
        log[name] = own or s
    it = Item(key, m, wear, textures=tex)
    it.record["Warnings"] = []
    return it, log


if __name__ == "__main__":
    lib, out = sys.argv[1:3]
    f = sys.argv[sys.argv.index("--ids") + 1] if "--ids" in sys.argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "ids.json")
    d = json.load(open(f, encoding="utf-8"))
    items, renamed = [], {}
    for key, i in d["meshes"].items():
        if LEAVE.match(key):
            continue
        it, log = dress(key, os.path.join(lib, i))
        if all(v == W.KEEP for v in log.values()):
            continue
        items.append(it)
        renamed[key] = it.id
    print("%d models dressed, %d left as they are; %.1f MB" % (len(items), len(d["meshes"]) - len(items), write(out, items) / 1e6))
    if "--write-ids" in sys.argv:
        d["meshes"].update(renamed)
        json.dump(d, open(f, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print("ids.json: %d new ids" % len(renamed))
    json.dump(renamed, open(os.path.splitext(out)[0] + "_ids.json", "w"), indent=1)
