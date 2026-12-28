# r6c (build6.py, exec'd inside build5.py after build5_night.py, before the space backdrop and the shift): the north
# half of the palace and the casino's bars.
#   C6 North Lift    the Grand Lift turned half round about the axis (doors to +Y): casino ring north, Grand Hotel, Sky
#                    Port, Head Admin Dome -- a second cabin for the crowds
#   C7, C8           its glass walkways to both rings (C8 jogs east into the resort ring's spoke beam)
#   L7 North Hall    ring L 84..96: a mezzanine with two spoke lifts, the north ring elevator up to the hotel lobby
#   L8 Food Hall     ring L 96..129: six venues along the outer wall, seating, lounges by the glass
#   L9 Arms Market   ring L 51..84: Phantom Liberty (Dogtown) style gun stalls and racks, a shooting range at the far end
#   U6 Grand Hotel   ring U 84..96: the lobby and reception
#   HE, HW           ring U -10.5..84 and 96..201: 500 numbered rooms, odd numbers on the glass side, even across the
#                    corridor; each player gets a private copy of the room they are in (the server's hotel module)
#   L2/L3, LB        six bars in each casino (three island bars where slot islands stood, three by the glass) and the
#                    west casino's back office: manager, security, cash cage, staff room (staff only)
SIX = {"meshes": len(p.added), "lights": p.count["lights"], "collisions": len(p.collisions)}
SL_Z = SPOKE_L_Z
HZ_N = 4.2                                  # hotel wing height (rooms and corridor)
GOLD, ROSE = (1.0, 0.72, 0.35), (1.0, 0.35, 0.55)
R = B + "decoration\\furniture\\restaurant\\"
BAR_STOOL = {"path": R + "bar_stool\\bar_stool_a.mesh"}
CAB_BOTTOM = {"path": R + "club_bar_cabinet\\club_bar_cabinet_a_bottom_a.mesh"}
CAB_TOP = {"path": R + "club_bar_cabinet\\club_bar_cabinet_a_top_a.mesh"}
BAR_LAMP = {"path": R + "bar_counter_02\\bar_counter_02_ceiling_lamp_l300_a.mesh"}
BAR02 = {"path": R + "bar_counter_02\\bar_counter_02_l200_a.mesh", "len": 2.0, "front": 0.591}
BAR01 = {"path": A["BAR"]["path"], "len": 2.003, "front": 0.523}
TABLE_TALL = {"path": R + "bar_table\\bar_table_c.mesh"}
TABLE_LOW = {"path": R + "bar_table\\bar_table_a.mesh"}
LOUNGE_CHAIR = {"path": R + "bar_lounge_chair\\bar_lounge_chair_a.mesh"}
KIOSK_B = {"path": B + "decoration\\small_shops\\kiosks\\kiosk_medium\\kiosk_medium_b.mesh"}
KIOSK_D = {"path": B + "decoration\\small_shops\\kiosks\\kiosk_medium\\kiosk_medium_d.mesh"}
STAND = B + "decoration\\small_shops\\stands\\"
MS_ROOF = {"path": STAND + "market_stand_01\\market_stand_01_a_roof_a_long.mesh"}
MS_PILLAR = {"path": STAND + "market_stand_01\\market_stand_01_a_pillar_a.mesh"}
MS_COUNTER = {"path": STAND + "market_stand_01\\market_stand_01_a_counter.mesh"}
POOR_STAND = {"path": STAND + "poor_market_stand_small\\poor_market_stand_small_d.mesh"}
WEAPONS = [{"path": E + "decoration\\weapons\\vendor\\weapons_vendor_array_%s.mesh" % c} for c in "abcde"]
RACK = {"path": B + "decoration\\misc\\weapons\\weapon_rack_neomilitary\\weapon_rack_neomilitary.mesh"}
AMMO_BOX = {"path": B + "decoration\\containers\\packaging\\box_ammo\\box_ammo_a.mesh"}
AMMO_CASE = {"path": B + "gameplay\\lootable_containers\\lootable_ammo_case\\lootable_ammo_case_small_neomilitary_a.mesh"}
BM_NEON = {"path": E + "decoration\\advertising\\signage\\combat_zone\\black_market_entrance_neon_a.mesh"}
GUN_SIGN = {"path": E + "decoration\\advertising\\signage\\generic\\discount_gun_signage.mesh"}
GUNS_AMMO = {"path": B + "decoration\\advertising\\signage\\service_points\\signage_sp_gun_guns_ammo.mesh"}
GUN_BOARD = {"path": B + "decoration\\advertising\\digital\\vector_boards_ratio_b\\vector_board_b_21x9_hor_guns_ammo.mesh"}
MANNEQUIN = {"path": B + "decoration\\small_shops\\stands\\mannequin\\mannequin_a_full_a.mesh"}
# the station's walk levels and design-frame rows of the new rooms
HROWS_N = [412.0, 421.0, 425.0, 437.0]      # hotel: glass-side rooms | corridor | outer rooms
DOOR_W, DOOR_H = 1.3, 2.6


# ------------------------------------------------------------------ helpers
def lift_mega(name, x, y, yaw, z0, floors, speed=20, start=0):
    """A megabuilding cabin (6.2 x 4.6 m) at pivot (x, y), doors to -Y at yaw 0; floors = [(z, name), ...]."""
    lid = "l:" + uuid.uuid4().hex
    e = copy.deepcopy(TEMPLATE_LIFT)
    e.update({"Id": lid, "Name": name, "Type": "megabuilding", "Position": {"X": round(x, 4), "Y": round(y, 4), "Z": round(z0, 4)},
              "Yaw": yaw, "Appearance": "", "CabinAppearance": "", "Speed": speed, "StartFloor": start, "PanelOnLeft": True,
              "Shaft": True, "TypeInfo": copy.deepcopy(MEGA_TYPE),
              "Floors": [{"Height": round(z - z0, 3), "Name": n, "Door": True} for z, n in floors]})
    p.d["Changes"]["Elevators"][lid] = e
    p.outliner["Entries"][lid] = {"Folder": p.folder_id, "Color": None, "Order": 0, "Label": None, "Hidden": False,
                                  "Locked": False, "IsEmpty": False}
    return e


def radial_face(th, r0, r1, z0, h, toward, collision=True, name="wall", a=None, app="default"):
    """One face of a wall across the ring at angle th (toward +1: faces CCW, -1: CW)."""
    t = tang(th)
    chord_wall(P(th, r0), P(th, r1), z0, wall_rows(a or A["AR_WALL"], h, 5.0), (t[0] * toward, t[1] * toward), app=app,
               name=name, collision=collision)


def arc_wall_door(s0, s1, r, z0, h, faces, door=None, name="wall"):
    """A wall along the chord at radius r from s0 to s1 (degrees), both faces (faces: ((sign, collision), ...), sign
    +1 = facing outwards). door = (th_a, th_b, height): an opening with a lintel above it."""
    o = outw((s0 + s1) / 2.0)
    n0 = len(p.added)
    for sgn, coll in faces:
        f = (o[0] * sgn, o[1] * sgn)
        if door is None:
            chord_wall(P(s0, r), P(s1, r), z0, wall_rows(A["AR_WALL"], h, 5.0), f, name=name, collision=coll)
            continue
        da, db, dh = door
        chord_wall(P(s0, r), P(da, r), z0, wall_rows(A["AR_WALL"], h, 5.0), f, name=name, collision=coll)
        chord_wall(P(db, r), P(s1, r), z0, wall_rows(A["AR_WALL"], h, 5.0), f, name=name, collision=coll)
        chord_wall(P(da, r), P(db, r), z0 + dh, [(A["AR_WALL2"], h - dh)], f, name=name + " lintel", collision=coll)
    if door is not None:
        DOORWAYS.append({"src": "arc", "name": name, "pa": P(door[0], r), "pb": P(door[1], r), "z0": z0, "h": door[2],
                         "face": (o[0] * faces[0][0], o[1] * faces[0][0]), "ids": _new_ids(n0)})


