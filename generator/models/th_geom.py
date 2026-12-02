"""th_geom (r30): the Holo Opera House's dimensions -- shared by its models (m_theater.py) and its build
(build30_theater.py), so every collision box, seat and light lands where the models draw it.

THE THEATER FRAME: x east, y north, z up, metres. Its origin is the auditorium's centre (the middle of its round
wall) on the foyer's floor: design (X_TH, CY + V_C, Z_REF), X_TH the North Lift's door (the bridge runs straight from
the door to the foyer's middle). Every model is built in this frame and placed there with yaw 0 (pivot "original").

The building, south to north (the North Lift is south of it, the Penthouse ring all round further out):
  bridge      y -121 .. -64.4 (design 4 .. 60.6 m north of the core): 11 m wide, floor z 0, through the stem's waist,
              sealed against the hull's front (r30b)
  foyer       y -64 .. -44, x -44 .. 44, floor z 0, ceiling z 20: the bridge comes in at its middle
  auditorium  a round hall (wall R 42) in a square block (x -44 .. 44, y -44 .. 26): the stalls on a cone that falls
              4 m to the stage, four balcony tiers (corridors at z 8.75, 15.75, 22.75, 29.75) round it from one side
              of the stage to the other, a box at each tier's two ends, a painted dome over it (crown z 50)
  stair towers in the block's two back corners (x +-32 .. +-44, y -44 .. -31): a square spiral, 1.75 m a side,
              from the foyer (z 0) to every tier (the NW corner of the east one, NE of the west one)
  stage       behind the proscenium (y 26 .. 28): floor z -2.5, opening 54 m wide and 40 m high, 32 m deep to the
              cyclorama (y 60.5); the stage house x -38 .. 38, y 26 .. 64, up to z 56 (a gable to 62)
The building's underside is at z -6. r30b (the owner, on seeing the first one: the outside must blend into the
palace, closer to the core, the entrance enclosed -- "we are in space"): it is sealed in a hull of the station's kind
(HULL_* below): the foyer's wing in front (to z 23, under the core's spool), the hall's and the stage's body behind
(to z 60), the underside at z -15; the foyer's front wall is the hull's.
Deterministic.
"""
import math

# ---------------------------------------------------------------------------------------------------- the frame
Z_REF = 3950.0          # design z of the frame's 0: the foyer, the bridge and the North Lift's stop
V_C = 125.0             # the auditorium's centre, metres north of the core's (design y = CY + V_C); r30b: 125 (was 138):
                        # the hull's body 5.7 m clear of the core's spool (r 75 at 3986..3992), the wing's roof 2.4 m
                        # under its flare (r 60 at 3975.7)

# ---------------------------------------------------------------------------------------------------- auditorium
R_IN = 42.0             # the round wall's inner face
R_WB = 43.0             # its outer face
WALL_TOP = 40.0         # the wall's top: the ceiling springs from here
CEIL_TOP = 50.0         # the ceiling's crown (a shallow paraboloid)
OCULUS_R = 5.0          # the opening at the crown the chandelier hangs in
BLOCK_X = 44.0          # the square block round the hall: x -44 .. 44
BLOCK_Y0, BLOCK_Y1 = -44.0, 26.0
BLOCK_TOP = 44.0        # its roof (the dome on it)

