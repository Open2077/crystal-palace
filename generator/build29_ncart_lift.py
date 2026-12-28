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
NCL_HW = 3.2                                       # the tube: outer half width where it is narrowest ...
NCL_IN = 2.95                                      # ... the kit's walls' faces inside there
# r42 (the owner, 2026-12-27: "there are some occlusions along ncart track ... fix"): the car swept along the four spurs
# against the triangles of everything round them (on the owner's PC) ran through the tubes' outer walls on every turn --
# 20.7 m long, its ends swing 1 m out on a 40 m turn, 2 m on the ring spurs' 25 m one -- through the slats where the
# climb begins and ends, and, on the Ring and Resort Lines, along the plane of the south station's track wall for 28 m
# (their way east at y CY - 403 is that wall's). Now the turns are gentler, the ring spurs run 4.5 m further in, and the
# tube's walls stand NCL_ROOM clear of what the cars sweep (nc_track.Reach), chord by chord.
NCL_ROOM = 0.30                                    # between a car's side as it swings by and the wall's face
NCL_SKIN = NCL_HW - NCL_IN                         # the outer panels this far behind the inside's faces
NCL_BOT, NCL_TOP = 0.75, 5.2                       # its outer bottom under the deck, its outer top over it (r42: 5.0)
NCL_SLATS = 5.05                                   # the slatted ceiling's top over the deck, 0.3 m deep (trains' top 4.43, up
                                                   # 0.15 more on their bogies where the climb begins; r42: 4.85)
NCL_GRADE = 0.10                                   # the climb
NCL_RC = 60.0                                      # the Penthouse and Palace spurs' turn off their loops (r42: 40)
NCL_R1, NCL_R2, NCL_YS = 60.0, 45.0, -398.5        # the ring spurs: off the loop, east inside the ring's base, north (r42: the
                                                   # second turn 25 -> 45 m, the way east -403 -> -398.5)
NCL_PIT, NCL_HEAD = 2.0, 0.9                       # the shaft under the lowest bay and over the highest
NCL_WALKS = {"PH": "Bridge D1 (cinema)", "RL": "Spoke walkway L (casino ring)", "PL": "Bridge D2 (galleria)",
             "RS": "Spoke walkway U (resort ring)"}
NCL_LINE_KIND = {"PH": "arc", "PL": "arc", "RL": "ring", "RS": "ring"}
NCL_CINEMA = (223.5, 3910.0)                       # the cinema's floor (r >= 223.5): the Penthouse spur's roof under it
NCL_RING_BASE = (381.5, 4047.5)                    # ring L's base (rays: its inner face r 381..383, its top 4048..4057)
NCL_SPEED = {"spur": 12.0, "accel": 1.0, "traverse": 2.0, "lift": 8.0, "lift_accel": 1.0, "dwell": 4.0}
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


def _ncl_side(PA, PB, hand, nm, skin=True):
    """One side of a tube from PA to PB (the inside face's foot on the deck, 3D): the kit's wall, its face to the track,
    and the white panel outside, NCL_SKIN behind it. hand: +1 the side to the left of the way, -1 to its right."""
    u, n, up, L3 = _ncl_frame(PA, PB)
    mu = (-u[0], -u[1], -u[2])
    mn = (-n[0], -n[1], -n[2])
    h_in = NCL_SLATS + NCL_BOT - 0.1
    if hand > 0:
        _ncl_put(MK % "wall_l600_h800_a", mu, mn, up, (0.0, 0.2, 0.0), _ncl_at(PA, n, up, 0.0, -NCL_BOT + 0.1),
                 (L3 / 6.0, 1.0, h_in / 7.8), name=nm + " wall")
        _ncl_put(A["AR_WALL"]["path"], u, n, up, (0.0, 0.202, 0.0), _ncl_at(PB, n, up, NCL_SKIN, -NCL_BOT),
                 (L3 / 6.001, 1.0, (NCL_BOT + NCL_TOP) / 4.001), name=nm + " skin")
    else:
        _ncl_put(MK % "wall_l600_h800_a", u, n, up, (0.0, 0.2, 0.0), _ncl_at(PB, n, up, 0.0, -NCL_BOT + 0.1),
                 (L3 / 6.0, 1.0, h_in / 7.8), name=nm + " wall")
        if skin:
            _ncl_put(A["AR_WALL"]["path"], mu, mn, up, (0.0, 0.202, 0.0), _ncl_at(PA, n, up, -NCL_SKIN, -NCL_BOT),
                     (L3 / 6.001, 1.0, (NCL_BOT + NCL_TOP) / 4.001), name=nm + " skin")


