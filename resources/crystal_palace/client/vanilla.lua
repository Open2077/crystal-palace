-- Crystal Palace (client): the base game's pieces the palace turns off (r36, 0.31.0).
--
-- The owner (2026-12-01): "turn the queast showing on my screen saying welcome to pardise so no missions or queast show
-- also turn off the base game radio port", "disable the base game ncart from overlapping ours" and "the train is riding
-- on the same rail as ours the base game one fix for all players". Each game holds these claims of its own (Open77
-- releases them by itself when the resource stops):
--   * questTracker: the tracked-objective panel and its yellow GPS route (Open77.hud.setVisible) -- the base game's quests
--     ("Welcome to ...") off the screen; the journal is refused by Open77 already;
--   * radioport: the pocket radio's radial menu (Open77.input.setActionBlocked "PocketRadioWheel") -- the base game's
--     radioport cannot be opened or tuned;
--   * metroGates: the prompts of the base game's NCART gates at the city's stations (fast_travel_gate_1.ent, class
--     DataTerm: Open77.world.setDeviceInteractionEnabled) -- its own metro and fast travel ride the player off on their
--     own, past this server's NCART (client/citycart.lua: E at a station's card);
--   * metroTrains: the base game's own trains on the city's NCART rails -- its ambient public trains
--     (Vehicle.av_public_train, Vehicle.av_public_train_b) and its metro ride's train (Vehicle.ue_metro_train), vehicles
--     the engine spawns on each player's own machine. They ran on the same rails as this server's NCART trains (props
--     of their own: client/citycart.lua), through them. Every trainScanMs this game looks round its player
--     (Open77.vehicles.adoptable: the engine-spawned vehicles near the player, nearest first, alternately within
--     SCAN_NEAR and SCAN_FAR) and hands every such train back to the population system
--     (Open77.vehicles.releaseAdopted: gone from this game). Never this server's own vehicles (the scan leaves out what
--     the server owns) nor a train the player sits in (refused by Open77).
-- The server's config.vanilla says which stay off (all four by default); it is asked for at the start and its answer
-- applied. Logged as "[crystal_palace] vanilla: ..." with what each call answered; the trains: every removal for the
-- first ones, then a line a minute while any go. /cp_vanilla prints the state.
--
-- r36.2 (0.31.1): the owner (2026-12-01): "the base games train cart still rides right past me on the same rail i said
-- disable it". His game's log: every scan for 35 minutes failed with world_query_layout_unknown (720 failures, no train
-- ever removed). Open77's vehicle scan (Open77.vehicles.adoptable) reads the engine's targeting parts and refuses to run
-- until that reading has been proven this session -- and only a world query proves it (Open77.world.nearby: the probe
-- against the local player), which nothing in his game ever made. So this game now makes one (a 5 m look round the
-- player, permission world.query) at the start and again whenever the scan says the layout is unknown. And the scan is
-- tightened against Open77's own bounds (64 vehicles examined, 32 returned): a near look (40 m) every tick and a wider
-- one in turn (90, 150, 200 m), twice a second -- a train beside the player is found among a street of parked cars.
-- Any record of a train the client can name counts (the ambient public trains, the metro ride's, the quests' trains and
-- monorail); a train found again after its removal is logged as still there; and every 30 s a census of what is round
-- the player (Open77.world.nearby: the engine's classes) shows what the scan sees and what it cannot.
--
-- r36.3 (0.31.2): the owner (2026-12-02): "fps is super low now". r36's scans had never run (refused at once); r36.2's
-- did, everywhere -- on the palace too, where a 200 m look round the player takes in thousands of the station's objects,
-- twice a second. Now the trains are looked for only where they can be: near the city's NCART rails (within 300 m of a
-- line's path, CrystalPalace.city) and never on the station. There a 50 m look goes every half second and a wider one
-- (110 or 200 m) every 2 s; the census is once a minute at 100 m. Every scan is timed (Open77.time.monotonic): a line a
-- minute with how many, how long on average and the longest, and a slow one (over 8 ms) said at once.
--
-- r36.4 (0.31.3): the owner (2026-12-02): "even when i turn the graphics down still low fps with super hard stutters".
-- Open77's vehicle scan (Open77.vehicles.adoptable) runs the engine's targeting search over every object the world has
-- streamed (any kind, with its hit zones) whatever the radius -- Open77's own notes measured that search at 24-44 ms in
-- a crowd at a 30 m radius -- and r36.3 still ran two of them every half second within 300 m of a line, most of the
-- city: a hitch twice a second there. Now only by the rails themselves (within 60 m of a line's path: its platforms, its
-- tracks, a ride on it), one look a tick (60 m, then 150 m, in turn), a tick every 2.5 s (config.vanilla.trainScanMs),
-- stretched up to 5 s while the looks are slow (over 8 ms) and down to 1 s for 10 s after a train is found (the rest of
-- it, and the next); the census only on /cp_vanilla census. The cost line a minute says the tick it ran at.
local VERSION = "0.31.3"
local POLICY = { questTracker = false, radioport = false, metroGates = false, metroTrains = false }   -- false: off in this game
local TRAIN_RECORDS = { ["Vehicle.av_public_train"] = true, ["Vehicle.av_public_train_b"] = true,
                        ["Vehicle.ue_metro_train"] = true }
-- r36.2: every train the client can name (Open77's record table): the quests' trains, the monorail, the maglev, the tram
local function isTrain(rec)
    if type(rec) ~= "string" or rec == "" then return false end
    if TRAIN_RECORDS[rec] then return true end
    local r = rec:lower()
    return r:find("train", 1, true) ~= nil or r:find("metro", 1, true) ~= nil or r:find("monorail", 1, true) ~= nil or
        r:find("maglev", 1, true) ~= nil or r:find("_tram", 1, true) ~= nil
end
-- r36.4: one look a tick, near then wide in turn (Open77 examines 64 vehicles and returns the nearest 32: a wide look in a
-- street of parked cars can miss a train a narrow one finds)
local SCAN_LOOKS, SCAN_LIMIT = { 60.0, 150.0 }, 32
local CENSUS_R = 100.0                     -- r36.4: on /cp_vanilla census only
local RAILS_M, CELL = 60.0, 25.0           -- looked for only within this of the city's NCART rails' path
local SLOW_MS = 8.0
local HURRY_MS, HURRY_FOR_MS = 1000, 10000 -- r36.4: after a train is found, a tick this often for this long
local SLOW_MAX_MS = 5000                   -- r36.4: slow looks stretch the tick up to this
local LOG_FIRST, SUMMARY_MS = 6, 60000
local last = {}
local trains = { scanMs = 2500, scans = 0, seen = 0, removed = 0, refused = 0, failures = 0, byRecord = {}, minute = 0,
                 minuteAt = 0, lastWhy = nil, lastFailAt = nil, running = false, tick = 0, ring = 0,
                 layout = nil, layoutAsks = 0, layoutAt = nil, gone = {}, survived = 0, unnamed = {}, unnamedN = 0,
                 census = { at = 0, runs = 0, classes = {}, trainLike = {} }, offered = {},
                 near = nil, skipped = 0, cost = { n = 0, ms = 0.0, max = 0.0, maxR = 0, slowAt = nil },
                 slow = 1.0, foundAt = nil, look = 0, waits = { n = 0, ms = 0 } }

-- ------------------------------------------------------------------ r36.3: where the trains can be
-- the city's NCART rails as 25 m cells (r36.3: 100 m), each marked with every cell within RAILS_M of a point on a line's path
local RAILS, RAILS_N = {}, 0
do
    local CC = CrystalPalace and CrystalPalace.city
    local reach = math.ceil(RAILS_M / CELL)
    local function mark(x, y)
        local cx, cy = math.floor(x / CELL), math.floor(y / CELL)
        for dx = -reach, reach do
            for dy = -reach, reach do
                local k = (cx + dx) .. ":" .. (cy + dy)
                if not RAILS[k] then RAILS[k] = true RAILS_N = RAILS_N + 1 end
            end
        end
    end
    if CC and CC.ok then
        for _, lid in ipairs(CC.order or {}) do
            local ln = CC.lines[lid]
            local P = ln and ln.P or {}
            local n = #P // 3
            for i = 1, n do
                local x, y = P[3 * i - 2], P[3 * i - 1]
                mark(x, y)
                if i < n then                                  -- every cell along a long stretch
                    local nx, ny = P[3 * i + 1], P[3 * i + 2]
                    local d = math.sqrt((nx - x) ^ 2 + (ny - y) ^ 2)
                    local k = math.floor(d / CELL)
                    for j = 1, k do mark(x + (nx - x) * j / (k + 1), y + (ny - y) * j / (k + 1)) end
                end
            end
        end
    end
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

--- Whether a base game train can be near: in Night City (not on the station) within RAILS_M of a line's path. Without
--- the city's lines (or a position) it answers true: better a scan than a train left running.
local function nearRails(p)
    if not p then return true, "no position" end
    if CrystalPalace and CrystalPalace.onStation and CrystalPalace.onStation(p) then return false, "on the station" end
    if RAILS_N == 0 then return true, "no rails known" end
    if RAILS[math.floor(p.x / CELL) .. ":" .. math.floor(p.y / CELL)] then return true, "near the city's NCART rails" end
    return false, "away from the city's NCART rails"
end

local function clockMs()
    local T = type(Open77) == "table" and Open77.time or nil
    if T and type(T.monotonic) == "function" then
        local ok, v = pcall(T.monotonic)
        if ok and type(v) == "number" then return v * 1000.0 end
    end
    return tonumber(GetGameTimer()) or 0
end

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] vanilla: " .. (ok and line or tostring(fmt)))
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

local function short(id) return tostring(id) end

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
            -- a vehicle Open77 cannot name: said once each (its raw record id), in case a train is one of them
            trains.unnamed[id] = true
            trains.unnamedN = trains.unnamedN + 1
            log("the base game's trains: a vehicle Open77 cannot name (record id %s) %.0f m away, %.0f km/h -- left alone",
                tostring(car.recordId), tonumber(car.distance) or -1, tonumber(car.speedKph) or -1)
        end
        if isTrain(rec) then
            trains.seen = trains.seen + 1
            local was = trains.gone[id]
            if was and t - was.at > 3000 then
                -- removed before, and still offered: the population system did not take it
                trains.survived = trains.survived + 1
                if trains.survived <= LOG_FIRST or trains.survived % 50 == 0 then
                    log("the base game's train %s (%s) is still there %.1f s after its removal, %.0f m away (%d such)", rec,
                        short(id), (t - was.at) / 1000, tonumber(car.distance) or -1, trains.survived)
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
                        rec, short(id), tonumber(car.distance) or -1, tonumber(car.speedKph) or -1, radius, trains.removed)
                end
            else
                trains.refused = trains.refused + 1
                trainFailed("removing " .. rec, okR and whyR or done)
            end
        end
    end
    return took
