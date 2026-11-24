"""r28b.2: where a player's body waits while they watch a CCTV camera far from where they stand (the CCTV view).

Open77's scripted camera renders what is streamed around the player's BODY, and refuses a camera more than 250 m from
it, so for a far camera the body goes to a spot by the camera while its player watches: hidden from everyone,
non-solid, held still. This finds that spot for every camera, from the finished world (the station's project and the
Galleria Casino's and the Sky Port's, whose collision the game loads with it):
  - on a floor under the camera (the highest collision top 0.8..10 m below the lens), within 7 m of it across;
  - a standing body fits there: nothing solid in a 0.35 m radius from 0.15 m to 1.9 m over the floor;
  - out of the camera's picture (its horizontal and vertical field of view, 16:9), so the watcher never sees it;
  - away from what reacts to a body: 3 m clear of every door's opening (a door shuts when nobody stands at it), 5 m of
    a Brendan machine (his prompt and his greeting), 1.5 m of a Sky Port checkpoint's scanner zone and 4 m of its
    staff desk, 9 m of a lift at its floors;
  - of those, the one nearest the lens across (the same room), ties to the one behind the camera.
Writes generator/cctv_bodies.json: { camera id: {x, y, z, heading} } in the DESIGN frame (build28b.py puts it into the
layout; gen_station_lua.py into station.lua), and prints every camera's choice with the runner-up count.
usage: cctv_bodies.py <world.ncwe> <layout.json> <out.json>"""
import json
import math
import os
import sys

world_path, layout_path, out_path = sys.argv[1:4]
L = json.load(open(layout_path))
SX, SY, SZ = L["shift"]


def load(path):
    return json.loads(open(path, "rb").read().decode("utf-8-sig"))


projects = [load(world_path)]
base = os.path.dirname(os.path.abspath(world_path))
for key in ("r20", "r28"):
    f = ((L.get(key) or {}).get("casino") or {}).get("file") if key == "r20" else (L.get(key) or {}).get("file")
    if f and os.path.exists(os.path.join(base, f)):
        projects.append(load(os.path.join(base, f)))


def qrot(q, v):
    x, y, z, w = q["X"], q["Y"], q["Z"], q["W"]
    vx, vy, vz = v
    tx = 2 * (y * vz - z * vy); ty = 2 * (z * vx - x * vz); tz = 2 * (x * vy - y * vx)
    return (vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx))


def qinv(q):
    return {"X": -q["X"], "Y": -q["Y"], "Z": -q["Z"], "W": q["W"]}


