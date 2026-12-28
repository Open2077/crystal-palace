-- crystal_palace server: NCART's two tracks a line (r32: "the server is spawning multiple cars on the same track we cant
-- have that add another track alongside the current to deffreinatiate between the two" -- the owner, 2026-11-30). Every
-- loop has track A (the platforms') and track B beside it, 6 m across, one train on each: train 1 on A, train 2 on B, half
-- a lap apart. Run by run_tests.py after harness.lua, shared/station.lua and shared/config.lua, with server/main.lua,
-- shared/ncart.lua and server/ncart.lua, rides in the train (config.ncart.ride = "train"). Players are fake (as in
-- ncart_train_server_test.lua); the game's answer about its view comes as crystal_palace:ncart:view.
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
-- the train k standing at a station with its doors open at least atLeast s more (0: any train)
local function waitTrain(sid, atLeast, kWant)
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
local function hops(id, from)
    local out = {}
    for i = (from or 0) + 1, #MOVES do if MOVES[i].id == id and not MOVES[i].fade then out[#out + 1] = MOVES[i] end end
    return out
end
--- the distance from (x, y) to a closed polyline
local function distTo(V, x, y)
    local best = math.huge
    for i = 1, #V do
        local a, c = V[i], V[(i % #V) + 1]
        local dx, dy = c[1] - a[1], c[2] - a[2]
        local l2 = dx * dx + dy * dy
        local t = l2 > 0 and math.max(0, math.min(1, ((x - a[1]) * dx + (y - a[2]) * dy) / l2)) or 0
        local d = math.sqrt((x - a[1] - dx * t) ^ 2 + (y - a[2] - dy * t) ^ 2)
        if d < best then best = d end
    end
    return best
end

H.run(H.now + 500)
check("r32 ncart server: the start line says each line's tracks (A the platforms', B 6 m outside or inside, one lap, B's dwell)",
    H.find("ncart: tracks: PL: A 175%d%.%d m, B 179%d%.%d m %(6%.0 m outside%), a lap %d+%.%d s, B stands %d+%.%d%d s a stop; RL: A "
        .. "260%d%.%d m, B 256%d%.%d m %(6%.0 m inside%), .-; RS: A .-%(6%.0 m inside%).-; PH: A .-%(6%.0 m outside%).-; a train on each "
        .. "track, B's half a lap after A's; to another line: the near track's %(A%) train") ~= nil)

-- 1. the timetable: one train on each track, never two on one; B's lap A's; B's train stands 6 m across from A's
local okTrack, okA, okB, minGap, both, worstA, worstB, offA = true, true, true, math.huge, 0, 0, 0, math.huge
for _, lid in ipairs(NC.order) do
    local ln = NC.lines[lid]
    local VA, VB = ln.verts, ln.tracks[2].verts
    for t = 0, ln.cycle, 0.5 do
        local T0 = 9000 + t
        local t1, t2 = NC.trainAt(lid, 1, T0), NC.trainAt(lid, 2, T0)
        if t1.track ~= "A" or t2.track ~= "B" then okTrack = false end
        if t1.state == "dwell" and t2.state == "dwell" and t1.station == t2.station then both = both + 1 end
        for u = 0, NC.units - 1 do
            local ax, ay = NC.unitAt(lid, t1.s, u, 1)
            local bx, by = NC.unitAt(lid, t2.s, u, 2)
            local dA, dB = distTo(VA, ax, ay), distTo(VB, bx, by)
            worstA, worstB = math.max(worstA, dA), math.max(worstB, dB)
            offA = math.min(offA, distTo(VA, bx, by))
            if dA > 0.75 then okA = false end          -- a car's middle cuts a bend's kink by up to 0.7 m (A as ever)
            if dB > 0.75 then okB = false end
            for u2 = 0, NC.units - 1 do
                local cx, cy = NC.unitAt(lid, t2.s, u2, 2)
                minGap = math.min(minGap, math.sqrt((ax - cx) ^ 2 + (ay - cy) ^ 2))
            end
        end
    end
end
check("r32 ncart shared: every line's train 1 runs on track A, train 2 on track B (each car's middle within 0.75 m of its track "
    .. "-- the chord across a bend's kink -- a whole lap every 0.5 s; worst " .. ("%.2f / %.2f"):format(worstA, worstB) .. " m)",
    okTrack and okA and okB, { worstA = worstA, worstB = worstB })
check("r32 ncart shared: no two trains on one track: train 2's cars are never nearer track A than 5 m (" .. ("%.2f"):format(offA)
    .. " m), the two trains never nearer each other than half a lap's worth (" .. ("%.0f"):format(minGap) .. " m)",
    offA >= 5.0 and minGap >= 100.0, { offA = offA, gap = minGap })
check("r32 ncart shared: the two trains of a line never stand at one station together", both == 0, both)
local acrossOk, acrossWorst = true, 0
for sid, st in pairs(NC.stations) do
    local ax, ay = NC.pointAt(st.line, st.s, 1)
    local bx, by = NC.pointAt(st.line, st.sB, 2)
    local d = math.sqrt((ax - bx) ^ 2 + (ay - by) ^ 2)
    acrossWorst = math.max(acrossWorst, math.abs(d - 6.0))
    if math.abs(d - 6.0) > 0.3 then acrossOk = false end
end
check("r32 ncart shared: at every station B's train stands across from A's (its middle 6 m from A's, worst off by "
    .. ("%.3f"):format(acrossWorst) .. " m)", acrossOk, acrossWorst)
-- the far track's train to another line: none (the spur meets track A); A's ride joins train 1 of the other line
local sFar, whyFar = NC.rideSchedule("NC5", "NC15", 2, 6000)
local k2ok, n2 = true, 0
for T0 = 6000, 6000 + NC.lines.PL.cycle, 13 do
    local sch = NC.rideSchedule("NC5", "NC15", 1, T0)
    if sch then
        n2 = n2 + 1
        -- r36: onto the other line's track A by itself (its spur meets A): express, or coupled behind A's train 1
        local last = sch.legs[#sch.legs]
        if sch.k2 ~= nil or not ((sch.join == "express" and last.kind == "run") or
                                 (sch.join == "couple" and last.kind == "line" and last.k == 1 and last.u == NC.units)) then
            k2ok = false
        end
    end
end
check("r32 ncart shared: to another line from the far track's train: no ride (far track); from the near track's: always "
    .. "onto the other line's track A (its spur meets it) -- r36: by itself, express or coupled behind its train 1",
    sFar == nil and whyFar == "far track" and k2ok and n2 >= 15, { why = whyFar, rides = n2 })
local sSame = NC.rideSchedule("NC2", "NC5", 2, 6000)
check("r32 ncart shared: the same line on the far track's train: one leg, train 2, its stops", sSame and sSame.same and
    #sSame.legs == 1 and sSame.legs[1].k == 2 and #sSame.marks == 2, sSame and #sSame.legs)

-- 2. a ride on the far track's train: Table Games (NC2) to Champagne Bar (NC5) -- the car on track B all the way
onPlatform(1, "NC2")
waitTrain("NC2", 10, 2)
local s0, m0 = #H.sent, #MOVES
ask(1, { from = "NC2", to = "NC5" })
check("r32 ncart server: the far track's train boarded from the platform (logged: train 2, track B)", H.find(
    "ncart: ride #1: player 1 boards train 2 %(track B%) of the Palace Line at Table Games %(NC2, %d+%.%d m from the boarding point; "
    .. "it leaves in %d+%.%d s%) for Champagne Bar %(NC5, the Palace Line%): 2 stops on the way, in the train: %d+%.%d s") ~= nil)
local st = events("crystal_palace:ncart:ride", 1, s0)
local pay = st[1] and st[1].payload or {}
local mine = pay.k and NC.rideSchedule(pay.from, pay.to, pay.k, pay.Tb, pay.unit)
check("r32 ncart server: the game is told train 2 (it reckons the ride on track B from it)", pay.k == 2 and mine and
    math.abs((mine.T1 - mine.Tb) - pay.seconds) < 1e-6, pay.k)
H.run(H.now + 300)
H.deliver("crystal_palace:ncart:view", 1, { id = pay.id, ok = true, why = "view: a seat" })
H.run(H.now + math.floor(((mine and mine.T1 or nowT()) - nowT()) * 1000) - 3000)
local hl = hops(1, m0)
local hopOk, hopWorst, moving = true, 0, 0
for _, h in ipairs(hl) do
    local dB = distTo(NC.lines.PL.tracks[2].verts, h.dest.x, h.dest.y)
    local dA = distTo(NC.lines.PL.verts, h.dest.x, h.dest.y)
    hopWorst = math.max(hopWorst, dB)
    if dB > 0.5 or dA < 5.0 then hopOk = false end
    moving = moving + 1
end
check("r32 ncart server: the body moved with the car on track B (every move within 0.5 m of B, 5 m or more from A; worst "
    .. ("%.2f"):format(hopWorst) .. " m)", hopOk and moving >= 10, { moves = moving, worst = hopWorst })
H.run(H.now + 3000 + settleMs + 2500)
check("r32 ncart server: arrival on the far track's timetable, set down on Champagne Bar's platform", H.find(
    "ncart: ride #1: player 1 arrives at Champagne Bar %(NC5%) in train 2 after") ~= nil and near(P[1].pos, N.stations.NC5.arrive, 0.01),
    P[1].pos)

-- 3. to another line from the far track: refused with the near track's train's time; then its train takes the ride
H.run(H.now + 5000)
local kF = waitTrain("NC5", 10, 2)
local Tf = nowT()
local wantW = math.ceil(NC.nextArrival("NC5", Tf, 1))
local sF = #H.sent
ask(1, { from = "NC5", to = "NC15" })
check("r32 ncart server: the far track's train to another line: refused -- the near track's train's in so many seconds (logged)",
    kF == 2 and #events("crystal_palace:ncart:ride", 1, sF) == 0 and H.find(("player 1's ride %%(the destinations list%%) refused: "
    .. "this train stays on the Palace Line %%-%%- for the Resort Line take the near track's train %%(in %d s%%)"):format(wantW)) ~= nil
    and H.find("player 1: train 2 %(track B%) of the Palace Line at NC5 does not go to the train elevator") ~= nil and
    lastNote(1):find("NCART: this train stays on the Palace Line") ~= nil, { k = kF, want = wantW, note = lastNote(1) })
check("r32 ncart server: ...the game is told why (crystal_palace:ncart:refused)", #events("crystal_palace:ncart:refused", 1, sF) == 1)
H.run(H.now + 4500)
waitTrain("NC5", 10, 1)
local sA = #H.sent
ask(1, { from = "NC5", to = "NC15" })
check("r32 ncart server: the near track's train takes it to the Resort Line (r36: onto its track A by itself)", H.find(
    "ncart: ride #2: player 1 boards train 1 %(track A%) of the Palace Line at Champagne Bar .- by the train elevator, then onto "
    .. "the Resort Line") ~= nil and #events("crystal_palace:ncart:ride", 1, sA) == 1)
local pay2 = (events("crystal_palace:ncart:ride", 1, sA)[1] or {}).payload or {}
H.deliver("crystal_palace:ncart:view", 1, { id = pay2.id, ok = true })
local sch2 = pay2.k and NC.rideSchedule(pay2.from, pay2.to, pay2.k, pay2.Tb, pay2.unit)
H.run(H.now + math.floor(((sch2 and sch2.T1 or nowT()) - nowT()) * 1000) + settleMs + 3300)
check("r32 ncart server: ...and sets the rider down at Resort Lobby", near(P[1].pos, N.stations.NC15.arrive, 0.01), P[1].pos)

-- 4. the doors: each change says the track and its train's dwell
local fromD = #H.sent
H.run(H.now + 200000)
local dOk, nA, nB = true, 0, 0
for _, e in ipairs(events("crystal_palace:ncart:doors", -1, fromD)) do
    local m = e.payload
    if m.k then
        if m.track ~= NC.trackName(m.line, m.k) or math.abs(m.dwell - NC.dwellOf(m.line, m.k)) > 1e-9 then dOk = false end
        if m.track == "A" then nA = nA + 1 elseif m.track == "B" then nB = nB + 1 end
    end
end
check("r32 ncart server: the doors' changes say the track (A or B) and its train's dwell", dOk and nA > 0 and nB > 0, { A = nA, B = nB })

-- 5. the status
H.command("cp_ncart", 0, {})
H.run(H.now + 100)
check("r32 ncart server: /cp_ncart: each line two tracks, a train on each, half a lap apart; each train's track", H.find(
    "ncart:   Palace Line %(6 stops, a lap %d+ s, two tracks, a train on each, half a lap apart %(B stands %d+%.%d s a stop%)%): "
    .. "1 %(track A%) %a+ [%a ]+ %d+s; 2 %(track B%) %a+ ") ~= nil)
check("r32 ncart server: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
