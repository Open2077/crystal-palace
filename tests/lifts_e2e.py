"""crystal_palace's lifts end to end: the server (server/lifts.lua against tests/elevators_fake.lua, a stand-in for
Open77's elevator authority) and the players' games (client/lifts.lua), each in its own Lua state, on one clock.

usage: lifts_e2e.py <resource dir> [--echo]

Each game is modelled the way Open77's client works: it loads every station lift at the floor its own copy stands at
(that floor is the topology it reports), nearby(300) lists the lifts whose origin -- the foot of the shaft -- is within
300 m, all() lists the server's lifts the game has, and a game gets a lift's state within 225 m of the lift's adopted
point and keeps it up to 275 m (elevators_fake.lua). A button press on a synced lift is a request to the server; on a
lift the game runs alone it only moves that game's own copy.
"""
import math
import os
import sys


from lupa.lua54 import LuaRuntime, lua_type

res = sys.argv[1]
echo = "--echo" in sys.argv
here = os.path.dirname(os.path.abspath(__file__))
results = []
STEP = 100


def ok(name, cond, detail=None):
    results.append((name, bool(cond), detail))


def runtime():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(open(os.path.join(here, "harness.lua")).read())
    if echo:
        lua.execute("H.echo = true")
    return lua


def load(lua, path, name):
    fn = lua.eval("function(s, n) local f, e = load(s, n) if not f then error(e) end return f() end")
    return fn(open(path).read(), "@" + name)


def to_py(v):
    if lua_type(v) == "table":
        keys = list(v.keys())
        if keys and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
            return [to_py(v[k]) for k in range(1, len(keys) + 1)]
        return {k: to_py(v[k]) for k in keys}
    return v


# ------------------------------------------------------------------------------------------------ the server
KV = {}          # Open77.kvp's store: survives a "restart" (a new server Lua state), as the data/ file does


class Server:
    def __init__(self, games):
        self.games = games
        lua = self.lua = runtime()
        g = lua.globals()
        g.py_kv_get = lambda k: KV.get(k)
        g.py_kv_set = lambda k, v: KV.__setitem__(k, v) or True
        g.py_kv_del = lambda k: KV.pop(k, None) is not None
        g.py_to_game = self.to_game
        lua.execute("""
P = {}
NOTES = {}
Open77 = {
  players = {
    position = function(id) local p = P[id] if not p then return nil end return { x = p.x, y = p.y, z = p.z, bucket = p.bucket } end,
    positions = function() local out = {} for id, p in pairs(P) do out[id] = { x = p.x, y = p.y, z = p.z, bucket = p.bucket } end return out end,
  },
  kvp = {
    get = function(k, d) local v = py_kv_get(k) if v == nil then return d end return v end,
    set = function(k, v) if v == nil then return false, "nil_value" end return py_kv_set(k, v) end,
    delete = function(k) return py_kv_del(k) end,
  },
}
function TriggerClientEvent(name, target, payload)
  table.insert(H.sent, { name = name, to = target, payload = payload })
  py_to_game(name, target, payload)
  return true
end
""")
        load(lua, os.path.join(res, "shared/station.lua"), "shared/station.lua")
        load(lua, os.path.join(res, "shared/config.lua"), "shared/config.lua")
        lua.execute("""CrystalPalace.notify = function(id, kind, msg) NOTES[#NOTES + 1] = { id = id, kind = kind, msg = msg } end
CrystalPalace.fmtPos = function(p) return ("%.1f %.1f %.1f"):format(p.x, p.y, p.z or 0) end""")
        load(lua, os.path.join(here, "elevators_fake.lua"), "elevators_fake.lua")
        # what the fake needs to time a native trip: each lift's floors and speed, by hash
        for L in WORLD:
            lua.eval("function(e, s, zs) FAKE.speed[e] = s FAKE.floorZ = FAKE.floorZ or {} FAKE.floorZ[e] = zs end")(
                L["engine"], L["speed"], lua.table_from(L["floors"]))
        load(lua, os.path.join(res, "server/lifts.lua"), "server/lifts.lua")
        self.H = lua.eval("H")
        self.P = lua.eval("P")
        self.FAKE = lua.eval("FAKE")

    def start(self):
        self.lua.eval("function() TriggerEvent('onResourceStart', 'crystal_palace') end")()

    def to_game(self, name, target, payload):
        for gm in self.games:
            if gm.pid == target and gm.lua is not None:
                gm.lua.eval("function(n, p) H.deliver(n, 0, p) end")(name, payload)

    def place(self, pid, x, y, z, bucket=77):
        self.lua.eval("function(id, x, y, z, b) P[id] = { x = x, y = y, z = z, bucket = b } end")(pid, x, y, z, bucket)

    def drop(self, pid):
        self.lua.eval("function(id) P[id] = nil source = id for _, fn in ipairs(H.handlers['playerDropped'] or {}) do fn() end end")(pid)

    def pos(self, pid):
        p = self.P[pid]
        return None if p is None else (p["x"], p["y"], p["z"], p["bucket"])

    def find(self, pattern, start=1):
        i = self.lua.eval("function(p, s) return (H.find(p, s)) end")(pattern, start)
        return i

    def count(self, pattern, start=1):
        return self.lua.eval("function(p, s) local n = 0 for i = s, #H.logs do if H.logs[i]:find(p) then n = n + 1 end end return n end")(pattern, start)

    def nlogs(self):
        """the index the next log line gets: a mark for find/count/line"""
        return self.lua.eval("#H.logs") + 1

    def line(self, pattern, start=1):
        i = self.find(pattern, start)
        return self.lua.eval("H.logs")[i] if i else None

    def lift_of(self, engine):
        """the fake authority's elevator for an engine hash in bucket 77 (a dict), or None"""
        for e in (to_py(self.lua.eval("Open77.elevators.all(77)")) or []):
            if e["engineEntity"] == engine:
                return e
        return None

    def visible(self, pid, eid):
        v = self.FAKE.visible[pid]
        return bool(v and v[eid])

    def request(self, pid, eid, floor):
        return self.lua.eval("function(p, e, f) return FAKE.request(p, e, f) end")(pid, eid, floor)

    def command(self, src, *args):
        self.lua.eval("function(s, ...) H.command('cp_lifts', s, { ... }) end")(src, *args)


