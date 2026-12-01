# r29b: the NCART train elevator -- exec'd by build29_ncart.py once its four lines are built (p is the NCART project).
#
# The four lines run at four levels (Penthouse 3898, Ring 4030.5, Palace 4098.25, Resort 4179). They are joined by a
# train elevator hidden by the main elevators:
#   * from each line a spur leaves its loop at a turnout (inside the loop's own tunnel, under the cinema / the galleria
#     / ring L's and ring U's bases), turns towards the palace's axis and runs north under that level's south walkway
#     (the cinema bridge, the casino ring's spoke walkway, the galleria bridge, the resort ring's spoke walkway),
#     climbing at 10 % until its roof sits right under the walkway's floor;
#   * near the core each spur ends in a bay under its walkway; a traverser there moves the train sideways into the
#     shaft, a tall slim tower beside the walkways (styled like the lift shafts: Arasaka panels, glowing corner lines);
#   * the lift carries the train up or down to another level's bay.
# Only the shaft and the tubes' undersides can be seen (the tubes as a spine under the walkways); the trains never.
# The link train (one unit) and the lift's cabin are props the resource moves on the server's clock (shared/ncart.lua):
# this file builds the world and records the paths, the landings and the timing in R29_LAYOUT["ncart"]["lift"].
import math as _mL

NCL_X0 = CX + 2.5                                 # the south walkways' axis (C1..C5 x CX-2.5..CX+7.5)
NCL_SHAFT = {"x0": CX + 7.3, "x1": CX + 15.3, "y0": CY - 66.0, "y1": CY - 38.0}   # beside them, by the core
NCL_XL = (NCL_SHAFT["x0"] + NCL_SHAFT["x1"]) / 2.0     # the lift's axis (x)
NCL_YC = (NCL_SHAFT["y0"] + NCL_SHAFT["y1"]) / 2.0     # where a train stands in a bay and on the lift (its middle)
NCL_HW = 3.2                                       # the tube: outer half width ...
NCL_IN = 2.95                                      # ... the kit's walls' faces inside
NCL_BOT, NCL_TOP = 0.75, 5.0                       # its outer bottom under the deck, its outer top over it
NCL_SLATS = 4.85                                   # the slatted ceiling's top over the deck (trains' top 4.43)
NCL_GRADE = 0.10                                   # the climb
NCL_RC = 40.0                                      # the Penthouse and Palace spurs' turn off their loops
NCL_R1, NCL_R2, NCL_YS = 60.0, 25.0, -403.0        # the ring spurs: off the loop, east inside the ring's base, north
NCL_PIT, NCL_HEAD = 2.0, 0.9                       # the shaft under the lowest bay and over the highest
NCL_WALKS = {"PH": "Bridge D1 (cinema)", "RL": "Spoke walkway L (casino ring)", "PL": "Bridge D2 (galleria)",
             "RS": "Spoke walkway U (resort ring)"}
NCL_LINE_KIND = {"PH": "arc", "PL": "arc", "RL": "ring", "RS": "ring"}
NCL_CINEMA = (223.5, 3910.0)                       # the cinema's floor (r >= 223.5): the Penthouse spur's roof under it
NCL_RING_BASE = (381.5, 4047.5)                    # ring L's base (rays: its inner face r 381..383, its top 4048..4057)
NCL_SPEED = {"spur": 15.0, "accel": 1.0, "traverse": 2.0, "lift": 8.0, "lift_accel": 1.0, "dwell": 4.0}
NCL_COUNT = {"meshes": 0, "lights": 0, "loop_walls_removed": 0}


def _ncl_v(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _ncl_cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _ncl_unit(a):
    n = _mL.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / n, a[1] / n, a[2] / n)


def _ncl_put(path, ex, ey, ez, at_local, at_world, scale, app="default", name="ncart lift"):
    """Place a mesh whose local axes go to ex, ey, ez (orthonormal, right-handed) so that its local point at_local
    (unscaled) lands on at_world."""
    sx, sy, sz = scale
    lx, ly, lz = at_local[0] * sx, at_local[1] * sy, at_local[2] * sz
    piv = (at_world[0] - (ex[0] * lx + ey[0] * ly + ez[0] * lz), at_world[1] - (ex[1] * lx + ey[1] * ly + ez[1] * lz),
           at_world[2] - (ex[2] * lx + ey[2] * ly + ez[2] * lz))
    oid = p.mesh(path, piv, scale=(sx, sy, sz), app=app, name=name)
    q = _quat_basis25(ex, ey, ez)
    p.added[oid]["Transform"]["Rotation"] = {"IsIdentity": False, "X": round(q[0], 7), "Y": round(q[1], 7),
                                             "Z": round(q[2], 7), "W": round(q[3], 7)}
    NCL_COUNT["meshes"] += 1
    return oid


