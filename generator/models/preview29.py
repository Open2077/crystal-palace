"""preview29 (r29): a quick look at a model without the game -- painter's-algorithm rendering of a meshkit Mesh (or
several, each with an offset and yaw) to a PNG: perspective camera, one sun plus ambient, emissive materials glow,
glass drawn see-through. Not used by the build; for checking models while making them.
"""
import math

import numpy as np
from PIL import Image, ImageDraw


def _mat_color(mat):
    c = np.array(mat.color[:3], dtype=np.float64)
    # linear -> sRGB-ish for display
    return np.clip(c, 0, 1) ** (1 / 2.2)


def render(items, out, eye, target, fov=50.0, size=(1200, 900), bg=(18, 22, 34), sun=(0.4, -0.5, 0.8), floor=None):
    """items: [(mesh, (dx, dy, dz), yaw_deg)]; eye/target in the game frame (z up)."""
    W, Hh = size
    eye, target = np.array(eye, float), np.array(target, float)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    f = 0.5 * Hh / math.tan(math.radians(fov) / 2)
    sun = np.array(sun, float)
    sun /= np.linalg.norm(sun)
    polys = []
    for mesh, off, yaw in items:
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        for mname, (P_, N_, U_, T_, _) in mesh.parts.items():
            mat = mesh.mats[mname]
            base = _mat_color(mat)
            emis = np.array(mat.emissive, float) if mat.emissive is not None else None
            glass = "glass" in mat.name
            double = getattr(mat, "double", False)
            pos = np.concatenate(P_) @ R.T + np.array(off, float)
            tri = np.concatenate(T_)
            a, b, cc = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
            n = np.cross(b - a, cc - a)
            nl = np.linalg.norm(n, axis=1, keepdims=True)
            nl[nl < 1e-12] = 1
            n /= nl
            cen = (a + b + cc) / 3.0
            view = cen - eye
            facing = np.einsum("ij,ij->i", n, view) < 0
            for k in range(len(tri)):
                nk = n[k] if facing[k] else -n[k]
                if not facing[k] and not (double or glass):
                    continue
                pts = []
                ok = True
                for v in (a[k], b[k], cc[k]):
                    d = v - eye
                    zc = np.dot(d, fwd)
                    if zc < 0.05:
                        ok = False
                        break
                    pts.append((W / 2 + f * np.dot(d, right) / zc, Hh / 2 - f * np.dot(d, up) / zc))
                if not ok:
                    continue
                depth = np.dot(cen[k] - eye, fwd)
                if emis is not None and np.max(emis) > 0:
                    col = np.clip(np.maximum(base, np.clip(emis, 0, 1) ** (1 / 2.2)) * 1.05, 0, 1)
                else:
                    lam = max(0.0, float(np.dot(nk, sun)))
                    spec = 0.0
                    if mat.metal > 0.3:
                        h = sun - (cen[k] - eye) / max(1e-9, np.linalg.norm(cen[k] - eye))
                        h /= max(1e-9, np.linalg.norm(h))
                        spec = max(0.0, float(np.dot(nk, h))) ** (8 + 40 * (1 - mat.rough)) * 0.6
                    col = np.clip(base * (0.28 + 0.8 * lam) + spec, 0, 1)
                alpha = 70 if glass else 255
                polys.append((depth, pts, tuple(int(255 * x) for x in col) + (alpha,)))
    polys.sort(key=lambda t: -t[0])
    img = Image.new("RGBA", size, bg + (255,))
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(img, "RGBA")
    for depth, pts, col in polys:
        dr.polygon(pts, fill=col)
    img.convert("RGB").save(out)
    return len(polys)