# the balcony tiers
R_FR = 34.0             # the tiers' fronts (the parapet's face towards the hall)
PAR_T = 0.35            # the parapet's thickness
ROWS_T = 4              # rows in a tier
ROW_D = 1.15            # a row's depth
RISE_T = 0.42           # a row's rise
TIER_L = (8.75, 15.75, 22.75, 29.75)   # the corridors' floors (the stair towers' NW landings)
R_COR = R_FR + PAR_T + ROWS_T * ROW_D  # 38.95: the corridor from here to the wall
PAR_H = 1.05            # the parapet over the front row's floor
FASCIA = 1.32           # the band under the front edge
SOFFIT_WALL = 0.6       # the underside meets the wall this far under the corridor's floor
TIER_A0, TIER_A1 = 144.0, 396.0        # their sweep, degrees anticlockwise from +x: from beside the stage on the west
TIER_AISLES = (165.0, 207.0, 249.0, 291.0, 333.0, 375.0)   # round the back to beside it on the east; radial stairs at
TIER_AISLE_W = 1.4                     # these angles, this wide
TOWER_DOOR_A = (315.87, 224.13)        # the doors from the corridors to the stair towers (east, west)
TOWER_DOOR_W = 2.4
TOWER_DOOR_H = 3.0

# the proscenium and the stage
Y_P = 26.0              # the proscenium wall's face towards the hall
PROS_T = 2.0            # its thickness (y 26 .. 28)
OPEN_HW = 27.0          # the opening: x -27 .. 27
Z_STAGE = -2.5          # the stage's floor (design 3947.5)
OPEN_TOP = Z_STAGE + 40.0
SH_HW = 38.0            # the stage house, outside: x -38 .. 38
SH_IN = 36.5            # its walls' inner faces
SH_Y1 = 64.0            # its back wall's outer face
SH_YB = 62.5            # ... inner face
CYC_Y = 60.5            # the cyclorama (the backdrop)
SH_TOP = 56.0           # its walls' top
SH_RIDGE = 62.0         # the gable's ridge
GRID_Z = 52.0           # the fly grid under its roof
HOLO = (0.0, 44.0, Z_STAGE)            # the hologram's place: the acting area's middle (x, y, floor)
AP_CY, AP_R = 98.0, 78.0               # the apron's edge: an arc through (+-30, 26) and (0, 20)

# the stalls: a shallow cone round RC (every row level), falling Z_SF over RHO_F .. RHO_B to the stage
RC = (0.0, 36.0)
RHO_F = 22.0            # the front row's front
RHO_B = 76.0            # the stalls' back (z 0)
Z_SF = -4.0             # the floor in front of the stage
SLOPE = -Z_SF / (RHO_B - RHO_F)
STALL_ROW_D = 1.15
STALL_ROWS = 46
STALL_CROSS = (22, 23)                 # rows left out: the cross aisle half way
STALL_AISLES = (-130.0, -106.0, -90.0, -74.0, -50.0)    # radial aisles (degrees from RC, -90 straight back)
STALL_AISLE_W = 1.6
# r36 (the owner: "opera house room - collision on chairs and isle down the middle"): an aisle straight down the middle
# from the foyer's doors to the stage, wider than the others
STALL_AISLE_WS = {-90.0: 2.4}


def stall_aisle_w(a):
    """A stalls aisle's width (its angle from RC in degrees)."""
    return STALL_AISLE_WS.get(a, STALL_AISLE_W)
WALL_AISLE = 1.8        # the aisle along the round wall
FRONT_AISLE = 3.0       # kept clear before the stage's edge
STAGE_STEPS_X = (21.0, 24.0)           # steps up to the stage either side, x 21 .. 24 (mirrored)

# seats
SEAT_W = 0.56           # a seat's width (centre to centre)
SEAT_DEPTH = 0.70       # front edge to the back's back (its gold roll)
SEAT_TURN_MAX = 28.0    # tier seats turn towards the stage at most this much

# the foyer
Y_F0, Y_F1 = -64.0, -44.0
FOYER_X = 44.0
FOYER_TOP = 20.0
FOYER_ROOF = 22.0
UNDER_Z = -6.0          # the building's underside (design 3944)
DOOR_MAIN_HW = 4.0      # the bridge's door and the doors into the stalls: x -4 .. 4
DOOR_MAIN_H = 5.0

