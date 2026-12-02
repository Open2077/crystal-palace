"""r36: the palace's speakers, planned from the world itself (pure: no project I/O; build36_audio.py places them).

The owner (2026-12-01): "add mall style hallway audio all throughout the palace with speakers placed in the corners and
close to roof wire it up to the admin dome so staff can play audio through a youtube web link".

The speaker is cp_speaker (models/m_audio.py): a charcoal cabinet on a wall bracket, its plate on the wall (local y = 0,
the cabinet ahead along +y, tilted down 15 degrees). Where one goes, all read off the world as built -- the inputs of
lights24's planner (the wall modules every builder lays and every collision box of the palace's projects):
  walls     the faces of the solid wall modules (not the glass) of the public halls, walkways, bridges, corridors,
            stations and rooms that have floor in front of them; none in the private rooms (the hotel's rooms and
            suites, the mansions, the staff residences, the crew cabins) nor in the shuttles, gangways and lift cars
  height    close under the roof: the plate BELOW_TOP under the lowest of the wall's top (its stacked modules), the
            ceiling over the spot and MOUNT_MAX over the floor (a speaker high up an atrium would be far from everyone);
            none where that leaves it lower than MIN_CLEAR over the floor
  corners   every inner corner of a hall first (CORNER_IN along one of its walls from the corner), then along the walls
  clear     nothing at the spot: no collision box in the cabinet's room (signs, lamps, screens, cameras, door frames,
            vents), no other mesh's pivot within CLEAR_MESH, no wall standing in front of it
  spread    no two closer than MIN_GAP (corners first, then along each wall from its start)
"""
import math
import re

import lights24 as L24

MIN_GAP = 12.0          # no two speakers closer than this (m, 3D)
CORNER_IN = 0.6         # a corner's speaker: this far along its wall from the corner (the other wall's face)
STEP = 1.0              # candidates along a wall every metre (the spread picks among them)
MOUNT_MAX = 4.0         # the highest a speaker's plate top comes over its floor
BELOW_TOP = 0.25        # the plate's middle this far under the wall's top / the ceiling / MOUNT_MAX
MIN_CLEAR = 2.45        # the plate's middle at least this over the floor (the cabinet's bottom 2.1 m up)
CLEAR_MESH = 0.7        # no other mesh's pivot this close to the cabinet's middle
CORNER_DEG = 30.0       # two walls meeting at this or more make a corner
# the cabinet's room in the speaker's frame (x across, y out of the wall, z up from the plate's middle)
CAB = (-0.17, 0.0, -0.40, 0.17, 0.37, 0.13)
# no speakers in these sectors: the shuttles, their gangways, the lift shafts and cars, the unbuilt stretches, the train
NO_SPEAKERS = re.compile(r"^(SH|SHB|SHC|T3|T3B|T3C|C0|C6|WL|LX|UX|NCR|PH\d+|SR\d+)$")
# one-sided kit walls (NCART's metro kit: one face, on the local +y side): (x0, y0, z0), (x1, y1, z1), the face's y
ONE_SIDED = {
    "station_metro_a_wall_l600_h800_a": ((-6.0, 0.0, 0.0), (0.0, 0.2, 7.8), 0.2),
    "station_metro_a_wall_l300_a": ((-3.0, 0.0, 0.0), (0.0, 0.2, 3.8), 0.2),
}
SOLID_PATHS = (
    "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_wall_a_l600.mesh",
    "base\\environment\\architecture\\common\\int\\int_common_techpanel_a\\int_common_techpanel_a_wall_h400_l200_a.mesh",
)
GLASS_PATHS = (
    "base\\environment\\architecture\\common\\int\\int_mlt_jp_arasaka_a\\int_mlt_jp_arasaka_a_glass_wall_a_h600_l600.mesh",
)


def one_sided_key(path):
    base = path.replace("\\", "/").split("/")[-1][:-5] if path.endswith(".mesh") else path
    return base if base in ONE_SIDED else None


