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
--
-- r36.5 (0.31.4): the owner (2026-12-02): "when im in the city on the desktop near a ncart station i can notice very
-- noticable stutters and frame drops", then "i just got overlapped on the same rail by the base game train". r36.4 ran
-- the engine's whole targeting search every 2.5 s by the rails -- at a station, in its crowd (24-44 ms each in a crowd:
-- Open77's notes), a hitch every 2.5 s, every second for 10 s after a find -- and still let a train through between two
-- looks (one coming at a rider's train closes 150 m in under 4 s). Now the rails are WATCHED, all the time, instead of
-- searched: rays across the rails (Open77.world.raycast, dynamic things only, naming what they hit -- a ray is a
-- physics query, microseconds) at spots every 15 m along every line's path within 250 m of the player, 12 rays every
-- 250 ms (3 a frame): the rails round the player in about a second. Only when a ray finds a vehicle of the game's own
-- on the rails is the vehicle scan run -- once, as tight as the ray's distance allows -- and the train in it handed
-- back as before. A check (the scan nobody asked for, 60 m then 150 m in turn) still runs by the rails -- every 6 s
-- until a ray has found a vehicle (stretched up to 12 s while the checks are slow), every 12 s until a ray has found a
-- train first, then every 2 minutes -- and a train a check finds close by that no ray saw is a miss: 3 misses before
-- any ray has found a train and the rays are taken to be blind here: the timed looks come back (r36.4's: a tick every
-- 2.5 s, every second for 10 s after a find, stretched up to 5 s while slow). A game without the ray (or
-- config.vanilla.trainWatch = false) has the timed looks. Logged: the watch's start, the first vehicles the rays find,
-- what each look found, the proof, every miss, a line a minute with the rays' cost.
--
-- r37.2 (0.32.0): the owner (2026-12-02): "remove the base game phone i keep getting messages from aera fix". Open77 refuses
-- the base game's phone in a multiplayer session (its calls and ringtone, its texts, its screen). A client mod that brings
-- the base game's missions back into a session puts the phone back with them, over Open77's refusal (his game's log:
-- "opx_sandy_view quests: missions restored in this session (outermost wrapper: phone, loot, scanner, tracker, markers,
-- toasts, V's lines)"): the save's contacts text and ring him (Aera). That mod has two switches of its own, and this game
-- sets both while config.vanilla.phone is off:
--   * the `phone` HUD component (Open77.hud.setVisible): the mod shows the phone's screen again only while it is on, so a
--     text waits unseen (the phone's queue holds while its screen is hidden) and a call shows nothing;
--   * the quest fact opx_quests_off = 1 (MISSIONS_FACT): every piece the mod restored is handed back to Open77's refusal
--     -- the phone rings for no call, no text, no mission. Set with the game's own SetFactValue through Open77.rtti
--     (permission rtti.native) once the world is there (no game instance before it: tried every 3 s until it holds),
--     read back with GetFact, and set again if it is ever found back at 0 (looked at every 30 s). config.vanilla.phone =
--     true gives both back (the fact to what it was before this game set it).
-- Logged: the claim, every set and read with what it answered, the first failure's reason; /cp_vanilla says the state.
local VERSION = "0.32.0"
local POLICY = { questTracker = false, radioport = false, metroGates = false, metroTrains = false, phone = false }   -- false: off
local MISSIONS_FACT = "opx_quests_off"     -- r37.2: the missions mod's own switch (1: its pieces back to Open77's refusal)
local SET_FACT = "SetFactValue;GameInstanceCNameInt32"   -- the game's scripted globals (RTTI's decorated names)
local GET_FACT = "GetFact;GameInstanceCName"
local PHONE_TRY_MS, PHONE_WATCH_MS = 3000, 30000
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
local HURRY_MS, HURRY_FOR_MS = 1000, 10000 -- the timed looks: after a train is found, a tick this often for this long
local SLOW_MAX_MS = 5000                   -- the timed looks: slow looks stretch the tick up to this
local LOG_FIRST, SUMMARY_MS = 6, 60000
-- r36.5: the ray watch
local WATCH_MS = 250                       -- a watch tick by the rails this often
local WATCH_R = 250.0                      -- the rails' spots within this of the player are watched
local SPOT_M, SPOT_CELL = 15.0, 50.0       -- a spot every this along each line's path (the rails lines share: once)
local SHARED_ACROSS = 3.5                  -- two lines' paths this close sideways (and the same way, height): one rail
local RAY_UP, RAY_HALF = 1.8, 6.0          -- each ray across the rails: this high over the path, this far each side of it
local RAYS_PER_TICK, RAYS_PER_FRAME = 12, 3
local LOOK_GAP_MS = 1000                   -- the looks the rays ask for: one this often at most
local CHECK_MS = { unproven = 6000, vehicles = 12000, proven = 120000 }   -- the check: a look nobody asked for
local CHECK_SLOW_MAX_MS = 12000            -- slow checks stretch the check's interval up to this (until proven)
local MISS_R, BLIND_AFTER = 100.0, 3       -- a train a check finds this close that no ray saw: a miss; this many: blind
local SEEN_MS = 30000                      -- a ray's find counts this long
local GONE_GRACE_MS = 5000                 -- a train handed back: the rays that find it ignored this long (it is going)
local NOT_TRAIN_MS = 60000                 -- a ray's vehicle that is no train: its rays ignored this long
local NOT_OFFERED_MS = { 3000, 10000, 60000 }   -- one not in the look (the scan's 64 examined): 3 s (a train coming
                                           -- nearer: a tighter look), then 10 s, then a minute
local REFUSED_MS = 5000                    -- a train the look could not hand back (said by the scan): its rays ignored so long
local RAY_FAILS_OFF = 20                   -- this many failed rays in a row: the watch given up (the timed looks)
local RAY_OPTS = { static = false, entities = true }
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

-- ------------------------------------------------------------------ r36.5: the spots the rays watch
-- a spot every SPOT_M along every line's path: where it is and the rails' sideways there (a ray goes across them). A spot
-- within half a spacing along and SHARED_ACROSS sideways of one already made, the same way (either direction) and at its
-- height, is on the rails lines share (and a shuttle's way back): made once. Kept in SPOT_CELL cells.
local SPOTS = { x = {}, y = {}, z = {}, nx = {}, ny = {}, n = 0, grid = {}, cells = 0 }
local NONE = {}
local function ckey(cx, cy) return cx * 100000 + cy end              -- integer cell keys (|cy| < 50000)
do
    local CC = CrystalPalace and CrystalPalace.city
    if CC and CC.ok and type(CC.pathAt) == "function" then
        local fine = {}
        for _, lid in ipairs(CC.order or {}) do
            local ln = CC.lines[lid]
            local s = 0.0
            while ln and s < (ln.L or 0) do
                local x, y, z = CC.pathAt(lid, s)
                local ax, ay = CC.pathAt(lid, s - 2.0)
                local bx, by = CC.pathAt(lid, s + 2.0)
                local tx, ty = bx - ax, by - ay
                local h = math.sqrt(tx * tx + ty * ty)
                if h > 1e-6 then
                    tx, ty = tx / h, ty / h
                    local fx, fy = math.floor(x / 10.0), math.floor(y / 10.0)
                    local dup = false
                    for ox = -1, 1 do
                        for oy = -1, 1 do
                            for _, i in ipairs(fine[ckey(fx + ox, fy + oy)] or NONE) do
                                local dx, dy, nxi, nyi = x - SPOTS.x[i], y - SPOTS.y[i], SPOTS.nx[i], SPOTS.ny[i]
                                if math.abs(dx * nxi + dy * nyi) <= SHARED_ACROSS and math.abs(dx * nyi - dy * nxi) <= SPOT_M / 2
                                    and math.abs(SPOTS.z[i] - z) < 3.0 and math.abs(nxi * -ty + nyi * tx) > 0.8 then
                                    dup = true break
                                end
                            end
                            if dup then break end
                        end
                        if dup then break end
                    end
                    if not dup then
                        local n = SPOTS.n + 1
                        SPOTS.n = n
                        SPOTS.x[n], SPOTS.y[n], SPOTS.z[n], SPOTS.nx[n], SPOTS.ny[n] = x, y, z, -ty, tx
                        local fk = ckey(fx, fy)
                        local fl = fine[fk]
                        if not fl then fl = {} fine[fk] = fl end
                        fl[#fl + 1] = n
                        local gk = ckey(math.floor(x / SPOT_CELL), math.floor(y / SPOT_CELL))
                        local gl = SPOTS.grid[gk]
                        if not gl then gl = {} SPOTS.grid[gk] = gl SPOTS.cells = SPOTS.cells + 1 end
                        gl[#gl + 1] = n
                    end
                end
                s = s + SPOT_M
            end
        end
    end
end

-- the watch's state: mode "watch" | "timed" (and why), the spots near the player, what the rays found, the proof
local watch = { mode = nil, why = nil, cell = nil, near = {}, cursor = 0, flip = false, lastLook = -1e9, lastCheck = nil,
                checkLook = 0, proven = false, provenBy = nil, sawVehicles = false, misses = 0, seenAt = {}, ignore = {},
                rays = 0, rayFails = 0, failRun = 0, lastRayWhy = nil, hits = 0, looks = 0, checks = 0, foundFirst = 0,
                logged = 0, notTrain = 0, notOffered = 0, unoffered = {}, slow = 1.0, gaveUp = nil,
                minute = { rays = 0, ms = 0.0, max = 0.0, hits = 0, looks = 0, checks = 0, removed = 0 } }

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

--- One look round the player at `radius`: every train in it handed back to the population system. Answers what it
--- took (ms) and (r36.5) what it saw: { offered = { [id] = record }, released = { [id] = { rec, d } }, n }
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
        return took, nil
    end
    local t = nowMs()
    local rep = { offered = {}, released = {}, n = #list }
    for _, car in ipairs(list) do
        local rec = type(car) == "table" and car.record or nil
        local id = type(car) == "table" and car.engineEntity or nil
        if id then trains.offered[id] = t rep.offered[id] = rec or "" end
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
                trains.gone[id].last = t
                rep.released[id] = { rec = rec, d = tonumber(car.distance) or -1 }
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
    return took, rep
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

--- Whether the player is by the rails now (said when it changes): near, the position
local function byRails()
    local p = myPos()
    local near, where = nearRails(p)
    if where ~= trains.where then
        trains.near, trains.where = near, where
        log("the base game's trains: %s -- %s", where, near and (watch.mode == "watch" and "watched for (the rays)" or "looked for")
            or "not looked for (none can be here)")
    end
    return near, p
end

local function proofText()
    if watch.proven then return "proven" end
    return watch.sawVehicles and "the rays have found vehicles, no train first yet" or "not proven yet"
end

--- the check's interval now: until a ray finds a vehicle, until a ray finds a train first (both stretched while the
--- checks are slow), proven
local function checkMs()
    if watch.proven then return CHECK_MS.proven end
    local base = watch.sawVehicles and CHECK_MS.vehicles or CHECK_MS.unproven
    return math.floor(math.min(CHECK_SLOW_MAX_MS, base * watch.slow))
end

--- forget removals and offers a minute old, the rays' finds and ignores when stale; once a minute: the lines
local function housekeeping()
    local t = nowMs()
    for id, g in pairs(trains.gone) do if t - g.at > 60000 then trains.gone[id] = nil end end
    for id, at in pairs(trains.offered) do if t - at > 60000 then trains.offered[id] = nil end end
    for id, at in pairs(watch.seenAt) do if t - at > SEEN_MS then watch.seenAt[id] = nil end end
    for id, till in pairs(watch.ignore) do if t >= till then watch.ignore[id] = nil end end
    if t - (watch.unofferedAt or 0) > 300000 then watch.unoffered, watch.unofferedAt = {}, t end
    if t - trains.minuteAt < SUMMARY_MS then return end
    local c, wt, m = trains.cost, trains.waits, watch.minute
    if watch.mode == "watch" then
        if m.rays > 0 or c.n > 0 then
            log("the base game's trains (the ray watch, %s): the last minute: %d ray(s), %.2f ms in all, the longest tick %.2f ms; "
                .. "%d vehicle(s) found on the rails, %d look(s) they asked for, %d check(s) (one every %d s now); %d scan(s), "
                .. "%.2f ms on average, the longest %.1f ms (the %.0f m look); %d train(s) removed", proofText(), m.rays, m.ms,
                m.max, m.hits, m.looks, m.checks, checkMs() // 1000, c.n, c.n > 0 and c.ms / c.n or 0.0, c.max, c.maxR,
                m.removed)
        end
    elseif c.n > 0 then
        log("the base game's trains: %d scan(s) in the last minute, %.2f ms on average, the longest %.1f ms (the %.0f m look); "
            .. "a tick every %d ms on average", c.n, c.ms / c.n, c.max, c.maxR, wt.n > 0 and wt.ms // wt.n or trains.scanMs)
    end
    wt.n, wt.ms = 0, 0
    m.rays, m.ms, m.max, m.hits, m.looks, m.checks, m.removed = 0, 0.0, 0.0, 0, 0, 0, 0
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

--- the timed looks (r36.4's, the watch's fallback): one look a tick, near then wide in turn
local function sweepTrains()
    local V = type(Open77) == "table" and Open77.vehicles or nil
    if type(V) ~= "table" or type(V.adoptable) ~= "function" or type(V.releaseAdopted) ~= "function" then
        trainFailed("the scan", "Open77.vehicles.adoptable / releaseAdopted not in this game")
        return
    end
    local near = byRails()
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
    housekeeping()
end

-- ------------------------------------------------------------------ r36.5: the ray watch
--- the spots within WATCH_R of the player, nearest first (made again when the player goes into another SPOT_CELL cell)
local function nearSpots(p)
    local cx, cy = math.floor(p.x / SPOT_CELL), math.floor(p.y / SPOT_CELL)
    local k = ckey(cx, cy)
    if watch.cell == k then return watch.near end
    watch.cell = k
    local reach = math.ceil(WATCH_R / SPOT_CELL)
    local list, d2 = {}, {}
    for ox = -reach, reach do
        for oy = -reach, reach do
            for _, i in ipairs(SPOTS.grid[ckey(cx + ox, cy + oy)] or NONE) do
                local d = (SPOTS.x[i] - p.x) ^ 2 + (SPOTS.y[i] - p.y) ^ 2
                if d <= WATCH_R * WATCH_R then list[#list + 1] = i d2[i] = d end
            end
        end
    end
    table.sort(list, function(a, b) return d2[a] < d2[b] end)
    watch.near, watch.cursor = list, 0
    return list
end

--- the ray across the rails at spot i, RAY_UP over the path, RAY_HALF each side (one way, or the other)
local function castAcross(W, i, flip)
    local x, y, z = SPOTS.x[i], SPOTS.y[i], SPOTS.z[i] + RAY_UP
    local hx, hy = SPOTS.nx[i] * RAY_HALF, SPOTS.ny[i] * RAY_HALF
    local a, b = { x = x - hx, y = y - hy, z = z }, { x = x + hx, y = y + hy, z = z }
    if flip then a, b = b, a end
    local ok, r, why = pcall(W.raycast, a, b, RAY_OPTS)
    if not ok then return false, tostring(r) end
    if type(r) ~= "table" then return false, tostring(why or "no answer") end
    return true, r
end

--- the game's own vehicle a ray hit -- not this server's (a vehicleId), not a body, not a prop -- or nil
local function gameVehicle(r)
    local e = r.hit and r.entity or nil
    if type(e) ~= "table" then return nil end
    if e.vehicleId or e.playerId or e.npcId or e.propId then return nil end
    if e.family ~= "vehicle" and not tostring(e.className or ""):lower():find("vehicle", 1, true) then return nil end
    return e
end

--- an engine entity id as the vehicle scan writes it ("0x" and 16 hex digits); the ray answers a number
local function engineKey(v)
    if type(v) == "number" then
        local n = math.tointeger(v)
        if n then return ("0x%016X"):format(n) end
        return tostring(v)
    end
    if type(v) == "string" then
        local hex = v:match("^0[xX](%x+)$")
        if hex and #hex <= 16 then return "0x" .. ("0"):rep(16 - #hex) .. hex:upper() end
    end
    return tostring(v)
end

local function timedNow(why)
    watch.gaveUp = why
    log("the base game's trains: the ray watch given up (%s): back to the timed looks", why)
end

--- the look a ray asked for: the scan as tight as the ray's distance allows; what it says about the ray's vehicle
local function lookFor(V, e, key, d)
    local t = nowMs()
    watch.lastLook = t
    watch.looks = watch.looks + 1
    watch.minute.looks = watch.minute.looks + 1
    local radius = math.max(30.0, math.min(200.0, d + 25.0))     -- d: to the ray's hit (a car's middle can be 10 m on)
    local before = trains.removed
    local took, rep = scanAt(V, radius)
    watch.minute.removed = watch.minute.removed + (trains.removed - before)
    if not rep then return end                                   -- the scan failed (said)
    local cls = tostring(e.className or "?")
    local rec = rep.offered[key]
    if rep.released[key] then
        watch.sawVehicles = true
        watch.foundFirst = watch.foundFirst + 1
        if not watch.proven then
            watch.proven, watch.provenBy = true, rep.released[key].rec
            log("the base game's trains: the ray watch is proven -- a ray found the base game's train %s (%s) %.0f m away "
                .. "before any look did, and the %.0f m look it asked for removed it (%.1f ms): a check every %d s from now",
                tostring(rep.released[key].rec), key, d, radius, took or 0.0, CHECK_MS.proven // 1000)
        end
    elseif rec ~= nil and isTrain(rec) then
        -- a train the look could not hand back (the scan said why): tried again soon
        watch.sawVehicles = true
        watch.ignore[key] = t + REFUSED_MS
    elseif rec ~= nil then
        watch.sawVehicles = true
        watch.notTrain = watch.notTrain + 1
        watch.ignore[key] = t + NOT_TRAIN_MS
        if watch.notTrain <= LOG_FIRST then
            log("the base game's trains: the vehicle a ray found on the rails (%s, %s, %.0f m away) is no train (%s): left "
                .. "alone, its rays ignored for %d s", cls, key, d, rec ~= "" and rec or "a record Open77 cannot name",
                NOT_TRAIN_MS // 1000)
        end
    else
        watch.notOffered = watch.notOffered + 1
        local n = (watch.unoffered[key] or 0) + 1
        watch.unoffered[key] = n
        local ms = NOT_OFFERED_MS[math.min(n, #NOT_OFFERED_MS)]
        watch.ignore[key] = t + ms
        if watch.notOffered <= LOG_FIRST then
            log("the base game's trains: the vehicle a ray found on the rails (%s, %s, %.0f m away) was not in the %.0f m look "
                .. "(%d vehicle(s) in it; time %d): its rays ignored for %d s", cls, key, d, radius, rep.n or 0, n, ms // 1000)
        end
    end
end

--- the check: a look nobody asked for (near then wide in turn). A train it finds close by that no ray had found: a miss
local function check(V)
    local t = nowMs()
    watch.lastCheck = t
    watch.checks = watch.checks + 1
    watch.minute.checks = watch.minute.checks + 1
    watch.checkLook = watch.checkLook % #SCAN_LOOKS + 1
    local radius = SCAN_LOOKS[watch.checkLook]
    local before = trains.removed
    local took, rep = scanAt(V, radius)
    watch.minute.removed = watch.minute.removed + (trains.removed - before)
    -- slow checks stretch the check's interval (until the watch is proven), quick ones bring it back
    if took and took > SLOW_MS then watch.slow = math.min(CHECK_SLOW_MAX_MS / CHECK_MS.unproven, watch.slow * 1.5)
    elseif took then watch.slow = math.max(1.0, watch.slow * 0.8) end
    if not rep then return end
    local ids = {}
    for id in pairs(rep.released) do ids[#ids + 1] = id end
    table.sort(ids)
    for _, id in ipairs(ids) do
        local g = rep.released[id]
        if watch.seenAt[id] then
            if not watch.proven then                             -- a ray had found it (its look not run yet): proven
                watch.proven, watch.provenBy = true, g.rec
                log("the base game's trains: the ray watch is proven -- a ray had found the base game's train %s (%s) "
                    .. "before the check removed it: a check every %d s from now", tostring(g.rec), id, CHECK_MS.proven // 1000)
            end
        elseif g.d >= 0 and g.d <= MISS_R then
            watch.misses = watch.misses + 1
            log("the base game's trains: the check (%.0f m) found the base game's train %s (%s) %.0f m away that no ray had "
                .. "found -- a miss (%d so far%s)", radius, tostring(g.rec), id, g.d, watch.misses,
                watch.proven and "; the rays have found trains first before" or "")
            if not watch.proven and watch.misses >= BLIND_AFTER then
                timedNow(("the rays found none of the %d trains the checks found close by: they do not see the base "
                    .. "game's trains here"):format(watch.misses))
                return
            end
        end
    end
end

--- one watch tick: RAYS_PER_TICK rays across the rails near the player (RAYS_PER_FRAME a frame), round the spots in
--- turn (each way in turn); a look when a ray finds a vehicle of the game's own there, else the check when it is due
local function watchStep(V, W)
    if type(V) ~= "table" or type(V.adoptable) ~= "function" or type(V.releaseAdopted) ~= "function" then
        trainFailed("the scan", "Open77.vehicles.adoptable / releaseAdopted not in this game")
        return 5000
    end
    local near, p = byRails()
    housekeeping()
    if not near or not p then
        trains.skipped = trains.skipped + 1
        return 1000
    end
    if trains.layout ~= "proven" then proveLayout("before the watch") end
    local spots = nearSpots(p)
    local found, fkey, fd = nil, nil, nil
    local n = math.min(RAYS_PER_TICK, #spots)
    local spent = 0.0
    for j = 1, n do
        watch.cursor = watch.cursor + 1
        if watch.cursor > #spots then watch.cursor, watch.flip = 1, not watch.flip end
        local t0 = clockMs()
        local ok, r = castAcross(W, spots[watch.cursor], watch.flip)
        spent = spent + (clockMs() - t0)
        watch.rays = watch.rays + 1
        watch.minute.rays = watch.minute.rays + 1
        if not ok then
            watch.rayFails, watch.failRun = watch.rayFails + 1, watch.failRun + 1
            if r ~= watch.lastRayWhy then
                watch.lastRayWhy = r
                log("the base game's trains: a ray failed: %s (%d failure(s) so far)", tostring(r), watch.rayFails)
            end
            if watch.failRun >= RAY_FAILS_OFF then
                timedNow(("%d rays in a row failed: %s"):format(watch.failRun, tostring(r)))
                return WATCH_MS
            end
        else
            watch.failRun = 0
            local e = gameVehicle(r)
            if e then
                local key = engineKey(e.engineEntity)
                local t = nowMs()
                local g = trains.gone[key]
                if (watch.ignore[key] or 0) <= t and not (g and t - (g.last or g.at) < GONE_GRACE_MS) then
                    local hp = (type(r.position) == "table" and r.position) or (type(e.position) == "table" and e.position) or nil
                    -- the scan measures from the player in 3D (elevated rails over a street): so does this
                    local d = hp and math.sqrt((hp.x - p.x) ^ 2 + (hp.y - p.y) ^ 2 + ((tonumber(hp.z) or p.z) - (p.z or 0)) ^ 2)
                        or (tonumber(e.distance) or 100.0)
                    watch.seenAt[key] = t
                    watch.hits = watch.hits + 1
                    watch.minute.hits = watch.minute.hits + 1
                    if not found or d < fd then found, fkey, fd = e, key, d end
                end
            end
        end
        if j % RAYS_PER_FRAME == 0 and j < n then Wait(0) end
    end
    local m = watch.minute
    m.ms = m.ms + spent
    if spent > m.max then m.max = spent end
    local t = nowMs()
    if found and t - watch.lastLook >= LOOK_GAP_MS then
        if watch.logged < LOG_FIRST then
            watch.logged = watch.logged + 1
            log("the base game's trains: a ray found a vehicle of the game's own on the rails %.0f m away (%s, %s): a look",
                fd, tostring(found.className), fkey)
        end
        lookFor(V, found, fkey, fd)
    elseif watch.lastCheck == nil or t - watch.lastCheck >= checkMs() then
        check(V)
    end
    return WATCH_MS
end

--- the watch or the timed looks: the watch unless config.vanilla.trainWatch is false, the game has no ray, no rails are
--- known or the watch was given up
local function modeNow()
    local W = type(Open77) == "table" and Open77.world or nil
    if watch.gaveUp then return "timed", watch.gaveUp end
    if trains.watchConfig == false then return "timed", "config.vanilla.trainWatch is false" end
    if type(W) ~= "table" or type(W.raycast) ~= "function" then return "timed", "this game has no Open77.world.raycast" end
    if SPOTS.n == 0 then return "timed", "no rails known" end
    return "watch", nil
end

local function announce()
    if watch.mode == "watch" then
        log("the base game's trains: watched for along the city's NCART rails (r36.5): rays across the rails at %d spots "
            .. "(every %.0f m along the lines, the rails they share once; %d cells of %.0f m), those within %.0f m of the "
            .. "player, %d rays every %d ms (%d a frame), %.1f m over the rails, %.0f m each side; a look (the vehicle scan) only "
            .. "when a ray finds a vehicle of the game's own on the rails, and a check by the rails (%.0f m then %.0f m in turn) "
            .. "every %d s until a ray finds a vehicle, every %d s until a ray finds a train first (stretched up to %d s while "
            .. "slow), then every %d s; by the rails only (within %.0f m of a line's path), never on the station; the census "
            .. "on /cp_vanilla census", SPOTS.n, SPOT_M, SPOTS.cells, SPOT_CELL, WATCH_R, RAYS_PER_TICK, WATCH_MS,
            RAYS_PER_FRAME, RAY_UP, RAY_HALF, SCAN_LOOKS[1], SCAN_LOOKS[2], CHECK_MS.unproven // 1000,
            CHECK_MS.vehicles // 1000, CHECK_SLOW_MAX_MS // 1000, CHECK_MS.proven // 1000, RAILS_M)
    else
        log("the base game's trains: looked for and removed by the city's NCART rails only (within %.0f m of a line's path: "
            .. "%d cells of %.0f m), never on the station: the timed looks (%s): one look a tick, %.0f m then %.0f m in turn, "
            .. "a tick every %d ms (every %d ms for %d s after a train is found, up to %d ms while the looks take over %.0f ms); "
            .. "the census on /cp_vanilla census", RAILS_M, RAILS_N, CELL, tostring(watch.why), SCAN_LOOKS[1], SCAN_LOOKS[2],
            trains.scanMs, HURRY_MS, HURRY_FOR_MS // 1000, SLOW_MAX_MS, SLOW_MS)
    end
end

local function startTrains()
    if trains.running then return end
    trains.running = true
    trains.gen = (trains.gen or 0) + 1
    local gen = trains.gen
    CreateThread(function()
        while trains.running and trains.gen == gen and POLICY.metroTrains ~= true do
            local mode, why = modeNow()
            if mode ~= watch.mode then
                watch.mode, watch.why = mode, why
                trains.where = nil                                   -- the place said again, in the mode's words
                announce()
            end
            local wait
            if mode == "watch" then
                local ok, res = pcall(watchStep, Open77.vehicles, Open77.world)
                if not ok then trainFailed("the watch", res) wait = WATCH_MS else wait = tonumber(res) or WATCH_MS end
            else
                local ok, err = pcall(sweepTrains)
                if not ok then trainFailed("the sweep", err) end
                wait = trains.scanMs
                if trains.foundAt and nowMs() - trains.foundAt < HURRY_FOR_MS then wait = math.min(wait, HURRY_MS)
                else wait = math.floor(math.min(SLOW_MAX_MS, trains.scanMs * trains.slow)) end
                if trains.near then trains.waits.n, trains.waits.ms = trains.waits.n + 1, trains.waits.ms + wait end
            end
            Wait(wait)
        end
        if trains.gen == gen then trains.running = false end
    end)
end

-- ------------------------------------------------------------------ the phone (r37.2)
-- The missions mod's switch (MISSIONS_FACT) through the game's own scripted globals, called with Open77.rtti: the game
-- instance first (none before the world is loaded), released after each call. Answers value or nil, reason.
local phone = { running = false, state = "not set", value = nil, original = nil, mine = false, sets = 0, reads = 0,
                fails = 0, firstWhy = nil, lastWhy = nil, back = 0 }

local function rttiFact(fn, value)
    local R = type(Open77) == "table" and Open77.rtti or nil
    if type(R) ~= "table" or type(R.call) ~= "function" or type(R.gameInstance) ~= "function" then
        return nil, "no Open77.rtti in this game"
    end
    local okG, game, whyG = pcall(R.gameInstance)
    if not okG then return nil, "gameInstance: " .. tostring(game) end
    if game == nil then return nil, "no game instance yet (" .. tostring(whyG or "nil") .. ")" end
    local ok, v, err
    if value ~= nil then ok, v, err = pcall(R.call, nil, fn, nil, game, MISSIONS_FACT, value)
    else ok, v, err = pcall(R.call, nil, fn, nil, game, MISSIONS_FACT) end
    if type(R.release) == "function" then pcall(R.release, game) end
    if not ok then return nil, tostring(v) end
    if err ~= nil then return nil, tostring(err) end
    return v
end

local function phoneFail(what, why)
    phone.fails = phone.fails + 1
    phone.lastWhy = what .. ": " .. tostring(why)
    if not phone.firstWhy then
        phone.firstWhy = phone.lastWhy
        log("the phone: the missions mod's switch (%s) not set yet -- %s (tried again every %d s)", MISSIONS_FACT,
            phone.lastWhy, PHONE_TRY_MS // 1000)
    end
end

-- Off: the fact to 1 (read first, so it can be given back), then read every 30 s and set again if found back at 0. One
-- thread owns the fact: when config.vanilla.phone turns the phone on, the same thread gives the fact back (to what it was
-- before this game set it) and ends.
local function phoneSwitch(why)
    if phone.running then return end
    if POLICY.phone and not phone.mine then
        phone.state = "left as it is (the phone on)"
        return
    end
    phone.running = true
    CreateThread(function()
        local nextRead = 0
        while not POLICY.phone do
            if not phone.mine or nowMs() >= nextRead then
                local cur, e = rttiFact(GET_FACT)
                phone.reads = phone.reads + 1
                if cur == nil then
                    phoneFail("reading", e)
                    Wait(PHONE_TRY_MS)
                else
                    cur = math.floor(tonumber(cur) or 0)
                    if cur ~= 1 then
                        local again = phone.mine            -- this game had it at 1: something put it back to 0
                        if again then phone.back = phone.back + 1 end
                        if phone.original == nil then phone.original = cur end
                        local okS, eS = rttiFact(SET_FACT, 1)
                        if okS == nil and eS ~= nil then
                            phoneFail("setting", eS)
                            Wait(PHONE_TRY_MS)
                        else
                            local after = rttiFact(GET_FACT)
                            phone.sets = phone.sets + 1
                            phone.mine, phone.value = true, after
                            phone.state = (tonumber(after) == 1) and "set" or ("set, read back as " .. tostring(after))
                            log("the phone: the missions mod's switch %s = 1 (%s, it was %d; read back %s): the phone, its "
                                .. "texts and the missions it restored handed back to Open77's refusal", MISSIONS_FACT,
                                again and "found back at 0, set again" or ("set (" .. tostring(why) .. ")"), cur,
                                tostring(after))
                            nextRead = nowMs() + PHONE_WATCH_MS
                        end
                    else
                        if not phone.mine then
                            phone.mine, phone.state, phone.value = true, "already 1", 1
                            if phone.original == nil then phone.original = 1 end
                            log("the phone: the missions mod's switch %s already 1 (%s)", MISSIONS_FACT, tostring(why))
                        end
                        nextRead = nowMs() + PHONE_WATCH_MS
                    end
                end
            else
                Wait(1000)
            end
            Wait(0)
        end
        -- the phone on (config.vanilla.phone): the fact back to what it was, if this game set it
        if phone.mine then
            local v, e = rttiFact(SET_FACT, phone.original or 0)
            if v == nil and e ~= nil then
                phoneFail("giving back", e)
            else
                phone.mine, phone.state = false, "given back"
                log("the phone: on -- the missions mod's switch %s given back to %d", MISSIONS_FACT, phone.original or 0)
            end
        end
        phone.running = false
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
    -- r37.2: the base game's phone (its HUD row: calls and texts), and the missions mod's own switch (phoneSwitch)
    local okP, rP = call(H.setVisible, "phone", POLICY.phone == true)
    last.phone = okP and (POLICY.phone and "shown" or "hidden") or ("refused: " .. tostring(rP))
    parts[#parts + 1] = "the phone " .. last.phone
    log("%s (%s): %s", VERSION, why, table.concat(parts, "; "))
    phoneSwitch(why)
end

CreateThread(function()
    apply("start")
    TriggerServerEvent("crystal_palace:vanilla?", { v = VERSION })
end)

RegisterNetEvent("crystal_palace:vanilla", function(msg)
    if type(msg) ~= "table" then return end
    local changed = false
    for _, k in ipairs({ "questTracker", "radioport", "metroGates", "metroTrains", "phone" }) do
        if type(msg[k]) == "boolean" and POLICY[k] ~= msg[k] then POLICY[k] = msg[k] changed = true end
    end
    local ms = tonumber(msg.trainScanMs)
    if ms and ms >= 500 and ms <= 10000 then trains.scanMs = math.floor(ms) end
    if type(msg.trainWatch) == "boolean" then trains.watchConfig = msg.trainWatch end   -- r36.5: false: the timed looks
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
    local w
    if watch.mode == "watch" then
        w = ("the ray watch (%s): %d spot(s) near of %d, %d ray(s) (%d failed), %d vehicle(s) found on the rails, %d look(s) "
            .. "they asked for (%d train(s) first, %d no train, %d not in the look), %d check(s) (one every %d s now), %d "
            .. "miss(es)"):format(proofText(), #watch.near, SPOTS.n, watch.rays, watch.rayFails, watch.hits, watch.looks,
            watch.foundFirst, watch.notTrain, watch.notOffered, watch.checks, checkMs() // 1000, watch.misses)
    else
        w = ("the timed looks (%s)"):format(tostring(watch.why or "not started"))
    end
    log("%s: the phone %s, the missions mod's switch (%s) %s (%d set(s), %d read(s), %d failure(s)%s%s)", VERSION,
        tostring(last.phone), MISSIONS_FACT, phone.state, phone.sets, phone.reads, phone.fails,
        phone.back > 0 and (", found back at 0 " .. phone.back .. " time(s)") or "",
        phone.lastWhy and ("; last: " .. phone.lastWhy) or "")
    log("%s: quest tracker %s, radioport %s, metro gates' prompts %s, the base game's trains %s (%d scan(s), %d seen, "
        .. "%d removed, %d refused, %d still there after a removal, %d failure(s); the world query %s, %d census(es); "
        .. "%s; %d tick(s) skipped away from the rails); %s%s",
        VERSION, tostring(last.questTracker), tostring(last.radioport), tostring(last.metroGates), tostring(last.metroTrains),
        trains.scans, trains.seen, trains.removed, trains.refused, trains.survived, trains.failures, tostring(trains.layout),
        trains.census.runs, trains.near == nil and "not looked yet" or (trains.near and "near the rails" or "away from the rails"),
        trains.skipped, w, last.answered and "" or " (the server has not answered)")
end, false)
