-- crystal_palace server: Night City's doors that ask for a skill (server/ncdoors.lua, r19). Run by run_tests.py after
-- harness.lua, shared/station.lua and shared/config.lua, with server/main.lua and server/ncdoors.lua. Players are fake
-- positions with buckets; the games' requests arrive as network events; what the server sends the games is recorded.
local cfg = CrystalPalace.config
local P = {}             -- playerId -> { pos = {x,y,z}, bucket = n }
local notes = {}
local allowedPerms = {}

-- the shipped settings, before this test adds an excluded place and door of its own
local shipped = {}
for k, v in pairs(cfg.ncDoors) do shipped[k] = v end
local shippedExclude = #(cfg.ncDoors.exclude or {})
-- an excluded place and an excluded door (read when server/ncdoors.lua loads)
local EXCL = { x = -1300.0, y = 1300.0, z = 20.0, r = 10.0, name = "the test's back room" }
cfg.ncDoors.exclude = { EXCL, "0xEEEE000000000001" }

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

-- Night City: a door in Little China and places round it (bucket 0, the city's own world)
local DOOR = { id = "0xFC85EAE29622BAC2", x = -1430.0, y = 1257.0, z = 23.0, name = "Door" }
local DOOR2 = { id = "0xD3D99186F44B4D8E", x = -1440.0, y = 1250.0, z = 23.0, name = "Porte" }
local function at(id, x, y, z, bucket) P[id] = { pos = { x = x, y = y, z = z }, bucket = bucket or 0 } end
local function req(door, extra)
    local r = { id = door.id, x = door.x, y = door.y, z = door.z, name = door.name, class = "Door", locked = false,
                sealed = false, lift = false }
    for k, v in pairs(extra or {}) do r[k] = v end
    return r
end
local function opens(from, pid, doorId)
    for i = from + 1, #H.sent do
        local s = H.sent[i]
        if s.name == "crystal_palace:ncdoors:open" and s.to == pid then
            for _, d in ipairs(s.payload.doors or {}) do if d.id == doorId then return s.payload end end
        end
    end
    return nil
end
local function refusedTo(from, pid)
    for i = from + 1, #H.sent do
        local s = H.sent[i]
        if s.name == "crystal_palace:ncdoors:refused" and s.to == pid then return s.payload end
    end
    return nil
end
local function lastNote(pid) local n = notes[pid] or {} return n[#n] end

check("r19: the shipped settings: on, F, reach 3 m, shared within 80 m, remembered 10 min, 20 a minute, locked doors "
    .. "forced too, everyone, nothing excluded", shipped.enabled == true and shipped.key == "F" and shipped.reach == 3.0
    and shipped.shareRadius == 80.0 and shipped.rememberMs == 600000 and shipped.perMinute == 20 and shipped.locked == true
    and shipped.permissions == nil and shippedExclude == 0 and shipped.command == "cp_ncdoors")
check("r19: the start line: on, the key, the radius, the reach, locked doors, the rate, the excluded places and doors, who",
    H.find("ncdoors: Night City's doors that ask for a skill: on %-%- a player at a shut door the game leaves shut presses F "
        .. "to force it open, for every game in the same bucket within 80 m %(remembered 10 min%); reach 3%.0 m; locked doors: "
        .. "forced too; 20 request%(s%) a minute; excluded: 1 place%(s%), 1 door%(s%); who: everyone; /cp_ncdoors") ~= nil)

-- 1. a game says hello: it gets the settings
at(1, DOOR.x + 1.5, DOOR.y, DOOR.z + 0.05)
local s0 = #H.sent
H.deliver("crystal_palace:ncdoors:hello", 1, { version = "0.12.0", backend = "available", key = "key F" })
H.run(H.now + 100)
local cfgSent
for i = s0 + 1, #H.sent do if H.sent[i].name == "crystal_palace:ncdoors:config" and H.sent[i].to == 1 then cfgSent = H.sent[i].payload end end
check("r19: hello: the game gets on, the reach, the key and the locked-doors rule", cfgSent and cfgSent.enabled == true
    and cfgSent.reach == 3.0 and cfgSent.key == "F" and cfgSent.locked == true)
check("r19: hello: logged with the client's build, its door backend and its key",
    H.find("ncdoors: player 1's game: client 0%.12%.0, door backend available, force key key F %-%- told: on") ~= nil)

-- 2. a forced door opens in every game of that bucket within 80 m, the requester's included
at(2, DOOR.x + 40.0, DOOR.y + 10.0, DOOR.z)            -- 41 m away, bucket 0
at(3, DOOR.x + 200.0, DOOR.y, DOOR.z)                  -- 200 m away
at(4, DOOR.x + 2.0, DOOR.y, DOOR.z, 5)                 -- right there, another bucket (another world)
at(5, -14997.1, 10479.9, 15416.0, cfg.bucket)          -- on the station
local s1, l1 = #H.sent, #H.logs
H.deliver("crystal_palace:ncdoors:force", 1, req(DOOR, { locked = true }))
H.run(H.now + 100)
check("r19: a forced door opens in the requester's game and a nearby one (41 m)", opens(s1, 1, DOOR.id) and opens(s1, 2, DOOR.id))
check("r19: ...not 200 m away, not in another bucket, not on the station",
    not opens(s1, 3, DOOR.id) and not opens(s1, 4, DOOR.id) and not opens(s1, 5, DOOR.id))
check("r19: ...the games are told who and why", (opens(s1, 2, DOOR.id) or {}).why == "player 1 forced it"
    and (opens(s1, 2, DOOR.id) or {}).by == 1)
check("r19: ...logged with the door, its place, the bucket, the distance, the class, that it was locked and the games",
    H.find("ncdoors: player 1 forced 0xFC85EAE29622BAC2 'Door' at %-1430%.0 1257%.0 23%.0 %(bucket 0, 1%.5 m from them; Door, "
        .. "it was locked%) %-%- opened in 2 game%(s%) within 80 m", l1) ~= nil)
check("r19: ...and the player is told", lastNote(1) == "Door forced open.")

-- 3. refusals, each answered to that game alone and logged
local function refused(pid, r, kind, pattern, note)
    local s, l = #H.sent, #H.logs
    local n0 = #(notes[pid] or {})
    H.deliver("crystal_palace:ncdoors:force", pid, r)
    H.run(H.now + 600)                                  -- (past the half second between two requests)
    local rf = refusedTo(s, pid)
    local ok = rf ~= nil and not opens(s, pid, r and r.id) and H.find("ncdoors: REFUSED player " .. pid .. " .-" .. pattern, l) ~= nil
    for i = s + 1, #H.sent do
        if H.sent[i].name == "crystal_palace:ncdoors:open" then ok = false end
        if H.sent[i].name == "crystal_palace:ncdoors:refused" and H.sent[i].to ~= pid then ok = false end
    end
    if note then ok = ok and lastNote(pid) == note and #(notes[pid] or {}) == n0 + 1
    else ok = ok and #(notes[pid] or {}) == n0 end
    check("r19: refused: " .. kind, ok, rf and rf.why)
end
H.run(H.now + 600)
at(1, DOOR2.x + 5.0, DOOR2.y, DOOR2.z)
refused(1, req(DOOR2), "5 m away (reach 3)", ": 5%.0 m away %(reach 3%.0%)", "Too far from the door.")
at(1, DOOR2.x + 1.0, DOOR2.y, DOOR2.z + 6.0)
refused(1, req(DOOR2), "on another level (6 m above)", ": 6%.0 m above the door %(1%.0 m across: another level%)")
at(1, DOOR2.x + 1.0, DOOR2.y, DOOR2.z)
refused(1, req(DOOR2, { lift = true }), "a lift door", ": a lift door %(never forced")
refused(1, req(DOOR2, { sealed = true }), "a sealed door", ": sealed %(left as")
refused(1, { id = "abc", x = DOOR2.x, y = DOOR2.y, z = DOOR2.z }, "a malformed id", ": a malformed door id")
refused(1, { id = DOOR2.id, x = DOOR2.x, y = "?", z = DOOR2.z }, "no place for the door", ": no place for the door")
refused(1, req({ id = "0xEEEE000000000001", x = DOOR2.x, y = DOOR2.y, z = DOOR2.z, name = "Door" }), "an excluded door",
    ": an excluded door %(config%.ncDoors%.exclude%)", "Doors can't be forced here.")
at(1, EXCL.x + 1.0, EXCL.y, EXCL.z)
refused(1, req({ id = "0xAAAA000000000002", x = EXCL.x + 2.0, y = EXCL.y, z = EXCL.z, name = "Door" }), "a door in an excluded place",
    ": in excluded place 1 'the test's back room' %(config%.ncDoors%.exclude%)", "Doors can't be forced here.")
local sd = { id = "0xBBBB000000000003", x = -14997.1, y = 10481.9, z = 15416.0, name = "Door" }
refused(5, req(sd), "on the station (the palace's doors are server/doors.lua's)", ": the palace %(bucket 77%): its doors keep their own rules")
at(6, DOOR2.x + 1.0, DOOR2.y, DOOR2.z, cfg.hotel.roomBucketBase + 12)
refused(6, req(DOOR2), "in a hotel room's bucket", ": the palace %(bucket 7712%)")
CrystalPalace.config.ncDoors.permissions = { "crystal_palace.staff" }
at(1, DOOR2.x + 1.0, DOOR2.y, DOOR2.z)
refused(1, req(DOOR2), "without the permission the config asks for", ": no permission %(none of crystal_palace%.staff%)")
allowedPerms[1] = { ["crystal_palace.staff"] = true }
local s2 = #H.sent
H.deliver("crystal_palace:ncdoors:force", 1, req(DOOR2))
H.run(H.now + 600)
check("r19: ...and with it: forced", opens(s2, 1, DOOR2.id) ~= nil)
CrystalPalace.config.ncDoors.permissions = nil
allowedPerms[1] = nil

-- 4. too many requests: two within half a second, more than 20 a minute
local s3, l3 = #H.sent, #H.logs
H.deliver("crystal_palace:ncdoors:force", 1, req(DOOR2))
H.run(H.now + 100)
H.deliver("crystal_palace:ncdoors:force", 1, req(DOOR2))
H.run(H.now + 100)
check("r19: refused: twice within half a second", H.find("ncdoors: REFUSED player 1 .-: too many requests: twice within half a second", l3) ~= nil)
H.run(H.now + 61000)
local okCount, refusedCount = 0, 0
for _ = 1, 22 do
    local s = #H.sent
    H.deliver("crystal_palace:ncdoors:force", 1, req(DOOR2))
    H.run(H.now + 600)
    if opens(s, 1, DOOR2.id) then okCount = okCount + 1 elseif refusedTo(s, 1) then refusedCount = refusedCount + 1 end
end
check("r19: 20 a minute, then refused: more than 20 requests a minute", okCount == 20 and refusedCount == 2, okCount .. "/" .. refusedCount)
H.run(H.now + 61000)

-- 5. a player who comes near later gets the door (once per forcing)
local s4, l4 = #H.sent, #H.logs
at(7, DOOR.x + 30.0, DOOR.y - 20.0, DOOR.z)            -- 36 m from DOOR (forced in 2), 18 m from DOOR2
H.run(H.now + 2100)
local late = opens(s4, 7, DOOR.id)
check("r19: a player who comes within 80 m of a remembered door gets it, with when and who", late ~= nil
    and (late.why or ""):find("^forced %d+ s ago by player 1$") ~= nil)
check("r19: ...logged", H.find("ncdoors: player 7 came within 36 m of 0xFC85EAE29622BAC2 'Door' %(forced %d+ s ago by player 1%): "
    .. "opened in their game", l4) ~= nil)
local s5 = #H.sent
H.run(H.now + 6100)
check("r19: ...once: not again while it stays near, nor to the players who had it", not opens(s5, 7, DOOR.id)
    and not opens(s5, 2, DOOR.id) and not opens(s5, 1, DOOR.id))
check("r19: ...a player 200 m away still does not get it", not opens(s4, 3, DOOR.id))
-- forced again: everyone near gets the new forcing
H.run(H.now + 600)
at(2, DOOR.x + 2.0, DOOR.y, DOOR.z)
local s6 = #H.sent
H.deliver("crystal_palace:ncdoors:force", 2, req(DOOR))
H.run(H.now + 2100)
check("r19: forced again by another player: every game near gets it again, once", opens(s6, 7, DOOR.id) and opens(s6, 1, DOOR.id)
    and (function() local n = 0 for i = s6 + 1, #H.sent do local s = H.sent[i]
        if s.name == "crystal_palace:ncdoors:open" and s.to == 7 then n = n + 1 end end return n == 1 end)())
check("r19: ...logged as forced twice now", H.find("forced 2 times now") ~= nil)

-- 6. operators: status, list, off/on (every game told), clear
local l6 = #H.logs
H.command("cp_ncdoors", 0, { "status" })
H.command("cp_ncdoors", 0, { "list" })
H.run(H.now + 100)
check("r19: /cp_ncdoors status: on, requests, forced, refused by reason, games told, remembered",
    H.find("ncdoors: on; %d+ request%(s%): %d+ forced, %d+ refused %(.*excluded 2.*far 1.*%); %d+ game%(s%) told, %d+ of them on "
        .. "coming near later; 2 remembered now, 0 forgotten", l6) ~= nil)
check("r19: /cp_ncdoors list: the remembered doors, newest first",
    H.find("ncdoors: list: 0xFC85EAE29622BAC2 'Door' at %-1430%.0 1257%.0 23%.0, bucket 0: forced %d+ s ago by player 2 %(2 time%(s%)%)", l6) ~= nil
    and H.find("ncdoors: list: 2 remembered door%(s%)", l6) ~= nil)
local s7, l7 = #H.sent, #H.logs
H.command("cp_ncdoors", 0, { "off" })
H.run(H.now + 100)
local told = 0
for i = s7 + 1, #H.sent do if H.sent[i].name == "crystal_palace:ncdoors:config" and H.sent[i].payload.enabled == false then told = told + 1 end end
check("r19: /cp_ncdoors off: logged, and every game is told", H.find("ncdoors: /cp_ncdoors off by the console: forcing Night City's doors is now OFF", l7) ~= nil
    and told == 7, told)
H.run(H.now + 600)
refused(1, req(DOOR2), "while it is off", ": off on this server %(/cp_ncdoors on")
H.command("cp_ncdoors", 0, { "on" })
H.run(H.now + 700)
local s8 = #H.sent
H.deliver("crystal_palace:ncdoors:force", 1, req(DOOR2))
H.run(H.now + 600)
check("r19: /cp_ncdoors on: forced again", opens(s8, 1, DOOR2.id) ~= nil)
local l9 = #H.logs
H.command("cp_ncdoors", 0, { "clear" })
H.run(H.now + 2100)
check("r19: /cp_ncdoors clear: the remembered doors forgotten", H.find("ncdoors: /cp_ncdoors clear by the console: 2 remembered door%(s%) forgotten", l9) ~= nil)

-- 7. forgotten after rememberMs
H.run(H.now + 600)
H.deliver("crystal_palace:ncdoors:force", 1, req(DOOR2))
H.run(H.now + 600)
local l10 = #H.logs
H.run(H.now + cfg.ncDoors.rememberMs + 4000)
at(8, DOOR2.x + 10.0, DOOR2.y, DOOR2.z)
local s10 = #H.sent
H.run(H.now + 2100)
check("r19: a forced door is forgotten after 10 min (logged), and a player who comes near then does not get it",
    H.find("ncdoors: 0xD3D99186F44B4D8E 'Porte' in bucket 0 forgotten %(forced 10 min ago by player 1%)", l10) ~= nil
    and not opens(s10, 8, DOOR2.id))
check("r19: a summary line once a minute while anything happens",
    H.count("ncdoors: on; %d+ request%(s%)") >= 3)

-- 8. a player who leaves: forgotten (no error)
source = 7
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do fn() end
P[7] = nil
H.run(H.now + 2100)
check("r19: no errors in the server's tasks", (H.errors or 0) == 0, H.errors)
return results
end
return T