def _ncl_frame(A_, B_):
    """A chord's frame: u along it (3D), n to its left (level), up = u x n."""
    u = _ncl_unit(_ncl_v(B_, A_))
    h = _unitN((u[0], u[1]))
    n = (-h[1], h[0], 0.0)
    up = _ncl_unit(_ncl_cross(u, n))
    return u, n, up, _mL.sqrt(sum(c * c for c in _ncl_v(B_, A_)))


def _ncl_at(P_, n, up, t, z):
    return (P_[0] + n[0] * t + up[0] * z, P_[1] + n[1] * t + up[1] * z, P_[2] + n[2] * t + up[2] * z)


def ncl_tube_chord(A_, B_, nm, left=True, right=True, top_w=(NCL_HW, NCL_HW), lamp=False, track=True):
    """One chord of a spur's tube from A_ to B_ (3D points on its track, the deck): the track bed, the kit's walls
    inside, the slatted ceiling, white panels outside, a matte underside and top. left/right: build that side's walls
    (a turnout's or a bay's open side has none); top_w: the top's and the underside's reach to the left and right.
    r31: track=False -- no track bed (a bay: its track is the lift table's, which each game moves with the car)."""
    u, n, up, L3 = _ncl_frame(A_, B_)
    mu = (-u[0], -u[1], -u[2])
    mn = (-n[0], -n[1], -n[2])
    dn = (-up[0], -up[1], -up[2])
    # the track: the city's trough, flattened (0.61 m deep), its top the deck
    if track:
        _ncl_put(TROUGH, n, mu, up, (0.0, 0.0, 1.525), A_, (1.0, L3 / 15.0, 0.2), name=nm + " track")
    h_in = NCL_SLATS + NCL_BOT - 0.1
    if left:
        _ncl_put(MK % "wall_l600_h800_a", mu, mn, up, (0.0, 0.2, 0.0), _ncl_at(A_, n, up, NCL_IN, -NCL_BOT + 0.1),
                 (L3 / 6.0, 1.0, h_in / 7.8), name=nm + " wall")
        _ncl_put(A["AR_WALL"]["path"], u, n, up, (0.0, 0.202, 0.0), _ncl_at(B_, n, up, NCL_HW, -NCL_BOT),
                 (L3 / 6.001, 1.0, (NCL_BOT + NCL_TOP) / 4.001), name=nm + " skin")
    if right:
        _ncl_put(MK % "wall_l600_h800_a", u, n, up, (0.0, 0.2, 0.0), _ncl_at(B_, n, up, -NCL_IN, -NCL_BOT + 0.1),
                 (L3 / 6.0, 1.0, h_in / 7.8), name=nm + " wall")
        _ncl_put(A["AR_WALL"]["path"], mu, mn, up, (0.0, 0.202, 0.0), _ncl_at(A_, n, up, -NCL_HW, -NCL_BOT),
                 (L3 / 6.001, 1.0, (NCL_BOT + NCL_TOP) / 4.001), name=nm + " skin")
    wl, wr = top_w
    # the slatted ceiling inside (as in the loops' tunnels), the top and the underside outside
    _ncl_put(MK % "ceiling_l600_b", u, n, up, (0.0, 0.0, 0.0), _ncl_at(B_, n, up, NCL_IN, NCL_SLATS),
             (L3 / 6.0, 2.0 * NCL_IN / 6.0, 1.0), name=nm + " ceiling")
    _ncl_put(A["AR_FLOOR"]["path"], u, n, up, (0.0, 0.0, 0.003), _ncl_at(B_, n, up, wl, NCL_TOP),
             (L3 / 6.0, (wl + wr) / 6.0, 1.0), app="matte", name=nm + " top")
    _ncl_put(A["AR_FLOOR"]["path"], u, mn, dn, (0.0, 0.0, 0.003), _ncl_at(B_, n, up, -wr, -NCL_BOT),
             (L3 / 6.0, (wl + wr) / 6.0, 1.0), app="matte", name=nm + " underside")
    if lamp:
        m_ = ((A_[0] + B_[0]) / 2.0, (A_[1] + B_[1]) / 2.0, (A_[2] + B_[2]) / 2.0)
        p.light(_ncl_at(m_, n, up, -2.6, 3.6), 260, 9, color=(0.35, 0.55, 1.0), name=nm + " lamp")
        NCL_COUNT["lights"] += 1
    return L3


