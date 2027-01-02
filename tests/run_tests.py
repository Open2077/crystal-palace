"""Run crystal_palace's tests in lupa (Lua) against the Open77 stand-in harness.

usage: run_tests.py <resource dir> <layout.json> [--echo]
  sectors: every sector's own centre resolves to that sector; named points land where they should
  server:  travel, shuttle up/down/cancel, guards, sector reports, commands, disconnects (server_test.lua)
  client:  70 simulated minutes on the station against an opx-style weather authority (client_test.lua)
  lifts:   the station's lifts adopted from the games' reports, two games sharing them, the Grand Lift's two points,
           restarts, stale hashes, refusals, /cp_lifts (lifts_e2e.py against elevators_fake.lua)
  world:   the generated world project next to the layout: station cut-out, real water, furnishing, seats, backdrop,
           the lift area, holo fish, red runners, art (world_checks.py)
           and (r44) a walk through the whole of it, every 10 cm: nowhere to fall from (walk_palace.py)
           and (r45) the map its people find their way by, held against that walk (walkmap_test.py)
  games:   crystal_palace_games (r21): the table games' server, client and screen (games_*_test.*)
           and (r29) pool: the physics, the server's 8-ball rules and a player's game (pool_*_test.lua)
  audio:   (r26d) the palace's sounds: client/audio.lua (audio_client_test.lua, 8 ways) and with the real page and clips in
           Chromium (audio_e2e.py)
"""
import json
import math
import os
import sys
import tempfile

try:
    from lupa.lua54 import LuaRuntime      # the Open77 server runs Lua 5.4: test on the same language
except ImportError:
    from lupa import LuaRuntime

res, layout_path = sys.argv[1], sys.argv[2]
echo = "--echo" in sys.argv
ONLY = os.environ.get("ONLY")            # r31: ONLY="ncart fx" runs only the Lua cases whose title has it (quick turns)
here = os.path.dirname(os.path.abspath(__file__))
L = json.load(open(layout_path))
sx, sy, sz = L["shift"]
failures = 0
print("Lua: %s" % LuaRuntime().eval("_VERSION"))


def runtime():
    lua = LuaRuntime(unpack_returned_tuples=True)
    # the server's json.decode (the platform's life records arrive as JSON text): a Lua function, as on the server
    lua.globals().py_json_decode = lambda text: lua.table_from(json.loads(text), recursive=True)
    lua.execute("json = { decode = function(text) return py_json_decode(text) end }")
    lua.execute(open(os.path.join(here, "harness.lua")).read())
    if echo:
        lua.execute("H.echo = true")
    # r36: the scripts run as Open77 runs them: no os, io, debug, package, dofile, loadfile or load (the server's and the
    # game's sandbox). r29's pool table read os.clock on the server: its loop died at the first shot and the tests,
    # with the whole standard library, never saw it. The tests keep theirs as H_OS and H_IO; files load with H_LOAD.
    lua.execute("H_OS, H_IO, H_LOAD, H_DEBUG = os, io, load, debug")
    lua.execute("os, io, debug, package, dofile, loadfile, load, require = nil, nil, nil, nil, nil, nil, nil, nil")
    return lua


def load(lua, path, name):
    fn = lua.eval("function(s, n) local f, e = H_LOAD(s, n) if not f then error(e) end return f() end")
    return fn(open(path).read(), "@" + name)


def report(title, results):
    global failures
    print("== " + title)
    n = 0
    for i in range(1, len(results) + 1):
        r = results[i]
        n += 1
        if not r["ok"]:
            failures += 1
        detail = r["detail"]
        print("  %s  %s%s" % ("PASS" if r["ok"] else "FAIL", r["name"], "" if r["ok"] or detail is None else "  -- " + str(detail)))
    return n


# ---------------------------------------------------------------------------------------------- sectors
lua = runtime()
load(lua, os.path.join(res, "shared/station.lua"), "shared/station.lua")
sector_at = lua.eval("function(x, y, z) local s = CrystalPalace.sectorAt({x = x, y = y, z = z}) return s and s.id or nil end")
describe = lua.eval("function(x, y, z) return (CrystalPalace.describe({x = x, y = y, z = z})) end")
results = []


def ok(name, cond, detail=None):
    results.append({"name": name, "ok": bool(cond), "detail": detail})


cx, cy = L["ring_center_design"]
for s in L["sectors"]:
    if s["kind"] == "box":
        p = ((s["x0"] + s["x1"]) / 2, (s["y0"] + s["y1"]) / 2, s["z0"] + 1.05)
    elif s["kind"] == "obox":       # r28: docks 2 and 3's gangways and cabins, turned with their dock
        p = (s["x"], s["y"], s["z0"] + 1.05)
    elif s["kind"] == "cyl":
        p = (s["x"], s["y"], (s["z0"] + s["z1"]) / 2)
        if s["id"] == "T2":          # the dome's middle is the server room (T2S) now: a point on the dome's floor
            p = (s["x"] + 15.0, s["y"], s["z0"] + 1.05)
        if s["id"] == "T1":          # r28: the round Sky Deck's middle is the lift core: a point on the deck between it and dock 1
            p = (s["x"] + 2.5, s["y"] - 15.0, s["z0"] + 1.05)
    else:
        if s["id"] == "LX":     # r21: Cloud Nine (CN) built ring L's last stretch: LX is the fallback, with no space of its own
            continue
        th = math.radians({"UX": -155.0}.get(s["id"], (s["a0"] + s["a1"]) / 2))   # unbuilt stretches (r20: LX past the crew quarters)
        r = (s["r0"] + s["r1"]) / 2
        p = (cx + r * math.cos(th), cy + r * math.sin(th), s["z0"] + 3.5)
    got = sector_at(p[0] + sx, p[1] + sy, p[2] + sz)
    if got != s["id"] and str(got).startswith("NCE") and s["kind"] not in ("box", "obox", "cyl"):
        # r29b: an NCART entrance's booth or hall (its sector goes first) stands at this ring section's middle (NC8 in L1,
        # NC15 in U1, NC19's hall in UX): the section's own space a few degrees round from it
        for dth in (3.0, -3.0, 6.0, -6.0):
            th2 = th + math.radians(dth)
            got = sector_at(cx + r * math.cos(th2) + sx, cy + r * math.sin(th2) + sy, p[2] + sz)
            if not str(got).startswith("NCE"):
                break
    ok("centre of %s resolves to %s" % (s["id"], s["id"]), got == s["id"], got)
pts = L["points"]
for name, want in (("skyport_arrival", "T1"), ("cabin_spot", "SH"), ("old_arrival", "L1")):
    p = pts[name]
    got = sector_at(p[0] + sx, p[1] + sy, p[2] + sz)
    ok("%s lands in %s" % (name, want), got == want, got)
ok("NCX (the terminal and the gate) is no sector", sector_at(-3576.30, 383.35, 32.12) is None and sector_at(-2380.0, 365.0, 31.3) is None)
ok("an unmapped point on the station is described with r/angle/design", "design" in describe(-15000.0 + 100, 10500.0, 14840.0),
   describe(-15000.0 + 100, 10500.0, 14840.0))
ok("every sampled shuttle seat is in the cabin", all(sector_at(a + sx, b + sy, L["shuttle"][2] + sz + 0.5) == "SH" for a, b in pts["seats"]))
# the shuttle's seat list (config.shuttle.seats) holds the world's own seats, and every seat's posture is in the cabin
load(lua, os.path.join(res, "shared/config.lua"), "shared/config.lua")
SC = lua.eval("CrystalPalace.config.shuttle.seats")
rows = [SC["rows"][i] for i in range(1, len(SC["rows"]) + 1)]
cols = {k: SC["cols"][k] for k in ("A", "B", "C", "D")}
cfg_seats = {(round(x, 2), round(y, 2)) for x in rows for y in cols.values()}
world_seats = {(round(a + sx, 2), round(b + sy, 2)) for a, b in pts["seats"]}
ok("the shuttle's %d configured seats include the world's sampled seats" % len(cfg_seats), world_seats <= cfg_seats and len(cfg_seats) == 44,
   sorted(world_seats - cfg_seats))
ok("every seat's posture point and aisle point is in the cabin (SH)",
   all(sector_at(x - SC["forward"], y, SC["floor"] + 0.5) == "SH" and sector_at(x - SC["forward"], SC["aisleY"], SC["floor"] + 0.5) == "SH"
       for x in rows for y in cols.values()))
# r28: three docks -- dock 1's cabin, seats and aisle turned 120 and 240 degrees about the axis land in SHB and SHC; each
# dock's checkpoint gates and staff desk stand on the round deck (T1); the gangways between gate and ship are T3, T3B, T3C
SP = L.get("r28") or {}
if SP:
    def turn(x, y, deg, c=(cx, cy)):
        a = math.radians(deg)
        dx, dy = x - c[0], y - c[1]
        return c[0] + dx * math.cos(a) - dy * math.sin(a), c[1] + dx * math.sin(a) + dy * math.cos(a)
    for k, (rot, cab, gw) in enumerate(((0, "SH", "T3"), (120, "SHB", "T3B"), (240, "SHC", "T3C"))):
        bad = []
        for x in rows:
            for y in list(cols.values()) + [SC["aisleY"]]:
                tx, ty = turn(x - SC["forward"] - sx, y - sy, rot)
                if sector_at(tx + sx, ty + sy, SC["floor"] + 0.5) != cab:
                    bad.append((x, y))
        ok("dock %d: all 44 seats' posture and aisle points turned %d degrees land in %s" % (k + 1, rot, cab), not bad, bad[:3])
        p = pts["cabin_spot"]
        tx, ty = turn(p[0], p[1], rot)
        got = sector_at(tx + sx, ty + sy, p[2] + sz)
        ok("dock %d: the cabin spot turned %d degrees lands in %s" % (k + 1, rot, cab), got == cab, got)
        d = SP["docks"][k]
        t3 = next(s_ for s_ in L["sectors"] if s_["id"] == "T3")
        gx, gy = turn((t3["x0"] + t3["x1"]) / 2, (t3["y0"] + t3["y1"]) / 2, rot)
        got = sector_at(gx + sx, gy + sy, SC["floor"] + 0.5)
        ok("dock %d: the gangway's middle is %s" % (k + 1, gw), got == gw, got)
        bad = [g["n"] for g in d["checkpoint"]["gates"] if sector_at(g["x"] + sx, g["y"] + sy, g["z"] + sz + 1.0) != "T1"]
        ok("dock %d: its checkpoint's 3 scanner gates stand on the round deck (T1)" % (k + 1),
           not bad and len(d["checkpoint"]["gates"]) == 3, bad)
        st = d["desk"]["staff"]
        got = sector_at(st[0] + sx, st[1] + sy, d["desk"]["z"] + sz + 1.0)
        ok("dock %d: the checkpoint desk's staff point is on the round deck (T1)" % (k + 1), got == "T1", got)
for name, want in (("hotel_lobby", "U6"), ("food_hall", "L8"), ("arms_market", "L9"), ("dome_entry", "T2")):
    p = pts[name]
    got = sector_at(p[0] + sx, p[1] + sy, p[2] + sz)
    ok("%s lands in %s" % (name, want), got == want, got)
