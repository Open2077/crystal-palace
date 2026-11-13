-- Crystal Palace (server): the shuttle between NCX Spaceport and the Sky Port.
--
-- /shuttle (everyone) at the NCX gate or pad: you are taken aboard shuttle CP-7 -- its cabin is docked at the Sky
-- Port, in the station's bucket -- and fly up: countdown, liftoff, orbit, docking, about 33 s of messages and a little
-- shaking. Then you walk out through the airlock and the gangway onto the Sky Deck.
-- /shuttle on the Sky Deck, the gangway or in the cabin: aboard, undock, re-entry, touchdown at NCX (about 31 s).
-- Leaving the cabin or disconnecting during a flight cancels it. Every step of every flight is logged with its id.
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
        return nil, "board at the Sky Port: take the Grand Lift to the Sky Deck", pos
    end
    local nearGate = CrystalPalace.distance(pos, cfg.ncx.arrival) <= cfg.ncx.boardRadius
    local nearPad = CrystalPalace.distance(pos, cfg.ncx.pad) <= cfg.ncx.boardRadius
    if nearGate or nearPad then return "up", nearGate and "NCX gate" or "NCX pad", pos end
    return nil, ("board at NCX Spaceport (Morro Rock), %.0f m from here"):format(CrystalPalace.distance(pos, cfg.ncx.arrival)), pos
end

local function inCabin(playerId)
    local pos = Open77.players.position(playerId)
    if not pos then return false, nil end
    local _, sector = CrystalPalace.describe(pos)
    return sector ~= nil and sector.id == "SH", pos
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
        if f.dir == "down" and i > 1 and not step.done then
            local aboard, pos = inCabin(f.player)
            if not aboard then
                log("shuttle #%d: player %d left the cabin at step %d (now at %s): flight cancelled", f.id, f.player, i, fmtPos(pos))
                notify(f.player, "warning", "You left the shuttle. Flight cancelled.")
                flights[f.player] = nil
                record(f, "left the cabin")
                return
            end
        end
        log("shuttle #%d: player %d %s step %d/%d at %.1f s: %s", f.id, f.player, f.dir, i, #steps,
            (GetGameTimer() - f.started) / 1000, step.msg)
        notify(f.player, step.done and "success" or "info", step.msg, step.done and 8000 or 5500)
        screenFx(f.player, step.fx, f.id)
    end
    -- arrival
    if f.dir == "up" then
        local aboard, pos = inCabin(f.player)
        log("shuttle #%d: player %d docked at the Sky Port after %.1f s, %s (%s)", f.id, f.player,
            (GetGameTimer() - f.started) / 1000, aboard and "still in the cabin" or "already out of the cabin",
            (CrystalPalace.describe(pos)))
        flights[f.player] = nil
        lastFlight[f.player] = GetGameTimer()
        record(f, "docked")
        return
    end
    local ok, reason = CrystalPalace.travel(f.player, "ncx", "shuttle #" .. f.id .. " landing", function(placed, why)
        flights[f.player] = nil
        lastFlight[f.player] = GetGameTimer()
        if placed then
            log("shuttle #%d: player %d landed at NCX after %.1f s", f.id, f.player, (GetGameTimer() - f.started) / 1000)
            record(f, "landed")
        else
            log("shuttle #%d: player %d could not be landed at NCX: %s", f.id, f.player, tostring(why))
            notify(f.player, "error", "Landing failed: " .. tostring(why) .. ". Try /shuttle again.")
            record(f, "landing failed: " .. tostring(why))
        end
    end)
    if not ok then
        flights[f.player] = nil
        log("shuttle #%d: player %d landing refused: %s", f.id, f.player, tostring(reason))
        notify(f.player, "error", "Landing refused: " .. tostring(reason))
        record(f, "landing refused: " .. tostring(reason))
    end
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
    if aboard then
        log("shuttle #%d: player %d is already in the cabin", f.id, playerId)
        start()
        return true
    end
    local ok, reason = CrystalPalace.travel(playerId, "cabin", "shuttle #" .. f.id .. " boarding", function(placed, why)
        if flights[playerId] ~= f then return end
        if not placed then
            flights[playerId] = nil
            log("shuttle #%d: boarding failed for player %d: %s", f.id, playerId, tostring(why))
            notify(playerId, "error", "Boarding failed: " .. tostring(why))
            record(f, "boarding failed: " .. tostring(why))
            return
        end
        start()
    end)
    if not ok then
        flights[playerId] = nil
        log("shuttle #%d: boarding refused for player %d: %s", f.id, playerId, tostring(reason))
        record(f, "boarding refused: " .. tostring(reason))
        return false, reason
    end
    return true
end
CrystalPalace.boardShuttle = board

RegisterCommand(scfg.command, function(source)
    local ok, reason = board(source)
    if not ok then
        log("shuttle: player %s cannot board: %s", tostring(source), tostring(reason))
        notify(source, "warning", "Shuttle: " .. tostring(reason))
    end
end, false)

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
