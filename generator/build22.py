# build22.py (exec'd by build5.py after build21_clouds.py, before the shift -- design frame): r22.
#
# The owner (2026-11-17): "the clouds need to be closer togethor put more togethor also make vip areas in the casinos
# with the clouds as the roof also fix cloud nine door and door way being right againts the window ... fix the elevators
# buttons outside the elevators getting covered on almost every floor of the crystal palace and the admin dome floor has
# cut off floor parts that need filled also the resident mansions staircase are cutoff at the top leaving players where
# they can fall threw the floor fix ensure quality control everywhere".
#
# Most of r22 is where the thing is built: the lifts' portals (build12), the common lifts' door posts (build7), the
# landings' trash cans (build16_decor), the dome's landing strips (build5_new, build12), the mansions' stairs (build13,
# build14_staff), Cloud Nine's doorway and the club's stage (build5), the cloud roofs (build22_clouds_lib, build21_clouds,
# build20_casino's zone_salon). Here, once everything stands:
#   A. the VIP rooms: a sector each (guard "vip": crystal_palace walks a player without the permission back out to the
#      aisle) and a glass door in each way in (D709..D711, the palace's project like D706..D708) that opens for VIP only
#   B. the undersides' rims: a turned-over floor tile (an underside, a ceiling: 2,000 of them) keeps its 10 cm slab on
#      its top side, and 186 of them, 3 cm under a floor, stood 7 cm up through it: dark ridges across the dome's floor,
#      the walkways, the bridges, the lift plinth, the mansions' top steps (r21's "cut off floor parts"). Every one is
#      thinned to 1.5 cm, its face where it was.
import math as _m22

R22_LAYOUT = {}
R22_LOG = []


def _log22(line):
    R22_LOG.append(line)
    print("build22:", line)


# =============================================================================================== A. the VIP rooms
p = _MAIN_P
VIP_GUARD = "vip"
VIP_SECTORS = {"PLATINUM ROOM": ("VP", "Platinum Room (VIP)"), "HIGH LIMIT": ("VH", "High Limit (VIP)"),
               "PRIVATE SALON": ("VS", "Private Salon (VIP)")}
assert sorted(r_["title"] for r_ in VIP_ROOMS) == sorted(VIP_SECTORS), [r_["title"] for r_ in VIP_ROOMS]
_w2c = next(i for i, s_ in enumerate(SECTORS) if s_["id"] == "W2C")
_vip_secs = []
for _room in VIP_ROOMS:
    _sid, _sname = VIP_SECTORS[_room["title"]]
    _g0, _g1, _r_glass, _r_pil = _room["glass"]
    _m = _room["m"]
    # where a player without the permission is walked to: the aisle's far side in front of the door, facing the hub
    _ox, _oy = P(_m, C_AISLE[0] + 0.6)
    _vip_secs.append(dict(id=_sid, name=_sname, kind="ring", a0=round(_g0, 4), a1=round(_g1, 4), r0=round(_r_glass + 0.45, 3),
                          r1=C_RO + 1.0, z0=C_F - 2.0, z1=C_F + C_H + 1.0, guard=VIP_GUARD,
                          out=[round(_ox, 3), round(_oy, 3), C_F + 0.05, round(_m + 90.0, 3)]))
for _k, _s in enumerate(_vip_secs):           # first match wins: before the casino's own sector
    SECTORS.insert(_w2c + _k, _s)
# the monitoring wall is full (100 screens): the casino's screen shows its VIP rooms too (as the club's shows Cloud Nine)
_mo22 = R15_LAYOUT["monitoring"]
_cs = next(s_ for s_ in _mo22["screens"] if s_["id"] == "W2C")
_csx, _csy = P(_cs["th"], MO_R - 0.04)
_cs_gone = [k for k, o in p.added.items() if (o.get("Name") or "").startswith("monitoring label ") and
            _m22.hypot(obj_pos(o)[0] - _csx, obj_pos(o)[1] - _csy) < 0.6 and
            min(abs(obj_pos(o)[2] - (_cs["z"] - 0.115)), abs(obj_pos(o)[2] - (_cs["z"] - 0.2))) < 0.002]
assert 3 <= len(_cs_gone) <= 30, ("the W2C screen's labels", len(_cs_gone))
for _k in _cs_gone:
    p.delete(_k)
p.folder("CP T2 Monitoring office", "#4FA3FF")
plate_text("W2C VIP", _csx, _csy, _cs["z"] - 0.115, _cs["th"] + 90.0, scale=0.34, app=GLOW, name="monitoring label")
plate_text("CASINO AND VIP ROOMS", _csx, _csy, _cs["z"] - 0.2, _cs["th"] + 90.0, scale=0.2, app=GLOW, name="monitoring label")
_cs.update({"ids": ["W2C"] + [s_["id"] for s_ in _vip_secs], "label": "CASINO AND VIP ROOMS"})
# the doors: glass double doors (the openings are 5 m: storefront fittings, glass panels either side, a glass transom)
GLASS_SRC = tuple(GLASS_SRC) + ("vip",)
if VIP_GUARD not in GUARD_ORDER:
    GUARD_ORDER = tuple(GUARD_ORDER) + (VIP_GUARD,)
