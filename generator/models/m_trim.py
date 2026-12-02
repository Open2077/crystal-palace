"""m_trim (r37): purpose-built frames for every lift landing, doorway and storefront of the palace.

  python3 m_trim.py <trim_spec.json> <out dir> [--preview <png dir>]

The owner (2026-12-02): "fix all the edges around the whole crystal palace map some entrances and elevators for example
the frame around it isnt properly structured often looking slopy or outright unpolished and rushed fix it needs to look
perfect from all angles do a palace wide sweep for this issue and resolve everywhere".

Until r36 an opening's frame was stacked from game wall modules and pillars scaled into slabs (their bevels squashed,
their faces fighting where two met), glowing posts and loose light lines, and the palace's walls are thin panels: a door's
own frame poked through them, its leaves slid through the wall beside it. Each opening now gets ONE model made for it
(exact sizes from the build: build37_frames.py writes the spec, this script makes the models, NCWE imports them):

  lift      a landing door's surround: a metal reveal from 3 cm proud of the wall back to the door's face (the shaft
            unseen past the door's edges or over its head), a chamfered architrave round it with a light groove, a
            threshold plate. The common lift's call panel is framed in a widened jamb on its side (a lit window).
            Origin: the opening's middle on the wall's face at the floor; +y out of the doors (the landing).
  portal    the Grand, North and West Lifts' big portal: two chamfered columns and a lintel with a recessed sign band
            (the lift's letters stand in front of it, as before), a light line down each column's inner edge and a cove
            light under the lintel. Same origin and axes; x mirrors the lift's own (its spec gives model x).
  door      a door's portal: the thin wall made thick round the door (a block 0.30 / 0.60 m deep enclosing the door's
            own frame), pockets either side that the leaves slide into, a head block, chamfered edges, a light groove
            round the opening on both faces and a kick plate. Origin: the door's pivot at the floor, axes the door's.
  store     a storefront's frame: a deep surround round the whole opening (lining behind the sliding leaves' track, its
            architrave on the back face and over the head on both), a transom rail at the door's head, mullions beside
            the door's frame, kick rails. Origin: the opening's middle on the wall line at the floor; +y the face side.

  shaft     the lifts' shafts' wall: the station's wall module (6 x 0.2 x 4 m) as a plain slab with its face where the
            module's is and dark seams at its top and bottom edges -- every shaft piece (scaled into strips round the
            landing doors) takes it in place of the module, whose ledge and brackets squashed into odd bits.

Deterministic; every model's parts are < 65535 vertices.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, cbox, extrude_xz, prism, sweep  # noqa: E402

FRAME = Material("trim satin graphite", (0.085, 0.09, 0.098), rough=0.38, metal=0.6)
STEEL = Material("trim brushed steel", (0.60, 0.62, 0.64), rough=0.30, metal=0.92)
DARK = Material("trim black gloss", (0.012, 0.013, 0.016), rough=0.10, metal=0.5)
SHADOW = Material("trim shadow gap", (0.006, 0.006, 0.008), rough=0.9)
LIGHT_C = Material("trim light cyan", (0.3, 0.9, 1.0), rough=0.4, emissive=(0.28, 0.9, 1.0))
LIGHT_W = Material("trim light warm", (1.0, 0.86, 0.62), rough=0.4, emissive=(1.0, 0.82, 0.55))
LIGHT_V = Material("trim light violet", (0.62, 0.42, 1.0), rough=0.4, emissive=(0.58, 0.36, 1.0))
LIGHTS = {"cyan": LIGHT_C, "warm": LIGHT_W, "violet": LIGHT_V}
CORE = Material("lift core panel", (0.042, 0.046, 0.054), rough=0.55, metal=0.35)


def _u_path(a, top, z0=0.0):
    """The path round an opening's sides and head (x -a..a, floor to top), going up the left side: S points inward."""
    return [(-a, 0.0, z0), (-a, 0.0, top), (a, 0.0, top), (a, 0.0, z0)]


def _lane(m, mat, x0, x1, z0, z1, y0, y1):
    """A flat strip (a light or a gap) standing between y0 and y1."""
    box(m, mat, ((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)))


