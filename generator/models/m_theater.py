"""m_theater (r30): THE HOLO OPERA HOUSE -- a grand old-world opera house for a 30 m hologram, north of the palace's
core above the Penthouse bridges (build30_theater.py places it; th_geom.py holds every dimension).

  python3 m_theater.py <out dir> [--preview <png dir>] [--only key,key]

The owner (2026-11-28): "i need to build a area where a giant richard knight size hologram can walk/dance around
comfortably that is like a theater area with giant rowes and levels and balconys for seating like you would see in
the old days i want a stage where the hologram can dance" -- and: "the hologram is 30m tall".

Every model is in the theater frame (th_geom): origin the auditorium's centre on the foyer's floor, +y towards the
stage. Pivot "original": each is placed at the frame's origin with yaw 0.

  cp_th_seats_stalls_a/b  the stalls' seats (red velvet, a gilded roll on every back, dark wood standards), on level
                          rows round the stage on a shallow cone, radial and cross aisles
  cp_th_seats_tiers_a/b   the balcony tiers' seats, turned a little towards the stage
  cp_th_tiers             four horseshoe balcony tiers: carpeted rows and corridors, aisle stairs, parapets with
                          gilded ornament and velvet tops, fascias, soffits, a little lamp every 4 m, the boxes beside
                          the stage at each tier's two ends
  cp_th_hall              the round wall (red damask, gilded rails and cornice, doors), the stalls' raked floor, the
                          painted ceiling with its gilded ribs, the oculus and the cove's light line
  cp_th_proscenium        the proscenium wall, its gilded frame, the crest and garlands, the reveal
  cp_th_curtains          the red velvet house curtain drawn and tied back, the swagged valance, fringe and tassels
  cp_th_stage             the stage (boards, the apron's arc, its panelled front, footlights, steps), the stage house
                          inside (black walls, borders and legs, the starfield cyclorama, fly bars and lanterns)
  cp_th_foyer             the foyer (marble floor, gilded pilasters, windows, the coffered ceiling, columns, doors),
                          the two stair towers (square spirals to every tier) and the passages to the tiers
  cp_th_exterior          podium, portico with eight columns, facades with lit windows, the block, the copper dome
                          and lantern, the stage house and its roof, the lit underside
Deterministic.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh  # noqa: E402
from kit29 import beam, lathe, quad, tube  # noqa: E402
import th_geom as G  # noqa: E402
import th_tex  # noqa: E402

# ------------------------------------------------------------------------------------------------------ materials
VELVET = Material("th_velvet", (0.36, 0.012, 0.025), rough=0.92)
VELVET_C = Material("th_curtain_velvet", (0.42, 0.014, 0.03), rough=0.88, double=True)
GOLD = Material("th_gold", (1.0, 0.74, 0.33), rough=0.3, metal=1.0)
GOLD_D = Material("th_gold_dark", (0.75, 0.52, 0.2), rough=0.45, metal=1.0)
WOOD = Material("th_wood_dark", (0.11, 0.05, 0.028), rough=0.4)
CREAM = Material("th_cream", (0.86, 0.80, 0.68), rough=0.55)
CREAM_D = Material("th_cream_shade", (0.62, 0.56, 0.46), rough=0.6)
BLACK = Material("th_black_velvet", (0.012, 0.012, 0.014), rough=0.95, double=True)
BLACKW = Material("th_black_wall", (0.025, 0.025, 0.03), rough=0.9)
IRON = Material("th_iron", (0.05, 0.05, 0.055), rough=0.5, metal=0.8)
LAMP = Material("th_lamp_glow", (1.0, 0.86, 0.6), rough=0.4, emissive=(1.0, 0.78, 0.48))
LED = Material("th_cove_glow", (1.0, 0.82, 0.55), rough=0.4, emissive=(1.0, 0.72, 0.4))
FOOT = Material("th_footlight_glow", (1.0, 0.9, 0.7), rough=0.4, emissive=(1.0, 0.85, 0.6))
WINDOW = Material("th_window_glow", (0.95, 0.72, 0.42), rough=0.3, emissive=(0.85, 0.55, 0.25))
UNDER_GLOW = Material("th_underside_glow", (0.8, 0.86, 1.0), rough=0.4, emissive=(0.55, 0.62, 0.85))
COPPER = Material("th_copper_green", (0.28, 0.52, 0.44), rough=0.55, metal=0.4)
GLASS = Material("th_window_glass", (0.75, 0.82, 0.9), rough=0.05, alpha=0.3)
MARBLE_W = Material("th_marble_white", (0.9, 0.87, 0.8), rough=0.25)
MARBLE_G = Material("th_marble_green", (0.1, 0.2, 0.16), rough=0.2)


def tex_mat(name, key, rough=0.6, metal=0.0, emissive=None, double=False, emissive_map=False):
    return Material(name, (1.0, 1.0, 1.0), rough=rough, metal=metal, emissive=emissive, double=double,
                    texture=th_tex.ALL[key](), emissive_map=emissive_map)


DAMASK = tex_mat("th_damask", "damask", rough=0.85)
ORN_PAR = tex_mat("th_parapet_ornament", "ornament_parapet", rough=0.45, metal=0.2)
ORN_FAS = tex_mat("th_fascia_ornament", "ornament_fascia", rough=0.45, metal=0.2)
CEILING = tex_mat("th_ceiling_paint", "ceiling", rough=0.7)
PLANKS = tex_mat("th_stage_planks", "planks", rough=0.55)
MARBLE = tex_mat("th_marble_floor", "marble", rough=0.18)
ASHLAR = tex_mat("th_ashlar", "ashlar", rough=0.7)
RUSTIC = tex_mat("th_rustic", "rustic", rough=0.8)
STARS = tex_mat("th_starfield", "starfield", rough=0.9, emissive=(1.0, 1.0, 1.0), double=True, emissive_map=True)
CARPET = tex_mat("th_carpet", "carpet", rough=0.95)
COFFERS = tex_mat("th_coffers", "coffers", rough=0.6)
PANEL = tex_mat("th_wood_panel", "wood_panel", rough=0.4)


# ------------------------------------------------------------------------------------------------------ helpers
def _np(p):
    return np.asarray(p, dtype=np.float64)


def obox(mesh, mat, c, ex, ey, half, smooth=False):
    """An oriented box: centre c, axes ex, ey (ez = ex x ey), half sizes; CCW from outside."""
    c, ex, ey = _np(c), _np(ex), _np(ey)
    ez = np.cross(ex, ey)
    hx, hy, hz = half
    corners = [c + sx * hx * ex + sy * hy * ey + sz * hz * ez for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    if smooth:
        nrm = [sx * ex + sy * ey + sz * ez for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        tri = []
        for a, b, cc, d in faces:
            tri += [(a, b, cc), (a, cc, d)]
        mesh.add(mat, corners, nrm, tri)
        return
    for a, b, cc, d in faces:
        quad(mesh, mat, corners[a], corners[b], corners[cc], corners[d])


def abox(mesh, mat, x0, x1, y0, y1, z0, z1, smooth=False):
    """An axis-aligned box from its extents."""
    obox(mesh, mat, ((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0), (1, 0, 0), (0, 1, 0),
         (abs(x1 - x0) / 2.0, abs(y1 - y0) / 2.0, abs(z1 - z0) / 2.0), smooth=smooth)


def cells_quad(mesh, mat, p00, p10, p11, p01, nu, nv, normal=None):
    """A flat (or bilinear) patch p00..p01 split into nu x nv cells, each its own UV 0..1 (textures tile by cell).
    CCW seen from its normal: cross(p10 - p00, p01 - p00)."""
    p00, p10, p11, p01 = _np(p00), _np(p10), _np(p11), _np(p01)
    n = normal if normal is not None else np.cross(p10 - p00, p01 - p00)
    n = _np(n) / (np.linalg.norm(n) or 1.0)
    pos, nrm, uv, tri = [], [], [], []

    def at(u, v):
        return (1 - u) * (1 - v) * p00 + u * (1 - v) * p10 + u * v * p11 + (1 - u) * v * p01
    for i in range(nu):
        for j in range(nv):
            u0, u1, v0, v1 = i / nu, (i + 1) / nu, j / nv, (j + 1) / nv
            k = len(pos)
            pos += [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]
            nrm += [n] * 4
            uv += [(0, 1), (1, 1), (1, 0), (0, 0)]
            tri += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    mesh.add(mat, pos, nrm, tri, uv=uv)


def lathe_cells(mesh, mat, p0, p1, a0, a1, tile_u, tile_v=None, center=(0, 0, 0), min_n=1, n_total=None):
    """One profile segment p0 -> p1 ((r, z), the lathe's convention: its outside on the right of travel) swept from a0
    to a1 degrees, textured in tiles about tile_u long round the arc (and tile_v along the profile, or one tile), each
    tile's UV 0..1 (u round, v from p0 to p1). n_total: the sweep's subdivisions (a multiple of the tile count) -- r30:
    strips of one lathe share them, or their edges part in slits between the chords."""
    (r0, z0), (r1, z1) = p0, p1
    dr, dz = r1 - r0, z1 - z0
    L = math.hypot(dr, dz)
    if L < 1e-9:
        return
    pn = (dz / L, -dr / L)
    rm = max((r0 + r1) / 2.0, 0.05)
    nt = max(min_n, int(math.ceil(math.radians(abs(a1 - a0)) * rm / tile_u - 1e-9)))
    if n_total is not None:
        nt = max(1, min(nt, n_total))
        while n_total % nt:
            nt -= 1
        sub = n_total // nt
    else:
        sub = 1
    nv = 1 if tile_v is None else max(1, int(round(L / tile_v)))
    cx, cy, cz = center
    pos, nrm, uv, tri = [], [], [], []
    for i in range(nt):
        for j in range(nv):
            sa, sb = j / nv, (j + 1) / nv
            ra, za = r0 + dr * sa, z0 + dz * sa
            rb, zb = r0 + dr * sb, z0 + dz * sb
            k0 = len(pos)
            for q in range(sub + 1):
                t = math.radians(a0 + (a1 - a0) * (i * sub + q) / (nt * sub))
                c, s_ = math.cos(t), math.sin(t)
                pos += [(cx + ra * c, cy + ra * s_, cz + za), (cx + rb * c, cy + rb * s_, cz + zb)]
                nrm += [(pn[0] * c, pn[0] * s_, pn[1])] * 2
                uv += [(q / sub, 0.0), (q / sub, 1.0)]
            for q in range(sub):
                a, b, c2, d = k0 + 2 * q, k0 + 2 * (q + 1), k0 + 2 * (q + 1) + 1, k0 + 2 * q + 1
                tri += [(a, b, c2), (a, c2, d)]
    if a1 < a0:
        tri = [(a, c, b) for a, b, c in tri]
    mesh.add(mat, pos, nrm, tri, uv=uv)


def lathe_strips(mesh, profile_mats, a0, a1, step=2.0, center=(0, 0, 0)):
    """A hard-edged lathe whose profile segments carry their own materials: profile_mats = [((r, z), mat), ...] where
    each point's material is that of the segment from it to the next (the last point's is ignored); a material may be
    (mat, tile_u, tile_v) for a textured segment. Every segment shares the same subdivisions round the sweep."""
    n = max(1, int(math.ceil(abs(a1 - a0) / step - 1e-9)))
    tiles = []
    for j in range(len(profile_mats) - 1):
        (pa, m), (pb, _) = profile_mats[j], profile_mats[j + 1]
        if isinstance(m, tuple):
            rm = max((pa[0] + pb[0]) / 2.0, 0.05)
            tiles.append(max(1, int(math.ceil(math.radians(abs(a1 - a0)) * rm / m[1] - 1e-9))))
    if tiles:
        nt = max(tiles)
        n = nt * int(math.ceil(n / nt))
    for j in range(len(profile_mats) - 1):
        (pa, m), (pb, _) = profile_mats[j], profile_mats[j + 1]
        if m is None or math.hypot(pb[0] - pa[0], pb[1] - pa[1]) < 1e-9:
            continue
        if isinstance(m, tuple):
            lathe_cells(mesh, m[0], pa, pb, a0, a1, m[1], m[2], center=center, n_total=n)
        else:
            lathe(mesh, m, [pa, pb], n=n, a0=a0, a1=a1, center=center)


def ear_clip(poly):
    """Triangles (index triples, anticlockwise) of a simple polygon given anticlockwise in 2D."""
    idx = list(range(len(poly)))
    out = []

    def area2(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def inside(p, a, b, c):
        return area2(a, b, p) >= -1e-12 and area2(b, c, p) >= -1e-12 and area2(c, a, p) >= -1e-12
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = poly[i0], poly[i1], poly[i2]
            if area2(a, b, c) <= 1e-12:
                continue
            if any(inside(poly[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                continue
            out.append((i0, i1, i2))
            idx.pop(k)
            break
        else:
            break
    if len(idx) == 3:
        out.append(tuple(idx))
    return out


def poly_area(poly):
    return 0.5 * sum(poly[k][0] * poly[(k + 1) % len(poly)][1] - poly[(k + 1) % len(poly)][0] * poly[k][1]
                     for k in range(len(poly)))


def flat_poly(mesh, mat, poly, z, up=True):
    """A horizontal polygon (2D points, any orientation) at height z facing up (or down)."""
    pts = list(poly)
    if poly_area(pts) < 0:
        pts = pts[::-1]
    tris = ear_clip(pts)
    pos = [(x, y, z) for x, y in pts]
    if not up:
        tris = [(a, c, b) for a, b, c in tris]
    mesh.add(mat, pos, [(0, 0, 1.0 if up else -1.0)] * len(pos), tris)


def vert_poly(mesh, mat, pts3, normal):
    """A planar polygon in 3D (points in order) facing `normal` (fan-free: ear clipping in its own plane)."""
    P = [_np(p) for p in pts3]
    n = _np(normal) / np.linalg.norm(normal)
    a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(n, a)
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    p2 = [(float(np.dot(p, u)), float(np.dot(p, v))) for p in P]
    order = list(range(len(P)))
    if poly_area(p2) < 0:
        order = order[::-1]
    p2o = [p2[k] for k in order]
    tris = [(order[a_], order[b_], order[c_]) for a_, b_, c_ in ear_clip(p2o)]
    mesh.add(mat, P, [n] * len(P), tris)


def mirror_x_into(dst, src):
    """dst += src mirrored in x = 0 (positions and normals x negated, triangles turned to stay outward)."""
    for mname, (P_, N_, U_, T_, _) in src.parts.items():
        P = np.concatenate(P_) * np.array([-1.0, 1.0, 1.0])
        N = np.concatenate(N_) * np.array([-1.0, 1.0, 1.0])
        T = np.concatenate(T_)[:, ::-1]
        dst.add(src.mats[mname], P, N, T, uv=np.concatenate(U_))


def merge_into(dst, src):
    for mname, (P_, N_, U_, T_, _) in src.parts.items():
        dst.add(src.mats[mname], np.concatenate(P_), np.concatenate(N_), np.concatenate(T_), uv=np.concatenate(U_))


def wall_cells(mesh, mat, a, b, z0, z1, tile, face_left=True, tile_v=None):
    """A vertical wall from a to b (2D) between z0 and z1, in cells (UV per cell), facing left of a->b (or right)."""
    a, b = _np(a), _np(b)
    L = float(np.linalg.norm(b - a))
    if L < 1e-6 or z1 - z0 < 1e-6:
        return
    nu = max(1, int(round(L / tile)))
    nv = max(1, int(round((z1 - z0) / (tile_v or tile))))
    p00, p10 = (a[0], a[1], z0), (b[0], b[1], z0)
    p11, p01 = (b[0], b[1], z1), (a[0], a[1], z1)
    if face_left:       # left of a->b: normal = z x d ... cross(p10-p00, p01-p00) = d x z = right; so swap
        cells_quad(mesh, mat, p10, p00, p01, p11, nu, nv)
    else:
        cells_quad(mesh, mat, p00, p10, p11, p01, nu, nv)


def floor_cells(mesh, mat, x0, x1, y0, y1, z, tile, up=True):
    nu = max(1, int(round((x1 - x0) / tile)))
    nv = max(1, int(round((y1 - y0) / tile)))
    if up:
        cells_quad(mesh, mat, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), nu, nv)
    else:
        cells_quad(mesh, mat, (x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z), nu, nv)


# ------------------------------------------------------------------------------------------------------ seats
def _seat_template():
    """One theatre seat in its own frame: origin its front edge's middle on the floor, +y forwards (to the stage).
    {material: (P, N, T)} plus the right-hand standard (added to a run's last seat)."""
    parts = {}

    def take(mat, fn):
        m = Mesh("t")
        fn(m)
        P_, N_, U_, T_, _ = m.parts[mat.name]
        P, N, T = np.concatenate(P_), np.concatenate(N_), np.concatenate(T_)
        if mat.name in parts:
            P0, N0, T0 = parts[mat.name]
            parts[mat.name] = (np.vstack([P0, P]), np.vstack([N0, N]), np.vstack([T0, T + len(P0)]))
        else:
            parts[mat.name] = (P, N, T)
    s, c = math.sin(math.radians(8.0)), math.cos(math.radians(8.0))
    ex, ey, ez = (1.0, 0.0, 0.0), (0.0, c, s), (0.0, -s, c)
    bot = np.array([0.0, -0.56, 0.48])
    take(VELVET, lambda m: obox(m, VELVET, (0.0, -0.25, 0.455), (1, 0, 0), (0, 1, 0), (0.24, 0.23, 0.055), smooth=True))
    take(VELVET, lambda m: obox(m, VELVET, bot + 0.31 * np.array(ez), ex, ey, (0.245, 0.045, 0.31), smooth=True))
    take(GOLD, lambda m: obox(m, GOLD, bot + 0.64 * np.array(ez), ex, ey, (0.25, 0.055, 0.03), smooth=True))
    take(WOOD, lambda m: obox(m, WOOD, (-0.28, -0.32, 0.34), (1, 0, 0), (0, 1, 0), (0.025, 0.28, 0.34)))
    right = Mesh("r")
    obox(right, WOOD, (0.28, -0.32, 0.34), (1, 0, 0), (0, 1, 0), (0.025, 0.28, 0.34))
    P_, N_, U_, T_, _ = right.parts[WOOD.name]
    return parts, (np.concatenate(P_), np.concatenate(N_), np.concatenate(T_))


SEAT_TPL = None


def seats_mesh(name, seats):
    """All the given seats (th_geom's dicts) in one mesh."""
    global SEAT_TPL
    if SEAT_TPL is None:
        SEAT_TPL = _seat_template()
    tpl, right = SEAT_TPL
    m = Mesh(name)
    mats = {VELVET.name: VELVET, GOLD.name: GOLD, WOOD.name: WOOD}
    acc = {k: ([], [], [], 0) for k in tpl}
    for st in seats:
        yw = math.radians(st["yaw"])
        R = np.array([[math.cos(yw), -math.sin(yw), 0.0], [math.sin(yw), math.cos(yw), 0.0], [0.0, 0.0, 1.0]])
        off = np.array([st["x"], st["y"], st["z"]])
        items = list(tpl.items())
        if st.get("last"):
            items = items + [(WOOD.name + "#r", right)]
        for key, (P, N, T) in items:
            k = key.split("#")[0]
            Ps, Ns, Ts, nv = acc[k]
            Ps.append(P @ R.T + off)
            Ns.append(N @ R.T)
            Ts.append(T + nv)
            acc[k] = (Ps, Ns, Ts, nv + len(P))
    for k, (Ps, Ns, Ts, nv) in acc.items():
        if Ps:
            m.add(mats[k], np.vstack(Ps), np.vstack(Ns), np.vstack(Ts))
    return m


def seat_meshes():
    """The four seat meshes: the stalls in two halves (west, east), the tiers in two (1-2, 3-4)."""
    st = G.stall_seats()
    ti = G.tier_seats() + G.box_seats()          # the boxes' seats with their tiers
    out = {
        "cp_th_seats_stalls_a": seats_mesh("cp_th_seats_stalls_a", [s for s in st if s["x"] < 0]),
        "cp_th_seats_stalls_b": seats_mesh("cp_th_seats_stalls_b", [s for s in st if s["x"] >= 0]),
        "cp_th_seats_tiers_a": seats_mesh("cp_th_seats_tiers_a", [s for s in ti if s["tier"] <= 2]),
        "cp_th_seats_tiers_b": seats_mesh("cp_th_seats_tiers_b", [s for s in ti if s["tier"] >= 3]),
    }
    return out


# ------------------------------------------------------------------------------------------------------ the tiers
def _soffit_z(L, r):
    """A tier's underside at radius r: from the fascia's foot at the front to SOFFIT_WALL under the corridor at the
    wall."""
    zf, zw = L - G.PAR_H * 0 - (G.RISE_T * G.ROWS_T) - G.FASCIA, L - G.SOFFIT_WALL
    return zf + (zw - zf) * (r - G.R_FR) / (G.R_IN - G.R_FR)


def _front_profile(L, z_front):
    """The parapet and fascia, walked from the parapet's back (the seats' side) over its top and down its face to the
    fascia's foot: [((r, z), material)] (materials of the segment from each point)."""
    r_b, r_f = G.R_FR + G.PAR_T, G.R_FR
    zt = z_front + G.PAR_H
    zb = z_front - G.FASCIA
    return [
        ((r_b, z_front), VELVET), ((r_b, zt), VELVET), ((r_b - 0.05, zt + 0.06), VELVET), ((r_f + 0.05, zt + 0.06), VELVET),
        ((r_f, zt), GOLD), ((r_f - 0.07, zt - 0.05), GOLD), ((r_f - 0.07, zt - 0.13), GOLD),
        ((r_f, zt - 0.17), (ORN_PAR, 4.0, None)), ((r_f, z_front + 0.02), GOLD), ((r_f - 0.05, z_front - 0.02), GOLD),
        ((r_f - 0.05, z_front - 0.10), GOLD), ((r_f, z_front - 0.13), (ORN_FAS, 4.0, None)), ((r_f, zb + 0.12), GOLD),
        ((r_f - 0.06, zb + 0.07), GOLD), ((r_f - 0.06, zb + 0.02), GOLD), ((r_f, zb), None)]


def _tier_runs(a0, a1):
    """The tiers' sweep a0..a1 cut at the aisles: [(start, end)] in degrees, and the aisles' [(start, end)]."""
    half = math.degrees((G.TIER_AISLE_W / 2.0) / (G.R_FR + G.PAR_T + G.ROWS_T * G.ROW_D / 2.0))
    cuts = sorted(G.TIER_AISLES)
    runs, aisles, s = [], [], a0
    for a in cuts:
        runs.append((s, a - half))
        aisles.append((a - half, a + half))
        s = a + half
    runs.append((s, a1))
    return runs, aisles


def _cap(mesh, mat, poly_rz, theta, outward_sign):
    """A lathe's end at theta (deg): the polygon [(r, z)] in that radial plane, facing along +-the sweep."""
    t = math.radians(theta)
    c, s = math.cos(t), math.sin(t)
    pts = [(r * c, r * s, z) for r, z in poly_rz]
    vert_poly(mesh, mat, pts, (-s * outward_sign, c * outward_sign, 0.0))


def tier_mesh(name="cp_th_tiers"):
    m = Mesh(name)
    a0, a1 = G.TIER_A0, G.TIER_A1
    runs, aisles = _tier_runs(a0, a1)
    for L in G.TIER_L:
        z_front = L - G.RISE_T * G.ROWS_T
        zb = z_front - G.FASCIA
        z_sw = L - G.SOFFIT_WALL
        # the continuous part: corridor floor, parapet, fascia, soffit
        lathe_strips(m, [((G.R_IN, L), (CARPET, 1.2, 1.2)), ((G.R_COR, L), None)], a0, a1)
        lathe_strips(m, _front_profile(L, z_front), a0, a1, step=1.5)
        lathe_strips(m, [((G.R_FR, zb), CREAM), ((G.R_IN, z_sw), None)], a0, a1)
        # the rows between the aisles: risers (dark wood) and carpeted treads
        steps = [((G.R_COR, L), WOOD)]
        for k in range(G.ROWS_T - 1, -1, -1):
            r_in, r_out = G.tier_row_r(k)
            z = G.tier_row_z(L, k)
            steps += [((r_out, z), (CARPET, 1.2, 1.15)), ((r_in, z), WOOD if k > 0 else None)]
        for (s, e) in runs:
            lathe_strips(m, steps, s, e, step=1.5)
        # the aisles' stairs: two steps a row
        for (s, e) in aisles:
            prof = [((G.R_COR, L), WOOD)]
            for j in range(7, -1, -1):
                r0 = G.R_FR + G.PAR_T + 0.575 * j
                z = L - G.RISE_T * G.ROWS_T + 0.21 * j
                prof += [((r0 + 0.575, z), (CARPET, 0.8, 0.575)), ((r0, z), WOOD if j > 0 else None)]
            lathe_strips(m, prof, s, e, step=0.5)
        # the run ends at the aisles: the rows' cross-section (the steps down to the underside)
        sec = [(r, z) for (r, z), _ in steps] + [(G.R_FR + G.PAR_T, _soffit_z(L, G.R_FR + G.PAR_T)), (G.R_COR, _soffit_z(L, G.R_COR))]
        for (s, e) in runs:
            if s > a0 + 1e-6:
                _cap(m, CREAM, sec, s, -1.0)
            if e < a1 - 1e-6:
                _cap(m, CREAM, sec, e, 1.0)
        # the tier's two ends: the whole cross-section
        full = [(G.R_IN, L), (G.R_COR, L)] + [(r, z) for (r, z), _ in steps[1:]] + \
            [(G.R_FR + G.PAR_T, z_front + G.PAR_H), (G.R_FR, z_front + G.PAR_H), (G.R_FR, zb), (G.R_IN, z_sw)]
        _cap(m, CREAM, full, a0, -1.0)
        _cap(m, CREAM, full, a1, 1.0)
        # a little lamp on the parapet's face every 4 m: a gilded arm and a frosted globe
        n_l = int(math.radians(a1 - a0) * G.R_FR / 4.0)
        for j in range(n_l):
            a = math.radians(a0 + (a1 - a0) * (j + 0.5) / n_l)
            c, s_ = math.cos(a), math.sin(a)
            zl = z_front + 0.55
            p0 = (G.R_FR * c, G.R_FR * s_, zl - 0.1)
            p1 = ((G.R_FR - 0.22) * c, (G.R_FR - 0.22) * s_, zl + 0.05)
            beam(m, GOLD, p0, p1, (0, 0, 1), 0.04, 0.04)
            lathe(m, LAMP, [(0.0, -0.08), (0.06, -0.06), (0.08, 0.0), (0.06, 0.06), (0.0, 0.09)], n=10,
                  center=((G.R_FR - 0.24) * c, (G.R_FR - 0.24) * s_, zl + 0.14))
        # the boxes at the two ends
        for sx in (1.0, -1.0):
            _box(m, L, sx)
    return m


def _box(m, L, sx):
    """A tier's box beside the stage: its floor level with the corridor, a parapet along its open side (x = +-27.5),
    a low rail between it and the tier's end, the underside."""
    poly = G.box_poly(sx)
    flat_poly(m, CARPET_PLAIN, poly, L + 0.002, up=True)
    zb = L - 1.6
    flat_poly(m, CREAM, poly, zb, up=False)
    _slab_sides(m, poly, zb, L)
    xf = poly[0][0] if sx > 0 else poly[-1][0]
    y0, y1 = 19.98, G.Y_P
    # the parapet along x = xf: its face towards -x (the east box) / +x (the west box)
    nx = -sx
    face = [((0.0, L + G.PAR_H), GOLD), ((-0.07, L + G.PAR_H - 0.05), GOLD), ((-0.07, L + G.PAR_H - 0.13), GOLD),
            ((0.0, L + G.PAR_H - 0.17), ORN_PAR), ((0.0, L + 0.02), GOLD), ((-0.05, L - 0.02), GOLD), ((-0.05, L - 0.1), GOLD),
            ((0.0, L - 0.13), ORN_FAS), ((0.0, zb + 0.12), GOLD), ((-0.06, zb + 0.07), GOLD), ((-0.06, zb + 0.02), GOLD),
            ((0.0, zb), None)]
    for j in range(len(face) - 1):
        (da, za), mat = face[j]
        (db, zb2), _ = face[j + 1]
        if mat is None:
            continue
        xa, xb = xf + nx * -da, xf + nx * -db      # d < 0 stands out of the face, towards the stage's middle line
        # walking down the face from (xa, za) to (xb, zb2) along y0..y1: its front faces nx (out of the box)
        pa0, pa1 = (xa, y0, za), (xa, y1, za)
        pb0, pb1 = (xb, y0, zb2), (xb, y1, zb2)
        if mat in (ORN_PAR, ORN_FAS):
            n_ = max(1, int(round((y1 - y0) / 3.0)))
            if sx > 0:
                cells_quad(m, mat, pa0, pa1, pb1, pb0, n_, 1)
            else:
                cells_quad(m, mat, pa1, pa0, pb0, pb1, n_, 1)
        else:
            if sx > 0:
                quad(m, mat, pa0, pa1, pb1, pb0)
            else:
                quad(m, mat, pa1, pa0, pb0, pb1)
    # its top (velvet) and back (towards the box)
    xb_ = xf + sx * G.PAR_T
    abox(m, VELVET, min(xf, xb_), max(xf, xb_), y0, y1, L + G.PAR_H, L + G.PAR_H + 0.06, smooth=False)
    if sx > 0:
        quad(m, VELVET, (xb_, y0, L), (xb_, y1, L), (xb_, y1, L + G.PAR_H), (xb_, y0, L + G.PAR_H))
    else:
        quad(m, VELVET, (xb_, y1, L), (xb_, y0, L), (xb_, y0, L + G.PAR_H), (xb_, y1, L + G.PAR_H))
    # the rail between the box and the tier's end (along the end's radial line), and the box's side under it
    a = math.radians(36.0 if sx > 0 else 144.0)
    c, s_ = math.cos(a), math.sin(a)
    pa, pb = (G.R_FR * c, G.R_FR * s_), (G.R_COR * c, G.R_COR * s_)      # the rows' part: the corridor runs on into the box
    d = (pb[0] - pa[0], pb[1] - pa[1])
    Ld = math.hypot(*d)
    t = (d[0] / Ld, d[1] / Ld)
    nrm = (t[1], -t[0]) if sx > 0 else (-t[1], t[0])      # into the box
    mid = ((pa[0] + pb[0]) / 2.0 + nrm[0] * 0.12, (pa[1] + pb[1]) / 2.0 + nrm[1] * 0.12)
    obox(m, CREAM, (mid[0], mid[1], L + 0.5), (t[0], t[1], 0.0), (nrm[0], nrm[1], 0.0), (Ld / 2.0, 0.12, 0.5))
    obox(m, VELVET, (mid[0], mid[1], L + 1.03), (t[0], t[1], 0.0), (nrm[0], nrm[1], 0.0), (Ld / 2.0, 0.15, 0.03), smooth=True)


CARPET_PLAIN = Material("th_carpet_plain", (0.4, 0.03, 0.05), rough=0.95)


# ------------------------------------------------------------------------------------------------------ the hall
DRUM_A0 = math.degrees(math.atan2(G.Y_P, -math.sqrt(G.R_IN ** 2 - G.Y_P ** 2)))      # 141.75: west, at the proscenium
DRUM_A1 = 360.0 + math.degrees(math.atan2(G.Y_P, math.sqrt(G.R_IN ** 2 - G.Y_P ** 2)))  # 398.25: east


def drum_openings():
    """The round wall's openings: (a0, a1, z0, z1) in degrees and metres -- the doors from the foyer (back), and the
    passages to the stair towers at every tier."""
    out = []
    h = math.degrees(math.asin(G.DOOR_MAIN_HW / G.R_IN))
    out.append((270.0 - h, 270.0 + h, -1.0, G.DOOR_MAIN_H))
    for a in G.TOWER_DOOR_A:
        hw = math.degrees((G.TOWER_DOOR_W / 2.0) / G.R_IN)
        for L in G.TIER_L:
            out.append((a - hw, a + hw, L, L + G.TOWER_DOOR_H))
    return out


def _drum_bottom(a_deg):
    a = math.radians(a_deg)
    return G.stall_z(G.R_IN * math.cos(a), G.R_IN * math.sin(a)) - 0.05


def drum(m):
    """The round wall's inner face (red damask in 2.4 m cells), its door openings and their gilded reveals, gilded
    rails at every corridor and a base strip at the stalls' floor, the cornice with the cove's light line."""
    ops = drum_openings()
    br = set()
    n = int(math.ceil((DRUM_A1 - DRUM_A0) * math.pi / 180.0 * G.R_IN / 2.4))
    for k in range(n + 1):
        br.add(round(DRUM_A0 + (DRUM_A1 - DRUM_A0) * k / n, 6))
    for a0, a1, _, _ in ops:
        br.add(round(a0, 6))
        br.add(round(a1, 6))
    angs = sorted(br)
    zs_fixed = sorted(set([round(z, 4) for z in [k * 2.4 for k in range(1, 17)] + [G.WALL_TOP - 1.2] +
                           [z for _, _, z0, z1 in ops for z in (z0, z1) if z0 > 0]]))
    zs_fixed = [z for z in zs_fixed if 0.3 < z < G.WALL_TOP - 1.2] + [G.WALL_TOP - 1.2]
    R = G.R_IN
    pos, nrm, uv, tri = [], [], [], []
    for i in range(len(angs) - 1):
        a0, a1 = angs[i], angs[i + 1]
        am = (a0 + a1) / 2.0
        zb0, zb1 = _drum_bottom(a0), _drum_bottom(a1)
        levels = [None] + zs_fixed          # None: the sloping bottom
        for j in range(len(levels) - 1):
            za0 = (zb0 if levels[j] is None else levels[j])
            za1 = (zb1 if levels[j] is None else levels[j])
            zt = levels[j + 1]
            zmid = ((za0 + za1) / 2.0 + zt) / 2.0
            if any(o0 - 1e-6 <= am <= o1 + 1e-6 and z0 - 1e-6 <= zmid <= z1 + 1e-6 for o0, o1, z0, z1 in ops):
                continue
            c0, s0 = math.cos(math.radians(a0)), math.sin(math.radians(a0))
            c1, s1 = math.cos(math.radians(a1)), math.sin(math.radians(a1))
            k = len(pos)
            pos += [(R * c0, R * s0, za0), (R * c1, R * s1, za1), (R * c1, R * s1, zt), (R * c0, R * s0, zt)]
            nrm += [(-c0, -s0, 0), (-c1, -s1, 0), (-c1, -s1, 0), (-c0, -s0, 0)]
            uv += [(0, 1), (1, 1), (1, 0), (0, 0)]
            tri += [(k, k + 2, k + 1), (k, k + 3, k + 2)]       # facing in (towards the hall's centre)
    m.add(DAMASK, pos, nrm, tri, uv=uv)
    # the openings' reveals (through the wall's thickness, gilded) -- sides and heads
    for a0, a1, z0, z1 in ops:
        zlo = max(z0, max(_drum_bottom(a0), _drum_bottom(a1)))
        for a, sg in ((a0, 1.0), (a1, -1.0)):
            t = math.radians(a)
            c, s_ = math.cos(t), math.sin(t)
            p_in, p_out = (R * c, R * s_), (G.R_WB * c, G.R_WB * s_)
            # the side faces into the opening: along +-the tangent
            nrm_ = (-s_ * sg, c * sg, 0.0)
            vert_poly(m, GOLD_D, [(p_in[0], p_in[1], zlo), (p_out[0], p_out[1], zlo), (p_out[0], p_out[1], z1),
                                  (p_in[0], p_in[1], z1)], nrm_)
        t0, t1 = math.radians(a0), math.radians(a1)
        quad(m, GOLD_D, (R * math.cos(t0), R * math.sin(t0), z1), (G.R_WB * math.cos(t0), G.R_WB * math.sin(t0), z1),
             (G.R_WB * math.cos(t1), G.R_WB * math.sin(t1), z1), (R * math.cos(t1), R * math.sin(t1), z1))
    # gilded rails: a dado at every corridor (1 m up) and the line where each tier meets the wall, split at the doors
    def rail(z, h, d):
        spans, s = [], DRUM_A0
        for a0, a1, z0, z1 in sorted(ops):
            if z0 - 0.01 <= z <= z1 + 0.01:
                spans.append((s, a0))
                s = a1
        spans.append((s, DRUM_A1))
        for (s0, s1) in spans:
            if s1 - s0 > 0.05:      # walked from its top at the wall, out, down, back: faces up, in, down
                lathe_strips(m, [((R, z + h / 2.0), GOLD), ((R - d, z + h / 2.0 - 0.02), GOLD), ((R - d, z - h / 2.0 + 0.02), GOLD),
                                 ((R, z - h / 2.0), None)], s0, s1, step=2.0)
    for L in G.TIER_L:
        rail(L + 1.0, 0.12, 0.05)
        rail(L - G.SOFFIT_WALL - 0.08, 0.16, 0.07)
    # the base strip where the wall meets the stalls' floor: gold, following the floor
    pos, nrm, tri = [], [], []
    for i in range(len(angs) - 1):
        a0, a1 = angs[i], angs[i + 1]
        if any(o0 - 1e-6 <= (a0 + a1) / 2.0 <= o1 + 1e-6 and z0 < 0.5 for o0, o1, z0, z1 in ops):
            continue
        c0, s0 = math.cos(math.radians(a0)), math.sin(math.radians(a0))
        c1, s1 = math.cos(math.radians(a1)), math.sin(math.radians(a1))
        zb0, zb1 = _drum_bottom(a0), _drum_bottom(a1)
        r_ = R - 0.04
        k = len(pos)
        pos += [(r_ * c0, r_ * s0, zb0), (r_ * c1, r_ * s1, zb1), (r_ * c1, r_ * s1, zb1 + 0.22), (r_ * c0, r_ * s0, zb0 + 0.22)]
        nrm += [(-c0, -s0, 0), (-c1, -s1, 0), (-c1, -s1, 0), (-c0, -s0, 0)]
        tri += [(k, k + 2, k + 1), (k, k + 3, k + 2)]
    m.add(GOLD_D, pos, nrm, tri)
    # the cornice and the cove: a gilded moulding out from the wall's top, an upturned lip, the light line behind it
    zt = G.WALL_TOP
    # walked from the wall above the cove, down into it, over the lip and down the moulding to the wall's damask
    corn = [((R, zt), CREAM), ((R, zt - 0.35), LED), ((R - 0.72, zt - 0.35), GOLD), ((R - 0.72, zt - 0.1), GOLD),
            ((R - 0.8, zt - 0.1), GOLD), ((R - 0.8, zt - 0.4), GOLD), ((R - 0.55, zt - 0.55), CREAM), ((R - 0.15, zt - 0.9), GOLD),
            ((R - 0.15, zt - 1.1), GOLD), ((R, zt - 1.2), None)]
    lathe_strips(m, corn, DRUM_A0, DRUM_A1, step=1.5)


def stalls_floor(m):
    """The stalls: a dark red floor on the cone (every row level) from the round wall to the stage's edge, the
    aisles' patterned runners on it."""
    def boundary(th):
        c, s = math.cos(th), math.sin(th)
        lo, hi = 0.0, G.R_IN
        if s <= 0:
            return G.R_IN
        if hi * s <= G.apron_y(hi * c):
            return G.R_IN
        for _ in range(40):
            mid = (lo + hi) / 2.0
            if mid * s <= G.apron_y(mid * c):
                lo = mid
            else:
                hi = mid
        return lo
    N, J = 240, 36
    pos, tri = [], []
    for i in range(N + 1):
        th = 2 * math.pi * i / N
        rmax = boundary(th)
        for j in range(J + 1):
            r = 0.5 + (rmax - 0.5) * j / J
            x, y = r * math.cos(th), r * math.sin(th)
            pos.append((x, y, G.stall_z(x, y)))
    for i in range(N):
        for j in range(J):
            a, b, c, d = i * (J + 1) + j, (i + 1) * (J + 1) + j, (i + 1) * (J + 1) + j + 1, i * (J + 1) + j + 1
            tri += [(a, c, b), (a, d, c)]       # facing up
    m.add_smooth(CARPET_PLAIN, pos, tri)
    # the middle under r 0.5
    cpos = [(0.0, 0.0, G.Z_SF)] + [(0.5 * math.cos(2 * math.pi * k / 24), 0.5 * math.sin(2 * math.pi * k / 24), G.Z_SF) for k in range(24)]
    m.add(CARPET_PLAIN, cpos, [(0, 0, 1)] * 25, [(0, 1 + k, 1 + (k + 1) % 24) for k in range(24)])
    # the runners: the radial aisles (RHO_F .. the wall), the cross aisle's ring, the wall's aisle
    def runner_quad(p00, p10, p11, p01):
        z = [G.stall_z(p[0], p[1]) + 0.012 for p in (p00, p10, p11, p01)]
        cells_quad(m, CARPET, (p00[0], p00[1], z[0]), (p10[0], p10[1], z[1]), (p11[0], p11[1], z[2]),
                   (p01[0], p01[1], z[3]), 1, 1)
    for a in G.STALL_AISLES:
        ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
        px, py = -uy, ux
        hw = G.STALL_AISLE_W / 2.0
        rho = G.RHO_F - 1.0
        while True:
            r2 = rho + 1.2
            pts = []
            for rr in (rho, r2):
                for sgn in (-1.0, 1.0):
                    pts.append((G.RC[0] + ux * rr + px * hw * sgn, G.RC[1] + uy * rr + py * hw * sgn))
            if any(math.hypot(x, y) > G.R_IN - 0.05 for x, y in pts):
                break
            # (r0,-), (r0,+), (r1,+), (r1,-): anticlockwise from above when the aisle runs outwards
            a0m, a0p, a1m, a1p = pts
            if (a0p[0] - a0m[0]) * (a1m[1] - a0m[1]) - (a0p[1] - a0m[1]) * (a1m[0] - a0m[0]) > 0:
                runner_quad(a0m, a0p, a1p, a1m)
            else:
                runner_quad(a0p, a0m, a1m, a1p)
            rho = r2
    # the cross aisle: a ring round RC at the left-out rows
    r0 = G.RHO_F + G.STALL_CROSS[0] * G.STALL_ROW_D + 0.1
    r1 = G.RHO_F + (G.STALL_CROSS[-1] + 1) * G.STALL_ROW_D - 0.1
    steps = 160
    for k in range(steps):
        t0, t1 = math.pi + math.pi * k / steps, math.pi + math.pi * (k + 1) / steps
        q = [(G.RC[0] + r * math.cos(t), G.RC[1] + r * math.sin(t)) for (r, t) in ((r0, t0), (r0, t1), (r1, t1), (r1, t0))]
        if any(math.hypot(x, y) > G.R_IN - 0.1 for x, y in q):
            continue
        runner_quad(q[0], q[3], q[2], q[1])
    # the wall's aisle: a band along the round wall
    angs = [DRUM_A0 + (DRUM_A1 - DRUM_A0) * k / 140 for k in range(141)]
    for k in range(140):
        t0, t1 = math.radians(angs[k]), math.radians(angs[k + 1])
        rin, rout = G.R_IN - G.WALL_AISLE + 0.2, G.R_IN - 0.05
        q = [(rin * math.cos(t0), rin * math.sin(t0)), (rin * math.cos(t1), rin * math.sin(t1)),
             (rout * math.cos(t1), rout * math.sin(t1)), (rout * math.cos(t0), rout * math.sin(t0))]
        if any(y > G.apron_y(x) - 0.2 for x, y in q):
            continue
        runner_quad(q[0], q[3], q[2], q[1])


def ceiling(m):
    """The painted ceiling (a shallow paraboloid, crown z 50) from the cornice to the oculus, cut by the proscenium;
    sixteen gilded ribs, the zodiac ring's rib, the oculus and its light."""
    def rmax(th):
        s = math.sin(th)
        return G.R_IN if s <= 1e-9 else min(G.R_IN, G.Y_P / s)
    N, J = 192, 30
    pos, uv, tri = [], [], []
    for i in range(N + 1):
        th = 2 * math.pi * i / N
        rm = rmax(th)
        for j in range(J + 1):
            r = G.OCULUS_R + (rm - G.OCULUS_R) * j / J
            x, y = r * math.cos(th), r * math.sin(th)
            pos.append((x, y, G.ceil_z(r)))
            uv.append(((x + G.R_IN) / (2 * G.R_IN), (y + G.R_IN) / (2 * G.R_IN)))
    for i in range(N):
        for j in range(J):
            a, b, c, d = i * (J + 1) + j, (i + 1) * (J + 1) + j, (i + 1) * (J + 1) + j + 1, i * (J + 1) + j + 1
            tri += [(a, b, c), (a, c, d)]       # facing down
    m.add_smooth(CEILING, pos, tri, uv=uv)
    # ribs: radial, just under the surface
    for k in range(16):
        th = 2 * math.pi * (k + 0.5) / 16
        r1 = min(G.R_IN - 0.9, rmax(th) - 0.4)
        pts = []
        for j in range(25):
            r = G.OCULUS_R + 0.3 + (r1 - G.OCULUS_R - 0.3) * j / 24
            pts.append((r * math.cos(th), r * math.sin(th), G.ceil_z(r) - 0.12))
        for j in range(24):
            a_, b_ = np.array(pts[j]), np.array(pts[j + 1])
            beam(m, GOLD, a_, b_, (0, 0, 1), 0.36, 0.22)
    # the zodiac ring's rib (d 22.7), cut at the proscenium
    rr = 22.7
    segs = 120
    for k in range(segs):
        t0, t1 = 2 * math.pi * k / segs, 2 * math.pi * (k + 1) / segs
        if rr * math.sin(t0) > G.Y_P - 0.4 or rr * math.sin(t1) > G.Y_P - 0.4:
            continue
        a_ = (rr * math.cos(t0), rr * math.sin(t0), G.ceil_z(rr) - 0.1)
        b_ = (rr * math.cos(t1), rr * math.sin(t1), G.ceil_z(rr) - 0.1)
        beam(m, GOLD, a_, b_, (0, 0, 1), 0.3, 0.18)
    # the oculus: a short drum up to z 53, a glowing disc at its top, a gilded ring at its rim
    zr = G.ceil_z(G.OCULUS_R)
    lathe(m, CREAM_D, [(G.OCULUS_R, 53.0), (G.OCULUS_R, zr)], n=48)         # walked down: faces in
    lathe(m, LED, [(G.OCULUS_R, 53.0), (0.0, 53.0)][::-1], n=48)            # walked outwards: faces down
    lathe(m, GOLD, [(G.OCULUS_R - 0.05, zr + 0.05), (G.OCULUS_R - 0.05, zr - 0.3), (G.OCULUS_R + 0.1, zr - 0.35),
                    (G.OCULUS_R + 0.5, zr - 0.05)], n=48)


def hall_mesh(name="cp_th_hall"):
    m = Mesh(name)
    drum(m)
    stalls_floor(m)
    ceiling(m)
    return m


# ------------------------------------------------------------------------------------------------------ proscenium
FRAME_PROF = [(s_ * 1.5, d_ * 1.5) for s_, d_ in
              [(0.0, 0.0), (0.0, 0.32), (0.12, 0.45), (0.32, 0.45), (0.42, 0.3), (0.7, 0.3), (0.8, 0.4), (1.0, 0.4),
               (1.12, 0.22), (1.3, 0.22), (1.42, 0.0)]]         # (s out from the opening's edge, d out of the wall): 2.1 m wide


def _frame(m, mat_of):
    """The gilded frame round the opening: FRAME_PROF swept up the west jamb, across the head and down the east jamb,
    mitred at the two top corners. Its visible side is on the left of travel in (s, d)."""
    yw = G.Y_P
    path = [(-G.OPEN_HW, G.Z_STAGE), (-G.OPEN_HW, G.OPEN_TOP), (G.OPEN_HW, G.OPEN_TOP), (G.OPEN_HW, G.Z_STAGE)]
    outs = [(-1.0, 0.0), (0.0, 1.0), (1.0, 0.0)]               # the outward direction (away from the opening) per edge

    def pt(k, s, d):
        """The frame's point at path vertex k, s out (mitred at the corners), d out of the wall."""
        if k in (1, 2):
            o1, o2 = outs[k - 1], outs[k]
            ox, oz = o1[0] + o2[0], o1[1] + o2[1]
        else:
            ox, oz = outs[0] if k == 0 else outs[2]
        x, z = path[k]
        return np.array([x + ox * s, yw - d, z + oz * s])
    for e in range(3):
        o = outs[e]
        for j in range(len(FRAME_PROF) - 1):
            (sa, da), (sb, db) = FRAME_PROF[j], FRAME_PROF[j + 1]
            q = [pt(e, sa, da), pt(e + 1, sa, da), pt(e + 1, sb, db), pt(e, sb, db)]
            ds, dd = sb - sa, db - da
            want = -dd * np.array([o[0], 0.0, o[1]]) + ds * np.array([0.0, -1.0, 0.0])
            n = np.cross(q[1] - q[0], q[3] - q[0])
            if np.dot(n, want) < 0:
                q = [q[0], q[3], q[2], q[1]]
            quad(m, mat_of(j), *q)


def proscenium_mesh(name="cp_th_proscenium"):
    m = Mesh(name)
    yw = G.Y_P
    x_w = math.sqrt(G.R_IN ** 2 - yw ** 2)          # 32.98: where the round wall meets it

    def top(x):
        return G.ceil_z(math.hypot(x, yw)) + 0.02

    def bottom(x):
        return G.Z_STAGE if abs(x) <= 30.0 else G.stall_z(x, yw) - 0.05
    # the wall's face towards the hall (normal -y): the two sides beside the opening and the panel over it, in
    # strips 1.5 m wide (its top follows the ceiling)
    def strip(xa, xb, z0f, z1f, mat):
        n = max(1, int(math.ceil((xb - xa) / 1.5)))
        for k in range(n):
            x0, x1 = xa + (xb - xa) * k / n, xa + (xb - xa) * (k + 1) / n
            p = [(x0, yw, z0f(x0)), (x1, yw, z0f(x1)), (x1, yw, z1f(x1)), (x0, yw, z1f(x0))]
            nv = max(1, int(round((max(p[2][2], p[3][2]) - min(p[0][2], p[1][2])) / 2.4)))
            cells_quad(m, mat, p[0], p[1], p[2], p[3], 1, nv)      # (x0 -> x1) x up: faces -y, the hall
    strip(-x_w, -G.OPEN_HW, bottom, top, DAMASK_FLAT)
    strip(G.OPEN_HW, x_w, bottom, top, DAMASK_FLAT)
    strip(-G.OPEN_HW, G.OPEN_HW, lambda x: G.OPEN_TOP, top, CREAM)
    # the reveal: the jambs (facing into the opening) and the head (facing down), gilded, through to the stage side
    y0, y1 = yw, yw + G.PROS_T
    quad(m, GOLD_D, (-G.OPEN_HW, y0, G.Z_STAGE), (-G.OPEN_HW, y1, G.Z_STAGE), (-G.OPEN_HW, y1, G.OPEN_TOP), (-G.OPEN_HW, y0, G.OPEN_TOP))
    quad(m, GOLD_D, (G.OPEN_HW, y1, G.Z_STAGE), (G.OPEN_HW, y0, G.Z_STAGE), (G.OPEN_HW, y0, G.OPEN_TOP), (G.OPEN_HW, y1, G.OPEN_TOP))
    quad(m, GOLD_D, (-G.OPEN_HW, y0, G.OPEN_TOP), (-G.OPEN_HW, y1, G.OPEN_TOP), (G.OPEN_HW, y1, G.OPEN_TOP), (G.OPEN_HW, y0, G.OPEN_TOP))
    # the frame
    _frame(m, lambda j: GOLD if j % 3 != 1 else GOLD_D)
    # the crest over the opening: an oval cartouche (velvet within a gilded ring), a crown, scrolls and garlands
    cz = G.OPEN_TOP + 4.0
    cy = yw - 0.25
    def oval(rx, rz, d, mat, yfront, n=40):
        pos, tri = [], []
        for k in range(n):
            t = 2 * math.pi * k / n
            pos.append((rx * math.cos(t), yfront, cz + rz * math.sin(t)))
        pos.append((0.0, yfront - d, cz))
        c = len(pos) - 1
        for k in range(n):
            tri.append((c, k, (k + 1) % n))
        mm = Mesh("tmp")
        mm.add_smooth(mat, pos, tri)
        # orient towards -y
        P_, N_, U_, T_, _ = mm.parts[mat.name]
        N = np.concatenate(N_)
        T = np.concatenate(T_)
        if N[-1][1] > 0:
            T = T[:, ::-1]
            N = -N
        m.add(mat, np.concatenate(P_), N, T)
    oval(3.0, 3.6, 0.6, GOLD, yw - 0.02)
    oval(2.2, 2.8, 0.75, VELVET, yw - 0.35)
    # the ring round the velvet
    ring = [(2.35 * math.cos(2 * math.pi * k / 48), yw - 0.62, cz + 2.95 * math.sin(2 * math.pi * k / 48)) for k in range(49)]
    tube(m, GOLD, ring, 0.14, n=8, closed=False)
    # a crown on top
    lathe(m, GOLD, [(0.0, 0.0), (1.1, 0.0), (1.2, 0.35), (0.9, 0.5), (1.15, 1.2), (0.6, 1.0), (0.0, 1.6)][::-1][::-1],
          n=16, center=(0.0, yw - 0.6, cz + 3.6))
    lathe(m, GOLD, [(0.0, 0.0), (0.35, 0.0), (0.0, 0.5)], n=12, center=(0.0, yw - 0.6, cz + 5.3))
    # garlands: two swags each side from the crest to the frame's corners, bead-hung
    for sg in (-1.0, 1.0):
        for (xa, za, xb, zb, sag) in ((sg * 3.0, cz, sg * 14.0, G.OPEN_TOP + 2.2, 1.6), (sg * 14.0, G.OPEN_TOP + 2.2,
                                                                                        sg * 27.6, G.OPEN_TOP + 1.6, 1.4)):
            pts = []
            for k in range(25):
                t = k / 24.0
                x = xa + (xb - xa) * t
                z = za + (zb - za) * t - sag * 4 * t * (1 - t)
                pts.append((x, yw - 0.45, z))
            tube(m, GOLD, pts, 0.22, n=8)
            for k in range(1, 6):
                p_ = pts[k * 4]
                lathe(m, GOLD, [(0.0, -0.5), (0.18, -0.3), (0.12, 0.0), (0.0, 0.05)], n=10, center=p_)
    return m


DAMASK_FLAT = tex_mat("th_damask_wall", "damask", rough=0.85)


# ------------------------------------------------------------------------------------------------------ curtains
def _drape(m, sx):
    """One half of the house curtain, drawn to the side sx (+1 east): from the head (under the valance) to the stage,
    tied back 12 m up; vertical folds bunch where it is gathered. Two-sided velvet."""
    x_o = sx * (G.OPEN_HW - 0.2)
    z_top, z_tie, z_bot = G.OPEN_TOP - 4.2, G.Z_STAGE + 12.5, G.Z_STAGE + 0.02
    NU, NV = 90, 64
    folds = 26
    pos, uv = [], []
    for j in range(NV + 1):
        v = j / NV
        z = z_top + (z_bot - z_top) * v
        if z >= z_tie:
            t = (z_top - z) / (z_top - z_tie)
            w = 9.0 - 6.4 * math.sin(t * math.pi / 2) ** 1.3       # width from the outer edge: 9 m at the head, 2.6 at the tie
        else:
            t = (z_tie - z) / (z_tie - z_bot)
            w = 2.6 + 1.2 * t ** 0.8                               # it fans out below the tie-back
        amp = 0.18 + 0.32 * (1.0 - min(1.0, w / 9.0))
        for i in range(NU + 1):
            u = i / NU
            x = x_o - sx * u * w
            y = G.Y_P + 0.75 + amp * math.sin(2 * math.pi * folds * u) + (0.25 if z < z_tie else 0.0) * u
            pos.append((x, y, z))
            uv.append((u, v))
    tri = []
    for j in range(NV):
        for i in range(NU):
            a, b, c, d = j * (NU + 1) + i, j * (NU + 1) + i + 1, (j + 1) * (NU + 1) + i + 1, (j + 1) * (NU + 1) + i
            tri += [(a, b, c), (a, c, d)]
    if sx < 0:
        tri = [(a, c, b) for a, b, c in tri]
    m.add_smooth(VELVET_C, pos, tri)
    # the tie-back: a gold cord round the gathered curtain, a tassel hanging from it
    xc = x_o - sx * 1.3
    ring = [(xc + 1.45 * math.cos(2 * math.pi * k / 24), G.Y_P + 0.75 + 0.55 * math.sin(2 * math.pi * k / 24), z_tie)
            for k in range(25)]
    tube(m, GOLD, ring, 0.09, n=6)
    lathe(m, GOLD, [(0.0, -1.6), (0.35, -1.5), (0.22, -0.4), (0.12, -0.1), (0.0, 0.0)], n=12,
          center=(xc - sx * 1.45, G.Y_P + 0.75, z_tie - 0.1))


def curtains_mesh(name="cp_th_curtains"):
    m = Mesh(name)
    for sx in (1.0, -1.0):
        _drape(m, sx)
    # the valance: a pleated band across the head, six swags under it, a gold fringe, tassels between the swags
    x0, x1 = -G.OPEN_HW + 0.1, G.OPEN_HW - 0.1
    zt, zb = G.OPEN_TOP - 0.05, G.OPEN_TOP - 3.0
    NU = 220
    pos = []
    for j in range(2):
        z = zt if j == 0 else zb
        for i in range(NU + 1):
            x = x0 + (x1 - x0) * i / NU
            pos.append((x, G.Y_P + 0.45 + 0.12 * math.sin(2 * math.pi * 60 * i / NU), z))
    tri = []
    for i in range(NU):
        a, b, c, d = i, i + 1, NU + 1 + i + 1, NU + 1 + i
        tri += [(a, c, b), (a, d, c)]
    m.add_smooth(VELVET_C, pos, tri)
    nsw = 6
    for k in range(nsw):
        xa = x0 + (x1 - x0) * k / nsw
        xb = x0 + (x1 - x0) * (k + 1) / nsw
        # a swag: a ribbon 1.5 m deep hanging in a curve, its cross-section bellied towards the hall
        NUs, NVs = 40, 10
        pp = []
        for j in range(NVs + 1):
            v = j / NVs
            for i in range(NUs + 1):
                t = i / NUs
                x = xa + (xb - xa) * t
                sag = 1.9 * math.sin(math.pi * t) ** 1.2
                z = zb + 0.3 - v * (0.9 + 0.8 * math.sin(math.pi * t)) - sag * (0.4 + 0.6 * v)
                y = G.Y_P + 0.3 - 0.35 * math.sin(math.pi * v) * math.sin(math.pi * t) ** 0.6
                pp.append((x, y, z))
        tt = []
        for j in range(NVs):
            for i in range(NUs):
                a, b, c, d = j * (NUs + 1) + i, j * (NUs + 1) + i + 1, (j + 1) * (NUs + 1) + i + 1, (j + 1) * (NUs + 1) + i
                tt += [(a, c, b), (a, d, c)]
        m.add_smooth(VELVET_C, pp, tt)
        # the fringe under the swag's lower edge
        edge = pp[NVs * (NUs + 1):]
        fp, ft = [], []
        for i, (x, y, z) in enumerate(edge):
            fp += [(x, y - 0.01, z), (x, y - 0.01, z - 0.35)]
        for i in range(len(edge) - 1):
            a, b, c, d = 2 * i, 2 * (i + 1), 2 * (i + 1) + 1, 2 * i + 1
            ft += [(a, c, b), (a, d, c)]
        m.add_smooth(GOLD_FRINGE, fp, ft)
        # a tassel between swags
        if k > 0:
            lathe(m, GOLD, [(0.0, -1.3), (0.3, -1.2), (0.2, -0.3), (0.1, -0.1), (0.0, 0.0)], n=12,
                  center=(xa, G.Y_P + 0.2, zb + 0.2))
    return m


GOLD_FRINGE = Material("th_gold_fringe", (0.95, 0.7, 0.3), rough=0.5, metal=0.6, double=True)


# ------------------------------------------------------------------------------------------------------ the stage
def stage_mesh(name="cp_th_stage"):
    m = Mesh(name)
    zs = G.Z_STAGE
    # the boards: the main stage, the reveal under the opening, the apron (strips from its arc back to the wall)
    floor_cells(m, PLANKS, -G.SH_IN, G.SH_IN, G.Y_P + G.PROS_T, G.SH_YB, zs, 2.0)
    floor_cells(m, PLANKS, -G.OPEN_HW, G.OPEN_HW, G.Y_P, G.Y_P + G.PROS_T, zs, 2.0)
    xs = [-30.0 + k * 1.0 for k in range(61)]
    for k in range(60):
        x0, x1 = xs[k], xs[k + 1]
        y0a, y0b = G.apron_y(x0), G.apron_y(x1)
        if G.Y_P - max(y0a, y0b) < 1e-3:
            continue
        cells_quad(m, PLANKS, (x0, y0a, zs), (x1, y0b, zs), (x1, G.Y_P, zs), (x0, G.Y_P, zs), 1,
                   max(1, int(round((G.Y_P - min(y0a, y0b)) / 2.0))))
    # the apron's front: panelled dark wood from the hall's floor to the boards, a gilded moulding along its top,
    # a footlight trough just inside it with a lamp every 1.5 m
    edge = []
    for k in range(61):
        x = xs[k]
        edge.append((x, G.apron_y(x)))
    for k in range(60):
        (xa, ya), (xb, yb) = edge[k], edge[k + 1]
        za, zb = G.stall_z(xa, ya) - 0.05, G.stall_z(xb, yb) - 0.05
        # facing out of the arc (away from its centre (0, AP_CY)): towards the hall
        cells_quad(m, PANEL, (xa, ya, za), (xb, yb, zb), (xb, yb, zs), (xa, ya, zs), 1, 1)
    gold_edge = [(x, y - 0.06, zs - 0.06) for x, y in edge]
    tube(m, GOLD, gold_edge, 0.07, n=6)
    trough = []
    for k in range(61):
        x, y = edge[k]
        d = math.hypot(x - 0.0, y - G.AP_CY)
        ux, uy = (0.0 - x) / d, (G.AP_CY - y) / d
        trough.append((x + ux * 0.45, y + uy * 0.45))
    for k in range(60):
        a_, b_ = trough[k], trough[k + 1]
        beam(m, IRON, (a_[0], a_[1], zs + 0.05), (b_[0], b_[1], zs + 0.05), (0, 0, 1), 0.3, 0.1)
    for k in range(1, 40):
        t = k / 40.0
        x = -29.0 + 58.0 * t
        y = G.apron_y(x)
        d = math.hypot(x, y - G.AP_CY)
        ux, uy = (0.0 - x) / d, (G.AP_CY - y) / d
        lathe(m, FOOT, [(0.0, 0.0), (0.07, 0.03), (0.05, 0.1), (0.0, 0.12)], n=8, center=(x + ux * 0.45, y + uy * 0.45, zs + 0.1))
    # the steps up from the hall's floor either side of the apron (6 risers), gold rails on their outer side
    for sx in (1.0, -1.0):
        xa, xb = sorted((sx * G.STAGE_STEPS_X[0], sx * G.STAGE_STEPS_X[1]))
        y_top = G.apron_y(sx * sum(G.STAGE_STEPS_X) / 2.0)          # the steps reach the boards here
        z_lo = G.stall_z(sx * sum(G.STAGE_STEPS_X) / 2.0, y_top - 1.9)
        rise = (zs - z_lo) / 6.0
        for j in range(6):
            y1 = y_top - 0.3 * (5 - j)
            y0 = y1 - 0.3
            ztop = z_lo + rise * (j + 1)
            abox(m, CARPET_PLAIN, xa, xb, y0, y1 + 0.02, z_lo - 0.3, ztop)
        xr = xb + 0.1 if sx > 0 else xa - 0.1
        tube(m, GOLD, [(xr, y_top - 1.9, z_lo + 1.0), (xr, y_top, zs + 1.0)], 0.04, n=6)
        for yy in (y_top - 1.8, y_top - 0.05):
            tube(m, GOLD, [(xr, yy, G.stall_z(xr, yy) if yy < y_top - 1.0 else zs), (xr, yy, (z_lo + 1.0) if yy < y_top - 1.0 else zs + 1.0)],
                 0.035, n=6)
    # the stage house inside: black walls, the proscenium's back, the ceiling
    y0, y1 = G.Y_P + G.PROS_T, G.SH_YB
    wall_cells(m, BLACKW, (-G.SH_IN, y1), (-G.SH_IN, y0), zs, G.SH_TOP, 6.0, face_left=True)
    wall_cells(m, BLACKW, (G.SH_IN, y0), (G.SH_IN, y1), zs, G.SH_TOP, 6.0, face_left=True)
    wall_cells(m, BLACKW, (G.SH_IN, y1), (-G.SH_IN, y1), zs, G.SH_TOP, 6.0, face_left=True)
    wall_cells(m, BLACKW, (-G.SH_IN, y0), (-G.OPEN_HW, y0), zs, G.SH_TOP, 6.0, face_left=True)
    wall_cells(m, BLACKW, (G.OPEN_HW, y0), (G.SH_IN, y0), zs, G.SH_TOP, 6.0, face_left=True)
    wall_cells(m, BLACKW, (-G.OPEN_HW, y0), (G.OPEN_HW, y0), G.OPEN_TOP, G.SH_TOP, 6.0, face_left=True)
    floor_cells(m, BLACKW, -G.SH_IN, G.SH_IN, y0, y1, G.SH_TOP, 6.0, up=False)
    # the cyclorama: deep space, lit
    cells_quad(m, STARS, (-34.0, G.CYC_Y, zs + 0.3), (34.0, G.CYC_Y, zs + 0.3), (34.0, G.CYC_Y, 50.0), (-34.0, G.CYC_Y, 50.0), 1, 1)
    # borders and legs (black velvet masking): four sets up the stage
    for yb in (33.0, 41.0, 49.0, 57.0):
        cells_quad(m, BLACK, (-33.5, yb, G.OPEN_TOP - 1.0), (33.5, yb, G.OPEN_TOP - 1.0), (33.5, yb, G.GRID_Z - 2.0),
                   (-33.5, yb, G.GRID_Z - 2.0), 1, 1)
        for sx in (1.0, -1.0):
            xa, xb = sorted((sx * 28.0, sx * 34.0))
            folds = []
            for k in range(25):
                x = xa + (xb - xa) * k / 24.0
                folds.append((x, yb + 0.25 * math.sin(k * math.pi / 2.0)))
            pos, tri = [], []
            for k, (x, y) in enumerate(folds):
                pos += [(x, y, zs + 0.02), (x, y, G.OPEN_TOP - 0.5)]
            for k in range(len(folds) - 1):
                a_, b_, c_, d_ = 2 * k, 2 * (k + 1), 2 * (k + 1) + 1, 2 * k + 1
                tri += [(a_, b_, c_), (a_, c_, d_)]
            m.add_smooth(BLACK, pos, tri)
    # the fly bars (battens) with their lanterns: some lit, all aimed at the acting area
    for yb in (31.0, 36.0, 44.0, 52.0):
        tube(m, IRON, [(-33.0, yb, 44.0), (33.0, yb, 44.0)], 0.06, n=6)
        for k in range(12):
            x = -30.25 + 5.5 * k
            hx, hy, hz = G.HOLO[0] - x, G.HOLO[1] - yb, (G.Z_STAGE + 8.0) - 43.5
            L = math.sqrt(hx * hx + hy * hy + hz * hz)
            d = (hx / L, hy / L, hz / L)
            c0 = np.array([x, yb, 43.6])
            c1 = c0 + 0.55 * np.array(d)
            from meshkit import frustum_smooth
            frustum_smooth(m, IRON, c0 - 0.1 * np.array(d), c1, 0.2, 0.2, n=10, caps=(True, False))
            if (k + int(yb)) % 2 == 0:
                frustum_smooth(m, FOOT, c1, c1 + 0.02 * np.array(d), 0.18, 0.18, n=10, caps=(False, True))
            beam(m, IRON, (x, yb, 44.0), tuple(c0), (1, 0, 0), 0.05, 0.05)
    # fly galleries along both side walls
    for sx in (1.0, -1.0):
        xa, xb = sorted((sx * 33.5, sx * G.SH_IN))
        abox(m, IRON, xa, xb, y0 + 1.0, y1 - 1.0, 27.8, 28.0)
        xr = sx * 33.55
        tube(m, IRON, [(xr, y0 + 1.0, 29.0), (xr, y1 - 1.0, 29.0)], 0.03, n=6)
        for k in range(9):
            yy = y0 + 1.0 + (y1 - y0 - 2.0) * k / 8.0
            tube(m, IRON, [(xr, yy, 28.0), (xr, yy, 29.0)], 0.025, n=6)
    return m


# ------------------------------------------------------------------------------------------------------ foyer & towers
FX0, FX1 = -G.FOYER_X + 0.4, G.FOYER_X - 0.4        # the foyer's inner faces
FY0, FY1 = G.Y_F0 + 0.4, G.Y_F1 - 0.4                # -63.6 .. -44.4
TOWER_DOOR_X = (G.TW_X0 + G.TW_T, G.TW_X0 + G.TW_T + G.TW_LAND)    # the doors from the foyer into the towers


def _wall_with_holes(m, mat, a, b, z0, z1, holes, tile, face_left=True, tile_v=None):
    """A vertical wall a->b (2D), z0..z1, with rectangular holes [(s0, s1, h0, h1)] (s along a->b in metres): cut into
    a grid at the holes' edges, cells inside a hole left out. Each cell's UV 0..1."""
    a, b = _np(a), _np(b)
    L = float(np.linalg.norm(b - a))
    d = (b - a) / L
    ss = {0.0, L}
    zz = {z0, z1}
    for s0, s1, h0, h1 in holes:
        ss |= {max(0.0, min(L, s0)), max(0.0, min(L, s1))}
        zz |= {max(z0, min(z1, h0)), max(z0, min(z1, h1))}
    ss, zz = sorted(ss), sorted(zz)
    for i in range(len(ss) - 1):
        for j in range(len(zz) - 1):
            sa, sb, za, zb = ss[i], ss[i + 1], zz[j], zz[j + 1]
            if sb - sa < 1e-4 or zb - za < 1e-4:
                continue
            sm, zm = (sa + sb) / 2.0, (za + zb) / 2.0
            if any(s0 <= sm <= s1 and h0 <= zm <= h1 for s0, s1, h0, h1 in holes):
                continue
            pa, pb = a + d * sa, a + d * sb
            nu = max(1, int(round((sb - sa) / tile)))
            nv = max(1, int(round((zb - za) / (tile_v or tile))))
            if face_left:
                cells_quad(m, mat, (pb[0], pb[1], za), (pa[0], pa[1], za), (pa[0], pa[1], zb), (pb[0], pb[1], zb), nu, nv)
            else:
                cells_quad(m, mat, (pa[0], pa[1], za), (pb[0], pb[1], za), (pb[0], pb[1], zb), (pa[0], pa[1], zb), nu, nv)


def _reveal(m, mat, a, b, depth_dir, depth, h0, h1, sill=False):
    """The reveal of a rectangular opening in a wall: the opening from a to b (2D, on the wall's face) going depth
    into the wall along depth_dir: its two sides (facing into the opening) and head (facing down)."""
    a, b, dd = _np(a), _np(b), _np(depth_dir)
    a2, b2 = a + dd * depth, b + dd * depth
    t = (b - a) / np.linalg.norm(b - a)
    # side at a faces +t, side at b faces -t
    vert_poly(m, mat, [(a[0], a[1], h0), (a2[0], a2[1], h0), (a2[0], a2[1], h1), (a[0], a[1], h1)], (t[0], t[1], 0.0))
    vert_poly(m, mat, [(b[0], b[1], h0), (b2[0], b2[1], h0), (b2[0], b2[1], h1), (b[0], b[1], h1)], (-t[0], -t[1], 0.0))
    vert_poly(m, mat, [(a[0], a[1], h1), (a2[0], a2[1], h1), (b2[0], b2[1], h1), (b[0], b[1], h1)], (0.0, 0.0, -1.0))
    if sill:
        vert_poly(m, mat, [(a[0], a[1], h0), (a2[0], a2[1], h0), (b2[0], b2[1], h0), (b[0], b[1], h0)], (0.0, 0.0, 1.0))


def _column(m, x, y, z0, h, r=0.62, shaft=MARBLE_G):
    """A column: a square gilded plinth, a dark green marble shaft, a gilded capital and abacus."""
    abox(m, GOLD_D, x - 1.0, x + 1.0, y - 1.0, y + 1.0, z0, z0 + 0.5)
    lathe(m, GOLD, [(0.95, 0.5), (0.95, 0.7), (0.8, 0.85), (r, 0.95)], n=24, center=(x, y, z0))
    lathe(m, shaft, [(r, 0.95), (r * 0.88, h - 1.6)], n=24, center=(x, y, z0))
    lathe(m, GOLD, [(r * 0.88, h - 1.6), (r * 0.95, h - 1.45), (r * 0.9, h - 1.3), (1.15, h - 0.5), (1.2, h - 0.45)], n=24,
          center=(x, y, z0))
    abox(m, GOLD, x - 1.25, x + 1.25, y - 1.25, y + 1.25, z0 + h - 0.45, z0 + h)


def _slab_sides(m, poly, z0, z1, mat=None):
    """The vertical edges of a slab (a polygon from z0 to z1), facing out of it."""
    pts = list(poly)
    if poly_area(pts) < 0:
        pts = pts[::-1]
    for k in range(len(pts)):
        a, b = pts[k], pts[(k + 1) % len(pts)]
        if math.hypot(b[0] - a[0], b[1] - a[1]) < 1e-6:
            continue
        # anticlockwise polygon: outside is right of a->b
        n = (b[1] - a[1], -(b[0] - a[0]))
        vert_poly(m, mat or CREAM, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (n[0], n[1], 0.0))


def _tower(m):
    """The east stair tower inside: its walls (doors at the foyer and the chamfer's passage at every tier), the floor,
    the ceiling, the spiral's flights and landings, the well's balustrade."""
    xi0, xi1 = G.TW_X0 + G.TW_T, G.TW_X1 - G.TW_T
    yi0, yi1 = G.TW_Y0 + G.TW_T, G.TW_Y1 - G.TW_T
    ch = 1.7                                   # the NW corner's chamfer
    top = G.TW_TOP
    floor_cells(m, MARBLE, xi0, xi1, yi0, yi1, 0.0, 2.0)
    floor_cells(m, CREAM, xi0, xi1, yi0, yi1, top, 6.0, up=False)
    pass_h = [(L, L + G.TOWER_DOOR_H) for L in G.TIER_L]
    # walls (faces in): south (the foyer's door at the SW corner), east, north (to the chamfer), the chamfer, west
    _wall_with_holes(m, CREAM, (xi1, yi0), (xi0, yi0), 0.0, top, [(xi1 - TOWER_DOOR_X[1], xi1 - TOWER_DOOR_X[0], 0.0, 3.0)], 3.0,
                     face_left=False)
    _wall_with_holes(m, CREAM, (xi1, yi1), (xi1, yi0), 0.0, top, [], 3.0, face_left=False)
    _wall_with_holes(m, CREAM, (xi0 + ch, yi1), (xi1, yi1), 0.0, top, [], 3.0, face_left=False)
    cl = math.hypot(ch, ch)
    _wall_with_holes(m, CREAM, (xi0, yi1 - ch), (xi0 + ch, yi1), 0.0, top, [(0.0, cl, h0, h1) for h0, h1 in pass_h], 3.0,
                     face_left=False)
    _wall_with_holes(m, CREAM, (xi0, yi0), (xi0, yi1 - ch), 0.0, top, [], 3.0, face_left=False)
    # the foyer's door through the wall between (gilded reveal)
    _reveal(m, GOLD_D, (TOWER_DOOR_X[0], FY1), (TOWER_DOOR_X[1], FY1), (0.0, 1.0), yi0 - FY1, 0.0, 3.0)
    # the passages: from the chamfer to the round wall's back at every tier
    cm = (xi0 + ch / 2.0, yi1 - ch / 2.0)
    ux, uy = G.passage_axis()
    ux, uy = -ux, -uy                                   # towards the hall
    dist = math.hypot(*cm) - G.R_WB
    px, py = -uy, ux
    hw = G.TOWER_DOOR_W / 2.0
    for L in G.TIER_L:
        p0l = (cm[0] + px * hw, cm[1] + py * hw)
        p0r = (cm[0] - px * hw, cm[1] - py * hw)
        p1l = (p0l[0] + ux * (dist + 0.05), p0l[1] + uy * (dist + 0.05))
        p1r = (p0r[0] + ux * (dist + 0.05), p0r[1] + uy * (dist + 0.05))
        # floor (up), ceiling (down), the two walls (facing in)
        flat_poly(m, CARPET, [p0l, p1l, p1r, p0r], L, up=True)
        flat_poly(m, CREAM, [p0l, p1l, p1r, p0r], L + G.TOWER_DOOR_H, up=False)
        vert_poly(m, CREAM, [(p0l[0], p0l[1], L), (p1l[0], p1l[1], L), (p1l[0], p1l[1], L + G.TOWER_DOOR_H),
                             (p0l[0], p0l[1], L + G.TOWER_DOOR_H)], (-px, -py, 0.0))
        vert_poly(m, CREAM, [(p0r[0], p0r[1], L), (p1r[0], p1r[1], L), (p1r[0], p1r[1], L + G.TOWER_DOOR_H),
                             (p0r[0], p0r[1], L + G.TOWER_DOOR_H)], (px, py, 0.0))
    # the spiral: flights (carpeted steps with gilded nosings, a sloping underside, the stringer on the well's side)
    for side, z0, z1 in G.tower_flights():
        (fx0, fx1, fy0, fy1), d = G.tower_flight_box(side, z0)
        run = G.TW_STEPS * G.TW_TREAD
        rise = (z1 - z0) / G.TW_STEPS
        # the flight's start (its lowest step's foot) along d
        if d[0] != 0:
            s_start = fx0 if d[0] > 0 else fx1
        else:
            s_start = fy0 if d[1] > 0 else fy1
        for j in range(G.TW_STEPS):
            a0, a1 = s_start + d[0] * G.TW_TREAD * j + d[1] * G.TW_TREAD * j, s_start + (d[0] + d[1]) * G.TW_TREAD * (j + 1)
            zt = z0 + rise * (j + 1)
            if d[0] != 0:
                xa, xb = sorted((s_start + d[0] * G.TW_TREAD * j, s_start + d[0] * G.TW_TREAD * (j + 1)))
                abox(m, CARPET_PLAIN, xa, xb, fy0, fy1, zt - rise - 0.12, zt)
                xn = xb if d[0] < 0 else xa
                abox(m, GOLD, xn - 0.02, xn + 0.02, fy0 + 0.1, fy1 - 0.1, zt - 0.04, zt + 0.005)
            else:
                ya, yb = sorted((s_start + d[1] * G.TW_TREAD * j, s_start + d[1] * G.TW_TREAD * (j + 1)))
                abox(m, CARPET_PLAIN, fx0, fx1, ya, yb, zt - rise - 0.12, zt)
                yn = yb if d[1] < 0 else ya
                abox(m, GOLD, fx0 + 0.1, fx1 - 0.1, yn - 0.02, yn + 0.02, zt - 0.04, zt + 0.005)
        # the underside: a sloping plane from under the first step to under the last
        if d[0] != 0:
            xs_, xe_ = s_start, s_start + d[0] * run
            q = [(xs_, fy0, z0 - 0.12), (xe_, fy0, z1 - 0.12 - rise), (xe_, fy1, z1 - 0.12 - rise), (xs_, fy1, z0 - 0.12)]
        else:
            ys_, ye_ = s_start, s_start + d[1] * run
            q = [(fx0, ys_, z0 - 0.12), (fx0, ye_, z1 - 0.12 - rise), (fx1, ye_, z1 - 0.12 - rise), (fx1, ys_, z0 - 0.12)]
        vert_poly(m, CREAM, q, (0.0, 0.0, -1.0) if True else None)
        # the balustrade along the well's side of the flight: a cream panel up to a gilded handrail 1 m over the nosings
        if side == "W":
            xw = fx1
            pa, pb = (xw, s_start), (xw, s_start + d[1] * run)
        elif side == "E":
            xw = fx0
            pa, pb = (xw, s_start), (xw, s_start + d[1] * run)
        elif side == "N":
            yw = fy0
            pa, pb = (s_start, yw), (s_start + d[0] * run, yw)
        else:
            yw = fy1
            pa, pb = (s_start, yw), (s_start + d[0] * run, yw)
        well_c = ((xi0 + xi1) / 2.0, (yi0 + yi1) / 2.0)
        nrm = np.array([well_c[0] - (pa[0] + pb[0]) / 2.0, well_c[1] - (pa[1] + pb[1]) / 2.0, 0.0])
        nrm /= np.linalg.norm(nrm)
        bot_a, bot_b = z0 - 0.4, z1 - 0.4 - rise
        top_a, top_b = z0 + 0.9, z1 + 0.9
        vert_poly(m, CREAM, [(pa[0], pa[1], bot_a), (pb[0], pb[1], bot_b), (pb[0], pb[1], top_b), (pa[0], pa[1], top_a)], nrm)
        off = -nrm * 0.12
        vert_poly(m, CREAM, [(pa[0] + off[0], pa[1] + off[1], bot_a), (pb[0] + off[0], pb[1] + off[1], bot_b),
                             (pb[0] + off[0], pb[1] + off[1], top_b), (pa[0] + off[0], pa[1] + off[1], top_a)], -nrm)
        tube(m, GOLD, [(pa[0] + off[0] / 2, pa[1] + off[1] / 2, top_a + 0.05), (pb[0] + off[0] / 2, pb[1] + off[1] / 2, top_b + 0.05)],
             0.06, n=8)
        tdir = np.array([pb[0] - pa[0], pb[1] - pa[1], 0.0])
        tdir /= np.linalg.norm(tdir)
        for (q, zb_, zt_, sg) in ((pa, bot_a, top_a, -1.0), (pb, bot_b, top_b, 1.0)):
            vert_poly(m, CREAM, [(q[0], q[1], zb_), (q[0] + off[0], q[1] + off[1], zb_), (q[0] + off[0], q[1] + off[1], zt_),
                                 (q[0], q[1], zt_)], tdir * sg)
        # its sloping underside between the two faces (facing down)
        bn = np.cross(tdir, np.array([off[0], off[1], 0.0]))
        vert_poly(m, CREAM, [(pa[0], pa[1], bot_a), (pb[0], pb[1], bot_b), (pb[0] + off[0], pb[1] + off[1], bot_b),
                             (pa[0] + off[0], pa[1] + off[1], bot_a)], (0.0, 0.0, -1.0))
        vert_poly(m, CREAM, [(pa[0], pa[1], top_a), (pb[0], pb[1], top_b), (pb[0] + off[0], pb[1] + off[1], top_b),
                             (pa[0] + off[0], pa[1] + off[1], top_a)], (0.0, 0.0, 1.0))
    # landings: the corner squares and the level pieces either side of every flight (carpeted top, cream underside)
    done = set()
    for corner, z in G.tower_landings():
        x0, x1, y0, y1 = G.tower_corner_box(corner)
        key = (corner, round(z, 3))
        if key in done:
            continue
        done.add(key)
        if corner == "NW":
            poly = [(x0, y0), (x1, y0), (x1, y1), (x0 + ch, y1), (x0, y1 - ch)]
        else:
            poly = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        if z > 0.01:
            flat_poly(m, CARPET, poly, z, up=True)
            flat_poly(m, CREAM, poly, z - 0.3, up=False)
            _slab_sides(m, poly, z - 0.3, z)
    for side, z0, z1 in G.tower_flights():
        lo, hi = G.tower_side_landing(side)
        for (bx0, bx1, by0, by1), z in ((lo, z0), (hi, z1)):
            if bx1 - bx0 < 0.05 or by1 - by0 < 0.05 or z < 0.01:
                continue
            floor_cells(m, CARPET, bx0, bx1, by0, by1, z, 1.2)
            floor_cells(m, CREAM, bx0, bx1, by0, by1, z - 0.3, 3.0, up=False)
            _slab_sides(m, [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)], z - 0.3, z)
    # the well's balustrade along the landings (level runs) at every level
    wx0, wx1, wy0, wy1 = xi0 + G.TW_LAND, xi1 - G.TW_LAND, yi0 + G.TW_LAND, yi1 - G.TW_LAND
    levels = sorted(set(round(z, 3) for _, z in G.tower_landings() if z > 0.01))
    for z in levels:
        for (pa, pb) in (((wx0, wy0), (wx1, wy0)), ((wx1, wy0), (wx1, wy1)), ((wx1, wy1), (wx0, wy1)), ((wx0, wy1), (wx0, wy0))):
            # only along the landings' edges (the flights' own balustrades cover the sides' middles)
            Lr = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
            t = ((pb[0] - pa[0]) / Lr, (pb[1] - pa[1]) / Lr)
            for (s0, s1) in ((0.0, (Lr - G.TW_STEPS * G.TW_TREAD) / 2.0), ((Lr + G.TW_STEPS * G.TW_TREAD) / 2.0, Lr)):
                qa = (pa[0] + t[0] * s0, pa[1] + t[1] * s0)
                qb = (pa[0] + t[0] * s1, pa[1] + t[1] * s1)
                nin = (t[1], -t[0])                    # into the well
                obox(m, CREAM, ((qa[0] + qb[0]) / 2 - nin[0] * 0.06, (qa[1] + qb[1]) / 2 - nin[1] * 0.06, z + 0.45),
                     (t[0], t[1], 0.0), (nin[0], nin[1], 0.0), ((s1 - s0) / 2.0, 0.06, 0.45))
                tube(m, GOLD, [(qa[0] - nin[0] * 0.06, qa[1] - nin[1] * 0.06, z + 0.95), (qb[0] - nin[0] * 0.06, qb[1] - nin[1] * 0.06, z + 0.95)],
                     0.06, n=8)


