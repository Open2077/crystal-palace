"""hullkit (r44): plated structures for the palace's outside -- decks, drums and railings with metre UVs, for the plating
sheets of m_hulltex.py. Slots (materials by name) get their textures in the project (build44_station.py): a mesh only says
which slot a face wears."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh  # noqa: E402

PLATE, BAND, LAMP, STRIPE = 64.0, 16.0, 1.0, 4.0          # metres a tile
FLAT = {"plate_a": (0.45, 0.45, 0.43), "plate_b": (0.45, 0.40, 0.33), "plate_c": (0.24, 0.245, 0.26), "plate_d": (0.3, 0.18, 0.12),
        "plate_e": (0.52, 0.52, 0.51), "band": (0.5, 0.51, 0.52), "hull_line_w": (1.0, 0.85, 0.6), "hull_line_a": (1.0, 0.67, 0.0),
        "hull_line_c": (0.1, 0.6, 1.0), "hazard": (0.7, 0.55, 0.05), "hull_glow": (1.0, 0.8, 0.5)}


def slot(name):
    return Material(name, FLAT.get(name, (0.5, 0.5, 0.5)), rough=0.5, metal=0.1)


def size_of(name):
    return PLATE if name.startswith("plate") else BAND if name == "band" else STRIPE if name == "hazard" else LAMP


def quad(m, name, a, b, c, d, n, uv, size=None):
    """corners a b c d in order round the face, normal n, uv in metres"""
    s = size or size_of(name)
    a, b, c, d, n = (np.asarray(q, float) for q in (a, b, c, d, n))
    tri = np.array([[0, 1, 2], [0, 2, 3]])
    if np.cross(b - a, c - a) @ n < 0:
        tri = tri[:, ::-1]
    m.add(slot(name), [a, b, c, d], np.tile(n, (4, 1)), tri, np.asarray(uv, float) / s)


def pt(r, th, z):
    return np.array([r * math.cos(th), r * math.sin(th), z])


def annulus(m, name, r0, r1, z, up=True, n=72, a0=0.0, a1=360.0, tone=None):
    k = max(1, int(round(n * (a1 - a0) / 360.0)))
    rm = (r0 + r1) / 2.0
    for i in range(k):
        t0, t1 = math.radians(a0 + (a1 - a0) * i / k), math.radians(a0 + (a1 - a0) * (i + 1) / k)
        u0, u1 = t0 * rm, t1 * rm
        q = 1.0 if up else -1.0                             # (what is written on a sheet reads the right way round from either side)
        quad(m, tone(i, k) if tone else name, pt(r0, t0, z), pt(r1, t0, z), pt(r1, t1, z), pt(r0, t1, z), (0, 0, q),
             [(q * u0, r0), (q * u0, r1), (q * u1, r1), (q * u1, r0)])


def drum(m, name, r, z0, z1, out=True, n=72, a0=0.0, a1=360.0, r1=None, tone=None):
    """an upright (or, with r1 at the top, leaning) wall"""
    k = max(1, int(round(n * (a1 - a0) / 360.0)))
    r1 = r if r1 is None else r1
    for i in range(k):
        t0, t1 = math.radians(a0 + (a1 - a0) * i / k), math.radians(a0 + (a1 - a0) * (i + 1) / k)
        tm = (t0 + t1) / 2
        slope = math.atan2(r - r1, z1 - z0)
        q = 1.0 if out else -1.0
        nr = np.array([math.cos(tm) * math.cos(slope), math.sin(tm) * math.cos(slope), math.sin(slope)]) * q
        L = math.hypot(z1 - z0, r1 - r)
        quad(m, tone(i, k) if tone else name, pt(r, t0, z0), pt(r, t1, z0), pt(r1, t1, z1), pt(r1, t0, z1), nr,
             [(q * t0 * r, 0), (q * t1 * r, 0), (q * t1 * r, -L), (q * t0 * r, -L)])


def box(m, name, c, size, yaw=0.0, faces="xXyYzZ"):
    c = np.asarray(c, float)
    h = np.asarray(size, float) / 2.0
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    R = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1.0]])
    for ax, sgn, key in ((0, -1, "x"), (0, 1, "X"), (1, -1, "y"), (1, 1, "Y"), (2, -1, "z"), (2, 1, "Z")):
        if key not in faces:
            continue
        a, b = [(1, 2), (0, 2), (0, 1)][ax]
        q = []
        for sa_, sb_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v = np.zeros(3)
            v[ax], v[a], v[b] = sgn * h[ax], sa_ * h[a], sb_ * h[b]
            q.append(v)
        nn = np.zeros(3)
        nn[ax] = sgn
        f = -sgn if ax == 1 else sgn                        # u runs to the right of whoever looks at the side
        uv = [(f * (v[a] + c[a]), -(v[b] + c[b])) for v in q]
        quad(m, name, *[c + R @ v for v in q], R @ nn, uv)


def rail(m, r, z, n=72, h=1.1, a0=0.0, a1=360.0, posts=2, name="band"):
    """a round railing: two bars and posts"""
    k = max(1, int(round(n * (a1 - a0) / 360.0)))
    for i in range(k):
        t0, t1 = math.radians(a0 + (a1 - a0) * i / k), math.radians(a0 + (a1 - a0) * (i + 1) / k)
        tm = (t0 + t1) / 2
        L = 2 * r * math.sin((t1 - t0) / 2)
        for zz, d in ((h, 0.09), (h * 0.52, 0.06)):
            c = pt(r * math.cos((t1 - t0) / 2), tm, z + zz)
            box(m, name, c, (d, L, d), math.degrees(tm), faces="xXzZ")
        for j in range(posts):
            t = t0 + (t1 - t0) * (j + 0.5) / posts
            box(m, name, pt(r, t, z + h / 2), (0.07, 0.07, h), math.degrees(t), faces="xXyY")
