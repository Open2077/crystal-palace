"""The Snow Realm's models (r15). Origins and facing (game frame, metres):
  cp_igloo           centre of the floor; the entrance tunnel runs along +Y
  cp_pine            foot of the trunk; 9 m tall at scale 1
  cp_snow_ground_N   the station axis on the ring's walking level: a 3 deg wedge of the ring (r 411.9..437.1)
                     centred on +X (place at the axis, yaw = the wedge's middle angle); edges match between wedges
  cp_mountains_N     the same frame: a 6 deg wedge of snowy peaks and night sky against the outer wall (r 428..436.9)
  cp_ice_bar         middle of the counter's foot; 7 m along X, the bartender's side towards -Y
  cp_fire_pit        centre, on the ground
  cp_hot_tub         centre, on the ground; 3.4 x 2.5 m, water 0.78 m up
  cp_snowflake_orn   centre of a glowing 1.6 m snowflake standing in the XZ plane
  cp_ice_crystals    centre of a cluster of ice prisms
"""
import math

import numpy as np

from meshkit import Material, Mesh, Noise, box, frustum_smooth, grid_tris, sphere, surface

SNOW = Material("snow", (0.93, 0.95, 0.99), rough=0.9)
SNOW_BLOCK = Material("snow_block", (0.9, 0.94, 1.0), rough=0.85)
ICE_INNER = Material("ice_inner", (0.82, 0.9, 1.0), rough=0.45)
NEEDLES = Material("pine_needles", (0.05, 0.16, 0.09), rough=0.85, double=True)
BARK = Material("bark", (0.24, 0.15, 0.09), rough=0.95)
ROCK = Material("rock", (0.25, 0.245, 0.25), rough=0.92)
SKY = Material("night_sky", (0.012, 0.02, 0.045), rough=1.0)
ICE_GLASS = Material("ice_glass", (0.72, 0.88, 1.0), rough=0.05)
ICE_CORE = Material("ice_core", (0.62, 0.82, 0.96), rough=0.3, emissive=(0.05, 0.16, 0.3))
MARBLE = Material("marble_top", (0.95, 0.96, 0.98), rough=0.22)
PLINTH = Material("plinth", (0.05, 0.06, 0.08), rough=0.4, metal=0.6)
GLOW_BLUE = Material("glow_blue", (0.4, 0.8, 1.0), rough=0.5, emissive=(0.4, 0.8, 1.0))
STONE = Material("fire_stone", (0.17, 0.16, 0.15), rough=0.95)
EMBER = Material("embers", (1.0, 0.35, 0.05), rough=0.8, emissive=(1.0, 0.32, 0.04))
TEAK = Material("teak", (0.22, 0.12, 0.06), rough=0.55)
TILE = Material("tub_tile", (0.5, 0.78, 0.84), rough=0.25)
GLOW_AQUA = Material("glow_aqua", (0.3, 0.9, 1.0), rough=0.5, emissive=(0.25, 0.85, 1.0))
FLAKE = Material("flake_glow", (0.6, 0.86, 1.0), rough=0.3, emissive=(0.55, 0.85, 1.0))
GOLD = Material("gold", (1.0, 0.77, 0.34), rough=0.28, metal=1.0)

N1, N2, N3 = Noise(101), Noise(202), Noise(303)


