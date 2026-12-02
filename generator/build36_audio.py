# build36_audio.py (r36; exec'd by build5.py last, just before the shift -- design frame): THE PALACE'S MUSIC, its
# hardware. The owner (2026-12-01): "add mall style hallway audio all throughout the palace with speakers placed in the
# corners and close to roof wire it up to the admin dome so staff can play audio through a youtube web link make sure
# staff can properly manage it and adjust audio and change it for each sector and floor".
#
#   * the speakers: speakers36.py plans them from the palace as built at this point -- every project's wall modules
#     and collision boxes (the palace, the casino, the Sky Port, NCART, the opera, the Christmas tree) -- cp_speaker
#     (models/m_audio.py) on the solid walls of the public halls, walkways, bridges, corridors and stations, every inner
#     corner first, then one every ~12 m, close under the roof (4 m up at most), clear of whatever hangs on the walls;
#     and the opera foyer's eight (its walls are the opera's own meshes, not the modules the planner reads). They go
#     into the lights project (crystal_palace_lights), a folder per sector. The layout keeps each one's place: a
#     player's game plays the palace's music louder near them (client/music.lua).
#   * the audio console: cp_audio_console in the Head Admin Dome, south of the Grand Lift's landing, its operator
#     facing the room; its operator's spot is the layout's audio_console point (E there opens the staff's panel:
#     every floor and sector -- a YouTube link, stop, clear, the volume).
import math as _m36a
import os as _os36a
import sys as _sys36a

_sys36a.path.insert(0, _os36a.path.dirname(_os36a.path.abspath("build36_audio.py")))
import lights24 as _L24a  # noqa: E402
import speakers36 as _S36  # noqa: E402

_log36a = globals().get("_log29") or print


def _sector36a(x, y, z):
    """The sector a design-frame point is in (first match, as the resource's own CrystalPalace.sectorAt)."""
    for s_ in SECTORS:
        if not (s_["z0"] <= z <= s_["z1"]):
            continue
        k_ = s_["kind"]
        if k_ == "box":
            if s_["x0"] <= x <= s_["x1"] and s_["y0"] <= y <= s_["y1"]:
                return s_["id"], s_["name"]
        elif k_ == "cyl":
            if _m36a.hypot(x - s_["x"], y - s_["y"]) <= s_["r"]:
                return s_["id"], s_["name"]
        elif k_ == "obox":
            c_, sn_ = _m36a.cos(_m36a.radians(s_["yaw"])), _m36a.sin(_m36a.radians(s_["yaw"]))
            dx_, dy_ = x - s_["x"], y - s_["y"]
            if abs(dx_ * c_ + dy_ * sn_) <= s_["hx"] and abs(-dx_ * sn_ + dy_ * c_) <= s_["hy"]:
                return s_["id"], s_["name"]
        elif k_ == "ring":
            r_ = _m36a.hypot(x - CX, y - CY)
            if not (s_["r0"] <= r_ <= s_["r1"]):
                continue
            th_ = _m36a.degrees(_m36a.atan2(y - CY, x - CX))
            if th_ < s_["a0"]:
                th_ += 360.0
            if s_["a0"] <= th_ <= s_["a1"]:
                return s_["id"], s_["name"]
    return None


# ------------------------------------------------------------------------------------------- the planner's inputs
_STRUCT36 = set(_L24a.WALL_ASSETS) | {
    "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_floor_a_l600.mesh",
    "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_wall_a_h200_l600.mesh",
    "base\\environment\\architecture\\city_center\\arasaka_tower\\interior\\lobby\\"
    "int_arasaka_tower_lobby_a_wall_a_h800_l300_emissive_side.mesh",
    "base\\environment\\architecture\\common\\int\\int_common_techpanel_a\\int_common_techpanel_a_ceiling_vent_l200_w100_a.mesh",
    _L24a.STRIP,
}
_projects36 = [(n_, globals().get(v_)) for n_, v_ in (("main", "_MAIN_P"), ("casino", "CASINO_P"), ("skyport", "SKYPORT_P"),
                                                      ("ncart", "NCART_P"), ("theater", "THEATER_P"), ("xmas", "XMAS_P"))]
