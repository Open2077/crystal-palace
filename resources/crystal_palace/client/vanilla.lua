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
local VERSION = "0.31.1"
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
-- r36.2: a near look every tick, and a wider one in turn every other tick (Open77 examines 64 vehicles and returns the
-- nearest 32: a wide look in a street of parked cars can miss a train a narrow one finds)
local SCAN_NEAR, SCAN_RING, SCAN_LIMIT = 40.0, { 90.0, 150.0, 200.0 }, 32
local CENSUS_MS, CENSUS_R = 30000, 150.0
local LOG_FIRST, SUMMARY_MS = 6, 60000
local last = {}
local trains = { scanMs = 500, scans = 0, seen = 0, removed = 0, refused = 0, failures = 0, byRecord = {}, minute = 0,
                 minuteAt = 0, lastWhy = nil, lastFailAt = nil, running = false, tick = 0, ring = 0,
                 layout = nil, layoutAsks = 0, layoutAt = nil, gone = {}, survived = 0, unnamed = {}, unnamedN = 0,
                 census = { at = 0, runs = 0, classes = {}, trainLike = {} }, offered = {} }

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
    local ok, list, why = pcall(V.adoptable, { radius = radius, limit = SCAN_LIMIT })
    if not ok or type(list) ~= "table" then
        local w = tostring(ok and why or list)
        if w == "world_query_layout_unknown" or w == "part_layout_not_proven" then
            trains.layout = w
            proveLayout("the scan said " .. w)
        end
        trainFailed(("the scan (%.0f m)"):format(radius), w)
        return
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
end

--- Every CENSUS_MS: what is round the player, by the engine's class (Open77.world.nearby), with what the scan offered.
--- Each class is said once, when first seen; a train-like one every time a new one is seen, and whether the scan saw it.
local function census()
    local W = type(Open77) == "table" and Open77.world or nil
    if type(W) ~= "table" or type(W.nearby) ~= "function" or trains.layout ~= "proven" then return end
    local t = nowMs()
    if t - trains.census.at < CENSUS_MS then return end
    trains.census.at = t
    trains.census.runs = trains.census.runs + 1
    local ok, hits, why = pcall(W.nearby, CENSUS_R)
    if not ok or type(hits) ~= "table" then
        trainFailed("the census", ok and why or hits)
        return
    end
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
            log("the base game's trains: the census (every %d s, %.0f m): %s first seen -- %d round the player, the nearest %.0f m",
                CENSUS_MS // 1000, CENSUS_R, c, n, nearest[c])
        end
    end
end

local function sweepTrains()
    local V = type(Open77) == "table" and Open77.vehicles or nil
    if type(V) ~= "table" or type(V.adoptable) ~= "function" or type(V.releaseAdopted) ~= "function" then
        trainFailed("the scan", "Open77.vehicles.adoptable / releaseAdopted not in this game")
        return
    end
    if trains.layout ~= "proven" then proveLayout("before the scan") end
    trains.tick = trains.tick + 1
    scanAt(V, SCAN_NEAR)
    if trains.tick % 2 == 0 then
        trains.ring = trains.ring % #SCAN_RING + 1
        scanAt(V, SCAN_RING[trains.ring])
    end
    pcall(census)
    -- forget removals and offers a minute old
    local t = nowMs()
    for id, g in pairs(trains.gone) do if t - g.at > 60000 then trains.gone[id] = nil end end
    for id, at in pairs(trains.offered) do if t - at > 60000 then trains.offered[id] = nil end end
    if t - trains.minuteAt >= SUMMARY_MS then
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

local function startTrains()
    if trains.running then return end
    trains.running = true
    trains.gen = (trains.gen or 0) + 1
    local gen = trains.gen
    CreateThread(function()
        log("the base game's trains: looked for round the player every %d ms (within %.0f m every time, and %.0f, %.0f, %.0f m "
            .. "in turn) and removed; a census of what is round the player every %d s", trains.scanMs, SCAN_NEAR,
            SCAN_RING[1], SCAN_RING[2], SCAN_RING[3], CENSUS_MS // 1000)
        proveLayout("the start")
        while trains.running and trains.gen == gen and POLICY.metroTrains ~= true do
            local ok, err = pcall(sweepTrains)
            if not ok then trainFailed("the sweep", err) end
            Wait(trains.scanMs)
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
    if ms and ms >= 250 and ms <= 10000 then trains.scanMs = math.floor(ms) end
    if changed or not last.answered then
        last.answered = true
        apply("the server's config.vanilla")
    end
end)

RegisterCommand("cp_vanilla", function()
    log("%s: quest tracker %s, radioport %s, metro gates' prompts %s, the base game's trains %s (%d scan(s), %d seen, "
        .. "%d removed, %d refused, %d still there after a removal, %d failure(s); the world query %s, %d census(es))%s",
        VERSION, tostring(last.questTracker), tostring(last.radioport), tostring(last.metroGates), tostring(last.metroTrains),
        trains.scans, trains.seen, trains.removed, trains.refused, trains.survived, trains.failures, tostring(trains.layout),
        trains.census.runs, last.answered and "" or " (the server has not answered)")
end, false)