# ------------------------------------------------------------------------------------------------ a player's game
class Game:
    def __init__(self, server, pid):
        self.server, self.pid = server, pid
        self.native = {}       # hash -> floor of this game's own copy
        self.topology = {}     # hash -> the floor it stood at when this game loaded it
        self.lua = runtime()
        g = self.lua.globals()
        g.py_pos = self.position
        g.py_nearby = self.nearby
        g.py_all = self.states
        g.py_send = self.send
        self.sent = []
        self.lua.eval("function(t) H.now = t end")(clock[0])     # a game that starts now, not at the clock's zero
        load(self.lua, os.path.join(res, "shared/station.lua"), "shared/station.lua")
        self.lua.execute("""
Open77 = { character = { position = function() return py_pos() end },
           elevators = { nearby = function(r) return py_nearby(r) end, all = function() return py_all() end },
           time = { monotonic = function() return H.now / 1000 end } }
function TriggerServerEvent(name, payload) return py_send(name, payload) end
""")
        load(self.lua, os.path.join(res, "client/lifts.lua"), "client/lifts.lua")
        self.H = self.lua.eval("H")

    def position(self):
        p = self.server.pos(self.pid)
        if p is None:
            return None, "no_player"
        return p[0], p[1], p[2]

    def load_lifts(self):
        for L in WORLD:
            if L["engine"] not in self.topology:
                self.native.setdefault(L["engine"], L["start"])
                self.topology[L["engine"]] = self.native[L["engine"]]

    def managed(self, engine):
        e = self.server.lift_of(engine)
        if e and self.server.visible(self.pid, e["id"]):
            return e
        return None

    def follow(self):
        """a game with a lift's state shows it: its own copy stands where the server's lift stands"""
        p = self.server.pos(self.pid)
        if p is None:
            return
        self.load_lifts()
        for L in WORLD:
            e = self.managed(L["engine"])
            if e and e["phase"] == "idle":
                self.native[L["engine"]] = e["activeFloor"]

    def nearby(self, r):
        p = self.server.pos(self.pid)
        out = []
        if p is None:
            return self.lua.table_from([])
        for L in WORLD + SHELLS:
            d = math.dist(p[:3], (L["x"], L["y"], L["floors"][0]))
            if d > r:
                continue
            e = self.managed(L["engine"]) if L in WORLD else None
            out.append({"engineEntity": L["engine"], "controllerEntity": "0x0000000000000001",
                        "position": {"x": L["x"], "y": L["y"], "z": L["floors"][0]}, "distance": d,
                        "managed": e is not None, "floorCount": len(L["floors"]) if L in WORLD else 0,
                        "activeFloor": self.topology.get(L["engine"], -1) if L in WORLD else -1,
                        **({"id": e["id"]} if e else {})})
        out.sort(key=lambda v: v["distance"])
        return self.lua.table_from(out, recursive=True)

    def states(self):
        out = []
        for L in WORLD:
            e = self.managed(L["engine"])
            if e:
                loaded = not L.get("absent")
                out.append({"id": e["id"], "engineEntity": e["engineEntity"], "phase": e["phase"],
                            "activeFloor": e["activeFloor"], "targetFloor": e["targetFloor"],
                            "streamed": loaded, "applied": loaded})
        known = {L["engine"] for L in WORLD}
        for e in (to_py(self.server.lua.eval("Open77.elevators.all(77)")) or []):
            if e["engineEntity"] not in known and self.server.visible(self.pid, e["id"]):
                out.append({"id": e["id"], "engineEntity": e["engineEntity"], "phase": e["phase"],
                            "activeFloor": e["activeFloor"], "targetFloor": e["targetFloor"], "streamed": False,
                            "applied": False})
        return self.lua.table_from(out, recursive=True)

    def send(self, name, payload):
        data = to_py(payload)
        self.sent.append((self.server.H.now, name, data))
        self.server.lua.eval("function(n, from, p) H.deliver(n, from, p) end")(name, self.pid,
                                                                            self.server.lua.table_from(data, recursive=True))
        return True

    def press(self, L, floor):
        """a button press: a request to the server on a synced lift, else this game's own copy moves"""
        e = self.managed(L["engine"])
        if e:
            return self.server.request(self.pid, e["id"], floor)
        self.native[L["engine"]] = floor
        return "own copy"

    def find(self, pattern):
        return self.lua.eval("function(p) return (H.find(p)) end")(pattern)

    def logs(self):
        return [str(x) for x in to_py(self.lua.eval("H.logs")) or []]


# ------------------------------------------------------------------------------------------------ the world
probe = runtime()
load(probe, os.path.join(res, "shared/station.lua"), "shared/station.lua")
load(probe, os.path.join(res, "shared/config.lua"), "shared/config.lua")
LIST = to_py(probe.eval("CrystalPalace.config.lifts.list"))
WORLD = []
for i, spec in enumerate(LIST):
    WORLD.append({"key": spec["key"], "name": spec["name"], "x": spec["x"], "y": spec["y"], "floors": spec["floors"],
                  "speed": spec["speed"], "start": spec["start"], "engine": "0x00C0FFEE%08X" % (0xA0 + i)})
BYKEY = {L["key"]: L for L in WORLD}
GRAND, NORTH, WEST = BYKEY["grand"], BYKEY["north"], BYKEY["west"]       # r28c: the West Lift
# r18: the Grand Lift has a stop under the cinema's (the maintenance level): its floors by name, not by number
GF = {n: i for i, n in enumerate(next(s_ for s_ in LIST if s_["key"] == "grand")["names"])}
MAINT, CINEMA, CASINO, RESORT = GF["Maintenance (staff only)"], GF["Palace Cinema - Penthouses"], GF["Casino Ring"], GF["Resort Ring"]
GARDEN, SKYPORT, DOME = GF["Sky Garden"], GF["Sky Port - Sky Deck"], GF["Head Admin Dome"]
NGL = len(GRAND["floors"])
assert (MAINT, CINEMA, CASINO, RESORT, GARDEN, SKYPORT, DOME, NGL) == (0, 1, 2, 4, 5, 6, 7, 8), GF
# a lift shell without a cabin (Open77 skips those), and a lift on the station no one configured
SHELLS = [{"key": "shell", "x": NORTH["x"], "y": NORTH["y"], "floors": [NORTH["floors"][0]], "engine": "0x00C0FFEE000000F1"}]