# r36: the foyer's dressing -- the stanchions either side of the runner (x), their runs (y: open at the columns' line and
# at both ends); the statues' plinths (x, y, width, height): two lions at the stalls' doors, four figures on the south
# wall between the windows
FOYER_STANCHION_X = 1.75
FOYER_STANCHION_RUNS = ((-62.6, -55.6), (-52.4, -45.8))
FOYER_PLINTHS = ((-7.4, -46.4, 3.2, 0.8), (7.4, -46.4, 3.2, 0.8),
                 (-31.0, -62.4, 1.6, 1.2), (-21.0, -62.4, 1.6, 1.2), (21.0, -62.4, 1.6, 1.2), (31.0, -62.4, 1.6, 1.2))

# the stair towers (the east one; the west one is its mirror image in x = 0)
TW_X0, TW_X1, TW_Y0, TW_Y1 = 32.0, 44.0, -44.0, -31.0
TW_T = 0.3              # their walls
TW_LAND = 2.6           # the corner landings, square
TW_RISE = 1.75          # a side's rise (a turn of four sides: 7 m, a tier's height)
TW_STEPS = 10           # steps in a side's flight
TW_TREAD = 0.30
TW_TOP = 34.0           # the towers' ceiling
# r36 (the owner: "elevators to upper floors instead of stairs"): each stair tower is a lift's lobby now -- NCWE's common
# elevator against the tower's outer wall (east in the east tower), its doors towards the passages' side (west) at the
# foyer's level and at every tier; a carpeted floor at every tier (its corridor through the chamfer's passage); no stairs
TW_SHAFT = (2.24, 2.27, 2.27)                  # the shaft from the lift's middle: its front (the doors' wall), back, half width
TW_LIFT_X = TW_X1 - TW_T - TW_SHAFT[1] - 0.02  # the lift's middle: the shaft's back on the tower's inner face
TW_LIFT_Y = (TW_Y0 + TW_Y1) / 2.0
TW_LOBBY_T = 0.35                              # a lobby floor's thickness


def tower_lobby_rects():
    """The east tower's lobby floor at a tier as rectangles (x0, x1, y0, y1): the tower's inside less the lift's shaft."""
    xi0, xi1 = TW_X0 + TW_T, TW_X1 - TW_T
    yi0, yi1 = TW_Y0 + TW_T, TW_Y1 - TW_T
    sx0, sy0, sy1 = TW_LIFT_X - TW_SHAFT[0], TW_LIFT_Y - TW_SHAFT[2], TW_LIFT_Y + TW_SHAFT[2]
    return [(xi0, sx0, yi0, yi1), (sx0, xi1, yi0, sy0), (sx0, xi1, sy1, yi1)]

# the bridge (main project: built by build30_theater.py with the walkways' pieces)
BRIDGE_W = 11.0
BRIDGE_Y0 = -(V_C - 4.01)   # the North Lift's shaft front (design 4.01 north of the core)

# r30b: the hull (m_theater.exterior_mesh): sealed round everything, the station's own look
HULL_Y0 = -64.4         # its front face: the foyer's front wall's outer face (the door's and windows' reveals end there)
HULL_HW = 47.5          # its half width (the foyer, the block and the towers reach 44)
HULL_YM = -44.3         # the wing's back = the body's front above the wing (0.3 m in front of the towers' walls)
HULL_Y1 = 68.0          # the body's back (the stage house's back wall at 64)
HULL_CF = 4.0           # the wing's front corners cut off (45 degrees)
HULL_CB = 12.0          # the body's back corners cut off
WING_TOP = 23.0         # the wing's roof (the foyer's roof slab at 22)
BODY_TOP = 60.0         # the body's roof (the hall's ceiling 53, the stage house 56 inside)
HULL_BOT = -15.0        # its underside (the stalls' underside at -6): a chamfer from z -7 in by 8 m

