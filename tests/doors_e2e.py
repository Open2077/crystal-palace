"""crystal_palace's slow doors end to end (r27b): the server (server/doors.lua with server/airlock.lua) and three players'
games (client/doors.lua), each in its own Lua state, on one clock, joined by the network events as Open77 carries them.

usage: doors_e2e.py <resource dir> [--echo] [--mutate NAME]

Each game holds its own copy of the Sky Port's two Cynosure airlock doors (D028 the Sky Deck's airlock, D712 the ship's
hatch) the way the owner's game showed them on 2026-11-19: a command starts a slide that takes 5.4 s (openingTime), the
door reads busy meanwhile and open or shut once at rest. The faults are the ones seen there or that would give "when 1
client open one it doesnt visually show for the other": a command the game takes and does nothing with, a door that stays
busy long after a command (twice in the owner's log), a change that never reaches a game, and a game whose hello comes
before the server knows its bucket (the owner's snapshot said "bucket nil").

  1. Player 1's game asks for D028's cycle; player 2's game takes the server's opening and does nothing with it: the
     server tells it again 3 s on and it opens; both games tell the server, whose line says shown in 2 of 2.
  2. The server shuts D028; player 2's door stays busy after each of five commands (the first, the server's three
     repeats, its own first retry): its own second retry shuts it; it tells the server, told again 2 times.
  3. Player 2 presses F at D712 (not an airlock: it asks the server to open it); player 1's game never gets that change:
     the server's repeat 3 s on reaches it and it opens; the hatch stays open 12 s (it was shut 5 s after opening in r27).
  4. Player 2 stands in D712's doorway (held open); player 3 joins 15 s on, its hello before the server knows its bucket:
     the server sends it the doors when it does, and its game shows D712 open; player 2 walks away, it shuts everywhere.
  5. A change older than the one a game has is ignored; at the end every game shows both doors as the server has them.
--mutate takes one fix away (no-resend, no-retry, no-first-seen, no-slow-hold): the test must then fail.
"""
import math
import os
import sys

from lupa.lua54 import LuaRuntime, lua_type

res = sys.argv[1]
echo = "--echo" in sys.argv
mutate = sys.argv[sys.argv.index("--mutate") + 1] if "--mutate" in sys.argv else None
here = os.path.dirname(os.path.abspath(__file__))
results = []
STEP = 50
clock = [0]


def ok(name, cond, detail=None):
    results.append((name, bool(cond), detail))


def runtime():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(open(os.path.join(here, "harness.lua")).read())
    if echo:
        lua.execute("H.echo = true")
    return lua


def source_of(path):
    text = open(path).read()
    # --mutate: one fix taken away (the test must then fail)
    if mutate == "no-resend" and path.endswith("server/doors.lua"):
        text = text.replace('local RESEND_MS = type(dcfg.resendMs) == "table" and dcfg.resendMs or { 3000, 7000, 12000 }',
                            'local RESEND_MS = {}')
    if mutate == "no-retry" and path.endswith("client/doors.lua"):
        text = text.replace("local FOLLOW_RETRIES = 3 ", "local FOLLOW_RETRIES = 0 ")
    if mutate == "no-first-seen" and path.endswith("server/doors.lua"):
        text = text.replace('snapshot(id, b, "first seen in the palace\'s bucket")', "-- (mutated away)")
    if mutate == "no-slow-hold" and path.endswith("server/doors.lua"):
        text = text.replace("or slowHold(id)\n", "or nil\n")
    return text


def load(lua, path, name):
    fn = lua.eval("function(s, n) local f, e = load(s, n) if not f then error(e) end return f() end")
    return fn(source_of(path), "@" + name)


def to_py(v):
    if lua_type(v) == "table":
        keys = list(v.keys())
        if keys and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
            return [to_py(v[k]) for k in range(1, len(keys) + 1)]
        return {k: to_py(v[k]) for k in keys}
    return v