def landing(L, f, off=6.0):
    """a point at L's landing of floor f (off metres in front of the shaft, -y)"""
    return (L["x"], L["y"] - off, L["floors"][f])


SKY = (-14997.08, 10479.86, 15416.0)                   # on the Sky Deck by its gate (the join spawn until r26)
CINEMA_IN = (-14997.5, 10250.0, 14920.0)               # inside the Palace Cinema, 250 m out on the bridge
CINEMA_BRIDGE = (-14997.5, 10440.0, 14919.0)           # 60 m from the Grand Lift, on the way back

clock = [0]
servers = []
games = []


def run(ms):
    end = clock[0] + ms
    while clock[0] < end:
        clock[0] = min(clock[0] + STEP, end)
        for s in servers:
            s.lua.eval("function(t) H.run(t) end")(clock[0])
        for gm in games:
            gm.follow()
            gm.lua.eval("function(t) H.run(t) end")(clock[0])


OLD_LOGS = []


def new_server():
    for old in servers:
        OLD_LOGS.extend(str(x) for x in to_py(old.lua.eval("H.logs")) or [])
        OLD_LOGS.append("---------------- server restarted ----------------")
    s = Server(games)
    servers[:] = [s]
    for gm in games:
        gm.server = s
    s.lua.eval("function(t) H.now = t end")(clock[0])
    return s


# ================================================================================================ 1. boot, nothing known
srv = new_server()
srv.start()
run(200)
# r36: 35 lifts -- the 8 configured, NCART's 24 entrance lifts (one at every station: no stairs), the opera's two (one in
# each tower) and the Palace Core's, the last 27 from the layout (station.lua)
NLIFTS = len(LIST)
ok("boot: the start line names the 35 lifts (r36: 8 configured, 24 NCART entrance lifts, 2 of the opera's, 1 of the Palace "
   "Core's) and network elevators on",
   NLIFTS == 8 and srv.find("lifts: 35 lifts: 8 configured, 24 NCART entrance lifts %(one at every station%), 2 of the opera's "
                            "and 1 of the Palace Core's from the layout") is not None
   and srv.find("lifts: 35 station lifts, network elevators on") is not None, srv.line("lifts: 35"))
ok("boot: one reach line per point (38: the Grand Lift, the North Lift (r30) and the West Lift have two; r36: 27 more lifts, "
   "a point each)", srv.count("lifts: .- point %d/%d ") == 38, srv.count("lifts: .- point %d/%d "))
gl1 = srv.line("lifts: Grand Lift %(8 floors%) point 1/2")
ok("boot: the Grand Lift's first point reaches the Sky Deck from 21 m across and holds the cinema for riders, not the "
   "maintenance level (284 m)",
   gl1 and "Sky Port - Sky Deck in within 21 m" in gl1 and "Palace Cinema - Penthouses riders only (kept within 23 m)" in gl1
   and "Head Admin Dome riders only" in gl1 and "Maintenance (staff only) OUT of reach" in gl1, gl1)
gl2 = srv.line("lifts: Grand Lift %(8 floors%) point 2/2")
ok("boot: its second point (r18: z 15130) reaches the maintenance level and the cinema; the Sky Deck and the Dome out",
   gl2 and "Maintenance (staff only) in within 37 m" in gl2 and "Palace Cinema - Penthouses in within 75 m" in gl2
   and "Sky Garden in within" in gl2 and "Sky Port - Sky Deck OUT of reach" in gl2 and "Head Admin Dome OUT of reach" in gl2, gl2)
# r30: the North Lift's new first stop, the Holo Opera House (14950), makes its shaft 501 m tall: two points
nl1 = srv.line("lifts: North Lift %%(%d floors%%) point 1/2 the Sky Deck end z 15228%%.0" % len(NORTH["floors"]))
ok("boot: the North Lift's first point (the Sky Deck end, z 15228) reaches every landing but the opera's (278 m)",
   nl1 and "Holo Opera House OUT of reach (278 m)" in nl1 and "Head Admin Dome in within 30 m" in nl1
   and nl1.count(" in within ") == len(NORTH["floors"]) - 1, nl1)
nl2 = srv.line("lifts: North Lift %%(%d floors%%) point 2/2 the opera end z 15150%%.0" % len(NORTH["floors"]))
ok("boot: its second point (the opera end, z 15150) reaches the opera from 103 m, holds the Sky Deck for riders; the Dome out",
   nl2 and "Holo Opera House in within 103 m" in nl2 and "Sky Port - Sky Deck riders only (kept within 70 m)" in nl2
   and "Head Admin Dome OUT of reach (301 m)" in nl2 and nl2.count(" in within ") == 3, nl2)
# r28c: the West Lift (the Grand Lift's six public stops, the cinema to the Sky Deck) has the Grand Lift's two points
wl1 = srv.line("lifts: West Lift %(6 floors%) point 1/2")
ok("boot: the West Lift's first point reaches the Sky Deck from 21 m across and holds the cinema for its riders",
   wl1 and "Sky Port - Sky Deck in within 21 m" in wl1 and "Palace Cinema - Penthouses riders only (kept within 23 m)" in wl1
   and wl1.count(" in within ") == 5, wl1)
wl2 = srv.line("lifts: West Lift %(6 floors%) point 2/2")
ok("boot: its second point reaches the cinema and every stop to the Sky Garden; the Sky Deck out",
   wl2 and "Palace Cinema - Penthouses in within 75 m" in wl2 and "Sky Garden in within" in wl2
   and "Sky Port - Sky Deck OUT of reach (286 m)" in wl2 and wl2.count(" in within ") == 5, wl2)
ok("boot: nothing adopted yet", srv.find("lifts: 0 of 35 lifts adopted at start") is not None and srv.lift_of(GRAND["engine"]) is None)

# ================================================================================================ 2. a game on the Sky Deck
g1 = Game(srv, 1)
games.append(g1)
srv.place(1, *SKY)
run(5000)
ok("sky deck: the game is on the station and reports", g1.find("lifts: on the station") is not None)
ok("sky deck: the two big lifts' feet are beyond 300 m: nothing to adopt from up here", srv.lift_of(GRAND["engine"]) is None
   and srv.lift_of(NORTH["engine"]) is None)

