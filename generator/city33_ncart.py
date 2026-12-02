# r33: NCART in Night City -- the game's own NCART network made a networked system every player shares.
#
# The owner (2026-11-29): "implement this networked ncart system to the games map in night city so the base game ncart
# sync between players as a full system and it uses the same track as it the one that goes all the way around the city".
#
# What the game has (read from the installed game, 2026-12-01: generator/data/ncart_vanilla_r33.json and
# ncart_markers_r33.json -- quest sector quest_4b1cab1036dcd59e and the always-loaded sectors):
#   * 19 stations, each with the spot where a train stands (worldAISpotNode ue_metro_station_NN_<name>_train, _a/_b where a
#     station has two platforms), its hall's trigger (ue_metro_tr_station_NN_<name>_area) and the marker where an arriving
#     rider is set down (ue_metro_station_NN_<name>_arrival);
#   * 31 tracks between stations: the paths the game's own train follows (worldSpeedSplineNode ue_metro_spl_X_to_Y, cubic
#     Bezier: control points with their in and out handles), the same rails both ways. Tested against the rails
#     themselves (the bended track meshes, rt_single_metro_line_*): within 0.4 m (median) everywhere; a train's root
#     (the props' pivot) on the path sits on the viaduct (NCWE Studio, 2026-12-01).
#
# The lines (one train each: no two trains ever on the same stretch of rail at once):
#   * CL City Loop -- the line all the way round the city: Downtown North, City Center, Arasaka Tower, Vista del Rey,
#     Glen South, Wellsprings, Glen North, Glen Ebunike, Japantown South, Japantown North, Little China Megabuilding,
#     and round again (9.9 km, the rails' one through loop: no reversal anywhere);
#   * WL Watson Line -- Downtown North to Little China North, Little China Hospital, Arasaka Waterfront and back;
#   * SL Santo Domingo Line -- Japantown North to Charter Hill, Rancho Coronado, Arroyo and back;
#   * PL Pacifica Line -- Arroyo to Pacifica Stadium and back;
#   * AL Arasaka Line -- the deep platforms: Arasaka Tower to Vista del Rey and back;
#   * KL Kabuki Line -- City Center to Little China South and back.
# The Watson and Santo Domingo lines end on the loop's rails (the last 415 m into Downtown North, the last 499 m into
# Japantown North): the three trains share one period and run offset so that no two are ever within SEP_MIN of each
# other (checked here, every half second of the period). Every other line has rails of its own.
#
# Writes resources/crystal_palace/shared/citycart_data.lua (CrystalPalace.cityData) and prints the report. Deterministic.
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VAN = json.load(open(os.path.join(HERE, "data", "ncart_vanilla_r33.json")))
MARK = json.load(open(os.path.join(HERE, "data", "ncart_markers_r33.json")))
OUT = os.path.join(ROOT, "resources", "crystal_palace", "shared", "citycart_data.lua")

SPEED, ACCEL, DWELL, DOORS_CLOSE = 20.0, 1.0, 20.0, 4.0
STEP = 4.0                      # the paths' points, every this many metres
SEP_MIN = 120.0                 # trains of lines that share rails: never closer than this (their middles)
PHASE_STEP = 5.0                # the offsets tried
EPOCH = 1790000000

NAMES = {"01": "Arasaka Waterfront", "02": "Little China Hospital", "03": "Little China North", "04": "Little China South",
         "05": "Japantown North", "06": "Japantown South", "07": "Downtown North", "08": "Arroyo", "09": "City Center",
         "10": "Arasaka Tower", "11": "Wellsprings", "12": "Glen North", "13": "Glen South", "14": "Vista del Rey",
         "15": "Rancho Coronado", "16": "Little China Megabuilding", "17": "Charter Hill", "18": "Glen Ebunike",
         "19": "Pacifica Stadium"}