# ------------------------------------------------------------------------------------------------ the server
class Server:
    def __init__(self):
        self.games = []
        self.drop = set()          # (player id, door id) -> the next change of that door to that game is lost
        self.lost = []
        lua = self.lua = runtime()
        lua.globals().py_to_game = self.to_game
        load(lua, os.path.join(res, "shared/station.lua"), "shared/station.lua")
        load(lua, os.path.join(res, "shared/config.lua"), "shared/config.lua")
        lua.execute("""
P = {}
NOTES = {}
POS_NO_BUCKET = {}
Open77 = {
  ready = { isReady = function(id) return P[id] ~= nil end },
  players = {
    position = function(id)
      local p = P[id]
      if not p then return nil end
      if POS_NO_BUCKET[id] then return { x = p.x, y = p.y, z = p.z } end
      return { x = p.x, y = p.y, z = p.z, bucket = p.bucket }
    end,
    positions = function()
      local out = {}
      for id, p in pairs(P) do out[id] = { x = p.x, y = p.y, z = p.z, bucket = (not POS_NO_BUCKET[id]) and p.bucket or nil } end
      return out
    end,
    get = function(id) local p = P[id] if not p then return nil end return { id = id, position = { x = p.x, y = p.y, z = p.z } } end,
    teleport = function() return nil, "not in this test" end,
  },
  routingBuckets = {
    getPlayer = function(id) return P[id] and P[id].bucket or nil end,
    setPlayer = function(id, b) if not P[id] then return false, "invalid_player" end P[id].bucket = b return true end,
  },
  notifications = { send = function(id, n) NOTES[#NOTES + 1] = n.message return 1 end },
  acl = { isAllowed = function() return false end },
  environment = { setTime = function() return nil, "environment_unavailable" end },
  effects = { create = function(def) FXN = (FXN or 5000) + 1 return tostring(FXN) end },
}
function TriggerClientEvent(name, target, payload)
  table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
  py_to_game(name, target, payload)
  return true
end
""")
        for s in ("server/main.lua", "server/hotel.lua", "server/doors.lua", "server/airlock.lua"):
            load(lua, os.path.join(res, s), s)
        self.H = lua.eval("H")
        self.bucket = lua.eval("CrystalPalace.config.bucket")

    def to_game(self, name, target, payload):
        data = to_py(payload)
        if name == "crystal_palace:doors:set" and isinstance(data, dict) and not data.get("snapshot"):
            for door in list((data.get("doors") or {}).keys()):
                if (target, door) in self.drop:
                    self.drop.discard((target, door))
                    self.lost.append((self.H.now, target, door, data))
                    return
        for gm in self.games:
            if gm.pid == target:
                gm.lua.eval("function(n, p) H.deliver(n, nil, p) end")(name, gm.lua.table_from(data, recursive=True))

    def place(self, pid, x, y, z, bucket=None):
        self.lua.eval("function(id, x, y, z, b) P[id] = { x = x, y = y, z = z, bucket = b } end")(
            pid, x, y, z, self.bucket if bucket is None else bucket)

    def no_bucket(self, pid, yes):
        self.lua.eval("function(id, v) POS_NO_BUCKET[id] = v or nil end")(pid, yes)

    def logs(self):
        return [str(x) for x in to_py(self.lua.eval("H.logs")) or []]

    def nlogs(self):
        return int(self.lua.eval("#H.logs"))


