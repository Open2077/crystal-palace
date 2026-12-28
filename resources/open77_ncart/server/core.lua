-- open77_ncart (server): the pieces every other server script uses -- the log, notifications, and moving a player
-- with the landing watched.
--
--   Ncart.log(fmt, ...)                 one line in the server log, "[open77_ncart] ..."
--   Ncart.notify(id, kind, text, ms)    a notification on the player's screen (Open77.notifications)
--   Ncart.travel(id, where, why, onDone, opts)
--                                       moves a player (Open77.players.teleport) and, when opts.guard is set, watches the
--                                       landing: NCART sets a rider down in a station's hall, a floor the game may still be
--                                       streaming in. For config.landing.guardMs after the move a player who sinks more
--                                       than dropM below the mark (within nearM of it) is put back on it (maxPins times),
--                                       with fall damage off meanwhile (when it was on: another resource's choice to have
--                                       it off is left alone)
--   Ncart.landingOf(id)                 the landing being watched for this player, or nil
--   Ncart.fallShield(id, on)            fall damage off (true) or back on (false) for a rider in a train
-- Every move is logged with its outcome and timing; a failure always names its reason.
Ncart = Ncart or {}
local cfg = Ncart.config or {}
local lcfg = cfg.landing or {}
local VERSION = "1.2.0"

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[open77_ncart] " .. (ok and line or tostring(fmt)))
end
Ncart.log = log

local function fmtPos(p)
    if type(p) ~= "table" or type(p.x) ~= "number" then return "?" end
    return ("%.1f %.1f %.1f"):format(p.x, p.y, p.z or 0)
end
Ncart.fmtPos = fmtPos

local function distance(a, b)
    return math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2 + ((a.z or 0) - (b.z or 0)) ^ 2)
end
Ncart.distance = distance

local function notify(playerId, kind, message, durationMs)
    if type(Open77) ~= "table" or type(Open77.notifications) ~= "table" or type(Open77.notifications.send) ~= "function" then
        log("notify %s: no Open77.notifications on this server (%s)", tostring(playerId), message)
        return
    end
    local ok, id, reason = pcall(Open77.notifications.send, playerId, {
        type = kind, title = cfg.notifyTitle or "NCART", message = message,
        durationMs = durationMs or 6000, position = "top_center",
    })
    if not ok then
        log("notify %s failed: %s (%s)", tostring(playerId), tostring(id), message)
    elseif not id then
        log("notify %s: %s (%s)", tostring(playerId), tostring(reason), message)
    end
end
Ncart.notify = notify

-- ------------------------------------------------------------------ the fall shield
local shieldNote = nil    -- why the fall shield is not available (said once per reason)