# ================================================================================================ lift surround
def lift_surround(s):
    """s: a (opening half-width), top, depth (wall face -> door face), door_half (the door's own half width), panel
    (model x of the call panel, or None), light (colour key)."""
    m = Mesh(s["key"])
    a, top, D = s["a"], s["top"], s["depth"]
    lin = max(0.02, a - s["door_half"] - 0.01)          # the lining's width (the gap beside the door, inside the opening)
    AW, AD, CH = 0.15, 0.05, 0.012                     # the architrave's width and depth, its chamfer
    prof = [(-AW, 0.0), (-AW, AD - CH), (-AW + CH, AD), (lin - CH, AD), (lin, AD - CH), (lin, -D), (0.0, -D), (0.0, 0.0)]
    panel = s.get("panel")
    if panel is None:
        sweep(m, FRAME, _u_path(a, top), prof, (0.0, 1.0, 0.0))
        lx = a + 0.075
        light_path = [(-lx, 0.0, 0.05), (-lx, 0.0, top + 0.075), (lx, 0.0, top + 0.075), (lx, 0.0, 0.05)]
        sweep(m, LIGHTS[s.get("light", "cyan")], light_path, [(-0.006, AD - 0.004), (0.006, AD - 0.004), (0.006, AD + 0.002),
                                                             (-0.006, AD + 0.002)], (0.0, 1.0, 0.0))
    else:
        # the call panel's side: the jamb widens into a plate that frames the panel's window
        side = 1.0 if panel > 0 else -1.0
        pw, ph, pz = s["panel_w"], s["panel_h"], s["panel_z"]
        outer = abs(panel) + pw / 2.0 + 0.10                # the plate's outer edge (from the door's middle)
        # the opening's lining and head (the surround's profile without its architrave on the panel side)
        sweep(m, FRAME, _u_path(a, top), [(0.0, 0.0), (lin, 0.0), (lin, -D), (0.0, -D)], (0.0, 1.0, 0.0), caps=True)
        # the architrave on the far side and over the head (to the plate)
        far = -side
        xa = far * a
        # far jamb: x from far*(a+AW) to far*a
        cbox(m, FRAME, (far * (a + AW / 2.0), AD / 2.0, (top + AW) / 2.0), (AW, AD, top + AW), ch=CH)
        # head: from the far jamb's outer edge to the plate's outer edge
        x_lo, x_hi = sorted((far * (a + AW), side * outer))
        cbox(m, FRAME, ((x_lo + x_hi) / 2.0, AD / 2.0, top + AW / 2.0), (x_hi - x_lo, AD, AW), ch=CH)
        # the plate beside the door: from the opening's edge to outer, floor to the head
        p0, p1 = a, outer
        zc = top / 2.0
        wx0, wx1 = abs(panel) - pw / 2.0, abs(panel) + pw / 2.0
        wz0, wz1 = pz - ph / 2.0, pz + ph / 2.0
        # four pieces round the window
        for (x0, x1, z0, z1) in ((p0, wx0, 0.0, top), (wx1, p1, 0.0, top), (wx0, wx1, 0.0, wz0), (wx0, wx1, wz1, top)):
            if x1 - x0 > 0.004 and z1 - z0 > 0.004:
                cbox(m, FRAME, (side * (x0 + x1) / 2.0, AD / 2.0, (z0 + z1) / 2.0), (x1 - x0, AD, z1 - z0), ch=0.004)
        # the window's reveal back to the panel's wall (WallY: 0.10 behind the face) and a light ring round it
        rv = s.get("panel_back", 0.10)
        for (x0, x1, z0, z1) in ((wx0 - 0.012, wx0, wz0, wz1), (wx1, wx1 + 0.012, wz0, wz1), (wx0, wx1, wz0 - 0.012, wz0),
                                 (wx0, wx1, wz1, wz1 + 0.012)):
            box(m, STEEL, (side * (x0 + x1) / 2.0, (AD - rv) / 2.0, (z0 + z1) / 2.0), (x1 - x0, AD + rv, z1 - z0))
        ring = 0.022
        for (x0, x1, z0, z1) in ((wx0 - ring - 0.012, wx0 - 0.012, wz0 - ring - 0.012, wz1 + ring + 0.012),
                                 (wx1 + 0.012, wx1 + ring + 0.012, wz0 - ring - 0.012, wz1 + ring + 0.012),
                                 (wx0 - 0.012, wx1 + 0.012, wz0 - ring - 0.012, wz0 - 0.012),
                                 (wx0 - 0.012, wx1 + 0.012, wz1 + 0.012, wz1 + ring + 0.012)):
            _lane(m, LIGHTS[s.get("light", "cyan")], side * x0, side * x1, z0, z1, AD, AD + 0.002)
        # the plate's outer edge chamfered (a steel edge strip) and the light groove up the far jamb and the head
        cbox(m, STEEL, (side * (outer - 0.006), AD / 2.0 + 0.001, top / 2.0), (0.012, AD + 0.002, top), ch=0.003)
        lc = LIGHTS[s.get("light", "cyan")]
        _lane(m, lc, far * (a + 0.068), far * (a + 0.082), 0.05, top + 0.075, AD, AD + 0.002)
        _lane(m, lc, min(far * (a + 0.082), side * (outer - 0.04)), max(far * (a + 0.082), side * (outer - 0.04)),
              top + 0.068, top + 0.082, AD, AD + 0.002)
    # the threshold: a steel plate from the door's face out over the wall line
    cbox(m, STEEL, (0.0, (0.03 - D) / 2.0, 0.0035), (2.0 * a, D + 0.03, 0.007), ch=0.002)
    return m


