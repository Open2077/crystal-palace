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
local VERSION = "0.31.0"
local POLICY = { questTracker = false, radioport = false, metroGates = false, metroTrains = false }   -- false: off in this game
local TRAIN_RECORDS = { ["Vehicle.av_public_train"] = true, ["Vehicle.av_public_train_b"] = true,
                        ["Vehicle.ue_metro_train"] = true }
local SCAN_NEAR, SCAN_FAR, SCAN_LIMIT = 90.0, 200.0, 32
local LOG_FIRST, SUMMARY_MS = 6, 60000
local last = {}
local trains = { scanMs = 1000, scans = 0, seen = 0, removed = 0, refused = 0, failures = 0, byRecord = {}, minute = 0,
                 minuteAt = 0, lastWhy = nil, lastFailAt = nil, running = false }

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

local function sweepTrains()
    local V = type(Open77) == "table" and Open77.vehicles or nil
    if type(V) ~= "table" or type(V.adoptable) ~= "function" or type(V.releaseAdopted) ~= "function" then
        trainFailed("the scan", "Open77.vehicles.adoptable / releaseAdopted not in this game")
        return
    end
    trains.scans = trains.scans + 1
    local radius = (trains.scans % 2 == 1) and SCAN_NEAR or SCAN_FAR
    local ok, list, why = pcall(V.adoptable, { radius = radius, limit = SCAN_LIMIT })
    if not ok or type(list) ~= "table" then
        trainFailed("the scan", ok and why or list)
        return
    end
    for _, car in ipairs(list) do
        local rec = type(car) == "table" and car.record or nil
        if rec and TRAIN_RECORDS[rec] then
            trains.seen = trains.seen + 1
            local okR, done, whyR = pcall(V.releaseAdopted, car.engineEntity)
            if okR and done then
                trains.removed = trains.removed + 1
                trains.minute = trains.minute + 1
                trains.byRecord[rec] = (trains.byRecord[rec] or 0) + 1
                if trains.removed <= LOG_FIRST then
                    log("the base game's train %s (%s) %.0f m away, %.0f km/h: removed from this game (%d so far)", rec,
                        tostring(car.engineEntity), tonumber(car.distance) or -1, tonumber(car.speedKph) or -1, trains.removed)
                end
            else
                trains.refused = trains.refused + 1
                trainFailed("removing " .. rec, okR and whyR or done)
            end
        end
    end
    local t = nowMs()
    if t - trains.minuteAt >= SUMMARY_MS then
        if trains.minute > 0 then
            local parts = {}
            for r, n in pairs(trains.byRecord) do parts[#parts + 1] = r .. " " .. n end
            table.sort(parts)
            log("the base game's trains: %d removed in the last minute (%d in all: %s); %d scan(s), %d refused, %d failure(s)",
                trains.minute, trains.removed, table.concat(parts, ", "), trains.scans, trains.refused, trains.failures)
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
        log("the base game's trains: looked for round the player every %d ms (within %.0f m and %.0f m, alternately) "
            .. "and removed", trains.scanMs, SCAN_NEAR, SCAN_FAR)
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
        .. "%d removed, %d refused, %d failure(s))%s", VERSION, tostring(last.questTracker), tostring(last.radioport),
        tostring(last.metroGates), tostring(last.metroTrains), trains.scans, trains.seen, trains.removed, trains.refused,
        trains.failures, last.answered and "" or " (the server has not answered)")
end, false)