def _smooth01(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------------------------------------------------- igloo
IG = {"R": 3.6, "H": 3.3, "T": 0.38, "w_in": 0.82, "h_in": 2.2, "w_out": 1.18, "h_out": 2.6, "y0": 2.2, "y1": 5.35}


def _groove(d, depth=0.045, width=0.055):
    return depth * max(0.0, 1.0 - d / width) ** 2


def _block_groove(theta, phi, R, H, rows=8, size=1.15):
    """Inward groove depth at (theta, phi) on the dome: mortar lines between rows and between blocks."""
    band = (math.pi / 2) / rows
    k = min(int(phi / band), rows - 1)
    r_mid = R * math.cos((k + 0.5) * band)
    d_row = min(phi - k * band, (k + 1) * band - phi) * math.hypot(R, H) / math.sqrt(2)
    g = _groove(d_row) if k > 0 or phi > band * 0.5 else 0.0
    if k < rows - 1:
        n = max(3, int(round(2 * math.pi * r_mid / size)))
        off = 0.5 if k % 2 else 0.0
        t = (theta / (2 * math.pi) * n + off) % 1.0
        d_col = min(t, 1.0 - t) * 2 * math.pi * R * math.cos(phi) / n
        g = max(g, _groove(d_col))
    return g


def igloo():
    m = Mesh("cp_igloo")
    R, H, T = IG["R"], IG["H"], IG["T"]
    w_in, h_in = IG["w_in"], IG["h_in"]
    nu, nv = 168, 64

    def in_door(x, y, z, pad=0.0):
        if y <= 0 or abs(x) >= w_in + pad:
            return False
        return z < (h_in + pad) * math.sqrt(max(0.0, 1.0 - (x / (w_in + pad)) ** 2)) + 0.02

    for outer in (True, False):
        Rr, Hr = (R, H) if outer else (R - T, H - T)
        pts = np.zeros((nu, nv, 3))
        for i in range(nu):
            th = 2 * math.pi * i / nu
            for j in range(nv):
                ph = (math.pi / 2) * j / (nv - 1)
                c, s = math.cos(ph), math.sin(ph)
                p = np.array([Rr * c * math.cos(th), Rr * c * math.sin(th), Hr * s])
                nrm = np.array([c * math.cos(th) / Rr, c * math.sin(th) / Rr, s / Hr])
                nrm /= np.linalg.norm(nrm)
                if outer:
                    p = p - nrm * _block_groove(th, ph, Rr, Hr)
                else:
                    p = p + nrm * 0.25 * _block_groove(th, ph, Rr, Hr)
                pts[i, j] = p
        flat = pts.reshape(-1, 3)
        tris = []
        for i in range(nu):
            i2 = (i + 1) % nu
            for j in range(nv - 1):
                a, b, c_, d = i * nv + j, i2 * nv + j, i2 * nv + j + 1, i * nv + j + 1
                cen = (flat[a] + flat[b] + flat[c_] + flat[d]) / 4.0
                if in_door(cen[0], cen[1], cen[2], pad=0.15):   # r29c: cut wider than the lining: the jagged edge hides
                    continue                                       # inside the tunnel's wall (it left slivers open)
                tris += [(a, b, c_), (a, c_, d)] if outer else [(a, c_, b), (a, d, c_)]
        m.add_smooth(SNOW_BLOCK if outer else ICE_INNER, flat, np.array(tris))
    # the entrance tunnel: an upright arch, blocks on its outside
    y0, y1 = IG["y0"], IG["y1"]
    nt, ny = 40, 14
    for outer in (True, False):
        w, h = (IG["w_out"], IG["h_out"]) if outer else (w_in, h_in)
        pts = []
        for i in range(nt + 1):
            t = math.pi * i / nt
            for j in range(ny + 1):
                y = y0 + (y1 - y0) * j / ny
                x, z = w * math.cos(t), h * math.sin(t)
                if outer:
                    nrm = np.array([math.cos(t) / w, 0.0, math.sin(t) / h])
                    nrm /= np.linalg.norm(nrm)
                    d_ring = abs(((y - y0) / 0.95) % 1.0 - 0.5) * 0.95
                    d_ring = 0.475 - d_ring
                    seg = (t / (math.pi / 7.0)) % 1.0
                    d_seg = min(seg, 1.0 - seg) * (math.pi / 7.0) * (w + h) / 2.0
                    g = max(_groove(d_ring), _groove(d_seg)) if 0.05 < t < math.pi - 0.05 else 0.0
                    x, z = x - nrm[0] * g, z - nrm[2] * g
                pts.append((x, y, z))
        tri = grid_tris(nt + 1, ny + 1)
        # r29c: the grid (t along the arch, then y) winds towards the arch's axis: the outside needs the flip, the
        # lining not (it was the other way round -- the tunnel drew inside out, see-through from outside and within)
        m.add_smooth(SNOW_BLOCK if outer else ICE_INNER, pts, tri, flip=outer)
    # the two rims (front at y1 facing +Y, back at y0 facing -Y): the band between the arches
    for y, face in ((y1, 1), (y0, -1)):
        pts = []
        for i in range(nt + 1):
            t = math.pi * i / nt
            pts.append((IG["w_out"] * math.cos(t), y, IG["h_out"] * math.sin(t)))
            pts.append((w_in * math.cos(t), y, h_in * math.sin(t)))
        tri = []
        for i in range(nt):
            a, b, c_, d = 2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2
            tri += [(a, b, c_), (a, c_, d)] if face > 0 else [(a, c_, b), (a, d, c_)]
        m.add_flat(SNOW_BLOCK if face > 0 else ICE_INNER, pts, tri)
    # a snow bench round the inside wall, the doorway left free
    bench = []
    nb = 72
    for i in range(nb + 1):
        th = 2 * math.pi * i / nb
        for rr, zz in ((2.45, 0.0), (2.45, 0.42), (2.95, 0.46), (3.15, 0.0)):
            bench.append((rr * math.cos(th), rr * math.sin(th), zz))
    btri = []
    for i in range(nb):
        th = 2 * math.pi * (i + 0.5) / nb
        if 60.0 < math.degrees(th) < 120.0:
            continue                                   # the doorway (towards +Y)
        for k in range(3):
            a, b, c_, d = i * 4 + k, (i + 1) * 4 + k, (i + 1) * 4 + k + 1, i * 4 + k + 1
            btri += [(a, c_, b), (a, d, c_)]
    m.add_smooth(SNOW, bench, btri)
    return m


IGLOO_COLLISION = {   # boxes in the igloo's frame: (cx, cy, cz, sx, sy, sz, yaw) -- the wall in 14 pieces, the doorway open
    "ring_r": 3.3, "pieces": 14, "door_deg": (64.0, 116.0), "height": 2.4,
    "tunnel": [(-1.0, 3.75, 1.2, 0.36, 3.2, 2.4), (1.0, 3.75, 1.2, 0.36, 3.2, 2.4)],
}


# ----------------------------------------------------------------------------------------------------------- pine
def pine(seed=0):
    m = Mesh("cp_pine")
    frustum_smooth(m, BARK, (0, 0, -0.2), (0, 0, 8.3), 0.26, 0.05, n=12)
    tiers = 8
    for i in range(tiers):
        f = i / (tiers - 1)
        z_rim = 0.95 + 6.5 * f
        h_t = 2.3 - 1.0 * f
        R = 2.75 - 2.15 * f
        apex = z_rim + h_t
        nt, ns = 60, 8
        ph = 1.3 * i + seed

        def P(th, s, lift=0.0):
            rr = R * s * (1.0 + 0.18 * math.sin(7 * th + ph) * s + 0.06 * math.sin(13 * th + 2 * ph) * s)
            z = apex - s * h_t - 0.28 * s ** 4 + 0.12 * math.sin(11 * th + ph) * s ** 3
            return (rr * math.cos(th), rr * math.sin(th), z + lift)

        pts = [P(2 * math.pi * a / nt, b / (ns - 1)) for a in range(nt) for b in range(ns)]
        m.add_smooth(NEEDLES, pts, grid_tris(nt, ns, wrap_u=True), flip=True)
        # snow on the upper part of the tier, a little proud of the needles
        cap = []
        for a in range(nt):
            th = 2 * math.pi * a / nt
            s_max = 0.6 + 0.12 * math.sin(5 * th + 2 * ph) + 0.06 * math.sin(17 * th + ph)
            for b in range(ns):
                s = s_max * b / (ns - 1)
                x, y, z = P(th, s)
                cap.append((x * 1.02, y * 1.02, z + 0.06 + 0.02 * (1 - s)))
        m.add_smooth(SNOW, cap, grid_tris(nt, ns, wrap_u=True), flip=True)
    return m


# --------------------------------------------------------------------------------------------- the ring's snow floor
RING_R0, RING_R1 = 411.9, 437.1


def ground(variant):
    m = Mesh("cp_snow_ground_%d" % variant)
    na, nr = 32, 52
    half = math.radians(1.5)
    pts, uv = [], []
    for i in range(na + 1):
        u = i / na
        a = -half + 2 * half * u
        w = math.sin(math.pi * u) ** 2
        for j in range(nr + 1):
            r = RING_R0 + (RING_R1 - RING_R0) * j / nr
            base = 0.07
            if r < 415.5:
                base += 0.6 * (1.0 - (r - RING_R0) / (415.5 - RING_R0)) ** 2
            if r > 431.0:
                base += 1.0 * ((r - 431.0) / (RING_R1 - 431.0)) ** 2
            arc = r * a
            n = N1.fbm(arc * 0.18 + variant * 31.7, r * 0.18, variant * 3.1, 4)
            mid = 1.0 if 416 < r < 431 else 0.55
            h = base + w * mid * 0.16 * (n - 0.45) + w * 0.05 * (N2.fbm(arc * 0.9, r * 0.9, variant, 2) - 0.5)
            pts.append((r * math.cos(a), r * math.sin(a), max(0.02, h)))
            uv.append((arc / 2.0, r / 2.0))
    m.add_smooth(SNOW, pts, grid_tris(na + 1, nr + 1), uv=uv, flip=True)
    return m


# ------------------------------------------------------------------------------------ mountains against the outer wall
def mountains(variant):
    """Rows follow each column's silhouette and the rock rows end exactly on the snow line, so the skyline and the snow
    line are both smooth lines (rock below, snow above, the night sky up to 22 m), never steps. At both edges of the
    wedge the height, the depth and the snow line come to the same values, so neighbouring wedges meet seamlessly."""
    m = Mesh("cp_mountains_%d" % variant)
    na, nr, ns, nsk = 160, 26, 30, 8
    half = math.radians(3.0)
    R_BACK, DEPTH, TOP = 436.9, 4.5, 22.0
    rng = np.random.default_rng(500 + variant)
    peaks = [(rng.uniform(0.15, 0.85), rng.uniform(15.5, 20.5), rng.uniform(0.08, 0.18)) for _ in range(3)]

    def silhouette(u):
        s = 11.0 + 1.5 * math.sin(math.pi * u) ** 2
        for c, hgt, wdt in peaks:
            s = max(s, hgt - abs(u - c) / wdt * (hgt - 11.0) * 0.9 + 0.8 * N3(u * 23 + variant, 0.5, 0.0))
        return min(s, 21.2)

    def edge_w(u):                       # 0 at the wedge's edges, 1 inside (8 % of the wedge to blend over)
        return _smooth01(min(u, 1.0 - u) / 0.08)

    def depth_r(u, h, S):
        q = max(0.0, 1.0 - h / S)
        rough = 0.55 + 0.45 * N2.fbm(u * 9.0 + variant * 7, h * 0.12, 1.0, 4)
        rough = 0.775 + (rough - 0.775) * edge_w(u)
        return R_BACK - DEPTH * (q ** 1.25) * rough

    def snow_line(u):                    # the fraction of the height where the rock gives way to snow
        x = u * na
        line = 0.55 + 0.1 * (N1(x * 0.21 + variant, 1.7, 2.0) - 0.5) + 0.05 * math.sin(x * 0.37)
        return 0.55 + (line - 0.55) * edge_w(u)

    rock, snow, sky = [], [], []
    for i in range(na + 1):
        u = i / na
        a = -half + 2 * half * u
        ca, sa = math.cos(a), math.sin(a)
        S = silhouette(u)
        hl = S * snow_line(u)
        for j in range(nr + 1):
            h = hl * j / nr
            r = depth_r(u, h, S)
            rock.append((r * ca, r * sa, h))
        for j in range(ns + 1):
            h = hl + (S - hl) * j / ns
            r = depth_r(u, h, S)
            snow.append((r * ca, r * sa, h))
        for j in range(nsk + 1):
            h = S + (TOP - S) * j / nsk
            sky.append((R_BACK * ca, R_BACK * sa, h))

    def grid(nrows):
        W = nrows + 1
        tris = []
        for i in range(na):
            for j in range(nrows):
                a_, b_, c_, d_ = i * W + j, (i + 1) * W + j, (i + 1) * W + j + 1, i * W + j + 1
                tris += [(a_, c_, b_), (a_, d_, c_)]          # facing the room (towards the axis)
        return np.array(tris)

    m.add_smooth(ROCK, np.array(rock), grid(nr))
    m.add_smooth(SNOW, np.array(snow), grid(ns))
    m.add_smooth(SKY, np.array(sky), grid(nsk))
    return m


# ---------------------------------------------------------------------------------------------------------- ice bar
def ice_bar():
    m = Mesh("cp_ice_bar")
    L, D, Hh = 7.0, 1.0, 1.12
    box(m, PLINTH, (0, 0, 0.06), (L - 0.1, D - 0.1, 0.12))
    box(m, ICE_CORE, (0, 0, 0.12 + (Hh - 0.2) / 2), (L - 0.3, D - 0.3, Hh - 0.2))
    box(m, ICE_GLASS, (0, 0, 0.12 + (Hh - 0.16) / 2), (L, D, Hh - 0.16))
    box(m, MARBLE, (0, -0.06, Hh - 0.04), (L + 0.2, D + 0.3, 0.08))
    box(m, GLOW_BLUE, (0, D / 2 + 0.02, Hh - 0.13), (L - 0.2, 0.03, 0.04))
    box(m, GOLD, (0, D / 2 + 0.1, Hh - 0.08), (L + 0.2, 0.04, 0.04))
    return m


# --------------------------------------------------------------------------------------------------------- fire pit
def fire_pit():
    m = Mesh("cp_fire_pit")
    nu, nv = 48, 12
    pts = []
    for i in range(nu):
        th = 2 * math.pi * i / nu
        for j in range(nv):
            ph = 2 * math.pi * j / (nv - 1)
            lump = 1.0 + 0.18 * (N1(math.cos(th) * 4 + 3, math.sin(th) * 4 + 3, ph) - 0.5)
            rr = 0.92 + 0.26 * math.cos(ph) * lump
            z = 0.26 + 0.22 * math.sin(ph) * lump
            pts.append((rr * math.cos(th), rr * math.sin(th), max(0.0, z)))
    # r29c: the grid's faces wind counter-clockwise seen from outside already (u round z, v up the stone); flip=True
    # drew the ring inside out in the game
    m.add_smooth(STONE, pts, grid_tris(nu, nv, wrap_u=True))
    disc = [(0, 0, 0.12)] + [(0.8 * math.cos(2 * math.pi * k / 32), 0.8 * math.sin(2 * math.pi * k / 32), 0.12) for k in range(32)]
    m.add(STONE, disc, [(0, 0, 1)] * len(disc), [(0, 1 + k, 1 + (k + 1) % 32) for k in range(32)])
    for k in range(4):                      # logs, crossed
        a = math.pi / 4 * k + 0.3
        p0 = np.array([0.5 * math.cos(a), 0.5 * math.sin(a), 0.16])
        p1 = np.array([-0.5 * math.cos(a), -0.5 * math.sin(a), 0.32 if k % 2 else 0.2])
        frustum_smooth(m, BARK, p0, p1, 0.07, 0.06, n=8)
    for k in range(9):                      # glowing embers
        a = 2 * math.pi * k / 9
        box(m, EMBER, (0.38 * math.cos(a), 0.38 * math.sin(a), 0.15), (0.12, 0.09, 0.05), yaw=math.degrees(a))
    return m


# ---------------------------------------------------------------------------------------------------------- hot tub
TUB = {"L": 3.4, "W": 2.5, "H": 0.9, "wall": 0.22, "water_z": 0.78}


def hot_tub():
    m = Mesh("cp_hot_tub")
    L, W, H, t = TUB["L"], TUB["W"], TUB["H"], TUB["wall"]
    for sx, sy, cx, cy in ((L, t, 0, -(W - t) / 2), (L, t, 0, (W - t) / 2), (t, W - 2 * t, -(L - t) / 2, 0), (t, W - 2 * t, (L - t) / 2, 0)):
        box(m, TEAK, (cx, cy, H / 2), (sx, sy, H))
    for sx, sy, cx, cy in ((L + 0.12, t + 0.06, 0, -(W - t) / 2), (L + 0.12, t + 0.06, 0, (W - t) / 2),
                           (t + 0.06, W - 2 * t, -(L - t) / 2, 0), (t + 0.06, W - 2 * t, (L - t) / 2, 0)):
        box(m, TEAK, (cx, cy, H + 0.03), (sx, sy, 0.06))                 # the rim cap, a frame round the water
    box(m, TILE, (0, 0, 0.08), (L - 2 * t, W - 2 * t, 0.16))     # floor
    box(m, TILE, (0, -(W - 2 * t) / 2 + 0.25, 0.35), (L - 2 * t, 0.5, 0.18))   # the bench along one side
    for sy in (-1, 1):
        box(m, TILE, (0, sy * ((W - 2 * t) / 2 - 0.01), 0.5), (L - 2 * t, 0.02, 0.84))
    for sx in (-1, 1):
        box(m, TILE, (sx * ((L - 2 * t) / 2 - 0.01), 0, 0.5), (0.02, W - 2 * t, 0.84))
    box(m, GLOW_AQUA, (0, (W - 2 * t) / 2 - 0.03, 0.62), (L - 2 * t - 0.2, 0.02, 0.04))
    return m


# ---------------------------------------------------------------------------------------------- snowflake ornament
def snowflake():
    m = Mesh("cp_snowflake_orn")
    th = 0.06

    def arm_bar(p0, p1, w):
        p0, p1 = np.array(p0, float), np.array(p1, float)
        d = p1 - p0
        L = np.linalg.norm(d)
        ang = math.degrees(math.atan2(d[2], d[0]))
        c = (p0 + p1) / 2
        # a bar in the XZ plane: build as a box along X then rotate about Y
        hx, hy, hz = L / 2, th / 2, w / 2
        a = math.radians(-ang)
        R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        corners = np.array([(x, y, z) for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)]) @ R.T + c
        faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        tri = []
        for q in faces:
            tri += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        m.add_flat(FLAKE, corners, tri, flip=True)   # r29c: counter-clockwise from outside (as meshkit.box since r29b)

    for k in range(6):
        a = math.pi / 3 * k
        d = np.array([math.cos(a), 0, math.sin(a)])
        arm_bar((0, 0, 0), d * 0.8, 0.07)
        for t, ln in ((0.35, 0.22), (0.6, 0.16)):
            base = d * 0.8 * t
            for s in (-1, 1):
                b = a + s * math.pi / 3
                arm_bar(base, base + np.array([math.cos(b), 0, math.sin(b)]) * ln, 0.045)
    pts, tri = sphere((0, 0, 0), 0.11, nu=16, nv=10, squash=(1, 0.5, 1))
    m.add_smooth(FLAKE, pts, tri)
    return m