def bar_line(pa, pb, z, face, a=BAR01, app="default", name="bar"):
    """Counter modules from pa to pb (2 m modules, long axis local +Y), the customer side (local +X) towards `face`."""
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    L = math.hypot(dx, dy)
    d = (dx / L, dy / L)
    yaw = math.degrees(math.atan2(-d[0], d[1]))
    if math.cos(math.radians(yaw)) * face[0] + math.sin(math.radians(yaw)) * face[1] < 0:   # +X points away: run back
        pa, pb, d = pb, pa, (-d[0], -d[1])
        yaw = math.degrees(math.atan2(-d[0], d[1]))
    n = max(1, int(round(L / a["len"])))
    for k in range(n):
        s = (pa[0] + d[0] * L * k / n, pa[1] + d[1] * L * k / n)
        p.mesh(a["path"], (s[0], s[1], z), yaw=yaw, scale=(1, L / n / a["len"], 1), app=app, name=name)


def local(th, r, lx, ly):
    """The point lx along the CCW tangent and ly inwards from P(th, r)."""
    x, y = P(th, r)
    t, o = tang(th), outw(th)
    return (x + t[0] * lx - o[0] * ly, y + t[1] * lx - o[1] * ly)


def island_bar(th, r, F, a=3.2, b=1.5, lamp="purple", sign=True, light_col=VIOLET, name="island bar"):
    """A free-standing bar centred on (th, r): counters on all four sides (customers outside), a two-sided back-bar of
    cabinets and shelves in the middle, stools round it, a hanging lamp, lights. a, b: half length (along the ring)
    and half width (radial), counters included."""
    t, o = tang(th), outw(th)
    inward, outward = (-o[0], -o[1]), (o[0], o[1])
    ccw, cw = (t[0], t[1]), (-t[0], -t[1])
    e = BAR01["front"]
    bar_line(local(th, r, -a, b - e), local(th, r, a, b - e), F, inward, name=name + " counter")
    bar_line(local(th, r, -a, -(b - e)), local(th, r, a, -(b - e)), F, outward, name=name + " counter")
    bar_line(local(th, r, a - e, -(b - 0.62)), local(th, r, a - e, b - 0.62), F, ccw, name=name + " counter")
    bar_line(local(th, r, -(a - e), -(b - 0.62)), local(th, r, -(a - e), b - 0.62), F, cw, name=name + " counter")
    for side, yl in ((1, 0.0), (-1, 0.0)):          # back-bar: cabinets back to back, shelves on top
        for lx in (-1.0, 1.0):
            put(CAB_BOTTOM, th, r, F, yaw_local=0.0 if side > 0 else 180.0, lx=lx, ly=0.02 * side, anchor=(-1.0, 0.0, 0.0),
                name=name + " back-bar")
            put(CAB_TOP, th, r, F + 1.0, yaw_local=0.0 if side > 0 else 180.0, lx=lx, ly=0.02 * side,
                anchor=(-1.0, 0.0, 0.0), name=name + " shelves")
    for side in (1, -1):                              # stools along both long sides and at the ends
        k = 0
        lx = -a + 0.55
        while lx <= a - 0.5:
            put(BAR_STOOL, th, r, F, yaw_local=(k * 37) % 360, lx=lx, ly=side * (b + 0.42), app="metal", name=name + " stool")
            lx, k = lx + 0.72, k + 1
        for ly in (-0.45, 0.45):
            put(BAR_STOOL, th, r, F, yaw_local=90.0, lx=side * (a + 0.42), ly=ly, app="metal", name=name + " stool")
    for lx in (-1.5, 1.5):
        put(BAR_LAMP, th, r, F + 3.1, lx=lx, anchor=(-1.5, 1.19, 0.207), app=lamp, name=name + " lamp")
    box_polar(th, r, F, F + 1.1, 2.0 * a, 2.0 * b, name + " collision")
    for lx in (-1.6, 1.6):
        x_, y_ = local(th, r, lx, 0.0)
        p.light((x_, y_, F + 2.9), 950, 7.5, temp=2700, name=name + " light")
    x_, y_ = local(th, r, 0.0, 0.0)
    p.light((x_, y_, F + 4.2), 900, 10, color=light_col, name=name + " glow")
    if sign:   # BAR in neon letters over both long sides
        plate_polar("BAR", th, r - 0.06, F + 3.75, facing="in", scale=1.8, app="horus_club_letters_emissive", name=name + " sign")
        plate_polar("BAR", th, r + 0.06, F + 3.75, facing="out", scale=1.8, app="horus_club_letters_emissive", name=name + " sign")


def walkway_y(name, F, x0, x1, ya, yb, wall_h, lid_h, walls=(True, True), light_every=42.0, bill_every=40.0, neon_every=16.0):
    """A straight glass walkway along y from ya to yb at walking level F, x0..x1 (build5_extra's walkway for any
    direction and place). walls: (west, east) glass on/off."""
    lo, hi = min(ya, yb), max(ya, yb)
    L, w, xc = hi - lo, x1 - x0, (x0 + x1) / 2.0
    n = max(1, int(math.ceil(L / 8.0)))
    seg = L / n
    for k in range(n):
        cy = lo + seg * (k + 0.5)
        xy_put(A["AR_FLOOR"], xc, cy, F + 0.006 * (k % 2), scale=(w / 6.0 + 0.01, seg / 6.0 + 0.01, 1), app="mikoshi_white",
               anchor=(-3, -3, 0.003), name=name + " floor")
        strip_xy(x0 + 0.45 if k % 2 == 0 else x1 - 0.45, cy, F, name=name + " walkway light")
    p.box((xc, (lo + hi) / 2.0, F - 0.5), (w + 0.4, L, 1.0), name=name + " floor collision")
    p.box((xc, (lo + hi) / 2.0, F + lid_h + 0.5), (w + 0.6, L, 1.0), name=name + " lid collision")
    roof_rect(x0, lo, x1, hi, F + wall_h, panel=7.0, collision=False, name=name + " glass roof")
    for on, x, fx in ((walls[0], x0, 1.0), (walls[1], x1, -1.0)):
        if on:
            chord_wall((x, lo), (x, hi), F, [(GLASS_LONG, wall_h)], (fx, 0.0), name=name + " glass", coll_top=F + lid_h)
    d = neon_every / 2.0
    while d < L:
        for on, x, yaw in ((walls[0], x0 + 0.35, -90.0), (walls[1], x1 - 0.35, 90.0)):
            if on:
                xy_put(ARA_GLOW, x, lo + d, F, yaw=yaw, scale=(0.2, 1.0, wall_h / 8.0), anchor=(-1.5, 0.2, 0.0), app="emissive",
                       name=name + " light pylon")
        d += neon_every
    d, k = light_every / 2.0, 0
    while d < L:
        p.light((xc, lo + d, F + lid_h - 0.8), 1300, 14, color=(CYAN, MAGENTA, VIOLET)[k % 3], name=name + " light")
        p.light((xc, lo + d + light_every / 2.0, F + 0.5), 350, 6, temp=2700, name=name + " walkway glow")
        d, k = d + light_every, k + 1
    d, k = bill_every / 2.0, 0
    s = min(0.62, (wall_h + 1.0) / 10.42)
    while d < L - 4.0:
        x, yaw = (x0 + 0.25, -90.0) if k % 2 == 0 else (x1 - 0.25, 90.0)
        if walls[0 if k % 2 == 0 else 1]:
            xy_put(BILL_A, x, lo + d, F + 0.6 + 5.21 * s, yaw=yaw, scale=s, name=name + " ad billboard")
        d, k = d + bill_every, k + 1


