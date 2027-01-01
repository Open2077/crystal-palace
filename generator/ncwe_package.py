"""ncwe_package (r44): the palace's own models as NCWE Studio library items -- geometry, materials and textures -- all of
them in one zip, so that nobody imports eighty models by hand and sets three hundred materials one by one.

Layout (the editor's library: %LOCALAPPDATA%\\NCWE): meshes/<id>/custom.json + geometry.bin + textures/<file> go to
CustomMeshes\\<id>, materials/<sha256>.png (the textures of a project's own materials, by what is in them) to
Materials\\textures. ncwe_library.py unpacks such a zip there; the editor reads the library when it lists it.
geometry.bin: "NCEO", u32 1, u32 submeshes; each: u32 material, u32 vertices, u32 indices, positions 3f, normals 3f,
tangents 4f, uv 2f, indices u32 -- in the editor's y-up frame (game x, z, -y), counter-clockwise, as in the glTF.
"""
import hashlib
import json
import os
import struct
import zipfile

import numpy as np

from ncwe_builder import fnv1a64

KINDS = ("Standard", "Glass", "Game", "Multilayer", "Instance")
TYPES = {"Float": 0, "Color": 1, "Vector": 2, "Resource": 3, "Name": 4, "Bool": 5}


def material(name, kind="Standard", color=(0.75, 0.75, 0.75), rough=0.5, metal=0.0, emissive=None, ev=0.0, base=None, params=(), game=None,
             setup=None, mask=None, textures=None, normal_strength=1.0, cutout=False, threshold=0.5, double=False, opacity=0.25, as_number=False):
    """a material's record (custom.json spells the kind out, a project's material wants its number)"""
    t = textures or {}
    ps = []
    for p in params:
        n, ty, v = p[0], p[1], p[2]
        num = [] if ty in ("Resource", "Name") else [float(x) for x in (v if hasattr(v, "__len__") else [v])]
        ps.append({"Name": n, "Type": TYPES[ty] if as_number else ty, "Numbers": num, "Text": v if ty in ("Resource", "Name") else "", "ResourceType": p[3] if len(p) > 3 else "ITexture"})
    c = list(color) + [1.0] * (4 - len(color))
    e = emissive or (0, 0, 0)
    return {"Name": name, "Kind": KINDS.index(kind) if as_number else kind, "GameMaterial": game, "MultilayerSetup": setup, "MultilayerMask": mask,
            "BaseColor": {"X": c[0], "Y": c[1], "Z": c[2], "W": c[3]}, "BaseColorTexture": t.get("d"), "Roughness": rough, "RoughnessTexture": t.get("r"),
            "RoughnessChannel": 0, "InvertRoughness": False, "Metalness": metal, "MetalnessTexture": t.get("m"), "MetalnessChannel": 0,
            "NormalTexture": t.get("n"), "NormalStrength": normal_strength, "FlipNormalGreen": False,
            "EmissiveColor": {"X": e[0], "Y": e[1], "Z": e[2]}, "EmissiveEV": ev, "EmissiveTexture": t.get("e"), "AlphaCutout": cutout,
            "AlphaThreshold": threshold, "DoubleSided": double, "GlassOpacity": opacity, "BaseMaterial": base, "Parameters": ps}


def tangents(P, N, U, I):
    """per-vertex tangents; the bitangent runs up the picture (against v), as the editor's importer makes them"""
    t = np.zeros_like(P)
    b = np.zeros_like(P)
    a, c, d = I[:, 0], I[:, 1], I[:, 2]
    e1, e2 = P[c] - P[a], P[d] - P[a]
    u1, u2 = U[c] - U[a], U[d] - U[a]
    det = u1[:, 0] * u2[:, 1] - u2[:, 0] * u1[:, 1]
    r = np.where(np.abs(det) > 1e-14, 1.0 / np.where(np.abs(det) > 1e-14, det, 1.0), 0.0)
    w = np.linalg.norm(np.cross(e1, e2), axis=1)                      # weight by area, not by how small its texture is
    td = (e1 * u2[:, 1:2] - e2 * u1[:, 1:2]) * r[:, None]
    bd = (e2 * u1[:, 0:1] - e1 * u2[:, 0:1]) * r[:, None]
    for v in (td, bd):
        v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)
    idx, n = np.concatenate([a, c, d]), len(P)
    for v, o in ((td, t), (bd, b)):
        x = np.tile(v * w[:, None], (3, 1))
        for q in range(3):
            o[:, q] = np.bincount(idx, x[:, q], n)
    t -= N * (t * N).sum(1, keepdims=True)
    ln = np.linalg.norm(t, axis=1)
    bad = ln < 1e-9
    alt = np.cross(N, np.where(np.abs(N[:, 1:2]) < 0.9, [[0, 1.0, 0]], [[1.0, 0, 0]]))
    t = np.where(bad[:, None], alt, t)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
    s = np.where((np.cross(N, t) * -b).sum(1) < 0, -1.0, 1.0)
    s = np.where(bad, 1.0, s)
    return np.c_[t, s]


