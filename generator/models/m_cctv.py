"""m_cctv (r37.3, r37.4: not mirrored): the CCTV walls' pictures -- what each camera sees, drawn into the screens themselves.

  python3 m_cctv.py <stills dir> <layout.json> <out dir> [--png <dir>]

The owner (2026-12-02): "make the cctv screens render the cameras screen ... when i move around i can visually see the
screens moving like they arent properly anchored to the mesh frame fix ... it should be stuck frozen on the mesh frame".

The live feeds (server/cctv.lua: Open77's remote cameras) need a game whose secondary-view renderer runs; where it does not,
the twelve screens of the two CCTV walls (the Head Admin Dome's monitoring office, CCTV 1..6, and the maintenance
level's security office, CCTV 7..12) showed nothing of the cameras. Now each screen is a picture of the cameras: a still
of each camera's view, taken in NCWE Studio at its lens (its pose and field of view: layout r28b.cctv.cameras) from every
palace project round it, cut to 16:9, graded as a security feed (cool, contrasty, grain, scan lines, a vignette) and
labelled (the camera, its place, REC). Screens 1..5 of each wall show four cameras each (CAM01..CAM19 and the system's
status), screen 6 one camera large (the Sky Deck in the dome, the maintenance corridor downstairs).

  cp_cctv_feed_01 .. _12   a flat picture the size of its screen (1.12 x 0.63 m in the dome, 1.70 x 0.95 m downstairs),
                            lit by its own picture, built facing +y; origin: its middle. build373.py lays each 6 mm in
                            front of its screen (the live panel, when a game draws one, lies 20 mm out: over it).
The stills are not in the repository (they are pictures of the game's world); the pictures they make are in the models.
Deterministic for the same stills.
"""
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import Material, Mesh  # noqa: E402

TEX_W, TEX_H = 1024, 576
QUADS = [["CAM01", "CAM02", "CAM03", "CAM04"], ["CAM05", "CAM06", "CAM07", "CAM15"], ["CAM08", "CAM09", "CAM10", "CAM11"],
         ["CAM12", "CAM13", "CAM14", "CAM16"], ["CAM17", "CAM18", "CAM19", None]]
SINGLE = {"dome": "CAM04", "maintenance": "CAM18"}
FONT_DIR = "/usr/share/fonts/truetype/google-fonts/"


def font(size, weight="Medium"):
    for name in ("Poppins-%s.ttf" % weight, "Poppins-Regular.ttf"):
        p = os.path.join(FONT_DIR, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def still(path, w, h):
    """The camera's still cut to w:h about its middle (the Studio shot spans the camera's fov across its width)."""
    im = Image.open(path).convert("RGB")
    W, H = im.size
    ch = int(round(W * h / float(w)))
    top = max(0, (H - ch) // 2)
    im = im.crop((0, top, W, min(H, top + ch)))
    return im.resize((w, h), Image.LANCZOS)


def grade(im, seed):
    """A security feed: cooler, contrastier, a little grain, scan lines, a vignette."""
    a = np.asarray(im).astype(np.float64) / 255.0
    lum = a @ np.array([0.299, 0.587, 0.114])
    a = 0.45 * a + 0.55 * lum[:, :, None]                     # mostly grey, some colour left
    a = np.clip((a - 0.5) * 1.25 + 0.5, 0, 1) ** 1.05           # contrast
    a = a * np.array([0.90, 1.0, 1.04])                         # a cool cast
    h, w = lum.shape
    rng = np.random.RandomState(seed)
    a += rng.normal(0.0, 0.025, (h, w, 1))                      # grain
    a[::3, :, :] *= 0.90                                        # scan lines
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2.0) / (w / 2.0)) ** 2 + ((yy - h / 2.0) / (h / 2.0)) ** 2)
    a *= (1.0 - 0.32 * np.clip(r - 0.55, 0, 1) ** 1.4)[:, :, None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "RGB")


def label(im, cam_id, name, big=False):
    d = ImageDraw.Draw(im)
    w, h = im.size
    s = 1.6 if big else 1.0
    f1, f2 = font(int(18 * s), "Bold"), font(int(15 * s), "Medium")
    pad = int(10 * s)
    t = "%s  %s" % (cam_id, name.upper())
    tw = d.textlength(t, font=f1)
    d.rectangle([pad - 4, pad - 2, pad + tw + 6, pad + int(24 * s)], fill=(0, 0, 0))
    d.text((pad, pad), t, font=f1, fill=(225, 235, 240))
    rec = "REC"
    rw = d.textlength(rec, font=f2)
    x = w - pad - rw
    d.ellipse([x - int(18 * s), pad + int(5 * s), x - int(6 * s), pad + int(17 * s)], fill=(235, 30, 30))
    d.text((x, pad + 1), rec, font=f2, fill=(235, 235, 235))
    foot = "CRYSTAL PALACE SECURITY"
    d.text((pad, h - pad - int(18 * s)), foot, font=f2, fill=(170, 200, 210))
    d.rectangle([0, 0, w - 1, h - 1], outline=(60, 70, 78), width=2)
    return im