def wall_plate_at(text, th_wall, side, F, r, z_off=PLATE_Z, scale=2.2, app=PLATE_APP, name="plate"):
    """Text on a radial wall, read from the room on its CCW (side +1) or CW (-1) side."""
    t = tang(th_wall)
    x, y = P(th_wall, r)
    x, y = x + t[0] * side * 0.14, y + t[1] * side * 0.14
    plate_text(text, x, y, F + z_off, th_wall if side > 0 else th_wall + 180.0, scale=scale, app=app, name=name)


# ================================================================== C6 North Lift
p.folder("CP C6 North Lift", "#F2C14E")
SR_F1 = 4395.0     # r15 (kit r15): the Staff Residences round the spire under the Sky Deck (build14_staff.py)
TH_Z = 3950.0      # r30: the Holo Opera House's stop -- the bridge north through the stem's waist (build30_theater.py)
NORTH_LIFT = lift_mega("North Lift", GLB_X, GLB_Y, 180, TH_Z, (
    (TH_Z, "Holo Opera House"), (SL_Z, "Food Hall - Arms Market"), (SPOKE_U_Z, "Grand Hotel"),
    (SR_F1, "Staff Residences (staff only)"), (DECK_Z, "Sky Port - Sky Deck"), (ADMIN_Z, "Head Admin Dome (staff only)")),
    speed=20, start=4)

# portals on the spire's faces where the two lifts let people out: r8 (build8.py) builds airlock gates on the spire's
# facets instead of the r6c pylons and signs that stood on a flat line in front of them
SPIRE_N, SPIRE_S = CY + 8.85, CY - 8.15

# ================================================================== C7 walkway to the casino ring's north half
p.folder("CP C7 North walkway L", "#8FD3FF")
YN_GLASS = CY + R_IN                        # -4588: the rings' inner glass on the north side
walkway_y("North walkway L (casino ring)", SL_Z, XB0, XB1, YB_DOOR, YN_GLASS, wall_h=8.8, lid_h=9.6)
for (xa, xb) in ((XB0, GLB_X - 2.85), (GLB_X + 3.45, XB1)):   # the walkway's start beside the North Lift's door
    if xb - xa > 0.15:
        chord_wall((xa, YB_DOOR + 0.05), (xb, YB_DOOR + 0.05), SL_Z, [(GLASS, 8.8)], (0.0, 1.0), name="north walkway L end glass",
               coll_top=SL_Z + 9.6)
# the mezzanine inside the North Hall, 14 m wide, and two spoke lifts down to the hall floor
XM0, XM1, MN_Y0, MN_Y1 = XB0 - 3.0, XB1 + 3.0, YN_GLASS, YN_GLASS + 7.65
xy_put(A["AR_FLOOR"], (XM0 + XM1) / 2, (MN_Y0 + MN_Y1) / 2, SL_Z, scale=((XM1 - XM0) / 6.0, (MN_Y1 - MN_Y0) / 6.0, 1),
       app="mikoshi_white", anchor=(-3, -3, 0.003), name="north mezzanine floor")
xy_put(A["AR_FLOOR"], (XM0 + XM1) / 2, (MN_Y0 + MN_Y1) / 2, SL_Z - 0.03, scale=((XM1 - XM0) / 6.0, (MN_Y1 - MN_Y0) / 6.0, 1),
       app="matte", anchor=(-3, -3, 0.003), pitch=180, name="north mezzanine underside")
p.box(((XM0 + XM1) / 2, (MN_Y0 + MN_Y1) / 2, SL_Z - 0.5), (XM1 - XM0, MN_Y1 - MN_Y0, 1.0), name="north mezzanine floor collision")
for x, fx in ((XM0, 1.0), (XM1, -1.0)):
    chord_wall((x, MN_Y0), (x, MN_Y1), SL_Z, [(GLASS, 1.2)], (fx, 0.0), name="north mezzanine railing", coll_top=SL_Z + 3.0)
SPOKE_N = [XM0 + 3.41 + 0.1, XM1 - 2.77 - 0.1]          # cabin pivots: cabins x pivot-3.41..pivot+2.77, doors at pivot-1.32
for i, sx_ in enumerate(SPOKE_N):
    lift_mega("North spoke lift %d" % (i + 1), sx_, MN_Y1 + 2.35, 0, FL,
              ((FL, "Food Hall - Arms Market"), (SL_Z, "North Lift walkway")), speed=8, start=1)
gaps = [(XM0, SPOKE_N[0] - 1.32 - 1.6), (SPOKE_N[0] - 1.32 + 1.6, SPOKE_N[1] - 1.32 - 1.6), (SPOKE_N[1] - 1.32 + 1.6, XM1)]
for xa, xb in gaps:   # railing along the mezzanine's end between and beside the two lift doors
    if xb - xa > 0.15:
        chord_wall((xa, MN_Y1 - 0.25), (xb, MN_Y1 - 0.25), SL_Z, [(GLASS, 1.2)], (0.0, -1.0), name="north mezzanine railing",
                   coll_top=SL_Z + 3.0)
light(90.0, 416.0, SL_Z + 3.0, 1200, 10, color=CYAN, name="north mezzanine light")
for k, y in enumerate((-4900.0, -4800.0, -4700.0)):
    tv_pole(XB0 + 1.0 if k % 2 == 0 else XB1 - 1.0, y, SL_Z, 0.0, name="C7 tv pole")

# ================================================================== C8 walkway to the resort ring's north half
p.folder("CP C8 North walkway U", "#8FD3FF")
# the North Lift's door is west of the resort ring's spoke beam (x -15004..-14981 low down, -15000..-14985 higher
# up): a landing at the door, then the walkway runs east of it, inside the beam like its southern twin
Y_JOG = YB_DOOR + 7.0
walkway_y("North walkway U landing", SPOKE_U_Z, XB0, XU1, YB_DOOR, Y_JOG, wall_h=8.6, lid_h=8.9, walls=(True, False),
          bill_every=999.0, light_every=7.0)
walkway_y("North walkway U (resort ring)", SPOKE_U_Z, XU0, XU1, Y_JOG, YN_GLASS, wall_h=8.6, lid_h=8.9, walls=(True, True))
chord_wall((XU1, YB_DOOR), (XU1, Y_JOG), SPOKE_U_Z, [(GLASS_LONG, 8.6)], (-1.0, 0.0), name="north walkway U glass",
           coll_top=SPOKE_U_Z + 8.9)
chord_wall((XB0, Y_JOG), (XU0, Y_JOG), SPOKE_U_Z, [(GLASS_LONG, 8.6)], (0.0, -1.0), name="north walkway U glass",
           coll_top=SPOKE_U_Z + 8.9)
for (xa, xb) in ((XB0, GLB_X - 2.85), (GLB_X + 3.45, XU1)):
    if xb - xa > 0.15:
        chord_wall((xa, YB_DOOR + 0.05), (xb, YB_DOOR + 0.05), SPOKE_U_Z, [(GLASS, 8.6)], (0.0, 1.0), name="north walkway U end glass",
               coll_top=SPOKE_U_Z + 8.9)
for k, y in enumerate((-4890.0, -4790.0, -4690.0)):
    tv_pole(XU0 + 1.0 if k % 2 == 0 else XU1 - 1.0, y, SPOKE_U_Z, 0.0, name="C8 tv pole")