def ncl_tube_chord(A_, B_, nm, nA, nB, wA, wB, left=True, right=True, top_w=None, lamp=False, track=True, ext=(0.0, 0.0),
                   odd=False, low=0.0, skin_right=True):
    """One chord of a spur's tube from A_ to B_ (3D points on its track, the deck): the track bed, the kit's walls
    inside, the slatted ceiling, white panels outside, a matte underside and top. nA, nB: the ends' lefts (mitred with the
    next chords'); wA, wB: the inside's half widths there (left, right; r42). left/right: build that side's walls (a
    turnout's or a bay's open side has none); top_w: the top's and the underside's reach to the left and right. ext: the
    flat pieces run this far past the ends (a turn's outer side would show a wedge otherwise), odd: every second chord's
    lie 4 mm higher (they overlap at a turn's inner side). low: the track bed this much lower (at a turnout, under the loop's).
    skin_right=False: no white panel behind the right wall (it would stand in the loop's tunnel by the nose).
    r31: track=False -- no track bed (a bay: its track is the lift table's, which each game moves with the car)."""
    u, n, up, L3 = _ncl_frame(A_, B_)
    mu = (-u[0], -u[1], -u[2])
    mn = (-n[0], -n[1], -n[2])
    dn = (-up[0], -up[1], -up[2])
    e0, e1 = ext
    lift = 0.004 if odd else 0.0
    A2 = (A_[0] - u[0] * e0, A_[1] - u[1] * e0, A_[2] - u[2] * e0)
    B2 = (B_[0] + u[0] * e1, B_[1] + u[1] * e1, B_[2] + u[2] * e1)
    LL = L3 + e0 + e1
    # the track: the city's trough, flattened (0.61 m deep), its top the deck
    if track:
        _ncl_put(TROUGH, n, mu, up, (0.0, 0.0, 1.525), _ncl_at(A2, n, up, 0.0, lift - low), (1.0, LL / 15.0, 0.2), name=nm + " track")

    def foot(P_, m, w):
        return (P_[0] + m[0] * w, P_[1] + m[1] * w, P_[2])
    if left:
        _ncl_side(foot(A_, nA, wA[0]), foot(B_, nB, wB[0]), 1, nm)
    if right:
        _ncl_side(foot(A_, nA, -wA[1]), foot(B_, nB, -wB[1]), -1, nm, skin_right)
    il, ir = max(wA[0], wB[0]), max(wA[1], wB[1])
    wl, wr = top_w or (il + NCL_SKIN, ir + NCL_SKIN)
    # the slatted ceiling inside (as in the loops' tunnels), the top and the underside outside
    _ncl_put(MK % "ceiling_l600_b", u, n, up, (0.0, 0.0, 0.0), _ncl_at(B2, n, up, il, NCL_SLATS + lift),
             (LL / 6.0, (il + ir) / 6.0, 1.0), name=nm + " ceiling")
    _ncl_put(A["AR_FLOOR"]["path"], u, n, up, (0.0, 0.0, 0.003), _ncl_at(B2, n, up, wl, NCL_TOP + lift),
             (LL / 6.0, (wl + wr) / 6.0, 1.0), app="matte", name=nm + " top")
    _ncl_put(A["AR_FLOOR"]["path"], u, mn, dn, (0.0, 0.0, 0.003), _ncl_at(B2, n, up, -wr, -NCL_BOT - lift),
             (LL / 6.0, (wl + wr) / 6.0, 1.0), app="matte", name=nm + " underside")
    if lamp:
        m_ = ((A_[0] + B_[0]) / 2.0, (A_[1] + B_[1]) / 2.0, (A_[2] + B_[2]) / 2.0)
        p.light(_ncl_at(m_, n, up, -min(wA[1], wB[1]) + 0.3, 3.6), 260, 9, color=(0.35, 0.55, 1.0), name=nm + " lamp")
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
# inside the loop's tunnel. Its left wall stands only from where it would come behind B's own inner wall, its right wall
# (and the lamps on it) only from where it is clear of that wall; its track bed, slatted ceiling (over the trains' tops),
# top and underside as before. B's inner wall goes between those two points (the spur passes through it there).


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
def _ncl_in(T, x, y):
    """how far a point lies to the left (inwards) of a loop's way, and the way's place there"""
    u, d = T.near(x, y)
    a_, b_ = T.at(u - 0.5)[0], T.at(u + 0.5)[0]
    m_ = T.at(u)[0]
    left = (b_[0] - a_[0]) * (y - m_[1]) - (b_[1] - a_[1]) * (x - m_[0]) > 0
    return (d if left else -d), u


