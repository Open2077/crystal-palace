# r31: NCART's train-elevator paths cut out of the station's hull -- exec'd by build5.py right after build29_ncart.py
# (NCL_REC and NCL_CHORDS known, p the main project again; CUTS is the hull's MeshEdit Ops list, build10's).
#
# The owner rode the train elevator (r30.1) and found "things in the way of the rail cart path": the station's own hull
# (orbital_station_a, "crystal_palace_exterior") crossed the inside of the spurs' tubes where they leave the Penthouse
# and Palace Lines' turns, where the Ring spurs run inside ring L's and ring U's bases and along their flat stretches,
# in the bays under the walkways and all the way up the lift's shaft (rays in NCWE Studio, 2026-11-28). The trains are
# props nobody collides with, but the rider's view rides inside them: hull through the car is hull through the view.
#
# What is cut, with build10's cut boxes (NCWE CutBoxOp, no jambs -- what lies inside a box goes, triangles crossing its
# faces are clipped along them):
#   * every chord of every spur's tube, as the tube is built (build29_ncart_lift.py's chords, pitched with the climb):
#     the tube's inside wall to wall (its kit walls' faces at NCL_IN), from just under the deck to just under its top;
#     each box runs EXT past its chord's ends, so the boxes of a turn overlap at its outer side (no wedge left between);
#   * each level's bay (the tube's last stretch, the open strip beside it and the traverser's way to the shaft);
#   * the shaft itself, from its pit to its head.
# A box adds hull vertices only where the hull crosses its faces (the hole's outline), and the game takes at most 65,535
# in one part of a mesh (build13's note): so the boxes are the tube's own chords, no more; the count is checked in NCWE
# Studio before the export (api.meshedit.select, the hull's part 0).
import math as _m31

NCL_CLEAR = {"cuts_before": len(CUTS), "chords": {}, "bays": [], "shaft": None}
C31_W = NCL_IN - 0.02                   # half width: the kit walls' faces (2.95) less 2 cm
C31_Z0, C31_Z1 = -0.30, NCL_TOP - 0.02  # over the deck (square to the chord): under the deck to under the tube's top
C31_EXT = 0.45                          # past each chord's ends (a turn's outer side; the next box overlaps it)


def _c31_unit(v):
    n = _m31.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (v[0] / n, v[1] / n, v[2] / n)


def station_cut3(center, u3, width, height, depth, name):
    """build10's station_cut with a depth axis that may pitch: u3 (3-D, design frame) along the box's depth, its width
    along the level normal, its height along u3 x (level normal) -- square to the chord."""
    d = (center[0] + SHIFT_PREVIEW[0] - EXT_POS[0], center[1] + SHIFT_PREVIEW[1] - EXT_POS[1],
         center[2] + SHIFT_PREVIEW[2] - EXT_POS[2])
    cv = _gtv(d)
    nv = _unit(_gtv(u3))
    xv = _unit(_cross((0.0, 1.0, 0.0), nv))
    yv = _unit(_cross(nv, xv))
    q = _quat_rows(xv, yv, nv)
    ident = abs(q[0]) < 1e-9 and abs(q[1]) < 1e-9 and abs(q[2]) < 1e-9 and abs(q[3] - 1.0) < 1e-9
    CUTS.append({"op": "cut", "Center": {"X": _r4(cv[0]), "Y": _r4(cv[1]), "Z": _r4(cv[2])},
                 "Rotation": {"IsIdentity": ident, "X": _r4(q[0]), "Y": _r4(q[1]), "Z": _r4(q[2]), "W": _r4(q[3])},
                 "HalfSize": {"X": _r4(width / 2.0), "Y": _r4(height / 2.0), "Z": _r4(max(0.01, depth / 2.0))},
                 "Jambs": False})
    R10_LOG.append(("cut", name, round(center[0], 2), round(center[1], 2), round(center[2], 2), round(width, 2),
                    round(height, 2), round(depth, 2)))


def _c31_frame(a, b):
    """A run's frame: u along a->b (3D), n to its left (level), up = u x n."""
    u = _c31_unit((b[0] - a[0], b[1] - a[1], b[2] - a[2]))
    h = _m31.hypot(u[0], u[1])
    n = (-u[1] / h, u[0] / h, 0.0)
    up = (u[1] * n[2] - u[2] * n[1], u[2] * n[0] - u[0] * n[2], u[0] * n[1] - u[1] * n[0])
    return u, n, up


def _c31_box(V, k0, k1):
    """The box (in the frame of V[k0] -> V[k1]) round the insides of chords k0..k1-1, each in its own frame:
    (origin, u, n, up, [(min, max) along u, n, up])."""
    a = V[k0]
    u, n, up = _c31_frame(a, V[k1])
    pts = []
    for k in range(k0, k1):
        cu, cn, cup = _c31_frame(V[k], V[k + 1])
        for P in (V[k], V[k + 1]):
            for t in (-C31_W, C31_W):
                for z in (C31_Z0, C31_Z1):
                    pts.append(tuple(P[i] + cn[i] * t + cup[i] * z for i in range(3)))
    ext = []
    for ax in (u, n, up):
        vals = [sum((p[i] - a[i]) * ax[i] for i in range(3)) for p in pts]
        ext.append((min(vals), max(vals)))
    return a, u, n, up, ext