# r30b: the bracing (the owner: "it needs some support bracing going to the rings so it looks like a solid
# structure"). Six truss arms from the hull out to the ring round it -- the station's own ring wall facing the core at
# r 229..230 (its inner face from below z -50 up to z 12 in this frame, its top at z 12 from r 229 out; rays in NCWE
# Studio 2026-11-28 with the house at V_C 125): two straight back from the back face, two from the cut corners, two
# from the sides. Each: its anchor on the hull (x, y), its direction, and how far the ring's face is along it at
# z -12, -4 and +4 (the face leans a little).
BRACE_SURVEY_VC = 125.0
AXIS_X = 3.8355         # the station's axis in this frame: x (the North Lift's door, the frame's x, is 3.84 m west of it);
                        # its y is -V_C
BRACES = [
    ((22.0, 68.0), (0.0, 1.0), (35.490, 35.386, 35.281)),
    ((41.5, 62.0), (0.7071068, 0.7071068), (44.655, 44.538, 44.421)),
    ((47.5, 18.0), (0.9438584, 0.3303504), (106.273, 106.148, 106.023)),
    ((-22.0, 68.0), (0.0, 1.0), (35.927, 35.822, 35.718)),
    ((-41.5, 62.0), (-0.7071068, 0.7071068), (42.699, 42.585, 42.470)),
    ((-47.5, 18.0), (-0.9438584, 0.3303504), (102.236, 102.112, 101.987)),
]
BRACE_Z = (-5.0, 9.0)   # each truss's bottom and top chords (the hull's plating runs from z -5; the ring's face to 12)
BRACE_W = 3.2           # its width (between its two side planes)


def brace_reach(k, z):
    """How far the ring's face is from brace k's anchor at height z (linear through the survey's three heights)."""
    a, b, c = BRACES[k][2]
    slope = (c - a) / 16.0
    return b + slope * (z + 4.0)


def stall_z(x, y):
    """The stalls' floor at (x, y): level in front (Z_SF), a cone round RC, level again at the back (z 0)."""
    rho = math.hypot(x - RC[0], y - RC[1])
    if rho <= RHO_F:
        return Z_SF
    if rho >= RHO_B:
        return 0.0
    return Z_SF + SLOPE * (rho - RHO_F)


def ceil_z(d):
    """The ceiling's height d metres from the hall's centre (clamped to the wall)."""
    d = min(abs(d), R_IN)
    return WALL_TOP + (CEIL_TOP - WALL_TOP) * (1.0 - (d / R_IN) ** 2)


def apron_y(x):
    """The stage's front edge at x (the apron's arc), up to the proscenium's face."""
    if abs(x) >= 30.0:
        return Y_P
    return min(Y_P, AP_CY - math.sqrt(AP_R * AP_R - x * x))


def tier_row_z(L, k):
    """The floor of a tier's row k (0 the front) under its corridor at L."""
    return L - RISE_T * (ROWS_T - k)


def tier_row_r(k):
    """(inner, outer) radius of a tier's row k."""
    r0 = R_FR + PAR_T + k * ROW_D
    return r0, r0 + ROW_D


def in_tier_aisle(theta_deg, r, half_extra=0.0):
    """Is a point at angle theta (deg) and radius r inside one of the tiers' radial aisles (widened by half_extra)?"""
    for a in TIER_AISLES:
        d = (theta_deg - a + 180.0) % 360.0 - 180.0
        if abs(math.radians(d)) * r < TIER_AISLE_W / 2.0 + half_extra:
            return True
    return False


def _ray_dist(px, py, ang_deg):
    """Distance of (px, py) from the ray out of RC at ang_deg (inf behind RC)."""
    ux, uy = math.cos(math.radians(ang_deg)), math.sin(math.radians(ang_deg))
    dx, dy = px - RC[0], py - RC[1]
    if dx * ux + dy * uy < 0:
        return float("inf")
    return abs(dx * uy - dy * ux)


