# build12 (kit r13; exec'd by build5.py after build11.py, before the shift -- design frame):
#   A. the lift area. The Grand Lift and the North Lift ran inside the station's own spindle: a grey column of the
#      game mesh (orbital_station_a) with odd steps, drums and V-shaped facets down every level, a black core block
#      round both lifts, airlock gates on the spindle's skin at every walkway and two black hexagonal towers on the
#      Sky Deck and in the dome. Now:
#        - the station mesh is cut away round the lifts: a 16-sided column (apothem R_CUT) from just under the lifts'
#          pits to the top of the dome -- the spindle, the drums and the inner steps of the hub's discs are gone, the
#          discs themselves (and everything farther out) stay. A dark plinth caps the stem below, a light caps the
#          spire above the dome.
#        - the black core, the gates and the towers are gone; each lift has a slim shaft of its own that hugs its
#          cabin (Arasaka panels, its doors and call panels, glowing lines up its corners)
#        - at every landing a new entrance: a portal of two dark columns and a lintel with the lift's name, a light
#          line under it, two lights, a dark landing mat; the walkways' ends are closed flush with the shafts.
#   B. Corpo Plaza's giant holographic fish: ten of them (r12's two moved) in the space the rings' windows look into,
#      every loop clear of the rings' hull, the rims and the walkways.
#   C. red runners (Mikoshi red floor) down the middle of every walkway, bridge, gangway and mezzanine.
#   D. art: framed paintings and sculptures on plinths in the lobbies, lounges, casino, hotel and wheel rooms.
# Deterministic: no random choices.
import math as _m

R12_LOG = []
R12_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions)}
R12_INFO = {}


def _log(*a):
    R12_LOG.append(" ".join(str(x) for x in a))


# =============================================================================================== A. lift area
p.folder("CP Lift area (r13)", "#E8EEF5")

# ---- A1. take out the old core, its landing dressing, the airlock gates and the two towers ----------------------
OLD_EXACT = {"Grand Lift door post", "Grand Lift landing light", "Grand Lift call panel niche",
             "North Lift door post", "North Lift landing light", "North Lift call panel niche"}
OLD_PREFIX = ("central lift core", "Grand Lift landing sign", "North Lift landing sign",
              # build8's airlock gates on the spindle's skin (the cinema bridge's outer and inner gates on the
              # hub's lower disc, r 42-46, stay: that disc stays)
              "Cinema bridge gate", "Cinema bridge lobby gate", "Casino walkway gate", "Casino walkway lobby gate",
              "Galleria bridge gate", "Galleria bridge lobby gate", "Resort walkway gate", "Sky garden bridge gate",
              "Sky Deck lift tower", "Dome lift tower", "North casino walkway gate", "North casino walkway lobby gate",
              "North resort walkway gate")


def _old(name):
    return name in OLD_EXACT or any(name == pf or name.startswith(pf + " ") for pf in OLD_PREFIX)


gone_r12 = {"meshes": 0, "elements": 0, "collisions": 0}
for _tbl, _key in ((p.added, "meshes"), (p.elements, "elements"), (p.collisions, "collisions")):
    for _oid in [k for k, o in _tbl.items() if _old(o.get("Name") or "")]:
        p.delete(_oid)
        gone_r12[_key] += 1
assert gone_r12["meshes"] > 900 and gone_r12["collisions"] > 60, gone_r12
for _keep in ("Cinema bridge outer gate", "Cinema bridge inner gate"):
    assert any((o.get("Name") or "").startswith(_keep) for o in p.added.values()), _keep + " went too"
_log("old core, landing dressing, gates and towers removed:", gone_r12)

# ---- A2. cut the station mesh away round the lifts --------------------------------------------------------------
R_CUT = 33.0                       # apothem of the 16-sided column (the hub's inner core reaches r 32)
N_CUT = 16
Z_CUT0 = 3912.8                    # under both pits (3912.9); the stem below (r <= 10) stays
Z_CUT1 = 4441.45                   # into the dome's top band: the spire above it stays, its foot on the dome's cap
_s_cut = 2.0 * R_CUT * _m.tan(_m.pi / N_CUT)
for _k in range(N_CUT):
    _ph = _m.radians(360.0 * _k / N_CUT)
    _n = (_m.cos(_ph), _m.sin(_ph))
    # a wedge box from the axis out to the polygon's edge: the sixteen together are exactly the polygon
    station_cut((CX + _n[0] * R_CUT / 2.0, CY + _n[1] * R_CUT / 2.0, (Z_CUT0 + Z_CUT1) / 2.0), _n, _s_cut + 0.1,
                Z_CUT1 - Z_CUT0, R_CUT + 0.05, "L0 lift column %d" % _k)
R12_INFO["cut"] = {"apothem": R_CUT, "sides": N_CUT, "z": [Z_CUT0, Z_CUT1], "boxes": N_CUT}
_log("station cut round the lifts: %d-sided column, apothem %.1f m, z %.2f..%.2f (%d cut boxes, %d in all)" % (
    N_CUT, R_CUT, Z_CUT0, Z_CUT1, N_CUT, len(CUTS)))

# ---- A3. a slim shaft round each lift ------------------------------------------------------------------------------
SH_Z0 = GLL["z"] - GLL["below"]                                   # 3912.9: the Grand Lift's pit; both shafts start here
SH_Z1 = max(max(L_["stops"]) + L_["above"] for L_ in (GLL, NLL))  # 4433.95
GLOW_SEG = 24.0                                                    # corner lines: pieces of at most this height


def shaft_box(L):
    """The shaft's outline in world x, y: corners fl, fr, br, bl (front = the landing doors' side) and the normals."""
    ox = SHAFT_C + SHAFT_T
    xl, xr, yb, yf = L["minx"] - ox, L["maxx"] + ox, L["maxy"] + ox, L["wall_y"] - FRONT_OUT
    c = {k: lw(L, *v) for k, v in {"fl": (xl, yf), "fr": (xr, yf), "br": (xr, yb), "bl": (xl, yb)}.items()}
    n = lw({"x": 0.0, "y": 0.0, "yaw": L["yaw"]}, 0.0, -1.0)   # out of the front
    s = lw({"x": 0.0, "y": 0.0, "yaw": L["yaw"]}, 1.0, 0.0)    # out of the right-hand side (local +x)
    return c, n, s


def corner_lines(c, faces, z0, z1, name):
    """Glowing lines up a shaft's four vertical edges: one slim post on each face at each corner."""
    n_seg = max(1, int(_m.ceil((z1 - z0) / GLOW_SEG - 1e-9)))
    h = (z1 - z0) / n_seg
    cnt = 0
    for (pa, pb, nrm) in faces:
        dx, dy = pb[0] - pa[0], pb[1] - pa[1]
        Lf = _m.hypot(dx, dy)
        d = (dx / Lf, dy / Lf)
        yaw_out = _m.degrees(_m.atan2(nrm[1], nrm[0])) - 90.0
        for u in (0.11, Lf - 0.11):
            x, y = pa[0] + d[0] * u + nrm[0] * 0.05, pa[1] + d[1] * u + nrm[1] * 0.05
            for k in range(n_seg):
                xy_put(ARA_GLOW, x, y, z0 + h * k, yaw=yaw_out, scale=(0.06, 0.25, h / 8.0), anchor=(-1.5, 0.2, 0.0),
                       app="emissive", name=name)
                cnt += 1
    return cnt


