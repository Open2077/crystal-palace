-- crystal_palace server: the palace's clock for the games (server/clock.lua, r29). Run by run_tests.py after harness.lua,
-- shared/station.lua and shared/config.lua, with server/main.lua and server/clock.lua. A game's question is a network
-- event from a fake player; the answer is a recorded TriggerClientEvent (which can refuse, as the platform does for a
-- player who left). CLOCK_SERVER_MODE "nounix": a server without Open77.time.unix.
local UNIX0 = 1795300000.75
local refuseTo = {}
local MODE = CLOCK_SERVER_MODE
Open77 = {
    ready = { isReady = function() return false end },
    time = MODE ~= "nounix" and { unix = function() return UNIX0 + H.now / 1000 end } or {},
    players = {
        position = function() return nil end,
        positions = function() return {} end,
        get = function() return nil end,
        teleport = function() return nil, "not in this test" end,
    },
    routingBuckets = { getPlayer = function() return nil end, setPlayer = function() return false, "invalid_player" end },
    notifications = { send = function() return 1 end },
    acl = { isAllowed = function() return false end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
}
function TriggerClientEvent(name, target, payload)
    if refuseTo[target] then return false, refuseTo[target] end
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local function answers(to, from)
    local out = {}
    for i = (from or 0) + 1, #H.sent do
        local e = H.sent[i]
        if e.name == "crystal_palace:clock" and (to == nil or e.to == to) then out[#out + 1] = e end
    end
    return out
end
local function ask(from, msg) H.deliver("crystal_palace:clock", from, msg) H.run(H.now + 10) end

H.run(H.now + 1000)
check("r29 clock server: up at start (logged)", H.find("clock: 0%.42%.0: the palace's clock answers the games %(crystal_palace:clock%)") ~= nil)

if MODE == "nounix" then
    local before = #H.sent
    ask(3, { t = 1.0, n = 1 })
    ask(4, { t = 1.0, n = 1 })
    check("r29 clock server (no wall clock): no answer, said once in the log", #answers(nil, before) == 0 and
        H.count("this server has no Open77.time.unix") == 1 and CrystalPalace.clockStats().failed == 2)
    check("r29 clock server: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- 1. a game asks: the server's wall clock comes back with the game's own time and number
local before = #H.sent
ask(3, { t = 12.25, n = 1, v = "0.26.0" })
local a = answers(3, before)
check("r29 clock server: a game's question is answered with the server's clock, its time and its number",
    #a == 1 and math.abs(a[1].payload.unix - (UNIX0 + a[1].at / 1000)) < 1e-6 and a[1].payload.t == 12.25 and a[1].payload.n == 1,
    a[1] and a[1].payload)
check("r29 clock server: the player's first question is logged with the game's version",
    H.find("clock: player 3's game %(0%.26%.0%) asked for the clock: answered 1795300%d+%.%d+") ~= nil)
-- 1b. r42: the answer says whether the palace's own copy of the city's NCART runs (server/citycart.lua's cityOn): a game that
-- joins a server where open77_ncart runs the city learns it here
check("r42 clock server: no word of the city's NCART while server/citycart.lua is not there", a[1] and a[1].payload.city == nil)
for i, on in ipairs({ true, false }) do
    CrystalPalace.cityOn = function() return on end
    before = #H.sent
    ask(20 + i, { t = 1.0, n = 1, v = "0.42.0" })
    local c = answers(20 + i, before)
    check("r42 clock server: the answer says that the palace's own city NCART " .. (on and "runs" or "stands back (open77_ncart runs it)"),
        #c == 1 and c[1].payload.city == on, c[1] and c[1].payload)
end
CrystalPalace.cityOn = nil
-- 2. at most one answer a second per player
before = #H.sent
H.run(H.now + 300)
ask(3, { t = 12.6, n = 2 })
check("r29 clock server: a second question within a second gets no answer", #answers(3, before) == 0 and
    CrystalPalace.clockStats().tooSoon == 1)
H.run(H.now + 1000)
ask(3, { t = 13.9, n = 3 })
local a3 = answers(3, before)
check("r29 clock server: ...one a second later does", #a3 == 1 and a3[1].payload.n == 3, #a3)
check("r29 clock server: only the first question of a player is logged", H.count("clock: player 3's game") == 1)
-- 3. other players on their own; malformed questions dropped
before = #H.sent
ask(4, { t = 2.0, n = 1, v = "0.26.0" })
ask(5, { t = 7.0, n = 1, v = "0.26.0" })
check("r29 clock server: other players are answered on their own", #answers(4, before) == 1 and #answers(5, before) == 1)
before = #H.sent
ask(6, nil)
ask(6, { n = 1 })
ask(6, { t = "soon" })
check("r29 clock server: malformed questions are dropped (no answer, no error)", #answers(nil, before) == 0 and
    CrystalPalace.clockStats().malformed == 3, CrystalPalace.clockStats().malformed)
-- 4. an answer the platform refuses is logged
refuseTo[7] = "invalid_player"
ask(7, { t = 1.0, n = 1 })
check("r29 clock server: an answer the platform refuses is logged with its reason",
    H.find("clock: the answer to player 7 failed: invalid_player") ~= nil and CrystalPalace.clockStats().failed == 1)
-- 5. a player who leaves is forgotten
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 3 fn() end
before = #H.sent
ask(3, { t = 20.0, n = 1, v = "0.26.0" })
check("r29 clock server: a player who left and came back is answered at once and logged again",
    #answers(3, before) == 1 and H.count("clock: player 3's game") == 2)
-- 6. a summary line once answers have been given (every 10 minutes)
H.run(H.now + 600500)
ask(4, { t = 900.0, n = 9 })
check("r29 clock server: a summary of the answers every ten minutes",
    H.find("clock: answers %d+ %(refused too soon 1, malformed 3, failed 1%)") ~= nil)
check("r29 clock server: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