def foyer_mesh(name="cp_th_foyer"):
    m = Mesh(name)
    # floor, coffered ceiling
    floor_cells(m, MARBLE, FX0, FX1, FY0, FY1, 0.0, 2.0)
    floor_cells(m, COFFERS, FX0, FX1, FY0, FY1, G.FOYER_TOP, 4.0, up=False)
    # walls (faces in): the south wall with the bridge's door and two rows of tall windows, the north wall with the
    # doors into the stalls and the towers, the two ends
    win = []
    for xc in (-36.0, -26.0, -16.0, 16.0, 26.0, 36.0):
        win.append((xc - 2.0, xc + 2.0, 6.0, 16.0))
    south_holes = [(G.DOOR_MAIN_HW * -1, G.DOOR_MAIN_HW, 0.0, G.DOOR_MAIN_H)] + win
    # the south wall runs from east to west (faces north, into the foyer): s measured from the east end
    _wall_with_holes(m, ASHLAR, (FX1, FY0), (FX0, FY0), 0.0, G.FOYER_TOP,
                     [(FX1 - h1, FX1 - h0, z0, z1) for h0, h1, z0, z1 in south_holes], 2.4, face_left=False)
    north_holes = [(-G.DOOR_MAIN_HW, G.DOOR_MAIN_HW, 0.0, G.DOOR_MAIN_H), (TOWER_DOOR_X[0], TOWER_DOOR_X[1], 0.0, 3.0),
                   (-TOWER_DOOR_X[1], -TOWER_DOOR_X[0], 0.0, 3.0)]
    _wall_with_holes(m, DAMASK_FLAT, (FX0, FY1), (FX1, FY1), 0.0, G.FOYER_TOP,
                     [(h0 - FX0, h1 - FX0, z0, z1) for h0, h1, z0, z1 in north_holes], 2.4, face_left=False)
    _wall_with_holes(m, ASHLAR, (FX1, FY1), (FX1, FY0), 0.0, G.FOYER_TOP, [], 2.4, face_left=False)
    _wall_with_holes(m, ASHLAR, (FX0, FY0), (FX0, FY1), 0.0, G.FOYER_TOP, [], 2.4, face_left=False)
    # the windows: glass in the wall's middle, gilded reveals; the bridge's door: a gilded reveal through to the porch
    for h0, h1, z0, z1 in win:
        _reveal(m, GOLD_D, (h1, FY0), (h0, FY0), (0.0, -1.0), 0.4, z0, z1, sill=True)
        quad(m, GLASS, (h0, FY0 - 0.2, z0), (h1, FY0 - 0.2, z0), (h1, FY0 - 0.2, z1), (h0, FY0 - 0.2, z1))
        quad(m, GLASS, (h1, FY0 - 0.2, z0), (h0, FY0 - 0.2, z0), (h0, FY0 - 0.2, z1), (h1, FY0 - 0.2, z1))
    _reveal(m, GOLD_D, (G.DOOR_MAIN_HW, FY0), (-G.DOOR_MAIN_HW, FY0), (0.0, -1.0), 0.4, 0.0, G.DOOR_MAIN_H)
    # the doors into the stalls: a gilded passage through the foyer's wall and the round wall (to R 42)
    y_in = -math.sqrt(G.R_IN ** 2 - G.DOOR_MAIN_HW ** 2)
    for sx in (-1.0, 1.0):
        x = sx * G.DOOR_MAIN_HW
        vert_poly(m, GOLD_D, [(x, FY1, 0.0), (x, y_in, 0.0), (x, y_in, G.DOOR_MAIN_H), (x, FY1, G.DOOR_MAIN_H)], (-sx, 0.0, 0.0))
    quad(m, GOLD_D, (-G.DOOR_MAIN_HW, FY1, G.DOOR_MAIN_H), (-G.DOOR_MAIN_HW, y_in, G.DOOR_MAIN_H),
         (G.DOOR_MAIN_HW, y_in, G.DOOR_MAIN_H), (G.DOOR_MAIN_HW, FY1, G.DOOR_MAIN_H))
    floor_cells(m, MARBLE, -G.DOOR_MAIN_HW, G.DOOR_MAIN_HW, FY1, y_in + 0.6, 0.0, 2.0)
    # portieres: red velvet drawn to the sides of the stalls' doors, gold tie-backs
    for sx in (-1.0, 1.0):
        pos, uv = [], []
        for j in range(13):
            z = G.DOOR_MAIN_H + 0.3 - (G.DOOR_MAIN_H + 0.3) * j / 12.0
            w = 1.6 - 0.9 * math.sin(math.pi * min(1.0, (G.DOOR_MAIN_H + 0.3 - z) / (G.DOOR_MAIN_H * 0.6)) / 2) if z > 1.8 else 0.75
            for i in range(17):
                u = i / 16.0
                x = sx * (G.DOOR_MAIN_HW + 0.3) - sx * u * w
                pos.append((x, FY1 - 0.25 - 0.1 * math.sin(2 * math.pi * 5 * u), z))
        tri = []
        for j in range(12):
            for i in range(16):
                a, b, c, d = j * 17 + i, j * 17 + i + 1, (j + 1) * 17 + i + 1, (j + 1) * 17 + i
                tri += [(a, b, c), (a, c, d)]
        m.add_smooth(VELVET_C, pos, tri)
    # a gilded cornice round the ceiling and pilasters along the walls
    for (pa, pb, n_) in (((FX0, FY0), (FX1, FY0), (0, 1)), ((FX1, FY0), (FX1, FY1), (-1, 0)), ((FX1, FY1), (FX0, FY1), (0, -1)),
                         ((FX0, FY1), (FX0, FY0), (1, 0))):
        nx, ny = n_
        L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        t = ((pb[0] - pa[0]) / L, (pb[1] - pa[1]) / L)
        c = ((pa[0] + pb[0]) / 2 + nx * 0.25, (pa[1] + pb[1]) / 2 + ny * 0.25)
        obox(m, GOLD, (c[0], c[1], G.FOYER_TOP - 0.45), (t[0], t[1], 0.0), (nx, ny, 0.0), (L / 2.0, 0.25, 0.45))
        k = 0
        s = 2.0
        while s < L - 1.0:
            q = (pa[0] + t[0] * s + nx * 0.12, pa[1] + t[1] * s + ny * 0.12)
            # leave the doors and windows clear
            free = True
            for (xa, xb, z0, z1) in (south_holes if ny > 0 else north_holes if ny < 0 else []):
                if xa - 1.2 <= q[0] <= xb + 1.2:
                    free = False
            if free:
                obox(m, GOLD, (q[0], q[1], 9.6), (t[0], t[1], 0.0), (nx, ny, 0.0), (0.45, 0.12, 9.6))
                obox(m, GOLD, (q[0] + nx * 0.1, q[1] + ny * 0.1, 18.8), (t[0], t[1], 0.0), (nx, ny, 0.0), (0.65, 0.18, 0.5))
            s += 5.0
            k += 1
    # columns down the foyer's middle (the path from the bridge to the stalls between them)
    for xc in (-22.0, -10.0, 10.0, 22.0):
        _column(m, xc, -54.0, 0.0, G.FOYER_TOP)
    # the stair towers
    east = Mesh("east")
    _tower(east)
    merge_into(m, east)
    mirror_x_into(m, east)
    return m


