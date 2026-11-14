"""Run crystal_palace's tests in lupa (Lua) against the Open77 stand-in harness.

usage: run_tests.py <resource dir> <layout.json> [--echo]
  sectors: every sector's own centre resolves to that sector; named points land where they should
  server:  travel, shuttle up/down/cancel, guards, sector reports, commands, disconnects (server_test.lua)
  client:  70 simulated minutes on the station against an opx-style weather authority (client_test.lua)
  world:   the generated world project next to the layout: station cut-out, real water, furnishing, seats, backdrop,
           the lift area, holo fish, red runners, art (world_checks.py)
"""
import json
import math
import os
import sys

try:
    from lupa.lua54 import LuaRuntime      # the Open77 server runs Lua 5.4: test on the same language
except ImportError:
    from lupa import LuaRuntime

res, layout_path = sys.argv[1], sys.argv[2]
echo = "--echo" in sys.argv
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
    return lua


def load(lua, path, name):
    fn = lua.eval("function(s, n) local f, e = load(s, n) if not f then error(e) end return f() end")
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
    elif s["kind"] == "cyl":
        p = (s["x"], s["y"], (s["z0"] + s["z1"]) / 2)
    else:
        th = math.radians({"LX": 0.0, "UX": -155.0}.get(s["id"], (s["a0"] + s["a1"]) / 2))   # unbuilt stretches
        r = (s["r0"] + s["r1"]) / 2
        p = (cx + r * math.cos(th), cy + r * math.sin(th), s["z0"] + 3.5)
    got = sector_at(p[0] + sx, p[1] + sy, p[2] + sz)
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
report("sectors (%d)" % len(L["sectors"]), {i + 1: r for i, r in enumerate(results)})

# ---------------------------------------------------------------------------------------------- server, client
for title, test, scripts in (("server", "server_test.lua", ("shared/config.lua", "server/main.lua", "server/spawn.lua", "server/shuttle.lua", "server/hotel.lua")),
                             ("client (server runs an opx-style weather authority)", "client_test.lua", ("client/main.lua",)),
                             ("client (no weather authority)", "client_test.lua", ("client/main.lua",))):
    lua = runtime()
    if "no weather authority" in title:
        lua.execute("AUTHORITY = false")
    load(lua, os.path.join(res, "shared/station.lua"), "shared/station.lua")
    if title == "server":
        load(lua, os.path.join(res, "shared/config.lua"), "shared/config.lua")
        scripts = scripts[1:]
    T = load(lua, os.path.join(here, test), test)
    for s in scripts:
        load(lua, os.path.join(res, s), s)
    before = failures
    report(title, T.run())
    logs = lua.eval("H.logs")
    logname = title.split(" ")[0] + ("-noauth" if "no weather" in title else "") + "-test.log"
    with open(os.path.join(here, logname), "w") as f:
        f.write("\n".join(logs[i] for i in range(1, len(logs) + 1)) + "\n")
    print("  (%d log lines in %s)" % (len(logs), logname))
# ---------------------------------------------------------------------------------------------- world project
world = os.path.join(os.path.dirname(os.path.abspath(layout_path)), "crystal_palace.ncwe")
if os.path.exists(world):
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(here, "world_checks.py"), world, layout_path], capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode != 0:
        failures += max(1, sum(1 for line in r.stdout.splitlines() if line.startswith("  FAIL")))
        sys.stdout.write(r.stderr)
else:
    print("== world project: %s not found, skipped" % world)
print("\n%s" % ("ALL PASS" if failures == 0 else "%d FAILED" % failures))
sys.exit(1 if failures else 0)
