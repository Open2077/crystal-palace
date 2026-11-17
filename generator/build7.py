# build7 (kit r10; exec'd by build5.py after build6.py, before the space backdrop and the shift): modelled lift shafts.
#
# NCWE's elevators bring their cabin, call panels, landing doors and INVISIBLE shaft walls (collision only): between
# their stops the cabins ran through open space, and the walkways ended in the void beside them. Every lift now has a
# shaft you can see:
#   - the Grand Lift and the North Lift share one central core (they stand side by side on the station axis): Arasaka
#     wall panels from 5 m below the cinema stop to 8 m above the dome stop, a door opening at every landing door, and
#     its faces close the ends of every walkway and bridge that meets the lifts
#   - the two north spoke lifts share one block in the North Hall; the south spoke lift has its own shaft in the
#     arrivals hall
#   - the two ring elevators, which cross the open space between ring L and ring U, run in glass shafts
# Every landing gets glowing door posts, the lift's name over the door and a light; shafts that stand on a floor start
# at that floor (their pits would poke out under the rings), the core gets a pit floor and a cap.
p.folder("CP Lift shafts", "#C8D2DC")
SHAFT_C = 0.12          # clearance between a cabin's footprint and the inside of its shaft
SHAFT_T = 0.30          # wall thickness (chord_wall's collision box)
SHAFT_GAP = 0.08        # a landing door's opening is this much larger all round (the door brings its own frame)
SHAFT_ROW = 6.0         # target height of one row of wall modules
FRONT_OUT = 0.10        # the front wall stands this far outside the landing-door plane (keeps its collision off the cabin)
# r11: the call panels. NCWE puts one beside every landing door (NCWE.Core ElevatorLayout.Panel): on the landing wall's
# plane (WallY), PANEL_SIDE beyond the door's edge on the PanelOnLeft side, its screen's centre PANEL_Z above the floor,
# 0.24 x 0.46 m, 0.053 m deep towards the landing. r10's front walls (their face FRONT_OUT in front of that plane) and door
# posts buried them: each panel now gets a window through the wall with a niche behind it, and the posts stand clear.
PANEL_Z, PANEL_SIDE = 1.475, 0.30
PANEL_WIN_W, PANEL_WIN_H = 0.40, 0.62    # the window round a panel (the panel itself 0.241 x 0.461)
NICHE_BACK = 0.005                       # the niche's back stands this far behind the panel's back (the wall plane)
POST_OUT = 0.50                          # door posts: centred this far beyond the door opening's edge (+0.08)
POST_HALF_W, POST_PANEL_GAP = 0.09, 0.03  # r22: a post's half width (ARA_GLOW at 0.06), and its gap to a panel's window
POSTS_R22 = []                           # r22: (lift, the posts' distance from the door's middle, the panel's)


# r20: where the landing door really stands. NCWE puts a lift's landing door at its type's LandingDoorPivot turned by
# LandingDoorYaw; the type's DoorCenter / DoorWidth are not that door: for the megabuilding lift DoorCenter is -1.32
# while the door it places is centred at +0.016 (its bounding box from that pivot), so r10..r19 cut every opening of
# the Grand Lift, the North Lift and both north spoke lifts 1.34 m beside the door, at every floor (the owner,
# 2026-11-17: "the frame around the elevator doesnt perfectely fit the elevator doors ... for almost all elevators
# not all"); the common lift's door is 5.8 cm off its DoorCenter. Openings, posts, signs and lights now go by the
# door itself (LANDING_DOOR_BOX: the templates' boxes, asset_info); the call panel NCWE puts beside the door still goes
# by DoorCenter (checked in Studio, 2026-11-17: the Studio rebuilds TypeInfo from its own catalogue on load), so its
# window does too.
LANDING_DOOR_BOX = {
    "base\\gameplay\\devices\\doors\\elevator\\megabuilding_elevator_double_door.ent": ((-0.954, -1.508, 0.011), (0.075, 1.389, 2.5)),
    "base\\gameplay\\devices\\doors\\elevator\\common_lift_door.ent": ((-1.01, -0.046, 0.0), (0.894, 0.04, 2.51)),
}


