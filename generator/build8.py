# build8 (kit r10; exec'd by build5.py after build7.py, before the space backdrop and the shift): airlock gates.
#
# The station's hull (orbital_station_a.mesh) is one mesh that cannot be cut, and its faces are drawn from outside
# only. Every walkway to the Grand Lift and the North Lift, and the Sky Deck and dome portals, cross the skin of the
# station's spindle a few metres before the lift doors: walking in, people saw a blank white wall across the walkway
# and walked through it. Each crossing now has a gate on the skin itself (it follows the skin's facets, measured with
# rays in NCWE Studio, a few centimetres either side of it): Arasaka wall panels outside and inside, a doorway in
# front of the lift, and in the doorway a glowing teal atmosphere field (two light panels back to back) that hides
# the skin. Outside: a wall with a lit airlock. Inside: an enclosed lift lobby. Glowing posts, the lift's name over
# the doorway and a light each side. The walls have collision; the doorway is open.
p.folder("CP Airlock gates", "#7FE3F0")
GATE_T = 0.03                 # the outer panels' face stands this far outside the skin (the inner panels' face 0.17 inside)
FIELD_OUT, FIELD_IN = 0.06, -0.20     # where the two field panels' glowing faces stand, along the outward normal
FIELD_SZ = 0.25               # the light panel's thickness scaled to 0.08 m
FIELD_APP = "ep1_teal_a"
GATE_DOOR_W, GATE_DOOR_H = 3.2, 3.0
GATE_LOG = []
GATE_RUNS = []                # (name, design-frame vertices, z0, z1) of every gate, for the clean-up at the end
SY = 15500.0                  # the facets below were measured in the shifted (game) frame: design y = game y - 15500


def _rot_pitch90(v, psi):
    """Rz(psi) * Rx(90) applied to a local vector (ncwe_builder's yaw-pitch-roll order)."""
    a, b, c = v
    cs, sn = math.cos(math.radians(psi)), math.sin(math.radians(psi))
    return (a * cs + c * sn, a * sn - c * cs, b)


def field_panel(cx, cy, z_bottom, n, width, height, name):
    """An orbital-station light panel standing upright, its glowing face centred on (cx, cy) facing n (unit, xy)."""
    psi = math.degrees(math.atan2(-n[0], n[1]))
    sx, sy = width / 6.172, height / 6.004
    centre_local = (3.086 * sx, -3.002 * sy, -0.061 * FIELD_SZ)       # the middle of the glowing face
    off = _rot_pitch90(centre_local, psi)
    pivot = (cx - off[0], cy - off[1], z_bottom + height / 2.0 - off[2])
    p.mesh(ORB_LIGHT["path"], pivot, yaw=psi, pitch=90.0, scale=(sx, sy, FIELD_SZ), app=FIELD_APP, name=name)


