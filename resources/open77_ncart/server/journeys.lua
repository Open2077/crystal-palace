-- open77_ncart (server): NCART in Night City -- the game's own NCART network made one system every player shares.
--
-- Six lines on the city's own rails, one train each, on this server's clock (shared/timetable.lua): every game draws
-- the same trains in the same places from it. A player in a station's hall (or on its platform) picks a stop (E there:
-- client/trains.lua, or /ncart <station>) and this server
--   * plans the journey: the next train of a line from that station to the stop -- or, to a station on another line, the
--     legs and the changes between them (at the stations two lines share), the earliest arrival (CC.journey);
--   * keeps a seat in each train of it (two cars of 28 a train: a full train is refused, "wait for the next one");
--   * when the train stands at the station, puts the rider in it: the body out of the others' sight, non-solid, held,
--     moved with the car by the rider's own game every frame (watched every second: a body left WATCH_M from the car
--     WATCH_MISSES times in a row and this server moves it every HOP_MS), fall damage off;
--   * when it stands at the stop: sets the rider down at that station's exit, 3.5 m on from the game's own arrival marker,
--     outside the gates (the rider can always walk out), seen, solid and free again; a change waits there for the next
--     leg's train;
--   * E twice in the train: skips to the leg's stop. A rider who leaves the station before the train comes, or the
--     server, ends the journey. Every step is logged; ncart_status on the console lists the trains and the riders.
local VERSION = "1.2.0"
local ccfg = Ncart.config or {}
local log, notify, fmtPos = Ncart.log, Ncart.notify, Ncart.fmtPos
local CC = Ncart.city
local D = Ncart.data

local journeys = {}         -- playerId -> journey
local finished = {}         -- the last 20 journeys
local seatBook = {}         -- lineId -> { { u, slot, T0, T1, player, jid } }
local lastJourney = {}      -- playerId -> GetGameTimer() at its last end
local nextId = 1
local stats = { asked = 0, refused = 0, started = 0, legs = 0, arrived = 0, changes = 0, cancelled = 0, skipped = 0,
                lost = 0, left = 0, failed = 0, hops = 0, hopFails = 0, bodyClient = 0, bodyTaken = 0, bodyGiven = 0,
                noView = 0, full = 0, stood = 0, posed = 0, poseFails = 0, errors = 0 }
local HOP_MS = math.max(500, math.floor(tonumber(ccfg.hopMs) or 1000))
local ACK_MS = math.max(1000, math.floor(tonumber(ccfg.ackMs) or 10000))
-- 1.1.6: a rider whose game has not answered is seated no later than this long before the train leaves -- every game
-- that draws the train makes the rider's seated body while it stands: a game moving its own rider with a running train
-- holds new bodies back (2026-12-09: three riders seated 10 s in were never drawn on a game whose rider was up) -- and
-- no sooner than ACK_MIN_MS
local SEAT_LEAD_S = tonumber(ccfg.seatLeadS) or 5.0
local ACK_MIN_MS = 1500
local LEAD_S = tonumber(ccfg.leadS) or 0.5
local HOP_UP = 0.01
local HOP_STILL_M = 1.5
local RELEASE_MS = math.max(200, math.floor(tonumber(ccfg.releaseMs) or 800))
local BODY_MODE = (ccfg.body == "server") and "server" or "client"
local WATCH_MS = 1000
local WATCH_M = math.max(10.0, tonumber(ccfg.watchM) or 60.0)
local WATCH_MISSES = math.max(2, math.floor(tonumber(ccfg.watchMisses) or 3))
local ARRIVE_S = 2.0                     -- a leg ends this long after its train stands at the stop (the doors open)
local LEAVE_M = tonumber(ccfg.leaveM) or 70.0   -- a rider waiting for a train this far from the station: the journey ends
local WAIT_MAX_S = tonumber(ccfg.waitMaxS) or 1500.0
local SEATS = type(ccfg.seats) == "table" and ccfg.seats or {}
local SEATED = SEATS.animate ~= false
local WALK_ON = not (type(ccfg.walk) == "table" and ccfg.walk.enabled == false)   -- 1.1.5: riders may stand up (G)
local seatTune = { x = tonumber(SEATS.x) or CC.SEAT_POSE.x, z = tonumber(SEATS.z) or CC.SEAT_POSE.z,
                   yaw = tonumber(SEATS.yaw) or CC.SEAT_POSE.yaw }
