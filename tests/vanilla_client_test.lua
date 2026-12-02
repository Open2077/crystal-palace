-- crystal_palace client: the base game's pieces turned off (client/vanilla.lua, r36): the quest tracker, the radioport,
-- the metro gates' prompts, the base game's trains on the NCART rails; the server's config.vanilla applied when it
-- answers. Run by run_tests.py after harness.lua and shared/station.lua, with client/vanilla.lua. Open77.hud,
-- Open77.input, Open77.world and Open77.vehicles are stand-ins that record every claim; the vehicles round the player are
-- a list the test changes (engine-spawned cars, the base game's trains, one the player sits in).
--
-- r36.2: the stand-ins behave as Open77's own code does (client/src/world/VehicleAdoption.cpp, api/WorldQuery.cpp):
--   * Open77.vehicles.adoptable answers nil, "world_query_layout_unknown" until the world query's layout has been proven
--     this session -- and only Open77.world.nearby proves it (the probe against the player). The owner's game (r36) never
--     made one: 720 scans failed in 35 minutes and the base game's train rode past him.
--   * a scan examines at most 64 vehicles, in the engine's order (not by distance), then returns the nearest 32.
-- r36.3: the player stands where the test puts them (by a city NCART line, on the station, far from the rails); each scan
-- costs a few simulated milliseconds on Open77.time.monotonic (one of them a slow 12 ms).
local calls = {}
local hud, blocked, devices = {}, {}, {}
local sent = {}
-- the engine's vehicles round the player, in the engine's order: { engineEntity, record, distance, ... }
local order, around, offered, released, scans, nearbys = {}, {}, {}, {}, {}, {}
local layoutProven = false
local probeFails = 0          -- this many of the first probes answer part_layout_not_proven
local sticky = {}             -- engine ids the population system will not take (released, but they stay)
local function car(id, record, dist, extra)
    local c = { engineEntity = id, record = record, recordId = record ~= "" and "0x0" or "0x1F2E3D4C5B", adoptable = record ~= "",
                distance = dist, speed = 20, speedKph = 72, position = { x = 0, y = 0, z = 0 }, className = "vehicleCarBaseObject" }
    for k, v in pairs(extra or {}) do c[k] = v end
    if not around[id] then order[#order + 1] = id end
    around[id] = c
end
local function gone(id)
    around[id] = nil
    for i, x in ipairs(order) do if x == id then table.remove(order, i) break end end
end
local mounted = nil
-- r36.3: where the player stands, and the clock the scans are timed on (seconds)
-- (the city's lines load after this file: the spot by a line is taken in T.run)
local ONRAIL, FAR, STATION = nil, { x = 6000.0, y = -6000.0, z = 30.0 }, nil
local POS = { x = 0.0, y = 0.0, z = 0.0 }
local MONO, SCAN_COST, NEXT_COST = 1000.0, 0.0012, nil
Open77 = {
    character = { position = function() return POS.x, POS.y, POS.z end },
    time = { monotonic = function() return MONO end },
    hud = { setVisible = function(c, v) calls[#calls + 1] = { "hud", c, v } hud[c] = v return true, v end },
    input = { setActionBlocked = function(a, b) calls[#calls + 1] = { "input", a, b } blocked[a] = b return true end },
    world = {
        setDeviceInteractionEnabled = function(t, e) calls[#calls + 1] = { "dev", t, e } devices[t] = e return true end,
        clearDeviceInteraction = function(t) calls[#calls + 1] = { "clear", t } devices[t] = nil return true end,
        -- the world query: proves the layout (unless the probe is refused), then answers what is round the player
        nearby = function(radius)
            nearbys[#nearbys + 1] = { radius = radius, at = H.now }
            if not layoutProven then
                if probeFails > 0 then probeFails = probeFails - 1 return nil, "part_layout_not_proven" end
                layoutProven = true
            end
            local out = {}
            for _, id in ipairs(order) do
                local c = around[id]
                if c and c.distance <= radius then
                    out[#out + 1] = { engineEntity = id, className = c.className, family = "vehicle", kind = "trafficVehicle",
                                      distance = c.distance, position = c.position }
                end
            end
            table.sort(out, function(a, b) return a.distance < b.distance end)
            return out
        end,
    },
    vehicles = {
        adoptable = function(o)
            scans[#scans + 1] = { radius = o.radius, limit = o.limit, at = H.now }
            MONO = MONO + (NEXT_COST or SCAN_COST)
            NEXT_COST = nil
            if not layoutProven then return nil, "world_query_layout_unknown" end
            local out, examined = {}, 0
            for _, id in ipairs(order) do                     -- the engine's order, 64 examined at most
                local c = around[id]
                if c and c.distance <= o.radius and c.className ~= "notAVehicle" then
                    if examined >= 64 then break end
                    examined = examined + 1
                    out[#out + 1] = c
                    offered[id] = H.now
                end
            end
            table.sort(out, function(a, b) return a.distance < b.distance end)
            while #out > math.min(o.limit, 32) do table.remove(out) end
            return out
        end,
        releaseAdopted = function(id)
            if not offered[id] or H.now - offered[id] > 60000 then return false, "not_offered" end
            if id == mounted then return false, "player_mounted" end
            released[#released + 1] = id
            offered[id] = nil
            if not sticky[id] then gone(id) end
            return true
        end,
    },
}
-- r37.2: Open77.rtti as the game answers it -- the game's scripted globals. No game instance before the world is there (the
-- first asks: none), every instance released after its call; GetFact / SetFactValue on the quest facts. The missions mod's
-- off-switch (opx_quests_off) starts at 0, and the mod (or a quest) may put it back to 0 (the test does, below).
local facts, rttiCalls, instances, releasedInst, noInstance = { opx_quests_off = 0 }, {}, 0, 0, 2
Open77.rtti = {
    gameInstance = function()
        if noInstance > 0 then noInstance = noInstance - 1 return nil, "no_world" end
        instances = instances + 1
        return { handle = instances }
    end,
    call = function(cls, fn, self, game, name, value)
        rttiCalls[#rttiCalls + 1] = { fn = fn, name = name, value = value, at = H.now }
        if cls ~= nil or self ~= nil or type(game) ~= "table" then return nil, "bad_call" end
        if fn == "GetFact;GameInstanceCName" and value == nil then return facts[name] or 0 end
        if fn == "SetFactValue;GameInstanceCNameInt32" and math.type(value) == "integer" then facts[name] = value return true end
        return nil, "function_not_found"
    end,
    release = function(h) if type(h) == "table" then releasedInst = releasedInst + 1 end return true end,
}
function TriggerServerEvent(name, payload) sent[#sent + 1] = { name = name, payload = payload } return true end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local function has(list, v) for _, x in ipairs(list) do if x == v then return true end end return false end
local function count(list, v) local n = 0 for _, x in ipairs(list) do if x == v then n = n + 1 end end return n end
local L1 = CrystalPalace.city.lines[CrystalPalace.city.order[1]]
ONRAIL = { x = L1.P[1] + 20, y = L1.P[2] + 15, z = L1.P[3] }
STATION = CrystalPalace.layout.points.skyport
POS = ONRAIL
probeFails = 1
H.run(H.now + 200)
check("r36 vanilla: at the start the quest tracker is hidden, the radioport's wheel blocked, the metro gates' prompts off, "
    .. "the base game's trains removed round the player -- r37.2: the phone's HUD row hidden (logged)",
    hud.questTracker == false and blocked.PocketRadioWheel == true and devices.DataTerm == false and hud.phone == false and
    H.find("vanilla: 0%.32%.0 %(start%): quest tracker hidden; radioport blocked; metro gates' prompts off; the base game's trains removed round the player; the phone hidden$") ~= nil, calls)
check("r37.2 vanilla phone: before the world is there, no game instance: said once (the reason), tried again every 3 s",
    facts.opx_quests_off == 0 and H.count("the phone: the missions mod's switch %(opx_quests_off%) not set yet") == 1 and
    H.find("not set yet %-%- reading: no game instance yet %(no_world%) %(tried again every 3 s%)") ~= nil, rttiCalls)
check("r36 vanilla: the server is asked for its config.vanilla", sent[1] and sent[1].name == "crystal_palace:vanilla?")
check("r36.3 vanilla trains: by a city NCART line: looked for (logged once)", H.count("near the city's NCART rails %-%- looked for") == 1)
check("r36.2 vanilla trains: the world query asked before the first scan; a refused probe is logged (asked again in 5 s)",
    #nearbys >= 1 and nearbys[1].radius == 5 and
    H.find("the world query is not ready %(before the scan, ask 1%): part_layout_not_proven %-%- asked again in 5 s") ~= nil, nearbys)
H.run(H.now + 5600)
check("r36.2 vanilla trains: ... then proven by the next 5 m look (logged), never more often than every 5 s",
    layoutProven and #nearbys == 2 and H.find("the world query is ready %(before the scan: proven by a 5 m look round the player, ask 2") ~= nil,
    #nearbys)

-- r36.3: on the station and far from the rails nothing is looked for; back by the rails, it is again
local n0s = #scans
POS = STATION
H.run(H.now + 4100)
check("r36.3 vanilla trains: on the station: no scan at all (logged once) -- r36.2 looked 200 m round the palace twice a second",
    #scans == n0s and H.count("on the station %-%- not looked for %(none can be here%)") == 1, #scans - n0s)
POS = FAR
H.run(H.now + 4100)
check("r36.3 vanilla trains: in the city far from every NCART line: no scan (logged once)",
    #scans == n0s and H.count("away from the city's NCART rails %-%- not looked for") == 1, #scans - n0s)
POS = ONRAIL
H.run(H.now + 4100)
check("r36.3 vanilla trains: back by a line: looked for again", #scans > n0s and H.count("near the city's NCART rails %-%- looked for") == 2)

-- the base game's trains: an ambient public train 60 m away and one 150 m away, the metro ride's train, a taxi (left
-- alone), a car whose record the client cannot name (left alone, said once)
car("0x00000000000000A1", "Vehicle.av_public_train", 60)
car("0x00000000000000A2", "Vehicle.av_public_train_b", 150)
car("0x00000000000000A3", "Vehicle.ue_metro_train", 30)
car("0x00000000000000C1", "Vehicle.v_standard2_villefort_cortes_police", 12)
car("0x00000000000000C2", "", 20)
local s0 = #scans
H.run(H.now + 6600)
local radii = {}
for i = s0 + 1, #scans do radii[#radii + 1] = scans[i].radius end
local gaps = {}
for i = s0 + 2, #scans do gaps[#gaps + 1] = scans[i].at - scans[i - 1].at end
check("r36.4 vanilla trains: one look a tick, 60 m then 150 m in turn (r36.3: two looks every 500 ms), 32 at most",
    #radii >= 3 and (function() for i, r in ipairs(radii) do if r ~= 60 and r ~= 150 then return false end
        if i > 1 and r == radii[i - 1] then return false end end return true end)() and scans[#scans].limit == 32, radii)
check("r36.4 vanilla trains (r36.5: the timed looks): a tick every 2.5 s, every 1 s for 10 s once a train is found (never "
    .. "closer than 1 s)",
    #gaps >= 2 and (function() for _, g in ipairs(gaps) do if g < 1000 or g > 2600 then return false end end return true end)(), gaps)
check("r36 vanilla trains: every base game train is handed back to the population system (the ambient public trains, "
    .. "the metro ride's train), near and far",
    has(released, "0x00000000000000A1") and has(released, "0x00000000000000A2") and has(released, "0x00000000000000A3"), released)
check("r36 vanilla trains: the other cars are left alone (a police car, an unnamed one)",
    not has(released, "0x00000000000000C1") and not has(released, "0x00000000000000C2") and #released == 3, released)
check("r36 vanilla trains: each removal is logged (record, distance, speed, the look that found it)",
    H.find("vanilla: the base game's train Vehicle%.ue_metro_train %(0x00000000000000A3%) 30 m away, 72 km/h %(the %d+ m look%): removed from this game") ~= nil)
check("r36.2 vanilla trains: a vehicle Open77 cannot name is said once (its raw record id), left alone",
    H.count("a vehicle Open77 cannot name %(record id 0x1F2E3D4C5B%)") == 1)

-- r36.2: a street of parked cars: 70 within 50..190 m come first in the engine's order, then a train 25 m away and a
-- quest's train 35 m away. A 200 m look examines the 64 parked cars and never reaches the trains; the 40 m look does.
for i = 1, 70 do car(("0x0000000000000P%02d"):format(i), "Vehicle.v_standard2_archer_hella_player", 50 + i * 2) end
car("0x00000000000000B1", "Vehicle.av_public_train", 25)
car("0x00000000000000B2", "Vehicle.q306_monorail_train_new", 35)
local wide = Open77.vehicles.adoptable({ radius = 200, limit = 32 })
local wideHasTrain = false
for _, c in ipairs(wide or {}) do if c.engineEntity == "0x00000000000000B1" then wideHasTrain = true end end
H.run(H.now + 8200)
check("r36.2 vanilla trains: in a street of 70 parked cars a 200 m look misses the train beside the player (Open77's 64 / 32) "
    .. "-- r36.4: the 60 m look finds it and it goes, and a quest's monorail train too",
    not wideHasTrain and has(released, "0x00000000000000B1") and has(released, "0x00000000000000B2"), wideHasTrain)
for i = 1, 70 do gone(("0x0000000000000P%02d"):format(i)) end

-- r36.2: a train the population system will not take: removed, offered again -- said, and removed again
sticky["0x00000000000000D1"] = true
car("0x00000000000000D1", "Vehicle.av_public_train_b", 45)
H.run(H.now + 6600)                                          -- r36.4: looked at every 1 s once a train is found
check("r36.2 vanilla trains: a train still there after its removal is logged (seconds after, distance) and removed again",
    count(released, "0x00000000000000D1") >= 2 and
    H.find("the base game's train Vehicle%.av_public_train_b %(0x00000000000000D1%) is still there %d+%.%d s after its removal, 45 m away") ~= nil,
    count(released, "0x00000000000000D1"))
sticky["0x00000000000000D1"] = nil
gone("0x00000000000000D1")

-- r36.2: the census -- r36.4: on /cp_vanilla census only: each class said once; a train-like one the vehicle scan does not
-- offer, said
car("0x00000000000000E1", "", 70, { className = "notAVehicle" })            -- what adoptable never lists
NEXT_COST = 0.012                                                            -- r36.3: one slow scan (12 ms)
around["0x00000000000000E1"].className = "vehicleTrainObjectX"
local adopt = Open77.vehicles.adoptable
Open77.vehicles.adoptable = function(o)                                     -- this one is never offered
    local list, why = adopt(o)
    if type(list) ~= "table" then return list, why end
    local out = {}
    for _, c in ipairs(list) do if c.engineEntity ~= "0x00000000000000E1" then out[#out + 1] = c end end
    return out
end
local nb0 = #nearbys
H.run(H.now + 62000)
check("r36.4 vanilla trains: no census by itself (r36.3: a world query every minute)", #nearbys == nb0, #nearbys - nb0)
H.command("cp_vanilla", 0, { "census" })
H.run(H.now + 100)
H.command("cp_vanilla", 0, { "census" })
H.run(H.now + 100)
check("r36.2 vanilla trains: the census says each class once (the police car's vehicleCarBaseObject) -- r36.4: on "
    .. "/cp_vanilla census, with what it cost",
    H.count("the census %(100 m%): vehicleCarBaseObject first seen") == 1 and #nearbys == nb0 + 2 and
    H.find("the base game's trains: the census took [%d.]+ ms: %d+ thing%(s%) within 100 m") ~= nil, #nearbys - nb0)
check("r36.2 vanilla trains: ... and a train-like vehicle the scan does not offer, by its class (it cannot be removed this way)",
    H.find("a vehicleTrainObjectX %(0x00000000000000E1%) 70 m away %-%- the vehicle scan does NOT offer it") ~= nil)
Open77.vehicles.adoptable = adopt
gone("0x00000000000000E1")
check("r36.3 vanilla trains: a slow scan (over 8 ms) is said at once, with its look and its size",
    H.find("the base game's trains: a slow scan: 12%.0 ms for the %d+ m look") ~= nil)
check("r36.3 vanilla trains: a line a minute: the scans, their average cost and the longest -- r36.4: and the tick it ran at",
    H.find("the base game's trains: %d+ scan%(s%) in the last minute, %d+%.%d+ ms on average, the longest 12%.0 ms %(the %d+ m look%); "
        .. "a tick every %d+ ms on average") ~= nil)

-- one the player sits in: Open77 refuses it; said once, the others still go
mounted = "0x00000000000000A4"
car("0x00000000000000A4", "Vehicle.ue_metro_train", 1)
car("0x00000000000000A5", "Vehicle.av_public_train", 30)
H.run(H.now + 6200)
check("r36 vanilla trains: a train the player sits in is refused by Open77 (logged once), another one still goes",
    not has(released, "0x00000000000000A4") and has(released, "0x00000000000000A5") and
    H.count("removing Vehicle%.ue_metro_train failed: player_mounted") == 1)
mounted = nil

-- r37.2: the phone. Open77 refuses the base game's phone in a session; a client mod that brings the base game's missions
-- back puts it back with them, and its own switch (the quest fact opx_quests_off) hands them back to the refusal.
local function rttiCount(prefix, from)
    local n = 0
    for i = from or 1, #rttiCalls do if rttiCalls[i].fn:sub(1, #prefix) == prefix then n = n + 1 end end
    return n
end
check("r37.2 vanilla phone: once the world is there the missions mod's switch is set -- read (0), set to 1, read back "
    .. "(logged once: what it was, what it reads)",
    facts.opx_quests_off == 1 and rttiCount("SetFactValue") == 1 and
    H.count("the phone: the missions mod's switch opx_quests_off = 1 %(set %(start%), it was 0; read back 1%): the phone, "
        .. "its texts and the missions it restored handed back to Open77's refusal") == 1, rttiCalls)
check("r37.2 vanilla phone: the calls as the game takes them (the decorated names, no class, no object, the game instance, "
    .. "the fact's name, an integer) -- every game instance released", instances >= 3 and releasedInst == instances and
    rttiCalls[1].name == "opx_quests_off", { instances, releasedInst })
-- while it holds: looked at every 30 s, not more
local r0 = #rttiCalls
H.run(H.now + 61000)
local reads = rttiCount("GetFact", r0 + 1)
check("r37.2 vanilla phone: while it holds it is read every 30 s (2..3 reads a minute), never set again",
    reads >= 2 and reads <= 3 and rttiCount("SetFactValue", r0 + 1) == 0, reads)
-- the mod (or a quest) puts it back to 0: found at the next look, set again
facts.opx_quests_off = 0
H.run(H.now + 31000)
check("r37.2 vanilla phone: put back to 0 (the mod, a quest): found at the next look (30 s), set again (logged)",
    facts.opx_quests_off == 1 and
    H.find("the phone: the missions mod's switch opx_quests_off = 1 %(found back at 0, set again, it was 0; read back 1%)") ~= nil)

-- the server's answer: the metro gates' prompts back (the owner's choice), the trains left to the game
H.deliver("crystal_palace:vanilla", 0, { questTracker = false, radioport = false, metroGates = true, metroTrains = true, trainScanMs = 2500 })
H.run(H.now + 100)
check("r36 vanilla: the server's config.vanilla applied: the metro gates' prompts the game's own again (the claim cleared)",
    devices.DataTerm == nil and hud.questTracker == false and blocked.PocketRadioWheel == true and hud.phone == false and
    H.find("vanilla: 0%.32%.0 %(the server's config%.vanilla%): quest tracker hidden; radioport blocked; metro gates' prompts the game's own; the base game's trains the game's own; the phone hidden$") ~= nil)
-- r37.2: config.vanilla.phone = true: the phone's row shown, the switch given back to what it was before this game set it
H.deliver("crystal_palace:vanilla", 0, { questTracker = false, radioport = false, metroGates = true, metroTrains = true, trainScanMs = 2500, phone = true })
H.run(H.now + 2500)
check("r37.2 vanilla phone: config.vanilla.phone = true -- its HUD row shown, the missions mod's switch given back to 0 (logged)",
    hud.phone == true and facts.opx_quests_off == 0 and
    H.find("vanilla: 0%.32%.0 %(the server's config%.vanilla%): .*; the phone shown$") ~= nil and
    H.count("the phone: on %-%- the missions mod's switch opx_quests_off given back to 0") == 1)
local r1 = #rttiCalls
H.run(H.now + 40000)
check("r37.2 vanilla phone: ... and left alone while the phone is on (no read, no set)", #rttiCalls == r1, #rttiCalls - r1)
-- off again: hidden, set again (said as a first set, the reason the server's answer)
H.deliver("crystal_palace:vanilla", 0, { questTracker = false, radioport = false, metroGates = true, metroTrains = true, trainScanMs = 2500, phone = false })
H.run(H.now + 1500)
check("r37.2 vanilla phone: off again -- hidden, the switch set again (logged as set by the server's answer)",
    hud.phone == false and facts.opx_quests_off == 1 and
    H.find("opx_quests_off = 1 %(set %(the server's config%.vanilla%), it was 0; read back 1%)") ~= nil)
local n0 = #scans
car("0x00000000000000A6", "Vehicle.av_public_train", 50)
H.run(H.now + 3000)
check("r36 vanilla trains: config.vanilla.metroTrains = true: no more scans, the trains are the game's own",
    #scans == n0 and not has(released, "0x00000000000000A6"), #scans - n0)
-- and back off: the sweep starts again at the server's pace (r36.4: 2500 ms)
H.deliver("crystal_palace:vanilla", 0, { questTracker = false, radioport = false, metroGates = true, metroTrains = false, trainScanMs = 2500 })
H.run(H.now + 5600)
check("r36 vanilla trains: off again: the sweep comes back (r36.4: every 2.5 s) and the train goes (and the one the player "
    .. "has got out of)", #scans - n0 >= 2 and has(released, "0x00000000000000A6") and has(released, "0x00000000000000A4"), #scans - n0)

-- a game without the APIs: refused, said (r37.2: without Open77.rtti too -- the switch cannot be read any more)
Open77.hud = nil
Open77.rtti = nil
H.deliver("crystal_palace:vanilla", 0, { questTracker = true, radioport = false, metroGates = true, metroTrains = false })
H.run(H.now + 100)
check("r36 vanilla: a game without Open77.hud: refused, logged (the rest still applied)",
    H.find("quest tracker refused: not in this game") ~= nil and H.find("; the phone refused: not in this game$") ~= nil)
H.run(H.now + 31000)
H.command("cp_vanilla", 0, {})
H.run(H.now + 100)
check("r37.2 vanilla phone: /cp_vanilla prints the phone's state (its row, the switch, the sets, reads and failures, the last "
    .. "reason)",
    H.find("vanilla: 0%.32%.0: the phone refused: not in this game, the missions mod's switch %(opx_quests_off%) set %(3 set%(s%), "
        .. "%d+ read%(s%), %d+ failure%(s%), found back at 0 1 time%(s%); last: reading: no Open77%.rtti in this game%)$") ~= nil)
check("r36 vanilla: /cp_vanilla prints the state (the trains' counts, the world query, the censuses)",
    H.find("vanilla: 0%.32%.0: quest tracker refused: not in this game, radioport blocked") ~= nil and
    H.find("the base game's trains removed round the player %(%d+ scan%(s%), %d+ seen, %d+ removed, %d+ refused, %d+ still there after a removal, %d+ failure%(s%); the world query proven, %d+ census%(es%); near the rails; %d+ tick%(s%) skipped away from the rails%)") ~= nil)
check("r36 vanilla: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
