# build374.py (r37.4; exec'd by build5.py after build373.py -- design frame): THE OWNER'S r37.4 LIST (2026-12-02).
#
#   "only a few tvs in admin dome are showing fix i want em all to show keep the performance low keep the res low"
#       A. The monitoring office's wall: a picture on each of its 94 sector screens (models/m_monitors.py: one model, one
#          material, one 2048 x 2048 sheet of 256 x 144 pictures -- the sector's id, name, plan, people, readings), 6 mm
#          in front of each screen's face. The six CCTV screens keep their camera pictures (m_cctv.py), no longer mirrored.
#   The Sky Studio (build373.py B, models/m_studio.py) is larger (12.0 x 7.6 m) and rises (client/studio.lua,
#   server/studio.lua); its screens face the room.
import sys as _s374

_s374.path.insert(0, "models")
import m_monitors as _MON374  # noqa: E402

_mo374 = R15_LAYOUT["monitoring"]
_wall374 = [s_ for s_ in _mo374["screens"] if not str(s_["id"]).startswith("CCTV")]
assert len(_wall374) == 94, len(_wall374)
assert abs(_mo374["r"] - MO_R) < 1e-6, (_mo374["r"], MO_R)
_fd374 = _MAIN_P.folder("CP T2 Monitoring office - the wall's pictures (r37.4)", "#4FA3FF")
_MAIN_P.mesh(custom29("cp_monitor_wall_pics"), (CX, CY, _MON374.ORIGIN_Z), yaw=0.0, name="monitoring wall pictures",
             folder=_fd374)
R374_LAYOUT = {"monitor_pics": {"screens": len(_wall374), "mesh": "cp_monitor_wall_pics", "origin": [CX, CY, _MON374.ORIGIN_Z],
                                "proud": _MON374.PROUD, "tile": [_MON374.TILE_W, _MON374.TILE_H], "sheet": _MON374.SHEET}}
print("build374: A. the monitoring wall's pictures: %d sector screens on one model (%d x %d tiles on a %d sheet), "
      "the 6 CCTV screens keep theirs" % (len(_wall374), _MON374.TILE_W, _MON374.TILE_H, _MON374.SHEET))