# ================================================================== L7 North Hall (ring L 84..96)
p.folder("CP L7 North Hall", "#4FB8B0")
NL_TH = 89.25                                 # the north ring elevator, the twin of the south one at -89.25
shell(FL, 84, 96, "mikoshi_white", ceiling="light", height=22.0, name="north hall", floor_hole=True, ceiling_hole=True,
      lift_th=NL_TH)
partition(84.0, FL, 22.0, 12.0, door=DOOR_L, name="north hall east wall")      # beyond it (CW): the Arms Market
partition(96.0, FL, 12.0, 22.0, door=DOOR_L, name="north hall west wall")      # beyond it (CCW): the Food Hall
pilasters(FL, 84, 96, 22.0, skip=[sign_skip("PALACE NORTH", 86.6, 5)], name="north hall pilaster", light_every=2, temp=4200)
lift("North ring elevator", NL_TH, LIFT_R, FL, [(0.0, "Food Hall - Arms Market"), (FU - FL, "Grand Hotel lobby")])
put(A["MARBLE_TABLE"], 93.2, 431.5, FL, name="concierge desk")
box_polar(93.2, 431.5, FL, FL + 0.95, 7.6, 2.9, "concierge collision")
for dx in (-1.5, 1.5):
    put(CHAIR_CORPO, 93.2, 433.4, FL, yaw_local=180.0, lx=dx, name="concierge chair")
sign_polar("PALACE NORTH", 86.6, R_OUT - 0.5, FL + 12.5, 5, name="north hall sign")
for th, r in ((85.6, 424.5), (93.6, 425.0)):
    chandelier(th, r, FL + 22.0, 1.0, 3200)
for th in (93.6, 86.4):
    lounge_view(th, 416.5, FL, "north hall lounge")
put(PIANO, 86.2, 427.5, FL, yaw_local=160.0, name="grand piano")
box_polar(86.2, 427.5, FL, FL + 1.0, 2.2, 2.6, "piano collision")
for th in (84.7, 95.3):
    palm(th, 414.5, FL, big=True)
    palm(th, 434.0, FL, big=True)
for th in (86.0, 90.0, 94.0):
    for r in (417.0, 432.0):
        light(th, r, FL + 19.0, 3000, 18, temp=4200, name="north hall light")
light(86.6, 433.0, FL + 14.0, 1800, 10, temp=4200, name="sign light")
strip_arc(FL, 84, 96, 419.8, skip=[(89.2, 91.4)], name="north hall walkway light")
neon_arc(FL, 21.4, 84, 96, R_OUT, skip=[sign_skip("PALACE NORTH", 86.6, 6), (84, 85.5), (94.5, 96)], light_every=2,
         colors=(CYAN, VIOLET))
for th in (84.75, 95.25):
    billboard_arc(th, R_OUT - 0.15, FL + 1.0, scale=1.0)
for th in (88.0, 92.4):
    tv_pole_polar(th, 433.6, FL, name="L7 tv pole")
for txt, th_w, side in (("ARMS MARKET", 84.0, 1), ("FOOD HALL", 96.0, -1)):
    wall_plate_at(txt, th_w, side, FL, 424.5, z_off=7.7, scale=2.0, app=GLOW, name="north hall direction plate")

# ================================================================== L8 Food Hall (ring L 96..129)
p.folder("CP L8 Food Hall", "#E8A33D")
FA0, FA1 = 96.0, 129.0
shell(FL, FA0, FA1, lambda m, r: "mikoshi_white" if r < 420.5 else ("default" if r < 428.5 else "mikoshi_red"),
      ceiling="light", height=12.0, name="food hall")
radial_wall(FA1, FL, 12.0, -1, name="food hall end wall")
VENUES = [("SUSHI", "kiosk", "neon_blue", CYAN), ("RAMEN", "counter", "moth_bar_red", ROSE),
          ("TACOS", "kiosk", "neon_yellow", AMBER), ("STEAKHOUSE", "counter", "dandelion_bar", GOLD),
          ("NOODLES", "kiosk", "horus_club_letters_emissive", VIOLET), ("CAFE", "counter", "neon_yellow_mid", AMBER)]
for j, (vname, kind, app_, col) in enumerate(VENUES):
    th_v = FA0 + 2.75 + 5.5 * j
    if kind == "kiosk":   # two of Night City's street-food kiosks side by side, serving towards the hall
        put(KIOSK_B, th_v - 1.25, 434.55, FL, yaw_local=0.0, name=vname.lower() + " kiosk")
        put(KIOSK_D, th_v + 1.35, 436.0, FL, yaw_local=0.0, name=vname.lower() + " kiosk")
        box_polar(th_v - 1.25, 434.5, FL, FL + 4.3, 7.8, 4.4, vname.lower() + " kiosk collision")
        box_polar(th_v + 1.35, 434.6, FL, FL + 3.2, 5.4, 3.0, vname.lower() + " kiosk collision")
        for dl in (-2.6, 0.0, 2.6):
            put(BAR_STOOL, th_v - 1.25, 431.6, FL, lx=dl, app="Black", name=vname.lower() + " stool")
    else:                 # a restaurant counter with an overhead rack, the kitchen behind it, menus on the wall
        bar_line(P(th_v - 0.8, 431.4), P(th_v + 0.8, 431.4), FL, (-outw(th_v)[0], -outw(th_v)[1]), a=BAR02,
                 name=vname.lower() + " counter")
        box_polar(th_v, 431.65, FL, FL + 1.1, chord(431.4, 1.6) + 0.2, 1.0, vname.lower() + " counter collision")
        k = 0
        lx = -chord(431.4, 1.6) / 2.0 + 0.6
        while lx < chord(431.4, 1.6) / 2.0 - 0.5:
            put(BAR_STOOL, th_v, 430.4, FL, lx=lx, yaw_local=(k * 41) % 360, app="Black", name=vname.lower() + " stool")
            lx, k = lx + 0.8, k + 1
        for lx in (-3.0, -1.0, 1.0, 3.0):
            put(CAB_BOTTOM, th_v, 436.75, FL, lx=lx, anchor=(-1.0, 0.0, 0.0), name=vname.lower() + " kitchen")
            put(CAB_TOP, th_v, 436.75, FL + 1.0, lx=lx, anchor=(-1.0, 0.0, 0.0), name=vname.lower() + " kitchen shelves")
        box_polar(th_v, 436.6, FL, FL + 3.0, 8.4, 0.5, vname.lower() + " kitchen collision")
        for lx in (-2.7, 0.0, 2.7):
            put(SCREEN, th_v, R_OUT - 0.12, FL + 3.35, lx=lx, scale=(2.4 / 1.5, 1, 1.3), anchor=(-0.75, 0.05, 0),
                name=vname.lower() + " menu screen")
    sign_polar(vname, th_v, R_OUT - 0.5, FL + 5.7, 2.6, app=app_, name=vname.lower() + " sign")
    light(th_v, 430.0, FL + 4.6, 1700, 10, temp=3000, name=vname.lower() + " light")
    light(th_v, 433.0, FL + 6.2, 700, 8, color=col, name=vname.lower() + " neon glow")
