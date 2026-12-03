"""m_checkpoint (r37.3): the Sky Port's arrival checkpoints -- framed glass sides and the scanners' red light curtains.

  python3 m_checkpoint.py <out dir> [--preview <png dir>]

The owner (2026-12-02): "make a better frame around the glass for all 3 arrival dock entrance/exits with the scanners rn it
looks rushed also i dont see the red scanner lines between each walk way row" (the scanners of Arasaka Tower's lobby).

  cp_cp_glass     one side of a checkpoint (it replaces r28's glass wall module stretched to 7.4 x 3.6 m, its own frame
                  squashed with it): five clear panes between brushed-steel mullions on a graphite base rail, a head rail
                  with a cyan line under it, end posts at both ends. Built along +x from 0 to LEN, its face to -y and +y,
                  origin: the floor under its first end post's middle.
  cp_scan_curtain the red light curtain in a scanner gate's walk-through (r28's arasaka_security_gate_a: posts 0.4 m wide at
                  +-0.75 m, so 1.10 m clear): seven red lines across it from post to post, a red edge up each post's inner
                  face, a faint red sheet of light. Origin: the floor under the opening's middle; across x, facing +-y.
  (r37.3's cp_scan_sweep, a bright line a client would sweep up and down a curtain, is not placed: Open77 cannot move a
  custom model on the game's 2.31 build. It is kept here, unused.)
Deterministic.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh, box, cbox  # noqa: E402

LEN, H = 7.4, 3.6            # a checkpoint side (r28's glass collision: 7.4 x 3.7 m)
POST, MULL, RAIL_B, RAIL_T = 0.12, 0.07, 0.14, 0.16
PANES = 5
OPEN_W, CURTAIN_Z0, CURTAIN_Z1, LINES = 1.10, 0.22, 2.30, 7

STEEL = Material("checkpoint brushed steel", (0.60, 0.62, 0.64), rough=0.30, metal=0.92)
GRAPHITE = Material("checkpoint graphite", (0.06, 0.065, 0.07), rough=0.40, metal=0.7)
GLASS = Material("checkpoint glass", (0.70, 0.82, 0.90), rough=0.03, metal=0.0, alpha=0.18)
CYAN = Material("checkpoint led cyan", (0.25, 0.9, 1.0), rough=0.4, emissive=(0.25, 0.92, 1.0))
RED = Material("checkpoint scan red", (1.0, 0.06, 0.05), rough=0.4, emissive=(1.0, 0.05, 0.04))
RED_SHEET = Material("checkpoint scan red glass", (1.0, 0.10, 0.08), rough=0.05, metal=0.0, alpha=0.08)


def glass_side():
    m = Mesh("cp_cp_glass")
    # base rail (graphite) and head rail (steel) with a cyan line under it
    cbox(m, GRAPHITE, (LEN / 2.0, 0, RAIL_B / 2.0), (LEN, 0.10, RAIL_B), ch=0.008)
    cbox(m, STEEL, (LEN / 2.0, 0, H - RAIL_T / 2.0), (LEN, 0.11, RAIL_T), ch=0.008)
    for sy in (-1, 1):
        box(m, CYAN, (LEN / 2.0, sy * 0.056, H - RAIL_T - 0.006), (LEN - 2 * POST, 0.004, 0.012))
    # end posts and mullions
    for x in (POST / 2.0, LEN - POST / 2.0):
        cbox(m, STEEL, (x, 0, H / 2.0), (POST, 0.12, H), ch=0.01)
    pane = (LEN - 2 * POST - (PANES - 1) * MULL) / PANES
    x = POST
    for k in range(PANES):
        box(m, GLASS, (x + pane / 2.0, 0, (RAIL_B + H - RAIL_T) / 2.0), (pane, 0.02, H - RAIL_B - RAIL_T))
        x += pane
        if k < PANES - 1:
            cbox(m, STEEL, (x + MULL / 2.0, 0, H / 2.0), (MULL, 0.09, H - 0.02), ch=0.006)
            x += MULL
    return m


def curtain():
    m = Mesh("cp_scan_curtain")
    w = OPEN_W
    for k in range(LINES):
        z = CURTAIN_Z0 + (CURTAIN_Z1 - CURTAIN_Z0) * k / (LINES - 1.0)
        box(m, RED, (0, 0, z), (w, 0.008, 0.008))
    for sx in (-1, 1):
        box(m, RED, (sx * (w / 2.0 - 0.004), 0, (CURTAIN_Z0 + CURTAIN_Z1) / 2.0), (0.008, 0.02, CURTAIN_Z1 - CURTAIN_Z0 + 0.04))
    box(m, RED_SHEET, (0, 0, (CURTAIN_Z0 + CURTAIN_Z1) / 2.0), (w - 0.02, 0.002, CURTAIN_Z1 - CURTAIN_Z0))
    return m


def sweep():
    m = Mesh("cp_scan_sweep")
    box(m, RED, (0, 0, 0), (OPEN_W - 0.02, 0.012, 0.022))
    return m


def build_all():
    return {"cp_cp_glass": glass_side(), "cp_scan_curtain": curtain(), "cp_scan_sweep": sweep()}


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    models = build_all()
    for key, mm in models.items():
        mm.write_glb(os.path.join(outdir, key + ".glb"))
        lo, hi = mm.bounds()
        print("%-16s verts %6d tris %6d  bounds %s .. %s" % ((key,) + mm.counts() + (np.round(lo, 3), np.round(hi, 3))))
    if prev:
        from preview29 import render
        render([(models["cp_cp_glass"], (0, 0, 0), 0), (models["cp_scan_curtain"], (3.0, 2.0, 0), 0)],
               os.path.join(prev, "checkpoint.png"), eye=(3.7, -7.0, 2.2), target=(3.7, 0, 1.6), fov=60)