def stall_seat_ok(x, y):
    """May a stalls seat (its middle at (x, y)) stand here: inside the wall's aisle, out of the radial aisles, back
    from the stage's edge and its steps, behind the front aisle?"""
    if math.hypot(x, y) > R_IN - WALL_AISLE - 0.35:
        return False
    if y > apron_y(x) - FRONT_AISLE:
        return False
    for a in STALL_AISLES:
        if _ray_dist(x, y, a) < stall_aisle_w(a) / 2.0 + SEAT_W / 2.0:
            return False
    return True


def stall_rows():
    """Every stalls row: (index, rho_front, floor z) -- the cross aisle's rows left out."""
    out = []
    for i in range(STALL_ROWS):
        if i in STALL_CROSS:
            continue
        r0 = RHO_F + i * STALL_ROW_D
        out.append((i, r0, Z_SF + SLOPE * (r0 + STALL_ROW_D / 2.0 - RHO_F)))
    return out


def _arc_runs(ok, count):
    """Contiguous runs of True in a list of booleans: [(start, end_exclusive)]."""
    runs, s = [], None
    for i in range(count):
        if ok[i] and s is None:
            s = i
        if not ok[i] and s is not None:
            runs.append((s, i))
            s = None
    if s is not None:
        runs.append((s, count))
    return runs


def stall_seats():
    """Every stalls seat: dict(x, y, z, yaw, row, block) -- its middle on the floor at its front edge, facing RC (yaw:
    the seat's +y towards the stage, degrees anticlockwise from +y). Seats are spaced SEAT_W along each row's arc,
    in runs between the aisles, centred in each run."""
    seats = []
    for (i, r0, z) in stall_rows():
        # the seat's front edge on the arc r0 + 0.48 (its back near the row's back)
        rs = r0 + STALL_ROW_D - SEAT_DEPTH + 0.02
        n = 1440
        angs = [-180.0 + 180.0 * k / n for k in range(n + 1)]       # the half behind RC (towards the foyer)
        ok = []
        for a in angs:
            x = RC[0] + (rs + SEAT_DEPTH / 2.0) * math.cos(math.radians(a))
            y = RC[1] + (rs + SEAT_DEPTH / 2.0) * math.sin(math.radians(a))
            ok.append(stall_seat_ok(x, y))
        for (s, e) in _arc_runs(ok, len(angs)):
            a0, a1 = angs[s], angs[e - 1]
            L = math.radians(a1 - a0) * rs
            m = int(math.floor(L / SEAT_W + 1e-9))
            if m < 2:
                continue
            am = (a0 + a1) / 2.0
            for j in range(m):
                a = am + math.degrees((j - (m - 1) / 2.0) * SEAT_W / rs)
                x = RC[0] + rs * math.cos(math.radians(a))
                y = RC[1] + rs * math.sin(math.radians(a))
                # facing RC: the seat's +y points from its place to RC
                yaw = math.degrees(math.atan2(-(RC[0] - x), RC[1] - y))
                seats.append({"x": x, "y": y, "z": z, "yaw": yaw, "row": i, "block": "stalls", "last": j == m - 1})
    return seats


def _turn_to_stage(x, y, radial_yaw):
    """The tier seat's yaw turned from facing the hall's centre towards the stage's middle, at most SEAT_TURN_MAX."""
    to_stage = math.degrees(math.atan2(-(HOLO[0] - x), HOLO[1] - y))
    d = (to_stage - radial_yaw + 180.0) % 360.0 - 180.0
    d = max(-SEAT_TURN_MAX, min(SEAT_TURN_MAX, d * 0.75))
    return radial_yaw + d