def ncl_end_wall(P_, d, w0, w1, z0, z1, nm):
    """A flat wall closing a tube across its way at P_ (level), facing back along -d: from w0 to w1 to the left of d."""
    u = (d[0], d[1], 0.0)
    n = (-d[1], d[0], 0.0)
    up = (0.0, 0.0, 1.0)
    mu = (-u[0], -u[1], 0.0)
    mn = (-n[0], -n[1], 0.0)
    # inside: the kit's wall facing -d; outside: a panel facing +d
    _ncl_put(MK % "wall_l600_h800_a", n, mu, up, (0.0, 0.2, 0.0), (P_[0] + n[0] * w1 - u[0] * 0.02, P_[1] + n[1] * w1 - u[1] * 0.02, z0),
             ((w1 - w0) / 6.0, 1.0, (z1 - z0) / 7.8), name=nm + " end wall")
    _ncl_put(A["AR_WALL"]["path"], mn, u, up, (0.0, 0.202, 0.0), (P_[0] + n[0] * w0 + u[0] * 0.22, P_[1] + n[1] * w0 + u[1] * 0.22, z0),
             ((w1 - w0) / 6.001, 1.0, (z1 - z0) / 4.001), name=nm + " end skin")


def _ncl_path_ring(R0, side):
    """The ring lines' spur: off the loop west of its station at -90 deg, a left turn (R1) to due east inside the
    ring's base at y CY+NCL_YS, east, a left turn (R2) to due north on the walkways' axis. -> (theta_j, pieces)"""
    v = (NCL_YS + NCL_R1) / (R0 - NCL_R1)
    th = -180.0 - _mL.degrees(_mL.asin(v))           # the west solution (asin's other branch)
    tj = _mL.radians(th)
    J = (CX + R0 * _mL.cos(tj), CY + R0 * _mL.sin(tj))
    h0 = th + 90.0
    C1 = (J[0] - NCL_R1 * _mL.sin(_mL.radians(h0)), J[1] + NCL_R1 * _mL.cos(_mL.radians(h0)))
    q1 = (C1[0], C1[1] - NCL_R1)
    xa = NCL_X0 - NCL_R2
    assert q1[0] < xa - 1.0, ("ring spur: no straight", q1, xa)
    C2 = (xa, CY + NCL_YS + NCL_R2)
    return th, [("arc", C1, NCL_R1, h0, 0.0), ("line", q1, (xa, CY + NCL_YS)), ("arc", C2, NCL_R2, 0.0, 90.0),
                ("line", (NCL_X0, CY + NCL_YS + NCL_R2), (NCL_X0, NCL_SHAFT["y1"]))]


def _ncl_path_arc(R0):
    """The Penthouse and Palace spurs: off the loop with one left turn (NCL_RC) to due north on the walkways' axis."""
    v = (NCL_X0 - CX - NCL_RC) / (R0 - NCL_RC)
    th = -_mL.degrees(_mL.acos(v))
    tj = _mL.radians(th)
    C = (CX + (R0 - NCL_RC) * _mL.cos(tj), CY + (R0 - NCL_RC) * _mL.sin(tj))
    return th, [("arc", C, NCL_RC, th + 90.0, 90.0), ("line", (NCL_X0, C[1]), (NCL_X0, NCL_SHAFT["y1"]))]


def _ncl_sample(pieces, step=0.5):
    """Dense points (x, y, heading deg) along the pieces."""
    out = []
    for pc in pieces:
        if pc[0] == "arc":
            _, C, R, h0, h1 = pc
            n = max(2, int(_mL.ceil(abs(_mL.radians(h1 - h0)) * R / step)))
            for k in range(n + 1):
                h = h0 + (h1 - h0) * k / n
                hr = _mL.radians(h)
                out.append((C[0] + R * _mL.sin(hr), C[1] - R * _mL.cos(hr), h, "arc"))
        else:
            _, a, b = pc
            L_ = _mL.hypot(b[0] - a[0], b[1] - a[1])
            hd = _mL.degrees(_mL.atan2(b[1] - a[1], b[0] - a[0]))
            n = max(1, int(_mL.ceil(L_ / step)))
            for k in range(n + 1):
                out.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, hd, "line"))
    pts = [out[0]]
    for q in out[1:]:
        if _mL.hypot(q[0] - pts[-1][0], q[1] - pts[-1][1]) > 1e-6:
            pts.append(q)
    return pts


