"""waterfall_cliff (r23): the Terrarium's waterfall -- a cliff of the game's jungle rocks against the outer wall over the
rock pool, and the game's own Arasaka Tower jungle waterfall (q113: the fall, its foam, the surface where it lands)
pouring off a ledge near its top.

The q113 waterfall was made for the rock face in Arasaka Tower's jungle: its top emitter sits on the lip 18.75 m over
the pool and the water lands 6.51 m out from it along the emitter's local -X (and 1.14 m along its local -Y), where the
surface effect sits turned 15.76 deg from it. Here the same three effects keep exactly those offsets: the lip N_TOP from
the wall, the drop to the pool's water, the landing in the pool in front of the cliff.

Everything is in the waterfall's frame: t along the wall (counter-clockwise, metres), n in from the wall (towards the
rings' axis), h up from the pool's water. frame_to_xy() turns that into the design frame (build23) or, with the
shift, the world (the Studio checks). Deterministic: the rocks come from a seeded generator.
"""
import math
import random

THW = -7.5                      # deg: the waterfall's angle (the rock pool's middle)
R_WALL = 437.0                  # the Terrarium's outer wall
CEIL = 21.95                    # the ceiling over the pool's water (it is FL + 22, the water FL - 0.05), 10 cm off it
DROP = 18.75                    # q113: the top emitter over the water ...
RUN = 6.51                      # ... the landing this far in front of it (its local -X) ...
SIDE = -1.14                    # ... and this far along its local Y
SURF_TURN = 15.76               # ... where the surface effect sits, turned this much from it
N_TOP = 0.9                     # the lip this far in from the wall
Q113 = "base\\fx\\quest\\q113\\waterfall\\"
FALL, FOAM, SURFACE = Q113 + "q113_waterfall_big.particle", Q113 + "q113_waterfall_big_foam.particle", Q113 + "q113_waterfall_surface.particle"

ROCK = "base\\environment\\terrain\\desert_rocks_set_a\\desert_rocks_set_a_%s.mesh"
ROCK_APP = "jungle"             # dark wet stone with moss (the set's own look for jungles)
# local boxes (min, max) of the set's pieces (NCWE Studio asset_info)
LB = {"small_a": ((-1.212, -0.942, -0.017), (1.234, 0.721, 1.407)),
      "pillar_a": ((-2.105, -1.805, -0.094), (1.434, 1.903, 11.689)),
      "pillar_b": ((-4.957, -4.007, -0.006), (3.327, 3.635, 20.379)),
      "large_a": ((-5.809, -1.915, -0.375), (6.832, 4.805, 7.57)),
      "large_b": ((-5.218, -5.023, -0.139), (5.649, 4.358, 6.994)),
      "w220_h110": ((-1.171, -0.717, -0.037), (1.075, 0.618, 1.283)),
      "ledge_a": ((-1.291, -0.463, -0.02), (1.286, 0.489, 0.928))}


def water_n(h):
    """How far in from the wall the falling water is at height h: off the lip, landing RUN further in."""
    if h >= DROP:
        return N_TOP
    return N_TOP + RUN * math.sqrt(max(0.0, DROP - h) / DROP)


def frame_to_xy(t, n, cx, cy, thw=THW, r_wall=R_WALL):
    th = math.radians(thw)
    ox, oy = cx + r_wall * math.cos(th), cy + r_wall * math.sin(th)
    return (ox - t * math.sin(th) - n * math.cos(th), oy + t * math.cos(th) - n * math.sin(th))


def frame_yaw(yaw_f, thw=THW):
    """A model's yaw in the frame (0: its local +X along t, +Y inwards) -> the world's yaw."""
    return thw + 90.0 + yaw_f


# ------------------------------------------------------------------------------------------------ the cliff's shape
# Like the rock face in Arasaka Tower's jungle: big blocks with flat faces (the set's pillars, each two stacked blocks)
# stand on the pool's floor against the wall on either side, as high as the room; between them the water falls through
# a notch whose back steps out as it goes down, staying behind the falling water; boulders lie round the foot, plants
# grow on the ledges.
NOTCH = 4.4                     # the notch's half width
SPAN = 11.2                     # the rock pool's ends (it is 3 deg of the ring: 22.9 m at the wall)
POOL_N = 9.3                    # its edge at the walk (9.5 m in from the wall)
JUNGLE = "base\\environment\\vegetation\\jungle\\"
LEDGE_PLANTS = (JUNGLE + "philodendron\\philodendron_low_cluster.mesh", JUNGLE + "philodendron\\philodendron_low.mesh",
                JUNGLE + "xate\\xate_low_a.mesh", JUNGLE + "xate\\xate_low_b.mesh", JUNGLE + "fern_grass\\fern_grass_a.mesh")


CLEAR = 1.6                     # the falling water runs this far clear of the notch's rock


def water_face(h):
    """How far out the rock may come behind the falling water at height h."""
    return max(0.5, water_n(min(h, DROP)) - CLEAR)