def add_one_sided(pl, meshes):
    """Like lights24.Planner.add_wall_meshes, for one-sided kit walls: only their front face is a face."""
    out = []
    for name, path, pos, q, sc in meshes:
        (x0, y0, z0), (x1, y1, z1), yf = ONE_SIDED[one_sided_key(path)]
        yaw = L24.yaw_of(q)
        if yaw is None:
            continue
        sx, sy, sz = sc
        body = {"name": name, "pos": pos, "yaw": yaw, "x0": x0 * sx, "x1": x1 * sx, "y0": y0 * sy, "y1": y1 * sy,
                "z0": pos[2] + z0 * sz, "z1": pos[2] + z1 * sz}
        pl.bodies.append(body)
        cs = [L24.rot(x_, y_, yaw) for x_ in (body["x0"], body["x1"]) for y_ in (body["y0"], body["y1"])]
        pl.g_wall.add(body, (pos[0] + min(c[0] for c in cs), pos[1] + min(c[1] for c in cs), body["z0"],
                             pos[0] + max(c[0] for c in cs), pos[1] + max(c[1] for c in cs), body["z1"]))
        a = L24.rot(body["x0"], yf * sy, yaw)
        b = L24.rot(body["x1"], yf * sy, yaw)
        n = L24.rot(0.0, 1.0, yaw)
        w = {"name": name, "a": (pos[0] + a[0], pos[1] + a[1]), "b": (pos[0] + b[0], pos[1] + b[1]), "n": n,
             "z0": body["z0"], "z1": body["z1"], "body": body, "side": "front"}
        pl.walls.append(w)
        out.append(w)
    return out


def boxes_of(col, src):
    """Every shape of a collision as an upright lights24.Box (a shape off its node's centre too); tilted ones: none."""
    t = col["Transform"]
    q = t["Rotation"]
    yaw = L24.yaw_of((q["X"], q["Y"], q["Z"], q["W"]))
    if yaw is None:
        return []
    out = []
    for sh in col.get("Shapes") or []:
        sp = sh.get("Position") or {"X": 0, "Y": 0, "Z": 0}
        sq = sh.get("Rotation") or {"X": 0, "Y": 0, "Z": 0, "W": 1}
        syaw = L24.yaw_of((sq["X"], sq["Y"], sq["Z"], sq["W"]))
        if syaw is None or sh.get("IsMesh"):
            continue
        he = sh.get("HalfExtents") or sh.get("Size")
        ox, oy = L24.rot(sp["X"], sp["Y"], yaw)
        out.append(L24.Box(col.get("Name") or "", (t["Position"]["X"] + ox, t["Position"]["Y"] + oy,
                                                   t["Position"]["Z"] + sp["Z"]), yaw + syaw,
                           (he["X"], he["Y"], he["Z"]), src))
    return out


PLATFORM_RE = re.compile(r"platform collision$")       # NCART's platforms are floors too (lights24 never met them)


def add_boxes(pl, boxes):
    """lights24.Planner.add_collisions for boxes already made (boxes_of)."""
    for b in boxes:
        pl.boxes.append(b)
        if (L24.FLOOR_RE.search(b.name) or PLATFORM_RE.search(b.name)) and "rail" not in b.name and \
                "pilaster" not in b.name:
            pl.floors.append(b)
            pl.g_floor.add(b, b.aabb())
        if not L24.NOT_OBSTACLE_RE.search(b.name):
            pl.g_obst.add(b, b.aabb())