SHAFTS = {}
for L_, z_low in ((GLL, SH_Z0), (NLL, SH_Z0)):
    c, n, s = shaft_box(L_)
    nm = L_["name"]
    door_u = L_["door_c"] - (L_["minx"] - SHAFT_C - SHAFT_T)
    # its own doors (and call panels) in the front; the North Lift's shaft runs down to the Grand Lift's foot so the
    # two stand together on the plinth (no doors below its lowest stop)
    shaft_face(c["fl"], c["fr"], z_low, SH_Z1, n, [(door_u, L_["door_w"], L_["door_h"], L_["stops"])] +
               panel_windows(L_, c["fl"], c["fr"]), A["AR_WALL"], nm + " shaft front")
    panel_niches(L_)
    shaft_face(c["fr"], c["br"], z_low, SH_Z1, s, [], A["AR_WALL"], nm + " shaft side")
    shaft_face(c["bl"], c["fl"], z_low, SH_Z1, (-s[0], -s[1]), [], A["AR_WALL"], nm + " shaft side")
    shaft_face(c["br"], c["bl"], z_low, SH_Z1, (-n[0], -n[1]), [], A["AR_WALL"], nm + " shaft back")
    xs, ys = [q[0] for q in c.values()], [q[1] for q in c.values()]
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
    cap(bx0, by0, bx1, by1, SH_Z1, True, nm + " shaft roof")
    cap(bx0, by0, bx1, by1, SH_Z1 - 0.02, False, nm + " shaft ceiling")
    cap(bx0, by0, bx1, by1, z_low, False, nm + " shaft underside")
    cap(bx0, by0, bx1, by1, z_low + 0.02, True, nm + " shaft pit")
    faces = [(c["fl"], c["fr"], n), (c["fr"], c["br"], s), (c["br"], c["bl"], (-n[0], -n[1])), (c["bl"], c["fl"], (-s[0], -s[1]))]
    lines = corner_lines(c, faces, z_low, SH_Z1, nm + " shaft corner light")
    SHAFTS[nm] = {"x0": bx0, "x1": bx1, "y0": by0, "y1": by1, "z0": z_low, "z1": SH_Z1, "front": n, "corners": c}
    _log("%s shaft x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f, %d landings, %d corner-light pieces" % (
        nm, bx0, bx1, by0, by1, z_low, SH_Z1, len(L_["stops"]), lines))
GLS, NLS = SHAFTS["Grand Lift"], SHAFTS["North Lift"]
# the two shafts sit side by side, the North Lift's 1.29 m further north: they must touch, not overlap a cabin
assert abs(GLS["x0"] - NLS["x1"]) < 0.05, (GLS["x0"], NLS["x1"])
for L_ in (GLL, NLL):
    cab = [lw(L_, L_["minx"], L_["miny"]), lw(L_, L_["maxx"], L_["maxy"])]
    for other in (GLS, NLS):
        if other is SHAFTS[L_["name"]]:
            continue
        cx0, cx1 = min(q[0] for q in cab), max(q[0] for q in cab)
        assert cx1 <= other["x0"] + 0.01 or cx0 >= other["x1"] - 0.01, L_["name"] + " cabin inside the other shaft"
R12_INFO["shafts"] = {k: {kk: (round(v, 3) if isinstance(v, float) else v) for kk, v in d.items() if kk in ("x0", "x1", "y0", "y1", "z0", "z1")}
                      for k, d in SHAFTS.items()}

# ---- A4. the base plinth over the stem and the dome's cap over the spire -------------------------------------------
def polar_disc(z, r_out, app, face_up, name, r_mid=3.0, seg=24):
    """A round slab of floor tiles centred on the axis: a square in the middle, a band of seg tiles round it."""
    zz = z
    pitch = 0.0 if face_up else 180.0
    side = 2.0 * r_mid * 1.06
    xy_put(A["AR_FLOOR"], CX, CY, zz + (0.004 if face_up else -0.004), scale=(side / 6.0, side / 6.0, 1), app=app,
           anchor=(-3, -3, 0.003), pitch=pitch, name=name)
    dth = 360.0 / seg
    for k in range(seg):
        m = -180.0 + dth * (k + 0.5)
        ln = chord(r_out, dth) + 0.06
        put(A["AR_FLOOR"], m, (r_mid + r_out) / 2.0, zz + (0.002 * (k % 2) if face_up else -0.002 * (k % 2)),
            scale=(ln / 6.0, (r_out - r_mid) / 6.0, 1), app=app, anchor=(-3, -3, 0.003), pitch=pitch, name=name)


R_PLINTH = 10.6                    # the stem is r <= 9.9 just under the cut
# the column's floor: the hub's own star-shaped plates lie further down (z 3901 and 3908, the stem through them); a
# white floor 80 m across closes the column just under the plinth (it reaches under the hub's lower disc, r >= 38)
ATRIUM_FLOOR_Z, ATRIUM_FLOOR_R = Z_CUT0 - 0.05, 40.0     # the plinth (0.1 m slab) stands on it
xy_put(A["AR_FLOOR"], CX, CY, ATRIUM_FLOOR_Z, scale=(6.4 / 6.0, 6.4 / 6.0, 1), app="mikoshi_white", anchor=(-3, -3, 0.003),
       name="lift column floor")
for (r0_, r1_, seg_) in ((3.0, 12.0, 24), (12.0, 25.0, 48), (25.0, ATRIUM_FLOOR_R, 72)):
    dth_ = 360.0 / seg_
    for k in range(seg_):
        m_ = -180.0 + dth_ * (k + 0.5)
        put(A["AR_FLOOR"], m_, (r0_ + r1_) / 2.0, ATRIUM_FLOOR_Z - 0.002 - 0.002 * (k % 2), scale=((chord(r1_, dth_) + 0.06) / 6.0,
            (r1_ - r0_ + 0.05) / 6.0, 1), app="mikoshi_white", anchor=(-3, -3, 0.003), name="lift column floor")
polar_disc(Z_CUT0 + 0.05, R_PLINTH, "darkgrey_ep1", True, "lift plinth")
polar_disc(Z_CUT0 + 0.02, R_PLINTH, "matte", False, "lift plinth underside")
for k in range(16):                # a ring of light round the plinth's rim
    th_ = -180.0 + 22.5 * (k + 0.5)
    x_, y_ = P(th_, R_PLINTH - 0.45)
    strip_xy(x_, y_, Z_CUT0 + 0.05, along_y=abs(_m.sin(_m.radians(th_))) < 0.7071, length=2.4, name="lift plinth light")
p.light((CX, CY - 9.0, Z_CUT0 + 3.0), 900, 12, color=CYAN, name="lift plinth light")
p.light((CX, CY + 9.0, Z_CUT0 + 3.0), 900, 12, color=VIOLET, name="lift plinth light")
# the open column between the levels: soft white lights east and west of the shafts, every ~60 m
ATRIUM_LIGHT_Z = (3960.0, 4020.0, 4090.0, 4155.0, 4225.0, 4290.0, 4355.0)
for k, z_ in enumerate(ATRIUM_LIGHT_Z):
    for sgn in (-1.0, 1.0):
        p.light((CX + sgn * 15.0, CY + (4.0 if k % 2 else -4.0), z_), 2200, 20, temp=5200, name="lift column light")