def landing_rect(t):
    """The landing door in its lift's frame: (centre x, width, height, outer face y, inner face y)."""
    (x0, y0, z0), (x1, y1, z1) = LANDING_DOOR_BOX[t["LandingDoor"]]
    piv = t["LandingDoorPivot"]
    a = math.radians(t["LandingDoorYaw"])
    c, s = math.cos(a), math.sin(a)
    pts = [(piv["X"] + x * c - y * s, piv["Y"] + x * s + y * c) for x in (x0, x1) for y in (y0, y1)]
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    return (round((min(xs) + max(xs)) / 2.0, 4), round(max(xs) - min(xs), 4), round(z1, 3), round(min(ys), 4),
            round(max(ys), 4))


def lift_info(e):
    t, pos = e["TypeInfo"], e["Position"]
    door_c, door_w, door_h, face_y, back_y = landing_rect(t)
    return {"name": e["Name"], "x": pos["X"], "y": pos["Y"], "z": pos["Z"], "yaw": float(e["Yaw"]),
            "minx": t["Min"]["X"], "maxx": t["Max"]["X"], "miny": t["Min"]["Y"], "maxy": t["Max"]["Y"],
            "below": t["Below"], "above": t["Above"], "door_w": door_w, "door_h": door_h,
            "door_c": door_c, "door_face_y": face_y, "door_back_y": back_y,
            "panel_c": t["DoorCenter"], "panel_w": t["DoorWidth"], "type_door_h": t["DoorHeight"],
            "wall_y": t["WallY"], "panel_left": bool(e.get("PanelOnLeft", True)),
            "stops": [pos["Z"] + f["Height"] for f in e["Floors"] if f.get("Door", True)],
            "panels": [pos["Z"] + f["Height"] for f in e["Floors"]]}


def panel_x(L):
    """The local x of a lift's call panels (NCWE: DoorCenter + (DoorWidth / 2 + 0.3) towards the PanelOnLeft side --
    the TYPE's DoorCenter and DoorWidth, not the landing door's own place: see landing_rect)."""
    return L["panel_c"] + (L["panel_w"] / 2.0 + PANEL_SIDE) * (-1.0 if L["panel_left"] else 1.0)


def panel_windows(L, pa, pb):
    """shaft_face openings round a lift's call panels on the face pa->pb: (u, w, h, [z]) as the doors are given, sized so
    the cut is PANEL_WIN_W x PANEL_WIN_H centred on each panel (shaft_face adds SHAFT_GAP round a door opening)."""
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    Lf = math.hypot(dx, dy)
    q = lw(L, panel_x(L), L["wall_y"])
    u = ((q[0] - pa[0]) * dx + (q[1] - pa[1]) * dy) / Lf
    zs = [z + PANEL_Z - PANEL_WIN_H / 2.0 + 0.02 for z in L["panels"]]
    return [(u, PANEL_WIN_W - 2.0 * SHAFT_GAP, PANEL_WIN_H - 0.02 - SHAFT_GAP, zs)]


PANEL_LOG = []


def panel_niches(L, glass=False):
    """The back of every panel's window: a slab just behind the panel, facing the landing (no collision)."""
    n = lw({"x": 0.0, "y": 0.0, "yaw": L["yaw"]}, 0.0, -1.0)
    px = panel_x(L)
    a = lw(L, px - PANEL_WIN_W / 2.0, L["wall_y"] + NICHE_BACK)
    b = lw(L, px + PANEL_WIN_W / 2.0, L["wall_y"] + NICHE_BACK)
    for z in L["panels"]:
        chord_wall(a, b, z + PANEL_Z - PANEL_WIN_H / 2.0, [(A["AR_WALL"], PANEL_WIN_H)], n, app="default",
                   name=L["name"] + " call panel niche", collision=False)
        q = lw(L, px, L["wall_y"])
        PANEL_LOG.append((L["name"], round(q[0], 3), round(q[1], 3), round(z + PANEL_Z, 3)))


def lw(L, lx, ly):
    """A lift's local (lx, ly) in world x, y: its yaw turns counter-clockwise, its doors open towards local -Y."""
    c, s = math.cos(math.radians(L["yaw"])), math.sin(math.radians(L["yaw"]))
    return (L["x"] + lx * c - ly * s, L["y"] + lx * s + ly * c)