# a line: its stations in the order its train runs them (a platform letter where the station has two); a loop returns to
# its first station, a shuttle runs to its last and back
LINES = [
    {"id": "CL", "name": "City Loop", "color": "#E8B04A", "kind": "loop",
     "stops": ["07", "09b", "10b", "14b", "13", "11", "12", "18", "06", "05", "16"]},
    {"id": "WL", "name": "Watson Line", "color": "#4AB0E8", "kind": "shuttle", "stops": ["07", "03", "02", "01"],
     "shares": "CL"},
    {"id": "SL", "name": "Santo Domingo Line", "color": "#E8664A", "kind": "shuttle", "stops": ["05", "17", "15", "08a"],
     "shares": "CL"},
    {"id": "PL", "name": "Pacifica Line", "color": "#6BD36B", "kind": "shuttle", "stops": ["08b", "19"]},
    {"id": "AL", "name": "Arasaka Line", "color": "#D36BD3", "kind": "shuttle", "stops": ["10a", "14a"]},
    {"id": "KL", "name": "Kabuki Line", "color": "#4AE8C8", "kind": "shuttle", "stops": ["09a", "04"]},
]


def _nm(s):
    return s.replace("{", "").replace("}", "")


# ---- the stations: the spots trains stand at, the halls, the arrival markers
SPOTS = {}
for sp in VAN["spots"]:
    n = _nm(sp["name"])
    if n.endswith("_reversed"):
        continue
    num = n[len("ue_metro_station_"):][:2]
    plat = n[-1] if n.endswith(("_train_a", "_train_b")) else ""
    q = sp["rot"]
    SPOTS[num + plat] = {"pos": sp["pos"], "yaw": round(math.degrees(2.0 * math.atan2(q[2], q[3])), 2)}
AREAS = {}
for t in VAN["triggers"]:
    n = _nm(t["name"])
    AREAS[n[len("ue_metro_tr_station_"):][:2]] = t["pos"]
ARRIVE = {}
for m in MARK:
    n = m["name"]
    if n.startswith("ue_metro_station_") and n.endswith("_arrival"):
        ARRIVE[n[len("ue_metro_station_"):][:2]] = {"pos": m["pos"], "yaw": m.get("yaw") or 0.0}
assert len(AREAS) == 19 and len(ARRIVE) == 19, (len(AREAS), len(ARRIVE))


def station_of(tok):
    return tok[:2]



# ---- the tracks: the game's Bezier paths, sampled
def _bez(p0, c1, c2, p1, t):
    u = 1.0 - t
    return tuple(u * u * u * p0[k] + 3 * u * u * t * c1[k] + 3 * u * t * t * c2[k] + t * t * t * p1[k] for k in range(3))


def _toward(P, Q, h1, h2):
    """Of a point's two handles (the same line, opposite ways), the one pointing towards Q: the game stores some points'
    handles the other way round (04-09's middle points, 2026-12-01), which drawn as they are makes a loop of the curve."""
    d = [Q[j] - P[j] for j in range(3)]
    return h1 if sum(h1[j] * d[j] for j in range(3)) >= sum(h2[j] * d[j] for j in range(3)) else h2


FLIPPED = []


def spline_points(s, fine=0.25):
    cps = s["cps"]
    out = []
    for k in range(len(cps) - 1):
        P0, P1 = cps[k]["p"], cps[k + 1]["p"]
        h0 = _toward(P0, P1, cps[k]["tout"], cps[k]["tin"])
        h1 = _toward(P1, P0, cps[k + 1]["tin"], cps[k + 1]["tout"])
        if h0 is not cps[k]["tout"] or h1 is not cps[k + 1]["tin"]:
            FLIPPED.append((_nm(s["name"]), k))
        c1 = [P0[j] + h0[j] for j in range(3)]
        c2 = [P1[j] + h1[j] for j in range(3)]
        L = math.dist(P0, c1) + math.dist(c1, c2) + math.dist(c2, P1)
        n = max(4, int(L / fine))
        out.extend(_bez(P0, c1, c2, P1, i / n) for i in range(n))
    out.append(tuple(cps[-1]["p"]))
    return out


TRACK = {}
for s in VAN["splines"]:
    nm = _nm(s["name"])[len("ue_metro_spl_"):]
    a, b = nm.split("_to_")
    key = tuple(sorted((a, b)))
    if key not in TRACK:
        TRACK[key] = spline_points(s)
