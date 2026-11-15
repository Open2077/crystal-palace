-- crystal_palace client: Night City's doors that ask for a skill (client/ncdoors.lua, r19). A stand-in for the game's
-- door backend (Open77.doors: aimed, state, near, setOpen, setLocked) holds a few Night City doors the way the game
-- does; the "force key" is the key mapping's callback, pressed by the test; the server's answers are network events.
local player = { x = -1428.5, y = 1257.0, z = 23.05 }
local serverEvents = {}
local mapping = {}                          -- id -> { name, key, cb } as registered
local calls = { setOpen = 0, setLocked = 0, aimed = 0 }
local natives = {}                          -- entity id -> door
local aimedId = nil                         -- the door under the crosshair
local vanillaOpens = {}                     -- door id -> true: the game's own interaction opens it when the key is pressed

local function door(id, x, y, z, extra)
    local d = { id = id, class = "Door", name = "Door", position = { x = x, y = y, z = z }, open = false, locked = false,
                sealed = false, busy = false, lift = false, streamed = true }
    for k, v in pairs(extra or {}) do d[k] = v end
    natives[id] = d
    return d
end
local function snap(d)
    local dx, dy, dz = d.position.x - player.x, d.position.y - player.y, d.position.z - player.z
    return { id = d.id, class = d.class, name = d.name, position = { x = d.position.x, y = d.position.y, z = d.position.z },
             distance = math.sqrt(dx * dx + dy * dy + dz * dz), open = d.open, closed = not d.open, locked = d.locked,
             sealed = d.sealed, busy = d.busy, lift = d.lift, playerAuthorised = true }
end