def door_point(L):
    """The middle of a lift's landing door in the outer plane of its front wall (world x, y)."""
    return lw(L, L["door_c"], L["wall_y"] - FRONT_OUT)


LIFTS = {e["Name"]: lift_info(e) for e in p.d["Changes"]["Elevators"].values()}
SHAFT_LOG = []


def _merge(iv):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def shaft_face(pa, pb, z0, z1, face, doors, asset, name, app="default", inner=False, glass=False):
    """One face of a shaft from pa to pb (world x, y), z0..z1, its visible side towards `face`, with door openings:
    doors = [(u_centre, width, height, [z of every landing])], u measured from pa. inner: a second skin facing in."""
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    L = math.hypot(dx, dy)
    at = lambda u: (pa[0] + dx * u / L, pa[1] + dy * u / L)
    cuts = {0.0, L}
    for uc, w, h, zs in doors:
        cuts |= {max(0.0, min(L, uc - w / 2.0 - SHAFT_GAP)), max(0.0, min(L, uc + w / 2.0 + SHAFT_GAP))}
    cuts = sorted(cuts)
    target = 6.0 if glass else SHAFT_ROW
    for ua, ub in zip(cuts, cuts[1:]):
        if ub - ua < 0.02:
            continue
        um = (ua + ub) / 2.0
        holes = []
        for uc, w, h, zs in doors:
            if uc - w / 2.0 - SHAFT_GAP <= um <= uc + w / 2.0 + SHAFT_GAP:
                holes += [(z - 0.02, z + h + SHAFT_GAP) for z in zs]
        solid, z = [], z0
        for a, b in _merge(holes):
            if a > z + 0.02:
                solid.append((z, min(a, z1)))
            z = max(z, b)
        if z1 > z + 0.02:
            solid.append((z, z1))
        for a, b in solid:
            if b - a < 0.02:
                continue
            chord_wall(at(ua), at(ub), a, wall_rows(asset, b - a, target), face, app=app, name=name, coll_top=b)
            if inner:   # the same slab seen from inside: its face one module thickness in, its body out to the line
                th_ = asset["max"][1]
                q0, q1 = at(ub), at(ua)
                chord_wall((q0[0] - face[0] * th_, q0[1] - face[1] * th_), (q1[0] - face[0] * th_, q1[1] - face[1] * th_), a,
                           wall_rows(asset, b - a, target), (-face[0], -face[1]), app=app, name=name + " inside",
                           collision=False)


def landing_dress(L, label, glow_col=CYAN):
    """Glowing posts either side of every landing door, the lift's name above it and a light in front."""
    nx, ny = lw({"x": 0.0, "y": 0.0, "yaw": L["yaw"]}, 0.0, -1.0)          # outward normal of the front wall
    tx, ty = -ny, nx                                                       # along the wall
    dxy = door_point(L)
    yaw_out = math.degrees(math.atan2(ny, nx)) - 90.0
    half = L["door_w"] / 2.0 + SHAFT_GAP + POST_OUT
    # r22: the posts stand clear of the call panel's window. r20 put them round the real door: on the common lifts
    # (their door 5.8 cm off the type's DoorCenter, the panel by the type's) the panel side's post came onto the window
    # and the panel's edge. A post that would touch the window goes past it, to the window's far side.
    u_panel = abs(panel_x(L) - L["door_c"])
    if half - POST_HALF_W < u_panel + PANEL_WIN_W / 2.0 + POST_PANEL_GAP and half + POST_HALF_W > u_panel - PANEL_WIN_W / 2.0 - POST_PANEL_GAP:
        half = u_panel + PANEL_WIN_W / 2.0 + POST_HALF_W + POST_PANEL_GAP
    POSTS_R22.append((L["name"], round(half, 4), round(u_panel, 4)))
    for z in L["stops"]:
        for sgn in (-1.0, 1.0):
            x = dxy[0] + tx * sgn * half + nx * 0.06
            y = dxy[1] + ty * sgn * half + ny * 0.06
            xy_put(ARA_GLOW, x, y, z, yaw=yaw_out, scale=(0.06, 0.25, (L["door_h"] + 0.5) / 8.0), anchor=(-1.5, 0.2, 0.0),
                   app="emissive", name=L["name"] + " door post")
        plate_text(label, dxy[0] + nx * 0.08, dxy[1] + ny * 0.08, z + L["door_h"] + 0.55, yaw_out, scale=1.0, app=GLOW,
                   name=L["name"] + " landing sign")
        p.light((dxy[0] + nx * 1.6, dxy[1] + ny * 1.6, z + L["door_h"] + 0.4), 500, 6, color=glow_col,
                name=L["name"] + " landing light")