# no track turns back on itself anywhere (a loop of the curve): over every 2 m the way it goes turns by less than 60 deg
for key, pts in TRACK.items():
    c = [0.0]
    for i in range(1, len(pts)):
        c.append(c[-1] + math.dist(pts[i - 1], pts[i]))
    j = 0
    prev = None
    for i in range(len(pts)):
        while j < len(pts) - 1 and c[j] - c[i] < 2.0:
            j += 1
        if j <= i:
            break
        h = math.degrees(math.atan2(pts[j][1] - pts[i][1], pts[j][0] - pts[i][0]))
        if prev is not None and c[i] > 3.0 and c[-1] - c[i] > 3.0:
            assert abs(((h - prev + 180.0) % 360.0) - 180.0) < 60.0, ("a track turns back on itself", key, round(c[i], 1))
        prev = h


def _tok_spot(tok):
    return SPOTS[tok]["pos"]


def _link_key(a, b):
    """The track between two stops (the game names a platform only where its tracks need it: 14a, 09a, 10b...)."""
    for ka in (a, a[:2]):
        for kb in (b, b[:2]):
            k = tuple(sorted((ka, kb)))
            if k in TRACK:
                return k
    raise KeyError((a, b))


def _cum(pts):
    c = [0.0]
    for i in range(1, len(pts)):
        c.append(c[-1] + math.dist(pts[i - 1], pts[i]))
    return c


HOOKS = []


def unhook(pts, spot, what):
    """Some of the game's tracks start with a hook: a metre or two the wrong way past the station's spot and back again
    (its train is turned round there). Cut it: the track from where it leaves the spot for good, starting at the spot."""
    c = _cum(pts)
    i10 = next((i for i in range(len(pts)) if c[i] >= 10.0), len(pts) - 1)
    ux, uy = pts[i10][0] - spot[0], pts[i10][1] - spot[1]
    n = math.hypot(ux, uy)
    ux, uy = ux / n, uy / n
    k = 0
    for i in range(len(pts)):
        if c[i] > 25.0:
            break
        if (pts[i][0] - spot[0]) * ux + (pts[i][1] - spot[1]) * uy <= 0.05:
            k = i
    if k > 0:
        back = -min((pts[i][0] - spot[0]) * ux + (pts[i][1] - spot[1]) * uy for i in range(k + 1))
        HOOKS.append((what, round(c[k], 2), round(back, 2)))
    return [tuple(spot)] + [tuple(p) for p in pts[k + 1:]]


def link_points(a, b):
    """The track from stop a's spot to stop b's (turned round when the game drew it the other way), its hooks cut."""
    pts = TRACK[_link_key(a, b)]
    pa, pb = _tok_spot(a), _tok_spot(b)
    d0 = math.dist(pts[0], pa) + math.dist(pts[-1], pb)
    d1 = math.dist(pts[-1], pa) + math.dist(pts[0], pb)
    if d1 < d0:
        pts = list(reversed(pts))
    assert math.dist(pts[0], pa) < 0.2 and math.dist(pts[-1], pb) < 0.2, ("a track's ends off its stations", a, b)
    pts = unhook(pts, pa, "%s>%s at %s" % (a, b, a))
    pts = list(reversed(unhook(list(reversed(pts)), pb, "%s>%s at %s" % (a, b, b))))
    return pts


def resample(pts, step):
    cum = _cum(pts)
    L = cum[-1]
    n = max(1, int(round(L / step)))
    out, j = [], 0
    for k in range(n + 1):
        s = L * k / n
        while j < len(cum) - 2 and cum[j + 1] < s:
            j += 1
        f = (s - cum[j]) / max(1e-9, cum[j + 1] - cum[j])
        out.append(tuple(pts[j][q] + (pts[j + 1][q] - pts[j][q]) * f for q in range(3)))
    return out, L