local function shieldOn(playerId)
    if lcfg.fallShield == false then return false end
    local P = Open77.players
    if type(P.setFallDamage) ~= "function" then
        if shieldNote ~= "no_api" then
            shieldNote = "no_api"
            log("landing: no Open77.players.setFallDamage on this server: landings keep their fall damage")
        end
        return false
    end
    if type(P.isFallDamageEnabled) == "function" then
        local okR, enabled = pcall(P.isFallDamageEnabled, playerId)
        if okR and enabled == false then return false end   -- already off (another resource's choice): not ours to give back
    end
    local okC, ok, reason = pcall(P.setFallDamage, playerId, false)
    if not okC or not ok then
        local note = tostring(okC and reason or ok)
        if note ~= shieldNote then
            shieldNote = note
            log("landing: fall damage not switched off for player %d: %s", playerId, note)
        end
        return false
    end
    return true
end

local function shieldOff(playerId)
    if type(Open77.players.setFallDamage) ~= "function" then return false end
    local okC, ok, reason = pcall(Open77.players.setFallDamage, playerId, true)
    if not okC or not ok then
        log("landing: player %d: fall damage NOT given back: %s", playerId, tostring(okC and reason or ok))
        return false
    end
    return true
end

--- fall damage off (on = true) or back on for a rider. True when it was switched (off: only when it was on -- another
--- resource's choice is not ours to give back)
function Ncart.fallShield(playerId, on)
    playerId = tonumber(playerId)
    if not playerId then return false end
    if on then return shieldOn(playerId) end
    return shieldOff(playerId)
end

-- ------------------------------------------------------------------ moves
local function awaitTravel(promise, playerId, dest, timeoutMs)
    if (type(promise) == "table" or type(promise) == "userdata") then
        local okAwait, placed, reason = pcall(function() return promise:await() end)
        if okAwait then return placed, reason end
        log("travel: player %d: promise:await failed (%s) -- watching the position instead", playerId, tostring(placed))
    else
        log("travel: player %d: the teleport answered %s, not a promise -- watching the position instead", playerId,
            type(promise))
    end
    local t0 = GetGameTimer()
    while GetGameTimer() - t0 < timeoutMs do
        Wait(250)
        local pos = Open77.players.position(playerId)
        if pos and distance(pos, dest) < 6.0 then
            return { x = pos.x, y = pos.y, z = pos.z, state = "position" }
        end
    end
    return nil, "settle_timeout (position watch)"
end

local travelling = {}   -- playerId -> destination label while a move is in flight
local FAR_M = 500.0

--- A move the platform stopped waiting for can still land: look a little longer; when the player is there, put the
--- routing bucket right (the platform puts the old one back when it gives up)
local LATE_MS = 8000
local function lateArrival(playerId, dest, bucket)
    local t0 = GetGameTimer()
    while GetGameTimer() - t0 < LATE_MS do
        local pos = Open77.players.position(playerId)
        if pos and distance(pos, dest) < 8.0 then
            local rb = Open77.routingBuckets
            if type(rb) == "table" and type(rb.getPlayer) == "function" and type(rb.setPlayer) == "function" then
                local okG, now = pcall(rb.getPlayer, playerId)
                if okG and now ~= bucket then pcall(rb.setPlayer, playerId, bucket) end
            end
            return { x = pos.x, y = pos.y, z = pos.z, state = "late" }
        end
        Wait(500)
    end
    return nil
end

-- ------------------------------------------------------------------ the landing watch
local landing = {}        -- playerId -> the running watch

local function flat(a, b)
    local dx, dy = a.x - b.x, a.y - b.y
    return math.sqrt(dx * dx + dy * dy)
end

local function watchLanding(playerId, dest, bucket, label, shield)
    local w = { dest = dest, bucket = bucket, label = label, shield = shield, started = GetGameTimer(), pins = 0 }
    landing[playerId] = w
    local guardMs = tonumber(lcfg.guardMs) or 12000
    local every = math.max(100, tonumber(lcfg.everyMs) or 250)
    local dropM, nearM = tonumber(lcfg.dropM) or 3.0, tonumber(lcfg.nearM) or 8.0
    local maxPins = tonumber(lcfg.maxPins) or 3
    TriggerClientEvent("open77_ncart:landing", playerId, { x = dest.x, y = dest.y, z = dest.z, label = label,
        guardMs = guardMs })
    CreateThread(function()
        local lowest, outcome = 0.0, "replaced by the next move"
        while landing[playerId] == w do
            if GetGameTimer() - w.started >= guardMs then outcome = "stood" break end
            Wait(every)
            if not Open77.players.get(playerId) then outcome = "left" break end
            if landing[playerId] ~= w then outcome = "replaced by the next move" break end
            local life = type(Open77.players.getLifeState) == "function" and Open77.players.getLifeState(playerId) or nil
            if type(life) == "table" and life.phase ~= nil and life.phase ~= "alive" then outcome = "life " .. tostring(life.phase) break end
            local pos = Open77.players.position(playerId)
            if pos then
                local below = dest.z - pos.z
                local away = flat(pos, dest)
                if away > nearM then   -- walked away from the mark, or moved away by something else: no longer a landing
                    outcome = math.abs(below) <= dropM and "walked off" or ("moved away to " .. fmtPos(pos))
                    break
                end
                if below > lowest then lowest = below end
                if below > dropM then
                    if w.pins >= maxPins then
                        log("landing: player %d is still sinking at %s (%s, %.1f m below the mark) after %d put-backs: left to the game",
                            playerId, label, fmtPos(pos), below, w.pins)
                        outcome = "gave up"
                        break
                    end
                    w.pins = w.pins + 1
                    log("landing: player %d sank %.1f m below the mark at %s (%s) %.1f s after the move -- the floor was not "
                        .. "there yet: putting them back on it (%d/%d)", playerId, below, label, fmtPos(pos),
                        (GetGameTimer() - w.started) / 1000, w.pins, maxPins)
                    local okC, promise, refused = pcall(Open77.players.teleport, playerId, dest, {
                        heading = dest.heading, bucket = bucket, fade = false, timeoutMs = 12000 })
                    if okC and promise then
                        local placed, why = awaitTravel(promise, playerId, dest, 18000)
                        log("landing: player %d back on the mark at %s: %s", playerId, label,
                            type(placed) == "table" and tostring(placed.state) or ("FAILED: " .. tostring(why)))
                    else
                        log("landing: player %d could not be put back at %s: %s", playerId, label,
                            tostring(okC and refused or promise))
                    end
                    w.started = GetGameTimer()   -- a fresh watch after a put-back
                end
            end
        end
        if landing[playerId] == w then landing[playerId] = nil end
        local shieldNoteText = ""
        if w.shield and Open77.players.get(playerId) ~= nil then   -- (a player who left starts afresh when they come back)
            shieldNoteText = shieldOff(playerId) and "; fall damage on again" or "; fall damage NOT given back"
        end
        log("landing: player %d at %s: %s%s, lowest %.1f m below the mark%s", playerId, label, outcome,
            w.pins > 0 and (", " .. w.pins .. " put-back" .. (w.pins == 1 and "" or "s")) or "", lowest, shieldNoteText)
    end)
end

--- Is a landing being watched for this player.
function Ncart.landingOf(playerId) return landing[tonumber(playerId) or -1] end

--- Move a player to { pos = { x, y, z, heading }, bucket, label }. Returns true when the move started, or false, reason.
--- onDone(placed|nil, reason) runs when it is over. opts.fade (default true), opts.settleMs: the player's game's own budget
--- to settle the body (the platform's teleport timeoutMs, 1000..30000; default 30000 for a move further than FAR_M or from
--- an unknown place -- it streams a whole new area -- else 12000). The landing is watched (and fall damage off meanwhile)
--- after a move that far, or any move with opts.guard.
local function travel(playerId, where, why, onDone, opts)
    playerId = tonumber(playerId)
    if not playerId then return false, "invalid_player" end
    if travelling[playerId] then return false, "already_travelling" end
    if type(Open77.ready) == "table" and type(Open77.ready.isReady) == "function" and not Open77.ready.isReady(playerId) then
        return false, "player_not_ready"
    end
    if type(where) ~= "table" or type(where.pos) ~= "table" then return false, "no_destination" end
    local dest, bucket, label = where.pos, tonumber(where.bucket) or 0, where.label or fmtPos(where.pos)
    local from = Open77.players.position(playerId)
    local dist = from and distance(from, dest) or nil
    local far = dist == nil or dist > FAR_M
    local guarded = far or (opts and opts.guard == true)
    local settleMs = math.floor(tonumber(opts and opts.settleMs) or (far and 30000 or 12000))
    settleMs = math.max(1000, math.min(30000, settleMs))
    -- a landing still being watched ends here; its fall shield carries over to the next guarded move
    local prev = landing[playerId]
    landing[playerId] = nil
    local shield = false
    if prev and prev.shield then
        prev.shield = false
        if guarded then shield = true else shieldOff(playerId) end
    elseif guarded then
        shield = shieldOn(playerId)
    end
    local started = GetGameTimer()
    local okCall, promise, refused = pcall(Open77.players.teleport, playerId, dest, {
        heading = dest.heading, bucket = bucket, fade = not (opts and opts.fade == false), dismount = true,
        timeoutMs = settleMs,
    })
    if not okCall then promise, refused = nil, "teleport error: " .. tostring(promise) end
    if not promise then
        if shield then shieldOff(playerId) end
        log("travel: player %d -> %s refused at once: %s (%s)", playerId, label, tostring(refused), tostring(why))
        if onDone then onDone(nil, refused) end
        return false, refused
    end
    travelling[playerId] = label
    log("travel: player %d -> %s (%s): moving to %s heading %.0f, bucket %d, %s away, settle budget %.0f s", playerId,
        label, tostring(why), fmtPos(dest), dest.heading or 0, bucket, dist and ("%.0f m"):format(dist) or "? m",
        settleMs / 1000)
    CreateThread(function()
        local placed, reason = awaitTravel(promise, playerId, dest, settleMs + 6000)
        if type(placed) ~= "table" and (Open77.players.get(playerId) ~= nil) then
            local late = lateArrival(playerId, dest, bucket)
            if late then
                log("travel: player %d reached %s after the move itself gave up (%s): bucket %d set again", playerId,
                    label, tostring(reason), bucket)
                placed = late
            end
        end
        travelling[playerId] = nil
        -- the server's clock is fractional milliseconds: a whole number for "%d ms"
        local ms = math.floor(GetGameTimer() - started + 0.5)
        if type(placed) ~= "table" then
            if shield and Open77.players.get(playerId) ~= nil then shieldOff(playerId) end
            log("travel: player %d -> %s FAILED after %d ms: %s", playerId, label, ms, tostring(reason or placed))
            if onDone then onDone(nil, reason or "settle_failed") end
            return
        end
        log("travel: player %d arrived at %s in %d ms (%s) at %s", playerId, label, ms, tostring(placed.state), fmtPos(placed))
        if guarded and (tonumber(lcfg.guardMs) or 12000) > 0 then
            watchLanding(playerId, dest, bucket, label, shield)
        elseif shield then
            shieldOff(playerId)
        end
        if onDone then onDone(placed) end
    end)
    return true
end
Ncart.travel = travel
Ncart.coreVersion = VERSION
