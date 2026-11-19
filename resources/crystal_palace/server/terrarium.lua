-- Crystal Palace (server): the Terrarium's clock (r23).
--
-- Every game draws the Terrarium's animals itself (client/terrarium.lua), from one clock: this server's. A game asks
-- (crystal_palace:terrarium:clock, with its own time) and gets the server's wall clock back with its question, so it
-- can tell the round trip and set its clock to the server's. At most one answer a second per player; a malformed
-- question is dropped. Logged as "[crystal_palace] terrarium: ..." -- the first question of each player, a summary
-- every SUMMARY_MS when anything was asked.
local log = CrystalPalace.log
local VERSION = "0.18.3"
local SUMMARY_MS = 600000

local lastAsk = {}         -- playerId -> GetGameTimer() of their last answered question
local seen = {}            -- playerId -> true once their first question was logged
local stats = { answered = 0, tooSoon = 0, malformed = 0, failed = 0 }
local lastSummary, lastSummaryAnswered = 0, 0

RegisterNetEvent("crystal_palace:terrarium:clock", function(msg)
    local id = tonumber(source)
    if not id then return end
    if type(msg) ~= "table" or type(msg.t) ~= "number" then
        stats.malformed = stats.malformed + 1
        return
    end
    local now = GetGameTimer()
    if lastAsk[id] and now - lastAsk[id] < 1000 then
        stats.tooSoon = stats.tooSoon + 1
        return
    end
    lastAsk[id] = now
    local unix = Open77.time.unix()
    local ok, sent, reason = pcall(TriggerClientEvent, "crystal_palace:terrarium:clock", id, { unix = unix, t = msg.t, n = msg.n })
    if not ok or sent == false then
        stats.failed = stats.failed + 1
        log("terrarium: clock answer to player %d failed: %s", id, tostring(ok and reason or sent))
        return
    end
    stats.answered = stats.answered + 1
    if not seen[id] then
        seen[id] = true
        log("terrarium: player %d's game (terrarium %s) asked for the clock: answered %.3f", id, tostring(msg.v), unix)
    end
    if now - lastSummary >= SUMMARY_MS and stats.answered ~= lastSummaryAnswered then
        lastSummary, lastSummaryAnswered = now, stats.answered
        log("terrarium: clock answers %d (refused too soon %d, malformed %d, failed %d)", stats.answered, stats.tooSoon,
            stats.malformed, stats.failed)
    end
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if id then lastAsk[id], seen[id] = nil, nil end
end)

CrystalPalace.terrariumClockStats = function() return stats end
local W = CrystalPalace.layout and CrystalPalace.layout.wildlife or {}
local nModel = 0
for _, ig in ipairs(W.iguanas or {}) do if ig.model then nModel = nModel + 1 end end
log("terrarium: %s: the animals' clock answers the games (crystal_palace:terrarium:clock); the Terrarium's animals: %d snakes, "
    .. "%d iguanas%s", VERSION, #(W.snakes or {}), #(W.iguanas or {}),
    (#(W.iguanas or {}) > 0 and nModel == 0) and " (no iguana model in this build: the games keep them in)" or "")
