-- Crystal Palace (server): the shuttle between NCX Spaceport and the Sky Port.
--
-- r42 (0.42.0): /shuttle flies the rocket ride (server/rocket.lua, client/rocket.lua): the player sits in the rocket and rides
-- it, up or down, seen from inside. What follows here is the way flights went before -- the docked cabin, a seat in it, the
-- messages -- and is kept for a game that cannot fly the ride, and for config.rocket.shuttle = false.
--
-- /shuttle (everyone; also /cp_shuttle) at NCX Spaceport (the terminal where the flight down lands, the gate or the
-- pad: config.ncx): you are taken aboard shuttle CP-7 -- its cabin is
-- docked at the Sky Port, in the station's bucket -- sat down in a seat, and fly up: countdown, liftoff, orbit,
-- docking, about 33 s of messages and a little shaking. Then you stand up and walk out through the airlock and the
-- gangway onto the Sky Deck.
-- /shuttle anywhere on the station (config.shuttle.boardAnywhere; else only at the Sky Port): aboard, seated, undock,
-- re-entry, touchdown, you stand up and land at NCX (about 31 s). Walking out of the cabin (further than cabinRadius,
-- cabinMisses looks in a row) or disconnecting during a flight cancels it. A cabin that cannot be reached does not
-- stop a flight: it flies without it and lands (down) or docks at the Sky Port (up). A seat that cannot be taken
-- does not stop it either: the player flies standing in the aisle. A landing that fails is tried again. Every step of
-- every flight is logged with its id.
-- r28 (0.20.0): three shuttles, one at each of the Sky Port's docks (layout.skyport.docks, config.shuttle.docks): each
-- dock's cabin and its 44 seats are dock 1's turned about the station's axis. A flight down boards the cabin of the dock
-- nearest the player; flights up take the docks in turn (the next with a free seat). Aboard is any of the three cabins'
-- sectors (SH, SHB, SHC) or within cabinRadius of the flight's own cabin.
local cfg = CrystalPalace.config
local scfg = cfg.shuttle
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos

local flights = {}      -- playerId -> flight
local lastFlight = {}   -- playerId -> GetGameTimer() when their last flight ended
local nextId = 1
local finished = {}     -- the last 20 flights, for cp_status
local fxWarned = false

local function record(f, outcome)
    finished[#finished + 1] = { id = f.id, player = f.player, dir = f.dir, outcome = outcome,
        seconds = (GetGameTimer() - f.started) / 1000, seat = f.seatName }
    if #finished > 20 then table.remove(finished, 1) end
end

local function screenFx(playerId, fx, flightId)
    if not fx then return end
    if type(Open77.effects) ~= "table" or type(Open77.effects.screen) ~= "function" then
        if not fxWarned then
            fxWarned = true
            log("shuttle: no Open77.effects.screen on this server: flights run without the shaking")
        end
        return
    end
    local okCall, ok, reason = pcall(Open77.effects.screen, playerId, fx.name, { strength = fx.strength, duration = fx.duration })
    if not okCall or not ok then
        log("shuttle #%d: screen effect %s for player %d not shown: %s", flightId, fx.name, playerId,
            tostring(okCall and reason or ok))
    end
end

-- ------------------------------------------------------------------ seats
-- The cabin's seats (config.shuttle.seats): rows from the nose, A/D at the windows, B/C on the aisle. Each has the
-- point where the chair posture goes (anchor) and the aisle point beside it where boarding puts the player.
local seatCfg = type(scfg.seats) == "table" and scfg.seats or { enabled = false }

