# build14 (kit r15; exec'd by build5.py after build13.py, before the shift -- design frame): THE SNOW REALM, THE STAFF
# RESIDENCES, THE DOME'S SERVER ROOM AND MONITORING OFFICE, THE PENTHOUSE ROTUNDA.
#
# The owner (2026-11-14): "add a snow realm area with actual snow and igloos and snow men with trees then add staff
# mansion/penthouses underneath the sky deck in the circle grey thing from the original palace mesh then add server room
# in admin dome you can build a new room platform on top the admin dome elevators with a staircase to the top the server
# room should have tech things computer desk and red arasaka server racks then add a new office area in the admin dome
# itself and add multiple screens enough to monitor the whole palace and all its sectors" -- "make sure you keep
# everything super high end corporate luxury". Then: "on the cinema/penthouse level the glass doesn't surround the area,
# remember we are in space: make the glass around all the bridges a dome that connects and seals tight", and "in the
# penthouse lobby where it says GRAND LIFT there is missing glass, players can fall right through" (fixed in build13:
# the bridge mouths are now exactly their bridges).
#
#   build14.py        shared helpers (custom models, effects), the Penthouse Rotunda over the cinema level's lift deck
#   build14_snow.py   L10 the Snow Realm (ring L -3..51, between the Terrarium and the Arms Market)
#   build14_staff.py  the Staff Residences round the spire under the Sky Deck (a North Lift stop of their own)
#   build14_dome.py   the dome's server room on a platform over the lifts, its staircase, the monitoring office
# Custom models (generator/models: meshkit + m_*.py write glTF; NCWE Studio imports them into its custom-mesh library;
# models/ids.json names the library ids) and effects (generator/vfx: the snowfall, the tubs' steam, the fire pits)
# are part of the export. Deterministic: no random choices outside fixed seeds.
import json as _json14
import math as _m14
import os as _os14

R14_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions), "cuts": len(CUTS)}
R14_LOG = []
R15_LAYOUT = {}


def _log14(*a):
    R14_LOG.append(" ".join(str(x) for x in a))


# ------------------------------------------------------------------------------------- custom models and effects
_IDS = _json14.load(open(_os14.path.join("models", "ids.json")))


def custom(key):
    """A custom mesh from NCWE Studio's library (models/ids.json: key -> library id)."""
    cid = _IDS["meshes"][key]
    return {"path": "ncwe\\custom\\%s\\%s.mesh" % (cid, cid), "min": (0, 0, 0), "max": (0, 0, 0)}


def effect_path(key):
    eid = _IDS["effects"][key]
    return "ncwe\\vfx\\%s\\%s.effect" % (eid, eid)


def effect(key, pos, yaw=0.0, name=None):
    """A placed VFX (an NCWE Effect element: Kind 2) playing one of the library's effects."""
    return p._element(name or key, {"Kind": 2, "Resource": effect_path(key), "ResourceExtension": ".effect"}, pos, yaw=yaw)


def frame_pt(cx, cy, yaw, lx, ly):
    """A point given in a frame at (cx, cy) turned by yaw (deg): local (lx, ly) -> world (x, y)."""
    c, s = _m14.cos(_m14.radians(yaw)), _m14.sin(_m14.radians(yaw))
    return (cx + lx * c - ly * s, cy + lx * s + ly * c)


