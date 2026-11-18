# build24.py (exec'd by build5.py after build23.py, before the shift -- design frame): r24, the accent strips.
#
# The owner (2026-11-18): "add some accent and strip lights throughout the palace" -- per-area colours, on the floor
# edges and on the bars, counters and stairs (with the railings and glass edges), a subtle glow.
#
# lights24.py plans them from the palace as built at this point -- the wall and glass modules every builder lays and
# every collision box of both projects -- and they go into a world project of their own, crystal_palace_lights: NCWE
# Studio opens projects of at most 64 MiB and the palace is at 61, so the strips (about 4 MiB) make a third package the
# server preloads. Nothing in the palace's project or the casino's changes.
#   floor edges  a line at the foot of the walls and glass of the halls, walkways, bridges, promenades and corridors,
#                stopping at doorways and at whatever stands against the wall; none inside the hotel's rooms and
#                suites or in the mansions
#   counters     a line under the lip of every bar, back-bar, food and service counter and reception desk, on each
#                face open to the room, and a small glow in front of it (one per ~10 m on the long bars)
#   stairs       every step's nosing: the mansions', the server room's, the cinema's aisles, the pools' steps
#   railings     the top of every railing and glass balustrade
# Colours by area (lights24.AREA, THEME for the mansions), the font's dim and mid looks (a subtle glow).
import json as _j24
import math as _m24
import os as _os24
import sys as _sys24

_sys24.path.insert(0, _os24.path.dirname(_os24.path.abspath("build24.py")))
import lights24 as _L24  # noqa: E402

p = _MAIN_P
R24_LAYOUT = {}


def _sector24(x, y, z):
    """The sector a design-frame point is in (first match, as the resource's own sector test)."""
    for s_ in SECTORS:
        if not (s_["z0"] <= z <= s_["z1"]):
            continue
        k_ = s_["kind"]
        if k_ == "box":
            if s_["x0"] <= x <= s_["x1"] and s_["y0"] <= y <= s_["y1"]:
                return s_["id"], s_["name"]
        elif k_ == "cyl":
            if _m24.hypot(x - s_["x"], y - s_["y"]) <= s_["r"]:
                return s_["id"], s_["name"]
        elif k_ == "ring":
            r_ = _m24.hypot(x - CX, y - CY)
            if not (s_["r0"] <= r_ <= s_["r1"]):
                continue
            th_ = _m24.degrees(_m24.atan2(y - CY, x - CX))
            while th_ < s_["a0"]:
                th_ += 360.0
            while th_ >= s_["a0"] + 360.0:
                th_ -= 360.0
            if th_ <= s_["a1"]:
                return s_["id"], s_["name"]
    return None


def _walls24(prj):
    out = []
    for v_ in prj.added.values():
        m_ = v_.get("Mesh")
        if not m_ or m_["Path"] not in _L24.WALL_ASSETS:
            continue
        t_ = v_["Transform"]
        q_, s_ = t_["Rotation"], t_["Scale"]
        out.append((v_.get("Name") or "", m_["Path"], (t_["Position"]["X"], t_["Position"]["Y"], t_["Position"]["Z"]),
                    (q_["X"], q_["Y"], q_["Z"], q_["W"]), (s_["X"], s_["Y"], s_["Z"])))
    return out


# the hotel's rooms and suites are private: only their corridors are lit
_priv24 = {w_["id"]: (HOTEL_LAYOUT["rows"]["in"][1], HOTEL_LAYOUT["rows"]["out"][0]) for w_ in HOTEL_LAYOUT["wings"]}
_priv24[HOTEL_LAYOUT["suites"]["sector"]] = (HOTEL_LAYOUT["suites"]["r_max"], R_OUT + 1.5)
# and the crew quarters' cabins (build20_ringl: the corridor between the cabins' front walls at r 421 and 425)
_priv24["CQ"] = (421.0, 425.0)
_pl24 = _L24.Planner(_sector24, (CX, CY), _priv24)
_pl24.add_collisions(list(_MAIN_P.collisions.values()), "main")
_pl24.add_collisions(list(CASINO_P.collisions.values()), "casino")
_pl24.add_wall_meshes(_walls24(_MAIN_P) + _walls24(CASINO_P))


def _treads24(prj):
    out = []
    for v_ in prj.added.values():
        m_ = v_.get("Mesh")
        if not m_ or m_["Path"] not in _L24.TREAD_ASSETS or not _L24.TREAD_RE.search(v_.get("Name") or ""):
            continue
        t_ = v_["Transform"]
        q_, s_ = t_["Rotation"], t_["Scale"]
        out.append((v_.get("Name") or "", m_["Path"], (t_["Position"]["X"], t_["Position"]["Y"], t_["Position"]["Z"]),
                    (q_["X"], q_["Y"], q_["Z"], q_["W"]), (s_["X"], s_["Y"], s_["Z"])))
    return out


_pl24.add_treads(_treads24(_MAIN_P) + _treads24(CASINO_P))