-- r28: the docks -- each with its cabin point (dock 1's, cfg.station.cabin, turned about the axis) and cabin sector
local DOCKS = {}
do
    local sp = type(CrystalPalace.layout.skyport) == "table" and CrystalPalace.layout.skyport or nil
    local c0 = cfg.station.cabin
    local centre = sp and sp.centre or { x = c0.x, y = c0.y }
    for _, d in ipairs(sp and sp.docks or {}) do
        if scfg.docks ~= false or d.n == 1 then
            local a = math.rad(tonumber(d.rot) or 0)
            local ca, sa = math.cos(a), math.sin(a)
            local function turn(x, y) local dx, dy = x - centre.x, y - centre.y return centre.x + dx * ca - dy * sa, centre.y + dx * sa + dy * ca end
            local cx, cy = turn(c0.x, c0.y)
            DOCKS[#DOCKS + 1] = { n = d.n, rot = tonumber(d.rot) or 0, turn = turn, sector = d.cabin or "SH",
                                  cabin = { x = cx, y = cy, z = c0.z, heading = ((c0.heading or 0) + (tonumber(d.rot) or 0)) % 360 } }
        end
    end
    if #DOCKS == 0 then
        DOCKS[1] = { n = 1, rot = 0, turn = function(x, y) return x, y end, sector = "SH",
                     cabin = { x = c0.x, y = c0.y, z = c0.z, heading = c0.heading or 0 } }
    end
end
local CABIN_SECTORS = {}
for _, d in ipairs(DOCKS) do CABIN_SECTORS[d.sector] = d end
local nextUpDock = 1     -- flights up take the docks in turn
local SEATS = {}          -- index -> { name, x, y, anchor = {x,y,z}, aisle = {x,y,z,heading}, yaw, order }
local seatOf = {}         -- seat index -> flight (or a /cp_seat trial) holding it
local seatNote = nil      -- why seating is not available (said once per reason)

local function buildSeats()
    SEATS = {}
    if seatCfg.enabled == false or type(seatCfg.rows) ~= "table" or type(seatCfg.cols) ~= "table" then return end
    local yaw = tonumber(seatCfg.yaw) or 90.0
    local fx, fy = -math.sin(math.rad(yaw)), math.cos(math.rad(yaw))   -- where a seat at this yaw faces
    local fwd, up = tonumber(seatCfg.forward) or 0.40, tonumber(seatCfg.up) or 0.05
    local floor = tonumber(seatCfg.floor) or (cfg.station.cabin.z - 0.05)
    local cabin = cfg.station.cabin
    for _, d in ipairs(DOCKS) do                -- r28: dock 1's seats, then each other dock's (the same, turned)
        local dyaw = (yaw + d.rot) % 360
        for r, x in ipairs(seatCfg.rows) do
            for _, letter in ipairs({ "A", "B", "C", "D" }) do
                local y = tonumber(seatCfg.cols[letter])
                if y then
                    local ax, ay = x + fx * fwd, y + fy * fwd
                    local window = letter == "A" or letter == "D"
                    local sx, sy = d.turn(x, y)
                    local px, py = d.turn(ax, ay)
                    local qx, qy = d.turn(ax, tonumber(seatCfg.aisleY) or cabin.y)
                    SEATS[#SEATS + 1] = {
                        name = d.n == 1 and (r .. letter) or (r .. letter .. "/" .. d.n), dock = d.n,
                        x = sx, y = sy, yaw = dyaw,
                        anchor = { x = px, y = py, z = floor + up },
                        aisle = { x = qx, y = qy, z = floor + 0.05, heading = dyaw },
                        -- the seats nearest the cabin door's end of the aisle first, the aisle seats before the windows
                        order = math.abs(x - cabin.x) + (window and 1.5 or 0) + (letter == "C" and 0.01 or 0),
                    }
                end
            end
        end
    end
end
buildSeats()

local function seatsReady()
    if #SEATS == 0 then return false, "seats switched off (config.shuttle.seats)" end
    local A = Open77.animations
    if type(A) ~= "table" or type(A.playAt) ~= "function" or type(A.stopAt) ~= "function" then
        return false, "no Open77.animations.playAt on this server"
    end
    return true
end

--- a free seat for `holder`, in dock `dock`'s cabin when it has one (r28), else the first dock with one
local function takeSeat(holder, dock)
    local best = nil
    for _, want in ipairs({ dock or false, false }) do
        for i, s in ipairs(SEATS) do
            if not seatOf[i] and (not want or s.dock == want) and (not best or s.order < SEATS[best].order) then best = i end
        end
        if best then break end
    end
    if best then seatOf[best] = holder end
    return best
end

local function freeSeats(dock)
    local n = 0
    for i, s in ipairs(SEATS) do if s.dock == dock and not seatOf[i] then n = n + 1 end end
    return n
end

local function dockOf(n)
    for _, d in ipairs(DOCKS) do if d.n == n then return d end end
    return DOCKS[1]
end

--- r28: the dock a flight boards at -- down: the dock whose cabin is nearest the player; up: the next in turn with a
--- free seat (the docks without seats, in turn)
local function pickDock(dir, pos)
    if #DOCKS == 1 then return DOCKS[1] end
    if dir == "down" and type(pos) == "table" and type(pos.x) == "number" then
        local best, bestD = DOCKS[1], math.huge
        for _, d in ipairs(DOCKS) do
            local dd = CrystalPalace.distance(pos, d.cabin)
            if dd < bestD then best, bestD = d, dd end
        end
        return best
    end
    for k = 0, #DOCKS - 1 do
        local d = DOCKS[((nextUpDock - 1 + k) % #DOCKS) + 1]
        if #SEATS == 0 or freeSeats(d.n) > 0 then
            nextUpDock = (((nextUpDock - 1 + k) % #DOCKS) + 1) % #DOCKS + 1
            return d
        end
    end
    return DOCKS[1]
end
CrystalPalace.shuttleDocks = DOCKS          -- for the tests and the join spawn

local function seatByName(name)
    for i, s in ipairs(SEATS) do if s.name == name then return i end end
    return nil
end

-- Sit a player down on a seat. Returns the playback handle, or nil, reason.
local function sit(playerId, s, durationMs, fwd, up)
    local anchor = s.anchor
    if fwd or up then
        local yaw = math.rad(s.yaw)
        local floor = tonumber(seatCfg.floor) or 15416.0
        fwd, up = fwd or tonumber(seatCfg.forward) or 0.40, up or tonumber(seatCfg.up) or 0.05
        anchor = { x = s.x - math.sin(yaw) * fwd, y = s.y + math.cos(yaw) * fwd, z = floor + up }
    end
    local okCall, state, err = pcall(Open77.animations.playAt, playerId, seatCfg.profile or "chair",
        { x = anchor.x, y = anchor.y, z = anchor.z }, s.yaw,
        { loop = true, durationMs = math.max(1000, math.min(600000, math.floor(durationMs))) })
    if not okCall then return nil, "error: " .. tostring(state) end
    if type(state) ~= "table" or state.playbackId == nil then return nil, tostring(err or state) end
    if seatCfg.thirdPerson ~= false then TriggerClientEvent("crystal_palace:seat", playerId, { seated = true, seat = s.name }) end
    return tostring(state.playbackId), anchor
end

local function unsit(playerId, handle, why)
    if handle then
        local okCall, ok, err = pcall(Open77.animations.stopAt, handle)
        if not okCall or not ok then
            log("shuttle: player %d: the seat posture %s did not stop (%s): %s", playerId, handle, tostring(why),
                tostring(okCall and err or ok))
        end
    end
    if seatCfg.thirdPerson ~= false then TriggerClientEvent("crystal_palace:seat", playerId, { seated = false, why = why }) end
end

local function flightSeconds(dir)
    local steps = scfg[dir] or {}
    return steps[#steps] and steps[#steps].at or 40
end

-- Refusals that pass: right after a move across the map (a new routing bucket) the platform answers
-- player_unavailable for a moment, and the server may still hold the old position (anchor_too_far).
local SIT_AGAIN = { player_unavailable = true, player_not_ready = true, position_unavailable = true,
    transition_in_progress = true, anchor_move_refused = true, anchor_too_far = true, actor_busy = true }

local function sitDown(f)
    if not f.seat or flights[f.player] ~= f then return end
    local ok, why = seatsReady()
    if not ok then
        if seatNote ~= why then seatNote = why; log("shuttle: %s: flights run standing", why) end
        return
    end
    f.sitTries = (f.sitTries or 0) + 1
    local tries = tonumber(seatCfg.sitTries) or 4
    local s = SEATS[f.seat]
    local handle, anchorOrErr = sit(f.player, s, f.held and 600000 or (flightSeconds(f.dir) + 60) * 1000)
    if not handle then
        local reason = tostring(anchorOrErr)
        if SIT_AGAIN[reason:match("^[%w_]+") or ""] and f.sitTries < tries then
            log("shuttle #%d: player %d cannot sit down in seat %s yet (%s): trying again in 1.5 s (%d/%d)", f.id,
                f.player, s.name, reason, f.sitTries, tries)
            SetTimeout(1500, function() sitDown(f) end)
            return
        end
        log("shuttle #%d: player %d could not sit down in seat %s (%s): flying standing in the aisle", f.id, f.player,
            s.name, reason)
        return
    end
    f.playback = handle
    log("shuttle #%d: player %d sits down in seat %s (chair posture at %s, facing %.0f; playback %s)%s", f.id, f.player,
        s.name, fmtPos(anchorOrErr), s.yaw, handle, f.held and ": held until they stand up (E)" or "")
    if f.held then
        -- r37.3: the booked flight's arrival: E stands them up (client/seats.lua asks; server/seats.lua passes it here)
        TriggerClientEvent("crystal_palace:seats:state", f.player, { seated = true, label = "seat " .. tostring(s.name) .. ", CP-7",
                                                                      kind = "shuttle" })
    end
end

local function standUp(f, why)
    local handle = f.playback
    f.playback = nil
    if handle then
        unsit(f.player, handle, why)
        log("shuttle #%d: player %d stands up from seat %s (%s)", f.id, f.player, f.seatName or "?", why)
    end
    if f.seat and seatOf[f.seat] == f then seatOf[f.seat] = nil end
    f.seat = nil
end

-- The platform reports every end of a posture. One that ends mid-flight: the player stood up (left alone), or the
-- game could not start it (tried once more).
AddEventHandler("onPlayerAnimationChanged", function(playerId, state)
    local id = tonumber(playerId)
    local f = id and flights[id]
    if not f or not f.playback then return end
    if type(state) == "string" and type(json) == "table" and type(json.decode) == "function" then
        local okD, decoded = pcall(json.decode, state)
        state = okD and decoded or nil
    end
    if type(state) ~= "table" or state.active ~= false then return end
    if state.playbackId ~= nil and tostring(state.playbackId) ~= f.playback then return end
    local reason = tostring(state.reason or "?")
    f.playback = nil
    if seatCfg.thirdPerson ~= false then TriggerClientEvent("crystal_palace:seat", id, { seated = false, why = reason }) end
    local retry = (reason == "anchor_unreached" or reason == "animation_interrupted" or reason == "animation_refused")
        and (f.sitTries or 0) < (tonumber(seatCfg.sitTries) or 4)
    log("shuttle #%d: player %d is no longer seated in seat %s (%s)%s", f.id, id, f.seatName or "?", reason,
        retry and ": sitting them down again" or "")
    if retry then SetTimeout(1000, function() sitDown(f) end) return end
    if f.held then
        -- r37.3: the booked flight's arrival is over once they are up
        TriggerClientEvent("crystal_palace:seats:state", id, { seated = false, why = reason })
        flights[id] = nil
        standUp(f, reason)
        record(f, "stood up (" .. reason .. ")")
    end
end)

-- ------------------------------------------------------------------ boarding and flight
-- Where a player may board, and in which direction.
local function boardingDirection(playerId)
    local pos = Open77.players.position(playerId)
    if not pos then return nil, "no position yet", nil end
    if CrystalPalace.onStation(pos) then
        local _, sector = CrystalPalace.describe(pos)
        if sector and scfg.boardSectors[sector.id] then return "down", sector.id, pos end
        if scfg.boardAnywhere then return "down", sector and sector.id or "the station", pos end
        return nil, "board at the Sky Port: take the Grand Lift to the Sky Deck", pos
    end
    local spot, away = CrystalPalace.ncxSpot(pos)
    if spot then return "up", spot, pos end
    return nil, ("board at NCX Spaceport (Morro Rock): the terminal is %.0f m from here"):format(away or -1), pos
end

-- Aboard: in a cabin's sector (r28: any dock's: SH, SHB, SHC), or (scfg.cabinRadius) close enough to the flight's cabin
-- that a nudge does not count as leaving.
local function inCabin(playerId, f)
    local pos = Open77.players.position(playerId)
    if not pos then return false, nil, nil end
    local _, sector = CrystalPalace.describe(pos)
    local cabin = (f and f.dock and dockOf(f.dock) or DOCKS[1]).cabin
    local d = CrystalPalace.distance(pos, cabin)
    return (sector ~= nil and CABIN_SECTORS[sector.id] ~= nil) or d <= (tonumber(scfg.cabinRadius) or 0), pos, d
end

-- A flight is over: the seat is free again.
local function over(f, outcome)
    if flights[f.player] == f then flights[f.player] = nil end
    standUp(f, outcome)
    record(f, outcome)
end

local function fly(f)
    local steps = scfg[f.dir]
    local t0 = GetGameTimer()
    for i, step in ipairs(steps) do
        local waitMs = step.at * 1000 - (GetGameTimer() - t0)
        if waitMs > 0 then Wait(waitMs) end
        if flights[f.player] ~= f then return end                       -- cancelled meanwhile
        if not Open77.players.get(f.player) then
            log("shuttle #%d: player %d is gone (step %d): flight over", f.id, f.player, i)
            over(f, "player left the server")
            return
        end
        if f.dir == "down" and i > 1 and not step.done and not f.noCabin then
            local aboard, pos, d = inCabin(f.player, f)
            if aboard then
                f.misses = 0
            else
                f.misses = (f.misses or 0) + 1
                local need = tonumber(scfg.cabinMisses) or 1
                if f.misses >= need then
                    log("shuttle #%d: player %d left the cabin at step %d (now at %s, %s, %.0f m from it): flight cancelled",
                        f.id, f.player, i, fmtPos(pos), tostring((CrystalPalace.describe(pos))), d or -1)
                    notify(f.player, "warning", "You left the shuttle. Flight cancelled.")
                    over(f, "left the cabin")
                    return
                end
                log("shuttle #%d: player %d is outside the cabin at step %d (%s, %.0f m from it): %d more look%s before "
                    .. "the flight is cancelled", f.id, f.player, i, fmtPos(pos), d or -1, need - f.misses,
                    need - f.misses == 1 and "" or "s")
            end
        end
        log("shuttle #%d: player %d %s step %d/%d at %.1f s: %s", f.id, f.player, f.dir, i, #steps,
            (GetGameTimer() - f.started) / 1000, step.msg)
        notify(f.player, step.done and "success" or "info", step.msg, step.done and 8000 or 5500)
        screenFx(f.player, step.fx, f.id)
    end
    -- arrival
    local elapsed = function() return (GetGameTimer() - f.started) / 1000 end
    if f.dir == "up" and not f.noCabin then
        local aboard, pos = inCabin(f.player, f)
        standUp(f, "docked")
        log("shuttle #%d: player %d docked at the Sky Port's dock %d after %.1f s, %s (%s)", f.id, f.player, f.dock or 1, elapsed(),
            aboard and "still in the cabin" or "already out of the cabin", tostring((CrystalPalace.describe(pos))))
        lastFlight[f.player] = GetGameTimer()
        over(f, "docked")
        return
    end
    -- down: stand up, then land at NCX; up without a cabin: straight onto the Sky Deck. A failed move is tried again.
    if f.playback then
        standUp(f, "touchdown")
        Wait(math.max(0, tonumber(seatCfg.standMs) or 1200))
        if flights[f.player] ~= f then return end
    end
    local where = f.dir == "up" and "station" or "ncx"
    local name = f.dir == "up" and "the Sky Port" or "NCX"
    local retries = tonumber(scfg.landRetries) or 0
    local tries = 0
    local function land()
        if flights[f.player] ~= f then return end
        if not Open77.players.get(f.player) then
            log("shuttle #%d: player %d is gone before the landing: flight over", f.id, f.player)
            over(f, "player left the server")
            return
        end
        tries = tries + 1
        local started = false
        local function failed(why, refusedAtOnce)
            if tries <= retries then
                log("shuttle #%d: player %d: %s at %s %s (%s): trying again in 3 s (%d/%d)", f.id, f.player,
                    f.dir == "up" and "arrival" or "landing", name, refusedAtOnce and "refused" or "failed", tostring(why),
                    tries, retries)
                SetTimeout(3000, land)
                return
            end
            lastFlight[f.player] = GetGameTimer()
            log("shuttle #%d: player %d could not be %s %s after %d tries: %s", f.id, f.player,
                f.dir == "up" and "brought to" or "landed at", name, tries, tostring(why))
            notify(f.player, "error", (f.dir == "up" and "Docking" or "Landing") .. " failed: " .. tostring(why) ..
                ". Try /" .. scfg.command .. " again.")
            over(f, (f.dir == "up" and "arrival" or "landing") .. " failed: " .. tostring(why))
        end
        local ok, reason = CrystalPalace.travel(f.player, where, "shuttle #" .. f.id .. (f.dir == "up" and " arrival" or " landing"),
            function(placed, why)
                if not started or flights[f.player] ~= f then return end
                if not placed then failed(why, false) return end
                lastFlight[f.player] = GetGameTimer()
                log("shuttle #%d: player %d %s %s after %.1f s%s", f.id, f.player, f.dir == "up" and "arrived at" or "landed at",
                    name, elapsed(), tries > 1 and (" (try " .. tries .. ")") or "")
                over(f, f.dir == "up" and "arrived without the cabin" or "landed")
            end)
        started = ok == true
        if not ok then failed(reason, true) end
    end
    land()
end

--- old: r42 -- { dir, where, pos }: the rocket ride could not be flown by this player's game: the way flights went before
local function board(playerId, old)
    playerId = tonumber(playerId)
    if not playerId or playerId == 0 then return false, "in game only" end
    if flights[playerId] then return false, "already aboard flight #" .. flights[playerId].id end
    local dir, where, pos
    if type(old) == "table" then dir, where, pos = old.dir, old.where, old.pos
    else
        local RR = CrystalPalace.rocketRide
        if RR and RR.riding(playerId) then return false, "already in the rocket" end
        local since = lastFlight[playerId] and (GetGameTimer() - lastFlight[playerId]) or math.huge
        if since < scfg.cooldownMs then
            return false, ("the next shuttle leaves in %d s"):format(math.ceil((scfg.cooldownMs - since) / 1000))
        end
        dir, where, pos = boardingDirection(playerId)
        if not dir then return false, where end
        if RR and RR.on("shuttle") then
            local ok, why = RR.fly(playerId, dir, { from = where, onEnd = function() lastFlight[playerId] = GetGameTimer() end,
                onLost = function(reason) notify(playerId, "error", "Shuttle: you could not be set down (" .. tostring(reason) .. "). Try /" .. scfg.command .. " again.") end,
                onFail = function(reason)
                    if not Open77.players.get(playerId) then return end
                    log("shuttle: player %d's flight %s goes the way it went before r42 (%s)", playerId, dir, tostring(reason))
                    local okOld, whyOld = CrystalPalace.boardShuttleOld(playerId, { dir = dir, where = where, pos = pos })
                    if not okOld then notify(playerId, "error", "Shuttle: " .. tostring(whyOld)) end
                end })
            if ok or why ~= "off" then return ok, why end
        end
    end
    local f = { id = nextId, player = playerId, dir = dir, started = GetGameTimer(), from = where }
    nextId = nextId + 1
    flights[playerId] = f
    f.dock = pickDock(dir, pos).n                   -- r28: which dock's shuttle
    -- a seat, when seating works on this server
    local seatsOk, seatsWhy = seatsReady()
    if seatsOk then
        f.seat = takeSeat(f, f.dock)
        if f.seat then f.dock = SEATS[f.seat].dock or f.dock end
        f.seatName = f.seat and SEATS[f.seat].name or nil
    elseif seatNote ~= seatsWhy then
        seatNote = seatsWhy
        log("shuttle: %s: flights run standing", seatsWhy)
    end
    log("shuttle #%d: player %d boards at %s (%s), flight %s, dock %d's shuttle, %s", f.id, playerId, where, fmtPos(pos),
        dir == "up" and "NCX -> Crystal Palace" or "Crystal Palace -> NCX", f.dock,
        f.seat and ("seat " .. f.seatName) or (seatsOk and "no free seat: standing" or "standing"))
    local function start()
        CreateThread(function() fly(f) end)
    end
    -- already in the cabin, close enough to the seat to sit down where they stand
    local aboard, here = inCabin(playerId, f)
    if aboard and dir == "down" and (not f.seat or (here and CrystalPalace.distance(here, SEATS[f.seat].anchor) <= 4.5)) then
        log("shuttle #%d: player %d is already in the cabin", f.id, playerId)
        sitDown(f)
        start()
        return true
    end
    -- the cabin (the aisle beside the seat): a flight that cannot reach it still flies (and lands at NCX, or arrives
    -- on the Sky Deck)
    local started = false
    local function withoutCabin(why)
        f.noCabin = true
        log("shuttle #%d: player %d could not be taken into the cabin (%s): flying without it", f.id, playerId, tostring(why))
        standUp(f, "no cabin")
        start()
    end
    local dc = dockOf(f.dock)
    local dest = f.dock == 1 and "cabin" or { pos = dc.cabin, bucket = cfg.bucket, label = ("the shuttle cabin (dock %d)"):format(f.dock) }
    if f.seat then
        dest = { pos = SEATS[f.seat].aisle, bucket = cfg.bucket, label = "the shuttle cabin (seat " .. f.seatName .. ")" }
    end
    local ok, reason = CrystalPalace.travel(playerId, dest, "shuttle #" .. f.id .. " boarding", function(placed, why)
        if not started or flights[playerId] ~= f then return end
        if not placed then withoutCabin(why) return end
        sitDown(f)
        start()
    end)
    started = ok == true
    if not ok then
        if reason == "player_not_ready" or reason == "already_travelling" or reason == "invalid_player" then
            log("shuttle #%d: boarding refused for player %d: %s", f.id, playerId, tostring(reason))
            over(f, "boarding refused: " .. tostring(reason))
            return false, reason
        end
        withoutCabin(reason)
    end
    return true
end
CrystalPalace.boardShuttle = board
CrystalPalace.boardShuttleOld = board

-- ------------------------------------------------------------------ r37.3: a booked flight's arrival
-- server/flights.lua: after the launch, the passenger is taken aboard a shuttle cabin docked at the Sky Port (the docks in
-- turn, a free seat), sat down in their seat and left there -- the flight is over: E (client/seats.lua -> server/seats.lua
-- -> CrystalPalace.shuttleStandUp) or walking off stands them up, and they walk out through the airlock. onDone(true, nil,
-- { dock, seat, cabin }) once they are aboard (seated or, without seats, standing in the aisle), onDone(false, why) if not.
local function arrive(playerId, opts, onDone)
    playerId = tonumber(playerId)
    if not playerId or playerId == 0 then return false, "in game only" end
    if flights[playerId] then return false, "already aboard flight #" .. flights[playerId].id end
    local f = { id = nextId, player = playerId, dir = "booked", started = GetGameTimer(), held = true,
                from = type(opts) == "table" and opts.from or "a booked flight" }
    nextId = nextId + 1
    flights[playerId] = f
    f.dock = pickDock("up", nil).n
    local seatsOk, seatsWhy = seatsReady()
    if seatsOk then
        f.seat = takeSeat(f, f.dock)
        if f.seat then f.dock = SEATS[f.seat].dock or f.dock end
        f.seatName = f.seat and SEATS[f.seat].name or nil
    elseif seatNote ~= seatsWhy then
        seatNote = seatsWhy
        log("shuttle: %s: the booked passenger stands in the aisle", seatsWhy)
    end
    local dc = dockOf(f.dock)
    local dest = f.seat and { pos = SEATS[f.seat].aisle, bucket = cfg.bucket, label = "the shuttle cabin (seat " .. f.seatName .. ")" }
        or { pos = dc.cabin, bucket = cfg.bucket, label = ("the shuttle cabin (dock %d)"):format(f.dock) }
    log("shuttle #%d: player %d's booked flight (%s) arrives: dock %d's shuttle, %s", f.id, playerId, tostring(f.from), f.dock,
        f.seat and ("seat " .. f.seatName) or "standing")
    local started = false
    local ok, reason = CrystalPalace.travel(playerId, dest, "shuttle #" .. f.id .. " booked arrival", function(placed, why)
        if not started or flights[playerId] ~= f then return end
        if not placed then
            log("shuttle #%d: player %d's booked arrival failed: %s", f.id, playerId, tostring(why))
            over(f, "booked arrival failed: " .. tostring(why))
            if onDone then onDone(false, why) end
            return
        end
        lastFlight[playerId] = GetGameTimer()
        if f.seat then sitDown(f) else flights[playerId] = nil record(f, "aboard, standing") end
        log("shuttle #%d: player %d is aboard dock %d's shuttle after %.1f s", f.id, playerId, f.dock,
            (GetGameTimer() - f.started) / 1000)
        if onDone then onDone(true, nil, { dock = f.dock, seat = f.seatName, cabin = dc.cabin }) end
    end, { settleMs = 30000 })
    started = ok == true
    if not ok then
        log("shuttle #%d: player %d's booked arrival refused: %s", f.id, playerId, tostring(reason))
        over(f, "booked arrival refused: " .. tostring(reason))
        return false, reason
    end
    return true
end
CrystalPalace.shuttleArrive = arrive

--- r37.3: stand a booked passenger up (E): true if they were held in a seat.
function CrystalPalace.shuttleStandUp(playerId, why)
    playerId = tonumber(playerId)
    local f = playerId and flights[playerId]
    if not f or not f.held then return false end
    flights[playerId] = nil
    standUp(f, why or "E")
    record(f, "stood up (" .. tostring(why or "E") .. ")")
    TriggerClientEvent("crystal_palace:seats:state", playerId, { seated = false, why = why or "E" })
    notify(playerId, "info", "Welcome to the Crystal Palace. The airlock is at the front of the cabin.", 6000)
    return true
end

local function shuttleCommand(source, _, raw)
    local ok, reason = board(source)
    if not ok then
        log("shuttle: player %s cannot board: %s (%s)", tostring(source), tostring(reason), tostring(raw or ("/" .. scfg.command)))
        notify(source, "warning", "Shuttle: " .. tostring(reason))
    end
end
RegisterCommand(scfg.command, shuttleCommand, false)
local names = { "/" .. scfg.command }
for _, alias in ipairs(scfg.aliases or {}) do
    if type(alias) == "string" and alias ~= "" and alias ~= scfg.command then
        RegisterCommand(alias, shuttleCommand, false)
        names[#names + 1] = "/" .. alias
    end
end

-- ------------------------------------------------------------------ /cp_seat: try the seat posture in game
-- /cp_seat [seat] [forward] [up]: sits you down in a seat of the cabin (the nearest free one, or e.g. 4B) for a
-- minute, with the posture's chair forward/up metres from the seat's pivot (default: the config's) -- to see how the
-- posture fits the seat and tune config.shuttle.seats.forward/up. /cp_seat off stands you up.
local trials = {}   -- playerId -> { handle, seat }
local function endTrial(id, why)
    local t = trials[id]
    if not t then return false end
    trials[id] = nil
    unsit(id, t.handle, why)
    if seatOf[t.seat] == t then seatOf[t.seat] = nil end
    return true
end

RegisterCommand("cp_seat", function(source, args)
    local id = tonumber(source)
    if not id or id == 0 then log("cp_seat: run it in game") return end
    args = args or {}
    if args[1] == "off" then
        local was = endTrial(id, "cp_seat off")
        notify(id, "info", was and "Seat trial over." or "You are not in a seat trial.")
        return
    end
    local ok, why = seatsReady()
    if not ok then notify(id, "error", "Seats: " .. why) return end
    if flights[id] then notify(id, "warning", "Not during a flight.") return end
    endTrial(id, "next trial")
    local idx = args[1] and seatByName(tostring(args[1]):upper()) or nil
    local fwd, up = tonumber(args[idx and 2 or 1]), tonumber(args[idx and 3 or 2])
    local pos = Open77.players.position(id)
    if not idx then   -- the nearest free seat
        local best, bestD = nil, math.huge
        for i, s in ipairs(SEATS) do
            local d = pos and CrystalPalace.distance(pos, s.anchor) or math.huge
            if not seatOf[i] and d < bestD then best, bestD = i, d end
        end
        idx = best
    end
    if not idx then notify(id, "error", "No free seat.") return end
    if seatOf[idx] then notify(id, "warning", "Seat " .. SEATS[idx].name .. " is taken.") return end
    local s = SEATS[idx]
    local function go()
        local t = { seat = idx }
        seatOf[idx] = t
        local handle, anchorOrErr = sit(id, s, 60000, fwd, up)
        if not handle then
            seatOf[idx] = nil
            log("cp_seat: player %d could not sit in seat %s: %s", id, s.name, tostring(anchorOrErr))
            notify(id, "error", "Could not sit down: " .. tostring(anchorOrErr))
            return
        end
        t.handle = handle
        trials[id] = t
        log("cp_seat: player %d sits in seat %s, the posture's chair at %s (forward %.2f m, up %.2f m) for a minute",
            id, s.name, fmtPos(anchorOrErr), fwd or tonumber(seatCfg.forward) or 0.40, up or tonumber(seatCfg.up) or 0.05)
        notify(id, "info", ("Seat %s: forward %.2f m, up %.2f m. /cp_seat off to stand up."):format(s.name,
            fwd or tonumber(seatCfg.forward) or 0.40, up or tonumber(seatCfg.up) or 0.05), 8000)
        SetTimeout(61000, function() if trials[id] == t then endTrial(id, "trial over") end end)
    end
    if pos and CrystalPalace.distance(pos, s.anchor) <= 4.5 then go() return end
    local okT, reason = CrystalPalace.travel(id, { pos = s.aisle, bucket = cfg.bucket, label = "seat " .. s.name },
        "cp_seat", function(placed, why)
            if placed then go() else notify(id, "error", "Could not reach seat " .. s.name .. ": " .. tostring(why)) end
        end)
    if not okT then notify(id, "error", "Not now: " .. tostring(reason)) end
end, true)

AddEventHandler("onResourceStart", function(name)
    if name ~= GetCurrentResourceName() then return end
    log("shuttle: %s open to everyone; down from %s; cabin radius %.0f m, cancelled after %d looks outside; a failed "
        .. "landing is tried %d more time%s", table.concat(names, " and "),
        scfg.boardAnywhere and "anywhere on the station" or "the Sky Port only", tonumber(scfg.cabinRadius) or 0,
        tonumber(scfg.cabinMisses) or 1, tonumber(scfg.landRetries) or 0, (tonumber(scfg.landRetries) or 0) == 1 and "" or "s")
    local ok, why = seatsReady()
    local dl = {}
    for _, d in ipairs(DOCKS) do dl[#dl + 1] = ("dock %d %s (%s)"):format(d.n, fmtPos(d.cabin), d.sector) end
    log("shuttle: %d shuttle(s), one at each dock: %s", #DOCKS, table.concat(dl, "; "))
    log("shuttle: seats %s -- %d seats, the %s posture %.2f m in front of each seat's pivot and %.2f m above the floor%s",
        ok and "on" or ("OFF (" .. tostring(why) .. ")"), #SEATS, tostring(seatCfg.profile or "chair"),
        tonumber(seatCfg.forward) or 0.40, tonumber(seatCfg.up) or 0.05,
        seatCfg.thirdPerson ~= false and ", third person while seated" or "")
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if id and flights[id] then
        log("shuttle #%d: player %d disconnected mid-flight", flights[id].id, id)
        local f = flights[id]
        flights[id] = nil
        f.playback = nil    -- the platform ends a disconnected player's posture itself
        standUp(f, "disconnected")
        record(f, "disconnected")
    end
    if id then
        lastFlight[id] = nil
        if trials[id] then
            local t = trials[id]
            trials[id] = nil
            if seatOf[t.seat] == t then seatOf[t.seat] = nil end
        end
    end
end)

function CrystalPalace.shuttleStatus()
    local n = 0
    for id, f in pairs(flights) do
        n = n + 1
        log("status: shuttle #%d player %d %s, %.1f s in, %s", f.id, id, f.dir, (GetGameTimer() - f.started) / 1000,
            f.seatName and ("seat " .. f.seatName .. (f.playback and " (seated)" or " (standing)")) or "standing")
    end
    for _, r in ipairs(finished) do
        log("status: shuttle #%d player %d %s: %s after %.1f s%s", r.id, r.player, r.dir, r.outcome, r.seconds,
            r.seat and (", seat " .. r.seat) or "")
    end
    local taken = 0
    for _ in pairs(seatOf) do taken = taken + 1 end
    log("status: shuttle seats %d of %d taken", taken, #SEATS)
    if n == 0 and #finished == 0 then log("status: no shuttle flights yet") end
end

exports("boardShuttle", function(playerId) return board(playerId) end)