# ------------------------------------------------------------------------------------------------ a player's game
GAME_PRELUDE = """
PLAYER = { x = 0, y = 0, z = 0 }
FAULT = {}
NAT = {}
CALLS = {}
OPENING_TIME = 5.4
local function tick(n)
  if n.busy and H.now >= n.endAt then n.busy = false n.open = n.target end
end
function DOOR_STATE(door)
  for _, n in pairs(NAT) do if n.door == door then tick(n) return n.open, n.busy end end
  return nil
end
Open77 = {
  time = { monotonic = function() return H.now / 1000 end },
  character = { position = function() return PLAYER.x, PLAYER.y, PLAYER.z end },
  hud = { notify = function() return true end },
  doors = {
    available = function() return true end,
    near = function(r)
      local out = {}
      for _, n in pairs(NAT) do
        tick(n)
        local dx, dy, dz = n.position.x - PLAYER.x, n.position.y - PLAYER.y, n.position.z - PLAYER.z
        if math.sqrt(dx * dx + dy * dy + dz * dz) <= r then
          out[#out + 1] = { id = n.id, position = { x = n.position.x, y = n.position.y, z = n.position.z }, open = n.open,
                            locked = n.locked, busy = n.busy, doorType = 1 }
        end
      end
      table.sort(out, function(a, b) return a.id < b.id end)
      return out
    end,
    state = function(id)
      local n = NAT[id]
      if not n then return nil, "door_not_streamed" end
      tick(n)
      return { id = n.id, open = n.open, busy = n.busy, locked = n.locked, sealed = false, openingTime = OPENING_TIME,
               openingSpeed = 0.2, doorType = 1, automaticClose = false }
    end,
    setOpen = function(id, open, force)
      local n = NAT[id]
      if not n then return false, "unknown_door" end
      tick(n)
      local want = open == true
      CALLS[#CALLS + 1] = { at = H.now, door = n.door, open = want }
      local f = FAULT[n.door]
      if f and (f.ignore or 0) > 0 then f.ignore = f.ignore - 1 return true end   -- taken, and nothing done with it
      if f and (f.stuck or 0) > 0 then                                             -- busy long after the command
        f.stuck = f.stuck - 1
        n.busy, n.target, n.endAt = true, want, H.now + 60000
        return true
      end
      if n.open == want and not n.busy then return true end
      n.busy, n.target, n.endAt = true, want, H.now + math.floor(OPENING_TIME * 1000)
      return true
    end,
    setInteractionAllowed = function(id) if not NAT[id] then return false, "unknown_door" end return true end,
    setLocked = function(id, locked) local n = NAT[id] if not n then return false, "unknown_door" end n.locked = locked == true return true end,
    aimed = function() return nil, "nothing" end,
  },
}
function TriggerServerEvent(name, payload) return py_send(name, payload) end
"""


class Game:
    def __init__(self, server, pid, doors):
        self.server, self.pid = server, pid
        self.lua = runtime()
        self.lua.globals().py_send = self.send
        self.lua.eval("function(t) H.now = t end")(clock[0])
        load(self.lua, os.path.join(res, "shared/station.lua"), "shared/station.lua")
        self.lua.execute(GAME_PRELUDE)
        k = 0
        for d in doors:
            k += 1
            self.lua.eval("function(id, door, x, y, z) NAT[id] = { id = id, door = door, position = { x = x, y = y, z = z },"
                          " open = false, busy = false, locked = false, endAt = 0 } end")(
                "0x%016X" % (0xA1C0000 + k), d["id"], d["x"] + 0.01, d["y"] - 0.01, d["z"])
        load(self.lua, os.path.join(res, "client/doors.lua"), "client/doors.lua")
        self.H = self.lua.eval("H")
        server.games.append(self)

    def send(self, name, payload):
        data = to_py(payload)
        self.server.lua.eval("function(n, from, p) H.deliver(n, from, p) end")(
            name, self.pid, self.server.lua.table_from(data, recursive=True) if isinstance(data, (dict, list)) else data)
        return True

    def place(self, x, y, z):
        self.lua.eval("function(x, y, z) PLAYER.x, PLAYER.y, PLAYER.z = x, y, z end")(x, y, z)
        self.server.place(self.pid, x, y, z)

    def fault(self, door, **kw):
        self.lua.eval("function(d) FAULT[d] = FAULT[d] or {} end")(door)
        for k, v in kw.items():
            self.lua.eval("function(d, k, v) FAULT[d][k] = v end")(door, k, v)

    def door(self, door):
        r = self.lua.eval("function(d) local o, b = DOOR_STATE(d) return o, b end")(door)
        return r

    def key(self):
        self.lua.eval("function() CrystalPalace.stationDoorKey() end")()

    def logs(self):
        return [str(x) for x in to_py(self.lua.eval("H.logs")) or []]

    def deliver(self, name, payload):
        self.lua.eval("function(n, p) H.deliver(n, nil, p) end")(name, self.lua.table_from(payload, recursive=True))


def run_until(ms, games, server):
    while clock[0] < ms:
        clock[0] += STEP
        server.H.run(clock[0])
        for g in games:
            g.H.run(clock[0])
        server.H.run(clock[0])


def first(lines, needle, start=0):
    for i in range(start, len(lines)):
        if needle in lines[i]:
            return i
    return None


def count(lines, needle, start=0):
    return sum(1 for i in range(start, len(lines)) if needle in lines[i])


