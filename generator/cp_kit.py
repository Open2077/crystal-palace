"""Crystal Palace building blocks on top of ncwe_builder: measured assets, floors, ceilings, wall runs,
window runs, pools, signage, light grids. Units: metres, Z up, floor of the main level at z = 3700."""
import math

from ncwe_builder import Project, quat  # noqa: F401  (re-exported for phase scripts)

B = "base\\environment\\"


def asset(path, mn, mx):
    return {"path": path, "min": mn, "max": mx}


ARA = B + "architecture\\common\\int\\int_mlt_jp_arasaka_a\\"
VILLA = B + "architecture\\westbrook\\north_oaks\\"
POOLK = B + "architecture\\common\\pool\\"
CAS = B + "architecture\\common\\int\\int_kts_casino_a\\"
A = {
    "AR_FLOOR": asset(ARA + "int_mlt_jp_arasaka_a_floor_a_l600.mesh", (-6, -6, -0.1), (0, 0, 0.003)),
    "AR_WALL": asset(ARA + "int_mlt_jp_arasaka_a_wall_a_l600.mesh", (-6.001, 0, 0), (0, 0.202, 4.001)),
    "AR_WALL2": asset(ARA + "int_mlt_jp_arasaka_a_wall_a_h200_l600.mesh", (-6, 0, -0.001), (0, 0.201, 2.001)),
    "VILLA_CEIL": asset(VILLA + "wbr_noa_villa_a_ceiling_l600_aa.mesh", (-6, -6, 0), (0, 0, 0.1)),
    "VILLA_WIN14": asset(VILLA + "wbr_noa_villa_a_gf_window_low_straight_up_l_l1400_aa.mesh", (-14, -0.005, -0.3), (0, 0.664, 8.285)),
    "PERIM12": asset(VILLA + "nkt_ext_wall_perimeter_a_w1200_h600.mesh", (-12.01, -0.21, -2), (0.01, 0.21, 4)),
    "POOL_FLOOR": asset(POOLK + "pool_a_floor_w300_l300_a.mesh", (-3, 0, 0), (0, 3, 0)),
    "POOL_WALL": asset(POOLK + "pool_a_wall_w300_h100_a.mesh", (-0.2, 0, 0), (-0.2, 3, 1)),
    "POOL_BORDER": asset(POOLK + "pool_a_wall_top_border_a.mesh", (-1.998, 0, -0.13), (-0.171, 3.002, 0.108)),
    "WATER": asset(B + "quests\\q113_arasaka_estate\\water_mesh_arasaka_estate_b.mesh", (-22.161, -34.281, 0), (22.161, 34.281, 0)),
    "SLOTS": asset(CAS + "int_kts_casino_a_slot_machine_gf_w150_h250_aa.mesh", (-1.5, 0.298, 0), (0, 0.609, 2.3)),
    "ROULETTE": asset(B + "decoration\\recreation\\games\\casino_table_roulette\\casino_table_roulette.mesh", (-1.577, -0.943, 0), (1.516, 0.672, 1.099)),
    "BLACKJACK": asset(B + "decoration\\recreation\\games\\dollhouse_casino_table_black_jack\\dollhouse_casino_table_blackjack_01_a.mesh", (-1.084, 0, 0), (1.084, 1.933, 0.807)),
    "CRAPS": asset(B + "decoration\\recreation\\games\\dollhouse_casino_table_craps\\dollhouse_casino_table_craps.mesh", (-1.035, -1.978, 0), (1.034, 1.978, 1.123)),
    "DECK_CHAIR": asset(B + "decoration\\furniture\\outdoor\\neokitsch_deck_chair\\neokitsch_deck_chair_a.mesh", (-0.329, -0.307, 0.005), (0.329, 1.629, 1.27)),
    "UMBRELLA": asset(B + "decoration\\furniture\\outdoor\\umbrella\\umbrella_a.mesh", (-1.456, -0.408, 0.002), (1.456, 3.021, 3.816)),
    "SOFA_NK": asset(B + "decoration\\furniture\\living_room\\neokitsch_sofa\\neokitsch_sofa_a.mesh", (-1.77, -0.416, -0.004), (1.773, 0.489, 0.953)),
    "SOFA_NK_B": asset(B + "decoration\\furniture\\living_room\\neokitsch_sofa\\neokitsch_sofa_b.mesh", (-1.77, -0.416, -0.004), (1.773, 0.489, 0.953)),
    "LOW_TABLE": asset(B + "decoration\\furniture\\living_room\\neokitsch_low_table\\neokitsch_low_table_a.mesh", (-0.714, -0.714, 0), (0.714, 0.714, 0.45)),
    "MARBLE_TABLE": asset(B + "decoration\\furniture\\living_room\\neokitsch_marble_table\\neokitsch_marble_table_a.mesh", (-3.77, -1.425, 0), (3.77, 1.425, 0.914)),
    "BED_NK": asset(B + "decoration\\furniture\\bedroom\\neokitsch_double_bed\\neokitsch_double_bed_a.mesh", (-1.975, -1.414, 0), (1.975, 1.414, 0.421)),
    "RAIN_SHOWER": asset(B + "decoration\\furniture\\bathroom\\neokitsh_shower\\neokitsch_rain_shower_a.mesh", (-1, 0, -0.046), (0, 1, 0)),
    "BAR": asset(B + "decoration\\furniture\\restaurant\\bar_counter_01\\bar_counter_01_a.mesh", (-0.084, 0, 0), (0.523, 2.003, 1.1)),
    "PLANTER": asset(B + "architecture\\pacifica\\coast_view\\mall\\int_ent_mall_planter_pot_h110_a.mesh", (-0.092, -0.092, 0), (1.922, 1.922, 1.102)),
    "DJ": asset(B + "decoration\\electronics\\audio\\kitsch_dj_set\\kitsch_dj_set_a.mesh", (-0.357, -0.162, 0), (0.469, 0.16, 0.148)),
    "PALM_C": asset(B + "vegetation\\palms\\canary_palm\\canary_palm.mesh", (-5.217, -5.13, -0.098), (5.002, 4.895, 12.896)),
    "PALM_F": asset(B + "vegetation\\palms\\fan_palm\\fan_palm_a.mesh", (-3.042, -2.957, -0.098), (2.986, 3.023, 17.345)),
}
LETTER_DIR = B + "decoration\\advertising\\signage\\konpeki_plaza_facade_logo\\konpeki_letters_%s.mesh"