# ================================================================================================ 3. down to the Resort Ring
srv.place(1, *landing(GRAND, RESORT))
run(5000)
eg, en = srv.lift_of(GRAND["engine"]), srv.lift_of(NORTH["engine"])
ok("resort ring: the Grand Lift is adopted at its first point, at the floor the game loaded it at",
   eg and abs(eg["z"] - 15192.0) < 0.01 and eg["x"] == GRAND["x"] and eg["floorCount"] == NGL and eg["activeFloor"] == CASINO, eg)
ok("resort ring: the North Lift is adopted at its first point (r30: the Sky Deck end, z 15228), at its start floor (the Sky Deck)",
   en and abs(en["z"] - 15228.0) < 0.01 and en["activeFloor"] == NORTH["start"], en)
ok("resort ring: the adoption line names the hash, the game and the point",
   srv.find("lifts: Grand Lift adopted as elevator %d+: 0x00C0FFEE000000A0 from player 1's game %(0%.0 m across") is not None,
   srv.line("lifts: Grand Lift adopted"))
ok("resort ring: the hash is kept for the next start", KV.get("lift.grand.engine") == GRAND["engine"] and KV.get("lift.grand.by") == "player 1"
   and srv.find("lifts: Grand Lift: hash 0x00C0FFEE000000A0 kept for the next start") is not None, KV)
run(5000)
ok("resort ring: the server logs the lift synced in player 1's game",
   srv.find("lifts: Grand Lift is synced in player 1's game %(elevator %d+, 6 m from its point; the server has it at Casino Ring %(2%)%)") is not None,
   srv.line("is synced in player 1"))
ok("resort ring: player 1's game log says so too", g1.find("server: Grand Lift is synced in this game: the server's elevator") is not None)
ok("resort ring: the other lifts (300 m+ away) are not adopted", srv.lift_of(BYKEY["spoke"]["engine"]) is None)
ok("resort ring: the shell without floors is skipped by the game", g1.find("1 lift%(s%) around without a cabin loaded yet") is not None)

# ================================================================================================ 4. a second game on the Sky Deck
g2 = Game(srv, 2)
games.append(g2)
srv.place(2, *SKY)
run(6000)
ok("two games: player 2 on the Sky Deck gets the Grand Lift's state (224.9 m from its point)", srv.visible(2, eg["id"]))
ok("two games: the server logs it synced in player 2's game too",
   srv.find("lifts: Grand Lift is synced in player 2's game") is not None and srv.find("lifts: North Lift is synced in player 2's game") is not None)

# player 2 walks to the Grand Lift's Sky Deck landing and calls it; player 1 rides it up from the Resort Ring
srv.place(2, *landing(GRAND, SKYPORT))
run(2000)
m0 = srv.nlogs()
st = g2.press(GRAND, SKYPORT)
ok("trip: a press in player 2's game is a request the server accepts", st == "Accepted", st)
run(500)
ok("trip: the server logs the trip with who stands where",
   srv.find("lifts: Grand Lift trip #1: Casino Ring %(2%) %-> Sky Port %- Sky Deck %(6%) %[Sky Port %- Sky Deck: at the landing player 2%]", m0) is not None,
   srv.line("trip #1:", m0))
moving = srv.lift_of(GRAND["engine"])
ok("trip: both games are told the same trip", moving["phase"] == "moving" and srv.visible(1, moving["id"]) and srv.visible(2, moving["id"]))
run(30000)
arrived = srv.line("lifts: Grand Lift trip #1: at Sky Port %- Sky Deck %(6%) after", m0)
ok("trip: it arrives when player 2's game says so (native time, well under the 60 s limit)",
   arrived is not None and "60 s limit" not in arrived, arrived)
ok("trip: both games show the lift at the Sky Deck", g1.native[GRAND["engine"]] == SKYPORT and g2.native[GRAND["engine"]] == SKYPORT,
   (g1.native[GRAND["engine"]], g2.native[GRAND["engine"]]))
ok("trip: the floor is kept", KV.get("lift.grand.floor") == SKYPORT, KV.get("lift.grand.floor"))

# ================================================================================================ 5. the Palace Cinema
# both ride down to the cinema (player 2 sends it), stay synced on the way (275 m), walk into the cinema, come back
m0 = srv.nlogs()
srv.place(1, *landing(GRAND, SKYPORT, off=1.0))
srv.place(2, *landing(GRAND, SKYPORT, off=1.5))
run(1000)
ok("cinema: a press from inside the cabin is accepted", g2.press(GRAND, CINEMA) == "Accepted")
run(1000)
for y in range(0, 30):
    z = 15416.0 - (15416.0 - 14918.0) * (y + 1) / 30
    srv.place(1, GRAND["x"], GRAND["y"] - 1.0, z)
    srv.place(2, GRAND["x"], GRAND["y"] - 1.5, z)
    run(900)
run(3000)
gid = srv.lift_of(GRAND["engine"])["id"]
ok("cinema: the riders kept the lift all the way down (274 m from the first point)", srv.visible(1, gid) and srv.visible(2, gid))
ok("cinema: it arrived on player 2's word, not the server's limit",
   (lambda l: l is not None and "60 s limit" not in l)(srv.line("lifts: Grand Lift trip #2: at Palace Cinema %- Penthouses %(1%) after", m0)),
   srv.line("trip #2: at", m0))
ok("cinema: the point did not move during the trip", srv.find("lifts: Grand Lift: point moved", m0) is not None
   and srv.find("lifts: Grand Lift: point moved", m0) > srv.find("lifts: Grand Lift trip #2: at Palace Cinema %- Penthouses", m0))
first = srv.line("lifts: Grand Lift: point moved", m0)
ok("cinema: riders arriving at the cinema's landing move its point to the cinema end at once",
   first is not None and "from the Sky Deck end to the Palace Cinema end (z 15130.0) -- player 1, 2 near the Palace Cinema end" in first
   and "at Palace Cinema - Penthouses (1) [move 1]" in first, first)
