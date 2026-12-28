-- Crystal Palace (server): NCART rides (r29; r29b: the train elevator between the lines).
--
-- The trains run on the timetable of shared/ncart.lua from this server's wall clock (server/clock.lua gives every game
-- the same clock, so the trains a player sees are the ones this file reckons with). A player on a platform where a train
-- stands asks to ride (crystal_palace:ncart:board from client/ncart.lua's destinations list, or /ncart <station>):
--   * the platform, the train and the destination are checked (a train that left a moment ago still counts: graceS);
--   * the ride is planned: the same line -- the stations the train passes, its real time; another line -- the line to
--     its junction, the spur under the walkway, the train elevator, the other spur, the other line (shared/ncart.lua);
--     the ride lasts that real time times config.ncart.rideScale, between rideMinS and rideMaxS;
--   * the player is taken into the hidden car (layout.ncart.ride, sector NCR) and sat down in a free seat of its 28
--     (Open77.animations.playAt, the chair posture; a refusal right after the move is tried again; no seat: standing);
--   * their game is told what to show (crystal_palace:ncart:ride: the stops or the legs, the times), the legs come up as
--     notifications, a little sway at departure and in the train elevator;
--   * at the end they stand up and step out on the destination's platform (CrystalPalace.travel, faded);
--   * walking out of the car (carMisses looks in a row), leaving the server or the resource stopping ends a ride: one
--     who walked off is set down at the destination all the same.
-- r30 (config.ncart.ride = "train", the default): the player rides IN the real train instead -- its last car, every
-- station on the way, the train's real time; to another line that car runs up the turnout's spur, through the train
-- elevator and down the other spur, and the rider changes into the next train of that line at its turnout
-- (shared/ncart.lua: NC.rideSchedule). The game puts its view in the car (client/ncart.lua: a scripted camera in its
-- own copy of the car's interior) and says so (crystal_palace:ncart:view); the server hides the body from the other
-- games (players.life.visibility), makes it non-solid (players.life.ghost), holds it still (players.life.freeze) and
-- moves it along with the car every hopMs (players.teleport, no fade: the world streams round the body, and Open77
-- keeps a scripted camera within 250 m of it) onto the floor under the track (the world's "ncart ride floor" boxes).
-- At the destination the body is set down on the platform (faded), seen, solid and free again, then the game's view
-- comes back to it. E twice in the ride skips to the destination; a game that cannot take the view (no scripted
-- camera, the view held by another resource, no answer in ackMs) rides in the hidden car as before.
-- r31 (config.ncart.body = "client", the default): the rider's own game moves the body with the car, every frame, and its
-- view rides on the body (client/ncart.lua) -- r30.1's moves every 2 s left the view behind the car between two moves.
-- The server holds the body as before (hidden, non-solid, held still, no fall damage meanwhile), lets the game move it
-- (its answer: crystal_palace:ncart:view's body = "client") and watches it: a body away from the car (watchM) watchMisses
-- times in a row, or the game's own word (crystal_palace:ncart:body), and the server moves it again every hopMs. A ride's
-- body is the palace's own doing: the guards, the hotel and the left-behind watch leave it alone (CrystalPalace.ncartAway).
-- r42 (the owner, 2026-12-27: "all passener clients sitting down and standing in ncart while it is moving make sure nothing
-- is odd or off while it is moving"): every rider in the train is seen by every game sitting in their own seat -- a framed
-- placement of Open77 (Open77.animations.playAt with a frame: each game keeps the rider in the car as IT draws it, so the
-- seat never trails the car) -- and one who stood up (G) standing where they stand. A pose changes only while the car
-- stands, or while nobody rides along: a game that moves its own rider with a running train holds new bodies back, and the
-- one who changed would be gone from its car until the next stop. An Open77 without framed placements (our pull request
-- #245 is not in it): riders are hidden from the others for the ride, as in r30..r41 -- said once in the log.
-- Every step of every ride is logged as "[crystal_palace] ncart: ride #n ..." with the player, the stations and the
-- reasons; /cp_ncart prints the trains, the rides and the counts.
local VERSION = "0.42.0"
local cfg = CrystalPalace.config
local ncfg = cfg.ncart or {}
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos
local NC = CrystalPalace.ncart
local LY = CrystalPalace.layout and CrystalPalace.layout.ncart

local rides = {}            -- playerId -> ride
local trainStart              -- r30: below
local lastRide = {}         -- playerId -> GetGameTimer() when their last ride ended
local finished = {}         -- the last 20 rides
local seatOf = {}           -- seat index -> ride
local nextId = 1
local stats = { asked = 0, refused = 0, started = 0, arrived = 0, walkedOff = 0, left = 0, failed = 0, inTrain = 0,
                inCar = 0, fellBack = 0, skipped = 0, lost = 0, hops = 0, hopFails = 0, bodyClient = 0, bodyTaken = 0,
                bodyGiven = 0, seated = 0, stood = 0, posed = 0, poseFails = 0, errors = 0 }
local RIDE_MODE = (ncfg.ride == "car") and "car" or "train"
local HOP_MS = math.max(500, math.floor(tonumber(ncfg.hopMs) or 2000))
local ACK_MS = math.max(1000, math.floor(tonumber(ncfg.ackMs) or 6000))
local LEAD_S = tonumber(ncfg.leadS) or 1.0
-- r30.1 (the owner, riding it: "the view is bobbing", "if i skip ahead it teleports me and i start falling in space
-- underneath the palace"): the body is set ON the floor under the track (0.01 m over it, not 0.05: no drop at every
-- move), and not moved while the car stands where it already is; at the ride's end the body is seen and solid again
-- BEFORE it is let go (r30 let it go first: a body still non-solid fell through the platform) and the game's view lets
-- go under a fade before the move to the platform, a move with the car still in flight lands first, and the landing
-- on the platform is watched (a body that sinks is put back on it)
local HOP_UP = 0.01                -- the body's feet this far over the floor under the track
local HOP_STILL_M = 1.5            -- the car this close to the body's last place: no move
local RELEASE_MS = math.max(200, math.floor(tonumber(ncfg.releaseMs) or 800))   -- seen and solid, then this long before it is let go
-- r31: who moves the body in the train: the rider's game every frame ("client"), or this server every hopMs ("server")
local BODY_MODE = (ncfg.body == "server") and "server" or "client"
local WATCH_MS = 1000                                       -- the game's moves watched this often ...
local WATCH_M = math.max(10.0, tonumber(ncfg.watchM) or 40.0)                    -- ... a body this far from the car ...
local WATCH_MISSES = math.max(2, math.floor(tonumber(ncfg.watchMisses) or 3))   -- ... this many times in a row: the server moves it
local noteOnce = {}

local function nlog(fmt, ...)
    log("ncart: " .. fmt, ...)
end

local function once(key, fmt, ...)
    if noteOnce[key] then return end
    noteOnce[key] = true
    nlog(fmt, ...)
end

-- ------------------------------------------------------------------ the clock and the stations
local function wallT()
    if type(Open77) == "table" and type(Open77.time) == "table" and type(Open77.time.unix) == "function" then
        local ok, v = pcall(Open77.time.unix)
        if ok and type(v) == "number" then return v - NC.EPOCH, true end
    end
    once("noclock", "this server has no Open77.time.unix: the timetable runs on os.time() (the games may disagree)")
    return os.time() - NC.EPOCH, false
end

local function stationOf(text)
    if type(text) ~= "string" then return nil end
    local t = text:upper():gsub("%s+", "")
    if NC.stations[t] then return t end
    local want = text:lower():gsub("[^%w]", "")
    for id, st in pairs(NC.stations) do
        if st.name:lower():gsub("[^%w]", "") == want then return id end
    end
    local found = nil
    for id, st in pairs(NC.stations) do                     -- a unique beginning of a name
        if want ~= "" and st.name:lower():gsub("[^%w]", ""):sub(1, #want) == want then
            if found then return nil end
            found = id
        end
    end
    return found
end

local function dist3(p, q)
    return math.sqrt((p.x - q.x) ^ 2 + (p.y - q.y) ^ 2 + (p.z - q.z) ^ 2)
end

--- the station whose platform the player stands on (its boarding point within boardRadius, boardDz up or down)
local function platformOf(pos)
    local best, bd = nil, math.huge
    for id, st in pairs(NC.stations) do
        local b = st.def.board
        local dh = math.sqrt((pos.x - b.x) ^ 2 + (pos.y - b.y) ^ 2)
        if dh <= (tonumber(ncfg.boardRadius) or 14.0) and math.abs(pos.z - b.z) <= (tonumber(ncfg.boardDz) or 3.5) and dh < bd then
            best, bd = id, dh
        end
    end
    return best, bd
end
CrystalPalace.ncartPlatformOf = platformOf

-- ------------------------------------------------------------------ seats in the hidden car
local SEATS = {}
for i, s in ipairs(LY and LY.seats or {}) do
    local h = math.rad(tonumber(s.heading) or 0)
    local fx, fy = -math.sin(h), math.cos(h)                   -- where a seat facing `heading` looks
    local fwd, up = tonumber(ncfg.forward) or 0.40, tonumber(ncfg.up) or 0.05
    SEATS[i] = { n = i, x = s.x, y = s.y, z = s.z, heading = s.heading,
                 anchor = { x = s.x + fx * fwd, y = s.y + fy * fwd, z = s.z + up },
                 aisle = { x = s.x + fx * 1.0, y = s.y + fy * 1.0, z = s.z + 0.05, heading = s.heading } }
end

local function takeSeat(r)
    for i = 1, #SEATS do
        if not seatOf[i] then seatOf[i] = r return i end
    end
    return nil
end

local function freeSeat(r)
    if r.seat and seatOf[r.seat] == r then seatOf[r.seat] = nil end
    r.seat = nil
end

local SIT_AGAIN = { player_unavailable = true, player_not_ready = true, position_unavailable = true,
    transition_in_progress = true, anchor_move_refused = true, anchor_too_far = true, actor_busy = true }

local function sitDown(r)
    if rides[r.player] ~= r or not r.seat or r.ended then return end
    local A = Open77.animations
    if type(A) ~= "table" or type(A.playAt) ~= "function" then
        once("nosit", "this server has no Open77.animations.playAt: riders ride standing")
        return
    end
    r.sitTries = (r.sitTries or 0) + 1
    local s = SEATS[r.seat]
    local okCall, state, err = pcall(A.playAt, r.player, "chair", { x = s.anchor.x, y = s.anchor.y, z = s.anchor.z }, s.heading,
        { loop = true, durationMs = math.max(1000, math.min(600000, math.floor((r.seconds + 30) * 1000))) })
    if okCall and type(state) == "table" and state.playbackId ~= nil then
        r.playback = tostring(state.playbackId)
        TriggerClientEvent("crystal_palace:seat", r.player, { seated = true, seat = "NCART " .. r.seat })
        nlog("ride #%d: player %d sits down in seat %d of the car (chair at %s, facing %.0f; playback %s)", r.id, r.player,
            r.seat, fmtPos(s.anchor), s.heading, r.playback)
        return
    end
    local reason = tostring(okCall and (err or state) or state)
    if SIT_AGAIN[reason:match("^[%w_]+") or ""] and r.sitTries < (tonumber(ncfg.sitTries) or 4) then
        nlog("ride #%d: player %d cannot sit down yet (%s): trying again in 1.5 s (%d/%d)", r.id, r.player, reason,
            r.sitTries, tonumber(ncfg.sitTries) or 4)
        SetTimeout(1500, function() sitDown(r) end)
        return
    end
    nlog("ride #%d: player %d could not sit down (%s): riding standing", r.id, r.player, reason)
end

local function standUp(r, why)
    local h = r.playback
    r.playback = nil
    if h and type(Open77.animations) == "table" and type(Open77.animations.stopAt) == "function" then
        local okCall, ok, err = pcall(Open77.animations.stopAt, h)
        if not okCall or not ok then
            nlog("ride #%d: player %d's chair posture %s did not stop (%s): %s", r.id, r.player, h, why,
                tostring(okCall and err or ok))
        else
            nlog("ride #%d: player %d stands up (%s)", r.id, r.player, why)
        end
    end
    if h then TriggerClientEvent("crystal_palace:seat", r.player, { seated = false, why = why }) end
    freeSeat(r)
end

AddEventHandler("onPlayerAnimationChanged", function(playerId, state)
    local id = tonumber(playerId)
    local r = id and rides[id]
    if not r or not r.playback then return end
    if type(state) == "string" and type(json) == "table" and type(json.decode) == "function" then
        local okD, decoded = pcall(json.decode, state)
        state = okD and decoded or nil
    end
    if type(state) ~= "table" or state.active ~= false then return end
    if state.playbackId ~= nil and tostring(state.playbackId) ~= r.playback then return end
    local reason = tostring(state.reason or "?")
    r.playback = nil
    TriggerClientEvent("crystal_palace:seat", id, { seated = false, why = reason })
    local again = (reason == "anchor_unreached" or reason == "animation_interrupted" or reason == "animation_refused")
        and (r.sitTries or 0) < (tonumber(ncfg.sitTries) or 4)
    nlog("ride #%d: player %d is no longer seated (%s)%s", r.id, id, reason, again and ": sitting them down again" or "")
    if again then SetTimeout(1000, function() sitDown(r) end) end
end)

-- ------------------------------------------------------------------ the ride
local function record(r, outcome)
    finished[#finished + 1] = { id = r.id, player = r.player, from = r.from, to = r.to, outcome = outcome,
                                seconds = (GetGameTimer() - r.started) / 1000 }
    if #finished > 20 then table.remove(finished, 1) end
end

-- ------------------------------------------------------------------ r31: a seat for each rider
-- Each car of a train has its benches' seats (r42: shared/ncart.lua NC.BENCHES, seats.perBench a bench -- 4 benches a side,
-- 24 a car, 48 a train of two; r31..r41 had 28 a car, in the door bays and in front of the cushions). A ride in
-- the train takes one when it starts -- in the car the ride needs (a ride by the train elevator: the last car, the one that
-- leaves the line) or, on the same line, in the first car with a seat free from the front (r42; r31..r41 from the back: a
-- rider who stays on the line then sat next to one whose car leaves it, and one of the two had to go from the other's
-- sight at the turnout). No seat: the ride is refused ("this train is full -- wait for the next one"). The
-- seats go back when the ride ends, however it ends. The game sits its view in its seat (client/ncart.lua).
local seatBook = {}                        -- "line/k" -> { [u] = { [slot] = playerId } }

local function seatFree(line, k, u)
    local car = (seatBook[line .. "/" .. tostring(k)] or {})[u] or {}
    for slot = 1, NC.seatsOf().car do
        if not car[slot] then return slot end
    end
    return nil
end

local function seatTake(r, line, k, u, slot)
    local key = line .. "/" .. tostring(k)
    seatBook[key] = seatBook[key] or {}
    seatBook[key][u] = seatBook[key][u] or {}
    seatBook[key][u][slot] = r.player
    r.tseats = r.tseats or {}
    r.tseats[#r.tseats + 1] = { line = line, k = k, u = u, slot = slot }
end

local function seatsBack(r)
    for _, t in ipairs(r.tseats or {}) do
        local car = (seatBook[t.line .. "/" .. tostring(t.k)] or {})[t.u]
        if car and car[t.slot] == r.player then car[t.slot] = nil end
    end
    r.tseats = nil
end

local function seatsTaken()
    local n = 0
    for _, cars in pairs(seatBook) do
        for _, car in pairs(cars) do for _ in pairs(car) do n = n + 1 end end
    end
    return n
end

local poseEnd                                                 -- r42: below
local function over(r, outcome)
    if poseEnd then poseEnd(r, outcome) end
    seatsBack(r)                                              -- r31: the rider's seats go back
    if rides[r.player] == r then rides[r.player] = nil end
    r.ended = true
    lastRide[r.player] = GetGameTimer()
    standUp(r, outcome)
    record(r, outcome)
    TriggerClientEvent("crystal_palace:ncart:ride", r.player, { op = "end", id = r.id, why = outcome })
end

local function fx(r, name, strength, duration)
    if ncfg.fx == false then return end
    if type(Open77.effects) ~= "table" or type(Open77.effects.screen) ~= "function" then
        once("nofx", "this server has no Open77.effects.screen: rides run without the sway")
        return
    end
    local okCall, ok, reason = pcall(Open77.effects.screen, r.player, name, { strength = strength, duration = duration })
    if not okCall or not ok then
        nlog("ride #%d: the sway for player %d not shown: %s", r.id, r.player, tostring(okCall and reason or ok))
    end
end

local function inCar(r)
    local pos = Open77.players.position(r.player)
    if not pos then return true, nil, nil end                   -- no position for a moment: not counted as leaving
    local car = LY.ride
    local d = math.sqrt((pos.x - car.x) ^ 2 + (pos.y - car.y) ^ 2 + (pos.z - car.z) ^ 2)
    local _, sector = CrystalPalace.describe(pos)
    return (sector and sector.id == car.sector) or d <= (tonumber(ncfg.carRadius) or 16.0), pos, d
end

local function stepOut(r, why, after)
    local st = NC.stations[r.to]
    local a = st.def.arrive
    local dest = { pos = { x = a.x, y = a.y, z = a.z, heading = a.heading }, bucket = cfg.bucket,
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
        if not Open77.players.get(r.player) then
            nlog("ride #%d: player %d is gone before stepping out", r.id, r.player)
            done(false)
            return
        end
        tries = tries + 1
        local started = false                         -- r42: (a move refused at once is told twice: here and by the answer below)
        local okT, refused = CrystalPalace.travel(r.player, dest, "ncart ride #" .. r.id .. " " .. why, function(placed, reason)
            if not started then return end
            if placed then
                nlog("ride #%d: player %d stepped out at %s (%s) after %.1f s", r.id, r.player, st.name, r.to,
                    (GetGameTimer() - r.started) / 1000)
                notify(r.player, "success", "NCART: " .. st.name .. ". Mind the gap.", 6000)
                done(true)
            elseif tries < 2 then
                nlog("ride #%d: player %d could not step out at %s (%s): trying again in 3 s", r.id, r.player, st.name,
                    tostring(reason))
                SetTimeout(3000, go)
            else
                stats.failed = stats.failed + 1
                nlog("ride #%d: player %d could NOT be set down at %s: %s", r.id, r.player, st.name, tostring(reason))
                notify(r.player, "error", "NCART: the doors would not open at " .. st.name .. ". Try /" ..
                    (ncfg.command or "ncart") .. " again.")
                done(false)
            end
        end, { guard = true })                        -- r30.1: its landing watched however short the move
        started = okT == true
        if not okT then
            if tries < 2 then
                nlog("ride #%d: stepping out at %s refused (%s): trying again in 3 s", r.id, st.name, tostring(refused))
                SetTimeout(3000, go)
            else
                stats.failed = stats.failed + 1
                nlog("ride #%d: player %d could NOT be set down at %s: %s", r.id, r.player, st.name, tostring(refused))
                done(false)
            end
        end
    end
    go()
end

--- the ride's milestones on its own clock (seconds since it started): { at, kind, text }
local function milestones(r)
    local out, scale = {}, r.seconds / r.plan.seconds
    local p = r.plan
    local to = NC.stations[r.to]
    if p.same then
        local ln = NC.lines[to.line]
        local t, k, n = 0.0, NC.stations[r.from].index, #ln.stops
        while k ~= to.index do
            local e = ln.events[2 * k]
            t = t + (e.t1 - e.t0)
            k = (k % n) + 1
            if k ~= to.index then
                out[#out + 1] = { at = t * scale, kind = "stop", text = ln.stops[k].name }
                t = t + NC.dwell
            end
        end
    else
        local t = 0.0
        for i, g in ipairs(p.legs) do
            if i > 1 then
                local text
                if g.what == "spur" then
                    text = ("Under the %s"):format(g.name)
                elseif g.what == "lift" then
                    text = ("Train elevator: %s to the %s"):format(g.up and "up" or "down", NC.lines[g.to].name)
                else
                    text = ("The %s"):format(g.name)
                end
                out[#out + 1] = { at = t * scale, kind = g.what, text = text, up = g.up }
            end
            t = t + g.seconds
        end
    end
    return out
end

local function run(r)
    local t0 = GetGameTimer()
    local marks = r.marks
    local next = 1
    local from, to = NC.stations[r.from], NC.stations[r.to]
    fx(r, "drunk", 0.15, 2)
    notify(r.player, "info", ("NCART: doors closing. %s"):format(#marks > 0 and ("Next: " .. marks[1].text) or ("Next: " .. to.name)), 5000)
    local misses = 0
    while rides[r.player] == r do
        Wait(1000)
        if rides[r.player] ~= r then return end
        if not Open77.players.get(r.player) then
            stats.left = stats.left + 1
            nlog("ride #%d: player %d left the server during the ride", r.id, r.player)
            over(r, "player left the server")
            return
        end
        local el = (GetGameTimer() - t0) / 1000
        while next <= #marks and el >= marks[next].at do
            local m = marks[next]
            nlog("ride #%d: player %d at %.1f s: %s", r.id, r.player, el, m.text)
            if m.kind == "stop" then
                notify(r.player, "info", ("NCART: %s"):format(m.text), 4000)
            else
                notify(r.player, "info", ("NCART: %s"):format(m.text), 5000)
                if m.kind == "lift" then fx(r, "drunk", 0.2, 4) end
            end
            next = next + 1
        end
        local aboard, pos, d = inCar(r)
        if aboard then
            misses = 0
        else
            misses = misses + 1
            if misses >= (tonumber(ncfg.carMisses) or 2) then
                stats.walkedOff = stats.walkedOff + 1
                nlog("ride #%d: player %d walked out of the car at %.1f s (%s, %.0f m from it): set down at %s", r.id,
                    r.player, el, fmtPos(pos), d or -1, to.name)
                over(r, "walked out of the car")
                stepOut(r, "walked off")
                return
            end
        end
        if el >= r.seconds then
            stats.arrived = stats.arrived + 1
            nlog("ride #%d: player %d arrives at %s (%s) after %.1f s (the train's real time %.1f s)", r.id, r.player,
                to.name, r.to, el, r.plan.seconds)
            notify(r.player, "info", ("NCART: %s. Doors opening."):format(to.name), 4000)
            fx(r, "drunk", 0.12, 2)
            over(r, "arrived")
            Wait(math.max(0, tonumber(ncfg.standMs) or 1200))
            stepOut(r, "arrival")
            return
        end
    end
end

-- ------------------------------------------------------------------ the ride in the hidden car (r29; the fallback)
local function carSeconds(r)
    return math.max(tonumber(ncfg.rideMinS) or 20.0,
        math.min(tonumber(ncfg.rideMaxS) or 110.0, r.plan.seconds * (tonumber(ncfg.rideScale) or 0.5)))
end

local function carStart(r)
    local playerId, plan = r.player, r.plan
    r.mode = "car"
    r.seconds = carSeconds(r)
    r.marks = milestones(r)
    r.seat = takeSeat(r)
    stats.inCar = stats.inCar + 1
    local fs, ts = NC.stations[r.from], NC.stations[r.to]
    nlog("ride #%d: player %d boards train %d of the %s at %s (%s, %.1f m from the boarding point; it leaves in %.1f s) for "
        .. "%s (%s, the %s): %s, the train's real time %.1f s, the ride %.1f s; seat %s (%s)", r.id, playerId, r.train,
        NC.lines[fs.line].name, fs.name, r.from, r.away or -1, r.left or 0, ts.name, r.to, NC.lines[ts.line].name,
        plan.same and ("%d stop%s on the way"):format(#plan.stops, #plan.stops == 1 and "" or "s") or
            ("%d legs by the train elevator"):format(#plan.legs), plan.seconds, r.seconds, tostring(r.seat or "none"), r.via)
    local stops = {}
    for _, m in ipairs(r.marks) do stops[#stops + 1] = { at = math.floor(m.at * 10 + 0.5) / 10, text = m.text, kind = m.kind } end
    TriggerClientEvent("crystal_palace:ncart:ride", playerId, {
        op = "start", mode = "car", id = r.id, from = r.from, to = r.to, fromName = fs.name, toName = ts.name, line = fs.line,
        toLine = ts.line, seconds = r.seconds, stops = stops, same = plan.same })
    local s = r.seat and SEATS[r.seat] or nil
    local spot = s and s.aisle or { x = LY.ride.x, y = LY.ride.y, z = LY.ride.z + 0.05, heading = LY.ride.yaw }
    local okT, refused = CrystalPalace.travel(playerId, { pos = spot, bucket = cfg.bucket, label = "the NCART car" },
        "ncart ride #" .. r.id .. " boarding", function(placed, reason)
            if rides[playerId] ~= r then return end
            if not placed then
                stats.failed = stats.failed + 1
                nlog("ride #%d: player %d could not be taken aboard: %s", r.id, playerId, tostring(reason))
                notify(playerId, "error", "NCART: boarding failed (" .. tostring(reason) .. ")")
                over(r, "boarding failed: " .. tostring(reason))
                return
            end
            r.boarded = GetGameTimer()
            sitDown(r)
            CreateThread(function() run(r) end)
        end, { settleMs = 12000 })
    if not okT then
        stats.failed = stats.failed + 1
        rides[playerId] = nil
        freeSeat(r)
        record(r, "boarding refused: " .. tostring(refused))
        TriggerClientEvent("crystal_palace:ncart:ride", playerId, { op = "end", id = r.id, why = "boarding refused" })
        nlog("player %d's ride (%s) refused: boarding refused: %s", playerId, tostring(r.via), tostring(refused))
        notify(playerId, "warning", "NCART: boarding refused: " .. tostring(refused), 5000)
        return false
    end
    return true
end

-- ------------------------------------------------------------------ r30: the ride in the real train
local function call(name, fn, ...)
    if type(fn) ~= "function" then return false, "this server has no " .. name end
    local okCall, res, why = pcall(fn, ...)
    if not okCall then return false, name .. " raised " .. tostring(res) end
    if res == false or res == nil then return false, name .. ": " .. tostring(why) end
    return true
end

-- ------------------------------------------------------------------ r42: the riders seen by everyone
local SCFG = type(ncfg.seats) == "table" and ncfg.seats or {}
local SEATED = SCFG.animate ~= false                        -- riders seen in the car by the others
local POSE = { x = tonumber(SCFG.x) or NC.SEAT_POSE and NC.SEAT_POSE.x or 1.47,
               z = tonumber(SCFG.z) or NC.SEAT_POSE and NC.SEAT_POSE.z or 0.02,
               yaw = tonumber(SCFG.yaw) or NC.SEAT_POSE and NC.SEAT_POSE.yaw or 90.0 }
local WALK = type(ncfg.walk) == "table" and ncfg.walk or {}      -- G in the train (each game gets it with its ride)
local WALK_ON = WALK.enabled ~= false
local framesOff = nil                                       -- why this server cannot (an Open77 without framed placements)
local STILL_LEFT_S = 2.0                                    -- a pose changes at a stop with at least this long left there

--- the frame a rider is placed in: their train's car, or -- bound for another line -- their own car's
local function frameOf(r)
    if r.sched.key then return NC.rideName(r.sched.key) end
    return NC.carName(NC.stations[r.from].line, r.train, r.sched.unit)
end

--- the rider's pose for the others now: in their seat, or standing where they stand
local function poseOf(r)
    if r.standing and r.spot then
        return SCFG.standProfile or "wait", { x = r.spot.x, y = r.spot.y, z = POSE.z }, r.spot.yaw
    end
    local q = NC.seatPose(r.seat31, POSE)
    return SCFG.profile or "chair", { x = q.x, y = q.y, z = q.z }, q.yaw
end

--- the rider put in the car for everyone. True, or false and why
local function poseOn(r)
    if not SEATED then return false, "config ncart.seats.animate is off" end
    if framesOff then return false, framesOff end
    local A = type(Open77) == "table" and Open77.animations or nil
    if type(A) ~= "table" or type(A.playAt) ~= "function" then return false, "no Open77.animations.playAt on this server" end
    local profile, at, yaw = poseOf(r)
    local opts = { frame = frameOf(r) }
    if not r.standing and type(SCFG.clip) == "string" and SCFG.clip ~= "" then opts.clip = SCFG.clip end
    local okC, state, why = pcall(A.playAt, r.player, profile, at, yaw, opts)
    if not okC then return false, "playAt raised " .. tostring(state) end
    if type(state) ~= "table" or not state.playbackId then
        if why == "invalid_options" then             -- an Open77 that predates frames names the option it does not know
            framesOff = "this server's Open77 has no framed placements"
            return false, framesOff
        end
        return false, tostring(why)
    end
    r.pose = { id = tostring(state.playbackId), standing = r.standing == true, x = at.x, y = at.y, yaw = yaw, frame = opts.frame }
    return true
end

local function poseOff(r, why)
    local q = r.pose
    if not q then return end
    r.pose = nil
    local A = type(Open77) == "table" and Open77.animations or nil
    if type(A) ~= "table" or type(A.stopAt) ~= "function" then return end
    local okC, ok, err = pcall(A.stopAt, q.id)
    if not okC or not ok then
        nlog("ride #%d: player %d's place in the car not let go (%s): %s", r.id, r.player, tostring(why), tostring(okC and err or ok))
    end
end

--- others in this rider's car or train now (their games hold new bodies back while it runs)
local function ridersAlong(r)
    for _, o in pairs(rides) do
        if o ~= r and o.mode == "train" and not o.ended and not o.ending and o.sched and
            (NC.stations[o.from].line == NC.stations[r.from].line and o.train == r.train or
             (o.sched.key ~= nil and o.sched.key == r.sched.key)) then return true end
    end
    return false
end

--- a pose that is not the one shown (stood up, sat down, walked elsewhere): shown once the car stands or nobody rides along
local function poseStep(r, T)
    if not r.pose or not r.poseNew then return end
    if ridersAlong(r) then
        local p = NC.rideAt(r.sched, T)
        if (p.speed or 0.0) > 0.01 then return end
        if p.kind == "line" and p.state == "dwell" then
            local tr = NC.trainAt(p.line, p.k, T)
            if tr and tr.left < STILL_LEFT_S then return end
        elseif p.kind == "traverse" or p.kind == "lift" then return end
    end
    r.poseNew = nil
    poseOff(r, "a new pose")
    local ok, why = poseOn(r)
    if ok then
        stats.posed = stats.posed + 1
        nlog("ride #%d: player %d is seen %s in %s", r.id, r.player, r.pose.standing and
            ("standing at %.1f %.1f, turned %.0f"):format(r.pose.x, r.pose.y, r.pose.yaw) or "in their seat", r.pose.frame)
    else
        stats.poseFails = stats.poseFails + 1
        nlog("ride #%d: player %d's new pose refused (%s): hidden from the others", r.id, r.player, tostring(why))
        call("players.setVisible", Open77.players.setVisible, r.player, false)
        r.hidden = true
    end
    -- the rider's own game draws them too: it is told which pose the others see now
    TriggerClientEvent("crystal_palace:ncart:seat", r.player, { id = r.id, ok = ok, again = true, anim = ok and r.pose.id or nil,
        standing = ok and r.pose.standing or nil, why = not ok and tostring(why) or nil })
end

--- the cars of riders bound for other lines: until it leaves its train such a car IS a car of it -- every game that draws
--- that train publishes the car's frame under the ride's name until then (client/ncart.lua)
local function carsSay(to)
    if not SEATED or framesOff then return end
    local list = {}
    for _, r in pairs(rides) do
        if r.mode == "train" and r.sched and r.sched.key and not r.ended and not r.ending then
            list[#list + 1] = { key = r.sched.key, line = NC.stations[r.from].line, k = r.train, u = r.sched.unit,
                                till = r.sched.Tdec }
        end
    end
    TriggerClientEvent("crystal_palace:ncart:cars", to or -1, { cars = list })
end

poseEnd = function(r, why)
    if r.pose then poseOff(r, why) end
end

--- the body out of the other games' sight, non-solid, held still (each lever's refusal logged; the ride goes on). r42: seen
--- again as soon as it is placed in the car (poseOn)
local function holdBody(r)
    local P, notes = Open77.players, {}
    local ok, why = call("players.setVisible", P.setVisible, r.player, false)
    r.hidden = ok
    if not ok then notes[#notes + 1] = "not hidden (" .. why .. ")" end
    ok, why = call("players.setGhosted", P.setGhosted, r.player, true, { autoClear = false })
    r.ghost = ok
    if not ok then notes[#notes + 1] = "not ghosted (" .. why .. ")" end
    ok, why = call("players.setFrozen", P.setFrozen, r.player, true)
    r.frozen = ok
    if not ok then notes[#notes + 1] = "not held still (" .. why .. ")" end
    return notes
end

--- r30.1: the body seen and solid again, still held where it is (first: a body let go while it is still non-solid
--- falls through the floor under it). r42: unseen: solid only -- it is shown on the platform (it may be behind the train on
--- the track, where the outside view had it)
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

--- the body let go (after solidBody, once the game has made it solid)
local function unholdBody(r)
    local notes = {}
    if r.frozen then
        local ok, why = call("players.setFrozen", Open77.players.setFrozen, r.player, false)
        if ok then r.frozen = false else notes[#notes + 1] = "still held (" .. why .. ")" end
    end
    return notes
end

--- the body seen, solid and free again at once (it is not moved: a stop, a game that cannot ride in the train)
local function freeBody(r)
    local notes = solidBody(r)
    for _, n in ipairs(unholdBody(r)) do notes[#notes + 1] = n end
    return notes
end

--- the body moved along with the car: onto the floor under the track where the car will be in LEAD_S (in the train
--- elevator: the bay's floor of the landing nearer the car)
local function hop(r)
    if r.hopBusy then
        r.hopSkipped = (r.hopSkipped or 0) + 1
        return
    end
    local p = NC.rideAt(r.sched, wallT() + LEAD_S)
    local dest = { x = p.x, y = p.y, z = p.floorZ + HOP_UP }
    if p.kind == "bay" or p.kind == "traverse" or p.kind == "lift" then dest.x, dest.y = NC.lift.bay.x, NC.lift.bay.y end
    local last = r.lastHop and r.lastHop.at
    if last and r.lastHop.kind == p.kind and
        math.sqrt((dest.x - last.x) ^ 2 + (dest.y - last.y) ^ 2 + (dest.z - last.z) ^ 2) < HOP_STILL_M then
        r.hopsStill = (r.hopsStill or 0) + 1       -- the car stands (a station, the bay): the body stays where it is
        return                                     -- (a new part of the ride -- the bay, the lift -- always moves it)
    end
    r.hopBusy = true
    local okCall, pending, why = pcall(Open77.players.teleport, r.player, dest, { fade = false, timeoutMs = 8000 })
    if not okCall or not pending then
        r.hopBusy = false
        r.hopFails = (r.hopFails or 0) + 1
        stats.hopFails = stats.hopFails + 1
        local reason = tostring(okCall and why or pending)
        if (r.hopFails or 0) <= 3 then
            nlog("ride #%d: player %d's body could not be moved with the car (%s, %s): %s", r.id, r.player, p.kind,
                fmtPos(dest), reason)
        end
        return
    end
    r.lastHop = { kind = p.kind, at = dest }
    CreateThread(function()
        local res, err = pending:await()
        r.hopBusy = false
        if res then
            r.hops = (r.hops or 0) + 1
            stats.hops = stats.hops + 1
        elseif rides[r.player] == r and not r.ending then
            r.hopFails = (r.hopFails or 0) + 1
            stats.hopFails = stats.hopFails + 1
            if r.hopFails <= 3 then
                nlog("ride #%d: player %d's body did not settle with the car (%s, %s): %s", r.id, r.player, p.kind,
                    fmtPos(dest), tostring(err))
            end
        end
    end)
end

--- r31: fall damage back once the ride's body has landed (the step out's landing watch over, 20 s at most)
local function shieldBack(r, now)
    if not r.shield then return end
    r.shield = false
    if now then
        if CrystalPalace.fallShield then CrystalPalace.fallShield(r.player, false) end
        return
    end
    CreateThread(function()
        local t0 = GetGameTimer()
        while CrystalPalace.landingOf and CrystalPalace.landingOf(r.player) and GetGameTimer() - t0 < 20000 do Wait(500) end
        if Open77.players.get(r.player) and CrystalPalace.fallShield then CrystalPalace.fallShield(r.player, false) end
    end)
end

--- r31: this server moves the body from now on (its watch found the body away from the car, or the game said so)
local function bodyToServer(r, why, fromGame)
    if r.body ~= "client" or r.ending then return end
    r.body = "server"
    if fromGame then stats.bodyGiven = stats.bodyGiven + 1 else stats.bodyTaken = stats.bodyTaken + 1 end
    nlog("ride #%d: player %d's body is moved by this server from now on (every %d ms): %s", r.id, r.player, HOP_MS, why)
    if not fromGame then
        TriggerClientEvent("crystal_palace:ncart:body", r.player, { id = r.id, mode = "server", why = why })
    end
end

--- r31: the game moves the body: is it with the car? (the server's view of the player's place against the car's floor)
local function watchBody(r, T)
    local pos = Open77.players.position(r.player)
    if not pos then return end
    local p = NC.rideAt(r.sched, T)
    local want = { x = p.x, y = p.y, z = p.z - (r.sched.dtrain or 0.58) }
    local d = dist3(pos, want)
    -- r34: in a train the body may ride in any of its cars (the front window's view puts it in the first): the nearest
    if p.kind == "line" and p.line and p.k then
        local tr = NC.trainAt(p.line, p.k, T)
        for u = 0, (NC.units or 1) - 1 do
            local ux, uy = NC.unitAt(p.line, tr.s, u, p.k)
            local w = { x = ux, y = uy, z = want.z }
            local du = dist3(pos, w)
            if du < d then d, want = du, w end
        end
    end
    r.watchN = (r.watchN or 0) + 1
    if d > (r.watchMax or 0) then r.watchMax = d end
    if d <= WATCH_M then
        r.watchMiss = 0
        return
    end
    r.watchMiss = (r.watchMiss or 0) + 1
    nlog("ride #%d: player %d's body is %.1f m from the car (%s %s; the car's floor at %s; %d/%d)", r.id, r.player, d, p.kind,
        fmtPos(pos), fmtPos(want), r.watchMiss, WATCH_MISSES)
    if r.watchMiss >= WATCH_MISSES then
        bodyToServer(r, ("its game left it %.0f m from the car %d times in a row"):format(d, r.watchMiss), false)
    end
end

--- r42: a ride's own thread. An error in it must not keep the rider in the train for good: it is logged, and rescue() is
--- their way out
local function guarded(r, what, fn, rescue)
    CreateThread(function()
        local ok, err = pcall(fn)
        if ok then return end
        stats.errors = stats.errors + 1
        nlog("ride #%d: ERROR in player %d's %s: %s", r.id, r.player, what, tostring(err))
        if r.ended then return end
        ok, err = pcall(rescue)
        if not ok then nlog("ride #%d: ERROR as player %d was let go: %s", r.id, r.player, tostring(err)) end
    end)
end
--- the last way out, when the end of a ride fails itself: the body let go, and put on the platform by Open77's own move
local function rescue(r)
    solidBody(r)
    unholdBody(r)
    shieldBack(r, true)
    local a = NC.stations[r.to].def.arrive
    if Open77.players.get(r.player) then
        pcall(Open77.players.teleport, r.player, { x = a.x, y = a.y, z = a.z }, { heading = a.heading, fade = true, timeoutMs = 12000 })
    end
    over(r, "an error here")
end

--- the end of a ride in the train: the body set down on the destination's platform (faded), seen, solid and free again,
--- then the game's view given back (op end)
local function trainEnd(r, outcome, place)
    if r.ending then return end
    r.ending = true
    guarded(r, "way out", function()
        -- 1. a move with the car still in flight lands first (two moves at once: the body ends where the later engine
        --    request puts it, and the move to the platform never settles)
        local t0 = GetGameTimer()
        while r.hopBusy and GetGameTimer() - t0 < 4000 do Wait(50) end
        local waited = GetGameTimer() - t0
        -- 2. the body seen and solid again while it is still held on the floor under the track, and the game's view
        --    told to let go under a fade (its player sees black, then their own eyes on the platform)
        if r.pose then
            poseOff(r, outcome)                              -- r42: out of the seat, and unseen until it is on the platform
            if not r.hidden then r.hidden = call("players.setVisible", Open77.players.setVisible, r.player, false) end
        end
        if r.sched.key then carsSay() end
        local notes = solidBody(r, true)
        TriggerClientEvent("crystal_palace:ncart:release", r.player, { id = r.id, why = outcome, place = place and true or false })
        nlog("ride #%d: player %d's ride in the train ends (%s): the body solid again%s, the view let go; %s in %d ms",
            r.id, r.player, outcome, #notes > 0 and (" (" .. table.concat(notes, "; ") .. ")") or "",
            place and "stepping out at " .. NC.stations[r.to].name or "let go", RELEASE_MS + math.floor(waited))
        Wait(RELEASE_MS)
        -- 3. the move to the platform (faded, its landing watched), then the body let go
        local function finish(placed)
            for _, n in ipairs(solidBody(r)) do notes[#notes + 1] = n end          -- r42: seen again, on the platform
            local n2 = unholdBody(r)
            for _, n in ipairs(n2) do notes[#notes + 1] = n end
            nlog("ride #%d: player %d's ride in the train is over (%s): the body moved by %s; %d moves by this server (%d failed, "
                .. "%d skipped, %d not needed: the car stood); the game's moves watched %d time(s), the body at most %.1f m from "
                .. "the car%s%s", r.id, r.player, outcome, r.body == "client" and "the game" or "this server", r.hops or 0,
                r.hopFails or 0, r.hopSkipped or 0, r.hopsStill or 0, r.watchN or 0, r.watchMax or 0,
                placed == false and "; NOT set down at the destination" or "",
                #notes > 0 and (" -- " .. table.concat(notes, "; ")) or "")
            over(r, outcome)
            shieldBack(r, false)
        end
        if place and Open77.players.get(r.player) then
            stepOut(r, outcome, finish)
        else
            finish(nil)
        end
    end, function() rescue(r) end)
end

--- r42: what Open77 says of a player it will know again in a moment (their game's next word on their place)
local SOON = { player_unavailable = true, player_not_ready = true, position_unavailable = true }
local function trainRun(r)
    local t0 = GetGameTimer()
    while rides[r.player] == r and r.ack == nil and GetGameTimer() - t0 < ACK_MS do Wait(100) end
    if rides[r.player] ~= r or r.ending then return end
    if r.ack ~= true then
        stats.fellBack = stats.fellBack + 1
        local notes = solidBody(r)
        Wait(RELEASE_MS)
        for _, n in ipairs(unholdBody(r)) do notes[#notes + 1] = n end
        nlog("ride #%d: player %d's game cannot ride in the train (%s): the hidden car instead%s", r.id, r.player,
            r.ack == false and tostring(r.ackWhy) or ("no answer in " .. ACK_MS .. " ms"),
            #notes > 0 and (" -- " .. table.concat(notes, "; ")) or "")
        shieldBack(r, true)
        carStart(r)
        return
    end
    stats.inTrain = stats.inTrain + 1
    r.body = (r.ackBody == "client" and BODY_MODE == "client") and "client" or "server"
    if r.body == "client" then stats.bodyClient = stats.bodyClient + 1 end
    nlog("ride #%d: player %d's game rides in the train (%s); the body moved by %s", r.id, r.player,
        tostring(r.ackWhy or "its view in the car"), r.body == "client" and ("its game, every frame (watched every %d ms: %.0f m "
        .. "from the car %d times in a row and this server moves it)"):format(WATCH_MS, WATCH_M, WATCH_MISSES)
        or (("this server every %d ms"):format(HOP_MS) .. (BODY_MODE == "client" and " (the game does not move it)" or "")))
    -- r42: in their seat for everyone, now that their game has put the body on the car's floor and its view in the car
    -- (placed first, that game would lose the seated body as it moves the rider onto the train)
    local seated, seatWhy = poseOn(r)
    local tSeat = GetGameTimer()
    while not seated and SOON[seatWhy] and GetGameTimer() - tSeat < 4000 and rides[r.player] == r and not r.ending do
        Wait(200)
        seated, seatWhy = poseOn(r)
    end
    if rides[r.player] ~= r or r.ending then return end
    if seated then
        stats.seated = stats.seated + 1
        local okV, whyV = call("players.setVisible", Open77.players.setVisible, r.player, true)
        if okV then r.hidden = false else nlog("ride #%d: player %d placed in the car but still hidden (%s)", r.id, r.player, whyV) end
        nlog("ride #%d: player %d is seen by everyone in seat %d of %s (%.2f m along, turned %.0f)", r.id, r.player,
            r.seat31 and r.seat31.slot or 0, r.pose.frame, r.pose.y, r.pose.yaw)
        if r.sched.key then carsSay() end
    elseif SEATED then
        once("unseen:" .. tostring(seatWhy), "riders are not seen by the others in the train: %s -- hidden for the ride",
            tostring(seatWhy))
    end
    TriggerClientEvent("crystal_palace:ncart:seat", r.player, { id = r.id, ok = seated == true, anim = r.pose and r.pose.id or nil,
                                                               why = not seated and tostring(seatWhy) or nil })
    local marks, nextM = r.marks, 1
    local to = NC.stations[r.to]
    notify(r.player, "info", ("NCART: doors closing. %s  (E twice: skip to %s)"):format(
        #marks > 0 and ("Next: " .. marks[1].text) or ("Next: " .. to.name), to.name), 6000)
    local lastHop, lastWatch = -math.huge, GetGameTimer()
    while rides[r.player] == r and not r.ending do
        if not Open77.players.get(r.player) then
            stats.left = stats.left + 1
            nlog("ride #%d: player %d left the server during the ride", r.id, r.player)
            over(r, "player left the server")
            return
        end
        local T = wallT()
        local el = T - r.sched.Tb
        while nextM <= #marks and el >= marks[nextM].at do
            local m = marks[nextM]
            nlog("ride #%d: player %d at %.1f s: %s%s", r.id, r.player, el, m.kind == "pass" and "passing " or "", m.text)
            notify(r.player, "info", ("NCART: %s%s"):format(m.kind == "pass" and "passing " or "", m.text),
                (m.kind == "stop" or m.kind == "pass") and 4000 or 5000)
            nextM = nextM + 1
        end
        if T >= r.sched.T1 then
            stats.arrived = stats.arrived + 1
            nlog("ride #%d: player %d arrives at %s (%s) in train %d after %.1f s (the timetable's %.1f s)", r.id, r.player,
                to.name, r.to, r.sched.k2 or r.train, (GetGameTimer() - r.started) / 1000, r.seconds)
            notify(r.player, "info", ("NCART: %s. Doors opening."):format(to.name), 4000)
            trainEnd(r, "arrived", true)
            return
        end
        poseStep(r, T)
        if r.body == "client" then
            if GetGameTimer() - lastWatch >= WATCH_MS then
                lastWatch = GetGameTimer()
                watchBody(r, T)
            end
        elseif GetGameTimer() - lastHop >= HOP_MS then
            lastHop = GetGameTimer()
            hop(r)
        end
        Wait(250)
    end
end

function trainStart(r)
    local fs, ts = NC.stations[r.from], NC.stations[r.to]
    local stops = {}
    for _, m in ipairs(r.marks) do stops[#stops + 1] = { at = math.floor(m.at * 10 + 0.5) / 10, text = m.text, kind = m.kind } end
    local notes = holdBody(r)
    r.shield = CrystalPalace.fallShield and CrystalPalace.fallShield(r.player, true) or false   -- r31: no fall damage aboard
    if not r.shield then notes[#notes + 1] = "fall damage left on" end
    if #notes > 0 then nlog("ride #%d: player %d's body: %s", r.id, r.player, table.concat(notes, "; ")) end
    TriggerClientEvent("crystal_palace:ncart:ride", r.player, {
        op = "start", mode = "train", id = r.id, from = r.from, to = r.to, fromName = fs.name, toName = ts.name,
        line = fs.line, toLine = ts.line, k = r.train, Tb = r.Tb, seconds = r.seconds, stops = stops, same = r.plan.same,
        body = BODY_MODE, unit = r.sched.unit, seat = r.seat31, seated = (SEATED and not framesOff) or nil,
        showSelf = SCFG.showSelf ~= false, perBench = NC.seatsOf().perBench, sync = tonumber(ncfg.viewSync) or 1,
        walk = WALK_ON and WALK or nil })
    guarded(r, "ride", function() trainRun(r) end, function() trainEnd(r, "an error here", true) end)
end

--- a player asks to ride from the platform they stand on to `toText`. Returns true, or false and why.
local function board(playerId, toText, fromText, via)
    playerId = tonumber(playerId)
    stats.asked = stats.asked + 1
    local function refuse(why)
        stats.refused = stats.refused + 1
        nlog("player %d's ride (%s) refused: %s", playerId or -1, tostring(via), why)
        if playerId then
            TriggerClientEvent("crystal_palace:ncart:refused", playerId, { why = why })
            notify(playerId, "warning", "NCART: " .. why, 5000)
        end
        return false, why
    end
    if not NC.ok then return refuse("NCART is not in this build") end
    if not playerId or playerId == 0 then return refuse("in game only") end
    if rides[playerId] then return refuse("already riding (ride #" .. rides[playerId].id .. ")") end
    local since = lastRide[playerId] and (GetGameTimer() - lastRide[playerId]) or math.huge
    if since < (tonumber(ncfg.cooldownMs) or 4000) then return refuse("one moment: the doors are still closing") end
    local to = stationOf(toText)
    if not to then return refuse(("no station called %q"):format(tostring(toText))) end
    local pos = Open77.players.position(playerId)
    if not pos then return refuse("no position yet") end
    local from, away = platformOf(pos)
    if fromText then
        local asked = stationOf(fromText)
        if asked and asked ~= from then
            return refuse(("you are not on the %s platform"):format(NC.stations[asked].name))
        end
    end
    if not from then return refuse("stand on an NCART platform to board") end
    if from == to then return refuse("you are already at " .. NC.stations[to].name) end
    local T = wallT()
    local k, left, doors = NC.dwellingAt(from, T)
    if not k then
        local kk, leftAgo = NC.dwellingAt(from, T - (tonumber(ncfg.graceS) or 3.0))
        if kk then
            k, left = kk, 0
            nlog("player %d pressed in time for the train that just left %s (train %d)", playerId, from, kk)
        else
            local w = NC.nextArrival(from, T)
            return refuse(("no train at the platform: the next one in %d s"):format(math.ceil(w or 0)))
        end
    end
    local plan, why = NC.plan(from, to)
    if not plan then return refuse(tostring(why)) end
    local r = { id = nextId, player = playerId, from = from, to = to, plan = plan, train = k, started = GetGameTimer(),
                via = via, Tb = T, left = left, away = away }
    local sch, swhy = nil, nil
    local seat, seat2 = nil, nil
    if RIDE_MODE == "train" then
        -- r31: a seat first -- the train elevator's riders in the last car; r42: the line's own from the front car back
        local fl = NC.stations[from].line
        local cars = {}
        if plan.same then for u = 0, NC.units - 1 do cars[#cars + 1] = u end else cars[1] = NC.units - 1 end
        for _, u in ipairs(cars) do
            local slot = seatFree(fl, k, u)
            if slot then seat = { line = fl, k = k, u = u, slot = slot } break end
        end
        if not seat then
            local w = NC.nextArrival(from, T + (left or 0) + 1.0)
            nlog("player %d: train %d of the %s is full at %s (%d seat(s) in the car(s) a ride to %s can take)", playerId, k,
                NC.lines[fl].name, from, #cars * NC.seatsOf().car, to)
            return refuse(("this train is full (%d seats) -- wait for the next one%s"):format(#cars * NC.seatsOf().car,
                w and (" (in %d s)"):format(math.ceil(w + (left or 0) + 1.0)) or ""))
        end
        sch, swhy = NC.rideSchedule(from, to, k, T, seat.u)
        if not sch and swhy == "far track" then
            -- r32: the far track's train stays on its line; the train elevator's spur meets the near track (A)
            local w = NC.nextArrival(from, T, 1)
            nlog("player %d: train %d (track %s) of the %s at %s does not go to the train elevator: a ride to %s (the %s) "
                .. "takes the near track's train (train 1, at %s in %.0f s)", playerId, k, NC.trackName(fl, k),
                NC.lines[fl].name, from, to, NC.lines[NC.stations[to].line].name, from, w or -1)
            return refuse(("this train stays on the %s -- for the %s take the near track's train (in %d s)"):format(
                NC.lines[fl].name, NC.lines[NC.stations[to].line].name, math.ceil(w or 0)))
        end
        if not sch then nlog("player %d: no ride in the train from %s to %s (%s): the hidden car instead", playerId, from, to,
            tostring(swhy)) end
        if sch and not sch.same and sch.k2 then
            local tl = NC.stations[to].line
            local slot2 = seatFree(tl, sch.k2, NC.units - 1)
            if not slot2 then
                nlog("player %d: the %s's train %d (the one a ride to %s changes into) is full", playerId, NC.lines[tl].name,
                    sch.k2, to)
                return refuse(("the %s train you would change into is full -- wait for the next one"):format(NC.lines[tl].name))
            end
            seat2 = { line = tl, k = sch.k2, u = NC.units - 1, slot = slot2 }
        end
    end
    nextId = nextId + 1
    rides[playerId] = r
    stats.started = stats.started + 1
    local fs, ts = NC.stations[from], NC.stations[to]
    if sch then
        r.mode, r.sched, r.seconds, r.marks = "train", sch, sch.T1 - T, sch.marks
        seatTake(r, seat.line, seat.k, seat.u, seat.slot)
        if seat2 then seatTake(r, seat2.line, seat2.k, seat2.u, seat2.slot) end
        local side, j = NC.seatSlot(seat.slot)
        r.seat31 = { u = seat.u, slot = seat.slot, side = side, j = j }
        nlog("ride #%d: player %d's seat: car %d of train %d, the %s side, seat %d of %d%s; %d seat(s) taken in all", r.id,
            playerId, seat.u + 1, k, side > 0 and "right" or "left", j + 1, NC.seatsOf().perSide,
            seat2 and (", and one in train %d of the %s (car %d)"):format(seat2.k, NC.lines[seat2.line].name, seat2.u + 1) or "",
            seatsTaken())
        nlog("ride #%d: player %d boards train %d (track %s) of the %s at %s (%s, %.1f m from the boarding point; it leaves "
            .. "in %.1f s) for %s (%s, the %s): %s, in the train: %.1f s (%s)", r.id, playerId, k, NC.trackName(fs.line, k),
            NC.lines[fs.line].name, fs.name, from,
            away or -1, left or 0, ts.name, to, NC.lines[ts.line].name,
            plan.same and ("%d stop%s on the way"):format(#plan.stops, #plan.stops == 1 and "" or "s") or
                (sch.join and ("by the train elevator, then onto the %s %s"):format(NC.lines[ts.line].name,
                    sch.join == "couple" and "coupled on behind its train" or "alone, express")
                 or ("by the train elevator, changing to train %d of the %s"):format(sch.k2 or 0, NC.lines[ts.line].name)),
            r.seconds, via)
        trainStart(r)
    else
        r.mode = "car"
        carStart(r)
    end
    return true
end
CrystalPalace.ncartBoard = board

RegisterNetEvent("crystal_palace:ncart:board", function(msg)
    local id = tonumber(source)
    if not id then return end
    if type(msg) ~= "table" or type(msg.to) ~= "string" or #msg.to > 40 or (msg.from ~= nil and type(msg.from) ~= "string") then
        nlog("player %d sent a malformed ride request: dropped", id)
        return
    end
    board(id, msg.to, msg.from, "the destinations list")
end)

-- r30: the game's word on its view in the train (ok, or why not), a skip to the destination (E twice), a view lost
local function rideOf(id, msg, what)
    local r = id and rides[id]
    if type(msg) ~= "table" or not r or r.mode ~= "train" or tonumber(msg.id) ~= r.id then
        nlog("player %d sent a stray ncart %s (%s): dropped", id or -1, what, type(msg) == "table" and tostring(msg.id) or type(msg))
        return nil
    end
    return r
end

RegisterNetEvent("crystal_palace:ncart:view", function(msg)
    local id = tonumber(source)
    local r = rideOf(id, msg, "view answer")
    if not r or r.ack ~= nil then return end
    r.ack = msg.ok == true
    r.ackWhy = type(msg.why) == "string" and msg.why:sub(1, 160) or nil
    r.ackBody = (msg.body == "client") and "client" or "server"           -- r31: the game moves the body itself
end)

-- r31: the game cannot move the body any more (its moves refused): this server moves it from now on
RegisterNetEvent("crystal_palace:ncart:body", function(msg)
    local id = tonumber(source)
    local r = rideOf(id, msg, "word on the body")
    if not r or r.ending then return end
    if msg.mode == "server" then
        bodyToServer(r, "its game says: " .. (type(msg.why) == "string" and msg.why:sub(1, 160) or "?"), true)
    end
end)

-- r42: a rider stands up in the car (G), walks and stops somewhere else, or sits down again: their pose for the others
RegisterNetEvent("crystal_palace:ncart:stand", function(msg)
    local id = tonumber(source)
    local r = rideOf(id, msg, "stand")
    if not r or not r.ack or r.ending then return end
    local up = msg.up == true
    if up and not WALK_ON then
        nlog("ride #%d: player %d may not stand up (config ncart.walk.enabled = false)", r.id, id)
        return
    end
    local x, y, yaw = tonumber(msg.x), tonumber(msg.y), tonumber(msg.yaw)
    local was = r.standing == true
    if up and x and y and yaw and x == x and y == y and yaw == yaw and math.abs(yaw) < 1e4 then
        local cx, cy = NC.walkClamp(math.max(-3.0, math.min(3.0, x)), math.max(-11.0, math.min(11.0, y)))
        r.spot = { x = cx, y = cy, yaw = ((yaw + 180.0) % 360.0) - 180.0 }
    elseif up then
        return
    end
    r.standing = up
    r.poseNew = true
    if up ~= was then
        if up then stats.stood = stats.stood + 1 end
        nlog("ride #%d: player %d %s (%s)", r.id, id, up and ("stands up in the car at %.1f %.1f"):format(r.spot.x, r.spot.y)
            or "sits down again", r.pose and (ridersAlong(r) and "the others see it at the next stop" or "seen at once")
            or "unseen by the others")
    end
end)

-- r42: a game that has just started asks which riders' cars ride in which trains
RegisterNetEvent("crystal_palace:ncart:cars?", function()
    local id = tonumber(source)
    if id then carsSay(id) end
end)

RegisterNetEvent("crystal_palace:ncart:skip", function(msg)
    local id = tonumber(source)
    local r = rideOf(id, msg, "skip")
    if not r or not r.ack or r.ending then return end
    stats.skipped = stats.skipped + 1
    nlog("ride #%d: player %d skips to %s (%s) after %.1f s of %.1f", r.id, id, NC.stations[r.to].name, r.to,
        (GetGameTimer() - r.started) / 1000, r.seconds)
    trainEnd(r, "skipped to the destination", true)
end)

RegisterNetEvent("crystal_palace:ncart:lost", function(msg)
    local id = tonumber(source)
    local r = rideOf(id, msg, "lost view")
    if not r or r.ending then return end
    stats.lost = stats.lost + 1
    local why = type(msg.why) == "string" and msg.why:sub(1, 160) or "?"
    nlog("ride #%d: player %d's game lost its view in the train (%s)", r.id, id, why)
    trainEnd(r, "the view was lost: " .. why, not why:find("player_died", 1, true))
end)

RegisterCommand(ncfg.command or "ncart", function(src, args)
    local id = tonumber(src)
    if not id or id == 0 then
        nlog("/%s is for players on a platform; the console has /cp_ncart", ncfg.command or "ncart")
        return
    end
    local want = table.concat(type(args) == "table" and args or {}, " ")
    if want == "" then
        local pos = Open77.players.position(id)
        local here = pos and platformOf(pos)
        local names = {}
        for _, lid in ipairs(NC.order) do
            for _, stp in ipairs(NC.lines[lid].stops) do names[#names + 1] = stp.id .. " " .. stp.name end
        end
        notify(id, "info", ("NCART%s: /%s <station>  --  %s"):format(here and (" at " .. NC.stations[here].name) or "",
            ncfg.command or "ncart", table.concat(names, ", ")), 12000)
        return
    end
    board(id, want, nil, "/" .. (ncfg.command or "ncart"))
end, false)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    local r = id and rides[id]
    if r then
        stats.left = stats.left + 1
        nlog("ride #%d: player %d dropped during the ride", r.id, id)
        over(r, "player dropped")
    end
    if id then lastRide[id] = nil end
    if r and r.sched and r.sched.key then carsSay() end
end)

AddEventHandler("onResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    for _, r in pairs(rides) do
        nlog("ride #%d: the resource stops during player %d's ride: stepping them out at %s", r.id, r.player, r.to)
        standUp(r, "the resource stopped")
        poseEnd(r, "the resource stopped")
        if r.mode == "train" and not r.ended then
            -- r30.1: no time left to wait -- seen and solid first, then free, and moved to the destination's platform
            local notes = freeBody(r)
            shieldBack(r, true)
            local a = NC.stations[r.to].def.arrive
            local okC, pending, why = pcall(Open77.players.teleport, r.player, { x = a.x, y = a.y, z = a.z },
                { heading = a.heading, fade = true, timeoutMs = 12000 })
            nlog("ride #%d: player %d's body seen, solid and free again%s; moved to %s: %s", r.id, r.player,
                #notes > 0 and (" (" .. table.concat(notes, "; ") .. ")") or "", NC.stations[r.to].name,
                (okC and pending) and "asked" or ("REFUSED: " .. tostring(okC and why or pending)))
        end
    end
end)

-- ------------------------------------------------------------------ r31: the doors, on this server's word
-- "make sure you properly sync the trains doors between players with the rust server" (the owner, 2026-11-30). Every
-- doorsMs this server reads each station's doors from the timetable on its own clock: the train standing there and its
-- doors (open; closing -- doorsClose before it leaves) or none (closed). Every change goes to every game at once
-- (crystal_palace:ncart:doors): the station, the train, the state, this server's time of the change and the moment the
-- train leaves -- from which each game times the platform screen doors' leaves on the same clock (client/ncart_fx.lua).
-- A game that starts asks for them all (crystal_palace:ncart:doors?, at most once in 5 s each). Logged: the first change,
-- every 10 minutes the changes and the messages sent; a send that fails (once a minute).
local DOORS_MS = math.max(50, math.floor(tonumber(ncfg.doorsMs) or 200))
local doorNow, doorSeq = {}, 0
local dstats = { changes = 0, sent = 0, failed = 0, asked = 0, refusedAsk = 0 }
local doorAsked = {}

local function doorRead(sid, T)
    local k, left, open = NC.dwellingAt(sid, T)
    if not k then return nil, "closed", nil end
    return k, open and "open" or "closing", T + left
end

local function doorMsg(sid, d)
    local line = NC.stations[sid].line
    -- r32: the track the train stands on (B: the far track -- the platform screen doors stay shut) and its dwell
    return { st = sid, line = line, k = d.k, state = d.state, T = d.T, leave = d.leave, lastLeave = d.lastLeave, seq = d.seq,
             track = d.k and NC.trackName(line, d.k) or nil, dwell = d.k and NC.dwellOf(line, d.k) or nil }
end

CreateThread(function()
    if not NC.ok then return end
    local lastSummary, first = GetGameTimer(), true
    while true do
        local T = wallT()
        for sid in pairs(NC.stations) do
            local k, state, leave = doorRead(sid, T)
            local d = doorNow[sid]
            if d == nil or d.state ~= state or d.k ~= k then
                doorSeq = doorSeq + 1
                local nd = { k = k, state = state, T = T, leave = leave or (d and d.leave), seq = doorSeq,
                             lastLeave = (state == "closed" and d and d.leave) or nil }
                doorNow[sid] = nd
                if d ~= nil then                              -- the first read is the state, not a change
                    dstats.changes = dstats.changes + 1
                    local ok, res, why = pcall(TriggerClientEvent, "crystal_palace:ncart:doors", -1, doorMsg(sid, nd))
                    if ok and res ~= false then
                        dstats.sent = dstats.sent + 1
                        if first then
                            first = false
                            nlog("doors: the first change sent to every game: %s's doors %s (train %s, track %s, it leaves "
                                .. "at %.2f; read every %d ms)", sid, state, tostring(k),
                                k and NC.trackName(NC.stations[sid].line, k) or "-", nd.leave or -1, DOORS_MS)
                        end
                    else
                        dstats.failed = dstats.failed + 1
                        once("doorsend", "doors: sending a change failed: %s", tostring(ok and why or res))
                    end
                end
            end
        end
        if GetGameTimer() - lastSummary >= 600000 then
            lastSummary = GetGameTimer()
            nlog("doors: %d changes, %d sent to every game, %d failed; %d games asked for them all (%d too soon)",
                dstats.changes, dstats.sent, dstats.failed, dstats.asked, dstats.refusedAsk)
        end
        Wait(DOORS_MS)
    end
end)

RegisterNetEvent("crystal_palace:ncart:doors?", function(msg)
    local id = tonumber(source)
    if not id or not NC.ok then return end
    local now = GetGameTimer()
    if doorAsked[id] and now - doorAsked[id] < 5000 then dstats.refusedAsk = dstats.refusedAsk + 1 return end
    doorAsked[id] = now
    dstats.asked = dstats.asked + 1
    local all = {}
    for sid, d in pairs(doorNow) do all[#all + 1] = doorMsg(sid, d) end
    local ok, res, why = pcall(TriggerClientEvent, "crystal_palace:ncart:doorsAll", id, { T = wallT(), doors = all })
    if not ok or res == false then once("doorsall", "doors: the snapshot to player %d failed: %s", id, tostring(ok and why or res))
    else nlog("doors: player %d's game (%s) asked for every station's doors: %d sent", id,
        type(msg) == "table" and tostring(msg.v) or "?", #all) end
end)

--- r31: the doors this server has sent last, a station's (or nil)
function CrystalPalace.ncartDoors(sid) return doorNow[sid] end

--- r31: the player is riding NCART (in the train or the hidden car): their body is the palace's own doing -- the guards,
--- the hotel and the left-behind watch leave it alone
function CrystalPalace.ncartAway(playerId)
    local r = rides[tonumber(playerId) or -1]
    return r ~= nil and not r.ended
end

--- the trains of every line now, the rides, the counts
function CrystalPalace.ncartStatus()
    local T, server = wallT()
    local out = { ("NCART %s on %s (T %.1f): rides asked %d, refused %d, started %d, arrived %d, walked off %d, left %d, failed %d"
        .. ", errors %d; rides %s: in the train %d, in the car %d (fell back %d), skipped %d, views lost %d, body moves %d (%d failed); "
        .. "the body moved by the game in %d ride(s) (taken over %d, given back %d)")
        :format(VERSION, server and "the server's wall clock" or "os.time()", T, stats.asked, stats.refused, stats.started,
            stats.arrived, stats.walkedOff, stats.left, stats.failed, stats.errors, RIDE_MODE == "train" and "in the train" or "in the car",
            stats.inTrain, stats.inCar, stats.fellBack, stats.skipped, stats.lost, stats.hops, stats.hopFails, stats.bodyClient,
            stats.bodyTaken, stats.bodyGiven),
        ("  seats: %d taken (%d a car, %d a train); doors: %d changes sent to every game (%d failed), %d snapshots asked")
        :format(seatsTaken(), NC.seatsOf().car, NC.seatsOf().train, dstats.sent, dstats.failed, dstats.asked),
        ("  riders seen by the others in the car: %s; %d placed in their seat, stood up %d time(s), %d change(s) of pose shown "
        .. "(%d refused)"):format(not SEATED and "off (config ncart.seats.animate)" or (framesOff and ("no (" .. framesOff .. ")")
            or "yes"), stats.seated, stats.stood, stats.posed, stats.poseFails) }
    for _, lid in ipairs(NC.order) do
        local ln = NC.lines[lid]
        local parts = {}
        for k = 1, ln.trains do
            local tr = NC.trainAt(lid, k, T)
            parts[#parts + 1] = ("%d (track %s) %s %s %.0fs"):format(k, tr.track or "A", tr.state == "dwell" and "at" or "to",
                NC.stations[tr.station].name, tr.left)
        end
        out[#out + 1] = ("  %s (%d stops, a lap %.0f s, %s): %s"):format(ln.name, #ln.stops, ln.cycle,
            ln.double and ("two tracks, a train on each, half a lap apart (B stands %.1f s a stop)"):format(NC.dwellOf(lid, 2))
                or ("a train every %.0f s"):format(ln.headway), table.concat(parts, "; "))
    end
    local n = 0
    for _, r in pairs(rides) do
        n = n + 1
        out[#out + 1] = ("  ride #%d: player %d %s -> %s, %.0f of %.0f s, %s"):format(r.id, r.player, r.from, r.to,
            (GetGameTimer() - r.started) / 1000, r.seconds or 0, r.mode == "train" and ("in the train (%s, the body moved by %s, "
                .. "%d moves)"):format(r.ack == nil and "waiting for the game" or (r.ack and "its view" or "no view"),
                r.body == "client" and "its game" or "this server", r.hops or 0)
                or ("seat " .. tostring(r.seat or "-")))
    end
    for i = math.max(1, #finished - 4), #finished do
        local f = finished[i]
        out[#out + 1] = ("  done #%d: player %d %s -> %s: %s after %.0f s"):format(f.id, f.player, f.from, f.to, f.outcome, f.seconds)
    end
    return out, n
end

RegisterCommand("cp_ncart", function(src)
    local lines = CrystalPalace.ncartStatus()
    for _, l in ipairs(lines) do nlog("%s", l) end
    local id = tonumber(src)
    if id and id > 0 then notify(id, "info", lines[1], 8000) end
end, false)

if not NC.ok then
    nlog("%s: this build's layout has no NCART: rides are off", VERSION)
else
    local n = 0
    for _ in pairs(NC.stations) do n = n + 1 end
    local L = NC.lift
    nlog("%s: %d lines, %d stations, %d seats in the car (sector %s); trains %.0f m/s, %.1f m/s2, %.0f s at a stop; rides "
        .. "%s (in the car x%.2f between %.0f and %.0f s); the train elevator %s", VERSION, #NC.order, n, #SEATS, LY.ride.sector,
        NC.speed, NC.accel, NC.dwell, RIDE_MODE == "train" and (BODY_MODE == "client" and
            "in the train (the body moved by the rider's game every frame; by this server every " .. HOP_MS .. " ms if not)" or
            ("in the train (the body moved by this server every " .. HOP_MS .. " ms)")) or "in the hidden car", tonumber(ncfg.rideScale) or 0.5, tonumber(ncfg.rideMinS) or 20, tonumber(ncfg.rideMaxS) or 110,
        L and ("joins " .. #NC.order .. " lines (landings " .. table.concat((function()
            local t = {}
            for _, lid in ipairs(NC.order) do t[#t + 1] = ("%s %.1f"):format(lid, L.landings[lid] or -1) end
            return t
        end)(), ", ") .. ")") or "is not in this build")
    -- r32: each line's tracks (A: the platforms'; B: the far track beside it) -- one train on each
    local tparts = {}
    for _, lid in ipairs(NC.order) do
        local ln = NC.lines[lid]
        if ln.double then
            local B = ln.tracks[2]
            tparts[#tparts + 1] = ("%s: A %.1f m, B %.1f m (%.1f m %s), a lap %.1f s, B stands %.2f s a stop"):format(lid,
                ln.L, B.L, math.abs(ln.tB or 0), (ln.tB or 0) < 0 and "outside" or "inside", ln.cycle, B.dwell)
        else
            tparts[#tparts + 1] = ("%s: one track, %d train(s)"):format(lid, ln.trains)
        end
    end
    nlog("tracks: %s; a train on each track, B's half a lap after A's; to another line: the near track's (A) train",
        table.concat(tparts, "; "))
end
