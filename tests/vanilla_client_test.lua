-- crystal_palace client: the base game's pieces turned off (client/vanilla.lua, r36): the quest tracker, the radioport,
-- the metro gates' prompts, the base game's trains on the NCART rails; the server's config.vanilla applied when it
-- answers. Run by run_tests.py after harness.lua and shared/station.lua, with client/vanilla.lua. Open77.hud,
-- Open77.input, Open77.world and Open77.vehicles are stand-ins that record every claim; the vehicles round the player are
-- a list the test changes (engine-spawned cars, the base game's trains, one the player sits in).
local calls = {}
local hud, blocked, devices = {}, {}, {}
local sent = {}
-- the engine's vehicles round the player: engineEntity -> description (as Open77.vehicles.adoptable answers them)
local around, offered, released, scans = {}, {}, {}, {}
local function car(id, record, dist, extra)
    local c = { engineEntity = id, record = record, recordId = "0x0", adoptable = record ~= "", distance = dist, speed = 20,
                speedKph = 72, position = { x = 0, y = 0, z = 0 } }
    for k, v in pairs(extra or {}) do c[k] = v end
    around[id] = c
end
local mounted = nil
Open77 = {
    hud = { setVisible = function(c, v) calls[#calls + 1] = { "hud", c, v } hud[c] = v return true, v end },
    input = { setActionBlocked = function(a, b) calls[#calls + 1] = { "input", a, b } blocked[a] = b return true end },
    world = {
        setDeviceInteractionEnabled = function(t, e) calls[#calls + 1] = { "dev", t, e } devices[t] = e return true end,
        clearDeviceInteraction = function(t) calls[#calls + 1] = { "clear", t } devices[t] = nil return true end,
    },
    vehicles = {
        adoptable = function(o)
            scans[#scans + 1] = { radius = o.radius, limit = o.limit, at = H.now }
            local out = {}
            for _, c in pairs(around) do
                if c.distance <= o.radius then out[#out + 1] = c offered[c.engineEntity] = H.now end
            end
            table.sort(out, function(a, b) return a.distance < b.distance end)
            while #out > o.limit do table.remove(out) end
            return out
        end,
        releaseAdopted = function(id)
            if not offered[id] or H.now - offered[id] > 60000 then return false, "not_offered" end
            if id == mounted then return false, "player_mounted" end
            released[#released + 1] = id
            around[id] = nil
            offered[id] = nil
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
H.run(H.now + 200)
check("r36 vanilla: at the start the quest tracker is hidden, the radioport's wheel blocked, the metro gates' prompts off, "
    .. "the base game's trains removed round the player (logged)",
    hud.questTracker == false and blocked.PocketRadioWheel == true and devices.DataTerm == false and
    H.find("vanilla: 0%.31%.0 %(start%): quest tracker hidden; radioport blocked; metro gates' prompts off; the base game's trains removed round the player") ~= nil, calls)
check("r36 vanilla: the server is asked for its config.vanilla", sent[1] and sent[1].name == "crystal_palace:vanilla?")

-- the base game's trains: an ambient public train 60 m away and one 150 m away, the metro ride's train, a taxi (left
-- alone), a car whose record the client cannot name (left alone)
car("0x00000000000000A1", "Vehicle.av_public_train", 60)
car("0x00000000000000A2", "Vehicle.av_public_train_b", 150)
car("0x00000000000000A3", "Vehicle.ue_metro_train", 40)
car("0x00000000000000C1", "Vehicle.v_standard2_villefort_cortes_police", 12)
car("0x00000000000000C2", "", 20)
H.run(H.now + 2200)
check("r36 vanilla trains: the near scan (90 m) and the far scan (200 m) alternate, 32 at most",
    #scans >= 2 and scans[1].radius == 90 and scans[2].radius == 200 and scans[1].limit == 32, scans)
check("r36 vanilla trains: every base game train is handed back to the population system (the ambient public trains, "
    .. "the metro ride's train), near and far",
    has(released, "0x00000000000000A1") and has(released, "0x00000000000000A2") and has(released, "0x00000000000000A3"), released)
check("r36 vanilla trains: the other cars are left alone (a police car, an unnamed one)",
    not has(released, "0x00000000000000C1") and not has(released, "0x00000000000000C2") and #released == 3, released)
check("r36 vanilla trains: each removal is logged (record, distance, speed)",
    H.find("vanilla: the base game's train Vehicle%.ue_metro_train %(0x00000000000000A3%) 40 m away, 72 km/h: removed from this game") ~= nil)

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
    H.find("vanilla: 0%.31%.0 %(the server's config%.vanilla%): quest tracker hidden; radioport blocked; metro gates' prompts the game's own; the base game's trains the game's own") ~= nil)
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
check("r36 vanilla: /cp_vanilla prints the state (the trains' counts too)",
    H.find("vanilla: 0%.31%.0: quest tracker refused: not in this game, radioport blocked") ~= nil and
    H.find("the base game's trains removed round the player %(%d+ scan%(s%), %d+ seen, 6 removed, %d+ refused") ~= nil)
check("r36 vanilla: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
