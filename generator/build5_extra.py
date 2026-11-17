# build5 copy of build4_extra (r5 changes: cinema screen without the CINEMA neon, walkway roofs, Grand Lift
# stops for the Sky Port and the Head Admin office, Sky Deck roof and gangway gate). build4 additions (exec'd inside build4.py, after the two capsule rings): the Grand Lift on the station axis, its
# walkways (spokes to both capsule rings, glass bridges to the three wheel rims), the venues in the wheel rims
# (D1 Palace Cinema with a 150 ft screen, D2 Galleria, D3 Sky Garden), the Sky Deck on top, and neon, walkway
# light strips and ad billboards through the rings.
#
# Wheel rims measured from inside (station-only probe, rays at -45 deg):
#   D1  inner r 228-230 (bulge to 215 at z 3920), outer r 259-284, z 3890-3962 -> box r 231..262, z 3918..3950
#   D2  inner r 254.6-256.7 (bulge 240.5 at 4118), outer r 290-315, z 4100-4136 -> box r 257.5..289, z 4116..4135.5
#   D3  inner r 227-230, outer r 256-281, z 4240-4282 -> box r 231..262, z 4250..4276.5
# Spoke beams (theta -90, r 60..380): ring L z 4054.8-4065.2, x -15014.5..-14991.4; ring U z 4190.85-4201.25,
# x -15004..-14980.9. Station spindle radius 7.4-14 m: the Grand Lift cabin (6.2 x 4.6 m) runs inside it.
NEON_AI = {"path": B + "decoration\\advertising\\signage\\neon_signs\\neon_ai.mesh", "min": (-0.015, -2.491, -0.49), "max": (0.186, 2.476, 0.49)}
NEON_MOON = {"path": B + "decoration\\advertising\\signage\\neon_japanese_text\\neon_blue_moon.mesh", "min": (-1.162, -0.003, -1.008), "max": (1.163, 0.136, 1.007)}
BILL_A = {"path": B + "decoration\\advertising\\frames\\billboard_frame\\billboard_frame_a_screen_a.mesh", "min": (-2.949, -0.1, -5.21), "max": (2.949, 0.1, 5.21)}
BILL_D = {"path": B + "decoration\\advertising\\frames\\billboard_frame\\billboard_frame_d_screen_a.mesh", "min": (-2.15, -0.07, -0.925), "max": (2.15, 0.07, 0.925)}
GLASS_LONG = dict(GLASS, pref=7.0)
# Arasaka Tower lobby wall panel with glowing sides: used as slim vertical light bars (appearances emissive / red)
ARA_GLOW = {"path": B + "architecture\\city_center\\arasaka_tower\\interior\\lobby\\int_arasaka_tower_lobby_a_wall_a_h800_l300_emissive_side.mesh",
            "min": (-3.0, -0.4, 0.0), "max": (0.0, 0.2, 8.0)}
MAGENTA, CYAN, VIOLET, AMBER = (1.0, 0.22, 0.85), (0.2, 0.85, 1.0), (0.55, 0.3, 1.0), (1.0, 0.62, 0.25)
MEGA_TYPE = {"Key": "megabuilding", "Name": "Megabuilding elevator",
             "Template": "base\\gameplay\\devices\\elevators\\megabuilding_elevator\\megabuilding_lift_1.ent",
             "Family": "Megabuilding", "Description": "The large cabin of the megabuildings' lobbies.", "DefaultAppearance": "",
             "CabinYaw": 0, "Min": {"X": -3.41, "Y": -2.3}, "Max": {"X": 2.77, "Y": 2.3}, "Below": 5.1, "Above": 7.95,
             "DoorWidth": 3, "DoorHeight": 2.5, "DoorCenter": -1.32,
             "LandingDoor": "base\\gameplay\\devices\\doors\\elevator\\megabuilding_elevator_double_door.ent",
             "LandingDoorPivot": {"X": 0.075, "Y": -3.21, "Z": 0}, "LandingDoorYaw": -90, "LandingDoorAppearance": "default",
             "Hidden": False, "Enclosed": True, "CabinDoors": {"Item1": False, "Item2": True, "Item3": False},
             "HasLandingDoor": True, "FrontY": -2.3, "WallY": -3.41}

XC = (CX0 + CX1) / 2.0          # -14997.5: walkway centre line (the Grand Lift door is on it)
Y_DOOR = -5002.35               # just outside the Grand Lift cabin front (cabin y -5002.3..-4997.7)
D1_Z, D2_Z, D3_Z, DECK_Z = 3918.0, 4116.0, 4250.0, 4416.0
ADMIN_Z = 4426.0                # r5: Head Admin office over the Sky Deck roof (DECK_Z + 7)
OPENINGS += [(CX0, CX1, D1_Z - 0.05, D1_Z + 5.0, -1), (CX0, CX1, D2_Z - 0.05, D2_Z + 5.0, -1),
             (CX0, CX1, D3_Z - 0.05, D3_Z + 5.0, -1)]


