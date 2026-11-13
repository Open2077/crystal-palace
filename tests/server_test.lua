-- crystal_palace server end-to-end test against the harness: travel, shuttle both ways (and cancelled), guards,
-- sector reports, cp_where, cp_status, disconnects. Run by run_tests.py after harness.lua and the resource's
-- shared/station.lua + shared/config.lua.
local L = CrystalPalace.layout
local P = { }            -- playerId -> { pos = {x,y,z}, bucket = n }
local notes = {}         -- playerId -> list of notification messages
local allowedPerms = {}  -- playerId -> set of permissions
local settleMs = 1800    -- how long a teleport takes to settle

local function promiseNew()
    local p = { done = false }
    function p:await()
        while not self.done do Wait(50) end
        if self.err then return nil, self.err end
        return self.value
    end
    return p
end

Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end },
    players = {
        position = function(id)
            local p = P[id]
            if not p then return nil end
            return { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket }
        end,
        positions = function()
            local out = {}
            for id, p in pairs(P) do out[id] = { x = p.pos.x, y = p.pos.y, z = p.pos.z, bucket = p.bucket } end
            return out
        end,
        get = function(id)
            local p = P[id]
            if not p then return nil end
            return { id = id, position = { x = p.pos.x, y = p.pos.y, z = p.pos.z } }
        end,
        teleport = function(id, dest, opts)
            if not P[id] then return nil, "invalid_player" end
            local pr = promiseNew()
            if opts and opts.bucket then P[id].bucket = opts.bucket end
            SetTimeout(settleMs, function()
                if not P[id] then pr.err = "player_gone" pr.done = true return end
                P[id].pos = { x = dest.x, y = dest.y, z = dest.z }
                pr.value = { x = dest.x, y = dest.y, z = dest.z, state = "settled" }
                pr.done = true
            end)
            return pr
        end,
    },
    routingBuckets = {
        getPlayer = function(id) return P[id] and P[id].bucket or nil end,
        setPlayer = function(id, b)
            if not P[id] then return false, "invalid_player" end
            P[id].bucket = b
            return true
        end,
    },
    notifications = {
        send = function(id, n)
            notes[id] = notes[id] or {}
            table.insert(notes[id], n.message)
            return 1
        end,
    },
    acl = { isAllowed = function(id, perm) return allowedPerms[id] ~= nil and allowedPerms[id][perm] == true end },
    effects = { screen = function(id, name, opts) table.insert(H.sent, { fx = name, to = id }) return true end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
}
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload })
    return true
end


local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end

local cfg = CrystalPalace.config
local function at(id, pt, bucket) P[id] = { pos = { x = pt.x, y = pt.y, z = pt.z }, bucket = bucket or 0 } end
local function sectorId(id)
    local _, s = CrystalPalace.describe(Open77.players.position(id))
    return s and s.id or nil
end

-- boot
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 10)
check("starts and logs the layout", H.find("started 0%.5%.0: build") ~= nil, H.logs[1])
check("server sky absent is logged once", H.count("not set by the server") == 1)

-- 1. cp_go from NCX
at(1, cfg.ncx.arrival, 0)
H.command("cp_go", 1)
H.run(H.now + 4000)
check("cp_go lands on the Sky Deck", sectorId(1) == "T1", sectorId(1))
check("cp_go bucket is the station's", P[1].bucket == cfg.bucket, P[1].bucket)
check("cp_go logs the arrival with timing and sector", H.find("arrived at the Sky Port in %d+ ms %(settled%).-T1 Sky Port") ~= nil)
check("cp_go sends the space sky", (function() for _, s in ipairs(H.sent) do if s.name == "crystal_palace:sky" and s.to == 1 and s.payload.on then return true end end end)())

