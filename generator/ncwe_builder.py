"""Generate NCWE project content (.ncwe JSON, SchemaVersion 1) in bulk.

Matches what NCWE Studio itself writes: meshes in Changes.Added (Mesh.Hash = FNV-1a 64 of the
depot path), lights/entities in Changes.Elements, boxes in Changes.Collisions (Size = HalfExtents),
Outliner folders and entries. Rotation: yaw about +Z (counter-clockwise from above), pitch about X,
roll about Y; quaternion = Rz(yaw) * Rx(pitch) * Ry(roll). File: UTF-8 without BOM, CRLF.
"""
import json
import math
import os
import uuid
from collections import Counter


def fnv1a64(text):
    h = 0xCBF29CE484222325
    for b in text.encode("utf-8"):
        h ^= b
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def _qaxis(axis, deg):
    half = math.radians(deg) / 2.0
    s, c = math.sin(half), math.cos(half)
    return {"x": (s, 0.0, 0.0, c), "y": (0.0, s, 0.0, c), "z": (0.0, 0.0, s, c)}[axis]


def _qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def quat(yaw=0.0, pitch=0.0, roll=0.0):
    return _qmul(_qmul(_qaxis("z", yaw), _qaxis("x", pitch)), _qaxis("y", roll))


def _r(v, n=4):
    v = round(float(v), n)
    return 0.0 if v == 0 else v


def transform(pos, yaw=0.0, pitch=0.0, roll=0.0, scale=1.0):
    if isinstance(scale, (int, float)):
        scale = (scale, scale, scale)
    q = quat(yaw, pitch, roll)
    ident = abs(q[3] - 1.0) < 1e-9 and all(abs(c) < 1e-9 for c in q[:3])
    return {
        "Position": {"X": _r(pos[0]), "Y": _r(pos[1]), "Z": _r(pos[2])},
        "Rotation": {"IsIdentity": ident, "X": _r(q[0], 7), "Y": _r(q[1], 7), "Z": _r(q[2], 7), "W": _r(q[3], 7)},
        "Scale": {"X": _r(scale[0]), "Y": _r(scale[1]), "Z": _r(scale[2])},
    }


def kelvin_rgb(k):
    t = k / 100.0
    r = 255 if t <= 66 else 329.698727446 * ((t - 60) ** -0.1332047592)
    g = 99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * ((t - 60) ** -0.0755148492)
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307)
    return tuple(round(max(0.0, min(255.0, c)) / 255.0, 6) for c in (r, g, b))


def rotated_bounds(mn, mx, yaw=0.0, scale=1.0):
    """World-axis box of a mesh's local box after scale then yaw (pitch/roll 0), relative to the pivot."""
    if isinstance(scale, (int, float)):
        scale = (scale, scale, scale)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    xs, ys = [], []
    for x in (mn[0] * scale[0], mx[0] * scale[0]):
        for y in (mn[1] * scale[1], mx[1] * scale[1]):
            xs.append(x * c - y * s)
            ys.append(x * s + y * c)
    zs = (mn[2] * scale[2], mx[2] * scale[2])
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