sign_polar("FOOD HALL", (FA0 + FA1) / 2.0, R_OUT - 0.5, FL + 8.4, 4.5, name="food hall sign")
# seating: tall tables with four stools (glowing table tops) and low tables with two lounge chairs, in two rows
TT_APPS = ("cyan", "violet", "yellow", "cherry_red", "blue_mid", "green")
TL_APPS = ("violet", "yellow", "blue_mid", "red", "green", "JT_purple_dim")
th, k = FA0 + 1.6, 0
while th < FA1 - 1.0:
    put(TABLE_TALL, th, 423.0, FL, app=TT_APPS[k % len(TT_APPS)], name="food hall table")
    for ang in (45.0, 135.0, 225.0, 315.0):
        put(BAR_STOOL, th, 423.0, FL, lx=0.95 * math.cos(math.radians(ang)), ly=0.95 * math.sin(math.radians(ang)),
            yaw_local=ang + 90.0, app="Black", name="food hall stool")
    box_polar(th, 423.0, FL, FL + 1.1, 1.4, 1.4, "food hall table collision")
    th2 = th + 0.8
    if th2 < FA1 - 1.0:
        put(TABLE_LOW, th2, 426.7, FL, app=TL_APPS[k % len(TL_APPS)], name="food hall low table")
        for side in (-1, 1):
            put(LOUNGE_CHAIR, th2, 426.7, FL, lx=side * 1.05, yaw_local=-90.0 * side, name="food hall lounge chair")
        box_polar(th2, 426.7, FL, FL + 0.8, 1.1, 1.1, "food hall low table collision")
    th, k = th + 1.6, k + 1
for k in range(6):   # lounges along the glass, palms between them
    lounge_view(FA0 + 2.75 + 5.5 * k, 416.5, FL, "food hall lounge")
    palm(FA0 + 5.5 + 5.5 * k - (0.6 if k == 5 else 0.0), 414.2, FL)
for k in range(11):
    light(FA0 + 1.5 + 3.0 * k, 424.8, FL + 10.0, 2200, 14, temp=3400, name="food hall light")
strip_arc(FL, FA0, FA1, 419.8, name="food hall walkway light")
for th in (FA0 + 5.5, FA0 + 27.5):
    tv_pole_polar(th, 419.0, FL, name="L8 tv pole")

# ================================================================== L9 Arms Market (ring L 51..84)
p.folder("CP L9 Arms Market", "#B23A3A")
MA0, MA1 = 51.0, 84.0
RANGE_A1 = 57.5                              # the shooting range: lanes from the counter (57.0) to the targets (52.0)
shell(FL, MA0, MA1, lambda m, r: "matte" if m > RANGE_A1 else "default", ceiling="dark", height=12.0, name="arms market")
radial_wall(MA0, FL, 12.0, +1, name="arms market end wall")
pilasters(FL, MA0, MA1, 12.0, skip=[sign_skip("ARMS MARKET", 70.5, 4.5), sign_skip("RANGE", 54.5, 3.5)] +
          [(60.25 + 3.5 * j - 0.45, 60.25 + 3.5 * j + 0.45) for j in range(7)],
          name="arms market pilaster", light_every=3, temp=5600)
sign_polar("ARMS MARKET", 70.5, R_OUT - 0.5, FL + 8.0, 4.5, app="moth_bar_red", name="arms market sign")
sign_polar("RANGE", 54.5, R_OUT - 0.5, FL + 7.6, 3.5, app="neon_yellow", name="shooting range sign")
# the stalls along the outer wall: a market stand (roof on two pillars, counter) with Dogtown's vendor weapon arrays
# on the counter and standing in front of a weapon rack against the wall, ammunition, a black market neon above
for j in range(7):
    th_s = 60.25 + 3.5 * j
    nm = "gun stall %d" % (j + 1)
    put(MS_ROOF, th_s, 433.4, FL + 3.18, name=nm + " roof")
    for dl in (-1.9, 1.9):
        put(MS_PILLAR, th_s, 433.4, FL, lx=dl, name=nm + " pillar")
    put(MS_COUNTER, th_s, 432.8, FL, yaw_local=0.0, name=nm + " counter")
    box_polar(th_s, 431.95, FL, FL + 1.1, 3.3, 0.8, nm + " counter collision")
    put(WEAPONS[j % 5], th_s, 432.0, FL + 1.1, lx=-0.75, name=nm + " weapons")
    put(WEAPONS[(j + 2) % 5], th_s, 432.0, FL + 1.1, lx=0.75, name=nm + " weapons")
    put(RACK, th_s, 436.45, FL, lx=-0.95, name=nm + " rack")
    put(RACK, th_s, 436.45, FL, lx=0.95, name=nm + " rack")
    box_polar(th_s, 436.45, FL, FL + 2.5, 3.6, 0.6, nm + " rack collision")
    for lx in (-1.3, -0.3, 0.7):
        put(WEAPONS[(j + 1 + int(lx + 2)) % 5], th_s, 435.7, FL, lx=lx, name=nm + " weapons")
    for lx in (-1.4, -1.15, 1.2):
        put(AMMO_BOX, th_s, 432.2, FL + 1.1, lx=lx, yaw_local=(j * 23) % 360, name=nm + " ammo")
    put(AMMO_CASE, th_s, 434.3, FL, lx=1.6, yaw_local=90.0, name=nm + " ammo case")
    put(BM_NEON if j % 2 == 0 else GUN_SIGN, th_s, R_OUT - 0.09, FL + 4.6, scale=1.4 if j % 2 == 0 else 2.2,
        name=nm + " neon")
    light(th_s, 432.0, FL + 3.0, 2000, 9, temp=5600, name=nm + " light")
    light(th_s, 435.5, FL + 4.4, 650, 6, color=(1.0, 0.2, 0.15) if j % 2 == 0 else AMBER, name=nm + " neon glow")
# Kurtz tents down the middle: tables of guns
for j in range(7):
    th_s = 62.0 + 3.5 * j
    put(POOR_STAND, th_s, 424.0, FL, app="kurtz_tent", name="arms table")
    put(WEAPONS[(j + 3) % 5], th_s, 424.0, FL + 1.09, lx=-0.1, name="arms table weapons")
    box_polar(th_s, 424.0, FL, FL + 1.1, 1.6, 0.8, "arms table collision")
    light(th_s, 424.0, FL + 3.4, 900, 7, temp=5200, name="arms table light")
# the shooting range: a counter across the ring, six lanes behind half-height glass, targets at the far end
bar_line(P(57.0, 413.0), P(57.0, 435.5), FL, tang(57.0), name="range counter")
box_polar(57.0, 424.25, FL, FL + 1.1, 0.8, 22.5, "range counter collision")
for r_d in (416.75, 420.5, 424.25, 428.0, 431.75):
    chord_wall(P(52.0, r_d), P(56.7, r_d), FL, [(GLASS, 1.3)], (-outw(54.0)[0], -outw(54.0)[1]), name="range lane glass",
               coll_top=FL + 1.3)
for i, r_t in enumerate((414.9, 418.6, 422.4, 426.1, 429.9, 433.6)):
    put(MANNEQUIN, 52.2, r_t, FL, yaw_local=-90.0, name="range target")
    light(52.6, r_t, FL + 2.6, 700, 6, color=(1.0, 0.15, 0.1), name="range target light")
    light(54.6, r_t, FL + 4.2, 2200, 10, temp=6000, name="range lane light")
put(GUN_BOARD, MA0, 424.5, FL + 7.4, yaw_local=-90.0, lx=0.06, name="range ad board")
for r_ in (417.0, 424.25, 431.5):   # the shooters' side of the counter
    light(58.0, r_, FL + 4.0, 1600, 9, temp=5200, name="range counter light")
put(GUNS_AMMO, 83.97, 424.5, FL + 7.3, yaw_local=90.0, anchor=(-3.864, 0.0, 0.0), name="guns ammo sign")
for th in (66.0, 73.5, 81.0):
    lounge_view(th, 416.5, FL, "arms market lounge")
