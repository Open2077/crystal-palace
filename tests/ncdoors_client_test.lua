-- crystal_palace client: Night City's doors that ask for a skill (client/ncdoors.lua, r19; r19b: step by step, checked,
-- reported). A stand-in for the game's door backend (Open77.doors) holds a few Night City doors the way the game does --
-- including how Open77's bridge applies an action: accepted at once, applied a moment later, refused silently by the door
-- when it will not do it (the non-forced open of a locked or sealed door). Each test door says which ways open it: the
-- game's own unlock and open as open77_forcedoor's /forcedoor sends them ("toggle", the way the owner saw work in game on
-- 2026-11-15), the quest force-open, after a reset, moved into the floor, or none. The "force key" is the key mapping's
-- callback, pressed by the test; the server's answers are network events.
local player = { x = -1428.5, y = 1257.0, z = 23.05 }
local serverEvents = {}
local mapping = {}                          -- id -> { name, key, cb } as registered
local calls = {}                            -- { fn, id, n (argument count), a2, a3 } in order
local natives = {}                          -- entity id -> door
local aimedId = nil                         -- the entity under the crosshair
local vanillaOpens = {}                     -- door id -> true: the game's own interaction opens it when the key is pressed
local APPLY_MS = 60                         -- an accepted action reaches the door this much later

local function door(id, x, y, z, extra)
    local d = { id = id, class = "Door", name = "Door", position = { x = x, y = y, z = z }, open = false, locked = false,
                sealed = false, busy = false, lift = false, streamed = true, controller = true,
                works = { toggle = true, quest = true, sink = true, reset = false } }
    for k, v in pairs(extra or {}) do
        if k == "works" then for w, b in pairs(v) do d.works[w] = b end else d[k] = v end
    end
    d.authored = { locked = d.locked, sealed = d.sealed }
    natives[id] = d
    return d
end
local function snap(d)
    local dx, dy, dz = d.position.x - player.x, d.position.y - player.y, d.position.z - player.z
    local s = { id = d.id, class = d.class, name = d.name, position = { x = d.position.x, y = d.position.y, z = d.position.z },
                distance = math.sqrt(dx * dx + dy * dy + dz * dz) }
    if d.controller then
        s.open, s.closed, s.locked, s.sealed, s.busy, s.lift = d.open, not d.open, d.locked, d.sealed, d.busy, d.lift
        s.playerAuthorised = true
    end
    return s