def status_tile(w, h, n_cams):
    im = Image.new("RGB", (w, h), (6, 10, 14))
    d = ImageDraw.Draw(im)
    d.text((16, 14), "SYSTEM", font=font(18, "Bold"), fill=(225, 235, 240))
    d.text((16, 44), "%d / %d CAMERAS ONLINE" % (n_cams, n_cams), font=font(17, "Medium"), fill=(90, 230, 140))
    d.text((16, 72), "RECORDING  ALL FEEDS", font=font(15, "Medium"), fill=(200, 210, 220))
    for i in range(n_cams):
        x, y = 16 + (i % 10) * 46, 112 + (i // 10) * 40
        d.rectangle([x, y, x + 38, y + 30], outline=(70, 90, 100), width=2, fill=(10, 30, 22))
        d.text((x + 6, y + 6), "%02d" % (i + 1), font=font(14, "Medium"), fill=(110, 240, 160))
    d.text((16, h - 34), "CRYSTAL PALACE SECURITY", font=font(15, "Medium"), fill=(170, 200, 210))
    d.rectangle([0, 0, w - 1, h - 1], outline=(60, 70, 78), width=2)
    return im


def compose(stills_dir, cams, kind_n, wall):
    names = {c["id"]: c["name"] for c in cams}
    img = Image.new("RGB", (TEX_W, TEX_H), (0, 0, 0))
    if kind_n == 6:
        cid = SINGLE[wall]
        tile = label(grade(still(os.path.join(stills_dir, cid + ".jpg"), TEX_W, TEX_H), 600 + int(cid[3:])), cid,
                     names[cid], big=True)
        img.paste(tile, (0, 0))
        return img
    tw, th = TEX_W // 2, TEX_H // 2
    for k, cid in enumerate(QUADS[kind_n - 1]):
        x, y = (k % 2) * tw, (k // 2) * th
        if cid is None:
            tile = status_tile(tw - 2, th - 2, len(cams))
        else:
            tile = label(grade(still(os.path.join(stills_dir, cid + ".jpg"), tw - 2, th - 2), int(cid[3:])), cid, names[cid])
        img.paste(tile, (x + 1, y + 1))
    return img


def png(im):
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return b.getvalue()


def feed_mesh(key, tex_png, w, h):
    m = Mesh(key)
    mat = Material(key + " picture", (1.0, 1.0, 1.0), rough=0.15, metal=0.0, emissive=(1.0, 1.0, 1.0), texture=tex_png,
                   emissive_map=True)
    P = [(-w / 2, 0, h / 2), (w / 2, 0, h / 2), (w / 2, 0, -h / 2), (-w / 2, 0, -h / 2)]
    # r37.4: someone in front (+y) has -x on the right: the picture's left edge (u 0) at +x (r37.3 had it at -x: every
    # picture, its letters too, mirrored -- the owner: "the letters on the cctv in admin dome are backwards")
    m.add(mat, P, [(0, 1, 0)] * 4, [(0, 1, 2), (0, 2, 3)], [(1, 0), (0, 0), (0, 1), (1, 1)])
    return m


def screens(layout):
    return sorted(layout["r28b"]["cctv"]["screens"], key=lambda s: s["n"])


def build_all(stills_dir, layout):
    cams = layout["r28b"]["cctv"]["cameras"]
    out = {}
    for s in screens(layout):
        n = s["n"]
        k = (n - 1) % 6 + 1
        img = compose(stills_dir, cams, k, s.get("wall", "dome"))
        key = "cp_cctv_feed_%02d" % n
        out[key] = (feed_mesh(key, png(img), s["w"], s["h"]), img)
    return out


if __name__ == "__main__":
    stills_dir, layout_path, outdir = sys.argv[1:4]
    L = json.load(open(layout_path))
    os.makedirs(outdir, exist_ok=True)
    pdir = sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None
    for key, (mm, img) in build_all(stills_dir, L).items():
        mm.write_glb(os.path.join(outdir, key + ".glb"))
        if pdir:
            os.makedirs(pdir, exist_ok=True)
            img.save(os.path.join(pdir, key + ".png"))
        print(key, mm.counts())
