-- Crystal Palace (server): the shuttle between NCX Spaceport and the Sky Port.
--
-- /shuttle (everyone; also /cp_shuttle) at the NCX gate or pad: you are taken aboard shuttle CP-7 -- its cabin is
-- docked at the Sky Port, in the station's bucket -- and fly up: countdown, liftoff, orbit, docking, about 33 s of
-- messages and a little shaking. Then you walk out through the airlock and the gangway onto the Sky Deck.
-- /shuttle anywhere on the station (config.shuttle.boardAnywhere; else only at the Sky Port): aboard, undock, re-entry,
-- touchdown at NCX (about 31 s). Walking out of the cabin (further than cabinRadius, cabinMisses looks in a row) or
-- disconnecting during a flight cancels it. A cabin that cannot be reached does not stop a flight: it flies without
-- it and lands (down) or docks at the Sky Port (up). A landing that fails is tried again. Every step of every flight
-- is logged with its id.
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
        seconds = (GetGameTimer() - f.started) / 1000 }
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
    local nearGate = CrystalPalace.distance(pos, cfg.ncx.arrival) <= cfg.ncx.boardRadius
    local nearPad = CrystalPalace.distance(pos, cfg.ncx.pad) <= cfg.ncx.boardRadius
    if nearGate or nearPad then return "up", nearGate and "NCX gate" or "NCX pad", pos end
    return nil, ("board at NCX Spaceport (Morro Rock), %.0f m from here"):format(CrystalPalace.distance(pos, cfg.ncx.arrival)), pos
end

-- Aboard: in the cabin's sector, or (scfg.cabinRadius) close enough to the cabin that a nudge does not count as leaving.
local function inCabin(playerId)
    local pos = Open77.players.position(playerId)
    if not pos then return false, nil, nil end
    local _, sector = CrystalPalace.describe(pos)
    local d = CrystalPalace.distance(pos, cfg.station.cabin)
    return (sector ~= nil and sector.id == "SH") or d <= (tonumber(scfg.cabinRadius) or 0), pos, d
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
            flights[f.player] = nil
            record(f, "player left the server")
            return
        end
        if f.dir == "down" and i > 1 and not step.done and not f.noCabin then
            local aboard, pos, d = inCabin(f.player)
            if aboard then
                f.misses = 0
            else
                f.misses = (f.misses or 0) + 1
                local need = tonumber(scfg.cabinMisses) or 1
                if f.misses >= need then
                    log("shuttle #%d: player %d left the cabin at step %d (now at %s, %s, %.0f m from it): flight cancelled",
                        f.id, f.player, i, fmtPos(pos), tostring((CrystalPalace.describe(pos))), d or -1)
                    notify(f.player, "warning", "You left the shuttle. Flight cancelled.")
                    flights[f.player] = nil
                    record(f, "left the cabin")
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
        local aboard, pos = inCabin(f.player)
        log("shuttle #%d: player %d docked at the Sky Port after %.1f s, %s (%s)", f.id, f.player, elapsed(),
            aboard and "still in the cabin" or "already out of the cabin", tostring((CrystalPalace.describe(pos))))
        flights[f.player] = nil
        lastFlight[f.player] = GetGameTimer()
        record(f, "docked")
        return
    end
    -- down: land at NCX; up without a cabin: straight onto the Sky Deck. A failed move is tried again.
    local where = f.dir == "up" and "station" or "ncx"
    local name = f.dir == "up" and "the Sky Port" or "NCX"
    local retries = tonumber(scfg.landRetries) or 0
    local tries = 0
    local function land()
        if flights[f.player] ~= f then return end
        if not Open77.players.get(f.player) then
            log("shuttle #%d: player %d is gone before the landing: flight over", f.id, f.player)
            flights[f.player] = nil
            record(f, "player left the server")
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
            flights[f.player] = nil
            lastFlight[f.player] = GetGameTimer()
            log("shuttle #%d: player %d could not be %s %s after %d tries: %s", f.id, f.player,
                f.dir == "up" and "brought to" or "landed at", name, tries, tostring(why))
            notify(f.player, "error", (f.dir == "up" and "Docking" or "Landing") .. " failed: " .. tostring(why) ..
                ". Try /" .. scfg.command .. " again.")
            record(f, (f.dir == "up" and "arrival" or "landing") .. " failed: " .. tostring(why))
        end
        local ok, reason = CrystalPalace.travel(f.player, where, "shuttle #" .. f.id .. (f.dir == "up" and " arrival" or " landing"),
            function(placed, why)
                if not started or flights[f.player] ~= f then return end
                if not placed then failed(why, false) return end
                flights[f.player] = nil
                lastFlight[f.player] = GetGameTimer()
                log("shuttle #%d: player %d %s %s after %.1f s%s", f.id, f.player, f.dir == "up" and "arrived at" or "landed at",
                    name, elapsed(), tries > 1 and (" (try " .. tries .. ")") or "")
                record(f, f.dir == "up" and "arrived without the cabin" or "landed")
            end)
        started = ok == true
        if not ok then failed(reason, true) end
    end
    land()