end
-- n: how many arguments the resource passed (open(id) and open(id, nil) differ for Open77: the second is `force`)
local function record(fn, n, id, a2, a3)
    calls[#calls + 1] = { fn = fn, id = id, n = n, a2 = a2, a3 = a3 }
end
local function live(id)
    local d = natives[id]
    if not d or not d.streamed then return nil, "door_not_streamed" end
    if not d.controller then return nil, "not_a_door" end
    return d
end
local function setOpen(id, open, force)
    local d, why = live(id)
    if not d then return false, why end
    SetTimeout(APPLY_MS, function()
        if force then                                            -- the quest force-open: opens, unlocks, unseals
            if d.works.quest then d.open, d.locked, d.sealed = open == true, false, false end
        elseif not d.locked and not d.sealed and d.works.toggle then
            d.open = open == true                                -- the game's own open: refused by a locked or sealed door
        end
    end)
    return true
end
local function setLocked(id, locked, force)
    local d, why = live(id)
    if not d then return false, why end
    SetTimeout(APPLY_MS, function() if force or not d.sealed then d.locked = locked == true end end)
    return true
end

Open77 = {
    time = { monotonic = function() return H.now / 1000 end },
    character = { position = function() return player.x, player.y, player.z end },
    doors = {
        available = function() return true end,
        aimed = function()
            record("aimed", 0)
            local d = aimedId and natives[aimedId]
            if not d or not d.streamed then return nil, "no_door_targeted" end
            if not d.controller then return nil, "not_a_door" end
            return snap(d)
        end,
        aimedAny = function()
            local d = aimedId and natives[aimedId]
            if not d or not d.streamed then return false, "nothing_targeted" end
            return snap(d)
        end,
        state = function(id)
            local d, why = live(id)
            if not d then return nil, why end
            return snap(d)
        end,
        near = function(r)
            local out = {}
            for _, d in pairs(natives) do
                local s = snap(d)
                if d.streamed and d.controller and s.distance <= r then out[#out + 1] = s end
            end
            table.sort(out, function(a, b) return a.id < b.id end)
            return out
        end,
        setOpen = function(...)
            local id, open, force = ...
            record("setOpen", select("#", ...), id, open, force)
            return setOpen(id, open, force)
        end,
        open = function(...)
            local id, force = ...
            record("open", select("#", ...), id, force)
            return setOpen(id, true, force)
        end,
        setLocked = function(...)
            local id, locked, force = ...
            record("setLocked", select("#", ...), id, locked, force)
            return setLocked(id, locked, force)
        end,
        unlock = function(...)
            local id, force = ...
            record("unlock", select("#", ...), id, force)
            return setLocked(id, false, force)
        end,
        setSealed = function(id, sealed, force)
            record("setSealed", 3, id, sealed, force)
            local d, why = live(id)
            if not d then return false, why end
            SetTimeout(APPLY_MS, function() d.sealed = sealed == true end)
            return true
        end,
        reset = function(id)
            record("reset", 1, id)
            local d, why = live(id)
            if not d then return false, why end
            SetTimeout(APPLY_MS, function()
                d.open, d.locked, d.sealed = false, d.authored.locked, d.authored.sealed
                if d.works.reset then d.works.toggle = true end      -- a door stuck in a state the reset clears
            end)
            return true
        end,
        sink = function(id, depth)
            record("sink", 2, id, depth)
            local d = natives[id]
            if not d or not d.streamed then return false, "door_not_streamed" end
            if not d.works.sink then return false, "door_state_unavailable" end
            d.position.z = d.position.z - (depth or 3.0)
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
local function sentOf(name, from)
    local out = {}
    for i = from + 1, #serverEvents do
        if serverEvents[i].name == name then out[#out + 1] = serverEvents[i].payload end
    end
    return out
end
local function requests(from) return sentOf("crystal_palace:ncdoors:force", from) end
local function resultFor(from, id)
    for _, r in ipairs(sentOf("crystal_palace:ncdoors:result", from)) do if r.id == id then return r end end
    return nil
end
local function callsOf(fn, id, from)
    local out = {}
    for i = (from or 0) + 1, #calls do
        local c = calls[i]
        if c.fn == fn and (id == nil or c.id == id) then out[#out + 1] = c end
    end
    return out
end
local function server(name, payload) H.deliver(name, nil, payload) end
local function forced(d, why, how)
    server("crystal_palace:ncdoors:open", { doors = { { id = d.id, x = d.position.x, y = d.position.y, z = d.position.z, name = d.name,
        how = how } }, by = 2, why = why or "player 2 forced it" })
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail)
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end

local SKILL = door("0xFC85EAE29622BAC2", -1430.0, 1257.0, 23.0, { name = "LocKey#74" })   -- shut, a skill check: the game leaves it
local PLAIN = door("0x0000000000000A01", -1430.0, 1258.5, 23.0)                           -- an ordinary door: the game opens it
local LIFT = door("0x0000000000000A02", -1429.0, 1255.0, 23.0, { lift = true })
local SEALED = door("0x0000000000000A03", -1427.0, 1255.0, 23.0, { sealed = true })
local FAR = door("0x0000000000000A04", -1424.0, 1257.0, 23.0)                             -- 4.5 m from the player
local LOCKED = door("0x0000000000000A05", -1428.0, 1259.0, 23.0, { locked = true })
local QUEST = door("0x0000000000000A06", -1431.0, 1256.0, 23.0, { works = { toggle = false } })        -- only the quest force
local QUEST2 = door("0x0000000000000A07", -1431.0, 1258.0, 23.0, { works = { toggle = false } })
local RESETFIX = door("0x0000000000000A08", -1427.5, 1258.0, 23.0, { works = { toggle = false, quest = false, reset = true } })
local STUBBORN = door("0x0000000000000A09", -1429.5, 1259.0, 23.0, { works = { toggle = false, quest = false } })   -- only the sink
local HOPELESS = door("0x0000000000000A0A", -1429.0, 1259.5, 23.0, { works = { toggle = false, quest = false, sink = false } })
local STATIC = door("0x0000000000001D01", -1429.6, 1257.0, 23.0, { controller = false, class = "entEntity", name = "static door" })
local VENDING = door("0x0000000000001D02", -1429.6, 1256.5, 23.0, { controller = false, class = "VendingMachine", name = "Cirrus" })
local GUARD = door("0x0000000000001D03", -1429.6, 1257.5, 23.0, { controller = false, class = "NPCPuppet", name = "door guard" })
vanillaOpens[PLAIN.id] = true

-- 1. at start: the key mapping (F), then hello with the door natives this client has
H.run(H.now + 2500)
local m = mapping["crystal_palace.force_door"]
check("r19 client: the force key is a key mapping, F by default, with a name for the KEY BINDINGS tab",
    m ~= nil and m.key == "F" and m.name == "Force a shut door open (Night City)")
local hello = serverEvents[1]
check("r19b client: hello after start: the build (0.13.0), the door backend, the door natives it has, the key",
    hello and hello.name == "crystal_palace:ncdoors:hello" and hello.payload.version == "0.13.0" and hello.payload.backend == "available"
    and hello.payload.natives == "aimedAny unlock open reset setSealed sink" and hello.payload.key == "key F")

-- 2. before the server's settings arrive the key does nothing
aimedId = SKILL.id
local e0 = #serverEvents
press()
H.run(H.now + 1000)
check("r19 client: off until the server says it is on", #requests(e0) == 0 and #callsOf("aimed") == 0)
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
    and r1.class == "Door" and r1.locked == false and r1.sealed == false and r1.lift == false and r1.kind == "door")
check("r19 client: ...logged", H.find("ncdoors: 0xFC85EAE29622BAC2 'LocKey#74' %(Door, 1%.5 m, unlocked%): the game left it shut "
    .. "%-%- asked the server to force it %(door%)", l1) ~= nil)
press()
H.run(H.now + 700)
check("r19 client: one request per door in flight (pressed again at once)", #requests(e1) == 1)

-- 4. the server approves: forced here the way /forcedoor does it -- unlock, then open, the game's own actions, no force
local e2, l2, c2 = #serverEvents, #H.logs, #calls
forced(SKILL, "player 1 forced it")
H.run(H.now + 100)
check("r19b client: nothing said or reported before the door is read back (r19 logged \"forced open here\" at once)",
    H.find("forced open here", l2) == nil and resultFor(e2, SKILL.id) == nil)
H.run(H.now + 800)
local u4, o4 = callsOf("unlock", SKILL.id, c2)[1], callsOf("open", SKILL.id, c2)[1]
check("r19b client: step 1 is /forcedoor's: Open77.doors.unlock(id) then open(id), each with the id alone (no force)",
    u4 and o4 and u4.n == 1 and o4.n == 1 and #callsOf("setOpen", SKILL.id, c2) == 0 and SKILL.open == true)
local res4 = resultFor(e2, SKILL.id)
check("r19b client: ...the door read back open, then reported: ok, the way, the steps tried, this player's own door",
    res4 and res4.ok == true and res4.how == "toggle" and res4.tried == "toggle" and res4.mine == true)
check("r19b client: ...logged: the step with the state read back, then the outcome",
    H.find("ncdoors: 0xFC85EAE29622BAC2 'LocKey#74': step toggle: unlock, open; open true, locked false, sealed false, busy false, "
        .. "z 23%.00 %-> OPEN", l2) ~= nil
    and H.find("ncdoors: 0xFC85EAE29622BAC2 'LocKey#74' forced open here %(player 1 forced it; 1%.5 m from this player; tried toggle%)", l2) ~= nil)

-- 5. a door only the quest force-open opens (another player's): toggle, reset, then quest; reported, not this player's
local e5, l5, c5 = #serverEvents, #H.logs, #calls
forced(QUEST)
H.run(H.now + 4000)
local res5 = resultFor(e5, QUEST.id)
check("r19b client: a door the game's own open leaves shut: the reset, then the quest force-open (it opens)", QUEST.open == true
    and res5 and res5.ok == true and res5.how == "quest" and res5.tried == "toggle,reset,quest" and res5.mine == false)
local q5 = callsOf("setOpen", QUEST.id, c5)[1]
check("r19b client: ...the quest step: setOpen(id, true, true) after setLocked(id, false, true)", q5 and q5.a2 == true and q5.a3 == true
    and (callsOf("setLocked", QUEST.id, c5)[1] or {}).a3 == true)
check("r19b client: ...each step logged with what it saw", H.find("ncdoors: 0x0000000000000A06 'Door': step toggle: unlock, open; "
    .. "open false, locked false, sealed false, busy false, z 23%.00 %-> still shut", l5) ~= nil
    and H.find("step reset: reset, unlock, open; open false.-%-> still shut", l5) ~= nil
    and H.find("step quest: unlock %(quest%), open %(quest%); open true.-%-> OPEN", l5) ~= nil)

-- 6. the way that worked in the requester's game comes first
local e6, c6 = #serverEvents, #calls
forced(QUEST2, "player 2 forced it", "quest")
H.run(H.now + 1500)
local res6 = resultFor(e6, QUEST2.id)
check("r19b client: the server's way first (quest): one step, no unlock/open of the game's own", QUEST2.open == true and res6
    and res6.how == "quest" and res6.tried == "quest" and #callsOf("open", QUEST2.id, c6) == 0)

-- 7. a door stuck until a reset: the reset step opens it
local e7 = #serverEvents
forced(RESETFIX)
H.run(H.now + 3000)
local res7 = resultFor(e7, RESETFIX.id)
check("r19b client: a door that opens after a reset: the reset step", RESETFIX.open == true and res7 and res7.how == "reset"
    and res7.tried == "toggle,reset")

-- 8. a door nothing opens: moved 3 m down into the floor
local e8, l8 = #serverEvents, #H.logs
forced(STUBBORN)
H.run(H.now + 5000)
local res8 = resultFor(e8, STUBBORN.id)
check("r19b client: a door nothing opens: moved 3 m down into the floor, reported as such", STUBBORN.open == false
    and math.abs(STUBBORN.position.z - 20.0) < 1e-6 and res8 and res8.ok == true and res8.how == "sink"
    and res8.tried == "toggle,reset,quest,reopen,sink")
check("r19b client: ...logged", H.find("ncdoors: 0x0000000000000A09 'Door': step sink: sink 3%.0 m; open false.-z 20%.00 %-> OPEN", l8) ~= nil
    and H.find("ncdoors: 0x0000000000000A09 'Door' moved aside into the floor here %(player 2 forced it", l8) ~= nil)

-- 9. a door nothing moves: reported as not forced, with what was seen last
local e9, l9 = #serverEvents, #H.logs
forced(HOPELESS)
H.run(H.now + 5000)
local res9 = resultFor(e9, HOPELESS.id)
check("r19b client: a door that neither opens nor moves: reported NOT forced, all five steps, the last refusal",
    HOPELESS.open == false and res9 and res9.ok == false and res9.how == "none" and res9.tried == "toggle,reset,quest,reopen,sink"
    and (res9.last or ""):find("sink 3%.0 m refused: door_state_unavailable") ~= nil)
check("r19b client: ...logged", H.find("ncdoors: 0x0000000000000A0A 'Door' could NOT be forced here %(player 2 forced it; tried "
    .. "toggle, reset, quest, reopen, sink; last: sink 3%.0 m refused: door_state_unavailable%)", l9) ~= nil)

-- 10. an ordinary door: the game opens it itself, nothing is asked
aimedId = PLAIN.id
local e10, l10 = #serverEvents, #H.logs
press()
H.run(H.now + 700)
check("r19 client: an ordinary door the game opens itself: nothing asked", #requests(e10) == 0 and PLAIN.open == true
    and H.find("ncdoors: 0x0000000000000A01 'Door': the game opened it itself %(open true, locked false, sealed false, busy false, "
        .. "z 23%.00%) %-%- nothing to force; if it is still shut on screen, press the key again within 20 s", l10) ~= nil)
-- r19b: the game's records say open, the player presses again (it is shut on their screen): forced all the same ("stuck")
local e10b, c10b = #serverEvents, #calls
press()
H.run(H.now + 100)
local r10b = requests(e10b)[1]
check("r19b client: pressed again within 20 s at a door the game opened: asked as stuck", r10b and r10b.id == PLAIN.id
    and r10b.kind == "stuck")
server("crystal_palace:ncdoors:open", { doors = { { id = PLAIN.id, x = PLAIN.position.x, y = PLAIN.position.y, z = PLAIN.position.z,
    name = "Door", kind = "stuck" } }, by = 1, why = "player 1 forced it" })
H.run(H.now + 2500)
local res10b = resultFor(e10b, PLAIN.id)
local cl, op = callsOf("setOpen", PLAIN.id, c10b)[1], callsOf("setOpen", PLAIN.id, c10b)[2]
check("r19b client: ...a stuck door is moved again first: the quest force-close, then the quest force-open; reported",
    cl and op and cl.a2 == false and cl.a3 == true and op.a2 == true and op.a3 == true and PLAIN.open == true
    and res10b and res10b.ok == true and res10b.how == "reopen" and res10b.tried == "reopen" and res10b.mine == true)

-- 11. what is never asked for: a lift door, a sealed door, a door out of reach, an open one
local e11, l11 = #serverEvents, #H.logs
aimedId = LIFT.id; press(); H.run(H.now + 700)
aimedId = SEALED.id; press(); H.run(H.now + 700)
aimedId = FAR.id; press(); H.run(H.now + 700)
aimedId = SKILL.id; press(); H.run(H.now + 700)        -- open by now
check("r19 client: a lift door, a sealed door, a door 4.5 m away, an open door: nothing asked", #requests(e11) == 0)
check("r19 client: ...logged with why", H.find("ncdoors: 0x0000000000000A02 'Door' is a lift door: never forced", l11) ~= nil
    and H.find("ncdoors: 0x0000000000000A03 'Door' is sealed: left as it is", l11) ~= nil
    and H.find("ncdoors: 0x0000000000000A04 'Door' is 4%.5 m away %(reach 3%.0%): not forced", l11) ~= nil
    and H.find("ncdoors: 0xFC85EAE29622BAC2 'LocKey#74' is open already %(1%.5 m%): nothing to force %-%- if it is shut on screen, "
        .. "press the key again within 20 s", l11) ~= nil)

-- 12. not a door: what is under the crosshair is logged (at most once in 5 s), nothing is asked or moved
local e12, l12 = #serverEvents, #H.logs
aimedId = VENDING.id; press(); H.run(H.now + 700); press(); H.run(H.now + 700)
aimedId = GUARD.id; press(); H.run(H.now + 700)
check("r19b client: F at something that is not a door (a vending machine; a person called \"door guard\"): logged once with what "
    .. "it is, nothing asked, not moved", #requests(e12) == 0 and VENDING.position.z == 23.0 and GUARD.position.z == 23.0
    and H.count("ncdoors: force key: under the crosshair is 0x0000000000001D02 'Cirrus' %(class VendingMachine, 1%.2 m%), not a door "
        .. "the game can open %(not_a_door%): nothing done") == 1)
-- a scenery door (no controller, named like a door): asked as static; moved into the floor in this game only
H.run(H.now + 5000)
aimedId = STATIC.id
local e12b, l12b = #serverEvents, #H.logs
press()
H.run(H.now + 100)
local r12b = requests(e12b)[1]
check("r19b client: F at a scenery door (no controller, named like a door): asked as static at once", r12b and r12b.id == STATIC.id
    and r12b.kind == "static")
server("crystal_palace:ncdoors:open", { doors = { { id = STATIC.id, x = STATIC.position.x, y = STATIC.position.y, z = STATIC.position.z,
    name = "static door", kind = "static", how = nil } }, by = 1, why = "player 1 forced it" })
H.run(H.now + 200)
local res12b = resultFor(e12b, STATIC.id)
check("r19b client: ...moved 3 m down into the floor here, reported", STATIC.position.z == 20.0 and res12b and res12b.ok == true
    and res12b.how == "sink" and res12b.mine == true
    and H.find("ncdoors: 0x0000000000001D01 'static door' %(no door controller%): moved 3%.0 m down into the floor here", l12b) ~= nil)
server("crystal_palace:ncdoors:open", { doors = { { id = "0x0000000000001D09", x = -1429.0, y = 1257.0, z = 23.0, name = "Door",
    kind = "static" } }, by = 5, why = "player 5 forced it" })
H.run(H.now + 200)
check("r19b client: another player's scenery door: not this game's to move (it cannot find it)", resultFor(e12b, "0x0000000000001D09") == nil)
local e12c = #serverEvents
aimedId = nil; H.run(H.now + 5000); press(); H.run(H.now + 700)
check("r19b client: F at nothing: logged (no door under the crosshair)", H.find("ncdoors: force key: no door under the crosshair %(no_door_targeted; "
    .. "aimedAny: nothing_targeted%)", l12) ~= nil and #requests(e12c) == 0)

-- 13. a locked door: asked (locked = true on this server); forced here: unlocked by the game's own unlock, then opened
aimedId = LOCKED.id
local e13 = #serverEvents
press()
H.run(H.now + 700)
local r13 = requests(e13)[1]
check("r19 client: a locked door is asked for too, marked locked", r13 and r13.id == LOCKED.id and r13.locked == true)
forced(LOCKED, "player 1 forced it")
H.run(H.now + 1000)
local res13 = resultFor(e13, LOCKED.id)
check("r19b client: ...forced here: unlocked, then opened (step toggle), this player's own", LOCKED.locked == false and LOCKED.open == true
    and res13 and res13.how == "toggle" and res13.mine == true)

-- 14. a door forced by someone else that is not streamed in here yet: looked for every second, forced once it streams
local LATE = door("0x0000000000000B01", -1450.0, 1270.0, 23.0, { streamed = false })
local l14 = #H.logs
server("crystal_palace:ncdoors:open", { doors = { { id = LATE.id, x = -1450.0, y = 1270.0, z = 23.0, name = "Door" } }, by = 2,
    why = "forced 12 s ago by player 2" })
H.run(H.now + 3000)
check("r19 client: a forced door not streamed in yet: waited for", LATE.open == false
    and H.find("ncdoors: 0x0000000000000B01 'Door' %(forced 12 s ago by player 2%): not streamed in here yet", l14) ~= nil)
LATE.streamed = true
H.run(H.now + 2000)
check("r19 client: ...forced once it streams in", LATE.open == true)
local GONE = door("0x0000000000000B02", -1460.0, 1280.0, 23.0, { streamed = false })
local l15 = #H.logs
server("crystal_palace:ncdoors:open", { doors = { { id = GONE.id, x = -1460.0, y = 1280.0, z = 23.0 } }, by = 2, why = "player 2 forced it" })
H.run(H.now + 62000)
check("r19 client: ...or dropped after a minute", GONE.open == false
    and H.find("ncdoors: 0x0000000000000B02 'door': not streamed in here within 60 s %-%- dropped", l15) ~= nil)

-- 15. this player's own door already open when the server's word arrives: reported as such
aimedId = PLAIN.id
PLAIN.open = false
vanillaOpens[PLAIN.id] = nil
local e16 = #serverEvents
press()
H.run(H.now + 700)
PLAIN.open = true
forced(PLAIN, "player 1 forced it")
H.run(H.now + 100)
local res16 = resultFor(e16, PLAIN.id)
check("r19b client: already open here when the server agrees: reported (open already)", res16 and res16.ok == true
    and res16.how == "open already")

-- 16. a refusal is logged; the door can be asked for again
local l17 = #H.logs
server("crystal_palace:ncdoors:refused", { id = FAR.id, why = "4.5 m away (reach 3.0)" })
H.run(H.now + 10)
check("r19 client: a refusal logged", H.find("ncdoors: the server did not force 0x0000000000000A04: 4%.5 m away %(reach 3%.0%)", l17) ~= nil)

-- 17. on the station: the key is the palace's (client/doors.lua: r20 hands it over), and a forced door is not touched
player.x, player.y, player.z = -14997.1, 10479.9, 15416.0
local ST = door("0x0000000000000C01", -14997.1, 10481.4, 15416.0)
aimedId = ST.id
local e18 = #serverEvents
local aimedBefore = #callsOf("aimed")
local handed = {}
CrystalPalace.stationDoorKey = function(pos) handed[#handed + 1] = pos end
press()
H.run(H.now + 700)
check("r19 client: on the station the key does nothing here", #requests(e18) == 0 and #callsOf("aimed") == aimedBefore)
check("r20 client: ...it is handed to the palace's doors (client/doors.lua) with the player's place", #handed == 1 and
    handed[1].x == player.x and handed[1].z == player.z, #handed)
CrystalPalace.stationDoorKey = function() error("boom") end
press()
H.run(H.now + 50)
check("r20 client: a failing palace key is logged, not raised", H.find("ncdoors: the station door key failed: .-boom") ~= nil)
CrystalPalace.stationDoorKey = nil
local l18 = #H.logs
server("crystal_palace:ncdoors:open", { doors = { { id = ST.id, x = -14997.1, y = 10481.4, z = 15416.0 } }, by = 3, why = "player 3 forced it" })
H.run(H.now + 10)
check("r19 client: ...and a forced door that arrives there is dropped", ST.open == false
    and H.find("ncdoors: 0x0000000000000C01 'door': this player is on the station now %-%- dropped", l18) ~= nil)

-- 18. off again (the server's /cp_ncdoors off), and a server with another default key
player.x, player.y, player.z = -1428.5, 1257.0, 23.05
server("crystal_palace:ncdoors:config", { enabled = false, reach = 3.0, key = "F", locked = true })
H.run(H.now + 10)
SKILL.open = false
aimedId = SKILL.id
local e19 = #serverEvents
press()
H.run(H.now + 700)
check("r19 client: off: the key does nothing", #requests(e19) == 0)
local n0 = m.n
server("crystal_palace:ncdoors:config", { enabled = true, reach = 3.0, key = "G", locked = false })
H.run(H.now + 10)
check("r19 client: another default key from the server: registered again (a player's own rebind is kept by Open77)",
    mapping["crystal_palace.force_door"].key == "G" and mapping["crystal_palace.force_door"].n == n0 + 1)
aimedId = LOCKED.id
LOCKED.open, LOCKED.locked = false, true
local e20, l20 = #serverEvents, #H.logs
press()
H.run(H.now + 700)
check("r19 client: a server that forces only unlocked doors: a locked one is not asked for", #requests(e20) == 0
    and H.find("ncdoors: 0x0000000000000A05 'Door' is locked, and this server forces only unlocked doors", l20) ~= nil)
check("r19 client: no errors in the game's tasks", (H.errors or 0) == 0, H.errors)
return results
end
return T
