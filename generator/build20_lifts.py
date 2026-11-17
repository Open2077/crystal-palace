# build20_lifts.py (exec'd by build20.py after build20_ringl.py, before A -- design frame): F. THE LIFTS' LANDINGS, FITTED.
#
# The owner (2026-11-17): "the elevator look horrible the frame around the elevator doesnt perfectely fit the elevator
# doors its like that all throughout the elevator for almost all elevators not all tho".  build7's lift_info now gives
# each landing door's real place (LANDING_DOOR_BOX: NCWE's megabuilding lift puts its door 1.34 m beside its own
# DoorCenter, so r10..r19 cut the Grand Lift's, the North Lift's and both north spoke lifts' openings beside their doors
# at every floor; the common lifts' 5.8 cm), so every opening, glass zone, post, sign and light is now set round the door
# itself.  Here every landing of every lift gets a surround that hugs its door:
#   - jambs and a head lining the opening's reveal, from 3 cm proud of the wall to the door's own face (the shaft can no
#     longer be seen past the door's edges or over its head);
#   - an architrave round the opening on the wall, a glowing line just inside it;
#   - anything standing in front of a landing door (a trash can, a planter...) moved along the wall, out of the way.
# Every landing is recorded (R20_LAYOUT["lifts"]): the door's rectangle, the opening, the pieces, what was moved.
import math as _mF

LIFT20 = R20_LAYOUT.setdefault("lifts", {"landings": [], "moved": []})
FR_GAPIN = 0.01            # the jambs stand this far from the door's edge (inside the opening's SHAFT_GAP)
FR_PROUD = 0.03            # jambs and head start this far out of the wall's face
ARCH_W, ARCH_D = 0.12, 0.04
GLOW_W = 0.02
APPROACH = 1.8             # nothing stands within this in front of a landing door ...
APPROACH_SIDE = 0.6        # ... nor this far beside it
CLUTTER = ("trash can", "planter", "palm", "vending", "bench", "ad stand", "tv pole", "bin", "kiosk", "stool", "plant")


def _nrm20(L):
    return lw({"x": 0.0, "y": 0.0, "yaw": L["yaw"]}, 0.0, -1.0)          # towards the landing


def _box_lift(L, lx0, lx1, ly0, ly1, z0, z1, name, app="default"):
    """A PILASTER block spanning lift-local lx0..lx1 (along the face), ly0..ly1 (across it), z0..z1."""
    cx, cy = lw(L, (lx0 + lx1) / 2.0, (ly0 + ly1) / 2.0)
    return xy_put(PILASTER, cx, cy, z0, yaw=_yaw_of(_nrm20(L)),
                  scale=(abs(lx1 - lx0) / 1.04, abs(ly1 - ly0) / 2.004, (z1 - z0) / 4.001), app=app, name=name)


def _glow_lift(L, lx, ly, z0, h, w, name, along=False):
    """A glowing line (the Arasaka lobby's light strip) standing at lift-local (lx, ly), its face towards the landing;
    along: lying along the face (a head line), else upright."""
    cx, cy = lw(L, lx, ly)
    if along:
        return xy_put(ARA_GLOW, cx, cy, z0, yaw=_yaw_of(_nrm20(L)), scale=(w / 3.0, 0.1, GLOW_W / 8.0),
                      anchor=(-1.5, 0.2, 0.0), app="emissive", name=name)
    return xy_put(ARA_GLOW, cx, cy, z0, yaw=_yaw_of(_nrm20(L)), scale=(GLOW_W / 3.0, 0.1, h / 8.0),
                  anchor=(-1.5, 0.2, 0.0), app="emissive", name=name)