# ------------------------------------------------------------------------------------------------------ exterior (r30b)
# The owner (2026-11-28, on seeing the first outside -- a portico, ashlar facades and a copper dome): the outside must
# not stand out as a building of its own: "make sure the outside design blends in with the rest of the palace structure
# ... so it doesn't look so incomplete", closer to the lift core, and the entrance enclosed: "remember we are in
# space". So the house is sealed in a hull of the station's own kind: smooth light-grey plating with dark ribs, a dark
# base band and a dark chamfered underside with a light-blue strip (as the core's spool), light-blue window bands round
# it (as the rings'). Two bodies: the foyer's wing in front (to z 23), tucked under the core's spool, and the hall's and
# the stage's body behind (to z 60). The foyer's front wall is the hull's: its door and its six windows open through
# it, and the Opera bridge's glass tube is sealed against it (build30_bridge.py) -- no porch, nothing open to space.
HULL = Material("th_hull", (0.78, 0.8, 0.84), rough=0.35, metal=0.2)
HULL_ROOF = Material("th_hull_roof", (0.6, 0.62, 0.66), rough=0.45, metal=0.2)
HULL_BAND = Material("th_hull_band", (0.09, 0.1, 0.12), rough=0.45, metal=0.4)
HULL_UNDER = Material("th_hull_under", (0.06, 0.065, 0.08), rough=0.6, metal=0.3)
HULL_GLOW = Material("th_hull_window_band", (0.55, 0.78, 1.0), rough=0.2, emissive=(0.35, 0.62, 1.0))

