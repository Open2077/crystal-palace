-- crystal_palace server: NCART rides IN the real train (r30: config.ncart.ride = "train"; shared/ncart.lua's
-- NC.rideSchedule and NC.rideAt, server/ncart.lua). Run by run_tests.py after harness.lua, shared/station.lua and
-- shared/config.lua, with server/main.lua, shared/ncart.lua and server/ncart.lua. Players are fake (a position, a
-- bucket, whether they are seen, solid, held); a teleport settles after settleMs (a move with the car: hopMs later or
-- sooner); the game's answer about its view comes as crystal_palace:ncart:view.
local L = CrystalPalace.layout
local N = L.ncart
local P = {}
local notes = {}
local settleMs = 600
local UNIX0 = 1795300000.25
local MOVES = {}            -- every teleport: { id, dest, fade, at }
local LEVERS = {}           -- { id, what, value }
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
                                  at = H.now, visible = P[id].visible ~= false, ghost = P[id].ghost == true,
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
            return { playbackId = "pb-" .. id, active = true }
        end,
        stopAt = function() return true end,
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
    results[#results + 1] = { name = name, ok = cond and true or false, detail = detail }
end
local NC = CrystalPalace.ncart
local function nowT() return UNIX0 + H.now / 1000 - NC.EPOCH end
local function onPlatform(id, sid)
    local b = N.stations[sid].board
    P[id] = P[id] or { bucket = 77, visible = true }
    P[id].pos = { x = b.x, y = b.y, z = b.z }
end
-- r32: the near track's train (A: the platform screen doors open for it; the train elevator's spur meets its track) unless
-- kWant says another (0: any)
local function waitTrain(sid, atLeast, kWant)
    kWant = kWant or 1
    for _ = 1, 4000 do
        local k, left, doors = NC.dwellingAt(sid, nowT())
        if k and (kWant == 0 or k == kWant) and doors and left - NC.doorsClose >= (atLeast or 6) then return k end
        local w = NC.nextArrival(sid, nowT(), kWant ~= 0 and kWant or nil)
        H.run(H.now + math.max(200, math.floor(((w and w > 0) and w or 1) * 1000)))
    end