def _ncl_loop_dist(x, y, R0):
    return R0 - _mL.hypot(x - CX, y - CY)


def _ncl_loop_s(LN, P_, track="A"):
    """The point's place along the loop (its polyline's arc length) and its distance off it (r32: track "B": B's)."""
    best = None
    V, LL = (LN["verts"], LN["len"]) if track == "A" else (LN["vertsB"], LN["lenB"])
    for i in range(len(V)):
        a, b = V[i], V[(i + 1) % len(V)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((P_[0] - a[0]) * dx + (P_[1] - a[1]) * dy) / L2))
        q = (a[0] + dx * t, a[1] + dy * t)
        d = _mL.hypot(P_[0] - q[0], P_[1] - q[1])
        if best is None or d < best[0]:
            best = (d, LL[i] + _mL.sqrt(L2) * t)
    return best[1], best[0]


# r32: where track B runs inside a loop (the Ring and Resort Lines), the spur leaving A inwards crosses B on the level
# inside the loop's tunnel. Its tube keeps clear of B's trains (their sides 2.58 m from B's middle, 0.25 m more): its left
# wall only once the spur is NCLB_LEFT off A (the wall then stands where B's inner wall runs), its right wall (and the
# lamps on it) only once NCLB_RIGHT off A; its track bed, slatted ceiling (over the trains' tops), top and underside as
# before. B's inner wall goes between those two points (the spur passes through it there).
NCLB_ENV = 2.58 + 0.25
NCLB_LEFT = lambda tB: tB + NCLB_ENV - NCL_IN          # the left wall's face outside B's envelope
NCLB_RIGHT = lambda tB: tB + NCLB_ENV + NCL_HW         # the right wall's skin outside it


NCL_CHORDS = {}                                    # r31: each spur's chords (3D points on its deck), for build31
NCL_CROSS = {}                                     # r32: where a spur crosses track B (the Ring and Resort Lines)
NCL_FLOORS = {}
for _lid, _wn in NCL_WALKS.items():
    _fb = [c_ for c_ in _MAINN.collisions.values() if c_.get("Name") == _wn + " floor collision"]
    assert _fb, ("ncart lift: no floor collision for", _wn)
    NCL_FLOORS[_lid] = min(c_["Transform"]["Position"]["Z"] - c_["Shapes"][0]["HalfExtents"]["Z"] for c_ in _fb)

p.folder("CP NCART train elevator (r29b)", "#9AA4B4")
NCL_REC = {"shaft": None, "landings": {}, "spurs": {}, "speed": dict(NCL_SPEED),
           "bay": {"y": round(NCL_YC, 3), "x_spur": round(NCL_X0, 3), "x_lift": round(NCL_XL, 3),
                   "y0": NCL_SHAFT["y0"], "y1": NCL_SHAFT["y1"]}}