# =============================================================================================== 1. the Penthouse Rotunda
# The lift deck at the cinema stop (build13: x -15012..-14987, y -5009.28..-4990 at 3918) had glass railings 1.15 m
# high and nothing over it: from the deck you looked straight out at the hub's open core. Now it is a sealed rotunda:
# floor-to-6 m glass on all four sides (the railings go), the four bridge tubes (the cinema bridge C3 south, C9
# north, CE east, CW west: 8 m wide, glass 4.5 m high with a glass roof) joined flush through openings their own size
# with glass over them, and over it all a glass vault (custom mesh cp_rotunda_vault, generator/models/m_rotunda.py):
# from the top of the walls up to the two lift shafts, 13 m above the deck, upright at the walls and level at the
# shafts, frameless glass on gold ribs. An invisible lid at 6.2 m keeps anyone from jumping into the vault.
p.folder("CP CD Penthouse Rotunda", "#F2C14E")
RT_Z = PH_F1
RT_H = 6.0
RT_MOUTH_H = 4.5
assert (DK_X0, DK_X1, DK_Y0, DK_Y1) == (-15012.0, -14987.0, -5009.28, -4990.0), "the vault model was built on this deck"
assert (round(GLS["x0"], 2), round(GLS["x1"], 2), round(GLS["y0"], 2), round(GLS["y1"], 2)) == (-15000.01, -14992.99, -5003.51, -4997.28)
assert (round(NLS["x0"], 2), round(NLS["x1"], 2), round(NLS["y0"], 2), round(NLS["y1"], 2)) == (-15007.01, -14999.99, -5002.22, -4995.99)
assert abs(C3_OPEN_Y - DK_Y0) < 0.01, C3_OPEN_Y          # the cinema bridge's tube starts at the deck's south edge
_rails = [k for k, o in p.added.items() if (o.get("Name") or "") == "lift deck railing"]
_rails_c = [k for k, c in p.collisions.items() if c["Name"] == "lift deck railing collision"]
assert len(_rails) >= 12 and len(_rails_c) == 8, (len(_rails), len(_rails_c))
for _k in _rails + _rails_c:
    p.delete(_k)
# the cinema bridge's glass roof over the deck (y above the deck's south edge) goes: the vault covers it now
_c3_roof = [k for k, o in p.added.items() if (o.get("Name") or "").startswith("Bridge D1 (cinema) glass roof")
            and o["Transform"]["Position"]["Y"] > DK_Y0 + 0.05 and abs(o["Transform"]["Position"]["Z"] - (RT_Z + 4.5)) < 1.0]
for _k in _c3_roof:
    p.delete(_k)
RT_MOUTHS = {   # the openings on each side: (from, to) along the side
    "south": [(CX0, CX1)], "north": [(CX0, CX1)], "west": [(MOUTH_EW[0], MOUTH_EW[1])], "east": [(MOUTH_EW[0], MOUTH_EW[1])]}


def _rt_side(pa, pb, face, mouths, along_x):
    """One side of the rotunda: glass from the floor to RT_H with openings (and glass above them) for the tubes."""
    lo, hi = (pa[0], pb[0]) if along_x else (pa[1], pb[1])
    cuts = sorted(mouths)
    pts = [lo] + [v for m_ in cuts for v in m_] + [hi]
    pieces = 0
    for i in range(0, len(pts) - 1):
        a_, b_ = pts[i], pts[i + 1]
        if b_ - a_ < 0.02:
            continue
        mouth = (i % 2 == 1)
        qa = (a_, pa[1]) if along_x else (pa[0], a_)
        qb = (b_, pa[1]) if along_x else (pa[0], b_)
        if mouth:
            n0 = len(p.added)
            chord_wall(qa, qb, RT_Z + RT_MOUTH_H, [(GLASS, RT_H - RT_MOUTH_H)], face, name="rotunda glass", collision=False)
            DOORWAYS.append({"src": "mouth", "name": "rotunda mouth", "pa": qa, "pb": qb, "z0": RT_Z, "h": RT_MOUTH_H,
                             "face": face, "ids": _new_ids(n0)})
        else:
            chord_wall(qa, qb, RT_Z, [(GLASS, RT_H)], face, name="rotunda glass", coll_top=RT_Z + RT_H + 0.2)
        pieces += 1
    return pieces