Open77 = {
    time = { monotonic = function() return H.now / 1000 end },
    character = { position = function() return player.x, player.y, player.z end },
    doors = {
        available = function() return true end,
        aimed = function()
            calls.aimed = calls.aimed + 1
            local d = aimedId and natives[aimedId]
            if not d or not d.streamed then return nil, "no_door_targeted" end
            return snap(d)
        end,
        state = function(id)
            local d = natives[id]
            if not d or not d.streamed then return nil, "door_not_streamed" end
            return snap(d)
        end,
        near = function(r)
            local out = {}
            for _, d in pairs(natives) do
                local s = snap(d)
                if d.streamed and s.distance <= r then out[#out + 1] = s end
            end
            table.sort(out, function(a, b) return a.id < b.id end)
            return out
        end,
        setOpen = function(id, open, force)
            local d = natives[id]
            if not d or not d.streamed then return false, "door_not_streamed" end
            calls.setOpen = calls.setOpen + 1
            calls.lastForce = force
            if d.locked and not force then return false, "locked" end
            d.open = open == true
            return true
        end,
        setLocked = function(id, locked, force)
            local d = natives[id]
            if not d or not d.streamed then return false, "door_not_streamed" end
            calls.setLocked = calls.setLocked + 1
            calls.lastLockForce = force
            d.locked = locked == true
            return true
        end,
    },
}
function RegisterKeyMapping(id, name, key, cb)
    mapping[id] = { name = name, key = key, cb = cb, n = ((mapping[id] or {}).n or 0) + 1 }
    return true, key
end
function TriggerServerEvent(name, payload) table.insert(serverEvents, { name = name, payload = payload, at = H.now }) return true end

local function press()
    local m = mapping["crystal_palace.force_door"]
    -- the game's own interaction happens too (the mapping only observes): an ordinary door opens by itself
    if aimedId and vanillaOpens[aimedId] and natives[aimedId] then
        SetTimeout(150, function() natives[aimedId].open = true end)
    end
    m.cb("crystal_palace.force_door")
end
local function requests(from)
    local out = {}
    for i = from + 1, #serverEvents do
        if serverEvents[i].name == "crystal_palace:ncdoors:force" then out[#out + 1] = serverEvents[i].payload end
    end
    return out
end
local function server(name, payload) H.deliver(name, nil, payload) end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end

local SKILL = door("0xFC85EAE29622BAC2", -1430.0, 1257.0, 23.0, { name = "LocKey#74" })    -- shut, a skill check: stays shut
local PLAIN = door("0x0000000000000A01", -1430.0, 1258.5, 23.0)                            -- an ordinary door: the game opens it
local LIFT = door("0x0000000000000A02", -1429.0, 1255.0, 23.0, { lift = true })
local SEALED = door("0x0000000000000A03", -1427.0, 1255.0, 23.0, { sealed = true })
local FAR = door("0x0000000000000A04", -1424.0, 1257.0, 23.0)                              -- 4.5 m from the player
local LOCKED = door("0x0000000000000A05", -1428.0, 1259.0, 23.0, { locked = true })
vanillaOpens[PLAIN.id] = true

-- 1. at start: the key mapping (F), then hello
H.run(H.now + 2500)
local m = mapping["crystal_palace.force_door"]
check("r19 client: the force key is a key mapping, F by default, with a name for the KEY BINDINGS tab",
    m ~= nil and m.key == "F" and m.name == "Force a shut door open (Night City)")
local hello = serverEvents[1]
check("r19 client: hello after start: the build, the door backend and the key", hello and hello.name == "crystal_palace:ncdoors:hello"
    and hello.payload.version == "0.12.0" and hello.payload.backend == "available" and hello.payload.key == "key F")

-- 2. before the server's settings arrive the key does nothing
aimedId = SKILL.id
local e0 = #serverEvents
press()
H.run(H.now + 1000)
check("r19 client: off until the server says it is on", #requests(e0) == 0 and calls.aimed == 0)
server("crystal_palace:ncdoors:config", { enabled = true, reach = 3.0, key = "F", locked = true })
H.run(H.now + 10)
check("r19 client: the server's settings logged", H.find("ncdoors: the server says: forcing doors on %(reach 3%.0 m, locked doors forced too%); key F") ~= nil)

-- 3. the key at a shut door that asks for a skill: the game leaves it shut -> the server is asked
local e1, l1 = #serverEvents, #H.logs
press()
H.run(H.now + 400)
check("r19 client: the game gets half a second first", #requests(e1) == 0)
H.run(H.now + 200)
local r1 = requests(e1)[1]
check("r19 client: ...then asks the server, with the door's id, place, name, class and lock", r1 and r1.id == SKILL.id
    and r1.x == SKILL.position.x and r1.y == SKILL.position.y and r1.z == SKILL.position.z and r1.name == "LocKey#74"
    and r1.class == "Door" and r1.locked == false and r1.sealed == false and r1.lift == false)
check("r19 client: ...logged", H.find("ncdoors: 0xFC85EAE29622BAC2 'LocKey#74' %(Door, 1%.5 m, unlocked%): the game left it shut "
    .. "%-%- asked the server to force it", l1) ~= nil)
press()
H.run(H.now + 700)
check("r19 client: one request per door in flight (pressed again at once)", #requests(e1) == 1)

-- 4. the server forces it: unlocked if locked, opened with the quest-authority action
local l2 = #H.logs
server("crystal_palace:ncdoors:open", { doors = { { id = SKILL.id, x = SKILL.position.x, y = SKILL.position.y, z = SKILL.position.z,
    name = "LocKey#74" } }, by = 1, why = "player 1 forced it" })
H.run(H.now + 10)
check("r19 client: the server's door is forced open here (the game's quest-authority action)", SKILL.open == true and calls.lastForce == true)
check("r19 client: ...logged with why and how far", H.find("ncdoors: 0xFC85EAE29622BAC2 'LocKey#74' forced open here %(player 1 forced it; "
    .. "1%.5 m from this player%)", l2) ~= nil)

-- 5. an ordinary door: the game opens it itself, nothing is asked
aimedId = PLAIN.id
local e3, l3 = #serverEvents, #H.logs
press()
H.run(H.now + 700)
check("r19 client: an ordinary door the game opens itself: nothing asked", #requests(e3) == 0 and PLAIN.open == true
    and H.find("ncdoors: 0x0000000000000A01 'Door': the game opened it itself %-%- nothing to force", l3) ~= nil)

-- 6. what is never asked for: a lift door, a sealed door, a door out of reach, an open one, no door at all
local e4, l4 = #serverEvents, #H.logs
aimedId = LIFT.id; press(); H.run(H.now + 700)
aimedId = SEALED.id; press(); H.run(H.now + 700)
aimedId = FAR.id; press(); H.run(H.now + 700)
aimedId = SKILL.id; press(); H.run(H.now + 700)        -- open by now
aimedId = nil; press(); H.run(H.now + 700)
check("r19 client: a lift door, a sealed door, a door 4.5 m away, an open door, no door: nothing asked", #requests(e4) == 0)
check("r19 client: ...the first three logged with why", H.find("ncdoors: 0x0000000000000A02 'Door' is a lift door: never forced", l4) ~= nil
    and H.find("ncdoors: 0x0000000000000A03 'Door' is sealed: left as it is", l4) ~= nil
    and H.find("ncdoors: 0x0000000000000A04 'Door' is 4%.5 m away %(reach 3%.0%): not forced", l4) ~= nil)

-- 7. a locked door: asked (locked = true on this server); forced here: unlocked first, then opened
aimedId = LOCKED.id
local e5 = #serverEvents
press()
H.run(H.now + 700)
local r5 = requests(e5)[1]
check("r19 client: a locked door is asked for too, marked locked", r5 and r5.id == LOCKED.id and r5.locked == true)
server("crystal_palace:ncdoors:open", { doors = { { id = LOCKED.id, x = LOCKED.position.x, y = LOCKED.position.y, z = LOCKED.position.z } },
    by = 1, why = "player 1 forced it" })
H.run(H.now + 10)
check("r19 client: ...forced here: unlocked (quest authority), then opened", LOCKED.locked == false and LOCKED.open == true
    and calls.lastLockForce == true)

-- 8. a door forced by someone else that is not streamed in here yet: looked for every second, forced once it streams
local LATE = door("0x0000000000000B01", -1450.0, 1270.0, 23.0, { streamed = false })
local l6 = #H.logs
server("crystal_palace:ncdoors:open", { doors = { { id = LATE.id, x = -1450.0, y = 1270.0, z = 23.0, name = "Door" } }, by = 2,
    why = "forced 12 s ago by player 2" })
H.run(H.now + 3000)
check("r19 client: a forced door not streamed in yet: waited for", LATE.open == false
    and H.find("ncdoors: 0x0000000000000B01 'Door' %(forced 12 s ago by player 2%): not streamed in here yet", l6) ~= nil)
LATE.streamed = true
H.run(H.now + 1100)
check("r19 client: ...forced once it streams in", LATE.open == true)
local GONE = door("0x0000000000000B02", -1460.0, 1280.0, 23.0, { streamed = false })
local l7 = #H.logs
server("crystal_palace:ncdoors:open", { doors = { { id = GONE.id, x = -1460.0, y = 1280.0, z = 23.0 } }, by = 2, why = "player 2 forced it" })
H.run(H.now + 62000)
check("r19 client: ...or dropped after a minute", GONE.open == false
    and H.find("ncdoors: 0x0000000000000B02 'door': not streamed in here within 60 s %-%- dropped", l7) ~= nil)

-- 9. a refusal is logged; the door can be asked for again
local l8 = #H.logs
server("crystal_palace:ncdoors:refused", { id = FAR.id, why = "4.5 m away (reach 3.0)" })
H.run(H.now + 10)
check("r19 client: a refusal logged", H.find("ncdoors: the server did not force 0x0000000000000A04: 4%.5 m away %(reach 3%.0%)", l8) ~= nil)

-- 10. on the station: the key is the palace's (client/doors.lua), and a forced door is not touched
player.x, player.y, player.z = -14997.1, 10479.9, 15416.0
local ST = door("0x0000000000000C01", -14997.1, 10481.4, 15416.0)
aimedId = ST.id
local e9 = #serverEvents
local aimedBefore = calls.aimed
press()
H.run(H.now + 700)
check("r19 client: on the station the key does nothing here", #requests(e9) == 0 and calls.aimed == aimedBefore)
local l9 = #H.logs
server("crystal_palace:ncdoors:open", { doors = { { id = ST.id, x = -14997.1, y = 10481.4, z = 15416.0 } }, by = 3, why = "player 3 forced it" })
H.run(H.now + 10)
check("r19 client: ...and a forced door that arrives there is dropped", ST.open == false
    and H.find("ncdoors: 0x0000000000000C01 'door': this player is on the station now %-%- dropped", l9) ~= nil)

-- 11. off again (the server's /cp_ncdoors off), and a server with another default key
player.x, player.y, player.z = -1428.5, 1257.0, 23.05
server("crystal_palace:ncdoors:config", { enabled = false, reach = 3.0, key = "F", locked = true })
H.run(H.now + 10)
SKILL.open = false
aimedId = SKILL.id
local e10 = #serverEvents
press()
H.run(H.now + 700)
check("r19 client: off: the key does nothing", #requests(e10) == 0)
local n0 = m.n
server("crystal_palace:ncdoors:config", { enabled = true, reach = 3.0, key = "G", locked = false })
H.run(H.now + 10)
check("r19 client: another default key from the server: registered again (a player's own rebind is kept by Open77)",
    mapping["crystal_palace.force_door"].key == "G" and mapping["crystal_palace.force_door"].n == n0 + 1)
aimedId = LOCKED.id
LOCKED.open, LOCKED.locked = false, true
local e11, l11 = #serverEvents, #H.logs
press()
H.run(H.now + 700)
check("r19 client: a server that forces only unlocked doors: a locked one is not asked for", #requests(e11) == 0
    and H.find("ncdoors: 0x0000000000000A05 'Door' is locked, and this server forces only unlocked doors", l11) ~= nil)
check("r19 client: no errors in the game's tasks", (H.errors or 0) == 0, H.errors)
return results
end
return T
