"""Play pool on the real server code (lupa + the test harness: server/pool.lua with shared/pool.lua, r29) and save the
views a player at a pool table gets, at the moments worth looking at, as JSON for the pool client test
(pool_client_test.lua) and the pool screen test (pool_screen_test.py).

usage: pool_states.py <crystal_palace_games dir> <tests dir> <out.json>"""
import json, os, sys
from lupa.lua54 import LuaRuntime
games, tests, out = sys.argv[1], sys.argv[2], sys.argv[3]
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute(open(os.path.join(tests, "harness.lua")).read())


def load(path, name):
    fn = lua.eval("function(s, n) local f, e = load(s, n) if not f then error(e) end return f() end")
    return fn(open(path).read(), "@" + name)


for f in ("shared/tables.lua", "shared/rules.lua", "shared/config.lua", "shared/pool.lua"):
    load(os.path.join(games, f), f)
lua.execute(r'''
P, KV = {}, {}
Open77 = {
  players = {
    position = function(id) local p = P[id] return p and { x = p.pos.x, y = p.pos.y, z = p.pos.z } end,
    positions = function() local o = {} for id, p in pairs(P) do o[id] = { x = p.pos.x, y = p.pos.y, z = p.pos.z } end return o end,
    get = function(id) return P[id] and { name = P[id].name } end,
    identifier = function(id) return "license:pool" .. id end },
  animations = { playAt = function() return { playbackId = 1 } end, stopAt = function() return true end },
  kvp = { get = function(k, d) local v = KV[k] if v == nil then return d end return v end, set = function(k, v) KV[k] = v return true end },
  time = { unix = function() return 20000 * 86400 end },
  acl = { isAllowed = function() return false end },
  notifications = { send = function() return 1 end },
}
function TriggerClientEvent(name, target, payload) table.insert(H.sent, { name = name, to = target, payload = payload }) return true end
''')
for f in ("server/main.lua", "server/wallet.lua", "server/blackjack.lua", "server/baccarat.lua", "server/roulette.lua",
          "server/craps.lua", "server/poker.lua", "server/pool.lua"):
    load(os.path.join(games, f), f)
lua.execute(r'''
local D, C = CasinoData, Casino
local function run(ms) H.run(H.now + ms) end
SNAP = {}
local T
for _, t in ipairs(D.tables) do if t.id == "P01" then T = t end end
assert(T and T.game == "pool", "no pool table P01 in the data")
local pid = 0
local function player(name, n)
  pid = pid + 1
  P[pid] = { name = name, pos = { x = T.seats[n].x, y = T.seats[n].y, z = T.z } }
  H.deliver("cp_games:hello", pid, {}) run(20)
  H.deliver("cp_games:sit", pid, { table = T.id, seat = n }) run(60)
  return pid
end
local function act(p, a, args) local r = { table = T.id, act = a } for k, v in pairs(args or {}) do r[k] = v end H.deliver("cp_games:act", p, r) run(80) end
local function last(p)
  for i = #H.sent, 1, -1 do local m = H.sent[i] if m.to == p and m.name == "cp_games:state" and m.payload.id == T.id then return m.payload end end
end
local function seated(p) for i = #H.sent, 1, -1 do local m = H.sent[i] if m.to == p and m.name == "cp_games:seated" then return m.payload end end end
local function snap(label, p) run(120) SNAP[#SNAP + 1] = { label = label, game = "pool", seated = seated(p), state = last(p) } end
local function st() return C.live[T.id] and C.live[T.id].st end
local function waitPhase(ph, ms) local u = H.now + (ms or 60000) while H.now < u do if st() and st().phase == ph then return true end run(50) end return false end
-- nobody at the table: a passer-by near P02 sees its idle rack (the felt is never bare)
local T2
for _, t in ipairs(D.tables) do if t.id == "P02" then T2 = t end end
pid = pid + 1
local w = pid
P[w] = { name = "Passer-by", pos = { x = T2.seats[1].x + 1.0, y = T2.seats[1].y, z = T2.z } }
H.deliver("cp_games:hello", w, {}) run(20)
H.deliver("cp_games:watch", w, { "P02" }) run(300)
local idleView
for i = #H.sent, 1, -1 do local m_ = H.sent[i] if m_.to == w and m_.name == "cp_games:state" and m_.payload.id == "P02" then idleView = m_.payload break end end
SNAP[#SNAP + 1] = { label = "pool idle (a passer-by at P02)", game = "pool", state = idleView }
-- alone: a practice rack, ball in hand in the kitchen
local m = player("Matt", 1)
waitPhase("aim", 20000)
snap("pool practice (alone, ball in hand)", m)
-- a second player: a real game from a fresh rack, Matt breaks
local r = player("Riley", 2)
run(300) waitPhase("aim", 20000) run(200)
snap("pool my break (ball in hand in the kitchen)", m)
snap("pool their break (Riley watches)", r)
act(m, "place", { x = -0.95, y = 0.06 })
act(m, "aim", { angle = -0.03, power = 0.85, spin = 0.1 })
snap("pool my aim", m)
snap("pool the other's aim (Riley sees Matt's cue)", r)
act(m, "shoot", { angle = -0.03, power = 1.0, spin = 0 })
run(700)
snap("pool the break rolling", m)
waitPhase("aim", 30000) run(200)
local who = st().turn
local shooter = (who == 1) and m or r
snap("pool after the break (the shooter's view)", shooter)
snap("pool after the break (the other's view)", shooter == m and r or m)
act(shooter, "aim", { angle = 2.2, power = 0.4, spin = -0.3 })
snap("pool aim after the break (the shooter's view)", shooter)
snap("pool aim after the break (the other's view)", shooter == m and r or m)
-- the other concedes: the game over view
act(shooter == m and r or m, "concede")
run(200)
snap("pool game over (conceded)", m)
''')
snaps = lua.eval("SNAP")


def py(v):
    if lua.eval("type")(v) == "table":
        keys = list(v.keys())
        if keys and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
            return [py(v[k]) for k in range(1, len(keys) + 1)]
        return {str(k): py(v[k]) for k in keys}
    return v


data = [py(snaps[i]) for i in range(1, len(snaps) + 1)]
json.dump(data, open(out, "w"), indent=1)
for d in data:
    st = d.get("state") or {}
    pool = st.get("pool") or {}
    print("%-52s phase=%-8s seq=%-4s seated=%-5s turn=%s shot=%s aim=%s" % (d["label"], st.get("phase"), st.get("seq"), bool(d.get("seated")),
          pool.get("turn"), bool(pool.get("shot")), bool(pool.get("aim"))))
logs = py(lua.eval("H.logs"))
errs = [l for l in logs if "ERROR" in l]
print("errors:", len(errs), errs[:3])
for l in logs:
    if "pool:" in l:
        print("   ", l[:200])
sys.exit(1 if errs else 0)
