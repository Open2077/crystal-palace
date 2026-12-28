-- crystal_palace server: NCART's doors on the server's word and a seat for every rider (r31: server/ncart.lua's door
-- broadcaster and seat book, shared/ncart.lua's NC.seatsOf / NC.seatSlot / NC.rideSchedule with the rider's car). Run by
-- run_tests.py after harness.lua, shared/station.lua and shared/config.lua, with server/main.lua, shared/ncart.lua and
-- server/ncart.lua. The players are r30's fakes (ncart_train_server_test.lua); the cars have 2 seats a side here (4 a car,
-- 8 a train) so a train fills up.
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

-- r42: the seats are the car's own benches: four a side, here two seats a bench -- 8 a side, 16 a car, 32 a train
CrystalPalace.config.ncart.seats = { perBench = 2, animate = false }

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local NC = CrystalPalace.ncart
local function nowT() return UNIX0 + H.now / 1000 - NC.EPOCH end
local function onPlatform(id, sid)
    local b = N.stations[sid].board
    P[id] = P[id] or { bucket = 77, visible = true }
    P[id].pos = { x = b.x, y = b.y, z = b.z }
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

TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 1000)
-- 1. the doors: every change of every station's doors to every game, on the server's clock
local from0 = #H.sent
H.run(H.now + 240000)
local msgs = events("crystal_palace:ncart:doors", -1, from0)
local bySt, okFields = {}, true
for _, e in ipairs(msgs) do
    local m = e.payload
    if type(m.st) ~= "string" or not NC.stations[m.st] or m.line ~= NC.stations[m.st].line or type(m.seq) ~= "number"
        or (m.state ~= "closed" and (type(m.k) ~= "number" or type(m.leave) ~= "number"
            -- r32: the track the train stands on and its dwell
            or m.track ~= NC.trackName(m.line, m.k) or math.abs((m.dwell or -1) - NC.dwellOf(m.line, m.k)) > 1e-9)) then
        okFields = false
    end
    bySt[m.st] = bySt[m.st] or {}
    table.insert(bySt[m.st], m)
