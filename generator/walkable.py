"""walkable.py: where can a player walk off an edge? (r16)

The collision boxes of a project (exact oriented-box tests, any rotation) are rasterised round a spot -- a lift's
landing door -- at one floor height: every cell is "wall" (a box from 0.3 m to 1.6 m up), "floor" (a box just under
the surface), "step" (a floor within 1 m below) or "void" (nothing within 1 m below: a drop). The floor reachable from
the spot in front of the door is flood-filled (the closed landing door counts as solid) and every void cell next to it
is an open edge. A player is not a point: walls count 0.2 m thicker than they are (a capsule's reach), so a gap
narrower than 0.4 m is closed; the region reaches 0.6 m behind the face, so a hole at the face's foot is judged
whole. Used by build16_fix (in the design frame, to plug the small holes it finds) and by the tests (on the
exported world, with the shift).
"""
import math
from collections import deque


def _qrot(q, v):
    x, y, z, w = q
    ux, uy, uz = v
    tx, ty, tz = 2 * (y * uz - z * uy), 2 * (z * ux - x * uz), 2 * (x * uy - y * ux)
    return (ux + w * tx + (y * tz - z * ty), uy + w * ty + (z * tx - x * tz), uz + w * tz + (x * ty - y * tx))


def _qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


class Box:
    __slots__ = ("c", "q", "qi", "h", "name", "lo", "hi")

    def __init__(self, c, q, h, name=""):
        self.c, self.q, self.h, self.name = c, q, h, name
        self.qi = (-q[0], -q[1], -q[2], q[3])
        xs, ys, zs = [], [], []
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    v = _qrot(q, (sx * h[0], sy * h[1], sz * h[2]))
                    xs.append(c[0] + v[0])
                    ys.append(c[1] + v[1])
                    zs.append(c[2] + v[2])
        self.lo, self.hi = (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))

    def contains(self, p, pad=0.0):
        if not (self.lo[0] - pad <= p[0] <= self.hi[0] + pad and self.lo[1] - pad <= p[1] <= self.hi[1] + pad
                and self.lo[2] - pad <= p[2] <= self.hi[2] + pad):
            return False
        v = _qrot(self.qi, (p[0] - self.c[0], p[1] - self.c[1], p[2] - self.c[2]))
        return abs(v[0]) <= self.h[0] + pad and abs(v[1]) <= self.h[1] + pad and abs(v[2]) <= self.h[2] + pad


def boxes_of(collisions, shift=(0.0, 0.0, 0.0)):
    """Box shapes of NCWE collisions (Changes.Collisions values), moved by -shift (world -> design frame)."""
    out = []
    for c in collisions:
        t = c["Transform"]
        pos = (t["Position"]["X"] - shift[0], t["Position"]["Y"] - shift[1], t["Position"]["Z"] - shift[2])
        r = t["Rotation"]
        q = (0.0, 0.0, 0.0, 1.0) if r.get("IsIdentity") else (r["X"], r["Y"], r["Z"], r["W"])
        for sh in c["Shapes"]:
            if sh.get("IsMesh") or sh.get("Kind", 0) != 0:
                continue
            h, sp = sh["HalfExtents"], sh["Position"]
            sr = sh.get("Rotation") or {"IsIdentity": True}
            off = _qrot(q, (sp["X"], sp["Y"], sp["Z"]))
            qs = q if sr.get("IsIdentity") else _qmul(q, (sr["X"], sr["Y"], sr["Z"], sr["W"]))
            out.append(Box((pos[0] + off[0], pos[1] + off[1], pos[2] + off[2]), qs, (h["X"], h["Y"], h["Z"]),
                           c.get("Name") or ""))
    return out


