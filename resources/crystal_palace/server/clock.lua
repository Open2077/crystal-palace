-- Crystal Palace (server): the palace's clock for the games (r29).
--
-- The Christmas train and the NCART trains are drawn by every game itself (client/xmas.lua, client/ncart.lua) from one
-- clock: this server's wall clock. A game asks (crystal_palace:clock, with its own time and a sequence number) and gets
-- the server's clock back with its question, so it can tell the round trip and set its clock to the server's. At most one
-- answer a second per player; a malformed question is dropped. (The Terrarium keeps its own, crystal_palace:terrarium:clock.)
-- Logged as "[crystal_palace] clock: ..." -- the first question of each player, a summary every SUMMARY_MS when anything
-- was asked.
local log = CrystalPalace.log
local VERSION = "0.42.1"
local SUMMARY_MS = 600000

local lastAsk, seen = {}, {}
local stats = { answered = 0, tooSoon = 0, malformed = 0, failed = 0 }
local lastSummary, lastSummaryAnswered = 0, 0

local function wallClock()
    if type(Open77) == "table" and type(Open77.time) == "table" and type(Open77.time.unix) == "function" then
        local ok, v = pcall(Open77.time.unix)
        if ok and type(v) == "number" then return v end
    end
    return nil
end

RegisterNetEvent("crystal_palace:clock", function(msg)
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
    local unix = wallClock()
    if not unix then
        stats.failed = stats.failed + 1
        if stats.failed == 1 then log("clock: this server has no Open77.time.unix: the games run the trains on their own clocks") end
        return
    end
    local ok, sent, reason = pcall(TriggerClientEvent, "crystal_palace:clock", id, { unix = unix, t = msg.t, n = msg.n,
        city = CrystalPalace.cityOn and CrystalPalace.cityOn() })              -- r42: does the palace's own city NCART run?
    if not ok or sent == false then
        stats.failed = stats.failed + 1
        log("clock: the answer to player %d failed: %s", id, tostring(ok and reason or sent))
        return
    end
    stats.answered = stats.answered + 1
    if not seen[id] then
        seen[id] = true
        log("clock: player %d's game (%s) asked for the clock: answered %.3f", id, tostring(msg.v), unix)
    end
    if now - lastSummary >= SUMMARY_MS and stats.answered ~= lastSummaryAnswered then
        lastSummary, lastSummaryAnswered = now, stats.answered
        log("clock: answers %d (refused too soon %d, malformed %d, failed %d)", stats.answered, stats.tooSoon,
            stats.malformed, stats.failed)
    end
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if id then lastAsk[id], seen[id] = nil, nil end
end)

CrystalPalace.clockStats = function() return stats end
log("clock: %s: the palace's clock answers the games (crystal_palace:clock) for the Christmas train and the NCART trains", VERSION)