# the dome's cap: the spire used to close the glass dome's top; now a glowing ceiling closes it (the spire's foot
# rests on it). The dome's last band of glass (16 panes) is 8.98 m from the axis at this height.
DOME_CAP_Z, DOME_CAP_R = 4441.5, 8.9
assert abs(DOME_CAP_Z - Z_CUT1) < 0.1 and DOME_CAP_R < _m.sqrt(DOME_R ** 2 - (DOME_CAP_Z - ADMIN_Z) ** 2) * _m.cos(_m.pi / 16)
polar_disc(DOME_CAP_Z, DOME_CAP_R, "mikoshi_white", False, "dome cap", r_mid=3.0)
for _i in (-1, 1):                 # a luminous ceiling: four light panels, 12.6 m square inside the cap's circle
    for _j in (-1, 1):
        xy_put(ORB_LIGHT, CX + _i * 3.15, CY + _j * 3.15, DOME_CAP_Z - 0.02, scale=(6.3 / 6.17, 6.3 / 6.0, 1),
               anchor=(3.085, -3.0, -0.061), name="dome cap light")
p.light((CX, CY, DOME_CAP_Z - 2.0), 2500, 14, temp=5200, name="dome cap light")

# ---- A5. floors round the shafts: the Sky Deck's and the dome's openings now follow the two shafts ----------------
def rect_minus(x0, x1, y0, y1, holes):
    """[x0,x1]x[y0,y1] minus the given rectangles, as a list of rectangles (grid cells, merged along x)."""
    xs = sorted({x0, x1} | {min(max(v, x0), x1) for h in holes for v in (h[0], h[1])})
    ys = sorted({y0, y1} | {min(max(v, y0), y1) for h in holes for v in (h[2], h[3])})
    out = []
    for ya, yb in zip(ys, ys[1:]):
        if yb - ya < 0.01:
            continue
        run = None
        for xa, xb in zip(xs, xs[1:]):
            if xb - xa < 0.01:
                continue
            xm, ym = (xa + xb) / 2.0, (ya + yb) / 2.0
            inside = any(h[0] <= xm <= h[1] and h[2] <= ym <= h[3] for h in holes)
            if inside:
                if run:
                    out.append(run)
                run = None
            elif run and abs(run[1] - xa) < 1e-9:
                run = (run[0], xb, ya, yb)
            else:
                if run:
                    out.append(run)
                run = (xa, xb, ya, yb)
        if run:
            out.append(run)
    return out


SHAFT_RECTS = [(d["x0"], d["x1"], d["y0"], d["y1"]) for d in (GLS, NLS)]


def fill_rects(rects, z, app, name, collision=True, underside=True, face_up=True):
    n = 0
    for (x0, x1, y0, y1) in rects:
        if x1 - x0 < 0.01 or y1 - y0 < 0.01:
            continue
        xy_put(A["AR_FLOOR"], (x0 + x1) / 2.0, (y0 + y1) / 2.0, z + (0.004 if face_up else -0.02),
               scale=((x1 - x0) / 6.0 + 0.004, (y1 - y0) / 6.0 + 0.004, 1), app=app, anchor=(-3, -3, 0.003),
               pitch=0.0 if face_up else 180.0, name=name)
        if underside:
            xy_put(A["AR_FLOOR"], (x0 + x1) / 2.0, (y0 + y1) / 2.0, z - 0.03, scale=((x1 - x0) / 6.0, (y1 - y0) / 6.0, 1),
                   app="matte", anchor=(-3, -3, 0.003), pitch=180, name=name + " underside")
        if collision:
            p.box(((x0 + x1) / 2.0, (y0 + y1) / 2.0, z - 0.5), (x1 - x0, y1 - y0, 1.0), name=name + " collision")
        n += 1
    return n


deck_fill = fill_rects(rect_minus(HX0, HX1, HY0, HY1, SHAFT_RECTS), DECK_Z, "mikoshi_white", "sky deck floor filler", underside=False)
roof_fill = fill_rects(rect_minus(HX0 - 0.3, HX1 + 0.3, HY0 - 0.3, HY1 + 0.3, SHAFT_RECTS), DECK_Z + 7.0, "matte",
                       "sky deck roof collar", collision=False, underside=False, face_up=False)
# the dome: its round floor starts at r 7 and two landing strips cross the spire's old place south of the Grand
# Lift's door line and north of the North Lift's; between them only the shafts stood -- fill what they leave
_dome_rects = [r for r in rect_minus(CX - DOME_IN_R - 0.1, CX + DOME_IN_R + 0.1, HY0, HY1, SHAFT_RECTS)]
dome_fill = fill_rects(_dome_rects, ADMIN_Z, "mikoshi_white", "dome floor filler")
# the dome's landing strips had no underside (the spire hid them): seen through the Sky Deck's glass roof now
_und = 0
for (y0_, y1_) in ((CY - DOME_IN_R, HY0), (HY1, CY + DOME_IN_R)):
    for j in range(4):
        ya, yb = y0_ + (y1_ - y0_) * j / 4.0, y0_ + (y1_ - y0_) * (j + 1) / 4.0
        ym = (ya + yb) / 2.0
        hw = dome_strip_hw(ya, yb)          # r22: as wide as the strip it lies under
        xy_put(A["AR_FLOOR"], CX, ym, ADMIN_Z - 0.03, scale=(2 * hw / 6.0, (yb - ya) / 6.0 + 0.01, 1), app="matte",
               anchor=(-3, -3, 0.003), pitch=180, name="dome landing floor underside")
        _und += 1
_log("floors round the shafts: Sky Deck %d filler(s), roof collar %d, dome %d filler(s), dome landing undersides %d" % (
    deck_fill, roof_fill, dome_fill, _und))

# ---- A6. the walkways' ends and the walkways' undersides inside the open column ----------------------------------
# The south walkways and bridges are 8 m wide (x CX0..CX1, their glass 0.4 m outside); the Grand Lift's shaft covers
# their end from its west face (x GLS x0) east. The North Lift's shaft stands 1.29 m further north behind the rest:
# a panel closes that notch flush with the Grand Lift's front, the walkway's full height.
SOUTH_WALKS = [("Bridge D1 (cinema)", D1_Z, 4.5, -5224.0), ("Spoke walkway L (casino ring)", SPOKE_L_Z, 8.8, -5412.0),
               ("Bridge D2 (galleria)", D2_Z, 4.5, -5257.7), ("Spoke walkway U (resort ring)", SPOKE_U_Z, 8.6, -5412.0),
               ("Bridge D3 (sky garden)", D3_Z, 4.5, -5231.2)]
for nm_, F_, h_, yend_ in SOUTH_WALKS:
    chord_wall((CX0 - 0.4, GLS["y0"]), (GLS["x0"], GLS["y0"]), F_, wall_rows(A["AR_WALL"], h_, 5.0), (0.0, -1.0),
               name=nm_ + " end wall", coll_top=F_ + h_)
Y_EDGE_S = CY - R_CUT - 1.0        # the column's south edge (the walkways run along x = -15001.5..-14993.5)
Y_EDGE_N = CY + R_CUT + 1.0


def underside_run(x0, x1, ya, yb, F, name):
    """Matte tiles under a walkway's floor between ya and yb (the floors are drawn from above only)."""
    lo, hi = min(ya, yb), max(ya, yb)
    n = max(1, int(_m.ceil((hi - lo) / 6.0)))
    for k in range(n):
        y0_, y1_ = lo + (hi - lo) * k / n, lo + (hi - lo) * (k + 1) / n
        xy_put(A["AR_FLOOR"], (x0 + x1) / 2.0, (y0_ + y1_) / 2.0, F - 0.03, scale=((x1 - x0) / 6.0 + 0.01, (y1_ - y0_) / 6.0 + 0.01, 1),
               app="matte", anchor=(-3, -3, 0.003), pitch=180, name=name)
    return n