def audit_landing(boxes, door_xy, normal, z0, door_half, cell=0.10, half_w=9.0, depth=11.0, behind=0.6, reach=0.2):
    """Flood-fill the floor in front of one landing door. door_xy: the door's centre on the face's outer plane;
    normal: the face's outward normal (axis-aligned); door_half: half the closed door leaf's width.
    Returns {"reachable": n, "edges": [groups of void cells as boxes], "start": kind}."""
    nx_, ny_ = normal
    assert abs(nx_) < 1e-6 or abs(ny_) < 1e-6, "axis-aligned faces only"
    tx, ty = -ny_, nx_
    # the region: half_w either side of the door along the face, depth out from it
    pts = [(door_xy[0] + tx * s * half_w + nx_ * d, door_xy[1] + ty * s * half_w + ny_ * d) for s in (-1, 1)
           for d in (-behind, depth)]
    x0, x1 = min(q[0] for q in pts), max(q[0] for q in pts)
    y0, y1 = min(q[1] for q in pts), max(q[1] for q in pts)
    near = [b for b in boxes if b.hi[0] >= x0 - 0.5 and b.lo[0] <= x1 + 0.5 and b.hi[1] >= y0 - 0.5
            and b.lo[1] <= y1 + 0.5 and b.hi[2] >= z0 - 1.2 and b.lo[2] <= z0 + 1.8]
    yaw = math.atan2(ty, tx)
    door = Box((door_xy[0] - nx_ * 0.05, door_xy[1] - ny_ * 0.05, z0 + 1.2), (0.0, 0.0, math.sin(yaw / 2.0), math.cos(yaw / 2.0)),
               (door_half, 0.08, 1.2), "closed landing door")
    near.append(door)
    nx, ny = int(round((x1 - x0) / cell)), int(round((y1 - y0) / cell))

    def pt(i, j):
        return (x0 + (i + 0.5) * cell, y0 + (j + 0.5) * cell)

    cache = {}

    def kind(i, j):
        k = cache.get((i, j))
        if k is not None:
            return k
        x, y = pt(i, j)
        if any(b.contains((x, y, z), pad=reach) for b in near for z in (z0 + 0.3, z0 + 0.9, z0 + 1.6)):
            k = "wall"
        elif any(b.contains((x, y, z0 - 0.04), pad=0.02) for b in near):
            k = "floor"
        elif any(b.contains((x, y, z)) for b in near for z in (z0 - 0.35, z0 - 0.7, z0 - 1.0)):
            k = "step"
        else:
            k = "void"
        cache[(i, j)] = k
        return k

    sx, sy = door_xy[0] + nx_ * 0.8, door_xy[1] + ny_ * 0.8
    si, sj = int((sx - x0) / cell), int((sy - y0) / cell)
    start = kind(si, sj)
    if start != "floor":
        return {"reachable": 0, "edges": [], "start": start}
    seen = {(si, sj)}
    dq = deque([(si, sj)])
    edge = set()
    while dq:
        i, j = dq.popleft()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (i + di, j + dj)
            if not (0 <= n[0] < nx and 0 <= n[1] < ny):
                continue
            k = kind(*n)
            if k == "floor":
                if n not in seen:
                    seen.add(n)
                    dq.append(n)
            elif k == "void":
                edge.add(n)
    # each edge group grown to the whole void it belongs to (inside the region), so a hole is filled whole and an
    # open side is seen to be open (it runs on to the region's border)
    groups = []
    todo = set(edge)
    while todo:
        seed = todo.pop()
        g, q = {seed}, deque([seed])
        border = False
        while q:
            i, j = q.popleft()
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (i + di, j + dj)
                if not (0 <= n[0] < nx and 0 <= n[1] < ny):
                    border = True
                    continue
                if n in g or kind(*n) != "void":
                    continue
                if len(g) > 4000:
                    border = True
                    continue
                g.add(n)
                q.append(n)
                todo.discard(n)
        xs = [pt(i, j)[0] for i, j in g]
        ys = [pt(i, j)[1] for i, j in g]
        groups.append({"x": [round(min(xs) - cell / 2, 3), round(max(xs) + cell / 2, 3)],
                       "y": [round(min(ys) - cell / 2, 3), round(max(ys) + cell / 2, 3)],
                       "cells": len(g), "area": round(len(g) * cell * cell, 3), "open": border,
                       "touching": len(edge & g)})
    groups.sort(key=lambda r: (-r["cells"], r["x"][0], r["y"][0]))
    return {"reachable": len(seen), "edges": groups, "start": start}