def gate(name, verts, side, z0, z1, doors, closed=False, door_h=GATE_DOOR_H):
    """verts: the skin's facets, (x, game y). An open run goes west to east across a passage, side -1: people arrive
    from -Y (south), +1: from +Y. A closed loop (a band all round the spire) goes counter-clockwise, side -1 (out).
    doors: [(x0, x1, facing, label, glow)] -- a doorway over x0..x1 on the facets whose outward normal points to
    facing (-1 south, +1 north); it may cross a facet edge."""
    pts = [(x, y - SY) for x, y in verts]
    if closed:
        pts.append(pts[0])
    GATE_RUNS.append((name, pts, z0, z1))
    found = {i: [] for i in range(len(doors))}     # door -> [(x, y, n)] at its jambs on every facet it crosses
    for pa, pb in zip(pts, pts[1:]):
        ddx, ddy = pb[0] - pa[0], pb[1] - pa[1]
        L = math.hypot(ddx, ddy)
        d = (ddx / L, ddy / L)
        n = (d[1], -d[0]) if side < 0 else (-d[1], d[0])
        qa = (pa[0] + n[0] * GATE_T, pa[1] + n[1] * GATE_T)
        qb = (pb[0] + n[0] * GATE_T, pb[1] + n[1] * GATE_T)
        cuts = []
        for k, (dx0, dx1, facing, label, glow) in enumerate(doors):
            if n[1] * facing < 0.2 or abs(d[0]) < 1e-6:
                continue
            xa, xb = max(dx0, min(pa[0], pb[0])), min(dx1, max(pa[0], pb[0]))
            if xb - xa <= 0.05:
                continue
            ua, ub = sorted(((xa - pa[0]) / d[0], (xb - pa[0]) / d[0]))
            cuts.append(((ua + ub) / 2.0, (ub - ua) - 2.0 * SHAFT_GAP, door_h, [z0]))
            # the field: two panels back to back in this facet's part of the doorway, a little wider and taller
            um = (ua + ub) / 2.0
            fx, fy = pa[0] + d[0] * um, pa[1] + d[1] * um
            fw, fh = (ub - ua) + 0.12, door_h + SHAFT_GAP + 0.05
            field_panel(fx + n[0] * FIELD_OUT, fy + n[1] * FIELD_OUT, z0 - 0.01, n, fw, fh, name + " field")
            field_panel(fx + n[0] * FIELD_IN, fy + n[1] * FIELD_IN, z0 - 0.01, (-n[0], -n[1]), fw, fh, name + " field inside")
            found[k] += [(pa[0] + d[0] * ua, pa[1] + d[1] * ua, n), (pa[0] + d[0] * ub, pa[1] + d[1] * ub, n)]
        shaft_face(qa, qb, z0, z1, n, cuts, A["AR_WALL"], name, inner=True)
    for k, (dx0, dx1, facing, label, glow) in enumerate(doors):
        door_pts = sorted(found[k], key=lambda q: q[0])
        assert door_pts, "%s: doorway %d misses every facet" % (name, k)
        (x_w, y_w, n_w), (x_e, y_e, n_e) = door_pts[0], door_pts[-1]
        # glowing posts at both jambs, through the wall (seen outside and in)
        for (x, y, n) in ((x_w, y_w, n_w), (x_e, y_e, n_e)):
            yaw_out = math.degrees(math.atan2(n[1], n[0])) - 90.0
            xy_put(ARA_GLOW, x + n[0] * (GATE_T + 0.06), y + n[1] * (GATE_T + 0.06), z0, yaw=yaw_out,
                   scale=(0.07, 1.0, (door_h + 0.45) / 8.0), anchor=(-1.5, 0.2, 0.0), app="emissive", name=name + " post")
        # the lift's name over the doorway, read by people walking in: on the facet when the doorway sits on one,
        # otherwise in front of the doorway's most forward point
        if len({(round(q[2][0], 6), round(q[2][1], 6)) for q in door_pts}) == 1:
            n = door_pts[0][2]
            sx_, sy_ = (x_w + x_e) / 2.0 + n[0] * (GATE_T + 0.06), (y_w + y_e) / 2.0 + n[1] * (GATE_T + 0.06)
            yaw_s = math.degrees(math.atan2(-n[0], n[1]))
        else:
            ys = [q[1] for q in door_pts]
            ys += [y for (x, y) in pts if dx0 <= x <= dx1 and (y - sum(ys) / len(ys)) * facing < 2.0]
            sx_, sy_ = (dx0 + dx1) / 2.0, (min(ys) - 0.12) if facing < 0 else (max(ys) + 0.12)
            yaw_s = 180.0 if facing < 0 else 0.0
        if label:
            plate_text(label, sx_, sy_, z0 + door_h + 0.55, yaw_s, scale=1.0, app=GLOW, name=name + " sign")
        p.light((sx_, sy_ + 1.4 * facing, z0 + door_h + 0.2), 700, 7, color=glow, name=name + " light")
        p.light((sx_, sy_ - 1.6 * facing, z0 + door_h + 0.2), 600, 6, color=glow, name=name + " lobby light")
        GATE_LOG.append("%s: doorway %s x %.2f..%.2f" % (name, label or "(no sign)", dx0, dx1))
    GATE_LOG.append("%s: %d facets%s, z %.1f..%.1f" % (name, len(pts) - 1, " (closed)" if closed else "", z0, z1))


def _line(y0, x0, k):
    return lambda x: y0 + k * (x - x0)