_ul = 0
for nm_, F_, h_, yend_ in SOUTH_WALKS:
    _ul += underside_run(CX0 - 0.4, CX1 + 0.4, Y_DOOR, Y_EDGE_S, F_, nm_ + " underside")
_ul += underside_run(XB0 - 0.4, XB1 + 0.4, YB_DOOR, Y_EDGE_N, SL_Z, "North walkway L (casino ring) underside")
_ul += underside_run(XB0 - 0.4, XU1 + 0.4, YB_DOOR, Y_JOG, SPOKE_U_Z, "North walkway U landing underside")
_ul += underside_run(XU0 - 0.4, XU1 + 0.4, Y_JOG, Y_EDGE_N, SPOKE_U_Z, "North walkway U (resort ring) underside")
_log("walkway ends closed at %d levels; %d underside tiles inside the column" % (len(SOUTH_WALKS), _ul))

# ---- A7. a new entrance at every landing ---------------------------------------------------------------------------
# r22 (the owner, 2026-11-17: "fix the elevators buttons outside the elevators getting covered on almost every floor"):
# r20 centred the portal on the real door (3.4 m either side) and its left column came to stand right on the lift's
# call panel (NCWE puts it 3.12 m left of the lift's middle), at all 13 stops of both lifts; on the walkways and bridges
# (8 m between their glass, the lifts 1.3 m off their middle) the right column stood in the glass. Now the panel side's
# column stands just outside the panel's window and its frame, the other one mirrors it where the room has space for it
# and stands against the room's side (its glass or wall) where it has not; the lintel, its light and the mat span the
# two. The glowing door posts are gone from these two lifts: r20's architrave and light line frame the doors.
PORTAL_W, PORTAL_D = 0.6, 0.45     # a column's width and depth
PORTAL_PANEL_GAP = 0.04            # the panel side's column stands this far outside the panel window's frame
PANEL_FRAME = 0.10                 # build16_fix's glass posts either side of a panel's window
PORTAL_ROOM_GAP = 0.02             # a column against the room's side stands this far off it
PORTAL_ARCH_GAP = 0.25             # ... and never closer than this to the door's architrave (build20_lifts: 0.12 m wide)
MAT_DEPTH = 3.2                    # the landing mat in front of the doors
ENTRANCES = []
import walkable as _wk12


def _room_reach(L, dxy, t, n, z, sgn, limit=6.5, extra=()):
    """How far from the door's middle along the face (towards sgn) the strip in front of it (out to the columns' depth,
    from knee to head height) is free of collision boxes other than the lift's own: where the room's glass or wall is."""
    ends = [(dxy[0] + t[0] * sgn * d_ + n[0] * o_, dxy[1] + t[1] * sgn * d_ + n[1] * o_) for d_ in (0.0, limit) for o_ in (0.0, PORTAL_D)]
    x0, x1 = min(q[0] for q in ends) - 0.05, max(q[0] for q in ends) + 0.05
    y0, y1 = min(q[1] for q in ends) - 0.05, max(q[1] for q in ends) + 0.05
    # by their boxes' extents (a walkway's glass is one long box: its middle can be 200 m off)
    boxes = [b for b in _wk12.boxes_of(c for c in p.collisions.values() if not (c.get("Name") or "").startswith(L["name"]))
             if b.hi[2] > z + 0.3 and b.lo[2] < z + 2.6 and b.hi[0] >= x0 and b.lo[0] <= x1 and b.hi[1] >= y0 and b.lo[1] <= y1]
    boxes += [_wk12.Box(((e_[0] + e_[1]) / 2.0, (e_[2] + e_[3]) / 2.0, (e_[4] + e_[5]) / 2.0), (0.0, 0.0, 0.0, 1.0),
                        ((e_[1] - e_[0]) / 2.0, (e_[3] - e_[2]) / 2.0, (e_[5] - e_[4]) / 2.0), e_[6]) for e_ in extra]
    d = 0.0
    while d < limit:
        for out in (0.03, 0.22, PORTAL_D):
            for zz in (z + 0.5, z + 1.4, z + 2.4):
                pt = (dxy[0] + t[0] * sgn * d + n[0] * out, dxy[1] + t[1] * sgn * d + n[1] * out, zz)
                for b in boxes:
                    if b.contains(pt):
                        return round(d, 3), b.name
        d += 0.02
    return limit, None


