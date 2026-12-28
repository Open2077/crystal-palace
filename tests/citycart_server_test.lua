-- crystal_palace server: NCART in Night City (r33: server/citycart.lua with shared/citycart_data.lua and
-- shared/citycart.lua). Run by run_tests.py after harness.lua, shared/station.lua and shared/config.lua, with
-- server/main.lua and the city scripts. Players stand in Night City (bucket 0); each has a small stand-in for its game:
-- it answers the ride's start (the view in the car, or not), moves its own body with the car every 100 ms (or not), and
-- stops at the server's release. The server's clock runs with the simulated one.
local P = {}
local notes = {}
local settleMs = 600
local UNIX0 = 1795600000.5
local MOVES = {}            -- every teleport: { id, dest, fade, at }
local LEVERS = {}           -- { id, what, value, at }
local FALL = {}             -- { id, on, at }
local GAMES = {}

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
                                  at = H.now, seen = P[id].visible ~= false, solid = P[id].ghost ~= true, frozen = P[id].frozen == true }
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
            LEVERS[#LEVERS + 1] = { id = id, what = "visible", value = v, at = H.now }
            return true
        end,
        setGhosted = function(id, v, opts)
            if not P[id] then return false, "invalid_player" end
            P[id].ghost = v
            LEVERS[#LEVERS + 1] = { id = id, what = "ghost", value = v, autoClear = opts and opts.autoClear, at = H.now }
            return true
        end,
        setFrozen = function(id, v)
            if not P[id] then return false, "invalid_player" end
            P[id].frozen = v
            LEVERS[#LEVERS + 1] = { id = id, what = "frozen", value = v, at = H.now }
            return true
        end,
        setFallDamage = function(id, on)
            if not P[id] then return false, "invalid_player" end
            P[id].fall = on
            FALL[#FALL + 1] = { id = id, on = on, at = H.now }
            return true
        end,
        isFallDamageEnabled = function(id) return P[id] and P[id].fall ~= false end,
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
    effects = { screen = function(id, name, opts) table.insert(H.sent, { fx = name, to = id }) return true end },
    environment = { setTime = function() return nil, "environment_unavailable" end },
}

function TriggerClientEvent(name, target, payload)
    table.insert(H.sent, { name = name, to = target, payload = payload, at = H.now })
    local g = GAMES[target]
    if g then SetTimeout(40, function() g.on(name, payload) end) end
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local CC = CrystalPalace.city
local function nowT() return UNIX0 + H.now / 1000 - CC.EPOCH end
local function arrivalOf(sid) local a = CC.stations[sid].arrival return { x = a[1], y = a[2], z = a[3] } end
-- r36: where a rider is set down -- outside the station's gates (3.5 m on from the arrival marker)
local function exitOf(sid) local a = CC.stations[sid].exit or CC.stations[sid].arrival return { x = a[1], y = a[2], z = a[3] } end
local function at(id, sid, dx)
    P[id] = P[id] or { bucket = 0, visible = true, fall = true }
    local a = arrivalOf(sid)
    P[id].pos = { x = a.x + (dx or 0), y = a.y, z = a.z }
end
local function events(name, to, from)
    local out = {}
    for i = (from or 0) + 1, #H.sent do
        local e = H.sent[i]
        if e.name == name and (to == nil or e.to == to) then out[#out + 1] = e end
    end
    return out
end
local function lastEvent(name, to, op)
    for i = #H.sent, 1, -1 do
        local e = H.sent[i]
        if e.name == name and e.to == to and (op == nil or (type(e.payload) == "table" and e.payload.op == op)) then return e end
    end
end
local function lastNote(id) local n = notes[id] or {} return n[#n] or "" end
local function anyNote(id, pat)
    for _, n in ipairs(notes[id] or {}) do if n:find(pat) then return n end end
end
local function ask(id, msg) H.deliver("crystal_palace:city:board", id, msg) H.run(H.now + 50) end
local function d2(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2) end
--- how far from a station the server reckons a player (its hall's two marks and its platforms; height counts twice)
local function stationDist(pos, sid)
    local st, best = CC.stations[sid], math.huge
    local pts = { st.area, st.arrival }
    for _, p in pairs(st.platforms) do pts[#pts + 1] = p end
    for _, p in ipairs(pts) do
        best = math.min(best, math.sqrt((pos.x - p[1]) ^ 2 + (pos.y - p[2]) ^ 2 + ((pos.z - p[3]) * 2.0) ^ 2))
    end
    return best
end
--- a spot about `want` m from a station (as the server reckons it), on the level of its hall
local function spotFrom(sid, lo, hi)
    local a = arrivalOf(sid)
    for r = 10, 400, 2 do
        for k = 0, 23 do
            local t = math.rad(k * 15)
            local q = { x = a.x + r * math.cos(t), y = a.y + r * math.sin(t), z = a.z }
            local d = stationDist(q, sid)
            if d >= lo and d <= hi then return q, d end
        end
    end
end
local function lever(id, what)
    for i = #LEVERS, 1, -1 do if LEVERS[i].id == id and LEVERS[i].what == what then return LEVERS[i].value end end
end
--- a stand-in for a player's game: ack = true (the view in the car), false (it cannot) or nil (no answer); moves: it
--- moves its own body with the car every 100 ms
local function game(id, opts)
    opts = opts or {}
    local G = { id = id, ack = opts.ack, body = opts.body or "client", moves = opts.moves, riding = nil, rides = {}, releases = {} }
    function G.on(name, m)
        if name == "crystal_palace:city:ride" and m.op == "start" then
            G.riding = m
            G.rides[#G.rides + 1] = m
            if G.ack ~= nil then
                SetTimeout(300, function()
                    H.deliver("crystal_palace:city:view", id, { id = m.id, ok = G.ack, body = G.ack and G.body or nil,
                                                               why = G.ack and "view: a seat" or "no scripted cameras" })
                end)
            end
            if G.moves and G.ack then
                CreateThread(function()
                    local g = { line = m.line, Tb = m.Tb, Ta = m.Ta }
                    while G.riding == m and P[id] do
                        local p = CC.rideAt(g, m.unit, nowT())
                        P[id].pos = { x = p.x, y = p.y, z = p.floorZ + 0.01 }
                        Wait(100)
                    end
                end)
            end
        elseif name == "crystal_palace:city:release" then
            G.riding = nil
            G.releases[#G.releases + 1] = m
        elseif name == "crystal_palace:city:body" then
            G.bodyWord = m
        end
    end
    GAMES[id] = G
    return G
end
local function drop(id)
    for _, fn in ipairs(H.handlers["playerDropped"] or {}) do source = id fn() end
    P[id] = nil
    GAMES[id] = nil
end

TriggerEvent("onResourceStart", "crystal_palace")
H.run(H.now + 1000)
check("r33 city server: started -- 19 stations, 6 lines (each named, its kind, length, stops, period), the trains on the "
    .. "server's wall clock, 56 seats a train, the body moved by the rider's game (logged)",
    H.find("city: 0%.42%.0: 19 stations, 6 lines: CL City Loop %(loop, [%d%.]+ km, 11 stops, every 930 s%); WL Watson Line "
        .. "%(shuttle") ~= nil and H.find("the trains on the server's wall clock; seats 56 a train; the body moved by the rider's game") ~= nil
    and H.find("city: trains now: city NCART 0%.42%.0: 6 lines %(CL [at][to]") ~= nil)

-- 1. refusals
P[1] = { bucket = 0, visible = true, fall = true, pos = { x = 0.0, y = 0.0, z = 300.0 } }
ask(1, { to = "C01" })
check("r33 city server: away from every station: refused (go into an NCART station), told why", lastNote(1) ==
    "NCART: go into an NCART station to ride" and lastEvent("crystal_palace:city:refused", 1) ~= nil)
at(1, "C07")
ask(1, { to = "Nowhere Street" })
check("r33 city server: a stop that is no station: refused by name", lastNote(1) == 'NCART: no station called "Nowhere Street"',
    lastNote(1))
ask(1, { to = "Downtown North" })
check("r33 city server: the station they are at: refused", lastNote(1) == "NCART: you are already at Downtown North", lastNote(1))
ask(1, { to = "C01", from = "C05" })
check("r33 city server: a list from another station (the game's word against the server's): refused", lastNote(1) ==
    "NCART: you are not at Japantown North", lastNote(1))
local logs0 = #H.logs
ask(1, { to = { 1 } })
ask(1, "C01")
check("r33 city server: a malformed request dropped (logged)", H.find("city: player 1 sent a malformed journey request: dropped",
    logs0) ~= nil and H.count("malformed journey request") == 2)
check("r33 city server: a station asked by number or a name's beginning (7, 'C07', 'arasaka w')", CC.stationOf(7) == "C07" and
    CC.stationOf("c07") == "C07" and CC.stationOf("arasaka w") == "C01" and CC.stationOf("Glen") == nil and
    CC.stationOf("Glen South") == "C13")

-- 2. one train, six riders, five ways: Downtown North to Arasaka Waterfront on the Watson Line
-- (wait until its train has just left Downtown North: then all six wait for the next)
for _ = 1, 4000 do
    local tr = CC.trainAt("WL", nowT())
    local Tn = CC.nextDwell("WL", CC.stopsOf(CC.lines.WL, "C07")[1], nowT(), false)
    if not (tr.state == "dwell" and tr.station == "C07") and Tn - nowT() > 90 and Tn - nowT() < 800 then break end
    H.run(H.now + 1000)
end
local G1 = game(1, { ack = true, moves = true })          -- rides it all the way
local G3 = game(3, { ack = true, moves = true })          -- skips to the stop
local G4 = game(4, { ack = true, moves = true })          -- loses its view
local G5 = game(5, { ack = nil })                         -- never answers: the server moves the body
local G6 = game(6, { ack = true, moves = false })         -- says it moves the body, but does not
local G7 = game(7, { ack = true, moves = true })          -- walks away before the train comes
local G8 = game(8, { ack = true, moves = true })          -- cancels before the train comes
local from2 = #H.sent
for i, id in ipairs({ 1, 3, 4, 5, 6, 7, 8 }) do
    at(id, "C07", i * 0.5)
    ask(id, { to = "C01", from = "C07" })
end
local js = lastEvent("crystal_palace:city:journey", 1, "start")
local plan = js and js.payload
local exitsOk, exitsWorst = true, 0
for sid, st in pairs(CC.stations) do
    local a, e = st.arrival, st.exit
    if not e then exitsOk = false else
        local fx, fy = -math.sin(math.rad(a[4])), math.cos(math.rad(a[4]))
        local on = (e[1] - a[1]) * fx + (e[2] - a[2]) * fy
        local off = math.abs(-(e[1] - a[1]) * fy + (e[2] - a[2]) * fx)
        exitsWorst = math.max(exitsWorst, math.abs(on - 3.5) + off)
        if math.abs(on - 3.5) > 0.02 or off > 0.02 or math.abs(e[3] - a[3]) > 0.35 or e[4] ~= a[4] then exitsOk = false end
        if select(1, CC.stationAt(e[1], e[2], e[3] + 0.5)) ~= sid then exitsOk = false end
    end
end
check("r36 city server: every station's exit is 3.5 m on from the game's arrival marker along its facing (out through the "
    .. "gates), on the floor there, still the station's (its hall)", exitsOk, exitsWorst)
check("r33 city server: a journey planned: the Watson Line from Downtown North to Arasaka Waterfront, no change; the game told "
    .. "(the legs, when)", plan and plan.from == "C07" and plan.to == "C01" and #plan.legs == 1 and plan.legs[1].line == "WL" and
    plan.legs[1].Tb > nowT() + 60, plan and plan.legs[1])
local Tb, Ta = plan.legs[1].Tb, plan.legs[1].Ta
check("r33 city server: ...the rider told when the train comes and to stay at the station",
    lastNote(1):find("^NCART to Arasaka Waterfront: the Watson Line %-%- your train comes in %d+ s%. Stay at the station%.$") ~= nil,
    lastNote(1))
check("r33 city server: ...logged: the station, where in it, the legs, each leg's train, time aboard, seat and car",
    H.find("city: journey #%d+: player 1 at Downtown North %(C07, [%d%.]+ m from its hall%) to Arasaka Waterfront %(C01%): 1 "
        .. "leg%(s%), %d+ s in all %(the destinations list%); 1 seat%(s%) taken in all %-%- 1%. Watson Line: Downtown North %-> "
        .. "Arasaka Waterfront, train in %d+ s, %d+ s aboard, seat 1 in car 2") ~= nil)
ask(1, { to = "C03", from = "C07" })
check("r33 city server: a second journey while on one: refused", lastNote(1):find("^NCART: already on a journey %(#%d+%)$") ~= nil,
    lastNote(1))
-- player 8 cancels; player 7 walks away
H.run(H.now + 2000)
local j8 = lastEvent("crystal_palace:city:journey", 8, "start").payload
H.deliver("crystal_palace:city:cancel", 8, { id = j8.id })
H.run(H.now + 500)
check("r33 city server: a rider who cancels before the train comes: the journey over, the seat back (logged)",
    lastEvent("crystal_palace:city:journey", 8, "end") and lastEvent("crystal_palace:city:journey", 8, "end").payload.why ==
    "cancelled by the player" and H.find("journey #" .. j8.id .. ": player 8's journey from Downtown North to Arasaka Waterfront is "
    .. "over %(cancelled by the player%)") ~= nil)
local edge, edgeD = spotFrom("C07", 48.0, 62.0)
P[7].pos = edge
H.run(H.now + 1000)
check("r33 city server: a rider who wanders to the station's edge (" .. math.floor(edgeD) .. " m) is told to stay (and when "
    .. "the train comes)", anyNote(7, "^NCART: stay at Downtown North %-%- your train comes in %d+ s$") ~= nil, lastNote(7))
P[7].pos = spotFrom("C07", 150.0, 400.0)
H.run(H.now + 1000)
check("r33 city server: ...and one who leaves the station: the journey cancelled, told, logged", lastNote(7) ==
    "NCART: you left Downtown North -- your journey to Arasaka Waterfront is cancelled" and
    H.find("journey #%d+: player 7's journey from Downtown North to Arasaka Waterfront is over %(left the station %(%d+ m away%)%)") ~= nil,
    lastNote(7))
-- the train comes
for _ = 1, 4000 do
    if #G1.rides > 0 then break end
    H.run(H.now + 250)
end
local e1 = lastEvent("crystal_palace:city:ride", 1, "start")
local rideAt = e1 and (UNIX0 + e1.at / 1000 - CC.EPOCH)
local r1 = G1.rides[1]
local tr = CC.trainAt("WL", nowT())
check("r33 city server: the rider in the train when it stands at the station (on the timetable's second, within a read)",
    r1 and rideAt >= Tb and rideAt - Tb < 0.3 and tr.state == "dwell" and tr.station == "C07", { at = rideAt, Tb = Tb })
check("r33 city server: ...the game told the leg (the line, from, to, when, its car, its seat, the stations on the way, the "
    .. "body its own to move)", r1 and r1.line == "WL" and r1.from == "C07" and r1.to == "C01" and r1.Tb == Tb and r1.Ta == Ta and
    r1.unit == 1 and r1.seat.u == 1 and r1.seat.slot == 1 and r1.seat.side == 1 and r1.seat.j == 0 and r1.body == "client" and
    #r1.passed == 2 and r1.passed[1] == "Little China North" and r1.passed[2] == "Little China Hospital", r1)
H.run(H.now + 500)                         -- (each rider's journey reads the clock on its own quarter second)
local seats = {}
for _, G in ipairs({ G1, G3, G4, G5, G6 }) do
    local m = G.rides[1]
    if m then seats[#seats + 1] = m.seat.u .. "/" .. m.seat.slot end
end
check("r33 city server: five riders, five seats in the back car (1..5)", table.concat(seats, " ") == "1/1 1/2 1/3 1/4 1/5",
    table.concat(seats, " "))
H.run(H.now + 500)
check("r33 city server: in the train the body is out of the others' sight, non-solid (kept so), held still; fall damage off",
    P[1].visible == false and P[1].ghost == true and P[1].frozen == true and P[1].fall == false and
    (function() for _, l in ipairs(LEVERS) do if l.id == 1 and l.what == "ghost" and l.value == true then return l.autoClear == false end end end)())
check("r33 city server: ...the palace knows where the body is (riding NCART in Night City: the guards leave it be)",
    CrystalPalace.cityAway(1) == true and CrystalPalace.bodyAway(1) == "riding NCART in Night City")
check("r33 city server: ...the game's word logged: it rides, its seat and car, its game moves the body (watched)",
    H.find("journey #%d+: player 1 rides the Watson Line from Downtown North to Arasaka Waterfront %(seat 1, car 2%); the body "
        .. "moved by its game, every frame %(watched every 1000 ms: 40 m from the car 3 times in a row and this server moves it%)") ~= nil)
-- player 3 skips after 15 s
H.run(H.now + 14000)
H.deliver("crystal_palace:city:skip", 3, { id = G3.rides[1].id })
H.run(H.now + 4000)
local skipT = nowT()
local m3 = nil
for i = #MOVES, 1, -1 do if MOVES[i].id == 3 then m3 = MOVES[i] break end end
check("r33 city server: E twice in the train: skipped to the stop -- the game's view let go first, then the body set down at "
    .. "Arasaka Waterfront -- r36: outside its gates --, under a fade, long before the train gets there", G3.releases[1] and
    G3.releases[1].why == "skipped to the stop" and G3.releases[1].place == true and m3 and d2(m3.dest, exitOf("C01")) < 0.01
    and m3.fade and skipT < Ta - 30, { release = G3.releases[1], move = m3 and m3.dest })
H.run(H.now + 2000)
check("r33 city server: ...set down seen, solid and free; the journey over (arrived), the game told, logged",
    P[3].visible == true and P[3].ghost == false and P[3].frozen == false and lastEvent("crystal_palace:city:journey", 3, "end")
    and lastEvent("crystal_palace:city:journey", 3, "end").payload.why == "arrived" and lastNote(3) ==
    "NCART: Arasaka Waterfront. Mind the gap." and H.find("journey #%d+: player 3 skips to Arasaka Waterfront %(C01%)") ~= nil)
-- player 4's view is lost
H.deliver("crystal_palace:city:lost", 4, { id = G4.rides[1].id, why = "camera_unavailable" })
H.run(H.now + 4000)
check("r33 city server: a game that loses its view in the train: its leg ends at once, the body set down at the stop; the "
    .. "journey over (the view was lost), logged", G4.releases[1] and P[4].visible == true and P[4].frozen == false and
    d2(P[4].pos, exitOf("C01")) < 0.01 and lastEvent("crystal_palace:city:journey", 4, "end").payload.why ==
    "the view was lost: camera_unavailable" and H.find("journey #%d+: player 4's game lost its view in the train %(camera_unavailable%)") ~= nil)
-- player 1 rides on: the stations on the way, the arrival
for _ = 1, 4000 do
    if #G1.releases > 0 then break end
    H.run(H.now + 250)
end
local eRel = lastEvent("crystal_palace:city:release", 1)
local relT = eRel and (UNIX0 + eRel.at / 1000 - CC.EPOCH) or nowT()
check("r33 city server: the stations on the way logged as the train stands at them", H.find("journey #%d+: player 1 at Little "
    .. "China North") ~= nil and H.find("journey #%d+: player 1 at Little China Hospital") ~= nil)
check("r33 city server: the train at the stop: the leg ends as the doors open (2 s after it stands: within a read)",
    G1.releases[1] and G1.releases[1].why == "arrived" and relT >= Ta + 2.0 and relT < Ta + 2.3 and
    H.find("journey #%d+: player 1 arrives at Arasaka Waterfront by Watson Line after [%d%.]+ s %(the timetable's [%d%.]+ s%)") ~= nil,
    { rel = relT, Ta = Ta })
H.run(H.now + 3000)
local m1 = nil
for i = #MOVES, 1, -1 do if MOVES[i].id == 1 then m1 = MOVES[i] break end end
check("r36 city server: ...the body set down outside the station's gates (3.5 m past the game's arrival marker), under a fade, then seen, solid "
    .. "and free", m1 and d2(m1.dest, exitOf("C01")) < 0.01 and m1.fade and P[1].visible == true and P[1].ghost == false and
    P[1].frozen == false, m1 and m1.dest)
check("r33 city server: ...the journey over (arrived): the game told, \"Mind the gap\", logged (time, legs ridden)",
    lastEvent("crystal_palace:city:journey", 1, "end").payload.why == "arrived" and lastNote(1) == "NCART: Arasaka Waterfront. Mind "
    .. "the gap." and H.find("journey #%d+: player 1's journey from Downtown North to Arasaka Waterfront is over %(arrived%) after "
    .. "%d+ s, 1 leg%(s%) ridden") ~= nil)
check("r33 city server: ...the leg's measures logged (who moved the body, the reads, the furthest it was from the car)",
    H.find("journey #%d+: player 1's leg 1 %(the Watson Line from Downtown North to Arasaka Waterfront%) is over %(arrived%): the "
        .. "body moved by the game; 0 move%(s%) by this server %(0 failed, 0 not needed%); the game's moves watched %d+ time%(s%), "
        .. "the body at most [%d%.]+ m from the car") ~= nil)
ask(1, { to = "C03", from = "C01" })
local cool = lastNote(1)
check("r33 city server: right after a journey, the next waits a moment (the doors still closing)", cool ==
    "NCART: one moment: the doors are still closing", cool)
-- player 5's game never answered: the server moved the body, unseen
local mv5 = {}
for _, m in ipairs(MOVES) do if m.id == 5 and not m.fade then mv5[#mv5 + 1] = m end end
check("r33 city server: a game that does not answer in 6 s: the server moves its body with the car (no fade, every second while "
    .. "it runs), unseen (logged)", #mv5 >= 10 and mv5[1].seen == false and mv5[1].frozen == true and H.find("journey #%d+: player 5's "
    .. "game cannot ride in the train %(no answer in 6000 ms%): the body is moved along by this server, unseen") ~= nil, #mv5)
-- player 6's game says it moves the body and does not: the server takes over
local mv6 = 0
for _, m in ipairs(MOVES) do if m.id == 6 and not m.fade then mv6 = mv6 + 1 end end
check("r33 city server: a game that leaves its body behind (40 m from the car three reads in a row): the server takes the body "
    .. "over, the game told, logged; the server moves it from then on", G6.bodyWord and G6.bodyWord.mode == "server" and mv6 >= 5
    and H.find("journey #%d+: player 6's body is moved by this server from now on %(every 1000 ms%): its game left it %d+ m from "
    .. "the car 3 times in a row") ~= nil, mv6)
H.run(H.now + 14000)
check("r33 city server: ...fall damage back once the landing's watch is over", P[1].fall == true)
H.run(H.now + 8000)
check("r33 city server: every rider of that train done (5 and 6 arrived too); no city journey left, every seat back",
    lastEvent("crystal_palace:city:journey", 5, "end") and lastEvent("crystal_palace:city:journey", 6, "end") and
    CrystalPalace.cityStatus():find("0 journey%(s%) now") ~= nil and CrystalPalace.cityStatus():find("0 seat%(s%) taken$") ~= nil,
    CrystalPalace.cityStatus())

-- 3. a journey with a change: the earliest two-leg journey from here
local best = nil
for _, a in ipairs(CC.stationOrder) do
    for _, b in ipairs(CC.stationOrder) do
        if a ~= b then
            local pl = CC.journey(a, b, nowT() + 5)
            if pl and #pl.legs == 2 and pl.legs[1].Tb - nowT() < 400 and (not best or pl.seconds < best.plan.seconds) then
                best = { a = a, b = b, plan = pl }
            end
        end
    end
end
local G2 = game(2, { ack = true, moves = true })
at(2, best.a)
H.run(H.now + 5000)
ask(2, { to = best.b, from = best.a })
local p2 = lastEvent("crystal_palace:city:journey", 2, "start")
local legs2 = p2 and p2.payload.legs
check("r33 city server: a journey with a change planned (" .. best.a .. " to " .. best.b .. ": two legs, the change where the "
    .. "lines meet)", legs2 and #legs2 == 2 and legs2[1].to == legs2[2].from and legs2[1].line ~= legs2[2].line and
    legs2[2].Tb >= legs2[1].Ta + CC.CHANGE_S, legs2)
for _ = 1, 16000 do
    if lastEvent("crystal_palace:city:journey", 2, "end") then break end
    H.run(H.now + 250)
end
local ch = lastEvent("crystal_palace:city:journey", 2, "change")
local setDowns = {}
for _, m in ipairs(MOVES) do if m.id == 2 and m.fade then setDowns[#setDowns + 1] = m end end
check("r33 city server: ...the first leg ridden, the rider set down at the change's hall; told which train to take and when; "
    .. "the game told (logged)", #G2.rides == 2 and ch and ch.payload.leg == 2 and ch.payload.at == legs2[1].to and
    #setDowns == 2 and d2(setDowns[1].dest, exitOf(legs2[1].to)) < 0.01 and anyNote(2, "Change here for the " ..
    CC.lines[legs2[2].line].name .. " to " .. CC.stations[best.b].name .. " %-%- your train in %d+ s") ~= nil and
    H.find("journey #%d+: player 2 changes at " .. CC.stations[legs2[1].to].name .. " for the " .. CC.lines[legs2[2].line].name) ~= nil,
    { rides = #G2.rides, sets = #setDowns })
check("r33 city server: ...the second train boarded when it stands at the change (on its second), ridden to the stop: arrived",
    G2.rides[2] and G2.rides[2].Tb == legs2[2].Tb and G2.rides[2].line == legs2[2].line and G2.rides[2].leg == 2 and
    G2.rides[2].legs == 2 and setDowns[2] and d2(setDowns[2].dest, exitOf(best.b)) < 0.01 and
    lastEvent("crystal_palace:city:journey", 2, "end").payload.why == "arrived", G2.rides[2])
local fallOff2 = nil
for _, f in ipairs(FALL) do if f.id == 2 and f.on == false then fallOff2 = (fallOff2 or 0) + 1 end end
H.run(H.now + 20000)
check("r33 city server: ...fall damage off for the whole journey (once, the change included) and given back after it -- even "
    .. "when the next train comes while the change's landing is still watched", P[2].fall == true and fallOff2 == 1 and
    H.find("player 2's body: fall damage left on") == nil, { fall = P[2].fall, offs = fallOff2 })

-- 4. a full train: 56 seats, the 57th refused; the back car first
H.run(H.now + 6000)
for _ = 1, 4000 do
    local Tn = CC.nextDwell("WL", CC.stopsOf(CC.lines.WL, "C07")[1], nowT(), false)
    if Tn - nowT() > 60 and Tn - nowT() < 800 then break end
    H.run(H.now + 1000)
end
local logs4 = #H.logs
for id = 101, 157 do
    at(id, "C07", (id - 100) * 0.05)
    ask(id, { to = "C01", from = "C07" })
end
check("r33 city server: 56 riders of one train get a seat each -- the back car's 28 first, then the front car's",
    H.find("player 128 at Downtown North .* seat 28 in car 2$", logs4) ~= nil and H.find("player 129 at Downtown North .* seat 1 "
        .. "in car 1$", logs4) ~= nil and H.find("player 156 at Downtown North .* seat 28 in car 1$", logs4) ~= nil)
check("r33 city server: ...the 57th is refused: the train is full, wait for the next one (logged)", lastNote(157) ==
    "NCART: the Watson Line's train is full -- wait for the next one" and H.find("city: player 157: the Watson Line's train is full "
    .. "from Downtown North to Arasaka Waterfront %(56 seats%)", logs4) ~= nil, lastNote(157))
for id = 101, 156 do drop(id) end
H.run(H.now + 1000)
check("r33 city server: the riders gone (dropped), every seat back", CrystalPalace.cityStatus():find("0 seat%(s%) taken$") ~= nil and
    CrystalPalace.cityStatus():find("0 journey%(s%) now") ~= nil, CrystalPalace.cityStatus())

-- 5. the commands
at(9, "C07")
H.command("citycart", 9, {})
H.run(H.now + 100)
check("r33 city server: /citycart alone: where you are and every station by number", lastNote(9):find("^NCART at Downtown North: "
    .. "/citycart <station>  %-%-  01 Arasaka Waterfront, 02 Little China Hospital, ") ~= nil, lastNote(9))
local G9 = game(9, { ack = true, moves = true })
H.command("citycart", 9, { "arasaka", "waterfront" })
H.run(H.now + 100)
check("r33 city server: /citycart <station>: a journey from where you are", lastEvent("crystal_palace:city:journey", 9, "start")
    ~= nil and H.find("journey #%d+: player 9 at Downtown North .* %(/citycart%)") ~= nil)
H.command("cp_city", 0, {})
H.run(H.now + 100)
check("r33 city server: /cp_city on the console: every line's train, the counts, the journeys now and the last ones",
    H.find("city: city NCART 0%.42%.0: 6 lines %(CL [at][to]") ~= nil and H.find("  journey #%d+: player 9, Downtown North %-> "
        .. "Arasaka Waterfront, leg 1/1 %(the Watson Line from Downtown North to Arasaka Waterfront%), waiting") ~= nil and
    H.find("  done #%d+: player 156, C07 %-> C01, player dropped") ~= nil)

-- 5b. r42: this server runs open77_ncart too (the same system as a resource of its own): this copy stands back
do
    local state, asked = "running", {}
    local was = GetResourceState
    GetResourceState = function(name) if name == "open77_ncart" then return state end return "missing" end
    Open77.exports = { callSync = function(res, name, id, text) asked[#asked + 1] = res .. ":" .. name .. (text and (" " .. id .. " " .. text) or "")
        return id == 77 end }
    check("r42 city server: before that, this copy runs the city's trains", CrystalPalace.cityOn ~= nil and P[9] ~= nil and CrystalPalace.cityAway(9) == false)
    TriggerEvent("onResourceStart", "open77_ncart")
    H.run(H.now + 700)
    local e = lastEvent("crystal_palace:city:on", -1)
    check("r42 city server: open77_ncart starts: this copy stands back, every game told (logged)", CrystalPalace.cityOn() == false and e and
        e.payload.on == false and H.find("city: open77_ncart runs the city's NCART on this server: this copy stands back %(open77_ncart starts%)") ~= nil,
        e and e.payload)
    at(11, "C07")
    H.deliver("crystal_palace:city:board", 11, { from = "C07", to = "C01" })
    H.run(H.now + 100)
    check("r42 city server: ...a journey asked of this copy: refused, the player told what to do", lastNote(11) == "NCART: go into an NCART station and press E",
        lastNote(11))
    check("r42 city server: ...open77_ncart's riders are away for the palace's guards (its export asked)", CrystalPalace.cityAway(77) == true and
        CrystalPalace.cityAway(12) == false and asked[1] == "open77_ncart:away", asked[1])
    H.command("citycart", 11, { "arasaka", "waterfront" })
    H.run(H.now + 100)
    check("r42 city server: ...and /citycart handed on to it", asked[#asked] == "open77_ncart:command 11 arasaka waterfront", asked[#asked])
    state = "stopped"
    TriggerEvent("onResourceStop", "open77_ncart")
    H.run(H.now + 700)
    e = lastEvent("crystal_palace:city:on", -1)
    check("r42 city server: open77_ncart stops: this copy runs the city's trains again (told, logged)", CrystalPalace.cityOn() == true and e and
        e.payload.on == true and H.find("city: this copy runs the city's NCART %(open77_ncart stops%)") ~= nil)
    GetResourceState, Open77.exports = was, nil
end

-- 6. the resource stops during a ride: the body seen, solid and free, at the leg's stop
for _ = 1, 4000 do
    if #G9.rides > 0 then break end
    H.run(H.now + 250)
end
H.run(H.now + 8000)
local nMoves = #MOVES
TriggerEvent("onResourceStop", "crystal_palace")
H.run(H.now + 1000)
local m9 = MOVES[#MOVES]
check("r33 city server: the resource stops during a ride: the rider seen, solid and free again, moved to the leg's stop "
    .. "(logged)", #MOVES > nMoves and m9.id == 9 and d2(m9.dest, exitOf("C01")) < 0.01 and P[9].visible == true and
    P[9].ghost == false and P[9].frozen == false and P[9].fall == true and H.find("journey #%d+: the resource stops during "
    .. "player 9's ride: seen, solid and free again; moved to Arasaka Waterfront: asked") ~= nil)
check("r33 city server: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