for LN in NC_LINES_BUILT:
    lid, R0, z0 = LN["id"], LN["r"], LN["z"]["deck"]
    z_hug = NCL_FLOORS[lid] - 0.05 - NCL_TOP                  # the tube's top just under the walkway's floor
    _TA, _TB = NCT.Track(LN["verts"], True), NCT.Track(LN["vertsB"], True)       # the ways the trains run
    # the spur's way (level): off the loop's own way at the turnout; the ring lines' by two turns (east inside the ring's
    # base, north), the other two's by one
    if NCL_LINE_KIND[lid] == "arc":
        s_loop, J_, h_j, th_j, xy_ = NCT.spur_arc(_TA, NCL_RC, NCL_X0, NCL_SHAFT["y1"], CX, CY)
    else:
        s_loop, J_, h_j, th_j, xy_ = NCT.spur_ring(_TA, NCL_R1, NCL_R2, CY + NCL_YS, NCL_X0, NCL_SHAFT["y1"], CX, CY)
    off_ = _ncl_loop_s(LN, J_)[1]
    # the turnout: the junction clear of the loop's stations (their straights)
    for sid_, snm_, sth_ in LN["stations"]:
        half_ = _mL.degrees(_mL.asin(NCT.EASE_E / R0))
        assert abs(((th_j - sth_ + 180.0) % 360.0) - 180.0) > half_ + 1.0, ("ncart lift: turnout in a station", lid, sid_, th_j)
    # its track begins LEAD m back along the loop (r42): the cars come onto it, and leave it, without a step
    _lead = NCT.lead_in(LN["verts"], LN["len"], s_loop)
    _n_lead = len(_lead)
    _all = _lead + [tuple(q_) for q_ in xy_]
    _lead_len = sum(_mL.hypot(b_[0] - a_[0], b_[1] - a_[1]) for a_, b_ in zip(_all[:_n_lead], _all[1:_n_lead + 1]))
    T2_ = NCT.Track(_all, False, u0=-_lead_len)
    L_tot = T2_.L - _lead_len
    s_bay = L_tot - (NCL_SHAFT["y1"] - NCL_SHAFT["y0"])       # where the bay starts (its south end); it runs to the end
    s_stop = L_tot - (NCL_SHAFT["y1"] - NCL_YC)               # where a train stands in it (its middle)
    # what the car sweeps along it (its middle from RAMP_IN before the turnout to where it stands in the bay)
    _q = NCT.np.arange(-NCT.RAMP_IN, s_stop + 0.01, 0.5)
    RR_ = NCT.Reach(*T2_.outline(_q))
    _tB = LN.get("tB", 0.0)
    _crossB = _tB > 0                                         # r32: the spur crosses track B (B inside the loop)
    _Tw, _wtr = (_TB, "B") if _crossB else (_TA, "A")         # the loop's inner wall is this track's

    def _turns(d0, d1):
        """does the way turn between d0 and d1?"""
        f_ = T2_.car(NCT.np.array([d0, (d0 + d1) / 2.0, d1]), 1.0)[1]
        return abs(f_[0][0] * f_[2][1] - f_[0][1] * f_[2][0]) > (d1 - d0) / 500.0

    def _cut(ds_):
        """chords between the given places: at most 5 m where the way turns, 12 m on the straights"""
        out_ = []
        for d0, d1 in zip(ds_, ds_[1:]):
            n_ = max(1, int(_mL.ceil((d1 - d0) / 1.0 - 1e-9)))
            fine = any(_turns(d0 + (d1 - d0) * k_ / n_, d0 + (d1 - d0) * (k_ + 1) / n_) for k_ in range(n_))
            m_ = max(1, int(_mL.ceil((d1 - d0) / (5.0 if fine else 12.0) - 1e-9)))
            out_ += [d0 + (d1 - d0) * k_ / m_ for k_ in range(m_)]
        return out_ + [ds_[-1]]

    def _widths(ds_):
        """each place's inside half widths (left, right): what the cars sweep past the chords either side of it, and NCL_ROOM"""
        V_ = [tuple(float(v_) for v_ in q_) for q_ in T2_.at(NCT.np.array(ds_))]
        c_ = [RR_.beside(a_, b_) for a_, b_ in zip(V_, V_[1:])]
        out_ = []
        for i_ in range(len(V_)):
            w_ = []
            for k_ in (0, 1):
                r_ = [c_[j_][k_] for j_ in (i_ - 1, i_) if 0 <= j_ < len(c_) and c_[j_][k_] is not None]
                w_.append(max([NCL_IN] + [v_ + NCL_ROOM for v_ in r_]))
            out_.append(tuple(w_))
        return V_, out_
    # where its walls begin: the left one flush with the loop's inner wall (at the turnout, or where it comes out behind
    # track B's), the right one where its face stands clear behind that wall's -- the nose; its panel and the climb once the
    # whole tube is clear of the loop's
    _d0 = _cut([0.0, s_bay, L_tot])
    _V0, _W0 = _widths(_d0)

    def _w_at(d, k_):
        i_ = max(0, min(len(_d0) - 2, int(NCT.np.searchsorted(_d0, d)) - 1))
        f_ = (d - _d0[i_]) / (_d0[i_ + 1] - _d0[i_])
        return _W0[i_][k_] + (_W0[i_ + 1][k_] - _W0[i_][k_]) * f_

    def _in_at(d):
        q_ = T2_.at(d)[0]
        return _ncl_in(_Tw, float(q_[0]), float(q_[1]))[0]

    def _first(cond, step=0.5):
        d = 0.0
        while not cond(d):
            d += step
            assert d < 160.0, ("ncart lift: the spur never leaves its loop's tunnel", lid)
        lo_, hi_ = max(0.0, d - step), d
        for _ in range(30):
            m_ = (lo_ + hi_) / 2.0
            if cond(m_):
                hi_ = m_
            else:
                lo_ = m_
        return hi_
    s_l = _first(lambda d: _in_at(d) + _w_at(d, 0) >= NC_TUN_IN) if _crossB else 0.0
    s_t = _first(lambda d: _in_at(d) - _w_at(d, 1) >= NC_TUN_IN + 0.03)
    s_t2 = _first(lambda d: _in_at(d) - _w_at(d, 1) >= NC_TUN_IN + 0.25 + NCL_SKIN)
    s_c = s_t2 + 3.0                                          # the climb starts here
    s_h = s_c + (z_hug - z0) / NCL_GRADE                      # ... and ends here
    assert z_hug > z0, (lid, z_hug, z0)
    assert s_h < s_bay - NCT.W - NCT.BOGIE - 1.0, ("ncart lift: the climb runs into the bay", lid, s_h, s_bay)

    def z_at(s, z0=z0, s_c=s_c, s_h=s_h, z_hug=z_hug):
        return z0 if s <= s_c else (z_hug if s >= s_h else z0 + NCL_GRADE * (s - s_c))
    # its track in 3D: the turns' points, the straights' ends, the climb's -- and the way the car runs on it (NCT.Track)
    P3_, d_ = [], -_lead_len
    for i_, q_ in enumerate(_all):
        if i_:
            a_ = _all[i_ - 1]
            L_ = _mL.hypot(q_[0] - a_[0], q_[1] - a_[1])
            for c_ in (s_c, s_h):
                if d_ + 1e-6 < c_ < d_ + L_ - 1e-6:
                    f_ = (c_ - d_) / L_
                    P3_.append((a_[0] + (q_[0] - a_[0]) * f_, a_[1] + (q_[1] - a_[1]) * f_, z_at(c_), c_))
            d_ += L_
        P3_.append((q_[0], q_[1], z_at(d_), d_))
    keep_ = [P3_[0]]
    for i_ in range(1, len(P3_) - 1):                         # (points on a straight say nothing: left out)
        (ax, ay, az, ad), (x_, y_, z_, dd), (bx, by, bz, bd) = keep_[-1], P3_[i_], P3_[i_ + 1]
        f_ = (dd - ad) / (bd - ad)
        if i_ == _n_lead or _mL.hypot(ax + (bx - ax) * f_ - x_, ay + (by - ay) * f_ - y_) > 1e-6 or abs(az + (bz - az) * f_ - z_) > 1e-6:
            keep_.append(P3_[i_])
    keep_.append(P3_[-1])
    _nl3 = next(i_ for i_, q_ in enumerate(keep_) if abs(q_[3]) < 1e-9)
    T3_ = NCT.Track([q_[:3] for q_ in keep_], False, u0=-_lead_len)
    # constraints met: under the cinema the Penthouse spur's roof under its floor; the Ring spur inside ring L's base
    for d in NCT.np.arange(0.0, L_tot, 2.0):
        x_, y_, z_ = (float(v_) for v_ in T3_.at(d)[0])
        r_ = _mL.hypot(x_ - CX, y_ - CY)
        top_ = z_ + NCL_TOP
        if lid == "PH" and r_ >= NCL_CINEMA[0]:
            assert top_ < NCL_CINEMA[1] - 0.2, ("ncart lift: the Penthouse spur through the cinema's floor", r_, top_)
        if lid == "RL" and r_ >= NCL_RING_BASE[0]:
            assert top_ < NCL_RING_BASE[1], ("ncart lift: the Ring spur out of ring L's base", r_, top_)
    # the chords: every 5 m on the turns and where the climb begins and ends (the way is rounded there too), 12 m on the
    # straights, and at the walls' and the bay's beginnings
    marks_ = sorted({0.0, s_l, s_t, s_t2, s_bay, L_tot} | {c_ + e_ for c_ in (s_c, s_h) for e_ in (-NCT.W, -NCT.W / 3.0, NCT.W / 3.0, NCT.W)})
    marks_ = [m_ for k_, m_ in enumerate(marks_) if k_ == 0 or m_ - marks_[k_ - 1] > 1e-6]
    cuts = _cut(marks_)
    _, W_ = _widths(cuts)
    if not _crossB:                                           # flush with the loop's wall where it leaves it
        W_[0] = (NC_TUN_IN, W_[0][1])
    V3 = [tuple(float(v_) for v_ in q_) for q_ in T3_.at(NCT.np.array(cuts))]
    n3_ = NCT.bisectors(V3)
    half_t = [0.0] * len(V3)                                  # half the way's turn at each place (tan)
    for i_ in range(1, len(V3) - 1):
        a_, b_, c_ = V3[i_ - 1], V3[i_], V3[i_ + 1]
        t_ = _mL.atan2(c_[1] - b_[1], c_[0] - b_[0]) - _mL.atan2(b_[1] - a_[1], b_[0] - a_[0])
        half_t[i_] = _mL.tan(abs((t_ + _mL.pi) % (2.0 * _mL.pi) - _mL.pi) / 2.0)
    # r31: the chords as built (build31_ncart_clear.py cuts the station's hull out of each one's inside)
    NCL_CHORDS[lid] = {"V3": [tuple(v_) for v_ in V3], "s": list(cuts), "s_bay": s_bay, "s_t": s_t, "line": LN["name"], "w": list(W_)}
    nm = "ncart %s train elevator spur" % LN["name"].lower()
    p.folder("CP NCART %s train elevator spur (r29b)" % LN["name"], LN["color"])
    n_ch, _since = 0, 30.0
    for k in range(len(V3) - 1):
        A_, B_ = V3[k], V3[k + 1]
        in_bay = cuts[k] >= s_bay - 1e-6
        right = cuts[k] >= s_t - 1e-6 and not in_bay
        left = cuts[k] >= s_l - 1e-6
        w_ = max(W_[k] + W_[k + 1]) + NCL_SKIN
        top_w = (max(W_[k][0], W_[k + 1][0]) + NCL_SKIN, NCL_SHAFT["x0"] - NCL_X0) if in_bay else None
        _since += cuts[k + 1] - cuts[k]
        lamp_ = right and _since >= 40.0
        if lamp_:
            _since = 0.0
        # r31: the bay's track is the lift table's (client/ncart.lua: it moves with the car onto the traverser and the lift)
        ncl_tube_chord(A_, B_, nm, n3_[k], n3_[k + 1], W_[k], W_[k + 1], left=left, right=right, top_w=top_w, lamp=lamp_,
                       track=not in_bay, ext=(half_t[k] * w_, half_t[k + 1] * w_), odd=k % 2 == 1,
                       low=0.012 if cuts[k] < s_t - 1e-6 else 0.0, skin_right=cuts[k] >= s_t2 - 1e-6)
        n_ch += 1
    # the bay: closed at its north end (across the tube and the strip to the shaft) and the strip's south end
    zb = z_hug
    ncl_end_wall((NCL_X0, NCL_SHAFT["y1"]), (0.0, 1.0), -(NCL_SHAFT["x0"] - NCL_X0), NCL_HW, zb - NCL_BOT, zb + NCL_TOP,
                 nm + " bay")
    ncl_end_wall((NCL_X0, NCL_SHAFT["y0"]), (0.0, -1.0), NCL_HW, NCL_SHAFT["x0"] - NCL_X0, zb - NCL_BOT, zb + NCL_TOP,
                 nm + " bay")
    p.light((NCL_X0, NCL_YC, zb + 3.8), 420, 12, temp=5600, name=nm + " bay light")
    NCL_COUNT["lights"] += 1
    # the loop's own tunnel: its inner wall (A's; r32: B's where B runs inside) goes where the spur passes through it --
    # from the spur's left wall's beginning to its right wall's, the nose; what of a chord's piece lies before the one or
    # beyond the other is put back
    def _side_at(d, hand):
        q_, m_ = T2_.at(d)[0], T2_.car(d, 1.0)[2][0]
        w__ = _w_at(d, 0 if hand > 0 else 1) if (d > 0.0 or hand < 0) else NC_TUN_IN
        return float(q_[0] + m_[0] * w__ * hand), float(q_[1] + m_[1] * w__ * hand)
    _w_from, _w_to = _ncl_in(_Tw, *_side_at(s_l, 1))[1], _ncl_in(_Tw, *_side_at(s_t, -1))[1]
    _WV, _WL = (LN["vertsB"], LN["lenB"]) if _crossB else (LN["verts"], LN["len"])
    assert _w_to > _w_from + 1.0, ("ncart lift: the way through the loop's wall", lid, _w_from, _w_to)
    if _crossB:
        NCL_CROSS[lid] = {"left_from": round(s_l, 2), "right_from": round(s_t, 2), "B_wall": [round(_w_from, 2), round(_w_to, 2)]}
    s_nose, _ = _ncl_loop_s(LN, tuple(float(v_) for v_ in T2_.at(s_t)[0]))
    _stch = set(LN["st_edge"].values())
    _szT = (LN["z"]["tun_roof"] + 0.3 - (LN["z"]["trough"] - 1.6)) / 7.8
    gone, back = [], 0
    for i in range(len(_WV)):
        s0_, s1_ = _WL[i], _WL[i + 1]
        if s1_ < _w_from - 1e-6 or s0_ > _w_to + 1e-6:
            continue
        assert i not in _stch, ("ncart lift: a station's wall in the spur's way", lid, i)
        C_ = _FrN(_WV[i], _WV[(i + 1) % len(_WV)])
        oid_ = LN["walls"][_wtr].pop(i)
        p.delete(oid_)
        gone.append(oid_)
        for a_, b_ in ((s0_ - 0.15, _w_from), (_w_to, s1_ + 0.15)):        # before the junction, beyond the nose
            a_, b_ = max(a_, s0_ - 0.15), min(b_, s1_ + 0.15)
            if b_ - a_ > 0.05:
                C_.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, a_ - s0_, NC_TUN_IN, LN["z"]["trough"] - 1.6,
                       scale=((b_ - a_) / 6.0, 1.0, _szT), name="ncart tunnel wall")
                back += 1
    assert gone, ("ncart lift: no loop wall at the turnout", lid)
    NCL_COUNT["loop_walls_removed"] += len(gone)
    path3 = [[round(q_[0], 4), round(q_[1], 4), round(q_[2], 4)] for q_ in keep_]
    NCL_REC["spurs"][lid] = {"junction": {"th": round(th_j, 3), "xy": [round(J_[0], 3), round(J_[1], 3)], "loop_s": round(s_loop, 3),
                                          "off": round(off_, 3)},
                             "length": round(L_tot, 3), "turnout": round(s_t, 2), "climb": [round(s_c, 2), round(s_h, 2)],
                             "bay": round(s_bay, 2), "stop": round(s_stop, 2), "nose_loop_s": round(s_nose, 3),
                             "deck": round(z0, 3), "landing": round(z_hug, 3), "path": path3, "walkway": NCL_WALKS[lid],
                             # r42: the track's points before the turnout (the loop's own), how long that lead is, the tube's
                             # inside half widths at each chord's end (d, left, right)
                             "lead_n": _nl3, "lead": round(_lead_len, 4), "left_from": round(s_l, 2),
                             "tube": [[round(c_, 2), round(w__[0], 3), round(w__[1], 3)] for c_, w__ in zip(cuts, W_)]}
    NCL_REC["landings"][lid] = round(z_hug, 3)
    _logN("train elevator: %s spur off its loop at %.2f deg (loop s %.1f, %.2f m off its line), %.1f m to the bay under "
          "the %s (walls from %.1f and %.1f m, climb %.1f..%.1f m at %d %%: deck %.2f -> %.2f, its top %.2f under the floor at %.2f); "
          "%d chords, the inside %.2f..%.2f m wide round the car's way; %d of the loop's inner wall pieces taken out (%d put back short)" % (
              LN["name"], th_j, s_loop, off_, L_tot, NCL_WALKS[lid], s_l, s_t, s_c, s_h, int(NCL_GRADE * 100), z0, z_hug,
              z_hug + NCL_TOP, NCL_FLOORS[lid], n_ch, min(w__[0] + w__[1] for w__ in W_), max(w__[0] + w__[1] for w__ in W_), len(gone), back))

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