def lift_entrance(L, z, label, glow, room_h, where, extra=()):
    """extra: (x0, x1, y0, y1, z0, z1, name) boxes of walls built later (r22: the Staff Residences' bridge, build14)."""
    nx, ny = lw({"x": 0.0, "y": 0.0, "yaw": L["yaw"]}, 0.0, -1.0)      # out of the doors
    tx, ty = -ny, nx                                                   # along the front (the lift's local +x)
    dxy = door_point(L)
    yaw_out = _m.degrees(_m.atan2(ny, nx)) - 90.0
    H = min(L["door_h"] + 1.5, room_h - 0.25)                          # the columns' height
    lint0 = z + L["door_h"] + 0.3                                      # the lintel's underside
    # where the columns go (along the front, from the door's middle): the call panel's side first
    side = -1.0 if L["panel_left"] else 1.0
    u_panel = panel_x(L) - L["door_c"]
    inner_p = abs(u_panel) + PANEL_WIN_W / 2.0 + PANEL_FRAME + PORTAL_PANEL_GAP
    reach = {sgn: _room_reach(L, dxy, (tx, ty), (nx, ny), z, sgn, extra=extra) for sgn in (-1.0, 1.0)}
    cols = {}
    rp, rp_by = reach[side]
    assert inner_p + PORTAL_W + PORTAL_ROOM_GAP <= rp, ("%s %.2f: no room for the panel side's column (%.2f m to %s)" %
                                                       (L["name"], z, rp, rp_by))
    cols[side] = (inner_p, inner_p + PORTAL_W)
    ro, ro_by = reach[-side]
    arch = L["door_w"] / 2.0 + SHAFT_GAP + 0.12 + PORTAL_ARCH_GAP     # the architrave's outer edge, and a gap
    if inner_p + PORTAL_W + PORTAL_ROOM_GAP <= ro:
        cols[-side] = (inner_p, inner_p + PORTAL_W)                     # the mirror image: the door in the middle
    else:
        outer = ro - PORTAL_ROOM_GAP
        assert outer - PORTAL_W >= arch, ("%s %.2f: no room for the far column (%.2f m to %s)" % (L["name"], z, ro, ro_by))
        cols[-side] = (outer - PORTAL_W, outer)                         # against the room's side
    # the portal: two dark columns standing against the shaft, a lintel across with the lift's name
    for sgn in (-1.0, 1.0):
        uc = sgn * (cols[sgn][0] + cols[sgn][1]) / 2.0
        cx_, cy_ = dxy[0] + tx * uc + nx * PORTAL_D / 2.0, dxy[1] + ty * uc + ny * PORTAL_D / 2.0
        xy_put(PILASTER, cx_, cy_, z, yaw=yaw_out, scale=(PORTAL_W / 1.04, PORTAL_D / 2.004, H / 4.001), anchor=(0.0, 0.0, 0.0),
               name=L["name"] + " portal column")
        p.box((cx_, cy_, z + H / 2.0), (PORTAL_W, PORTAL_D, H), yaw=yaw_out, name=L["name"] + " portal column collision")
    u_lo, u_hi = -cols[-1.0][1], cols[1.0][1]                          # the portal's outer edges
    i_lo, i_hi = -cols[-1.0][0], cols[1.0][0]                          # its columns' inner faces
    la = (dxy[0] + tx * u_lo + nx * PORTAL_D, dxy[1] + ty * u_lo + ny * PORTAL_D)
    lb = (dxy[0] + tx * u_hi + nx * PORTAL_D, dxy[1] + ty * u_hi + ny * PORTAL_D)
    chord_wall(la, lb, lint0, [(A["AR_WALL"], z + H - lint0)], (nx, ny), name=L["name"] + " portal lintel", collision=False)
    sign_scale = 1.6                                                   # letters 0.39 m tall (0.244 m at scale 1)
    us = (u_lo + u_hi) / 2.0                                           # r22: in the lintel's middle
    plate_text(label, dxy[0] + tx * us + nx * (PORTAL_D + 0.03), dxy[1] + ty * us + ny * (PORTAL_D + 0.03),
               lint0 + (z + H - lint0 - 0.244 * sign_scale) / 2.0, yaw_out, scale=sign_scale, app=GLOW, name=L["name"] + " portal sign")
    # a line of light under the lintel, facing down, from column to column
    um = (i_lo + i_hi) / 2.0
    lx_, ly_ = dxy[0] + tx * um + nx * (PORTAL_D * 0.55), dxy[1] + ty * um + ny * (PORTAL_D * 0.55)
    span = i_hi - i_lo
    along_y = abs(ty) > abs(tx)
    sx, sy = ((0.15 / 6.17, span / 6.0) if along_y else (span / 6.17, 0.15 / 6.0))
    xy_put(ORB_LIGHT, lx_, ly_, lint0 - 0.01, scale=(sx, sy, 1), anchor=(3.085, -3.0, -0.061), name=L["name"] + " portal light line")
    for sgn in (-1.0, 1.0):
        p.light((dxy[0] + nx * 1.4 + tx * sgn * 2.2, dxy[1] + ny * 1.4 + ty * sgn * 2.2, lint0 - 0.25), 650, 7, color=glow,
                name=L["name"] + " portal light")
    p.light((dxy[0] + nx * 2.2, dxy[1] + ny * 2.2, z + 2.6), 500, 6, temp=3600, name=L["name"] + " landing light")
    # the landing mat: dark floor, glowing edges along both sides, under the portal
    mw = u_hi - u_lo
    mu = (u_lo + u_hi) / 2.0
    mcx, mcy = dxy[0] + tx * mu + nx * MAT_DEPTH / 2.0, dxy[1] + ty * mu + ny * MAT_DEPTH / 2.0
    xy_put(A["AR_FLOOR"], mcx, mcy, z + 0.014, yaw=yaw_out, scale=(mw / 6.0, MAT_DEPTH / 6.0, 1), app="darkgrey_ep1",
           anchor=(-3, -3, 0.003), name=L["name"] + " landing mat")
    for sgn in (-1.0, 1.0):
        sx_, sy_ = mcx + tx * sgn * (mw / 2.0 - 0.12), mcy + ty * sgn * (mw / 2.0 - 0.12)
        strip_xy(sx_, sy_, z + 0.004, along_y=abs(ny) > abs(nx), length=MAT_DEPTH - 0.2, name=L["name"] + " landing mat light")
    ENTRANCES.append({"lift": L["name"], "z": z, "where": where, "door": (round(dxy[0], 3), round(dxy[1], 3)),
                      "front": (round(nx, 3), round(ny, 3)), "columns_h": round(H, 2),
                      "columns": [[round(u_lo, 3), round(i_lo, 3)], [round(i_hi, 3), round(u_hi, 3)]],
                      "panel": round(u_panel, 4), "reach": {"panel side": [rp, rp_by], "far side": [ro, ro_by]}})


GL_ROOMS = {D1_Z: ("Palace Cinema bridge", 4.5), SPOKE_L_Z: ("casino ring walkway", 8.8), D2_Z: ("Galleria bridge", 4.5),
            SPOKE_U_Z: ("resort ring walkway", 8.6), D3_Z: ("Sky Garden bridge", 4.5), DECK_Z: ("Sky Deck", 7.0),
            ADMIN_Z: ("Head Admin Dome", 7.9)}
NL_ROOMS = {SPOKE_L_Z: ("north casino walkway", 8.8), SPOKE_U_Z: ("north resort walkway", 8.6), DECK_Z: ("Sky Deck", 7.0),
            ADMIN_Z: ("Head Admin Dome", 7.9), SR_F1: ("Staff Residences bridge", 4.5),       # r15: the residences' stop
            TH_Z: ("Opera bridge", 4.6)}                                                   # r30: the Holo Opera House
for z_ in GLL["stops"]:
    lift_entrance(GLL, z_, "GRAND LIFT", CYAN, GL_ROOMS[z_][1], GL_ROOMS[z_][0])
# r22: the Staff Residences' bridge (build14) is built after this: its glass (XB0..XB1, like the north walkways') given here
_SR_BRIDGE = [(XB0 - 0.3, XB0, NLL["y"] - 2.0, NLL["y"] + 40.0, SR_F1, SR_F1 + 4.5, "Staff Residences bridge glass (build14)"),
              (XB1, XB1 + 0.3, NLL["y"] - 2.0, NLL["y"] + 40.0, SR_F1, SR_F1 + 4.5, "Staff Residences bridge glass (build14)")]
# r30: the Opera bridge (build30_theater) is built after this too: 11 m wide on the door's middle (th_geom.BRIDGE_W: the
# portal's column on the call panel's side needs 5 m and more), glass 4.6 m high
OP_BRIDGE_HW = 5.5
_OP_BRIDGE = [(door_point(NLL)[0] - OP_BRIDGE_HW - 0.3, door_point(NLL)[0] - OP_BRIDGE_HW, NLL["y"] - 2.0, NLL["y"] + 40.0, TH_Z,
               TH_Z + 4.6, "Opera bridge glass (build30)"),
              (door_point(NLL)[0] + OP_BRIDGE_HW, door_point(NLL)[0] + OP_BRIDGE_HW + 0.3, NLL["y"] - 2.0, NLL["y"] + 40.0, TH_Z,
               TH_Z + 4.6, "Opera bridge glass (build30)")]
for z_ in NLL["stops"]:
    lift_entrance(NLL, z_, "NORTH LIFT", VIOLET, NL_ROOMS[z_][1], NL_ROOMS[z_][0],
                  extra=_SR_BRIDGE if abs(z_ - SR_F1) < 1e-6 else _OP_BRIDGE if abs(z_ - TH_Z) < 1e-6 else ())
assert len(ENTRANCES) == len(GLL["stops"]) + len(NLL["stops"]) == 13, len(ENTRANCES)   # r15: 11 + the residences; r30: the opera
R12_INFO["entrances"] = ENTRANCES
# the dome's HEAD ADMIN and STAFF ONLY signs hung on the spire (r 8.35): they go up on the Grand Lift's shaft, above
# its portal, facing the people it brings up
_signs = [k for k, o in p.added.items() if (o.get("Name") or "").startswith(("head admin sign ", "dome staff only sign "))]
assert len(_signs) == 18, len(_signs)          # "HEAD ADMIN" and "STAFF ONLY": 9 letters each
for _oid in _signs:
    p.delete(_oid)
