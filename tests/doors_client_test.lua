-- crystal_palace client: the palace's doors in a player's game (client/doors.lua). A stand-in for the game's door
-- backend (Open77.doors: near, setOpen, setLocked) holds the palace's doors as the game would -- each at its door's
-- pivot from the station list, with its own entity id -- and the player opens doors with the "interact key" (the test
-- flips a door the way the game does). The server's answers are delivered as network events.
local L = CrystalPalace.layout
local player = { x = -2380.0, y = 365.0, z = 31.3 }
local serverEvents = {}
local calls = { setOpen = 0, setLocked = 0, forced = 0 }
local natives = {}        -- entity id -> { id, position, open, locked, busy, door }
local aimedId = nil       -- (r20) the game door under the crosshair
local notes = {}          -- (r20) what Open77.hud.notify showed
local byDoor = {}         -- station door id -> native

Open77 = {
    time = { monotonic = function() return H.now / 1000 end },
    character = { position = function() return player.x, player.y, player.z end },
    doors = {
        available = function() return true end,
        near = function(r)
            local out = {}
            for _, n in pairs(natives) do
                local dx, dy, dz = n.position.x - player.x, n.position.y - player.y, n.position.z - player.z
                if math.sqrt(dx * dx + dy * dy + dz * dz) <= r then
                    out[#out + 1] = { id = n.id, position = { x = n.position.x, y = n.position.y, z = n.position.z },
                                      open = n.open, locked = n.locked, busy = n.busy, doorType = 1 }
                end
            end
            table.sort(out, function(a, b) return a.id < b.id end)
            return out
        end,
        setOpen = function(id, open, force)
            local n = natives[id]
            if not n then return false, "unknown_door" end
            calls.setOpen = calls.setOpen + 1
            if n.locked and not force then return false, "locked" end
            if n.locked and force then calls.forced = calls.forced + 1 end
            n.open = open == true
            return true
        end,
        setLocked = function(id, locked)
            local n = natives[id]
            if not n then return false, "unknown_door" end
            calls.setLocked = calls.setLocked + 1
            n.locked = locked == true
            return true
        end,
        -- (r20) the door under the crosshair, and a live read of one
        aimed = function()
            local n = aimedId and natives[aimedId]
            if not n then return nil, "nothing" end
            return { id = n.id, name = "Door", class = "Door", position = { x = n.position.x, y = n.position.y, z = n.position.z },
                     open = n.open, locked = n.locked, distance = 1.0 }
        end,
        state = function(id)
            local n = natives[id]
            if not n then return nil, "door_not_streamed" end
            return { id = n.id, open = n.open, locked = n.locked, sealed = false, busy = false,
                     position = { x = n.position.x, y = n.position.y, z = n.position.z } }
        end,
    },
    hud = { notify = function(text) notes[#notes + 1] = text return true end },
}
function TriggerServerEvent(name, payload) table.insert(serverEvents, { name = name, payload = payload, at = H.now }) return true end

-- the palace's doors as the game holds them (a few of each kind is plenty; the rest are far away anyway)
local function firstDoor(pred, skip)
    for _, d in ipairs(L.doors) do if pred(d) and d.id ~= skip then return d end end
end
local ROOM = firstDoor(function(d) return d.kind == "hotel room" end)
local ROOM2 = firstDoor(function(d) return d.kind == "hotel room" end, ROOM.id)
local SRV = firstDoor(function(d) return d.kind == "server room" end)
local k = 0
for _, d in ipairs(L.doors) do
    k = k + 1
    local id = ("0x%016X"):format(0xC0DE0000 + k)
    natives[id] = { id = id, position = { x = d.x + 0.01, y = d.y - 0.01, z = d.z }, open = false, locked = false, busy = false, door = d }
    byDoor[d.id] = natives[id]
end
-- a game door that is not the palace's (left alone)
natives["0xFFFF000000000001"] = { id = "0xFFFF000000000001", position = { x = ROOM.x + 20, y = ROOM.y + 20, z = ROOM.z }, open = false,
                                  locked = false, busy = false }

local function sentReports(from, doorId)
    local out = {}
    for i = from + 1, #serverEvents do
        local e = serverEvents[i]
        if e.name == "crystal_palace:doors:report" and (not doorId or e.payload.door == doorId) then out[#out + 1] = e.payload end
    end
    return out
end
local function server(payload) H.deliver("crystal_palace:doors:set", nil, payload) end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end

-- 1. at NCX: hello at start, nothing else
H.run(H.now + 2000)
check("r17 client: hello at start with the door count and the backend", serverEvents[1] and serverEvents[1].name == "crystal_palace:doors:hello" and
    serverEvents[1].payload.doors == #L.doors and #L.doors == 711 and serverEvents[1].payload.backend == "available")
check("r17 client: off the station nothing is looked at", calls.setOpen == 0 and calls.setLocked == 0)

-- 2. on the station by a hotel room door: hello again, the snapshot, doors found and matched by place
player.x, player.y, player.z = ROOM.cx + 2.0, ROOM.cy + 0.5, ROOM.z + 0.05
local e0 = #serverEvents
H.run(H.now + 300)
check("r17 client: arriving on the station says hello again", #serverEvents > e0 and serverEvents[e0 + 1].name == "crystal_palace:doors:hello")
server({ snapshot = true, bucket = 77, doors = {}, access = { staff = false, dome = false, residences = false, admin = false }, why = "hello" })
H.run(H.now + 600)
check("r17 client: the snapshot is logged with the staff rights", H.find("doors: the server's doors %(hello%): bucket 77, 0 open; this player may open staff doors: none") ~= nil)
check("r17 client: the doors around are found by their place", H.find("doors: found " .. ROOM.id .. " " .. ROOM.name) ~= nil)
check("r17 client: a game door that is not the palace's is left alone (logged once)",
    H.count("doors: 1 game door%(s%) near the player match no station door") == 1 and natives["0xFFFF000000000001"].open == false)

-- 3. the server opens and shuts a door: the game follows
server({ doors = { [ROOM.id] = true }, why = "player 2 opened it" })
H.run(H.now + 300)
check("r17 client: the server opens a door -> it opens here", byDoor[ROOM.id].open == true and
    H.find("doors: " .. ROOM.id .. " " .. ROOM.name .. " opened %(the server has it open%)") ~= nil)
server({ doors = { [ROOM.id] = false }, why = "the doorway is clear" })
H.run(H.now + 300)
check("r17 client: ...and shuts it again", byDoor[ROOM.id].open == false)
local before = #sentReports(0)
check("r17 client: doors this game moved for the server are not reported as the player's", before == 0)

-- 4. the player opens a door here: reported, left open while waiting, the server's yes keeps it open
local e1 = #serverEvents
player.x, player.y = ROOM2.cx + 1.0, ROOM2.cy + 0.5
H.run(H.now + 600)
byDoor[ROOM2.id].open = true           -- the interact key
H.run(H.now + 300)
local rep = sentReports(e1, ROOM2.id)
check("r17 client: the player's door is reported once", #rep == 1 and rep[1].open == true and
    H.find("doors: " .. ROOM2.id .. " .-: this player opened it here %(%d%.%d m away%) %-%- told the server") ~= nil)
check("r17 client: ...and left open while the server answers", byDoor[ROOM2.id].open == true)
server({ doors = { [ROOM2.id] = true }, why = "player 1 opened it" })
H.run(H.now + 2500)
check("r17 client: the server's yes keeps it open (logged)", byDoor[ROOM2.id].open == true and
    H.find("doors: " .. ROOM2.id .. " .-: the server opened it for everyone") ~= nil)
server({ doors = { [ROOM2.id] = false }, why = "the doorway is clear" })
H.run(H.now + 300)
check("r17 client: the server shuts it after the delay", byDoor[ROOM2.id].open == false and #sentReports(e1, ROOM2.id) == 1)

-- 5. refused: shut again; no answer: follows the server
byDoor[ROOM2.id].open = true
H.run(H.now + 300)
server({ doors = { [ROOM2.id] = false }, why = "refused: 10.0 m away" })
H.run(H.now + 300)
check("r17 client: a refusal shuts it again", byDoor[ROOM2.id].open == false and
    H.find("doors: " .. ROOM2.id .. " .-: the server keeps it shut %(refused: 10%.0 m away%)") ~= nil)
H.run(H.now + 1200)
byDoor[ROOM2.id].open = true
H.run(H.now + 2600)
check("r17 client: no answer in 2 s: it follows the server (shut)", byDoor[ROOM2.id].open == false and
    H.find("doors: " .. ROOM2.id .. " .-: no answer from the server in 2%.%d s %-%- following the server") ~= nil)

-- 6. a door that moves while the player is far from it is not theirs: the server's state is put back
player.x, player.y, player.z = ROOM.cx + 10.0, ROOM.cy, ROOM.z + 0.05
H.run(H.now + 600)
byDoor[ROOM.id].open = true
local e2 = #serverEvents
H.run(H.now + 600)
check("r17 client: a far door that moved is not reported, put back as the server has it", #sentReports(e2, ROOM.id) == 0 and
    byDoor[ROOM.id].open == false)

-- 7. staff doors: locked for a guest, unlocked for staff; the server opens one for everyone -- forced open here
player.x, player.y, player.z = SRV.cx + 1.5, SRV.cy, SRV.z + 0.05
H.run(H.now + 600)
check("r17 client: the server room's door is locked in a guest's game", byDoor[SRV.id].locked == true and
    H.find("doors: " .. SRV.id .. " server room locked in this game %(dome staff only%)") ~= nil)
server({ doors = { [SRV.id] = true }, why = "player 5 opened it" })
H.run(H.now + 300)
check("r17 client: staff opened it: forced open in the guest's game too", byDoor[SRV.id].open == true and calls.forced >= 1)
server({ doors = { [SRV.id] = false }, why = "the doorway is clear" })
H.run(H.now + 300)
server({ snapshot = true, bucket = 77, doors = {}, access = { staff = true, dome = true, residences = true, admin = false }, why = "staff rights changed" })
H.run(H.now + 600)
check("r17 client: staff rights: unlocked", byDoor[SRV.id].locked == false and
    H.find("doors: " .. SRV.id .. " server room unlocked in this game %(dome staff%)") ~= nil)

-- 8. a door that will not move is asked again at most every 2 s
local stuck = byDoor[ROOM.id]
player.x, player.y, player.z = ROOM.cx + 8, ROOM.cy, ROOM.z + 0.05
local orig = Open77.doors.setOpen
Open77.doors.setOpen = function(id, open, force) if id == stuck.id then calls.setOpen = calls.setOpen + 1 return false, "busy" end return orig(id, open, force) end
local c0 = calls.setOpen
server({ doors = { [ROOM.id] = true }, why = "player 2 opened it" })
H.run(H.now + 4000)
check("r17 client: a door that refuses to move: asked again every 2 s, not every scan", calls.setOpen - c0 <= 3 and calls.setOpen - c0 >= 2,
    calls.setOpen - c0)
check("r17 client: ...the failure logged (once a minute)", H.count("doors: Open77.doors.setOpen%(" .. ROOM.id .. "%) failed: busy") == 1)
Open77.doors.setOpen = orig

-- 10. (r20) a game door a little off its place: matched loosely, logged once; one that matches nothing: logged with
-- the nearest station door
local function nearestOther(d)
    local best = math.huge
    for _, e in ipairs(L.doors) do
        if e.id ~= d.id and math.abs(e.z - d.z) <= 2.5 then
            local dx, dy = e.x - d.x, e.y - d.y
            best = math.min(best, math.sqrt(dx * dx + dy * dy))
        end
    end
    return best
end
local LOOSE = firstDoor(function(d) return d.kind == "suite" and not d.guard and nearestOther(d) > 5.0 end)
local OPEN_SELF = firstDoor(function(d) return d.kind == "gate" and not d.guard and nearestOther(d) > 5.0 end)
local SKILL = firstDoor(function(d) return d.kind == "passage" and not d.guard and nearestOther(d) > 5.0 end)
check("r20 client: test doors picked (a suite, a gate, a passage, each 5 m from any other)", LOOSE and OPEN_SELF and SKILL,
    { LOOSE and LOOSE.id, OPEN_SELF and OPEN_SELF.id, SKILL and SKILL.id })
local nl = byDoor[LOOSE.id]
nl.position.x = LOOSE.x + 1.30              -- 1.3 m off its place (more than MATCH_ACROSS, less than MATCH_LOOSE)
player.x, player.y, player.z = LOOSE.x + 2.0, LOOSE.y + 0.5, LOOSE.z + 0.05
local l10 = #H.logs
H.run(H.now + 1200)
check("r20 client: a door 1.3 m off its place is matched loosely (logged once, with the offset)",
    H.count("doors: game door " .. nl.id .. " .- is 1%.30 m across from " .. LOOSE.id) == 1)
server({ doors = { [LOOSE.id] = true }, why = "player 4 opened it" })
H.run(H.now + 300)
check("r20 client: ...and follows the server like any other", nl.open == true)
server({ doors = { [LOOSE.id] = false }, why = "the doorway is clear" })
H.run(H.now + 300)
player.x, player.y, player.z = ROOM.cx + 2.0, ROOM.cy + 0.5, ROOM.z + 0.05
H.run(H.now + 600)
check("r20 client: a game door that matches nothing: logged once with the nearest station door",
    H.count("doors: game door 0xFFFF000000000001 'nil' %(nil%) at .- matches no station door %-%- nearest: ") +
    H.count("doors: game door 0xFFFF000000000001 '%?' %(%?%) at .- matches no station door %-%- nearest: ") == 1)

-- 11. (r20) F at a shut door that asks for a skill (the game leaves it shut): the server is asked, the answer opens it
-- with the quest force; at a door the game opens itself: nothing asked; a guest at a staff door: told, nothing asked;
-- F where there is no station door: logged
local ns = byDoor[SKILL.id]
ns.locked = true                              -- what a skill check is to the game: it will not open on its own
player.x, player.y, player.z = SKILL.cx + 1.2, SKILL.cy + 0.3, SKILL.z + 0.05
H.run(H.now + 600)
aimedId = ns.id
local e11, f11 = #serverEvents, calls.forced
CrystalPalace.stationDoorKey()
H.run(H.now + 800)
local rep11 = sentReports(e11, SKILL.id)
check("r20 client: F at a shut skill door: the server asked to open it (how = key)", #rep11 == 1 and rep11[1].open == true and
    rep11[1].how == "key" and H.find("doors: F at " .. SKILL.id .. " .-: still shut .- asked the server to open it for everyone") ~= nil,
    rep11)
server({ doors = { [SKILL.id] = true }, why = "player 1 pressed F at it" })
H.run(H.now + 300)
check("r20 client: ...the server's yes opens it here with the quest force", ns.open == true and calls.forced > f11)
server({ doors = { [SKILL.id] = false }, why = "the doorway is clear" })
H.run(H.now + 300)
local no = byDoor[OPEN_SELF.id]
player.x, player.y, player.z = OPEN_SELF.cx + 1.2, OPEN_SELF.cy + 0.3, OPEN_SELF.z + 0.05
H.run(H.now + 600)
aimedId = no.id
local e12 = #serverEvents
CrystalPalace.stationDoorKey()
H.run(H.now + 100)
no.open = true                                -- an ordinary door: the game opens it on F itself
H.run(H.now + 700)
check("r20 client: F at a door the game opens itself: nothing asked by the key (the scan reports it as before)",
    H.find("doors: F at " .. OPEN_SELF.id .. " .-: the game opened it itself") ~= nil and
    #(function() local o = {} for _, r in ipairs(sentReports(e12, OPEN_SELF.id)) do if r.how == "key" then o[#o + 1] = r end end return o end)() == 0)
server({ doors = { [OPEN_SELF.id] = true }, why = "player 1 opened it" })
H.run(H.now + 300)
server({ doors = { [OPEN_SELF.id] = false }, why = "the doorway is clear" })
H.run(H.now + 300)
server({ snapshot = true, bucket = 77, doors = {}, access = { staff = false, dome = false, residences = false, admin = false }, why = "rights" })
player.x, player.y, player.z = SRV.cx + 1.2, SRV.cy, SRV.z + 0.05
H.run(H.now + 600)
aimedId = byDoor[SRV.id].id
local e13 = #serverEvents
CrystalPalace.stationDoorKey()
H.run(H.now + 800)
check("r20 client: F at a staff door as a guest: told, nothing asked", #sentReports(e13, SRV.id) == 0 and
    H.find("doors: F at " .. SRV.id .. " server room: dome staff only %-%- not asked") ~= nil and notes[#notes] == "Staff only.")
aimedId = nil
player.x, player.y, player.z = LOOSE.x + 30.0, LOOSE.y + 30.0, LOOSE.z + 0.05
CrystalPalace.stationDoorKey()
H.run(H.now + 100)
check("r20 client: F with no station door at the player: logged", H.find("doors: F: no station door at the player") ~= nil)

-- 12. (r20) /cp_door, the minute's summary, and the once-per-session note to the server
player.x, player.y, player.z = ROOM.cx + 2.0, ROOM.cy + 0.5, ROOM.z + 0.05
aimedId = byDoor[ROOM.id].id
H.command("cp_door", 0, {})
H.run(H.now + 50)
check("r20 client: /cp_door logs what is aimed at and the nearest station door", H.find("doors: /cp_door at .-: aimed: " ..
    byDoor[ROOM.id].id .. " 'Door' %(Door%) at .- nearest station door: " .. ROOM.id) ~= nil and notes[#notes]:find("aimed: ", 1, true))
local e14 = #serverEvents
H.run(H.now + 61000)
local diag
for i = e14 + 1, #serverEvents do if serverEvents[i].name == "crystal_palace:doors:diag" then diag = serverEvents[i].payload end end
check("r20 client: the summary line on the station", H.find("doors: on the station: %d+ scan%(s%), up to %d+ game door%(s%) around, "
    .. "up to %d+ matched %(%d+ loosely%), up to %d+ matching none") ~= nil)
check("r20 client: the server hears the scan's summary once, with the door that matched nothing", diag and diag.scans >= 8 and
    diag.matched >= 1 and type(diag.sample) == "table" and #diag.sample >= 1 and diag.sample[1].id == "0xFFFF000000000001" and
    diag.sample[1].at ~= nil, diag)
aimedId = nil

-- 9. off the station
player.x, player.y, player.z = -2380.0, 365.0, 31.3
H.run(H.now + 600)
check("r17 client: off the station (logged with the counts)", H.find("doors: off the station %-%- %d+ change%(s%) shown, %d+ report%(s%) sent") ~= nil)

check("no task errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