for LN in NC_LINES_BUILT:
    lid, R0, z0 = LN["id"], LN["r"], LN["z"]["deck"]
    z_hug = NCL_FLOORS[lid] - 0.05 - NCL_TOP                  # the tube's top just under the walkway's floor
    if NCL_LINE_KIND[lid] == "arc":
        th_j, pieces = _ncl_path_arc(R0)
    else:
        th_j, pieces = _ncl_path_ring(R0, 1)
    # the turnout: the junction clear of the loop's stations (their chords and stubs)
    for sid_, snm_, sth_ in LN["stations"]:
        half_ = _mL.degrees(_mL.asin(NC_ST_LEN / 2.0 / R0))
        assert abs(((th_j - sth_ + 180.0) % 360.0) - 180.0) > half_ + 1.0, ("ncart lift: turnout in a station", lid, sid_, th_j)
    pts = _ncl_sample(pieces)
    S_ = [0.0]
    for i in range(1, len(pts)):
        S_.append(S_[-1] + _mL.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    L_tot = S_[-1]
    # the turnout zone: until the spur's tube is clear of the loop's (6.4 m apart, a little more). r32: where track B runs
    # inside the loop (the Ring and Resort Lines) the spur crosses it on the level and runs beside it a while (their
    # straight east along the ring's base): it stays on the level until its tube's skin is clear of B's trains too
    # (NCLB_RIGHT off A) -- climbing any sooner its deck rose into B's cars (the world checks' way of the trains, r32)
    _tB0 = LN.get("tB", 0.0)
    _clear0 = 2.0 * NCL_HW + 0.4 if _tB0 <= 0 else max(2.0 * NCL_HW + 0.4, NCLB_RIGHT(_tB0))
    s_t = next(S_[i] for i in range(len(pts)) if _ncl_loop_dist(pts[i][0], pts[i][1], R0) >= _clear0)
    s_c = s_t + 5.0                                           # the climb starts here
    s_h = s_c + (z_hug - z0) / NCL_GRADE                      # ... and ends here
    assert z_hug > z0, (lid, z_hug, z0)

    def z_at(s, z0=z0, s_c=s_c, s_h=s_h, z_hug=z_hug):
        return z0 if s <= s_c else (z_hug if s >= s_h else z0 + NCL_GRADE * (s - s_c))

    # the bay: the last stretch (the shaft's length) level, under the walkway, beside the shaft
    s_bay = L_tot - (NCL_SHAFT["y1"] - NCL_SHAFT["y0"])       # where the bay starts (its south end); it runs to the end
    s_stop = L_tot - (NCL_SHAFT["y1"] - NCL_YC)               # where a train stands in it (its middle)
    assert s_h < s_bay - 5.0, ("ncart lift: the climb runs into the bay", lid, s_h, s_bay)
    # constraints met: under the cinema the Penthouse spur's roof under its floor; the Ring spur inside ring L's base
    for i in range(0, len(pts), 4):
        x_, y_ = pts[i][0], pts[i][1]
        r_ = _mL.hypot(x_ - CX, y_ - CY)
        top_ = z_at(S_[i]) + NCL_TOP
        if lid == "PH" and r_ >= NCL_CINEMA[0]:
            assert top_ < NCL_CINEMA[1] - 0.2, ("ncart lift: the Penthouse spur through the cinema's floor", r_, top_)
        if lid == "RL" and r_ >= NCL_RING_BASE[0]:
            assert top_ < NCL_RING_BASE[1], ("ncart lift: the Ring spur out of ring L's base", r_, top_)
    # the chords: every 6 m on the turns, 12 m on the straights, and at the profile's corners and the bay's end
    cuts = {0.0, L_tot, s_t, s_c, min(s_h, L_tot), s_bay}
    last = 0.0
    for i in range(1, len(pts)):
        lim = 6.0 if pts[i][3] == "arc" else 12.0
        if S_[i] - last >= lim - 1e-6:
            cuts.add(S_[i])
            last = S_[i]
    cuts = sorted(c_ for c_ in cuts if 0.0 <= c_ <= L_tot)
    cuts = [c_ for k_, c_ in enumerate(cuts) if k_ == 0 or c_ - cuts[k_ - 1] > 0.5 or c_ in (L_tot, s_bay)]

    def xy_at(s):
        k = max(0, min(len(S_) - 2, next((i for i in range(1, len(S_)) if S_[i] >= s), len(S_) - 1) - 1))
        f = (s - S_[k]) / max(1e-9, S_[k + 1] - S_[k])
        return (pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f)

    V3 = [xy_at(c_) + (z_at(c_),) for c_ in cuts]
    # r31: the chords as built (build31_ncart_clear.py cuts the station's hull out of each one's inside)
    NCL_CHORDS[lid] = {"V3": [tuple(v_) for v_ in V3], "s": list(cuts), "s_bay": s_bay, "s_t": s_t, "line": LN["name"]}
    nm = "ncart %s train elevator spur" % LN["name"].lower()
    p.folder("CP NCART %s train elevator spur (r29b)" % LN["name"], LN["color"])
    n_ch = 0
    _tB = LN.get("tB", 0.0)
    _crossB = _tB > 0                                         # r32: the spur crosses track B (B inside the loop)
    for k in range(len(V3) - 1):
        A_, B_ = V3[k], V3[k + 1]
        sm = (cuts[k] + cuts[k + 1]) / 2.0
        mx_, my_ = xy_at(sm)
        d_ = _ncl_loop_dist(mx_, my_, R0)
        in_turnout = d_ < 2.0 * NCL_HW + 0.2
        in_bay = cuts[k] >= s_bay - 1e-6
        right = not in_turnout and not in_bay
        left = True
        if _crossB:
            left = min(_ncl_loop_dist(V3[k][0], V3[k][1], R0), _ncl_loop_dist(V3[k + 1][0], V3[k + 1][1], R0)) >= NCLB_LEFT(_tB)
            right = right and min(_ncl_loop_dist(V3[k][0], V3[k][1], R0),
                                  _ncl_loop_dist(V3[k + 1][0], V3[k + 1][1], R0)) >= NCLB_RIGHT(_tB)
        top_w = (NCL_HW, NCL_HW + (NCL_SHAFT["x0"] - (NCL_X0 + NCL_HW)) if in_bay else NCL_HW)
        # r31: the bay's track is the lift table's (client/ncart.lua: it moves with the car onto the traverser and the lift)
        ncl_tube_chord(A_, B_, nm, left=left, right=right, top_w=top_w, lamp=(n_ch % 4 == 1 and (right or not _crossB)),
                       track=not in_bay)
        n_ch += 1
    # the bay: closed at its north end (across the tube and the strip to the shaft) and the strip's south end
    zb = z_hug
    ncl_end_wall((NCL_X0, NCL_SHAFT["y1"]), (0.0, 1.0), -(NCL_SHAFT["x0"] - NCL_X0), NCL_HW, zb - NCL_BOT, zb + NCL_TOP,
                 nm + " bay")
    ncl_end_wall((NCL_X0, NCL_SHAFT["y0"]), (0.0, -1.0), NCL_HW, NCL_SHAFT["x0"] - NCL_X0, zb - NCL_BOT, zb + NCL_TOP,
                 nm + " bay")
    p.light((NCL_X0, NCL_YC, zb + 3.8), 420, 12, temp=5600, name=nm + " bay light")
    NCL_COUNT["lights"] += 1
    # the loop's own tunnel: its inner wall goes where the spur leaves it (the turnout's open side) -- chord by chord;
    # what of a chord's wall lies before the junction or beyond the nose (where the spur's own right wall begins) is
    # put back
    jx, jy = pts[0][0], pts[0][1]
    s_loop, off_ = _ncl_loop_s(LN, (jx, jy))
    i_nose = next(i for i in range(len(pts)) if S_[i] >= s_t)
    s_nose, _ = _ncl_loop_s(LN, (pts[i_nose][0], pts[i_nose][1]))
    _stch = set(LN["st_edge"].values())
    _szT = (LN["z"]["tun_roof"] + 0.3 - (LN["z"]["trough"] - 1.6)) / 7.8
    # r32: the inner wall the spur leaves through: A's (track B outside the loop) or, B inside, B's -- from where the spur's
    # left wall reaches B's inner wall to where its right wall begins
    _WV, _WL, _wtr = LN["verts"], LN["len"], "A"
    _w_from, _w_to = s_loop, s_nose
    if _crossB:
        _WV, _WL, _wtr = LN["vertsB"], LN["lenB"], "B"
        i_l = next(i for i in range(len(pts)) if _ncl_loop_dist(pts[i][0], pts[i][1], R0) >= NCLB_LEFT(_tB))
        i_r = next(i for i in range(len(pts)) if _ncl_loop_dist(pts[i][0], pts[i][1], R0) >= NCLB_RIGHT(_tB))
        _w_from, _ = _ncl_loop_s(LN, (pts[i_l][0], pts[i_l][1]), "B")
        _w_to, _ = _ncl_loop_s(LN, (pts[i_r][0], pts[i_r][1]), "B")
        NCL_CROSS[lid] = {"left_from": round(S_[i_l], 2), "right_from": round(S_[i_r], 2), "B_wall": [round(_w_from, 2), round(_w_to, 2)]}
    gone, back = [], 0
    for i in range(len(_WV)):
        if i in _stch:
            continue
        s0_, s1_ = _WL[i], _WL[i + 1]
        if s1_ < _w_from - 1.0 or s0_ > _w_to + 1.0:
            continue
        C_ = _FrN(_WV[i], _WV[(i + 1) % len(_WV)])
        px_, py_ = C_.xy(-0.15, 3.2)                           # its inner wall's pivot (the loop's tunnel code)
        hit = [k_ for k_, o_ in p.added.items() if o_.get("Name") == "ncart tunnel wall"
               and abs(obj_pos(o_)[0] - px_) < 0.02 and abs(obj_pos(o_)[1] - py_) < 0.02]
        assert len(hit) == 1, ("ncart lift: the loop's inner wall piece", lid, i, len(hit))
        p.delete(hit[0])
        gone.append(hit[0])
        for a_, b_ in ((s0_ - 0.15, _w_from), (_w_to, s1_ + 0.15)):        # before the junction, beyond the nose
            a_, b_ = max(a_, s0_ - 0.15), min(b_, s1_ + 0.15)
            if b_ - a_ > 0.3:
                C_.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, a_ - s0_, 3.0, LN["z"]["trough"] - 1.6,
                       scale=((b_ - a_) / 6.0, 1.0, _szT), name="ncart tunnel wall")
                back += 1
    assert gone, ("ncart lift: no loop wall at the turnout", lid)
    NCL_COUNT["loop_walls_removed"] += len(gone)
    path3 = []
    for k in range(0, len(pts), 8):
        path3.append([round(pts[k][0], 3), round(pts[k][1], 3), round(z_at(S_[k]), 3)])
    if path3[-1][:2] != [round(pts[-1][0], 3), round(pts[-1][1], 3)]:
        path3.append([round(pts[-1][0], 3), round(pts[-1][1], 3), round(z_at(L_tot), 3)])
    NCL_REC["spurs"][lid] = {"junction": {"th": round(th_j, 3), "xy": [round(jx, 3), round(jy, 3)], "loop_s": round(s_loop, 3),
                                          "off": round(off_, 3)},
                             "length": round(L_tot, 3), "turnout": round(s_t, 2), "climb": [round(s_c, 2), round(s_h, 2)],
                             "bay": round(s_bay, 2), "stop": round(s_stop, 2), "nose_loop_s": round(s_nose, 3),
                             "deck": round(z0, 3), "landing": round(z_hug, 3), "path": path3, "walkway": NCL_WALKS[lid]}
    NCL_REC["landings"][lid] = round(z_hug, 3)
    _logN("train elevator: %s spur off its loop at %.2f deg (loop s %.1f, %.2f m off its line), %.1f m to the bay under "
          "the %s (turnout %.1f m, climb %.1f..%.1f m at %d %%: deck %.2f -> %.2f, its top %.2f under the floor at %.2f); "
          "%d chords, %d of the loop's inner wall pieces taken out (%d put back short)" % (
              LN["name"], th_j, s_loop, off_, L_tot, NCL_WALKS[lid], s_t, s_c, s_h, int(NCL_GRADE * 100), z0, z_hug,
              z_hug + NCL_TOP, NCL_FLOORS[lid], n_ch, len(gone), back))