def tier_seats():
    """Every tier seat: dict(x, y, z, yaw, tier, row) -- out of the aisles, half a metre clear of the tiers' ends."""
    seats = []
    for t, L in enumerate(TIER_L):
        for k in range(ROWS_T):
            r_in, r_out = tier_row_r(k)
            rs = r_out - SEAT_DEPTH - 0.04           # the front edge's radius
            z = tier_row_z(L, k)
            n = 4032
            angs = [TIER_A0 + (TIER_A1 - TIER_A0) * j / n for j in range(n + 1)]
            ok = []
            for a in angs:
                ends = min(math.radians(a - TIER_A0), math.radians(TIER_A1 - a)) * rs
                ok.append(ends > 0.5 + SEAT_W / 2.0 and not in_tier_aisle(a, rs + SEAT_DEPTH / 2.0, SEAT_W / 2.0))
            for (s, e) in _arc_runs(ok, len(angs)):
                a0, a1 = angs[s], angs[e - 1]
                Lr = math.radians(a1 - a0) * rs
                m = int(math.floor(Lr / SEAT_W + 1e-9))
                if m < 1:
                    continue
                am = (a0 + a1) / 2.0
                for j in range(m):
                    a = am + math.degrees((j - (m - 1) / 2.0) * SEAT_W / rs)
                    x, y = rs * math.cos(math.radians(a)), rs * math.sin(math.radians(a))
                    radial = math.degrees(math.atan2(x, -y))      # facing the centre: +y towards (0, 0)
                    seats.append({"x": x, "y": y, "z": z, "yaw": _turn_to_stage(x, y, radial), "tier": t + 1, "row": k,
                                  "block": "tier%d" % (t + 1), "last": j == m - 1})
    return seats


def box_poly(sx):
    """A tier's box beside the stage (sx = 1 east, -1 west), as a polygon (x, y) anticlockwise: from the tier's end at
    its front, along the end to the wall, the wall round to the proscenium, back along the proscenium to the box's
    parapet line, and along that line to the start."""
    a = math.radians(36.0 if sx > 0 else 144.0)
    xf, yf = R_FR * math.cos(a), R_FR * math.sin(a)
    xw, yw = R_IN * math.cos(a), R_IN * math.sin(a)
    xp = math.sqrt(R_IN * R_IN - Y_P * Y_P) * sx
    pts = [(xf, yf), (xw, yw)]
    a_p = math.degrees(math.atan2(Y_P, xp))
    a_w = math.degrees(a)
    for j in range(1, 6):
        aa = math.radians(a_w + (a_p - a_w) * j / 6.0)
        pts.append((R_IN * math.cos(aa), R_IN * math.sin(aa)))
    pts += [(xp, Y_P), (xf, Y_P)]
    if sx < 0:
        pts = pts[::-1]
    return pts


def tower_frame(sx):
    """The stair tower's mirror: east (sx 1) as the dimensions above, west (sx -1) its image in x = 0."""
    return lambda x, y, z: (sx * x, y, z)


def tower_flights():
    """The east tower's spiral, clockwise up from the SW landing (z 0): [(side, z0, z1)] for 16 sides (to z 28 at SW;
    the corridors' floors are the NW landings at 1.75 + 7k). Sides: W (going north), N (east), E (south), S (west)."""
    out = []
    z = 0.0
    order = ("W", "N", "E", "S")
    for k in range(17):
        side = order[k % 4]
        out.append((side, z, z + TW_RISE))
        z += TW_RISE
        if abs(z - TIER_L[-1]) < 1e-6:
            break
    return out


def tower_landings():
    """The east tower's corner landings: (corner, z) for every landing the spiral passes."""
    corners = {"W": ("SW", "NW"), "N": ("NW", "NE"), "E": ("NE", "SE"), "S": ("SE", "SW")}
    out = [("SW", 0.0)]
    for side, z0, z1 in tower_flights():
        out.append((corners[side][1], z1))
    return out


def tower_corner_box(corner):
    """The east tower's corner landing square (x0, x1, y0, y1)."""
    xi0, xi1 = TW_X0 + TW_T, TW_X1 - TW_T
    yi0, yi1 = TW_Y0 + TW_T, TW_Y1 - TW_T
    xs = (xi0, xi0 + TW_LAND) if corner[1] == "W" else (xi1 - TW_LAND, xi1)
    ys = (yi0, yi0 + TW_LAND) if corner[0] == "S" else (yi1 - TW_LAND, yi1)
    return xs[0], xs[1], ys[0], ys[1]