# the plans (anticlockwise seen from above); the wing's back edge (index 3) and the body's front edge (index 0) are the
# same line, y HULL_YM: no faces there below the wing's roof (inside), and never inset (the two bottoms meet there)
WING_PLAN = [(-G.HULL_HW + G.HULL_CF, G.HULL_Y0), (G.HULL_HW - G.HULL_CF, G.HULL_Y0), (G.HULL_HW, G.HULL_Y0 + G.HULL_CF),
             (G.HULL_HW, G.HULL_YM), (-G.HULL_HW, G.HULL_YM), (-G.HULL_HW, G.HULL_Y0 + G.HULL_CF)]
BODY_PLAN = [(-G.HULL_HW, G.HULL_YM), (G.HULL_HW, G.HULL_YM), (G.HULL_HW, G.HULL_Y1 - G.HULL_CB), (G.HULL_HW - G.HULL_CB, G.HULL_Y1),
             (-G.HULL_HW + G.HULL_CB, G.HULL_Y1), (-G.HULL_HW, G.HULL_Y1 - G.HULL_CB)]
# the underside's chamfer: from z -7 (full) to HULL_BOT, 8 m in; the strip of light on it
_CH = 8.0


def _chamfer(z):
    """The inset of the underside's chamfer at height z (0 from z -7 up)."""
    return max(0.0, _CH * (-7.0 - z) / (-7.0 - G.HULL_BOT))


