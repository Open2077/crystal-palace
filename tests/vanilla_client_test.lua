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
Open77 = {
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
function TriggerServerEvent(name, payload) sent[#sent + 1] = { name = name, payload = payload } return true end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local function has(list, v) for _, x in ipairs(list) do if x == v then return true end end return false end
local function count(list, v) local n = 0 for _, x in ipairs(list) do if x == v then n = n + 1 end end return n end
probeFails = 1
H.run(H.now + 200)
check("r36 vanilla: at the start the quest tracker is hidden, the radioport's wheel blocked, the metro gates' prompts off, "
    .. "the base game's trains removed round the player (logged)",
    hud.questTracker == false and blocked.PocketRadioWheel == true and devices.DataTerm == false and
    H.find("vanilla: 0%.31%.1 %(start%): quest tracker hidden; radioport blocked; metro gates' prompts off; the base game's trains removed round the player") ~= nil, calls)
check("r36 vanilla: the server is asked for its config.vanilla", sent[1] and sent[1].name == "crystal_palace:vanilla?")
check("r36.2 vanilla trains: the world query asked at the start; a refused probe is logged (asked again in 5 s)",
    #nearbys >= 1 and nearbys[1].radius == 5 and
    H.find("the world query is not ready %(the start, ask 1%): part_layout_not_proven %-%- asked again in 5 s") ~= nil, nearbys)
H.run(H.now + 5600)
check("r36.2 vanilla trains: ... then proven by the next 5 m look (logged), never more often than every 5 s",
    layoutProven and #nearbys == 2 and H.find("the world query is ready %(before the scan: proven by a 5 m look round the player, ask 2") ~= nil,
    #nearbys)

-- the base game's trains: an ambient public train 60 m away and one 150 m away, the metro ride's train, a taxi (left
-- alone), a car whose record the client cannot name (left alone, said once)
car("0x00000000000000A1", "Vehicle.av_public_train", 60)
car("0x00000000000000A2", "Vehicle.av_public_train_b", 150)
car("0x00000000000000A3", "Vehicle.ue_metro_train", 30)
car("0x00000000000000C1", "Vehicle.v_standard2_villefort_cortes_police", 12)
car("0x00000000000000C2", "", 20)
local s0 = #scans
H.run(H.now + 2200)
local radii = {}
for i = s0 + 1, #scans do radii[#radii + 1] = scans[i].radius end
check("r36.2 vanilla trains: a 40 m look every tick (500 ms) and a wider one in turn (90, 150, 200 m), 32 at most",
    #radii >= 6 and count(radii, 40) >= 4 and #radii - count(radii, 40) >= 2 and
    (function() for _, r in ipairs(radii) do if r ~= 40 and r ~= 90 and r ~= 150 and r ~= 200 then return false end end return true end)()
    and scans[#scans].limit == 32, radii)
check("r36 vanilla trains: every base game train is handed back to the population system (the ambient public trains, "
    .. "the metro ride's train), near and far",
    has(released, "0x00000000000000A1") and has(released, "0x00000000000000A2") and has(released, "0x00000000000000A3"), released)
check("r36 vanilla trains: the other cars are left alone (a police car, an unnamed one)",
    not has(released, "0x00000000000000C1") and not has(released, "0x00000000000000C2") and #released == 3, released)
check("r36 vanilla trains: each removal is logged (record, distance, speed, the look that found it)",
    H.find("vanilla: the base game's train Vehicle%.ue_metro_train %(0x00000000000000A3%) 30 m away, 72 km/h %(the 40 m look%): removed from this game") ~= nil)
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
H.run(H.now + 1100)
check("r36.2 vanilla trains: in a street of 70 parked cars a 200 m look misses the train beside the player (Open77's 64 / 32) "
    .. "-- the 40 m look finds it and it goes, and a quest's monorail train too",
    not wideHasTrain and has(released, "0x00000000000000B1") and has(released, "0x00000000000000B2"), wideHasTrain)
for i = 1, 70 do gone(("0x0000000000000P%02d"):format(i)) end

-- r36.2: a train the population system will not take: removed, offered again -- said, and removed again
sticky["0x00000000000000D1"] = true
car("0x00000000000000D1", "Vehicle.av_public_train_b", 45)
H.run(H.now + 4600)
check("r36.2 vanilla trains: a train still there after its removal is logged (seconds after, distance) and removed again",
    count(released, "0x00000000000000D1") >= 2 and
    H.find("the base game's train Vehicle%.av_public_train_b %(0x00000000000000D1%) is still there %d+%.%d s after its removal, 45 m away") ~= nil,
    count(released, "0x00000000000000D1"))
sticky["0x00000000000000D1"] = nil
gone("0x00000000000000D1")

-- r36.2: the census every 30 s: each class said once; a train-like one the vehicle scan does not offer, said
car("0x00000000000000E1", "", 70, { className = "notAVehicle" })            -- what adoptable never lists
around["0x00000000000000E1"].className = "vehicleTrainObjectX"
local adopt = Open77.vehicles.adoptable
Open77.vehicles.adoptable = function(o)                                     -- this one is never offered
    local list, why = adopt(o)
    if type(list) ~= "table" then return list, why end
    local out = {}
    for _, c in ipairs(list) do if c.engineEntity ~= "0x00000000000000E1" then out[#out + 1] = c end end
    return out
end
H.run(H.now + 31000)
check("r36.2 vanilla trains: the census says each class once (the police car's vehicleCarBaseObject)",
    H.count("the census %(every 30 s, 150 m%): vehicleCarBaseObject first seen") == 1)
check("r36.2 vanilla trains: ... and a train-like vehicle the scan does not offer, by its class (it cannot be removed this way)",
    H.find("a vehicleTrainObjectX %(0x00000000000000E1%) 70 m away %-%- the vehicle scan does NOT offer it") ~= nil)
Open77.vehicles.adoptable = adopt
gone("0x00000000000000E1")

-- one the player sits in: Open77 refuses it; said once, the others still go
mounted = "0x00000000000000A4"
car("0x00000000000000A4", "Vehicle.ue_metro_train", 1)
car("0x00000000000000A5", "Vehicle.av_public_train", 30)
H.run(H.now + 2200)
check("r36 vanilla trains: a train the player sits in is refused by Open77 (logged once), another one still goes",
    not has(released, "0x00000000000000A4") and has(released, "0x00000000000000A5") and
    H.count("removing Vehicle%.ue_metro_train failed: player_mounted") == 1)
mounted = nil

-- the server's answer: the metro gates' prompts back (the owner's choice), the trains left to the game
H.deliver("crystal_palace:vanilla", 0, { questTracker = false, radioport = false, metroGates = true, metroTrains = true, trainScanMs = 500 })
H.run(H.now + 100)
check("r36 vanilla: the server's config.vanilla applied: the metro gates' prompts the game's own again (the claim cleared)",
    devices.DataTerm == nil and hud.questTracker == false and blocked.PocketRadioWheel == true and
    H.find("vanilla: 0%.31%.1 %(the server's config%.vanilla%): quest tracker hidden; radioport blocked; metro gates' prompts the game's own; the base game's trains the game's own") ~= nil)
local n0 = #scans
car("0x00000000000000A6", "Vehicle.av_public_train", 50)
H.run(H.now + 3000)
check("r36 vanilla trains: config.vanilla.metroTrains = true: no more scans, the trains are the game's own",
    #scans == n0 and not has(released, "0x00000000000000A6"), #scans - n0)
-- and back off: the sweep starts again at the server's pace (500 ms)
H.deliver("crystal_palace:vanilla", 0, { questTracker = false, radioport = false, metroGates = true, metroTrains = false, trainScanMs = 500 })
H.run(H.now + 1600)
check("r36 vanilla trains: off again: the sweep comes back (every 500 ms) and the train goes (and the one the player "
    .. "has got out of)", #scans - n0 >= 3 and has(released, "0x00000000000000A6") and has(released, "0x00000000000000A4"), #scans - n0)

-- a game without the APIs: refused, said
Open77.hud = nil
H.deliver("crystal_palace:vanilla", 0, { questTracker = true, radioport = false, metroGates = true, metroTrains = false })
H.run(H.now + 100)
check("r36 vanilla: a game without Open77.hud: refused, logged (the rest still applied)",
    H.find("quest tracker refused: not in this game") ~= nil)
H.command("cp_vanilla", 0, {})
H.run(H.now + 100)
check("r36 vanilla: /cp_vanilla prints the state (the trains' counts, the world query, the censuses)",
    H.find("vanilla: 0%.31%.1: quest tracker refused: not in this game, radioport blocked") ~= nil and
    H.find("the base game's trains removed round the player %(%d+ scan%(s%), %d+ seen, %d+ removed, %d+ refused, %d+ still there after a removal, %d+ failure%(s%); the world query proven, %d+ census%(es%)%)") ~= nil)
check("r36 vanilla: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