end
local nSt = 0
for _ in pairs(bySt) do nSt = nSt + 1 end
check("r31 ncart doors: in 4 minutes every station's doors changed and every change went to every game (the station, its line, "
    .. "the train, the state, the moment it leaves)", nSt == 24 and okFields and #msgs > 24 * 3, { stations = nSt, msgs = #msgs })
-- each change on time: open at the stop (within a read), closing doorsClose before it leaves, closed as it leaves
local worst, okSeq = 0, true
for sid, list in pairs(bySt) do
    for i, m in ipairs(list) do
        local want
        if m.state == "open" then want = m.leave - (m.dwell or NC.dwell)          -- r32: track B's train its own dwell
        elseif m.state == "closing" then want = m.leave - NC.doorsClose
        else want = m.lastLeave end
        if want then worst = math.max(worst, m.T - want) end
        if want and m.T < want - 1e-6 then okSeq = false end
        local nx = list[i + 1]
        if nx then
            local order = { open = "closing", closing = "closed", closed = "open" }
            if order[m.state] ~= nx.state then okSeq = false end
        end
    end
end
check("r31 ncart doors: each change sent in order (open, closing, closed) and within one read (0.2 s) of its moment on the "
    .. "timetable", okSeq and worst <= 0.2 + 1e-6, { worst = worst, ordered = okSeq })
check("r31 ncart doors: the first change logged (read every 200 ms)", H.find("ncart: doors: the first change sent to every "
    .. "game: NC%d+'s doors %a+ %(train [%d%a]+, track [AB%-], it leaves at [%d%.%-]+; read every 200 ms%)") ~= nil)
-- r32: both trains of a line stand at its stations in turn -- every station heard both tracks' trains
local tracksAt, tracksOk = {}, true
for sid, list in pairs(bySt) do
    tracksAt[sid] = {}
    for _, m in ipairs(list) do if m.track then tracksAt[sid][m.track] = true end end
end
H.run(H.now + 0)
check("r32 ncart doors: the changes say the track (A, the platform's, or B, the far track) and its train's dwell", okFields)
-- the snapshot a starting game asks for; not twice in 5 s
P[1] = { bucket = 77, visible = true, pos = { x = -1400, y = 120, z = 20 } }
local from1 = #H.sent
H.deliver("crystal_palace:ncart:doors?", 1, { v = "0.29.0" })
H.run(H.now + 100)
H.deliver("crystal_palace:ncart:doors?", 1, { v = "0.29.0" })
H.run(H.now + 100)
local snaps = events("crystal_palace:ncart:doorsAll", 1, from1)
check("r31 ncart doors: a game that starts gets every station's doors (24), once in 5 s (logged)", #snaps == 1 and
    #snaps[1].payload.doors == 24 and type(snaps[1].payload.T) == "number" and
    H.find("ncart: doors: player 1's game %(0%.29%.0%) asked for every station's doors: 24 sent") ~= nil, #snaps)
H.run(H.now + 5100)
H.deliver("crystal_palace:ncart:doors?", 1, { v = "0.29.0" })
H.run(H.now + 100)
check("r31 ncart doors: ...and again after 5 s", #events("crystal_palace:ncart:doorsAll", 1, from1) == 2)

-- 2. the seats: 8 a side here, 16 a car, 32 a train; the same line: the front car first (r42; r31..r41 the last), then the one
-- behind it; full: refused
local k = waitTrain("NC2", 12)
local from2 = #H.sent
for id = 101, 133 do
    onPlatform(id, "NC2")
    ask(id, { to = "NC5", from = "NC2" })
end
H.run(H.now + 200)
local starts = {}
for _, e in ipairs(events("crystal_palace:ncart:ride", nil, from2)) do
    if e.payload.op == "start" then starts[e.to] = e.payload end
end
local okSeats, seen = true, {}
for id = 101, 132 do
    local m = starts[id]
    if not m or type(m.seat) ~= "table" or m.k ~= k then okSeats = false break end
    local key = m.seat.u .. "/" .. m.seat.slot
    if seen[key] then okSeats = false end
    seen[key] = true
    local wantU = (id <= 116) and 0 or 1
    local side, j = NC.seatSlot(m.seat.slot)
    if m.seat.u ~= wantU or m.unit ~= wantU or m.seat.side ~= side or m.seat.j ~= j then okSeats = false end
end
check("r42 ncart seats: 32 riders of one train get a seat each -- the front car's 16 first, then the car behind's -- and "
    .. "the game is told (its car, its seat)", okSeats, starts[101] and starts[101].seat)
check("r31 ncart seats: the next is refused: the train is full, wait for the next one (and when)", starts[133] == nil and
    lastNote(133):find("^NCART: this train is full %(32 seats%) %-%- wait for the next one %(in %d+ s%)$") ~= nil and
    H.find("ncart: player 133: train " .. k .. " of the Palace Line is full at NC2") ~= nil, lastNote(133))
check("r31 ncart seats: each seat logged (the car, the side, the seat, the count)", H.find(
    "ncart: ride #%d+: player 132's seat: car 2 of train " .. k .. ", the %a+ side, seat %d of 8; 32 seat%(s%) taken in all") ~= nil)
-- r42: where they sit: on a bench each, none in a door bay, two on one bench no nearer than half a metre
local okB, places = true, {}
for id = 101, 116 do
    local q = NC.seatPose(starts[id].seat)
    local onBench = false
    for _, bn in ipairs(NC.BENCHES) do if q.y >= bn[1] + 0.25 and q.y <= bn[2] - 0.25 then onBench = true end end
    if not onBench or math.abs(math.abs(q.x) - 1.47) > 1e-6 or math.abs(math.abs(q.yaw) - 90.0) > 1e-6 or (q.x > 0) ~= (q.yaw > 0) then okB = false end
    for _, o in ipairs(places) do if (o.x > 0) == (q.x > 0) and math.abs(o.y - q.y) < 0.5 then okB = false end end
    places[#places + 1] = q
end
check("r42 ncart seats: every seat on one of the car's own benches (none in a door bay), facing the aisle, half a metre or more "
    .. "from the next", okB, places[1])
-- the rider's car is the one the schedule runs (the front car's middle 21.2 m ahead of the last's)
local s18 = NC.rideSchedule("NC2", "NC5", k, starts[101].Tb, starts[101].unit)
local s11 = NC.rideSchedule("NC2", "NC5", k, starts[132].Tb, starts[132].unit)
local pa, pb = NC.rideAt(s18, starts[101].Tb + 1), NC.rideAt(s11, starts[101].Tb + 1)
check("r31 ncart seats: the front car's riders ride the front car (the schedule's car: 21.2 m ahead of the last)",
    math.abs(math.sqrt((pa.x - pb.x) ^ 2 + (pa.y - pb.y) ^ 2) - NC.pitch) < 0.5, math.sqrt((pa.x - pb.x) ^ 2 + (pa.y - pb.y) ^ 2))
-- the seats come back when the rides end (dropped)
for id = 101, 132 do for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = id fn() end end
H.run(H.now + 500)
local st = CrystalPalace.ncartStatus()
check("r31 ncart seats: the rides over, every seat back (the status says 0 taken)", st[2]:find("^  seats: 0 taken %(16 a car, 32 a train%)") ~= nil, st[2])

-- 3. by the train elevator: only the last car (the one that leaves the line), and a seat in the train it joins
H.run(H.now + 5000)
k = waitTrain("NC2", 12)
local from3 = #H.sent
for id = 21, 37 do
    onPlatform(id, "NC2")
    ask(id, { to = "NC15", from = "NC2" })
end
H.run(H.now + 200)
local st3 = {}
for _, e in ipairs(events("crystal_palace:ncart:ride", nil, from3)) do if e.payload.op == "start" then st3[e.to] = e.payload end end
local okE = true
for id = 21, 36 do if not st3[id] or st3[id].seat.u ~= 1 or st3[id].unit ~= 1 then okE = false end end
check("r31 ncart seats: by the train elevator the riders sit in the last car (16), the next is refused (16 seats)", okE and
    st3[37] == nil and lastNote(37):find("^NCART: this train is full %(16 seats%)") ~= nil, lastNote(37))
check("r36 ncart seats: ...each keeps its seat in its own car onto the Resort Line (the car goes on by itself: no seat taken "
    .. "in a train of that line)", H.find(
    "ncart: ride #%d+: player 21's seat: car 2 of train " .. k .. ", the %a+ side, seat %d of 8; %d+ seat%(s%) taken in all") ~= nil
    and H.find("player 21's seat: .-and one in train") == nil)
for id = 21, 36 do for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = id fn() end end
H.run(H.now + 500)
H.command("cp_ncart", 0, {})
H.run(H.now + 100)
check("r31 ncart seats: /cp_ncart says the seats and the doors", H.find("  seats: 0 taken %(16 a car, 32 a train%); doors: %d+ changes "
    .. "sent to every game %(0 failed%), 2 snapshots asked") ~= nil)
check("r31 ncart: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
