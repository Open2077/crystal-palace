# build9 (kit r11; exec'd by build5.py after build8.py, before the space backdrop and the shift): the pools' steps, the
# resort's bars, and bottles and glasses on every bar.
#   - every pool gets steps down into the water: full-width steps at both ends of the long pools (infinity, main, lap),
#     at one end of every jacuzzi and hot tub; pool-kit tiles (treads) and tile walls (risers) under the water sheet,
#     one collision block per step (the pools' end-wall collision no longer stands 0.25 m above the deck: build5)
#   - the resort deck gets two pool bars, built as the casino's island bars (counters all round, a back-bar of cabinets
#     and shelves, stools, lamps, BAR in neon, lights): between the west jacuzzi and the main pool, and between the main
#     pool and the east jacuzzi; the Sky Bar along the outer wall gets a back-bar, stools and lamps
#   - every bar's back-bar shelves get bottles (spirits, wine, champagne; 1-2 per shelf bay, filled looks) and rows of
#     tumblers on the top shelves; every bar counter gets glasses on the customer side and a bottle now and then.
#     Small props stream in only near (STREAM_SMALL), so a bar's bottles cost nothing from across the ring.
# Deterministic: the same seeds every build.
import random

R9_START = {"meshes": len(p.added), "lights": p.count["lights"], "collisions": len(p.collisions)}
STREAM_SMALL = 40.0
DRINKS = B + "decoration\\food\\drinks\\"
TABLEWARE = B + "decoration\\dining_accessories\\tableware\\glass\\"
BOTTLES = [   # (path, looks that read as a full bottle, width)
    (DRINKS + "drink_bottle\\drink_bottle_b_wine.mesh", ("red", "white", "yellow", "default"), 0.10),
    (DRINKS + "drink_bottle\\drink_bottle_c_vodka.mesh", ("default_fluid", "red_fluid"), 0.075),
    (DRINKS + "drink_bottle\\drink_bottle_d_champagne.mesh", ("default_filled", "blue_filled", "yellow_filled", "red_filled"), 0.09),
    (DRINKS + "drink_bottle\\drink_bottle_g_vodka.mesh", ("fluid",), 0.09),
    (DRINKS + "drink_bottle\\drink_bottle_h_tequila.mesh", ("fluid", "teal_fluid"), 0.075),
    (DRINKS + "drink_bottle\\drink_bottle_l_whiskey.mesh", ("default",), 0.11),
    (DRINKS + "drink_bottle\\drink_bottle_m_whiskey.mesh", ("fluid",), 0.14),
    (DRINKS + "drink_bottle\\drink_bottle_o_rum.mesh", ("fluid",), 0.075),
    (DRINKS + "drink_bottle\\drink_bottle_s_espejismo.mesh", ("fluid",), 0.075),
    (DRINKS + "drink_bottle\\drink_bottle_t_mezcal.mesh", ("violet", "yellow", "green", "default"), 0.15),
    (DRINKS + "bottle_of_bourbon\\bottle_of_bourbon_a.mesh", ("fluid",), 0.12),
]
COUNTER_BOTTLES = [BOTTLES[0], BOTTLES[2], BOTTLES[5], BOTTLES[7]]
GLASSES = [   # (path, looks)
    (TABLEWARE + "glass_f_whiskey.mesh", ("liquid", "filled")),
    (TABLEWARE + "glass_d_wine.mesh", ("filled",)),
    (TABLEWARE + "glass_e_champagne.mesh", ("filled",)),
    (TABLEWARE + "glass_a.mesh", ("filled", "blue")),
    (TABLEWARE + "glass_b.mesh", ("filled",)),
]
TUMBLER = (TABLEWARE + "glass_f_whiskey.mesh", ("empty", "default"))
DRESS_LOG = []


def small(path, pos, yaw, app, name):
    oid = p.mesh(path, pos, yaw=yaw, app=app, name=name)
    p.added[oid]["StreamingDistance"] = STREAM_SMALL
    return oid


def frame_of(oid):
    """Position, yaw and scale of a placed mesh (rotation about z only)."""
    tr = p.added[oid]["Transform"]
    q = tr["Rotation"]
    assert abs(q["X"]) < 1e-5 and abs(q["Y"]) < 1e-5, "a tilted mesh: %s" % p.added[oid]["Name"]
    yaw = 0.0 if q.get("IsIdentity") else math.degrees(2.0 * math.atan2(q["Z"], q["W"]))
    pos, sc = tr["Position"], tr["Scale"]
    return (pos["X"], pos["Y"], pos["Z"]), yaw, (sc["X"], sc["Y"], sc["Z"])


def at_local(frame, lx, ly, lz):
    (x, y, z), yaw, (sx, sy, sz) = frame
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    lx, ly, lz = lx * sx, ly * sy, lz * sz
    return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz)


# ================================================================== pool steps
p.folder("CP Pool steps", "#6DBA6A")
STEP_RISE, STEP_RUN = 0.22, 0.40
STEPS_LOG = []