_lifts20 = [lift_info(e) for e in p.d["Changes"]["Elevators"].values()]
_pieces20 = 0
for L in _lifts20:
    c, w, h = L["door_c"], L["door_w"], L["door_h"]
    ly_f = L["wall_y"] - FRONT_OUT                      # the front wall's face (towards the landing)
    ly_d = L["door_face_y"]                             # the door's own face, behind it
    assert ly_d > ly_f, (L["name"], ly_d, ly_f)
    hl, hr = c - w / 2.0 - SHAFT_GAP, c + w / 2.0 + SHAFT_GAP   # the opening's edges (build7's shaft_face)
    nm = L["name"]
    for z in L["stops"]:
        top = z + h + SHAFT_GAP
        rec = {"lift": nm, "z": round(z, 3), "door": [round(c - w / 2.0, 3), round(c + w / 2.0, 3), round(h, 3)],
               "opening": [round(hl, 3), round(hr, 3), round(top - z, 3)], "face": round(ly_f, 3), "door_face": round(ly_d, 3),
               "x": round(L["x"], 4), "y": round(L["y"], 4), "yaw": round(L["yaw"], 4)}
        k0 = len(p.added)
        # the reveal: jambs in the gap beside the door, the head over it, from proud of the wall to the door's face
        _box_lift(L, hl, c - w / 2.0 - FR_GAPIN, ly_f - FR_PROUD, ly_d, z, top, nm + " landing door jamb")
        _box_lift(L, c + w / 2.0 + FR_GAPIN, hr, ly_f - FR_PROUD, ly_d, z, top, nm + " landing door jamb")
        _box_lift(L, hl, hr, ly_f - FR_PROUD, ly_d, z + h + 0.005, top, nm + " landing door head")
        # the architrave on the wall, round the opening
        _box_lift(L, hl - ARCH_W, hl, ly_f - ARCH_D, ly_f - 0.002, z, top + ARCH_W, nm + " landing door architrave")
        _box_lift(L, hr, hr + ARCH_W, ly_f - ARCH_D, ly_f - 0.002, z, top + ARCH_W, nm + " landing door architrave")
        _box_lift(L, hl - ARCH_W, hr + ARCH_W, ly_f - ARCH_D, ly_f - 0.002, top, top + ARCH_W, nm + " landing door architrave")
        # a glowing line just inside the architrave, down both sides and across the top
        gy = ly_f - ARCH_D - 0.004
        _glow_lift(L, hl - 0.03, gy, z + 0.05, top + 0.05 - (z + 0.05), GLOW_W, nm + " landing door light line")
        _glow_lift(L, hr + 0.03, gy, z + 0.05, top + 0.05 - (z + 0.05), GLOW_W, nm + " landing door light line")
        _glow_lift(L, c, gy, top + 0.05, None, hr - hl + 0.06, nm + " landing door light line", along=True)
        rec["pieces"] = len(p.added) - k0
        _pieces20 += rec["pieces"]
        LIFT20["landings"].append(rec)

# ---- nothing in front of a landing door: clutter moved along the face, out of the approach
_moved20 = []


def move_any20(mid, nx, ny):
    """Move a mesh to (nx, ny) and the collision boxes made for it (named after it, within 0.6 m of it) by the same
    step; returns how many collisions came along."""
    o = p.added[mid]
    x, y, _z = obj_pos(o)
    dx, dy = nx - x, ny - y
    base = (o.get("Name") or "").lower()
    n = 0
    for cid, co in p.collisions.items():
        cn = (co.get("Name") or "").lower()
        if not cn.startswith(base + " collision"):
            continue
        cx, cy, _cz = obj_pos(co)
        if _mF.hypot(cx - x, cy - y) <= 0.6:
            co["Transform"]["Position"]["X"] = round(cx + dx, 4)
            co["Transform"]["Position"]["Y"] = round(cy + dy, 4)
            n += 1
    o["Transform"]["Position"]["X"], o["Transform"]["Position"]["Y"] = round(nx, 4), round(ny, 4)
    return n


def _local_of(L, x, y):
    """Design-frame (x, y) in a lift's own frame (lx, ly)."""
    a = _mF.radians(L["yaw"])
    dx, dy = x - L["x"], y - L["y"]
    return dx * _mF.cos(a) + dy * _mF.sin(a), -dx * _mF.sin(a) + dy * _mF.cos(a)


for L in _lifts20:
    c, w = L["door_c"], L["door_w"]
    ly_f = L["wall_y"] - FRONT_OUT
    for z in L["stops"]:
        for k, o in list(p.added.items()):
            nm_o = (o.get("Name") or "").lower()
            if not any(t in nm_o for t in CLUTTER) or "collision" in nm_o:
                continue
            pos = obj_pos(o)
            if not (z - 0.3 <= pos[2] <= z + 1.5):
                continue
            lx, ly = _local_of(L, pos[0], pos[1])
            if not (c - w / 2.0 - APPROACH_SIDE <= lx <= c + w / 2.0 + APPROACH_SIDE and ly_f - APPROACH <= ly <= ly_f + 0.05):
                continue
            # along the face, past the approach on the side it is on, 0.5 m clear
            side = 1.0 if lx >= c else -1.0
            new_lx = c + side * (w / 2.0 + APPROACH_SIDE + 0.5)
            nx_, ny_ = lw(L, new_lx, ly)
            moved = move_any20(k, nx_, ny_)
            _moved20.append({"name": o.get("Name"), "lift": L["name"], "z": round(z, 2), "from": [round(pos[0], 2), round(pos[1], 2)],
                             "to": [round(nx_, 2), round(ny_, 2)], "with": moved})
LIFT20["moved"] = _moved20
_log20("lifts: %d landing(s) of %d lift(s) given a surround fitted to the real door (%d pieces); %d thing(s) moved out "
       "of the landings' approach (%s)" % (len(LIFT20["landings"]), len(_lifts20), _pieces20, len(_moved20),
                                          ", ".join(sorted({m["name"] for m in _moved20})) or "none"))