_gx, _gy = door_point(GLL)
_gn = lw({"x": 0.0, "y": 0.0, "yaw": GLL["yaw"]}, 0.0, -1.0)
_gyaw = _m.degrees(_m.atan2(_gn[1], _gn[0])) - 90.0
plate_text("HEAD ADMIN", _gx + _gn[0] * 0.05, _gy + _gn[1] * 0.05, ADMIN_Z + 5.25, _gyaw, scale=2.4, app=GLOW, name="head admin sign")
plate_text("STAFF ONLY", _gx + _gn[0] * 0.05, _gy + _gn[1] * 0.05, ADMIN_Z + 6.55, _gyaw, scale=1.5, app="moth_bar_red",
           name="dome staff only sign")
assert ADMIN_Z + 6.55 + 0.244 * 1.5 < SH_Z1 - 0.3
_log("entrances: %d (Grand Lift %d, North Lift %d)" % (len(ENTRANCES), len(GLL["stops"]), len(NLL["stops"])))

print("build12 A:", "; ".join(R12_LOG))
R12_LOG = []

# =============================================================================================== B. holo fish
# Corpo Plaza's giant holographic fish (the roundabout's, flying_plaza_fish_v1.ent): each swims a loop inside a box
# round its anchor -- x -83.4..83.3 along its yaw, y -53.5..53.2 across, z -9.4..+43.0 (asset_info). r12's two (r 350,
# z 4155) could reach r 412 and ring U's hull. Now ten fish, every loop kept in the open space in front of the rings'
# windows (the hull's faces, binned by height: the rings' inner noses start at r 380 from z 3990 to 4070 (ring L) and
# 4150 to 4222 (ring U); the D2 rim fills r 240-320 from 4070 to 4150, the D3 rim r 240-290 from 4220 up):
#   - anchors at r 315: the loop's box spans r 261.5..368.5, its far corners 377.8
#   - ring L's fish at z 4022 (4012.6..4065: ring L's windows, under the D2 rim), ring U's at 4168 (4158.6..4211:
#     ring U's windows, between the D2 and D3 rims)
#   - five each side of the spokes, clear of the spokes and walkways at +-90 deg (a box spans +-14.8 deg there);
#     their long axis along the ring. A fish streams within ~205 m of its anchor (NCWE: twice its bounds' radius).
p.folder("CP Holo fish (r13)", "#7FD3FF")
FISH_R = 315.0
FISH_L_Z, FISH_U_Z = 4022.0, 4168.0
FISH_BOX = (-83.432, 83.298, -53.499, 53.214, -9.436, 43.006)
_old_fish = [k for k, e in p.elements.items() if e["Properties"].get("Resource") == CP_FISH]
assert len(_old_fish) == 2, len(_old_fish)
for _k in _old_fish:
    p.delete(_k)
RING_FISH = [(-150.8, FISH_L_Z, "nightclub"), (-121.6, FISH_L_Z, "west casino"), (-58.4, FISH_L_Z, "east casino and Sky Lounge"),
             (-29.2, FISH_U_Z, "pool deck and staff area"), (0.0, FISH_U_Z, "hotel east wing"), (29.2, FISH_U_Z, "hotel east wing"),
             (58.4, FISH_L_Z, "arms market"), (121.6, FISH_L_Z, "food hall"), (150.8, FISH_U_Z, "hotel west wing"),
             (180.0, FISH_U_Z, "hotel west wing")]
FISH_PLACED = []
for k_, (th_, z_, where_) in enumerate(RING_FISH):
    x_, y_ = P(th_, FISH_R)
    p.entity(CP_FISH, (x_, y_, z_), yaw=th_ + 90.0, app="default", name="Corpo Plaza holo fish %d (%s)" % (k_ + 1, where_))
    # the loop's box, turned with the fish: its far corners must stay off the rings' hull, its angle off the spokes
    yaw_ = _m.radians(th_ + 90.0)
    corners = [(x_ + lx * _m.cos(yaw_) - ly * _m.sin(yaw_), y_ + lx * _m.sin(yaw_) + ly * _m.cos(yaw_))
               for lx in FISH_BOX[:2] for ly in FISH_BOX[2:4]]
    r_far = max(_m.hypot(cx_ - CX, cy_ - CY) for cx_, cy_ in corners)
    angs_ = [_m.degrees(_m.atan2(cy_ - CY, cx_ - CX)) for cx_, cy_ in corners]
    assert r_far < 379.0 and all(abs(abs(a_) - 90.0) > 3.0 for a_ in angs_), (th_, r_far, angs_)
    assert z_ + FISH_BOX[5] < 4070.0 or z_ + FISH_BOX[4] > 4150.0, z_
    FISH_PLACED.append((round(th_, 1), round(x_, 2), round(y_, 2), z_, where_, round(r_far, 1)))
_angles = sorted(t for t, *_ in RING_FISH)
_gaps = [(b_ - a_) for a_, b_ in zip(_angles, _angles[1:] + [_angles[0] + 360.0])]
assert len(FISH_PLACED) == 10 and max(_gaps) <= 65.0, _gaps
R12_INFO["fish"] = FISH_PLACED
_log("holo fish: 10 at r %.0f (z %.0f ring L / %.0f ring U), loops reach r %.1f at most (the rings' hull starts at 380), "
     "widest gap %.0f deg (across the spokes)" % (FISH_R, FISH_L_Z, FISH_U_Z, max(f_[5] for f_ in FISH_PLACED), max(_gaps)))

# =============================================================================================== C. red runners
# A 3 m runner of the Mikoshi red floor (the Arasaka floor's own "mikoshi_red" look, as in the Grand Hotel's
# corridors) down the middle of every walkway and bridge from the lifts' landing mats to the rooms they serve,
# across the mezzanines, and from the Sky Port's shuttle door through the gangway and over the Sky Deck to the
# Grand Lift. 1 cm above the white floor (whose tiles alternate 0 / 6 mm), under the landing mats (14 mm).
p.folder("CP Red runners (r13)", "#C0182C")
RUN_W, RUN_DZ = 3.0, 0.010
RUNS = []


def runner(x0, x1, y0, y1, F, name):
    """A straight runner over the rectangle x0..x1, y0..y1 (one of the two is RUN_W): tiles of at most 6 m."""
    along_y = (y1 - y0) >= (x1 - x0)
    L = (y1 - y0) if along_y else (x1 - x0)
    n = max(1, int(_m.ceil(L / 6.0 - 1e-9)))
    for k in range(n):
        if along_y:
            cx_, cy_, sx_, sy_ = (x0 + x1) / 2.0, y0 + L * (k + 0.5) / n, (x1 - x0) / 6.0, L / n / 6.0
        else:
            cx_, cy_, sx_, sy_ = x0 + L * (k + 0.5) / n, (y0 + y1) / 2.0, L / n / 6.0, (y1 - y0) / 6.0
        xy_put(A["AR_FLOOR"], cx_, cy_, F + RUN_DZ, scale=(sx_ + 0.002, sy_ + 0.002, 1), app="mikoshi_red",
               anchor=(-3, -3, 0.003), name=name)
    RUNS.append({"name": name, "x": [round(x0, 3), round(x1, 3)], "y": [round(y0, 3), round(y1, 3)], "z": F,
                 "length": round(L, 2), "tiles": n})
    return n