def pool_steps(th_end, toward, r0, r1, z, depth, name):
    """Steps from the pool's radial end wall at th_end into the water (toward +1: the pool lies counter-clockwise of
    the wall, -1: clockwise), full width r0..r1. Step j (1 = the highest, next to the wall) has its top j risers below
    the deck and reaches j runs into the pool; the last riser up is the deck's own edge."""
    bottom = z - depth
    n = max(2, int(round(depth / STEP_RISE)))
    rise = depth / n
    t = tang(th_end)
    td = (t[0] * toward, t[1] * toward)
    w, rm = r1 - r0, (r0 + r1) / 2.0
    for j in range(1, n):
        top = z - rise * j
        # the tread: a pool floor tile between (j - 1) and j runs from the wall
        put(A["POOL_FLOOR"], th_end, rm, top, scale=(STEP_RUN / 3.0, w / 3.0, 1), anchor=(-1.5, 1.5, 0),
            lx=(j - 0.5) * STEP_RUN * toward, name=name + " step")
        # its riser: tile wall from the next step's top (or the bottom) up to this top, facing the deep water
        lower = bottom if j == n - 1 else z - rise * (j + 1)
        a, b = P(th_end, r0), P(th_end, r1)
        off = (td[0] * j * STEP_RUN, td[1] * j * STEP_RUN)
        pool_side((a[0] + off[0], a[1] + off[1]), (b[0] + off[0], b[1] + off[1]), td, lower, top - lower, name + " step")
        # the block under it: collision from below the bottom up to its top, from the wall out to its front
        x0, y0 = P(th_end, rm)
        cx, cy = x0 + td[0] * j * STEP_RUN / 2.0, y0 + td[1] * j * STEP_RUN / 2.0
        p.box((cx, cy, (bottom - 0.5 + top) / 2.0), (j * STEP_RUN, w, top - bottom + 0.5), yaw=th_end + 90.0,
              name=name + " step collision")
    STEPS_LOG.append("%s at %.1f deg: %d steps of %.3f m" % (name, th_end, n - 1, rise))


for (a0, a1, r0, r1), depth, both, nm in ((INF, 1.2, True, "infinity pool"), (MAIN, 1.4, True, "main pool"),
                                          (LAP, 1.4, True, "lap pool")):
    pool_steps(a0, +1, r0, r1, FU, depth, nm)
    if both:
        pool_steps(a1, -1, r0, r1, FU, depth, nm)
for (a0, a1, r0, r1) in JACS:
    pool_steps(a0, +1, r0, r1, FU, 0.9, "jacuzzi")
for (a0, a1, r0, r1) in TUBS:
    pool_steps(a0, +1, r0, r1, FU, 0.9, "hot tub")

# ================================================================== the resort's bars
p.folder("CP U2 Resort bars", "#D9C24A")
POOL_BARS = ((-75.0, 428.5, LAMPS[1], CYAN), (-57.0, 428.5, LAMPS[0], MAGENTA))
for th, r, lamp, col in POOL_BARS:
    island_bar(th, r, FU, a=3.2, b=1.5, lamp=lamp, light_col=col, name="pool bar")

# the Sky Bar (build5: counters along the outer wall at r 434.6 from -40 to -35 degrees, customers on the inner side):
# a back-bar against the outer wall behind its middle, stools along it, lamps over it
SKY_BAR_TH = (-40.0, -35.0)
SKY_BACK_R = R_OUT - 0.05
mid = sum(SKY_BAR_TH) / 2.0
step_deg = math.degrees(2.0 / SKY_BACK_R)
for k in range(6):
    th_k = mid + (k - 2.5) * step_deg
    put(CAB_BOTTOM, th_k, SKY_BACK_R, FU, yaw_local=0.0, anchor=(-1.0, 0.0, 0.0), name="sky bar back-bar")
    put(CAB_TOP, th_k, SKY_BACK_R, FU + 1.0, yaw_local=0.0, anchor=(-1.0, 0.0, 0.0), name="sky bar shelves")
box_polar(mid, SKY_BACK_R - 0.15, FU, FU + 3.0, 12.2, 0.3, "sky bar back-bar collision")
th, k = SKY_BAR_TH[0] + 0.1, 0
while th < SKY_BAR_TH[1] - 0.05:
    put(BAR_STOOL, th, 434.6 - 0.523 - 0.45, FU, yaw_local=(k * 37) % 360, app="metal", name="sky bar stool")
    th, k = th + math.degrees(0.95 / 434.0), k + 1
for k in range(6):
    put(BAR_LAMP, SKY_BAR_TH[0] + (k + 0.5) * (SKY_BAR_TH[1] - SKY_BAR_TH[0]) / 6.0, 434.4, FU + 3.1,
        anchor=(-1.5, 1.19, 0.207), app=LAMPS[k % 3], name="sky bar lamp")