class SpeakerPlanner(object):
    def __init__(self, pl, solid, decor, log=print):
        """pl: a lights24.Planner with the palace's boxes and wall faces; solid: ids of the solid wall bodies (not
        glass); decor: (x, y, z) of every mesh that is not a wall, floor or ceiling module (signs, lamps, screens...)."""
        self.pl, self.solid, self.log = pl, solid, log
        self.g_decor = L24.Grid(4.0)
        for d in decor:
            self.g_decor.add(d, (d[0], d[1], d[2], d[0], d[1], d[2]))
        self.g_all = L24.Grid(8.0)
        for b in pl.boxes:
            self.g_all.add(b, b.aabb())
        self.speakers, self.stats = [], {"skipped": {}, "by_sector": {}, "corners": 0, "walls": 0}

    def skip(self, why):
        self.stats["skipped"][why] = self.stats["skipped"].get(why, 0) + 1

    # ------------------------------------------------------------- the walls' runs at floor level
    def floor_in(self, x, y, zlo, zhi):
        """The highest floor top over (x, y) between zlo and zhi, or None."""
        best = None
        for f in self.pl.g_floor.near(x - 0.1, y - 0.1, x + 0.1, y + 0.1):
            if zlo <= f.z1 <= zhi and f.contains2d(x, y, 0.02) and (best is None or f.z1 > best):
                best = f.z1
        return best

    def runs(self):
        pl = self.pl
        groups, by_line = {}, {}
        for w in pl.walls:
            ax, ay = w["a"]
            bx, by = w["b"]
            L = math.hypot(bx - ax, by - ay)
            if L < 0.3:
                continue
            tx, ty = (bx - ax) / L, (by - ay) / L
            nx, ny = w["n"]
            ang = round(math.degrees(math.atan2(ty, tx)) * 4.0) / 4.0
            off = round((ax * nx + ay * ny) * 50.0) / 50.0
            t0, t1 = ax * tx + ay * ty, bx * tx + by * ty
            by_line.setdefault((ang, off), []).append((min(t0, t1), max(t0, t1), w["z0"], w["z1"], w))
            if L24.WALL_SKIP.search(w["name"]):
                continue
            # the floor in front of the face: the highest floor top a speaker on this face could hang over (lights24
            # looks only at a wall's foot; a station's walls start under their platforms, the dome's core is stacked
            # modules that start over its floor)
            tops = []
            for f in (0.2, 0.5, 0.8):
                zt = self.floor_in(ax + tx * L * f + nx * 0.35, ay + ty * L * f + ny * 0.35,
                                   w["z0"] - (MOUNT_MAX - BELOW_TOP - 0.1), w["z1"] - MIN_CLEAR - 0.1)
                if zt is not None:
                    tops.append(zt)
            if len(tops) < 2:
                continue
            zt = sorted(tops)[len(tops) // 2]
            groups.setdefault((ang, off, round(zt * 20.0) / 20.0), []).append(
                (min(t0, t1), max(t0, t1), w, (tx, ty), (nx, ny), zt))
        self.by_line = by_line
        out = []
        for key, items in groups.items():
            items.sort(key=lambda it: it[0])
            cur = None
            for it in items:
                if cur and it[0] <= cur["t1"] + 0.03:
                    cur["t1"] = max(cur["t1"], it[1])
                    cur["faces"].append((it[0], it[1], it[2]))
                else:
                    cur = {"t0": it[0], "t1": it[1], "faces": [(it[0], it[1], it[2])], "t": it[3], "n": it[4],
                           "zt": it[5], "line": key[:2]}
                    out.append(cur)
        for r in out:
            tx, ty = r["t"]
            nx, ny = r["n"]
            off = r["faces"][0][2]["a"][0] * nx + r["faces"][0][2]["a"][1] * ny
            r["off"] = off
            r["p0"] = (tx * r["t0"] + nx * off, ty * r["t0"] + ny * off)
            r["L"] = r["t1"] - r["t0"]
        return [r for r in out if r["L"] >= 0.8]

    def at(self, r, s):
        """The point s metres along a run (on its face)."""
        return (r["p0"][0] + r["t"][0] * s, r["p0"][1] + r["t"][1] * s)

    def face_at(self, r, s):
        t = r["t0"] + s
        for a, b, w in r["faces"]:
            if a - 0.01 <= t <= b + 0.01:
                return w
        return None

    def wall_top(self, r, s, w):
        """The top of the wall's stack of modules from the face w up at s (the modules on its line above it)."""
        t = r["t0"] + s
        top = w["z1"]
        ang, off = r["line"]
        faces = []
        for da in (-0.25, 0.0, 0.25):
            for do in (-0.02, 0.0, 0.02):
                faces += self.by_line.get((round((ang + da) * 4.0) / 4.0, round((off + do) * 50.0) / 50.0), [])
        changed = True
        while changed:
            changed = False
            for a, b, z0, z1, w in faces:
                if a - 0.05 <= t <= b + 0.05 and z0 <= top + 0.15 and z1 > top + 0.01 and \
                        (w["n"][0] * r["n"][0] + w["n"][1] * r["n"][1]) > 0.99:
                    top = z1
                    changed = True
        return top

    def ceiling(self, x, y, zt):
        """The lowest underside over (x, y) higher than 2 m over the floor (a ceiling, a floor above, a beam)."""
        low = None
        for b in self.g_all.near(x - 0.05, y - 0.05, x + 0.05, y + 0.05):
            if b.z0 > zt + 2.0 and b.contains2d(x, y, 0.0) and (low is None or b.z0 < low):
                low = b.z0
        return low

    def corners(self, runs):
        """The inner corners: a run's end (0 or L) meeting another run's end at CORNER_DEG or more, facing it -> where
        along the run the other wall's face crosses it."""
        ends = L24.Grid(2.0)
        for r in runs:
            for e in (0.0, r["L"]):
                x, y = self.at(r, e)
                ends.add((r, e, x, y), (x, y, 0, x, y, 0))
        out = {}
        cos_min = math.cos(math.radians(CORNER_DEG))
        for r in runs:
            for e in (0.0, r["L"]):
                x, y = self.at(r, e)
                inward = 1.0 if e == 0.0 else -1.0
                for (o, oe, ox, oy) in ends.near(x - 0.6, y - 0.6, x + 0.6, y + 0.6):
                    if o is r or abs(o["zt"] - r["zt"]) > 0.3 or math.hypot(ox - x, oy - y) > 0.6:
                        continue
                    if r["n"][0] * o["n"][0] + r["n"][1] * o["n"][1] > cos_min:
                        continue
                    # concave: each run's inside lies in front of the other's face
                    oin = 1.0 if oe == 0.0 else -1.0
                    pin = self.at(r, e + inward * min(1.0, r["L"]))
                    qin = self.at(o, oe + oin * min(1.0, o["L"]))
                    if (qin[0] - x) * r["n"][0] + (qin[1] - y) * r["n"][1] > 0.2 and \
                            (pin[0] - ox) * o["n"][0] + (pin[1] - oy) * o["n"][1] > 0.2:
                        # where the other wall's face crosses this one's (a run often runs on behind the other wall)
                        tn = r["t"][0] * o["n"][0] + r["t"][1] * o["n"][1]
                        if abs(tn) < 0.2:
                            continue
                        sc = ((ox - r["p0"][0]) * o["n"][0] + (oy - r["p0"][1]) * o["n"][1]) / tn
                        prev = out.get((id(r), e))
                        if prev is None or abs(sc - e) < abs(prev - e):
                            out[(id(r), e)] = sc
        return out

    # ------------------------------------------------------------- one spot
    def check(self, r, s):
        """A speaker at s along run r, or None (and why)."""
        pl = self.pl
        w = self.face_at(r, s)
        if w is None:
            return None, "a gap in the wall"
        if id(w["body"]) not in self.solid:
            return None, "glass, not a solid wall"
        x, y = self.at(r, s)
        nx, ny = r["n"]
        zt = r["zt"]
        sec = pl.sector_of(x + nx * 0.6, y + ny * 0.6, zt + 1.0)
        if not sec:
            return None, "outside every sector"
        sid = sec[0]
        if NO_SPEAKERS.match(sid):
            return None, "a shuttle, gangway, lift or mansion (%s)" % re.sub(r"\d+$", "", sid)
        if pl.private(x + nx * 0.6, y + ny * 0.6, zt + 1.0):
            return None, "a private room (the hotel's rooms and suites, the crew cabins)"
        top = self.wall_top(r, s, w)
        ceil = self.ceiling(x + nx * 0.25, y + ny * 0.25, zt)
        h = min(top, zt + MOUNT_MAX) if ceil is None else min(top, ceil, zt + MOUNT_MAX)
        zm = h - BELOW_TOP
        if zm - zt < MIN_CLEAR:
            return None, "the wall or the ceiling too low"
        if zm - 0.1 < w["z0"]:
            return None, "the wall starts over where the speaker would hang"
        tx, ty = r["t"]
        x0, y0_, z0, x1, y1, z1 = CAB
        # the cabinet's room: no collision box in it (the wall's own and its neighbours' are let be)
        cuts = pl.blocked(x + tx * x0, y + ty * x0, tx, ty, nx, ny, x1 - x0, zm + z0, zm + z1, 0.02, y1)
        if any(a < x1 - x0 and b > 0.0 for a, b in cuts):       # (blocked answers every box near the band)
            return None, "something in the way (a box: a sign, lamp, screen, camera, door frame...)"
        cx, cy, cz = x + nx * 0.2, y + ny * 0.2, zm - 0.15
        for d in self.g_decor.near(cx - CLEAR_MESH, cy - CLEAR_MESH, cx + CLEAR_MESH, cy + CLEAR_MESH):
            if (d[0] - cx) ** 2 + (d[1] - cy) ** 2 + (d[2] - cz) ** 2 < CLEAR_MESH ** 2:
                return None, "another mesh at the spot (a sign, lamp, screen...)"
        fx, fy = x + nx * 0.36, y + ny * 0.36
        for zz in (zm - 0.35, zm, zm + 0.1):
            if pl.inside_wall(fx, fy, zz, skip=w["body"]):
                return None, "a wall in front of it"
        return {"x": x + nx * 0.004, "y": y + ny * 0.004, "z": zm, "yaw": L24.strip_yaw(nx, ny), "sector": sid,
                "floor_z": zt, "src": "%s (%s)" % (w["name"], w["side"])}, None

    # ------------------------------------------------------------- the plan
    def run(self):
        runs = self.runs()
        corner_ends = self.corners(runs)
        cand = []
        for k, r in enumerate(runs):
            for e in (0.0, r["L"]):
                sc = corner_ends.get((id(r), e))
                if sc is None:
                    continue
                s = sc + CORNER_IN if e == 0.0 else sc - CORNER_IN
                if 0.3 <= s <= r["L"] - 0.3:
                    cand.append((0, -r["L"], k, s, "corner"))
            n = int(math.floor((r["L"] - 1.0) / STEP))
            for i in range(n + 1):
                s = 0.5 + i * STEP
                if s <= r["L"] - 0.5:
                    cand.append((1, 0.0, k, s, "wall"))
        cand.sort(key=lambda c: (c[0], c[1], c[2], c[3]))
        placed = L24.Grid(MIN_GAP)

        def near(x, y, z, gap):
            for o in placed.near(x - gap, y - gap, x + gap, y + gap):
                if (o["x"] - x) ** 2 + (o["y"] - y) ** 2 + (o["z"] - z) ** 2 < gap ** 2:
                    return True
            return False

        for pri, _, k, s, kind in cand:
            r = runs[k]
            x, y = self.at(r, s)
            # quick: surely too close (a speaker hangs 2.45..3.75 m over its floor: its height within 0.75 m of this)
            if near(x, y, r["zt"] + 3.0, MIN_GAP - 0.8):
                continue
            spk, why = self.check(r, s)
            if spk is None:
                if kind == "corner":
                    self.skip("corner: " + why)
                else:
                    self.skip(why)
                continue
            # exact: where it hangs (2 mm to spare for the layout's 3 decimals)
            if near(spk["x"], spk["y"], spk["z"], MIN_GAP + 0.002):
                continue
            spk["kind"] = kind
            self.speakers.append(spk)
            placed.add(spk, (spk["x"], spk["y"], 0, spk["x"], spk["y"], 0))
            self.stats["corners" if kind == "corner" else "walls"] += 1
            bs = self.stats["by_sector"]
            bs[spk["sector"]] = bs.get(spk["sector"], 0) + 1
        self.stats["runs"] = len(runs)
        self.stats["corner ends"] = len(corner_ends)
        return self.speakers, self.stats
