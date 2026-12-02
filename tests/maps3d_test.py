"""r36: the palace's 3D map -- the pictures (generator/gen_maps.py) and the game's marker (client/maps.lua) agree.

usage: maps3d_test.py <resource dir> <layout.json>
  * station.lua's maps levels carry the 3D view's box and tilt (generator/mapview.py, shifted);
  * every map board's post is drawn on its level's picture where the game's formula puts the board's foot;
  * a level's axis on its floor is where mapview puts it (the picture's middle, 53.5 % down);
  * the pictures: 1400 x 1400 palette PNGs, all nine, each under 400 kB.
"""
import json
import os
import re
import sys

from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "generator"))
import mapview as MV  # noqa: E402

res, layout_path = sys.argv[1], sys.argv[2]
L = json.load(open(layout_path))
SX, SY, SZ = L["shift"]
CX, CY = L["ring_center_design"]
MAPS = L["r29"]["maps"]
fails = 0


def ok(name, cond, detail=None):
    global fails
    if not cond:
        fails += 1
    print("  %s  %s%s" % ("PASS" if cond else "FAIL", name, "" if cond or detail is None else "  -- " + str(detail)))


print("== r36: the palace's 3D map (gen_maps.py's pictures, client/maps.lua's marker)")
lua = open(os.path.join(res, "shared", "station.lua")).read()
rows = re.findall(r'\{ id = "([a-zA-Z]+)", name = "[^"]*", z0 = [-\d.]+, z1 = [-\d.]+, floor = ([-\d.]+), image = "ui/maps/[a-zA-Z]+\.png", '
                  r'tilt = ([-\d.]+),\s*bounds = \{ x0 = ([-\d.]+), y0 = ([-\d.]+), x1 = ([-\d.]+), y1 = ([-\d.]+) \} \}', lua)
lvls = {r_[0]: {"floor": float(r_[1]), "tilt": float(r_[2]), "b": [float(v_) for v_ in r_[3:7]]} for r_ in rows}
bad = []
for lv in MAPS["levels"]:
    vw = MV.view(lv, CX, CY)
    g = lvls.get(lv["id"])
    want = [vw["bounds"][0] + SX, vw["bounds"][1] + SY, vw["bounds"][2] + SX, vw["bounds"][3] + SY]
    if not g or abs(g["tilt"] - vw["tilt"]) > 1e-5 or abs(g["floor"] - (lv["floor"] + SZ)) > 1e-3 or \
            any(abs(a_ - b_) > 2e-3 for a_, b_ in zip(g["b"], want)):
        bad.append((lv["id"], g, want, vw["tilt"]))
ok("station.lua: every level's 3D box and tilt as mapview.py has them (%d levels)" % len(lvls), len(lvls) == len(MAPS["levels"]) and not bad,
   bad[:2])


def to_pic(g, x, y, z):
    """client/maps.lua's toPicture with the height (world coordinates)."""
    b = g["b"]
    yy = y + (z - g["floor"]) * g["tilt"]
    return (x - b[0]) / (b[2] - b[0]) * 100.0, (b[3] - yy) / (b[3] - b[1]) * 100.0


POST = (127, 211, 255)
found, missed, axis_bad, sizes = 0, [], [], {}
for lv in MAPS["levels"]:
    path = os.path.join(res, "ui", "maps", lv["id"] + ".png")
    if not os.path.exists(path):
        missed.append((lv["id"], "no picture"))
        continue
    sizes[lv["id"]] = os.path.getsize(path)
    im = Image.open(path)
    ok_shape = im.size == (MV.PX, MV.PX) and im.mode == "P"
    if not ok_shape:
        missed.append((lv["id"], "picture", im.size, im.mode))
    px_ = im.convert("RGB").load()
    g = lvls.get(lv["id"])
    if not g:
        continue
    ax_, ay_ = to_pic(g, CX + SX, CY + SY, lv["floor"] + SZ)
    if abs(ax_ - 50.0) > 0.01 or abs(ay_ - MV.AXIS_AT * 100.0) > 0.01:
        axis_bad.append((lv["id"], round(ax_, 3), round(ay_, 3)))
    for b_ in MAPS["boards"]:
        if not (lv["z0"] <= b_["z"] <= lv["z1"]):
            continue
        u_, v_ = to_pic(g, b_["x"] + SX, b_["y"] + SY, b_["z"] + SZ)
        cx_, cy_ = u_ / 100.0 * MV.PX, v_ / 100.0 * MV.PX
        hit = False
        for dy_ in range(2, 12):                       # the post rises from the board's foot (up the picture)
            for dx_ in (-1, 0, 1):
                xx, yy = int(round(cx_ + dx_)), int(round(cy_ - dy_))
                if 0 <= xx < MV.PX and 0 <= yy < MV.PX:
                    c_ = px_[xx, yy]
                    if sum((c_[i] - POST[i]) ** 2 for i in range(3)) < 45 ** 2:
                        hit = True
        if hit:
            found += 1
        else:
            missed.append((lv["id"], b_["id"], round(cx_), round(cy_)))
ok("the axis on each level's floor is where mapview puts it (50 %%, %.1f %% down)" % (MV.AXIS_AT * 100), not axis_bad, axis_bad[:3])
total = sum(1 for lv in MAPS["levels"] for b_ in MAPS["boards"] if lv["z0"] <= b_["z"] <= lv["z1"])
ok("every map board's post is on its picture where the game's formula puts the board (%d of %d)" % (found, total),
   total > 20 and found == total, missed[:4])
ok("nine pictures, 1400 x 1400 palette PNGs, each under 400 kB (%s)" % ", ".join("%s %d kB" % (k_, v_ // 1024) for k_, v_ in sizes.items()),
   len(sizes) == len(MAPS["levels"]) == 9 and all(v_ < 400 * 1024 for v_ in sizes.values()) and
   not [m_ for m_ in missed if m_[1] in ("picture", "no picture")])
print("maps3d: %s" % ("ALL PASS" if not fails else "%d FAILED" % fails))
sys.exit(1 if fails else 0)