# ================================================================================================ lift portal
def _guard(m, x0, x1, y, z0, z1):
    """A steel edge guard (30 mm, chamfered) along a block's edge at (x0..x1, y, z0..z1): half in the block."""
    cbox(m, STEEL, ((x0 + x1) / 2.0, y, (z0 + z1) / 2.0), (max(0.03, x1 - x0), 0.03, max(0.03, z1 - z0)), ch=0.006)


def lift_portal(s):
    """s: cols [[x0, x1], ...] (model x of each column's faces: one or two), span [x_lo, x_hi] (the lintel's reach),
    H (the top), lint0 (the lintel's underside), depth (out from the wall face), light."""
    m = Mesh(s["key"])
    D, H, L0 = s["depth"], s["H"], s["lint0"]
    cols = sorted(sorted(c) for c in s["cols"])
    lo, hi = sorted(s["span"])
    lc = LIGHTS[s.get("light", "cyan")]
    for xa, xb in cols:
        w = xb - xa
        cbox(m, FRAME, ((xa + xb) / 2.0, D / 2.0, H / 2.0), (w, D, H), ch=0.02)
        # a light line in a shadow groove down the column's face, near the edge toward the door; a steel base
        inner = xb if abs(xb) < abs(xa) else xa
        gx = inner + (0.07 if inner == xa else -0.07)
        _lane(m, SHADOW, gx - 0.012, gx + 0.012, 0.16, H - 0.06, D, D + 0.001)
        _lane(m, lc, gx - 0.006, gx + 0.006, 0.18, H - 0.08, D + 0.001, D + 0.003)
        cbox(m, STEEL, ((xa + xb) / 2.0, D / 2.0 + 0.004, 0.06), (w + 0.008, D + 0.008, 0.12), ch=0.006)
    # the lintel over the span between (and beyond) the columns: recessed 4 mm behind their faces
    segs, x = [], lo
    for xa, xb in cols:
        if xa > x + 0.01:
            segs.append((x, xa))
        x = max(x, xb)
    if hi > x + 0.01:
        segs.append((x, hi))
    for xa, xb in segs:
        cbox(m, FRAME, ((xa + xb) / 2.0, (D - 0.004) / 2.0, (L0 + H) / 2.0), (xb - xa + 0.002, D - 0.004, H - L0), ch=0.01)
        bz0, bz1 = L0 + 0.12, H - 0.12
        if bz1 - bz0 > 0.2 and xb - xa > 0.6:
            _lane(m, DARK, xa + 0.12, xb - 0.12, bz0, bz1, D - 0.005, D + 0.001)
            _lane(m, STEEL, xa + 0.10, xb - 0.10, bz0 - 0.02, bz0, D - 0.005, D + 0.003)
            _lane(m, STEEL, xa + 0.10, xb - 0.10, bz1, bz1 + 0.02, D - 0.005, D + 0.003)
        _lane(m, lc, xa + 0.06, xb - 0.06, L0 - 0.002, L0, D - 0.10, D - 0.06)
    return m