# ---- the shaft: a slim tower beside the walkways by the core (the lift shafts' panels and glowing corner lines)
_lz = sorted(NCL_REC["landings"].values())
SH_ = dict(NCL_SHAFT)
SH_["z0"] = round(_lz[0] - NCL_BOT - NCL_PIT, 3)
SH_["z1"] = round(_lz[-1] + NCL_TOP + NCL_HEAD, 3)
for _lid2, _wn2 in NCL_WALKS.items():
    assert SH_["z1"] < NCL_FLOORS["RS"] + 1.0 - 0.05, ("the shaft's top under the resort walkway's floor", SH_["z1"])


def ncl_face(pa, pb, z0, z1, out, holes, nm, app="default"):
    """A face of the shaft from pa to pb (level), facing out, z0..z1, its full width open over the holes' z spans:
    Arasaka panels of at most 6 m x 8 m (their face out)."""
    d = _unitN((pb[0] - pa[0], pb[1] - pa[1]))
    W = _mL.hypot(pb[0] - pa[0], pb[1] - pa[1])
    n_ = max(1, int(_mL.ceil(W / 6.0 - 1e-6)))
    w = W / n_
    bands, z = [], z0
    for h0, h1 in sorted(holes):
        if h0 > z:
            bands.append((z, h0))
        z = max(z, h1)
    if z < z1:
        bands.append((z, z1))
    up = (0.0, 0.0, 1.0)
    ey = (out[0], out[1], 0.0)
    ex = _ncl_cross(ey, up)                       # local x: along the face (the piece runs back from its pivot)
    cnt = 0
    for b0, b1 in bands:
        nr = max(1, int(_mL.ceil((b1 - b0) / 8.0 - 1e-6)))
        hr = (b1 - b0) / nr
        for r in range(nr):
            for k in range(n_):
                # the piece spans local x -6..0: from pivot - 6 ex back to the pivot
                e0 = (pa[0] + d[0] * w * k, pa[1] + d[1] * w * k)
                e1 = (pa[0] + d[0] * w * (k + 1), pa[1] + d[1] * w * (k + 1))
                end = e1 if ex[0] * d[0] + ex[1] * d[1] > 0 else e0
                _ncl_put(A["AR_WALL"]["path"], ex, ey, up, (0.0, 0.202, 0.0), (end[0], end[1], b0 + hr * r),
                         (w / 6.001, 1.0, hr / 4.001), app=app, name=nm)
                cnt += 1
    return cnt