class Project:
    def __init__(self, path):
        self.path = path
        self.d = json.loads(open(path, "rb").read().decode("utf-8-sig"))
        ch = self.d["Changes"]
        self.added, self.elements, self.collisions = ch["Added"], ch["Elements"], ch["Collisions"]
        self.outliner = ch["Outliner"]
        self.count = Counter()
        self.folder_id = None

    # ---------------------------------------------------------------- outliner
    def folder(self, name, color=None, parent=None):
        """Folder by name (under parent); created if missing. Becomes the default for new objects."""
        folders = self.outliner["Folders"]
        for fid, f in folders.items():
            if f["Name"] == name and f.get("Parent") == parent:
                self.folder_id = fid
                return fid
        fid = "f:" + uuid.uuid4().hex
        order = max([f.get("Order", 0) for f in folders.values()] + [0]) + 1
        folders[fid] = {"Id": fid, "Name": name, "Parent": parent, "Color": color, "Order": order,
                        "Hidden": False, "Locked": False}
        self.folder_id = fid
        return fid

    def _entry(self, oid, folder):
        folder = folder or self.folder_id
        if folder:
            self.outliner["Entries"][oid] = {"Folder": folder, "Color": None, "Order": 0, "Label": None,
                                             "Hidden": False, "Locked": False, "IsEmpty": False}

    def delete(self, oid):
        for table in (self.added, self.elements, self.collisions):
            table.pop(oid, None)
        self.outliner["Entries"].pop(oid, None)
        self.count["deleted"] += 1

    def delete_folder_contents(self, fid):
        ids = [oid for oid, e in self.outliner["Entries"].items() if e.get("Folder") == fid]
        for oid in ids:
            self.delete(oid)
        return len(ids)

    # ---------------------------------------------------------------- objects
    def mesh(self, path, pos, yaw=0.0, pitch=0.0, roll=0.0, scale=1.0, app="default", name=None, folder=None):
        oid = "a:" + uuid.uuid4().hex
        self.added[oid] = {
            "Id": oid, "Name": name or os.path.basename(path.replace("\\", "/"))[:-5],
            "Mesh": {"Hash": fnv1a64(path), "Path": path, "Appearance": app},
            "Transform": transform(pos, yaw, pitch, roll, scale),
            "NodeReference": "", "Template": None, "Replaces": [], "Materials": [], "Occluder": None,
            "StreamingDistance": None, "MeshEdit": None,
        }
        self._entry(oid, folder)
        self.count["meshes"] += 1
        return oid

    def _element(self, name, props, pos, yaw=0.0, pitch=0.0, roll=0.0, scale=1.0, folder=None):
        oid = "e:" + uuid.uuid4().hex
        base = {"Kind": 0, "LightType": 0, "Color": {"X": 1, "Y": 1, "Z": 1}, "Temperature": -1, "Intensity": 100,
                "Radius": 6, "InnerAngle": 30, "OuterAngle": 45, "Shadows": False, "Resource": "", "Appearance": "",
                "Door": None, "Alpha": 1, "OccluderType": "Default", "AutohideScale": 255, "Audio": None,
                "SoundEvent": "", "Interior": None, "Zone": None, "Interaction": None, "Workspot": None, "Npc": None,
                "Community": None, "CrowdExclusion": None, "Probe": None, "ResourceExtension": "",
                "DisplayColor": {"X": 1, "Y": 1, "Z": 1}}
        base.update(props)
        self.elements[oid] = {"Id": oid, "Name": name, "Properties": base,
                              "Transform": transform(pos, yaw, pitch, roll, scale), "NodeReference": "",
                              "Template": None, "NativePopulationId": 0, "Replaces": []}
        self._entry(oid, folder)
        return oid

    def light(self, pos, intensity, radius, temp=None, color=None, spot=False, pitch=0.0, yaw=0.0,
              inner=30, outer=45, shadows=False, name="Light", folder=None):
        if color is not None:
            col = {"X": color[0], "Y": color[1], "Z": color[2]}
            props = {"Color": col, "Temperature": -1, "DisplayColor": dict(col)}
        else:
            k = temp or 3000
            dc = kelvin_rgb(k)
            props = {"Color": {"X": 1, "Y": 1, "Z": 1}, "Temperature": k,
                     "DisplayColor": {"X": dc[0], "Y": dc[1], "Z": dc[2]}}
        props.update({"Kind": 0, "LightType": 1 if spot else 0, "Intensity": intensity, "Radius": radius,
                      "InnerAngle": inner, "OuterAngle": outer, "Shadows": shadows})
        self.count["lights"] += 1
        return self._element(name, props, pos, yaw=yaw, pitch=pitch, folder=folder)

    def entity(self, resource, pos, yaw=0.0, app="default", scale=1.0, name=None, folder=None):
        props = {"Kind": 6, "Resource": resource, "Appearance": app, "ResourceExtension": ".ent"}
        self.count["entities"] += 1
        return self._element(name or os.path.basename(resource.replace("\\", "/"))[:-4], props, pos, yaw=yaw,
                             scale=scale, folder=folder)

    def box(self, center, size, yaw=0.0, name="collision", preset="World Static", material="concrete.physmat",
            folder=None):
        oid = "c:" + uuid.uuid4().hex
        half = {"X": _r(size[0] / 2.0), "Y": _r(size[1] / 2.0), "Z": _r(size[2] / 2.0)}
        self.collisions[oid] = {
            "Id": oid, "Name": name, "Transform": transform(center, yaw),
            "Shapes": [{"Kind": 0, "Position": {"X": 0, "Y": 0, "Z": 0},
                        "Rotation": {"IsIdentity": True, "X": 0, "Y": 0, "Z": 0, "W": 1},
                        "Size": dict(half), "MeshHash": 0, "Preset": preset, "Material": material,
                        "IsMesh": False, "HalfExtents": dict(half)}],
            "Replaces": [], "AttachedTo": None, "CookedSector": 0,
        }
        self._entry(oid, folder)
        self.count["collisions"] += 1
        return oid

    def box_minmax(self, mn, mx, **kw):
        c = [(a + b) / 2.0 for a, b in zip(mn, mx)]
        s = [abs(b - a) for a, b in zip(mn, mx)]
        return self.box(c, s, **kw)

    # ---------------------------------------------------------------- placement by bounds
    def mesh_at_bounds(self, asset, target_min, yaw=0.0, scale=1.0, **kw):
        """Place a mesh so that its world box's minimum corner lands on target_min."""
        mn, mx = rotated_bounds(asset["min"], asset["max"], yaw, scale)
        pos = (target_min[0] - mn[0], target_min[1] - mn[1], target_min[2] - mn[2])
        return self.mesh(asset["path"], pos, yaw=yaw, scale=scale, **kw)

    def save(self, path=None):
        # NCWE Studio refuses a project file over 64 MiB ("change-set limit"). r14: compact JSON (80 MiB indented, 45 MiB
        # compact). r20: also without the properties Studio writes at their default value (ncwe_trim level 2, -12 MiB on
        # r18: the export of the trimmed project held the same 101 files, SHA-1 for SHA-1).
        import ncwe_trim
        # r42: a mesh is known to Studio's export by its path's hash: a path changed without it would ship the old mesh
        memo = {}
        for o in self.d["Changes"]["Added"].values():
            m = o.get("Mesh") or {}
            if m.get("Path") and m["Hash"] != (memo.get(m["Path"]) or memo.setdefault(m["Path"], fnv1a64(m["Path"]))):
                raise SystemExit("%s: its mesh's hash is not its path's: %s" % (o.get("Name"), m["Path"]))
        self.trimmed = ncwe_trim.trim(self.d, 2)
        data = ncwe_trim.compact(self.d)
        self.saved_bytes = len(data)
        if len(data) >= 64 * 1048576:
            raise SystemExit("the project is %.2f MiB: over NCWE Studio's 64 MiB, it would not open" % (len(data) / 1048576.0))
        with open(path or self.path, "wb") as f:
            f.write(data)
        return path or self.path