def _rock(kind, t, n, h, yaw=0.0, pitch=0.0, roll=0.0, s=1.0, name="waterfall cliff rock"):
    return {"kind": kind, "t": round(t, 3), "n": round(n, 3), "h": round(h, 3), "yaw": round(yaw, 2), "pitch": round(pitch, 2),
            "roll": round(roll, 2), "s": round(s, 4), "name": name}


def _q(yaw, pitch, roll):
    """ncwe_builder.quat: Rz(yaw) * Rx(pitch) * Ry(roll)."""
    def ax(i, deg):
        h = math.radians(deg) / 2.0
        v = [0.0, 0.0, 0.0, math.cos(h)]
        v[i] = math.sin(h)
        return v

    def mul(a, b):
        return [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
                a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]]
    return mul(mul(ax(2, yaw), ax(0, pitch)), ax(1, roll))


def box(rk):
    """A rock's turned box in the frame: (tmin, nmin, hmin), (tmax, nmax, hmax)."""
    (x0, y0, z0), (x1, y1, z1) = LB[rk["kind"]]
    x, y, z, w = _q(rk["yaw"], rk["pitch"], rk["roll"])
    lo, hi = [1e9] * 3, [-1e9] * 3
    for cx in (x0, x1):
        for cy in (y0, y1):
            for cz in (z0, z1):
                vx, vy, vz = cx * rk["s"], cy * rk["s"], cz * rk["s"]
                tx, ty, tz = 2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx)
                v = (vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx))
                for i in range(3):
                    lo[i], hi[i] = min(lo[i], v[i]), max(hi[i], v[i])
    o = (rk["t"], rk["n"], rk["h"])
    return tuple(o[i] + lo[i] for i in range(3)), tuple(o[i] + hi[i] for i in range(3))


def _against_wall(rk, gap=0.02):
    """Slide a rock in or out so its box's back is on the wall."""
    (_, n0, _), _ = box(rk)
    rk["n"] = round(rk["n"] - n0 + gap, 3)
    return rk


def _front(rk):
    return box(rk)[1][1]