def _heading(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def _turn(h1, h2):
    return ((h2 - h1 + 180.0) % 360.0) - 180.0


def _dir_at(pts, at_end, m=8.0):
    """The heading over the first (or last) m metres."""
    c = _cum(pts)
    if not at_end:
        i = next((i for i in range(len(pts)) if c[i] >= m), len(pts) - 1)
        return _heading(pts[0], pts[i])
    i = next((i for i in range(len(pts) - 1, -1, -1) if c[-1] - c[i] >= m), 0)
    return _heading(pts[i], pts[-1])


# ---- the lines: a route of tracks (out and back for a shuttle), the stops on it, the folds (a train turned round)
LH = (2 * 20.747 + 0.5) / 2.0                 # half a train: a train turned round stands its whole length on one side


def build_line(L):
    toks = L["stops"]
    n = len(toks)
    if L["kind"] == "loop":
        pairs_ = [(toks[i], toks[(i + 1) % n]) for i in range(n)]
        route = [(k, False) for k in range(n)]
    else:
        pairs_ = [(toks[i], toks[i + 1]) for i in range(n - 1)]
        route = [(k, False) for k in range(n - 1)] + [(k, True) for k in range(n - 2, -1, -1)]
    segs = [link_points(a, b) for a, b in pairs_]
    seg4 = [resample(p, STEP)[0] for p in segs]
    # the route's stops: where each leg starts, and whether the train runs through or is turned round there
    occ = []
    s = 0.0
    path = []
    for idx, (k, rev) in enumerate(route):
        pts = list(reversed(seg4[k])) if rev else seg4[k]
        start_tok = pairs_[k][1] if rev else pairs_[k][0]
        pk, pr = route[idx - 1]
        prev = list(reversed(seg4[pk])) if pr else seg4[pk]
        h_in, h_out = _dir_at(prev, True), _dir_at(pts, False)
        t = abs(_turn(h_in, h_out))
        assert t < 25.0 or t > 155.0, ("a line neither runs through nor turns round", L["id"], start_tok, h_in, h_out)
        occ.append({"tok": start_tok, "s": s, "fold": t > 155.0})
        path.extend(pts if not path else pts[1:])
        s += _cum(pts)[-1]
    total = s
    assert math.dist(path[0], path[-1]) < 0.05, ("the route does not close", L["id"])
    path = path[:-1]
    folds = sum(1 for o in occ if o["fold"])
    assert folds % 2 == 0, ("an odd number of folds: the train would come back turned round", L["id"])
    return {"segs": seg4, "route": route, "occ": occ, "len": total, "path": path, "folds": folds}


def run_time(d):
    ta = SPEED / ACCEL
    if ACCEL * ta * ta >= d:
        return 2.0 * math.sqrt(d / ACCEL)
    return d / SPEED + SPEED / ACCEL


def run_dist(d, tau):
    if tau <= 0:
        return 0.0
    ta = SPEED / ACCEL
    da = 0.5 * ACCEL * ta * ta
    if 2.0 * da >= d:
        ta = math.sqrt(d / ACCEL)
        vp = ACCEL * ta
        if tau <= ta:
            return 0.5 * ACCEL * tau * tau
        u = min(tau - ta, ta)
        return d / 2.0 + vp * u - 0.5 * ACCEL * u * u
    tc = (d - 2.0 * da) / SPEED
    if tau <= ta:
        return 0.5 * ACCEL * tau * tau
    if tau <= ta + tc:
        return da + SPEED * (tau - ta)
    u = min(tau - ta - tc, ta)
    return da + SPEED * tc + SPEED * u - 0.5 * ACCEL * u * u


def timeline(B, period=None):
    """One period of the line's train round its route: at each stop a dwell (turned round: the first half standing its
    whole length short of the spot, the second half its whole length past it -- the same place on the same rails), then
    the run to the next stop. A shuttle's far end takes up what is left of the period."""
    occ, total = B["occ"], B["len"]
    n = len(occ)

    def arr(j):
        return occ[j]["s"] - LH if occ[j]["fold"] else occ[j]["s"]

    def dep(i):
        return occ[i]["s"] + LH if occ[i]["fold"] else occ[i]["s"]

    natural = 0.0
    for i in range(n):
        j = (i + 1) % n
        d = (arr(j) if j else total + arr(0) if occ[0]["fold"] else total) - dep(i)
        if j == 0 and not occ[0]["fold"]:
            d = total - dep(i)
        assert d > 1.0, ("a run too short", B["id"], i, d)
        natural += DWELL + run_time(d)
    P = period if period is not None else natural
    extra = P - natural
    assert extra >= -1e-6, (B["id"], P, natural)
    far = (len(B["stops"]) - 1) if B["kind"] == "shuttle" else None          # the far end of the line
    ev, t, par = [], 0.0, 0
    for i in range(n):
        o = occ[i]
        dw = DWELL + (extra if (far is not None and i == far) else (extra / n if far is None else 0.0))
        if o["fold"]:
            ev.append({"k": "dwell", "stop": i + 1, "t0": t, "t1": t + dw / 2.0, "s": o["s"] - LH, "par": par})
            par += 1
            ev.append({"k": "dwell", "stop": i + 1, "t0": t + dw / 2.0, "t1": t + dw, "s": (o["s"] + LH) % total, "par": par})
        else:
            ev.append({"k": "dwell", "stop": i + 1, "t0": t, "t1": t + dw, "s": o["s"], "par": par})
        t += dw
        j = (i + 1) % n
        s0 = dep(i)
        s1 = arr(j) if j else (total + (arr(0) if occ[0]["fold"] else 0.0))
        d = s1 - s0
        tr = run_time(d)
        ev.append({"k": "run", "from": i + 1, "to": j + 1, "t0": t, "t1": t + tr, "s0": s0 % total, "d": d, "par": par})
        t += tr
    assert par % 2 == 0
    return ev, P, natural


def pos_at(B, T):
    tau = T % B["period"]
    for e in B["events"]:
        if tau < e["t1"] or e is B["events"][-1]:
            if e["k"] == "dwell":
                return e["s"]
            return (e["s0"] + run_dist(e["d"], tau - e["t0"])) % B["len"]


def path_xyz(B, s):
    P, cum = B["path"], B["cum"]
    s %= B["len"]
    lo, hi = 0, len(P) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if cum[mid] <= s:
            lo = mid
        else:
            hi = mid - 1
    a, b = P[lo], P[(lo + 1) % len(P)]
    seg = (cum[lo + 1] if lo + 1 < len(cum) else B["len"]) - cum[lo]
    f = (s - cum[lo]) / seg if seg > 0 else 0.0
    return tuple(a[k] + (b[k] - a[k]) * f for k in range(3))


# ---- build
built = {}
for L in LINES:
    B = dict(L)
    B.update(build_line(L))
    B["cum"] = _cum(B["path"])
    built[L["id"]] = B
cl = built["CL"]
_, _, nat_cl = timeline(cl)
PERIOD = math.ceil(nat_cl / 10.0) * 10.0                       # the shared period (the loop's, rounded up)
for lid, B in built.items():
    per = PERIOD if (lid == "CL" or B.get("shares") == "CL") else None
    ev, P, nat = timeline(B, per)
    B["events"], B["period"], B["natural"] = ev, P, nat
    B["phase"] = 0.0


def min_sep(a, b, pa, pb, dt=0.5):
    best, at = 1e9, None
    n = int(PERIOD / dt)
    for k in range(n):
        t = k * dt
        xa = path_xyz(a, pos_at(a, t + pa))
        xb = path_xyz(b, pos_at(b, t + pb))
        d = math.dist(xa, xb)
        if d < best:
            best, at = d, t
    return best, at


for lid in ("WL", "SL"):
    B = built[lid]
    best = None
    ph = 0.0
    while ph < PERIOD:
        d, _ = min_sep(cl, B, 0.0, ph, dt=2.0)
        if best is None or d > best[0]:
            best = (d, ph)
        ph += PHASE_STEP
    d0, ph0 = best
    for k in range(-10, 11):
        ph = (ph0 + k * 0.5) % PERIOD
        d, _ = min_sep(cl, B, 0.0, ph, dt=1.0)
        if d > best[0]:
            best = (d, ph)
    B["phase"] = round(best[1], 2)
    d, at = min_sep(cl, B, 0.0, B["phase"], dt=0.5)
    B["sep"] = round(d, 1)
    assert d >= SEP_MIN, ("the %s's train comes within %.1f m of the City Loop's" % (B["name"], d), at)
d_ws, _ = min_sep(built["WL"], built["SL"], built["WL"]["phase"], built["SL"]["phase"], dt=1.0)
assert d_ws >= SEP_MIN, d_ws

# ---- the stations' records
# r36: where a rider is set down -- outside the gates (data/ncart_exits_r36.json: 3.5 m on from the game's arrival
# marker along its facing, measured in NCWE Studio; the marker stands in the gates' row and the gates never open here)
EXITS = json.load(open(os.path.join(HERE, "data", "ncart_exits_r36.json")))["exits"]
ST = {}
for num, name in sorted(NAMES.items()):
    plats = {k[2:] or "-": v for k, v in SPOTS.items() if k[:2] == num}
    ar, area = ARRIVE[num], AREAS[num]
    ex = EXITS[num]["pos"]
    _fx, _fy = -math.sin(math.radians(ar["yaw"] or 0.0)), math.cos(math.radians(ar["yaw"] or 0.0))
    _on = (ex[0] - ar["pos"][0]) * _fx + (ex[1] - ar["pos"][1]) * _fy
    _off = abs(-(ex[0] - ar["pos"][0]) * _fy + (ex[1] - ar["pos"][1]) * _fx)
    assert abs(_on - 3.5) < 0.02 and _off < 0.02 and abs(ex[2] - ar["pos"][2]) < 0.35, ("ncart exit", num, _on, _off)
    ST[num] = {"name": name, "arrival": [round(c, 3) for c in ar["pos"]] + [round(ar["yaw"] or 0.0, 2)],
               "exit": [round(c, 3) for c in ex] + [round(ar["yaw"] or 0.0, 2)],
               "area": [round(c, 3) for c in area], "platforms": {k: [round(c, 3) for c in v["pos"]] + [v["yaw"]]
                                                                   for k, v in plats.items()},
               "lines": []}
for lid, B in built.items():
    for o in B["occ"]:
        n = station_of(o["tok"])
        if lid not in ST[n]["lines"]:
            ST[n]["lines"].append(lid)
assert all(ST[n]["lines"] for n in ST), [n for n in ST if not ST[n]["lines"]]


# ---- the Lua
def fnum(v, nd=3):
    s = ("%." + str(nd) + "f") % v
    s = s.rstrip("0").rstrip(".") if "." in s else s
    return "0" if s in ("-0", "") else s


lines_out = []
lines_out.append("-- Crystal Palace (shared): NCART in Night City -- the data (r33). GENERATED by generator/city33_ncart.py from")
lines_out.append("-- the game's own NCART (generator/data/ncart_vanilla_r33.json, ncart_markers_r33.json). Do not edit by hand.")
lines_out.append("-- A line: its tracks (segs: x, y, z every ~%g m, each from one stop's spot to the next's), its route round them" % STEP)
lines_out.append("-- (route: { seg, reversed }, a shuttle out and back), the stops on the route (s metres along it; fold: the train is")
lines_out.append("-- turned round there), one period of its train's events (dwell: stop, t0, t1, s, par; run: from, t0, t1, s0, d,")
lines_out.append("-- par, to -- par: the turns so far, which way round the train is).")
lines_out.append("CrystalPalace = CrystalPalace or {}")
lines_out.append("CrystalPalace.cityData = {")
lines_out.append('    version = "r33", epoch = %d, period = %s, sepMin = %s,' % (EPOCH, fnum(PERIOD), fnum(SEP_MIN)))
lines_out.append("    timing = { speed = %s, accel = %s, dwell = %s, doorsClose = %s }," % (fnum(SPEED), fnum(ACCEL), fnum(DWELL),
                                                                                       fnum(DOORS_CLOSE)))
lines_out.append("    stations = {")
for num in sorted(ST):
    s = ST[num]
    pl = ", ".join('%s = { %s }' % ("main" if k == "-" else k, ", ".join(fnum(c) for c in v)) for k, v in sorted(s["platforms"].items()))
    lines_out.append('        C%s = { name = "%s", arrival = { %s }, exit = { %s }, area = { %s }, platforms = { %s }, lines = { %s } },' % (
        num, s["name"], ", ".join(fnum(c) for c in s["arrival"]), ", ".join(fnum(c) for c in s["exit"]),
        ", ".join(fnum(c) for c in s["area"]), pl, ", ".join('"%s"' % l_ for l_ in s["lines"])))
lines_out.append("    },")
lines_out.append("    lines = {")
for L in LINES:
    B = built[L["id"]]
    lines_out.append('        { id = "%s", name = "%s", color = "%s", kind = "%s", len = %s, period = %s, phase = %s, natural = %s,' % (
        B["id"], B["name"], B["color"], B["kind"], fnum(B["len"]), fnum(B["period"]), fnum(B["phase"], 2), fnum(B["natural"], 1)))
    lines_out.append("          stops = { %s }," % ", ".join(
        '{ st = "C%s", plat = "%s", s = %s, fold = %s }' % (station_of(o["tok"]), o["tok"][2:] or "main", fnum(o["s"]),
                                                            "true" if o["fold"] else "false") for o in B["occ"]))
    lines_out.append("          route = { %s }," % ", ".join("{ %d, %s }" % (k + 1, "true" if r else "false") for k, r in B["route"]))
    evs = []
    for e in B["events"]:
        if e["k"] == "dwell":
            evs.append('{ "dwell", %d, %s, %s, %s, %d }' % (e["stop"], fnum(e["t0"]), fnum(e["t1"]), fnum(e["s"]), e["par"]))
        else:
            evs.append('{ "run", %d, %s, %s, %s, %s, %d, %d }' % (e["from"], fnum(e["t0"]), fnum(e["t1"]), fnum(e["s0"]),
                                                                fnum(e["d"]), e["par"], e["to"]))
    lines_out.append("          events = {")
    for k in range(0, len(evs), 3):
        lines_out.append("              " + ", ".join(evs[k:k + 3]) + ",")
    lines_out.append("          },")
    lines_out.append("          segs = {")
    for seg in B["segs"]:
        flat = []
        for p in seg:
            flat.extend([fnum(p[0], 2), fnum(p[1], 2), fnum(p[2], 2)])
        lines_out.append("              {")
        for k in range(0, len(flat), 24):
            lines_out.append("                  " + ", ".join(flat[k:k + 24]) + ",")
        lines_out.append("              },")
    lines_out.append("          } },")
lines_out.append("    },")
lines_out.append("}")
with open(OUT, "w") as f:
    f.write("\n".join(lines_out) + "\n")

# ---- the report
rep = {"period": PERIOD, "hooks": HOOKS, "lines": {}, "stations": {n: {"name": s["name"], "lines": s["lines"]} for n, s in ST.items()}}
for lid, B in built.items():
    rep["lines"][lid] = {"name": B["name"], "kind": B["kind"], "len": round(B["len"], 1), "points": len(B["path"]),
                         "stops": [o["tok"] + ("(turn)" if o["fold"] else "") for o in B["occ"]], "period": round(B["period"], 1),
                         "natural": round(B["natural"], 1), "phase": B["phase"], "sep": B.get("sep")}
    print("city33: %s %-20s %-7s route %7.0f m, %2d stops (%d turns), period %5.0f s (natural %5.0f s), phase %6.1f s%s" % (
        lid, B["name"], B["kind"], B["len"], len(B["occ"]), B["folds"], B["period"], B["natural"], B["phase"],
        (", never within %.0f m of the City Loop's train" % B["sep"]) if B.get("sep") else ""))
print("city33: the Watson and Santo Domingo trains never within %.0f m of each other" % d_ws)
print("city33: hooks cut off the game's tracks: %s" % ", ".join("%s (%.1f m, %.1f m back)" % h for h in HOOKS if h[2] > 0.05))
print("city33: control points whose handles the game stores the other way round (turned): %d, in %s" % (
    len(FLIPPED), ", ".join(sorted(set(f[0] for f in FLIPPED)))))
print("city33: %d stations, all served: %s" % (len(ST), ", ".join("%s %s" % (n, "/".join(s["lines"])) for n, s in sorted(ST.items()))))
print("city33: %s (%d bytes)" % (os.path.relpath(OUT, ROOT), os.path.getsize(OUT)))
json.dump(rep, open(os.path.join(HERE, "city33_report.json"), "w"), indent=1)
