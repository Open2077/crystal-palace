-- crystal_palace server: NCART's riders seen by each other (r42: server/ncart.lua): each in their seat of the car every game
-- draws (Open77's framed placements), standing where they stand once the car stands or nobody rides along; the cars of
-- riders bound for other lines; a server without framed placements. Run by run_tests.py after harness.lua, shared/station.lua
-- and shared/config.lua, with server/main.lua, shared/ncart.lua and server/ncart.lua. The players are r30's fakes.
-- NCART42_SERVER_MODE "noframes": an Open77 whose playAt does not know the option (the owner's of December).
local L = CrystalPalace.layout
local N = L.ncart
local P = {}
local notes = {}
local settleMs = 600
local UNIX0 = 1795300000.25
local MOVES = {}            -- every teleport: { id, dest, fade, at }
local LEVERS = {}           -- { id, what, value }
local PLAYS, TRIED = {}, 0
CrystalPalace.config.ncart.ride = "train"
CrystalPalace.config.ncart.ackMs = 6000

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
    time = { unix = function() return UNIX0 + H.now / 1000 end },
    players = {
        position = function(id)
            local p = P[id]
            if not p then return nil end
            if p.breaks then p.breaks = nil error("a stand-in error") end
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
            MOVES[#MOVES + 1] = { id = id, dest = { x = dest.x, y = dest.y, z = dest.z }, fade = not (opts and opts.fade == false),
                                  at = H.now, solid = P[id].visible ~= false and P[id].ghost ~= true,
                                  frozen = P[id].frozen == true }
            SetTimeout(settleMs, function()
                if not P[id] then pr.err = "player_gone" pr.done = true return end
                P[id].pos = { x = dest.x, y = dest.y, z = dest.z }
                pr.value = { x = dest.x, y = dest.y, z = dest.z, state = "settled" }
                pr.done = true
            end)
            return pr
        end,
        setVisible = function(id, v)
            if not P[id] then return false, "invalid_player" end
            P[id].visible = v
            LEVERS[#LEVERS + 1] = { id = id, what = "visible", value = v }
            return true
        end,
        setGhosted = function(id, v, opts)
            if not P[id] then return false, "invalid_player" end
            P[id].ghost = v
            LEVERS[#LEVERS + 1] = { id = id, what = "ghost", value = v, autoClear = opts and opts.autoClear }
            return true
        end,
        setFrozen = function(id, v)
            if not P[id] then return false, "invalid_player" end
            P[id].frozen = v
            LEVERS[#LEVERS + 1] = { id = id, what = "frozen", value = v }
            return true
        end,
    },
    routingBuckets = {
        getPlayer = function(id) return P[id] and P[id].bucket or nil end,
        setPlayer = function(id, b) if not P[id] then return false, "invalid_player" end P[id].bucket = b return true end,
    },
    notifications = {
        send = function(id, n)
            notes[id] = notes[id] or {}
            table.insert(notes[id], n.message)
            return 1
        end,
    },
    acl = { isAllowed = function() return false end },
    animations = {
        playAt = function(id, profile, pos, yaw, opts)
            if not P[id] then return nil, "invalid_player" end
            TRIED = TRIED + 1
            if opts and opts.frame and NCART42_SERVER_MODE == "noframes" then return nil, "invalid_options" end
            if P[id].unknown and P[id].unknown > 0 then P[id].unknown = P[id].unknown - 1 return nil, "player_unavailable" end
            if opts and opts.frame then assert(opts.frame:find("^[%w_%.:%-]+$") and #opts.frame <= 64) end
            PLAYS[#PLAYS + 1] = { id = id, profile = profile, x = pos.x, y = pos.y, z = pos.z, yaw = yaw, frame = opts and opts.frame, clip = opts and opts.clip, at = H.now,
                                  handle = "pb-" .. #PLAYS + 1 }
            P[id].pose = PLAYS[#PLAYS]
            return { playbackId = PLAYS[#PLAYS].handle, active = true }
        end,
        stopAt = function(h) for id, p in pairs(P) do if p.pose and p.pose.handle == h then p.pose = nil end end return true end,
    },
    effects = { screen = function(id, name, opts) table.insert(H.sent, { fx = name, to = id }) return true end },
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
    if type(detail) == "table" then
        local parts = {}
        for k, v in pairs(detail) do parts[#parts + 1] = tostring(k) .. "=" .. tostring(v) end
        table.sort(parts)
        detail = table.concat(parts, ", ")
    end
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local NC = CrystalPalace.ncart
local function nowT() return UNIX0 + H.now / 1000 - NC.EPOCH end
local function onPlatform(id, sid)
    local b = N.stations[sid].board
    P[id] = P[id] or { bucket = 77, visible = true }
    P[id].pos = { x = b.x, y = b.y, z = b.z }
end
local function last(name, to) for i = #H.sent, 1, -1 do local e = H.sent[i] if e.name == name and (to == nil or e.to == to) then return e.payload, e end end end
local function waitTrain(sid, atLeast)
    for _ = 1, 4000 do
        local k, left, doors = NC.dwellingAt(sid, nowT())
        if k == 1 and doors and left - NC.doorsClose >= (atLeast or 6) then return k end
        local w = NC.nextArrival(sid, nowT(), 1)
        H.run(H.now + math.max(200, math.floor(((w and w > 0) and w or 1) * 1000)))
    end
end
local riding = {}
--- ms of the server, the riders' bodies moved with their cars by their games
local function pass(ms)
    local t1 = H.now + ms
    while H.now < t1 do
        H.run(math.min(t1, H.now + 200))
        for id, r in pairs(riding) do
            if P[id] and not r.over then
                local p = NC.rideAt(r.sch, nowT())
                P[id].pos = { x = p.x, y = p.y, z = p.z - 0.58 }
            end
        end
    end
end
local function board(id, from, to)
    onPlatform(id, from)
    H.deliver("crystal_palace:ncart:board", id, { from = from, to = to })
    H.run(H.now + 60)
    local m = last("crystal_palace:ncart:ride", id)
    if not m or m.op ~= "start" then return nil end
    H.deliver("crystal_palace:ncart:view", id, { id = m.id, ok = true, why = "view: a seat", body = "client" })
    H.run(H.now + 200)
    riding[id] = { id = m.id, sch = NC.rideSchedule(from, to, m.k, m.Tb, m.unit), msg = m }
    return m
end
local function speed(id) return NC.rideAt(riding[id].sch, nowT()).speed or 0 end
local function untilMoving(id) for _ = 1, 600 do if speed(id) > 3 then return end pass(200) end end
local function untilStanding(id) for _ = 1, 3000 do if speed(id) < 0.001 then return end pass(100) end end
TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 500)

if NCART42_SERVER_MODE == "noframes" then
    waitTrain("NC2", 8)
    local m = board(1, "NC2", "NC5")
    check("r42 riders (no framed placements): the ride goes on, its rider unseen; the game told why", m and P[1].visible == false and last("crystal_palace:ncart:seat", 1).ok == false
        and tostring(last("crystal_palace:ncart:seat", 1).why):find("no framed placements", 1, true) ~= nil, last("crystal_palace:ncart:seat", 1))
    local tried = TRIED
    pass(3000)
    H.deliver("crystal_palace:ncart:stand", 1, { id = m.id, up = true, x = 0.2, y = 1.0, yaw = 0.0 })
    pass(4000)
    onPlatform(2, "NC2")
    waitTrain("NC2", 8)
    board(2, "NC2", "NC5")
    pass(500)
    check("r42 riders (no framed placements): asked for once only (said once in the log)", TRIED == tried and tried == 1 and H.count("riders are not seen by the others in the train") == 1, { TRIED })
    check("r42 riders (no framed placements): no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- 1. two riders of the same train: each seen in their own seat
waitTrain("NC2", 8)
local m1 = board(1, "NC2", "NC5")
local m2 = board(2, "NC2", "NC5")
local p1, p2 = P[1].pose, P[2].pose
local line = NC.stations.NC2.line
local function seatOk(p, m)
    local q = NC.seatPose(m.seat, NC.SEAT_POSE)
    return p and p.profile == "chair" and math.abs(p.x - q.x) < 1e-6 and math.abs(p.y - q.y) < 1e-6 and math.abs(p.yaw - q.yaw) < 1e-6 and p.frame == NC.carName(line, m.k, m.seat.u)
end
check("r42 riders: each rider seen sitting in their own seat of their train's car (its frame: the car as every game draws it)", m1 and m2 and seatOk(p1, m1) and seatOk(p2, m2)
    and (p1.x ~= p2.x or p1.y ~= p2.y) and P[1].visible == true and P[2].visible == true and P[1].ghost == true, p1)
check("r42 riders: their games told (their own body seated)", last("crystal_palace:ncart:seat", 1).ok == true and last("crystal_palace:ncart:seat", 1).anim == p1.handle)
-- 2. G while the train runs with another aboard: the pose waits for the next stop
untilMoving(1)
local n0 = #PLAYS
H.deliver("crystal_palace:ncart:stand", 1, { id = m1.id, up = true, x = 0.3, y = -2.0, yaw = 30.0 })
pass(1200)
check("r42 riders: standing up while others ride along: still seen seated while the train runs (a new body would drop out of the car)", #PLAYS == n0 and P[1].pose == p1 and H.find("the others see it at the next stop") ~= nil, { #PLAYS - n0 })
untilStanding(1)
pass(700)
local q1 = P[1].pose
check("r42 riders: ... at the stop: standing where they stand, in the same car", q1 and q1.profile == (CrystalPalace.config.ncart.seats.standProfile or "wait") and math.abs(q1.x - 0.3) < 1e-6 and math.abs(q1.y + 2.0) < 1e-6
    and q1.yaw == 30.0 and q1.frame == p1.frame and speed(1) < 0.01, q1)
local s1 = last("crystal_palace:ncart:seat", 1)
check("r42 riders: ... and the rider's own game told which pose the others see now", s1.ok == true and s1.again == true and s1.standing == true and
    s1.anim == q1.handle, s1)
-- walks and stops elsewhere; nonsense is not a place
untilMoving(1)
H.deliver("crystal_palace:ncart:stand", 1, { id = m1.id, up = true, x = 0 / 0, y = 1, yaw = 0 })
H.deliver("crystal_palace:ncart:stand", 1, { id = m1.id, up = true, x = "x" })
H.deliver("crystal_palace:ncart:stand", 1, "nonsense")
H.deliver("crystal_palace:ncart:stand", 1, { id = 999, up = false })
pass(600)
check("r42 riders: broken words about standing are dropped", (H.errors or 0) == 0 and P[1].pose == q1)
H.deliver("crystal_palace:ncart:stand", 1, { id = m1.id, up = true, x = 50.0, y = 90.0, yaw = 725.0 })
untilStanding(1)
pass(700)
local q2 = P[1].pose
local cx, cy = NC.walkClamp(3.0, 11.0)
check("r42 riders: a place outside the car is brought back into it", q2 ~= q1 and math.abs(q2.x - cx) < 1e-6 and math.abs(q2.y - cy) < 1e-6 and math.abs(q2.yaw - 5.0) < 1e-6, q2)
-- 3. the other leaves (skips): alone, the change is seen at once
H.deliver("crystal_palace:ncart:skip", 2, { id = m2.id })
riding[2].over = true
pass(4000)
check("r42 riders: a rider who leaves the train: out of the seat before the move, seen on the platform", P[2].pose == nil and P[2].visible == true and not P[2].ghost and not P[2].frozen)
untilMoving(1)
H.deliver("crystal_palace:ncart:stand", 1, { id = m1.id, up = false })
pass(600)
check("r42 riders: alone in the train: sitting down again is seen at once", seatOk(P[1].pose, m1) and speed(1) > 0.5, P[1].pose)
s1 = last("crystal_palace:ncart:seat", 1)
check("r42 riders: ... the seat again, its game told so", s1.again == true and s1.standing == nil and s1.anim == P[1].pose.handle, s1)
H.deliver("crystal_palace:ncart:skip", 1, { id = m1.id })
riding[1].over = true
pass(6000)

-- 4. bound for another line: their own car's frame; every game told which car that is until it leaves its train
waitTrain("NC5", 8)
local m3 = board(3, "NC5", "NC15")
local cars = last("crystal_palace:ncart:cars", -1)
local sch3 = riding[3] and riding[3].sch
check("r42 riders: bound for another line: seen in their own car (its own frame), and every game told: a car of that train until it leaves it", m3 and P[3].pose and P[3].pose.frame == NC.rideName(sch3.key)
    and cars and #cars.cars == 1 and cars.cars[1].key == sch3.key and cars.cars[1].u == NC.units - 1 and cars.cars[1].k == m3.k and math.abs(cars.cars[1].till - sch3.Tdec) < 1e-6, P[3] and P[3].pose)
P[9] = { bucket = 77, visible = true, pos = { x = 0, y = 0, z = 0 } }
H.deliver("crystal_palace:ncart:cars?", 9)
H.run(H.now + 100)
check("r42 riders: a game that has just started asks and is told", last("crystal_palace:ncart:cars", 9) ~= nil and #last("crystal_palace:ncart:cars", 9).cars == 1)
H.deliver("crystal_palace:ncart:skip", 3, { id = m3.id })
riding[3].over = true
pass(6000)
check("r42 riders: ... and told when that ride is over", #last("crystal_palace:ncart:cars", -1).cars == 0 and P[3].pose == nil and P[3].visible == true)
-- 5. the server without a word of the rider's place for a moment as they get in ("player_unavailable", seen on the real one):
-- seated all the same; and an error in a ride's own loop: logged, its rider set down at the stop (nobody is left in the train)
onPlatform(4, "NC2")
P[4].unknown = 3
waitTrain("NC2", 8)
local m4 = board(4, "NC2", "NC5")
pass(1200)
check("r42 riders: the seat refused while the server has no word of the rider's place: asked again, seated a moment later",
    m4 and P[4].unknown == 0 and P[4].pose ~= nil and P[4].visible == true, P[4].unknown)
untilMoving(4)
P[4].breaks = true
pass(1500)
riding[4].over = true
pass(6000)
local a4 = N.stations.NC5.arrive
check("r42 riders: an error in a ride's loop: logged, the rider set down at the stop, seen, solid and free", H.find("ride #%d+: ERROR in player 4's ride: .*a stand%-in error") ~= nil
    and MOVES[#MOVES].id == 4 and math.abs(MOVES[#MOVES].dest.x - a4.x) < 0.01 and math.abs(MOVES[#MOVES].dest.y - a4.y) < 0.01 and P[4].visible == true and not P[4].ghost and not P[4].frozen
    and P[4].pose == nil and last("crystal_palace:ncart:ride", 4).op == "end", P[4])
check("r42 riders: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
