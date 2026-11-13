# build11 (kit r12b; exec'd by build5.py after build10.py, before the shift -- design frame):
#   the space backdrop as full-size meshes. In game (world 1.0.10) neither the Earth, the Moon nor the starfield
#   showed through any window, while the station's own hull (one game mesh, ~900 m across, never scaled) did. The
#   backdrop was q201/q203's small quest meshes (the starfield 2 m, the Earth and the Moon 1 m) scaled up 386 to
#   6000 times on their nodes: the game hides a mesh at the distance its own size gives it (whatever the streaming
#   distance says), so each was hidden like a 1 m prop a few metres away. Now every backdrop mesh carries an NCWE
#   mesh edit that scales its vertices (TransformVerticesOp, every vertex of every part, about the pivot) and its
#   node is unscaled: the export writes a mesh that IS 3.4 km across (materials, appearances and flags kept), so the
#   game sizes it as what it is.
#   The Earth's atmosphere shell is left as it was: its material draws the air around a radius given in the mesh's
#   own units (NCWE Studio draws it as a hidden halo for that reason), so scaling its vertices would misplace the air.
#   Also: the Earth moves 450 m east so the whole planet lies inside the game's +-16384 m world range (it reached
#   x -16700); the backdrop and the station hull stream from 10 km (NCWE's own maximum; 30 km before) -- the
#   station is never more than ~4.8 km from any of them.
# Deterministic: no random choices.
import math as _m

from ncwe_builder import fnv1a64

R11_LOG = []
WORLD_LIMIT = 16384.0
SKY_STREAM_R11 = 10000.0
EARTH_EAST = 450.0                      # metres east, so the planet's west limb stays inside the world range

# Every backdrop mesh, its parts' vertex counts as NCWE edits them (LOD 0, read in NCWE Studio: api.meshedit.info)
# and the node scale it had. A changed game file would change the counts: the asserts stop the build then.
SKY_MESHES = {
    "space_starfield": ("base\\environment\\decoration\\unique\\quest\\q201_q203\\q201_q203_starfield.mesh", (439, 439)),
    "space_moon": ("base\\environment\\decoration\\unique\\quest\\q201_q203\\q201_q203_moon.mesh", (1677,)),
    "space_earth globe": ("base\\environment\\decoration\\unique\\quest\\q201_q203\\q201_q203_earth_globe.mesh", (6473,)),
    "space_earth city lights": ("base\\environment\\decoration\\unique\\quest\\q201_q203\\q201_q203_earth_city_lights.mesh", (23605, 23565)),
}
KEEP_SCALED = ("space_earth atmosphere",)    # moved with the Earth and streamed alike, its vertices left alone


def _scale_matrix(s):
    # System.Numerics.Matrix4x4 as NCWE stores it (fields included); a uniform scale about the mesh's pivot
    m = {"IsIdentity": False, "Translation": {"X": 0.0, "Y": 0.0, "Z": 0.0}}
    for r in range(1, 5):
        for c in range(1, 5):
            m["M%d%d" % (r, c)] = (s if r == c and r < 4 else (1.0 if r == c == 4 else 0.0))
    return m


by_name11 = {}
for _oid, _o in p.added.items():
    if _o.get("Name") in SKY_MESHES or _o.get("Name") in KEEP_SCALED:
        assert _o["Name"] not in by_name11, "two backdrop objects named " + _o["Name"]
        by_name11[_o["Name"]] = _oid
assert set(by_name11) == set(SKY_MESHES) | set(KEEP_SCALED), "backdrop objects missing: %s" % sorted(set(SKY_MESHES) | set(KEEP_SCALED) - set(by_name11))
for _name in KEEP_SCALED:
    p.added[by_name11[_name]]["StreamingDistance"] = SKY_STREAM_R11

