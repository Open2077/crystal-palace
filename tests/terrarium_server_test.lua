-- crystal_palace server: the Terrarium's clock (server/terrarium.lua, r23). Run by run_tests.py after harness.lua,
-- shared/station.lua and shared/config.lua, with server/main.lua and server/terrarium.lua. A game's question is a network
-- event from a fake player; the answer is a recorded TriggerClientEvent (which can refuse, as the platform does for a
-- player who left).
local UNIX0 = 1794900000.5
local refuseTo = {}
Open77 = {
    ready = { isReady = function() return false end },
    time = { unix = function() return UNIX0 + H.now / 1000 end },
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
        if e.name == "crystal_palace:terrarium:clock" and (to == nil or e.to == to) then out[#out + 1] = e end
    end
    return out
end
local function ask(from, msg) H.deliver("crystal_palace:terrarium:clock", from, msg) H.run(H.now + 10) end

H.run(H.now + 1000)
local nIg = 0
for _, ig in ipairs(CrystalPalace.layout.wildlife.iguanas) do if ig.model then nIg = nIg + 1 end end
check("r23 server: the clock is up at start, with the Terrarium's animals (logged)",
    H.find("terrarium: 0%.22%.0: the animals' clock answers the games %(crystal_palace:terrarium:clock%); the Terrarium's animals: "
        .. "3 snakes, 4 iguanas" .. (nIg == 0 and " %(no iguana model in this build" or "$")) ~= nil, H.logs[1])

-- 1. a game asks: the server's wall clock comes back with the game's own time and number
local before = #H.sent
ask(3, { t = 12.25, n = 1, v = "0.22.0" })
local a = answers(3, before)
check("r23 server: a game's question is answered with the server's clock, its time and its number",
    #a == 1 and math.abs(a[1].payload.unix - (UNIX0 + a[1].at / 1000)) < 1e-6 and a[1].payload.t == 12.25 and a[1].payload.n == 1,
    a[1] and a[1].payload)
check("r23 server: the player's first question is logged with the game's version",
    H.find("terrarium: player 3's game %(terrarium 0%.22%.0%) asked for the clock: answered 1794900%d+%.%d+") ~= nil)

-- 2. at most one answer a second per player
before = #H.sent
H.run(H.now + 300)
ask(3, { t = 12.6, n = 2 })
check("r23 server: a second question within a second gets no answer", #answers(3, before) == 0)
H.run(H.now + 1000)
ask(3, { t = 13.9, n = 3 })
local a3 = answers(3, before)
check("r23 server: ...one a second later does", #a3 == 1 and a3[1].payload.n == 3, #a3)
check("r23 server: only the first question of a player is logged", H.count("terrarium: player 3's game") == 1)

-- 3. other players are answered on their own
before = #H.sent
ask(4, { t = 2.0, n = 1, v = "0.22.0" })
ask(5, { t = 7.0, n = 1, v = "0.22.0" })
check("r23 server: other players are answered on their own", #answers(4, before) == 1 and #answers(5, before) == 1)

-- 4. malformed questions are dropped
before = #H.sent
ask(6, nil)
ask(6, { n = 1 })
ask(6, { t = "soon" })
check("r23 server: malformed questions are dropped (no answer, no error)", #answers(nil, before) == 0 and
    CrystalPalace.terrariumClockStats().malformed == 3, CrystalPalace.terrariumClockStats().malformed)

-- 5. an answer the platform refuses is logged
refuseTo[7] = "invalid_player"
ask(7, { t = 1.0, n = 1 })
check("r23 server: an answer the platform refuses is logged with its reason",
    H.find("terrarium: clock answer to player 7 failed: invalid_player") ~= nil and CrystalPalace.terrariumClockStats().failed == 1)

-- 6. a player who leaves is forgotten: back at once, they are answered and logged again
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 3 fn() end
before = #H.sent
ask(3, { t = 20.0, n = 1, v = "0.22.0" })
check("r23 server: a player who left and came back is answered at once and logged again",
    #answers(3, before) == 1 and H.count("terrarium: player 3's game") == 2)
check("r23 server: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
