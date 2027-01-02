"""rails45 (r45): where a player's own things lie at each seat of each kind of table -- the plates you press (generator/models/m_plates.py)
on the table's rim, the row of chips you bet with on the felt before you, and the eye that sees all of it.

  python3 rails45.py           -> generator/data/r45_rails.json, resources/crystal_palace_games/shared/rails.lua
(the single-player mod reads the same file: its tools/rims.py)

Table frames as in shared/tables.lua: x right, y towards the players, z up from the floor, degrees. The rims' heights were measured on the
game's own models (2026: blackjack's and baccarat's lit rim 0.795, poker's leather 0.800, craps' wall 0.933 in the middle and 1.123 at its
ends, roulette's glass rim 1.096 and 1.001 round the wheel, the pool table's wood 0.829).

A seat: plates -- its places from the sitter's left to right (x, y, z, yaw), the last a little apart (STAND UP); chips -- seven places
(x, y, z), 1 to 5,000; eye -- where the camera stands, what it looks at, its height angle: found here so that everything the seat plays with
is in the picture of a 16:9 screen, seen from over the sitter's hands. At the card tables and at craps the plates lie along the picture's
lower rim, so the dealer's words stand along its upper one: a tenth of its height is kept free for them there (WORDS).
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "models"))
import m_layouts as ML  # noqa: E402
import m_reels as MR  # noqa: E402

GAMES = os.path.join(HERE, "..", "resources", "crystal_palace_games", "shared")
PLATE, GAP, APART, CHIP = 0.124, 0.009, 0.030, 0.0465
FOV = {"pool": 58.0, "roulette": 54.0}        # the eye's height angle, degrees
FOVS = 50.0
WORDS = 0.80                                  # nothing one plays with above this much of the picture's upper half


def kinds():
    from lupa import lua54
    L = lua54.LuaRuntime(unpack_returned_tuples=True)
    L.execute(open(os.path.join(GAMES, "tables.lua"), encoding="utf-8").read())

    def py(t):
        if lua54.lua_type(t) != "table":
            return t
        ks = list(t.keys())
        if ks and sorted(map(str, ks)) == sorted(str(i + 1) for i in range(len(ks))) and all(isinstance(k, int) for k in ks):
            return [py(t[i + 1]) for i in range(len(ks))]
        return {str(k): py(v) for k, v in t.items()}
    return py(L.eval("CasinoData.kinds"))


def yaw_to(nx, ny):
    """a thing that reads for somebody standing at its -y side, turned to the sitter who is that way"""
    return math.degrees(math.atan2(nx, -ny)) % 360.0


class Curve:
    """a line on the table, walked from the sitter's left to right"""

    def __init__(self, pts):
        self.p = np.array(pts, float)
        d = np.linalg.norm(np.diff(self.p, axis=0), axis=1)
        self.s = np.r_[0, np.cumsum(d)]

    def at(self, s):
        x = np.interp(s, self.s, self.p[:, 0])
        y = np.interp(s, self.s, self.p[:, 1])
        return np.array([x, y])

    def near(self, a, b):
        """how far along the line comes nearest to the way from a to b"""
        a, b = np.array(a, float), np.array(b, float)
        u = (b - a) / np.linalg.norm(b - a)
        t = np.linspace(0, self.s[-1], 4000)
        q = np.c_[np.interp(t, self.s, self.p[:, 0]), np.interp(t, self.s, self.p[:, 1])] - a
        off = np.abs(q[:, 0] * u[1] - q[:, 1] * u[0]) + np.where(q @ u < 0, 9.0, 0.0)
        return t[int(np.argmin(off))]

    def row(self, s0, offs, away):
        """places at s0 + offs, each turned to the sitter (away: a point well inside the table, which the plates turn their backs on)"""
        out = []
        for o in offs:
            s = min(max(s0 + o, 0.0), self.s[-1])
            p, q0, q1 = self.at(s), self.at(max(s - 0.03, 0)), self.at(min(s + 0.03, self.s[-1]))
            t = (q1 - q0) / np.linalg.norm(q1 - q0)
            n = np.array([t[1], -t[0]])
            if n @ (p - np.array(away)) < 0:
                n = -n
            out.append((p[0], p[1], yaw_to(*n)))
        return out