class Item:
    """one custom mesh: a meshkit.Mesh and what its slots wear"""

    def __init__(self, key, mesh, wear, tag=None, textures=None):
        """wear: {slot: material record (kind spelt out)}; textures: {file name: path}"""
        self.key, self.textures = key, textures or {}
        parts, mats, at, lo, hi, nv, nt = [], [], {}, np.full(3, 1e9), np.full(3, -1e9), 0, 0
        for full, p in mesh.parts.items():
            name = full.split("\0")[0]                       # "slot\0k": a further piece of a slot (at most 65,535 vertices each)
            P = np.concatenate(p[0]).astype(np.float64)
            N = np.concatenate(p[1]).astype(np.float64)
            U = np.concatenate(p[2]).astype(np.float64)
            I = np.concatenate(p[3]).astype(np.int64)
            if not len(I):
                continue
            assert len(P) <= 65535, (key, name, len(P))
            lo, hi = np.minimum(lo, P.min(0)), np.maximum(hi, P.max(0))
            Y = np.c_[P[:, 0], P[:, 2], -P[:, 1]]
            M = np.c_[N[:, 0], N[:, 2], -N[:, 1]]
            T = tangents(Y, M, U, I)
            if name not in at:
                at[name] = len(mats)
                rec = dict(wear[name])
                rec["Name"] = name
                mats.append(rec)
            parts.append(struct.pack("<III", at[name], len(P), I.size) + Y.astype("<f4").tobytes() + M.astype("<f4").tobytes() + T.astype("<f4").tobytes()
                         + U.astype("<f4").tobytes() + I.astype("<u4").tobytes())
            nv += len(P)
            nt += len(I)
        self.geometry = b"NCEO" + struct.pack("<II", 1, len(parts)) + b"".join(parts)
        h = hashlib.sha256(self.geometry + json.dumps(mats, sort_keys=True).encode())
        for n, f in sorted(self.textures.items()):
            h.update(n.encode() + open(f, "rb").read())
        self.id = "%s_%s" % (key, tag or h.hexdigest()[:6])
        self.path = "ncwe\\custom\\%s\\%s.mesh" % (self.id, self.id)
        self.record = {"Id": self.id, "Name": key, "Version": 1, "SourceFile": key + ".glb", "SourceModel": key + ".glb",
                       "Created": "2026-12-31T20:00:00.0000000-06:00", "Modified": "2026-12-31T20:00:00.0000000-06:00",
                       "Import": {"Scale": 1, "UpAxis": "Y", "Pivot": "Original", "Yaw": 0, "ImportMaterials": True, "MaxTextureSize": 2048},
                       "Materials": mats, "Bounds": {"Min": dict(zip("XYZ", (round(float(v), 4) for v in lo))), "Max": dict(zip("XYZ", (round(float(v), 4) for v in hi)))},
                       "Vertices": nv, "Triangles": nt, "Submeshes": len(parts), "Warnings": [], "Credits": "", "MeshPath": self.path, "Hash": fnv1a64(self.path)}
        self.bounds = (lo, hi)


def sha_name(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest() + ".png"


def write(out, items, project_textures=()):
    """items: [Item]; project_textures: picture files a project's own materials use -> one zip for the editor's library
    (ncwe_library.py on the PC puts what is in it into the library's folders; nothing that is there is touched)"""
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for it in items:
            z.writestr("meshes/%s/custom.json" % it.id, json.dumps(it.record, indent=2))
            z.writestr("meshes/%s/geometry.bin" % it.id, it.geometry)
            for n, f in it.textures.items():
                z.write(f, "meshes/%s/textures/%s" % (it.id, n))
        for n, f in sorted({sha_name(f): f for f in project_textures}.items()):   # (two sheets may share a picture)
            z.write(f, "materials/" + n)
    return os.path.getsize(out)
