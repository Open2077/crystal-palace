"""Draw the Crystal Palace's map from a build's layout: one picture a level (every sector and its name, the lifts, the
walkways and bridges, NCART's entrances, the map boards), and docs/MAP.md with the sectors of each level.

usage: gen_maps.py <layout.json> <resource dir> <docs dir>
  <resource dir>/ui/maps/<level>.png   what the game shows (client/maps.lua, ui/map.rml): 1400 x 1400, a palette PNG
  <docs dir>/maps/<level>.png          the same pictures for the docs
  <docs dir>/MAP.md                    the map: each level's picture and its sectors, NCART's stations, the boards
Everything in the layout is in the design frame; the pictures cover layout["r29"]["maps"]["bounds"] (+y up), so the
game turns a world point into the picture with the shift taken off.
"""
import json
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle, Wedge   # noqa: E402
import matplotlib.patheffects as pe                                # noqa: E402

layout_path, res_dir, docs_dir = sys.argv[1:4]
L = json.load(open(layout_path))
CX, CY = L["ring_center_design"]
MAPS = L["r29"]["maps"]
NC = L["r29"].get("ncart") or {}
B = MAPS["bounds"]
PX = 1400
BG, INK, MUTED = "#06101C", "#F2F6F8", "#9AA6B4"
FILL = {"walk": "#C9D3DC", "lift": "#FFD34D", "staff": "#7A2E3A", "room": "#1E5A78", "ncart": "#E8B04A", "deck": "#2B6E62"}
STAFF_GUARDS = {"staff", "vip", "residences", "crew", "dome"}
LINE_COLOR = {l_["id"]: l_["color"] for l_ in NC.get("lines", [])}
os.makedirs(os.path.join(res_dir, "ui", "maps"), exist_ok=True)
os.makedirs(os.path.join(docs_dir, "maps"), exist_ok=True)


def kind_of(s):
    sid = s["id"]
    if sid in ("C0", "C6", "WL"):
        return "lift"
    if sid.startswith(("NCE", "NCH")):                # r29b: NCH = the Penthouse Line's station halls
        return "ncart"
    if sid.startswith(("NCS", "NCR")):
        return None                                   # the platforms and the hidden car are not on the public map
    if s.get("guard") in STAFF_GUARDS or sid in ("MT", "LB", "T2", "T2M", "T2S", "CQ") or sid.startswith(("SR", "SL", "SP")):
        return "staff"
    if sid.startswith("C") and sid not in ("CN", "CQ"):
        return "walk"
    if sid in ("T1",):
        return "deck"
    return "room"


def area_of(s):
    k = s["kind"]
    if k == "box":
        return abs(s["x1"] - s["x0"]) * abs(s["y1"] - s["y0"])
    if k == "cyl":
        return math.pi * s["r"] ** 2
    if k == "obox":
        return 4.0 * s["hx"] * s["hy"]
    return math.radians(s["a1"] - s["a0"]) * (s["r1"] ** 2 - s["r0"] ** 2) / 2.0


def centre_of(s):
    k = s["kind"]
    if k == "box":
        return (s["x0"] + s["x1"]) / 2.0, (s["y0"] + s["y1"]) / 2.0
    if k in ("cyl", "obox"):
        return s["x"], s["y"]
    am = math.radians((s["a0"] + s["a1"]) / 2.0)
    rm = (s["r0"] + s["r1"]) / 2.0
    return CX + rm * math.cos(am), CY + rm * math.sin(am)


def patch_of(s, fc, ec, lw, alpha):
    k = s["kind"]
    if k == "box":
        return Rectangle((min(s["x0"], s["x1"]), min(s["y0"], s["y1"])), abs(s["x1"] - s["x0"]), abs(s["y1"] - s["y0"]),
                         facecolor=fc, edgecolor=ec, linewidth=lw, alpha=alpha)
    if k == "cyl":
        return Circle((s["x"], s["y"]), s["r"], facecolor=fc, edgecolor=ec, linewidth=lw, alpha=alpha)
    if k == "obox":
        c, n = math.cos(math.radians(s["yaw"])), math.sin(math.radians(s["yaw"]))
        pts = []
        for sx_, sy_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            lx, ly = sx_ * s["hx"], sy_ * s["hy"]
            pts.append((s["x"] + lx * c - ly * n, s["y"] + lx * n + ly * c))
        return Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, linewidth=lw, alpha=alpha)
    return Wedge((CX, CY), s["r1"], s["a0"], s["a1"], width=s["r1"] - s["r0"], facecolor=fc, edgecolor=ec, linewidth=lw,
                 alpha=alpha)