srv.place(1, *CINEMA_IN)
srv.place(2, *CINEMA_IN)
run(4000)
gid = srv.lift_of(GRAND["engine"])["id"]
ok("cinema: inside the cinema both games lose the lift's state", not srv.visible(1, gid) and not srv.visible(2, gid))
run(40000)
rest = srv.line("lifts: Grand Lift: point moved from the Palace Cinema end to the Sky Deck end", m0)
ok("cinema: with both inside the cinema for 30 s it rests at the Sky Deck end", rest is not None and "nobody near either end for 30 s" in rest, rest)
m1 = srv.nlogs()
srv.place(1, *CINEMA_BRIDGE)
srv.place(2, *CINEMA_BRIDGE)
run(3000)
moved = srv.line("lifts: Grand Lift: point moved from the Sky Deck end to the Palace Cinema end", m1)
ok("cinema: coming back towards the landing moves its point to the cinema end", moved is not None
   and "player 1, 2 near the Palace Cinema end" in moved and "at Palace Cinema - Penthouses (1)" in moved, moved)
eg2 = srv.lift_of(GRAND["engine"])
ok("cinema: re-adopted at z 15130 at the same floor", eg2 and abs(eg2["z"] - 15130.0) < 0.01 and eg2["activeFloor"] == CINEMA, eg2)
srv.place(1, *landing(GRAND, CINEMA))
srv.place(2, *landing(GRAND, CINEMA, off=4.0))
run(3000)
ok("cinema: at the landing both games have the lift again", srv.visible(1, eg2["id"]) and srv.visible(2, eg2["id"]))
m2 = srv.nlogs()
ok("cinema: a press at the cinema's landing is accepted", g1.press(GRAND, GARDEN) == "Accepted")
srv.place(1, GRAND["x"], GRAND["y"] - 1.0, 14918.0)
srv.place(2, GRAND["x"], GRAND["y"] - 1.5, 14918.0)
for y in range(0, 12):
    z = 14918.0 + (15250.0 - 14918.0) * (y + 1) / 12
    srv.place(1, GRAND["x"], GRAND["y"] - 1.0, z)
    srv.place(2, GRAND["x"], GRAND["y"] - 1.5, z)
    run(1000)
run(6000)
ok("cinema: the ride up to the Sky Garden stays synced and ends on the rider's word",
   (lambda l: l is not None and "60 s limit" not in l)(srv.line("lifts: Grand Lift trip #3: at Sky Garden %(5%) after", m2)),
   srv.line("trip #3", m2))

# ================================================================================================ 6. back to the first point
m3 = srv.nlogs()
srv.place(1, *landing(GRAND, GARDEN, off=40.0))      # off along the Sky Garden's bridge
srv.place(2, *landing(GRAND, GARDEN, off=40.0))
run(35000)
back = srv.line("lifts: Grand Lift: point moved from the Palace Cinema end to the Sky Deck end", m3)
ok("rest: nobody near either end for 30 s: back at the first point", back is not None and "nobody near either end" in back, back)

# a player at the Sky Deck landing pulls it up, even from the cinema end
srv.place(1, *CINEMA_BRIDGE)
run(12000)
ok("pull: a player coming back to the cinema moves it down again",
   srv.count("Grand Lift: point moved from the Sky Deck end to the Palace Cinema end", m3) == 1)
m4 = srv.nlogs()
srv.place(2, *landing(GRAND, SKYPORT))
run(12000)
both = srv.line("lifts: Grand Lift: players near the Palace Cinema end %(player 1%) and near the Sky Deck end %(player 2%)", m4)
ok("both ends: players at both ends: it stays where it is, and says so once", both is not None and srv.find("Grand Lift: point moved", m4) is None
   and srv.count("Grand Lift: players near the Palace Cinema end", m4) == 1, both)
srv.place(1, *CINEMA_IN)
run(12000)
ok("both ends: when the cinema end is free it goes to the player at the top",
   srv.find("point moved from the Palace Cinema end to the Sky Deck end %(z 15192%.0%) %-%- player 2 near the Sky Deck end", m4) is not None,
   srv.line("point moved", m4))

# ================================================================================================ 7. a game that never gets the state
m5 = srv.nlogs()
g3 = Game(srv, 3)
games.append(g3)
srv.place(3, *landing(NORTH, 2, off=-6.0))       # the Grand Hotel's North Lift landing (r30: the third, under the opera's)
srv.lua.execute("FAKE.deaf[3] = true")       # player 3's game never receives a state
run(15000)
ok("missing: a game within reach that never gets a lift's state is logged",
   srv.find("lifts: North Lift: player 3's game has not received the lift's state %d+ s after it came within %d+ m of its point", m5) is not None,
   srv.line("player 3's game has not received", m5))
ok("missing: and told in that game's log", g3.find("server: North Lift: this game has not received the server's lift") is not None)

# ================================================================================================ 8. refused reports
m6 = srv.nlogs()
g4 = Game(srv, 4)
games.append(g4)
srv.place(4, *landing(GRAND, RESORT), bucket=7712)    # in a hotel room's bucket
run(5000)
ok("refused: a game in another bucket is ignored, once", srv.count("player 4's game reports lifts from bucket 7712", m6) == 1)
srv.place(4, *landing(GRAND, RESORT), bucket=77)
# a report that names a lift 900 m away from the player
srv.lua.eval("""function() H.deliver('crystal_palace:lifts:seen', 4, { v = 1, lifts = { { e = '0x00C0FFEE000000A3', x = -14994.335,
  y = 10067.287 - 600, z = 15042.02, f = 2, a = 0, m = false } } }) end""")()
run(1000)
ok("refused: a lift far from the player is ignored", srv.find("player 4's game reports a lift %d+ m from where the server has the player", m6) is not None)
# a lift no one configured
srv.lua.eval("""function() H.deliver('crystal_palace:lifts:seen', 4, { v = 1, lifts = { { e = '0x00C0FFEE000000F2', x = -14980.0,
  y = 10494.0, z = 15192.0, f = 3, a = 0, m = false } } }) end""")()
run(1000)
ok("refused: a lift that is none of the station's is logged and left alone",
   srv.find("player 4's game sees a lift 0x00C0FFEE000000F2 at %-14980%.00 10494%.00 15192%.00 %(3 floors%) that is none", m6) is not None
   and srv.lift_of("0x00C0FFEE000000F2") is None)
# a lift at a station lift's place with the wrong floor count
srv.lua.eval("""function() H.deliver('crystal_palace:lifts:seen', 4, { v = 1, lifts = { { e = '0x00C0FFEE000000F3', x = %r,
  y = %r, z = %r, f = 3, a = 0, m = false } } }) end""" % (GRAND["x"], GRAND["y"], GRAND["floors"][0]))()