class BoxIndex:
    """r22: boxes bucketed on a horizontal grid, for many point tests over one area."""

    def __init__(self, boxes, cell=1.0):
        self.cell, self.b = cell, {}
        for bx in boxes:
            for i in range(int(math.floor(bx.lo[0] / cell)), int(math.floor(bx.hi[0] / cell)) + 1):
                for j in range(int(math.floor(bx.lo[1] / cell)), int(math.floor(bx.hi[1] / cell)) + 1):
                    self.b.setdefault((i, j), []).append(bx)

    def at(self, x, y):
        return self.b.get((int(math.floor(x / self.cell)), int(math.floor(y / self.cell))), ())


def audit_floor(boxes, start, z0, corners, cell=0.10, reach=0.2):
    """r22: the floor at z0 reachable from `start` (x, y) inside the polygon `corners` [(x, y)...] (convex, any turn),
    and the void cells (nothing within 1 m below) next to it: drops a player could walk off. Cells within `reach` of a
    wall (a box from 0.3 m to 1.6 m up) are walls; a floor cell has a box just under z0; a step one within 1 m below.
    Returns {"start": kind, "reachable": n, "edges": [groups as in audit_landing]}."""
    xs, ys = [q[0] for q in corners], [q[1] for q in corners]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    near = [b for b in boxes if b.hi[0] >= x0 - 0.5 and b.lo[0] <= x1 + 0.5 and b.hi[1] >= y0 - 0.5 and b.lo[1] <= y1 + 0.5
            and b.hi[2] >= z0 - 1.2 and b.lo[2] <= z0 + 1.8]
    idx = BoxIndex(near, 1.0)
    n = len(corners)

    def inside_poly(x, y):
        sgn = 0
        for k in range(n):
            ax, ay = corners[k]
            bx, by = corners[(k + 1) % n]
            c = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
            if abs(c) < 1e-12:
                continue
            s = 1 if c > 0 else -1
            if sgn == 0:
                sgn = s
            elif s != sgn:
                return False
        return True

    nx, ny = int(math.ceil((x1 - x0) / cell)), int(math.ceil((y1 - y0) / cell))

    def pt(i, j):
        return (x0 + (i + 0.5) * cell, y0 + (j + 0.5) * cell)

    cache = {}

    def kind(i, j):
        k = cache.get((i, j))
        if k is not None:
            return k
        x, y = pt(i, j)
        if not inside_poly(x, y):
            k = "out"
        else:
            cand = set()
            for dx in (-reach, 0.0, reach):
                for dy in (-reach, 0.0, reach):
                    cand.update(idx.at(x + dx, y + dy))
            if any(b.contains((x, y, z), pad=reach) for b in cand for z in (z0 + 0.3, z0 + 0.9, z0 + 1.6)):
                k = "wall"
            elif any(b.contains((x, y, z0 - 0.04), pad=0.02) for b in cand):
                k = "floor"
            elif any(b.contains((x, y, z)) for b in cand for z in (z0 - 0.35, z0 - 0.7, z0 - 1.0)):
                k = "step"
            else:
                k = "void"
        cache[(i, j)] = k
        return k

    si, sj = int((start[0] - x0) / cell), int((start[1] - y0) / cell)
    st = kind(si, sj)
    if st != "floor":
        return {"start": st, "reachable": 0, "edges": []}
    seen = {(si, sj)}
    dq = deque([(si, sj)])
    edge = set()
    while dq:
        i, j = dq.popleft()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            m = (i + di, j + dj)
            if not (0 <= m[0] < nx and 0 <= m[1] < ny):
                continue
            k = kind(*m)
            if k == "floor" and m not in seen:
                seen.add(m)
                dq.append(m)
            elif k == "void":
                edge.add(m)
    groups = []
    todo = set(edge)
    while todo:
        seed = todo.pop()
        g, q = {seed}, deque([seed])
        while q:
            i, j = q.popleft()
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                m = (i + di, j + dj)
                if m in edge and m not in g:
                    g.add(m)
                    q.append(m)
                    todo.discard(m)
        gx = [pt(i, j)[0] for i, j in g]
        gy = [pt(i, j)[1] for i, j in g]
        groups.append({"x": [round(min(gx), 2), round(max(gx), 2)], "y": [round(min(gy), 2), round(max(gy), 2)],
                       "cells": len(g)})
    groups.sort(key=lambda r: -r["cells"])
    return {"start": st, "reachable": len(seen), "edges": groups}
