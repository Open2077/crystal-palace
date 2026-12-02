-- crystal_palace server: the palace's doors (server/doors.lua) -- one door for everyone. Run by run_tests.py after
-- harness.lua, shared/station.lua and shared/config.lua, with server/main.lua, server/hotel.lua and server/doors.lua.
-- Players are fake positions with buckets; the games' reports arrive as network events; what the server sends the games
-- is recorded (H.sent).
local L = CrystalPalace.layout
local P = {}             -- playerId -> { pos = {x,y,z}, bucket = n }
local notes = {}
local allowedPerms = {}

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
        teleport = function() return nil, "not in this test" end,
    },
    routingBuckets = {
        getPlayer = function(id) return P[id] and P[id].bucket or nil end,
        setPlayer = function(id, b) if not P[id] then return false, "invalid_player" end P[id].bucket = b return true end,
    },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function(id, perm) return allowedPerms[id] ~= nil and allowedPerms[id][perm] == true end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
}
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local cfg = CrystalPalace.config
local NDOORS = 730          -- r18: 700 + the maintenance level's 5; r20: the Galleria Casino's two (D706, D707); r21: Cloud Nine's (D708); r22: the VIP rooms' three (D709..D711); r25: the Sky Port's hatch (D712); r28: docks 2 and 3's gates and hatches (D713..D716); r29b: NCART's 24 entrances (D717..D740); r36: NCART's entrances are lifts -- the Grand Hotel's two halls keep their doors (D717, D718); r36: the Medbay's twelve rooms (D719..D730)
local BUILD = L.build:gsub("%p", "%%%0")

local function firstDoor(pred)
    for _, d in ipairs(L.doors) do if pred(d) then return d end end
end
local ROOM = firstDoor(function(d) return d.kind == "hotel room" end)
local ROOM2 = firstDoor(function(d) return d.kind == "hotel room" and d.id ~= ROOM.id end)
local GATE = firstDoor(function(d) return d.kind == "gate" end)
local SRV = firstDoor(function(d) return d.kind == "server room" end)
local STAFF = firstDoor(function(d) return d.guard == "staff" end)
local HOME = firstDoor(function(d) return d.kind == "home" and d.guard == "residences" end)
local VIPD = firstDoor(function(d) return d.kind == "vip" and d.guard == "vip" end)       -- r22: the VIP rooms' doors

local function at(id, pt, bucket) P[id] = { pos = { x = pt.x, y = pt.y, z = pt.z }, bucket = bucket or cfg.bucket } end
local function near(d, dx, dy) return { x = d.cx + (dx or 0), y = d.cy + (dy or 0), z = d.z + 0.05 } end
local function sentTo(id, from, pred)
    local out = {}
    for i = from + 1, #H.sent do
        local s = H.sent[i]
        if s.name == "crystal_palace:doors:set" and s.to == id and (not pred or pred(s.payload)) then out[#out + 1] = s.payload end
    end
    return out
end
local function says(id, from, doorId, isOpen)
    return #sentTo(id, from, function(p) return not p.snapshot and p.doors and p.doors[doorId] == isOpen end) > 0
end

-- the door list
local kinds, guards, n = {}, {}, 0
for _, d in ipairs(L.doors) do
    n = n + 1
    kinds[d.kind] = (kinds[d.kind] or 0) + 1
    if d.guard then guards[d.guard] = (guards[d.guard] or 0) + 1 end
end
check("r17: the station's door list: " .. NDOORS .. " doors, 500 of them hotel rooms", n == NDOORS and kinds["hotel room"] == 500, n)
check("r17: every door has an id, a name, a kind, a place, an opening's middle and size",
    (function() for _, d in ipairs(L.doors) do
        if not (d.id and d.name and d.kind and d.x and d.y and d.z and d.cx and d.cy and d.w and d.h) then return false end
    end return true end)())
check("r17: staff doors: the staff area and back office (staff), the Staff Residences, the server room (dome), r18: the maintenance level's five (maintenance)",
    (guards.staff or 0) == 10 and (guards.residences or 0) == 25 and (guards.dome or 0) == 1 and (guards.maintenance or 0) == 5,
    ("%s %s %s %s"):format(guards.staff, guards.residences, guards.dome, guards.maintenance))
check("r22: the VIP rooms' three glass doors (D709..D711) are the vip guard's", (guards.vip or 0) == 3 and (kinds.vip or 0) == 3 and
    VIPD and VIPD.id == "D709", ("%s %s"):format(guards.vip, kinds.vip))
check("r17: the doors it uses below exist", ROOM and ROOM2 and GATE and SRV and STAFF and HOME)

-- boot
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 10)
check("r17: doors start and log the list", H.find("doors: " .. NDOORS .. " door%(s%) on the station %(" .. BUILD .. "%); a door shuts again 5%.0 s after it opened") ~= nil)