p.folder("CP NCART train elevator shaft (r29b)", "#9AA4B4")
_c = {"sw": (SH_["x0"], SH_["y0"]), "se": (SH_["x1"], SH_["y0"]), "ne": (SH_["x1"], SH_["y1"]), "nw": (SH_["x0"], SH_["y1"])}
_holes = [(z_ - NCL_BOT, z_ + NCL_TOP) for z_ in _lz]
_np = 0
_np += ncl_face(_c["sw"], _c["se"], SH_["z0"], SH_["z1"], (0.0, -1.0), [], "ncart train elevator shaft south")
_np += ncl_face(_c["se"], _c["ne"], SH_["z0"], SH_["z1"], (1.0, 0.0), [], "ncart train elevator shaft east")
_np += ncl_face(_c["ne"], _c["nw"], SH_["z0"], SH_["z1"], (0.0, 1.0), [], "ncart train elevator shaft north")
_np += ncl_face(_c["nw"], _c["sw"], SH_["z0"], SH_["z1"], (-1.0, 0.0), _holes, "ncart train elevator shaft west")
NCL_COUNT["shaft_panels"] = _np
_faces = [(_c["sw"], _c["se"], (0.0, -1.0)), (_c["se"], _c["ne"], (1.0, 0.0)), (_c["ne"], _c["nw"], (0.0, 1.0)),
          (_c["nw"], _c["sw"], (-1.0, 0.0))]