run(1000)
ok("refused: the right place with the wrong floor count is not adopted",
   srv.find("player 4's game sees 0x00C0FFEE000000F3 at the Grand Lift's place with 3 floors, not 8: not adopted", m6) is not None
   and srv.lift_of("0x00C0FFEE000000F3") is None, srv.line("0x00C0FFEE000000F3", m6))
# malformed entries are dropped without an error
srv.lua.eval("""function() H.deliver('crystal_palace:lifts:seen', 4, { v = 1, lifts = { { e = 'nope' }, 7, { e = '0x123' },
  { e = '0x00C0FFEE000000A1', x = 0/0, y = 1, z = 2, f = 4, a = 1 } }, states = { 'x', { id = 'y' } } }) end""")()
run(1000)
ok("refused: malformed entries are dropped without errors", srv.lua.eval("H.errors") is None and srv.find("a report from player 4 failed", m6) is None)

# ================================================================================================ 9. /cp_lifts
m7 = srv.nlogs()
srv.command(0)
run(200)
ok("cp_lifts: the status names each lift (5 adopted: r28c's West Lift with them; the spoke lift and the ring elevator "
   "from the cinema; 30 waiting: the north spokes' 3, r36's 27 nobody has been near)",
   srv.count("lifts: .-: elevator %d+, 0x", m7) == 5 and srv.count("not adopted %-%- waiting for a game on the station to see it", m7) == 30
   and srv.find("lifts: 5 of 35 adopted;", m7) is not None, srv.line("of 35 adopted", m7))
wl = srv.line("lifts: West Lift: elevator %d+", m7)
ok("cp_lifts: the West Lift's line: learned from player 1's game, idle at the Sky Deck, its point moved with the players",
   wl and "from player 1's game" in wl and "idle at Sky Port - Sky Deck (5)" in wl and "moved 6 time(s)" in wl, wl)
gl = srv.line("lifts: Grand Lift: elevator %d+", m7)
ok("cp_lifts: the Grand Lift's line has its source, point, trips and last trip",
   gl and "from player 1's game" in gl and "point the Sky Deck end (z 15192.0)" in gl and "3 trip(s)" in gl and "moved 6 time(s)" in gl
   and "last Palace Cinema - Penthouses (1) -> Sky Garden (5)" in gl and "synced now in player 2" in gl, gl)
srv.command(0, "call", "grand", str(DOME))
run(500)
ok("cp_lifts call: sent on the server's clock", srv.find("cp_lifts: Grand Lift sent to Head Admin Dome %(7%)", m7) is not None,
   srv.line("cp_lifts: Grand", m7))
run(40000)
ok("cp_lifts call: the trip is logged as sent from the server and ends on its clock",
   srv.find("lifts: Grand Lift trip #4: Sky Garden %(5%) %-> Head Admin Dome %(7%) %(sent by /cp_lifts by the console%)", m7) is not None
   and srv.find("lifts: Grand Lift trip #%d+: at Head Admin Dome %(7%) after .- %(sent from the server", m7) is not None,
   srv.line("trip #", m7))
# r28c: the West Lift sent down to the cinema from the console, and back up
srv.command(0, "call", "west", "0")
run(60000)
ok("cp_lifts call: the West Lift goes from the Sky Deck to the cinema (498 m, on the server's clock) and says so",
   srv.find("cp_lifts: West Lift sent to Palace Cinema %- Penthouses %(0%)", m7) is not None
   and srv.find("lifts: West Lift trip #1: Sky Port %- Sky Deck %(5%) %-> Palace Cinema %- Penthouses %(0%) %(sent by /cp_lifts by the console%)", m7) is not None
   and srv.find("lifts: West Lift trip #1: at Palace Cinema %- Penthouses %(0%) after", m7) is not None,
   srv.line("West Lift trip", m7))
srv.command(0, "call", "west", "5")
run(60000)
ok("cp_lifts call: and back up to the Sky Deck", srv.find("lifts: West Lift trip #2: at Sky Port %- Sky Deck %(5%) after", m7) is not None,
   srv.line("West Lift trip #2", m7))
srv.command(0, "call", "grand", "9")
srv.command(0, "call", "nowhere", "1")
srv.command(0, "call", "north_spoke_1", "1")
run(500)
ok("cp_lifts call: wrong floor, unknown lift, lift not adopted: refused with a reason",
   srv.find("cp_lifts: Grand Lift has floors 0%.%.7", m7) is not None and srv.find("cp_lifts: usage: /cp_lifts call", m7) is not None
   and srv.find("cp_lifts: North spoke lift 1 is not adopted yet", m7) is not None)

# ================================================================================================ 10. restart: adopted at once
m8 = srv.nlogs()
old_ids = (srv.lift_of(GRAND["engine"])["id"], srv.lift_of(NORTH["engine"])["id"])
srv = new_server()
srv.place(1, *landing(GRAND, GARDEN, off=40.0))
srv.place(2, *landing(GRAND, SKYPORT))
srv.place(3, *landing(NORTH, 2, off=-6.0))
srv.place(4, *landing(GRAND, RESORT))
srv.start()
run(500)
eg3, en3 = srv.lift_of(GRAND["engine"]), srv.lift_of(NORTH["engine"])
ok("restart: both lifts adopted at start from the kept hashes, at the kept floors (players on the station)",
   eg3 and en3 and eg3["activeFloor"] == DOME and en3["activeFloor"] == NORTH["start"]
   and srv.find("lifts: Grand Lift adopted as elevator %d+: 0x00C0FFEE000000A0 from the last run %(learned from player 1%)") is not None
   and srv.find("lifts: 5 of 35 lifts adopted at start %(players on the station: kept floors%)") is not None,
   (eg3, en3, srv.line("adopted at start")))
run(6000)
ok("restart: games show them synced again", srv.find("lifts: Grand Lift is synced in player 2's game") is not None)
ok("restart: the West Lift adopted at start from its kept hash, synced again",
   srv.find("lifts: West Lift adopted as elevator %%d+: %s from the last run %%(learned from player 1%%)" % WEST["engine"]) is not None
   and srv.find("lifts: West Lift is synced in player") is not None, srv.line("West Lift adopted"))