def places(moves):
    """so many moves side by side, then STAND UP a little apart: the whole row about the sitter's middle"""
    q = [k * (PLATE + GAP) for k in range(moves)]
    q.append(q[-1] + PLATE + APART)
    return [p - q[-1] / 2 for p in q]


def corners(plates):
    """the four corners of every plate (x, y, z, yaw): what has to be in the picture of it"""
    out = []
    for x, y, z, w in plates:
        c, s = math.cos(math.radians(w)), math.sin(math.radians(w))
        out += [[x + a * c - b * s, y + a * s + b * c, z] for a in (-PLATE / 2, PLATE / 2) for b in (-0.026, 0.026)]
    return out


PLATES = places(4)
CHIPS = [(k - 3) * CHIP for k in range(7)]


def eye(pts, face, pitch, fov=FOVS, least=0.0, top=0.94):
    """the nearest place from which every point is in the picture (16:9, `fov` high), looking `pitch` down the way `face`, at least `least` up;
    top: how far up in the picture's upper half they may be"""
    P = np.array(pts, float)
    a = math.radians(pitch)
    f = np.array([face[0] * math.cos(a), face[1] * math.cos(a), -math.sin(a)])
    r = np.array([face[1], -face[0], 0.0])
    u = np.cross(r, f)
    ty = math.tan(math.radians(fov / 2)) * 0.94
    tu = math.tan(math.radians(fov / 2)) * top
    tx = math.tan(math.radians(fov / 2)) * 16 / 9 * 0.94
    X, Y, Z = P @ r, P @ u, P @ f
    # the camera at (cx, cy, cz) in (r, u, f): |X - cx| <= tx (Z - cz), -ty (Z - cz) <= Y - cy <= tu (Z - cz): the four sides each give a line
    best = None
    for cz in np.arange(Z.min() - 0.15, Z.min() - 6.0, -0.01):
        d = Z - cz
        x0, x1 = (X - tx * d).max(), (X + tx * d).min()
        y0, y1 = (Y - tu * d).max(), (Y + ty * d).min()
        if x0 <= x1 and y0 <= y1 and (((x0 + x1) / 2) * r + ((y0 + y1) / 2) * u + cz * f)[2] >= least:
            best = ((x0 + x1) / 2, (y0 + y1) / 2, cz)
            break
    c = best[0] * r + best[1] * u + best[2] * f
    look = c + f * ((P - c) @ f).mean()
    return [round(float(v), 3) for v in c], [round(float(v), 3) for v in look]