local noteOnce = {}

local function clog(fmt, ...) log(fmt, ...) end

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
    -- (Open77 runs scripts without the os library: the server's own timer then, from the data's epoch)
    once("noclock", "this server has no Open77.time.unix: the trains run on the server's timer (the games may disagree)")
    return GetGameTimer() / 1000.0, false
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

-- ------------------------------------------------------------------ the body
local function call(name, fn, ...)
    if type(fn) ~= "function" then return false, "this server has no " .. name end
    local okCall, res, why = pcall(fn, ...)
    if not okCall then return false, name .. " raised " .. tostring(res) end
    if res == false or res == nil then return false, name .. ": " .. tostring(why) end
    return true
end

local function holdBody(j, hide)
    local P, notes = Open77.players, {}
    local ok, why
    if hide ~= false then
        ok, why = call("players.setVisible", P.setVisible, j.player, false)
        j.hidden = ok
        if not ok then notes[#notes + 1] = "not hidden (" .. why .. ")" end
    end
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

-- ------------------------------------------------------------------ the seat
--- the rider's pose for the others now: in their seat, or -- 1.2.0, "all passener clients sitting down and standing in ncart
--- while it is moving" -- standing where they stopped in the car
local function poseOf(j)
    if j.standing and j.spot then
        return SEATS.standProfile or "wait", { x = j.spot.x, y = j.spot.y, z = seatTune.z }, j.spot.yaw
    end
    local q = CC.seatPose(j.seat, seatTune)
    return SEATS.profile or "chair", { x = q.x, y = q.y, z = q.z }, q.yaw
end

--- the rider in the car on every game: an Open77 framed placement in their car's frame (CC.frameName: every game
--- publishes it as it draws the train). True, or false and why when this server cannot (an Open77 without frames: the
--- rider is then hidden from the others for the ride, as in 1.0)
local function seatOn(j, g)
    if not SEATED then return false, "config seats.animate is off" end
    local A = type(Open77) == "table" and Open77.animations or nil
    if type(A) ~= "table" or type(A.playAt) ~= "function" then return false, "no Open77.animations.playAt on this server" end
    local up = j.standing == true and j.spot ~= nil
    local profile, at, yaw = poseOf(j)
    local opts = { frame = CC.frameName(g.line, j.seat.u) }
    if not up and type(SEATS.clip) == "string" and SEATS.clip ~= "" then opts.clip = SEATS.clip end
    local okC, state, why = pcall(A.playAt, j.player, profile, at, yaw, opts)
    if not okC then return false, "playAt raised " .. tostring(state) end
    if type(state) ~= "table" or not state.playbackId then
        -- an Open77 that predates frames names the option it does not know
        if why == "invalid_options" then return false, "this server's Open77 has no framed placements (invalid_options)" end
        return false, tostring(why)
    end
    j.seatAnim, j.seatFrame, j.seatPose = state.playbackId, opts.frame, { x = at.x, y = at.y, z = at.z, yaw = yaw, standing = up }
    return true
end

--- the rider out of their seat (the leg's end, the journey's end, a re-seat)
local function seatOff(j, why)
    local id = j.seatAnim
    if not id then return end
    j.seatAnim = nil
    local A = type(Open77) == "table" and Open77.animations or nil
    if type(A) ~= "table" or type(A.stopAt) ~= "function" then return end
    local okC, ok, err = pcall(A.stopAt, id)
    if not okC or not ok then
        clog("journey #%d: player %d's seat not let go (%s): %s", j.id, j.player, tostring(why), tostring(okC and err or ok))
    end
end

--- others in this rider's train now (their games hold new bodies back while it runs)
local function ridersAlong(j, g)
    for _, o in pairs(journeys) do
        if o ~= j and o.inTrain and not o.legEnding and o.rideLeg and o.rideLeg.line == g.line then return true end
    end
    return false