def cap(x0, y0, x1, y1, z, up, name):
    """A flat slab over x0..x1 x y0..y1 at z, its finished side up (a pit floor) or down (a ceiling)."""
    nx_, ny_ = max(1, int(math.ceil((x1 - x0) / 6.0))), max(1, int(math.ceil((y1 - y0) / 6.0)))
    for i in range(nx_):
        for j in range(ny_):
            cx, cy = x0 + (x1 - x0) * (i + 0.5) / nx_, y0 + (y1 - y0) * (j + 0.5) / ny_
            xy_put(A["AR_FLOOR"], cx, cy, z, scale=((x1 - x0) / nx_ / 6.0 + 0.01, (y1 - y0) / ny_ / 6.0 + 0.01, 1),
                   app="mikoshi_white" if up else "matte", anchor=(-3, -3, 0.003), pitch=0 if up else 180,
                   name=name)


def single_shaft(L, label, glass=False, from_floor=True, back_glass=False):
    """A shaft around one lift: four faces (doors in the front), from its lowest stop (or its pit) to its top."""
    ox, oy = SHAFT_C + SHAFT_T, SHAFT_C + SHAFT_T
    xl, xr, yb, yf = L["minx"] - ox, L["maxx"] + ox, L["maxy"] + oy, L["wall_y"] - FRONT_OUT
    c = {k: lw(L, *v) for k, v in {"fl": (xl, yf), "fr": (xr, yf), "br": (xr, yb), "bl": (xl, yb)}.items()}
    z0 = min(L["stops"]) if from_floor else L["z"] - L["below"]
    z1 = max(L["stops"]) + L["above"]
    n = lw({"x": 0.0, "y": 0.0, "yaw": L["yaw"]}, 0.0, -1.0)
    s = lw({"x": 0.0, "y": 0.0, "yaw": L["yaw"]}, 1.0, 0.0)
    wall = GLASS if glass else A["AR_WALL"]
    door_u = L["door_c"] - xl
    shaft_face(c["fl"], c["fr"], z0, z1, n, [(door_u, L["door_w"], L["door_h"], L["stops"])] +
               panel_windows(L, c["fl"], c["fr"]), wall, L["name"] + " shaft front", inner=not glass, glass=glass)
    panel_niches(L)
    shaft_face(c["fr"], c["br"], z0, z1, s, [], wall, L["name"] + " shaft side", inner=not glass, glass=glass)
    shaft_face(c["bl"], c["fl"], z0, z1, (-s[0], -s[1]), [], wall, L["name"] + " shaft side", inner=not glass, glass=glass)
    shaft_face(c["br"], c["bl"], z0, z1, (-n[0], -n[1]), [], GLASS if (glass or back_glass) else wall,
               L["name"] + " shaft back", inner=not (glass or back_glass), glass=glass or back_glass)
    xs, ys = [q[0] for q in c.values()], [q[1] for q in c.values()]
    cap(min(xs), min(ys), max(xs), max(ys), z1, True, L["name"] + " shaft roof")
    cap(min(xs), min(ys), max(xs), max(ys), z1 - 0.02, False, L["name"] + " shaft ceiling")
    if not from_floor:
        cap(min(xs), min(ys), max(xs), max(ys), z0, True, L["name"] + " shaft pit")
    landing_dress(L, label)
    SHAFT_LOG.append("%s: shaft %.1f..%.1f, %d landings%s" % (L["name"], z0, z1, len(L["stops"]), " (glass)" if glass else ""))
    return z0, z1