def tower_flight_box(side, z0):
    """The east tower's flight on a side: its box (x0, x1, y0, y1), the direction it climbs (dx, dy) and where its
    first step starts (the flight is TW_STEPS treads long, centred on the side between the landings)."""
    xi0, xi1 = TW_X0 + TW_T, TW_X1 - TW_T
    yi0, yi1 = TW_Y0 + TW_T, TW_Y1 - TW_T
    run = TW_STEPS * TW_TREAD
    if side in ("W", "E"):
        x0, x1 = (xi0, xi0 + TW_LAND) if side == "W" else (xi1 - TW_LAND, xi1)
        ym = (yi0 + yi1) / 2.0
        y0, y1 = ym - run / 2.0, ym + run / 2.0
        d = (0.0, 1.0) if side == "W" else (0.0, -1.0)
    else:
        y0, y1 = (yi1 - TW_LAND, yi1) if side == "N" else (yi0, yi0 + TW_LAND)
        xm = (xi0 + xi1) / 2.0
        x0, x1 = xm - run / 2.0, xm + run / 2.0
        d = (1.0, 0.0) if side == "N" else (-1.0, 0.0)
    return (x0, x1, y0, y1), d


def tower_side_landing(side):
    """The level landings either side of a flight on a side (between the corner squares and the flight): two boxes,
    at the flight's bottom and top end (in climbing order)."""
    (x0, x1, y0, y1), d = tower_flight_box(side, 0.0)
    xi0, xi1 = TW_X0 + TW_T, TW_X1 - TW_T
    yi0, yi1 = TW_Y0 + TW_T, TW_Y1 - TW_T
    if side == "W":
        return (x0, x1, yi0 + TW_LAND, y0), (x0, x1, y1, yi1 - TW_LAND)
    if side == "E":
        return (x0, x1, y1, yi1 - TW_LAND), (x0, x1, yi0 + TW_LAND, y0)
    if side == "N":
        return (xi0 + TW_LAND, x0, y0, y1), (x1, xi1 - TW_LAND, y0, y1)
    return (x1, xi1 - TW_LAND, y0, y1), (xi0 + TW_LAND, x0, y0, y1)


def passage_axis():
    """The east tower's passage at every tier: from its NW landing's middle to the hall along TOWER_DOOR_A[0]."""
    a = math.radians(TOWER_DOOR_A[0])
    return (math.cos(a), math.sin(a))


def counts():
    s, t, b = stall_seats(), tier_seats(), box_seats()
    return {"stalls": len(s), "tiers": len(t), "boxes": len(b), "total": len(s) + len(t) + len(b)}


if __name__ == "__main__":
    print(counts())
    print(tower_flights()[:5], len(tower_flights()))
    print(tower_landings()[-3:])


def box_seats():
    """The boxes' seats (eleven in each of the eight boxes, two rows): facing the stage across the box's parapet (yaw
    65 degrees from +y on the east side: towards -x, turned 25 degrees to the stage), out of the wedge's tier side."""
    seats = []
    rows = ((28.45, (21.95, 22.6, 23.25, 23.9, 24.55, 25.2)), (29.75, (22.85, 23.5, 24.15, 24.8, 25.45)))
    for t, L in enumerate(TIER_L):
        for sx in (1.0, -1.0):
            for row, (xf, ys) in enumerate(rows):
                for j, y in enumerate(ys):
                    seats.append({"x": sx * xf, "y": y, "z": L, "yaw": 65.0 * sx, "tier": t + 1, "row": row,
                                  "block": "box%d%s" % (t + 1, "e" if sx > 0 else "w"), "last": j == len(ys) - 1})
    return seats


def all_seats():
    """Every seat (stalls, tiers, boxes) -- the layout's list (build30_theater.py) and the seat meshes."""
    return stall_seats() + tier_seats() + box_seats()