# ------------------------------------------------------------------------------------------------ the run
srv = Server()
layout_doors = to_py(srv.lua.eval("CrystalPalace.layout.doors"))
DOORS = [d for d in layout_doors if d["id"] in ("D028", "D712")]
D028 = next(d for d in DOORS if d["id"] == "D028")
D712 = next(d for d in DOORS if d["id"] == "D712")
ok("the station list has D028 and D712, and the config makes both slow doors",
   len(DOORS) == 2 and srv.lua.eval("CrystalPalace.config.doors.slow.D028 == true and CrystalPalace.config.doors.slow.D712 == true"))
g1 = Game(srv, 1, DOORS)
g2 = Game(srv, 2, DOORS)
games = [g1, g2]
cx, cy, z = D028.get("cx", D028["x"]), D028.get("cy", D028["y"]), D028["z"]
# player 1 on the gangway (D028's front, the arrivals' side), player 2 on the deck; player 1's hello before its bucket
srv.no_bucket(1, True)
g1.place(cx, cy - 1.5, z + 0.05)
g2.place(cx + 0.3, cy + 3.1, z + 0.05)
run_until(2200, games, srv)
srv.no_bucket(1, False)
run_until(3000, games, srv)
L1, SL = g1.logs(), srv.logs()
ok("start: the server names the slow doors and how they are followed",
   first(SL, "doors: slow doors (r27b): D028, D712, D713, D714, D715, D716 -- each change told again at 3, 7, 12 s") is not None,
   next((l for l in SL if "slow doors (r27b)" in l), None))
ok("hello before the server knew the bucket: said so, and the doors sent when it did (first seen)",
   first(SL, "doors: player 1's game:") is not None and first(SL, "its bucket is not known yet") is not None
   and first(SL, "doors: player 1 (first seen in the palace's bucket): bucket %d" % srv.bucket) is not None
   and first(L1, "the server's doors (first seen in the palace's bucket): bucket %d" % srv.bucket) is not None,
   [l for l in SL if "player 1" in l][:4])
ok("each game's snapshot names the slow doors", first(L1, "slow doors (followed until at rest, the server told): D028, D712") is not None
   and first(g2.logs(), "slow doors (followed until at rest, the server told): D028, D712") is not None)

# 1. the cycle: player 2's game takes the opening and does nothing with it
g2.fault("D028", ignore=1)
m = srv.nlogs()
m2 = len(g2.logs())
t_ask = clock[0]
g1.key()
run_until(t_ask + 4000, games, srv)
SL = srv.logs()
i_open = first(SL, "doors: D028 sky deck gate OPEN in bucket", m - 1)
t_open = clock[0]
while i_open is None and clock[0] < t_ask + 15000:
    run_until(clock[0] + STEP, games, srv)
    SL = srv.logs()
    i_open = first(SL, "doors: D028 sky deck gate OPEN in bucket", m - 1)
    t_open = clock[0]
run_until(t_open + 10000, games, srv)
SL, L1, L2 = srv.logs(), g1.logs(), g2.logs()
i_open = first(SL, "doors: D028 sky deck gate OPEN in bucket", m - 1)
ok("1: F at D028 in player 1's game asks for a cycle and the server opens it for both games (rev 1)",
   first(L1, "doors: F at D028 sky deck gate") is not None and i_open is not None and "sent to 2 game(s): player 1, 2" in SL[i_open]
   and "(rev 1; a slow door: followed)" in SL[i_open], SL[i_open] if i_open is not None else None)
ok("1: player 2's game took the opening and did nothing: 1.5 s on it sees the door never started moving and shows it again",
   first(L2, "doors: D028 sky deck gate: did not start moving 1.", m2) is not None
   and first(L2, "s after this game opened it (still shut) -- shown again", m2) is not None
   and count(L2, "D028 sky deck gate opened in 7000 ms", m2) == 0
   and first(L2, "doors: D028 sky deck gate opened (the server has it open)", m2) is not None,
   [l for l in L2[m2:] if "D028" in l][:6])
ok("1: the server tells the games that have not shown it yet again 3 s on (both still sliding)",
   first(SL, "doors: D028 sky deck gate open (rev 1) told again (1 of 3, 3.0 s on) to 2 game(s) within 80 m that have not shown "
             "it yet: player 1, 2", m - 1) is not None, [l for l in SL[m - 1:] if "told again" in l][:3])