GL_MAT_Y = GLS["y0"] - MAT_DEPTH          # the Grand Lift's landing mats end here (south)
NL_MAT_Y = NLS["y1"] + MAT_DEPTH          # the North Lift's (north)
_h = RUN_W / 2.0
_spoke_front = door_point(LIFTS["Spoke lift"])[1]                 # the arrivals mezzanine ends at the spoke lift's shaft
_nspoke_front = door_point(LIFTS["North spoke lift 1"])[1]         # the north mezzanine at the north spoke lifts' block
assert -5419.7 < _spoke_front < -5412.0 and YN_GLASS < _nspoke_front < YN_GLASS + 7.65, (_spoke_front, _nspoke_front)
runner(XC - _h, XC + _h, _spoke_front + 0.08, GL_MAT_Y, SPOKE_L_Z, "C1 walkway red runner")   # over the arrivals mezzanine
runner(XC - _h, XC + _h, -5412.0, GL_MAT_Y, SPOKE_U_Z, "C2 walkway red runner")
runner(XC - _h, XC + _h, -5224.0, GL_MAT_Y, D1_Z, "C3 cinema bridge red runner")
runner(XC - _h, XC + _h, -5257.7, GL_MAT_Y, D2_Z, "C4 galleria bridge red runner")
runner(XC - _h, XC + _h, -5231.2, GL_MAT_Y, D3_Z, "C5 sky garden bridge red runner")
runner(XBC - _h, XBC + _h, NL_MAT_Y, _nspoke_front - 0.08, SL_Z, "C7 walkway red runner")    # over the north mezzanine
_xuc = (XU0 + XU1) / 2.0
runner(XBC - _h, _xuc + _h, NL_MAT_Y, Y_JOG, SPOKE_U_Z, "C8 landing red runner")
runner(_xuc - _h, _xuc + _h, Y_JOG, YN_GLASS, SPOKE_U_Z, "C8 walkway red runner")
runner(XC - _h, XC + _h, DOOR_Y + 0.1, GL_MAT_Y, DECK_Z, "Sky Port red runner")               # shuttle door -> gangway -> deck
_tiles = sum(r_["tiles"] for r_ in RUNS)
_len = sum(r_["length"] for r_ in RUNS)
R12_INFO["runners"] = RUNS
_log("red runners: %d runs, %.0f m, %d tiles" % (len(RUNS), _len, _tiles))
print("build12 B/C:", "; ".join(R12_LOG))
R12_LOG = []

# =============================================================================================== D. art
# 2-3 pieces per area, kept quiet: framed paintings (the game's rich_painting canvases in their gilt frames -- the
# frames' metal and default looks cover the canvas with a dark pane in NCWE Studio, the gold look shows it), a few
# weapon posters in the arms market,
# sculptures on dark plinths. Wall spots are the partitions' outer stretches (r 428.5-437, beside the 8 m doorways)
# or whole end walls, checked free with rays in NCWE Studio (rays 1.2 m in front of each spot, across its width,
# reached the wall); the large halls get 4 m canvases (scale 2.0-2.2);
# a canvas faces its local -Y, its frame's back is at +0.03 m; a poster faces its local +Y.
p.folder("CP Art (r13)", "#E0B0FF")
PNT = B + "decoration\\misc\\painting\\rich_painting\\"
PNT_EP1 = "ep1\\environment\\decoration\\misc\\painting\\rich_painting\\"
CANVAS = {"land": [PNT + "rich_painting_%s.mesh" % k for k in ("aa", "ab", "ac", "ad", "ae", "af", "ag", "ah", "ai", "aj")] +
                  [PNT_EP1 + "rich_painting_%s.mesh" % k for k in ("au", "aw")],
          "tall": [PNT + "rich_painting_%s.mesh" % k for k in ("ap", "aq")],
          "square": [PNT + "rich_painting_at.mesh"]}
FRAME = {"land": PNT + "rich_painting_frame_a.mesh", "tall": PNT + "rich_painting_frame_d.mesh",
         "square": PNT + "rich_painting_frame_f.mesh"}
FRAME_H = {"land": 0.925, "tall": 2.13, "square": 1.288}
FRAME_W = {"land": 2.013, "tall": 0.976, "square": 1.287}
POSTERS = [B + "decoration\\advertising\\posters\\poster\\%s.mesh" % k for k in ("poster_rifle_smart", "poster_weapon_classes", "poster_shotgun_smart")]
_pick = {"land": 0, "tall": 0, "square": 0}
ART = []


def wall_frame(th_w, side, r, F, kind, scale, look, area, z_c=None):
    """A framed painting on the radial wall at th_w, on its CCW (side +1) or CW (-1) face, centred at radius r."""
    t = tang(th_w)
    n = (t[0] * side, t[1] * side)                       # out of the wall, into the room
    x0, y0 = P(th_w, r)
    return frame_at(x0, y0, n, F, kind, scale, look, area, z_c)


def frame_at(x0, y0, n, F, kind, scale, look, area, z_c=None):
    canvas = CANVAS[kind][_pick[kind] % len(CANVAS[kind])]
    _pick[kind] += 1
    yaw = _m.degrees(_m.atan2(n[0], -n[1]))              # local -Y (the canvas's face) along n
    h = FRAME_H[kind] * scale
    zc = z_c if z_c is not None else F + max(2.3, 1.0 + h / 2.0)
    px, py = x0 + n[0] * (0.031 * scale + 0.01), y0 + n[1] * (0.031 * scale + 0.01)
    p.mesh(FRAME[kind], (px, py, zc), yaw=yaw, scale=scale, app=look, name=area + " painting frame")
    p.mesh(canvas, (px, py, zc), yaw=yaw, scale=scale, name=area + " painting")
    p.light((x0 + n[0] * 1.1, y0 + n[1] * 1.1, zc + h / 2.0 + 0.5), 260, 3.5, temp=3000, name=area + " picture light")
    ART.append({"kind": "painting", "area": area, "asset": canvas.split("\\")[-1], "frame": look, "scale": scale,
                "x": round(x0, 3), "y": round(y0, 3), "z": round(zc, 3), "n": [round(n[0], 4), round(n[1], 4)],
                "w": round(FRAME_W[kind] * scale, 3), "h": round(h, 3)})


def wall_posters(th_w, side, r, F, area, scale=1.6):
    """Three posters side by side on a radial wall (the arms market's)."""
    t = tang(th_w)
    n = (t[0] * side, t[1] * side)
    yaw = _m.degrees(_m.atan2(-n[0], n[1]))              # local +Y (a poster's face) along n
    for k, path in enumerate(POSTERS):
        x0, y0 = P(th_w, r + (k - 1) * 1.15 * scale / 1.6 * 1.0)
        # (r44: 3 cm off the wall: build44_walls.py panels it, 22 mm thick)
        p.mesh(path, (x0 + n[0] * 0.03, y0 + n[1] * 0.03, F + 2.1), yaw=yaw, scale=scale, name=area + " poster")
        ART.append({"kind": "poster", "area": area, "asset": path.split("\\")[-1], "x": round(x0, 3), "y": round(y0, 3),
                    "z": F + 2.1, "n": [round(n[0], 4), round(n[1], 4)], "w": round(0.566 * scale, 3), "h": round(0.849 * scale, 3)})
    x0, y0 = P(th_w, r)
    p.light((x0 + n[0] * 1.2, y0 + n[1] * 1.2, F + 3.6), 420, 4.5, temp=3600, name=area + " poster light")