def wrap(text, n=16):
    out, line = [], ""
    for w_ in text.split():
        if line and len(line) + 1 + len(w_) > n:
            out.append(line)
            line = w_
        else:
            line = (line + " " + w_).strip()
    if line:
        out.append(line)
    return "\n".join(out[:3])


def draw_level(lv):
    B = lv.get("bounds") or MAPS["bounds"]
    zoom = (B[2] - B[0]) / 1040.0                     # the labels and marks scale with the level's picture
    fig = plt.figure(figsize=(PX / 100.0, PX / 100.0), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor(BG)
    fig.patch.set_facecolor(BG)
    ax.set_xlim(B[0], B[2])
    ax.set_ylim(B[1], B[3])
    ax.set_aspect("equal")
    ax.axis("off")
    # the rings' outlines for orientation
    for r_ in (33.0, 224.0, 230.0, 264.6, 295.0, 412.0, 437.0):
        ax.add_patch(Circle((CX, CY), r_, fill=False, edgecolor="#1B2A3D", linewidth=0.8))
    secs = []
    seen = set()
    for s in L["sectors"]:
        k = kind_of(s)
        if k is None or s["z1"] < lv["z0"] or s["z0"] > lv["z1"]:
            continue
        key = (s["id"], s["kind"], round(centre_of(s)[0], 1), round(centre_of(s)[1], 1))
        if key in seen:
            continue
        seen.add(key)
        secs.append((area_of(s), s, k))
    secs.sort(key=lambda t: -t[0])
    labels = {}
    for a_, s, k in secs:
        fc = FILL[k]
        alpha = 0.92 if k in ("walk", "lift", "ncart") else 0.55
        if k == "ncart":
            st = next((t for t in NC.get("stations", []) if "NCE" + t["id"][2:] == s["id"]), None)
            fc = LINE_COLOR.get(st["line"], fc) if st else fc
        ax.add_patch(patch_of(s, fc, "#DDE6EE" if k != "walk" else "#8A97A5", 0.6, alpha))
        if k in ("lift", "ncart"):
            continue
        labels.setdefault(s["id"], (a_, s, k))
    # labels: the bigger first; a name once per sector id
    halo = [pe.withStroke(linewidth=2.6, foreground=BG)]
    for sid, (a_, s, k) in sorted(labels.items(), key=lambda kv: -kv[1][0]):
        x, y = centre_of(s)
        name = s.get("name") or sid
        if k == "walk" and s["kind"] == "box":
            # a walkway's name beside it, along it (the strip itself is too thin to hold it)
            along_y = abs(s["y1"] - s["y0"]) > abs(s["x1"] - s["x0"])
            mid_far = 0.55
            if along_y:
                y = s["y0"] + (s["y1"] - s["y0"]) * (mid_far if abs(s["y1"] - CY) > abs(s["y0"] - CY) else 1 - mid_far)
                x = max(s["x0"], s["x1"]) + 9.0 * zoom
                rot = 90
            else:
                x = s["x0"] + (s["x1"] - s["x0"]) * (mid_far if abs(s["x1"] - CX) > abs(s["x0"] - CX) else 1 - mid_far)
                y = max(s["y0"], s["y1"]) + 9.0 * zoom
                rot = 0
            ax.text(x, y, "%s  %s" % (sid, name), color="#DDE6EE", fontsize=9.5, ha="center", va="center", rotation=rot,
                    fontweight="bold", path_effects=halo)
            continue
        # the text: the id, and the name -- its part in brackets when it has one (Penthouse 21 (Arasaka Noir): Arasaka
        # Noir) -- wrapped to fit; the size: what fits the sector's box (its two sides as the picture shows them)
        ppm = PX / (B[2] - B[0])
        if s["kind"] == "ring":
            w1 = math.radians(s["a1"] - s["a0"]) * (s["r0"] + s["r1"]) / 2.0 * ppm
            w2 = (s["r1"] - s["r0"]) * ppm
        elif s["kind"] == "box":
            w1, w2 = abs(s["x1"] - s["x0"]) * ppm, abs(s["y1"] - s["y0"]) * ppm
        elif s["kind"] == "obox":
            w1, w2 = 2 * s["hx"] * ppm, 2 * s["hy"] * ppm
        else:
            w1 = w2 = 1.6 * s["r"] * ppm
        wide, high = max(w1, w2), min(w1, w2)
        short = name.split(" (")[-1].rstrip(")") if "(" in name and name.endswith(")") else name
        txt = sid if wide < 40 else "%s\n%s" % (sid, wrap(short, max(8, min(22, int(wide / 9.0)))))
        lines = txt.split("\n")
        longest = max(len(l_) for l_ in lines)
        fs = min(13.0, (wide * 0.92) / (0.80 * longest), (high * 0.92) / (1.75 * len(lines)) if high > 0 else 13.0)
        if fs < 5.0 and len(lines) > 1:
            txt, lines = sid, [sid]
            fs = min(13.0, (wide * 0.92) / (0.80 * len(sid)), high * 0.92 / 1.75)
        fs = max(4.5, fs)
        ax.text(x, y, txt, color=INK, fontsize=fs, ha="center", va="center", linespacing=1.05, path_effects=halo)
    # the lifts
    for s in L["sectors"]:
        if s["id"] in ("C0", "C6", "WL") and not (s["z1"] < lv["z0"] or s["z0"] > lv["z1"]):
            x, y = centre_of(s)
            ax.text(x, y + 9.0 * zoom if s["id"] == "C6" else (y - 9.0 * zoom if s["id"] == "WL" else y), {"C0": "GRAND LIFT", "C6": "NORTH LIFT",
                    "WL": "WEST LIFT"}[s["id"]], color="#FFD34D", fontsize=8.5, ha="center", va="center", fontweight="bold")
    # NCART's entrances on this level
    for st in NC.get("stations", []):
        e = st.get("entrance") or {}
        dp = e.get("door_pos")
        if not dp or not (lv["z0"] <= dp[2] <= lv["z1"]):
            continue
        c_ = LINE_COLOR.get(st["line"], "#E8B04A")
        ax.add_patch(Circle((dp[0], dp[1]), 4.2 * zoom, facecolor=c_, edgecolor=INK, linewidth=1.2))
        ax.text(dp[0], dp[1], "N", color="#06101C", fontsize=8, ha="center", va="center", fontweight="bold")
        ox, oy = dp[0] - CX, dp[1] - CY
        rr = math.hypot(ox, oy) or 1.0
        ax.text(dp[0] - ox / rr * 30.0 * zoom, dp[1] - oy / rr * 30.0 * zoom, "NCART\n" + st["name"], color=c_, fontsize=8, ha="center",
                va="center", fontweight="bold", path_effects=[pe.withStroke(linewidth=2.4, foreground=BG)])
    # the map boards
    for b_ in MAPS["boards"]:
        if lv["z0"] <= b_["z"] <= lv["z1"]:
            ax.add_patch(Rectangle((b_["x"] - 2.2 * zoom, b_["y"] - 2.2 * zoom), 4.4 * zoom, 4.4 * zoom, facecolor="#7FD3FF", edgecolor=INK, linewidth=0.8))
    # title, legend, north
    ax.text(B[0] + 14 * zoom, B[3] - 16 * zoom, "CRYSTAL PALACE", color=INK, fontsize=26, ha="left", va="top", fontweight="bold")
    ax.text(B[0] + 14 * zoom, B[3] - 50 * zoom, lv["name"].upper(), color="#E8B04A", fontsize=18, ha="left", va="top")
    leg = [("walk", "walkways and bridges"), ("room", "public areas"), ("staff", "staff only"), ("lift", "lifts")]
    for i, (k, t) in enumerate(leg):
        yy = B[1] + (26 + i * 19) * zoom
        ax.add_patch(Rectangle((B[0] + 14 * zoom, yy - 5 * zoom), 12 * zoom, 10 * zoom, facecolor=FILL[k], edgecolor=INK, linewidth=0.5))
        ax.text(B[0] + 32 * zoom, yy, t, color=MUTED, fontsize=11, va="center")
    ax.add_patch(Circle((B[0] + 20 * zoom, B[1] + (26 + 4 * 19) * zoom), 5 * zoom, facecolor="#E8B04A", edgecolor=INK, linewidth=0.8))
    ax.text(B[0] + 32 * zoom, B[1] + (26 + 4 * 19) * zoom, "NCART entrance (the line's colour)", color=MUTED, fontsize=11, va="center")
    ax.add_patch(Rectangle((B[0] + 15 * zoom, B[1] + (26 + 5 * 19 - 5) * zoom), 10 * zoom, 10 * zoom, facecolor="#7FD3FF", edgecolor=INK, linewidth=0.5))
    ax.text(B[0] + 32 * zoom, B[1] + (26 + 5 * 19) * zoom, "map board", color=MUTED, fontsize=11, va="center")
    ax.annotate("", xy=(B[2] - 30 * zoom, B[3] - 20 * zoom), xytext=(B[2] - 30 * zoom, B[3] - 60 * zoom),
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=2))
    ax.text(B[2] - 30 * zoom, B[3] - 70 * zoom, "N", color=INK, fontsize=14, ha="center", va="top", fontweight="bold")
    out = []
    for base in (os.path.join(res_dir, "ui", "maps"), os.path.join(docs_dir, "maps")):
        path = os.path.join(base, lv["id"] + ".png")
        fig.savefig(path, dpi=100, facecolor=BG)
        out.append(path)
    plt.close(fig)
    # a palette PNG: a fraction of the size for the game's download
    try:
        from PIL import Image
        for path in out:
            im = Image.open(path).convert("RGB").quantize(colors=96, method=Image.Quantize.MEDIANCUT)
            im.save(path, optimize=True)
    except ImportError:
        pass
    return [s for _, s, _ in secs], out


