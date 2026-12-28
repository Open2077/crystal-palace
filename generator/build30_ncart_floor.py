# build30_ncart_floor (r30; exec'd by build29_ncart.py after the train elevator -- the NCART project, design frame):
# THE FLOOR UNDER EVERY TRACK, FOR THE RIDE IN THE REAL TRAIN.
#
# The owner (2026-11-28) chose to ride in the real train (r30: server/ncart.lua's ride = "train"). The rider's game puts
# its view in the car; the server keeps the rider's hidden, non-solid, held body with the car (the world streams round
# the body, and Open77 keeps a scripted camera within 250 m of it), moving it every two seconds onto the track. The
# tracks had no collision (nobody walks there) and a body held still still falls: a thin invisible floor now runs under
# every chord of the four loops (their tops the deck, the troughs' top), under every piece of the four spurs to the train
# elevator (each piece a slab pitched with it, its top the spur's deck from end to end: the spurs climb at 10 %, and a
# level box topped at a 4 m piece's higher end stood 0.4 m over the body's place at its lower end) and over each bay
# (where the body waits while the car rides the lift). Each box 1.6 m wide, inside the trough between its walls.
import math as _mNF


def _rampNF(a, b, width, thick, ext, name):
    """A slab whose top runs straight from a to b (3D points on the deck), `ext` longer at both ends, width across."""
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    L = _mNF.sqrt(dx * dx + dy * dy + dz * dz)
    ux, uy, uz = dx / L, dy / L, dz / L
    a, b = (a[0] - ux * ext, a[1] - uy * ext, a[2] - uz * ext), (b[0] + ux * ext, b[1] + uy * ext, b[2] + uz * ext)
    h = _mNF.hypot(dx, dy)
    yaw = _mNF.degrees(_mNF.atan2(-dx, dy))
    pitch = _mNF.degrees(_mNF.atan2(dz, h))
    sy, cy_ = _mNF.sin(_mNF.radians(yaw)), _mNF.cos(_mNF.radians(yaw))
    sp, cp = _mNF.sin(_mNF.radians(pitch)), _mNF.cos(_mNF.radians(pitch))
    n = (sp * sy, -sp * cy_, cp)                 # the slab's up after the turn
    c = ((a[0] + b[0]) / 2.0 - n[0] * thick / 2.0, (a[1] + b[1]) / 2.0 - n[1] * thick / 2.0, (a[2] + b[2]) / 2.0 - n[2] * thick / 2.0)
    oid = p.box(c, (width, L + 2.0 * ext, thick), name=name)
    p.collisions[oid]["Transform"] = transform(c, yaw, pitch)
    return oid


p.folder("CP NCART ride floor (r30)", "#7F7F7F")
NCF_W, NCF_T = 1.6, 0.3                          # across the track, thick (its top the deck)
NCF = {"loop": 0, "spur": 0, "bay": 0, "lines": {}}
NCF["loopB"] = 0
for LN in NC_LINES_BUILT:
    deck = LN["z"]["deck"]
    n0, n0B = NCF["loop"], NCF["loopB"]
    for V, key in ((LN["verts"], "loop"), (LN["vertsB"], "loopB")):     # r32: and under track B
        for i in range(len(V)):
            (ax, ay), (bx, by) = V[i], V[(i + 1) % len(V)]
            L = _mNF.hypot(bx - ax, by - ay)
            yaw = (_mNF.degrees(_mNF.atan2(by - ay, bx - ax)) - 90.0) % 360.0
            p.box(((ax + bx) / 2.0, (ay + by) / 2.0, deck - NCF_T / 2.0), (NCF_W, L + 0.2, NCF_T), yaw=round(yaw, 4),
                  name="ncart ride floor")
            NCF[key] += 1
    NCF["lines"][LN["id"]] = {"loop": NCF["loop"] - n0, "loopB": NCF["loopB"] - n0B}
for lid, sp in sorted(NCL_REC["spurs"].items()):
    # r42: under the way the car's middle runs (nc_track: the track rounded where it turns and where the climb begins and
    # ends, and the car's middle between its two bogies: up to 0.14 m off the rails in height there -- the ride's floorZ,
    # shared/ncart.lua NC.carAt), from the turnout to the bay's end, every 4 m
    _T30 = NCT.Track(sp["path"], False, u0=-sp["lead"])
    _n30 = int(_mNF.ceil(sp["length"] / 4.0))
    P_ = [tuple(float(v_) for v_ in q_) for q_ in _T30.car([sp["length"] * k_ / _n30 for k_ in range(_n30 + 1)])[0]]
    n0 = NCF["spur"]
    for i in range(len(P_) - 1):
        (ax, ay, az), (bx, by, bz) = P_[i], P_[i + 1]
        L = _mNF.hypot(bx - ax, by - ay)
        if L < 0.05:
            continue
        _rampNF((ax, ay, az), (bx, by, bz), NCF_W, NCF_T, 0.1, "ncart ride floor")
        NCF["spur"] += 1
    NCF["lines"][lid]["spur"] = NCF["spur"] - n0
for lid, zl in sorted(NCL_REC["landings"].items()):
    bay = NCL_REC["bay"]
    p.box((bay["x_spur"], bay["y"], zl - NCF_T / 2.0), (NCF_W + 2.0, 24.0, NCF_T), name="ncart ride floor")
    NCF["bay"] += 1
_logN("the ride's floor (r30): %d boxes under the loops' chords (r32: %d under track B's), %d under the spurs' pieces, %d "
      "over the bays (%s)" % (NCF["loop"], NCF["loopB"], NCF["spur"], NCF["bay"], ", ".join(
          "%s %d+%d+%d" % (k_, v_["loop"], v_["loopB"], v_.get("spur", 0)) for k_, v_ in sorted(NCF["lines"].items()))))