# r31: a box per run of chords, not per chord. The cut's cost is the hull's triangles its boxes' faces cross (each crossing
# clips the triangle again, and the game counts every vertex that leaves): the first build (a box per chord) took the
# hull's main part to 66,050 vertices (NCWE Studio, 2026-11-28), over the export's 65,535. A straight stretch is one box
# however long (the tube's own inside, exactly); a turn or a change of grade is boxed in runs that stay within
# C31_WASTE_W of the tube's width and C31_WASTE_H of its height -- what a merged box takes beyond the tube's inside lies in
# its walls (0.27 m) or just behind them, inside the hull's own structure -- and whose excess (beyond the tube's width or
# height) times its length stays within C31_WASTE_A m2: a long straight never takes a turn's excess along with it.
C31_WASTE_W, C31_WASTE_H, C31_WASTE_A = 1.2, 0.8, 16.0
assert EXT["MeshEdit"]["Ops"] is CUTS, "the hull's cut list is not build10's"
for _lid31 in sorted(NCL_CHORDS):
    _ch = NCL_CHORDS[_lid31]
    V3_, S_, s_bay_ = _ch["V3"], _ch["s"], _ch["s_bay"]
    kmax_ = next((k_ for k_ in range(len(V3_) - 1) if S_[k_] >= s_bay_ - 1e-6), len(V3_) - 1)   # the bay: its own box
    boxes_ = []
    k0_ = 0
    while k0_ < kmax_:
        k1_ = k0_ + 1
        while k1_ < kmax_:
            _, _, _, _, ex_ = _c31_box(V3_, k0_, k1_ + 1)
            xw_ = ex_[1][1] - ex_[1][0] - 2.0 * C31_W                 # beyond the tube's width ...
            xh_ = ex_[2][1] - ex_[2][0] - (C31_Z1 - C31_Z0)           # ... and its height
            dl_ = ex_[0][1] - ex_[0][0]
            if xw_ > C31_WASTE_W + 1e-6 or xh_ > C31_WASTE_H + 1e-6 or xw_ * dl_ > C31_WASTE_A + 1e-6 or \
                    xh_ * dl_ > C31_WASTE_A + 1e-6:
                break
            k1_ += 1
        a_, u_, n_, up_, ex_ = _c31_box(V3_, k0_, k1_)
        mid_ = [(lo_ + hi_) / 2.0 for lo_, hi_ in ex_]
        c_ = tuple(a_[i] + u_[i] * mid_[0] + n_[i] * mid_[1] + up_[i] * mid_[2] for i in range(3))
        dims_ = [hi_ - lo_ for lo_, hi_ in ex_]
        station_cut3(c_, u_, dims_[1], dims_[2], dims_[0] + 2.0 * C31_EXT,
                     "NCART %s spur chords %d-%d" % (_lid31, k0_, k1_ - 1))
        boxes_.append({"chords": [k0_, k1_ - 1], "a": [round(v_, 3) for v_ in V3_[k0_]],
                       "b": [round(v_, 3) for v_ in V3_[k1_]], "size": [round(d_, 3) for d_ in dims_]})
        k0_ = k1_
    NCL_CLEAR["chords"][_lid31] = boxes_
# the bays: the tube's last stretch (level, on the walkways' axis), the open strip beside it and the traverser's way into
# the shaft -- the tube's inside wall to the shaft's west face, the shaft's length
SH31 = NCL_REC["shaft"]
for _lid31, _zl in sorted(NCL_REC["landings"].items(), key=lambda kv: kv[1]):
    bx_ = (NCL_X0 - C31_W, SH31["x0"] + 0.30, SH31["y0"] + 0.05, SH31["y1"] - 0.05, _zl + C31_Z0, _zl + C31_Z1)
    cut_y(bx_[0], bx_[1], bx_[2], bx_[3], bx_[4], bx_[5], "NCART %s bay" % _lid31)
    NCL_CLEAR["bays"].append({"line": _lid31, "box": [round(v_, 3) for v_ in bx_]})
# the shaft: its walls' inside, pit to head
sh_ = (SH31["x0"] + 0.05, SH31["x1"] - 0.05, SH31["y0"] + 0.05, SH31["y1"] - 0.05, SH31["z0"] + 0.05, SH31["z1"] - 0.05)
cut_y(sh_[0], sh_[1], sh_[2], sh_[3], sh_[4], sh_[5], "NCART train elevator shaft")
NCL_CLEAR["shaft"] = [round(v_, 3) for v_ in sh_]
NCL_CLEAR["cuts"] = len(CUTS) - NCL_CLEAR["cuts_before"]
NCL_CLEAR["half_width"], NCL_CLEAR["z"] = C31_W, [C31_Z0, C31_Z1]
NCL_REC["clear"] = NCL_CLEAR
print("build31: NCART's spurs, bays and shaft cut out of the hull: %d cut boxes (%s; %d bays, the shaft) -- %d in all" % (
    NCL_CLEAR["cuts"], ", ".join("%s %d (chords %d)" % (k_, len(v_), v_[-1]["chords"][1] + 1)
                                 for k_, v_ in sorted(NCL_CLEAR["chords"].items())),
    len(NCL_CLEAR["bays"]), len(CUTS)))