# ------------------------------------------------------------------ the central core: Grand Lift + North Lift
GLL, NLL = LIFTS["Grand Lift"], LIFTS["North Lift"]
CORE_X0, CORE_X1 = -15007.2, -14991.3            # west covers the North Lift and the Sky Deck roof hole; east covers
CORE_X1_TOP = GLL["x"] + GLL["maxx"] + SHAFT_C + SHAFT_T + 0.2   # the walkways' east edges; above them it steps in
CORE_STEP_Z = D3_Z + 12.0                        # (inside the station's spire at the Sky Deck and the dome)
CORE_YS = door_point(GLL)[1]                     # the Grand Lift's landing-door plane (south face)
CORE_YN = door_point(NLL)[1]                     # the North Lift's (north face)
CORE_Z0 = GLL["z"] - GLL["below"]
CORE_Z1 = max(max(GLL["stops"]) + GLL["above"], max(NLL["stops"]) + NLL["above"])
gl_u = door_point(GLL)[0] - CORE_X0
nl_u = CORE_X1 - door_point(NLL)[0]
nl_u_top = CORE_X1_TOP - door_point(NLL)[0]
gl_low = [z for z in GLL["stops"] if z < CORE_STEP_Z]
gl_high = [z for z in GLL["stops"] if z >= CORE_STEP_Z]
nl_low = [z for z in NLL["stops"] if z < CORE_STEP_Z]
nl_high = [z for z in NLL["stops"] if z >= CORE_STEP_Z]
# below the step: the full width
def _split(wins, lo, hi):
    return [(u, w, h, [z for z in zs if lo <= z < hi]) for u, w, h, zs in wins]


GL_WIN = panel_windows(GLL, (CORE_X0, CORE_YS), (CORE_X1, CORE_YS))
NL_WIN = panel_windows(NLL, (CORE_X1, CORE_YN), (CORE_X0, CORE_YN))
NL_WIN_TOP = panel_windows(NLL, (CORE_X1_TOP, CORE_YN), (CORE_X0, CORE_YN))
shaft_face((CORE_X0, CORE_YS), (CORE_X1, CORE_YS), CORE_Z0, CORE_STEP_Z, (0.0, -1.0),
           [(gl_u, GLL["door_w"], GLL["door_h"], gl_low)] + _split(GL_WIN, -1e9, CORE_STEP_Z), A["AR_WALL"],
           "central lift core south")
shaft_face((CORE_X1, CORE_YN), (CORE_X0, CORE_YN), CORE_Z0, CORE_STEP_Z, (0.0, 1.0),
           [(nl_u, NLL["door_w"], NLL["door_h"], nl_low)] + _split(NL_WIN, -1e9, CORE_STEP_Z), A["AR_WALL"],
           "central lift core north")
shaft_face((CORE_X1, CORE_YS), (CORE_X1, CORE_YN), CORE_Z0, CORE_STEP_Z, (1.0, 0.0), [], A["AR_WALL"], "central lift core east")
# above the step: the east face steps in to the Grand Lift's side
shaft_face((CORE_X0, CORE_YS), (CORE_X1_TOP, CORE_YS), CORE_STEP_Z, CORE_Z1, (0.0, -1.0),
           [(gl_u, GLL["door_w"], GLL["door_h"], gl_high)] + _split(GL_WIN, CORE_STEP_Z, 1e9), A["AR_WALL"],
           "central lift core south")
shaft_face((CORE_X1_TOP, CORE_YN), (CORE_X0, CORE_YN), CORE_STEP_Z, CORE_Z1, (0.0, 1.0),
           [(nl_u_top, NLL["door_w"], NLL["door_h"], nl_high)] + _split(NL_WIN_TOP, CORE_STEP_Z, 1e9), A["AR_WALL"],
           "central lift core north")
shaft_face((CORE_X1_TOP, CORE_YS), (CORE_X1_TOP, CORE_YN), CORE_STEP_Z, CORE_Z1, (1.0, 0.0), [], A["AR_WALL"],
           "central lift core east")