s1 = first(SL, "doors: player 1's game shows D028 sky deck gate open (rev 1): open in", m - 1)
s2 = first(SL, "doors: player 2's game shows D028 sky deck gate open (rev 1): open in", m - 1)
ok("1: both games tell the server it came to rest open", s1 is not None and s2 is not None, (SL[s1] if s1 else None, SL[s2] if s2 else None))
o1, b1 = g1.door("D028")
o2, b2 = g2.door("D028")
ok("1: D028 is open in both games 10 s after the server opened it", o1 is True and o2 is True and not b1 and not b2, (o1, b1, o2, b2))

# 2. the close: player 2's door stays busy after its first two commands (the owner's door, twice, after a shut)
g2.fault("D028", stuck=2)
m = srv.nlogs()
m2 = len(g2.logs())
t_close_wait = clock[0]
run_until(t_close_wait + 50000, games, srv)
SL, L2 = srv.logs(), g2.logs()
ok("1: the server's line for the opening: shown in 2 of 2 games", first(SL, "doors: D028 sky deck gate open (rev 1), 16 s on: shown in 2 of 2 game(s)") is not None,
   next((l for l in SL if "(rev 1), 16 s on" in l), None))
i_shut = first(SL, "doors: D028 sky deck gate closed in bucket", m - 1)
ok("2: the server shuts D028 after its hold (the doorway clear), rev 2, to both games",
   i_shut is not None and "sent to 2 game(s): player 1, 2" in SL[i_shut] and "(rev 2; a slow door: followed)" in SL[i_shut],
   SL[i_shut] if i_shut is not None else None)
ok("2: the server told player 2's game again (it had not shown it)",
   count(SL, "doors: D028 sky deck gate shut (rev 2) told again", m - 1) >= 2, [l for l in SL[m - 1:] if "told again" in l])
ok("2: player 2's game told its door again by itself (still moving well past its time) and that shut it",
   first(L2, "doors: D028 sky deck gate: still moving", m2) is not None and first(L2, "-- told again (1 of 3)", m2) is not None
   and first(L2, "doors: D028 sky deck gate: at rest shut here", m2) is not None,
   [l for l in L2[m2:] if "D028" in l and ("told again" in l or "at rest" in l or "still moving" in l)][:6])
ok("2: player 2's game tells the server: shut, told again by itself",
   first(SL, "doors: player 2's game shows D028 sky deck gate shut (rev 2): shut in", m - 1) is not None
   and first(SL, "time(s) by itself", m - 1) is not None,
   [l for l in SL[m - 1:] if "player 2's game" in l])
o1, b1 = g1.door("D028")
o2, b2 = g2.door("D028")
ok("2: D028 is shut in both games", o1 is False and o2 is False and not b1 and not b2, (o1, b1, o2, b2))

# 3. the hatch: player 2 presses F at D712, player 1's game never gets that change
hx, hy, hz = D712.get("cx", D712["x"]), D712.get("cy", D712["y"]), D712["z"]
g1.place(hx + 0.4, hy + 3.0, hz + 0.05)
g2.place(hx, hy + 1.2, hz + 0.05)
run_until(clock[0] + 2000, games, srv)
srv.drop.add((1, "D712"))
m = srv.nlogs()
m1 = len(g1.logs())
t_f = clock[0]
g2.key()
run_until(t_f + 1500, games, srv)
g2.place(hx, hy + 2.6, hz + 0.05)            # out of the doorway: only the hold keeps it open now
run_until(t_f + 6500, games, srv)
SL = srv.logs()
i_h = first(SL, "doors: D712 sky port hatch OPEN in bucket", m - 1)
ok("3: F at D712 (not an airlock): the server opens it for both games; player 1's copy of the change is lost on the way",
   i_h is not None and "sent to 2 game(s)" in SL[i_h] and len(srv.lost) == 1 and srv.lost[0][1] == 1, SL[i_h] if i_h else None)
o1, _ = g1.door("D712")
ok("3: 6.5 s on, the hatch is still open for everyone (r27 shut it 5 s after it opened)",
   first(SL, "doors: D712 sky port hatch closed in bucket", m - 1) is None, [l for l in SL[m - 1:] if "D712" in l and "closed" in l])