# ================================================================================================ door portal
def door_portal(s):
    """s: x0, x1 (the opening's sides in the door's frame), top (the opening's head), x_lo, x_hi (the block's ends: the
    pockets), z_top (the block's top), depth (half the block's depth), light. One seamless block (the wall made thick
    round the door) with steel guards on its edges, a steel reveal in the opening, light lines and kick plates."""
    m = Mesh(s["key"])
    x0, x1, top = s["x0"], s["x1"], s["top"]
    xl, xh, zt, d = s["x_lo"], s["x_hi"], s["z_top"], s["depth"]
    lc = LIGHTS[s.get("light", "cyan")]
    extrude_xz(m, FRAME, [(xl, 0.0), (x0, 0.0), (x0, top), (x1, top), (x1, 0.0), (xh, 0.0), (xh, zt), (xl, zt)], -d, d)
    # the reveal: steel linings 3 mm proud of the opening's sides and head (the door's frame 7+ mm clear of them)
    box(m, STEEL, (x0 + 0.0005, 0.0, top / 2.0), (0.005, 2.0 * d - 0.04, top))
    box(m, STEEL, (x1 - 0.0005, 0.0, top / 2.0), (0.005, 2.0 * d - 0.04, top))
    box(m, STEEL, ((x0 + x1) / 2.0, 0.0, top - 0.0005), (x1 - x0 - 0.002, 2.0 * d - 0.04, 0.005))
    for sy in (-1.0, 1.0):
        y = sy * d
        # edge guards: the block's outer verticals and top, the opening's sides and head
        _guard(m, xl, xl, y, 0.0, zt - 0.015)
        _guard(m, xh, xh, y, 0.0, zt - 0.015)
        _guard(m, xl - 0.015, xh + 0.015, y, zt, zt)
        _guard(m, x0, x0, y, 0.0, top - 0.015)
        _guard(m, x1, x1, y, 0.0, top - 0.015)
        _guard(m, x0 - 0.015, x1 + 0.015, y, top, top)
        # a light line round the opening, 9 cm out from its edges; kick plates on the pockets' feet
        g = 0.09
        ya, yb = sorted((y, sy * (d + 0.002)))
        _lane(m, lc, x0 - g - 0.006, x0 - g + 0.006, 0.14, top + g, ya, yb)
        _lane(m, lc, x1 + g - 0.006, x1 + g + 0.006, 0.14, top + g, ya, yb)
        if zt - top > g + 0.03:
            _lane(m, lc, x0 - g - 0.006, x1 + g + 0.006, top + g - 0.006, top + g + 0.006, ya, yb)
        for xa, xb in ((xl + 0.03, x0 - g - 0.03), (x1 + g + 0.03, xh - 0.03)):
            if xb - xa > 0.1:
                _lane(m, STEEL, xa, xb, 0.0, 0.10, *sorted((y, sy * (d + 0.004))))
    return m


# ================================================================================================ storefront frame
def store_frame(s):
    """s: W, H (the opening), door_half (the door frame's half width), head (the door's head), front (the face side's
    reach: the leaves' track starts beyond it), back (the wall's depth behind the line), leaves_reach (|x| the leaves
    reach when open)."""
    m = Mesh(s["key"])
    W, H = s["W"], s["H"]
    a = W / 2.0
    back, front = s["back"], s["front"]
    lc = LIGHTS[s.get("light", "cyan")]
    # the surround: a lining over the opening's edges from the wall's back to the face line, an architrave on the back
    # face; over the head the architrave on both faces (the leaves never reach up there)
    prof_side = [(-0.16, -back), (-0.16, -back - 0.05), (0.06, -back - 0.05), (0.06, front), (0.0, front), (0.0, -back)]
    sweep(m, FRAME, _u_path(a, H), prof_side, (0.0, 1.0, 0.0))
    # the head's face-side architrave (over the head only, clear of the leaves)
    cbox(m, FRAME, (0.0, front + 0.025, H + 0.08), (W + 0.32, 0.05, 0.16), ch=0.01)
    _lane(m, lc, -a + 0.04, a - 0.04, H + 0.074, H + 0.086, front + 0.05, front + 0.052)
    # the transom rail at the door's head: full width, deep, under the transom glass
    hz = s["head"]
    cbox(m, FRAME, (0.0, (front - back) / 2.0 - 0.01, hz + 0.08), (W, back + front - 0.02, 0.16), ch=0.012)
    _lane(m, lc, -a + 0.05, a - 0.05, hz - 0.002, hz, (front - back) / 2.0 - 0.04, (front - back) / 2.0 + 0.0)
    # mullions beside the door's frame (behind the leaves' track) and kick rails under the side glass
    dh = s["door_half"]
    for sx in (-1.0, 1.0):
        x = sx * (dh + 0.06)
        if abs(x) + 0.06 < a - 0.06:
            cbox(m, FRAME, (x, (-back + 0.0) / 2.0, hz / 2.0), (0.12, back, hz), ch=0.01)
            xa, xb = sorted((sx * (dh + 0.12), sx * (a - 0.06)))
            if xb - xa > 0.1:
                cbox(m, FRAME, ((xa + xb) / 2.0, -back / 2.0, 0.075), (xb - xa, back, 0.15), ch=0.008)
                _lane(m, STEEL, xa, xb, 0.149, 0.152, -back, 0.0)
    return m