# the hotel: every room's door point is inside that room, the corridor is no room, the west wing wraps past 180
room_at = lua.eval("function(x, y, z) local n = CrystalPalace.hotelRoomAt({x = x, y = y, z = z}) return n end")
HT = L["hotel"]
bad = []
for n, (x, y, z, h) in HT["rooms"].items():
    got = room_at(x + sx, y + sy, z + sz + 1.0)
    if got != int(n):
        bad.append((n, got))
ok("all %d room door points resolve to their own room" % len(HT["rooms"]), not bad, bad[:5])
ok("rooms are numbered 1..500 without gaps", sorted(int(n) for n in HT["rooms"]) == list(range(1, 501)))
th = math.radians(84.0 - 0.4)
ok("the corridor is no room", room_at(cx + 423 * math.cos(th) + sx, cy + 423 * math.sin(th) + sy, HT["floor"] + sz + 1.0) is None)
th = math.radians(195.0)
got = sector_at(cx + 423 * math.cos(th) + sx, cy + 423 * math.sin(th) + sy, HT["floor"] + sz + 1.0)
ok("the west wing past 180 degrees is HW", got == "HW", got)
th = math.radians(-135.0)
ok("a U4 suite answers 'suite'", room_at(cx + 419 * math.cos(th) + sx, cy + 419 * math.sin(th) + sy, HT["floor"] + sz + 1.0) == "suite")
ok("describe names the room", "room 17" in describe(*[v + o for v, o in zip(HT["rooms"]["17"][:3], (sx, sy, sz + 1.0))]),
   describe(*[v + o for v, o in zip(HT["rooms"]["17"][:3], (sx, sy, sz + 1.0))]))
# the lifts the server adopts (config.lifts.list) are the world's elevators: place, floors, start floor, speed
world_path = os.path.join(os.path.dirname(os.path.abspath(layout_path)), "crystal_palace.ncwe")
LC = lua.eval("CrystalPalace.config.lifts")
cfg_lifts = [LC["list"][i] for i in range(1, len(LC["list"]) + 1)]
# r36: NCART's entrance lifts (the layout's ncart.lifts, in the NCART project) join them on the server (server/lifts.lua)
NCL_ = lua.eval("CrystalPalace.layout.ncart and CrystalPalace.layout.ncart.lifts")
ncart_lifts = [NCL_[i] for i in range(1, len(NCL_) + 1)] if NCL_ else []
ok("r36: NCART's 24 entrance lifts in the layout (one at every station), each its own key", len(ncart_lifts) == 24 and
   len({c["key"] for c in ncart_lifts}) == 24 and not ({c["key"] for c in ncart_lifts} & {c["key"] for c in cfg_lifts}),
   len(ncart_lifts))
# r36: the opera's two lifts (the layout's theaterLifts, in the opera's project) likewise
THL_ = lua.eval("CrystalPalace.layout.theaterLifts")
theater_lifts = [THL_[i] for i in range(1, len(THL_) + 1)] if THL_ else []
ok("r36: the opera's 2 lifts in the layout (one in each tower), 5 stops each", len(theater_lifts) == 2 and
   all(len(c["floors"]) == 5 for c in theater_lifts), len(theater_lifts))
# r36: the Palace Core's lift (the layout's coreLifts, in the casino's project) likewise
CRL_ = lua.eval("CrystalPalace.layout.coreLifts")
core_lifts = [CRL_[i] for i in range(1, len(CRL_) + 1)] if CRL_ else []
ok("r36: the Palace Core's lift in the layout (its floor, level 1 and level 2)", len(core_lifts) == 1 and
   len(core_lifts[0]["floors"]) == 3, len(core_lifts))
cfg_lifts = cfg_lifts + ncart_lifts + theater_lifts + core_lifts
ncart_world = os.path.join(os.path.dirname(os.path.abspath(layout_path)), "crystal_palace_ncart.ncwe")
theater_world = os.path.join(os.path.dirname(os.path.abspath(layout_path)), "crystal_palace_theater.ncwe")
casino_world = os.path.join(os.path.dirname(os.path.abspath(layout_path)), "crystal_palace_casino.ncwe")
if os.path.exists(world_path):
    W = dict(json.load(open(world_path))["Changes"]["Elevators"])
    for extra_ in (ncart_world, theater_world, casino_world):
        if os.path.exists(extra_):
            W.update(json.loads(open(extra_, "rb").read().decode("utf-8-sig"))["Changes"]["Elevators"])
    world_by_name = {e["Name"]: e for e in W.values()}
    ok("config.lifts lists the world's %d elevators by name (r36: with NCART's entrance lifts from the layout)" % len(W),
       sorted(world_by_name) == sorted(c["name"] for c in cfg_lifts), (sorted(world_by_name), sorted(c["name"] for c in cfg_lifts)))
    bad = []
    for c in cfg_lifts:
        e = world_by_name.get(c["name"])
        if not e:
            continue
        zs = [c["floors"][i] for i in range(1, len(c["floors"]) + 1)]
        wz = [e["Position"]["Z"] + f["Height"] for f in e["Floors"]]
        if (abs(c["x"] - e["Position"]["X"]) > 0.01 or abs(c["y"] - e["Position"]["Y"]) > 0.01 or len(zs) != len(wz)
                or any(abs(a - b) > 0.01 for a, b in zip(zs, wz)) or c["start"] != e["StartFloor"] or c["speed"] != e["Speed"]):
            bad.append((c["name"], (c["x"], c["y"], zs, c["start"], c["speed"]),
                        (e["Position"]["X"], e["Position"]["Y"], wz, e["StartFloor"], e["Speed"])))
    ok("every configured lift has the world's place, floors, start floor and speed", not bad, bad)
else:
    ok("the world project is there to compare the lifts with", False, world_path)
# every landing streams the lift's state in from one of its points (225 m), but the Grand Lift's Dome (riders only)
reach = []
for c in cfg_lifts:
    zs = [c["floors"][i] for i in range(1, len(c["floors"]) + 1)]
    pts = ([c["anchors"][i]["z"] for i in range(1, len(c["anchors"]) + 1)] if c["anchors"] else
           [(min(zs) + max(zs)) / 2.0])           # (no anchors: the server's point is the shaft's middle)
    for f, z in enumerate(zs):
        best = min(abs(z - p) for p in pts)
        name = c["names"][f + 1]
        if best > 224.0 and not (c["key"] == "grand" and name == "Head Admin Dome"):
            reach.append((c["name"], name, best))
    # its first point keeps riders to both ends -- r18: but the Grand Lift's maintenance stop, 10 m under the cinema's, is
    # its second point's (a ride from the top leaves Open77's 275 m for its last 9 m; the game finishes it on its own);
    # r30: so is the North Lift's Holo Opera House stop (its last 3 m)
    lo = zs[1] if c["key"] in ("grand", "north") else zs[0]
    if abs(zs[-1] - pts[0]) > 274.0 or abs(lo - pts[0]) > 274.0:
        reach.append((c["name"], "first point holds riders at both ends", pts[0]))
ok("every lift landing gets the lift's state from one of its points (the Grand Lift's Dome: riders only); the first point "
   "keeps riders to both ends (the Grand Lift: the cinema to the Dome; the North Lift: the Food Hall to the Dome)", not reach, reach)
report("sectors (%d)" % len(L["sectors"]), {i + 1: r for i, r in enumerate(results)})

# ---------------------------------------------------------------------------------------------- the airlock's sounds (r26)
# the clips config.airlock.sounds names: there, declared in the manifest's files, mono 44.1 kHz mp3s within the platform's
# limits, as long as config says (the server's timeline); and the timings that keep them in step with the door: the vent
# covers the pressure phase, the door holds open until the line is said, the seal's clunk inside its clip
import re
import shutil
import subprocess
results = []
lua = runtime()
load(lua, os.path.join(res, "shared/station.lua"), "shared/station.lua")
load(lua, os.path.join(res, "shared/config.lua"), "shared/config.lua")
AC = lua.eval("CrystalPalace.config.airlock")
manifest = open(os.path.join(res, "open77.lua")).read()
declared = set(f for f in re.findall(r'"(audio/[^"]+)"', manifest) if not f.startswith("audio/brendan/"))    # (r26c: his own folder)
on_disk = {"audio/" + f for f in os.listdir(os.path.join(res, "audio")) if os.path.isfile(os.path.join(res, "audio", f))} \
    if os.path.isdir(os.path.join(res, "audio")) else set()
# r42: NCART in Night City is open77_ncart, copied from its own repository with the palace's settings
# (deploy/tools/vendor_ncart.py): the copy is the tool's, file by file, and it neither takes the palace's /ncart nor does the
# palace's client/vanilla.lua's work a second time; the palace's own city trains stand back for it (server/citycart.lua)
_sib = os.path.join(res, "..")
_list = os.path.join(here, "..", "deploy", "tools", "open77_ncart.sha256")
if os.path.isdir(os.path.join(_sib, "open77_ncart")) and os.path.isfile(_list):
    import hashlib
    _want = dict(reversed(l_.split("  ", 1)) for l_ in open(_list).read().splitlines())
    _have = {}
    for _n in ("open77_ncart", "open77_ncart_city"):
        for _d, _, _fs in os.walk(os.path.join(_sib, _n)):
            for _f in _fs:
                _p = os.path.join(_d, _f)
                _rel = os.path.relpath(_p, _sib).replace(os.sep, "/")
                if "/data/" not in _rel:
                    _have[_rel] = hashlib.sha256(open(_p, "rb").read()).hexdigest()
    ok("r42: resources/open77_ncart and open77_ncart_city (%d files) are what deploy/tools/vendor_ncart.py copied" % len(_have),
       _have == _want and len(_have) > 15, sorted(k_ for k_ in set(_have) | set(_want) if _have.get(k_) != _want.get(k_))[:5])
    _cl = runtime()
    load(_cl, os.path.join(_sib, "open77_ncart/shared/config.lua"), "open77_ncart/shared/config.lua")
    _c = _cl.eval("Ncart.config")
    _man = open(os.path.join(_sib, "open77_ncart/open77.lua")).read()
    ok("r42: ...with the palace's settings: the command /%s, the game's own gates and trains left to the palace; no dependency, "
       "started on its own" % _c["command"], _c["command"] == "citycart" and _c["baseGame"]["disableGates"] is False and
       _c["baseGame"]["removeTrains"] is False and _c["enabled"] is True and _c["boards"] is True and
       not re.search(r"(?m)^\s*dependenc", _man) and re.search(r"(?m)^auto_start true$", _man) is not None,
       (_c["command"], _c["baseGame"]["disableGates"], _c["baseGame"]["removeTrains"]))
    ok("r42: ...and the palace's own city trains know it by that name and hand /%s on" % _c["command"],
       all(k_ in open(os.path.join(res, "server/citycart.lua")).read() for k_ in ('local OTHER = "open77_ncart"', "pcall(GetResourceState, OTHER)",
                                                                                 'RegisterCommand(ccfg.command or "citycart"')))
