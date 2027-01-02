-- crystal_palace server end-to-end test against the harness: travel, shuttle both ways (and cancelled), guards,
-- sector reports, cp_where, cp_status, disconnects. Run by run_tests.py after harness.lua and the resource's
-- shared/station.lua + shared/config.lua.
local L = CrystalPalace.layout
-- r36: the join spawn ships off (the spawn menu takes its place: spawn_menu_server_test.lua); its own tests switch it on
CrystalPalace.config.spawn.onJoin = true
local P = { }            -- playerId -> { pos = {x,y,z}, bucket = n }
local notes = {}         -- playerId -> list of notification messages
local allowedPerms = {}  -- playerId -> set of permissions
PNAMES = {}              -- playerId -> the name Open77.players.get answers (none: the monitor shows #id)
local settleMs = 1800    -- how long a teleport takes to settle
ANIM = { n = 0, calls = {}, active = {}, stopped = {}, refuse = nil, refuseNext = {} }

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
            return { id = id, position = { x = p.pos.x, y = p.pos.y, z = p.pos.z }, name = PNAMES[id] }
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
    -- the platform's placed postures: the body is moved to the anchor (at most 5 m away), the handle stops it
    animations = {
        playAt = function(id, profile, pos, yaw, opts)
            if not P[id] then return nil, "invalid_player" end
            if ANIM.refuse then return nil, ANIM.refuse end
            if ANIM.refuseNext[id] then local r = ANIM.refuseNext[id] ANIM.refuseNext[id] = nil return nil, r end
            if CrystalPalace.distance(P[id].pos, pos) > 5.0 then return nil, "anchor_too_far" end
            ANIM.n = ANIM.n + 1
            local handle = "pb-" .. ANIM.n
            ANIM.calls[#ANIM.calls + 1] = { id = id, profile = profile, pos = pos, yaw = yaw, opts = opts, handle = handle }
            ANIM.active[handle] = id
            SetTimeout(300, function() if P[id] and ANIM.active[handle] then P[id].pos = { x = pos.x, y = pos.y, z = pos.z } end end)
            return { playbackId = handle, anchor = { x = pos.x, y = pos.y, z = pos.z, yaw = yaw }, active = true }
        end,
        stopAt = function(handle)
            ANIM.stopped[#ANIM.stopped + 1] = handle
            ANIM.active[handle] = nil
            return true
        end,
    },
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
check("starts and logs the layout", H.find("started 0%.26%.0: build r44") ~= nil, H.logs[1])
-- r22: the guards and the sectors each holds (the deploy kit checks the VIP rooms' guard and that none is unset)
check("logs its guards: the VIP rooms' guard holds the three VIP rooms, every guarded sector has settings (r37.3: the Sky Studio's, staff only)",
    H.find("guards: crew 1 %(eject%), dome 3 %(eject%), maintenance 1 %(eject%), residences 11 %(eject%), staff 2 %(warn%), studio 1 %(out%), vip 3 %(out%)$") ~= nil
    and H.find("NO SETTINGS") == nil, H.logs[2])
check("server sky absent is logged once", H.count("not set by the server") == 1)
-- r26: the airlock module loads with the rest (its own tests: airlock_server_test.lua); this stand-in server has no
-- package audio and no effects registry, which its start line says
check("r26: the airlock's start line with the others: D028 (r27: its crevices' jets and vapour), the sounds played by the games (r26b), the effects API this server lacks",
    H.find("airlock: on %-%- 3 door%(s%): D028 sky deck gate %(arrivals from its front, 28 jets: 16 up the sides, 6 over and 6 "
        .. "under the leaf, both faces; 4 vapour%), D713 sky deck gate 2 %(.-%), D715 sky deck gate 3 %(.-%); .-sounds each "
        .. "game's own %(cues .-NO Open77%.effects") ~= nil)

-- 1. cp_go from NCX
at(1, cfg.ncx.arrival, 0)
H.command("cp_go", 1)
H.run(H.now + 4000)
check("cp_go lands on the Sky Deck", sectorId(1) == "T1", sectorId(1))
check("cp_go bucket is the station's", P[1].bucket == cfg.bucket, P[1].bucket)
check("cp_go logs the arrival with timing and sector", H.find("arrived at the Sky Port in %d+ ms %(settled%).-T1 Sky Port") ~= nil)
check("cp_go sends the space sky", (function() for _, s in ipairs(H.sent) do if s.name == "crystal_palace:sky" and s.to == 1 and s.payload.on then return true end end end)())

-- 2. shuttle up from the NCX terminal (where the flight down lands)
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
at(4, inDome(-3, -12), cfg.bucket)          -- the dome proper (the monitoring office is T2M, 116..204 deg)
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

-- 7b. the Penthouses (r14): open to everyone -- a guest walks from the lift deck over the north bridge, along the
-- promenade and into a mansion, both floors; every step is logged as a sector change and no guard acts
local function sec(id_) for _, s_ in ipairs(L.sectors) do if s_.id == id_ then return s_ end end end
local function onRing(s_, r, dz, da)
    local t = math.rad((s_.a0 + s_.a1) / 2 + (da or 0))
    return { x = L.axis.x + r * math.cos(t), y = L.axis.y + r * math.sin(t), z = s_.z0 + 2.0 + dz }
end
local cd, c9, pp, pl, ph7 = sec("CD"), sec("C9"), sec("PP"), sec("PL"), sec("PH07")
check("penthouse sectors present: CD, C9, PP, PL, PH01..PH40",
    cd and c9 and pp and pl and ph7 and sec("PH01") and sec("PH40") and not sec("PH41"))
local walk = {
    { "CD", { x = -15010.0, y = 10493.0, z = cd.z0 + 3.0 } },
    { "C9", { x = -14997.5, y = 10600.0, z = c9.z0 + 3.0 } },
    { "PP", { x = L.axis.x + 227 * math.cos(math.rad(-22.675)), y = L.axis.y + 227 * math.sin(math.rad(-22.675)), z = pp.z0 + 3.0 } },
    { "PH07", onRing(ph7, 241, 1.0) },          -- the great room
    { "PH07", onRing(ph7, 266, 7.3, -1.2) },    -- the master suite upstairs
    { "PL", onRing(pl, 247, 1.0) },
}
local wrong = {}
for i, w in ipairs(walk) do
    at(17, w[2], cfg.bucket)
    if sectorId(17) ~= w[1] then wrong[#wrong + 1] = i .. ":" .. w[1] .. "~=" .. tostring(sectorId(17)) end
    H.deliver("crystal_palace:sector", 17, { id = w[1] })
    H.run(H.now + 300)
end
check("penthouse walk: each point lies in its sector (deck, bridge, promenade, mansion both floors, lobby)", #wrong == 0,
    table.concat(wrong, " "))
check("penthouse walk: the sector changes are logged by name",
    H.find("sector: player 17 CD %-> C9 Bridge to the Penthouses") ~= nil and
    H.find("sector: player 17 C9 %-> PP Penthouse promenade") ~= nil and
    H.find("sector: player 17 PP %-> PH07 Penthouse 7 %(Konpeki White%)") ~= nil and
    H.find("sector: player 17 PH07 %-> PL Penthouse lobby") ~= nil)
check("penthouse walk: open to everyone (no guard line, nobody moved)", H.find("guard: player 17") == nil and sectorId(17) == "PL",
    sectorId(17))

-- 8. cp_where, cp_debug, cp_status, hello
H.command("cp_where", 8)
H.run(H.now + 100)
check("cp_where answers sector and design coordinates", notes[8] and notes[8][#notes[8]]:find("U5 Staff area  |") ~= nil and
    notes[8][#notes[8]]:find("design") ~= nil, notes[8] and notes[8][#notes[8]])
H.command("cp_debug", 8)
H.deliver("crystal_palace:sector", 8, { id = "U5" })
H.run(H.now + 600)
check("cp_debug toasts sector changes", notes[8][#notes[8]]:find("^Sector U5") ~= nil, notes[8][#notes[8]])
H.deliver("crystal_palace:hello", 8, { version = "0.10.0", build = L.build })
H.run(H.now + 100)
check("hello logged with the game's version", H.find("hello: player 8's game runs crystal_palace 0%.10%.0") ~= nil)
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

-- 12. the join spawn: every joiner starts at Here (r26b: in the NCX ship's cabin), in the station's bucket -- once ALIVE
local SP = cfg.spawn.point
-- r28: joiners take turns between the three docks' cabins (CrystalPalace.spawnSpots): "at the spawn" is at any of them
local function atSpawn(id)
    if P[id] == nil then return false end
    for _, spot in ipairs(CrystalPalace.spawnSpots) do
        if CrystalPalace.distance(P[id].pos, spot.point) < 0.5 then return true end
    end
    return false
end
local CABINS = { SH = true, SHB = true, SHC = true }
local function posOf(id) return P[id] and ("%.1f %.1f %.1f b%s"):format(P[id].pos.x, P[id].pos.y, P[id].pos.z, tostring(P[id].bucket)) or "gone" end
local WATSON = { x = -1430.26, y = 1257.66, z = 23.09 }       -- where another resource's placement puts them
local PREGAME = { x = 2566.90, y = 112.60, z = 78.61 }        -- where a real game stands before its first placement
local HOSPITAL = { x = -1200.0, y = 1500.0, z = 20.0 }
-- the platform's life model: phase, revision and the last death; the teleport moves only the living
local LIFE = {}          -- playerId -> { phase, revision, cause, weapon } (absent: alive since connecting)
local NOLIFE = {}        -- playerId -> true: no life record yet (the continue screen)
-- like the server: the snapshot names the death's cause and weapon only while dead (a respawn clears them), and every
-- change is announced twice -- the bare change, and the platform's own record of it as JSON taken at that moment
Open77.players.getLifeState = function(id)
    if not P[id] or NOLIFE[id] then return nil end
    local l = LIFE[id] or { phase = "alive", revision = 1, cause = "unknown", weapon = "" }
    local dead = l.phase == "dead"
    return { playerId = id, phase = l.phase, revision = l.revision, cause = dead and l.cause or "unknown",
        weapon = dead and l.weapon or "" }
end
local function lifeTo(id, phase, extra)
    local l = LIFE[id] or { phase = "alive", revision = 1, cause = "unknown", weapon = "" }
    l = { phase = phase, revision = l.revision + 1, cause = extra and extra.cause or l.cause, weapon = extra and extra.weapon or l.weapon }
    LIFE[id] = l
    local p = P[id] and P[id].pos or { x = 0, y = 0, z = 0 }
    local dead = phase == "dead"
    local reason = dead and "killed" or (phase == "respawnpending" and "respawn" or (phase == "recovering" and "placed" or "recovered"))
    TriggerEvent("onPlayerLifeStateChanged", tostring(id), tostring(l.revision), phase, reason)
    TriggerEvent("open77:playerLifeStateChanged", tostring(id), ('{"phase":"%s","revision":%d,"killer":0,"cause":"%s","weapon":"%s","health":100,"position":{"x":%.2f,"y":%.2f,"z":%.2f},"reason":"%s"}')
        :format(phase, l.revision, dead and l.cause or "unknown", dead and l.weapon or "", p.x, p.y, p.z, reason))
end
-- a kill and a respawn somewhere else, as a character resource or a gamemode places a player (or a real death)
local function killAndRespawn(id, pos, recoverMs, cause, weapon)
    lifeTo(id, "dead", { cause = cause, weapon = weapon })
    SetTimeout(200, function()
        if not P[id] then return end
        P[id].pos = { x = pos.x, y = pos.y, z = pos.z }
        P[id].bucket = 0
        lifeTo(id, "respawnpending")
        SetTimeout(6500, function()
            if not P[id] then return end
            lifeTo(id, "recovering")
            SetTimeout(recoverMs, function() if P[id] then lifeTo(id, "alive") end end)
        end)
    end)
end
local tpWhileNotAlive = 0
local tpReal = Open77.players.teleport
Open77.players.teleport = function(id, dest, opts)
    local l = LIFE[id]
    if NOLIFE[id] then
        tpWhileNotAlive = tpWhileNotAlive + 1
        local pr = promiseNew() SetTimeout(30, function() pr.err = "player_not_ready" pr.done = true end) return pr
    end
    if l and l.phase ~= "alive" then
        tpWhileNotAlive = tpWhileNotAlive + 1
        local pr = promiseNew() SetTimeout(30, function() pr.err = "player_not_alive" pr.done = true end) return pr
    end
    return tpReal(id, dest, opts)
end
local function mirrored(id, pattern)
    for _, m in ipairs(H.sent) do
        if m.name == "crystal_palace:joinlog" and m.to == id and tostring(m.payload):find(pattern) then return true end
    end
    return false
end
check("spawn: the start line names the point, bucket, sector and the waits",
    H.find("join spawn: on %-%- every joiner starts at Here %(%-14996%.3 10439%.8 15416%.0 heading 91%.8%) in bucket 77, SH Shuttle cabin %(dock 1%); once alive and still 1%.5 s %(not before 2%.5 s after the gate%), up to 8 tries, guard 10 s, placements undone for 10 min, up to 3 put%-backs; lines mirrored to the player's game log: yes") ~= nil)
-- r28: the same spot in each dock's cabin, the point turned about the axis with the dock (120 and 240 degrees)
check("r28 spawn: the start line lists the three docks' spots, the point turned with each dock",
    H.find("join spawn: joiners take turns between 3 docks' cabins: dock 1 %-14996%.3 10439%.8 15416%.0 heading 91%.8; dock 2 %-14949%.7 10533%.3 15416%.0 heading 211%.8; dock 3 %-15054%.0 10526%.9 15416%.0 heading 331%.8") ~= nil,
    (function() for i = #H.logs, 1, -1 do if H.logs[i]:find("joiners take turns") then return H.logs[i] end end end)())
check("r28 spawn: each dock's spot is in that dock's cabin (SH, SHB, SHC)", (function()
    local want = { "SH", "SHB", "SHC" }
    for i, spot in ipairs(CrystalPalace.spawnSpots) do
        local _, sct = CrystalPalace.describe(spot.point)
        if not sct or sct.id ~= want[i] then return false end
    end
    return #CrystalPalace.spawnSpots == 3
end)())
check("shuttle: the start line names both commands", H.find("shuttle: /shuttle and /cp_shuttle open to everyone; down from anywhere") ~= nil)

-- a joiner at NCX, nobody else placing them
at(30, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "30", "")
H.run(H.now + 1500)
check("spawn: not moved before afterGateMs", not atSpawn(30) and CrystalPalace.movesOf(30) == 0, posOf(30))
H.run(H.now + 6000)
check("spawn: a joiner at NCX is placed at Here", atSpawn(30), posOf(30))
check("spawn: ... in the station's bucket", P[30].bucket == cfg.bucket, P[30].bucket)
check("spawn: ... in the ship's cabin (SH)", sectorId(30) == "SH", sectorId(30))
check("spawn: the join is logged step by step", H.find("join: player 30's gate opened %(no detail%); now at %-3576%.3 383%.4 32%.1 .- life alive") ~= nil and
    H.find("join: player 30: moving them to Here %(%-14996%.3 10439%.8 15416%.0%) from %-3576%.3 383%.4 32%.1, try 1/8") ~= nil and
    H.find("join: player 30 placed at Here .-SH Shuttle cabin") ~= nil)
check("spawn: every join line also goes to the player's own game log", mirrored(30, "gate opened") and mirrored(30, "placed at Here"))
check("spawn: welcome toast names /shuttle", lastNote(30):find("/shuttle takes you down to NCX Spaceport") ~= nil, lastNote(30))
check("spawn: the space sky is sent on arrival", (function() for _, m in ipairs(H.sent) do
    if m.name == "crystal_palace:sky" and m.to == 30 and m.payload.on then return true end end end)())

-- what the live server does: the character resource puts the character back where it left with a kill and a respawn
-- the moment the gate opens, and the game takes 17 s to acknowledge the recovery
at(31, PREGAME, 0)
TriggerEvent("onPlayerReady", "31", "opx:character-loaded")
SetTimeout(200, function() killAndRespawn(31, WATSON, 17000, "script", "opx_infinity:placement") end)
local tp0 = tpWhileNotAlive
H.run(H.now + 20000)
check("spawn: no move is even tried while the other resource's placement is respawning or recovering",
    tpWhileNotAlive == tp0 and not atSpawn(31) and CrystalPalace.movesOf(31) == 0, posOf(31) .. " tries " .. (tpWhileNotAlive - tp0))
check("spawn: the other placement's phases are logged with its weapon",
    H.find("join: player 31: life dead %(revision 2, killed%) at .-%(last death: cause script, weapon opx_infinity:placement%)") ~= nil and
    H.find("join: player 31: life respawnpending %-> recovering %(seen while waiting%)") ~= nil)
check("spawn: a progress line while waiting", H.find("join: player 31: still waiting before the spawn: life recovering, gate open") ~= nil)
H.run(H.now + 8000)
check("spawn: placed at Here once alive and still", atSpawn(31) and P[31].bucket == cfg.bucket, posOf(31))
check("spawn: the move away is named", H.find("join: player 31 was moved 1 time by something else while waiting, now at %-1430%.3 1257%.7 23%.1") ~= nil)
check("spawn: ...and that reaches the player's game log too", mirrored(31, "life respawnpending %-> recovering") and
    mirrored(31, "weapon opx_infinity:placement") and mirrored(31, "placed at Here"))

-- a placement that comes later (a new character's spawn menu): undone once it has landed
at(32, PREGAME, 0)
TriggerEvent("onPlayerReady", "32", "")
H.run(H.now + 7000)
check("spawn: player 32 placed", atSpawn(32), posOf(32))
H.run(H.now + 40000)
killAndRespawn(32, WATSON, 3000, "script", "opx_infinity:placement")
H.run(H.now + 3000)
check("spawn: ...not moved back while the later placement is still landing", not atSpawn(32), posOf(32))
H.run(H.now + 12000)
check("spawn: a later placement by another resource is put back", atSpawn(32) and P[32].bucket == cfg.bucket, posOf(32))
check("spawn: the put-back names the placement", H.find("join: player 32 placed by another resource %(last death: cause script, weapon opx_infinity:placement%), now at .-Putting them back once it has landed %(1/3%)") ~= nil)

-- a real death on the station: left alone (the death's own respawn decides)
at(33, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "33", "")
H.run(H.now + 7000)
check("spawn: player 33 placed", atSpawn(33), posOf(33))
H.run(H.now + 10000)
killAndRespawn(33, HOSPITAL, 2000, "firearm", "tweak:0x1234")
H.run(H.now + 15000)
check("spawn: a real death is not undone", not atSpawn(33) and CrystalPalace.distance(P[33].pos, HOSPITAL) < 1, posOf(33))
check("spawn: ...and says why", H.find("join: player 33: placed at Here; then life [a-z]+ %(last death: cause firearm, weapon tweak:0x1234%) %-%- not a placement, left alone") ~= nil)

-- an admin's move (a scripted kill that is not a placement) after the guard: left alone
at(34, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "34", "")
H.run(H.now + 7000)
H.run(H.now + 35000)
killAndRespawn(34, WATSON, 2000, "script", "open77_admin:tp")
H.run(H.now + 12000)
check("spawn: an admin move is not undone", not atSpawn(34) and CrystalPalace.distance(P[34].pos, WATSON) < 1, posOf(34))

-- another resource teleports them off the station during the guard: put back
at(35, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "35", "")
H.run(H.now + 7000)
check("spawn: player 35 placed", atSpawn(35), posOf(35))
at(35, WATSON, 0)
H.run(H.now + 8000)
check("spawn: a teleport off the station during the guard is put back", atSpawn(35) and P[35].bucket == cfg.bucket, posOf(35))
check("spawn: the put-back says where they had been put", H.find("join: player 35 moved off the station, now at %-1430%.3 1257%.7 23%.1 .-Putting them back once it has landed %(1/3%)") ~= nil)

-- something keeps moving them: three put-backs, then a clear message
at(36, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "36", "")
H.run(H.now + 7000)
for _ = 1, 4 do
    at(36, WATSON, 0)
    H.run(H.now + 8000)
end
check("spawn: gives up after 3 put-backs and says what to switch off",
    H.find("join: player 36 moved off the station AGAIN, now at .- gave up after 3 put%-backs: switch off") ~= nil)

-- the player's own /shuttle during the guard is not undone
at(37, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "37", "")
H.run(H.now + 7000)
H.command("shuttle", 37)
H.run(H.now + 45000)
check("spawn: /shuttle during the guard is not put back", H.find("shuttle #%d+: player 37 landed at NCX") ~= nil and
    H.find("join: player 37: placed at Here %(then moved on by crystal_palace itself%)") ~= nil and P[37].bucket == 0, posOf(37))

-- a move that fails is tried again once they are alive and still
local refusedOnce = false
local tpLife = Open77.players.teleport
Open77.players.teleport = function(id, dest, opts)
    if id == 38 and not refusedOnce then refusedOnce = true return nil, "transition_in_progress" end
    return tpLife(id, dest, opts)
end
at(38, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "38", "")
H.run(H.now + 12000)
Open77.players.teleport = tpLife
check("spawn: a refused move is tried again", atSpawn(38) and
    H.find("join: player 38: the move to Here did not happen %(transition_in_progress%): trying again once they are alive and still %(1/8%)") ~= nil and
    H.find("join: player 38: moving them to Here .-try 2/8") ~= nil, posOf(38))
-- killed between the look and the move (the platform answers player_not_alive): waited out, then moved
at(50, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "50", "")
H.run(H.now + 2400)
killAndRespawn(50, WATSON, 2000, "script", "freeroam:join_spawn")
H.run(H.now + 20000)
check("spawn: a kill racing the move is waited out and they are still placed", atSpawn(50), posOf(50))

-- no life record yet (the continue screen): nothing is tried until there is one
at(51, cfg.ncx.arrival, 0)
NOLIFE[51] = true
local tpN = tpWhileNotAlive
TriggerEvent("onPlayerReady", "51", "")
H.run(H.now + 16000)
check("spawn: nothing is tried without a life record", not atSpawn(51) and tpWhileNotAlive == tpN, posOf(51))
check("spawn: ...and the wait says so", H.find("join: player 51: still waiting before the spawn: life none") ~= nil)
NOLIFE[51] = nil
H.run(H.now + 6000)
check("spawn: placed once the life record is there", atSpawn(51), posOf(51))

-- restored down at the join (a downed character): never placed, left to whatever revives them, no error toast
at(55, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "55", "")
SetTimeout(300, function() lifeTo(55, "dead", { cause = "script", weapon = "opx:downed:restore" }) end)
H.run(H.now + 190000)
check("spawn: a player who stays down is left to the revive rules", not atSpawn(55) and
    H.find("join: player 55: not placed: not alive and still within 180 s %(life dead") ~= nil and
    not lastNote(55):find("Could not take you"), lastNote(55))

-- leaving during the join spawn
at(52, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "52", "")
H.run(H.now + 500)
P[52] = nil
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 52 fn() end
H.run(H.now + 5000)
check("spawn: a disconnect during the join spawn is logged", H.find("join: player 52 left during the join spawn") ~= nil)

-- already standing at Here in the station's bucket (somebody restored them there): not moved
at(39, SP, cfg.bucket)
local moves0 = CrystalPalace.movesOf(39)
TriggerEvent("onPlayerReady", "39", "playerstate:restored")
H.run(H.now + 6000)
check("spawn: already at Here in bucket 77 -> not moved", CrystalPalace.movesOf(39) == moves0 and
    H.find("join: player 39 already stands at Here in bucket 77") ~= nil)
check("spawn: the gate's detail is logged", H.find("join: player 39's gate opened %(playerstate:restored%)") ~= nil)

-- a joiner whose onPlayerReady never arrives: taken after ready and alive fallbackMs
local ALL = {}
Open77.players.all = function() local out = {} for id in pairs(ALL) do out[#out + 1] = id end table.sort(out) return out end
at(53, cfg.ncx.arrival, 0)
ALL[53] = true
H.run(H.now + 12000)
check("spawn: no fallback before fallbackMs", not atSpawn(53), posOf(53))
H.run(H.now + 14000)
check("spawn: a joiner nobody announced is taken by the fallback", atSpawn(53) and
    H.find("join: player 53's gate opened %(no detail%) %-%- no onPlayerReady reached crystal_palace; ready and alive 15 s") ~= nil, posOf(53))
H.run(H.now + 20000)
check("spawn: ...once only", H.count("join: player 53's gate opened") == 1, H.count("join: player 53's gate opened"))
ALL[53] = nil
Open77.players.all = nil

-- /cp_spawn <id>
at(54, cfg.ncx.arrival, 0)
H.command("cp_spawn", 0, { "54" })
H.run(H.now + 3000)
check("cp_spawn places a player at Here", atSpawn(54) and H.find("cp_spawn: player 54 placed at Here") ~= nil, posOf(54))
-- the joins end once their watch is over (10 min after the gate), and cp_status lists them
H.run(H.now + 610000)
check("spawn: a join ends quietly when its watch is over", H.find("join: player 30: placed at Here, ") ~= nil)
check("spawn: nothing is ever tried while not alive", tpWhileNotAlive == 0, tpWhileNotAlive)
H.command("cp_status", 0)
H.run(H.now + 100)
check("cp_status lists the joins", H.find("status: join player 30: placed at Here") ~= nil and
    H.find("status: join player 32: placed at Here") ~= nil)
Open77.players.teleport = tpReal
Open77.players.getLifeState = nil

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
    if id == 42 and dest.z > 15000 and math.abs(dest.y - cfg.shuttle.seats.aisleY) < 0.01 then return nil, "bucket_change_failed" end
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
check("shuttle: /cp_shuttle is the same command", CABINS[sectorId(44)] ~= nil, sectorId(44))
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

-- 14. the shuttle's seats and the landing guard
local SC = cfg.shuttle.seats
local function fmtP(p) return p and ("%.2f %.2f %.2f"):format(p.x, p.y, p.z) or "nil" end
local function sentTo(id, name, pred, from)
    for i = from or 1, #H.sent do
        local m = H.sent[i]
        if m.name == name and m.to == id and (not pred or pred(m.payload or {})) then return true end
    end
    return false
end
local function stopped(handle) for _, h in ipairs(ANIM.stopped) do if h == handle then return true end end return false end
local function callsFor(id, from)
    local out = {}
    for i = from or 1, #ANIM.calls do if ANIM.calls[i].id == id then out[#out + 1] = ANIM.calls[i] end end
    return out
end
local function lastLine(pattern)
    for i = #H.logs, 1, -1 do if H.logs[i]:find(pattern) then return H.logs[i] end end
    return nil
end
local function seatsTaken()
    H.command("cp_status", 0)
    H.run(H.now + 50)
    local l = lastLine("status: shuttle seats %d+ of %d+ taken")
    return l and tonumber(l:match("seats (%d+) of")) or -1, l
end
local FALL, fallCalls = {}, {}
Open77.players.isFallDamageEnabled = function(id) return FALL[id] ~= false end
Open77.players.setFallDamage = function(id, on)
    fallCalls[#fallCalls + 1] = { id = id, on = on }
    FALL[id] = on
    return true
end
local function fallSeq(id)
    local out = {}
    for _, c in ipairs(fallCalls) do if c.id == id then out[#out + 1] = c.on and "on" or "off" end end
    return table.concat(out, ",")
end
local A = cfg.ncx.arrival

check("r28 shuttle: the start line names the three shuttles, one at each dock", H.find("shuttle: 3 shuttle%(s%), one at each dock: dock 1 %-14985%.5 10439%.7 15416%.0 %(SH%); dock 2 %-14955%.0 10542%.7 15416%.0 %(SHB%); dock 3 %-15059%.5 10517%.6 15416%.0 %(SHC%)") ~= nil,
    (function() for i = #H.logs, 1, -1 do if H.logs[i]:find("one at each dock") then return H.logs[i] end end end)())
check("seats: the start line names the seats and the posture", H.find("shuttle: seats on %-%- 132 seats, the chair posture 0%.40 m in front of each seat's pivot and 0%.05 m above the floor, third person while seated") ~= nil)
check("landing: the start line names the guard", H.find("landing guard: on %-%- after a move across the map a player who sinks more than 3 m below the mark is put back on it for 12 s %(up to 3 times%)") ~= nil)
check("ncx: flights down land in the terminal, at the server owner's point", math.abs(A.x + 3576.30) < 0.001 and
    math.abs(A.y - 383.35) < 0.001 and math.abs(A.z - 32.12) < 0.001 and math.abs(A.heading - 89.8) < 0.001, fmtP(A))
check("ncx: the start line names the landing and the boarding spots", H.find("ncx: flights down land at NCX terminal %-3576%.3 383%.4 32%.1 heading 89%.8; /shuttle flies up within 120 m of: NCX terminal %-3576%.3 383%.4 32%.1, NCX gate %-2380%.0 365%.0 31%.3, NCX pad %-3847%.2 383%.6 27%.3") ~= nil)

-- a. down from the Sky Deck: seated in 4B, stands up at touchdown, lands at NCX; a second passenger gets 4C
local c0, m0, s0 = #ANIM.calls, #H.logs, #H.sent
at(60, L.points.skyport, cfg.bucket)
H.command("shuttle", 60)
H.run(H.now + 3000)
local call = callsFor(60, c0 + 1)[1]
check("seats: boarding sits the player down with the chair posture, facing the nose", call ~= nil and call.profile == "chair" and
    call.yaw == 90.0 and call.opts.loop == true and call.opts.durationMs >= 60000, call and call.profile)
check("seats: ...in seat 4B, the posture 0.40 m in front of its pivot and 0.05 m above the floor", call ~= nil and
    math.abs(call.pos.x - (SC.rows[4] - 0.40)) < 0.001 and math.abs(call.pos.y - SC.cols.B) < 0.001 and
    math.abs(call.pos.z - 15416.05) < 0.001, call and fmtP(call.pos))
check("seats: boarding took them into the aisle beside the seat first", H.find("travel: player 60 %-> the shuttle cabin %(seat 4B%) .-moving to %-14986%.1 10439%.7 15416%.%d", m0) ~= nil)
check("seats: the seat is logged", H.find("shuttle #%d+: player 60 boards at T1 .- seat 4B", m0) ~= nil and
    H.find("shuttle #%d+: player 60 sits down in seat 4B %(chair posture at %-14986%.1 10441%.%d 15416%.%d, facing 90", m0) ~= nil)
check("seats: the game is told (third person while seated)", sentTo(60, "crystal_palace:seat", function(p) return p.seated == true and p.seat == "4B" end, s0 + 1))
at(61, L.points.skyport, cfg.bucket)
H.command("shuttle", 61)
H.run(H.now + 3000)
check("seats: a second passenger at the same time gets the next seat (4C)", H.find("shuttle #%d+: player 61 sits down in seat 4C", m0) ~= nil)
check("seats: two seats taken during the flights", (seatsTaken()) == 2)
H.run(H.now + 34000)
check("seats: stands up at touchdown, then lands at NCX", call ~= nil and stopped(call.handle) and
    H.find("player 60 stands up from seat 4B %(touchdown%)", m0) ~= nil and H.find("shuttle #%d+: player 60 landed at NCX", m0) ~= nil)
check("seats: ...and the game is told", sentTo(60, "crystal_palace:seat", function(p) return p.seated == false end, s0 + 1))
check("seats: the landing is in the NCX terminal, bucket 0", CrystalPalace.distance(P[60].pos, A) < 0.01 and P[60].bucket == 0, posOf(60))
H.run(H.now + 14000)
check("seats: both seats free again", (seatsTaken()) == 0)
check("landing: the NCX landing is watched and ends quietly", H.find("landing: player 60 at NCX Spaceport: stood, lowest 0%.0 m below the mark; fall damage on again", m0) ~= nil, lastLine("landing: player 60"))
check("landing: fall damage off for the move across the map, on again after (not for the hop into the cabin)", fallSeq(60) == "off,on", fallSeq(60))
check("landing: the game logs its own landing", sentTo(60, "crystal_palace:landing", function(p) return math.abs(p.z - 32.12) < 0.01 end, s0 + 1))
check("seats: cp_status names the seat of a finished flight", (function()
    H.command("cp_status", 0) H.run(H.now + 50) return lastLine("status: shuttle #%d+ player 60 down: landed after [%d%.]+ s, seat 4B") ~= nil end)())

-- b. up from NCX: seated, stands up when docked, walks out of the cabin
c0, m0 = #ANIM.calls, #H.logs
at(62, { x = A.x + 10, y = A.y, z = A.z }, 0)
ANIM.refuseNext[62] = "player_unavailable"     -- the platform's answer right after a move into a new bucket
H.command("shuttle", 62)
H.run(H.now + 4000)
local up = callsFor(62, c0 + 1)[1]
check("seats: the flight up seats the player too", up ~= nil and CABINS[sectorId(62)] ~= nil, posOf(62))
check("seats: ...after a move across the map that is watched like a landing", H.find("travel: player 62 %-> the shuttle cabin %(seat 4B[/%d]*%) .- settle budget 30 s", m0) ~= nil)
check("seats: a refusal that passes (player_unavailable right after the bucket change) is tried again",
    H.find("player 62 cannot sit down in seat 4B[/%d]* yet %(player_unavailable%): trying again in 1%.5 s %(1/4%)", m0) ~= nil and
    H.find("shuttle #%d+: player 62 sits down in seat 4B", m0) ~= nil)
H.run(H.now + 36000)
check("seats: stands up when docked, still in the cabin", up ~= nil and stopped(up.handle) and
    H.find("player 62 stands up from seat 4B[/%d]* %(docked%)", m0) ~= nil and H.find("shuttle #%d+: player 62 docked at the Sky Port.- still in the cabin", m0) ~= nil)

-- c. the platform refuses the posture: they fly standing, and land
m0 = #H.logs
ANIM.refuse = "permission_denied:players.animations.control"
at(63, L.points.skyport, cfg.bucket)
H.command("shuttle", 63)
H.run(H.now + 50000)
ANIM.refuse = nil
check("seats: a refused posture is logged and the flight goes on standing", H.find("player 63 could not sit down in seat %w+ %(permission_denied:players%.animations%.control%): flying standing in the aisle", m0) ~= nil and
    H.find("shuttle #%d+: player 63 landed at NCX", m0) ~= nil, posOf(63))

-- d. the posture ends mid-flight: not started by the game -> sat down again; stood up by the player -> left standing
c0, m0 = #ANIM.calls, #H.logs
at(64, L.points.skyport, cfg.bucket)
H.command("shuttle", 64)
H.run(H.now + 4000)
local first = callsFor(64, c0 + 1)[1]
TriggerEvent("onPlayerAnimationChanged", "64", ('{"playerId":64,"playbackId":"%s","active":false,"reason":"anchor_unreached"}'):format(first and first.handle or "?"))
H.run(H.now + 2000)
local second = callsFor(64, c0 + 1)[2]
check("seats: a posture the game could not start is tried again", second ~= nil and
    H.find("player 64 is no longer seated in seat 4B %(anchor_unreached%): sitting them down again", m0) ~= nil)
TriggerEvent("onPlayerAnimationChanged", "64", ('{"playerId":64,"playbackId":"%s","active":false,"reason":"cancelled"}'):format(second and second.handle or "?"))
H.run(H.now + 2000)
check("seats: a player who stands up is left standing", #callsFor(64, c0 + 1) == 2 and
    H.find("player 64 is no longer seated in seat 4B %(cancelled%)$", m0) ~= nil, #callsFor(64, c0 + 1))
TriggerEvent("onPlayerAnimationChanged", "64", '{"playerId":64,"playbackId":"pb-other","active":false,"reason":"moved"}')
H.run(H.now + 40000)
check("seats: ...and still lands at NCX", H.find("shuttle #%d+: player 64 landed at NCX", m0) ~= nil, posOf(64))

-- e. a server without the posture: flights run standing (said once), boarding into the cabin as before
m0 = #H.logs
local savedA = Open77.animations
Open77.animations = nil
at(65, L.points.skyport, cfg.bucket)
H.command("shuttle", 65)
H.run(H.now + 45000)
Open77.animations = savedA
check("seats: no posture on the server -> standing, said once", H.count("shuttle: no Open77%.animations%.playAt on this server: flights run standing") == 1 and
    H.find("travel: player 65 %-> the shuttle cabin %(shuttle", m0) ~= nil and H.find("shuttle #%d+: player 65 landed at NCX", m0) ~= nil)

-- f. the landing guard: a body that sinks through a floor that is not there yet is put back on the mark
m0 = #H.logs
at(66, L.points.skyport, cfg.bucket)
H.command("cp_back", 66)
H.run(H.now + 2500)
check("landing: cp_back lands at NCX", math.abs(P[66].pos.x - A.x) < 0.01 and math.abs(P[66].pos.z - A.z) < 0.01, posOf(66))
P[66].pos = { x = A.x + 0.4, y = A.y, z = A.z - 6.0 }          -- falling through the plaza
H.run(H.now + 600)
check("landing: the sinking body is seen at once", H.find("landing: player 66 sank 6%.0 m below the mark at NCX Spaceport %(.-%) [%d%.]+ s after the move %-%- the floor was not there yet: putting them back on it %(1/3%)", m0) ~= nil)
H.run(H.now + 2500)
check("landing: ...and put back on the mark", math.abs(P[66].pos.z - A.z) < 0.01 and H.find("landing: player 66 back on the mark at NCX Spaceport: settled", m0) ~= nil, posOf(66))
H.run(H.now + 13000)
check("landing: the watch ends with its count", H.find("landing: player 66 at NCX Spaceport: stood, 1 put%-back, lowest 6%.0 m below the mark; fall damage on again", m0) ~= nil, lastLine("landing: player 66"))
check("landing: no fall damage meanwhile", fallSeq(66) == "off,on", fallSeq(66))

-- g. a player who walks away from the mark is no longer watched
m0 = #H.logs
at(67, L.points.skyport, cfg.bucket)
H.command("cp_back", 67)
H.run(H.now + 2500)
P[67].pos = { x = A.x + 20, y = A.y + 5, z = A.z + 0.5 }
H.run(H.now + 1000)
check("landing: walking away ends the watch", H.find("landing: player 67 at NCX Spaceport: walked off", m0) ~= nil, lastLine("landing: player 67"))

-- h. fall damage already off (another resource's choice): left as it is
m0 = #H.logs
at(68, L.points.skyport, cfg.bucket)
FALL[68] = false
H.command("cp_back", 68)
H.run(H.now + 16000)
check("landing: another resource's fall-damage setting is never touched", fallSeq(68) == "" and FALL[68] == false and
    H.find("landing: player 68 at NCX Spaceport: stood, lowest 0%.0 m below the mark$", m0) ~= nil, fallSeq(68) .. " | " .. tostring(lastLine("landing: player 68")))

-- i. a floor that never comes: three put-backs, then left to the game
m0 = #H.logs
at(69, L.points.skyport, cfg.bucket)
H.command("cp_back", 69)
H.run(H.now + 2500)
local sinking = true
CreateThread(function()
    while sinking do
        if P[69] then P[69].pos = { x = A.x, y = A.y, z = A.z - 5.0 } end
        Wait(200)
    end
end)
H.run(H.now + 20000)
sinking = false
H.run(H.now + 300)
check("landing: gives up after 3 put-backs and says so", H.count("landing: player 69 sank") == 3 and
    H.find("landing: player 69 is still sinking at NCX Spaceport %(.-, 5%.0 m below the mark%) after 3 put%-backs: left to the game", m0) ~= nil and
    H.find("landing: player 69 at NCX Spaceport: gave up, 3 put%-backs", m0) ~= nil, H.count("landing: player 69 sank"))

-- j. a hop on the station is not a landing
m0 = #H.logs
at(70, { x = -14997.5, y = 10465.0, z = 15416.05 }, cfg.bucket)   -- the gangway, 19 m from the Sky Port
H.command("cp_go", 70)
H.run(H.now + 15000)
check("landing: a hop on the station is not watched and keeps fall damage", H.find("travel: player 70 arrived at the Sky Port", m0) ~= nil and
    H.find("landing: player 70", m0) == nil and fallSeq(70) == "", fallSeq(70))

-- k. /cp_seat: try the posture in game
c0, m0 = #ANIM.calls, #H.logs
at(71, { x = SC.rows[4] - 0.40, y = SC.aisleY, z = 15416.05 }, cfg.bucket)
H.command("cp_seat", 71, {})
H.run(H.now + 1000)
local tc = callsFor(71, c0 + 1)[1]
check("cp_seat: sits you in the nearest free seat with the config's offsets", tc ~= nil and
    H.find("cp_seat: player 71 sits in seat 4[BC], the posture's chair at .- %(forward 0%.40 m, up 0%.05 m%) for a minute", m0) ~= nil, tc and fmtP(tc.pos))
H.command("cp_seat", 71, { "6c", "0.5", "0.1" })
H.run(H.now + 4000)
local tc2 = callsFor(71, c0 + 1)[2]
check("cp_seat: a named seat further away: walked to its aisle first, then seated with the given offsets", tc ~= nil and stopped(tc.handle) and
    tc2 ~= nil and math.abs(tc2.pos.x - (SC.rows[6] - 0.5)) < 0.001 and math.abs(tc2.pos.y - SC.cols.C) < 0.001 and
    math.abs(tc2.pos.z - 15416.1) < 0.001 and H.find("cp_seat: player 71 sits in seat 6C", m0) ~= nil, tc2 and fmtP(tc2.pos))
H.command("cp_seat", 71, { "off" })
H.run(H.now + 500)
check("cp_seat off stands you up", tc2 ~= nil and stopped(tc2.handle) and lastNote(71):find("Seat trial over") ~= nil, lastNote(71))

-- m. the flight up boards at every NCX spot: the terminal, the old gate, the pad; the hint names the spot
m0 = #H.logs
local G = cfg.ncx.boardPoints[1]
local PAD = cfg.ncx.boardPoints[2]
at(73, { x = G.x + 15, y = G.y, z = G.z }, 0)
H.command("shuttle", 73)
at(74, { x = PAD.x, y = PAD.y + 40, z = PAD.z }, 0)
H.command("shuttle", 74)
at(75, { x = A.x - 30, y = A.y, z = A.z }, 0)
H.command("shuttle", 75)
H.run(H.now + 2500)
check("ncx: /shuttle at the old gate still flies up", H.find("shuttle #%d+: player 73 boards at NCX gate", m0) ~= nil and CABINS[sectorId(73)] ~= nil, posOf(73))
check("ncx: /shuttle at the launch pad flies up", H.find("shuttle #%d+: player 74 boards at NCX pad", m0) ~= nil and CABINS[sectorId(74)] ~= nil, posOf(74))
check("ncx: /shuttle in the terminal flies up", H.find("shuttle #%d+: player 75 boards at NCX terminal", m0) ~= nil and CABINS[sectorId(75)] ~= nil, posOf(75))
-- r28: three flights up at once take the three docks' shuttles in turn
check("r28 shuttle: three flights up at once board the three docks' shuttles (SH, SHB, SHC)", (function()
    local got = {}
    for _, id in ipairs({ 73, 74, 75 }) do got[sectorId(id) or "?"] = true end
    return got.SH and got.SHB and got.SHC
end)(), sectorId(73) .. " " .. sectorId(74) .. " " .. sectorId(75))
at(76, { x = -1500, y = 400, z = 20 }, 0)
H.command("shuttle", 76)
H.run(H.now + 200)
check("ncx: far from every spot: refused with the distance to the terminal", H.find("player 76 cannot board: board at NCX Spaceport %(Morro Rock%): the terminal is 2076 m from here", m0) ~= nil,
    lastLine("player 76 cannot board"))
at(77, { x = A.x + 3, y = A.y, z = A.z }, 0)
H.run(H.now + 2500)
check("ncx: a player in the terminal is told how to board", H.find("hint: player 77 at the NCX terminal %(", m0) ~= nil and lastNote(77):find("boards here") ~= nil, lastNote(77))
H.run(H.now + 40000)

-- l. a disconnect mid-flight frees the seat
m0 = #H.logs
at(72, L.points.skyport, cfg.bucket)
H.command("shuttle", 72)
H.run(H.now + 4000)
P[72] = nil
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 72 fn() end
H.run(H.now + 40000)
check("seats: a disconnect mid-flight frees the seat", H.find("player 72 disconnected mid%-flight", m0) ~= nil and (seatsTaken()) == 0)
-- 15. r15: the Snow Realm (open to everyone), the Staff Residences (staff only: moved out), the dome's server room
-- (staff, like the dome); the live staff monitor: /cp_monitor, the list every 3 s, alerts, the operator desks, the
-- notification fallback, the console, the summary line, cp_status, a disconnect
local r0 = #H.logs + 1
local function noteOf(id) return notes[id] and notes[id][#notes[id]] or "" end
local function monitorSent(id, from)
    local out = {}
    for i = (from or 0) + 1, #H.sent do
        local s_ = H.sent[i]
        if s_.name == "crystal_palace:monitor" and s_.to == id then out[#out + 1] = s_.payload end
    end
    return out
end
local function row(p_, id_) for _, r_ in ipairs(p_ and p_.rows or {}) do if r_.id == id_ then return r_ end end end
check("r15: the station knows the new points and the four operator desks", L.points.snowRealm and L.points.staffResidences and
    L.points.serverRoom and L.points.monitorDesk and #(L.monitorDesks or {}) == 4)
at(90, L.points.snowRealm, cfg.bucket)
check("r15: the Snow Realm's point is L10", sectorId(90) == "L10", sectorId(90))
H.deliver("crystal_palace:sector", 90, { id = "L10" })
H.run(H.now + 2500)
check("r15: the Snow Realm is open to everyone (logged, nobody moved)", H.find("sector: player 90 .- %-> L10 Snow Realm", r0) ~= nil and
    H.find("guard: player 90", r0) == nil and sectorId(90) == "L10", sectorId(90))
local nl
for _, l_ in ipairs(cfg.lifts.list) do if l_.key == "north" then nl = l_ end end
check("r15: the North Lift stops at the Staff Residences, and still starts at the Sky Deck (r30: and goes down to the Holo "
    .. "Opera House)", nl and #nl.floors == 6 and nl.floors[1] == 14950.0 and nl.names[1] == "Holo Opera House" and
    nl.floors[4] == 15395.0 and nl.names[4]:find("Staff Residences") ~= nil and nl.names[nl.start + 1] == "Sky Port - Sky Deck")
local srb = sec("SR")
at(91, { x = (srb.x0 + srb.x1) / 2, y = srb.y0 + 6.0, z = 15395.05 }, cfg.bucket)
check("r15: the residences' bridge is SR", sectorId(91) == "SR", sectorId(91))
H.deliver("crystal_palace:sector", 91, { id = "SR" })
H.run(H.now + 3000)
check("r15: a guest on the residences' bridge is moved to the Sky Deck", H.find("guard: player 91 entered SR Staff Residences bridge at .- WITHOUT permission", r0) ~= nil and
    sectorId(91) == "T1", sectorId(91))
check("r15: ...and told why", noteOf(91):find("The Staff Residences level is restricted") ~= nil, noteOf(91))
local sr3 = sec("SR3")
local m3 = math.rad((sr3.a0 + sr3.a1) / 2)
at(92, { x = L.axis.x + 58.5 * math.cos(m3), y = L.axis.y + 58.5 * math.sin(m3), z = 15395.05 }, cfg.bucket)
check("r15: a residence's great room is its own sector", sectorId(92) == "SR3", sectorId(92))
H.run(H.now + 4500)
check("r15: a silent guest in a residence is caught by the sweep", H.find("guard: player 92 entered SR3", r0) ~= nil and sectorId(92) == "T1", sectorId(92))
allowedPerms[93] = { ["crystal_palace.staff"] = true }
PNAMES[93] = "Ada Kim"
at(93, L.points.staffResidences, cfg.bucket)
check("r15: the residences' lobby point is SL", sectorId(93) == "SL", sectorId(93))
H.deliver("crystal_palace:sector", 93, { id = "SL" })
H.run(H.now + 2500)
check("r15: staff are welcome in the Staff Residences", H.find("guard: player 93 entered SL Staff Residences lobby: allowed %(crystal_palace.staff%)", r0) ~= nil and
    sectorId(93) == "SL", sectorId(93))
at(94, L.points.serverRoom, cfg.bucket)
check("r15: the server room's point is T2S", sectorId(94) == "T2S", sectorId(94))
H.deliver("crystal_palace:sector", 94, { id = "T2S" })
H.run(H.now + 3000)
check("r15: a guest in the server room is moved to the Sky Deck", H.find("guard: player 94 entered T2S Server Room at .- WITHOUT permission", r0) ~= nil and
    sectorId(94) == "T1", sectorId(94))

-- r18: the maintenance level under the cinema level (MT, guard "maintenance"): a guest who steps out of the Grand Lift
-- there is taken back to the Sky Deck (also when their game stays silent: the 2 s sweep); standing in the lift's cabin
-- at that stop is the lift (C0); staff are welcome
local gl18
for _, l_ in ipairs(cfg.lifts.list) do if l_.key == "grand" then gl18 = l_ end end
check("r18: the Grand Lift stops at the maintenance level first, and still starts at the Casino Ring", gl18 and #gl18.floors == 8 and
    gl18.floors[1] == 14908.0 and gl18.names[1] == "Maintenance (staff only)" and gl18.names[gl18.start + 1] == "Casino Ring")
check("r18: the maintenance guard ejects, staff and admins pass", cfg.guards.maintenance and cfg.guards.maintenance.action == "eject"
    and cfg.guards.maintenance.permissions[1] == "crystal_palace.staff")
local mt18, c018 = sec("MT"), sec("C0")
check("r18: MT comes before the Grand Lift's own sector, which reaches down to the new pit", mt18 and c018 and c018.z0 <= 14902.9 and
    (function() for i_, s_ in ipairs(L.sectors) do if s_.id == "MT" then return true elseif s_.id == "C0" then return false end end end)())
at(141, { x = -15006.0, y = 10470.0, z = 14908.05 }, cfg.bucket)          -- the server room
check("r18: the level is MT", sectorId(141) == "MT", sectorId(141))
H.deliver("crystal_palace:sector", 141, { id = "MT" })
H.run(H.now + 3000)
check("r18: a guest on the maintenance level is moved to the Sky Deck", H.find("guard: player 141 entered MT Maintenance level at .- WITHOUT permission", r0) ~= nil and
    sectorId(141) == "T1", sectorId(141))
check("r18: ...and told why", noteOf(141):find("The maintenance level is restricted") ~= nil, noteOf(141))
at(142, { x = c018.x, y = c018.y, z = 14908.05 }, cfg.bucket)             -- in the cabin at the maintenance stop
H.run(H.now + 4500)
check("r18: a guest in the Grand Lift's cabin at the maintenance stop is in the lift (C0): not moved", sectorId(142) == "C0" and
    H.find("guard: player 142", r0) == nil, sectorId(142))
at(143, { x = -14997.5, y = 10496.0, z = 14908.05 }, cfg.bucket)          -- the lift lobby, a game that says nothing
H.run(H.now + 4500)
check("r18: a silent guest in the lift lobby is caught by the sweep", H.find("guard: player 143 entered MT", r0) ~= nil and sectorId(143) == "T1",
    sectorId(143))
allowedPerms[144] = { ["crystal_palace.staff"] = true }
at(144, { x = -14989.0, y = 10468.0, z = 14908.05 }, cfg.bucket)          -- the showers
H.deliver("crystal_palace:sector", 144, { id = "MT" })
H.run(H.now + 2500)
check("r18: staff are welcome on the maintenance level", H.find("guard: player 144 entered MT Maintenance level: allowed %(crystal_palace.staff%)", r0) ~= nil and
    sectorId(144) == "MT", sectorId(144))
for _, id_ in ipairs({ 141, 142, 143, 144 }) do
    P[id_] = nil
    for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = id_ fn() end
end
H.run(H.now + 500)

-- r22: the Galleria Casino's VIP rooms (VP the Platinum Room, VH High Limit, VS the Private Salon; guard "vip", action
-- "out"): a guest who gets in is walked back out to the aisle in front of the room's door -- not to the Sky Deck; VIP
-- members, staff and admins stay
check("r22: the vip guard walks guests out, VIP members, staff and admins pass", cfg.guards.vip and cfg.guards.vip.action == "out"
    and cfg.guards.vip.permissions[1] == "crystal_palace.vip" and cfg.guards.vip.doorText == "VIP members only")
local function inRoom(id_)                              -- the middle of a VIP room's floor (world)
    local s_ = sec(id_)
    local th_ = math.rad((s_.a0 + s_.a1) / 2.0)
    local r_ = (s_.r0 + 292.5) / 2.0
    return { x = L.axis.x + r_ * math.cos(th_), y = L.axis.y + r_ * math.sin(th_), z = s_.z0 + 2.05 }
end
local vp22, vh22, vs22, w2c22 = sec("VP"), sec("VH"), sec("VS"), sec("W2C")
check("r22: the VIP rooms' sectors come before the casino's, each with a point outside its door",
    vp22 and vh22 and vs22 and w2c22 and vp22.out and vh22.out and vs22.out and (function()
        local seen = {}
        for _, s_ in ipairs(L.sectors) do
            if s_.id == "W2C" then return seen.VP and seen.VH and seen.VS end
            seen[s_.id] = true
        end
    end)())
at(151, inRoom("VP"), cfg.bucket)
check("r22: inside the Platinum Room is VP", sectorId(151) == "VP", sectorId(151))
H.deliver("crystal_palace:sector", 151, { id = "VP" })
H.run(H.now + 3000)
check("r22: a guest in the Platinum Room is walked out to the aisle (W2C), by its door", H.find(
    "guard: player 151 entered VP Platinum Room %(VIP%) at .- WITHOUT permission .-: walking them out to", r0) ~= nil and
    sectorId(151) == "W2C" and math.abs(P[151].pos.x - vp22.out.x) < 0.5 and math.abs(P[151].pos.y - vp22.out.y) < 0.5, sectorId(151))
check("r22: ...and told why", noteOf(151):find("Platinum Room %(VIP%): VIP members only") ~= nil, noteOf(151))
at(152, inRoom("VH"), cfg.bucket)                       -- a game that says nothing
H.run(H.now + 4500)
check("r22: a silent guest in High Limit is caught by the sweep and walked out", H.find("guard: player 152 entered VH", r0) ~= nil and
    sectorId(152) == "W2C" and math.abs(P[152].pos.x - vh22.out.x) < 0.5, sectorId(152))
allowedPerms[153] = { ["crystal_palace.vip"] = true }
at(153, inRoom("VS"), cfg.bucket)
H.deliver("crystal_palace:sector", 153, { id = "VS" })
H.run(H.now + 2500)
check("r22: a VIP member is welcome in the Private Salon", H.find("guard: player 153 entered VS Private Salon %(VIP%): allowed %(crystal_palace%.vip%)", r0) ~= nil
    and sectorId(153) == "VS", sectorId(153))
allowedPerms[154] = { ["crystal_palace.staff"] = true }
at(154, inRoom("VP"), cfg.bucket)
H.deliver("crystal_palace:sector", 154, { id = "VP" })
H.run(H.now + 2500)
check("r22: staff are welcome in the VIP rooms", H.find("guard: player 154 entered VP Platinum Room %(VIP%): allowed %(crystal_palace%.staff%)", r0) ~= nil
    and sectorId(154) == "VP", sectorId(154))
for _, id_ in ipairs({ 151, 152, 153, 154 }) do
    P[id_] = nil
    for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = id_ fn() end
end
H.run(H.now + 500)

-- the live staff monitor
check("r15: the monitor logs its command and desks at start",
    H.find("monitor: /cp_monitor for staff %(crystal_palace.staff, crystal_palace.admin, command.cp_go%); the list every 3%.0 s; on at 4 operator desk%(s%) within 2%.5 m") ~= nil)
at(95, L.points.skyport, cfg.bucket)
H.command("cp_monitor", 95, {})
H.run(H.now + 100)
check("r15: /cp_monitor is refused to guests (logged, told)", H.find("monitor: player 95 typed /cp_monitor without permission", r0) ~= nil and
    noteOf(95):find("for palace staff") ~= nil, noteOf(95))
check("r15: ...and nothing is sent to them", #monitorSent(95) == 0)
local s0 = #H.sent
H.command("cp_monitor", 93, {})
H.run(H.now + 100)
local got = monitorSent(93, s0)
check("r15: staff turn the monitor on anywhere (logged)", H.find("monitor: player 93 on %(command, /cp_monitor %(crystal_palace.staff%)%) %-%- %d+ watching", r0) ~= nil)
check("r15: ...and get the list at once", #got == 1 and got[1].on == true and got[1].source == "COMMAND" and got[1].foot:find("/cp_monitor off") ~= nil, #got)
local p1 = got[1] or { rows = {} }
check("r15: the list has the Snow Realm (#90, open) and the residences' lobby (Ada Kim, guarded)",
    row(p1, "L10") and row(p1, "L10").who:find("#90") ~= nil and row(p1, "L10").guarded == false and
    row(p1, "SL") and row(p1, "SL").who == "Ada Kim" and row(p1, "SL").guarded == true and row(p1, "SL").count == 1)
local orderOk, lastI = true, 0
for _, r_ in ipairs(p1.rows or {}) do
    local i_ = 9999
    for k, s_ in ipairs(L.sectors) do if s_.id == r_.id then i_ = k break end end
    if i_ < lastI then orderOk = false end
    lastI = i_
end
check("r15: the rows follow the station's order", orderOk)
local sum = 0
for _, r_ in ipairs(p1.rows or {}) do sum = sum + r_.count end
check("r15: the counts add up to everyone aboard", sum == p1.aboard and p1.aboard > 0 and p1.online >= p1.aboard, sum .. " vs " .. tostring(p1.aboard))
check("r15: the stamp is the wall clock or the server's uptime", type(p1.at) == "string" and (p1.at:find("^%d%d:%d%d:%d%d UTC$") or p1.at:find("^%+%d+:%d%d:%d%d$")) ~= nil, p1.at)
local s1 = #H.sent
H.run(H.now + 9050)
check("r15: the list comes again every 3 s", #monitorSent(93, s1) == 3, #monitorSent(93, s1))
-- a guest who slips into a residence is an ALERT until the guard has moved them
at(96, { x = L.axis.x + 58.5 * math.cos(math.rad(-70)), y = L.axis.y + 58.5 * math.sin(math.rad(-70)), z = 15395.05 }, cfg.bucket)
local l0 = #H.logs + 1
H.command("cp_monitor", 0, {})
H.run(H.now + 10)
check("r15: /cp_monitor in the console writes the list to the log, the intruder as an ALERT",
    H.find("monitor:   SR5 .- 1  !#96  << ALERT", l0) ~= nil and H.find("monitor: .- %d+ online, %d+ aboard, %d+ in Night City, %d+ sector%(s%) occupied, %d+ alert%(s%)", l0) ~= nil,
    H.logs[l0 + 1])
local s2 = #H.sent
H.run(H.now + 7000)
local tail = monitorSent(93, s2)
local plast = tail[#tail] or {}
local still96 = false
for _, r_ in ipairs(plast.rows or {}) do if r_.who:find("#96") and r_.alert then still96 = true end end
check("r15: once the guard has moved them the alert is gone (the staff areas that only warn still show theirs)",
    plast.rows and not row(plast, "SR5") and not still96 and sectorId(96) == "T1" and (plast.alerts or -1) >= 0,
    tostring(plast.alerts) .. " " .. tostring(sectorId(96)))
-- the operator desks: on by itself, off when walking away
allowedPerms[97] = { ["crystal_palace.admin"] = true }
local d2 = L.monitorDesks[2]
local l1, s3 = #H.logs + 1, #H.sent
at(97, { x = d2.x + 0.6, y = d2.y, z = d2.z + 0.05 }, cfg.bucket)
H.run(H.now + 1100)
check("r15: at an operator desk the monitor comes on by itself (logged)", H.find("monitor: player 97 on %(desk, operator desk 2, 0%.6 m; crystal_palace.admin%)", l1) ~= nil)
local g97 = monitorSent(97, s3)
check("r15: ...with the desk's list", #g97 >= 1 and g97[1].source == "DESK" and g97[1].foot:find("leave the desk") ~= nil, #g97)
check("r15: the desks stand in the monitoring office (T2M), the dome's", sectorId(97) == "T2M" and H.find("guard: player 97 .- WITHOUT", l1) == nil, sectorId(97))
at(97, { x = d2.x + 4.5, y = d2.y, z = d2.z + 0.05 }, cfg.bucket)
local s4 = #H.sent
H.run(H.now + 1100)
local off97 = monitorSent(97, s4)
check("r15: walking away from the desks turns it off (logged, the game told)", H.find("monitor: player 97 off %(left the operator desks%)", l1) ~= nil and
    #off97 >= 1 and off97[#off97].on == false)
at(97, { x = d2.x + 0.6, y = d2.y, z = d2.z + 0.05 }, cfg.bucket)
H.run(H.now + 1100)
local l2 = #H.logs + 1
H.command("cp_monitor", 97, {})
H.run(H.now + 3100)
check("r15: /cp_monitor at a desk turns it off, and the desk leaves it off", H.find("monitor: player 97 off %(/cp_monitor off%)", l2) ~= nil and
    H.find("monitor: player 97 on", l2) == nil)
at(97, { x = d2.x + 4.5, y = d2.y, z = d2.z + 0.05 }, cfg.bucket)
H.run(H.now + 1100)
at(97, { x = d2.x + 0.6, y = d2.y, z = d2.z + 0.05 }, cfg.bucket)
H.run(H.now + 1100)
check("r15: ...until they have left the desks: then it comes on there again", H.find("monitor: player 97 on %(desk", l2) ~= nil)
local l3 = #H.logs + 1
local d1 = L.monitorDesks[1]
at(98, { x = d1.x, y = d1.y, z = d1.z + 0.05 }, cfg.bucket)
H.run(H.now + 1100)
check("r15: a guest at a desk gets no monitor (logged)", H.find("monitor: player 98 at operator desk 1 .- without permission", l3) ~= nil and #monitorSent(98) == 0)
H.run(H.now + 4000)
check("r15: ...and the dome's guard moves them out", sectorId(98) == "T1", sectorId(98))
-- a game without NativeUI: notifications instead
local l4 = #H.logs + 1
local n0 = #(notes[93] or {})
do  -- r45: desks with VANTA//OS consoles: the list is on the console, for whoever of the staff sits at it
    local was = CrystalPalace.vantaosRunning
    CrystalPalace.vantaosRunning = function() return true end
    local lA, sA = #H.logs + 1, #H.sent
    at(97, { x = L.monitorDesks[2].x + 20.0, y = L.monitorDesks[2].y, z = L.monitorDesks[2].z }, cfg.bucket)
    H.run(H.now + 1500)
    at(97, { x = L.monitorDesks[2].x + 0.4, y = L.monitorDesks[2].y, z = L.monitorDesks[2].z }, cfg.bucket)
    H.run(H.now + 4000)
    check("r45: consoles on the desks: standing at one brings no panel", H.find("monitor: player 97 on", lA) == nil)
    sA = #H.sent
    H.deliver("crystal_palace:monitor:console", 97, true)
    H.run(H.now + 3500)
    local g = monitorSent(97, sA)
    check("r45: sat down at a console: the list goes to it, marked as the console's", H.find("monitor: player 97 on %(console, VANTA//OS; ", lA) ~= nil and
        #g >= 2 and g[1].console == true and g[1].source == "CONSOLE" and not g[1].panel, #g)
    H.deliver("crystal_palace:monitor:console", 97, false)
    H.run(H.now + 200)
    check("r45: up from it: no more lists", H.find("monitor: player 97 off %(up from the console%)", lA) ~= nil)
    H.deliver("crystal_palace:monitor:console", 98, true)
    H.run(H.now + 3500)
    check("r45: a guest at a console gets no list (logged)", H.find("monitor: player 98 sat down at a console without permission", lA) ~= nil and #monitorSent(98) == 0)
    H.command("cp_monitor", 97, {})
    H.deliver("crystal_palace:monitor:console", 97, true)
    H.deliver("crystal_palace:monitor:console", 97, false)
    H.run(H.now + 3500)
    g = monitorSent(97, #H.sent - 3)
    check("r45: turned on by command: it stays on after the console", H.find("monitor: player 97 on %(command", lA) ~= nil and g[#g] and g[#g].on == true and g[#g].panel == true and not g[#g].console, #g)
    H.command("cp_monitor", 97, { "off" })
    CrystalPalace.vantaosRunning = was
end
H.deliver("crystal_palace:monitor_noui", 93, "no NativeUI (Open77.ui) on this client")
H.run(H.now + 100)
check("r15: a game without NativeUI is logged", H.find("monitor: player 93's game cannot draw the panel %(no NativeUI %(Open77.ui%) on this client%): notifications instead", l4) ~= nil)
H.run(H.now + 21000)
local fb = {}
for i = n0 + 1, #(notes[93] or {}) do if notes[93][i]:find("^Palace monitor") then fb[#fb + 1] = notes[93][i] end end
check("r15: ...and gets the list as a notification, at most every 10 s", #fb >= 1 and #fb <= 3 and fb[1]:find("aboard") ~= nil, #fb)
H.run(H.now + 61000)
check("r15: a summary line every minute while anyone watches", H.find("monitor: %d+ watching %(player [%d, ]*93[%d, ]*%); %d+ online, %d+ aboard", l4) ~= nil)
H.command("cp_status", 0)
H.run(H.now + 100)
check("r15: cp_status lists who watches", H.find("status: monitor player 93 watching", l4) ~= nil and
    H.find("status: monitor %d+ watching, %d+ list%(s%) built, %d+ sent", l4) ~= nil)
H.command("cp_monitor", 93, { "off" })
H.run(H.now + 100)
check("r15: /cp_monitor off (logged)", H.find("monitor: player 93 off %(/cp_monitor off%) after", l4) ~= nil)
H.command("cp_monitor", 93, { "on" })
H.run(H.now + 100)
P[93] = nil
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 93 fn() end
local s5 = #H.sent
H.run(H.now + 3100)
check("r15: a watcher who disconnects is let go (logged), nothing more is sent", H.find("monitor: player 93 disconnected while watching", l4) ~= nil and
    #monitorSent(93, s5) == 0)

-- 16. 0.23.1: the station's buckets, left behind. A player moved off the station by something that is not the palace
-- keeps the bucket they were in -- an admin's /send (opx_infinity's Server.Place respawns them in it), a respawn at a
-- hospital after a death on the station -- and in Night City the station's bucket shuts them out of everything there
-- (2026-11-24: the ripperdoc's chair answered "Get closer to the chair." to a player sitting on it). The sweep puts
-- them back in Night City's bucket where they stand: 2 looks in a row, 2 s apart.
local LBL = #H.logs + 1
local function lbLine(id) return H.find("left behind: player " .. id .. " was off the station", LBL) end
local function lbSeen(id)    -- run until the sweep has seen player id once (at most 2.5 s)
    for _ = 1, 25 do
        if H.find("left behind: player " .. id .. " off the station", LBL) then return true end
        H.run(H.now + 100)
    end
    return H.find("left behind: player " .. id .. " off the station", LBL) ~= nil
end
local CITY = { x = -1427.0, y = 1260.0, z = 23.1 }        -- anywhere in Night City (the clinic's chair, in the report)
local rbSet = Open77.routingBuckets.setPlayer
local zeroed = {}
Open77.routingBuckets.setPlayer = function(id, b)
    if b == 0 then zeroed[id] = (zeroed[id] or 0) + 1 end
    return rbSet(id, b)
end
check("0.23.1: the start line says what the left-behind sweep does",
    H.find("left behind: on %-%- every 2 s, a player off the station in one of the palace's buckets %(the station's 77, a hotel room's 7701%-8200, their own private copy's 9000 %+ their id%) on 2 sweeps in a row, alive and not on one of the palace's own moves, is put back in Night City's bucket 0 %(routingBuckets%.setPlayer%)") ~= nil)

-- a. an admin's /send from the Sky Deck to the city, the station's bucket kept: bucket 0 within 4 s, where they stand
at(160, L.points.skyport, cfg.bucket)
H.run(H.now + 4100)
check("0.23.1: on the station in its bucket: left alone", P[160].bucket == cfg.bucket and H.find("left behind: player 160", LBL) == nil, posOf(160))
at(160, CITY, cfg.bucket)
local t160 = H.now
H.run(t160 + 1900)
check("0.23.1: one look is not enough", P[160].bucket == cfg.bucket, posOf(160))
H.run(t160 + 4100)
check("0.23.1: an admin's /send that kept the station's bucket: back in bucket 0 within 4 s, where they stand",
    P[160].bucket == 0 and CrystalPalace.distance(P[160].pos, CITY) < 0.01, posOf(160))
check("0.23.1: ...seen once (logged), then put back (logged: where, which bucket, how long, how, read back)",
    H.find("left behind: player 160 off the station at %-1427%.0 1260%.0 23%.1 %(no sector .-%) in the station's bucket 77: seen once %-%- back into Night City's bucket 0 if still so in 2 s", LBL) ~= nil and
    H.find("left behind: player 160 was off the station at %-1427%.0 1260%.0 23%.1 %(no sector .-%) in the station's bucket 77 for 2%.0 s %(2 sweeps%) %-%- moved there by something that is not the palace %(an admin's /send, a respawn, another resource's teleport%): back into Night City's bucket 0 %(routingBuckets%.setPlayer%), reads back 0$", LBL) ~= nil)
check("0.23.1: ...both lines in the player's own game log too", mirrored(160, "left behind: player 160 off the station") and
    mirrored(160, "left behind: player 160 was off the station"))
H.run(H.now + 6000)
check("0.23.1: once only", H.count("left behind: player 160 was off the station") == 1 and zeroed[160] == 1, zeroed[160])

-- b. a hotel room's bucket and the player's own private copy, off the station: bucket 0 too
at(161, CITY, cfg.hotel.roomBucketBase + 12)
at(162, CITY, cfg.hotel.privateBucketBase + 162)
H.run(H.now + 4100)
check("0.23.1: a hotel room's bucket off the station: back in bucket 0",
    P[161].bucket == 0 and H.find("left behind: player 161 was off the station at .- in room 12's bucket 7712 for", LBL) ~= nil, posOf(161))
check("0.23.1: their own private copy's bucket off the station: back in bucket 0",
    P[162].bucket == 0 and H.find("left behind: player 162 was off the station at .- in their own private copy's bucket 9162 for", LBL) ~= nil, posOf(162))

-- c. buckets that are not the palace's: another player's private-copy number (an arena's), a gamemode's, a character
-- selection bucket (opx_infinity's 77000 + id), Night City's own
at(163, CITY, 11877)
at(164, CITY, 4201)
at(165, CITY, 77165)
at(166, CITY, 0)
H.run(H.now + 8100)
check("0.23.1: buckets that are not the palace's are left alone",
    P[163].bucket == 11877 and P[164].bucket == 4201 and P[165].bucket == 77165 and P[166].bucket == 0 and
    H.find("left behind: player 16[3-6]", LBL) == nil, posOf(163) .. " " .. posOf(164) .. " " .. posOf(165))

-- d. the palace's own move: on the way up the bucket is the station's at once while the body is still in the city
local settle0 = settleMs
settleMs = 7000
at(167, cfg.ncx.arrival, 0)
local okT = CrystalPalace.travel(167, "station", "test: a slow flight up")
H.run(H.now + 6000)
check("0.23.1: the palace's own move (bucket 77 at once, the body still in the city for 7 s) is left alone",
    okT and P[167].bucket == cfg.bucket and CrystalPalace.distance(P[167].pos, cfg.ncx.arrival) < 1 and
    H.find("left behind: player 167", LBL) == nil, posOf(167))
H.run(H.now + 4000)
settleMs = settle0
check("0.23.1: ...and they land on the station in its bucket", CrystalPalace.onStation(Open77.players.position(167)) and
    P[167].bucket == cfg.bucket and (zeroed[167] or 0) == 0, posOf(167))

-- e. the life record: dead, respawning, recovering or none (the continue screen) -> not yet; alive -> put back
local LBLIFE = {}
Open77.players.getLifeState = function(id)
    if not P[id] or LBLIFE[id] == "none" then return nil end
    return { playerId = id, phase = LBLIFE[id] or "alive", revision = 1 }
end
LBLIFE[168], LBLIFE[169] = "respawnpending", "none"
at(168, HOSPITAL, cfg.bucket)       -- a death on the station, the respawn at a hospital in the bucket they died in
at(169, HOSPITAL, cfg.bucket)
H.run(H.now + 8100)
check("0.23.1: not while respawning, nor without a life record (the continue screen)",
    P[168].bucket == cfg.bucket and P[169].bucket == cfg.bucket and H.find("left behind: player 16[89]", LBL) == nil)
LBLIFE[168] = "recovering"
H.run(H.now + 4100)
check("0.23.1: ...nor while recovering", P[168].bucket == cfg.bucket and lbLine(168) == nil)
LBLIFE[168], LBLIFE[169] = nil, nil
H.run(H.now + 4100)
check("0.23.1: a respawn at a hospital in the station's bucket: back in bucket 0 once alive",
    P[168].bucket == 0 and P[169].bucket == 0 and lbLine(168) ~= nil and lbLine(169) ~= nil, posOf(168) .. " " .. posOf(169))
-- seen once, then killed before the second look: no longer counted, counted again once alive
at(170, CITY, cfg.bucket)
local seen170 = lbSeen(170)
LBLIFE[170] = "dead"
H.run(H.now + 2100)
check("0.23.1: seen once, then dead before the second look: no longer counted (logged), the bucket left as it is",
    seen170 and P[170].bucket == cfg.bucket and
    H.find("left behind: player 170 no longer counted: life dead %-%- counted again once that is over", LBL) ~= nil)
LBLIFE[170] = nil
H.run(H.now + 4100)
check("0.23.1: ...put back once alive again", P[170].bucket == 0 and lbLine(170) ~= nil, posOf(170))
Open77.players.getLifeState = nil

-- f. seen once, then back on the station before the second look (sent back up): nothing to do (logged)
at(171, CITY, cfg.bucket)
local seen171 = lbSeen(171)
at(171, L.points.skyport, cfg.bucket)
H.run(H.now + 2100)
check("0.23.1: seen once, back on the station before the second look: nothing done (logged)",
    seen171 and P[171].bucket == cfg.bucket and lbLine(171) == nil and
    H.find("left behind: player 171 no longer counted: now at %-14997%.5 10484%.0 .- in bucket 77, %d+%.%d s after they were seen %-%- nothing to do", LBL) ~= nil)

-- g. the join spawn putting a joiner back (another resource's teleport during its guard, the bucket kept): left to it
at(172, cfg.ncx.arrival, 0)
TriggerEvent("onPlayerReady", "172", "")
H.run(H.now + 7000)
check("0.23.1: player 172 placed by the join spawn", atSpawn(172) and P[172].bucket == cfg.bucket, posOf(172))
at(172, WATSON, cfg.bucket)
for i = 1, 15 do        -- walking about where they were put: the join spawn waits until they stand still (6 s)
    P[172].pos = { x = WATSON.x + 3 * i, y = WATSON.y, z = WATSON.z }
    H.run(H.now + 400)
end
check("0.23.1: while the join spawn waits to put a joiner back (6 s, off the station in its bucket), the sweep leaves them to it",
    not atSpawn(172) and P[172].bucket == cfg.bucket and lbLine(172) == nil and (zeroed[172] or 0) == 0, posOf(172))
H.run(H.now + 8000)
check("0.23.1: ...back at Here in the station's bucket, never in bucket 0",
    atSpawn(172) and P[172].bucket == cfg.bucket and lbLine(172) == nil and (zeroed[172] or 0) == 0, posOf(172))

-- h. a refused move: logged with why, tried again on every sweep, put back once the server takes it
Open77.routingBuckets.setPlayer = function(id, b)
    if id == 173 then return false, "invalid_bucket" end
    return rbSet(id, b)
end
at(173, CITY, cfg.bucket)
H.run(H.now + 8100)
check("0.23.1: a refused bucket move is logged (FAILED, why) once, and tried again on every sweep",
    P[173].bucket == cfg.bucket and H.count("left behind: player 173 off the station at .- in the station's bucket 77 for %d+%.%d s: back into Night City's bucket 0 with routingBuckets%.setPlayer FAILED %(1 time%): invalid_bucket %-%- tried again on every sweep") == 1 and
    H.find("left behind: player 173 off the station at .- FAILED %(2 times%)", LBL) == nil)
Open77.routingBuckets.setPlayer = rbSet
H.run(H.now + 2100)
check("0.23.1: ...and put back once the server takes it, the refusals counted",
    P[173].bucket == 0 and H.find("left behind: player 173 was off the station at .- reads back 0 %-%- after %d refusals", LBL) ~= nil, posOf(173))

-- i. a server without routingBuckets.setPlayer: a teleport on the spot carries the bucket
Open77.routingBuckets.setPlayer = nil
at(174, CITY, cfg.bucket)
H.run(H.now + 4100)
check("0.23.1: without routingBuckets.setPlayer: a teleport on the spot carries the bucket",
    P[174].bucket == 0 and H.find("left behind: player 174 was off the station .- back into Night City's bucket 0 %(a teleport on the spot%)", LBL) ~= nil, posOf(174))
H.run(H.now + 2000)
check("0.23.1: ...the body where it stood", CrystalPalace.distance(P[174].pos, CITY) < 0.01, posOf(174))
Open77.routingBuckets.setPlayer = rbSet

-- j. a disconnect between the looks ends it quietly
at(175, CITY, cfg.bucket)
local seen175 = lbSeen(175)
P[175] = nil
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 175 fn() end
H.run(H.now + 4100)
check("0.23.1: a disconnect between the looks ends it quietly", seen175 and lbLine(175) == nil and
    H.find("left behind: player 175 no longer counted", LBL) == nil)

-- l. a sweep without a fresh position for them (positions() leaves out a snapshot older than 2 s): still counted
local posAll = Open77.players.positions
at(176, CITY, cfg.bucket)
local seen176 = lbSeen(176)
Open77.players.positions = function() local out = posAll() out[176] = nil return out end
H.run(H.now + 2000)
Open77.players.positions = posAll
H.run(H.now + 2000)
check("0.23.1: a sweep without a fresh position for them keeps counting them: put back on the next look",
    seen176 and P[176].bucket == 0 and H.find("left behind: player 176 no longer counted", LBL) == nil and
    H.find("left behind: player 176 was off the station .- for 4%.0 s %(2 sweeps%)", LBL) ~= nil, posOf(176))

-- k. cp_status: on, how many put back, failed, no longer counted, the last one
H.command("cp_status", 0)
H.run(H.now + 100)
check("0.23.1: cp_status says how many were put back",
    H.find("status: left behind on, back into bucket 0 after 2 sweeps of 2 s: 9 put back, 3 failed, 2 no longer counted; the last: player 176 at %-1427%.0 1260%.0 23%.1, the station's bucket 77 %-> 0$", LBL) ~= nil,
    (function() for i = #H.logs, 1, -1 do if H.logs[i]:find("status: left behind") then return H.logs[i] end end end)())
check("0.23.1: the sweep never failed", H.find("left behind: the sweep FAILED", LBL) == nil)

-- r36: a game asks which base-game pieces stay off (config.vanilla): all four off, the trains' scan pace, logged once
local vmark = #H.sent + 1
H.deliver("crystal_palace:vanilla?", 1, { v = "0.31.0" })
H.deliver("crystal_palace:vanilla?", 1, { v = "0.31.0" })
H.run(H.now + 100)
local vpol = nil
for i = vmark, #H.sent do local m = H.sent[i] if m.name == "crystal_palace:vanilla" and m.to == 1 then vpol = m.payload end end
check("r36 vanilla: a game is told config.vanilla -- the quest tracker, the radioport, the metro gates' prompts and the "
    .. "base game's trains all off; r36.5: the rails watched by rays (the timed looks, their fallback, every 2.5 s; logged "
    .. "once a player)",
    vpol and vpol.questTracker == false and vpol.radioport == false and vpol.metroGates == false and vpol.metroTrains == false and
    vpol.trainScanMs == 2500 and vpol.trainWatch == true and H.count("vanilla: player 1's game %(0%.31%.0%) told: quest tracker off, radioport off, the metro gates' prompts off, the base game's trains off %(removed round every player: the rails watched by rays, a look when they find a vehicle%)") == 1,
    vpol)
check("r37.2 vanilla: ... and the base game's phone off (its HUD row hidden, a missions mod's phone handed back), in the "
    .. "same line", vpol and vpol.phone == false and
    H.count("the base game's trains off %(.-%), the base game's phone off %(its HUD row hidden, a missions mod's phone handed back%)$") == 1,
    vpol)

check("no task errors", (H.errors or 0) == 0, H.errors)

return results
end

return T
