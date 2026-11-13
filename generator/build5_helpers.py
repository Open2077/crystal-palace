# build5 helpers (exec'd inside build5.py after the base helpers): flat glass roofs and their beams, TV poles,
# sector plates, glass tubes. Every flat panel uses pitch -90: Rx(-90) maps local (x, y, z) -> (x, z, -y), so a
# wall module's height (local z) becomes its depth along +y' and its face turns down (seen from below).
GLASS_ROOF = dict(GLASS)       # Arasaka glass, 3 x 6 m module, used flat
TV_FRAME = {"path": B + "decoration\\advertising\\frames\\advertising_lifted\\advertising_lifted_a_horizontal.mesh",
            "min": (-2.619, -0.121, -0.001), "max": (2.621, 0.12, 3.04)}
TV_SCREEN = {"path": B + "decoration\\advertising\\frames\\advertising_lifted\\advertising_lifted_a_horizontal_screen_16x9.mesh",
             "min": (-2.533, -0.018, 0.085), "max": (2.533, 0.018, 2.954)}
TV_FRAME_V = {"path": B + "decoration\\advertising\\frames\\advertising_lifted\\advertising_lifted_a_vertical.mesh",
              "min": (-0.819, -0.123, -0.002), "max": (0.818, 0.124, 2.817)}
TV_SCREEN_V = {"path": B + "decoration\\advertising\\frames\\advertising_lifted\\advertising_lifted_a_vertical_screen_9x16.mesh",
               "min": (-0.759, -0.017, 0.078), "max": (0.753, 0.018, 2.73)}
TV_COUNT = [0]
PLATE_APP = "neon_blue"