end

--- 1.2.0: a pose that is not the one shown (stood up, sat down, walked elsewhere): shown while the train stands (with at least
--- STILL_LEFT_S left there: a new pose is a new body on every other game, and a game moving its own rider with a running train
--- holds new bodies back) or at once when nobody else rides in it
local STILL_LEFT_S = 2.0
local function poseStep(j, g, T)
    if not j.seatAnim or not j.poseNew then return end
    if ridersAlong(j, g) then
        local tr = CC.trainAt(g.line, T)
        if tr.state ~= "dwell" or tr.left < STILL_LEFT_S then return end
    end
    j.poseNew = nil
    seatOff(j, "a new pose")
    local ok, why = seatOn(j, g)
    if ok then
        stats.posed = stats.posed + 1
        clog("journey #%d: player %d is seen %s in %s", j.id, j.player, j.seatPose.standing and
            ("standing at %.1f %.1f, turned %.0f"):format(j.seatPose.x, j.seatPose.y, j.seatPose.yaw) or "in their seat", j.seatFrame)
    else
        stats.poseFails = stats.poseFails + 1
        clog("journey #%d: player %d's new pose refused (%s): hidden from the others", j.id, j.player, tostring(why))
        j.hidden = call("players.setVisible", Open77.players.setVisible, j.player, false)
    end
    TriggerClientEvent("open77_ncart:seat", j.player, { id = j.id, ok = ok, again = true, anim = j.seatAnim,
                                                        standing = ok and j.seatPose.standing or nil, why = not ok and tostring(why) or nil })
end

local function shield(j, on)
    if on then
        -- a change of trains: fall damage may still be off from the last leg (its set-down's landing still watched when
        -- the next train comes): it is still this journey's to give back, not "already off" by another's choice
        if j.shield then return true end
        j.shield = Ncart.fallShield and Ncart.fallShield(j.player, true) or false
        return j.shield
    end
    if not j.shield then return false end
    j.shield = false
    if Ncart.fallShield then Ncart.fallShield(j.player, false) end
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
        TriggerClientEvent("open77_ncart:body", j.player, { id = j.id, mode = "server", why = why })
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
    seatOff(j, outcome)
    seatsBack(j)
    if journeys[j.player] == j then journeys[j.player] = nil end
    j.ended = true
    if j.shield then                       -- fall damage back (after a landing still watched)
        CreateThread(function()
            local w0 = GetGameTimer()
            while Ncart.landingOf and Ncart.landingOf(j.player) and GetGameTimer() - w0 < 20000 do Wait(500) end
            if Open77.players.get(j.player) then shield(j, false) end
        end)
    end
    lastJourney[j.player] = GetGameTimer()
    record(j, outcome)
    TriggerClientEvent("open77_ncart:journey", j.player, { op = "end", id = j.id, why = outcome })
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