_projects36 = [(n_, p_) for n_, p_ in _projects36 if p_ is not None]
_pl36 = _L24a.Planner(_sector36a, (CX, CY), dict(_priv24))
_nbox36 = 0
_solid36, _glass36, _one36, _decor36 = [], [], [], []
for _pn36, _pp36 in _projects36:
    _bx36 = []
    for _col in _pp36.collisions.values():
        _bx36 += _S36.boxes_of(_col, _pn36)
    _S36.add_boxes(_pl36, _bx36)
    _nbox36 += len(_bx36)
    for _v in _pp36.added.values():
        _m = _v.get("Mesh")
        if not _m:
            continue
        _t = _v["Transform"]
        _q, _sc = _t["Rotation"], _t["Scale"]
        _rec = (_v.get("Name") or "", _m["Path"], (_t["Position"]["X"], _t["Position"]["Y"], _t["Position"]["Z"]),
                (_q["X"], _q["Y"], _q["Z"], _q["W"]), (_sc["X"], _sc["Y"], _sc["Z"]))
        if _m["Path"] in _S36.SOLID_PATHS:
            _solid36.append(_rec)
        elif _m["Path"] in _S36.GLASS_PATHS:
            _glass36.append(_rec)
        elif _S36.one_sided_key(_m["Path"]):
            _one36.append(_rec)
        elif _m["Path"] not in _STRUCT36 and "floor" not in _m["Path"] and "ceiling" not in _m["Path"] and \
                not _m["Path"].startswith("ncwe\\custom\\cp_th_"):
            _decor36.append(_rec[2])
_n036 = len(_pl36.walls)
_pl36.add_wall_meshes(_solid36)
_solid_ids36 = set(id(w_["body"]) for w_ in _pl36.walls[_n036:])
for _w in _S36.add_one_sided(_pl36, _one36):
    _solid_ids36.add(id(_w["body"]))
_pl36.add_wall_meshes(_glass36)
_sp36 = _S36.SpeakerPlanner(_pl36, _solid_ids36, _decor36, log=_log36a)
_spk36, _st36 = _sp36.run()
_log36a("audio: planned from %d collision boxes and %d wall faces (%d solid, %d glass, %d one-sided) of %d projects, %d "
        "other meshes kept clear of: %d speakers (%d in corners, %d along walls) from %d runs and %d corners" % (
            _nbox36, len(_pl36.walls), len(_solid36), len(_glass36), len(_one36), len(_projects36), len(_decor36),
            len(_spk36), _st36["corners"], _st36["walls"], _st36["runs"], _st36["corner ends"]))
for _why, _n in sorted(_st36["skipped"].items(), key=lambda kv_: -kv_[1]):
    _log36a("audio:   skipped %5d  %s" % (_n, _why))

# ---- the opera foyer's speakers (its walls are the opera's meshes): four on the south wall (between its windows, under
# them), four on the north wall (clear of the doors into the stalls and the towers), 3.75 m up, facing the foyer
_TF36 = R30_LAYOUT["theater"]["frame"]
_FX36, _FY0_36, _FY1_36 = 43.6, -63.6, -44.4          # the foyer's inner faces in the opera's frame (models/m_theater.py)
_foy36 = []
for _xs in (-43.0, -21.0, 21.0, 43.0):
    for _yf, _ny in ((_FY0_36, 1.0), (_FY1_36, -1.0)):
        _x, _y = _TF36[0] + _xs, _TF36[1] + _yf + _ny * 0.004
        _foy36.append({"x": _x, "y": _y, "z": _TF36[2] + 3.75, "yaw": _L24a.strip_yaw(0.0, _ny), "sector": "OH",
                       "floor_z": _TF36[2], "kind": "corner" if abs(_xs) > 40 else "wall",
                       "src": "opera foyer %s wall" % ("south" if _ny > 0 else "north")})
# r36: the planner's own in the opera (the lifts' shafts in the towers' lobbies are walls it knows) give way to these
_gone36 = [s_ for s_ in _spk36 if any((s_["x"] - f_["x"]) ** 2 + (s_["y"] - f_["y"]) ** 2 + (s_["z"] - f_["z"]) ** 2 <
                                      (_S36.MIN_GAP + 0.002) ** 2 for f_ in _foy36)]
for s_ in _gone36:
    _spk36.remove(s_)
    _st36["by_sector"][s_["sector"]] -= 1
    _st36["corners" if s_["kind"] == "corner" else "walls"] -= 1
