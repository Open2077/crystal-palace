-- crystal_palace server: r37.4 -- the Sky Studio rises out of the Sky Deck's floor (server/studio.lua). Run by run_tests.py
-- after harness.lua, shared/station.lua and shared/config.lua, with server/main.lua and server/studio.lua. Players are fake
-- positions; teleports (the walks off its place) are recorded; the ACL says yes to player 1 (staff) only.
local L = CrystalPalace.layout
local ST = L.studio
local P = {}
local notes = {}
local moves = {}
local UNIX = 1796000000.0

Open77 = {
    ready = { isReady = function(id) return P[id] ~= nil end },
    players = {
        position = function(id) local p = P[id] return p and { x = p.x, y = p.y, z = p.z } or nil end,
        positions = function() local o = {} for id, p in pairs(P) do o[id] = { x = p.x, y = p.y, z = p.z } end return o end,
        all = function() local o = {} for id in pairs(P) do o[#o + 1] = id end table.sort(o) return o end,
        get = function(id) return P[id] and { id = id } or nil end,
        teleport = function(id, dest, opts)
            if not P[id] then return nil, "invalid_player" end
            moves[#moves + 1] = { id = id, dest = dest }
            P[id] = { x = dest.x, y = dest.y, z = dest.z }
            return { await = function() return dest end }
        end,
    },
    time = { unix = function() return UNIX + H.now / 1000 end },
    routingBuckets = { getPlayer = function() return 7 end, setPlayer = function() return true end },
    notifications = { send = function(id, n) notes[id] = notes[id] or {} table.insert(notes[id], n.message) return 1 end },
    acl = { isAllowed = function(id, perm) return id == 1 and perm == "crystal_palace.staff" end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
}
function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local function states(to)
    local o = {}
    for _, m in ipairs(H.sent) do if m.name == "crystal_palace:studio:state" and (to == nil or m.to == to) then o[#o + 1] = m.payload end end
    return o
end
local function lastState() local s = states(-1) return s[#s] end
local function off() return CrystalPalace.sectorOff and CrystalPalace.sectorOff.STU == true end
local function sectorHere(p) local s = CrystalPalace.sectorAt(p) return s and s.id end
local pl = ST.pillar
local roof = { x = ST.x + 1.0, y = ST.y, z = ST.deck + 0.05 }       -- on its roof (down) / inside it (up)

H.run(H.now + 500)
check("r37.4 studio: the start line -- the studio, its ride times, the call point, the command",
    H.find("studio 0%.36%.0: the Sky Studio at %-15001%.0 10519%.4 %(deck 15416%.00, 12%.0 x 7%.6 m, 3%.964 m down in its pit%); down; "
        .. "up 9%.0 s, down 9%.0 s") ~= nil)
check("r37.4 studio: down at the start -- its sector off: over its roof is the Sky Deck's (T1), not the studio's",
    off() and sectorHere(roof) ~= "STU", sectorHere(roof))

-- a player who is not staff asks at the call point: refused, nothing moves
P[2] = { x = pl.x + 0.5, y = pl.y, z = pl.z + 0.1 }
H.deliver("crystal_palace:studio:hello", 2)
H.run(H.now + 100)
check("r37.4 studio: a game that says hello is told the state (down)", #states(2) == 1 and states(2)[1].state == "down")
H.deliver("crystal_palace:studio:call", 2, { want = "up" })
H.run(H.now + 100)
check("r37.4 studio: a player who is not staff at the call point is refused -- told, logged, nothing moves",
    #states(-1) == 0 and notes[2] and notes[2][#notes[2]]:find("staff only", 1, true) and
    H.find("studio: player 2 %(2%) asked at the call point: refused") ~= nil, notes[2])

-- staff, too far from the call point
P[1] = { x = pl.x + 6.0, y = pl.y, z = pl.z + 0.1 }
H.deliver("crystal_palace:studio:call", 1, { want = "up" })
H.run(H.now + 100)
check("r37.4 studio: staff 6 m from the call point are refused (too far) -- nothing moves", #states(-1) == 0 and
    H.find("from the call point: refused %(too far%)") ~= nil)

-- staff at the call point: it rises; a player standing on its roof is walked to the deck in front of its door
P[1] = { x = pl.x + 0.6, y = pl.y + 0.3, z = pl.z + 0.1 }
P[3] = { x = roof.x, y = roof.y, z = roof.z }
H.deliver("crystal_palace:studio:call", 1, { want = "up" })
H.run(H.now + 300)
local s = lastState()
check("r37.4 studio: staff at the call point call it up -- every game told: rising, its ride (9 s) on the server's clock",
    s and s.state == "rising" and s.dur == 9000 and math.abs(s.t0 - (UNIX + (H.now - 300) / 1000)) < 0.3 and s.seq == 1, s)
local walked = false
for _, m in ipairs(moves) do if m.id == 3 and math.abs(m.dest.x - ST.out.x) < 0.01 and math.abs(m.dest.y - ST.out.y) < 0.01 then walked = true end end
check("r37.4 studio: before it rises, the player on its roof is walked to the deck in front of its door (told why)", walked and
    notes[3] and notes[3][1]:find("rising here", 1, true), { moves, notes[3] })
check("r37.4 studio: the staff member at the call point is not moved", (function()
    for _, m in ipairs(moves) do if m.id == 1 then return false end end return true end)())
check("r37.4 studio: rising, its sector is on (its guard and its place are back)", not off() and sectorHere(roof) == "STU")
H.deliver("crystal_palace:studio:call", 1, { want = "up" })
H.run(H.now + 100)
check("r37.4 studio: called again while it rises: not now (said), no new state", #states(-1) == 1 and
    notes[1] and notes[1][#notes[1]]:find("already rising", 1, true), notes[1])
H.run(H.now + 9200)
s = lastState()
check("r37.4 studio: 9 s later it is up -- every game told", s and s.state == "up" and s.seq == 2 and #states(-1) == 2, s)

-- sent down by /cp_studio: everyone inside walked out first, then it sinks (clearMs later), then down
P[4] = { x = ST.x - 1.5, y = ST.y + 0.5, z = ST.floor + 0.05 }
H.command("cp_studio", 1, { "down" })
H.run(H.now + 300)
check("r37.4 studio: /cp_studio down by staff -- the player inside walked out first, it waits (still up)",
    lastState().state == "up" and (function() for _, m in ipairs(moves) do if m.id == 4 then return true end end end)() and
    H.find("1 walked out; it goes down in 2%.5 s") ~= nil)
H.run(H.now + 2600)
s = lastState()
check("r37.4 studio: ... then it sinks (9 s, told to every game)", s.state == "lowering" and s.dur == 9000, s)
H.run(H.now + 9300)
s = lastState()
check("r37.4 studio: ... and is down: its sector off again", s.state == "down" and off(), s)

-- not staff: /cp_studio up is refused; state is anyone's
H.command("cp_studio", 2, { "up" })
H.run(H.now + 100)
check("r37.4 studio: /cp_studio up by a player who is not staff is refused", lastState().state == "down" and
    H.find("/cp_studio up by player 2 %(2%): refused") ~= nil)
H.command("cp_studio", 2, { "state" })
H.run(H.now + 100)
check("r37.4 studio: /cp_studio state -- its state, rides, calls, walks, sector (log and on screen)",
    H.find("studio 0%.36%.0: on; down; rides 2, calls %d+ %(refused 2%), walked off 2") ~= nil and notes[2] and
    notes[2][#notes[2]]:find("^studio 0%.36%.0: on; down"), notes[2])
check("r37.4 studio: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end
return T