-- 2. shuttle up from the NCX gate
at(2, { x = cfg.ncx.arrival.x + 20, y = cfg.ncx.arrival.y, z = cfg.ncx.arrival.z }, 0)
local t0 = H.now
H.command("shuttle", 2)
H.run(H.now + 3000)
check("shuttle up: boarded into the cabin", sectorId(2) == "SH", sectorId(2))
H.run(t0 + 40000)
check("shuttle up: all six steps logged", H.count("shuttle #1: player 2 up step") == #cfg.shuttle.up, H.count("shuttle #1: player 2 up step"))
check("shuttle up: docked log", H.find("shuttle #1: player 2 docked at the Sky Port") ~= nil)
check("shuttle up: liftoff shaking requested", (function() for _, s in ipairs(H.sent) do if s.fx == "drunk" and s.to == 2 then return true end end end)())
check("shuttle up: last message is the docking one", notes[2] and notes[2][#notes[2]]:find("Docked at the Sky Port") ~= nil, notes[2] and notes[2][#notes[2]])

-- 3. shuttle down from the gangway (after walking out), cooldown first
at(2, { x = -14997.5, y = 10465.0, z = 15416.05 }, cfg.bucket)
check("gangway point is T3", sectorId(2) == "T3", sectorId(2))
H.command("shuttle", 2)
H.run(H.now + 100)
check("shuttle down: cooldown refuses an immediate second flight", H.find("player 2 cannot board: the next shuttle leaves in") ~= nil)
H.run(H.now + 21000)
local t1 = H.now
H.command("shuttle", 2)
H.run(H.now + 3000)
check("shuttle down: taken into the cabin", sectorId(2) == "SH", sectorId(2))
H.run(t1 + 40000)
check("shuttle down: landed at NCX", H.find("shuttle #2: player 2 landed at NCX") ~= nil)
check("shuttle down: back in bucket 0", P[2].bucket == 0, P[2].bucket)
check("shuttle down: at the NCX arrival", math.abs(P[2].pos.x - cfg.ncx.arrival.x) < 0.1)

-- 4. shuttle down cancelled by walking out of the cabin
at(5, L.points.skyport, cfg.bucket)
H.command("shuttle", 5)
H.run(H.now + 8000)
check("cancel: in the cabin before walking out", sectorId(5) == "SH", sectorId(5))
at(5, { x = -14997.5, y = 10465.0, z = 15416.05 }, cfg.bucket)       -- walks out onto the gangway
H.run(H.now + 20000)                                                   -- two looks outside the cabin
check("cancel: flight cancelled when the player left the cabin", H.find("shuttle #3: player 5 left the cabin") ~= nil)
check("cancel: player stays on the station", P[5].bucket == cfg.bucket and sectorId(5) == "T3")

-- 5. boarding refused far from both ends
at(6, { x = 0, y = 0, z = 50 }, 0)
H.command("shuttle", 6)
H.run(H.now + 100)
check("refused far away, with the distance", H.find("player 6 cannot board: board at NCX Spaceport") ~= nil)

-- 6. guards: the Head Admin Dome without permission -> ejected to the Sky Deck; staff -> allowed
local dome
for _, s_ in ipairs(L.sectors) do if s_.id == "T2" then dome = s_ end end
local function inDome(dx, dy) return { x = dome.x + dx, y = dome.y + dy, z = dome.z0 + 1.05 } end
at(3, inDome(12, 0), cfg.bucket)
check("dome test point is T2", sectorId(3) == "T2", sectorId(3))
H.deliver("crystal_palace:sector", 3, { id = "T2" })
H.run(H.now + 3000)
check("guard: intruder logged and moved", H.find("guard: player 3 entered T2 Head Admin Dome at .- WITHOUT permission") ~= nil)
check("guard: intruder now on the Sky Deck", sectorId(3) == "T1", sectorId(3))
allowedPerms[4] = { ["crystal_palace.staff"] = true }
at(4, inDome(-12, 3), cfg.bucket)
H.deliver("crystal_palace:sector", 4, { id = "T2" })
H.run(H.now + 3000)
check("guard: staff allowed in the dome", H.find("guard: player 4 entered T2 Head Admin Dome: allowed %(crystal_palace.staff%)") ~= nil)
check("guard: staff stays", sectorId(4) == "T2", sectorId(4))
-- the 2 s server-side sweep catches a game that never reports
at(7, inDome(0, 13), cfg.bucket)
H.run(H.now + 4500)
check("guard: silent intruder caught by the sweep", H.find("guard: player 7 entered T2") ~= nil and sectorId(7) == "T1", sectorId(7))
-- the casino's back office warns like the staff area
local lb
for _, s_ in ipairs(L.sectors) do if s_.id == "LB" then lb = s_ end end
local thb = math.rad((lb.a0 + lb.a1) / 2)
at(16, { x = L.axis.x + 433 * math.cos(thb), y = L.axis.y + 433 * math.sin(thb), z = lb.z0 + 3.5 }, cfg.bucket)
check("back office test point is LB", sectorId(16) == "LB", sectorId(16))
H.deliver("crystal_palace:sector", 16, { id = "LB" })
H.run(H.now + 500)
check("guard: back office warning logged", H.find("guard: player 16 entered LB Casino back office .- without permission .-: warned") ~= nil)

-- 7. staff area warns
local staff
for _, s in ipairs(L.sectors) do if s.id == "U5" then staff = s end end
local th = math.rad((staff.a0 + staff.a1) / 2)
at(8, { x = L.axis.x + 432 * math.cos(th), y = L.axis.y + 432 * math.sin(th), z = staff.z0 + 3.5 }, cfg.bucket)
check("staff test point is U5", sectorId(8) == "U5", sectorId(8))
H.deliver("crystal_palace:sector", 8, { id = "U5" })
H.run(H.now + 500)
check("guard: staff area warning logged", H.find("guard: player 8 entered U5 Staff area .- without permission .-: warned") ~= nil)
check("guard: staff area does not move anyone", sectorId(8) == "U5")

-- 8. cp_where, cp_debug, cp_status, hello
H.command("cp_where", 8)
H.run(H.now + 100)
check("cp_where answers sector and design coordinates", notes[8] and notes[8][#notes[8]]:find("U5 Staff area  |") ~= nil and
    notes[8][#notes[8]]:find("design") ~= nil, notes[8] and notes[8][#notes[8]])
H.command("cp_debug", 8)
H.deliver("crystal_palace:sector", 8, { id = "U5" })
H.run(H.now + 600)
check("cp_debug toasts sector changes", notes[8][#notes[8]]:find("^Sector U5") ~= nil, notes[8][#notes[8]])
H.deliver("crystal_palace:hello", 8, { version = "0.5.0", build = L.build })
H.run(H.now + 100)
check("hello logged with the game's version", H.find("hello: player 8's game runs crystal_palace 0%.5%.0") ~= nil)
H.command("cp_status", 0)
H.run(H.now + 100)
check("cp_status lists flights", H.find("status: shuttle #2 player 2 down: landed") ~= nil)
H.run(H.now + 61000)
check("where lines every minute", H.find("where: player 8 in U5 Staff area") ~= nil)

-- 9. disconnect mid-flight
at(9, cfg.ncx.arrival, 0)
H.command("shuttle", 9)
H.run(H.now + 6000)
P[9] = nil
H.handlers["playerDropped"] = H.handlers["playerDropped"]
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 9 fn() end
H.run(H.now + 40000)
check("disconnect mid-flight is logged and cleaned", H.find("player 9 disconnected mid%-flight") ~= nil)
-- 10. a server build whose teleport answers no promise: the move is followed by watching the position
local realTeleport = Open77.players.teleport
Open77.players.teleport = function(id, dest, opts)
    if opts and opts.bucket then P[id].bucket = opts.bucket end
    SetTimeout(1500, function() P[id].pos = { x = dest.x, y = dest.y, z = dest.z } end)
    return true
end
at(10, cfg.ncx.arrival, 0)
H.command("cp_go", 10)
H.run(H.now + 4000)
Open77.players.teleport = realTeleport
check("no promise: watched into place and logged", H.find("player 10: the teleport answered boolean, not a promise") ~= nil and
    H.find("player 10 arrived at the Sky Port in %d+ ms %(position%)") ~= nil)

-- 11. the Grand Hotel: check-in, private copies, guests, visits, the corridor, the suites, check-out, rejoin, disconnect
local hc = cfg.hotel
local HT = L.hotel
local function room(id) return (CrystalPalace.hotelRoomAt(Open77.players.position(id))) end
local function lastNote(id) return notes[id] and notes[id][#notes[id]] or "" end
at(11, L.points.skyport, cfg.bucket)
H.command("room", 11, {})
H.run(H.now + 3000)
check("hotel: /room checks the first guest into room 1", H.find("hotel: player 11 checked in to room 1") ~= nil)
check("hotel: guest 11 is inside room 1", room(11) == 1, room(11))
check("hotel: guest 11 is in room 1's copy", P[11].bucket == hc.roomBucketBase + 1, P[11].bucket)
check("hotel: welcome note names the room", lastNote(11):find("Room 1 is yours") ~= nil, lastNote(11))
-- a stranger walks into room 1: a copy of their own
at(12, HT.rooms[1], cfg.bucket)
H.run(H.now + 1500)
check("hotel: a stranger in room 1 gets a private copy", P[12].bucket == hc.privateBucketBase + 12, P[12].bucket)
check("hotel: the move is logged", H.find("hotel: player 12 entered room 1: bucket 77 %-> " .. (hc.privateBucketBase + 12)) ~= nil)
-- invited: the stranger joins the owner's copy at once
H.command("room", 11, { "invite", "12" })
H.run(H.now + 1500)
check("hotel: invitation logged", H.find("hotel: player 11 invited player 12 to room 1") ~= nil)
check("hotel: the guest now shares room 1's copy", P[12].bucket == hc.roomBucketBase + 1, P[12].bucket)
check("hotel: the guest was told how to visit", lastNote(12):find("/room visit 11") ~= nil, lastNote(12))
-- back in the corridor: the station's bucket
local w1 = HT.wings[1]
local thc = math.rad(w1.lobby - w1.dir * w1.pitch * 0.5)
at(12, { x = L.axis.x + 423 * math.cos(thc), y = L.axis.y + 423 * math.sin(thc), z = HT.floor + 0.05 }, hc.roomBucketBase + 1)
H.run(H.now + 1500)
check("hotel: the corridor is the station's bucket again", P[12].bucket == cfg.bucket, P[12].bucket)
-- visit: straight into the host's copy
H.command("room", 12, { "visit", "11" })
H.run(H.now + 3000)
check("hotel: /room visit takes the guest into room 1's copy", room(12) == 1 and P[12].bucket == hc.roomBucketBase + 1,
    tostring(room(12)) .. " " .. tostring(P[12].bucket))
-- uninvited: back to a private copy where they stand
H.command("room", 11, { "uninvite", "12" })
H.run(H.now + 1500)
check("hotel: uninvited guest falls back to a private copy", P[12].bucket == hc.privateBucketBase + 12, P[12].bucket)
-- a second guest gets the next room; the numbers run odd/even across the corridor
at(13, L.points.skyport, cfg.bucket)
H.command("room", 13, {})
H.run(H.now + 3000)
check("hotel: the next guest gets room 2", room(13) == 2 and P[13].bucket == hc.roomBucketBase + 2, tostring(room(13)))
-- the older suites are private copies too
local u4
for _, s_ in ipairs(L.sectors) do if s_.id == "U4" then u4 = s_ end end
local ths = math.rad((u4.a0 + u4.a1) / 2 + 0.6)
at(14, { x = L.axis.x + 419 * math.cos(ths), y = L.axis.y + 419 * math.sin(ths), z = u4.z0 + 3.5 }, cfg.bucket)
H.run(H.now + 1500)
check("hotel: a suite is a private copy", P[14].bucket == hc.privateBucketBase + 14, P[14].bucket)
-- away from the station: refused with directions
at(17, cfg.ncx.arrival, 0)
H.command("room", 17, {})
H.run(H.now + 500)
check("hotel: /room away from the station points to the shuttle", lastNote(17):find("Take the shuttle") ~= nil, lastNote(17))
check("hotel: nobody was checked in from Night City", H.find("hotel: player 17 checked in") == nil)
-- check-out: room 1 is free again, whoever stands in it gets a private copy
at(12, HT.rooms[1], hc.privateBucketBase + 12)
H.command("room", 11, { "leave" })
H.run(H.now + 1500)
check("hotel: check-out logged", H.find("hotel: room 1 released %(player 11 checked out%)") ~= nil)
check("hotel: the former owner, still inside, is alone in a private copy", P[11].bucket == hc.privateBucketBase + 11, P[11].bucket)
H.command("room", 18, {})          -- player 18 does not exist yet: nothing breaks
at(18, L.points.skyport, cfg.bucket)
H.command("room", 18, {})
H.run(H.now + 3000)
check("hotel: the freed room 1 goes to the next guest", room(18) == 1 and P[18].bucket == hc.roomBucketBase + 1, tostring(room(18)))
-- rejoin inside a room (join spawn off): back into the right copy where they stand, not sent to the Sky Deck
H.command("cp_spawn", 0, { "off" })
H.run(H.now + 10)
check("spawn: cp_spawn off is logged", H.find("join spawn switched off by the console") ~= nil)
at(19, HT.rooms[7], 0)
TriggerEvent("onPlayerReady", 19)
H.run(H.now + 2500)
H.command("cp_spawn", 0, { "on" })
H.run(H.now + 10)
check("hotel: a rejoin inside room 7 goes into a private copy", P[19].bucket == hc.privateBucketBase + 19, P[19].bucket)
check("hotel: the rejoin did not move them", room(19) == 7, room(19))
check("hotel: rejoin logged", H.find("hotel: player 19 rejoined in room 7") ~= nil)
-- disconnect releases the room
P[13] = nil
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 13 fn() end
H.run(H.now + 100)
check("hotel: a disconnect releases the room", H.find("hotel: room 2 released %(player 13 disconnected%)") ~= nil)
-- the west wing past 180 degrees resolves, rooms 237..500
local last = HT.rooms[500]
check("hotel: room 500 (west wing, past 180 degrees) resolves", CrystalPalace.hotelRoomAt(last) == 500, CrystalPalace.hotelRoomAt(last))
H.command("cp_rooms", 0)
H.command("cp_status", 0)
H.run(H.now + 200)
check("hotel: cp_rooms and cp_status summarise the hotel", H.find("hotel: 1 of 500 rooms taken") ~= nil and
    H.find("status: hotel 1/500 rooms taken") ~= nil)
check("hotel: the load line reports the server's APIs",
    H.find("hotel: 500 rooms in 2 wings.-bucket read yes, bucket move yes, sky per bucket yes") ~= nil)
-- a server without a bucket move: a teleport on the spot carries the bucket (said once)
local savedSet = Open77.routingBuckets.setPlayer
Open77.routingBuckets.setPlayer = nil
at(21, HT.rooms[9], cfg.bucket)
H.run(H.now + 1500)
at(22, HT.rooms[11], cfg.bucket)
H.run(H.now + 1500)
check("hotel: no bucket move -> a teleport on the spot carries the private copy",
    P[21].bucket == hc.privateBucketBase + 21 and P[22].bucket == hc.privateBucketBase + 22,
    tostring(P[21].bucket) .. " " .. tostring(P[22].bucket))
check("hotel: the missing bucket move is said once", H.count("no routingBuckets.setPlayer") == 1, H.count("no routingBuckets.setPlayer"))
Open77.routingBuckets.setPlayer = savedSet
-- a server without routing buckets at all: nobody is moved, nothing breaks, said once
local savedRB = Open77.routingBuckets
Open77.routingBuckets = nil
at(23, HT.rooms[13], cfg.bucket)
local okU, resU = pcall(CrystalPalace.hotelUpdate, 23, Open77.players.position(23), "test")
H.run(H.now + 2500)
check("hotel: no routing buckets -> no move and no error", okU and resU == nil and P[23].bucket == cfg.bucket,
    tostring(okU) .. " " .. tostring(resU) .. " " .. tostring(P[23].bucket))
check("hotel: the missing bucket API is said once", H.count("has no Open77.routingBuckets.getPlayer") == 1,
    H.count("has no Open77.routingBuckets.getPlayer"))
Open77.routingBuckets = savedRB

-- 12. the join spawn: every joiner starts at Here on the Sky Deck, in the station's bucket
local SP = cfg.spawn.point
local function atSpawn(id) return P[id] ~= nil and CrystalPalace.distance(P[id].pos, SP) < 0.5 end
local function posOf(id) return P[id] and ("%.1f %.1f %.1f b%s"):format(P[id].pos.x, P[id].pos.y, P[id].pos.z, tostring(P[id].bucket)) or "gone" end
local WATSON = { x = -1430.26, y = 1257.66, z = 23.09 }       -- where a gamemode's own join spawn would put them
check("spawn: the start line names the point, bucket and sector",
    H.find("join spawn: on %-%- every joiner starts at Here %(%-14997%.1 10479%.9 15416%.0 heading 359%.3%) in bucket 77, T1 Sky Port") ~= nil)
check("shuttle: the start line names both commands", H.find("shuttle: /shuttle and /cp_shuttle open to everyone; down from anywhere") ~= nil)
-- a joiner at NCX
at(30, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "30", "")
H.run(H.now + 6000)
check("spawn: a joiner at NCX is placed at Here", atSpawn(30), posOf(30))
check("spawn: ... in the station's bucket", P[30].bucket == cfg.bucket, P[30].bucket)
check("spawn: ... on the Sky Deck (T1)", sectorId(30) == "T1", sectorId(30))
check("spawn: the join is logged step by step", H.find("join: player 30's gate opened %(no detail%); first seen at %-2380") ~= nil and
    H.find("join: player 30: placing them at Here") ~= nil and H.find("join: player 30 placed at Here .-T1 Sky Port") ~= nil)
check("spawn: welcome toast names /shuttle", lastNote(30):find("/shuttle takes you down to NCX Spaceport") ~= nil, lastNote(30))
check("spawn: the space sky is sent on arrival", (function() for _, s in ipairs(H.sent) do
    if s.name == "crystal_palace:sky" and s.to == 30 and s.payload.on then return true end end end)())
H.run(H.now + 21000)
check("spawn: the guard ends quietly", H.find("join: player 30: placed at Here, ") ~= nil)
-- another resource moves them off the station after the spawn: put back
at(31, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "31", "")
H.run(H.now + 5000)
check("spawn: player 31 placed", atSpawn(31), posOf(31))
at(31, WATSON, 0)
H.run(H.now + 5000)
check("spawn: a later move off the station by another resource is put back", atSpawn(31) and P[31].bucket == cfg.bucket, posOf(31))
check("spawn: the put-back says where they had been put", H.find("join: player 31 was moved off the station to %-1430%.3 1257%.7 23%.1 .-Putting them back %(1/2%)") ~= nil)
-- another resource's spawn lands first, during the wait: waited out, then placed
at(32, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "32", "")
H.run(H.now + 500)
at(32, WATSON, 0)
H.run(H.now + 6000)
check("spawn: an earlier move is waited out and they are still placed", atSpawn(32), posOf(32))
check("spawn: the earlier move is logged", H.find("join: player 32 was moved 1 time by something else before the spawn") ~= nil)
-- something keeps moving them: two put-backs, then a clear message
at(33, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "33", "")
H.run(H.now + 5000)
for _ = 1, 3 do
    at(33, WATSON, 0)
    H.run(H.now + 5000)
end
check("spawn: gives up after 2 put-backs and says what to switch off",
    H.find("join: player 33 was moved off the station AGAIN .- gave up after 2 put%-backs: switch off") ~= nil)
-- the player's own /shuttle during the guard is not undone
at(34, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "34", "")
H.run(H.now + 5000)
H.command("shuttle", 34)
H.run(H.now + 45000)
check("spawn: /shuttle during the guard is not put back", H.find("shuttle #%d+: player 34 landed at NCX") ~= nil and
    H.find("join: player 34: placed at Here %(then moved on by crystal_palace itself%)") ~= nil and P[34].bucket == 0, posOf(34))
-- a player still respawning is not moved until alive
local lifeOf = {}
Open77.players.getLifeState = function(id) return { phase = lifeOf[id] or "alive" } end
at(35, cfg.ncx.arrival, 0)
lifeOf[35] = "respawnpending"
TriggerEvent("onPlayerReady", "35", "")
H.run(H.now + 4000)
check("spawn: not moved while respawning", not atSpawn(35), posOf(35))
lifeOf[35] = "alive"
H.run(H.now + 5000)
check("spawn: placed once alive", atSpawn(35), posOf(35))
Open77.players.getLifeState = nil
-- a refused move is tried again
local realTp = Open77.players.teleport
local refusedOnce = false
Open77.players.teleport = function(id, dest, opts)
    if id == 36 and not refusedOnce then refusedOnce = true return nil, "transition_in_progress" end
    return realTp(id, dest, opts)
end
at(36, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "36", "")
H.run(H.now + 8000)
Open77.players.teleport = realTp
check("spawn: a refused move is tried again", atSpawn(36) and
    H.find("join: player 36: the move to Here was refused %(transition_in_progress%), trying again in 1000 ms %(1/10%)") ~= nil, posOf(36))
-- leaving during the join spawn
at(37, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "37", "")
H.run(H.now + 500)
P[37] = nil
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 37 fn() end
H.run(H.now + 5000)
check("spawn: a disconnect during the join spawn is logged", H.find("join: player 37 left during the join spawn") ~= nil)
-- already standing at Here in the station's bucket (somebody restored them there): not moved
at(39, SP, cfg.bucket)
local moves0 = CrystalPalace.movesOf(39)
TriggerEvent("onPlayerReady", "39", "playerstate:restored")
H.run(H.now + 4000)
check("spawn: already at Here in bucket 77 -> not moved", CrystalPalace.movesOf(39) == moves0 and
    H.find("join: player 39 already stands at Here in bucket 77") ~= nil)
check("spawn: the gate's detail is logged", H.find("join: player 39's gate opened %(playerstate:restored%)") ~= nil)
-- /cp_spawn <id>
at(38, cfg.ncx.arrival, 0)
H.command("cp_spawn", 0, { "38" })
H.run(H.now + 3000)
check("cp_spawn places a player at Here", atSpawn(38) and H.find("cp_spawn: player 38 placed at Here") ~= nil, posOf(38))
H.command("cp_status", 0)
H.run(H.now + 100)
check("cp_status lists the joins", H.find("status: join player 30: placed at Here") ~= nil)

-- 13. the shuttle down from anywhere on the station, a look outside the cabin, no cabin, a failed landing, the alias
at(40, L.points.oldArrival, cfg.bucket)
check("shuttle anywhere: the test point is L1", sectorId(40) == "L1", sectorId(40))
H.command("shuttle", 40)
H.run(H.now + 45000)
check("shuttle anywhere: /shuttle in the arrivals hall flies down and lands at NCX",
    H.find("shuttle #%d+: player 40 boards at L1") ~= nil and H.find("shuttle #%d+: player 40 landed at NCX") ~= nil and
    P[40].bucket == 0, posOf(40))
at(41, L.points.skyport, cfg.bucket)
H.command("shuttle", 41)
H.run(H.now + 8000)
at(41, { x = -14997.5, y = 10465.0, z = 15416.05 }, cfg.bucket)       -- steps out onto the gangway...
H.run(H.now + 5000)
at(41, cfg.station.cabin, cfg.bucket)                                 -- ...and back in
H.run(H.now + 30000)
check("shuttle: one look outside the cabin does not cancel the flight", H.find("player 41 is outside the cabin at step") ~= nil and
    H.find("shuttle #%d+: player 41 landed at NCX") ~= nil, posOf(41))
local realTp2 = Open77.players.teleport
Open77.players.teleport = function(id, dest, opts)
    if id == 42 and dest == cfg.station.cabin then return nil, "bucket_change_failed" end
    return realTp2(id, dest, opts)
end
at(42, L.points.skyport, cfg.bucket)
H.command("shuttle", 42)
H.run(H.now + 45000)
Open77.players.teleport = realTp2
check("shuttle: a cabin that cannot be reached does not stop the flight",
    H.find("player 42 could not be taken into the cabin %(bucket_change_failed%): flying without it") ~= nil and
    H.find("shuttle #%d+: player 42 landed at NCX") ~= nil and P[42].bucket == 0, posOf(42))
local realTp3 = Open77.players.teleport
local failedOnce = false
Open77.players.teleport = function(id, dest, opts)
    if id == 43 and dest == cfg.ncx.arrival and not failedOnce then
        failedOnce = true
        local pr = {}
        function pr:await() Wait(500) return nil, "settle_timeout" end
        return pr
    end
    return realTp3(id, dest, opts)
end
at(43, L.points.skyport, cfg.bucket)
H.command("shuttle", 43)
H.run(H.now + 50000)
Open77.players.teleport = realTp3
check("shuttle: a failed landing is tried again",
    H.find("player 43: landing at NCX failed %(settle_timeout%): trying again in 3 s %(1/1%)") ~= nil and
    H.find("shuttle #%d+: player 43 landed at NCX after [%d%.]+ s %(try 2%)") ~= nil and P[43].bucket == 0, posOf(43))
at(44, cfg.ncx.arrival, 0)
H.command("cp_shuttle", 44)
H.run(H.now + 3000)
check("shuttle: /cp_shuttle is the same command", sectorId(44) == "SH", sectorId(44))
H.run(H.now + 40000)
check("shuttle: /cp_shuttle flight docks", H.find("shuttle #%d+: player 44 docked at the Sky Port") ~= nil)
-- the client's settle budget: the longest for a far move, the default for a hop on the station
check("travel: a hop on the station keeps the default settle budget",
    H.find("travel: player 41 %-> the shuttle cabin .- settle budget 12 s") ~= nil)
-- a move the platform gives up on but that lands anyway: found by its position, and its bucket put right
local realTp4 = Open77.players.teleport
Open77.players.teleport = function(id, dest, opts)
    if id ~= 45 then return realTp4(id, dest, opts) end
    local before = P[id].bucket
    if opts and opts.bucket then P[id].bucket = opts.bucket end
    local pr = {}
    function pr:await()
        Wait(1000)
        P[id].bucket = before                 -- the platform puts the old bucket back when it gives up...
        SetTimeout(1500, function() P[id].pos = { x = dest.x, y = dest.y, z = dest.z } end)   -- ...and the body lands later
        return nil, "settle_timeout"
    end
    return pr
end
at(45, cfg.ncx.arrival, 0)
H.command("cp_go", 45)
H.run(H.now + 8000)
Open77.players.teleport = realTp4
check("travel: a far move gets the platform's longest settle budget",
    H.find("travel: player 45 %-> the Sky Port %(cp_go%): moving to .- settle budget 30 s") ~= nil)
check("travel: a move that lands after the platform gave up is found, and its bucket put right",
    sectorId(45) == "T1" and P[45].bucket == cfg.bucket and
    H.find("travel: player 45 reached the Sky Port after the move itself gave up %(settle_timeout%): bucket 77 set again") ~= nil,
    posOf(45))
check("travel: ...and counts as arrived", lastNote(45):find("Welcome aboard") ~= nil, lastNote(45))
check("no task errors", (H.errors or 0) == 0, H.errors)

return results
end

return T
