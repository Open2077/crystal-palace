"""pack45 (r45): every model r45 brings, as one zip for the editor's library.

  python3 pack45.py <out.zip> [<reels' pictures folder>]

  - what is pressed and held at the tables (m_plates.py), the slot machines' reels (m_reels.py), the security consoles' monitors (m_vanta.py),
    the rocket's lamps (m_rocket.py), what the city's billboards hang in (m_adframes.py)
Writes the new ids into ids.json. Then: python3 ../ncwe_library.py out.zip <CustomMeshes> <Materials> on the PC, and a world build."""
import hashlib
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import m_adframes  # noqa: E402
import m_plates  # noqa: E402
import m_reels  # noqa: E402
import m_rocket  # noqa: E402
import m_vanta  # noqa: E402
from ncwe_package import Item, material, write  # noqa: E402

# how bright a lit part is (the game's exposure value), by the start of its slot's name
GLOW = [("reel_win", 5.0), ("reel_", 3.0), ("reels_sign", 3.8), ("reels_tube", 4.6), ("reels_pays", 2.6), ("cp_plate_", 1.6), ("aim_", 4.5),
        ("cp_aim_ring", 4.5), ("cp_hand_ring", 4.0), ("ship_lamp_red", 8.0), ("ship_lamp_white", 7.0), ("vanta_screen", 3.4), ("vanta_strip", 4.0), ("vanta_keys", 2.0),
        ("ad_glow", 2.6)]


def item(mesh, folder):
    """a meshkit mesh as the editor's item: every slot a standard material, its picture a file of its own"""
    wear, files = {}, {}
    for name, m in mesh.mats.items():
        t = {}
        if m.texture:
            f = os.path.join(folder, hashlib.sha256(m.texture).hexdigest()[:20] + ".png")
            if not os.path.exists(f):
                open(f, "wb").write(m.texture)
            n = name + ".png"
            files[n] = f
            t["d"] = n
            if m.emissive_map:
                t["e"] = n
        ev = next((v for k, v in GLOW if name.startswith(k)), 4.0) if m.emissive else 0.0
        wear[name] = material(name, color=m.color, rough=m.rough, metal=m.metal, emissive=m.emissive, ev=ev, textures=t, double=m.double)
    return Item(mesh.name, mesh, wear, textures=files)


def main():
    out = sys.argv[1]
    folder = tempfile.mkdtemp()
    pics = sys.argv[2] if len(sys.argv) > 2 else os.path.join(folder, "reels")
    models = dict(m_plates.build_all())
    models.update(m_reels.build_all(pics))
    models.update({k: f() for k, f in m_rocket.MODELS.items() if k.startswith("cp_ship_lamp")})
    models.update(m_vanta.build_all())
    models.update(m_adframes.build_all())
    items = [item(m, folder) for m in models.values()]
    q = os.path.join(HERE, "ids.json")
    ids = json.load(open(q, encoding="utf-8"))
    ids["meshes"].update({it.key: it.id for it in items})
    json.dump(ids, open(q, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    size = write(out, items)
    print("pack45: %d models, %.1f MB" % (len(items), size / 1e6))


if __name__ == "__main__":
    main()