def _edges(poly):
    """A convex polygon (anticlockwise from above) -> its edges: (start point, unit direction, inward normal)."""
    out = []
    for i in range(len(poly)):
        a, b = _np(poly[i]), _np(poly[(i + 1) % len(poly)])
        t = (b - a) / float(np.linalg.norm(b - a))
        out.append((a, t, np.array([-t[1], t[0]])))
    return out


def _inset_ring(edges, insets):
    """The polygon of `edges` each moved inwards by its inset: vertex i where edges i-1 and i meet."""
    pts = []
    for i in range(len(edges)):
        (a0, t0, n0), (a1, t1, n1) = edges[i - 1], edges[i]
        p0, p1 = a0 + n0 * insets[i - 1], a1 + n1 * insets[i]
        s, _ = np.linalg.solve(np.array([[t0[0], -t1[0]], [t0[1], -t1[1]]]), p1 - p0)
        pts.append(p0 + t0 * s)
    return pts


CORNER_INSET = 1.42      # a 45-degree corner's face moves in this much more than its neighbours': a chamfer of an
                         # 8 m bevel would otherwise turn inside out at the wing's 4 m corners (0.83 x 8 > 5.66)


def _hull_part(m, plan, rings, bottom_mat, fixed=(), corners=(), skip=lambda i, z0, z1: False):
    """A sealed body lofted up through `rings` [(z, inset, material of the band above it (of the roof, the last))]:
    every edge inset alike but those in `fixed` (never inset) and the cut corners (`corners`, CORNER_INSET more); its
    roof and its underside closed; `skip(edge, z0, z1)` leaves a band's face out (where another part's face is)."""
    E = _edges(plan)
    R = []
    for z, inset, mat in rings:
        ins = [0.0 if i in fixed else inset * (CORNER_INSET if i in corners else 1.0) for i in range(len(E))]
        R.append(([np.array([p[0], p[1], z]) for p in _inset_ring(E, ins)], z, mat))
    n = len(E)
    for k in range(len(R) - 1):
        lo, z0, mat = R[k]
        hi, z1, _ = R[k + 1]
        for i in range(n):
            if skip(i, z0, z1):
                continue
            quad(m, mat, lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i])
    top, ztop, roof_mat = R[-1]
    flat_poly(m, roof_mat, [(p[0], p[1]) for p in top], ztop, up=True)
    bot, zbot, _ = R[0]
    flat_poly(m, bottom_mat, [(p[0], p[1]) for p in bot], zbot, up=False)
    return R


