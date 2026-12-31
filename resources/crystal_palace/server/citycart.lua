-- Crystal Palace (server): NCART in Night City (r33) -- rides on the game's own NCART, one system every player shares.
--
-- "implement this networked ncart system to the games map in night city so the base game ncart sync between players as
-- a full system" (the owner, 2026-11-29). Six lines on the city's own rails, one train each, on this server's clock
-- (shared/citycart.lua): every game draws the same trains in the same places from it. A player in a station's hall (or on
-- its platform) picks a stop (E there: client/citycart.lua) and this server
--   * plans the journey: the next train of a line from that station to the stop -- or, to a station on another line, the
--     legs and the changes between them (at the stations two lines share), the earliest arrival (CC.journey);
--   * keeps a seat in each train of it (two cars of 28 a train: a full train is refused, "wait for the next one");
--   * when the train stands at the station, puts the rider in it: the body out of the others' sight, non-solid, held
--     (as the palace's NCART), moved with the car by the rider's own game every frame (watched every second: a body left
--     WATCH_M from the car WATCH_MISSES times in a row and this server moves it every HOP_MS), fall damage off;
--   * when it stands at the stop: sets the rider down at that station's arrival marker in its hall (the game's own, where
--     its NCART sets a rider down) -- r36: 3.5 m on from it, outside the gates (st.exit), so the rider can always walk
--     out --, seen, solid and free again; a change waits there for the next leg's train;
--   * E twice in the train: skips to the leg's stop. A rider who leaves the station before the train comes, or the
--     server, ends the journey. Every step is logged; /cp_city on the console lists the trains and the riders.
-- r42: a server that runs open77_ncart (this system as a resource of its own, further on: its smoother rides, its stations'
-- departure boards) has its trains instead: this copy stands back while that resource runs -- no trains, no card, no rides,
-- each game told with the clock (server/clock.lua) and at once when it starts or stops.
local VERSION = "0.42.1"
local cfg = CrystalPalace.config
local ccfg = cfg.city or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos
local CC = CrystalPalace.city
local D = CrystalPalace.cityData

local journeys = {}         -- playerId -> journey
local finished = {}         -- the last 20 journeys
local seatBook = {}         -- lineId -> { { u, slot, T0, T1, player, jid } }
local lastJourney = {}      -- playerId -> GetGameTimer() at its last end
local nextId = 1
local stats = { asked = 0, refused = 0, started = 0, legs = 0, arrived = 0, changes = 0, cancelled = 0, skipped = 0,
                lost = 0, left = 0, failed = 0, hops = 0, hopFails = 0, bodyClient = 0, bodyTaken = 0, bodyGiven = 0,
                noView = 0, full = 0 }
local HOP_MS = math.max(500, math.floor(tonumber(ccfg.hopMs) or 1000))
local ACK_MS = math.max(1000, math.floor(tonumber(ccfg.ackMs) or 6000))
local LEAD_S = tonumber(ccfg.leadS) or 0.5
local HOP_UP = 0.01
local HOP_STILL_M = 1.5
local RELEASE_MS = math.max(200, math.floor(tonumber(ccfg.releaseMs) or 800))
local BODY_MODE = (ccfg.body == "server") and "server" or "client"
local WATCH_MS = 1000
local WATCH_M = math.max(10.0, tonumber(ccfg.watchM) or 40.0)
local WATCH_MISSES = math.max(2, math.floor(tonumber(ccfg.watchMisses) or 3))
local ARRIVE_S = 2.0                     -- a leg ends this long after its train stands at the stop (the doors open)
local LEAVE_M = tonumber(ccfg.leaveM) or 70.0   -- a rider waiting for a train this far from the station: the journey ends
local WAIT_MAX_S = tonumber(ccfg.waitMaxS) or 1500.0
local noteOnce = {}

local function clog(fmt, ...) log("city: " .. fmt, ...) end

-- r42: open77_ncart in this copy's place
local OTHER = "open77_ncart"
local function otherRuns()
    if type(GetResourceState) ~= "function" then return false end
    local ok, st = pcall(GetResourceState, OTHER)
    return ok and (st == "running" or st == "started" or st == "starting")
end
--- does this copy run the city's trains?
function CrystalPalace.cityOn() return CC.ok == true and ccfg.enabled ~= false and not otherRuns() end
local toldOn = nil
local function sayOn(why)
    local on = CrystalPalace.cityOn()
    if on == toldOn then return end
    toldOn = on
    clog("%s (%s)", on and "this copy runs the city's NCART" or (otherRuns() and "open77_ncart runs the city's NCART on this server: "
        .. "this copy stands back" or "switched off"), why)
    TriggerClientEvent("crystal_palace:city:on", -1, { on = on })
end
AddEventHandler("onResourceStart", function(name) if name == OTHER then SetTimeout(500, function() sayOn(OTHER .. " starts") end) end end)
AddEventHandler("onResourceStop", function(name) if name == OTHER then SetTimeout(500, function() sayOn(OTHER .. " stops") end) end end)

local function once(key, fmt, ...)
    if noteOnce[key] then return end
    noteOnce[key] = true
    clog(fmt, ...)
end

local function wallT()
    if type(Open77) == "table" and type(Open77.time) == "table" and type(Open77.time.unix) == "function" then
        local ok, v = pcall(Open77.time.unix)
        if ok and type(v) == "number" then return v - (D and D.epoch or 1790000000), true end
    end
    once("noclock", "this server has no Open77.time.unix: the trains run on os.time() (the games may disagree)")
    return os.time() - (D and D.epoch or 1790000000), false