voices = ("heart", "michael")
clips = {}
for kind in ("vent", "release", "seal", "pressure", "welcome", "departure"):
    c = AC["sounds"][kind]
    for v in voices:
        f = c["file"].replace("%s", v)
        sec = c["seconds"][v] if lua.eval("type")(c["seconds"]) == "table" else c["seconds"]
        ends = (c["speechEnds"][v] if c["speechEnds"] is not None else None)
        clips[f] = (kind, v, sec, ends)
# r28: and the checkpoints' scanner (config.scanners.sound), its length as the config says
SCN = lua.eval("CrystalPalace.config.scanners")
scan_clip = SCN["sound"]
# r42: and the rocket ride's (client/rocket.lua's cues: each clip's length as the cue says)
rocket_clips = {f_: float(l_) for f_, l_ in re.findall(r'file = "(audio/rocket_\w+\.mp3)", len = ([\d.]+)', open(os.path.join(res, "client/rocket.lua")).read())}
ok("r26: the airlock's %d clips (r28: and the checkpoints' scanner, %s; r42: and the rocket ride's %d) are in the resource and "
   "declared in its manifest's files, and nothing else is" % (len(clips), scan_clip, len(rocket_clips)), len(rocket_clips) == 8 and
   set(clips) | {scan_clip} | set(rocket_clips) == declared == on_disk, (sorted((set(clips) | {scan_clip} | set(rocket_clips)) ^ declared), sorted(declared ^ on_disk)))
