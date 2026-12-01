-- crystal_palace server: NCART rides (shared/ncart.lua, server/ncart.lua; r29, r29b: the train elevator). Run by
-- run_tests.py after harness.lua, shared/station.lua and shared/config.lua, with server/main.lua, shared/ncart.lua and
-- server/ncart.lua. Players are fake (a position, a bucket); a teleport settles after settleMs; the chair posture is the
-- platform's (moved to its anchor, stopped by its handle); the server's wall clock runs with the harness's.
local L = CrystalPalace.layout
local N = L.ncart
-- r30: this file rides in the hidden car (r29's way, still the fallback); ncart_train_server_test.lua rides in the train
CrystalPalace.config.ncart.ride = "car"
local P = {}
local notes = {}
local settleMs = 1500
local UNIX0 = 1795300000.25
ANIM = { n = 0, calls = {}, active = {}, stopped = {} }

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
            P[id].moves = (P[id].moves or 0) + 1
            SetTimeout(settleMs, function()
                if not P[id] then pr.err = "player_gone" pr.done = true return end
                P[id].pos = { x = dest.x, y = dest.y, z = dest.z }
                pr.value = { x = dest.x, y = dest.y, z = dest.z, state = "settled" }
                pr.done = true
            end)
            return pr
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
            if CrystalPalace.distance(P[id].pos, pos) > 5.0 then return nil, "anchor_too_far" end
            ANIM.n = ANIM.n + 1
            local handle = "pb-" .. ANIM.n
            ANIM.calls[#ANIM.calls + 1] = { id = id, profile = profile, pos = pos, yaw = yaw, opts = opts, handle = handle }
            ANIM.active[handle] = id
            return { playbackId = handle, active = true }
        end,
        stopAt = function(handle)
            ANIM.stopped[#ANIM.stopped + 1] = handle
            ANIM.active[handle] = nil
            return true
        end,
    },
    effects = { screen = function(id, name, opts) table.insert(H.sent, { fx = name, to = id, strength = opts.strength }) return true end },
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
    P[id] = P[id] or { bucket = 77 }
    P[id].pos = { x = b.x, y = b.y, z = b.z }
end
--- run the clock on until a train stands at sid with `atLeast` seconds of open doors left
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

H.run(H.now + 500)
check("r29 ncart server: the start line (lines, stations, seats, timing, the train elevator)", H.find(
    "ncart: 0%.29%.0: 4 lines, 24 stations, 28 seats in the car %(sector NCR%); trains 20 m/s, 1%.2 m/s2, 20 s at a stop; rides "
    .. "in the hidden car %(in the car x0%.50 between 20 and 110 s%); the train elevator joins 4 lines %(landings PL ") ~= nil)
check("r29 ncart shared: four lines in loop order with their stations, a timetable each", NC.ok and #NC.order == 4 and
    #NC.lines.PL.stops == 6 and #NC.lines.RL.stops == 7 and #NC.lines.RS.stops == 6 and #NC.lines.PH.stops == 5 and
    NC.lines.RS.stops[1].id == "NC19" and NC.lines.PL.cycle > 200 and NC.lines.PL.headway == NC.lines.PL.cycle / 2)
-- r32: every line two tracks (A, the platforms'; B beside it), one train on each, B's lap as long as A's
local twoOk, twoWhy = true, {}
for _, lid in ipairs(NC.order) do
    local ln = NC.lines[lid]
    local B = ln.tracks and ln.tracks[2]
    if not (ln.double and ln.trains == 2 and B and B.id == "B" and math.abs(B.cycle - ln.cycle) < 1e-6 and #B.stops == #ln.stops
            and math.abs(math.abs(ln.tB) - 6.0) < 1e-6 and math.abs(B.dwell - NC.dwell) < 3.0) then
        twoOk = false
        twoWhy[#twoWhy + 1] = ("%s: double %s, trains %s, B %s, cycles %s/%s, B dwell %s"):format(lid, tostring(ln.double),
            tostring(ln.trains), tostring(B and B.id), tostring(ln.cycle), tostring(B and B.cycle), tostring(B and B.dwell))
    end
    for i, stp in ipairs(ln.stops) do
        if not B or B.stops[i].id ~= stp.id then twoOk = false twoWhy[#twoWhy + 1] = lid .. ": B's stop " .. i .. " is not A's" end
    end
end
check("r32 ncart shared: every line two tracks, a train on each, B's lap A's (its stops A's, 6 m across)", twoOk,
    table.concat(twoWhy, "; "))

-- the timetable: a train's s moves on smoothly (never more than speed * dt), it stands at every stop for the dwell
local okSmooth, worst = true, 0
for _, lid in ipairs(NC.order) do
    for k = 1, NC.lines[lid].trains do                     -- r32: B's train as well, round its own track
        local prev = nil
        local L = NC.trackOf(NC.lines[lid], k).L
        for t = 0, 900, 0.5 do
            local tr = NC.trainAt(lid, k, 5000 + t)
            if prev then
                local d = (tr.s - prev) % L
                worst = math.max(worst, d)
                if d > NC.speed * 0.5 + 0.05 then okSmooth = false end
            end
            prev = tr.s
        end
    end
end
check("r29 ncart shared: the trains move smoothly (at most speed x dt in 0.5 s, worst " .. ("%.2f"):format(worst) .. " m)", okSmooth)
local dwellOk = true
for _, lid in ipairs(NC.order) do
    for k = 1, NC.lines[lid].trains do
        for T = 7777, 7777 + NC.lines[lid].cycle, 7.0 do
            local tr = NC.trainAt(lid, k, T)
            local want = (k == 2 and NC.lines[lid].double) and NC.stations[tr.station].sB or NC.stations[tr.station].s
            if tr.state == "dwell" and math.abs(tr.s - want) > 1e-6 then dwellOk = false end
        end
    end
end
check("r29 ncart shared: a standing train has its middle at the platform's middle", dwellOk)
local p1 = NC.plan("NC2", "NC5")
check("r29 ncart shared: the same line: the stops passed in order, the train's real time",
    p1 and p1.same and #p1.stops == 2 and p1.stops[1] == "Starlight Lounge" and p1.stops[2] == "Cashier" and p1.seconds > 60, p1 and p1.seconds)
local p2 = NC.plan("NC2", "NC15")
check("r29 ncart shared: another line: by the train elevator (line, spur, lift up, spur, line)", p2 and not p2.same and #p2.legs == 5
    and p2.legs[2].what == "spur" and p2.legs[3].what == "lift" and p2.legs[3].up == true and p2.legs[3].to == "RS"
    and p2.legs[4].name == "Spoke walkway U (resort ring)", p2 and p2.seconds)
check("r29 ncart shared: no ride to the same station", NC.plan("NC2", "NC2") == nil)

-- 1. a ride on the same line: Table Games (NC2) to Champagne Bar (NC5)
onPlatform(1, "NC2")
waitTrain("NC2", 8)
local s0, m0 = #H.sent, #ANIM.calls
ask(1, { from = "NC2", to = "NC5" })
check("r29 ncart server: the ride is logged with the train, the platform, the destination, the time and the seat", H.find(
    "ncart: ride #1: player 1 boards train %d of the Palace Line at Table Games %(NC2, %d+%.%d m from the boarding point; it leaves "
    .. "in %d+%.%d s%) for Champagne Bar %(NC5, the Palace Line%): 2 stops on the way, the train's real time %d+%.%d s, the ride "
    .. "%d+%.%d s; seat 1 %(the destinations list%)") ~= nil)
local st = events("crystal_palace:ncart:ride", 1, s0)
check("r29 ncart server: the game is told the ride (start: the stations, the time, the stops passed)", #st == 1 and
    st[1].payload.op == "start" and st[1].payload.from == "NC2" and st[1].payload.to == "NC5" and st[1].payload.same == true and
    #st[1].payload.stops == 2 and st[1].payload.stops[1].text == "Starlight Lounge" and st[1].payload.seconds >= 20, st[1] and st[1].payload)
local rideS = st[1] and st[1].payload.seconds or 30
H.run(H.now + settleMs + 200)
check("r29 ncart server: aboard: moved into the hidden car (bucket 77) and sat down in seat 1 (the chair posture)",
    #ANIM.calls == m0 + 1 and ANIM.calls[#ANIM.calls].profile == "chair" and
    near(ANIM.calls[#ANIM.calls].pos, { x = N.seats[1].x - math.sin(math.rad(N.seats[1].heading)) * 0.40,
                                        y = N.seats[1].y + math.cos(math.rad(N.seats[1].heading)) * 0.40, z = N.seats[1].z + 0.05 }, 0.01)
    and P[1].bucket == 77 and H.find("ncart: ride #1: player 1 sits down in seat 1 of the car") ~= nil)
check("r29 ncart server: the seat's third person on (crystal_palace:seat)", #events("crystal_palace:seat", 1, s0) >= 1 and
    events("crystal_palace:seat", 1, s0)[1].payload.seated == true)
check("r29 ncart server: doors closing, the next stop said", lastNote(1):find("NCART: doors closing%. Next: Starlight Lounge") ~= nil)
H.run(H.now + math.floor(rideS * 1000) - 500)
check("r29 ncart server: the stops passed are said (Starlight Lounge, Cashier)", H.find("ncart: ride #1: player 1 at %d+%.%d s: Starlight Lounge") ~= nil
    and H.find("ncart: ride #1: player 1 at %d+%.%d s: Cashier") ~= nil)
H.run(H.now + 2000)
check("r29 ncart server: arrival on time, standing up (the posture stopped)", H.find(
    "ncart: ride #1: player 1 arrives at Champagne Bar %(NC5%) after %d+%.%d s") ~= nil and #ANIM.stopped >= 1)
ask(1, { from = "NC5", to = "NC15" })
check("r29 ncart server: right after a ride: one moment (cooldown)", H.find("player 1's ride %(the destinations list%) refused: one moment") ~= nil)
H.run(H.now + 1200 + settleMs + 500)
local a5 = N.stations.NC5.arrive
check("r29 ncart server: stepped out on Champagne Bar's platform (its arrive point), told so", near(P[1].pos, a5, 0.01) and
    H.find("ncart: ride #1: player 1 stepped out at Champagne Bar %(NC5%)") ~= nil and lastNote(1):find("NCART: Champagne Bar%. Mind the gap%.") ~= nil)
check("r29 ncart server: the game told the ride is over", #events("crystal_palace:ncart:ride", 1, s0) == 2 and
    events("crystal_palace:ncart:ride", 1, s0)[2].payload.op == "end")

-- 2. right after: too soon; then a ride to another line by the train elevator (Champagne Bar -> Resort Lobby)
H.run(H.now + 4500)
waitTrain("NC5", 8)
s0 = #H.sent
ask(1, { from = "NC5", to = "NC15" })
check("r29 ncart server: to the Resort Line by the train elevator (logged)", H.find(
    "ncart: ride #2: player 1 boards train %d of the Palace Line at Champagne Bar .- for Resort Lobby %(NC15, the Resort Line%): 5 legs by the train elevator") ~= nil)
st = events("crystal_palace:ncart:ride", 1, s0)
rideS = st[1] and st[1].payload.seconds or 60
check("r29 ncart server: the game is told the legs (under the galleria bridge, the train elevator up, under the resort walkway, the Resort Line)",
    st[1] and st[1].payload.same == false and #st[1].payload.stops == 4 and st[1].payload.stops[1].text == "Under the Bridge D2 (galleria)"
    and st[1].payload.stops[2].text == "Train elevator: up to the Resort Line" and st[1].payload.stops[2].kind == "lift"
    and st[1].payload.stops[3].text == "Under the Spoke walkway U (resort ring)" and st[1].payload.stops[4].text == "The Resort Line",
    st[1] and st[1].payload)
local fx0 = 0
for _, e in ipairs(H.sent) do if e.fx then fx0 = fx0 + 1 end end
H.run(H.now + settleMs + math.floor(rideS * 1000) + 3000 + settleMs)
local fx1 = 0
for _, e in ipairs(H.sent) do if e.fx then fx1 = fx1 + 1 end end
check("r30.1 ncart server: the train elevator said, no sway (config.ncart.fx is off: riders saw it as the view bobbing)",
    H.find("ncart: ride #2: player 1 at %d+%.%d s: Train elevator: up to the Resort Line") ~= nil and fx1 == fx0 and fx0 == 0,
    { before = fx0, after = fx1 })
check("r29 ncart server: ...and stepped out at Resort Lobby", near(P[1].pos, N.stations.NC15.arrive, 0.01) and
    H.find("ncart: ride #2: player 1 stepped out at Resort Lobby %(NC15%)") ~= nil)

-- 3. refusals
P[2] = { pos = { x = L.points.skyport.x, y = L.points.skyport.y, z = L.points.skyport.z }, bucket = 77 }
ask(2, { to = "NC5" })
check("r29 ncart server: off the platforms: refused (stand on an NCART platform)", H.find("player 2's ride %(the destinations list%) refused: stand on an NCART platform to board") ~= nil
    and #events("crystal_palace:ncart:refused", 2) == 1)
onPlatform(2, "NC8")
ask(2, { to = "Nowhere Street" })
check("r29 ncart server: an unknown station: refused", H.find('refused: no station called "Nowhere Street"') ~= nil)
ask(2, { to = "NC8" })
check("r29 ncart server: to where you stand: refused", H.find("refused: you are already at Arrivals Hall") ~= nil)
ask(2, { from = "NC9", to = "NC10" })
check("r29 ncart server: a platform you are not on: refused", H.find("refused: you are not on the Sky Lounge platform") ~= nil)
-- no train: wait until the doors have shut and the grace is over
for _ = 1, 400 do
    local k = NC.dwellingAt("NC8", nowT())
    local kg = NC.dwellingAt("NC8", nowT() - 3.0)
    if not k and not kg then break end
    H.run(H.now + 500)
end
ask(2, { to = "NC10" })
check("r29 ncart server: no train at the platform: refused with the wait", H.find("refused: no train at the platform: the next one in %d+ s") ~= nil)
local before = H.count("malformed ride request")
ask(2, nil)
ask(2, { to = 5 })
ask(2, { to = string.rep("x", 60) })
check("r29 ncart server: malformed requests are dropped (logged)", H.count("player 2 sent a malformed ride request: dropped") == before + 3)

-- 4. by name with /ncart (a unique beginning of a name), two riders get two seats; one walks out of the car
waitTrain("NC8", 10)
onPlatform(3, "NC8")
H.command("ncart", 2, { "Snow" })
H.run(H.now + 100)
H.command("ncart", 3, { "Food", "Hall" })
H.run(H.now + 100)
check("r29 ncart server: /ncart <name> boards (Snow Realm, Food Hall), two riders in two seats", H.find(
    "ncart: ride #3: player 2 boards train %d of the Ring Line at Arrivals Hall .- for Snow Realm %(NC10.-seat 1 %(/ncart%)") ~= nil and
    H.find("ncart: ride #4: player 3 boards train %d of the Ring Line at Arrivals Hall .- for Food Hall %(NC12.-seat 2 %(/ncart%)") ~= nil)
H.run(H.now + settleMs + 2500)
P[3].pos = { x = P[3].pos.x + 60, y = P[3].pos.y, z = P[3].pos.z }
H.run(H.now + 3500)
check("r29 ncart server: walking out of the car ends the ride: set down at the destination", H.find(
    "ncart: ride #4: player 3 walked out of the car at %d+%.%d s .-: set down at Food Hall") ~= nil)
H.run(H.now + settleMs + 500)
check("r29 ncart server: ...on Food Hall's platform", near(P[3].pos, N.stations.NC12.arrive, 0.01))
-- 5. a rider who leaves the server: the ride ends, the seat is free again
P[2] = nil
for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = 2 fn() end
H.run(H.now + 100)
check("r29 ncart server: a rider who drops: the ride ends (logged)", H.find("ncart: ride #3: player 2 dropped during the ride") ~= nil)
onPlatform(5, "NC12")
H.run(H.now + 5000)
waitTrain("NC12", 8)
ask(5, { to = "NC13" })
check("r29 ncart server: the freed seat is taken again (seat 1)", H.find("ncart: ride #5: player 5 boards .-seat 1 ") ~= nil)
-- 6. the status
H.command("cp_ncart", 0, {})
H.run(H.now + 100)
check("r29 ncart server: /cp_ncart prints the counts, each line's trains and the rides", H.find(
    "ncart: NCART 0%.29%.0 on the server's wall clock %(T %d+%.%d%): rides asked %d+, refused %d+, started 5, arrived 2, walked off 1, left 1, failed 0") ~= nil
    and H.find("ncart:   Ring Line %(7 stops, a lap %d+ s, two tracks, a train on each, half a lap apart %(B stands %d+%.%d s a "
        .. "stop%)%): 1 %(track A%) ") ~= nil and H.find("ncart:   ride #5: player 5 NC12 %-> NC13") ~= nil)
H.command("ncart", 1, {})
H.run(H.now + 100)
check("r29 ncart server: /ncart alone lists the stations", lastNote(1):find("NCART at Resort Lobby: /ncart <station>  %-%-  NC1 Casino East") ~= nil, lastNote(1))
check("r29 ncart server: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
