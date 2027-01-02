-- Crystal Palace (server): the rocket ride between NCX Spaceport and the Sky Port (r42).
--
-- The owner (2026-12-28): "also the crystal palace shuttle ride has many issues", "also make the rocket ride acutual rocket
-- ride please add that aswell". /shuttle (server/shuttle.lua) and the flights booked at Orbital Air's desk
-- (server/flights.lua) fly this ride: the player sits in the rocket and rides it, their own game showing it from inside
-- (client/rocket.lua) along the way that shared/rocket.lua reckons for every side. This server
--   * makes the flight: its departure on the server's clock (countdownS from now; whoever boards the same way until joinS before
--     it flies along), a seat of its 44 for each rider -- the windows first;
--   * hides the rider's body from the other games, makes it non-solid, holds it still and keeps falls from hurting; the rider's
--     game moves it with the ship; this server looks after it (watchM off the ship, watchMisses times in a row: the ride ends
--     and the rider is put where it was going);
--   * moves the rider from Night City's routing bucket to the palace's, or back, while the picture is veiled over the jump, and
--     takes hold of the body again (a change of bucket lets go of it);
--   * docked, or down on the mount: E (or standS later) stands the rider up in the aisle of the docked cabin, or sets them down in
--     NCX's terminal: seen, solid and free again. E twice in the flight skips to there.
-- A game that cannot fly (no scripted camera, no props, the palace's world package missing, no answer in ackMs) is given back at
-- once, and the flight goes the way it went until r41 (the docked cabin, its seat, the messages).
-- With Open77's framed placements (Open77.frames, our pull request #245) the riders of a flight see each other in their seats;
-- without, a rider is unseen for the ride. Everyone in Night City sees the ship lift off and come down (crystal_palace:rocket:flights;
-- client/launchpad.lua, r45).
-- A rider's body is the palace's own doing: the guards, the hotel and the left-behind watch leave it alone (CrystalPalace.rocketAway).
-- Every step is logged as "[crystal_palace] rocket: ..." with the flight's and the rider's numbers; /cp_rocket prints the state.
local VERSION = "0.45.0"
local cfg = CrystalPalace.config
local rcfg = type(cfg.rocket) == "table" and cfg.rocket or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos
local RK = CrystalPalace.rocket
local ENABLED = rcfg.enabled ~= false and RK ~= nil and RK.ok == true
local COUNT = { up = math.max(8.0, tonumber(rcfg.countdownS) or 20.0), down = math.max(8.0, tonumber(rcfg.undockS) or 16.0) }
local JOIN_S = math.max(5.0, tonumber(rcfg.joinS) or 8.0)
local ACK_MS = math.max(3000, math.floor(tonumber(rcfg.ackMs) or 15000))
local STAND_S = { up = math.max(5.0, tonumber(rcfg.standS) or 90.0), down = math.max(5.0, tonumber(rcfg.stepOutS) or 30.0) }
local WATCH_M = math.max(300.0, tonumber(rcfg.watchM) or 450.0)
local WATCH_MISSES = math.max(2, math.floor(tonumber(rcfg.watchMisses) or 5))
local RELEASE_MS = math.max(400, math.floor(tonumber(rcfg.releaseMs) or 700))
local REPOSE_MS = 12000                       -- how long the riders are put back in their seats for the others after the jump
local WORLD_BUCKET = math.floor(tonumber(type(cfg.leftBehind) == "table" and cfg.leftBehind.worldBucket or 0) or 0)

local R = { VERSION = VERSION }
CrystalPalace.rocketRide = R
local rides, flights = {}, {}                 -- playerId -> ride; key -> flight { key, dir, T0, seats = { [name] = playerId } }
local nextRide, nextFlight = 1, 1
local finished = {}
local stats = { flights = 0, riders = 0, joined = 0, flown = 0, docked = 0, landed = 0, skipped = 0, lost = 0, fellBack = 0, left = 0, failed = 0,
                refused = 0, errors = 0 }
local noteOnce = {}

local function rlog(fmt, ...) log("rocket: " .. fmt, ...) end
local function once(key, fmt, ...)
    if noteOnce[key] then return end
    noteOnce[key] = true
    rlog(fmt, ...)
end

local function wallT()
    if type(Open77) == "table" and type(Open77.time) == "table" and type(Open77.time.unix) == "function" then
        local ok, v = pcall(Open77.time.unix)
        if ok and type(v) == "number" then return v end
    end
    once("noclock", "this server has no Open77.time.unix: the flights run on os.time()")
    return os.time()
end

local function call(name, fn, ...)
    if type(fn) ~= "function" then return false, "this server has no " .. name end
    local okC, res, why = pcall(fn, ...)
    if not okC then return false, name .. " raised " .. tostring(res) end
    if res == false or res == nil then return false, name .. ": " .. tostring(why) end
    return true
end

--- does the ride fly what asks for it ("shuttle", "booked")
function R.on(what)
    return ENABLED and (what == nil or rcfg[what] ~= false)
end
--- r31's rule: a body the palace carries is left alone by its guards (server/main.lua bodyAway)
function CrystalPalace.rocketAway(playerId) return rides[tonumber(playerId) or -1] ~= nil end
function R.riding(playerId) return rides[tonumber(playerId) or -1] end

-- ------------------------------------------------------------------ the launches and landings everyone in Night City sees
-- r45: and that a ship stands on NCX's mount between them (client/launchpad.lua), unless config rocket.seen is off
local function flightsSay(to)
    local shows = ENABLED and rcfg.seen ~= false
    local list = {}
    if shows then for _, f in pairs(flights) do list[#list + 1] = { key = f.key, dir = f.dir, T0 = f.T0 } end end
    table.sort(list, function(a, b) return a.T0 < b.T0 end)
    TriggerClientEvent("crystal_palace:rocket:flights", to or -1, { list = list, now = wallT(), stands = shows })
end
RegisterNetEvent("crystal_palace:rocket:flights?", function()
    local id = tonumber(source)
    if id then flightsSay(id) end
end)

-- ------------------------------------------------------------------ a flight and its seats
local function seatFree(f)
    for _, name in ipairs(RK.SEAT_ORDER) do if not f.seats[name] then return name end end
    return nil
end
local function aboard(f)
    local n = 0
    for _ in pairs(f.seats) do n = n + 1 end
    return n
end
local function flightFor(dir)
    local now = wallT()
    local best = nil
    for _, f in pairs(flights) do
        if f.dir == dir and f.T0 - now >= JOIN_S and seatFree(f) and (not best or f.T0 < best.T0) then best = f end
    end
    if best then return best, true end
    local f = { n = nextFlight, key = ("%s-%d"):format(dir, nextFlight), dir = dir, T0 = now + COUNT[dir], seats = {}, made = GetGameTimer() }
    nextFlight = nextFlight + 1
    flights[f.key] = f
    stats.flights = stats.flights + 1
    -- the flight is over once its ship is down (or docked) and gone from the pad
    CreateThread(function()
        while flights[f.key] == f do
            Wait(2000)
            local t = wallT() - f.T0
            if aboard(f) == 0 and (t < 0 or t > RK.T1[f.dir] + 30.0) then
                flights[f.key] = nil
                flightsSay()
                rlog("flight %s is over", f.key)
            end
        end
    end)
    return f, false
end

-- ------------------------------------------------------------------ the rider's body
local function holdBody(r)
    local P, notes = Open77.players, {}
    local ok, why = call("players.setVisible", P.setVisible, r.player, false)
    r.hidden = ok or r.hidden
    if not ok then notes[#notes + 1] = "not hidden (" .. why .. ")" end
    ok, why = call("players.setGhosted", P.setGhosted, r.player, true, { autoClear = false })
    r.ghost = ok or r.ghost
    if not ok then notes[#notes + 1] = "not ghosted (" .. why .. ")" end
    ok, why = call("players.setFrozen", P.setFrozen, r.player, true)
    r.frozen = ok or r.frozen
    if not ok then notes[#notes + 1] = "not held still (" .. why .. ")" end
    return notes
end
local function solidBody(r, unseen)
    local P, notes = Open77.players, {}
    if r.hidden and not unseen then
        local ok, why = call("players.setVisible", P.setVisible, r.player, true)
        if ok then r.hidden = false else notes[#notes + 1] = "still hidden (" .. why .. ")" end
    end
    if r.ghost then
        local ok, why = call("players.setGhosted", P.setGhosted, r.player, false)
        if ok then r.ghost = false else notes[#notes + 1] = "still non-solid (" .. why .. ")" end
    end
    return notes
end
local function freeBody(r)
    local notes = solidBody(r)
    if r.frozen then
        local ok, why = call("players.setFrozen", Open77.players.setFrozen, r.player, false)
        if ok then r.frozen = false else notes[#notes + 1] = "still held (" .. why .. ")" end
    end
    return notes
end
local function shieldBack(r, now)
    if not r.shield then return end
    r.shield = false
    local function back() if Open77.players.get(r.player) and CrystalPalace.fallShield then CrystalPalace.fallShield(r.player, false) end end
    if now then back() return end
    CreateThread(function()
        local t0 = GetGameTimer()
        while CrystalPalace.landingOf and CrystalPalace.landingOf(r.player) and GetGameTimer() - t0 < 20000 do Wait(500) end
        back()
    end)
end

--- the rider seen in their seat by the others (Open77's framed placements: the cabin's own frame, which every game of the
--- flight publishes): true, or false and why
local framesOff = nil
local function poseOn(r)
    if rcfg.animate == false then return false, "config rocket.animate is off" end
    if framesOff then return false, framesOff end
    local A = type(Open77) == "table" and Open77.animations or nil
    if type(A) ~= "table" or type(A.playAt) ~= "function" then return false, "no Open77.animations.playAt on this server" end
    local _, _, x, y = RK.seat(r.seat)
    local okC, state, why = pcall(A.playAt, r.player, "chair", { x = x, y = y + 0.40, z = 0.05 }, 0.0, { frame = RK.frameName(r.flight.key) })
    if not okC then return false, "playAt raised " .. tostring(state) end
    if type(state) ~= "table" or not state.playbackId then
        if why == "invalid_options" then framesOff = "this server's Open77 has no framed placements" return false, framesOff end
        return false, tostring(why)
    end
    r.pose = tostring(state.playbackId)
    return true
end
local function poseOff(r)
    local id = r.pose
    r.pose = nil
    if id and type(Open77.animations) == "table" and type(Open77.animations.stopAt) == "function" then pcall(Open77.animations.stopAt, id) end
end

--- after the jump: the rider back in their seat for the others. Open77 takes a moment to have them in the new bucket (a placement
--- in the same instant is refused, "player_unavailable"): asked again until it takes, REPOSE_MS at most, unseen until then
local function reposeStep(r)
    if not r.repose then return end
    local ok, why = poseOn(r)
    if ok then
        r.repose = nil
        local okV = call("players.setVisible", Open77.players.setVisible, r.player, true)
        if okV then r.hidden = false end
        rlog("ride #%d: player %d is seen by the other riders again", r.id, r.player)
    elseif GetGameTimer() >= r.repose then
        r.repose = nil
        rlog("ride #%d: player %d is unseen by the other riders from here (%s)", r.id, r.player, tostring(why))
    end
end

--- the rider into the bucket the flight goes to (while the picture is veiled over the jump), the body held again after it
local function changeBucket(r)
    r.bucketDone = true
    local want = r.dir == "up" and cfg.bucket or WORLD_BUCKET
    local rb = Open77.routingBuckets
    if type(rb) ~= "table" or type(rb.setPlayer) ~= "function" then
        once("nobucket", "this server has no routingBuckets.setPlayer: the rider changes bucket when they stand up")
        return
    end
    if r.dir == "up" and CrystalPalace.ensureSky then pcall(CrystalPalace.ensureSky, true) end
    local posed = r.pose ~= nil
    if posed then poseOff(r) end
    local ok, why = call("routingBuckets.setPlayer", rb.setPlayer, r.player, want)
    r.hidden, r.ghost, r.frozen = false, false, false          -- (a change of bucket lets go of the body)
    local notes = holdBody(r)
    if r.shield and CrystalPalace.fallShield then CrystalPalace.fallShield(r.player, true) end
    if posed then r.repose = GetGameTimer() + REPOSE_MS end                              -- (run: reposeStep)
    if not ok then table.insert(notes, 1, tostring(why)) end
    rlog("ride #%d: player %d %s bucket %d over the jump%s", r.id, r.player, ok and "in" or "NOT in", want,
        #notes > 0 and (" (" .. table.concat(notes, "; ") .. ")") or "")
end

-- ------------------------------------------------------------------ the end of a ride
local function record(r, outcome)
    finished[#finished + 1] = { id = r.id, player = r.player, dir = r.dir, flight = r.flight.key, seat = r.seat, outcome = outcome,
                                seconds = (GetGameTimer() - r.started) / 1000 }
    if #finished > 20 then table.remove(finished, 1) end
end
local function over(r, outcome)
    if r.ended then return end
    if rides[r.player] == r then rides[r.player] = nil end
    if r.flight.seats[r.seat] == r.player then r.flight.seats[r.seat] = nil end
    r.ended = true
    poseOff(r)
    record(r, outcome)
    if Open77.players.get(r.player) then TriggerClientEvent("crystal_palace:rocket:ride", r.player, { op = "end", id = r.id, why = outcome }) end
end
local function told(r, what, ...)
    local fn = r.opts[what]
    if type(fn) ~= "function" then return end
    r.opts[what] = nil
    local ok, err = pcall(fn, ...)
    if not ok then rlog("ride #%d: %s failed: %s", r.id, what, tostring(err)) end
end

--- where a rider steps out: the docked cabin's aisle by their row, facing the nose (its airlock); or NCX's terminal
local function outAt(r)
    if r.dir == "down" then return "ncx", "NCX Spaceport" end
    local _, _, x, y = RK.seat(r.seat)
    local p = RK.at("up", RK.T1.up + 10.0)
    local wx, wy, wz = RK.point(p, x >= 0 and 0.28 or -0.28, y + 0.35, 0.06)
    return { pos = { x = wx, y = wy, z = wz, heading = p.yaw % 360.0 }, bucket = cfg.bucket, label = "the shuttle's aisle, seat " .. r.seat },
        "the Sky Port"
end

--- a ride's own thread. An error in it must not keep the rider in the ship for good: it is logged, and rescue() is their way out
local function guarded(r, what, fn, rescue)
    CreateThread(function()
        local ok, err = pcall(fn)
        if ok then return end
        stats.errors = stats.errors + 1
        rlog("ride #%d: ERROR in player %d's %s: %s", r.id, r.player, what, tostring(err))
        if r.ended then return end
        ok, err = pcall(rescue)
        if not ok then rlog("ride #%d: ERROR as player %d was let go: %s", r.id, r.player, tostring(err)) end
    end)
end
--- the last way out, when the end of a ride fails itself: the body let go, and put where they step out by the platform's own move
local function rescue(r)
    freeBody(r)
    shieldBack(r, true)
    local dest = outAt(r)
    local pos, bucket = cfg.ncx.arrival, WORLD_BUCKET
    if type(dest) == "table" then pos, bucket = dest.pos, dest.bucket end
    if Open77.players.get(r.player) then
        pcall(Open77.players.teleport, r.player, { x = pos.x, y = pos.y, z = pos.z }, { heading = pos.heading, bucket = bucket, fade = true, timeoutMs = 12000 })
    end
    over(r, "an error here")
    told(r, "onEnd", false, "an error here")
end

--- the ride ends: the game's picture goes black and its view lets go, the body is set down where the rider steps out, then seen,
--- solid and free again
local function finish(r, outcome, place)
    if r.ending then return end
    r.ending = true
    guarded(r, "way out", function()
        poseOff(r)
        if not r.hidden then r.hidden = call("players.setVisible", Open77.players.setVisible, r.player, false) end
        local notes = solidBody(r, true)
        TriggerClientEvent("crystal_palace:rocket:release", r.player, { id = r.id, why = outcome, text = place and (r.dir == "up" and "THE SKY PORT" or "NCX SPACEPORT") or "" })
        Wait(RELEASE_MS)
        local dest, name = outAt(r)
        local tries = 0
        local function done(placed, why)
            for _, n in ipairs(freeBody(r)) do notes[#notes + 1] = n end
            rlog("ride #%d: player %d's flight is over (%s): %s after %.1f s%s", r.id, r.player, outcome,
                placed and ("set down at " .. name) or (place and ("NOT set down at " .. name .. ": " .. tostring(why)) or "let go where they are"),
                (GetGameTimer() - r.started) / 1000, #notes > 0 and (" -- " .. table.concat(notes, "; ")) or "")
            over(r, outcome)
            shieldBack(r, not placed)
            if placed then
                notify(r.player, "success", r.dir == "up" and "Welcome to the Crystal Palace. The airlock is at the front of the cabin." or "Welcome home. NCX Spaceport, Night City.", 6000)
                told(r, "onArrive", { dock = 1, seat = r.seat })
                told(r, "onEnd", true, outcome)
            else
                if place then stats.failed = stats.failed + 1 end
                told(r, "onLost", tostring(why or outcome))
                told(r, "onEnd", false, outcome)
            end
        end
        if not place or not Open77.players.get(r.player) then return done(false, "the player is gone") end
        local go
        go = function()
            tries = tries + 1
            if tries == 3 and r.dir == "up" then dest, name = "station", "the Sky Deck" end       -- (the aisle would not take them)
            local function again(why)
                if tries < 3 and Open77.players.get(r.player) then
                    rlog("ride #%d: player %d not set down at %s yet (%s): again in 2 s (%d)", r.id, r.player, name, tostring(why), tries)
                    SetTimeout(2000, go)
                else done(false, why) end
            end
            local started = false                              -- (a move refused at once is told twice: by its answer and here)
            local ok, refused = CrystalPalace.travel(r.player, dest, "rocket ride #" .. r.id .. " " .. outcome, function(placed, why)
                if not started then return end
                if placed then done(true) else again(why) end
            end, { guard = true, fade = false, settleMs = 25000 })
            started = ok == true
            if not ok then again(refused) end
        end
        go()
    end, function() rescue(r) end)
end

--- this game cannot fly: the body given back at once, then the way flights went before (opts.onFail)
local function fallBack(r, why)
    if r.ending then return end
    r.ending = true
    stats.fellBack = stats.fellBack + 1
    local notes = freeBody(r)
    rlog("ride #%d: player %d's game does not fly the ride (%s): %s%s", r.id, r.player, tostring(why),
        r.opts.onFail and "the flight goes the old way" or "no flight", #notes > 0 and (" -- " .. table.concat(notes, "; ")) or "")
    shieldBack(r, true)
    over(r, "not flown: " .. tostring(why))
    told(r, "onFail", tostring(why))
    told(r, "onEnd", false, "not flown")
end

-- ------------------------------------------------------------------ the ride, watched over
-- r42.1: after a hitch a game's flight is a few seconds behind this clock and catches up without a surge (client/rocket.lua, PACE:
-- at most 4 s): the body counts as with the ship when it is near any of the ship's places of the last LATE_S seconds
-- r45: and over the jump it waits for the game to have loaded the place, at most 14 s (client/rocket.lua, LOAD_MAX)
local LATE_S = 20.0
local function watch(r, t)
    local pos = Open77.players.position(r.player)
    if not pos then return end
    local p = RK.at(r.dir, t)
    local d = math.huge
    for k = 0, math.ceil((LATE_S + 0.5) / 0.25) do
        local q = RK.at(r.dir, t + 0.5 - k * 0.25)
        d = math.min(d, math.sqrt((pos.x - q.x) ^ 2 + (pos.y - q.y) ^ 2 + (pos.z - q.z) ^ 2))
    end
    local past = t - RK.JUMP[r.dir]
    if past > -6.0 and past < LATE_S then return end           -- (its place comes to this server a moment late: over the jump either side counts)
    if d > (r.watchMax or 0) then r.watchMax = d end
    if d <= WATCH_M then r.watchMiss = 0 return end
    r.watchMiss = (r.watchMiss or 0) + 1
    rlog("ride #%d: player %d's body is %.0f m from the ship (%s; the ship at %s; %d/%d)", r.id, r.player, d, fmtPos(pos), fmtPos(p), r.watchMiss,
        WATCH_MISSES)
    if r.watchMiss >= WATCH_MISSES then
        stats.lost = stats.lost + 1
        finish(r, "the body was not with the ship", true)
    end
end

local function run(r)
    local t0 = GetGameTimer()
    while rides[r.player] == r and r.ack == nil and GetGameTimer() - t0 < ACK_MS do Wait(100) end
    if rides[r.player] ~= r or r.ending then return end
    if r.ack ~= true then
        fallBack(r, r.ack == false and r.ackWhy or ("no answer in " .. ACK_MS .. " ms"))
        return
    end
    stats.flown = stats.flown + 1
    local seen, why = poseOn(r)
    if seen then
        local okV = call("players.setVisible", Open77.players.setVisible, r.player, true)
        if okV then r.hidden = false end
    elseif rcfg.animate ~= false then once("unseen:" .. tostring(why), "riders are not seen by the others in the cabin: %s", tostring(why)) end
    rlog("ride #%d: player %d is aboard flight %s, seat %s%s: %s in %.1f s", r.id, r.player, r.flight.key, r.seat, seen and ", seen by the other riders" or "",
        r.dir == "up" and "lift-off" or "undocking", r.flight.T0 - wallT())
    local lastWatch = 0
    while rides[r.player] == r and not r.ending do
        if not Open77.players.get(r.player) then
            stats.left = stats.left + 1
            rlog("ride #%d: player %d left the server in flight", r.id, r.player)
            over(r, "player left the server")
            return
        end
        local t = wallT() - r.flight.T0
        if not r.said and t >= 0 then
            r.said = true
            rlog("ride #%d: player %d: %s", r.id, r.player, r.dir == "up" and "lift-off" or "undocked")
        end
        if not r.bucketDone and t >= RK.JUMP[r.dir] + 0.4 then changeBucket(r) else reposeStep(r) end
        if GetGameTimer() - lastWatch >= 1000 then
            lastWatch = GetGameTimer()
            watch(r, t)
            if r.ending then return end
        end
        if t >= RK.T1[r.dir] and not r.arrived then
            r.arrived = true
            stats[r.dir == "up" and "docked" or "landed"] = stats[r.dir == "up" and "docked" or "landed"] + 1
            rlog("ride #%d: player %d %s, %.1f s after %s (the body at most %.0f m from the ship): E %s", r.id, r.player,
                r.dir == "up" and "is docked at the Sky Port" or "is down on NCX's mount", t, r.dir == "up" and "the lift-off" or "undocking", r.watchMax or 0,
                r.dir == "up" and "stands them up" or "lets them step out")
            if r.dir == "up" then told(r, "onArrive", { dock = 1, seat = r.seat }) end
        end
        if r.arrived and (r.stand or t >= RK.T1[r.dir] + STAND_S[r.dir]) then
            finish(r, r.stand and (r.dir == "up" and "stood up" or "stepped out") or "the time aboard was up", true)
            return
        end
        Wait(200)
    end
end

--- A player flies "up" (NCX -> the palace) or "down". opts: from (for the log), onArrive(info) once they are there,
--- onFail(why) when their game cannot fly the ride (nothing flown: the caller's other way), onLost(why) when they could not be
--- set down at its end, onEnd(placed, outcome) in every case. true, or false and why ("off": the ride is off here)
function R.fly(playerId, dir, opts)
    playerId = tonumber(playerId)
    opts = type(opts) == "table" and opts or {}
    local function refuse(why)
        stats.refused = stats.refused + 1
        rlog("player %s's flight %s refused: %s", tostring(playerId), tostring(dir), why)
        return false, why
    end
    if not ENABLED then return false, "off" end
    if dir ~= "up" and dir ~= "down" then return refuse("no such way") end
    if not playerId or playerId == 0 then return refuse("in game only") end
    if rides[playerId] then return refuse("already in the rocket (ride #" .. rides[playerId].id .. ")") end
    if CrystalPalace.travelling and CrystalPalace.travelling(playerId) then return refuse("already_travelling") end
    if type(Open77.ready) == "table" and type(Open77.ready.isReady) == "function" and not Open77.ready.isReady(playerId) then return refuse("player_not_ready") end
    local f, joined = flightFor(dir)
    local seat = seatFree(f)
    local r = { id = nextRide, player = playerId, dir = dir, flight = f, seat = seat, started = GetGameTimer(), opts = opts }
    nextRide = nextRide + 1
    rides[playerId] = r
    f.seats[seat] = playerId
    stats.riders = stats.riders + 1
    if joined then stats.joined = stats.joined + 1 end
    local notes = holdBody(r)
    r.shield = CrystalPalace.fallShield and CrystalPalace.fallShield(playerId, true) or false
    rlog("ride #%d: player %d boards flight %s (%s), from %s, seat %s, %d aboard%s; %s in %.1f s%s", r.id, playerId, f.key,
        dir == "up" and "NCX -> Crystal Palace" or "Crystal Palace -> NCX", tostring(opts.from or "?"), seat, aboard(f), joined and " (joins it)" or "",
        dir == "up" and "lift-off" or "undocking", f.T0 - wallT(), #notes > 0 and (" -- " .. table.concat(notes, "; ")) or "")
    TriggerClientEvent("crystal_palace:rocket:ride", playerId, { op = "start", id = r.id, key = f.key, dir = dir, T0 = f.T0, now = wallT(), seat = seat })
    flightsSay()
    guarded(r, "flight", function() run(r) end, function() finish(r, "an error here", true) end)
    return true
end

-- ------------------------------------------------------------------ what a rider's game says
local function rideOf(id, msg, what)
    local r = id and rides[id]
    if type(msg) ~= "table" or not r or tonumber(msg.id) ~= r.id then
        rlog("player %s sent a stray %s (%s): dropped", tostring(id), what, type(msg) == "table" and tostring(msg.id) or type(msg))
        return nil
    end
    return r
end
RegisterNetEvent("crystal_palace:rocket:view", function(msg)
    local r = rideOf(tonumber(source), msg, "view answer")
    if not r or r.ack ~= nil then return end
    r.ack = msg.ok == true
    r.ackWhy = type(msg.why) == "string" and msg.why:sub(1, 160) or "?"
end)
RegisterNetEvent("crystal_palace:rocket:stand", function(msg)
    local r = rideOf(tonumber(source), msg, "E")
    if not r or not r.ack or r.ending then return end
    if wallT() - r.flight.T0 < RK.T1[r.dir] - 1.0 then return end          -- (not there yet)
    r.stand = true
end)
RegisterNetEvent("crystal_palace:rocket:skip", function(msg)
    local r = rideOf(tonumber(source), msg, "skip")
    if not r or not r.ack or r.ending then return end
    stats.skipped = stats.skipped + 1
    rlog("ride #%d: player %d skips the flight at %.1f s", r.id, r.player, wallT() - r.flight.T0)
    finish(r, "skipped to its end", true)
end)
RegisterNetEvent("crystal_palace:rocket:lost", function(msg)
    local r = rideOf(tonumber(source), msg, "lost view")
    if not r or r.ending then return end
    stats.lost = stats.lost + 1
    local why = type(msg.why) == "string" and msg.why:sub(1, 160) or "?"
    rlog("ride #%d: player %d's game lost the ride (%s)", r.id, r.player, why)
    finish(r, "the ride was lost: " .. why, true)
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    local r = id and rides[id]
    if not r then return end
    stats.left = stats.left + 1
    rlog("ride #%d: player %d dropped in flight", r.id, id)
    r.ending = true
    over(r, "player dropped")
    told(r, "onEnd", false, "player dropped")
end)

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    for _, r in pairs(rides) do
        if not r.ended then
            poseOff(r)
            local notes = freeBody(r)
            shieldBack(r, true)
            local dest, name2 = outAt(r)
            local pos, bucket = dest, cfg.bucket
            if type(dest) == "table" then pos = dest.pos else pos, bucket = cfg.ncx.arrival, WORLD_BUCKET end
            local okC, pending, why = pcall(Open77.players.teleport, r.player, { x = pos.x, y = pos.y, z = pos.z },
                { heading = pos.heading, bucket = bucket, fade = true, timeoutMs = 12000 })
            rlog("ride #%d: the resource stops in player %d's flight: seen, solid and free again%s; moved to %s: %s", r.id, r.player,
                #notes > 0 and (" (" .. table.concat(notes, "; ") .. ")") or "", name2, (okC and pending) and "asked" or ("REFUSED: " .. tostring(okC and why or pending)))
        end
    end
end)

-- ------------------------------------------------------------------ the state, for operators
local function status()
    local lines, now = {}, wallT()
    for _, f in pairs(flights) do lines[#lines + 1] = ("flight %s: %s at %.0f s, %d aboard"):format(f.key, f.dir, now - f.T0, aboard(f)) end
    for id, r in pairs(rides) do lines[#lines + 1] = ("ride #%d player %d seat %s: %s"):format(r.id, id, r.seat, r.arrived and "arrived" or r.ack and "flying" or "boarding") end
    for _, q in ipairs(finished) do lines[#lines + 1] = ("#%d player %d %s seat %s: %s after %.0f s"):format(q.id, q.player, q.dir, q.seat, q.outcome, q.seconds) end
    return ("rocket %s: %s; %d flight(s), %d rider(s) (%d joined one), %d flown, %d docked, %d landed, %d skipped, %d lost, %d the old way, %d left, %d not "
        .. "set down, %d refused, %d error(s)%s"):format(VERSION, ENABLED and "on" or "off", stats.flights, stats.riders, stats.joined, stats.flown, stats.docked,
        stats.landed, stats.skipped, stats.lost, stats.fellBack, stats.left, stats.failed, stats.refused, stats.errors, #lines > 0 and ("; " .. table.concat(lines, "; ")) or "")
end
R.status = status
RegisterCommand(rcfg.command or "cp_rocket", function(src)
    local line = status()
    log("%s", line)
    if src and tonumber(src) and tonumber(src) > 0 then notify(src, "info", line, 10000) end
end, true)

if ENABLED then
    rlog("%s: the ship's way %s: up %.0f s, down %.0f s; lift-off %.0f s after boarding, undocking %.0f s; riders join until %.0f s before; %d seats; %s%s", VERSION,
        RK.VERSION, RK.T1.up, RK.T1.down, COUNT.up, COUNT.down, JOIN_S, #RK.SEAT_ORDER, rcfg.shuttle ~= false and "/shuttle flies it" or "/shuttle goes the old way",
        rcfg.booked ~= false and ", so do booked flights" or ", booked flights go the old way")
else
    rlog("%s: off (%s): flights go the old way", VERSION, rcfg.enabled == false and "config.rocket.enabled = false" or "no rocket in shared/station.lua")
end