if shutil.which("ffprobe"):
    _sd = float(subprocess.run([shutil.which("ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                os.path.join(res, scan_clip)], capture_output=True, text=True).stdout.strip() or 0)
    ok("r28: the scanner's clip lasts what config.scanners.soundSeconds says (%.2f s, the mp3 %.2f s)" % (SCN["soundSeconds"], _sd),
       abs(_sd - SCN["soundSeconds"]) < 0.1, _sd)
probe = shutil.which("ffprobe")
if probe:
    _rl = {}
    for f_, l_ in rocket_clips.items():
        i_ = json.loads(subprocess.run([probe, "-v", "error", "-show_entries", "stream=codec_name,channels,sample_rate:format=duration", "-of", "json",
                                        os.path.join(res, f_)], capture_output=True, text=True).stdout or "{}")
        s_ = (i_.get("streams") or [{}])[0]
        d_ = float(i_.get("format", {}).get("duration", 0))
        if abs(d_ - l_) > 0.08 or s_.get("codec_name") != "mp3" or s_.get("channels") != 1 or s_.get("sample_rate") != "44100":
            _rl[f_] = (d_, l_, s_)
    ok("r42: the rocket's clips are mono 44.1 kHz mp3, each as long as its cue says", len(rocket_clips) == 8 and not _rl, _rl)
    bad = []
    for f, (kind, v, sec, ends) in sorted(clips.items()):
        path = os.path.join(res, f)
        info = json.loads(subprocess.run([probe, "-v", "error", "-show_entries", "stream=codec_name,channels,sample_rate:format=duration",
                                          "-of", "json", path], capture_output=True, text=True).stdout or "{}")
        st = (info.get("streams") or [{}])[0]
        dur = float(info.get("format", {}).get("duration", 0))
        size = os.path.getsize(path)
        if not (st.get("codec_name") == "mp3" and st.get("channels") == 1 and st.get("sample_rate") == "44100" and size < 16 * 2 ** 20
                and 0 < dur <= 600 and abs(dur - sec) <= 0.05 and (ends is None or ends < sec)):
            bad.append((f, st, round(dur, 3), sec, ends, size))
    ok("r26: every clip a mono 44.1 kHz mp3 under 16 MiB, as long as config says (the server's timeline; within 50 ms), the words ending inside it",
       not bad, bad)
else:
    ok("r26: ffprobe is here to measure the clips", False, "install ffmpeg")
open_ms = {v: AC["sounds"]["pressure"]["speechEnds"][v] * 1000 + AC["openBeatMs"] for v in voices}
ok("r26: the vent hisses through the whole pressure phase (it outlasts the door's opening for either voice)",
   all(AC["sounds"]["vent"]["seconds"] * 1000 >= open_ms[v] for v in voices), (AC["sounds"]["vent"]["seconds"], open_ms))
need = max(AC["voiceAfterOpenMs"] + AC["sounds"][k]["speechEnds"][v] * 1000 + 500 for k in ("welcome", "departure") for v in voices)
ok("r26: the airlock holds open until the welcome or the safe-flight line has been said (and half a second): the seal never cuts it",
   AC["holdOpenMs"] >= need, (AC["holdOpenMs"], need))
ok("r26: the seal's clunk is inside its clip, the release starts within 0.3 s of the open", 0 < AC["sounds"]["seal"]["clunkAt"] < AC["sounds"]["seal"]["seconds"]
   and 0 <= AC["releaseDelayMs"] <= 300)
_d28 = next(d for d in L["r17"]["doors"] if d["id"] == "D028")
_d712 = next(d for d in L["r17"]["doors"] if d["id"] == "D712")
_fw28 = (-math.sin(math.radians(_d28["yaw"])), math.cos(math.radians(_d28["yaw"])))
ok("r27: the airlock door is D028 (the Sky Deck's gate), arrivals from its front -- Cynosure's airlock door turned to the "
   "gangway, its chamber face towards the hatch (D712)",
   AC["doors"]["D028"] is not None and AC["doors"]["D028"]["arrive"] == "front" and AC["voice"] == "heart" and
   _d28.get("fitting") == "airlock" and
   _fw28[0] * (_d712["x"] - _d28["x"]) + _fw28[1] * (_d712["y"] - _d28["y"]) > 0, (_d28.get("yaw"), _d28.get("fitting")))
report("airlock sounds (r26)", {i + 1: r for i, r in enumerate(results)})

# ---------------------------------------------------------------------------------------------- Brendan's voice (r26c)
# every line in server/brendan_lines.lua has its clip in server/brendan_voice.lua (generated with the clips): the clip
# is there, declared by the manifest (audio/brendan/*.mp3), a mono 24 kHz mp3 as long as the table says, spoken from
# the very text of its line (the hash), no clip left over; r43: the voice is one whose licence allows it
import hashlib
results = []
lua = runtime()
lua.execute("CrystalPalace = CrystalPalace or {}")
load(lua, os.path.join(res, "server/brendan_lines.lua"), "server/brendan_lines.lua")
load(lua, os.path.join(res, "server/brendan_voice.lua"), "server/brendan_voice.lua")
BL, BV = lua.eval("CrystalPalace.brendanLines"), lua.eval("CrystalPalace.brendanVoice")
want = {}
for topic in BL.keys():
    lst = BL[topic]
    for i in range(1, len(lst) + 1):
        want["%s_%02d" % (topic.lower(), i)] = (topic, i, lst[i])
have = {k: BV["lines"][k] for k in BV["lines"].keys()}
ok("r26c: every one of his %d lines has its clip in server/brendan_voice.lua, and no clip is left over" % len(want),
   set(want) == set(have) and BV["count"] == len(want), (sorted(set(want) - set(have))[:5], sorted(set(have) - set(want))[:5]))
stale = [k for k, (topic, i, text) in want.items() if k in have and (have[k]["text"] != hashlib.sha1(text.encode()).hexdigest()[:10]
                                                                       or have[k]["topic"] != topic or have[k]["n"] != i)]
ok("r26c: each clip was spoken from its line as it is now (the SHA-1 of the text): a line changed without a new clip fails here",
   not stale, stale[:5])
bdir = os.path.join(res, "audio", "brendan")
files = set(os.listdir(bdir)) if os.path.isdir(bdir) else set()
ok("r26c: the clips are in audio/brendan/, one per line and nothing else; the manifest declares audio/brendan/*.mp3",
   files == {k + ".mp3" for k in want} and '"audio/brendan/*.mp3"' in manifest, (len(files), sorted(files - {k + ".mp3" for k in want})[:3]))
if probe:
    bad, total, nbytes = [], 0.0, 0
    for k in sorted(have):
        path = os.path.join(res, have[k]["file"])
        if not os.path.exists(path):
            bad.append((k, "missing"))
            continue
        info = json.loads(subprocess.run([probe, "-v", "error", "-show_entries", "stream=codec_name,channels,sample_rate:format=duration",
                                          "-of", "json", path], capture_output=True, text=True).stdout or "{}")
        st = (info.get("streams") or [{}])[0]
        dur = float(info.get("format", {}).get("duration", 0))
        total += dur
        nbytes += os.path.getsize(path)
        if not (st.get("codec_name") == "mp3" and st.get("channels") == 1 and st.get("sample_rate") == "24000"
                and abs(dur - have[k]["seconds"]) <= 0.05 and 0.6 <= dur <= 12):
            bad.append((k, st, round(dur, 3), have[k]["seconds"]))
    ok("r26c: every clip a mono 24 kHz mp3 of 0.6..12 s, as long as the table says (within 50 ms)", not bad, bad[:4])
    ok("r26c: all of them %.1f min, %.2f MB (the table says %.1f min, %.2f MB)" % (total / 60, nbytes / 1e6, BV["seconds"] / 60, BV["bytes"] / 1e6),
       abs(total - BV["seconds"]) < 2 and nbytes == BV["bytes"] and nbytes < 12e6, (total, nbytes))
ok("r43: the voice is an open model's, free to use (%s), and nothing of the old ones is left" % BV["voice"], "Kokoro" in str(BV["voice"]) and
   not [f_ for f_ in os.listdir(os.path.join(res, "audio")) if "zira" in f_ or "david" in f_] and
   not re.search(r"(?i)zira|david\\b|andrew multilingual", "".join(open(os.path.join(res, p_), encoding="utf-8").read() for p_ in (
       "open77.lua", "shared/config.lua", "server/airlock.lua", "server/brendan_voice.lua"))))
# the voices' maker (generator/voice_pack.py): every line in it by id, as the model is given it (the line, some words of it in the model's own
# notation)
gen = subprocess.run([sys.executable, os.path.join(here, "..", "generator", "voice_pack.py"), "--list"], capture_output=True, text=True)
plines = json.loads(gen.stdout) if gen.returncode == 0 else []
plain = lambda t_: re.sub(r"\[([^\]]+)\]\(/[^/]*/\)", r"\1", t_).replace("N C X", "NCX")
pbad = [(k, t) for k, t in plines if k not in want or plain(t) != want[k][2]]
ok("r43: the voices' maker (generator/voice_pack.py) has every one of his %d lines by id, word for word" % len(want),
   gen.returncode == 0 and sorted(k for k, _ in plines) == sorted(want) and not pbad, (gen.returncode, gen.stderr[-200:], len(plines), pbad[:3]))
report("Brendan's voice (r26c)", {i + 1: r for i, r in enumerate(results)})

# ---------------------------------------------------------------------------------------------- server, client
# r26d: the audio module's test modes (AUDIO_MODE), by the words in the variant's title
AUDIO_MODES = (("how its own page starts", "ownpage"), ("never says it is ready", "neverready"), ("not running until a click", "blocked"),
               ("refuses what it is sent", "sendfail"), ("refuses it a page", "refused"), ("no WebUI at all", "nowebui"),
               ("no WebUI or package audio", "nothing"))
for title, test, scripts in (("server", "server_test.lua", ("shared/config.lua", "server/main.lua", "server/spawn.lua", "server/shuttle.lua", "server/hotel.lua", "server/lifts.lua", "server/monitor.lua", "server/doors.lua", "server/ncdoors.lua", "server/terrarium.lua", "server/brendan_lines.lua", "server/brendan_voice.lua", "server/brendan.lua", "server/airlock.lua")),
                             ("client (server runs an opx-style weather authority)", "client_test.lua", ("client/main.lua", "client/audio.lua", "client/lifts.lua", "client/monitor.lua", "client/zones.lua", "client/doors.lua", "client/ncdoors.lua", "client/terrarium.lua", "client/brendan.lua", "client/airlock.lua")),
                             ("client (no weather authority)", "client_test.lua", ("client/main.lua", "client/audio.lua", "client/lifts.lua", "client/monitor.lua", "client/zones.lua", "client/doors.lua", "client/ncdoors.lua", "client/terrarium.lua", "client/brendan.lua", "client/airlock.lua")),
                             ("server doors (r17)", "doors_server_test.lua", ("shared/config.lua", "server/main.lua", "server/hotel.lua", "server/doors.lua")),
                             ("client doors (r17)", "doors_client_test.lua", ("client/doors.lua",)),
                             ("server ncdoors (r19: Night City's doors that ask for a skill)", "ncdoors_server_test.lua", ("shared/config.lua", "server/main.lua", "server/ncdoors.lua")),
                             ("client ncdoors (r19)", "ncdoors_client_test.lua", ("client/ncdoors.lua",)),
                             ("server medbay (r20: the Medbay patches up whoever walks in)", "medbay_server_test.lua", ("shared/config.lua", "server/main.lua", "server/medbay.lua")),
                             ("server scanners (r28: the Sky Port's checkpoints: scan and log, the checkpoint desks)", "scanners_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/monitor.lua", "server/scanners.lua")),
                             ("server scanners (r28: a server without the effects API)", "scanners_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/monitor.lua", "server/scanners.lua")),
                             ("client scanners (r28: the scanner played in the game)", "scanners_client_test.lua", ("client/scanners.lua",)),
                             ("server cctv (r28b: the palace's cameras live on the dome's video wall, staff in the dome only)", "cctv_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/monitor.lua", "server/cctv.lua")),
                             ("server cctv (r28b: the remote camera service not on the server at first)", "cctv_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/monitor.lua", "server/cctv.lua")),
                             ("server cctv view (r28b.2: any camera full screen in any game, the body by a far camera)", "cctv_view_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/hotel.lua", "server/cctv.lua", "server/cctv_view.lua")),
                             ("client cctv view (r28b.2: the prompt, the scripted camera at the lens, the overlay, the keys)", "cctv_client_test.lua",
                              ("client/cctv.lua",)),
                             ("client cctv view (r28b.2: a game without scripted cameras)", "cctv_client_test.lua",
                              ("client/cctv.lua",)),
                             ("client scanners (r28: the page refuses the clip)", "scanners_client_test.lua", ("client/scanners.lua",)),
                             ("server terrarium (r23: the animals' clock)", "terrarium_server_test.lua", ("shared/config.lua", "server/main.lua", "server/terrarium.lua")),
                             ("client terrarium (r23: the snakes and iguanas in a player's game)", "terrarium_client_test.lua", ("client/terrarium.lua",)),
                             ("client terrarium (r23: the server does not answer at first)", "terrarium_client_test.lua", ("client/terrarium.lua",)),
                             ("client terrarium (r23: a game without props)", "terrarium_client_test.lua", ("client/terrarium.lua",)),
                             ("server brendan (r25: Brendan talks: the menu, the chat, the drinks; r26c: he speaks every line)", "brendan_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/brendan_lines.lua", "server/brendan_voice.lua", "server/brendan.lua")),
                             ("server brendan (r26c: config brendan.voice = false)", "brendan_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/brendan_lines.lua", "server/brendan_voice.lua", "server/brendan.lua")),
                             ("server brendan (r26c: a server without his voice file)", "brendan_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/brendan_lines.lua", "server/brendan.lua")),
                             ("client brendan (r25: his prompt, menu and speech bubbles)", "brendan_client_test.lua", ("client/brendan.lua",)),
                             ("client brendan (r25: a game without WebUI)", "brendan_client_test.lua", ("client/brendan.lua",)),
                             ("client brendan (r26c: a game without the audio API, Brendan's lines unspoken)", "brendan_client_test.lua", ("client/brendan.lua",)),
                             ("server airlock (r26: the Sky Deck's airlock: the cycle, the sounds, the steam, the timings)", "airlock_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/hotel.lua", "server/doors.lua", "server/airlock.lua")),
                             ("server airlock (r26: the other voice)", "airlock_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/hotel.lua", "server/doors.lua", "server/airlock.lua")),
                             ("server airlock (r26: a server without the sound and effects APIs)", "airlock_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/hotel.lua", "server/doors.lua", "server/airlock.lua")),
                             ("server airlock (r26b: config airlock.audio = server, r26's Play3DSound)", "airlock_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/hotel.lua", "server/doors.lua", "server/airlock.lua")),
                             ("client airlock (r26b: the airlock's sounds played in the game on the server's cue)", "airlock_client_test.lua",
                              ("client/airlock.lua",)),
                             ("client airlock (r26b: a game without the audio API)", "airlock_client_test.lua",
                              ("client/airlock.lua",)),
                             ("client audio (r26d, r45: the palace's sounds with Web Audio on a page of their own)", "audio_client_test.lua", ("client/audio.lua",)),
                             ("client audio (r45: how its own page starts)", "audio_client_test.lua", ("client/audio.lua",)),
                             ("client audio (r26d: a page that never says it is ready)", "audio_client_test.lua", ("client/audio.lua",)),
                             ("client audio (r26d: the page's Web Audio not running until a click)", "audio_client_test.lua", ("client/audio.lua",)),
                             ("client audio (r26d: a page that refuses what it is sent)", "audio_client_test.lua", ("client/audio.lua",)),
                             ("client audio (r26d: the game refuses it a page)", "audio_client_test.lua", ("client/audio.lua",)),
                             ("client audio (r26d: no WebUI at all)", "audio_client_test.lua", ("client/audio.lua",)),
                             ("client audio (r26d: no WebUI or package audio)", "audio_client_test.lua", ("client/audio.lua",)),
                             ("client brendan (r26d: his voice with Web Audio on his page)", "brendan_client_test.lua",
                              ("client/audio.lua", "client/brendan.lua")),
                             ("client airlock (r26d: its sounds with Web Audio on the palace's own page)", "airlock_client_test.lua",
                              ("client/audio.lua", "client/airlock.lua")),
                             ("server clock (r29: the palace's clock for the trains)", "clock_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/clock.lua")),
                             ("server clock (r29: a server without a wall clock)", "clock_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/clock.lua")),
                             ("client xmas (r29: the Christmas train, the strands and the glows in a player's game)", "xmas_client_test.lua",
                              ("client/clock.lua", "client/xmas.lua")),
                             ("client xmas (r29: the server does not answer at first)", "xmas_client_test.lua",
                              ("client/clock.lua", "client/xmas.lua")),
                             ("client xmas (r29: a game without props)", "xmas_client_test.lua",
                              ("client/clock.lua", "client/xmas.lua")),
                             ("server ncart (r29: NCART rides -- the timetable, boarding, the hidden car, r29b's train elevator)",
                              "ncart_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "shared/ncart.lua", "server/ncart.lua")),
                             ("client ncart (r29: the trains, the platforms' prompt, the destinations' list, the ride strip)",
                              "ncart_client_test.lua", ("shared/ncart.lua", "client/clock.lua", "client/ncart_rig.lua", "client/ncart.lua")),
                             ("client ncart (r29: a game without props)", "ncart_client_test.lua",
                              ("shared/ncart.lua", "client/clock.lua", "client/ncart_rig.lua", "client/ncart.lua")),
                             ("server ncart in the train (r30: the rider in the real train -- the schedule, the body moved "
                              "with the car, the train elevator's car, the change of trains, the fallback to the car, skip, a "
                              "lost view)", "ncart_train_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "shared/ncart.lua", "server/ncart.lua")),
                             ("client ncart in the train (r30: the view in the car, its interior, the views, skip, the train "
                              "elevator's car, the fade at the change, a lost view)", "ncart_train_client_test.lua",
                              ("shared/ncart.lua", "client/clock.lua", "client/ncart_rig.lua", "client/ncart.lua")),
                             ("client ncart in the train (r30: a game without scripted cameras)", "ncart_train_client_test.lua",
                              ("shared/ncart.lua", "client/clock.lua", "client/ncart_rig.lua", "client/ncart.lua")),
                             ("server ncart body31 (r31: the body moved by the rider's game -- watched, taken over, given back; "
                              "the fall shield; riding NCART leaves the body to NCART)", "ncart_body31_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "shared/ncart.lua", "server/ncart.lua")),
                             ("server ncart seats (r31: the doors on the server's word to every game, a seat for every rider, "
                              "a full train refused)", "ncart_seats_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "shared/ncart.lua", "server/ncart.lua")),
                             ("server ncart riders42 (r42: every rider seen by the others in their seat or standing, in the car as each game "
                              "draws it; the cars bound for other lines)", "ncart42_riders_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "shared/ncart.lua", "server/ncart.lua")),
                             ("server ncart riders42 (r42: an Open77 without framed placements: riders unseen, asked once)",
                              "ncart42_riders_server_test.lua", ("shared/config.lua", "server/main.lua", "shared/ncart.lua", "server/ncart.lua")),
                             ("client ncart ride31 (r31: the body moved by the rider's game every frame, the view on it at the "
                              "rider's seat, the game's drawn move, refusals and the server's word, the lift table, no turning)",
                              "ncart_ride31_client_test.lua", ("shared/config.lua", "shared/ncart.lua", "client/clock.lua", "client/ncart_rig.lua", "client/ncart.lua")),
                             ("client ncart r42 (whole rides as the game draws them: the view and the other riders still in the "
                              "car in every view, standing and walking, no cut without black, the car drawn once)",
                              "ncart42_ride_client_test.lua", ("shared/config.lua", "shared/ncart.lua", "client/clock.lua",
                                                               "client/ncart_rig.lua", "client/ncart.lua")),
                             ("client ncart r42 (an Open77 without framed placements)", "ncart42_ride_client_test.lua",
                              ("shared/config.lua", "shared/ncart.lua", "client/clock.lua", "client/ncart_rig.lua", "client/ncart.lua")),
                             ("client ncart r42 (a game that cannot draw the rider's own body)", "ncart42_ride_client_test.lua",
                              ("shared/config.lua", "shared/ncart.lua", "client/clock.lua", "client/ncart_rig.lua", "client/ncart.lua")),
                             ("client ncart fx (r31: the doors on the server's word, the platform screen doors' leaves, the "
                              "car's screens, the game's own NCART sounds)", "ncart_fx_client_test.lua",
                              ("shared/config.lua", "shared/ncart.lua", "client/clock.lua", "client/ncart_rig.lua", "client/ncart.lua", "client/ncart_fx.lua")),
                             ("client ncart fx (r31: a game without world screens)", "ncart_fx_client_test.lua",
                              ("shared/config.lua", "shared/ncart.lua", "client/clock.lua", "client/ncart_rig.lua", "client/ncart.lua", "client/ncart_fx.lua")),
                             ("client ncart fx (r34: a NativeUI document that draws nothing on its world screen: the web page "
                              "instead)", "ncart_fx_client_test.lua",
                              ("shared/config.lua", "shared/ncart.lua", "client/clock.lua", "client/ncart_rig.lua", "client/ncart.lua", "client/ncart_fx.lua")),
                             ("client ncart fx (r34: world screens that never go live: the car's own screens)",
                              "ncart_fx_client_test.lua",
                              ("shared/config.lua", "shared/ncart.lua", "client/clock.lua", "client/ncart_rig.lua", "client/ncart.lua", "client/ncart_fx.lua")),
                             ("client ncart board (r42: the stations' departure boards read as a player reads them, against the trains on "
                              "the server's clock)", "ncart42_board_client_test.lua",
                              ("shared/config.lua", "shared/ncart.lua", "client/clock.lua", "client/ncart_rig.lua", "client/ncart.lua",
                               "client/ncart_fx.lua", "client/ncart_board.lua")),
                             ("client ncart board (r42: a game that refuses new props for a while)", "ncart42_board_client_test.lua",
                              ("shared/config.lua", "shared/ncart.lua", "client/clock.lua", "client/ncart_rig.lua", "client/ncart.lua",
                               "client/ncart_fx.lua", "client/ncart_board.lua")),
                             ("server ncart tracks32 (r32: two tracks a line, a train on each -- never two on one track, the "
                              "far track's train boarded and ridden on its own track, to another line from the near track's, "
                              "the doors' track)", "ncart32_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "shared/ncart.lua", "server/ncart.lua")),
                             ("server ncart join36 (r36: the train elevator's car onto the other line by itself -- express or "
                              "coupled behind its train, never a long wait at the signal, no cut, clear of that train)",
                              "ncart_join36_test.lua", ("shared/config.lua", "shared/ncart.lua")),
                             ("shared rocket (r42: the rocket's way: no jump unveiled, no jerk, the docked cabin at the dock, the mount)",
                              "rocket42_path_test.lua", ("shared/rocket.lua",)),
                             ("server rocket (r42: /shuttle flies the rocket ride: the body, the bucket over the jump, riders together, E, "
                              "skipping, games that cannot, refusals, leaving)", "rocket42_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "shared/rocket.lua", "server/rocket.lua", "server/shuttle.lua", "server/seats.lua")),
                             ("server rocket (r42: a server with framed placements)", "rocket42_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "shared/rocket.lua", "server/rocket.lua", "server/shuttle.lua", "server/seats.lua")),
                             ("client rocket (r42: whole rocket rides as the game draws them: the eye still in the cabin, the veils, "
                              "the shades, the views, the mouse, the docking, launches seen from the ground)", "rocket42_client_test.lua",
                              ("shared/rocket.lua", "client/clock.lua", "client/main.lua", "client/ncart_rig.lua", "client/ship.lua", "client/rocket.lua")),
                             ("client rocket (r42: an Open77 with framed placements)", "rocket42_client_test.lua",
                              ("shared/rocket.lua", "client/clock.lua", "client/main.lua", "client/ncart_rig.lua", "client/ship.lua", "client/rocket.lua")),
                             ("client rocket (r42: a game without scripted cameras)", "rocket42_client_test.lua",
                              ("shared/rocket.lua", "client/clock.lua", "client/main.lua", "client/ncart_rig.lua", "client/ship.lua", "client/rocket.lua")),
                             ("client rocket (r42: a game that refuses the palace's models)", "rocket42_client_test.lua",
                              ("shared/rocket.lua", "client/clock.lua", "client/main.lua", "client/ncart_rig.lua", "client/ship.lua", "client/rocket.lua")),
                             ("client launchpad (r45: NCX's mount as all of Night City sees it: the ship that stands there, launches, landings, "
                              "from near and far)", "launchpad45_test.lua",
                              ("shared/rocket.lua", "client/clock.lua", "client/ship.lua", "client/launchpad.lua")),
                             ("client vanilla (r36: the quest tracker, the radioport, the metro gates' prompts off, the base "
                              "game's trains removed round the player; the server's config.vanilla; r36.3: only near the "
                              "city's rails, timed; r37.2: the base game's phone off, a missions mod's switch)", "vanilla_client_test.lua",
                              ("shared/citycart_data.lua", "shared/citycart.lua", "client/vanilla.lua")),
                             ("client vanilla watch (r36.5: the rails watched by rays, the vehicle scan only when a ray finds a "
                              "vehicle there; the check, the proof, a car, a vehicle not in the look, a train that stays, "
                              "this server's own, the config, failing rays)", "vanilla_watch_test.lua",
                              ("shared/citycart_data.lua", "shared/citycart.lua", "client/vanilla.lua")),
                             ("client vanilla watch (r36.5: rays that never see the trains -- the checks find them, three "
                              "misses, the timed looks)", "vanilla_watch_test.lua",
                              ("shared/citycart_data.lua", "shared/citycart.lua", "client/vanilla.lua")),
                             ("client map (r29: the palace's map at its boards and /palacemap)", "maps_client_test.lua",
                              ("client/maps.lua",)),
                             ("client city timetable (r33: NCART in Night City -- the game's own network, six lines, one train "
                              "each, the journeys between every two stations)", "citycart_shared_test.lua",
                              ("shared/citycart_data.lua", "shared/citycart.lua")),
                             ("server city journeys (r33: NCART in Night City -- the journeys, the changes, the seats, the rider "
                              "in the train, skip, a lost view, a silent game, a body left behind, leaving the station)",
                              "citycart_server_test.lua", ("shared/config.lua", "server/main.lua", "shared/citycart_data.lua",
                                                           "shared/citycart.lua", "server/citycart.lua")),
                             ("client city trains (r33: NCART in Night City in the game -- the trains on the city's rails, the "
                              "card, the stop list, the ride: the body with the car, the views, skip, the release, the server's "
                              "word, a lost view)", "citycart_client_test.lua",
                              ("shared/citycart_data.lua", "shared/citycart.lua", "client/clock.lua", "client/citycart.lua")),
                             ("client city trains (r33: a game without scripted cameras)", "citycart_client_test.lua",
                              ("shared/citycart_data.lua", "shared/citycart.lua", "client/clock.lua", "client/citycart.lua")),
                             ("client city trains (r33: a game without props)", "citycart_client_test.lua",
                              ("shared/citycart_data.lua", "shared/citycart.lua", "client/clock.lua", "client/citycart.lua")),
                             ("server spawn menu (r36: where to start -- offered on every join once a framework's placement "
                              "has landed; the places, the pick, the deadlines, a placement under it)", "spawn_menu_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "shared/citycart_data.lua", "shared/citycart.lua",
                               "server/spawn.lua")),
                             ("client spawn menu (r36: the menu in the game -- waits for a free screen, the keys, the pick)",
                              "spawn_menu_client_test.lua", ("client/spawn.lua",)),
                             ("client spawn menu (r36: a game without NativeUI)", "spawn_menu_client_test.lua",
                              ("client/spawn.lua",)),
                             ("server music (r36: the palace's music -- links, the palace, floors, sectors, staff only, the store; r37.2: mp3 and mp4 links)",
                              "music_server_test.lua", ("shared/config.lua", "server/main.lua", "server/music.lua")),
                             ("server dj booth (r37.1: the screens' anchors for the TV rooms' way, the games' reports)",
                              "djbooth_server_test.lua", ("shared/config.lua", "server/main.lua", "server/music.lua", "server/djbooth.lua")),
                             ("server dj booth (r37.1: the props layer up late -- the anchors made on the next try)",
                              "djbooth_server_test.lua", ("shared/config.lua", "server/main.lua", "server/music.lua", "server/djbooth.lua")),
                             ("server dj booth (r37.1: a server without Open77.props)",
                              "djbooth_server_test.lua", ("shared/config.lua", "server/main.lua", "server/music.lua", "server/djbooth.lua")),
                             ("server dj booth (r37.4: the TV rooms' way off -- world screens, the page first: no anchors, said once)",
                              "djbooth_server_test.lua", ("shared/config.lua", "server/main.lua", "server/music.lua", "server/djbooth.lua")),
                             ("server opera seats (r36: the opera's rows are solid -- E takes the nearest free seat, E stands up)",
                              "opera_server_test.lua", ("shared/config.lua", "server/main.lua", "shared/opera.lua", "server/opera.lua")),
                             ("server walker (r45: /cp_walker, somebody who follows an operator over the walking map: what they walked, "
                              "lifts, leaving, refusals)", "walker_server_test.lua", ("shared/config.lua", "server/main.lua", "server/walker.lua")),
                             ("server walker (r45: a server without NPCs of its own)", "walker_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/walker.lua")),
                             ("server seats r37.3 (the benches and the Food Hall's stools: the posture on the floor under the "
                              "seat, the places, E, the shuttle's held seat)", "seats_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/seats.lua")),
                             ("server food r37.3 (the Food Hall's vendors: the menus, a sale paid through the RP framework, "
                              "refusals, refunds, the staff's stock and prices, the store)", "food_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/money.lua", "server/food.lua")),
                             ("server food r37.3 (the RP framework not running: nothing sold)", "food_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/money.lua", "server/food.lua")),
                             ("server vantaos r37.3 (the consoles placed through open77_vantaos, again when it restarts, a "
                              "refusal logged)", "vantaos_server_test.lua", ("shared/config.lua", "server/main.lua", "server/vantaos.lua")),
                             ("server vantaos r37.3 (open77_vantaos started late: the consoles wait, then placed)",
                              "vantaos_server_test.lua", ("shared/config.lua", "server/main.lua", "server/vantaos.lua")),
                             ("server clothing r41 (the clothing spots with Open77's wardrobe: E at a spot opens it for that "
                              "player -- too far, no such spot, the staff lockers, a penthouse's wardrobe, the wardrobe stopped; "
                              "/cp_clothing)", "clothing_server_test.lua", ("shared/config.lua", "server/main.lua", "server/clothing.lua")),
                             ("server clothing r41 (opx_infinity runs: its own fitting room at its own spots -- nothing of "
                              "Open77's opens; /cp_clothing opx and deploy/opx/clothing_spots.lua in its SPOTS form)",
                              "clothing_server_test.lua", ("shared/config.lua", "server/main.lua", "server/clothing.lua")),
                             ("server clothing r41 (no wardrobe on the server: nothing opens, said)",
                              "clothing_server_test.lua", ("shared/config.lua", "server/main.lua", "server/clothing.lua")),
                             ("server clothing r41 (open77_wardrobe_ui started late: the change told to every game, then opened)",
                              "clothing_server_test.lua", ("shared/config.lua", "server/main.lua", "server/clothing.lua")),
                             ("client clothing r41 (the clothing spots' cards: none before the server's word, none with "
                              "opx_infinity, the card and E with Open77's wardrobe, walked away, a penthouse, a nearer card wins, "
                              "none)", "clothing_client_test.lua", ("client/seats.lua", "client/clothing.lua")),
                             ("server studio r37.4 (the Sky Studio: down at the start, its sector off; staff call it at the call "
                              "point -- refusals; walked off its place before it rises; up; sent down, walked out first, sinks; "
                              "/cp_studio)", "studio_server_test.lua", ("shared/config.lua", "server/main.lua", "server/studio.lua")),
                             ("client studio r37.4 (the Sky Studio drawn: its model, lights, clouds; raised and lowered on the "
                              "server's clock, every part in the same frame, riders too; the call point's card and E; far: dropped)",
                              "studio_client_test.lua", ("client/clock.lua", "client/studio.lua")),
                             ("client r37.3 (the benches' and stools' cards, the Food Hall's menus, Orbital Air's desk: the "
                              "booking menu, the hand scan)", "r373_client_test.lua",
                              ("client/seats.lua", "client/food.lua", "client/flights.lua")),
                             ("server flights r37.3 (Orbital Air's desk: the menu, paid, the hand scan; r42: the rocket ride -- or, for a "
                              "game that cannot, seated in a docked shuttle, E stands up; refusals, the cooldown, refunds)", "flights_server_test.lua",
                              ("shared/config.lua", "server/main.lua", "server/money.lua", "shared/rocket.lua", "server/rocket.lua",
                               "server/shuttle.lua", "server/seats.lua", "server/flights.lua")),
                             ("client music (r36: what plays where the player stands, the speakers, the page, the panel; r37.2: files)",
                              "music_client_test.lua", ("client/clock.lua", "client/music.lua")),
                             ("client dj booth (r37.1: the TV rooms' way -- three pages bound to the server's anchors, drawn, "
                              "what plays next)", "djbooth_client_test.lua", ("client/clock.lua", "client/music.lua", "client/djbooth.lua")),
                             ("client dj booth (r37.1: an anchor that never comes in -- the world screens take over)",
                              "djbooth_client_test.lua", ("client/clock.lua", "client/music.lua", "client/djbooth.lua")),
                             ("client dj booth (r37.1: behind its panel from the picture's side -- the side dropped)",
                              "djbooth_client_test.lua", ("client/clock.lua", "client/music.lua", "client/djbooth.lua")),
                             ("client dj booth (r37.1: a server that sent no anchors -- the world screens)",
                              "djbooth_client_test.lua", ("client/clock.lua", "client/music.lua", "client/djbooth.lua")),
                             ("client dj booth (r37: a game without Open77.media -- world screens: NativeUI on panels at the stage, "
                              "what plays, the visualizer, the places, the distances)", "djbooth_client_test.lua",
                              ("client/clock.lua", "client/music.lua", "client/djbooth.lua")),
                             ("client dj booth (r37: a NativeUI document draws nothing on its screen -- the web page takes over)",
                              "djbooth_client_test.lua", ("client/clock.lua", "client/music.lua", "client/djbooth.lua")),
                             ("client dj booth (r37.1: a NativeUI source never live -- its web page instead)",
                              "djbooth_client_test.lua", ("client/clock.lua", "client/music.lua", "client/djbooth.lua")),
                             ("client dj booth (r37: the screens are never live -- given up, said on screen, reported)",
                              "djbooth_client_test.lua", ("client/clock.lua", "client/music.lua", "client/djbooth.lua")),
                             ("client dj booth (r37: a game with neither Open77.media nor Open77.screens)", "djbooth_client_test.lua",
                              ("client/clock.lua", "client/music.lua", "client/djbooth.lua")),
                             ("client dj booth (r37.3: the server's settings -- media and world off: nothing drawn over the "
                              "model's pictures)", "djbooth_client_test.lua", ("client/clock.lua", "client/music.lua", "client/djbooth.lua")),
                             ("client dj booth (r37.4: the Sky Studio's screens -- world screens, the page first, none while it is down, "
                              "each panel riding it; r37.6: down in its pit with the player)", "djbooth_client_test.lua",
                              ("client/clock.lua", "client/music.lua", "client/djbooth.lua")),
                             ("client dj booth (r37.6: the TV rooms' way riding the Sky Studio -- shown down in its pit for a player "
                              "in it)", "djbooth_client_test.lua", ("client/clock.lua", "client/music.lua", "client/djbooth.lua"))):
    if ONLY and ONLY not in title:
        continue
    lua = runtime()
    if "no weather authority" in title:
        lua.execute("AUTHORITY = false")
    if "does not answer at first" in title:
        lua.execute("TERRARIUM_MODE = 'noanswer'")
        lua.execute("XMAS_MODE = 'noanswer'")
    if "without props" in title:
        lua.execute("TERRARIUM_MODE = 'noprops'")
        lua.execute("XMAS_MODE = 'noprops'")
        lua.execute("NCART_MODE = 'noprops'")
    if "without NPCs" in title:
        lua.execute("NO_NPCS = true")
    if "without a wall clock" in title:
        lua.execute("CLOCK_SERVER_MODE = 'nounix'")
    if "without WebUI" in title:
        lua.execute("BRENDAN_MODE = 'nopage'")
    if "brendan.voice = false" in title:
        lua.execute("BRENDAN_SERVER_MODE = 'novoice'")
    if "without his voice file" in title:
        lua.execute("BRENDAN_SERVER_MODE = 'noclips'")
    if "without the audio API, Brendan" in title:
        lua.execute("BRENDAN_MODE = 'noaudio'")
    if "the other voice" in title:
        lua.execute("AIRLOCK_MODE = 'michael'")
    if "without the sound and effects" in title:
        lua.execute("AIRLOCK_MODE = 'noapi'")
    if "r26's Play3DSound" in title:
        lua.execute("AIRLOCK_MODE = 'serveraudio'")
    if "without the audio API" in title:
        lua.execute("AIRLOCK_CLIENT_MODE = 'noapi'")
    audio_mode = None
    if title.startswith("client audio"):
        for k, v in AUDIO_MODES:
            if k in title:
                audio_mode = v
                lua.execute("AUDIO_MODE = '%s'" % v)
    if "scanners" in title and "without the effects API" in title:
        lua.execute("SCAN_MODE = 'noeffects'")
    if "scanners" in title and "refuses the clip" in title:
        lua.execute("SCAN_CLIENT_MODE = 'refused'")
    if "cctv" in title and "not on the server at first" in title:
        lua.execute("CCTV_MODE = 'missing'")
    if "cctv view" in title and "without scripted cameras" in title:
        lua.execute("CCTV_CLIENT_MODE = 'nocamera'")
    if "ncart in the train" in title and "without scripted cameras" in title:
        lua.execute("NCART_TRAIN_MODE = 'nocamera'")
    if "riders42" in title and "without framed placements" in title:
        lua.execute("NCART42_SERVER_MODE = 'noframes'")
    if title.startswith("server rocket") and "with framed placements" in title:      # r42
        lua.execute("ROCKET42_SERVER_MODE = 'frames'")
    if title.startswith("client rocket"):                          # r42
        for k, v in (("with framed placements", "frames"), ("without scripted cameras", "nocamera"), ("refuses the palace's models", "noprops")):
            if k in title:
                lua.execute("ROCKET42_MODE = '%s'" % v)
    if "ncart r42" in title and "without framed placements" in title:
        lua.execute("NCART42_MODE = 'noframes'")
    if "ncart r42" in title and "cannot draw the rider's own body" in title:
        lua.execute("NCART42_MODE = 'noself'")
    if "refuses new props for a while" in title:
        lua.execute("NCART42_BOARD_MODE = 'refused'")
    if "ncart fx" in title and "without world screens" in title:
        lua.execute("NCART_FX_MODE = 'noscreens'")
    if "ncart fx" in title and "draws nothing on its world screen" in title:     # r34
        lua.execute("NCART_FX_MODE = 'uiblack'")
    if "ncart fx" in title and "never go live" in title:
        lua.execute("NCART_FX_MODE = 'nolive'")
    if " city " in title and "without scripted cameras" in title:   # r33
        lua.execute("CITY_MODE = 'nocamera'")
    if " city " in title and "without props" in title:
        lua.execute("CITY_MODE = 'noprops'")
    if "his voice with Web Audio" in title:
        lua.execute("BRENDAN_MODE = 'pageaudio'")
    if "its sounds with Web Audio" in title:
        lua.execute("AIRLOCK_CLIENT_MODE = 'pageaudio'")
    if "food r37.3" in title and "not running" in title:
        lua.execute("FOOD_MODE = 'noprovider'")
    if "vantaos r37.3" in title and "started late" in title:
        lua.execute("VANTAOS_MODE = 'late'")
    if title.startswith("server clothing r41"):   # r41: which wardrobe the server has
        lua.execute("CLOTHING_MODE = '%s'" % ("opx" if "opx_infinity runs" in title else "none" if "no wardrobe" in title else
                                              "late" if "started late" in title else "open77"))
    if "spawn menu" in title and "without NativeUI" in title:     # r36
        lua.execute("SPAWN_CLIENT_MODE = 'noui'")
    if "vanilla watch" in title and "never see the trains" in title:   # r36.5
        lua.execute("VANILLA_WATCH_MODE = 'blind'")
    if title.startswith("server dj booth"):   # r37.1: the anchors
        if "up late" in title:
            lua.execute("DJ_SERVER_MODE = 'late'")
        elif "without Open77.props" in title:
            lua.execute("DJ_SERVER_MODE = 'noprops'")
        elif "the TV rooms' way off" in title:   # r37.4: a server with the TV rooms' way off (r37.5 ships it on)
            lua.execute("DJ_SERVER_MODE = 'off'")
    dj_mode = None
    if "dj booth" in title and title.startswith("client"):   # r37: the DJ booth's screens
        dj_mode = ("off" if "media and world off" in title else "uiblack" if "draws nothing" in title else "uinolive" if "source never live" in title else
                   "nolive" if "never live" in title else "noscreens" if "neither Open77.media" in title else
                   "medianoprop" if "never comes in" in title else "mediaback" if "behind its panel" in title else
                   "noanchors" if "sent no anchors" in title else "world" if "without Open77.media" in title else
                   "studio" if "the Sky Studio's screens" in title else
                   "studiomedia" if "the TV rooms' way riding the Sky Studio" in title else None)
        if dj_mode:
            lua.execute("DJ_MODE = '%s'" % dj_mode)
    lua.execute("RESOURCE_DIR = %s" % json.dumps(os.path.abspath(res)))
    load(lua, os.path.join(res, "shared/station.lua"), "shared/station.lua")
    if title.startswith("server"):
        load(lua, os.path.join(res, "shared/config.lua"), "shared/config.lua")
        scripts = scripts[1:]
        if title.startswith("server dj booth") and "the TV rooms' way off" in title:
            lua.execute("CrystalPalace.config.djBooth.media = false; CrystalPalace.config.djBooth.world = true")
        elif title.startswith("server dj booth"):
            # r37.3: the booth's screens are off by default (their pictures in the studio's model); these runs test the
            # ways a server that turns them on draws them
            lua.execute("CrystalPalace.config.djBooth.media = true; CrystalPalace.config.djBooth.world = true")
    T = load(lua, os.path.join(here, test), test)
    for s in scripts:
        load(lua, os.path.join(res, s), s)
    before = failures
    report(title, T.run())
    logs = lua.eval("H.logs")
    logname = title.split(" ")[0] + ("-audio-" + (audio_mode or "brendanpage") if title.startswith("client audio") else
                                      "-ncart-fx" if "ncart fx" in title else "-ncart-seats" if "ncart seats" in title else
                                      "-ncart-ride31" if "ride31" in title else "-ncart-body31" if "body31" in title else
                                      "-scanners" if "scanners" in title else "-cctv-view" if "cctv view" in title else "-cctv" if "cctv" in title else "-airlock" if "airlock" in title else "-ncdoors" if "ncdoors" in title else "-doors" if "doors" in title else "-medbay" if "medbay" in title else
                                      "-terrarium" if "terrarium" in title else "-brendan" if "brendan" in title else
                                      "-xmas" if "xmas" in title else ("-ncart-fx" if "ncart fx" in title else "-ncart-seats" if "ncart seats" in title
                                       else "-ncart-ride31" if "ride31" in title else
                                       "-ncart-train" if "in the train" in title else "-ncart") if "ncart" in title else "-map" if "client map" in title else "-clock" if "clock (" in title else "") + ("-noauth" if "no weather" in title else "") + (
        "-noanswer" if "does not answer" in title else "-noprops" if "without props" in title else "-nopage" if "without WebUI" in title else
        "-novoice" if "brendan.voice = false" in title else "-noclips" if "without his voice file" in title else
        "-noaudio" if "without the audio API, Brendan" in title else
        "-michael" if "the other voice" in title else "-noapi" if "without the sound and effects" in title else
        "-noeffects" if "without the effects API" in title else "-missing" if "not on the server at first" in title else
        "-nocamera" if "without scripted cameras" in title else "-refused" if "refuses the clip" in title else
        "-noscreens" if "without world screens" in title else
        "-uiblack" if "draws nothing on its world screen" in title else "-nolive" if "never go live" in title else
        "-nounix" if "without a wall clock" in title else
        "-serveraudio" if "r26's Play3DSound" in title else "-noaudio" if "without the audio API" in title else
        "-pageaudio" if "with Web Audio on" in title and not title.startswith("client audio") else "") + "-test.log"
    if "ncart r42" in title:                  # r42: whole rides as the game draws them
        logname = title.split(" ")[0] + "-ncart-r42" + ("-noframes" if "without framed placements" in title else
                                                        "-noself" if "cannot draw" in title else "") + "-test.log"
    if "tracks32" in title:                   # r32: the palace NCART's two tracks
        logname = "server-ncart-tracks32-test.log"
    if "join36" in title:                     # r36: onto the other line by itself
        logname = "server-ncart-join36-test.log"
    if title.startswith("client vanilla"):    # r36: the base game's pieces off
        logname = "client-vanilla-test.log"
    if title.startswith("client vanilla watch"):   # r36.5: the ray watch
        logname = "client-vanilla-watch" + ("-blind" if "never see the trains" in title else "") + "-test.log"
    if " music " in title:                    # r36: the palace's music
        logname = title.split(" ")[0] + "-music-test.log"
    if "dj booth" in title:                   # r37: the DJ booth's screens
        logname = "client-djbooth" + ("-" + dj_mode if dj_mode else "") + "-test.log"
    if title.startswith("server dj booth"):   # r37.1: the anchors
        logname = "server-djbooth" + ("-late" if "up late" in title else "-noprops" if "without Open77.props" in title else "-off" if "the TV rooms' way off" in title else "") + "-test.log"
    if "opera seats" in title:                # r36: the opera's seats
        logname = "server-opera-test.log"
    if "seats r37.3" in title:                # r37.3: the benches and the stools
        logname = title.split(" ")[0] + "-seats-test.log"
    if "clothing r41" in title:               # r41: the clothing spots
        logname = title.split(" ")[0] + "-clothing" + ("-opx" if "opx_infinity runs" in title else "-none" if "no wardrobe" in title
                                                       else "-late" if "started late" in title else "") + "-test.log"
    if "food r37.3" in title:                 # r37.3: the Food Hall's vendors
        logname = title.split(" ")[0] + "-food" + ("-noprovider" if "not running" in title else "") + "-test.log"
    if title.startswith("shared rocket") or " rocket (r42" in title:      # r42: the rocket ride
        logname = title.split(" ")[0] + "-rocket" + ("-frames" if "with framed placements" in title else "-nocamera" if "without scripted cameras" in title
                                                    else "-noprops" if "refuses the palace's models" in title else "") + "-test.log"
    if "flights r37.3" in title:              # r37.3: Orbital Air's flights
        logname = title.split(" ")[0] + "-flights-test.log"
    if title.startswith("client r37.3"):      # r37.3: the seats', food's and flights' games
        logname = "client-r373-test.log"
    if "studio r37.4" in title:               # r37.4: the Sky Studio rises
        logname = title.split(" ")[0] + "-studio-test.log"
    if "vantaos r37.3" in title:              # r37.3: VANTA//OS
        logname = "server-vantaos" + ("-late" if "started late" in title else "") + "-test.log"
    if "spawn menu" in title:                 # r36: the spawn menu
        logname = title.split(" ")[0] + "-spawn-menu" + ("-noui" if "without NativeUI" in title else "") + "-test.log"
    if "spawn menu" in title and "without NativeUI" in title:
        pass
    if " city " in title:                     # r33: NCART in Night City
        logname = title.split(" ")[0] + "-city-" + title.split(" ")[2].split("(")[0] + (
            "-nocamera" if "without scripted cameras" in title else "-noprops" if "without props" in title else "") + "-test.log"
    with open(os.path.join(here, logname), "w") as f:
        f.write("\n".join(logs[i] for i in range(1, len(logs) + 1)) + "\n")
    print("  (%d log lines in %s)" % (len(logs), logname))
# ---------------------------------------------------------------------------------------------- the palace's sounds end to end (r26d)
GAMES_ONLY = ONLY is not None and ONLY.startswith("games")      # r36: ONLY="games" (or "games:slots") -- the table games alone
if ONLY and not GAMES_ONLY:
    print("\n%s" % ("ALL PASS (only: %s)" % ONLY if failures == 0 else "%d FAILED (only: %s)" % (failures, ONLY)))
    sys.exit(1 if failures else 0)
import subprocess
if GAMES_ONLY:
    failures = 0
    E2E = False
else:
    E2E = True

if E2E:
    # client/audio.lua (in lupa) driving web/audio.js on the real pages in Chromium with the real clips (audio_e2e.py, when
    # Playwright is installed): ready, 3D lines panned and following the player, 2D, decode ahead, the fallbacks, every clip
    import subprocess
    try:
        import playwright  # noqa: F401
        r = subprocess.run([sys.executable, os.path.join(here, "audio_e2e.py"), res, here], capture_output=True, text=True)
        sys.stdout.write(r.stdout)
        if r.returncode != 0:
            failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
            sys.stdout.write(r.stderr[-3000:])
        # r36: the palace's music page (YouTube's player a stand-in; the staff's panel) in Chromium
        r = subprocess.run([sys.executable, os.path.join(here, "music_page_test.py"), res], capture_output=True, text=True)
        print("== music page (r36: the hidden YouTube player in step with the server's clock, fades, the staff's panel; "
              "r36.2: served under Open77's strict and media policies; r37.2: mp3 and mp4 links -- real files decoded, the "
              "game's decoder for one the browser cannot, errors, the panel)")
        sys.stdout.write(r.stdout)
        if r.returncode != 0:
            failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
            sys.stdout.write(r.stderr[-3000:])
        # r37: the DJ booth's screens as a web page (what a booth screen shows when its NativeUI document draws nothing)
        r = subprocess.run([sys.executable, os.path.join(here, "dj_screen_page_test.py"), res], capture_output=True, text=True)
        print("== dj booth screen page (r37: the three layouts as a web page under Open77's strict policy -- hello, the "
              "layout from the game, every model as text, the bars, no errors)")
        sys.stdout.write(r.stdout)
        if r.returncode != 0:
            failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
            sys.stdout.write(r.stderr[-3000:])
        # r37.3: the Food Hall's menu page and Orbital Air's booking page
        r = subprocess.run([sys.executable, os.path.join(here, "r373_pages_test.py"), res], capture_output=True, text=True)
        print("== the Food Hall's menu and Orbital Air's booking pages (r37.3: under Open77's strict policy -- hello, the menu, "
              "Buy and the staff's buttons only ask, Esc; the classes, Pay & scan hand, the hand scan, the cooldown; no errors)")
        sys.stdout.write(r.stdout)
        if r.returncode != 0:
            failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
            sys.stdout.write(r.stderr[-3000:])
        # r45: VANTA//OS on the palace's desks: its real server, two players' real client scripts, the real page
        r = subprocess.run([sys.executable, os.path.join(here, "vantaos_e2e.py"), os.path.join(res, "..", "open77_vantaos")], capture_output=True, text=True)
        print("== the security consoles end to end (r45: E sits down, the desktop over the whole screen on 16:10 and 32:9, its "
              "programs, somebody watching, asking, handed over, a camera live, Esc; no page while nobody sits there; what can go wrong)")
        sys.stdout.write(r.stdout)
        if r.returncode != 0:
            failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
            sys.stdout.write(r.stderr[-3000:])
        # r36.2: the same page against the REAL YouTube (the network), under the policy the game makes it with
        if os.environ.get("NO_NETWORK_TESTS"):
            print("== the music page against the real YouTube: NO_NETWORK_TESTS set, skipped")
        else:
            r = subprocess.run([sys.executable, os.path.join(here, "music_youtube_live.py"), res], capture_output=True, text=True,
                               timeout=240)
            sys.stdout.write(r.stdout)
            if r.returncode == 2:
                print("   (no network to YouTube here: skipped)")
            elif r.returncode != 0:
                failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
                sys.stdout.write(r.stderr[-3000:])
    except ImportError:
        print("== audio end to end: Playwright is not installed here, skipped")
    # ---------------------------------------------------------------------------------------------- lifts end to end
    # the server's lift adoption against a stand-in for Open77's elevator authority, with players' games (lifts_e2e.py)
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(here, "lifts_e2e.py"), res], capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode != 0:
        failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
        sys.stdout.write(r.stderr[-3000:])
    # ---------------------------------------------------------------------------------------------- slow doors end to end (r27b)
    # the Sky Port's Cynosure airlock doors in step in every game: the server (doors + airlock) and three games, each its own
    # Lua state on one clock, with the faults seen in the owner's game (doors_e2e.py); then each fix taken away in turn must
    # make it fail
    r = subprocess.run([sys.executable, os.path.join(here, "doors_e2e.py"), res], capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode != 0:
        failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
        sys.stdout.write(r.stderr[-3000:])
    print("== slow doors end to end, each fix taken away in turn (each run must fail)")
    for mut in ("no-resend", "no-retry", "no-first-seen", "no-slow-hold"):
        r = subprocess.run([sys.executable, os.path.join(here, "doors_e2e.py"), res, "--mutate", mut], capture_output=True, text=True)
        caught = r.returncode != 0 and "Traceback" not in r.stderr
        nfail = sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL"))
        print("  %s  with the fix taken away (%s): the test fails (%d check(s))" % ("PASS" if caught else "FAIL", mut, nfail))
        if not caught:
            failures += 1
            sys.stdout.write(r.stderr[-2000:])
# ---------------------------------------------------------------------------------------------- the table games (r21)
# crystal_palace_games next to crystal_palace: the server's games with rigged decks and dice and three simulated hours of
# bots (games_server_test.lua), the game side fed the server's own views (games_client_test.lua, games_states.json made
# by games_states.py), and (r45) two people at every table end to end (tables_e2e.py)
games = os.path.join(os.path.dirname(os.path.abspath(res)), "crystal_palace_games")
if os.path.isdir(games):
    # the shared and side scripts in the manifest's order (open77.lua): each suite loads what a real server or game loads
    GSHARED = ("shared/tables.lua", "shared/rules.lua", "shared/config.lua", "shared/rails.lua", "shared/pool.lua",
               "shared/slots_data.lua", "shared/slots.lua")
    GSERVER = ("server/main.lua", "server/wallet.lua", "server/blackjack.lua", "server/baccarat.lua", "server/roulette.lua",
               "server/craps.lua", "server/poker.lua", "server/pool.lua", "server/slots.lua")
    GCLIENT = ("client/main.lua", "client/camera.lua", "client/props.lua", "client/reels.lua", "client/felt.lua")
    GONLY = ONLY.split(":", 1)[1] if GAMES_ONLY and ":" in ONLY else None
    for title, test, shared, scripts, logname in (
            ("games server (r21: blackjack, baccarat, roulette, craps, poker, the wallet)", "games_server_test.lua",
             GSHARED, GSERVER, "games-server-test.log"),
            ("games client (r21: prompts, seats, cameras, the props on the felt)", "games_client_test.lua",
             GSHARED, GCLIENT, "games-client-test.log"),
            # r29: 8-ball at the palace's pool tables -- the table's physics alone (shared/pool.lua: a fuzz of random
            # shots, the pockets, the cushions, spin, the replay), the server's rules with bots playing whole games, and
            # a player's game drawing the balls, the cue and the replay
            ("pool physics (r29: the balls, the cushions, the pockets, spin, the replay)", "pool_physics_test.lua",
             ("shared/pool.lua",), (), "pool-physics-test.log"),
            ("pool server (r29: 8-ball rules, turns, fouls, practice, bots playing whole games)", "pool_server_test.lua",
             GSHARED, GSERVER, "pool-server-test.log"),
            ("pool client (r29: the balls, the cue, the replay and the camera in a player's game)", "pool_client_test.lua",
             GSHARED, GCLIENT, "pool-client-test.log"),
            # r36: the slot machines -- four games, their exact returns, the spins, free spins, the jackpot, a long run
            ("slots server (r36: the machines, the games' returns, spins, free spins, the jackpot, a long run)",
             "slots_server_test.lua", GSHARED, GSERVER, "slots-server-test.log")):
        if GONLY and GONLY not in title:
            continue
        if not os.path.exists(os.path.join(here, test)):
            print("== %s: %s not found, skipped" % (title, test))
            continue
        lua = runtime()
        for f in shared:
            load(lua, os.path.join(games, f), f)
        if scripts is GCLIENT:          # r45: the document, the camera that projects, the hand
            load(lua, os.path.join(here, "hand_stub.lua"), "hand_stub.lua")
        T = load(lua, os.path.join(here, test), test)
        if test == "games_client_test.lua":
            lua.globals().STATES = lua.table_from(json.load(open(os.path.join(here, "games_states.json"))), recursive=True)
        elif test == "pool_client_test.lua":      # the views pool_states.py recorded from the real server code
            lua.globals().STATES = lua.table_from(json.load(open(os.path.join(here, "pool_states.json"))), recursive=True)
        for s_ in scripts:
            load(lua, os.path.join(games, s_), s_)
        report(title, T.run())
        logs = lua.eval("H.logs")
        with open(os.path.join(here, logname), "w") as f:
            f.write("\n".join(logs[i] for i in range(1, len(logs) + 1)) + "\n")
        print("  (%d log lines in %s)" % (len(logs), logname))
    # r45: the real server and two players' games, every table played with nothing but the mouse
    if not GONLY or GONLY in "tables end to end":
        # (on the usual screens, then on narrow ones, and where the game takes a camera's angle for the picture's width)
        for pictures in ("2560x1440,3440x1440", "1280x800,1024x768", "1920x1200w,5120x1440w"):
            r = subprocess.run([sys.executable, os.path.join(here, "tables_e2e.py"), games, "4", pictures], capture_output=True, text=True)
            print("== tables end to end (r45: two people at every table, playing with the hand on the felt; their pictures: %s)" % pictures.replace(",", ", "))
            sys.stdout.write(r.stdout)
            if r.returncode != 0:
                failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
                sys.stdout.write(r.stderr[-3000:])
else:
    print("== games: %s not found, skipped" % games)
if GAMES_ONLY:
    print("\n%s" % ("ALL PASS (only: %s)" % ONLY if failures == 0 else "%d FAILED (only: %s)" % (failures, ONLY)))
    sys.exit(1 if failures else 0)
# ---------------------------------------------------------------------------------------------- world project
world = os.path.join(os.path.dirname(os.path.abspath(layout_path)), "crystal_palace.ncwe")
if os.path.exists(world):
    r = subprocess.run([sys.executable, os.path.join(here, "world_checks.py"), world, layout_path], capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode != 0:
        failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
        sys.stdout.write(r.stderr)
    # r44: a body walks out of every lift, through the whole palace (half a minute): nobody falls anywhere
    print("== world project: walking through it")
    fd, kept = tempfile.mkstemp(prefix="walk_", suffix=".txt")
    os.close(fd)
    r = subprocess.run([sys.executable, os.path.join(here, "walk_palace.py"), os.path.dirname(world), layout_path, kept], capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode != 0:
        failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
        sys.stdout.write(r.stderr[-3000:])
    # r45: the map the game's people find their way by, held against that walk (walkmap_test.py)
    if os.path.getsize(kept):
        print("== world project: the people's walking map")
        r = subprocess.run([sys.executable, os.path.join(here, "walkmap_test.py"), os.path.dirname(world), layout_path, kept], capture_output=True, text=True)
        sys.stdout.write(r.stdout)
        if r.returncode != 0:
            failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
            sys.stdout.write(r.stderr[-3000:])
    os.unlink(kept)
else:
    print("== world project: %s not found, skipped" % world)
# ---------------------------------------------------------------------------------------------- the deploy kit (r29.1)
# the kit built from this tree, and its deploy.sh and rollback.sh run end to end against a stand-in server (the start
# lines r29 logged on the real Staging): the kit goes in, a server unlike the kit is put back, a busy one left alone
kb = subprocess.run(["bash", os.path.join(here, "..", "deploy", "build-kit.sh")], capture_output=True, text=True)
if kb.returncode != 0:
    print("== deploy kit: build-kit.sh FAILED\n" + (kb.stdout + kb.stderr)[-2000:])
    failures += 1
else:
    r = subprocess.run([sys.executable, os.path.join(here, "deploy_rehearsal.py"),
                        os.path.join(here, "..", "dist", "cp-kit.tgz")], capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode != 0:
        failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
        sys.stdout.write(r.stderr[-3000:])
# ---------------------------------------------------------------------------------------------- custom models (r29c)
# every model the generator imports into NCWE, drawn as the game draws it (back faces culled): no holes, no inside-out
r = subprocess.run([sys.executable, os.path.join(here, "model_faces.py")], capture_output=True, text=True)
sys.stdout.write(r.stdout)
if r.returncode != 0:
    failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
    sys.stdout.write(r.stderr[-3000:])
# ---------------------------------------------------------------------------------------------- r35: the canes and bows
# the candy canes' stripes as helices, the bows of ribbon (tests/xmas_models_test.py)
r = subprocess.run([sys.executable, os.path.join(here, "xmas_models_test.py")], capture_output=True, text=True)
sys.stdout.write(r.stdout)
if r.returncode != 0:
    failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
    sys.stdout.write(r.stderr[-3000:])
# r43: the Sky Port's moss (tests/moss_test.py)
r = subprocess.run([sys.executable, os.path.join(here, "moss_test.py")], capture_output=True, text=True)
sys.stdout.write("".join("  " + line + "\n" for line in r.stdout.splitlines() if not line.startswith("[crystal_palace]")))
if r.returncode != 0:
    failures += 1
    sys.stdout.write(r.stderr[-3000:])
# r44: the moving walkways (tests/walkways_test.py): every belt ridden with a model of the game's legs, standing, walking, at any frame rate
r = subprocess.run([sys.executable, os.path.join(here, "walkways_test.py")], capture_output=True, text=True, env=dict(os.environ, CPRES=os.path.join(res, "")))
sys.stdout.write("".join(line + "\n" for line in r.stdout.splitlines() if not line.startswith("[crystal_palace]")))
if r.returncode != 0:
    failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
    sys.stdout.write(r.stderr[-3000:])
# ---------------------------------------------------------------------------------------------- r36: the 3D map
# the pictures (generator/gen_maps.py, drawn as generator/mapview.py says) and the game's marker agree (tests/maps3d_test.py)
r = subprocess.run([sys.executable, os.path.join(here, "maps3d_test.py"), res, layout_path], capture_output=True, text=True)
sys.stdout.write(r.stdout)
if r.returncode != 0:
    failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
    sys.stdout.write(r.stderr[-3000:])
# ---------------------------------------------------------------------------------------------- r37.2: the televisions
# resources/open77_media (the TV rooms: a television is a prop with a web page on its screen), a copy of the open77-tv
# repository's: its own nine suites through a real Lua 5.4 (tests/open77_media_suite.py), as that repository runs them
lua54 = shutil.which("lua5.4") or shutil.which("lua54") or shutil.which("lua")
print("== the televisions (r37.2: resources/open77_media -- its catalogue, placement, clock, ad blocking, keys, linked "
      "pages, venue sets and client suites)")
if lua54 and os.path.isdir(os.path.join(here, "..", "resources", "open77_media")):
    r = subprocess.run([sys.executable, os.path.join(here, "open77_media_suite.py"), "--lua", lua54], capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.startswith("open77_media / ") or line.startswith("open77_media: ") or line.startswith("manifests") or \
                line.startswith("  FAIL"):
            print("  " + line.strip() if not line.startswith("  FAIL") else line)
    if r.returncode != 0:
        failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
        sys.stdout.write(r.stderr[-3000:])
else:
    print("  (skipped: %s)" % ("no Lua 5.4 interpreter here" if not lua54 else "no resources/open77_media"))
print("\n%s" % ("ALL PASS" if failures == 0 else "%d FAILED" % failures))
sys.exit(1 if failures else 0)