SCULPT = {"arasaka": {"path": B + "decoration\\misc\\sculptures\\arasaka_sculpture\\arasaka_sculpture.mesh", "h": 1.544},
          "arasaka_a": {"path": B + "decoration\\misc\\sculptures\\arasaka_sculpture\\arasaka_sculpture_a.mesh", "h": 1.54},
          "exotic_a": {"path": B + "decoration\\misc\\sculptures\\exotic_sculpture\\exotic_sculpture_a.mesh", "h": 1.661},
          "exotic_b": {"path": B + "decoration\\misc\\sculptures\\exotic_sculpture\\exotic_sculpture_b.mesh", "h": 1.547},
          "crane_a": {"path": B + "decoration\\misc\\sculptures\\crane_sculpture_01\\crane_sculpture_01_a.mesh", "h": 1.582},
          "crane_b": {"path": B + "decoration\\misc\\sculptures\\crane_sculpture_01\\crane_sculpture_01_b.mesh", "h": 1.6},
          "organic_a": {"path": B + "decoration\\misc\\sculptures\\organic_deco\\organic_deco_a.mesh", "h": 1.092},
          "organic_b": {"path": B + "decoration\\misc\\sculptures\\organic_deco\\organic_deco_b.mesh", "h": 1.1}}
PLINTH_W, PLINTH_H = 1.0, 0.85


def sculpture(x, y, F, key, yaw, area, scale=1.0):
    xy_put(PILASTER, x, y, F, yaw=yaw, scale=(PLINTH_W / 1.04, PLINTH_W / 2.004, PLINTH_H / 4.001), anchor=(0.0, 0.0, 0.0),
           name=area + " sculpture plinth")
    p.box((x, y, F + 0.8), (PLINTH_W, PLINTH_W, 1.6), yaw=yaw, name=area + " sculpture collision")
    a = SCULPT[key]
    p.mesh(a["path"], (x, y, F + PLINTH_H), yaw=yaw, scale=scale, name=area + " sculpture")
    p.light((x, y, F + PLINTH_H + a["h"] * scale + 1.6), 380, 4.0, temp=3400, name=area + " sculpture light")
    ART.append({"kind": "sculpture", "area": area, "asset": a["path"].split("\\")[-1], "x": round(x, 3), "y": round(y, 3),
                "z": F, "h": round(PLINTH_H + a["h"] * scale, 3)})


R_PART = 432.75                    # the middle of a partition's outer stretch (r 428.5-437)
# ring L (walking level FL)
wall_frame(-150.0, +1, 424.0, FL, "land", 1.5, "gold", "L4 Nightclub")
wall_frame(-129.0, -1, R_PART, FL, "land", 1.3, "gold", "L4 Nightclub")
wall_frame(-96.0, -1, R_PART, FL, "land", 1.3, "gold", "L2 West casino")
sculpture(*P(-97.6, 418.0), FL, "exotic_b", -97.6 + 90.0, "L2 West casino")
wall_frame(-96.0, +1, R_PART, FL, "land", 2.0, "gold", "L1 Arrivals hall")
wall_frame(-84.0, -1, R_PART, FL, "land", 2.0, "gold", "L1 Arrivals hall")
sculpture(*P(-94.8, 417.5), FL, "arasaka", -94.8 + 90.0, "L1 Arrivals hall")
wall_frame(-84.0, +1, R_PART, FL, "land", 1.3, "gold", "L3 East casino")
wall_frame(-51.0, -1, R_PART, FL, "land", 1.3, "gold", "L3 East casino")
wall_frame(-51.0, +1, R_PART, FL, "tall", 1.25, "gold", "L5 Sky Lounge")
wall_frame(-30.0, -1, R_PART, FL, "tall", 1.25, "gold", "L5 Sky Lounge")
wall_frame(84.0, +1, R_PART, FL, "land", 2.0, "gold", "L7 North Hall")
wall_frame(96.0, -1, R_PART, FL, "land", 2.0, "gold", "L7 North Hall")
wall_frame(96.0, +1, R_PART, FL, "square", 1.3, "gold", "L8 Food Hall")
wall_frame(FA1, -1, 424.0, FL, "square", 1.3, "gold", "L8 Food Hall")
wall_posters(MA0, +1, 424.0, FL, "L9 Arms Market")
wall_posters(84.0, -1, R_PART, FL, "L9 Arms Market")
# ring U (walking level FU)
wall_frame(-117.0, +1, 421.0, FU, "square", 1.3, "gold", "U3 Spa")
wall_frame(-96.0, -1, R_PART, FU, "square", 1.3, "gold", "U3 Spa")
wall_frame(-96.0, +1, R_PART, FU, "land", 2.0, "gold", "U1 Resort lobby")
sculpture(*P(-95.0, 425.0), FU, "crane_a", -95.0 + 90.0, "U1 Resort lobby")
wall_frame(-30.0, -1, R_PART, FU, "land", 1.8, "gold", "U2 Pool deck")
wall_frame(-30.0, +1, R_PART, FU, "land", 1.2, "gold", "U5 Staff area")
wall_frame(84.0, +1, 431.0, FU, "land", 2.0, "gold", "U6 Grand Hotel lobby")
wall_frame(96.0, -1, 431.0, FU, "land", 2.0, "gold", "U6 Grand Hotel lobby")
sculpture(*P(85.3, 418.0), FU, "exotic_a", 85.3 + 90.0, "U6 Grand Hotel lobby")
# the wheel rooms
wall_frame(-105.0, +1, 266.0, D2_Z, "land", 2.2, "gold", "W2 Galleria")
wall_frame(-75.0, -1, 266.0, D2_Z, "land", 2.2, "gold", "W2 Galleria")
# (r42: at r 285.5, on the wall beside the doorway to the casino. It hung at r 280 from before that doorway, r 274..282,
# was there (r20): over the glass beside the door and 28 cm into the door itself)
wall_frame(-75.0, -1, 285.5, D2_Z, "tall", 1.6, "gold", "W2 Galleria")
sculpture(*P(-100.0, 273.0), D2_Z, "crane_b", -100.0 + 90.0, "W2 Galleria")
sculpture(*P(-92.0, 254.3), D3_Z, "organic_a", -92.0 + 90.0, "W3 Sky Garden")
sculpture(*P(-88.0, 254.3), D3_Z, "organic_b", -88.0 + 90.0, "W3 Sky Garden")
# the Sky Deck: two sculptures either side of the way from the Sky Port to the Grand Lift
sculpture(XC - 6.0, -5011.0, DECK_Z, "arasaka_a", 0.0, "T1 Sky Deck")
sculpture(XC + 6.0, -5011.0, DECK_Z, "arasaka", 0.0, "T1 Sky Deck")
# the Head Admin Dome: a painting on each shaft's outer side
frame_at(GLS["x1"], (GLS["y0"] + GLS["y1"]) / 2.0, (1.0, 0.0), ADMIN_Z, "land", 1.2, "gold", "T2 Head Admin Dome", z_c=ADMIN_Z + 2.2)
frame_at(NLS["x0"], (NLS["y0"] + NLS["y1"]) / 2.0, (-1.0, 0.0), ADMIN_Z, "land", 1.2, "gold", "T2 Head Admin Dome", z_c=ADMIN_Z + 2.2)
_areas = sorted({a_["area"] for a_ in ART})
R12_INFO["art"] = ART
_log("art: %d paintings, %d posters, %d sculptures in %d areas" % (
    sum(1 for a_ in ART if a_["kind"] == "painting"), sum(1 for a_ in ART if a_["kind"] == "poster"),
    sum(1 for a_ in ART if a_["kind"] == "sculpture"), len(_areas)))
R12_SUMMARY = {"meshes": len(p.added) - R12_START["meshes"], "elements": len(p.elements) - R12_START["elements"],
               "collisions": len(p.collisions) - R12_START["collisions"]}
print("build12 D:", "; ".join(R12_LOG), "| net change", R12_SUMMARY)