def _rot(vx, vy, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (vx * c - vy * s, vx * s + vy * c)


def flat_glass(cx, cy, z, psi, lu, lv, name="glass roof"):
    """A glass module laid flat, centred on (cx, cy), its glass mid-plane at z: lu along (cos psi, sin psi),
    lv along (-sin psi, cos psi)."""
    sx, sz = lu / 3.0, lv / 6.0
    ox, oy = _rot(-1.5 * sx, 3.0 * sz, psi)        # local centre (x' = -1.5 sx, y' = 3 sz) after the yaw
    return p.mesh(GLASS_ROOF["path"], (cx - ox, cy - oy, z + 0.175), yaw=psi, pitch=-90.0, scale=(sx, 1.0, sz), name=name)


def flat_beam(x, y, z_top, psi, length, width=0.36, depth=0.6, app="default", name="roof beam"):
    """An Arasaka column laid flat from (x, y) along (-sin psi, cos psi) for `length`, its top at z_top."""
    sx, sy, sz = width / 1.04, depth / 2.0, length / 4.001
    return p.mesh(PILASTER["path"], (x, y, z_top - depth / 2.0), yaw=psi, pitch=-90.0, scale=(sx, sy, sz), app=app, name=name)


def roof_rect(x0, y0, x1, y1, z, panel=6.0, beams=True, collision=True, holes=(), name="glass roof"):
    """A flat glass roof over x0..x1 x y0..y1 at z, in panels about `panel` metres, with beams between rows of panels
    along x and an invisible 1 m collision slab above. holes: (hx0, hy0, hx1, hy1) left open."""
    nx, ny = max(1, int(math.ceil((x1 - x0) / panel))), max(1, int(math.ceil((y1 - y0) / panel)))
    dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            cx, cy = x0 + dx * (i + 0.5), y0 + dy * (j + 0.5)
            if any(hx0 - 0.01 <= cx <= hx1 + 0.01 and hy0 - 0.01 <= cy <= hy1 + 0.01 for hx0, hy0, hx1, hy1 in holes):
                continue
            flat_glass(cx, cy, z, 0.0, dx + 0.02, dy + 0.02, name=name)
    if beams:
        for j in range(ny + 1):
            yb = y0 + dy * j
            flat_beam(x0, yb, z - 0.25, -90.0, x1 - x0, name=name + " beam")
    if collision:
        if holes:  # four slabs around the (single) hole
            hx0, hy0, hx1, hy1 = holes[0]
            for (a0, b0, a1, b1) in ((x0, y0, x1, hy0), (x0, hy1, x1, y1), (x0, hy0, hx0, hy1), (hx1, hy0, x1, hy1)):
                if a1 - a0 > 0.05 and b1 - b0 > 0.05:
                    p.box(((a0 + a1) / 2, (b0 + b1) / 2, z + 0.6), (a1 - a0, b1 - b0, 1.0), name=name + " collision")
        else:
            p.box(((x0 + x1) / 2, (y0 + y1) / 2, z + 0.6), (x1 - x0, y1 - y0, 1.0), name=name + " collision")


def roof_polar(a0, a1, z, rows, r_beam_in=None, r_beam_out=None, beams=True, name="glass roof"):
    """Flat glass over the ring stretch a0..a1 (one panel per 1.5-degree segment and radial row) at z, with a beam
    across the ring at every segment boundary. Collision comes from the shell's lid."""
    for (s0, s1) in segs(a0, a1):
        m = (s0 + s1) / 2.0
        for i in range(len(rows) - 1):
            r_lo, r_hi = rows[i], rows[i + 1]
            ln = chord(r_hi, s1 - s0) + 0.08
            cx, cy = P(m, (r_lo + r_hi) / 2.0)
            flat_glass(cx, cy, z, m + 90.0, ln, (r_hi - r_lo) + 0.06, name=name)
    if beams:
        rin, rout = r_beam_in or rows[0], r_beam_out or rows[-1]
        for j in range(int(round((a1 - a0) / DT)) + 1):
            th = a0 + DT * j
            x, y = P(th, rout)
            flat_beam(x, y, z - 0.25, th + 90.0, rout - rin, name=name + " beam")


# r6: the street TV stand found all over Night City (e.g. Watson, -1396.0 1358.5 23.07): a base, a mount and a
# three-way frame, with three TV devices (tv_1.ent, the default street appearance) 120 degrees apart, tilted 10
# degrees down -- the same parts and the same relative transforms as the game's own stands.
TVS_DIR = B + "decoration\\misc\\various\\tv_stand\\"
TVS_PARTS = ("tv_stand_base", "tv_stand_mount", "tv_frame_a")
TVS_TV = "base\\gameplay\\devices\\home_appliances\\tv_sets\\tv_1.ent"
TVS_TV_APP = "tv_television_entropy_16x9"
# (local x, local y, z above the base, yaw relative to the stand, roll) -- measured from the Watson stand
TVS_SCREENS = ((-0.4860, 0.0275, 2.0311, 0.0, -10.0), (0.2390, -0.3903, 2.0311, 120.0, -10.0),
               (0.2342, 0.4359, 2.0311, -120.0, -10.0))


def tv_pole(x, y, F, yaw, h=None, scale=None, vertical=False, light_color=None, name="tv pole"):
    """Night City's street TV stand (three TVs playing the city's channels) standing at (x, y) on the floor F.
    yaw turns the whole stand; h, scale and vertical are ignored (kept for the r5 call sites)."""
    TV_COUNT[0] += 1
    k = TV_COUNT[0]
    for part in TVS_PARTS:
        p.mesh(TVS_DIR + part + ".mesh", (x, y, F), yaw=yaw, name=name + " " + part.replace("_", " "))
    for (lx, ly, lz, lyaw, roll) in TVS_SCREENS:
        ox, oy = _rot(lx, ly, yaw)
        p._element(name + " tv", {"Kind": 6, "Resource": TVS_TV, "Appearance": TVS_TV_APP, "ResourceExtension": ".ent"},
                   (x + ox, y + oy, F + lz), yaw=yaw + lyaw, roll=roll)
        p.count["entities"] += 1
    p.box((x, y, F + 1.45), (1.1, 0.75, 2.9), yaw=yaw, name=name + " collision")
    col = light_color or ((1.0, 0.25, 0.8), (0.25, 0.85, 1.0), (0.6, 0.35, 1.0), (1.0, 0.65, 0.25))[k % 4]
    p.light((x, y, F + 3.3), 420, 5.5, color=col, name=name + " glow")
    return (x, y)


def tv_pole_polar(th, r, F, face="in", **kw):
    """A TV pole at polar (th, r); face 'in' turns the front screen towards the glass (station core), 'cw'/'ccw'
    along the ring."""
    x, y = P(th, r)
    yaw = {"in": th + 90.0, "out": th - 90.0, "ccw": th + 180.0, "cw": th}[face]
    tv_pole(x, y, F, yaw, **kw)


def plate_text(text, x, y, z, yaw, scale=2.0, app=PLATE_APP, name="sector plate"):
    """Konpeki letters and digits standing in a line centred on (x, y), facing yaw (0 = +Y). Digits use the
    '0a'..'9a' meshes; '-' uses the dash."""
    step = 0.24 * scale
    n = len(text)
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        key = ch.lower() + ("a" if ch.isdigit() else "")
        if ch == "-":
            key = "dash"
        off = (i - (n - 1) / 2.0) * step
        ox, oy = _rot(-off, 0.0, yaw)   # letters read left to right for a viewer facing the plate
        p.mesh(LETTER % key, (x + ox, y + oy, z), yaw=yaw, scale=scale, app=app, name=name + " " + ch)


def plate_polar(text, th, r, z, facing="in", scale=2.0, app=PLATE_APP, name="sector plate"):
    """A sector plate on a wall at radius r, read from inside the room (facing 'in' = towards the glass)."""
    x, y = P(th, r)
    yaw = th + 90.0 if facing == "in" else th - 90.0
    plate_text(text, x, y, z, yaw, scale=scale, app=app, name=name)


def glass_tube(x0, x1, y_a, y_b, F, wall_h=3.6, name="gangway", folder_color="#8FD3FF", roof=True):
    """A straight glass corridor along y from y_a to y_b (any order) at walking level F, x0..x1: floor, glass walls,
    glass roof with beams, floor light strips, lights, collision (floor, walls via chord_wall, lid)."""
    ya, yb = min(y_a, y_b), max(y_a, y_b)
    L, w, xc = yb - ya, x1 - x0, (x0 + x1) / 2.0
    n = max(1, int(math.ceil(L / 6.0)))
    seg = L / n
    for k in range(n):
        cy = ya + seg * (k + 0.5)
        xy_put(A["AR_FLOOR"], xc, cy, F + 0.006 * (k % 2), scale=(w / 6.0 + 0.01, seg / 6.0 + 0.01, 1), app="mikoshi_white",
               anchor=(-3, -3, 0.003), name=name + " floor")
        strip_xy(x0 + 0.45 if k % 2 == 0 else x1 - 0.45, cy, F, name=name + " light strip")
    p.box((xc, (ya + yb) / 2.0, F - 0.5), (w + 0.4, L, 1.0), name=name + " floor collision")
    for x, fx in ((x0, 1.0), (x1, -1.0)):
        chord_wall((x, ya), (x, yb), F, [(GLASS_LONG, wall_h)], (fx, 0.0), name=name + " glass", coll_top=F + wall_h + 0.1)
    if roof:
        roof_rect(x0, ya, x1, yb, F + wall_h, panel=6.0, name=name + " roof")
    d = 4.0
    while d < L:
        p.light((xc, ya + d, F + wall_h - 0.6), 900, 10, color=(CYAN, VIOLET)[int(d) % 2], name=name + " light")
        d += 8.0


# r6c: the neokitsch bed is a bare frame (headboard and nightstands at its local +Y, the opening towards -Y): a mattress
# and a duvet go in it, turned round (their pillow end is their own -Y) and 0.2 m towards the foot.
MATTRESS = {"path": B + "decoration\\textiles\\bedding\\rich_mattress\\rich_mattress_a.mesh"}
DUVET = {"path": B + "decoration\\textiles\\bedding\\rich_mattress\\rich_mattress_a_duvet_a.mesh"}


def bed(th, r, z, yaw_local=0.0, lx=0.0, ly=0.0, duvet_app="neokitsch_a", name="bed"):
    """A made double bed at polar (th, r): frame, mattress, duvet. The head (+Y of the frame) turns with yaw_local
    like put(): 0 inwards, 90 CW, -90 CCW, 180 outwards."""
    put(A["BED_NK"], th, r, z, yaw_local=yaw_local, lx=lx, ly=ly, name=name)
    s, c = math.sin(math.radians(yaw_local)), math.cos(math.radians(yaw_local))
    mx, my = lx + 0.2 * s, ly - 0.2 * c            # the frame's local (0, -0.2) in put()'s (lx, ly)
    put(MATTRESS, th, r, z, yaw_local=yaw_local + 180.0, lx=mx, ly=my, name=name + " mattress")
    put(DUVET, th, r, z, yaw_local=yaw_local + 180.0, lx=mx, ly=my, app=duvet_app, name=name + " duvet")