def _counters24(prj):
    out = []
    for v_ in prj.added.values():
        m_ = v_.get("Mesh")
        if not m_ or m_["Path"] not in _L24.COUNTER_ASSETS:
            continue
        t_ = v_["Transform"]
        q_, s_ = t_["Rotation"], t_["Scale"]
        out.append((v_.get("Name") or "", m_["Path"], (t_["Position"]["X"], t_["Position"]["Y"], t_["Position"]["Z"]),
                    (q_["X"], q_["Y"], q_["Z"], q_["W"]), (s_["X"], s_["Y"], s_["Z"])))
    return out


_pl24.add_counter_meshes(_counters24(_MAIN_P) + _counters24(CASINO_P))
_strips24, _lights24, _stats24 = _pl24.run()
print("build24: planned from %d collision boxes (%d floors), %d wall faces and %d counter meshes: %d strips (%.0f m: "
      "floor edges %d, counters %d, stairs %d, railings %d), %d lights" % (
          len(_pl24.boxes), len(_pl24.floors), len(_pl24.walls), len(_pl24.counter_meshes), len(_strips24),
          sum(s_["length"] for s_ in _strips24),
          _stats24["floor edges"], _stats24["counters"], _stats24["stairs"], _stats24["railings"], len(_lights24)))
for _why, _n in sorted(_stats24["skipped"].items()):
    print("build24:   skipped %5d  %s" % (_n, _why))

# ------------------------------------------------------------------------------------------- the lights project
_lights_path = _os24.path.join(_os24.path.dirname(_os24.path.abspath(dst)),
                               _os24.path.splitext(_os24.path.basename(dst))[0] + "_lights.ncwe")
_skel24 = {"SchemaVersion": 1, "Id": "5b1c0f6e-24a1-4c7d-9e3b-1d2f3a4b5c24", "Name": "Crystal Palace - Accent Lights",
           "ArchiveProfile": _MAIN_P.d.get("ArchiveProfile", "vanilla-content-v1"), "Sources": {},
           "Changes": {"Modified": {}, "Added": {}, "Roads": {}, "Elements": {}, "Collisions": {},
                       "Outliner": {"Folders": {}, "Entries": {}}, "Traffic": {}, "CrowdProfiles": {}, "Elevators": {},
                       "Terrain": {}, "Materials": {}, "Notes": {}, "NavZones": {}, "NavTiles": {}}}
with open(_lights_path, "w") as _f24:
    _j24.dump(_skel24, _f24)
LIGHTS_P = Project(_lights_path)
_names24 = {}
for s_ in SECTORS:
    _names24.setdefault(s_["id"], s_["name"])
_FOLDER_COL24 = {"cyan": "#40E6FF", "ice": "#73A6FF", "blue": "#3366FF", "gold": "#FF9926", "warm": "#FFD973",
                 "magenta": "#FF40CC", "violet": "#994DFF", "teal": "#33FFCC", "green": "#4DE659", "red": "#FF2620"}
_fold24 = {}


def _folder24(sid, colour):
    if sid not in _fold24:
        _fold24[sid] = LIGHTS_P.folder("CP %s %s - accent lights (r24)" % (sid, _names24.get(sid, sid)),
                                       _FOLDER_COL24[colour])
    return _fold24[sid]


_order24 = {"floor edges": 0, "counters": 1, "stairs": 2, "railings": 3}
for s_ in sorted(_strips24, key=lambda s_: (s_["sector"], _order24[s_["kind"]])):
    LIGHTS_P.mesh(_L24.STRIP, (s_["x"], s_["y"], s_["z"]), yaw=s_["yaw"], pitch=s_["pitch"], roll=s_["roll"],
                  scale=(s_["length"] / _L24.STRIP_L, 1.0, 1.0), app=s_["look"], name=s_["name"],
                  folder=_folder24(s_["sector"], s_["colour"]))
for l_ in _lights24:
    LIGHTS_P.light((l_["x"], l_["y"], l_["z"]), l_["intensity"], l_["radius"], color=l_["rgb"], name=l_["name"],
                   folder=_folder24(l_["sector"], l_["colour"]))
R24_LAYOUT = {"file": _os24.path.basename(_lights_path), "mesh": _L24.STRIP, "looks": dict(_L24.LOOK),
              "areas": {k_: v_ for k_, v_ in _L24.AREA.items() if v_}, "themes": dict(_L24.THEME),
              "strips": len(_strips24), "lights": len(_lights24),
              "metres": round(sum(s_["length"] for s_ in _strips24), 1),
              "by_kind": {k_: _stats24[k_] for k_ in ("floor edges", "counters", "stairs", "railings")},
              "by_colour": dict(sorted(_stats24["by_colour"].items())),
              "by_area": {k_: dict(sorted(v_.items())) for k_, v_ in sorted(_stats24["by_area"].items())},
              "private_corridors": {k_: list(v_) for k_, v_ in _priv24.items()}}
print("build24: the lights project: %d strips in %d area folders, %d lights" % (len(_strips24), len(_fold24),
                                                                               len(_lights24)))
p = _MAIN_P