--- the rider set down at the leg's stop, the landing watched: outside its gates (st.exit: 3.5 m on from the game's own
--- arrival marker, past the gates, on the street's floor) when the station has one. The game's marker is in the gates'
--- row, facing them: a rider set down there would stand behind gates that never open in multiplayer.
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
        local okT, refused = Ncart.travel(j.player, dest, "city journey #" .. j.id .. " " .. why, function(placed, reason)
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

--- 1.2.0: a journey's own thread. An error in it must not keep the rider in the train for good: it is logged, and rescue()
--- is their way out
local function guarded(j, what, fn, rescue)
    CreateThread(function()
        local ok, err = pcall(fn)
        if ok then return end
        stats.errors = stats.errors + 1
        clog("journey #%d: ERROR in player %d's %s: %s", j.id, j.player, what, tostring(err))
        if j.ended then return end
        ok, err = pcall(rescue)
        if not ok then clog("journey #%d: ERROR as player %d was let go: %s", j.id, j.player, tostring(err)) end
    end)
end
--- the last way out, when a leg's end fails itself: the body let go, and put at the stop by Open77's own move
local function rescue(j, g)
    solidBody(j)
    unholdBody(j)
    shield(j, false)
    local st = CC.stations[g.to]
    local a = st.exit or st.arrival
    if Open77.players.get(j.player) then
        pcall(Open77.players.teleport, j.player, { x = a[1], y = a[2], z = a[3] }, { heading = a[4], fade = true, timeoutMs = 12000 })
    end
    over(j, "an error here")
end

--- one leg's end: the view let go under a fade, the body set down at the stop, seen, solid and free
local function legEnd(j, g, outcome, place, after)
    if j.legEnding then return end
    j.legEnding = true
    j.standing, j.spot, j.poseNew = nil, nil, nil    -- 1.1.5: a rider up at the stop gets off as one seated would
    guarded(j, "way out", function()
        local t0 = GetGameTimer()
        while j.hopBusy and GetGameTimer() - t0 < 4000 do Wait(50) end
        -- out of the seat as the doors open, and out of the others' sight until the set-down (as a 1.0 rider was all ride)
        if j.seatAnim then
            seatOff(j, outcome)
            if not j.hidden then
                local okH = call("players.setVisible", Open77.players.setVisible, j.player, false)
                j.hidden = okH
            end
        end
        TriggerClientEvent("open77_ncart:release", j.player, { id = j.id, leg = j.legIndex, why = outcome,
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
                while Ncart.landingOf and Ncart.landingOf(j.player) and GetGameTimer() - w0 < 20000 do Wait(500) end
                if not j.inTrain and Open77.players.get(j.player) then shield(j, false) end
            end)
            if after then after(placed) end
        end
        if place and Open77.players.get(j.player) then
            setDown(j, g, outcome, finish)
        else
            finish(nil)
        end
    end, function() rescue(j, g) end)
end

--- how long the server waits for the rider's game before seating them anyway (ACK_MIN_MS .. ACK_MS): ACK_MS, ended
--- SEAT_LEAD_S before the train leaves the station (g.Td) when that comes first
local function ackWaitMs(g, T)
    local ms = ACK_MS
    if type(g.Td) == "number" and type(T) == "number" then ms = math.min(ms, math.floor((g.Td - SEAT_LEAD_S - T) * 1000)) end
    return math.max(ACK_MIN_MS, ms)
end
Ncart.ackWaitMs = ackWaitMs

--- 1.2.0: what Open77 says of a player it will know again in a moment (their game's next word on their place)
local SOON = { player_unavailable = true, player_not_ready = true, position_unavailable = true }

--- the leg's ride: the train stands at the boarding station: in, the game's word on its view, the body with the car
local function legRide(j, g)
    stats.legs = stats.legs + 1
    j.inTrain = true
    j.legOutcome = nil
    j.rideLeg = g
    -- seated in the car on every game; only when that cannot be, hidden from the others (as in 1.0). 1.1.3: seated only
    -- once the rider's own game has put the body on the car's deck and its view in the car (or has not answered): seated
    -- first, that game began the seated pose on a stand-in body in the station's hall and lost it as the body went onto
    -- the train (2026-12-09: "the proxy has stopped following the player", the view refused, the rider carried along
    -- unseen). Hidden from the others until then.
    local notes = holdBody(j, true)
    if not shield(j, true) then notes[#notes + 1] = "fall damage left on" end
    if #notes > 0 then clog("journey #%d: player %d's body: %s", j.id, j.player, table.concat(notes, "; ")) end
    j.ack, j.ackWhy, j.ackBody = nil, nil, nil
    local passed = {}
    for _, sid in ipairs(g.passed or {}) do passed[#passed + 1] = CC.stations[sid].name end
    TriggerClientEvent("open77_ncart:ride", j.player, {
        op = "start", id = j.id, leg = j.legIndex, legs = #j.legs, line = g.line, from = g.from, to = g.to,
        fromName = CC.stations[g.from].name, toName = CC.stations[g.to].name, final = CC.stations[j.to].name,
        Tb = g.Tb, Ta = g.Ta, unit = j.seat.u, seat = { u = j.seat.u, slot = j.seat.slot, side = j.seat.side, j = j.seat.j },
        passed = passed, body = BODY_MODE, seated = SEATED or nil, showSelf = SEATS.showSelf ~= false })
    local t0 = GetGameTimer()
    local waitMs = ackWaitMs(g, wallT())
    while journeys[j.player] == j and j.ack == nil and GetGameTimer() - t0 < waitMs do Wait(100) end
    if journeys[j.player] ~= j or j.ended then return end
    local seated, seatWhy = seatOn(j, g)
    local tSeat = GetGameTimer()
    while not seated and SOON[seatWhy] and GetGameTimer() - tSeat < 4000 and journeys[j.player] == j and not j.ended do
        Wait(200)
        seated, seatWhy = seatOn(j, g)
    end
    if journeys[j.player] ~= j or j.ended then return end
    if seated then
        local okV, whyV = call("players.setVisible", Open77.players.setVisible, j.player, true)
        if okV then j.hidden = false
        else clog("journey #%d: player %d seated but still hidden from the others (%s)", j.id, j.player, tostring(whyV)) end
    elseif SEATED then
        once("noseat:" .. tostring(seatWhy), "riders are not seen seated: %s -- hidden for the ride instead", tostring(seatWhy))
    end
    TriggerClientEvent("open77_ncart:seat", j.player, { id = j.id, ok = seated, anim = j.seatAnim,
                                                        why = not seated and tostring(seatWhy) or nil })
    if j.ack ~= true then
        stats.noView = stats.noView + 1
        j.body = "server"
        clog("journey #%d: player %d's game cannot ride in the train (%s): the body is moved along by this server, %s",
            j.id, j.player, j.ack == false and tostring(j.ackWhy) or ("no answer in " .. waitMs .. " ms"
            .. (waitMs < ACK_MS and ", the train leaving" or "")),
            j.seatAnim and "seated for the others" or "unseen")
    else
        j.body = (j.ackBody == "client" and BODY_MODE == "client") and "client" or "server"
        if j.body == "client" then stats.bodyClient = stats.bodyClient + 1 end
        clog("journey #%d: player %d rides %s (seat %d, car %d; %s); the body moved by %s", j.id, j.player, legText(g),
            j.seat.slot, j.seat.u + 1, j.seatAnim and ("seated for everyone in " .. tostring(j.seatFrame)) or "hidden",
            j.body == "client" and ("its game, every frame (watched every %d ms: %.0f m from the "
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
        -- the stations on the way (the game says them too: client/trains.lua)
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
        if j.poseNew then poseStep(j, g, T) end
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
            TriggerClientEvent("open77_ncart:journey", j.player, { op = "change", id = j.id, leg = i + 1, line = n.line,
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
            TriggerClientEvent("open77_ncart:refused", playerId, { why = why })
            notify(playerId, "warning", "NCART: " .. why, 5000)
        end
        return false, why
    end
    if not CC.ok then return refuse("NCART Night City is not in this build") end
    if ccfg.enabled == false then return refuse("NCART Night City is switched off on this server") end
    if not playerId or playerId == 0 then return refuse("in game only") end
    if journeys[playerId] then return refuse("already on a journey (#" .. journeys[playerId].id .. ")") end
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
    TriggerClientEvent("open77_ncart:journey", playerId, { op = "start", id = j.id, from = from, to = to, legs = legs,
                                                                   seconds = plan.seconds })
    local first = plan.legs[1]
    local w = first.Tb - T
    -- the notification names the stop chosen, not the first train's stop (on a journey with a change, that is the
    -- station it changes at)
    local how = (#plan.legs > 1) and ("the %s to %s, change there%s"):format(CC.lines[first.line].name, CC.stations[first.to].name,
        #plan.legs > 2 and (" (%d changes)"):format(#plan.legs - 1) or "") or ("the %s"):format(CC.lines[first.line].name)
    notify(playerId, "info", w < 1.0 and ("NCART to %s: %s -- all aboard"):format(CC.stations[to].name, how) or
        ("NCART to %s: %s -- your train comes in %d s. Stay at the station."):format(CC.stations[to].name, how, math.ceil(w)), 6000)
    guarded(j, "journey", function() run(j) end, function()
        if not j.inTrain then over(j, "an error here") return end
        legEnd(j, j.rideLeg, "an error here", true, function() over(j, "an error here") end)
    end)
    return true
end
Ncart.board = board

RegisterNetEvent("open77_ncart:board", function(msg)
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

RegisterNetEvent("open77_ncart:view", function(msg)
    local id = tonumber(source)
    local j = journeyOf(id, msg, "view answer")
    if not j or not j.inTrain or j.ack ~= nil then return end
    j.ack = msg.ok == true
    j.ackWhy = type(msg.why) == "string" and msg.why:sub(1, 160) or nil
    j.ackBody = (msg.body == "client") and "client" or "server"
end)

RegisterNetEvent("open77_ncart:body", function(msg)
    local id = tonumber(source)
    local j = journeyOf(id, msg, "word on the body")
    if not j or not j.inTrain or j.legEnding then return end
    if msg.mode == "server" then
        bodyToServer(j, "its game says: " .. (type(msg.why) == "string" and msg.why:sub(1, 160) or "?"), true)
    end
end)

-- 1.1.5: a rider stands up in the train (G) to walk in the car, or sits down again. 1.2.0: where they stop (x, y in the car's
-- frame, yaw) is where the others see them stand -- from the train's next stop (at once when nobody else rides in it: see
-- poseStep); until then the others go on seeing the pose they saw.
RegisterNetEvent("open77_ncart:stand", function(msg)
    local id = tonumber(source)
    local j = journeyOf(id, msg, "stand")
    if not j or not j.inTrain or j.legEnding or j.legOutcome then return end
    local up = type(msg) == "table" and msg.up == true
    if up and not WALK_ON then
        clog("journey #%d: player %d may not stand up (config walk.enabled = false)", j.id, id)
        return
    end
    local was = j.standing == true
    if up then
        local x, y, yaw = tonumber(msg.x), tonumber(msg.y), tonumber(msg.yaw)
        if not (x and y and yaw and x == x and y == y and yaw == yaw and math.abs(yaw) < 1e4) then return end
        local cx, cy = CC.walkClamp(math.max(-3.0, math.min(3.0, x)), math.max(-11.0, math.min(11.0, y)))
        j.spot = { x = cx, y = cy, yaw = ((yaw + 180.0) % 360.0) - 180.0 }
    elseif not was then
        return
    end
    j.standing = up
    j.poseNew = true
    if up == was then return end
    if up then stats.stood = stats.stood + 1 end
    clog("journey #%d: player %d %s (seat %d, car %d; %s)", j.id, id, up and ("stands up in the train at %.1f %.1f"):format(j.spot.x,
        j.spot.y) or "sits down again", j.seat.slot, j.seat.u + 1, not j.seatAnim and "unseen by the others"
        or (j.rideLeg and ridersAlong(j, j.rideLeg)) and "the others see it at the next stop" or "seen at once")
end)

RegisterNetEvent("open77_ncart:skip", function(msg)
    local id = tonumber(source)
    local j = journeyOf(id, msg, "skip")
    if not j or not j.inTrain or j.legEnding or j.legOutcome then return end
    stats.skipped = stats.skipped + 1
    local g = j.legs[j.legIndex]
    clog("journey #%d: player %d skips to %s (%s)", j.id, id, CC.stations[g.to].name, g.to)
    j.legOutcome = "skipped to the stop"
end)

RegisterNetEvent("open77_ncart:lost", function(msg)
    local id = tonumber(source)
    local j = journeyOf(id, msg, "lost view")
    if not j or not j.inTrain or j.legEnding or j.legOutcome then return end
    stats.lost = stats.lost + 1
    local why = type(msg.why) == "string" and msg.why:sub(1, 160) or "?"
    clog("journey #%d: player %d's game lost its view in the train (%s)", j.id, id, why)
    j.legOutcome = "the view was lost: " .. why
end)

RegisterNetEvent("open77_ncart:cancel", function(msg)
    local id = tonumber(source)
    local j = journeyOf(id, msg, "cancel")
    if not j or j.inTrain then return end
    stats.cancelled = stats.cancelled + 1
    over(j, "cancelled by the player")
end)

--- /ncart: the stations' codes; /ncart <station>: a journey from where the player is (also the export "command": a server
--- whose other resources own the command's name hands it on: exports.open77_ncart:command(player, "<station>"))
local function command(src, args)
    local id = tonumber(src)
    if not id or id == 0 then
        clog("/%s is for players in a station; the console has ncart_status", ccfg.command or "ncart")
        return
    end
    local want = table.concat(type(args) == "table" and args or {}, " ")
    if want == "" then
        local pos = Open77.players.position(id)
        local here = pos and CC.stationAt(pos.x, pos.y, pos.z)
        local names = {}
        for _, sid in ipairs(CC.stationOrder) do names[#names + 1] = sid:sub(2) .. " " .. CC.stations[sid].name end
        notify(id, "info", ("NCART%s: /%s <station>  --  %s"):format(here and (" at " .. CC.stations[here].name) or "",
            ccfg.command or "ncart", table.concat(names, ", ")), 12000)
        return
    end
    board(id, want, nil, "/" .. (ccfg.command or "ncart"))
end
RegisterCommand(ccfg.command or "ncart", command, false)
pcall(function() exports("command", function(playerId, text) command(playerId, { tostring(text or "") }) return true end) end)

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
            local a = CC.stations[g.to].exit or CC.stations[g.to].arrival   -- outside the gates, as setDown
            local okC, pending, why = pcall(Open77.players.teleport, j.player, { x = a[1], y = a[2], z = a[3] },
                { heading = a[4], fade = true, timeoutMs = 12000 })
            clog("journey #%d: the resource stops during player %d's ride: seen, solid and free again%s; moved to %s: %s",
                j.id, j.player, #notes > 0 and (" (" .. table.concat(notes, "; ") .. ")") or "", CC.stations[g.to].name,
                (okC and pending) and "asked" or ("REFUSED: " .. tostring(okC and why or pending)))
        end
    end
end)

--- is this player riding a train now (another resource may ask: a body held in a car is NCART's)
function Ncart.away(playerId)
    local j = journeys[tonumber(playerId) or -1]
    return j ~= nil and j.inTrain == true
end
pcall(function() exports("away", function(playerId) return Ncart.away(playerId) end) end)       -- (exports.open77_ncart:away(player))

function Ncart.status()
    local T = wallT()
    local parts = {}
    for _, lid in ipairs(CC.order) do
        local tr = CC.trainAt(lid, T)
        parts[#parts + 1] = ("%s %s %s"):format(lid, tr.state == "dwell" and "at" or "to", CC.stations[tr.station].name)
    end
    local n = 0
    for _ in pairs(journeys) do n = n + 1 end
    return ("NCART %s: %d lines (%s); %d journey(s) now; asked %d, refused %d (%d full), started %d, legs %d, arrived %d, "
        .. "changes %d, cancelled %d, skipped %d, lost %d, failed %d, errors %d; bodies: %d by their games, %d taken over, %d given; "
        .. "%d seat(s) taken"):format(VERSION, #CC.order, table.concat(parts, ", "), n, stats.asked, stats.refused,
        stats.full, stats.started, stats.legs, stats.arrived, stats.changes, stats.cancelled, stats.skipped, stats.lost,
        stats.failed, stats.errors, stats.bodyClient, stats.bodyTaken, stats.bodyGiven, seatsTaken())
end

RegisterCommand("ncart_status", function(src)
    if tonumber(src) and tonumber(src) ~= 0 then return end
    clog("%s", Ncart.status())
    for _, j in pairs(journeys) do
        local g = j.legs[j.legIndex or 1]
        clog("  journey #%d: player %d, %s -> %s, leg %d/%d (%s)%s", j.id, j.player, CC.stations[j.from].name,
            CC.stations[j.to].name, j.legIndex or 1, #j.legs, legText(g), not j.inTrain and ", waiting" or
            (j.seatAnim and (", in the train, seated in " .. tostring(j.seatFrame)) or ", in the train"))
    end
    for _, f in ipairs(finished) do
        clog("  done #%d: player %d, %s -> %s, %s (%.0f s, %d legs)", f.id, f.player, f.from, f.to, f.outcome, f.seconds, f.legs)
    end
end, true)

--- ncart_board <playerId> <station> on the console: a journey for that player from the station they are at -- an admin's
--- help, and the way a test seats the server's fake players (phantoms) in a train; refused exactly like a player's own
RegisterCommand("ncart_board", function(src, args)
    if tonumber(src) and tonumber(src) ~= 0 then return end
    args = type(args) == "table" and args or {}
    local id = tonumber(args[1])
    local want = table.concat(args, " ", 2)
    if not id or want == "" then
        clog("ncart_board <playerId> <station>: a journey for that player from the station they are at")
        return
    end
    local ok, why = board(id, want, nil, "ncart_board")
    clog("ncart_board: player %d to %s: %s", id, want, ok and "the journey starts" or ("refused: " .. tostring(why)))
end, true)

--- 1.1.7: ncart_soundcheck <playerId> on the console: that player's game plays every sound NCART can use in turn, each
--- numbered on their screen (client/trains.lua's sound check; /ncart_sounds in the game does the same)
RegisterCommand("ncart_soundcheck", function(src, args)
    if tonumber(src) and tonumber(src) ~= 0 then return end
    local id = tonumber(type(args) == "table" and args[1] or nil)
    if not id or not Open77.players.get(id) then
        clog("ncart_soundcheck <playerId>: that player's game plays every NCART sound in turn (a sound check)")
        return
    end
    TriggerClientEvent("open77_ncart:soundcheck", id, {})
    clog("ncart_soundcheck: player %d's game plays every NCART sound in turn", id)
end, true)

--- ncart_seat [x z yaw] on the console: where a rider sits in their seat (from the aisle's middle, over the car's floor, the
--- turn to the aisle; config.seats), tuned live -- every rider in a train is seated again on the new pose at once
RegisterCommand("ncart_seat", function(src, args)
    if tonumber(src) and tonumber(src) ~= 0 then return end
    args = type(args) == "table" and args or {}
    local x, z, yaw = tonumber(args[1]), tonumber(args[2]), tonumber(args[3])
    if x and math.abs(x) <= 3.0 then seatTune.x = x end
    if z and math.abs(z) <= 1.5 then seatTune.z = z end
    if yaw and math.abs(yaw) <= 360.0 then seatTune.yaw = yaw end
    local n, failed = 0, 0
    for _, j in pairs(journeys) do
        if j.inTrain and j.seatAnim and j.rideLeg and not j.legEnding then
            seatOff(j, "seated again")
            if seatOn(j, j.rideLeg) then n = n + 1 else failed = failed + 1 end
        end
    end
    clog("seats: %.2f m from the aisle's middle, %.2f m over the floor, turned %.0f degrees to the aisle%s; %d rider(s) "
        .. "seated again%s", seatTune.x, seatTune.z, seatTune.yaw, SEATED and "" or " (config seats.animate is off)", n,
        failed > 0 and (", " .. failed .. " could not be") or "")
end, true)

if not CC.ok then
    clog("NCART %s: no network data in this build (shared/network.lua)", VERSION)
else
    local T = wallT()
    local parts = {}
    for _, lid in ipairs(CC.order) do
        local ln = CC.lines[lid]
        parts[#parts + 1] = ("%s %s (%s, %.1f km, %d stops, every %.0f s)"):format(lid, ln.name, ln.kind, ln.L / 1000, #ln.stops,
            ln.period)
    end
    clog("NCART %s: %d stations, %d lines: %s; the trains on %s; seats %d a train; the body moved by %s; riders %s", VERSION,
        #CC.stationOrder, #CC.order, table.concat(parts, "; "), (Open77.time and Open77.time.unix) and "the server's wall clock"
        or "the server's timer", CC.SEATS_TRAIN, BODY_MODE == "client" and "the rider's game" or "this server",
        SEATED and ("seen seated (%s, %.2f m from the aisle, %.2f m up, turned %.0f)"):format(tostring(SEATS.profile or "chair"),
            seatTune.x, seatTune.z, seatTune.yaw) or "hidden (config seats.animate is off)")
    if T then clog("trains now: %s", Ncart.status()) end
end