def _meet(f, g, xa, xb):
    """x where two facet lines cross, between xa and xb (bisection)."""
    for _ in range(60):
        xm = (xa + xb) / 2.0
        if (f(xa) - g(xa)) * (f(xm) - g(xm)) <= 0:
            xb = xm
        else:
            xa = xm
    return (xa + xb) / 2.0


def v_verts(f, g, x_west, x_east, xa, xb):
    """Two facets f (west) and g (east) meeting between xa and xb, from x_west to x_east."""
    xe = _meet(f, g, xa, xb)
    return [(x_west, f(x_west)), (xe, f(xe)), (x_east, g(x_east))]


GL_DOOR = (XC - GATE_DOOR_W / 2.0, XC + GATE_DOOR_W / 2.0, -1, "GRAND LIFT", CYAN)
NL_DOOR = (XBC - GATE_DOOR_W / 2.0, XBC + GATE_DOOR_W / 2.0, +1, "NORTH LIFT", VIOLET)
# --- the spindle below z 4130: one flat facet across the south walkways (cinema bridge, casino walkway, galleria bridge)
SPINDLE_S = _line(10486.091, -15001.4, 0.1768)
for nm, F_, h_ in (("Cinema bridge gate", D1_Z, 4.5), ("Casino walkway gate", SPOKE_L_Z, 8.8), ("Galleria bridge gate", D2_Z, 4.5)):
    gate(nm, [(CX0, SPINDLE_S(CX0)), (CX1, SPINDLE_S(CX1))], -1, F_, F_ + h_, [GL_DOOR])
# --- inside that facet the spindle has a second skin, the V of the levels above: an inner gate (no sign) makes the
# space between the two a short airlock and closes the lift lobby
for nm, F_, h_, yl, yr in (("Cinema bridge lobby gate", D1_Z, 4.5, 10491.263, 10490.437),
                           ("Casino walkway lobby gate", SPOKE_L_Z, 8.8, 10491.559, 10490.839),
                           ("Galleria bridge lobby gate", D2_Z, 4.5, 10491.689, 10491.019)):
    gate(nm, v_verts(_line(yl, -15000.75, -0.269), _line(yr, -14997.5, 1.0), CX0, CX1, -15000.0, -14995.0), -1, F_,
         F_ + h_, [(GL_DOOR[0], GL_DOOR[1], -1, None, CYAN)])
# --- higher up the spindle narrows to a V on the south side: a facet 15 degrees off square and one at 45 degrees
for nm, F_, h_, yl, yr in (("Resort walkway gate", SPOKE_U_Z, 8.6, 10491.854, 10491.242),
                           ("Sky garden bridge gate", D3_Z, 4.5, 10491.979, 10491.412)):
    gate(nm, v_verts(_line(yl, -15000.75, -0.268), _line(yr, -14997.5, 1.0), CX0, CX1, -15000.0, -14995.0), -1, F_,
         F_ + h_, [GL_DOOR])
# --- the spire on the Sky Deck and in the dome: a hexagon (facets 15, 45, 75 degrees off the axes, opposite pairs
# parallel). A band all round it clads the spire -- up to the Sky Deck's roof (7 m), 4.4 m in the dome -- with the
# Grand Lift's airlock on the south-south-east edge and the North Lift's on the north-north-west edge.
YS_W, YN_W = CORE_YS + SY, CORE_YN + SY


def hexagon(l_, r_, e_, n_, nw_, w_):
    """Vertices (counter-clockwise from the south-west) of the spire's hexagon from its six facet lines."""
    L_, R_ = _line(l_, -15003.5, -0.268), _line(r_, -14997.5, 1.0)
    E_ = _line(e_, -14993.5, -3.73)
    N_, NW_ = _line(n_, -15001.5, -0.268), _line(nw_, -15002.5, 1.0)
    W_ = _line(w_, -15007.0, -3.759)
    xs = [_meet(W_, L_, -15007.5, -15005.5), _meet(L_, R_, -15000.0, -14995.0), _meet(R_, E_, -14992.5, -14990.5),
          _meet(E_, N_, -14995.0, -14993.0), _meet(N_, NW_, -15004.0, -15001.0), _meet(NW_, W_, -15009.5, -15008.0)]
    fs = [L_, R_, E_, N_, NW_, W_]
    return [(x, f(x)) for x, f in zip(xs, fs)]