# ================================================================================================ 11. a stale hash is replaced
KV["lift.north.engine"] = "0x00C0FFEE0000DEAD"       # as if the world had changed since the last run
games[:] = [g for g in games if g.pid != 3]
srv.drop(3)
srv = new_server()
srv.place(1, *landing(NORTH, 0, off=-6.0))
srv.start()
run(300)
ok("stale: the kept (stale) hash is adopted at start", srv.lift_of("0x00C0FFEE0000DEAD") is not None)
run(30000)
rep = srv.line("lifts: North Lift: no game has shown 0x00C0FFEE0000DEAD synced since it was adopted")
ok("stale: games keep seeing the real lift there: it is adopted instead, and kept",
   rep is not None and srv.lift_of(NORTH["engine"]) is not None and srv.lift_of("0x00C0FFEE0000DEAD") is None
   and KV.get("lift.north.engine") == NORTH["engine"], rep)
ok("stale: the first sighting was logged as 'watching'", srv.find("sees the lift at its place as 0x00C0FFEE000000A1, while the server adopted 0x00C0FFEE0000DEAD %-%- watching") is not None)
run(5000)
ok("stale: the real one shows synced", srv.find("lifts: North Lift is synced in player 1's game") is not None)

# ================================================================================================ 12. held by another resource
m9 = srv.nlogs()
srv.command(0, "forget", "spoke")
run(200)
srv.lua.execute("FAKE.owner = 'open77_elevators'")
srv.lua.eval("function(e) return FAKE.adopt({ engineEntity = e, position = { x = %r, y = %r, z = %r }, bucket = 77, floorCount = 2 }) end"
             % (BYKEY["spoke"]["x"], BYKEY["spoke"]["y"], BYKEY["spoke"]["floors"][0]))(BYKEY["spoke"]["engine"])
srv.lua.execute("FAKE.owner = nil")
srv.place(1, *landing(BYKEY["spoke"], 0, off=-5.0))
run(5000)
ok("other owner: a lift another resource adopted is left to it, and logged with what that point reaches",
   srv.find("lifts: Spoke lift %(0x00C0FFEE000000A2%) is already adopted by the resource open77_elevators", m9) is not None,
   srv.line("already adopted by", m9))

# ================================================================================================ 13. forget, released by the server
m10 = srv.nlogs()
srv.command(0, "forget", "north")
run(300)
ok("forget: drops the hash and releases the elevator", KV.get("lift.north.engine") is None and srv.lift_of(NORTH["engine"]) is None
   and srv.find("cp_lifts: North Lift: forgot its hash and released elevator %d+", m10) is not None)
srv.place(1, *landing(NORTH, 0, off=-6.0))
run(5000)
ok("forget: the next game report adopts it again", srv.lift_of(NORTH["engine"]) is not None and KV.get("lift.north.engine") == NORTH["engine"])
eid = srv.lift_of(NORTH["engine"])["id"]
srv.lua.eval("function(id) FAKE.remove(id) end")(eid)
run(500)
ok("released: a release this resource did not ask for is logged", srv.find("lifts: North Lift %(elevator %d+%) was released by the server", m10) is not None)
run(4000)
ok("released: and adopted again", srv.lift_of(NORTH["engine"]) is not None and srv.lift_of(NORTH["engine"])["id"] != eid)

# ================================================================================================ 13b. the opera end (r30)
# player 1 still stands by the North Lift's new first landing, the Holo Opera House's (14950, on the Opera bridge): the
# North Lift sits at its opera end (z 15150) and that game has it; the Grand Lift and the West Lift, side by side with it
# (their cinema ends' players: 14895..14940), are not held down by the opera's crowd -- they rest at the Sky Deck end
run(3000)
en6 = srv.lift_of(NORTH["engine"])
ok("opera: a player on the Opera bridge has the North Lift, its point at the opera end (z 15150)",
   en6 is not None and abs(en6["z"] - 15150.0) < 0.01 and srv.visible(1, en6["id"]), (en6, srv.line("North Lift adopted", m10)))
eg6, ew6 = srv.lift_of(GRAND["engine"]), srv.lift_of(WEST["engine"])
ok("opera: ...which does not hold the Grand Lift or the West Lift at their cinema ends: both rest at the Sky Deck end (z 15192)",
   eg6 is not None and ew6 is not None and abs(eg6["z"] - 15192.0) < 0.01 and abs(ew6["z"] - 15192.0) < 0.01,
   (eg6 and eg6["z"], ew6 and ew6["z"], srv.line("Grand Lift: point moved", m10)))

# ================================================================================================ 14. a game without the lift loaded
m11 = srv.nlogs()
BYKEY["ring"]["absent"] = True
srv.place(1, *landing(BYKEY["ring"], 0, off=-5.0))
run(16000)
ok("noobject: a game that has the state but no lift with that hash loaded is logged with the way out",
   srv.find("lifts: Ring elevator: player 1's game got the server's elevator %d+ %(0x00C0FFEE000000A3%) %d+ s ago but has no lift with that hash loaded", m11) is not None,
   srv.line("has no lift with that hash", m11))
BYKEY["ring"]["absent"] = False

# ================================================================================================ 14b. the maintenance level (r18)
# The Grand Lift's eighth stop, 10 m under the cinema's: from the cinema end (z 15130) the maintenance level is in reach
# (222 m), so a game there gets the lift, riders keep it from the cinema and on up to the Sky Garden. From the top end
# (z 15192) it is 284 m away: a ride from the Sky Deck straight down leaves Open77's 275 m for its last 9 m -- that game
# finishes the ride on its own -- and once the riders stand at the bottom the point comes down and they have the lift again.
m12 = srv.nlogs()
gid0 = srv.lift_of(GRAND["engine"])["id"]
srv.place(1, *landing(GRAND, CINEMA))
run(15000)
eg5 = srv.lift_of(GRAND["engine"])
ok("maintenance: a player at the cinema's landing brings the Grand Lift's point down to the cinema end (z 15130)",
   eg5 is not None and abs(eg5["z"] - 15130.0) < 0.01 and srv.visible(1, eg5["id"]), (eg5, srv.line("point moved", m12)))
ok("maintenance: ...which is logged with who pulled it", srv.find("lifts: Grand Lift: point moved from the Sky Deck end to the Palace "
   "Cinema end %(z 15130%.0%) %-%- player 1 near the Palace Cinema end", m12) is not None, srv.line("point moved", m12))