_d0 = len(R17_LAYOUT["doors"])
_vip_doors = []
p.folder("CP Doors", "#C9A86A")
for _d in VIP_DOORWAYS:
    _rec = place_door17(_d)
    _sid = VIP_SECTORS[_d["room"]][0]
    assert _rec["guard"] == VIP_GUARD and sorted(map(str, _rec["sectors"])) == sorted(["W2C", _sid]), (_rec["id"], _rec["guard"], _rec["sectors"])
    _vip_doors.append({k_: _rec[k_] for k_ in ("id", "name", "kind", "fitting", "glass", "x", "y", "z", "w", "h", "sectors", "guard")})
assert [d_["id"] for d_ in _vip_doors] == ["D%03d" % (_d0 + 1 + k) for k in range(len(VIP_DOORWAYS))] and _d0 == 708, (_d0, _vip_doors)
R22_LAYOUT["vip"] = {"guard": VIP_GUARD, "sectors": _vip_secs, "doors": _vip_doors,
                     "rooms": [dict(r_, sector=VIP_SECTORS[r_["title"]][0]) for r_ in VIP_ROOMS],
                     "glass_h": VIP_GLASS_H, "cloud_ceiling": VIP_CLOUD_CEIL}
_log22("VIP rooms: %s; doors %s (guard %s); %d clouds (%.1f M triangles)" % (
    ", ".join("%s %s %.1f..%.1f" % (s_["id"], s_["name"], s_["a0"], s_["a1"]) for s_ in _vip_secs),
    ", ".join(d_["id"] for d_ in _vip_doors), VIP_GUARD, sum(r_["clouds"] for r_ in VIP_ROOMS),
    sum(r_["cloud_triangles"] for r_ in VIP_ROOMS) / 1e6))

# =============================================================================================== B. the undersides' rims
FLOOR_TILE = "int_mlt_jp_arasaka_a_floor_a_l600.mesh"
TILE_TOP = 0.003            # the floor tile's slab: z -0.1 .. 0.003 (its walking face on top)
THIN_Z = 0.15               # a turned-over tile's slab: 1.5 cm


def _qrot22(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    tx, ty, tz = 2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx)
    return (vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx))


def _thin_flipped(proj):
    n, odd = 0, 0
    for o in proj.added.values():
        mesh = o.get("Mesh") or {}
        if not (mesh.get("Path") or "").endswith(FLOOR_TILE):
            continue
        t = o["Transform"]
        r_ = t["Rotation"]
        q = (0.0, 0.0, 0.0, 1.0) if r_.get("IsIdentity") else (r_["X"], r_["Y"], r_["Z"], r_["W"])
        zc = _qrot22(q, (0.0, 0.0, 1.0))        # where the tile's local z points
        if zc[2] > -0.9:
            continue
        if abs(zc[0]) > 1e-4 or abs(zc[1]) > 1e-4:
            odd += 1                            # tilted: left alone (none in r22)
            continue
        sz = t["Scale"]["Z"]
        if sz <= THIN_Z + 1e-9:
            continue
        face = t["Position"]["Z"] - TILE_TOP * sz   # its visible face (turned down)
        t["Scale"]["Z"] = THIN_Z
        t["Position"]["Z"] = round(face + TILE_TOP * THIN_Z, 6)
        n += 1
    return n, odd


_thin = {"palace": _thin_flipped(_MAIN_P), "casino": _thin_flipped(CASINO_P)}
assert _thin["palace"][1] == 0 and _thin["casino"][1] == 0, _thin
R22_LAYOUT["thinned"] = {"palace": _thin["palace"][0], "casino": _thin["casino"][0], "thickness": round(0.103 * THIN_Z, 4)}
_log22("turned-over floor tiles thinned to %.1f cm (their faces where they were): %d in the palace, %d in the casino" % (
    0.103 * THIN_Z * 100.0, _thin["palace"][0], _thin["casino"][0]))

# =============================================================================================== C. records
R22_LAYOUT["portals"] = [{k_: e_[k_] for k_ in ("lift", "z", "where", "columns", "panel", "reach")} for e_ in ENTRANCES]
R22_LAYOUT["door_posts"] = [list(t_) for t_ in POSTS_R22]
R22_LAYOUT["stair_tops"] = {"penthouses": len(PH_STAIRS), "residences": len(SR_STAIRS)}
R22_LAYOUT["bins_panel_skips"] = DECOR16.get("bins_panel_skips", [])
R22_LAYOUT["cloud_nine"] = {k_: R21_LAYOUT["clouds"].get(k_) for k_ in ("door", "clouds", "door_id")}
_log22("portals fitted round the call panels at %d landings; common lifts' door posts %s; stair tops: %d penthouses, %d "
       "residences" % (len(ENTRANCES), sorted({(n_, h_) for n_, h_, u_ in POSTS_R22}), len(PH_STAIRS), len(SR_STAIRS)))
p = _MAIN_P