for nm, F_, h_, facets in (("Sky Deck lift tower", DECK_Z, 7.0, (10493.075, 10491.9, 10505.318, 10508.59, 10508.822, 10495.799)),
                           ("Dome lift tower", ADMIN_Z, 4.4, (10493.097, 10491.93, 10505.237, 10508.568, 10508.794, 10495.88))):
    gate(nm, hexagon(*facets), -1, F_, F_ + h_, [GL_DOOR, NL_DOOR], closed=True)
# --- the north walkways: casino ring (a 30 degree facet meets a 10 degree one), resort ring (the walkway reaches the
# skin east of the North Lift; the gate runs on along the skin to the landing's west glass and to the core)
gate("North casino walkway gate", v_verts(_line(10511.247, -15006.4, 0.578), _line(10513.998, -15001.2, -0.1766), XB0, XB1,
                                          -15004.0, -14999.0), +1, SPOKE_L_Z, SPOKE_L_Z + 8.8, [NL_DOOR])
gate("North casino walkway lobby gate", v_verts(_line(10509.079, -15003.3, 1.0), _line(10509.31, -15001.3, -0.268), XB0, XB1,
                                                -15005.0, -15000.0), +1, SPOKE_L_Z, SPOKE_L_Z + 8.8,
     [(NL_DOOR[0], NL_DOOR[1], +1, None, VIOLET)])
NW_U, N_U, E_U = _line(10508.679, -15003.3, 1.0), _line(10508.748, -15000.3, -0.268), _line(10504.63, -14992.833, -3.73)
x_nw, x_ne = _meet(NW_U, N_U, -15005.0, -15000.0), _meet(N_U, E_U, -14995.0, -14992.8)
x_core = _meet(E_U, lambda x: CORE_YN + SY, -14993.5, -14991.5)
gate("North resort walkway gate", [(XB0, NW_U(XB0)), (x_nw, NW_U(x_nw)), (x_ne, N_U(x_ne)), (x_core, CORE_YN + SY)], +1,
     SPOKE_U_Z, SPOKE_U_Z + 8.6, [(-14997.6, -14994.4, +1, "NORTH LIFT", VIOLET)])
# --- the cinema bridge first crosses the rim of the hub's lower disc: two vertical faces 3.2 m apart, both seen from
# the cinema side -- an outer airlock (with the sign) and an inner one
for nm, y_, lab in (("Cinema bridge outer gate", 10454.44, "GRAND LIFT"), ("Cinema bridge inner gate", 10457.607, None)):
    gate(nm, [(CX0, y_), (CX1, y_)], -1, D1_Z, D1_Z + 4.5, [(GL_DOOR[0], GL_DOOR[1], -1, lab, CYAN)])

# --- walkway dressing that a gate now cuts through (light pylons, ad billboards standing within 0.9 m of a gate's
# facets): removed
gone = 0
for oid, m in list(p.added.items()):
    nm_ = m.get("Name") or ""
    if not (nm_.endswith(" light pylon") or nm_.endswith(" ad billboard")):
        continue
    pos = m["Transform"]["Position"]
    for gname, pts, z0, z1 in GATE_RUNS:
        if not (z0 - 1.0 <= pos["Z"] <= z1):
            continue
        hit = False
        for pa, pb in zip(pts, pts[1:]):
            dx_, dy_ = pb[0] - pa[0], pb[1] - pa[1]
            L_ = math.hypot(dx_, dy_)
            t_ = max(0.0, min(L_, ((pos["X"] - pa[0]) * dx_ + (pos["Y"] - pa[1]) * dy_) / L_))
            qx, qy = pa[0] + dx_ * t_ / L_, pa[1] + dy_ * t_ / L_
            if math.hypot(pos["X"] - qx, pos["Y"] - qy) < 0.9:
                hit = True
                break
        if hit:
            p.delete(oid)
            gone += 1
            break
GATE_LOG.append("walkway dressing removed where gates cut through it: %d" % gone)
for line in GATE_LOG:
    print("r8 gates:", line)