for k in range(10):
    light(MA0 + 7.5 + 2.65 * k, 424.5, FL + 8.5, 2800, 15, temp=5200, name="arms market light")
for k in range(4):
    light(MA0 + 9.0 + 6.5 * k, 418.0, FL + 6.0, 800, 10, color=(1.0, 0.2, 0.15), name="arms market red light")
strip_arc(FL, RANGE_A1, MA1, 419.8, name="arms market walkway light")
for th in (64.0, 78.0):
    tv_pole_polar(th, 418.8, FL, name="L9 tv pole")

# ================================================================== U6 Grand Hotel lobby (ring U 84..96)
p.folder("CP U6 Grand Hotel lobby", "#9C7BE0")
shell(FU, 84, 96, "mikoshi_white", ceiling="none", height=HU, name="hotel lobby", floor_hole=True, lid=ROOF_U, lift_th=NL_TH)
roof_polar(84, 96, ROOF_U - 0.3, ROWS, name="hotel lobby glass roof")
partition(84.0, FU, HU, HZ_N, door=(421.0, 425.0, 3.4), name="hotel east wing door")
partition(96.0, FU, HZ_N, HU, door=(421.0, 425.0, 3.4), name="hotel west wing door")
pilasters(FU, 84, 96, HU, skip=[sign_skip("GRAND HOTEL", 90.5, 5)], name="hotel lobby pilaster", light_every=2, temp=3800)
put(A["MARBLE_TABLE"], 92.6, 431.5, FU, name="hotel reception desk")
box_polar(92.6, 431.5, FU, FU + 0.95, 7.6, 2.9, "hotel reception collision")
for dx in (-2.0, 0.0, 2.0):
    put(CHAIR_CORPO, 92.6, 433.5, FU, yaw_local=180.0, lx=dx, name="hotel reception chair")
for dx in (-1.6, 1.6):
    put(MONITOR, 92.6, 431.75, FU + 0.914 + 0.21, yaw_local=180.0, lx=dx, name="hotel reception monitor")
sign_polar("GRAND HOTEL", 90.5, R_OUT - 0.5, FU + 9.0, 5, name="hotel sign")
plate_polar("RECEPTION", 92.6, 436.3, FU + 3.2, facing="in", scale=1.6, app="neon_yellow_mid", name="reception plate")
for th in (86.4, 93.6):
    lounge_view(th, 416.5, FU, "hotel lobby lounge")
    chandelier(th, 426.0, ROOF_U - 0.3, 1.0, 3000)
for th in (84.7, 95.3):
    palm(th, 414.5, FU, big=True)
for th in (85.0, 87.5, 95.0):
    palm(th, 434.0, FU, big=True)
for th in (86.0, 90.0, 94.0):
    light(th, 424.0, FU + 9.0, 3600, 20, temp=4000, name="hotel lobby light")
light(90.5, 433.0, FU + 10.5, 1500, 10, temp=4200, name="sign light")
strip_arc(FU, 84, 96, 419.8, skip=[(88.6, 90.2)], name="hotel lobby walkway light")
neon_arc(FU, 19.8, 84, 96, R_OUT, skip=[sign_skip("GRAND HOTEL", 90.5, 5), (84, 85.5), (94.5, 96)], light_every=2,
         colors=(GOLD, VIOLET))
for th in (86.9, 94.1):
    tv_pole_polar(th, 433.8, FU, name="U6 tv pole")

# ================================================================== the Grand Hotel's wings: 500 rooms
p.folder("CP Grand Hotel rooms", "#7E62C4")
WINGS = [  # id, name, lobby-side angle, far end, direction away from the lobby, first room, room pairs
    ("HE", "Grand Hotel east wing", 84.0, -10.5, -1, 1, 118),
    ("HW", "Grand Hotel west wing", 96.0, 201.0, 1, 237, 132),
]
HOTEL_ROOMS = {}       # number -> [x, y, z, heading] (design frame): just inside the door, facing into the room
HOTEL_WINGS = []
ROOM_COUNT = [0]


def hotel_room(n, s0, s1, row):
    """Furnish room n between angles s0 < s1: row 'in' (glass side, r 412..421) or 'out' (r 425..437)."""
    m = (s0 + s1) / 2.0
    if row == "in":
        w = chord(416.5, s1 - s0)
        bed(m, 416.3, FU, yaw_local=90.0, lx=-w / 2.0 + 1.55, name="room bed")                  # head on the CW wall
        put(SCREEN, s1 - 0.03, 416.3, FU + 1.2, yaw_local=90.0, scale=(2.2 / 1.5, 1, 1.25), anchor=(-0.75, 0.05, 0),
            name="room tv")
        for lx in (w / 2.0 - 1.85, w / 2.0 - 0.75):
            put(LOUNGE_CHAIR, m, 413.9, FU, lx=lx, yaw_local=0.0, name="room chair")           # at the window
        put(TABLE_LOW, m, 415.2, FU, lx=w / 2.0 - 1.3, app="off", name="room table")
        light(m, 416.8, FU + HZ_N - 0.5, 1100, 7, temp=3000, name="room light")
    else:
        w = chord(431.0, s1 - s0)
        bed(m, R_OUT - 1.56, FU, yaw_local=180.0, duvet_app="neokitsch_b", name="room bed")     # head on the outer wall
        put(SCREEN, m, 425.12, FU + 1.25, yaw_local=180.0, lx=-w / 2.0 + 1.5, scale=(2.2 / 1.5, 1, 1.25),
            anchor=(-0.75, 0.05, 0), name="room tv")
        put(A["SOFA_NK_B"], m, 428.4, FU, yaw_local=180.0, lx=-w / 2.0 + 2.0, name="room sofa")    # facing the tv
        put(TABLE_LOW, m, 427.0, FU, lx=-w / 2.0 + 2.0, app="off", name="room table")
        light(m, 431.0, FU + HZ_N - 0.5, 1100, 7, temp=3000, name="room light")
    ROOM_COUNT[0] += 1