def build():
    K = kinds()
    out = {}
    # ---------------------------------------------------------------- blackjack A and B, baccarat: the lit rim round the felt
    for kind, felt in (("bj_a", "bj_a"), ("bj_b", "bj_b"), ("baccarat", "bj_b")):
        k = K[kind]
        poly = ML.felt_outline(felt)
        rows = {}
        for name, d in (("plates", 0.073), ("chips", -0.030)):
            q = [p for p in ML.offset(poly, d)]
            # from the sitter's left (+x) round to the right (-x): the outline runs counter-clockwise from the dealer's right
            q = [p for p in q if p[1] > 0.02]
            i = int(np.argmax([p[0] - p[1] * 0.2 for p in q]))
            q = q[i:] + q[:i]
            if q[1][1] < q[0][1]:
                q = q[::-1]
            rows[name] = Curve(q)
        seats = []
        for n, s in enumerate(k["seats"]):
            b = k["bets"][n] if "bets" in k else k["boxes"][n]["player"]
            a = (b[0], b[1])
            t = (s["x"], s["y"])
            inside = (0.0, 0.25)
            P = rows["plates"].row(rows["plates"].near(a, t), PLATES, inside)
            C = rows["chips"].row(rows["chips"].near(a, t), CHIPS, inside)
            plates = [[x, y, 0.7955, w] for x, y, w in P]
            chips = [[x, y, k["felt"]] for x, y, w in C]
            see = corners(plates) + chips + [[a[0], a[1], k["felt"]]]
            if "bets" in k:
                see += [[k["hands"][n]["x"], k["hands"][n]["y"], k["felt"]], [k["dealer"]["x"] + .06, k["dealer"]["y"] - .09, k["felt"]], [k["dealer"]["x"] - .16, k["dealer"]["y"] - .09, k["felt"]]]
            else:
                see += [[v[0], v[1], k["felt"]] for v in k["boxes"][n].values()] + [[v[0] + q, v[1] - .11, k["felt"]] for v in k["cards"].values() for q in (-.14, .16)]
            m = np.mean(np.array(see), axis=0)
            f = np.array([m[0] - t[0], m[1] - t[1]])
            f /= np.linalg.norm(f)
            e, l = eye(see, f, 56.0, least=1.72, top=WORDS)
            seats.append({"plates": plates, "chips": chips, "eye": e, "look": l})
        out[kind] = seats
    # ---------------------------------------------------------------- roulette: the glass rim before the layout, one place for its three seats
    k = K["roulette"]
    cells = k["cells"]
    xs = [v[0] for v in cells.values()]
    ys = [v[1] for v in cells.values()]
    cx = (min(xs) + max(xs)) / 2
    seats = []
    for s in k["seats"]:
        plates = [[cx - o, 0.640, 1.0965, 180.0] for o in PLATES]
        chips = [[cx - o, 0.542, k["felt"]] for o in CHIPS]
        see = corners(plates) + [[x, y, k["felt"]] for x in (min(xs) - .06, max(xs) + .06) for y in (min(ys) - .07, 0.66)]
        # the eye stands between the seat and the layout's middle
        f = np.array([cx - (s["x"] * .35 + cx * .65), 0.0 - 1.25])
        f /= np.linalg.norm(f)
        e, l = eye(see, f, 58.0, FOV["roulette"], 1.95)
        seats.append({"plates": plates, "chips": chips, "eye": e, "look": l})
    out["roulette"] = seats
    # ---------------------------------------------------------------- craps: the players stand at the -x side and look along +x
    k = K["craps"]
    seats = []
    for n, s in enumerate(k["seats"]):
        end = abs(s["y"]) > 1.0
        y0 = math.copysign(1.18 if end else 0.30, s["y"])
        x, z = (-0.905, 1.1235) if end else (-0.866, 0.934)
        plates = [[x, y0 - o, z, 270.0] for o in places(2)]
        chips = [[-0.700, y0 - o, k["felt"]] for o in CHIPS]
        sp = k["spots"][n]
        box = [v for a, v in sp.items() if isinstance(v, list)] + [v for a in ("place", "hard") for v in sp[a].values()]
        see = corners(plates) + chips + [[v[0], v[1], k["felt"]] for v in box] + [[k["dice"]["x1"], k["dice"][q], k["felt"]] for q in ("y0", "y1")]
        f = np.array([1.0, -0.25 * np.sign(s["y"]) if end else 0.0])
        f /= np.linalg.norm(f)
        e, l = eye(see, f, 60.0, least=1.95, top=WORDS)
        seats.append({"plates": plates, "chips": chips, "eye": e, "look": l})
    out["craps"] = seats
    # ---------------------------------------------------------------- hold'em: the leather rim, 6 cm in from the table's edge
    k = K["poker"]
    X, Y0, Y1, R = 1.496 - 0.062, -0.712 + 0.062, 0.777 - 0.062, 0.64
    pts = []
    for (cx_, cy_), a0 in (((X - R, Y0 + R), -90), ((X - R, Y1 - R), 0), ((-X + R, Y1 - R), 90), ((-X + R, Y0 + R), 180)):
        for i in range(31):
            a = math.radians(a0 + 3 * i)
            pts.append((cx_ + R * math.cos(a), cy_ + R * math.sin(a)))
    # counter-clockwise, from the one side of the dealer's box round to the other
    pts = [(0.36, Y0)] + pts + [(-0.36, Y0)]
    ring = Curve(pts)
    seats = []
    for n, s in enumerate(k["seats"]):
        a, t = s["cards"], (s["x"], s["y"])
        m = np.array([0.0, 0.0])
        n_ = np.array(t) - np.array(a)
        n_ /= np.linalg.norm(n_)
        s0 = ring.near(a, t)
        # the sitter looks at the middle; to the right is -90 degrees of that way
        right = np.array([-n_[1], n_[0]])                 # f = -n; right of f = (f.y, -f.x) = (-n.y, n.x)
        d = ring.at(min(s0 + .05, ring.s[-1])) - ring.at(max(s0 - .05, 0))
        sg = 1.0 if d @ right > 0 else -1.0
        P = ring.row(s0, [sg * o for o in PLATES], (0.0, 0.0))
        # seats beside the dealer's box: the row must not run onto it
        if t[1] < -1.0:
            far = 0.44 + PLATE / 2                    # (the dealer's box)
            over = max(far - min(abs(p[0]) for p in P), 0.0)
            if over > 0:
                away = np.sign(t[0])
                dd = ring.at(min(s0 + .05, ring.s[-1]))[0] - ring.at(max(s0 - .05, 0))[0]
                P = ring.row(s0 + over * (1 if dd * away > 0 else -1), [sg * o for o in PLATES], (0.0, 0.0))
        plates = [[x, y, 0.8005, w] for x, y, w in P]
        see = corners(plates) + [[a[0], a[1], k["felt"]], [s["stack"][0], s["stack"][1], k["felt"]], [s["bet"][0], s["bet"][1], k["felt"]]]
        see += [[v[0] + q, v[1], k["felt"]] for v in k["board"] for q in (-.05, .05)]
        see += [[k["pot"][0], k["pot"][1], k["felt"] + .11]]               # (the pot and its number over it)
        f = -n_
        e, l = eye(see, f, 58.0, least=1.72, top=WORDS)
        seats.append({"plates": plates, "chips": [], "eye": e, "look": l})
    out["poker"] = seats
    # ---------------------------------------------------------------- pool: the table's wood
    k = K["pool"]
    seats = []
    for s in k["seats"]:
        sg = np.sign(s["y"])
        plates = [[-o * sg, 0.818 * sg, 0.829, 180.0 if sg > 0 else 0.0] for o in places(1)]
        # (under the lamp: three shades 1.52 m up and 0.25 m either side of the middle)
        see = [[x, y, k["felt"]] for x in (-1.50, 1.50) for y in (-.80, .80)]
        e, l = eye(see, np.array([0.0, -sg]), 47.0, FOV["pool"])
        back, high = abs(e[1]), e[2]
        assert 0.8 + (high - 0.8) * (0.72 + 0.25) / (0.72 + back) < 1.50, ("the lamp is in the way", e)
        seats.append({"plates": plates, "chips": [], "eye": e, "look": l})
    out["pool"] = seats
    # ---------------------------------------------------------------- the slot machines: the ledge under the reels (m_reels.py)
    (la, lz), (lb, lw) = MR.REELS["ledge"]
    plates = [[-o, (la + lb) / 2, (lz + lw) / 2, 180.0, 45.0] for o in PLATES]
    out["slots"] = [{"plates": plates, "chips": [], "eye": [0.0, 1.15, 1.85], "look": [0.0, -0.05, 1.775]}]
    for v in out.values():
        for s in v:
            s["plates"] = [[round(float(a), 4) for a in p[:3]] + [round(float(p[3]) % 360, 2)] + [round(float(a), 2) for a in p[4:]] for p in s["plates"]]
            s["chips"] = [[round(float(a), 4) for a in p] for p in s["chips"]]
    return out