run_until(t_f + 12000, games, srv)
SL, L1 = srv.logs(), g1.logs()
ok("3: the server's repeat 3 s on reaches player 1's game and it shows the hatch open",
   first(SL, "doors: D712 sky port hatch open (rev 1) told again (1 of 3, 3.0 s on) to", m - 1) is not None
   and first(L1, "doors: D712 sky port hatch opened (the server opened it -- told again (1 of 3); the first did not reach this game)", m1) is not None,
   [l for l in L1[m1:] if "D712" in l][:4])
o1, b1 = g1.door("D712")
ok("3: the hatch is open in player 1's game", o1 is True and not b1, (o1, b1))

# 4. player 2 in the doorway: held open; player 3 joins, its hello before the server knows its bucket
run_until(t_f + 8000, games, srv)
g2.place(hx, hy + 0.6, hz + 0.05)
run_until(t_f + 15000, games, srv)
srv.no_bucket(3, True)
g3 = Game(srv, 3, DOORS)
games.append(g3)
g3.place(hx - 0.6, hy + 4.0, hz + 0.05)
run_until(t_f + 15000 + 2500, games, srv)
srv.no_bucket(3, False)
run_until(t_f + 15000 + 9000, games, srv)
SL, L3 = srv.logs(), g3.logs()
ok("4: D712 held open while player 2 stands in its doorway",
   first(SL, "doors: D712 sky port hatch held open in bucket", m - 1) is not None
   and first(SL, "doors: D712 sky port hatch closed in bucket", m - 1) is None)
o3, b3 = g3.door("D712")
ok("4: player 3 joins with its hello before its bucket: the server sends the doors when it knows it, and its game shows "
   "the hatch open", first(SL, "doors: player 3 (first seen in the palace's bucket)") is not None and o3 is True and not b3,
   (o3, b3, [l for l in L3 if "D712" in l or "server's doors" in l][:5]))
m = srv.nlogs()
g2.place(hx, hy + 8.0, hz + 0.05)
run_until(clock[0] + 20000, games, srv)
SL = srv.logs()
ok("4: player 2 walks away: the hatch shuts for everyone (rev 2), every game shows it shut",
   first(SL, "doors: D712 sky port hatch closed in bucket", m - 1) is not None
   and all(g.door("D712")[0] is False and not g.door("D712")[1] for g in games),
   [(g.pid, g.door("D712")) for g in games])

# 5. an old change, and the end state
m1 = len(g1.logs())
g1.deliver("crystal_palace:doors:set", {"doors": {"D712": True}, "revs": {"D712": 1}, "why": "an old message"})
run_until(clock[0] + 1500, games, srv)
L1 = g1.logs()
ok("5: a change older than the one the game has is ignored, and the hatch stays shut",
   first(L1, "doors: D712 sky port hatch: the server's change rev 1 (open, an old message) is older than rev 2", m1) is not None
   and g1.door("D712")[0] is False)
end_ok = True
for g in games:
    for d in ("D028", "D712"):
        o, b = g.door(d)
        if o is not False or b:
            end_ok = False
ok("5: at the end every game shows both doors shut, at rest, as the server has them", end_ok,
   [(g.pid, g.door("D028"), g.door("D712")) for g in games])
errs = [l for g in games for l in g.logs() if "TASK ERROR" in l] + [l for l in srv.logs() if "TASK ERROR" in l]
ok("no task errors in the server or the games", not errs, errs[:3])

with open(os.path.join(here, "doors-e2e-server.log" if not mutate else "doors-e2e-server-%s.log" % mutate), "w") as f:
    f.write("\n".join(srv.logs()) + "\n")
for g in games:
    with open(os.path.join(here, "doors-e2e-game%d.log" % g.pid if not mutate else "doors-e2e-game%d-%s.log" % (g.pid, mutate)), "w") as f:
        f.write("\n".join(g.logs()) + "\n")
bad = [r for r in results if not r[1]]
print("== slow doors end to end (r27b: two and then three games, the server, the owner's faults)%s" % (
    " -- MUTATED: " + mutate if mutate else ""))
for name, good, detail in results:
    print("  %s  %s%s" % ("PASS" if good else "FAIL", name, "" if good or detail is None else "  -- " + str(detail)[:600]))
print("%d checks, %d failed" % (len(results), len(bad)))
sys.exit(1 if bad else 0)