end

--- On /cp_vanilla census (r36.4: no longer every minute -- a world query is the engine's whole targeting search): what
--- is round the player, by the engine's class (Open77.world.nearby), with what the scan offered. Each class is said once,
--- when first seen; a train-like one every time a new one is seen, and whether the scan saw it.
local function census()
    local W = type(Open77) == "table" and Open77.world or nil
    if type(W) ~= "table" or type(W.nearby) ~= "function" then return false, "no Open77.world.nearby" end
    if trains.layout ~= "proven" then return false, "the world query is not ready (" .. tostring(trains.layout) .. ")" end
    local t = nowMs()
    trains.census.at = t
    trains.census.runs = trains.census.runs + 1
    local t0 = clockMs()
    local ok, hits, why = pcall(W.nearby, CENSUS_R)
    local took = clockMs() - t0
    if not ok or type(hits) ~= "table" then
        trainFailed("the census", ok and why or hits)
        return false, tostring(ok and why or hits)
    end
    if took > SLOW_MS then log("the base game's trains: the census took %.1f ms (%d thing(s) within %.0f m)", took, #hits, CENSUS_R) end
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
        if not trains.census.classes[c] then
            trains.census.classes[c] = true
            log("the base game's trains: the census (%.0f m): %s first seen -- %d round the player, the nearest %.0f m",
                CENSUS_R, c, n, nearest[c])
        end
    end
    log("the base game's trains: the census took %.1f ms: %d thing(s) within %.0f m", took, #hits, CENSUS_R)
    return true
end

local function sweepTrains()
    local V = type(Open77) == "table" and Open77.vehicles or nil
    if type(V) ~= "table" or type(V.adoptable) ~= "function" or type(V.releaseAdopted) ~= "function" then
        trainFailed("the scan", "Open77.vehicles.adoptable / releaseAdopted not in this game")
        return
    end
    local near, where = nearRails(myPos())
    if where ~= trains.where then
        trains.near, trains.where = near, where
        log("the base game's trains: %s -- %s", where, near and "looked for" or "not looked for (none can be here)")
    end
    if not near then
        trains.skipped = trains.skipped + 1
    else
        if trains.layout ~= "proven" then proveLayout("before the scan") end
        trains.tick = trains.tick + 1
        trains.look = trains.look % #SCAN_LOOKS + 1
        local before = trains.removed
        local took = scanAt(V, SCAN_LOOKS[trains.look])
        if trains.removed > before then trains.foundAt = nowMs() end
        -- r36.4: slow looks stretch the tick (up to SLOW_MAX_MS), quick ones bring it back
        if took and took > SLOW_MS then trains.slow = math.min(SLOW_MAX_MS / math.max(1, trains.scanMs), trains.slow * 1.5)
        elseif took then trains.slow = math.max(1.0, trains.slow * 0.8) end
    end
    -- forget removals and offers a minute old
    local t = nowMs()
    for id, g in pairs(trains.gone) do if t - g.at > 60000 then trains.gone[id] = nil end end
    for id, at in pairs(trains.offered) do if t - at > 60000 then trains.offered[id] = nil end end
    if t - trains.minuteAt >= SUMMARY_MS then
        local c, wt = trains.cost, trains.waits
        if c.n > 0 then
            log("the base game's trains: %d scan(s) in the last minute, %.2f ms on average, the longest %.1f ms (the %.0f m look); "
                .. "a tick every %d ms on average", c.n, c.ms / c.n, c.max, c.maxR, wt.n > 0 and wt.ms // wt.n or trains.scanMs)
        end
        wt.n, wt.ms = 0, 0
        if trains.minute > 0 or trains.survived > 0 then
            local parts = {}
            for r, n in pairs(trains.byRecord) do parts[#parts + 1] = r .. " " .. n end
            table.sort(parts)
            log("the base game's trains: %d removed in the last minute (%d in all: %s); %d scan(s), %d refused, %d still "
                .. "there after a removal, %d failure(s); the world query %s", trains.minute, trains.removed,
                table.concat(parts, ", "), trains.scans, trains.refused, trains.survived, trains.failures, tostring(trains.layout))
        end
        trains.minute, trains.minuteAt = 0, t
        c.n, c.ms, c.max, c.maxR = 0, 0.0, 0.0, 0
    end
end

local function startTrains()
    if trains.running then return end
    trains.running = true
    trains.gen = (trains.gen or 0) + 1
    local gen = trains.gen
    CreateThread(function()
        log("the base game's trains: looked for and removed by the city's NCART rails only (within %.0f m of a line's path: "
            .. "%d cells of %.0f m), never on the station: one look a tick, %.0f m then %.0f m in turn, a tick every %d ms (every "
            .. "%d ms for %d s after a train is found, up to %d ms while the looks take over %.0f ms); the census on /cp_vanilla census",
            RAILS_M, RAILS_N, CELL, SCAN_LOOKS[1], SCAN_LOOKS[2], trains.scanMs, HURRY_MS, HURRY_FOR_MS // 1000, SLOW_MAX_MS, SLOW_MS)
        while trains.running and trains.gen == gen and POLICY.metroTrains ~= true do
            local ok, err = pcall(sweepTrains)
            if not ok then trainFailed("the sweep", err) end
            local wait = trains.scanMs
            if trains.foundAt and nowMs() - trains.foundAt < HURRY_FOR_MS then wait = math.min(wait, HURRY_MS)
            else wait = math.floor(math.min(SLOW_MAX_MS, trains.scanMs * trains.slow)) end
            if trains.near then trains.waits.n, trains.waits.ms = trains.waits.n + 1, trains.waits.ms + wait end
            Wait(wait)
        end
        if trains.gen == gen then trains.running = false end
    end)
end

-- ------------------------------------------------------------------ the claims
local function apply(why)
    local O = type(Open77) == "table" and Open77 or {}
    local H, I, W = O.hud or {}, O.input or {}, O.world or {}
    local parts = {}
    -- the quest tracker
    local okQ, rQ = call(H.setVisible, "questTracker", POLICY.questTracker == true)
    last.questTracker = okQ and (POLICY.questTracker and "shown" or "hidden") or ("refused: " .. tostring(rQ))
    parts[#parts + 1] = "quest tracker " .. last.questTracker
    -- the radioport (the pocket radio's wheel)
    local okR, rR = call(I.setActionBlocked, "PocketRadioWheel", POLICY.radioport ~= true)
    last.radioport = okR and (POLICY.radioport and "allowed" or "blocked") or ("refused: " .. tostring(rR))
    parts[#parts + 1] = "radioport " .. last.radioport
    -- the metro gates' prompts (the base game's NCART and fast travel)
    local okM, rM
    if POLICY.metroGates then okM, rM = call(W.clearDeviceInteraction, "DataTerm")
    else okM, rM = call(W.setDeviceInteractionEnabled, "DataTerm", false) end
    last.metroGates = okM and (POLICY.metroGates and "the game's own" or "off") or ("refused: " .. tostring(rM))
    parts[#parts + 1] = "metro gates' prompts " .. last.metroGates
    -- the base game's trains (removed round the player while off)
    if POLICY.metroTrains then
        trains.running = false
        trains.gen = (trains.gen or 0) + 1
        last.metroTrains = "the game's own"
    else
        local V = O.vehicles or {}
        if type(V.adoptable) == "function" and type(V.releaseAdopted) == "function" then
            last.metroTrains = "removed round the player"
            startTrains()
        else
            last.metroTrains = "refused: not in this game"
        end
    end
    parts[#parts + 1] = "the base game's trains " .. last.metroTrains
    log("%s (%s): %s", VERSION, why, table.concat(parts, "; "))
end

CreateThread(function()
    apply("start")
    TriggerServerEvent("crystal_palace:vanilla?", { v = VERSION })
end)

RegisterNetEvent("crystal_palace:vanilla", function(msg)
    if type(msg) ~= "table" then return end
    local changed = false
    for _, k in ipairs({ "questTracker", "radioport", "metroGates", "metroTrains" }) do
        if type(msg[k]) == "boolean" and POLICY[k] ~= msg[k] then POLICY[k] = msg[k] changed = true end
    end
    local ms = tonumber(msg.trainScanMs)
    if ms and ms >= 500 and ms <= 10000 then trains.scanMs = math.floor(ms) end
    if changed or not last.answered then
        last.answered = true
        apply("the server's config.vanilla")
    end
end)

RegisterCommand("cp_vanilla", function(_, args)
    if type(args) == "table" and tostring(args[1] or ""):lower() == "census" then
        local ok, why = census()
        if not ok then log("the base game's trains: no census: %s", tostring(why)) end
        return
    end
    log("%s: quest tracker %s, radioport %s, metro gates' prompts %s, the base game's trains %s (%d scan(s), %d seen, "
        .. "%d removed, %d refused, %d still there after a removal, %d failure(s); the world query %s, %d census(es); "
        .. "%s; %d tick(s) skipped away from the rails)%s",
        VERSION, tostring(last.questTracker), tostring(last.radioport), tostring(last.metroGates), tostring(last.metroTrains),
        trains.scans, trains.seen, trains.removed, trains.refused, trains.survived, trains.failures, tostring(trains.layout),
        trains.census.runs, trains.near == nil and "not looked yet" or (trains.near and "near the rails" or "away from the rails"),
        trains.skipped, last.answered and "" or " (the server has not answered)")
end, false)