BOXES = []      # (centre world, half extents, inverse rotation, aabb, name)
GRID = {}
for pd in projects:
    for c in pd["Changes"]["Collisions"].values():
        T = c["Transform"]
        P, Q, Sc = T["Position"], T["Rotation"], T["Scale"]
        for s_ in c["Shapes"]:
            h = s_["HalfExtents"]
            sp = s_["Position"]
            cen = qrot(Q, (sp["X"] * Sc["X"], sp["Y"] * Sc["Y"], sp["Z"] * Sc["Z"]))
            cen = (cen[0] + P["X"], cen[1] + P["Y"], cen[2] + P["Z"])
            hh = (h["X"] * Sc["X"], h["Y"] * Sc["Y"], h["Z"] * Sc["Z"])
            # the shape's own rotation then the transform's (shapes here are unrotated in practice)
            sq = s_["Rotation"]
            qx = {"X": Q["W"] * sq["X"] + Q["X"] * sq["W"] + Q["Y"] * sq["Z"] - Q["Z"] * sq["Y"],
                  "Y": Q["W"] * sq["Y"] - Q["X"] * sq["Z"] + Q["Y"] * sq["W"] + Q["Z"] * sq["X"],
                  "Z": Q["W"] * sq["Z"] + Q["X"] * sq["Y"] - Q["Y"] * sq["X"] + Q["Z"] * sq["W"],
                  "W": Q["W"] * sq["W"] - Q["X"] * sq["X"] - Q["Y"] * sq["Y"] - Q["Z"] * sq["Z"]}
            pts = [qrot(qx, (ix * hh[0], iy * hh[1], iz * hh[2])) for ix in (-1, 1) for iy in (-1, 1) for iz in (-1, 1)]
            xs = [cen[0] + p_[0] for p_ in pts]; ys = [cen[1] + p_[1] for p_ in pts]; zs = [cen[2] + p_[2] for p_ in pts]
            b = (cen, hh, qinv(qx), (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)), c["Name"])
            BOXES.append(b)
            for gx in range(int(min(xs) // 8), int(max(xs) // 8) + 1):
                for gy in range(int(min(ys) // 8), int(max(ys) // 8) + 1):
                    GRID.setdefault((gx, gy), []).append(b)


def inside(b, p_, pad=0.0):
    cen, hh, iq, bb, _ = b
    if not (bb[0] - pad <= p_[0] <= bb[1] + pad and bb[2] - pad <= p_[1] <= bb[3] + pad and bb[4] - pad <= p_[2] <= bb[5] + pad):
        return False
    lx, ly, lz = qrot(iq, (p_[0] - cen[0], p_[1] - cen[1], p_[2] - cen[2]))
    return abs(lx) <= hh[0] + pad and abs(ly) <= hh[1] + pad and abs(lz) <= hh[2] + pad


def near(x, y):
    return GRID.get((int(x // 8), int(y // 8)), [])


def floor_top(x, y, zhi, zlo):
    """The highest collision top at (x, y) between zlo and zhi: (z, name) or None."""
    best = None
    for b in near(x, y):
        bb = b[3]
        if bb[5] > zhi or bb[5] < zlo or not (bb[0] <= x <= bb[1] and bb[2] <= y <= bb[3]):
            continue
        # the top of the box at (x, y): sample down from its aabb top until inside
        z = bb[5] - 0.005
        while z > bb[4] and not inside(b, (x, y, z)):
            z -= 0.02
        if z > bb[4] and (best is None or z > best[0]):
            best = (z, b[4])
    return best


RING = [(math.cos(math.radians(a)) * 0.35, math.sin(math.radians(a)) * 0.35) for a in range(0, 360, 45)] + [(0.0, 0.0)]


def clear(x, y, zf):
    for dz in (0.15, 0.6, 1.1, 1.6, 1.9):
        for ox, oy in RING:
            p_ = (x + ox, y + oy, zf + dz)
            for b in near(p_[0], p_[1]):
                if inside(b, p_):
                    return b[4]
    return None


def fwd(yaw, pitch):
    h, p_ = math.radians(yaw), math.radians(pitch)
    return (-math.sin(h) * math.cos(p_), math.cos(h) * math.cos(p_), math.sin(p_))


def in_frame(cam, pt):
    f = fwd(cam["yaw"], cam["pitch"])
    d = (pt[0] - cam["X"], pt[1] - cam["Y"], pt[2] - cam["Z"])
    ahead = d[0] * f[0] + d[1] * f[1] + d[2] * f[2]
    if ahead <= 0.05:
        return False
    # the camera's right and up
    r = (math.cos(math.radians(cam["yaw"])), math.sin(math.radians(cam["yaw"])), 0.0)
    u = (f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0])
    if u[2] < 0:
        u = (-u[0], -u[1], -u[2])
    side = d[0] * r[0] + d[1] * r[1] + d[2] * r[2]
    up = d[0] * u[0] + d[1] * u[1] + d[2] * u[2]
    hf = math.tan(math.radians(cam["fov"]) / 2.0)
    vf = hf * 9.0 / 16.0
    return abs(side) <= ahead * hf * 1.08 and abs(up) <= ahead * vf * 1.08


# what reacts to a body (world frame): doors, Brendan, the checkpoints' zones, the lifts' landings
DOORS = [(d_["cx"] if "cx" in d_ else d_["x"], d_["cy"] if "cy" in d_ else d_["y"], d_["z"], d_.get("w", 2.0))
         for d_ in (L.get("r17") or {}).get("doors", [])]


def w_(x, y, z):
    return x + SX, y + SY, z + SZ


DOORS_W = []
for x, y, z, wd in DOORS:
    DOORS_W.append((x + SX, y + SY, z + SZ, wd))
BRENDANS = [w_(b_["x"], b_["y"], b_["z"]) for b_ in (L.get("r25") or {}).get("brendans", [])]
LIFTS = []
for e in projects[0]["Changes"]["Elevators"].values():
    for f_ in e["Floors"]:
        LIFTS.append((e["Position"]["X"], e["Position"]["Y"], e["Position"]["Z"] + f_["Height"]))
ZONES = []          # each dock's checkpoint zone (the scanners' oriented box) and its staff desk, world frame
DESKS = []
for dk in (L.get("r28") or {}).get("docks", []):
    zn = (dk.get("checkpoint") or {}).get("zone")
    if zn:
        ZONES.append({"x": zn["x"] + SX, "y": zn["y"] + SY, "yaw": zn["yaw"], "hx": zn["hx"], "hy": zn["hy"],
                      "z0": zn["z0"] + SZ, "z1": zn["z1"] + SZ})
    dsk = dk.get("desk")
    if dsk:
        DESKS.append((dsk["x"] + SX, dsk["y"] + SY, dsk["z"] + SZ))
assert len(ZONES) == len((L.get("r28") or {}).get("docks", [])), "a dock without its checkpoint zone"


def reacts(x, y, z):
    for dx_, dy_, dz_, wd in DOORS_W:
        if abs(z - dz_) < 4.0 and math.hypot(x - dx_, y - dy_) < max(3.0, wd / 2.0 + 1.5):
            return "a door"
    for bx, by, bz in BRENDANS:
        if abs(z - bz) < 4.0 and math.hypot(x - bx, y - by) < 5.0:
            return "Brendan"
    for lx, ly, lz in LIFTS:
        if abs(z - lz) < 4.0 and math.hypot(x - lx, y - ly) < 9.0:
            return "a lift landing"
    for kx, ky, kz in DESKS:
        if abs(z - kz) < 4.0 and math.hypot(x - kx, y - ky) < 4.0:
            return "a checkpoint desk"
    for zn in ZONES:
        a = math.radians(zn["yaw"])
        dx_, dy_ = x - zn["x"], y - zn["y"]
        lx, ly = dx_ * math.cos(a) + dy_ * math.sin(a), -dx_ * math.sin(a) + dy_ * math.cos(a)
        if abs(lx) <= zn["hx"] + 1.5 and abs(ly) <= zn["hy"] + 1.5 and zn["z0"] - 2 <= z <= zn["z1"] + 2:
            return "a checkpoint"
    return None


cams = L["r28b"]["cctv"]["cameras"]
out = {}
report = []
for c in cams:
    cam = {"X": c["x"] + SX, "Y": c["y"] + SY, "Z": c["z"] + SZ, "yaw": c["yaw"], "pitch": c["pitch"], "fov": c["fov"]}
    cands, why_not = [], {}
    for rr in [0.4 + 0.3 * k for k in range(23)]:
        for ang in range(0, 360, 10):
            x = cam["X"] + rr * math.cos(math.radians(ang))
            y = cam["Y"] + rr * math.sin(math.radians(ang))
            ft = floor_top(x, y, cam["Z"] - 0.8, cam["Z"] - 10.0)
            if not ft:
                why_not["no floor"] = why_not.get("no floor", 0) + 1
                continue
            zf = ft[0]
            hit = clear(x, y, zf)
            if hit:
                why_not["blocked"] = why_not.get("blocked", 0) + 1
                continue
            if in_frame(cam, (x, y, zf + 0.2)) or in_frame(cam, (x, y, zf + 1.8)):
                why_not["in the picture"] = why_not.get("in the picture", 0) + 1
                continue
            r_ = reacts(x, y, zf)
            if r_:
                why_not[r_] = why_not.get(r_, 0) + 1
                continue
            f = fwd(cam["yaw"], 0.0)
            behind = (x - cam["X"]) * f[0] + (y - cam["Y"]) * f[1] < 0
            cands.append((round(rr, 2), 0 if behind else 1, x, y, zf, ft[1]))
    cands.sort(key=lambda t: (t[0], t[1]))
    if not cands:
        report.append("%s %-28s NO SPOT (%s)" % (c["id"], c["name"], why_not))
        continue
    rr, beh, x, y, zf, fname = cands[0]
    heading = c["yaw"]
    out[c["id"]] = {"x": round(x - SX, 3), "y": round(y - SY, 3), "z": round(zf - SZ, 3), "heading": heading}
    report.append("%s %-28s spot %.2f m from the lens across, %.2f m under it, on '%s'%s; %d candidate(s); refused: %s" % (
        c["id"], c["name"], rr, cam["Z"] - zf, fname, " (behind the camera)" if beh == 0 else "", len(cands),
        ", ".join("%s %d" % kv for kv in sorted(why_not.items()))))
json.dump(out, open(out_path, "w"), indent=1, sort_keys=True)
print("\n".join(report))
print("%d of %d cameras have a spot -> %s" % (len(out), len(cams), out_path))