def rot2(x, y, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return x * c - y * s, x * s + y * c


def _scale3(scale):
    return (scale, scale, scale) if isinstance(scale, (int, float)) else tuple(scale)


def place_anchor(p, a, local_pt, world_pt, yaw=0.0, scale=1.0, pitch=0.0, **kw):
    """Place asset a so that its local point (before scale) lands on world_pt. pitch only 0 or 180."""
    sx, sy, sz = _scale3(scale)
    lx, ly, lz = local_pt[0] * sx, local_pt[1] * sy, local_pt[2] * sz
    if pitch == 180:
        ly, lz = -ly, -lz
    rx, ry = rot2(lx, ly, yaw)
    pivot = (world_pt[0] - rx, world_pt[1] - ry, world_pt[2] - lz)
    return p.mesh(a["path"], pivot, yaw=yaw, pitch=pitch, scale=(sx, sy, sz), **kw)


# ------------------------------------------------------------------ floors and ceilings
def floor_tiles(p, x0, y0, x1, y1, z, scale=2, app="mikoshi_white", skip=None, name="floor"):
    """Arasaka floor tiles (6 m * scale) covering [x0,x1]x[y0,y1], walking surface at z."""
    a, t = A["AR_FLOOR"], 6.0 * scale
    nx, ny = int(round((x1 - x0) / t)), int(round((y1 - y0) / t))
    n = 0
    for i in range(nx):
        for j in range(ny):
            cx, cy = x0 + i * t, y0 + j * t
            if skip and skip(cx, cy, t):
                continue
            place_anchor(p, a, (0, 0, 0.003), (cx + t, cy + t, z), scale=(scale, scale, 1), app=app, name=name)
            n += 1
    return n


def ceiling_tiles(p, x0, y0, x1, y1, z, scale=2, style="villa", app="default", skip=None, name="ceiling"):
    """Ceiling whose underside is at z: villa ceiling panels, or Arasaka floor tiles turned over (style='dark')."""
    t = 6.0 * scale
    nx, ny = int(round((x1 - x0) / t)), int(round((y1 - y0) / t))
    for i in range(nx):
        for j in range(ny):
            cx, cy = x0 + i * t, y0 + j * t
            if skip and skip(cx, cy, t):
                continue
            if style == "villa":
                place_anchor(p, A["VILLA_CEIL"], (0, 0, 0), (cx + t, cy + t, z), scale=(scale, scale, 1), app=app, name=name)
            else:  # Arasaka floor upside down: its walking surface faces the room below
                place_anchor(p, A["AR_FLOOR"], (0, 0, 0.003), (cx + t, cy, z), scale=(scale, scale, 1), pitch=180,
                             app=app, name=name)


def floor_collision_rows(p, x0, y0, x1, y1, z, cell, hole, name="floor collision", thick=1.0):
    """Walkable floor boxes over a grid of cells, leaving out cells where hole(cx, cy) is true."""
    nx, ny = int(round((x1 - x0) / cell)), int(round((y1 - y0) / cell))
    for j in range(ny):
        cy = y0 + j * cell
        run = None
        for i in range(nx + 1):
            cx = x0 + i * cell
            solid = i < nx and not hole(cx, cy)
            if solid and run is None:
                run = cx
            if not solid and run is not None:
                p.box_minmax((run, cy, z - thick), (cx, cy + cell, z), name=name)
                run = None


# ------------------------------------------------------------------ walls
SIDES = {  # yaw, outward normal; anchor = the module's local (0, thickness, bottom) corner
    "north": (180.0, (0, 1)), "south": (0.0, (0, -1)), "west": (-90.0, (-1, 0)), "east": (90.0, (1, 0)),
}


def wall_run(p, side, line, a0, a1, z0, rows, app="default", openings=(), name="wall", collision=True,
             coll_top=None, inset=0.0):
    """Modules along one side of a room. side: which side of the room the wall is on ('north' = the wall
    at y=line with the room to its south). rows: [(asset, height)] bottom to top; each module is scaled
    to span exactly its row. openings: [(b0, b1, top)] where modules inside [b0,b1] are left out below
    z=top. The face points into the room and sits `inset` metres inside the line; the thickness lies
    towards the line (inset 0.22 lets two rooms put their own walls back to back on a shared line)."""
    yaw, out = SIDES[side]
    face = line - inset * (out[0] if out[0] else out[1])
    z = z0
    for a, h in rows:
        mlen = -a["min"][0]
        thick = a["max"][1]
        n = max(1, int(round((a1 - a0) / mlen)))
        sx = (a1 - a0) / (n * mlen)
        sz = h / (a["max"][2] - a["min"][2])
        for k in range(n):
            s0, s1 = a0 + k * mlen * sx, a0 + (k + 1) * mlen * sx
            if any(s0 >= b0 - 0.01 and s1 <= b1 + 0.01 and z < top - 0.01 for b0, b1, top in openings):
                continue
            if side == "north":
                world = (s0, face, z)
            elif side == "south":
                world = (s1, face, z)
            elif side == "west":
                world = (face, s0, z)
            else:
                world = (face, s1, z)
            place_anchor(p, a, (0, thick, a["min"][2]), world, yaw=yaw, scale=(sx, 1, sz), app=app, name=name)
        z += h
    if collision:
        top = coll_top if coll_top is not None else z
        wall_collision(p, side, face, a0, a1, z0, top, openings, name=name + " collision")
    return z


def module_spans(a0, a1, mlen):
    """The [s0, s1] spans wall_run uses for modules of length mlen between a0 and a1."""
    n = max(1, int(round((a1 - a0) / mlen)))
    step = (a1 - a0) / n
    return [(a0 + k * step, a0 + (k + 1) * step) for k in range(n)]


def wall_collision(p, side, line, a0, a1, z0, z1, openings=(), name="wall collision", thick=0.3,
                   preset="World Static"):
    _, out = SIDES[side]
    ops = sorted((max(a0, b0), min(a1, b1), top) for b0, b1, top in openings if b1 > a0 and b0 < a1)
    spans, cur = [], a0
    for b0, b1, top in ops:
        if b0 > cur:
            spans.append((cur, b0, z0))
        if top < z1:
            spans.append((b0, b1, top))  # lintel above the opening
        cur = max(cur, b1)
    if cur < a1:
        spans.append((cur, a1, z0))
    for s0, s1, zb in spans:
        if out[1] != 0:  # wall along x
            yc = line + out[1] * thick / 2
            p.box_minmax((s0, yc - thick / 2, zb), (s1, yc + thick / 2, z1), name=name, preset=preset)
        else:
            xc = line + out[0] * thick / 2
            p.box_minmax((xc - thick / 2, s0, zb), (xc + thick / 2, s1, z1), name=name, preset=preset)


# ------------------------------------------------------------------ pools
POOL_WALL_FACE = 1  # +1: the pool wall plane shows its +X side; -1: its -X side (flip if walls look missing)


def pool(p, x0, y0, x1, y1, deck_z=3700.0, depth=1.2, tile=6.0, water_drop=0.12, coping_sides="nsew",
         light_color=(0.35, 0.78, 1.0), light_every=9.0, light_intensity=700, name="pool"):
    """A tiled basin [x0,x1]x[y0,y1] sunk below deck_z: floor, walls, coping on the given sides, water,
    underwater lights, a floor collision at the bottom (wade, depth m) and side boxes up to the deck."""
    s = tile / 3.0
    bottom = deck_z - depth
    nx, ny = int(round((x1 - x0) / tile)), int(round((y1 - y0) / tile))
    for i in range(nx):
        for j in range(ny):
            cx, cy = x0 + i * tile, y0 + j * tile
            place_anchor(p, A["POOL_FLOOR"], (0, 0, 0), (cx + tile, cy, bottom), scale=(s, s, 1), name=name + " floor")
    edges = {  # side: (inward normal, edge line, span start, span end, along-axis)
        "w": ((1, 0), x0, y0, y1), "e": ((-1, 0), x1, y0, y1),
        "s": ((0, 1), y0, x0, x1), "n": ((0, -1), y1, x0, x1),
    }
    for side, (nrm, line, a0, a1) in edges.items():
        yaw_in = math.degrees(math.atan2(nrm[1], nrm[0]))
        wall_yaw = yaw_in if POOL_WALL_FACE == 1 else yaw_in + 180.0
        n = int(round((a1 - a0) / tile))
        for k in range(n):
            s0 = a0 + k * tile
            # local point (-0.2, 0, 0) is the plane's start; along local +Y the segment runs tile metres
            along = rot2(0, 1, wall_yaw)
            start = (line, s0) if side in "we" else (s0, line)
            # local +Y may run either way along the edge: start from whichever end it points away from
            if (side in "we" and along[1] < 0) or (side in "sn" and along[0] < 0):
                start = (line, s0 + tile) if side in "we" else (s0 + tile, line)
            place_anchor(p, A["POOL_WALL"], (-0.2, 0, 0), (start[0], start[1], bottom), yaw=wall_yaw,
                         scale=(1, s, depth), name=name + " wall")
            if side in coping_sides:
                along_c = rot2(0, 1, yaw_in)
                cstart = (line, s0) if side in "we" else (s0, line)
                if (side in "we" and along_c[1] < 0) or (side in "sn" and along_c[0] < 0):
                    cstart = (line, s0 + tile) if side in "we" else (s0 + tile, line)
                # the coping's inner lip (local x -0.171) sits on the edge, its body on the deck
                place_anchor(p, A["POOL_BORDER"], (-0.171, 0, 0.108), (cstart[0], cstart[1], deck_z + 0.02),
                             yaw=yaw_in, scale=(1, s, 1), name=name + " coping")
    # water
    w, l = x1 - x0, y1 - y0
    p.mesh(A["WATER"]["path"], ((x0 + x1) / 2, (y0 + y1) / 2, deck_z - water_drop),
           scale=(w / 44.322, l / 68.563, 1), name=name + " water")
    # collision: the bottom you wade on, and the basin sides
    p.box_minmax((x0, y0, bottom - 0.5), (x1, y1, bottom), name=name + " bottom collision")
    for (bx0, by0, bx1, by1) in ((x0 - 0.3, y0, x0, y1), (x1, y0, x1 + 0.3, y1),
                                  (x0, y0 - 0.3, x1, y0), (x0, y1, x1, y1 + 0.3)):
        p.box_minmax((bx0, by0, bottom - 0.5), (bx1, by1, deck_z), name=name + " side collision")
    # underwater lights along the long axis
    if light_every:
        long_x = w >= l
        count = max(1, int((w if long_x else l) // light_every))
        for k in range(count):
            f = (k + 0.5) / count
            pos = (x0 + f * w, (y0 + y1) / 2, bottom + 0.35) if long_x else ((x0 + x1) / 2, y0 + f * l, bottom + 0.35)
            p.light(pos, light_intensity, min(10.0, max(w, l) / count + 4), color=light_color, name=name + " light")


# ------------------------------------------------------------------ signage
LETTER_W = {}  # filled lazily: width of each konpeki letter mesh (local x)


def sign(p, text, origin, direction, yaw, scale=12.0, gap=0.25, app="silver", widths=None, name="sign"):
    """Konpeki facade letters spelling text, starting at origin and advancing along direction (unit xy).
    widths: dict letter -> local width (m, before scale); default 0.19."""
    x, y, z = origin
    for ch in text:
        if ch == " ":
            x += direction[0] * 0.16 * scale
            y += direction[1] * 0.16 * scale
            continue
        wdt = (widths or {}).get(ch.lower(), 0.19) * scale
        cx, cy = x + direction[0] * wdt / 2, y + direction[1] * wdt / 2
        p.mesh(LETTER_DIR % ch.lower(), (cx, cy, z), yaw=yaw, scale=scale, app=app, name=name + " " + ch)
        x += direction[0] * (wdt + gap)
        y += direction[1] * (wdt + gap)


def light_grid(p, x0, y0, x1, y1, z, nx, ny, intensity, radius, temp=None, color=None, name="light"):
    for i in range(nx):
        for j in range(ny):
            p.light((x0 + (i + 0.5) * (x1 - x0) / nx, y0 + (j + 0.5) * (y1 - y0) / ny, z), intensity, radius,
                    temp=temp, color=color, name=name)