for wid, wname, th_lobby, th_end, sgn, first, pairs in WINGS:
    a0, a1 = min(th_lobby, th_end), max(th_lobby, th_end)
    pitch = (a1 - a0) / pairs
    HOTEL_WINGS.append({"id": wid, "name": wname, "lobby": th_lobby, "dir": sgn, "pitch": pitch, "first": first,
                        "pairs": pairs, "a0": a0, "a1": a1})
    shell(FU, a0, a1, lambda m, r: "mikoshi_red" if 421.0 <= r < 425.0 else "mikoshi_white", ceiling="villa", height=HZ_N,
          rows=HROWS_N, name="hotel wing")
    radial_wall(th_end, FU, HZ_N, -sgn, name="hotel wing end wall")
    for k in range(pairs):
        ta, tb = th_lobby + sgn * pitch * k, th_lobby + sgn * pitch * (k + 1)
        s0, s1 = min(ta, tb), max(ta, tb)
        n_in, n_out = first + 2 * k, first + 2 * k + 1
        # front walls with the door near the CCW party wall, both faces, collision on the corridor side
        for row, r_w, sg_corr in (("in", 421.0, 1), ("out", 425.0, -1)):
            d_b = s1 - math.degrees(0.3 / r_w)
            d_a = d_b - math.degrees(DOOR_W / r_w)
            arc_wall_door(s0, s1, r_w, FU, HZ_N, ((sg_corr, True), (-sg_corr, False)), door=(d_a, d_b, DOOR_H),
                          name="room front wall")
            n = n_in if row == "in" else n_out
            th_door = (d_a + d_b) / 2.0
            r_sp = 419.6 if row == "in" else 426.4
            hx, hy = P(th_door, r_sp)
            HOTEL_ROOMS[n] = [round(hx, 3), round(hy, 3), round(FU + 0.05, 3),
                              round((th_door + 90.0) if row == "in" else (th_door - 90.0), 2)]
            # the number beside the door, on the corridor side
            th_pl = d_a - math.degrees(0.75 / r_w)
            plate_polar(str(n), th_pl, r_w + 0.14 * sg_corr, FU + 1.9, facing="out" if sg_corr > 0 else "in", scale=1.25,
                        app="neon_yellow_mid", name="room number")
        hotel_room(n_in, s0, s1, "in")
        hotel_room(n_out, s0, s1, "out")
        # party wall on the far side of this pair (the last pair has the wing's end wall)
        if k < pairs - 1:
            th_w = th_lobby + sgn * pitch * (k + 1)
            for r0_, r1_ in ((412.0, 421.0), (425.0, 437.0)):
                radial_face(th_w, r0_, r1_, FU, HZ_N, +1, collision=True, name="room party wall")
                radial_face(th_w, r0_, r1_, FU, HZ_N, -1, collision=False, name="room party wall")
        if k % 2 == 0:   # the corridor: a warm light every second room, a floor strip between
            th_c = th_lobby + sgn * pitch * (k + 1)
            light(th_c, 423.0, FU + HZ_N - 0.4, 1200, 9, temp=2900, name="hotel corridor light")
            put(ORB_LIGHT, th_c, 423.0, FU + 0.012, scale=(0.15 / 6.17, 2.4 / 6.0, 1), anchor=(3.085, -3, -0.061), pitch=180,
                name="hotel corridor floor light")
    # where the wing meets the lobby: its number range on the corridor wall
    th_sign = th_lobby + sgn * 0.35
    last = first + 2 * pairs - 1
    plate_polar("%d-%d" % (first, last), th_sign, 421.14, FU + 3.0, facing="out", scale=1.5, app="neon_yellow_mid",
                name="wing room numbers")
    wall_plate_at("ROOMS %d-%d" % (first, last), th_lobby, -sgn, FU, 423.0, z_off=4.0, scale=1.6, app="neon_yellow_mid",
                  name="lobby room directions")
assert len(HOTEL_ROOMS) == 500 and min(HOTEL_ROOMS) == 1 and max(HOTEL_ROOMS) == 500, len(HOTEL_ROOMS)

# ================================================================== the casinos' bars and the back office
p.folder("CP L2 Casino bars", "#D9C24A")
LAMPS = ("purple", "blue_light", "red_light")
for c_i, (a0, a1) in enumerate(((-129.0, -96.0), (-84.0, -51.0))):
    for b_i, k in enumerate(CASINO_BAR_K):           # where those slot islands stood
        island_bar(a0 + 1.375 + 2.75 * k, 432.5, FL, a=3.2, b=1.5, lamp=LAMPS[(b_i + c_i) % 3],
                   light_col=(VIOLET, CYAN, MAGENTA)[(b_i + c_i) % 3], name="casino island bar")
    for k in range(3):                                # small bars by the glass, between the lounges
        island_bar(a0 + 5.5 + 11.0 * k, 417.9, FL, a=2.4, b=1.25, lamp=LAMPS[(k + c_i + 1) % 3], sign=False,
                   light_col=(MAGENTA, VIOLET, CYAN)[k], name="casino glass bar")
p.folder("CP LB Casino back office", "#7A8CA3")
OFF_R0, OFF_H = 429.0, 4.0
OFFICE = [(-129.0, -127.625, "MANAGER"), (-127.625, -126.25, "SECURITY"), (-126.25, -124.875, "CASH"),
          (-124.875, -123.5, "STAFF")]
for i, (s0, s1, kind) in enumerate(OFFICE):
    m = (s0 + s1) / 2.0
    half = math.degrees(0.8 / OFF_R0)
    arc_wall_door(s0, s1, OFF_R0, FL, OFF_H, ((-1, True), (1, False)), door=(m - half, m + half, 2.45),   # r17: was 2.8
                  name="office front wall")
    put(A["VILLA_CEIL"], m, (OFF_R0 + R_OUT) / 2.0, FL + OFF_H, scale=(chord(R_OUT, s1 - s0) / 6.0 + 0.02, (R_OUT - OFF_R0) / 6.0, 1),
        anchor=(-3, -3, 0), name="office ceiling")
    put(A["AR_FLOOR"], m, (OFF_R0 + R_OUT) / 2.0, FL + OFF_H + 0.12, scale=(chord(R_OUT, s1 - s0) / 6.0 + 0.02,
        (R_OUT - OFF_R0) / 6.0, 1), app="matte", anchor=(-3, -3, 0.003), name="office roof")
    if i > 0:
        radial_face(s0, OFF_R0, R_OUT, FL, OFF_H, +1, collision=True, name="office partition")
        radial_face(s0, OFF_R0, R_OUT, FL, OFF_H, -1, collision=False, name="office partition")
    plate_polar(kind, m, OFF_R0 - 0.14, FL + 3.25, facing="in", scale=1.3, app="neon_blue", name="office plate")
    light(m, 433.0, FL + OFF_H - 0.45, 1100, 7.5, temp=4000, name="office light")
    if kind == "MANAGER":
        put(DESK_C, m, 433.2, FL, yaw_local=180.0, name="manager desk")
        box_polar(m, 433.2, FL, FL + 0.8, 2.8, 1.6, "manager desk collision")
        put(CHAIR_RICH, m, 434.4, FL, yaw_local=0.0, name="manager chair")
        for dx in (-0.45, 0.45):
            put(MONITOR, m, 433.45, FL + 0.81 + 0.21, yaw_local=0.0, lx=dx, name="manager monitor")
        for dx in (-1.2, 1.2):
            put(CHAIR_ARA, m, 431.7, FL, yaw_local=180.0, lx=dx, name="manager visitor chair")
        put(RUG, m, 432.8, FL + 0.004, scale=(3.4, 2.4, 1.0), app="Red_kts_pattern", name="manager rug")
        put(CUPBOARD, s0 + 0.12, 435.6, FL, yaw_local=-90.0, name="manager cupboard")
        palm(s1 - 0.25, 435.4, FL)
        put(SCREEN, s0 + 0.03, 432.5, FL + 1.3, yaw_local=-90.0, scale=(2.6 / 1.5, 1, 1.4), anchor=(-0.75, 0.05, 0),
            name="manager screen")
    elif kind == "SECURITY":
        for row in range(2):
            for lx in (-3.0, 0.0, 3.0):
                put(SCREEN, m, R_OUT - 0.12, FL + 1.25 + 1.3 * row, lx=lx, scale=(2.7 / 1.5, 1, 1.15), anchor=(-0.75, 0.05, 0),
                    name="security monitor")
        put(CONSOLE, m, 434.6, FL, yaw_local=0.0, anchor=(-2.25, 0.0, 0.0), name="security console")
        box_polar(m, 434.1, FL, FL + 1.3, 4.6, 1.1, "security console collision")
        for dx in (-1.1, 1.1):
            put(CHAIR_CORPO, m, 432.8, FL, yaw_local=180.0, lx=dx, name="security chair")
        light(m, 434.5, FL + 2.3, 600, 6, color=(0.3, 0.7, 1.0), name="security monitor glow")
    elif kind == "CASH":
        bar_line(P(s0 + 0.15, 432.2), P(s1 - 0.15, 432.2), FL, (-outw(m)[0], -outw(m)[1]), name="cash cage counter")
        chord_wall(P(s0 + 0.12, 432.0), P(s1 - 0.12, 432.0), FL + 1.1, [(GLASS, 2.0)], (-outw(m)[0], -outw(m)[1]),
                   name="cash cage glass", coll_top=FL + 3.2)
        box_polar(m, 432.3, FL, FL + 1.1, chord(432.2, s1 - s0) - 0.3, 0.8, "cash cage counter collision")
        for lx in (-1.65, -0.45, 0.75, 1.95, 3.15, 4.35):     # r42: beside the outer wall's pilaster (-126 deg), not in it
            put(LOCKER, m, 436.55, FL, lx=lx, name="cash cage locker")
        put(CHAIR_CORPO, m, 433.4, FL, yaw_local=180.0, lx=-1.5, name="cashier chair")
        put(CHAIR_CORPO, m, 433.4, FL, yaw_local=180.0, lx=1.5, name="cashier chair")
        light(m, 432.0, FL + 3.0, 700, 6, color=GOLD, name="cash cage glow")
    else:   # staff room: lockers, a lounge, a kitchen counter, a table
        for lx in (-4.35, -0.75):              # r42: either side of the pilaster (-124.5 deg); three of four stood in it
            put(LOCKER, m, 436.55, FL, lx=lx, name="staff locker")
        box_polar(m, 436.5, FL, FL + 1.8, 9.0, 0.5, "staff lockers collision")
        lounge(m + math.degrees(2.0 / 433.0), 433.0, FL, 90.0, "staff room lounge")
        bar_line(P(s1 - 0.6, 436.0), P(s1 - 0.12, 436.0), FL, (-outw(m)[0], -outw(m)[1]), app="Metal", name="staff kitchen")
        put(SCREEN, s0 + 0.03, 432.6, FL + 1.3, yaw_local=-90.0, scale=(2.4 / 1.5, 1, 1.3), anchor=(-0.75, 0.05, 0),
            name="staff room tv")