end
local function events(name, to, from)
    local out = {}
    for i = (from or 0) + 1, #H.sent do
        local e = H.sent[i]
        if e.name == name and (to == nil or e.to == to) then out[#out + 1] = e end
    end
    return out
end
local function lastNote(id) local n = notes[id] or {} return n[#n] or "" end
local function ask(id, msg) H.deliver("crystal_palace:ncart:board", id, msg) H.run(H.now + 50) end
local function near(p, q, r) return math.sqrt((p.x - q.x) ^ 2 + (p.y - q.y) ^ 2 + (p.z - q.z) ^ 2) <= (r or 0.5) end
local function levers(id, from)
    local out = {}
    for i = (from or 0) + 1, #LEVERS do
        local l = LEVERS[i]
        if l.id == id then out[#out + 1] = l.what .. "=" .. tostring(l.value) end
    end
    return table.concat(out, " ")
end
local function hops(id, from)
    local out = {}
    for i = (from or 0) + 1, #MOVES do if MOVES[i].id == id and not MOVES[i].fade then out[#out + 1] = MOVES[i] end end
    return out
end

H.run(H.now + 500)
check("r30 ncart server: the start line says the rides are in the train", H.find(
    "ncart: 0%.42%.0: 4 lines, 24 stations, 28 seats in the car %(sector NCR%); trains 20 m/s, 1%.2 m/s2, 20 s at a stop; rides in "
    .. "the train %(the body moved by the rider's game every frame; by this server every 2000 ms if not%)") ~= nil)

-- the shared schedule: the same line in one leg; another line in eleven, the car's way continuous but for the change
local sch1 = NC.rideSchedule("NC2", "NC5", 1, 5000)
check("r30 ncart shared: the same line: one leg in the train, its stops, the end 2 s after it stands at the destination",
    sch1 and sch1.same and #sch1.legs == 1 and sch1.legs[1].kind == "line" and #sch1.marks == 2 and
    sch1.marks[1].text == "Starlight Lounge" and sch1.marks[2].text == "Cashier" and
    math.abs(sch1.T1 - NC.nextDwellAt("PL", 1, 5000, NC.stations.NC5.index) - 2.0) < 1e-6, sch1 and #sch1.legs)
local sch2 = NC.rideSchedule("NC5", "NC15", 1, 6000)
local kinds = {}
for _, g in ipairs(sch2 and sch2.legs or {}) do kinds[#kinds + 1] = g.kind end
local kj = table.concat(kinds, ",")
check("r36 ncart shared: another line: the train, its spur, the bay, the traverser, the lift, the other bay and spur, (the "
    .. "signal,) back onto the other line, changing ends, on by itself -- express or coupled behind that line's train 1",
    (kj == "line,spur,bay,traverse,lift,traverse,bay,spur,back,turn,run" or
     kj == "line,spur,bay,traverse,lift,traverse,bay,spur,hold,back,turn,run" or
     kj == "line,spur,bay,traverse,lift,traverse,bay,spur,back,turn,run,line" or
     kj == "line,spur,bay,traverse,lift,traverse,bay,spur,hold,back,turn,run,line") and
    (sch2.join == "express") == (kinds[#kinds] == "run") and sch2.k2 == nil, kj .. " " .. tostring(sch2.join))
local worst, jumps = 0, 0
local prev = nil
for t = sch2.Tb, sch2.T1, 0.1 do
    local p = NC.rideAt(sch2, t)
    if prev then
        local d = math.sqrt((p.x - prev.x) ^ 2 + (p.y - prev.y) ^ 2 + (p.z - prev.z) ^ 2)
        if d > 2.2 then jumps = jumps + 1 else worst = math.max(worst, d) end
    end
    prev = p
end
check("r36 ncart shared: the car's way is continuous all the way (at most 20 m/s): no change of trains, no cut",
    jumps == 0 and worst <= 2.05, ("%d jumps, worst %.2f m in 0.1 s"):format(jumps, worst))
local sj = NC.lift.spurs.RS
local iT
for i, g in ipairs(sch2.legs) do if g.kind == "turn" then iT = i end end
local pt = iT and NC.rideAt(sch2, (sch2.legs[iT].t0 + sch2.legs[iT].t1) / 2)
local tx, ty = NC.carOnLoop("RS", sj.junction - NC.REV)
check("r36 ncart shared: the car backs past the Resort Line's turnout onto its loop and changes ends there (its middle "
    .. "16 m upstream of the junction, on track A, standing)",
    pt and pt.kind == "turn" and math.abs(pt.x - tx) < 1e-6 and math.abs(pt.y - ty) < 1e-6 and pt.speed == 0 and
    math.abs(pt.z - NC.lines.RS.z) < 1e-6 and sch2.legs[iT].t1 - sch2.legs[iT].t0 == NC.TURN_S, pt and pt.kind)
-- clear of the Resort Line's train 1 (the only one on track A) all the while it runs alone (coupling on: its last 6 s)
local closest, closeAt = math.huge, nil
local iR = iT and iT + 1
for t = sch2.legs[iT - 1].t0, sch2.T1, 0.1 do
    local p = NC.rideAt(sch2, t)
    local coupling = sch2.join == "couple" and t > sch2.legs[iR].t1 - 6.0
    if (p.kind == "back" or p.kind == "turn" or p.kind == "run") and not coupling then
        local tr = NC.trainAt("RS", 1, t)
        for u = 0, NC.units - 1 do
            local ux, uy = NC.unitAt("RS", tr.s, u, 1)
            local d = math.sqrt((ux - p.x) ^ 2 + (uy - p.y) ^ 2)
            if d < closest then closest, closeAt = d, t - sch2.Tb end
        end
    end
end
check("r36 ncart shared: alone on the Resort Line the car keeps clear of its train (the cars' middles more than a car's "
    .. "length and a gap apart)", closest > NC.pitch + 6.0, ("%.1f m at %.1f s"):format(closest, closeAt or -1))
if sch2.join == "couple" then
    local pc = NC.rideAt(sch2, sch2.legs[#sch2.legs].t0 + 0.05)
    local tr = NC.trainAt("RS", 1, sch2.legs[#sch2.legs].t0 + 0.05)
    local ux, uy = NC.unitAt("RS", tr.s, NC.units, 1)
    check("r36 ncart shared: coupled on, the car is the train's third car (unit 3), drawn by the rider's game",
        pc.kind == "line" and pc.link == true and math.abs(pc.x - ux) < 1e-6 and math.abs(pc.y - uy) < 1e-6, pc.kind)
end
local pl = NC.rideAt(sch2, (sch2.legs[5].t0 + sch2.legs[5].t1) / 2)
check("r31 ncart shared: in the lift the car goes up from the Palace Line's landing to the Resort Line's, not turning",
    pl.kind == "lift" and pl.z > NC.lift.landings.PL and pl.z < NC.lift.landings.RS + 1 and math.abs(pl.hdg - 90) < 1e-6,
    { z = pl.z, hdg = pl.hdg })

-- 1. the same line in the train: Table Games (NC2) to Champagne Bar (NC5)
onPlatform(1, "NC2")
waitTrain("NC2", 8)
local s0, l0, m0 = #H.sent, #LEVERS, #MOVES
ask(1, { from = "NC2", to = "NC5" })
check("r30 ncart server: the ride in the train is logged (the train, the platform, the destination, the stops, its time)",
    H.find("ncart: ride #1: player 1 boards train 1 %(track A%) of the Palace Line at Table Games %(NC2, %d+%.%d m from the boarding point; "
        .. "it leaves in %d+%.%d s%) for Champagne Bar %(NC5, the Palace Line%): 2 stops on the way, in the train: %d+%.%d s %(the "
        .. "destinations list%)") ~= nil)
local st = events("crystal_palace:ncart:ride", 1, s0)
local pay = st[1] and st[1].payload or {}
check("r30 ncart server: the game is told (mode train, the train, the boarding time, the stops, the real time)", #st == 1 and
    pay.op == "start" and pay.mode == "train" and type(pay.k) == "number" and type(pay.Tb) == "number" and #pay.stops == 2 and
    pay.stops[1].text == "Starlight Lounge" and pay.seconds > 60, pay)
local mine = NC.rideSchedule(pay.from, pay.to, pay.k, pay.Tb, pay.unit)
check("r30 ncart server: the game reckons the same ride from what it is told", mine and math.abs((mine.T1 - mine.Tb) - pay.seconds) < 1e-6)
check("r30 ncart server: the body hidden, non-solid (no auto clear) and held still at once", levers(1, l0) ==
    "visible=false ghost=true frozen=true" and P[1].visible == false and LEVERS[l0 + 2].autoClear == false, levers(1, l0))
H.run(H.now + 1500)
check("r30 ncart server: nothing moves the body before the game has its view", #hops(1, m0) == 0)
H.deliver("crystal_palace:ncart:view", 1, { id = pay.id, ok = true, why = "view: a seat" })
H.run(H.now + 400)
check("r30 ncart server: the game's view in the car: the ride goes on in the train (logged)", H.find(
    "ncart: ride #1: player 1's game rides in the train %(view: a seat%); the body moved by this server every 2000 ms %(the game "
    .. "does not move it%)") ~= nil)
check("r30 ncart server: doors closing, the next stop, how to skip", lastNote(1):find("NCART: doors closing%. Next: Starlight Lounge  %(E twice: skip to Champagne Bar%)") ~= nil, lastNote(1))
H.run(H.now + 9000)
-- r30.1: each move puts the body's feet 0.01 m over the floor under the car (where it is 1 s later), never twice in the
-- same place: while the car stands (the platform, the stops) the body is left where it is
local function hopsOk(list)
    local ok_, worst = #list >= 1, 0
    for i, mv in ipairs(list) do
        local pp = NC.rideAt(mine, UNIX0 + mv.at / 1000 - NC.EPOCH + 1.0)
        local d = math.sqrt((mv.dest.x - pp.x) ^ 2 + (mv.dest.y - pp.y) ^ 2)
        worst = math.max(worst, d)
        if d > 0.05 or math.abs(mv.dest.z - (pp.floorZ + 0.01)) > 1e-6 then ok_ = false end
        if i > 1 then
            local q = list[i - 1].dest
            local k0 = NC.rideAt(mine, UNIX0 + list[i - 1].at / 1000 - NC.EPOCH + 1.0).kind
            if math.sqrt((mv.dest.x - q.x) ^ 2 + (mv.dest.y - q.y) ^ 2 + (mv.dest.z - q.z) ^ 2) < 1.5 and k0 == pp.kind then
                ok_ = false            -- moved again to (nearly) the same place in the same part of the ride: the car stood
            end
            if mv.at - list[i - 1].at < 1990 then ok_ = false end
        end
    end
    return ok_, worst
end
local hp = hops(1, m0)
local okHop, hopWorst = hopsOk(hp)
check("r30.1 ncart server: the body is moved with the car (at most every 2 s, no fade) onto the floor under the track where "
    .. "the car is 1 s later, its feet 0.01 m over it -- and not while the car stands", okHop,
    ("%d moves, worst %.3f m"):format(#hp, hopWorst))
local untilEnd = math.floor((mine.T1 - nowT()) * 1000)
H.run(H.now + untilEnd - 1000)
check("r30 ncart server: the stops called at are said (Starlight Lounge, Cashier)", H.find("ncart: ride #1: player 1 at %d+%.%d s: Starlight Lounge") ~= nil
    and H.find("ncart: ride #1: player 1 at %d+%.%d s: Cashier") ~= nil)
-- the time the car moves (it stands at the platform until it leaves, and at the stops on the way)
local movingS, t_ = 0.0, mine.Tb
while t_ < mine.T1 - NC.ARRIVE_S do
    local a_, b_ = NC.rideAt(mine, t_ + 1.0), NC.rideAt(mine, t_ + 1.5)
    if math.sqrt((a_.x - b_.x) ^ 2 + (a_.y - b_.y) ^ 2) > 0.05 then movingS = movingS + 0.5 end
    t_ = t_ + 0.5
end
hp = hops(1, m0)
local moved = #hp
local okAll = hopsOk(hp)
check("r30.1 ncart server: the body went all the way with the car (a move every 2 to 2.25 s while it moves, none while it stands)",
    okAll and moved >= math.floor(movingS / 2.25) - 3 and moved <= math.floor(movingS / 2.0) + 4, ("%d moves in %.0f s moving"):format(moved, movingS))
H.run(H.now + 2000)
check("r30 ncart server: arrival on the timetable's time (logged)", H.find(
    "ncart: ride #1: player 1 arrives at Champagne Bar %(NC5%) in train %d after %d+%.%d s %(the timetable's %d+%.%d s%)") ~= nil)
H.run(H.now + settleMs + 1300)
local a5 = N.stations.NC5.arrive
check("r30 ncart server: set down on Champagne Bar's platform (faded), then seen, solid and free again", near(P[1].pos, a5, 0.01)
    and P[1].visible == true and P[1].ghost == false and P[1].frozen == false and MOVES[#MOVES].fade == true and
    H.find("ncart: ride #1: player 1 stepped out at Champagne Bar %(NC5%)") ~= nil, levers(1, l0))
-- r30.1: solid again BEFORE the move to the platform, let go only after it (r30 let go first: a body still non-solid fell
-- through the floor); the game's view told to let go (under its fade) before the move. r42: seen by the others in its seat
-- from the ride's start (this server has framed placements), unseen from the moment it leaves the seat until it stands on
-- the platform (its body may be on the rails behind the train: the outside view)
check("r42 ncart server: seen in the seat; at the end: unseen, solid again while still held, moved, then seen on the platform "
    .. "and let go", levers(1, l0) == "visible=false ghost=true frozen=true visible=true visible=false ghost=false visible=true frozen=false"
    and MOVES[#MOVES].ghost == false and MOVES[#MOVES].visible == false and MOVES[#MOVES].frozen == true, levers(1, l0)
    .. "; at the move: non-solid " .. tostring(MOVES[#MOVES].ghost) .. ", seen " .. tostring(MOVES[#MOVES].visible) .. ", held "
    .. tostring(MOVES[#MOVES].frozen))
local rel = events("crystal_palace:ncart:release", 1, s0)
check("r30.1 ncart server: the game's view told to let go before the move to the platform (logged)", #rel == 1 and
    rel[1].payload.id == pay.id and rel[1].payload.place == true and rel[1].at <= MOVES[#MOVES].at - 790 and H.find(
    "ncart: ride #1: player 1's ride in the train ends %(arrived%): the body solid again, the view let go; stepping "
    .. "out at Champagne Bar in %d+ ms") ~= nil, rel[1] and rel[1].at)
check("r30.1 ncart server: the landing on the platform watched (however short the move)", H.find(
    "landing: player 1 at NCART Champagne Bar: ") ~= nil or CrystalPalace.landingOf(1) ~= nil)
local ends = events("crystal_palace:ncart:ride", 1, s0)
check("r30 ncart server: only then is the game told the ride is over (its view comes back on the platform)", #ends == 2 and
    ends[2].payload.op == "end" and ends[2].payload.why == "arrived" and ends[2].at >= MOVES[#MOVES].at + settleMs)
local fxN = 0
for _, e in ipairs(H.sent) do if e.fx then fxN = fxN + 1 end end
check("r30.1 ncart server: no screen effects in the train (the sway at the doors and in the lift is gone)", fxN == 0, fxN)
check("r30 ncart server: the ride's summary (moves with the car, none failed, the ones the standing car did not need)", H.find(
    "ncart: ride #1: player 1's ride in the train is over %(arrived%): the body moved by this server; %d+ moves by this server "
    .. "%(0 failed, %d+ skipped, [1-9]%d* not needed: the car stood%)") ~= nil)

-- 2. to another line in the train: Champagne Bar -> Resort Lobby (the train elevator, a change of trains)
H.run(H.now + 4500)
waitTrain("NC5", 8)
s0, m0 = #H.sent, #MOVES
ask(1, { from = "NC5", to = "NC15" })
check("r30 ncart server: to the Resort Line in the train (logged: the change)", H.find(
    "ncart: ride #2: player 1 boards train 1 %(track A%) of the Palace Line at Champagne Bar .- for Resort Lobby %(NC15, the Resort Line%): by "
    .. "the train elevator, then onto the Resort Line [%a ,]+, in the train: %d+%.%d s") ~= nil)
st = events("crystal_palace:ncart:ride", 1, s0)
pay = st[1] and st[1].payload or {}
mine = NC.rideSchedule(pay.from, pay.to, pay.k, pay.Tb, pay.unit)
local texts = {}
for _, m in ipairs(pay.stops or {}) do texts[#texts + 1] = m.text end
local tj = table.concat(texts, " | ")
check("r36 ncart server: the game is told the legs (the spur, the lift, the other spur, onto the Resort Line)",
    tj:find("Under the Bridge D2 %(galleria%) | Train elevator: up to the Resort Line | Under the Spoke walkway U %(resort ring%) "
        .. "| .-Onto the Resort Line") ~= nil and not tj:find("Waiting for the Resort Line", 1, true), tj)
H.deliver("crystal_palace:ncart:view", 1, { id = pay.id, ok = true })
local liftLeg = mine.legs[5]
H.run(H.now + math.floor((liftLeg.t0 - nowT()) * 1000) + 4000)
local hl = hops(1, m0)
local last = hl[#hl]
check("r30 ncart server: in the train elevator the body waits on the bay's floor (the Palace Line's landing first)",
    last and math.abs(last.dest.x - NC.lift.bay.x) < 1e-6 and math.abs(last.dest.y - NC.lift.bay.y) < 1e-6 and
    math.abs(last.dest.z - (NC.lift.landings.PL + 0.01)) < 1e-6, last and last.dest)
H.run(H.now + math.floor((liftLeg.t1 - nowT()) * 1000) + 3000)
hl = hops(1, m0)
last = hl[#hl]
check("r30 ncart server: ...then on the Resort Line's", last and math.abs(last.dest.z - (NC.lift.landings.RS + 0.01)) < 1e-6,
    last and last.dest)
H.run(H.now + math.floor((mine.T1 - nowT()) * 1000) + settleMs + 3300)
check("r36 ncart server: the train elevator said, onto the Resort Line, and set down at Resort Lobby", H.find(
    "ncart: ride #2: player 1 at %d+%.%d s: Train elevator: up to the Resort Line") ~= nil and
    H.find("ncart: ride #2: player 1 at %d+%.%d s: Onto the Resort Line") ~= nil and near(P[1].pos, N.stations.NC15.arrive, 0.01)
    and P[1].visible == true and P[1].frozen == false)

-- 3. a game that cannot take the view: the hidden car instead
H.run(H.now + 4500)
onPlatform(2, "NC8")
waitTrain("NC8", 8)
s0, l0 = #H.sent, #LEVERS
ask(2, { to = "NC10" })
st = events("crystal_palace:ncart:ride", 2, s0)
H.deliver("crystal_palace:ncart:view", 2, { id = st[1].payload.id, ok = false, why = "activate: camera_held_by:open77_creator" })
H.run(H.now + 1200)
check("r30 ncart server: a game without the view: logged, the body free again (seen and solid first), the hidden car instead (seat 1)", H.find(
    "ncart: ride #3: player 2's game cannot ride in the train %(activate: camera_held_by:open77_creator%): the hidden car instead") ~= nil
    and levers(2, l0) == "visible=false ghost=true frozen=true visible=true ghost=false frozen=false" and H.find(
    "ncart: ride #3: player 2 boards train %d of the Ring Line at Arrivals Hall .- for Snow Realm %(NC10.-seat 1") ~= nil)
st = events("crystal_palace:ncart:ride", 2, s0)
check("r30 ncart server: ...the game told again (mode car, the scaled time)", #st == 2 and st[2].payload.mode == "car" and
    st[2].payload.seconds <= 110)
H.run(H.now + 120000)
check("r30 ncart server: ...and it arrives in the car's way", H.find("ncart: ride #3: player 2 stepped out at Snow Realm %(NC10%)") ~= nil)

-- 4. a game that never answers: the hidden car after ackMs
onPlatform(3, "NC12")
H.run(H.now + 5000)
waitTrain("NC12", 8)
ask(3, { to = "NC13" })
H.run(H.now + 7500)
check("r30 ncart server: no answer from the game in 6 s: the hidden car", H.find(
    "ncart: ride #4: player 3's game cannot ride in the train %(no answer in 6000 ms%): the hidden car instead") ~= nil)
H.run(H.now + 120000)

-- 5. E twice: skip to the destination; a stray answer is dropped
onPlatform(4, "NC20")
waitTrain("NC20", 8)
s0 = #H.sent
ask(4, { to = "NC22" })
st = events("crystal_palace:ncart:ride", 4, s0)
local id5 = st[1].payload.id
H.deliver("crystal_palace:ncart:view", 4, { id = id5 + 7, ok = true })
H.run(H.now + 100)
check("r30 ncart server: an answer for another ride is dropped (logged)", H.find("player 4 sent a stray ncart view answer %(" .. (id5 + 7) .. "%): dropped") ~= nil)
H.deliver("crystal_palace:ncart:view", 4, { id = id5, ok = true })
H.run(H.now + 8000)
H.deliver("crystal_palace:ncart:skip", 4, { id = id5 })
H.run(H.now + settleMs + 3200)
check("r30 ncart server: E twice skips: set down at Penthouse Lobby at once, free again, the game told", H.find(
    "ncart: ride #5: player 4 skips to Penthouse Lobby %(NC22%) after %d+%.%d s of %d+%.%d") ~= nil and
    near(P[4].pos, N.stations.NC22.arrive, 0.01) and P[4].visible == true and P[4].frozen == false and
    events("crystal_palace:ncart:ride", 4, s0)[2].payload.why == "skipped to the destination")

-- 6. the view lost: the ride ends (set down unless the player died)
H.run(H.now + 4500)
onPlatform(4, "NC22")
waitTrain("NC22", 8)
s0 = #H.sent
ask(4, { to = "NC23" })
st = events("crystal_palace:ncart:ride", 4, s0)
H.deliver("crystal_palace:ncart:view", 4, { id = st[1].payload.id, ok = true })
H.run(H.now + 5000)
H.deliver("crystal_palace:ncart:lost", 4, { id = st[1].payload.id, why = "camera_unavailable" })
H.run(H.now + settleMs + 3200)
check("r30 ncart server: a view the game lost: logged, set down at the destination, free again", H.find(
    "ncart: ride #6: player 4's game lost its view in the train %(camera_unavailable%)") ~= nil and
    near(P[4].pos, N.stations.NC23.arrive, 0.01) and P[4].visible == true)
-- a rider who drops mid-ride
H.run(H.now + 4500)
onPlatform(5, "NC16")
waitTrain("NC16", 8)
s0 = #H.sent
ask(5, { to = "NC18" })
st = events("crystal_palace:ncart:ride", 5, s0)
H.deliver("crystal_palace:ncart:view", 5, { id = st[1].payload.id, ok = true })
H.run(H.now + 7000)
P[5] = nil
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 5 fn() end
H.run(H.now + 3000)
check("r30 ncart server: a rider who drops: the ride ends (logged), nothing more is moved", H.find("ncart: ride #7: player 5 dropped during the ride") ~= nil)

-- 7. the status
H.command("cp_ncart", 0, {})
H.run(H.now + 100)
check("r30 ncart server: /cp_ncart prints the rides in the train and in the car, the skips, the lost views, the moves",
    H.find("ncart: NCART 0%.42%.0 on the server's wall clock .-; rides in the train: in the train 5, in the car 2 %(fell back 2%), "
        .. "skipped 1, views lost 1, body moves %d+ %(0 failed%)") ~= nil)
check("r30 ncart server: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