md = ["# Crystal Palace: the map", "",
      "One picture a level, drawn from this build's layout by `generator/gen_maps.py`: every sector with its id and name,",
      "the walkways and bridges, the lifts, NCART's entrances (in their line's colour) and the palace's map boards. In the",
      "game the same pictures open at a map board (or NCART's route maps on the platforms) with **E**, or anywhere on the",
      "station with `/palacemap`; a marker shows where you are. North (+y) is up.", ""]
for lv in MAPS["levels"]:
    secs, paths = draw_level(lv)
    md.append("## %s" % lv["name"])
    md.append("")
    md.append("![%s](maps/%s.png)" % (lv["name"], lv["id"]))
    md.append("")
    md.append("| Id | Area | Notes |")
    md.append("|---|---|---|")
    done = set()
    for s in sorted(secs, key=lambda s_: s_["id"]):
        if s["id"] in done:
            continue
        done.add(s["id"])
        note = "staff only" if kind_of(s) == "staff" else ("NCART entrance" if s["id"].startswith("NCE") else ("NCART station hall" if s["id"].startswith("NCH") else ""))
        md.append("| %s | %s | %s |" % (s["id"], s.get("name") or "", note))
    nb = [b_ for b_ in MAPS["boards"] if lv["z0"] <= b_["z"] <= lv["z1"]]
    if nb:
        md.append("")
        md.append("Map boards here: " + ", ".join("%s (%s)" % (b_["id"], b_["where"]) for b_ in nb) + ".")
    md.append("")
    print("map: %s: %d sectors -> %s" % (lv["id"], len(secs), ", ".join(paths)))
if NC.get("lines"):
    md.append("## NCART")
    md.append("")
    md.append("| Line | Stations (in the trains' order) |")
    md.append("|---|---|")
    stn = {s_["id"]: s_ for s_ in NC["stations"]}
    for l_ in NC["lines"]:
        md.append("| %s | %s |" % (l_["name"], ", ".join("%s %s" % (sid, stn[sid]["name"]) for sid in l_["stations"])))
    md.append("")
    md.append("The four lines are joined by the train elevator by the main lifts: from a station of one line to a station of")
    md.append("another, the ride goes round to the line's junction, under its south walkway to the elevator, up or down, and")
    md.append("out along the other line.")
    md.append("")
open(os.path.join(docs_dir, "MAP.md"), "w").write("\n".join(md) + "\n")
print("map: %d levels, MAP.md written" % len(MAPS["levels"]))