-- 1. hello: the open doors of the player's bucket and the staff doors it may open
at(1, near(ROOM, 0.6, 0.6))
at(2, near(ROOM, 6, 0))
at(3, near(ROOM, 1, 0), 0)            -- the same place, another bucket (NCX's)
local s0 = #H.sent
H.deliver("crystal_palace:doors:hello", 1, { version = "0.10.0", doors = NDOORS, backend = "available" })
H.deliver("crystal_palace:doors:hello", 2, { version = "0.10.0", doors = NDOORS, backend = "available" })
H.run(H.now + 300)
local snap = sentTo(1, s0, function(p) return p.snapshot end)[1]
check("r17: hello answered with a snapshot: bucket, open doors, staff rights, the close delay",
    snap and snap.bucket == 77 and next(snap.doors) == nil and snap.access and snap.access.staff == false and snap.closeAfterMs == 5000)
check("r17: hello logged with the game's door backend", H.find("doors: player 1's game: " .. NDOORS .. " door%(s%) in its station list, door backend available, client 0%.10%.0") ~= nil
    and H.find("doors: player 1 %(hello%): bucket 77, 0 door%(s%) open there, staff doors: none") ~= nil)

-- 2. a player opens a door: open for everyone in the bucket, nobody else
local s1 = #H.sent
local l1 = #H.logs
H.deliver("crystal_palace:doors:report", 1, { door = ROOM.id, open = true })
H.run(H.now + 100)
check("r17: a report opens the door in every game of the bucket", says(1, s1, ROOM.id, true) and says(2, s1, ROOM.id, true))
check("r17: ...and in no game of another bucket", #sentTo(3, s1) == 0)
check("r17: the open is logged with who, how far, how many games",
    H.find("doors: " .. ROOM.id .. " " .. ROOM.name .. " OPEN in bucket 77 %(player 1 opened it, 0%.%d m away%) %-%- sent to 2 game%(s%)", l1) ~= nil)
check("r17: CrystalPalace.doorOpenIn answers", CrystalPalace.doorOpenIn(77, ROOM.id) and not CrystalPalace.doorOpenIn(0, ROOM.id))

-- 3. it shuts by itself once the doorway is clear
at(1, near(ROOM, 3.0, 0))
local s2 = #H.sent
H.run(H.now + 5300)
check("r17: shut again for everyone after 5 s, the doorway clear", says(1, s2, ROOM.id, false) and says(2, s2, ROOM.id, false) and
    H.find("doors: " .. ROOM.id .. " " .. ROOM.name .. " closed in bucket 77 %(open 5%.%d s, the doorway is clear%)", l1) ~= nil)

-- 4. held open while somebody stands in the doorway
at(1, near(ROOM, 0.5, 0))
H.deliver("crystal_palace:doors:report", 1, { door = ROOM.id, open = true })
H.run(H.now + 100)
at(1, near(ROOM, 4, 0))
at(2, near(ROOM, 0.3, 0.3))
local s3 = #H.sent
local l3 = #H.logs
H.run(H.now + 8000)
check("r17: kept open while a player stands in the doorway (logged once)", not says(2, s3, ROOM.id, false) and
    H.count("doors: " .. ROOM.id .. " .- held open in bucket 77: player 2 stands in the doorway") == 1)
at(2, near(ROOM, 6, 0))
H.run(H.now + 400)
check("r17: ...and shut once they step out", says(2, s3, ROOM.id, false))

-- 5. refusals: out of reach, another bucket, no such door, a staff door for a guest, too many reports
local s4 = #H.sent
local l4 = #H.logs
at(1, near(ROOM, 10, 0))
H.deliver("crystal_palace:doors:report", 1, { door = ROOM.id, open = true })
H.run(H.now + 100)
check("r17: out of reach: refused, told to keep it shut, logged with the distance", says(1, s4, ROOM.id, false) and
    not says(2, s4, ROOM.id, true) and H.find("doors: REFUSED player 1 at .- on " .. ROOM.id .. " .-: 10%.0 m away %(reach 4%.0%)", l4) ~= nil)
-- r18: right above the door but on another level (the sim: a guest the guard had just taken up to the Sky Deck,
-- 2.5 m across from the door it tried, 508 m up): refused, and the log says it is the height, not the distance
local above = near(ROOM, 1.5, 0)
above.z = ROOM.z + 508.1
at(1, above)
H.deliver("crystal_palace:doors:report", 1, { door = ROOM.id, open = true })
H.run(H.now + 100)
check("r18: on another level right above the door: refused, logged as the height (not 'm away')",
    says(1, s4, ROOM.id, false) and H.find("doors: REFUSED player 1 at .- on " .. ROOM.id
        .. " .-: 508%.1 m above the door's floor %(1%.5 m across: the door is on another level%)", l4) ~= nil)
local below = near(ROOM, 0.5, 0)
below.z = ROOM.z - 6.0
at(1, below)
H.deliver("crystal_palace:doors:report", 1, { door = ROOM.id, open = true })
H.run(H.now + 100)
check("r18: ...and one level down: 'below'", H.find("doors: REFUSED player 1 at .- on " .. ROOM.id
    .. " .-: 6%.0 m below the door's floor", l4) ~= nil)
at(1, near(ROOM, 10, 0))
at(3, near(ROOM, 0.5, 0), 0)
H.deliver("crystal_palace:doors:report", 3, { door = ROOM.id, open = true })
H.run(H.now + 100)
check("r17: a player outside the palace's buckets is refused", says(3, s4, ROOM.id, false) and
    H.find("doors: REFUSED player 3 .-: bucket 0 is not the palace's", l4) ~= nil)
H.deliver("crystal_palace:doors:report", 1, { door = "D999", open = true })
H.run(H.now + 100)
check("r17: no such door: refused", H.find("doors: REFUSED player 1 .- on %?: no door D999", l4) ~= nil)
at(4, near(SRV, 0.5, 0))
H.deliver("crystal_palace:doors:hello", 4, { version = "0.10.0", doors = NDOORS, backend = "available" })
H.run(H.now + 100)
local n4 = #(notes[4] or {})
H.deliver("crystal_palace:doors:report", 4, { door = SRV.id, open = true })
H.run(H.now + 100)
check("r17: a guest at the server room's door: refused, told it is staff only", says(4, s4, SRV.id, false) and
    H.find("doors: REFUSED player 4 .- on " .. SRV.id .. " server room %[dome%]: not dome staff", l4) ~= nil and
    #(notes[4] or {}) == n4 + 1 and notes[4][#notes[4]]:find("staff only") ~= nil)
allowedPerms[5] = { ["crystal_palace.staff"] = true }
at(5, near(SRV, 0.5, 0))
H.deliver("crystal_palace:doors:report", 5, { door = SRV.id, open = true })
H.run(H.now + 100)
check("r17: staff open it -- for everyone there, the guest too", says(5, s4, SRV.id, true) and says(4, s4, SRV.id, true))
at(6, near(STAFF, 0.5, 0))
H.deliver("crystal_palace:doors:report", 6, { door = STAFF.id, open = true })
H.run(H.now + 100)
check("r17: a guest at a staff-area door: refused", says(6, s4, STAFF.id, false))
at(7, near(HOME, 0.5, 0))
H.deliver("crystal_palace:doors:report", 7, { door = HOME.id, open = true })
H.run(H.now + 100)
check("r17: a guest at a Staff Residence's door: refused", says(7, s4, HOME.id, false))
at(8, near(GATE, 0.5, 0))
for _ = 1, 7 do H.deliver("crystal_palace:doors:report", 8, { door = GATE.id, open = true }) end
H.run(H.now + 100)
check("r17: more than 6 reports a second from one game: refused", H.find("doors: REFUSED player 8 .-: too many reports", l4) ~= nil)
at(8, near(GATE, 30, 0))           -- they walk on
for _, id in ipairs({ 4, 5, 6, 7 }) do at(id, near(SRV, 12, 0)) end
H.run(H.now + 6000)

-- 6. a player who changes bucket in a doorway takes the open door along (a hotel room's private copy -> the corridor)
local s5 = #H.sent
local l5 = #H.logs
at(9, near(ROOM2, 0.4, 0), 7701)
H.deliver("crystal_palace:doors:hello", 9, { version = "0.10.0", doors = NDOORS, backend = "available" })
H.run(H.now + 300)
H.deliver("crystal_palace:doors:report", 9, { door = ROOM2.id, open = true })
H.run(H.now + 100)
check("r17: opened inside a room's own copy (bucket 7701) for that copy only", says(9, s5, ROOM2.id, true) and
    not CrystalPalace.doorOpenIn(77, ROOM2.id))
P[9].bucket = 77
H.run(H.now + 400)
check("r17: the player steps into the corridor's bucket: the door comes along, opened there", CrystalPalace.doorOpenIn(77, ROOM2.id) and
    H.find("doors: " .. ROOM2.id .. " .- OPEN in bucket 77 %(player 9 came through it from bucket 7701%)", l5) ~= nil)
check("r17: ...and the player's game gets the corridor's snapshot", #sentTo(9, s5, function(p) return p.snapshot and p.bucket == 77 and p.doors[ROOM2.id] end) == 1 and
    H.find("doors: player 9 %(moved from bucket 7701%): bucket 77, %d+ door%(s%) open there", l5) ~= nil)
H.run(H.now + 6000)

-- 7. a player shuts a door in their game: shut for everyone, unless somebody stands in the doorway
at(1, near(GATE, 0.6, 0))
H.deliver("crystal_palace:doors:report", 1, { door = GATE.id, open = true })
H.run(H.now + 1100)
at(2, near(GATE, 0.2, 0.2))
local s6 = #H.sent
H.deliver("crystal_palace:doors:report", 1, { door = GATE.id, open = false })
H.run(H.now + 100)
check("r17: shut in a game while somebody stands in the doorway: kept open, that game told so", says(1, s6, GATE.id, true) and
    CrystalPalace.doorOpenIn(77, GATE.id))
at(2, near(GATE, 8, 0))
H.run(H.now + 1100)
H.deliver("crystal_palace:doors:report", 1, { door = GATE.id, open = false })
H.run(H.now + 100)
check("r17: ...shut for everyone once the doorway is clear", says(2, s6, GATE.id, false) and not CrystalPalace.doorOpenIn(77, GATE.id))
at(1, near(GATE, 25, 0))

-- 8. operators
local l7 = #H.logs
local s7 = #H.sent
H.command(cfg.doors.command, 0, { "open", GATE.id })
H.run(H.now + 100)
check("r17: /cp_doors open <id> from the console opens it in the station's bucket", says(1, s7, GATE.id, true) and
    H.find("doors: " .. GATE.id .. " .- OPEN in bucket 77 %(/cp_doors open by the console%)", l7) ~= nil)
H.command(cfg.doors.command, 0, { "close", GATE.name })
H.run(H.now + 100)
check("r17: /cp_doors close <name>", says(1, s7, GATE.id, false))
H.command(cfg.doors.command, 0, { "open", "nowhere" })
H.run(H.now + 100)
check("r17: /cp_doors open <unknown>: logged", H.find("doors: /cp_doors open nowhere: no such door", l7) ~= nil)
H.command(cfg.doors.command, 0, { "find", "room 294" })
H.run(H.now + 100)
check("r17: /cp_doors find lists doors by name", H.find("doors: find: D%d+ room 294 %(hotel room%) at", l7) ~= nil and
    H.find("doors: find 'room 294': 1 door%(s%)", l7) ~= nil)
H.command(cfg.doors.command, 0, {})
H.run(H.now + 100)
check("r17: /cp_doors status: the doors by kind and the counts", H.find("status: doors " .. NDOORS .. " %(.-hotel room 500.-server room 2, staff room 9.-%); %d+ open; %d+ opened, %d+ closed, %d+ refused", l7) ~= nil)
H.command("cp_status", 0)
H.run(H.now + 100)
check("r17: cp_status includes the doors", H.count("status: doors " .. NDOORS) >= 2)

-- 9. doors that open by themselves (config.doors.autoOpen) for a player who walks up, held while they stand there
cfg.doors.autoOpen = { gate = true }
local l8 = #H.logs
at(10, near(GATE, 1.8, 0))
H.run(H.now + 400)
check("r17: autoOpen: a gate opens for a player who walks up", CrystalPalace.doorOpenIn(77, GATE.id) and
    H.find("doors: " .. GATE.id .. " .- OPEN in bucket 77 %(player 10 walked up", l8) ~= nil)
H.run(H.now + 6000)
check("r17: autoOpen: held open while they stand within the auto radius", CrystalPalace.doorOpenIn(77, GATE.id))
at(10, near(GATE, 9, 0))
H.run(H.now + 400)
check("r17: autoOpen: shut once they walked on", not CrystalPalace.doorOpenIn(77, GATE.id))
cfg.doors.autoOpen = {}

-- 10. staff rights that change while playing: the game is told within a minute
local s9 = #H.sent
allowedPerms[4] = { ["crystal_palace.staff"] = true }
H.run(H.now + 61000)
check("r17: staff rights granted while playing: a new snapshot with them", #sentTo(4, s9, function(p) return p.snapshot and p.access.dome end) == 1 and
    H.find("doors: player 4's staff rights changed") ~= nil)
check("r17: a summary line once a minute", H.find("doors: " .. NDOORS .. " door%(s%) on the station; %d+ opened, %d+ closed, %d+ refused, %d+ carried") ~= nil)

-- (r20) a game's door scan summary: logged once per session, with the doors that matched none
local d0 = #H.logs
local diag = { version = "0.18.0", scans = 40, around = 6, matched = 2, loose = 1, unmatched = 4, found = 3,
               sample = { { id = "0x00000000DEADBEEF", name = "Door", class = "Door", at = "-14997.10 10481.40 15416.00",
                            lift = true, nearest = "D028", across = 3.41, dz = 0 } } }
H.deliver("crystal_palace:doors:diag", 1, diag)
H.deliver("crystal_palace:doors:diag", 1, diag)
H.run(H.now + 10)
check("r20: a game's door scan summary logged once, with the counts", H.count("doors: player 1's game %(client 0%.18%.0%): 40 scan%(s%) "
    .. "on the station, up to 6 game door%(s%) around, up to 2 matched to station doors %(1 loosely%), up to 4 matching none; "
    .. "3 station door%(s%) found") == 1)
check("r20: ...and the doors that matched none, with the nearest station door", H.find("doors:   game door 0x00000000DEADBEEF "
    .. "'Door' %(Door, a lift door%) at %-14997%.10 10481%.40 15416%.00 matched none %-%- nearest station door D028, 3%.41 m across", d0) ~= nil)
H.deliver("crystal_palace:doors:diag", 1, "not a table")
H.run(H.now + 10)
check("r20: a malformed summary is ignored", (H.errors or 0) == 0)

-- (r20) F pressed at a door that stayed shut in the player's game: opened for everyone, logged as such
at(1, near(ROOM, 1.0, 0))
H.run(H.now + 7000)
local k0 = #H.logs
H.deliver("crystal_palace:doors:report", 1, { door = ROOM.id, open = true, how = "key" })
H.run(H.now + 100)
check("r20: F at a shut door opens it for everyone, logged as the key", H.find("doors: " .. ROOM.id .. " " .. ROOM.name ..
    " OPEN in bucket %d+ %(player 1 pressed F at it %(it stayed shut in their game%), %d%.%d m away%)", k0) ~= nil)

-- r22: a guest at a VIP room's door is refused and told it is for VIP members; a VIP member opens it (at the end: the
-- hotel's sweep above runs on the test's clock)
local s22, l22 = #H.sent, #H.logs
at(61, near(VIPD, 0.5, 0))
local n61 = #(notes[61] or {})
H.deliver("crystal_palace:doors:report", 61, { door = VIPD.id, open = true })
H.run(H.now + 100)
check("r22: a guest at the Platinum Room's door: refused, told it is for VIP members only", says(61, s22, VIPD.id, false) and
    H.find("doors: REFUSED player 61 .- on " .. VIPD.id .. " platinum room door %[vip%]: not a VIP member %(none of crystal_palace%.vip, ", l22) ~= nil and
    #(notes[61] or {}) == n61 + 1 and notes[61][#notes[61]]:find("The VIP rooms: VIP members only") ~= nil, notes[61] and notes[61][#notes[61]])
allowedPerms[62] = { ["crystal_palace.vip"] = true }
at(62, near(VIPD, 0.5, 0))
H.deliver("crystal_palace:doors:report", 62, { door = VIPD.id, open = true })
H.run(H.now + 100)
check("r22: a VIP member opens it", says(62, s22, VIPD.id, true))

-- 11. leaving
P[9] = nil
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 9 fn() end
H.run(H.now + 500)
check("no task errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