end
CC.wallT = wallT

local function dist3(p, q)
    return math.sqrt((p.x - q.x) ^ 2 + (p.y - q.y) ^ 2 + (p.z - q.z) ^ 2)
end

--- a station by id (C07), number (7, 07) or name (or a unique beginning of one)
local function stationOf(text)
    if type(text) ~= "string" and type(text) ~= "number" then return nil end
    text = tostring(text)
    local t = text:upper():gsub("%s+", "")
    if CC.stations[t] then return t end
    local num = tonumber(t)
    if num and CC.stations[("C%02d"):format(num)] then return ("C%02d"):format(num) end
    local want = text:lower():gsub("[^%w]", "")
    if want == "" then return nil end
    for id, st in pairs(CC.stations) do
        if st.name:lower():gsub("[^%w]", "") == want then return id end
    end
    local found = nil
    for id, st in pairs(CC.stations) do
        if st.name:lower():gsub("[^%w]", ""):sub(1, #want) == want then
            if found then return nil end
            found = id
        end
    end
    return found
end
CC.stationOf = stationOf

local function record(j, outcome)
    finished[#finished + 1] = { id = j.id, player = j.player, from = j.from, to = j.to, outcome = outcome,
                                seconds = (GetGameTimer() - j.started) / 1000, legs = #j.legs }
    if #finished > 20 then table.remove(finished, 1) end
end

-- ------------------------------------------------------------------ seats
-- Each train: CC.UNITS cars of CC.SEATS_CAR seats. A leg takes one from the moment its train stands at the boarding
-- station to the moment it stands at the leg's stop; a seat is free for a leg when no other leg holds it over any of
-- that time. The seats go back when the journey ends, however it ends.
local function seatFree(lid, T0, T1)
    local book = seatBook[lid] or {}
    for u = CC.UNITS - 1, 0, -1 do                       -- the back car first
        for slot = 1, CC.SEATS_CAR do
            local taken = false
            for _, b in ipairs(book) do
                if b.u == u and b.slot == slot and b.T0 < T1 and T0 < b.T1 then taken = true break end
            end
            if not taken then return u, slot end
        end
    end
    return nil
end

local function seatTake(j, lid, u, slot, T0, T1)
    seatBook[lid] = seatBook[lid] or {}
    local b = { u = u, slot = slot, T0 = T0, T1 = T1, player = j.player, jid = j.id }
    table.insert(seatBook[lid], b)
    j.seats[#j.seats + 1] = { line = lid, b = b }
end

local function seatsBack(j)
    for _, s in ipairs(j.seats or {}) do
        local book = seatBook[s.line] or {}
        for i = #book, 1, -1 do if book[i] == s.b then table.remove(book, i) end end
    end
    j.seats = {}
end

local function seatsTaken()
    local n = 0
    for _, book in pairs(seatBook) do n = n + #book end
    return n
end

-- ------------------------------------------------------------------ the body (as the palace's NCART: server/ncart.lua)
local function call(name, fn, ...)
    if type(fn) ~= "function" then return false, "this server has no " .. name end
    local okCall, res, why = pcall(fn, ...)
    if not okCall then return false, name .. " raised " .. tostring(res) end
    if res == false or res == nil then return false, name .. ": " .. tostring(why) end
    return true
end

local function holdBody(j)
    local P, notes = Open77.players, {}
    local ok, why = call("players.setVisible", P.setVisible, j.player, false)
    j.hidden = ok
    if not ok then notes[#notes + 1] = "not hidden (" .. why .. ")" end
    ok, why = call("players.setGhosted", P.setGhosted, j.player, true, { autoClear = false })
    j.ghost = ok
    if not ok then notes[#notes + 1] = "not ghosted (" .. why .. ")" end
    ok, why = call("players.setFrozen", P.setFrozen, j.player, true)
    j.frozen = ok
    if not ok then notes[#notes + 1] = "not held still (" .. why .. ")" end
    return notes
end

local function solidBody(j)
    local P, notes = Open77.players, {}
    if j.hidden then
        local ok, why = call("players.setVisible", P.setVisible, j.player, true)
        if ok then j.hidden = false else notes[#notes + 1] = "still hidden (" .. why .. ")" end
    end
    if j.ghost then
        local ok, why = call("players.setGhosted", P.setGhosted, j.player, false)
        if ok then j.ghost = false else notes[#notes + 1] = "still non-solid (" .. why .. ")" end
    end
    return notes
end

local function unholdBody(j)
    local notes = {}
    if j.frozen then
        local ok, why = call("players.setFrozen", Open77.players.setFrozen, j.player, false)
        if ok then j.frozen = false else notes[#notes + 1] = "still held (" .. why .. ")" end
    end
    return notes
end

local function shield(j, on)
    if on then
        -- a change of trains: fall damage may still be off from the last leg (its set-down's landing still watched when
        -- the next train comes): it is still this journey's to give back, not "already off" by another's choice
        if j.shield then return true end
        j.shield = CrystalPalace.fallShield and CrystalPalace.fallShield(j.player, true) or false
        return j.shield
    end
    if not j.shield then return false end
    j.shield = false
    if CrystalPalace.fallShield then CrystalPalace.fallShield(j.player, false) end
    return true
end

--- the body with the car: onto the deck under it, where the car will be in LEAD_S
local function hop(j, g)
    if j.hopBusy then
        j.hopSkipped = (j.hopSkipped or 0) + 1
        return
    end
    local p = CC.rideAt(g, j.seat and j.seat.u or 1, wallT() + LEAD_S)
    local dest = { x = p.x, y = p.y, z = p.floorZ + HOP_UP }
    local last = j.lastHop
    if last and math.sqrt((dest.x - last.x) ^ 2 + (dest.y - last.y) ^ 2 + (dest.z - last.z) ^ 2) < HOP_STILL_M then
        j.hopsStill = (j.hopsStill or 0) + 1
        return
    end
    j.hopBusy = true
    local okCall, pending, why = pcall(Open77.players.teleport, j.player, dest, { fade = false, timeoutMs = 8000 })
    if not okCall or not pending then
        j.hopBusy = false
        j.hopFails = (j.hopFails or 0) + 1
        stats.hopFails = stats.hopFails + 1
        if j.hopFails <= 3 then
            clog("journey #%d: player %d's body could not be moved with the car (%s): %s", j.id, j.player, fmtPos(dest),
                tostring(okCall and why or pending))
        end
        return
    end
    j.lastHop = dest
    CreateThread(function()
        local res, err = pending:await()
        j.hopBusy = false
        if res then
            j.hops = (j.hops or 0) + 1
            stats.hops = stats.hops + 1
        elseif journeys[j.player] == j and not j.ending then
            j.hopFails = (j.hopFails or 0) + 1
            stats.hopFails = stats.hopFails + 1
            if j.hopFails <= 3 then
                clog("journey #%d: player %d's body did not settle with the car (%s): %s", j.id, j.player, fmtPos(dest),
                    tostring(err))
            end
        end
    end)
end

local function bodyToServer(j, why, fromGame)
    if j.body ~= "client" then return end
    j.body = "server"
    if fromGame then stats.bodyGiven = stats.bodyGiven + 1 else stats.bodyTaken = stats.bodyTaken + 1 end
    clog("journey #%d: player %d's body is moved by this server from now on (every %d ms): %s", j.id, j.player, HOP_MS, why)
    if not fromGame then
        TriggerClientEvent("crystal_palace:city:body", j.player, { id = j.id, mode = "server", why = why })
    end
end

local function watchBody(j, g, T)
    local pos = Open77.players.position(j.player)
    if not pos then return end
    local p = CC.rideAt(g, j.seat and j.seat.u or 1, T)
    local want = { x = p.x, y = p.y, z = p.floorZ }
    local d = dist3(pos, want)
    j.watchN = (j.watchN or 0) + 1
    if d > (j.watchMax or 0) then j.watchMax = d end
    if d <= WATCH_M then
        j.watchMiss = 0
        return
    end
    j.watchMiss = (j.watchMiss or 0) + 1
    clog("journey #%d: player %d's body is %.1f m from the car (%s; the car's deck at %s; %d/%d)", j.id, j.player, d,
        fmtPos(pos), fmtPos(want), j.watchMiss, WATCH_MISSES)
    if j.watchMiss >= WATCH_MISSES then
        bodyToServer(j, ("its game left it %.0f m from the car %d times in a row"):format(d, j.watchMiss), false)
    end
end

-- ------------------------------------------------------------------ the journey
local function over(j, outcome)
    seatsBack(j)
    if journeys[j.player] == j then journeys[j.player] = nil end
    j.ended = true
    if j.shield then                       -- fall damage back (after a landing still watched)
        CreateThread(function()
            local w0 = GetGameTimer()
            while CrystalPalace.landingOf and CrystalPalace.landingOf(j.player) and GetGameTimer() - w0 < 20000 do Wait(500) end
            if Open77.players.get(j.player) then shield(j, false) end
        end)
    end
    lastJourney[j.player] = GetGameTimer()
    record(j, outcome)
    TriggerClientEvent("crystal_palace:city:journey", j.player, { op = "end", id = j.id, why = outcome })
    clog("journey #%d: player %d's journey from %s to %s is over (%s) after %.0f s, %d leg(s) ridden", j.id, j.player,
        CC.stations[j.from].name, CC.stations[j.to].name, outcome, (GetGameTimer() - j.started) / 1000, j.ridden or 0)
end

--- the stations near the player: is the journey's waiting rider still at the station?
local function atStation(pos, sid)
    local st = CC.stations[sid]
    local best = math.huge
    for _, p in ipairs({ st.area, st.arrival }) do
        best = math.min(best, math.sqrt((pos.x - p[1]) ^ 2 + (pos.y - p[2]) ^ 2 + ((pos.z - p[3]) * 2.0) ^ 2))
    end
    for _, p in pairs(st.platforms) do
        best = math.min(best, math.sqrt((pos.x - p[1]) ^ 2 + (pos.y - p[2]) ^ 2 + ((pos.z - p[3]) * 2.0) ^ 2))
    end
    return best <= LEAVE_M, best
end

--- the rider set down at the leg's stop: the hall's arrival marker (the game's own), the landing watched -- r36: outside
--- its gates (st.exit: 3.5 m on from the marker, past the gates, on the street's floor) when the station has one. The
--- game's marker is in the gates' row, facing them: a rider set down there stood behind gates that never open in
--- this game (the owner: "spawning players behind the entrance where they cant exit ... spawn them outside the front
--- of the door so they always have an exit out")
local function setDown(j, g, why, after)
    local st = CC.stations[g.to]
    local a = st.exit or st.arrival
    local okB, bucket = false, nil
    if type(Open77.routingBuckets) == "table" and type(Open77.routingBuckets.getPlayer) == "function" then
        okB, bucket = pcall(Open77.routingBuckets.getPlayer, j.player)
    end
    local dest = { pos = { x = a[1], y = a[2], z = a[3], heading = a[4] }, bucket = okB and tonumber(bucket) or (j.bucket or 0),
                   label = "NCART " .. st.name }
    local tries = 0
    local function done(placed)
        if after then
            local f = after
            after = nil
            f(placed)
        end
    end
    local function go()
        if not Open77.players.get(j.player) then done(false) return end
        tries = tries + 1
        local started = false                         -- (a move refused at once is told twice: here and by the answer below)
        local okT, refused = CrystalPalace.travel(j.player, dest, "city journey #" .. j.id .. " " .. why, function(placed, reason)
            if not started then return end
            if placed then
                clog("journey #%d: player %d set down at %s (%s)", j.id, j.player, st.name, g.to)
                done(true)
            elseif tries < 2 then
                clog("journey #%d: player %d could not be set down at %s (%s): trying again in 3 s", j.id, j.player, st.name,
                    tostring(reason))
                SetTimeout(3000, go)
            else
                stats.failed = stats.failed + 1
                clog("journey #%d: player %d could NOT be set down at %s: %s", j.id, j.player, st.name, tostring(reason))
                done(false)
            end
        end, { guard = true })
        started = okT == true
        if not okT then
            if tries < 2 then
                clog("journey #%d: setting player %d down at %s refused (%s): trying again in 3 s", j.id, j.player, st.name,
                    tostring(refused))
                SetTimeout(3000, go)
            else
                stats.failed = stats.failed + 1
                clog("journey #%d: player %d could NOT be set down at %s: %s", j.id, j.player, st.name, tostring(refused))
                done(false)
            end
        end
    end
    go()
end

local function legText(g)
    return ("the %s from %s to %s"):format(CC.lines[g.line].name, CC.stations[g.from].name, CC.stations[g.to].name)
end

--- one leg's end: the view let go under a fade, the body set down at the stop, seen, solid and free
local function legEnd(j, g, outcome, place, after)
    if j.legEnding then return end
    j.legEnding = true
    CreateThread(function()
        local t0 = GetGameTimer()
        while j.hopBusy and GetGameTimer() - t0 < 4000 do Wait(50) end
        TriggerClientEvent("crystal_palace:city:release", j.player, { id = j.id, leg = j.legIndex, why = outcome,
                                                                       place = place and true or false })
        Wait(RELEASE_MS)
        local function finish(placed)
            local notes = solidBody(j)
            Wait(150)
            for _, n in ipairs(unholdBody(j)) do notes[#notes + 1] = n end
            clog("journey #%d: player %d's leg %d (%s) is over (%s): the body moved by %s; %d move(s) by this server (%d "
                .. "failed, %d not needed); the game's moves watched %d time(s), the body at most %.1f m from the car%s%s",
                j.id, j.player, j.legIndex, legText(g), outcome, j.body == "client" and "the game" or "this server",
                j.hops or 0, j.hopFails or 0, j.hopsStill or 0, j.watchN or 0, j.watchMax or 0,
                placed == false and "; NOT set down at the stop" or "", #notes > 0 and (" -- " .. table.concat(notes, "; ")) or "")
            j.legEnding, j.inTrain = false, false
            j.hops, j.hopFails, j.hopsStill, j.watchN, j.watchMax, j.watchMiss, j.lastHop = 0, 0, 0, 0, 0, 0, nil
            -- fall damage back once the set-down's landing watch is over (20 s at most)
            CreateThread(function()
                local w0 = GetGameTimer()
                while CrystalPalace.landingOf and CrystalPalace.landingOf(j.player) and GetGameTimer() - w0 < 20000 do Wait(500) end
                if not j.inTrain and Open77.players.get(j.player) then shield(j, false) end
            end)
            if after then after(placed) end
        end
        if place and Open77.players.get(j.player) then
            setDown(j, g, outcome, finish)
        else
            finish(nil)
        end
    end)
end

--- the leg's ride: the train stands at the boarding station: in, the game's word on its view, the body with the car
local function legRide(j, g)
    stats.legs = stats.legs + 1
    j.inTrain = true
    j.legOutcome = nil
    local notes = holdBody(j)
    if not shield(j, true) then notes[#notes + 1] = "fall damage left on" end
    if #notes > 0 then clog("journey #%d: player %d's body: %s", j.id, j.player, table.concat(notes, "; ")) end
    j.ack, j.ackWhy, j.ackBody = nil, nil, nil
    local passed = {}
    for _, sid in ipairs(g.passed or {}) do passed[#passed + 1] = CC.stations[sid].name end
    TriggerClientEvent("crystal_palace:city:ride", j.player, {
        op = "start", id = j.id, leg = j.legIndex, legs = #j.legs, line = g.line, from = g.from, to = g.to,
        fromName = CC.stations[g.from].name, toName = CC.stations[g.to].name, final = CC.stations[j.to].name,
        Tb = g.Tb, Ta = g.Ta, unit = j.seat.u, seat = { u = j.seat.u, slot = j.seat.slot, side = j.seat.side, j = j.seat.j },
        passed = passed, body = BODY_MODE })
    local t0 = GetGameTimer()
    while journeys[j.player] == j and j.ack == nil and GetGameTimer() - t0 < ACK_MS do Wait(100) end
    if journeys[j.player] ~= j or j.ended then return end
    if j.ack ~= true then
        stats.noView = stats.noView + 1
        j.body = "server"
        clog("journey #%d: player %d's game cannot ride in the train (%s): the body is moved along by this server, "
            .. "unseen", j.id, j.player, j.ack == false and tostring(j.ackWhy) or ("no answer in " .. ACK_MS .. " ms"))
    else
        j.body = (j.ackBody == "client" and BODY_MODE == "client") and "client" or "server"
        if j.body == "client" then stats.bodyClient = stats.bodyClient + 1 end
        clog("journey #%d: player %d rides %s (seat %d, car %d); the body moved by %s", j.id, j.player, legText(g),
            j.seat.slot, j.seat.u + 1, j.body == "client" and ("its game, every frame (watched every %d ms: %.0f m from the "
            .. "car %d times in a row and this server moves it)"):format(WATCH_MS, WATCH_M, WATCH_MISSES)
            or ("this server every %d ms"):format(HOP_MS))
    end
    local nextNote = 1
    local lastHop, lastWatch = -math.huge, GetGameTimer()
    while journeys[j.player] == j and not j.ended do
        if not Open77.players.get(j.player) then
            stats.left = stats.left + 1
            over(j, "player left the server during the ride")
            return
        end
        local T = wallT()
        if j.legOutcome then
            local why = j.legOutcome
            legEnd(j, g, why, true, function() j.legDone = why end)
            return
        end
        -- the stations on the way (the game says them too: client/citycart.lua)
        while nextNote <= #(g.stopsAt or {}) and T >= g.stopsAt[nextNote].T do
            clog("journey #%d: player %d at %s", j.id, j.player, CC.stations[g.stopsAt[nextNote].st].name)
            nextNote = nextNote + 1
        end
        if T >= g.Ta + ARRIVE_S then
            stats.arrived = stats.arrived + 1
            clog("journey #%d: player %d arrives at %s by %s after %.1f s (the timetable's %.1f s)", j.id, j.player,
                CC.stations[g.to].name, CC.lines[g.line].name, (GetGameTimer() - j.legStarted) / 1000, g.Ta - g.Tb)
            legEnd(j, g, "arrived", true, function() j.legDone = "arrived" end)
            return
        end
        if j.body == "client" then
            if GetGameTimer() - lastWatch >= WATCH_MS then
                lastWatch = GetGameTimer()
                watchBody(j, g, T)
            end
        elseif GetGameTimer() - lastHop >= HOP_MS then
            lastHop = GetGameTimer()
            hop(j, g)
        end
        Wait(250)
    end
end

--- the journey's legs in turn: wait at the station for the leg's train, ride it, step out (a change: wait again)
local function run(j)
    for i, g in ipairs(j.legs) do
        j.legIndex = i
        j.seat = j.legSeats[i]
        -- wait at the station for the train
        local warned = false
        while journeys[j.player] == j and not j.ended do
            if not Open77.players.get(j.player) then
                stats.left = stats.left + 1
                over(j, "player left the server before the train came")
                return
            end
            local T = wallT()
            if T >= g.Tb then break end
            local pos = Open77.players.position(j.player)
            if pos then
                local ok, d = atStation(pos, g.from)
                if not ok then
                    stats.cancelled = stats.cancelled + 1
                    notify(j.player, "warning", ("NCART: you left %s -- your journey to %s is cancelled"):format(
                        CC.stations[g.from].name, CC.stations[j.to].name), 6000)
                    over(j, ("left the station (%.0f m away)"):format(d))
                    return
                elseif d > LEAVE_M * 0.6 and not warned then
                    warned = true
                    notify(j.player, "info", ("NCART: stay at %s -- your train comes in %d s"):format(CC.stations[g.from].name,
                        math.ceil(g.Tb - T)), 5000)
                end
            end
            Wait(250)
        end
        if journeys[j.player] ~= j or j.ended then return end
        j.legStarted = GetGameTimer()
        j.legDone = nil
        clog("journey #%d: player %d's leg %d of %d: %s, the train in (%.1f s late)", j.id, j.player, i, #j.legs, legText(g),
            wallT() - g.Tb)
        legRide(j, g)
        if journeys[j.player] ~= j or j.ended then return end
        local t0 = GetGameTimer()
        while j.legDone == nil and journeys[j.player] == j and not j.ended and GetGameTimer() - t0 < 60000 do Wait(100) end
        if journeys[j.player] ~= j or j.ended then return end
        j.ridden = (j.ridden or 0) + 1
        local outcome = j.legDone or "no end in 60 s"
        if outcome ~= "arrived" and outcome ~= "skipped to the stop" then
            over(j, outcome)
            return
        end
        if i < #j.legs then
            stats.changes = stats.changes + 1
            local n = j.legs[i + 1]
            local wait = n.Tb - wallT()
            notify(j.player, "info", ("NCART: %s. Change here for the %s to %s -- your train in %d s"):format(
                CC.stations[g.to].name, CC.lines[n.line].name, CC.stations[n.to].name, math.max(0, math.ceil(wait))), 8000)
            TriggerClientEvent("crystal_palace:city:journey", j.player, { op = "change", id = j.id, leg = i + 1, line = n.line,
                at = g.to, to = n.to, Tb = n.Tb })
            clog("journey #%d: player %d changes at %s for the %s (its train in %.0f s)", j.id, j.player,
                CC.stations[g.to].name, CC.lines[n.line].name, wait)
        end
    end
    if journeys[j.player] ~= j or j.ended then return end
    notify(j.player, "success", ("NCART: %s. Mind the gap."):format(CC.stations[j.to].name), 6000)
    over(j, "arrived")
end

--- the stations a leg's train stands at on the way, and when (the server logs them; the game shows them)
local function stopsOn(g)
    local ln = CC.lines[g.line]
    local out, n = {}, #ln.stops
    local wa = ln.windows[g.ja]
    local began = g.Tb - CC.sinceStart(ln, wa, g.Tb)
    local i = g.ja
    for _ = 1, n do
        i = (i % n) + 1
        if i == g.jb then break end
        out[#out + 1] = { st = ln.stops[i].st, T = began + ((ln.windows[i].t0 - wa.t0) % ln.period) }
    end
    return out
end

--- a player asks to ride from the station they are at to `toText`. Returns true, or false and why.
local function board(playerId, toText, fromText, via)
    playerId = tonumber(playerId)
    stats.asked = stats.asked + 1
    local function refuse(why)
        stats.refused = stats.refused + 1
        clog("player %d's journey (%s) refused: %s", playerId or -1, tostring(via), why)
        if playerId then
            TriggerClientEvent("crystal_palace:city:refused", playerId, { why = why })
            notify(playerId, "warning", "NCART: " .. why, 5000)
        end
        return false, why
    end
    if not CC.ok then return refuse("NCART Night City is not in this build") end
    if ccfg.enabled == false then return refuse("NCART Night City is switched off on this server") end
    if otherRuns() then return refuse("go into an NCART station and press E") end
    if not playerId or playerId == 0 then return refuse("in game only") end
    if journeys[playerId] then return refuse("already on a journey (#" .. journeys[playerId].id .. ")") end
    if CrystalPalace.ncartAway and CrystalPalace.ncartAway(playerId) then return refuse("already riding the palace's NCART") end
    local since = lastJourney[playerId] and (GetGameTimer() - lastJourney[playerId]) or math.huge
    if since < (tonumber(ccfg.cooldownMs) or 4000) then return refuse("one moment: the doors are still closing") end
    local to = stationOf(toText)
    if not to then return refuse(("no station called %q"):format(tostring(toText))) end
    local pos = Open77.players.position(playerId)
    if not pos then return refuse("no position yet") end
    local from, away, where = CC.stationAt(pos.x, pos.y, pos.z)
    if fromText then
        local asked = stationOf(fromText)
        if asked and asked ~= from then return refuse(("you are not at %s"):format(CC.stations[asked].name)) end
    end
    if not from then return refuse("go into an NCART station to ride") end
    if from == to then return refuse("you are already at " .. CC.stations[to].name) end
    local T = wallT()
    local plan, why = CC.journey(from, to, T)
    if not plan then return refuse(tostring(why)) end
    if plan.legs[1].Tb - T > WAIT_MAX_S then return refuse("no train for a long while -- try again later") end
    local j = { id = nextId, player = playerId, from = from, to = to, legs = plan.legs, seats = {}, legSeats = {},
                started = GetGameTimer(), via = via, Tasked = T }
    for i, g in ipairs(plan.legs) do
        local u, slot = seatFree(g.line, g.Tb, g.Ta + ARRIVE_S)
        if not u then
            seatsBack(j)
            stats.full = stats.full + 1
            clog("player %d: the %s's train is full from %s to %s (%d seats)", playerId, CC.lines[g.line].name,
                CC.stations[g.from].name, CC.stations[g.to].name, CC.SEATS_TRAIN)
            return refuse(("the %s's train is full -- wait for the next one"):format(CC.lines[g.line].name))
        end
        seatTake(j, g.line, u, slot, g.Tb, g.Ta + ARRIVE_S)
        local side, k = CC.seatSlot(slot)
        j.legSeats[i] = { u = u, slot = slot, side = side, j = k }
        g.stopsAt = stopsOn(g)
    end
    nextId = nextId + 1
    journeys[playerId] = j
    stats.started = stats.started + 1
    local okB, bucket = false, nil
    if type(Open77.routingBuckets) == "table" and type(Open77.routingBuckets.getPlayer) == "function" then
        okB, bucket = pcall(Open77.routingBuckets.getPlayer, playerId)
    end
    j.bucket = okB and tonumber(bucket) or 0
    local parts = {}
    for i, g in ipairs(plan.legs) do
        parts[#parts + 1] = ("%d. %s: %s -> %s, train in %.0f s, %.0f s aboard, seat %d in car %d"):format(i,
            CC.lines[g.line].name, CC.stations[g.from].name, CC.stations[g.to].name, g.Tb - T, g.Ta - g.Tb,
            j.legSeats[i].slot, j.legSeats[i].u + 1)
    end
    clog("journey #%d: player %d at %s (%s, %.0f m from its %s) to %s (%s): %d leg(s), %.0f s in all (%s); %d seat(s) "
        .. "taken in all -- %s", j.id, playerId, CC.stations[from].name, from, away or -1, tostring(where), CC.stations[to].name,
        to, #plan.legs, plan.seconds, via, seatsTaken(), table.concat(parts, "; "))
    local legs = {}
    for i, g in ipairs(plan.legs) do
        legs[i] = { line = g.line, from = g.from, to = g.to, Tb = g.Tb, Ta = g.Ta }
    end
    TriggerClientEvent("crystal_palace:city:journey", playerId, { op = "start", id = j.id, from = from, to = to, legs = legs,
                                                                   seconds = plan.seconds })
    local first = plan.legs[1]
    local w = first.Tb - T
    -- r36: the stop chosen first (the strip and this said the first train's stop: on a journey with a change, the station
    -- it changes at -- "it chooses an entirely diffrenet one")
    local how = (#plan.legs > 1) and ("the %s to %s, change there%s"):format(CC.lines[first.line].name, CC.stations[first.to].name,
        #plan.legs > 2 and (" (%d changes)"):format(#plan.legs - 1) or "") or ("the %s"):format(CC.lines[first.line].name)
    notify(playerId, "info", w < 1.0 and ("NCART to %s: %s -- all aboard"):format(CC.stations[to].name, how) or
        ("NCART to %s: %s -- your train comes in %d s. Stay at the station."):format(CC.stations[to].name, how, math.ceil(w)), 6000)
    CreateThread(function()                                   -- r42: an error in it must not keep the rider in the train for good
        local okR, err = pcall(run, j)
        if okR or j.ended then return end
        clog("journey #%d: ERROR in player %d's journey: %s", j.id, j.player, tostring(err))
        if not j.inTrain then over(j, "an error here") return end
        legEnd(j, j.legs[j.legIndex or 1], "an error here", true, function() over(j, "an error here") end)
    end)
    return true
end
CrystalPalace.cityBoard = board

RegisterNetEvent("crystal_palace:city:board", function(msg)
    local id = tonumber(source)
    if not id then return end
    if type(msg) ~= "table" or (type(msg.to) ~= "string" and type(msg.to) ~= "number") or #tostring(msg.to) > 40
        or (msg.from ~= nil and type(msg.from) ~= "string") then
        clog("player %d sent a malformed journey request: dropped", id)
        return
    end
    board(id, msg.to, msg.from, "the destinations list")
end)

local function journeyOf(id, msg, what)
    local j = id and journeys[id]
    if type(msg) ~= "table" or not j or tonumber(msg.id) ~= j.id then
        clog("player %d sent a stray city %s (%s): dropped", id or -1, what, type(msg) == "table" and tostring(msg.id) or type(msg))
        return nil
    end
    return j
end

RegisterNetEvent("crystal_palace:city:view", function(msg)
    local id = tonumber(source)
    local j = journeyOf(id, msg, "view answer")
    if not j or not j.inTrain or j.ack ~= nil then return end
    j.ack = msg.ok == true
    j.ackWhy = type(msg.why) == "string" and msg.why:sub(1, 160) or nil
    j.ackBody = (msg.body == "client") and "client" or "server"
end)

RegisterNetEvent("crystal_palace:city:body", function(msg)
    local id = tonumber(source)
    local j = journeyOf(id, msg, "word on the body")
    if not j or not j.inTrain or j.legEnding then return end
    if msg.mode == "server" then
        bodyToServer(j, "its game says: " .. (type(msg.why) == "string" and msg.why:sub(1, 160) or "?"), true)
    end
end)

RegisterNetEvent("crystal_palace:city:skip", function(msg)
    local id = tonumber(source)
    local j = journeyOf(id, msg, "skip")
    if not j or not j.inTrain or j.legEnding or j.legOutcome then return end
    stats.skipped = stats.skipped + 1
    local g = j.legs[j.legIndex]
    clog("journey #%d: player %d skips to %s (%s)", j.id, id, CC.stations[g.to].name, g.to)
    j.legOutcome = "skipped to the stop"
end)

RegisterNetEvent("crystal_palace:city:lost", function(msg)
    local id = tonumber(source)
    local j = journeyOf(id, msg, "lost view")
    if not j or not j.inTrain or j.legEnding or j.legOutcome then return end
    stats.lost = stats.lost + 1
    local why = type(msg.why) == "string" and msg.why:sub(1, 160) or "?"
    clog("journey #%d: player %d's game lost its view in the train (%s)", j.id, id, why)
    j.legOutcome = "the view was lost: " .. why
end)

RegisterNetEvent("crystal_palace:city:cancel", function(msg)
    local id = tonumber(source)
    local j = journeyOf(id, msg, "cancel")
    if not j or j.inTrain then return end
    stats.cancelled = stats.cancelled + 1
    over(j, "cancelled by the player")
end)

--- r42: a question to open77_ncart (its exports): what it answers, or nil and why
local function askOther(name, ...)
    local args = table.pack(...)
    local ok, a = pcall(function()
        if type(Open77.exports) == "table" and type(Open77.exports.callSync) == "function" then
            return Open77.exports.callSync(OTHER, name, table.unpack(args, 1, args.n))
        end
        local e = exports[OTHER]
        return e[name](e, table.unpack(args, 1, args.n))
    end)
    if not ok then once("ask:" .. name, "%s does not answer %s: %s", OTHER, name, tostring(a)) return nil, a end
    return a
end

RegisterCommand(ccfg.command or "citycart", function(src, args)
    local id = tonumber(src)
    if not id or id == 0 then
        clog("/%s is for players in a station; the console has /cp_city", ccfg.command or "citycart")
        return
    end
    local want = table.concat(type(args) == "table" and args or {}, " ")
    if otherRuns() then                                      -- r42: open77_ncart's stations, open77_ncart's journeys (the server gives a
        askOther("command", id, want)                        -- command two resources have to the first by name: this one)
        return
    end
    if want == "" then
        local pos = Open77.players.position(id)
        local here = pos and CC.stationAt(pos.x, pos.y, pos.z)
        local names = {}
        for _, sid in ipairs(CC.stationOrder) do names[#names + 1] = sid:sub(2) .. " " .. CC.stations[sid].name end
        notify(id, "info", ("NCART%s: /%s <station>  --  %s"):format(here and (" at " .. CC.stations[here].name) or "",
            ccfg.command or "citycart", table.concat(names, ", ")), 12000)
        return
    end
    board(id, want, nil, "/" .. (ccfg.command or "citycart"))
end, false)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    local j = id and journeys[id]
    if j then
        stats.left = stats.left + 1
        over(j, "player dropped")
    end
    if id then lastJourney[id] = nil end
end)

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    for _, j in pairs(journeys) do
        if j.inTrain and not j.ended then
            local g = j.legs[j.legIndex]
            local notes = solidBody(j)
            for _, n in ipairs(unholdBody(j)) do notes[#notes + 1] = n end
            shield(j, false)
            local a = CC.stations[g.to].exit or CC.stations[g.to].arrival   -- r36: outside the gates, as setDown
            local okC, pending, why = pcall(Open77.players.teleport, j.player, { x = a[1], y = a[2], z = a[3] },
                { heading = a[4], fade = true, timeoutMs = 12000 })
            clog("journey #%d: the resource stops during player %d's ride: seen, solid and free again%s; moved to %s: %s",
                j.id, j.player, #notes > 0 and (" (" .. table.concat(notes, "; ") .. ")") or "", CC.stations[g.to].name,
                (okC and pending) and "asked" or ("REFUSED: " .. tostring(okC and why or pending)))
        end
    end
end)

--- r33: the server's palace ride code asks: is this player on a city journey (in a train)?
function CrystalPalace.cityAway(playerId)
    local j = journeys[tonumber(playerId) or -1]
    if j ~= nil and j.inTrain == true then return true end
    return otherRuns() and askOther("away", tonumber(playerId)) == true      -- r42: open77_ncart's riders
end

function CrystalPalace.cityStatus()
    local T = wallT()
    local parts = {}
    for _, lid in ipairs(CC.order) do
        local tr = CC.trainAt(lid, T)
        parts[#parts + 1] = ("%s %s %s"):format(lid, tr.state == "dwell" and "at" or "to", CC.stations[tr.station].name)
    end
    local n = 0
    for _ in pairs(journeys) do n = n + 1 end
    return ("city NCART %s: %d lines (%s); %d journey(s) now; asked %d, refused %d (%d full), started %d, legs %d, arrived %d, "
        .. "changes %d, cancelled %d, skipped %d, lost %d, failed %d; bodies: %d by their games, %d taken over, %d given; "
        .. "%d seat(s) taken"):format(VERSION, #CC.order, table.concat(parts, ", "), n, stats.asked, stats.refused,
        stats.full, stats.started, stats.legs, stats.arrived, stats.changes, stats.cancelled, stats.skipped, stats.lost,
        stats.failed, stats.bodyClient, stats.bodyTaken, stats.bodyGiven, seatsTaken())
end

RegisterCommand("cp_city", function(src)
    if tonumber(src) and tonumber(src) ~= 0 then return end
    clog("%s", CrystalPalace.cityStatus())
    for _, j in pairs(journeys) do
        local g = j.legs[j.legIndex or 1]
        clog("  journey #%d: player %d, %s -> %s, leg %d/%d (%s)%s", j.id, j.player, CC.stations[j.from].name,
            CC.stations[j.to].name, j.legIndex or 1, #j.legs, legText(g), j.inTrain and ", in the train" or ", waiting")
    end
    for _, f in ipairs(finished) do
        clog("  done #%d: player %d, %s -> %s, %s (%.0f s, %d legs)", f.id, f.player, f.from, f.to, f.outcome, f.seconds, f.legs)
    end
end, true)

if not CC.ok then
    clog("%s: no city data in this build (shared/citycart_data.lua)", VERSION)
else
    local T = wallT()
    local parts = {}
    for _, lid in ipairs(CC.order) do
        local ln = CC.lines[lid]
        parts[#parts + 1] = ("%s %s (%s, %.1f km, %d stops, every %.0f s)"):format(lid, ln.name, ln.kind, ln.L / 1000, #ln.stops,
            ln.period)
    end
    clog("%s: %d stations, %d lines: %s; the trains on %s; seats %d a train; the body moved by %s", VERSION,
        #CC.stationOrder, #CC.order, table.concat(parts, "; "), (Open77.time and Open77.time.unix) and "the server's wall clock"
        or "os.time()", CC.SEATS_TRAIN, BODY_MODE == "client" and "the rider's game" or "this server")
    if T then clog("trains now: %s", CrystalPalace.cityStatus()) end
    toldOn = CrystalPalace.cityOn()
    if not toldOn then clog("%s", otherRuns() and "open77_ncart runs the city's NCART on this server: this copy stands back" or "switched off (config city.enabled)") end
end