def xy_put(a, x, y, z, yaw=0.0, scale=1.0, app="default", name=None, anchor=(0, 0, 0), pitch=0.0):
    return place_anchor(p, a, anchor, (x, y, z), yaw=yaw, scale=scale, app=app, name=name, pitch=pitch)


def strip_xy(x, y, z, along_y=True, length=2.0, name="walkway light strip"):
    """A glowing floor strip: the orbital ceiling light panel turned over, flush with the floor, body hidden below."""
    sx, sy = (0.15 / 6.17, length / 6.0) if along_y else (length / 6.17, 0.15 / 6.0)
    xy_put(ORB_LIGHT, x, y, z + 0.012, scale=(sx, sy, 1), anchor=(3.085, -3, -0.061), pitch=180, name=name)


def strip_arc(F, a0, a1, r, every=1.5, skip=(), name="walkway light strip"):
    th = a0 + every / 2.0
    while th < a1 - 0.01:
        if not any(lo <= th <= hi for lo, hi in skip):
            put(ORB_LIGHT, th, r, F + 0.012, scale=(2.0 / 6.17, 0.15 / 6.0, 1), anchor=(3.085, -3, -0.061), pitch=180, name=name)
        th += every


def neon_arc(F, h, a0, a1, r, every=1.5, skip=(), light_every=3, colors=(MAGENTA, CYAN), app="emissive", name="light bar"):
    """Slim glowing bars (0.6 m wide) on a wall at radius r, one per segment between the pilasters, from F+0.4
    to F+h, with a coloured light every few bars."""
    k, th = 0, a0 + every / 2.0
    while th < a1 - 0.01:
        if not any(lo <= th <= hi for lo, hi in skip):
            put(ARA_GLOW, th, r - 0.06, F + 0.4, scale=(0.2, 1.0, (h - 0.4) / 8.0), anchor=(-1.5, 0.2, 0.0), app=app, name=name)
            if k % light_every == 0:
                light(th, r - 1.8, F + h * 0.6, 800, 10, color=colors[(k // light_every) % len(colors)], name="neon light")
            k += 1
        th += every


def billboard_arc(th, r, z_bottom, scale=1.0, name="ad billboard"):
    """A portrait ad screen on a wall at radius r, facing into the room (local +Y inwards)."""
    put(BILL_A, th, r, z_bottom + 5.21 * scale, scale=scale, name=name)


def walkway(name, F, y_end, wall_h=3.5, lid_h=5.0, light_every=42.0, bill_every=40.0, neon_every=16.0, folder_color="#8FD3FF"):
    """A straight glass walkway along -y from the Grand Lift door to y_end at walking level F, x CX0..CX1."""
    p.folder("CP " + name, folder_color)
    L = abs(y_end - Y_DOOR)
    w = CX1 - CX0
    n = max(1, int(math.ceil(L / 8.0)))
    seg = L / n
    for k in range(n):
        cy = Y_DOOR - seg * (k + 0.5)
        xy_put(A["AR_FLOOR"], XC, cy, F + 0.006 * (k % 2), scale=(w / 6.0 + 0.01, seg / 6.0 + 0.01, 1), app="mikoshi_white",
               anchor=(-3, -3, 0.003), name=name + " floor")
        strip_xy(CX0 + 0.45 if k % 2 == 0 else CX1 - 0.45, cy, F, name=name + " walkway light")
    cy = Y_DOOR - L / 2.0
    p.box((XC, cy, F - 0.5), (w + 0.4, L, 1.0), name=name + " floor collision")
    p.box((XC, cy, F + lid_h + 0.5), (w + 0.6, L, 1.0), name=name + " lid collision")
    roof_rect(CX0, y_end, CX1, Y_DOOR, F + wall_h, panel=7.0, collision=False, name=name + " glass roof")   # r5
    for x, fx in ((CX0, 1.0), (CX1, -1.0)):
        chord_wall((x, Y_DOOR), (x, y_end), F, [(GLASS_LONG, wall_h)], (fx, 0.0), name=name + " glass", coll_top=F + lid_h)
    d = neon_every / 2.0
    while d < L:
        for x, yaw in ((CX0 + 0.35, -90.0), (CX1 - 0.35, 90.0)):
            xy_put(ARA_GLOW, x, Y_DOOR - d, F, yaw=yaw, scale=(0.2, 1.0, wall_h / 8.0), anchor=(-1.5, 0.2, 0.0),
                   app="emissive", name=name + " light pylon")
        d += neon_every
    d, k = light_every / 2.0, 0
    while d < L:
        p.light((XC, Y_DOOR - d, F + lid_h - 0.8), 1300, 14, color=(CYAN, MAGENTA, VIOLET)[k % 3], name=name + " light")
        p.light((XC, Y_DOOR - d - light_every / 2.0, F + 0.5), 350, 6, temp=2700, name=name + " walkway glow")
        d, k = d + light_every, k + 1
    d, k = bill_every / 2.0, 0
    while d < L - 4.0:
        x, yaw = (CX0 + 0.25, -90.0) if k % 2 == 0 else (CX1 - 0.25, 90.0)
        s = min(0.62, (wall_h + 1.0) / 10.42)
        xy_put(BILL_A, x, Y_DOOR - d, F + 0.6 + 5.21 * s, yaw=yaw, scale=s, name=name + " ad billboard")
        d, k = d + bill_every, k + 1


# ================================================================== the Grand Lift (station axis)
p.folder("CP Grand Lift", "#F2C14E")
GL_X, GL_Y = XC + 1.32, -5000.0  # door centre sits 1.32 m to -X of the cabin pivot
# r6c: the North Lift (build6.py) is the Grand Lift turned half round about the axis, its doors facing +Y, the cabins
# 0.8 m apart; half a metre further north so its landing clears the back of the Grand Lift's shaft
GLB_X, GLB_Y = 2.0 * CX - GL_X, -4999.5
XBC = GLB_X + 1.32               # -15002.5: its door centre (yaw 180 turns the door offset to +X)
YB_DOOR = GLB_Y + 2.35           # -4997.15: just outside its cabin front
lid_ = "l:" + uuid.uuid4().hex
grand = copy.deepcopy(TEMPLATE_LIFT)
grand.update({"Id": lid_, "Name": "Grand Lift", "Type": "megabuilding", "Position": {"X": GL_X, "Y": GL_Y, "Z": D1_Z},
              "Yaw": 0, "Appearance": "", "CabinAppearance": "", "Speed": 20, "StartFloor": 1, "PanelOnLeft": True,
              "Shaft": True, "TypeInfo": copy.deepcopy(MEGA_TYPE),
              "Floors": [{"Height": round(z - D1_Z, 3), "Name": n, "Door": True} for z, n in (
                  (D1_Z, "Palace Cinema"), (SPOKE_L_Z, "Casino Ring"), (D2_Z, "Galleria"), (SPOKE_U_Z, "Resort Ring"),
                  (D3_Z, "Sky Garden"), (DECK_Z, "Sky Port - Sky Deck"), (ADMIN_Z, "Head Admin Dome (staff only)"))]})
p.d["Changes"]["Elevators"][lid_] = grand
p.outliner["Entries"][lid_] = {"Folder": p.folder_id, "Color": None, "Order": 0, "Label": None, "Hidden": False,
                               "Locked": False, "IsEmpty": False}

# ------------------------------------------------------------------ walkways
walkway("Spoke walkway L (casino ring)", SPOKE_L_Z, -5412.0, wall_h=8.8, lid_h=9.6)
walkway("Spoke walkway U (resort ring)", SPOKE_U_Z, -5412.0, wall_h=8.6, lid_h=8.9)
walkway("Bridge D1 (cinema)", D1_Z, -5224.0, wall_h=4.5, lid_h=4.6)   # r7: the cinema grew inwards to r 224
walkway("Bridge D2 (galleria)", D2_Z, -5257.7, wall_h=4.5, lid_h=4.6)
walkway("Bridge D3 (sky garden)", D3_Z, -5231.2, wall_h=4.5, lid_h=4.6)

# ------------------------------------------------------------------ arrivals mezzanine + spoke lift (ring L)
p.folder("CP L1 Arrivals", "#4FB8B0")
MZ_Y0, MZ_Y1 = -5412.0, -5419.65
xy_put(A["AR_FLOOR"], XC, (MZ_Y0 + MZ_Y1) / 2, SPOKE_L_Z, scale=((CX1 - CX0) / 6.0, (MZ_Y0 - MZ_Y1) / 6.0, 1),
       app="mikoshi_white", anchor=(-3, -3, 0.003), name="mezzanine floor")
p.box((XC, (MZ_Y0 + MZ_Y1) / 2, SPOKE_L_Z - 0.5), (CX1 - CX0, MZ_Y0 - MZ_Y1, 1.0), name="mezzanine floor collision")
for x, fx in ((CX0, 1.0), (CX1, -1.0)):
    chord_wall((x, MZ_Y0), (x, MZ_Y1), SPOKE_L_Z, [(GLASS, 1.2)], (fx, 0.0), name="mezzanine railing", coll_top=SPOKE_L_Z + 3.0)
for xa, xb in ((CX0, XC - 1.95), (XC + 1.95, CX1)):
    chord_wall((xa, MZ_Y1), (xb, MZ_Y1), SPOKE_L_Z, [(GLASS, 1.2)], (0.0, 1.0), name="mezzanine railing", coll_top=SPOKE_L_Z + 3.0)
spoke_lift = "l:" + uuid.uuid4().hex
sl = copy.deepcopy(TEMPLATE_LIFT)
sl.update({"Id": spoke_lift, "Name": "Spoke lift", "Position": {"X": XC, "Y": -5421.5, "Z": FL}, "Yaw": 180,
           "Floors": [{"Height": 0.0, "Name": "Casino ring", "Door": True},
                      {"Height": round(SPOKE_L_Z - FL, 3), "Name": "Grand Lift walkway", "Door": True}],
           "Speed": 6, "StartFloor": 0})
p.d["Changes"]["Elevators"][spoke_lift] = sl
p.outliner["Entries"][spoke_lift] = {"Folder": p.folder_id, "Color": None, "Order": 0, "Label": None, "Hidden": False,
                                     "Locked": False, "IsEmpty": False}
light(-90.0, 416.0, SPOKE_L_Z + 3.0, 1200, 10, color=CYAN, name="mezzanine light")

# ================================================================== D1: Palace Cinema (150 ft screen) -- r7: larger, stadium seating
p.folder("CP D1 Palace Cinema", "#E35D6A")
# r7 (kit r10): the room grew from -100..-80 / r 231..262 to -105..-75 / r 224..270 (2.2 times the floor) and its seats
# climb away from the screen. The bridge from the Grand Lift still arrives at D1_Z: it opens onto a cross-aisle at the
# top of the house (r 224..229), 15 rows step down 0.45 m each towards the screen, and the floor in front of the screen
# lies 7 m below the entrance. The ceiling stays where it was (D1_Z + 32): seen from the entrance the room is as tall
# as before. Aisles down the middle and along both end walls are stairs (two 0.225 m steps per row).
CIN_A0, CIN_A1 = -105.0, -75.0
CIN_R_IN, CIN_R_OUT = 224.0, 270.0
CIN_LAND = 229.0                                   # the top cross-aisle, r 224..229 at D1_Z
CIN_ROWS, CIN_RD, CIN_RH = 15, 1.6, 0.45
CIN_PIT = D1_Z - (CIN_ROWS + 0.5) * CIN_RH         # D1_Z - 6.975: the floor in front of the screen (half a step below the last row)
CIN_TOP = D1_Z + 32.0
CIN_FRONT = CIN_LAND + CIN_ROWS * CIN_RD           # r 253: the lowest row's front edge
CIN_AISLES = [(-105.0, -103.8), (-90.6, -89.4), (-76.2, -75.0)]
CIN_CR = [CIN_R_IN, 235.5, 247.0, 258.5, CIN_R_OUT]
CR = [231.0, 241.5, 251.5, 262.0]                  # the Sky Garden's floor bands (the cinema shared them before r7)
shell(CIN_PIT, CIN_A0, CIN_A1, "matte", ceiling="dark", height=CIN_TOP - CIN_PIT, rows=CIN_CR, inner="solid", name="cinema",
      r_in=CIN_R_IN, r_out=CIN_R_OUT)
radial_wall(CIN_A0, CIN_PIT, CIN_TOP - CIN_PIT, +1, r0=CIN_R_IN, r1=CIN_R_OUT, name="cinema end wall")
radial_wall(CIN_A1, CIN_PIT, CIN_TOP - CIN_PIT, -1, r0=CIN_R_IN, r1=CIN_R_OUT, name="cinema end wall")


def cin_segments():
    """(a0, a1, is_aisle) across the room: aisles as they are, seat blocks cut into pieces of at most DT."""
    out, th = [], CIN_A0
    for lo, hi in CIN_AISLES:
        if lo > th + 1e-6:
            n = max(1, int(math.ceil((lo - th) / DT - 1e-9)))
            out += [(th + (lo - th) * k / n, th + (lo - th) * (k + 1) / n, False) for k in range(n)]
        out.append((lo, hi, True))
        th = hi
    return out


def cin_band(a0, a1, r0, r1, z, app, name):
    """A flat band of floor between angles a0..a1 and radii r0..r1 at z: tile, riser face down to z - drop at r1
    is added by the caller, and a collision slab."""
    m = (a0 + a1) / 2.0
    dth = a1 - a0
    w, r_c = r1 - r0, (r0 + r1) / 2.0
    ln = chord(r1, dth) + 0.05
    put(A["AR_FLOOR"], m, r_c, z + 0.004 * (int(r0 * 10) % 2), scale=(ln / 6.0, (w + 0.02) / 6.0, 1), app=app,
        name=name + " floor", anchor=(-3, -3, 0.003))
    box_polar(m, r_c, z - 0.6, z, ln, w, name + " collision")


def cin_riser(a0, a1, r, z_low, z_high, name):
    o = outw((a0 + a1) / 2.0)
    chord_wall(P(a0, r), P(a1, r), z_low, [(A["AR_WALL"], z_high - z_low)], (o[0], o[1]), app="default",
               name=name, coll_top=z_high)


row_z = [D1_Z - CIN_RH * (k + 1) for k in range(CIN_ROWS)]
for a0, a1, aisle in cin_segments():
    cin_band(a0, a1, CIN_R_IN - 0.15, CIN_LAND, D1_Z, "mikoshi_red", "cinema cross-aisle")
    cin_riser(a0, a1, CIN_LAND, D1_Z - (CIN_RH / 2.0 if aisle else CIN_RH), D1_Z, "cinema riser")
    for k in range(CIN_ROWS):
        r0, r1, z = CIN_LAND + k * CIN_RD, CIN_LAND + (k + 1) * CIN_RD, row_z[k]
        if aisle:   # stairs, every step 0.225 m: the back half of the row half a step up, the front half at the row
            rm = (r0 + r1) / 2.0
            cin_band(a0, a1, r0, rm, z + CIN_RH / 2.0, "mikoshi_white", "cinema aisle step")
            cin_band(a0, a1, rm, r1, z, "mikoshi_white", "cinema aisle step")
            cin_riser(a0, a1, rm, z, z + CIN_RH / 2.0, "cinema aisle riser")
            cin_riser(a0, a1, r1, z - CIN_RH / 2.0, z, "cinema aisle riser")
            for rr, zz in ((rm, z + CIN_RH / 2.0), (r1, z)):   # a light line on every step's nose
                put(ORB_LIGHT, (a0 + a1) / 2.0, rr - 0.12, zz + 0.012, scale=(chord(rr, a1 - a0) * 0.8 / 6.17, 0.1 / 6.0, 1),
                    anchor=(3.085, -3, -0.061), pitch=180, name="cinema step light")
        else:
            z_next = row_z[k + 1] if k + 1 < CIN_ROWS else CIN_PIT
            cin_band(a0, a1, r0, r1, z, "mikoshi_red", "cinema row")
            cin_riser(a0, a1, r1, z_next, z, "cinema riser")

# seats: neokitsch sofas along every row, each turned to face the middle of the screen
SCREEN_W, SCREEN_H = 45.72, 25.72                  # 150 ft wide, 16:9
SCREEN_R = CIN_R_OUT - 1.4
SCREEN_Z = CIN_PIT + 2.5
SC_X, SC_Y = P(-90.0, SCREEN_R)
SOFA_PITCH = 3.75
for k in range(CIN_ROWS):
    r_seat = CIN_LAND + k * CIN_RD + 0.57
    z = row_z[k]
    for lo, hi in ((CIN_AISLES[0][1], CIN_AISLES[1][0]), (CIN_AISLES[1][1], CIN_AISLES[2][0])):
        arc = math.radians(hi - lo) * r_seat - 0.6
        n = int(arc // SOFA_PITCH)
        span = math.degrees(n * SOFA_PITCH / r_seat)
        th0 = (lo + hi) / 2.0 - span / 2.0 + math.degrees(SOFA_PITCH / 2.0 / r_seat)
        for i in range(n):
            th = th0 + i * math.degrees(SOFA_PITCH / r_seat)
            x, y = P(th, r_seat)
            delta = math.degrees(math.atan2(SC_Y - y, SC_X - x)) - th
            put(A["SOFA_NK"] if (i + k) % 3 else A["SOFA_NK_B"], th, r_seat, z, yaw_local=180.0 + delta, name="cinema seat")
            p.box((x, y, z + 0.45), (3.54, 0.9, 0.9), yaw=th + 90.0 + 180.0 + delta, name="cinema seat collision")

# the screen: bottom 2.5 m above the floor in front of it, clean (no frame), warm uplights at its edges
put(SCREEN, -90.0, SCREEN_R, SCREEN_Z, scale=(SCREEN_W / 1.5, 1, SCREEN_H), anchor=(-0.75, 0.05, 0), name="CINEMA SCREEN 150ft")
for lx in (-SCREEN_W / 2 - 1.2, SCREEN_W / 2 + 1.2):
    x_, y_ = P(-90.0, SCREEN_R - 1.6)
    t_ = tang(-90.0)
    p.light((x_ + t_[0] * lx, y_ + t_[1] * lx, SCREEN_Z + 2.0), 600, 14, temp=2700, name="screen edge uplight")
light(-90.0, SCREEN_R - 6.0, SCREEN_Z + SCREEN_H / 2, 500, 34, temp=6500, name="screen spill")
# the floor in front of the screen: a glowing edge along the lowest row, violet and magenta floor glow
strip_arc(CIN_PIT, CIN_A0 + 0.5, CIN_A1 - 0.5, CIN_FRONT + 0.4, every=1.2, name="cinema front light")
for th, col in ((-100.0, VIOLET), (-80.0, VIOLET), (-94.0, MAGENTA), (-86.0, MAGENTA)):
    light(th, CIN_FRONT + 6.0, CIN_PIT + 1.0, 700, 12, color=col, name="cinema floor glow")
# the top cross-aisle: a light line along its edge and warm downlights
strip_arc(D1_Z, CIN_A0 + 0.4, CIN_A1 - 0.4, CIN_LAND - 0.35, every=1.2, name="cinema cross-aisle light")
for th in (-101.0, -95.0, -85.0, -79.0):
    light(th, CIN_R_IN + 2.5, D1_Z + 4.0, 700, 9, temp=2900, name="cinema cross-aisle light")
# house lights over the rows, dimmed for the show
for th in (-99.0, -93.0, -87.0, -81.0):
    for r_ in (234.0, 246.0):
        light(th, r_, CIN_TOP - 3.0, 1000, 20, temp=2700, name="cinema house light")
# neon on the end walls
for th in (CIN_A0 + 0.2, CIN_A1 - 0.2):
    for z in (D1_Z + 6.0, D1_Z + 14.0, D1_Z + 22.0):
        put(NEON_MOON, th, 250.0, z, yaw_local=90.0 if th < -90 else -90.0, app="dim", name="cinema neon")

# ================================================================== D2: Galleria (shops, ads, promenade)
p.folder("CP D2 Galleria", "#F28C28")
GR = [257.5, 268.0, 278.5, 289.0]
shell(D2_Z, -105, -75, lambda m, r: "mikoshi_red" if 268.0 < r < 278.5 else "mikoshi_white", ceiling="light", height=19.5,
      rows=GR, inner="glass", name="galleria", r_in=257.5, r_out=289.0)
# r20: a doorway in each end wall into the Galleria Casino, which runs round the rest of the D2 rim (build20_casino):
# 8 m wide on the casino's main aisle, 6 m high; build17 hangs a glass double door in it with glass beside and over it
CASINO_DOOR = (274.0, 282.0, 6.0)
radial_wall(-105.0, D2_Z, 19.5, +1, r0=257.5, r1=289.0, door=CASINO_DOOR, name="galleria end wall")
radial_wall(-75.0, D2_Z, 19.5, -1, r0=257.5, r1=289.0, door=CASINO_DOOR, name="galleria end wall")
sign_polar("GALLERIA", -90.0, 288.5, D2_Z + 11.5, 5, name="galleria sign")
for k, th in enumerate((-103.5, -100.5, -97.5, -94.5, -85.5, -82.5, -79.5, -76.5)):
    billboard_arc(th, 288.75, D2_Z + 3.0, scale=1.0)
    light(th, 285.0, D2_Z + 2.0, 900, 10, color=(MAGENTA, CYAN)[k % 2], name="billboard light")
for th0 in (-102.0, -96.0, -84.0, -78.0):  # kiosks
    bar_run(th0, th0 + 1.2, 284.6, D2_Z, app=("purple", "Cyan_Light", "orange", "Metal")[int(abs(th0)) % 4], name="kiosk")
    put(NEON_MOON, th0 + 0.6, 288.7, D2_Z + 2.6, app="bright", name="kiosk neon")
for th in (-101.0, -97.0, -93.0, -87.0, -83.0, -79.0):
    lounge_view(th, 263.0, D2_Z, "galleria lounge")
for th in (-103.0, -99.0, -95.0, -85.0, -81.0, -77.0):
    palm(th, 273.2, D2_Z, big=(int(th) % 2 == 0))
strip_arc(D2_Z, -105, -75, 268.0, every=1.5, skip=[(-90.8, -89.2)], name="galleria walkway light")
strip_arc(D2_Z, -105, -75, 278.5, every=1.5, name="galleria walkway light")
neon_arc(D2_Z, 18.8, -105, -75, 289.0, skip=[(-92.2, -87.8)] + [(t - 0.8, t + 0.8) for t in (-103.5, -100.5, -97.5, -94.5, -85.5, -82.5, -79.5, -76.5)], light_every=6)

# ================================================================== D3: Sky Garden (open to space)
p.folder("CP D3 Sky Garden", "#5BBF6A")
shell(D3_Z, -105, -75, lambda m, r: "mikoshi_white" if 241.5 < r < 251.5 else "default", ceiling="none", height=26.5,
      rows=CR, inner="glass", name="sky garden", r_in=231.0, r_out=262.0, lid=D3_Z + 26.5)
radial_wall(-105.0, D3_Z, 26.5, +1, r0=231.0, r1=262.0, name="sky garden end wall")
radial_wall(-75.0, D3_Z, 26.5, -1, r0=231.0, r1=262.0, name="sky garden end wall")
pilasters(D3_Z, -105, -75, 26.5, skip=[sign_skip("SKY GARDEN", -90.0, 5, r=261.5)], name="garden pilaster",
          light_every=4, temp=3200, r_out=262.0)
sign_polar("SKY GARDEN", -90.0, 261.5, D3_Z + 10.0, 5, name="sky garden sign")
th = -104.0
k = 0
while th < -75.5:
    if abs(th + 90.0) > 1.2:
        palm(th, 235.5, D3_Z, big=(k % 2 == 0))
        palm(th + 1.25, 257.0, D3_Z, big=(k % 2 == 1))
        if k % 2 == 0:
            light(th, 235.5, D3_Z + 0.6, 600, 8, color=(0.3, 1.0, 0.55), name="garden uplight")
    th, k = th + 2.5, k + 1
for th in (-101.0, -95.5, -84.5, -79.0):
    lounge(th, 246.5, D3_Z, 90, "garden lounge")
    light(th, 246.5, D3_Z + 3.0, 700, 10, temp=2700, name="garden lounge light")
bar_run(-78.5, -76.0, 258.6, D3_Z, app="Cyan_Light", name="garden bar")
strip_arc(D3_Z, -105, -75, 241.5, every=1.5, skip=[(-90.8, -89.2)], name="garden path light")
strip_arc(D3_Z, -105, -75, 251.5, every=1.5, name="garden path light")
neon_arc(D3_Z, 25.8, -105, -75, 262.0, skip=[(-92.6, -87.4)], light_every=7, colors=(CYAN, VIOLET))

# ================================================================== Sky Deck (top, around the axis, open to space)
p.folder("CP Sky Deck", "#9AD0FF")
DX0, DX1, DY0, DY1 = -15019.5, -14975.5, -5022.0, -4978.0
# shaft hole: r6c -- one opening for both shafts, the Grand Lift (x GL_X-3.6..GL_X+2.95) and the North Lift
# (x GLB_X-2.95..GLB_X+3.6), from the Grand Lift's door line to the North Lift's
HX0, HX1, HY0, HY1 = GLB_X - 2.95, GL_X + 2.95, Y_DOOR, YB_DOOR
for (x0, x1, y0, y1) in ((DX0, DX1, DY0, HY0), (DX0, DX1, HY1, DY1), (DX0, HX0, HY0, HY1), (HX1, DX1, HY0, HY1)):
    nx, ny = max(1, int(math.ceil((x1 - x0) / 11.0))), max(1, int(math.ceil((y1 - y0) / 11.0)))
    for i in range(nx):
        for j in range(ny):
            cx, cy = x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny
            xy_put(A["AR_FLOOR"], cx, cy, DECK_Z + 0.006 * ((i + j) % 2), scale=((x1 - x0) / nx / 6.0 + 0.01, (y1 - y0) / ny / 6.0 + 0.01, 1),
                   app="mikoshi_white", anchor=(-3, -3, 0.003), name="sky deck floor")
    p.box(((x0 + x1) / 2, (y0 + y1) / 2, DECK_Z - 0.5), (x1 - x0, y1 - y0, 1.0), name="sky deck floor collision")
# r7 (kit r10): the Sky Deck is closed -- floor-to-roof glass on every side (it was a 1.6 m railing with space above
# it), a solid band under the glass roof, a header over the gangway gate, and columns at the corners and every ~11 m.
DECK_WALL = [(A["AR_WALL"], 0.5), (GLASS, 6.0), (A["AR_WALL"], 0.5)]
for pa, pb, f in (((DX0, DY0), (CX0, DY0), (0, 1)), ((CX1, DY0), (DX1, DY0), (0, 1)),   # r5: gangway gate CX0..CX1
                  ((DX1, DY1), (DX0, DY1), (0, -1)), ((DX0, DY1), (DX0, DY0), (1, 0)), ((DX1, DY0), (DX1, DY1), (-1, 0))):
    chord_wall(pa, pb, DECK_Z, DECK_WALL, f, name="sky deck wall", coll_top=DECK_Z + 7.0)
n0 = len(p.added)
chord_wall((CX0, DY0), (CX1, DY0), DECK_Z + 3.6, [(A["AR_WALL"], 3.4)], (0, 1), name="sky deck gate header",
           coll_top=DECK_Z + 7.0)
DOORWAYS.append({"src": "gate", "name": "sky deck gate", "pa": (CX0, DY0), "pb": (CX1, DY0), "z0": DECK_Z, "h": 3.6,
                 "face": (0.0, 1.0), "ids": _new_ids(n0)})
for x_, y_ in ([(DX0 + (DX1 - DX0) * k / 4.0, y) for k in range(5) for y in (DY0, DY1)] +
               [(x, DY0 + (DY1 - DY0) * k / 4.0) for k in range(1, 4) for x in (DX0, DX1)]):
    if CX0 - 0.6 < x_ < CX1 + 0.6 and abs(y_ - DY0) < 0.01:
        continue   # the gangway gate stays clear
    xy_put(PILASTER, x_, y_, DECK_Z, scale=(1.0, 0.5, 7.0 / 4.001), name="sky deck column")
roof_rect(DX0, DY0, DX1, DY1, DECK_Z + 7.0, panel=6.3, holes=[(HX0 - 0.3, HY0 - 0.3, HX1 + 0.3, HY1 + 0.3)],
          name="sky deck glass roof")   # r5
for i in range(8):  # benches facing out, glowing edge strips, low lights
    t = (i + 0.5) / 8
    for (x, y, yaw) in ((DX0 + (DX1 - DX0) * t, DY0 + 2.2, 180.0), (DX0 + (DX1 - DX0) * t, DY1 - 2.2, 0.0)):
        if i not in (3, 4):
            xy_put(BENCH, x, y, DECK_Z, yaw=yaw, name="sky deck bench")
        strip_xy(x, y + (-1.0 if y < -5000 else 1.0), DECK_Z, along_y=False, name="sky deck edge light")
for i in range(6):
    t = (i + 0.5) / 6
    for x in (DX0 + 1.2, DX1 - 1.2):
        strip_xy(x, DY0 + (DY1 - DY0) * t, DECK_Z, along_y=True, name="sky deck edge light")
    p.light((DX0 + 1.5, DY0 + (DY1 - DY0) * t, DECK_Z + 0.5), 450, 7, color=CYAN, name="sky deck glow")
    p.light((DX1 - 1.5, DY0 + (DY1 - DY0) * t, DECK_Z + 0.5), 450, 7, color=MAGENTA, name="sky deck glow")
# r5: the SKY DECK letters stood where the gangway gate now opens; the SKY PORT portal (build5_new.py) replaces them

# ================================================================== neon, walkway light strips, ad billboards in the rings
p.folder("CP Neon and walkway lights", "#FF4FD8")
# ring L
strip_arc(FL, -96, -84, 419.8, skip=[(-90.6, -88.9)], name="arrivals walkway light")
for a0, a1 in ((-129.0, -96.0), (-84.0, -51.0)):
    mid = (a0 + a1) / 2.0
    lo, hi = sign_skip("CASINO", mid, 5)
    office = [(-129.0, -123.3)] if a0 < -100.0 else []   # r6c: the west casino's back office stands there
    strip_arc(FL, a0, a1, 419.8, name="casino walkway light")
    neon_arc(FL, 11.4, a0, a1, R_OUT, skip=[(lo - 0.5, hi + 0.5), (mid - 10.5, mid - 7.5), (mid + 7.5, mid + 10.5),
                                         (a0 + 1.5, a0 + 3.0), (a1 - 3.0, a1 - 1.5)] + office, light_every=5)
    for th in (a0 + 2.25, a1 - 2.25):
        if not any(lo_ <= th <= hi_ for lo_, hi_ in office):
            billboard_arc(th, R_OUT - 0.15, FL + 1.0, scale=0.92)
neon_arc(FL, 21.4, -96, -84, R_OUT, skip=[sign_skip("CRYSTAL PALACE", -90.5, 6), (-96, -94.5), (-85.5, -84)], light_every=2, colors=(CYAN, VIOLET))
for th in (-95.25, -84.75):
    billboard_arc(th, R_OUT - 0.15, FL + 1.0, scale=1.0)
strip_arc(FL, -150, -129, 419.8, skip=[(-150.0, -146.8)], name="club walkway light")
neon_arc(FL, 11.4, -150, -129, R_OUT, skip=[sign_skip("PALACE", -139.0, 5)], light_every=3, colors=(MAGENTA, VIOLET), app="red")
strip_arc(FL, -51, -30, 419.8, skip=[(-33.5, -31.5)], name="sky lounge walkway light")
neon_arc(FL, 11.4, -51, -30, R_OUT, skip=[sign_skip("SKY LOUNGE", -41.0, 4.5)], light_every=3, colors=(AMBER, VIOLET))
# ring U
strip_arc(FU, -96, -84, 419.8, skip=[(-90.6, -88.9)], name="resort walkway light")
neon_arc(FU, 19.8, -96, -84, R_OUT, skip=[sign_skip("RESORT AND SPA", -90.5, 5), (-96, -94.5), (-85.5, -84)], light_every=2, colors=(CYAN, VIOLET))
for th in (-95.25, -84.75):
    billboard_arc(th, R_OUT - 0.15, FU + 1.5, scale=1.0)
strip_arc(FU, INF[0], INF[1], 421.0, name="pool edge light")
neon_arc(FU, 19.8, -84, -30, R_OUT, skip=[sign_skip("SKY BAR", -37.0, 4)] + [(t - 0.8, t + 0.8) for t in (-80.25, -74.25, -68.25, -62.25, -56.25, -50.25, -44.25)], light_every=6, colors=(CYAN, MAGENTA))
for th in (-80.25, -74.25, -68.25, -62.25, -56.25, -50.25, -44.25):
    billboard_arc(th, R_OUT - 0.15, FU + 5.5, scale=1.0)
strip_arc(FU, -150, -117, 431.5, name="hotel corridor light")
neon_arc(FU, 6.6, -150, -117, R_OUT, light_every=7, colors=(AMBER, VIOLET))