_rt_pieces = 0
_rt_pieces += _rt_side((DK_X0, DK_Y0), (DK_X1, DK_Y0), (0.0, 1.0), RT_MOUTHS["south"], True)
_rt_pieces += _rt_side((DK_X0, DK_Y1), (DK_X1, DK_Y1), (0.0, -1.0), RT_MOUTHS["north"], True)
_rt_pieces += _rt_side((DK_X0, DK_Y0), (DK_X0, DK_Y1), (1.0, 0.0), RT_MOUTHS["west"], False)
_rt_pieces += _rt_side((DK_X1, DK_Y0), (DK_X1, DK_Y1), (-1.0, 0.0), RT_MOUTHS["east"], False)
# gold posts at the four corners and either side of every opening (where a tube's glass meets the rotunda's)
_posts = [(DK_X0, DK_Y0), (DK_X1, DK_Y0), (DK_X0, DK_Y1), (DK_X1, DK_Y1)]
for _x in (CX0, CX1):
    _posts += [(_x, DK_Y0), (_x, DK_Y1)]
for _y in MOUTH_EW:
    _posts += [(DK_X0, _y), (DK_X1, _y)]
for _x, _y in _posts:
    xy_put(PILASTER, _x, _y, RT_Z, scale=(0.22 / 1.04, 0.22 / 2.004, RT_H / 4.001), app="default", name="rotunda gold post")
# the vault
p.mesh(custom("cp_rotunda_vault")["path"], (CX, CY, RT_Z), name="rotunda vault")
# the lid: invisible slabs at 6.2 m over the deck round the two shafts
_lid = rect_minus(DK_X0, DK_X1, DK_Y0, DK_Y1, SHAFT_RECTS)
for (x0_, x1_, y0_, y1_) in _lid:
    p.box_minmax((x0_, y0_, RT_Z + RT_H + 0.2), (x1_, y1_, RT_Z + RT_H + 1.2), name="rotunda lid collision")
# light: warm uplights at the foot of every glass side washing the vault, a soft glow round the shafts
for _x in (DK_X0 + 1.2, -15006.0, -15000.5, -14994.5, DK_X1 - 1.2):
    for _y, _f in ((DK_Y0 + 0.8, 1), (DK_Y1 - 0.8, -1)):
        if CX0 - 0.6 < _x < CX1 + 0.6:
            continue
        p.light((_x, _y, RT_Z + 0.4), 900, 9, temp=3200, name="rotunda uplight")
for _y in (DK_Y0 + 2.5, -5000.0, DK_Y1 - 2.5):
    for _x in (DK_X0 + 0.8, DK_X1 - 0.8):
        if MOUTH_EW[0] - 0.6 < _y < MOUTH_EW[1] + 0.6:
            continue
        p.light((_x, _y, RT_Z + 0.4), 900, 9, temp=3200, name="rotunda uplight")
for _x, _y in ((-15010.0, -5006.5), (-14989.0, -5006.5), (-15010.0, -4992.5), (-14989.0, -4992.5)):
    p.light((_x, _y, RT_Z + 9.0), 1400, 14, color=PH_GOLD, name="rotunda vault light")
R15_LAYOUT["rotunda"] = {"deck": [DK_X0, DK_X1, DK_Y0, DK_Y1], "z": RT_Z, "wall_h": RT_H, "mouth_h": RT_MOUTH_H,
                         "vault_top": RT_Z + 13.0, "mouths": RT_MOUTHS, "lid": RT_Z + RT_H + 0.2}
_log14("rotunda: %d railings out, %d glass pieces, %d posts, vault, %d lid slabs, %d cinema-bridge roof panels out" % (
    len(_rails), _rt_pieces, len(_posts), len(_lid), len(_c3_roof)))

exec(open("build14_snow.py").read())
exec(open("build14_staff.py").read())
exec(open("build14_dome.py").read())

_wdone14 = _water13()          # the hot tubs' and the residences' pools: real water
_log14("water patches: %d" % sum(_wdone14.values()))
R14_INFO = {"net": {key: (len(t) - R14_START[key]) for key, t in (("meshes", p.added), ("elements", p.elements),
                                                                   ("collisions", p.collisions))},
            "cuts": len(CUTS) - R14_START["cuts"]}
print("build14:", "; ".join(R14_LOG), "| net change", R14_INFO)