for _name, (_path, _counts) in sorted(SKY_MESHES.items()):
    _oid = by_name11[_name]
    _o = p.added[_oid]
    assert _o["Mesh"]["Path"] == _path and _o["Mesh"]["Hash"] == fnv1a64(_path), _name + ": the mesh changed"
    assert _o.get("MeshEdit") is None, _name + " already carries a mesh edit"
    _sc = _o["Transform"]["Scale"]
    assert abs(_sc["X"] - _sc["Y"]) < 1e-6 and abs(_sc["X"] - _sc["Z"]) < 1e-6, _name + ": a uniform scale was expected"
    _s = float(_sc["X"])
    assert _s > 10.0, _name + ": not a scaled-up backdrop mesh"
    _o["MeshEdit"] = {
        "Id": _oid, "Name": _name, "Source": dict(_o["Mesh"]), "SourceFingerprint": None,
        "Ops": [{"op": "transform",
                 "Vertices": [{"Part": _part, "Indices": list(range(_n))} for _part, _n in enumerate(_counts)],
                 "Matrix": _scale_matrix(_s)}],
        "AllLods": False,
    }
    _o["Transform"]["Scale"] = {"X": 1.0, "Y": 1.0, "Z": 1.0}
    _o["StreamingDistance"] = SKY_STREAM_R11
    R11_LOG.append("%s: mesh scaled x%.1f in its vertices (%d vertices in %d part(s)), node unscaled" % (
        _name, _s, sum(_counts), len(_counts)))

# the Earth (its three layers and the five sunlight spots aimed at it) moves east as one, so the aims hold
_earth_ids = [by_name11[n] for n in ("space_earth globe", "space_earth city lights", "space_earth atmosphere")]
for _oid in _earth_ids:
    p.added[_oid]["Transform"]["Position"]["X"] = round(p.added[_oid]["Transform"]["Position"]["X"] + EARTH_EAST, 3)
_suns = [e for e in p.elements.values() if e.get("Name") == "space_earth sunlight"]
assert len(_suns) == 5, "five Earth sunlight spots expected, found %d" % len(_suns)
for _e in _suns:
    _e["Transform"]["Position"]["X"] = round(_e["Transform"]["Position"]["X"] + EARTH_EAST, 3)
_ep = p.added[_earth_ids[0]]["Transform"]["Position"]
SPACE_INFO["earth"] = (_ep["X"], _ep["Y"], _ep["Z"])
SPACE_INFO["earth_east_shift"] = EARTH_EAST

# the station hull streams from the same 10 km
_ext = p.added.get("a:43e3e87ae3e84f5981348e685286694d")
assert _ext is not None and _ext["Mesh"]["Path"].endswith("orbital_station_a.mesh"), "the station hull object changed"
_ext["StreamingDistance"] = SKY_STREAM_R11

# the world range, in the game frame the shift will give (design + SHIFT): the Earth and the Moon must fit inside
_SHIFT11 = (0.0, 15500.0, 11000.0)
SKY_EXTENTS = {}
for _name, _radius in (("space_earth atmosphere", EARTH_R * 1.012), ("space_moon", MOON_R * 1.002), ("space_starfield", 6000.0 * 1.03)):
    _q = p.added[by_name11[_name]]["Transform"]["Position"]
    _c = (_q["X"] + _SHIFT11[0], _q["Y"] + _SHIFT11[1], _q["Z"] + _SHIFT11[2])
    _lo = [round(_c[i] - _radius, 1) for i in range(3)]
    _hi = [round(_c[i] + _radius, 1) for i in range(3)]
    SKY_EXTENTS[_name] = (_lo, _hi)
    _inside = all(-WORLD_LIMIT <= v <= WORLD_LIMIT for v in _lo + _hi)
    R11_LOG.append("%s spans x %.0f..%.0f y %.0f..%.0f z %.0f..%.0f (game): %s" % (
        _name, _lo[0], _hi[0], _lo[1], _hi[1], _lo[2], _hi[2], "inside the world range" if _inside else "PAST the world range"))
    if _name != "space_starfield":
        assert _inside, _name + " reaches past the world range"

print("build11: " + "; ".join(R11_LOG))