def _under_rings():
    """The underside's chamfer as rings: dark, the strip of light, dark, then the dark base band (z -7 .. -5)."""
    return [(G.HULL_BOT, _chamfer(G.HULL_BOT), HULL_UNDER), (-10.0, _chamfer(-10.0), HULL_GLOW), (-9.4, _chamfer(-9.4), HULL_BAND),
            (-7.0, 0.0, HULL_BAND), (-5.0, 0.0, HULL)]


def _ribs(m, a, b, z0, z1, every=11.0, skip=()):
    """Dark ribs (0.4 m wide, 0.12 m proud) up a hull face a->b (outwards to the right of travel), every `every` m."""
    a, b = _np(a), _np(b)
    L = float(np.linalg.norm(b - a))
    t = (b - a) / L
    n = np.array([t[1], -t[0]])
    k = int(L // every)
    if k < 1:
        return
    for j in range(1, k + 1):
        s = L * j / (k + 1)
        if any(s0 <= s <= s1 for s0, s1 in skip):
            continue
        q = a + t * s + n * 0.06
        obox(m, HULL_BAND, (q[0], q[1], (z0 + z1) / 2.0), (t[0], t[1], 0.0), (n[0], n[1], 0.0), (0.2, 0.06, (z1 - z0) / 2.0))


def _member(m, mat, P, Q, s, side):
    """A square tube from P to Q (3D), s across, one face square to `side` (a horizontal direction across it)."""
    P, Q = _np(P), _np(Q)
    L = float(np.linalg.norm(Q - P))
    ex = (Q - P) / L
    ey = _np(side) - ex * float(np.dot(_np(side), ex))
    ey = ey / float(np.linalg.norm(ey))
    c = (P + Q) / 2.0
    obox(m, mat, tuple(c), tuple(ex), tuple(ey), (L / 2.0, s / 2.0, s / 2.0))


def _brace(m, k):
    """Truss arm k (G.BRACES): from its plate on the hull out to its plate on the ring's face -- four chords, a Pratt
    web in its two side planes (verticals and diagonals), ties across at every panel point."""
    (ax, ay), (dx, dy), _ = G.BRACES[k]
    A = np.array([ax, ay])
    d = np.array([dx, dy]) / math.hypot(dx, dy)
    lat = np.array([-d[1], d[0]])
    zb, zt = G.BRACE_Z
    zm = (zb + zt) / 2.0
    hw = G.BRACE_W / 2.0
    # the hull's face at the anchor (its outward normal): the plan edge the anchor is on
    nf = None
    for plan in (BODY_PLAN, WING_PLAN):
        for i in range(len(plan)):
            a, b = _np(plan[i]), _np(plan[(i + 1) % len(plan)])
            t = (b - a) / float(np.linalg.norm(b - a))
            n_out = np.array([t[1], -t[0]])
            if abs(float(np.dot(A - a, n_out))) < 1e-6 and -1e-6 <= float(np.dot(A - a, t)) <= float(np.linalg.norm(b - a)) + 1e-6:
                nf = n_out
                break
        if nf is not None:
            break
    assert nf is not None, ("brace anchor not on the hull's plan", k, A)
    # the ring's face at the arm's end: square to the station's axis (it is a ring round it)
    axis = np.array([G.AXIS_X, -G.V_C])
    B0 = A + d * G.brace_reach(k, zm)
    nr = (axis - B0) / float(np.linalg.norm(axis - B0))      # the face looks towards the axis

    def t_hull(e):
        return float(np.dot(-e * lat, nf)) / float(np.dot(d, nf))

    def t_ring(e, z):
        B = A + d * G.brace_reach(k, z)
        return float(np.dot(B - A - e * lat, nr)) / float(np.dot(d, nr))

    def at(t, e, z):
        q = A + d * t + lat * e
        return (q[0], q[1], z)
    emb_h = 0.4 / float(np.dot(d, nf))               # into the hull
    emb_r = 0.8 / abs(float(np.dot(d, nr)))          # into the ring's wall
    for e in (-hw, hw):
        for z in (zb, zt):
            _member(m, HULL, at(t_hull(e) - emb_h, e, z), at(t_ring(e, z) + emb_r, e, z), 0.8, (lat[0], lat[1], 0.0))
    # panel points along the middle, from the hull's plate to the ring's
    t0 = t_hull(0.0) + 0.6
    t1 = min(t_ring(-hw, zm), t_ring(hw, zm)) - 0.6
    n = max(2, int(round((t1 - t0) / 7.0)))
    ts = [t0 + (t1 - t0) * i / n for i in range(n + 1)]
    for e in (-hw, hw):
        for i, t in enumerate(ts):
            _member(m, HULL_ROOF, at(t, e, zb), at(t, e, zt), 0.45, (lat[0], lat[1], 0.0))
            if i < n:
                lo, hi = (t, ts[i + 1]) if i % 2 == 0 else (ts[i + 1], t)
                _member(m, HULL_ROOF, at(lo, e, zb), at(hi, e, zt), 0.45, (lat[0], lat[1], 0.0))
    for t in ts:
        for z in (zb, zt):
            _member(m, HULL_ROOF, at(t, -hw, z), at(t, hw, z), 0.4, (d[0], d[1], 0.0))
    # the plates: on the hull's face and on the ring's, a strip of light along each plate's top and foot
    for nrm, P0 in ((nf, A + nf * 0.25), (nr, B0 + nr * 0.25)):
        tang = np.array([-nrm[1], nrm[0]])
        obox(m, HULL_BAND, (P0[0], P0[1], zm), (nrm[0], nrm[1], 0.0), (tang[0], tang[1], 0.0),
             (0.3, hw + 1.0, (zt - zb) / 2.0 + 1.0))
        for z in (zb - 1.05, zt + 1.05):
            q = P0 + nrm * 0.32
            obox(m, HULL_GLOW, (q[0], q[1], z), (nrm[0], nrm[1], 0.0), (tang[0], tang[1], 0.0), (0.05, hw + 0.9, 0.08))


def exterior_mesh(name="cp_th_exterior"):
    m = Mesh(name)
    # the wing: the foyer's front wall is its front face (door and windows through it, below); a window band at z 13
    # on its other faces, a dark rim under its roof
    WR = G.WING_TOP - 1.4
    wing_rings = _under_rings() + [(13.0, 0.0, HULL_GLOW), (14.5, 0.0, HULL), (WR, 0.0, HULL_BAND), (G.WING_TOP, 0.0, HULL_ROOF)]
    _hull_part(m, WING_PLAN, wing_rings, HULL_UNDER, fixed=(3,), corners=(1, 5),
               skip=lambda i, z0, z1: i == 3 or (i == 0 and z0 >= -7.0))
    # its front face: the dark base band, the plating with the bridge's door and the foyer's six windows, the rim
    x0f, x1f, yf = WING_PLAN[0][0], WING_PLAN[1][0], G.HULL_Y0
    wins = [(xc - 2.0, xc + 2.0, 6.0, 16.0) for xc in (-36.0, -26.0, -16.0, 16.0, 26.0, 36.0)]
    holes = [(-G.DOOR_MAIN_HW, G.DOOR_MAIN_HW, 0.0, G.DOOR_MAIN_H)] + wins
    quad(m, HULL_BAND, (x0f, yf, -7.0), (x1f, yf, -7.0), (x1f, yf, -5.0), (x0f, yf, -5.0))
    _wall_with_holes(m, HULL, (x0f, yf), (x1f, yf), -5.0, WR, [(h0 - x0f, h1 - x0f, z0, z1) for h0, h1, z0, z1 in holes],
                     4.0, face_left=False)
    quad(m, HULL_BAND, (x0f, yf, WR), (x1f, yf, WR), (x1f, yf, G.WING_TOP), (x0f, yf, G.WING_TOP))
    # light-blue frames round the windows and the door (as the station's lit window frames)
    for h0, h1, z0, z1 in holes:
        zt = z1 + 0.25
        abox(m, HULL_GLOW, h0 - 0.25, h1 + 0.25, yf - 0.1, yf, z1, zt)
        if z0 > 0.0:
            abox(m, HULL_GLOW, h0 - 0.25, h1 + 0.25, yf - 0.1, yf, z0 - 0.25, z0)
        abox(m, HULL_GLOW, h0 - 0.25, h0, yf - 0.1, yf, max(z0 - 0.25, 0.0), zt)
        abox(m, HULL_GLOW, h1, h1 + 0.25, yf - 0.1, yf, max(z0 - 0.25, 0.0), zt)
    _ribs(m, WING_PLAN[2], WING_PLAN[3], -5.0, WR, every=10.0)
    _ribs(m, WING_PLAN[4], WING_PLAN[5], -5.0, WR, every=10.0)
    # the body: window bands at z 28 and 44, the dark rim at 53, the bevel up to the roof (5 m in)
    body_rings = _under_rings() + [(G.WING_TOP, 0.0, HULL), (28.0, 0.0, HULL_GLOW), (30.0, 0.0, HULL), (44.0, 0.0, HULL_GLOW),
                                   (45.2, 0.0, HULL), (53.0, 0.0, HULL_BAND), (55.0, 0.0, HULL), (G.BODY_TOP, 5.0, HULL_ROOF)]
    assert all(r0[0] < r1[0] for r0, r1 in zip(body_rings, body_rings[1:])), body_rings
    # (its front edge is the wing's back: inset only by the roof's bevel, and no faces below the wing's roof)
    E = _edges(BODY_PLAN)
    R = []
    for z, inset, mat in body_rings:
        ins = [(5.0 if z >= G.BODY_TOP else 0.0) if i == 0 else inset * (CORNER_INSET if i in (2, 4) else 1.0)
               for i in range(len(E))]
        R.append(([np.array([p[0], p[1], z]) for p in _inset_ring(E, ins)], z, mat))
    for k in range(len(R) - 1):
        lo, z0, mat = R[k]
        hi, z1, _ = R[k + 1]
        for i in range(len(E)):
            if i == 0 and z1 <= G.WING_TOP + 1e-6:
                continue
            quad(m, mat, lo[i], lo[(i + 1) % len(E)], hi[(i + 1) % len(E)], hi[i])
    flat_poly(m, HULL_ROOF, [(p[0], p[1]) for p in R[-1][0]], G.BODY_TOP, up=True)
    flat_poly(m, HULL_UNDER, [(p[0], p[1]) for p in R[0][0]], G.HULL_BOT, up=False)
    for i in range(1, len(BODY_PLAN)):
        a, b = BODY_PLAN[i], BODY_PLAN[(i + 1) % len(BODY_PLAN)]
        _ribs(m, a, b, -5.0, 53.0, every=11.0)
    _ribs(m, BODY_PLAN[0], BODY_PLAN[1], G.WING_TOP, 53.0, every=11.0)
    # r30b: the truss arms out to the ring round it (the owner: "support bracing going to the rings")
    for k in range(len(G.BRACES)):
        _brace(m, k)
    return m


UNDERSIDE = Material("th_underside", (0.07, 0.075, 0.09), rough=0.6, metal=0.3)
ROOF = Material("th_roof", (0.16, 0.17, 0.18), rough=0.8)
PANEL_DOOR = tex_mat("th_door_panel", "wood_panel", rough=0.4)


# ------------------------------------------------------------------------------------------------------ all
def build_all():
    out = {}
    out.update(seat_meshes())
    out["cp_th_tiers"] = tier_mesh()
    out["cp_th_hall"] = hall_mesh()
    out["cp_th_proscenium"] = proscenium_mesh()
    out["cp_th_curtains"] = curtains_mesh()
    out["cp_th_stage"] = stage_mesh()
    out["cp_th_foyer"] = foyer_mesh()
    out["cp_th_exterior"] = exterior_mesh()
    return out


INTERIOR = ("cp_th_seats_stalls_a", "cp_th_seats_stalls_b", "cp_th_seats_tiers_a", "cp_th_seats_tiers_b", "cp_th_tiers",
            "cp_th_hall", "cp_th_proscenium", "cp_th_curtains", "cp_th_stage", "cp_th_foyer")


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    models = build_all()
    total_v, total_t = 0, 0
    for key, mm in models.items():
        if only and key not in only:
            continue
        parts = {k: v[4] for k, v in mm.parts.items()}
        assert all(n < 65535 for n in parts.values()), (key, parts)
        v, t = mm.counts()
        total_v += v
        total_t += t
        lo, hi = mm.bounds()
        print("%-22s verts %6d tris %6d  box %s .. %s" % (key, v, t, np.round(lo, 2).tolist(), np.round(hi, 2).tolist()))
        mm.write_glb(os.path.join(outdir, key + ".glb"))
    print("total vertices %d, triangles %d, seats %s" % (total_v, total_t, G.counts()))
    if prev:
        from preview29 import render
        it = lambda keys: [(models[k], (0, 0, 0), 0) for k in keys]
        render(it(["cp_th_exterior"]), os.path.join(prev, "th_outside_sw.png"), eye=(-120, -190, 40), target=(0, -10, 20), fov=50)
        render(it(["cp_th_exterior"]), os.path.join(prev, "th_outside_ne.png"), eye=(110, 150, 60), target=(0, 0, 20), fov=55)
        render(it(["cp_th_exterior"]), os.path.join(prev, "th_outside_below.png"), eye=(60, -150, -40), target=(0, -20, 0), fov=55)