radial_face(-123.5, OFF_R0, R_OUT, FL, OFF_H, -1, collision=True, name="office end wall")
radial_face(-123.5, OFF_R0, R_OUT, FL, OFF_H, +1, collision=False, name="office end wall")
box_polar(-126.25, (OFF_R0 + R_OUT) / 2.0, FL + OFF_H, FL + OFF_H + 0.6, chord(R_OUT, 5.5), R_OUT - OFF_R0, "office roof collision")
plate_polar("STAFF ONLY", -126.25, OFF_R0 - 0.14, FL + 3.72, facing="in", scale=1.0, app="moth_bar_red", name="office staff only")

# ================================================================== sectors (first match wins), plates, points
sector_lb = dict(id="LB", name="Casino back office", kind="ring", a0=-129.0, a1=-123.5, r0=OFF_R0 - 0.3, r1=438.5,
                 z0=ZL - 2.0, z1=FL + OFF_H + 0.5, guard="staff")
SECTORS.insert(0, sector_lb)
north = [
    dict(id="C6", name="North Lift", kind="cyl", x=GLB_X, y=GLB_Y, r=4.5, z0=TH_Z - 6.0, z1=ADMIN_Z + 9.0),
    dict(id="C7", name="North walkway (casino ring)", kind="box", x0=XB0 - 1.0, x1=XB1 + 1.0, y0=YB_DOOR - 0.3,
         y1=YN_GLASS - 1.6, z0=SL_Z - 2.0, z1=SL_Z + 11.0),
    dict(id="C8", name="North walkway (resort ring)", kind="box", x0=XB0 - 1.0, x1=XU1 + 1.0, y0=YB_DOOR - 0.3,
         y1=YN_GLASS - 1.6, z0=SPOKE_U_Z - 2.0, z1=SPOKE_U_Z + 10.0),
    dict(id="L9", name="Arms Market", kind="ring", a0=MA0, a1=MA1, r0=410.5, r1=438.5, z0=ZL - 2.0, z1=ZL + 24.0),
    dict(id="L7", name="North Hall", kind="ring", a0=84.0, a1=96.0, r0=410.5, r1=438.5, z0=ZL - 2.0, z1=ZL + 24.0),
    dict(id="L8", name="Food Hall", kind="ring", a0=FA0, a1=FA1, r0=410.5, r1=438.5, z0=ZL - 2.0, z1=ZL + 24.0),
    dict(id="U6", name="Grand Hotel lobby", kind="ring", a0=84.0, a1=96.0, r0=410.5, r1=438.5, z0=ZU - 2.0, z1=ZU + 24.0),
]
for w_ in HOTEL_WINGS:
    north.append(dict(id=w_["id"], name=w_["name"], kind="ring", a0=w_["a0"], a1=w_["a1"], r0=410.5, r1=438.5, z0=ZU - 2.0,
                      z1=FU + HZ_N + 1.0, hotel=True))
lx_at = next(i for i, s in enumerate(SECTORS) if s["id"] == "LX")
for s in reversed(north):
    SECTORS.insert(lx_at, s)
p.folder("CP Sector plates", "#40C4FF")
for th_w, cw_id, ccw_id in ((84.0, "L9", "L7"), (96.0, "L7", "L8")):
    wall_plate(cw_id, th_w, -1, FL)
    wall_plate(ccw_id, th_w, +1, FL)
for th_w, cw_id, ccw_id in ((84.0, "HE", "U6"), (96.0, "U6", "HW")):
    wall_plate_at(cw_id, th_w, -1, FU, 426.4 if cw_id[0] == "H" else 416.2, z_off=3.2 if cw_id[0] != "H" else 2.9)
    wall_plate_at(ccw_id, th_w, +1, FU, 426.4 if ccw_id[0] == "H" else 416.2, z_off=3.2 if ccw_id[0] != "H" else 2.9)
for sid, F_, x_, y_ in (("C7", SL_Z, XB1 - 0.3, YB_DOOR + 8.0), ("C8", SPOKE_U_Z, XU1 - 0.3, Y_JOG + 4.0)):
    plate_text(sid, x_, y_, F_ + 2.4, 90.0, scale=2.0, name="plate " + sid)
plate_polar("LB", -128.6, OFF_R0 - 0.14, FL + 3.72, facing="in", scale=1.2, name="plate LB")

NEW_POINTS.update({
    "north_lift": (GLB_X, GLB_Y, SL_Z, 0.0),
    "hotel_lobby": P(90.6, 424.0) + (FU + 0.05, 90.6 - 90.0),          # facing the reception (outwards)
    "food_hall": P(112.5, 424.0) + (FL + 0.05, 112.5 - 90.0),
    "arms_market": P(70.5, 424.0) + (FL + 0.05, 70.5 - 90.0),
})
HOTEL_LAYOUT = {"rooms": {str(n): HOTEL_ROOMS[n] for n in sorted(HOTEL_ROOMS)}, "wings": HOTEL_WINGS,
                "rows": {"in": [412.0, 421.0], "out": [425.0, 437.0]}, "floor": FU, "height": HZ_N,
                "suites": {"sector": "U4", "r_max": 427.0}}
NORTH_INFO = {"lift": {"x": GLB_X, "y": GLB_Y, "floors": [f["Height"] for f in NORTH_LIFT["Floors"]],
                       "names": [f["Name"] for f in NORTH_LIFT["Floors"]], "base_z": TH_Z}}      # r30: from the opera's stop
print("r6c build6: +%d meshes, +%d lights, +%d collisions, %d hotel rooms, %d sectors" % (
    len(p.added) - SIX["meshes"], p.count["lights"] - SIX["lights"], len(p.collisions) - SIX["collisions"], ROOM_COUNT[0],
    len(SECTORS)))
