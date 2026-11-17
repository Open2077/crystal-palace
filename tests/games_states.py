"""Play every game on the real server code (lupa + the test harness) and save the states a seated player's screen gets,
at the moments worth looking at, as JSON for the screen tests. usage: ui_states.py <resource dir> <tests dir> <out.json>"""
import json, os, sys
from lupa.lua54 import LuaRuntime
res, tests, out = sys.argv[1], sys.argv[2], sys.argv[3]
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute(open(os.path.join(tests, "harness.lua")).read())
def load(path, name):
    fn = lua.eval("function(s, n) local f, e = load(s, n) if not f then error(e) end return f() end")
    return fn(open(path).read(), "@" + name)
for f in ("shared/tables.lua", "shared/rules.lua", "shared/config.lua"):
    load(os.path.join(res, f), f)
lua.execute(r'''
P, KV = {}, {}
Open77 = {
  players = {
    position = function(id) local p = P[id] return p and { x = p.pos.x, y = p.pos.y, z = p.pos.z } end,
    positions = function() local o = {} for id, p in pairs(P) do o[id] = { x = p.pos.x, y = p.pos.y, z = p.pos.z } end return o end,
    get = function(id) return P[id] and { name = P[id].name } end,
    identifier = function(id) return "license:ui" .. id end },
  animations = { playAt = function() return { playbackId = 1 } end, stopAt = function() return true end },
  kvp = { get = function(k, d) local v = KV[k] if v == nil then return d end return v end, set = function(k, v) KV[k] = v return true end },
  time = { unix = function() return 20000 * 86400 end },
  acl = { isAllowed = function() return false end },
  notifications = { send = function() return 1 end },
}
function TriggerClientEvent(name, target, payload) table.insert(H.sent, { name = name, to = target, payload = payload }) return true end
''')
for f in ("server/main.lua", "server/wallet.lua", "server/blackjack.lua", "server/baccarat.lua", "server/roulette.lua", "server/craps.lua", "server/poker.lua"):
    load(os.path.join(res, f), f)