def lua(R):
    o = ["-- GENERATED by generator/rails45.py -- do not edit by hand.",
         "-- r45: a player's own things at each seat (the tables' own frames): the plates on the rim (x, y, z, yaw: the moves from the",
         "-- sitter's left to right, then STAND UP), the seven chips on the felt (x, y, z: 1 to 5,000), the eye that sees all of it.",
         "CasinoRails = { fov = { default = %g, %s }, kinds = {" % (FOVS, ", ".join("%s = %g" % a for a in FOV.items()))]
    f = lambda p: "{ " + ", ".join("%g" % a for a in p) + " }"
    for k, seats in R.items():
        o.append("  %s = {" % k)
        for s in seats:
            o.append("    { plates = { %s }," % ", ".join(f(p) for p in s["plates"]))
            o.append("      chips = { %s }," % ", ".join(f(p) for p in s["chips"]))
            o.append("      eye = %s, look = %s }," % (f(s["eye"]), f(s["look"])))
        o.append("  },")
    r = MR.REELS
    o.append("},")
    o.append("  -- the slot machines' reels (generator/models/m_reels.py): the drums' axis, a piece of a drum (radians, degrees), the reels' middles,")
    o.append("  -- the strip for the numbers, the glass that says what pays and the eye for it")
    o.append("  reels = { axis = { %g, %g }, r = %g, step = %.5f, half = %g, front = %g, strip = { %g, %g }," % (
        r["axis_y"], r["axis_z"], r["r"], math.degrees(r["step"]), r["half"], r["front"], (r["strip"][0] + r["strip"][1]) / 2, r["strip"][1] - r["strip"][0]))
    o.append("            x = { [3] = %s, [5] = %s }," % (f(MR.centres(3)), f(MR.centres(5))))
    a, b, w = r["pays"]
    o.append("            pays = { eye = { 0, 0.95, %g }, look = { 0, -0.2, %g }, fov = 46 } }," % ((a + b) / 2 + 0.30, (a + b) / 2))
    o.append("}")
    ids = json.load(open(os.path.join(HERE, "models", "ids.json"), encoding="utf-8"))["meshes"]
    o.append("")
    o.append("-- what is pressed and held, the reels (generator/models/pack45.py): with the tables' other models")
    o.append("for name, id in pairs({")
    row = ""
    for k in sorted(ids):
        if k.startswith(("cp_plate_", "cp_aim_", "cp_hand_ring", "cp_reel")):
            row += '%s = "%s", ' % (k[3:], ids[k][len(k) + 1:])
            if len(row) > 120:
                o.append("  " + row.rstrip())
                row = ""
    o.append("  " + row.rstrip())
    o.append("}) do")
    o.append('  local file = "cp_" .. name .. "_" .. id')
    o.append('  CasinoData.models[name] = "ncwe\\\\custom\\\\" .. file .. "\\\\" .. file .. ".mesh"')
    o.append("end")
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    R = build()
    if "--dry" not in sys.argv:
        json.dump({"_how": __doc__.strip().split("\n\n")[1].replace("\n", " "), "fov": dict(FOV, default=FOVS), "kinds": R}, open(os.path.join(HERE, "data", "r45_rails.json"), "w"), indent=1)
        open(os.path.join(GAMES, "rails.lua"), "w", encoding="utf-8", newline="\n").write(lua(R))
    for k, v in R.items():
        for i, s in enumerate(v):
            print(k, i + 1, "eye", s["eye"], "look", s["look"], "plates", [p[:2] + [p[3]] for p in s["plates"]])