st5 = g1.press(GRAND, CINEMA)
run(40000)
ok("maintenance: called to the cinema from the landing", st5 == "Accepted" and srv.lift_of(GRAND["engine"])["activeFloor"] == CINEMA,
   (st5, srv.lift_of(GRAND["engine"])))
m13 = srv.nlogs()
srv.place(1, GRAND["x"], GRAND["y"] - 1.0, 14918.0)          # into the cabin
run(1000)
st6 = g1.press(GRAND, MAINT)
for z_ in (14915.5, 14913.0, 14910.5, 14908.0):
    srv.place(1, GRAND["x"], GRAND["y"] - 1.0, z_)
    run(600)
run(3000)
gid = srv.lift_of(GRAND["engine"])["id"]
arr = srv.line("lifts: Grand Lift trip #%d+: at Maintenance %(staff only%) %(0%) after", m13)
ok("maintenance: the ride down to the maintenance level is a server trip and ends on the rider's word",
   st6 == "Accepted" and arr is not None and "60 s limit" not in arr, (st6, arr))
ok("maintenance: the rider kept the lift all the way (222 m from the point)", srv.visible(1, gid))
srv.place(1, -15011.0, 10464.5, 14908.0)                     # the server room's far corner: 225.3 m from the point
run(3000)
ok("maintenance: across the level, in the server room's far corner, the game keeps the lift (225 m, under 275)", srv.visible(1, gid))
g5 = Game(srv, 5)
games.append(g5)
srv.place(5, GRAND["x"] - 1.32, GRAND["y"] - 6.0, 14908.0)   # straight into the lift lobby, as a teleport would
run(6000)
ok("maintenance: a game that arrives in the lift lobby gets the lift's state (222 m from the point)", srv.visible(5, gid) and
   srv.find("lifts: Grand Lift is synced in player 5's game", m12) is not None, srv.line("synced in player 5", m12))
m14 = srv.nlogs()
srv.place(1, GRAND["x"], GRAND["y"] - 1.0, 14908.0)
srv.place(5, GRAND["x"], GRAND["y"] - 1.5, 14908.0)
run(1000)
st7 = g5.press(GRAND, GARDEN)
for k_ in range(12):
    z_ = 14908.0 + (15250.0 - 14908.0) * (k_ + 1) / 12.0
    srv.place(1, GRAND["x"], GRAND["y"] - 1.0, z_)
    srv.place(5, GRAND["x"], GRAND["y"] - 1.5, z_)
    run(1000)
    if not (srv.visible(1, gid) and srv.visible(5, gid)):
        break
run(9000)
up = srv.line("lifts: Grand Lift trip #%d+: at Sky Garden %(5%) after", m14)
ok("maintenance: the ride up to the Sky Garden stays synced in both games and ends on the rider's word",
   st7 == "Accepted" and up is not None and "60 s limit" not in up and srv.visible(1, gid) and srv.visible(5, gid), (st7, up))
# from the top end straight down
m15 = srv.nlogs()
srv.place(1, *landing(GRAND, SKYPORT, off=1.0))
srv.place(5, *landing(GRAND, SKYPORT, off=1.5))
run(15000)
eg6 = srv.lift_of(GRAND["engine"])
ok("maintenance: players at the Sky Deck landing bring the point back up (z 15192)", eg6 is not None and abs(eg6["z"] - 15192.0) < 0.01,
   srv.line("point moved", m15))
g1.press(GRAND, SKYPORT)
run(30000)
gid = srv.lift_of(GRAND["engine"])["id"]
m16 = srv.nlogs()
st8 = g5.press(GRAND, MAINT)
lost_at = None
for k_ in range(25):
    z_ = 15416.0 - (15416.0 - 14908.0) * (k_ + 1) / 25.0
    srv.place(1, GRAND["x"], GRAND["y"] - 1.0, z_)
    srv.place(5, GRAND["x"], GRAND["y"] - 1.5, z_)
    run(1000)
    if lost_at is None and not srv.visible(5, gid):
        lost_at = z_
ok("maintenance: from the top end, the riders keep the lift down to the cinema's level and lose it for the last metres "
   "(Open77's 275 m; their games finish the ride)", st8 == "Accepted" and lost_at is not None and lost_at < 14918.0, (st8, lost_at))
run(70000)
ended = srv.line("lifts: Grand Lift trip #%d+: at Maintenance %(staff only%) %(0%) after", m16)
back = srv.line("lifts: Grand Lift: point moved from the Sky Deck end to the Palace Cinema end", m16)
gidn = srv.lift_of(GRAND["engine"])["id"]
ok("maintenance: the trip still ends at the maintenance level, then the riders there pull the point down and both games "
   "have the lift again", ended is not None and back is not None and srv.visible(1, gidn) and srv.visible(5, gidn), (ended, back))
games[:] = [g for g in games if g.pid != 5]
srv.drop(5)

# ================================================================================================ 15. disconnects, errors
srv.drop(2)
run(3000)
ok("no task errors on the server", srv.lua.eval("H.errors") is None, srv.lua.eval("H.errors"))
ok("no task errors in the games", all(gm.lua.eval("H.errors") is None for gm in games))
ok("no check or report failures logged", srv.count("check failed") == 0 and srv.count("a report from player %d+ failed") == 0
   and srv.count("judging player") == 0)

# ------------------------------------------------------------------------------------------------ report
logs = OLD_LOGS + [str(x) for x in to_py(srv.lua.eval("H.logs"))]
with open(os.path.join(here, "lifts-e2e-server.log"), "w") as f:
    f.write("\n".join(logs) + "\n")
with open(os.path.join(here, "lifts-e2e-game1.log"), "w") as f:
    f.write("\n".join(g1.logs()) + "\n")
print("== lifts end to end (server + %d games)" % len(games))
failed = 0
for name, good, detail in results:
    if not good:
        failed += 1
    print("  %s  %s%s" % ("PASS" if good else "FAIL", name, "" if good or detail is None else "  -- " + str(detail)))
print("  (%d log lines in lifts-e2e-server.log, %d in lifts-e2e-game1.log)" % (len(logs), len(g1.logs())))
sys.exit(1 if failed else 0)