NCL_COUNT["corner_lines"] = corner_lines(_c, _faces, SH_["z0"], SH_["z1"], "ncart train elevator shaft corner light")
_sw, _sl = SH_["x1"] - SH_["x0"], SH_["y1"] - SH_["y0"]
place_anchor(p, A["AR_FLOOR"], (0.0, 0.0, 0.003), (SH_["x1"], SH_["y1"], SH_["z1"]), scale=(_sw / 6.0, _sl / 6.0, 1.0),
             app="mikoshi_white", name="ncart train elevator shaft roof")
place_anchor(p, A["AR_FLOOR"], (0.0, 0.0, 0.003), (SH_["x1"], SH_["y0"], SH_["z0"]), pitch=180, scale=(_sw / 6.0, _sl / 6.0, 1.0),
             app="matte", name="ncart train elevator shaft underside")
for z_ in _lz:
    p.light((NCL_XL, NCL_YC, z_ + 4.2), 300, 10, temp=5600, name="ncart train elevator shaft landing light")
    NCL_COUNT["lights"] += 1
NCL_REC["shaft"] = {k_: round(v_, 3) for k_, v_ in SH_.items()}
NCL_REC["shaft"].update({"xc": round(NCL_XL, 3), "yc": round(NCL_YC, 3)})
NCL_REC["train"] = {"units": 1, "unit_len": NC_TRAIN_UNIT_LEN if "NC_TRAIN_UNIT_LEN" in globals() else 20.747}
NCL_REC["counts"] = dict(NCL_COUNT)
_logN("train elevator: the shaft x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f beside the south walkways (landings %s), %d "
      "panels, %d corner-light pieces; %d meshes, %d lights in all; %d of the loops' inner wall pieces taken out" % (
          SH_["x0"], SH_["x1"], SH_["y0"], SH_["y1"], SH_["z0"], SH_["z1"],
          ", ".join("%s %.2f" % (k_, v_) for k_, v_ in sorted(NCL_REC["landings"].items(), key=lambda kv: kv[1])),
          NCL_COUNT["shaft_panels"], NCL_COUNT["corner_lines"], NCL_COUNT["meshes"], NCL_COUNT["lights"],
          NCL_COUNT["loop_walls_removed"]))