if _gone36:
    _log36a("audio: %d of the planner's speakers within %.0f m of the opera foyer's eight gave way (%s)" % (
        len(_gone36), _S36.MIN_GAP, ", ".join(sorted(set(s_["sector"] for s_ in _gone36)))))
_spk36 += _foy36
_st36["by_sector"]["OH"] = _st36["by_sector"].get("OH", 0) + 8

# ---- placed: the lights project, a folder per sector
SPEAKER36 = custom29("cp_speaker")
_names36 = {}
for s_ in SECTORS:
    _names36.setdefault(s_["id"], s_["name"])
_fold36 = {}
for _s in sorted(_spk36, key=lambda s_: (s_["sector"], round(s_["x"], 2), round(s_["y"], 2), round(s_["z"], 2))):
    _sid = _s["sector"]
    if _sid not in _fold36:
        _fold36[_sid] = LIGHTS_P.folder("CP %s %s - speakers (r36)" % (_sid, _names36.get(_sid, _sid)), "#6FD6FF")
    LIGHTS_P.mesh(SPEAKER36, (_s["x"], _s["y"], _s["z"]), yaw=_s["yaw"], name="palace speaker (%s)" % _s["kind"],
                  folder=_fold36[_sid])

# ---- the audio console in the dome: south of the Grand Lift's landing (its door at y -5003.4), between the lounge and
# the server room's stair; the console's back to the lift, its operator on its south side facing the room (north)
CONSOLE36 = custom29("cp_audio_console")
_cx36, _cy36 = -15001.0, -5012.8
_dome_fold_saved = _MAIN_P.folder_id
_cf36 = _MAIN_P.folder("CP T2 Head Admin Dome - audio console (r36)", "#6FD6FF")
_MAIN_P.mesh(CONSOLE36, (_cx36, _cy36, ADMIN_Z), yaw=0.0, name="dome audio console", folder=_cf36)
_MAIN_P.box((_cx36, _cy36 - 0.005, ADMIN_Z + 0.625), (1.8, 0.81, 1.25), name="dome audio console collision", folder=_cf36)
_MAIN_P.folder_id = _dome_fold_saved
NEW_POINTS["audio_console"] = (_cx36, round(_cy36 - 0.85, 3), ADMIN_Z + 0.05, 0.0)      # the operator, facing it (north)
# the console and its operator's spot are clear: no box of the palace or the Sky Port stands in them but the dome's floor
_cbox36 = _L24a.Box("console", (_cx36, _cy36 - 0.3, ADMIN_Z + 1.0), 0.0, (1.0, 0.95, 0.9))
_hit36 = [b_.name for b_ in _pl36.boxes if not _L24a.NOT_OBSTACLE_RE.search(b_.name) and b_.name != "dome audio console collision"
          and _L24a.boxes_touch(_cbox36, b_, 0.0)]
assert not _hit36, ("the audio console's spot is not clear", _hit36[:6])

R36_LAYOUT = {
    "speakers": [{"x": round(s_["x"], 3), "y": round(s_["y"], 3), "z": round(s_["z"], 3), "yaw": round(s_["yaw"], 2),
                  "sector": s_["sector"], "kind": s_["kind"], "floor_z": round(s_["floor_z"], 3)} for s_ in _spk36],
    "speaker_mesh": SPEAKER36, "console_mesh": CONSOLE36,
    "console": {"x": _cx36, "y": _cy36, "z": ADMIN_Z, "yaw": 0.0, "operator": list(NEW_POINTS["audio_console"])},
    "by_sector": dict(sorted(_st36["by_sector"].items())), "corners": _st36["corners"] + 4,
    "skipped": dict(sorted(_st36["skipped"].items())),
    "planner": {"min_gap": _S36.MIN_GAP, "corner_in": _S36.CORNER_IN, "mount_max": _S36.MOUNT_MAX,
                "below_top": _S36.BELOW_TOP, "min_clear": _S36.MIN_CLEAR},
}
_log36a("audio: %d speakers in %d sector folders of the lights project (the opera foyer's 8 among them); the audio "
        "console in the dome at %.1f %.1f %.1f, its operator's spot the layout's audio_console point" % (
            len(_spk36), len(_fold36), _cx36, _cy36, ADMIN_Z))