cap(CORE_X1_TOP, CORE_YS, CORE_X1, CORE_YN, CORE_STEP_Z, True, "central lift core ledge")
# the west face runs the whole height
shaft_face((CORE_X0, CORE_YN), (CORE_X0, CORE_YS), CORE_Z0, CORE_Z1, (-1.0, 0.0), [], A["AR_WALL"], "central lift core west")
cap(CORE_X0, CORE_YS, CORE_X1, CORE_YN, CORE_Z0, False, "central lift core underside")
cap(CORE_X0, CORE_YS, CORE_X1, CORE_YN, CORE_Z0 + 0.02, True, "central lift core pit")
cap(CORE_X0, CORE_YS, CORE_X1_TOP, CORE_YN, CORE_Z1, True, "central lift core roof")
landing_dress(GLL, "GRAND LIFT")
landing_dress(NLL, "NORTH LIFT", glow_col=VIOLET)
panel_niches(GLL)
panel_niches(NLL)
SHAFT_LOG.append("central core x %.2f..%.2f (%.2f above z %.1f) y %.2f..%.2f z %.1f..%.1f: Grand Lift %d landings, "
                 "North Lift %d" % (CORE_X0, CORE_X1, CORE_X1_TOP, CORE_STEP_Z, CORE_YS, CORE_YN, CORE_Z0, CORE_Z1,
                                    len(GLL["stops"]), len(NLL["stops"])))

# ------------------------------------------------------------------ the two north spoke lifts: one block
N1, N2 = LIFTS["North spoke lift 1"], LIFTS["North spoke lift 2"]
NB_X0 = min(N1["x"], N2["x"]) + N1["minx"] - SHAFT_C - SHAFT_T
NB_X1 = max(N1["x"], N2["x"]) + N1["maxx"] + SHAFT_C + SHAFT_T
NB_YF = door_point(N1)[1]                        # (door_point is already the outer front plane)
NB_YB = N1["y"] + N1["maxy"] + SHAFT_C + SHAFT_T
NB_Z0, NB_Z1 = min(N1["stops"]), max(N1["stops"]) + N1["above"]
shaft_face((NB_X0, NB_YF), (NB_X1, NB_YF), NB_Z0, NB_Z1, (0.0, -1.0),
           [(door_point(N1)[0] - NB_X0, N1["door_w"], N1["door_h"], N1["stops"]),
            (door_point(N2)[0] - NB_X0, N2["door_w"], N2["door_h"], N2["stops"])] +
           panel_windows(N1, (NB_X0, NB_YF), (NB_X1, NB_YF)) + panel_windows(N2, (NB_X0, NB_YF), (NB_X1, NB_YF)),
           A["AR_WALL"], "north spoke lifts front", inner=True)
shaft_face((NB_X1, NB_YF), (NB_X1, NB_YB), NB_Z0, NB_Z1, (1.0, 0.0), [], A["AR_WALL"], "north spoke lifts side", inner=True)
shaft_face((NB_X0, NB_YB), (NB_X0, NB_YF), NB_Z0, NB_Z1, (-1.0, 0.0), [], A["AR_WALL"], "north spoke lifts side", inner=True)
shaft_face((NB_X1, NB_YB), (NB_X0, NB_YB), NB_Z0, NB_Z1, (0.0, 1.0), [], A["AR_WALL"], "north spoke lifts back", inner=True)
cap(NB_X0, NB_YF, NB_X1, NB_YB, NB_Z1, True, "north spoke lifts roof")
cap(NB_X0, NB_YF, NB_X1, NB_YB, NB_Z1 - 0.02, False, "north spoke lifts ceiling")
landing_dress(N1, "LIFT")
landing_dress(N2, "LIFT")
panel_niches(N1)
panel_niches(N2)
SHAFT_LOG.append("north spoke lifts block x %.2f..%.2f y %.2f..%.2f z %.1f..%.1f" % (NB_X0, NB_X1, NB_YF, NB_YB, NB_Z0, NB_Z1))

# ------------------------------------------------------------------ the south spoke lift and the two ring elevators
single_shaft(LIFTS["Spoke lift"], "LIFT", back_glass=True)
single_shaft(LIFTS["Ring elevator"], "RING LIFT", glass=True)
single_shaft(LIFTS["North ring elevator"], "RING LIFT", glass=True)
covered = {"Grand Lift", "North Lift", "North spoke lift 1", "North spoke lift 2", "Spoke lift", "Ring elevator",
           "North ring elevator"}
assert set(LIFTS) <= covered, "a lift without a shaft: %s" % sorted(set(LIFTS) - covered)
for line in SHAFT_LOG:
    print("r7 shafts:", line)
print("r11 call panels: %d windows with niches (%s)" % (len(PANEL_LOG), ", ".join(sorted(set(n for n, *_ in PANEL_LOG)))))
