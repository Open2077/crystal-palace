-- crystal_palace client: the palace's doors in a player's game (client/doors.lua). A stand-in for the game's door
-- backend (Open77.doors: near, setOpen, setLocked) holds the palace's doors as the game would -- each at its door's
-- pivot from the station list, with its own entity id -- and the player opens doors with the "interact key" (the test
-- flips a door the way the game does). The server's answers are delivered as network events.
local L = CrystalPalace.layout
local player = { x = -2380.0, y = 365.0, z = 31.3 }
local serverEvents = {}
local calls = { setOpen = 0, setLocked = 0, forced = 0, policy = 0 }
local policyOf = {}       -- (r26) game door id -> what setInteractionAllowed was last told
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
            if n.door and n.door.id == "D028" then n.busyUntil = H.now + 900 end   -- (r26) the round door swings 0.9 s
            return true
        end,
        -- (r26) the game's own opening on a door (vanilla interaction), allowed or not
        setInteractionAllowed = function(id, allowed)
            if not natives[id] then return false, "unknown_door" end
            calls.policy = calls.policy + 1
            policyOf[id] = allowed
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
            return { id = n.id, open = n.open, locked = n.locked, sealed = false, busy = (n.busyUntil or 0) > H.now,
                     openingSpeed = 1, doorType = "HINGED_SIDE_TWO",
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
    serverEvents[1].payload.doors == #L.doors and #L.doors == 730 and serverEvents[1].payload.backend == "available")   -- r36: NCART's entrances lifts (-22), the Medbay's rooms (+12)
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
H.run(H.now)
check("r26 client: the server's change is shown at once (not at the next scan): the door moves with the server's sounds",
    byDoor[ROOM.id].open == true and H.find("doors: " .. ROOM.id .. " " .. ROOM.name .. " opened %(the server opened it%)") ~= nil)
H.run(H.now + 300)
check("r17 client: the server opens a door -> it opens here", byDoor[ROOM.id].open == true)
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

-- 13. (r26) the airlock: the server names D028 an airlock -- its own opening is off here; F and the game's interact ask
-- the server for a cycle (one ask per press); the server's open and shut are shown at once and timed for the server
local AL
for _, d in ipairs(L.doors) do if d.id == "D028" then AL = d end end
local na = byDoor["D028"]
local function events(from, name)
    local out = {}
    for i = from + 1, #serverEvents do if serverEvents[i].name == name then out[#out + 1] = serverEvents[i] end end
    return out
end
player.x, player.y, player.z = AL.cx, AL.cy - 2.0, AL.z + 0.05      -- on the gangway, 2 m off
local l13 = #H.logs
server({ snapshot = true, bucket = 77, doors = {}, access = { staff = false, dome = false, residences = false, admin = false },
         airlocks = { D028 = true }, why = "hello" })
H.run(H.now + 600)
check("r26 client: the snapshot's airlock: its own opening off in this game (once), logged with how it moves",
    policyOf[na.id] == false and H.count("doors: D028 sky deck gate %(" .. na.id .. "%) is an airlock: the game's own opening is off") == 1 and
    H.find("doors: D028 sky deck gate: how it moves here: busy=false, doorType=HINGED_SIDE_TWO, openingSpeed=1", l13) ~= nil and
    H.find("doors: airlocks %(F asks the server for a cycle%): D028", l13) ~= nil)
aimedId = na.id
local e15, t15 = #serverEvents, H.now
CrystalPalace.stationDoorKey()
H.run(H.now)
local asks = events(e15, "crystal_palace:airlock:request")
check("r26 client: F at the airlock asks the server for a cycle at once (no wait for the game, no door report)",
    #asks == 1 and asks[1].payload.door == "D028" and asks[1].payload.how == "F" and asks[1].at == t15 and
    #events(e15, "crystal_palace:doors:report") == 0 and na.open == false)
TriggerEvent("open77:doorInteract", na.id, "1", "false")
H.run(H.now + 10)
check("r26 client: the game's interact of the same press is the same ask (one request)", #events(e15, "crystal_palace:airlock:request") == 1)
H.run(H.now + 1300)
TriggerEvent("open77:doorInteract", na.id, "1", "false")
H.run(H.now + 10)
local asks2 = events(e15, "crystal_palace:airlock:request")
check("r26 client: interact again later: asked again", #asks2 == 2 and asks2[2].payload.how:find("^interact") ~= nil)
TriggerEvent("open77:doorInteract", "0xNOTOURS", "1", "true")
H.run(H.now + 10)
check("r26 client: interact at another door: nothing asked", #events(e15, "crystal_palace:airlock:request") == 2)
local e16, t16 = #serverEvents, H.now
server({ doors = { D028 = true }, why = "the airlock cycled for player 1 (arriving)" })
H.run(H.now)
check("r26 client: the cycle's open is shown at once", na.open == true and H.find("doors: D028 sky deck gate opened %(the server opened it%)") ~= nil)
H.run(H.now + 1500)
local tm = events(e16, "crystal_palace:airlock:timing")
check("r26 client: the door's opening timed (0.9 s swing, 50 ms steps) and told the server with its fields",
    #tm == 1 and tm[1].payload.door == "D028" and tm[1].payload.action == "open" and tm[1].payload.ms >= 900 and tm[1].payload.ms <= 1000 and
    tm[1].payload.fields and tm[1].payload.fields.openingSpeed == 1 and #events(e16, "crystal_palace:doors:report") == 0, tm[1] and tm[1].payload.ms)
local e17 = #serverEvents
server({ doors = { D028 = false }, why = "open 8.5 s, the doorway is clear" })
H.run(H.now + 1500)
local tm2 = events(e17, "crystal_palace:airlock:timing")
check("r26 client: ...and its closing (the seal lines up with it on the server)", #tm2 == 1 and tm2[1].payload.action == "close" and
    na.open == false and H.find("doors: D028 sky deck gate shut in %d+ ms in this game %(moving %d+ ms%)") ~= nil)
local l18 = #H.logs
server({ snapshot = true, bucket = 77, doors = {}, access = { staff = false, dome = false, residences = false, admin = false },
         airlocks = {}, why = "airlocks off" })
H.run(H.now + 600)
check("r26 client: the airlocks off: the game's own opening back", policyOf[na.id] == true and
    H.find("doors: D028 sky deck gate is an ordinary door again: the game's own opening is back", l18) ~= nil)
local e19 = #serverEvents
CrystalPalace.stationDoorKey()
H.run(H.now + 800)
check("r26 client: ...and F there is the ordinary door's again (the server is asked to open it, no cycle)",
    #events(e19, "crystal_palace:airlock:request") == 0 and #sentReports(e19, "D028") == 1)
server({ doors = { D028 = false }, why = "refused" })
H.run(H.now + 300)
aimedId = nil

-- 14. (r26b) a door in transit. After this game's command the game reads the door's old state for a moment (it has not
-- started to move), then it moves for 6 s (the Cynosure doors: openingTime 6.0). r26 took that first read for the
-- player's move: "this player shut it" right after the server opened the hatch (the server shut it again), "this player
-- opened it" right after the server shut the airlock (the server cycled it again), and a second command to the same door.
local slow, perDoor, slowMode = {}, {}, true
local origSet, origNear, origState = Open77.doors.setOpen, Open77.doors.near, Open77.doors.state
local function isSlow(n) return slowMode and n and n.door and (n.door.id == "D712" or n.door.id == "D028") end
local function settle(n)
    local s = slow[n.id]
    if not s then return end
    if H.now >= s.endAt then
        n.open, n.busy, n.busyUntil, slow[n.id] = s.to, false, 0, nil
    elseif H.now >= s.startAt then
        n.busy, n.busyUntil = true, s.endAt
    end
end
Open77.doors.setOpen = function(id, open, force)
    local n = natives[id]
    if isSlow(n) then
        calls.setOpen = calls.setOpen + 1
        perDoor[n.door.id] = (perDoor[n.door.id] or 0) + 1
        slow[id] = { to = open == true, startAt = H.now + 400, endAt = H.now + 6400 }
        return true
    end
    return origSet(id, open, force)
end
Open77.doors.near = function(r) for _, n in pairs(natives) do settle(n) end return origNear(r) end
Open77.doors.state = function(id)
    local n = natives[id]
    if n then settle(n) end
    local st, why = origState(id)
    if st and isSlow(n) then st.openingTime = 6.0 end
    return st, why
end
local HATCH, nh = nil, byDoor["D712"]
for _, d in ipairs(L.doors) do if d.id == "D712" then HATCH = d end end
player.x, player.y, player.z = HATCH.cx + 0.4, HATCH.cy + 2.0, HATCH.z + 0.05       -- 2 m from the hatch
server({ snapshot = true, bucket = 77, doors = {}, access = { staff = false, dome = false, residences = false, admin = false },
         airlocks = { D028 = true }, why = "airlocks on" })
H.run(H.now + 600)
local e20, l20 = #serverEvents, #H.logs
server({ doors = { D712 = true }, why = "player 2 pressed F at it" })
H.run(H.now + 300)
check("r26b client: the hatch's first look after this game opened it reads it shut, not moving yet -- and nothing is reported",
    nh.open == false and nh.busy ~= true and #sentReports(e20, "D712") == 0 and
    H.find("doors: D712 sky port hatch opened %(the server opened it%) %-%- in transit up to 7%.5 s", l20) ~= nil)
H.run(H.now + 7000)
check("r26b client: ...through its 6 s swing: no report, no second command (r26: 'this player shut it' 0.1 s after the open)",
    nh.open == true and #sentReports(e20, "D712") == 0 and perDoor.D712 == 1, { open = nh.open, n = perDoor.D712 })
nh.open = false                                    -- the player shuts it here (at rest open: it moves again)
H.run(H.now + 600)
local r20 = sentReports(e20, "D712")
check("r26b client: once at rest, the player's own move is theirs again: reported", #r20 == 1 and r20[1].open == false and
    H.find("doors: D712 sky port hatch: this player shut it here", l20) ~= nil)
server({ doors = { D712 = false }, why = "player 1 shut it in their game" })
H.run(H.now + 300)
-- the airlock: the server opens it at the cycle's end, then shuts it
local AL2 = nil
for _, d in ipairs(L.doors) do if d.id == "D028" then AL2 = d end end
local na2 = byDoor["D028"]
player.x, player.y, player.z = AL2.cx + 0.3, AL2.cy - 1.8, AL2.z + 0.05            -- on the gangway at the door
H.run(H.now + 2100)                                -- (a timing per door and way at most every 20 s: section 13's is older)
local e21, l21 = #serverEvents, #H.logs
server({ doors = { D028 = true }, why = "the airlock cycled for player 1 (arriving)" })
H.run(H.now + 7200)
server({ doors = { D028 = false }, why = "open 14.0 s, the doorway is clear" })
H.run(H.now + 300)
check("r26b client: the airlock's first look after this game shut it reads it open, not moving -- not reported (r26: 'this "
    .. "player opened it', and the server cycled the airlock again)", na2.open == true and #sentReports(e21, "D028") == 0)
H.run(H.now + 7200)
local tm21 = {}
for i = e21 + 1, #serverEvents do
    if serverEvents[i].name == "crystal_palace:airlock:timing" then tm21[#tm21 + 1] = serverEvents[i].payload end
end
check("r26b client: ...the airlock opened and shut once each: one command each way, no report, each timed once (6.4 s)",
    na2.open == false and #sentReports(e21, "D028") == 0 and perDoor.D028 == 2 and #tm21 == 2 and tm21[1].action == "open" and
    tm21[2].action == "close" and tm21[1].ms >= 6400 and tm21[1].ms <= 6500 and tm21[2].ms >= 6400 and tm21[2].ms <= 6500,
    { n = perDoor.D028, t = #tm21, a = tm21[1] and tm21[1].ms, b = tm21[2] and tm21[2].ms })
check("r26b client: the transit ends when the door is at rest that way, not on the clock (nothing 'past its time')",
    H.count("following the server again") == 0)
slowMode = false
Open77.doors.setOpen, Open77.doors.near, Open77.doors.state = origSet, origNear, origState

-- 9. off the station
player.x, player.y, player.z = -2380.0, 365.0, 31.3
H.run(H.now + 600)
check("r17 client: off the station (logged with the counts)", H.find("doors: off the station %-%- %d+ change%(s%) shown, %d+ report%(s%) sent") ~= nil)

check("no task errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
