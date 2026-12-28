-- open77_ncart (client): the base game's own NCART, switched off in each game so it does not run beside this one.
--
--   * gates: the prompts of the base game's NCART gates at the city's stations (fast_travel_gate_1.ent, class DataTerm:
--     Open77.world.setDeviceInteractionEnabled) -- its own metro and fast travel would ride the player away on their own,
--     past this server's trains (client/trains.lua: E at a station's card instead);
--   * trains: the base game's own trains on the city's NCART rails -- its ambient public trains (Vehicle.av_public_train,
--     Vehicle.av_public_train_b) and its metro ride's train (Vehicle.ue_metro_train), vehicles the engine spawns on each
--     player's own machine. They would run on the same rails as this server's trains, through them. Every trainScanMs this
--     game looks round its player (Open77.vehicles.adoptable: the engine-spawned vehicles near the player, nearest first,
--     alternately within SCAN_NEAR and SCAN_FAR) and hands every such train back to the population system
--     (Open77.vehicles.releaseAdopted: gone from this game). Never the server's own vehicles (the scan leaves out what the
--     server owns) nor a train the player sits in (refused by Open77).
-- config.baseGame (shared/config.lua) says which are switched off (both by default; neither while NCART itself is switched
-- off: config.enabled = false). Open77 releases this game's claims by itself when the resource stops. Logged as "[open77_ncart] basegame: ..." with what each call answered; the trains:
-- every removal for the first ones, then a line a minute while any go. /ncart_basegame prints the state.
--
-- 1.0.1: Open77's vehicle scan (Open77.vehicles.adoptable) refuses to run -- world_query_layout_unknown -- until its reading
-- of the engine's targeting parts has been proven this session, and only a world query proves it (Open77.world.nearby,
-- the probe against the player). Nothing made one, so on a live server no train was ever removed (720 failed scans in a
-- 35-minute session of the Crystal Palace's copy of this code). Each game now makes a 5 m look at the start and whenever
-- the scan says the layout is unknown (permission world.query). The scan is tightened against Open77's bounds (64 vehicles
-- examined, the nearest 32 returned): a 40 m look every tick and a 90, 150 or 200 m one in turn. Every train the client
-- can name goes; a train still there after its removal is logged; every 30 s a census of what is round the player.
--
-- 1.0.2: the frame rate. A 200 m look round the player in a dense street takes in thousands of the engine's objects,
-- and 1.0.1 made one twice a second wherever the player was (the Crystal Palace's copy cost its players 30 frames a
-- second). The trains are looked for only near the network's rails now (within 300 m of a line's path, shared/
-- timetable.lua's routes): a 50 m look every half second and a 110 or 200 m one every 2 s; the census once a minute at
-- 100 m. Every scan is timed (Open77.time.monotonic): a line a minute with how many, the average and the longest, and a
-- slow one (over 8 ms) said at once.
--
-- 1.1.1: the frame rate, again. The first two-game test on 2.51 (2026-12-09) stood the player in Arasaka Tower's hall --
-- by the rails, so looked round: the 50 m look took 50 ms on average and up to 415 ms, twice a second, and the game fell
-- from 63 frames a second to 5, then hung (the engine's watchdog closed it two minutes later). A base game train only
-- matters where it can run through this server's: on a platform and in the train. So the looks are made only while the
-- player rides or stands on a platform -- never in a hall or a street -- and each costs what it takes: every look is
-- timed, the next one waits in proportion (took / BUDGET_MS times the pace, at most WAIT_MAX_MS), and one over STOP_MS
-- stops the looks there (until the player is PAUSE_AWAY_M away or PAUSE_MS on), said once; in the train one over
-- STOP_RIDE_MS stops them for the rest of that ride (the ride's smoothness first). The wider looks only in the train,
-- after a cheap near one. The census (a 100 m world query: 35 ms at Arasaka Tower) only on /ncart_basegame census.
--
-- 1.1.2: the first rides with 1.1.1 (2026-12-09): the first look in the train took 440 ms (the game is busiest as a ride
-- begins) and 40 ms on the next ride, the first on Vista del Rey's platform 95 ms -- each a frozen frame. No looks in the
-- train at all now; on a platform the first look once the player has stood there SETTLE_MS, at the pace trainScanMs; and
-- the first look over OFF_MS ends them for this game's session (said once; /ncart_basegame on looks again).
local VERSION = "1.2.0"
local BG = (Ncart and Ncart.config and Ncart.config.baseGame) or {}
local GATES_OFF = BG.disableGates ~= false
local TRAINS_OFF = BG.removeTrains ~= false
local TRAIN_RECORDS = { ["Vehicle.av_public_train"] = true, ["Vehicle.av_public_train_b"] = true,
                        ["Vehicle.ue_metro_train"] = true }
-- every train the client can name (Open77's record table): the quests' trains, the monorail, the maglev, the tram
local function isTrain(rec)
    if type(rec) ~= "string" or rec == "" then return false end
    if TRAIN_RECORDS[rec] then return true end
    local r = rec:lower()
    return r:find("train", 1, true) ~= nil or r:find("metro", 1, true) ~= nil or r:find("monorail", 1, true) ~= nil or
        r:find("maglev", 1, true) ~= nil or r:find("_tram", 1, true) ~= nil
end
-- a 50 m look (Open77 examines 64 vehicles and returns the nearest 32)
local SCAN_NEAR, SCAN_LIMIT = 50.0, 32
local CENSUS_R = 100.0
local SLOW_MS = 8.0
-- 1.1.2: what a look may cost. The pace (trainScanMs, on a platform) holds while a look takes at most BUDGET_MS; a dearer
-- one stretches the next wait in proportion, up to WAIT_MAX_MS; the first over OFF_MS ends the looks for this game's
-- session. SETTLE_MS: the player stands on a platform this long before the first look there. IDLE_MS: how often the place
-- is checked when nothing is looked for.
local BUDGET_MS, OFF_MS, WAIT_MAX_MS = 2.0, 8.0, 30000
local SETTLE_MS, IDLE_MS = 3000, 1000
local LOG_FIRST, SUMMARY_MS = 6, 60000
local last = {}
local trains = { scanMs = 2000, scans = 0, seen = 0, removed = 0, refused = 0, failures = 0, byRecord = {}, minute = 0,
                 minuteAt = 0, lastWhy = nil, lastFailAt = nil, running = false, tick = 0,
                 layout = nil, layoutAsks = 0, layoutAt = nil, gone = {}, survived = 0, unnamed = {}, unnamedN = 0,
                 census = { at = 0, runs = 0, classes = {}, trainLike = {} }, offered = {},
                 near = nil, where = nil, skipped = 0, cost = { n = 0, ms = 0.0, max = 0.0, maxR = 0, slowAt = nil },
                 pace = { stretched = 0, off = false, offWhy = nil, since = nil, sinceWhere = nil } }
do
    local ms = tonumber(BG.trainScanMs)
    if ms and ms >= 250 and ms <= 10000 then trains.scanMs = math.floor(ms) end
end

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[open77_ncart] basegame: " .. (ok and line or tostring(fmt)))
end

local function myPos()
    local C = type(Open77) == "table" and Open77.character or nil
    if type(C) ~= "table" or type(C.position) ~= "function" then return nil end
    local ok, x, y, z = pcall(C.position)
    if not ok then return nil end
    if type(x) == "table" then return { x = x.x, y = x.y, z = x.z } end
    if type(x) == "number" then return { x = x, y = y, z = z } end
    return nil
end

--- 1.1.2: where a base game train is looked for: on a platform only (where one can run through this server's while the
--- player waits) -- never in the train (1.1.1's first look there froze the game 440 ms as the ride began), a hall or a
--- street. Answers whether to look, the pace, and where the player is (said when it changes).
local function lookWhere(p)
    local S = Ncart and Ncart.client
    local r = S and S.ride
    if r and r.g and not r.off then return false, IDLE_MS, "riding (no looks in the train)" end
    local CC = Ncart and Ncart.city
    if p and CC and type(CC.stationAt) == "function" then
        local ok, sid, _, where = pcall(CC.stationAt, p.x, p.y, p.z)
        if ok and sid and where == "platform" then
            return true, trains.scanMs, "on " .. tostring(CC.stations[sid] and CC.stations[sid].name or sid) .. "'s platform"
        end
    end
    return false, IDLE_MS, p and "not on a platform" or "no position"
end

local function clockMs()
    local T = type(Open77) == "table" and Open77.time or nil
    if T and type(T.monotonic) == "function" then
        local ok, v = pcall(T.monotonic)
        if ok and type(v) == "number" then return v * 1000.0 end
    end
    return tonumber(GetGameTimer()) or 0
end

local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end

local function call(fn, ...)
    if type(fn) ~= "function" then return false, "not in this game" end
    local ok, a, b = pcall(fn, ...)
    if not ok then return false, tostring(a) end
    if a == false or a == nil then return false, tostring(b or "refused") end
    return true, b
end

-- ------------------------------------------------------------------ the base game's trains
local function trainFailed(what, why)
    trains.failures = trains.failures + 1
    local t = nowMs()
    if trains.lastFailAt == nil or t - trains.lastFailAt >= SUMMARY_MS or trains.lastWhy ~= tostring(why) then
        trains.lastFailAt, trains.lastWhy = t, tostring(why)
        log("the base game's trains: %s failed: %s (%d failure(s) so far)", what, tostring(why), trains.failures)
    end
end

--- Open77's world query proves its reading of the engine's parts once a session, against the player -- the vehicle scan
--- needs it and never makes it itself. A 5 m look round the player makes it (asked at most every 5 s while unproven).
local function proveLayout(why)
    local W = type(Open77) == "table" and Open77.world or nil
    if type(W) ~= "table" or type(W.nearby) ~= "function" then
        if trains.layout ~= "no world.nearby" then
            trains.layout = "no world.nearby"
            log("the base game's trains: this game has no Open77.world.nearby: the scan's layout cannot be proven here")
        end
        return false
    end
    local t = nowMs()
    if trains.layoutAt and t - trains.layoutAt < 5000 then return false end
    trains.layoutAt = t
    trains.layoutAsks = trains.layoutAsks + 1
    local ok, hits, reason = pcall(W.nearby, 5.0)
    if ok and type(hits) == "table" then
        if trains.layout ~= "proven" then
            log("the base game's trains: the world query is ready (%s: proven by a 5 m look round the player, ask %d, %d thing(s) there)",
                why, trains.layoutAsks, #hits)
        end
        trains.layout = "proven"
        return true
    end
    local r = tostring(ok and reason or hits)
    if trains.layout ~= r then
        log("the base game's trains: the world query is not ready (%s, ask %d): %s -- asked again in 5 s", why, trains.layoutAsks, r)
    end
    trains.layout = r
    return false
end

--- One look round the player at `radius`: every train in it handed back to the population system.
local function scanAt(V, radius)
    trains.scans = trains.scans + 1
    local t0 = clockMs()
    local ok, list, why = pcall(V.adoptable, { radius = radius, limit = SCAN_LIMIT })
    local took = clockMs() - t0
    local c = trains.cost
    c.n, c.ms = c.n + 1, c.ms + took
    if took > c.max then c.max, c.maxR = took, radius end
    if took > SLOW_MS and (c.slowAt == nil or nowMs() - c.slowAt >= SUMMARY_MS) then
        c.slowAt = nowMs()
        log("the base game's trains: a slow scan: %.1f ms for the %.0f m look (%d vehicle(s) in it)", took, radius,
            type(list) == "table" and #list or 0)
    end
    if not ok or type(list) ~= "table" then
        local w = tostring(ok and why or list)
        if w == "world_query_layout_unknown" or w == "part_layout_not_proven" then
            trains.layout = w
            proveLayout("the scan said " .. w)
        end
        trainFailed(("the scan (%.0f m)"):format(radius), w)
        return took
    end
    local t = nowMs()
    for _, car in ipairs(list) do
        local rec = type(car) == "table" and car.record or nil
        local id = type(car) == "table" and car.engineEntity or nil
        if id then trains.offered[id] = t end
        if (rec == nil or rec == "") and id and not trains.unnamed[id] and trains.unnamedN < 12 then
            trains.unnamed[id] = true
            trains.unnamedN = trains.unnamedN + 1
            log("the base game's trains: a vehicle Open77 cannot name (record id %s) %.0f m away, %.0f km/h -- left alone",
                tostring(car.recordId), tonumber(car.distance) or -1, tonumber(car.speedKph) or -1)
        end
        if isTrain(rec) then
            trains.seen = trains.seen + 1
            local was = trains.gone[id]
            if was and t - was.at > 3000 then
                trains.survived = trains.survived + 1
                if trains.survived <= LOG_FIRST or trains.survived % 50 == 0 then
                    log("the base game's train %s (%s) is still there %.1f s after its removal, %.0f m away (%d such)", rec,
                        tostring(id), (t - was.at) / 1000, tonumber(car.distance) or -1, trains.survived)
                end
            end
            local okR, done, whyR = pcall(V.releaseAdopted, id)
            if okR and done then
                trains.removed = trains.removed + 1
                trains.minute = trains.minute + 1
                trains.byRecord[rec] = (trains.byRecord[rec] or 0) + 1
                trains.gone[id] = trains.gone[id] or { at = t, rec = rec }     -- the first removal's moment
                if trains.removed <= LOG_FIRST then
                    log("the base game's train %s (%s) %.0f m away, %.0f km/h (the %.0f m look): removed from this game (%d so far)",
                        rec, tostring(id), tonumber(car.distance) or -1, tonumber(car.speedKph) or -1, radius, trains.removed)
                end
            else
                trains.refused = trains.refused + 1
                trainFailed("removing " .. rec, okR and whyR or done)
            end
        end
    end
    return took
end

--- What is round the player, by the engine's class (Open77.world.nearby), with what the scan offered. 1.1.1: on
--- /ncart_basegame census only (a 100 m world query took 35 ms at Arasaka Tower).
local function census()
    local W = type(Open77) == "table" and Open77.world or nil
    if type(W) ~= "table" or type(W.nearby) ~= "function" then return "no Open77.world.nearby in this game" end
    if trains.layout ~= "proven" then return "the world query is not proven yet (" .. tostring(trains.layout) .. ")" end
    local t = nowMs()
    trains.census.at = t
    trains.census.runs = trains.census.runs + 1
    local t0 = clockMs()
    local ok, hits, why = pcall(W.nearby, CENSUS_R)
    local took = clockMs() - t0
    if not ok or type(hits) ~= "table" then
        trainFailed("the census", ok and why or hits)
        return
    end
    log("the base game's trains: the census took %.1f ms (%d thing(s) within %.0f m)", took, #hits, CENSUS_R)
    local counts, nearest = {}, {}
    for _, h in ipairs(hits) do
        if type(h) == "table" and h.family == "vehicle" then
            local c = tostring(h.className or "?")
            counts[c] = (counts[c] or 0) + 1
            nearest[c] = math.min(nearest[c] or math.huge, tonumber(h.distance) or math.huge)
            local cl = c:lower()
            if (cl:find("train", 1, true) or cl:find("metro", 1, true)) and h.engineEntity and not trains.census.trainLike[h.engineEntity] then
                trains.census.trainLike[h.engineEntity] = true
                local seen = trains.offered[h.engineEntity] and (t - trains.offered[h.engineEntity] < 10000)
                log("the base game's trains: a %s (%s) %.0f m away -- %s", c, tostring(h.engineEntity), tonumber(h.distance) or -1,
                    seen and "the scan offers it" or "the vehicle scan does NOT offer it (it cannot be removed this way)")
            end
        end
    end
    for c, n in pairs(counts) do
        trains.census.classes[c] = true
        log("the base game's trains: the census (%.0f m): %s -- %d round the player, the nearest %.0f m", CENSUS_R, c, n,
            nearest[c])
    end
    return nil
end

local function summary()
    local t = nowMs()
    for id, g in pairs(trains.gone) do if t - g.at > 60000 then trains.gone[id] = nil end end
    for id, at in pairs(trains.offered) do if t - at > 60000 then trains.offered[id] = nil end end
    if t - trains.minuteAt >= SUMMARY_MS then
        local c, pc = trains.cost, trains.pace
        if c.n > 0 then
            log("the base game's trains: %d scan(s) in the last minute, %.2f ms on average, the longest %.1f ms (the %.0f m look)%s",
                c.n, c.ms / c.n, c.max, c.maxR, pc.stretched > 0 and (", %d wait(s) stretched for the cost"):format(pc.stretched) or "")
        end
        c.n, c.ms, c.max, c.maxR = 0, 0.0, 0.0, 0
        pc.stretched = 0
        if trains.minute > 0 or trains.survived > 0 then
            local parts = {}
            for r, n in pairs(trains.byRecord) do parts[#parts + 1] = r .. " " .. n end
            table.sort(parts)
            log("the base game's trains: %d removed in the last minute (%d in all: %s); %d scan(s), %d refused, %d still "
                .. "there after a removal, %d failure(s); the world query %s", trains.minute, trains.removed,
                table.concat(parts, ", "), trains.scans, trains.refused, trains.survived, trains.failures, tostring(trains.layout))
        end
        trains.minute, trains.minuteAt = 0, t
    end
end

--- One tick: a look on a platform, at the pace it costs. Answers the wait (ms) before the next tick.
local function sweepTrains()
    local V = type(Open77) == "table" and Open77.vehicles or nil
    if type(V) ~= "table" or type(V.adoptable) ~= "function" or type(V.releaseAdopted) ~= "function" then
        trainFailed("the scan", "Open77.vehicles.adoptable / releaseAdopted not in this game")
        return 10000
    end
    local p = myPos()
    local look, pace, where = lookWhere(p)
    local pc = trains.pace
    if where ~= trains.where then
        trains.near, trains.where = look, where
        pc.since = look and nowMs() or nil
        log("the base game's trains: %s -- %s", where, not look and "not looked for" or (pc.off and
            ("not looked for (off for this game: " .. tostring(pc.offWhy) .. ")") or "looked for"))
    end
    if not look or pc.off or nowMs() - (pc.since or 0) < SETTLE_MS then
        trains.skipped = trains.skipped + 1
        summary()
        return IDLE_MS
    end
    if trains.layout ~= "proven" then proveLayout("before the scan") end
    trains.tick = trains.tick + 1
    local took = scanAt(V, SCAN_NEAR) or 0
    if took > OFF_MS then
        pc.off, pc.offWhy = true, ("the %.0f m look took %.1f ms"):format(SCAN_NEAR, took)
        log("the base game's trains: %s (over %.0f ms): no more looks in this game -- the frame rate first "
            .. "(/ncart_basegame on looks again)", pc.offWhy, OFF_MS)
        summary()
        return IDLE_MS
    end
    summary()
    if took > BUDGET_MS then
        pc.stretched = pc.stretched + 1
        return math.min(WAIT_MAX_MS, math.floor(pace * took / BUDGET_MS))
    end
    return pace
end

local function startTrains()
    if trains.running then return end
    trains.running = true
    CreateThread(function()
        log("the base game's trains: looked for and removed only on a platform (never in the train, a hall or a street): "
            .. "a %.0f m look every %d ms once the player has stood there %d s; a look over %.0f ms stretches the next wait in "
            .. "proportion (at most %d s), the first over %.0f ms ends them for this game; the census on /ncart_basegame "
            .. "census", SCAN_NEAR, trains.scanMs, SETTLE_MS // 1000, BUDGET_MS, WAIT_MAX_MS // 1000, OFF_MS)
        while trains.running do
            local ok, waitMs = pcall(sweepTrains)
            if not ok then
                trainFailed("the sweep", waitMs)
                waitMs = trains.scanMs
            end
            Wait(tonumber(waitMs) or trains.scanMs)
        end
    end)
end

-- ------------------------------------------------------------------ the claims
local function apply()
    local O = type(Open77) == "table" and Open77 or {}
    local W = O.world or {}
    local parts = {}
    if GATES_OFF then
        local okM, rM = call(W.setDeviceInteractionEnabled, "DataTerm", false)
        last.gates = okM and "off" or ("refused: " .. tostring(rM))
    else
        last.gates = "the game's own (config: baseGame.disableGates = false)"
    end
    parts[#parts + 1] = "the NCART gates' prompts " .. last.gates
    if TRAINS_OFF then
        local V = O.vehicles or {}
        if type(V.adoptable) == "function" and type(V.releaseAdopted) == "function" then
            last.trains = "removed round the player"
            startTrains()
        else
            last.trains = "refused: not in this game"
        end
    else
        last.trains = "the game's own (config: baseGame.removeTrains = false)"
    end
    parts[#parts + 1] = "the base game's trains " .. last.trains
    log("%s: %s", VERSION, table.concat(parts, "; "))
end

if Ncart and Ncart.config and Ncart.config.enabled == false then
    -- NCART switched off: the base game's own NCART is left as it is (players keep a metro)
    log("%s: NCART switched off (config: enabled = false): the base game's NCART left as it is", VERSION)
else
    CreateThread(apply)
end

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    trains.running = false
end)

RegisterCommand("ncart_basegame", function(_, args)
    if type(args) == "table" and args[1] == "census" then
        local why = census()
        if why then log("the base game's trains: no census: %s", why) end
        return
    end
    if type(args) == "table" and args[1] == "on" then
        local was = trains.pace.offWhy
        trains.pace.off, trains.pace.offWhy = false, nil
        log("the base game's trains: looked for again%s", was and (" (off since " .. tostring(was) .. ")") or "")
        return
    end
    local pc = trains.pace
    log("%s: the NCART gates' prompts %s, the base game's trains %s (%d scan(s), %d seen, %d removed, %d refused, %d still "
        .. "there after a removal, %d failure(s); the world query %s, %d census(es); %s; %d tick(s) not looked%s)", VERSION,
        tostring(last.gates), tostring(last.trains), trains.scans, trains.seen, trains.removed, trains.refused,
        trains.survived, trains.failures, tostring(trains.layout), trains.census.runs,
        tostring(trains.where or "not looked yet"), trains.skipped, pc.off and ("; off: " .. tostring(pc.offWhy)) or "")
end, false)