# ================================================================== bottles and glasses
p.folder("CP Bar bottles and glasses", "#B07AD9")
# the back-bar shelf unit (club_bar_cabinet_a_top_a: 2 m wide, local x -2..0, shelves at y -0.04..0.26) has six bays;
# shelf heights above its base measured in NCWE Studio (raycasts on the casino's units): the odd bays at 0.514, 1.014
# and 1.53 (and the cabinet top at 0), the even bays at 0.264, 0.764, 1.28 and 1.78 (too low under the top rail for a
# bottle: tumblers there)
BAY_X = [-2.0 + (2.0 / 6.0) * (i + 0.5) for i in range(6)]
LEVELS_ODD, LEVELS_EVEN, TUMBLER_LEVEL = (0.514, 1.014, 1.53), (0.264, 0.764, 1.28), 1.78
SHELF_Y = 0.11
BAR_SHELVES = ("casino island bar shelves", "casino glass bar shelves", "pool bar shelves", "sky bar shelves")
BAR_COUNTERS = ("casino island bar counter", "casino glass bar counter", "pool bar counter", "sky bar", "club bar",
                "sky lounge bar", "garden bar")
COUNTER_PATH = A["BAR"]["path"]
shelf_ids = sorted(oid for oid, o in p.added.items() if o["Name"] in BAR_SHELVES and o["Mesh"]["Path"] == CAB_TOP["path"])
counter_ids = sorted(oid for oid, o in p.added.items() if o["Name"] in BAR_COUNTERS and o["Mesh"]["Path"] == COUNTER_PATH)
# a stable order (ids are random): by the units' positions
shelf_ids.sort(key=lambda oid: tuple(round(v, 2) for v in frame_of(oid)[0]))
counter_ids.sort(key=lambda oid: tuple(round(v, 2) for v in frame_of(oid)[0]))
n_bottles = n_glasses = 0
for u, oid in enumerate(shelf_ids):
    fr = frame_of(oid)
    rnd = random.Random(1100 + u)
    bar_name = p.added[oid]["Name"].replace(" shelves", "")
    for i, bx in enumerate(BAY_X):
        levels = LEVELS_ODD if i % 2 == 0 else LEVELS_EVEN
        for lv_i, lv in enumerate(levels):
            count = 2 if (i + lv_i + u) % 3 else 1
            picks = [BOTTLES[rnd.randrange(len(BOTTLES))] for _ in range(count)]
            if count == 2 and picks[0][2] + picks[1][2] > 0.27:      # two wide ones do not fit a bay
                picks = picks[:1]
            xs = [bx] if len(picks) == 1 else [bx - 0.075, bx + 0.075]
            for (path, looks, _w), x in zip(picks, xs):
                small(path, at_local(fr, x, SHELF_Y, lv + 0.003), fr[1] + rnd.uniform(-25.0, 25.0),
                      looks[rnd.randrange(len(looks))], bar_name + " bottle")
                n_bottles += 1
        if i % 2 == 1:                                                  # the low top shelves: a row of tumblers
            for x in (bx - 0.09, bx, bx + 0.09):
                small(TUMBLER[0], at_local(fr, x, SHELF_Y, TUMBLER_LEVEL + 0.003), fr[1] + rnd.uniform(0.0, 90.0),
                      TUMBLER[1][rnd.randrange(len(TUMBLER[1]))], bar_name + " glass")
                n_glasses += 1
# counters (bar_counter_01_a: local x -0.084..0.523 with the customers on +X, y 0..2.003 along it, the top at 1.1)
for c_i, oid in enumerate(counter_ids):
    fr = frame_of(oid)
    rnd = random.Random(7700 + c_i)
    bar_name = p.added[oid]["Name"].replace(" counter", "")
    for ly in (0.45 + rnd.uniform(-0.1, 0.1), 1.5 + rnd.uniform(-0.1, 0.1)):
        path, looks = GLASSES[rnd.randrange(len(GLASSES))]
        small(path, at_local(fr, 0.36 + rnd.uniform(-0.04, 0.04), ly, 1.1 + 0.002), rnd.uniform(0.0, 360.0),
              looks[rnd.randrange(len(looks))], bar_name + " glass")
        n_glasses += 1
    if c_i % 3 == 1:
        path, looks, _w = COUNTER_BOTTLES[rnd.randrange(len(COUNTER_BOTTLES))]
        small(path, at_local(fr, 0.06, 1.0, 1.1 + 0.002), rnd.uniform(0.0, 360.0), looks[0], bar_name + " bottle")
        n_bottles += 1
DRESS_LOG.append("%d shelf units, %d counters: %d bottles, %d glasses" % (len(shelf_ids), len(counter_ids), n_bottles,
                                                                         n_glasses))

R9 = {"meshes": len(p.added) - R9_START["meshes"], "lights": p.count["lights"] - R9_START["lights"],
      "collisions": len(p.collisions) - R9_START["collisions"]}
for line in STEPS_LOG:
    print("r11 pool steps:", line)
print("r11 bars:", DRESS_LOG[0])
print("r11 build9: +%(meshes)d meshes, +%(lights)d lights, +%(collisions)d collision boxes" % R9)