# ---------------------------------------------------------------------------------------------------- ice crystals
def ice_crystals(seed=1):
    m = Mesh("cp_ice_crystals")
    rng = np.random.default_rng(seed)
    for k in range(7):
        h = rng.uniform(0.8, 2.6) if k else 2.9
        r = rng.uniform(0.12, 0.26) if k else 0.3
        tilt = 0.0 if k == 0 else rng.uniform(0.15, 0.45)
        az = rng.uniform(0, 2 * math.pi)
        base = np.array([math.cos(az), math.sin(az), 0.0]) * (0.0 if k == 0 else rng.uniform(0.25, 0.55))
        axis = np.array([math.cos(az) * math.sin(tilt), math.sin(az) * math.sin(tilt), math.cos(tilt)])
        u = np.cross(axis, [0, 0, 1.0]) if tilt else np.array([1.0, 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(axis, u)
        ring0 = [base + r * (math.cos(2 * math.pi * j / 6) * u + math.sin(2 * math.pi * j / 6) * v) for j in range(6)]
        ring1 = [p + axis * h for p in ring0]
        tip = base + axis * (h + r * 1.6)
        pts = ring0 + ring1 + [tip]
        tri = []
        for j in range(6):
            j2 = (j + 1) % 6
            tri += [(j, j2, 6 + j2), (j, 6 + j2, 6 + j), (6 + j, 6 + j2, 12)]
        m.add_flat(ICE_GLASS, pts, tri)
        core = [base + 0.5 * (q - base) for q in ring0] + [base + 0.5 * (q - base) + axis * h * 0.92 for q in ring0] + [base + axis * h]
        m.add_flat(ICE_CORE, core, tri)
    return m


# ------------------------------------------------------------------------- the wedge the NCART Snow Realm lift stands in
# r42: the lift came up (r36) through the snow drift and the mountain at the outer wall: both ran on inside its shaft, the
# snow knee deep in the cabin and the mountain's face across the middle of it at the Snow Realm's stop. The two pieces of
# that wedge are models of their own now, the shaft cut out of them (to the middle of its walls; to its face at the door).
# build42_clear.py puts them there and checks the lift still stands here.
LIFT = {"x": 429.6534, "y": 64.8437, "yaw": -80.0,          # the lift's middle off the station axis, its yaw (its door: -Y)
        "front": 2.24, "back": 2.27, "half": 2.27, "wall": 0.30}
LIFT_GROUND, LIFT_MOUNTAINS = (1, 7.5), (3, 6.0)              # the wedge's variant and its yaw


def lift_cut(m, wedge_yaw):
    c, s = math.cos(math.radians(-wedge_yaw)), math.sin(math.radians(-wedge_yaw))
    x, y = LIFT["x"] * c - LIFT["y"] * s, LIFT["x"] * s + LIFT["y"] * c
    w = LIFT["wall"] / 2.0
    n = m.cut_box(x, y, LIFT["yaw"] - wedge_yaw, -LIFT["half"] + w, LIFT["half"] - w, -LIFT["front"], LIFT["back"] - w)
    assert n > 0, (m.name, "the lift's shaft does not touch it")
    return m


def ground_lift():
    m = ground(LIFT_GROUND[0])
    m.name = "cp_snow_ground_lift"
    return lift_cut(m, LIFT_GROUND[1])


def mountains_lift():
    m = mountains(LIFT_MOUNTAINS[0])
    m.name = "cp_mountains_lift"
    return lift_cut(m, LIFT_MOUNTAINS[1])


MODELS = {
    "cp_igloo": igloo,
    "cp_snow_ground_lift": ground_lift, "cp_mountains_lift": mountains_lift,
    "cp_pine": pine,
    "cp_snow_ground_1": lambda: ground(1), "cp_snow_ground_2": lambda: ground(2), "cp_snow_ground_3": lambda: ground(3),
    "cp_mountains_1": lambda: mountains(1), "cp_mountains_2": lambda: mountains(2), "cp_mountains_3": lambda: mountains(3),
    "cp_ice_bar": ice_bar, "cp_fire_pit": fire_pit, "cp_hot_tub": hot_tub, "cp_snowflake_orn": snowflake,
    "cp_ice_crystals": ice_crystals,
}

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    only = sys.argv[2:] or list(MODELS)
    for name in only:
        mm = MODELS[name]()
        v, t = mm.counts()
        lo, hi = mm.bounds()
        print("%-18s v %6d t %6d  min %s max %s" % (name, v, t, np.round(lo, 2), np.round(hi, 2)))
        mm.write_glb("%s/%s.glb" % (out, name))
