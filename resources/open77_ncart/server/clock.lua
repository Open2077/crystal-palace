-- open77_ncart (server): this server's clock for the players' games.
--
-- Every game draws the trains itself (client/trains.lua) from one clock: this server's wall clock (Open77.time.unix). A
-- game asks (open77_ncart:clock, with its own monotonic time and a sequence number) and gets the server's clock back with
-- its question, so it can tell the round trip and set its clock to the server's. At most one answer a second per player;
-- a malformed question is dropped. Logged as "[open77_ncart] clock: ..." -- the first question of each player, a summary
-- every SUMMARY_MS when anything was asked. 1.2.0: the answer also says whether the stations' boards are in the world (the
-- package open77_ncart_city runs on this server): only then do the games show the times on them (client/boards.lua).
local log = Ncart.log
local VERSION = "1.2.0"
local SUMMARY_MS = 600000

local lastAsk, seen = {}, {}
local stats = { answered = 0, tooSoon = 0, malformed = 0, failed = 0 }
local BOARDS = "open77_ncart_city"
local function boardsOn()
    if type(GetResourceState) ~= "function" then return false, "unknown" end
    local ok, st = pcall(GetResourceState, BOARDS)
    return ok and (st == "running" or st == "started"), ok and tostring(st) or "unknown"
end
Ncart.boardsOn = boardsOn
local lastSummary, lastSummaryAnswered = 0, 0

local function wallClock()
    if type(Open77) == "table" and type(Open77.time) == "table" and type(Open77.time.unix) == "function" then
        local ok, v = pcall(Open77.time.unix)
        if ok and type(v) == "number" then return v end
    end
    return nil
end

RegisterNetEvent("open77_ncart:clock", function(msg)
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
    local ok, sent, reason = pcall(TriggerClientEvent, "open77_ncart:clock", id, { unix = unix, t = msg.t, n = msg.n,
                                                                                    boards = boardsOn() == true })
    if not ok or sent == false then
        stats.failed = stats.failed + 1
        log("clock: the answer to player %d failed: %s", id, tostring(ok and reason or sent))
        return
    end
    stats.answered = stats.answered + 1
    if not seen[id] then
        seen[id] = true
        local on, st = boardsOn()
        log("clock: player %d's game (%s) asked for the clock: answered %.3f; the stations' boards: %s", id, tostring(msg.v), unix,
            on and "in the world" or ("not in the world (%s is %s)"):format(BOARDS, st))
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

Ncart.clockStats = function() return stats end
log("clock: %s: this server's clock answers the games (open77_ncart:clock): every game draws the trains on it", VERSION)