lua.execute(r'''
local D, C = CasinoData, Casino
local function run(ms) H.run(H.now + ms) end
SNAP = {}
local byGame = {}
for _, t in ipairs(D.tables) do byGame[t.game] = byGame[t.game] or {} table.insert(byGame[t.game], t) end
local pid = 0
local function player(name, t, n)
  pid = pid + 1
  P[pid] = { name = name, pos = { x = t.seats[n].x, y = t.seats[n].y, z = t.z } }
  H.deliver("cp_games:hello", pid, {}) run(20)
  H.deliver("cp_games:sit", pid, { table = t.id, seat = n, buyin = t.limits[2] * 60 }) run(50)
  return pid
end
local function act(p, t, a, args) local r = { table = t.id, act = a } for k, v in pairs(args or {}) do r[k] = v end H.deliver("cp_games:act", p, r) run(80) end
local function last(p, id)
  for i = #H.sent, 1, -1 do local m = H.sent[i] if m.to == p and m.name == "cp_games:state" and m.payload.id == id then return m.payload end end
end
local function seated(p) for i = #H.sent, 1, -1 do local m = H.sent[i] if m.to == p and m.name == "cp_games:seated" then return m.payload end end end
local function snap(label, p, t) run(150) SNAP[#SNAP + 1] = { label = label, game = t.game, seated = seated(p), state = last(p, t.id) } end
local function waitPhase(t, ph, ms) local u = H.now + (ms or 60000) while H.now < u do if C.live[t.id] and C.live[t.id].st.phase == ph then return true end run(50) end return false end
-- blackjack: two players, a split, the settle
local BJ = byGame.blackjack[1]
local a, b = player("Matt", BJ, 2), player("Riley", BJ, 3)
waitPhase(BJ, "betting")
act(a, BJ, "bet", { amount = 100 }) act(b, BJ, "bet", { amount = 250 })
snap("blackjack betting", a, BJ)
local s = C.live[BJ.id].st
s.shoe, s.pos, s.cut = { "8S", "KH", "6D", "8H", "9C", "QS", "3D", "5C", "TD", "7H", "2S", "9H", "4C" }, 1, 1e9
act(a, BJ, "deal") act(b, BJ, "deal")
waitPhase(BJ, "players") run(300)
snap("blackjack my turn (pair of 8s)", a, BJ)
act(a, BJ, "split") run(2000)
snap("blackjack after the split", a, BJ)
act(a, BJ, "stand") run(1500) act(a, BJ, "stand") run(1500)
act(b, BJ, "stand")
waitPhase(BJ, "settle", 20000) run(300)
snap("blackjack settle", a, BJ)
-- baccarat
local BA = byGame.baccarat[1]
local c = player("Matt", BA, 2)
waitPhase(BA, "betting") act(c, BA, "bet", { spot = "banker", amount = 200 }) act(c, BA, "bet", { spot = "tie", amount = 25 }) act(c, BA, "bet", { spot = "bpair", amount = 10 })
snap("baccarat betting", c, BA)
local s2 = C.live[BA.id].st
s2.roads = {}
for i = 1, 30 do s2.roads[i] = { w = (i % 7 == 0) and "T" or ((i % 3 == 0) and "P" or "B") } end
s2.shoe, s2.pos, s2.cut = { "4S", "6H", "3D", "2C", "8C", "5D" }, 1, 1e9
act(c, BA, "deal") waitPhase(BA, "settle", 20000) run(300)
snap("baccarat settle (third cards)", c, BA)
-- roulette
local RO = byGame.roulette[1]
local d = player("Matt", RO, 2)
local o2 = player("Jess", RO, 1)
waitPhase(RO, "betting")
for _, kb in ipairs({ { "n17", 25 }, { "s17_20", 25 }, { "c13", 25 }, { "st31", 25 }, { "l25", 25 }, { "red", 100 }, { "doz2", 50 }, { "col3", 50 }, { "t012", 25 }, { "s0_3", 25 }, { "f4", 25 } }) do
  act(d, RO, "bet", { key = kb[1], amount = kb[2] }) end
act(o2, RO, "bet", { key = "n17", amount = 50 }) act(o2, RO, "bet", { key = "black", amount = 100 })
C.live[RO.id].st.history = { 32, 15, 0, 26, 3, 35, 12, 28, 7, 29, 18 }
snap("roulette betting", d, RO)
local idx for i, n in ipairs(CasinoRules.WHEEL) do if n == 17 then idx = i end end
local q = { idx } C.rnd = function(n) local x = table.remove(q, 1) return x and math.min(n, x) or math.random(n) end
act(d, RO, "spin") act(o2, RO, "spin")
waitPhase(RO, "spinning") run(500)
snap("roulette spinning", d, RO)
waitPhase(RO, "settle", 15000) run(300) C.rnd = math.random
snap("roulette settle (17)", d, RO)
-- craps
local CR = byGame.craps[1]
local e = player("Matt", CR, 1)
local e2 = player("Sam", CR, 2)
waitPhase(CR, "betting")
act(e, CR, "bet", { spot = "pass", amount = 50 }) act(e, CR, "bet", { spot = "field", amount = 25 }) act(e2, CR, "bet", { spot = "dontpass", amount = 50 })
snap("craps come-out", e, CR)
local dice = { 3, 3 } C.rnd = function(n) local x = table.remove(dice, 1) return x or math.random(n) end
act(e, CR, "roll") run(1000)
snap("craps rolling", e, CR)
waitPhase(CR, "result", 5000) run(200)
snap("craps point 6", e, CR)
waitPhase(CR, "betting", 5000)
act(e, CR, "bet", { spot = "odds", amount = 150 }) act(e, CR, "bet", { spot = "place8", amount = 60 }) act(e, CR, "bet", { spot = "hard8", amount = 10 })
snap("craps point on, odds and place 8", e, CR)
C.rnd = math.random
-- poker: three players, my turn on the flop
local PK
for _, t in ipairs(byGame.poker) do if t.tier == "std" and not PK then PK = t end end
local f1, f2, f3 = player("Matt", PK, 4), player("Ava", PK, 1), player("Leo", PK, 6)
local realShoe = CasinoRules.shoe
local deckQ = { "QH", "AS", "9D", "QS", "AH", "TC", "2D", "QD", "7C", "3S", "4H", "KD", "5S", "JC" }
CasinoRules.shoe = function(n, r) if n == 1 and deckQ then local d_ = deckQ deckQ = nil return d_ end return realShoe(n, r) end
waitPhase(PK, "preflop", 15000) run(2500)
local st = C.live[PK.id].st
for i = 1, 6 do
  local who = st.toAct
  local p_ = ({ [4] = f1, [1] = f2, [6] = f3 })[who]
  if not p_ or st.phase ~= "preflop" then break end
  act(p_, PK, "call") run(400)
end
local t0 = H.now
while st.phase == "preflop" and H.now - t0 < 30000 do run(200) end
run(1500)
local guard = 0
while st.toAct ~= 4 and guard < 10 and st.phase ~= "showdown" do
  local p_ = ({ [4] = f1, [1] = f2, [6] = f3 })[st.toAct]
  if p_ then act(p_, PK, "check") end
  run(500) guard = guard + 1
end
snap("poker my turn on the flop", f1, PK)
act(f1, PK, "raise", { to = 400 }) run(500)
for i = 1, 4 do local p_ = ({ [4] = f1, [1] = f2, [6] = f3 })[st.toAct] if p_ and p_ ~= f1 then act(p_, PK, "call") run(500) end end
local t1 = H.now
while st.phase ~= "showdown" and H.now - t1 < 60000 do
  local p_ = ({ [4] = f1, [1] = f2, [6] = f3 })[st.toAct]
  if p_ then act(p_, PK, "check") end
  run(400)
end
run(300)
snap("poker showdown", f1, PK)
CasinoRules.shoe = realShoe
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
    print("%-40s phase=%-10s seq=%s seated=%s" % (d["label"], st.get("phase"), st.get("seq"), bool(d.get("seated"))))
errs = [l for l in py(lua.eval("H.logs")) if "ERROR" in l]
print("errors:", len(errs), errs[:3])