def cliff(seed=2323):
    """(rocks, plants) in the frame."""
    R = random.Random(seed)
    rocks, plants = [], []

    def add(rk, wall=True):
        if wall:
            _against_wall(rk)
        rocks.append(rk)
        return rk

    def plant_on(rk, n_back=0.5, k=1):
        (t0, n0, _), (t1, n1, h1) = box(rk)
        for _ in range(k):
            plants.append({"path": R.choice(LEDGE_PLANTS), "t": round(R.uniform(t0 + 0.4, t1 - 0.4), 3),
                           "n": round(max(n0 + 0.3, n1 - n_back - R.uniform(0.0, 0.6)), 3), "h": round(h1 - 0.35, 3),
                           "yaw": round(R.uniform(0, 360), 1), "s": round(R.uniform(0.7, 1.0), 3)})

    for sgn in (-1.0, 1.0):
        # the inner column beside the notch: a big block to 12 m, another on it to near the ceiling
        a = add(_rock("pillar_b", sgn * (NOTCH + 2.55), 0.0, -1.1, (0.0 if sgn < 0 else 180.0) + R.uniform(-7, 7),
                      R.uniform(-2.5, 0.0), R.uniform(-2.5, 2.5), 0.62))
        b = add(_rock("pillar_b", sgn * (NOTCH + 2.1), 0.0, 10.9, (180.0 if sgn < 0 else 0.0) + R.uniform(-7, 7),
                      R.uniform(-2.0, 0.0), R.uniform(-2.0, 2.0), 0.44))
        plant_on(a, 0.6, 2)
        # the outer column, lower, and a boulder on it
        c = add(_rock("pillar_b", sgn * (NOTCH + 5.75), 0.0, -0.9, R.uniform(80, 100) * (1 if sgn < 0 else -1),
                      R.uniform(-2.5, 0.0), R.uniform(-2.0, 2.0), 0.5))
        d = add(_rock("large_a", sgn * (NOTCH + 5.6), 0.0, 8.4, (0.0 if sgn < 0 else 180.0) + R.uniform(-12, 12),
                      R.uniform(-6, 6), R.uniform(-6, 6), 0.31))
        plant_on(b, 0.5, 1)
        plant_on(c, 0.8, 2)
        plant_on(d, 0.5, 1)
        # the cliff's end, stepping down into the garden's corner
        e = add(_rock("large_b", sgn * 10.4, 0.0, -0.8, R.uniform(0, 360), R.uniform(-5, 5), R.uniform(-5, 5), 0.42))
        plant_on(e, 0.6, 1)
        # up to the ceiling over the inner column
        h = box(b)[1][2] - 0.4
        while h < CEIL - 0.8:
            f = add(_rock("small_a", sgn * (NOTCH + R.uniform(0.9, 3.4)), 0.0, h, R.uniform(0, 360), R.uniform(-12, 12),
                          R.uniform(-12, 12), R.uniform(1.0, 1.4)))
            h = box(f)[1][2] - 0.35
    # the notch: steps that come out as they go down, behind the falling water
    h = -0.6
    while h < DROP - 1.6:
        for t in (-NOTCH + 1.25, 0.0, NOTCH - 1.25):
            kind = "large_a" if R.random() < 0.55 else "small_a"
            (x0, y0, z0), (x1, y1, z1) = LB[kind]
            F = water_face(h + 1.6) if abs(t) < 2.5 else water_face(h + 1.6) + 1.0
            if kind == "large_a":
                sc = max(0.18, min(0.42, F / (y1 - y0)))
            else:
                sc = max(0.8, min(2.4, F / (y1 - y0)))
            rk = _rock(kind, t + R.uniform(-0.5, 0.5), 0.0, h, (0.0 if R.random() < 0.5 else 180.0) + R.uniform(-15, 15),
                       R.uniform(-8, 8), R.uniform(-10, 10), sc)
            _against_wall(rk)
            if _front(rk) > F + 0.15:                    # a box larger than the room behind the water: smaller
                rk["s"] = round(rk["s"] * (F / max(0.3, _front(rk))), 4)
                _against_wall(rk)
            add(rk, wall=False)
            if abs(t) > 2.0 and R.random() < 0.5:
                plant_on(rk, 0.4, 1)
        h += R.uniform(1.6, 2.2)
    # the lip the water leaves from, its cheeks, and the rock over the source up to the ceiling
    add(_rock("ledge_a", 0.0, 0.0, DROP - 0.15 - 0.928 * 1.6, 0.0, 0.0, 0.0, 1.6, "waterfall lip"))
    add(_rock("small_a", -3.2, 0.0, DROP - 1.0, 15.0, 4.0, -7.0, 1.2))
    add(_rock("small_a", 3.1, 0.0, DROP - 0.9, 195.0, -5.0, 6.0, 1.15))
    h = DROP + 0.2
    while h < CEIL - 0.6:
        f = add(_rock("small_a", R.uniform(-1.6, 1.6), 0.0, h, R.uniform(0, 360), R.uniform(-8, 8), R.uniform(-8, 8),
                      R.uniform(1.2, 1.5)))
        h = box(f)[1][2] - 0.45
    # the foot: boulders round the pool's back, the landing kept clear; stones in the open water
    for (t, n, sc) in ((-6.4, 6.4, 0.52), (6.9, 6.0, 0.55), (-9.3, 7.2, 0.36), (3.6, 7.2, 0.3), (9.6, 7.6, 0.33)):
        add(_rock("large_b", t, n, -1.25, R.uniform(0, 360), R.uniform(-6, 6), R.uniform(-6, 6), sc, "waterfall base rock"),
            wall=False)
    for (t, n, sc, y) in ((-3.9, 8.0, 0.85, 40.0), (2.1, 8.4, 0.6, 160.0), (-7.6, 8.2, 0.7, 260.0), (6.0, 8.1, 0.75, 30.0),
                          (-0.4, 8.6, 0.45, 300.0)):
        add(_rock("small_a", t, n, -0.62 * sc - 0.05, y, R.uniform(-8, 8), R.uniform(-10, 10), sc, "waterfall pool rock"),
            wall=False)
    for rk in rocks:                    # none through the ceiling (its turned box at most 30 cm over the line), none
        (t0, n0, _), (t1, n1, h1) = box(rk)          # past the rock pool's ends or over the walk
        over = h1 - (CEIL + 0.3)
        if over > 0:
            rk["h"] = round(rk["h"] - over, 3)
        if t1 > SPAN:
            rk["t"] = round(rk["t"] - (t1 - SPAN), 3)
        if t0 < -SPAN:
            rk["t"] = round(rk["t"] + (-SPAN - t0), 3)
        if n1 > POOL_N:
            rk["n"] = round(rk["n"] - (n1 - POOL_N), 3)
    plants = [pl for pl in plants if abs(pl["t"]) < SPAN - 0.6]
    return rocks, plants


def collision_boxes(rocks):
    """Boxes inside the cliff (players do not climb it, the animals keep off it): each big rock's turned box shrunk to
    70 % round its middle, from the pool's floor up: (t0, t1, n0, n1, h0, h1)."""
    out = []
    for rk in rocks:
        if rk["kind"] not in ("pillar_b", "large_a", "large_b") and rk["s"] < 1.3:
            continue
        (t0, n0, h0), (t1, n1, h1) = box(rk)
        tm, nm = (t0 + t1) / 2.0, (n0 + n1) / 2.0
        ht, hn = (t1 - t0) * 0.35, (n1 - n0) * 0.35
        out.append((round(tm - ht, 2), round(tm + ht, 2), round(max(0.0, nm - hn), 2), round(nm + hn, 2),
                    round(max(-0.6, h0), 2), round(min(CEIL, h1 - 0.2), 2)))
    return out


def effects():
    """The q113 waterfall: (resource, t, n, h, world yaw offset from THW)."""
    return [(FALL, 0.0, N_TOP, DROP, 0.0), (FOAM, 0.0, N_TOP, DROP, 0.0),
            (SURFACE, SIDE, N_TOP + RUN, 0.0, SURF_TURN)]