end

local function board(playerId)
    playerId = tonumber(playerId)
    if not playerId or playerId == 0 then return false, "in game only" end
    if flights[playerId] then return false, "already aboard flight #" .. flights[playerId].id end
    local since = lastFlight[playerId] and (GetGameTimer() - lastFlight[playerId]) or math.huge
    if since < scfg.cooldownMs then
        return false, ("the next shuttle leaves in %d s"):format(math.ceil((scfg.cooldownMs - since) / 1000))
    end
    local dir, where, pos = boardingDirection(playerId)
    if not dir then return false, where end
    local f = { id = nextId, player = playerId, dir = dir, started = GetGameTimer(), from = where }
    nextId = nextId + 1
    flights[playerId] = f
    log("shuttle #%d: player %d boards at %s (%s), flight %s", f.id, playerId, where, fmtPos(pos),
        dir == "up" and "NCX -> Crystal Palace" or "Crystal Palace -> NCX")
    local function start()
        CreateThread(function() fly(f) end)
    end
    local aboard = inCabin(playerId)
    if aboard and dir == "down" then
        log("shuttle #%d: player %d is already in the cabin", f.id, playerId)
        start()
        return true
    end
    -- the cabin: a flight that cannot reach it still flies (and lands at NCX, or arrives on the Sky Deck)
    local started = false
    local function withoutCabin(why)
        f.noCabin = true
        log("shuttle #%d: player %d could not be taken into the cabin (%s): flying without it", f.id, playerId, tostring(why))
        start()
    end
    local ok, reason = CrystalPalace.travel(playerId, "cabin", "shuttle #" .. f.id .. " boarding", function(placed, why)
        if not started or flights[playerId] ~= f then return end
        if not placed then withoutCabin(why) return end
        start()
    end)
    started = ok == true
    if not ok then
        if reason == "player_not_ready" or reason == "already_travelling" or reason == "invalid_player" then
            flights[playerId] = nil
            log("shuttle #%d: boarding refused for player %d: %s", f.id, playerId, tostring(reason))
            record(f, "boarding refused: " .. tostring(reason))
            return false, reason
        end
        withoutCabin(reason)
    end
    return true
end
CrystalPalace.boardShuttle = board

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

AddEventHandler("onResourceStart", function(name)
    if name ~= GetCurrentResourceName() then return end
    log("shuttle: %s open to everyone; down from %s; cabin radius %.0f m, cancelled after %d looks outside; a failed "
        .. "landing is tried %d more time%s", table.concat(names, " and "),
        scfg.boardAnywhere and "anywhere on the station" or "the Sky Port only", tonumber(scfg.cabinRadius) or 0,
        tonumber(scfg.cabinMisses) or 1, tonumber(scfg.landRetries) or 0, (tonumber(scfg.landRetries) or 0) == 1 and "" or "s")
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if id and flights[id] then
        log("shuttle #%d: player %d disconnected mid-flight", flights[id].id, id)
        record(flights[id], "disconnected")
        flights[id] = nil
    end
    if id then lastFlight[id] = nil end
end)

function CrystalPalace.shuttleStatus()
    local n = 0
    for id, f in pairs(flights) do
        n = n + 1
        log("status: shuttle #%d player %d %s, %.1f s in", f.id, id, f.dir, (GetGameTimer() - f.started) / 1000)
    end
    for _, r in ipairs(finished) do
        log("status: shuttle #%d player %d %s: %s after %.1f s", r.id, r.player, r.dir, r.outcome, r.seconds)
    end
    if n == 0 and #finished == 0 then log("status: no shuttle flights yet") end
end

exports("boardShuttle", function(playerId) return board(playerId) end)