# ================================================================================================ mullion
def mullion(s):
    """s: w, d (the bar's width and depth), light. A 1 m bar standing on its foot, chamfered on its four upright edges
    only (placed scaled along its height: nothing of it distorts), a light line down its front face (+y)."""
    m = Mesh(s["key"])
    w, d, ch = s["w"], s["d"], 0.012
    poly = [(-w / 2.0 + ch, -d / 2.0), (w / 2.0 - ch, -d / 2.0), (w / 2.0, -d / 2.0 + ch), (w / 2.0, d / 2.0 - ch),
            (w / 2.0 - ch, d / 2.0), (-w / 2.0 + ch, d / 2.0), (-w / 2.0, d / 2.0 - ch), (-w / 2.0, -d / 2.0 + ch)]
    prism(m, FRAME, poly, 0.0, 1.0)
    _lane(m, LIGHTS[s.get("light", "cyan")], -0.006, 0.006, 0.03, 0.97, d / 2.0, d / 2.0 + 0.002)
    return m


def _quad(m, mat, c, nrm):
    """One flat quad: corners c (4 points in order round it), facing nrm (counter-clockwise seen from that side)."""
    c = np.asarray(c, dtype=np.float64)
    nrm = np.asarray(nrm, dtype=np.float64)
    tri = [[0, 1, 2], [0, 2, 3]]
    if np.dot(np.cross(c[1] - c[0], c[2] - c[0]), nrm) < 0:
        tri = [[0, 2, 1], [0, 3, 2]]
    m.add(mat, c, np.tile(nrm, (4, 1)), tri)


def shaft_panel(s):
    """s: w, h (the game's wall module this stands in for: local x -w..0, z 0..h), face (its face's y), seam.
    The lifts' shafts were the station's wall module (int_mlt_jp_arasaka_a_wall_a_l600, 6 x 0.2 x 4 m) scaled into strips
    round every landing door and up every shaft: its ledge, brackets and seams squashed into odd bits beside the frames.
    This is the same slab, plain: its face at `face` (+y, where the module's is), its edges closed back to y = 0, a dark
    seam along its top and bottom edges (the panel rows' joints). No back face: the module has none, and the shafts set
    two pieces back to back (one facing out, one facing the shaft) -- a back face would fight the other's face."""
    m = Mesh(s["key"])
    w, h, f, g = s["w"], s["h"], s["face"], s["seam"]
    for mat, z0, z1 in ((SHADOW, 0.0, g), (CORE, g, h - g), (SHADOW, h - g, h)):
        _quad(m, mat, [(-w, f, z0), (0.0, f, z0), (0.0, f, z1), (-w, f, z1)], (0.0, 1.0, 0.0))
    _quad(m, CORE, [(-w, 0.0, 0.0), (-w, f, 0.0), (-w, f, h), (-w, 0.0, h)], (-1.0, 0.0, 0.0))
    _quad(m, CORE, [(0.0, 0.0, 0.0), (0.0, f, 0.0), (0.0, f, h), (0.0, 0.0, h)], (1.0, 0.0, 0.0))
    _quad(m, CORE, [(-w, 0.0, h), (0.0, 0.0, h), (0.0, f, h), (-w, f, h)], (0.0, 0.0, 1.0))
    _quad(m, CORE, [(-w, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, f, 0.0), (-w, f, 0.0)], (0.0, 0.0, -1.0))
    return m


BUILDERS = {"lift": lift_surround, "portal": lift_portal, "door": door_portal, "store": store_frame, "mullion": mullion,
            "shaft": shaft_panel}


def build_all(spec):
    return {v["key"]: BUILDERS[v["kind"]](v) for v in spec["models"]}


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    outdir = sys.argv[2]
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    models = build_all(spec)
    for key, mm in sorted(models.items()):
        parts = {k: v[4] for k, v in mm.parts.items()}
        assert all(n < 65535 for n in parts.values()), (key, parts)
        mm.write_glb(os.path.join(outdir, key + ".glb"))
        lo, hi = mm.bounds()
        print("%-28s verts %6d tris %6d  %s .. %s" % ((key,) + mm.counts() + (np.round(lo, 3), np.round(hi, 3))))
    if prev:
        from preview29 import render
        for v in spec["models"]:
            mm = models[v["key"]]
            lo, hi = mm.bounds()
            c = (lo + hi) / 2.0
            ext = float(max(hi - lo))
            render([(mm, (0, 0, 0), 0)], os.path.join(prev, v["key"] + ".png"),
                   eye=(c[0] + ext * 0.55, c[1] + ext * 0.9, c[2] + ext * 0.25), target=tuple(c), fov=50)
