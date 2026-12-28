-- Crystal Palace (server): travel between NCX and the station, the station's sky, sectors, staff guards.
--
-- Commands (operators): cp_go, cp_back, cp_status, cp_debug, cp_rooms, cp_spawn (server/spawn.lua), cp_lifts
-- (server/lifts.lua), cp_doors (server/doors.lua).  Staff: cp_monitor (the live staff monitor, server/monitor.lua).  Everyone: cp_where, shuttle
-- (server/shuttle.lua), room (the Grand Hotel, server/hotel.lua).
-- The station's lifts are one lift for everyone: the server adopts them from the games' reports (server/lifts.lua).
-- The palace's doors are one door for everyone too: a player's game reports the door it opened (server/doors.lua).
-- Every joiner starts at the spawn point on the Sky Deck (server/spawn.lua, config.spawn).
-- Every move is logged with its outcome and timing, every sector change a player's game reports is logged, and once a
-- minute every player on the station is logged with their sector. Failures always name their reason.
local cfg = CrystalPalace.config
local layout = CrystalPalace.layout
local RESOURCE = GetCurrentResourceName()
local VERSION = "0.26.0"

local function log(fmt, ...)
    print(("[crystal_palace] " .. fmt):format(...))
end
CrystalPalace.log = log

local function fmtPos(p)
    if type(p) ~= "table" or type(p.x) ~= "number" then return "?" end
    return ("%.1f %.1f %.1f"):format(p.x, p.y, p.z or 0)
end
CrystalPalace.fmtPos = fmtPos

local function notify(playerId, kind, message, durationMs)
    local ok, id, reason = pcall(Open77.notifications.send, playerId, {
        type = kind, title = "Crystal Palace", message = message,
        durationMs = durationMs or 6000, position = "top_center",
    })
    if not ok then
        log("notify %s failed: %s (%s)", tostring(playerId), tostring(id), message)
    elseif not id then
        log("notify %s: %s (%s)", tostring(playerId), tostring(reason), message)
    end
end
CrystalPalace.notify = notify

-- ------------------------------------------------------------------ station sky (servers that run open77_weather)
-- The players' games hold the space sky themselves (client/main.lua). With an environment authority on the server
-- the bucket's sky is set too; without one this logs once and the clients carry on alone.
local skyReady, skyNote = false, nil
local function ensureSky(quiet)
    if skyReady then return true end
    if type(Open77.environment) ~= "table" or type(Open77.environment.setTime) ~= "function" then
        if skyNote ~= "no_api" then
            skyNote = "no_api"
            log("station sky: no server environment API on this server; the players' games hold the space sky themselves")
        end
        return false
    end
    local e = cfg.environment
    local okCall, state, why = pcall(Open77.environment.setTime, e.hour, e.minute, e.second, cfg.bucket)
    if not okCall or not state then
        local note = tostring(okCall and why or state)
        if note ~= skyNote or not quiet then
            skyNote = note
            log("station sky (bucket %d) not set by the server: %s -- the players' games hold the space sky themselves",
                cfg.bucket, note)
        end
        return false
    end
    pcall(Open77.environment.setTimeFrozen, true, cfg.bucket)
    pcall(Open77.environment.setWeather, e.weather, 0, cfg.bucket)
    pcall(Open77.environment.setWeatherFrozen, true, cfg.bucket)
    skyReady = true
    log("station sky set by the server: bucket %d at %02d:%02d, clock stopped, weather %s", cfg.bucket, e.hour, e.minute, e.weather)
    return true
end

CrystalPalace.ensureSky = ensureSky                   -- r42: the rocket ride brings its riders into the palace's bucket itself

-- Tell a player's game it is on/off the station (it also finds out by itself from its position).
local function skyFor(playerId, on, why)
    local e = cfg.environment
    local sent, reason = TriggerClientEvent("crystal_palace:sky", playerId, { on = on, why = why, hour = e.hour,
        minute = e.minute, second = e.second, preset = e.preset, priority = e.priority, server = skyReady })
    log("sky -> player %s: %s (%s)%s", tostring(playerId), on and "space sky" or "release", tostring(why),
        sent and "" or (" NOT SENT: " .. tostring(reason)))
end

-- ------------------------------------------------------------------ where everyone is
local sectorOf = {}     -- playerId -> last sector id the player's game reported
local hinted = {}       -- playerId -> GetGameTimer() of the last shuttle hint
local debugOn = {}      -- playerId -> true: toast every sector change
local lastReport = {}   -- playerId -> GetGameTimer() of the last report (flood guard)

local function whereIs(playerId)
    local pos = Open77.players.position(playerId)
    if not pos then return nil, "no position" end
    local text, sector = CrystalPalace.describe(pos)
    return pos, text, sector
end
CrystalPalace.whereIs = whereIs

-- ------------------------------------------------------------------ travel
-- The teleport answers a promise; :await() gives the settled position. Should a server build answer something without
-- :await (or the await itself fail), the move is followed by watching the player's position instead.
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
        if pos and CrystalPalace.distance(pos, dest) < 6.0 then
            return { x = pos.x, y = pos.y, z = pos.z, state = "position" }
        end
    end
    return nil, "settle_timeout (position watch)"
end

local travelling = {}   -- playerId -> destination label while a move is in flight
local history = {}      -- the last 30 moves, newest last
local moves = {}        -- playerId -> how many moves this resource has started for them (the join spawn's guard reads it)

--- How many moves crystal_palace has started for a player: a change means one of ours (shuttle, hotel, guard, /cp_*)
--- moved them, not another resource.
function CrystalPalace.movesOf(playerId) return moves[tonumber(playerId) or -1] or 0 end
--- r36: where the palace is moving a player now (the move's label), or nil -- the spawn menu waits for it to end.
function CrystalPalace.travelling(playerId) return travelling[tonumber(playerId) or -1] end

local function remember(entry)
    history[#history + 1] = entry
    if #history > 30 then table.remove(history, 1) end
end

local function destination(where)
    if type(where) == "table" then return where.pos, where.bucket, where.label end   -- { pos, bucket, label }
    if where == "station" then return cfg.station.arrival, cfg.bucket, "the Sky Port" end
    if where == "cabin" then return cfg.station.cabin, cfg.bucket, "the shuttle cabin" end
    if where == "lobby" then return cfg.station.oldArrival, cfg.bucket, "the arrivals hall" end
    return cfg.ncx.arrival, 0, cfg.ncx.name
end

-- A move the platform stopped waiting for can still land: the client re-issues a move that dropped through a floor
-- that had not streamed in yet, and a long one (Night City <-> the station) streams a whole new area. By then the
-- platform has put the player's old bucket back. Look a little longer; when they are there, put the bucket right.
local LATE_MS, FAR_M = 8000, 500.0
local function lateArrival(playerId, dest, bucket)
    local t0 = GetGameTimer()
    while GetGameTimer() - t0 < LATE_MS do
        local pos = Open77.players.position(playerId)
        if pos and CrystalPalace.distance(pos, dest) < 8.0 then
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

-- ------------------------------------------------------------------ landing guard
-- A move across the map lands where the game may still be streaming the floor in. The platform holds the body on the
-- mark until its settle reports it standing (or gives up with "near"), but a floor that arrives after that, or a mark
-- the body cannot stand on, drops the player through the world. For config.landing.guardMs after such a move the
-- player's height is watched: one who sinks more than dropM below the mark, within nearM of it, is put back on it
-- (maxPins times). While the watch runs, landings do not hurt (fall damage off when it was on, given back after).
local lcfg = cfg.landing or {}
local landing = {}        -- playerId -> the running watch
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
            log("landing: fall damage not switched off for player %d during the landing: %s", playerId, note)
        end
        return false
    end
    return true
end

local function shieldOff(playerId)
    local okC, ok, reason = pcall(Open77.players.setFallDamage, playerId, true)
    if not okC or not ok then
        log("landing: player %d: fall damage NOT given back: %s", playerId, tostring(okC and reason or ok))
        return false
    end
    return true
end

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
    TriggerClientEvent("crystal_palace:landing", playerId, { x = dest.x, y = dest.y, z = dest.z, label = label,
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
        if w.shield and Open77.players.get(playerId) ~= nil then   -- (a player who left starts vanilla when they come back)
            shieldNoteText = shieldOff(playerId) and "; fall damage on again" or "; fall damage NOT given back"
        end
        log("landing: player %d at %s: %s%s, lowest %.1f m below the mark%s", playerId, label, outcome,
            w.pins > 0 and (", " .. w.pins .. " put-back" .. (w.pins == 1 and "" or "s")) or "", lowest, shieldNoteText)
    end)
end

--- Is a landing being watched for this player (the shuttle, the join spawn and the tests read it).
function CrystalPalace.landingOf(playerId) return landing[tonumber(playerId) or -1] end

--- r31: fall damage off (on = true) or back on for a player the palace carries (NCART's ride in the train). True when
--- it was switched (off: only when it was on -- another resource's choice is not ours to give back)
function CrystalPalace.fallShield(playerId, on)
    playerId = tonumber(playerId)
    if not playerId then return false end
    if on then return shieldOn(playerId) end
    return shieldOff(playerId)
end

--- r31: why the palace itself has this player's body somewhere they did not walk to -- the CCTV view at a camera's
--- spot, a ride on NCART, r42: a flight in the rocket -- or nil: the guards, the hotel and the left-behind watch leave such a body alone
function CrystalPalace.bodyAway(playerId)
    if CrystalPalace.cctvAway and CrystalPalace.cctvAway(playerId) then return "watching the CCTV from a camera's spot" end
    if CrystalPalace.ncartAway and CrystalPalace.ncartAway(playerId) then return "riding NCART" end
    if CrystalPalace.cityAway and CrystalPalace.cityAway(playerId) then return "riding NCART in Night City" end   -- r33
    if CrystalPalace.rocketAway and CrystalPalace.rocketAway(playerId) then return "flying in the rocket" end     -- r42
    return nil
end

--- Move a player to "station" | "cabin" | "lobby" | "ncx" | { pos, bucket, label }. Returns true when the move
--- started, or false, reason.
--- onDone(placed|nil, reason) runs when it is over. opts.fade (default true), opts.settleMs: the player's game's own
--- budget to settle the body (the platform's teleport timeoutMs, 1000..30000; default 30000 for a move further than
--- FAR_M or from an unknown place -- it streams a whole new area -- else 12000). opts.guard (r30.1): the landing is
--- watched (and fall damage off meanwhile) however short the move -- NCART's step out of the train onto a platform.
local function travel(playerId, where, why, onDone, opts)
    playerId = tonumber(playerId)
    if not playerId then return false, "invalid_player" end
    if travelling[playerId] then return false, "already_travelling" end
    if type(Open77.ready) == "table" and type(Open77.ready.isReady) == "function" and not Open77.ready.isReady(playerId) then
        return false, "player_not_ready"
    end
    local dest, bucket, label = destination(where)
    if bucket == cfg.bucket then ensureSky(true) end
    local from = Open77.players.position(playerId)
    local dist = from and CrystalPalace.distance(from, dest) or nil
    local far = dist == nil or dist > FAR_M
    local guarded = far or (opts and opts.guard == true)
    local settleMs = math.floor(tonumber(opts and opts.settleMs) or (far and 30000 or 12000))
    settleMs = math.max(1000, math.min(30000, settleMs))
    -- a landing still being watched ends here; its fall shield carries over to a new move across the map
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
        remember({ player = playerId, to = label, ok = false, reason = tostring(refused), why = why })
        if onDone then onDone(nil, refused) end
        return false, refused
    end
    travelling[playerId] = label
    moves[playerId] = (moves[playerId] or 0) + 1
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
        -- the server's clock is fractional milliseconds: a whole number for "%d ms" (a fraction there is a script
        -- error that ends this thread before onDone -- r10's shuttle never took off because of it)
        local ms = math.floor(GetGameTimer() - started + 0.5)
        if type(placed) ~= "table" then
            if shield and Open77.players.get(playerId) ~= nil then shieldOff(playerId) end
            log("travel: player %d -> %s FAILED after %d ms: %s", playerId, label, ms, tostring(reason or placed))
            remember({ player = playerId, to = label, ok = false, reason = tostring(reason or placed), ms = ms, why = why })
            if onDone then onDone(nil, reason or "settle_failed") end
            return
        end
        local okB, nowBucket = pcall(Open77.routingBuckets.getPlayer, playerId)
        log("travel: player %d arrived at %s in %d ms (%s) at %s, bucket %s, sector %s", playerId, label, ms,
            tostring(placed.state), fmtPos(placed), okB and tostring(nowBucket) or "?", (CrystalPalace.describe(placed)))
        skyFor(playerId, bucket == cfg.bucket, "arrived at " .. label)
        remember({ player = playerId, to = label, ok = true, state = placed.state, ms = ms, why = why })
        if guarded and (tonumber(lcfg.guardMs) or 12000) > 0 then
            watchLanding(playerId, dest, bucket, label, shield)
        elseif shield then
            shieldOff(playerId)
        end
        if onDone then onDone(placed) end
    end)
    return true
end
CrystalPalace.travel = travel

-- ------------------------------------------------------------------ staff guards
--- Whether a player holds ANY of the permissions (Open77.acl.isAllowed): true and the permission, or false and why.
local function permitted(playerId, permissions)
    if type(Open77.acl) ~= "table" or type(Open77.acl.isAllowed) ~= "function" then return false, "no acl api" end
    for _, permission in ipairs(permissions or {}) do
        local ok, yes = pcall(Open77.acl.isAllowed, playerId, permission)
        if ok and yes == true then return true, permission end
    end
    return false, "none of " .. table.concat(permissions or {}, ", ")
end
CrystalPalace.permitted = permitted

local function allowed(playerId, guard)
    local spec = cfg.guards[guard]
    if not spec then return true, "no guard" end
    return permitted(playerId, spec.permissions)
end
CrystalPalace.allowed = allowed

local guardState = {}   -- playerId -> sector id the guard last acted on
local function guardCheck(playerId, pos, sector)
    -- r28b.2: a body the CCTV view put by a camera is the palace's own doing (its player watches from the dome); r31: so is
    -- one riding NCART (its train runs under guarded rooms)
    if CrystalPalace.bodyAway(playerId) then return end
    local guard = sector and sector.guard
    if not guard then guardState[playerId] = nil return end
    if guardState[playerId] == sector.id then return end
    guardState[playerId] = sector.id
    local spec = cfg.guards[guard]
    local yes, why = allowed(playerId, guard)
    if yes then
        log("guard: player %d entered %s %s: allowed (%s)", playerId, sector.id, sector.name, why)
        return
    end
    if spec.action == "out" and type(sector.out) == "table" then
        -- r22: walked back out of the room (the VIP rooms): to the sector's own point outside its door
        local o = sector.out
        log("guard: player %d entered %s %s at %s WITHOUT permission (%s): walking them out to %s", playerId,
            sector.id, sector.name, fmtPos(pos), why, fmtPos(o))
        notify(playerId, "warning", sector.name .. ": " .. (spec.message or (spec.label .. " is restricted.")))
        travel(playerId, { pos = { x = o.x, y = o.y, z = o.z, heading = o.heading }, bucket = cfg.bucket,
                           label = "outside " .. sector.name }, "guard " .. sector.id, function(placed, reason)
            guardState[playerId] = nil
            if not placed then log("guard: walking player %d out of %s failed: %s", playerId, sector.id, tostring(reason)) end
        end, { fade = true, settleMs = 8000 })
    elseif spec.action == "eject" or spec.action == "out" then
        log("guard: player %d entered %s %s at %s WITHOUT permission (%s): moving them to the Sky Deck", playerId,
            sector.id, sector.name, fmtPos(pos), why)
        notify(playerId, "warning", spec.label .. " is restricted. Taking you back to the Sky Deck.")
        travel(playerId, "station", "guard " .. sector.id, function(placed, reason)
            guardState[playerId] = nil
            if not placed then log("guard: moving player %d out of %s failed: %s", playerId, sector.id, tostring(reason)) end
        end, { fade = true })
    else
        log("guard: player %d entered %s %s at %s without permission (%s): warned", playerId, sector.id, sector.name,
            fmtPos(pos), why)
        notify(playerId, "warning", spec.label .. ": staff only. You have been logged.")
    end
end

-- ------------------------------------------------------------------ sector reports from the players' games
RegisterNetEvent("crystal_palace:sector", function(report)
    local id = tonumber(source)
    if not id or type(report) ~= "table" then return end
    local now = GetGameTimer()
    if lastReport[id] and now - lastReport[id] < 250 then return end   -- a misbehaving client cannot flood the log
    lastReport[id] = now
    local pos = Open77.players.position(id)
    local text, sector = CrystalPalace.describe(pos)
    local claimed = type(report.id) == "string" and report.id:sub(1, 8) or "?"
    local previous = sectorOf[id]
    sectorOf[id] = sector and sector.id or "-"
    if cfg.log.sectorChanges then
        log("sector: player %d %s -> %s at %s (the game says %s)", id, tostring(previous or "?"), text, fmtPos(pos), claimed)
    end
    if debugOn[id] then notify(id, "info", "Sector " .. text, 3500) end
    if sector and cfg.shuttle.boardSectors[sector.id] and (not hinted[id] or now - hinted[id] > 300000) then
        hinted[id] = now
        notify(id, "info", "Sky Port: shuttle CP-7 to NCX Spaceport boards here. Type /" .. cfg.shuttle.command .. ".", 7000)
    end
    guardCheck(id, pos, sector)
    if CrystalPalace.hotelUpdate and not CrystalPalace.bodyAway(id) then
        CrystalPalace.hotelUpdate(id, pos, "sector report")
    end
end)

-- ------------------------------------------------------------------ commands
RegisterCommand("cp_go", function(source)
    local ok, reason = travel(source, "station", "cp_go", function(placed, why)
        if placed then notify(source, "success", "Welcome aboard the Crystal Palace.")
        else notify(source, "error", "Could not reach the station: " .. tostring(why)) end
    end)
    if not ok then notify(source, "error", "Not now: " .. tostring(reason)) end
end, true)

RegisterCommand("cp_back", function(source)
    local ok, reason = travel(source, "ncx", "cp_back", function(placed, why)
        if placed then notify(source, "success", "Back at NCX. Welcome home.")
        else notify(source, "error", "Could not land at NCX: " .. tostring(why)) end
    end)
    if not ok then notify(source, "error", "Not now: " .. tostring(reason)) end
end, true)

RegisterCommand("cp_where", function(source)
    local id = tonumber(source)
    if not id or id == 0 then log("cp_where: run it in game") return end
    local pos, text = whereIs(id)
    local sh = layout.shift
    if not pos then notify(id, "error", "No position yet.") return end
    local design = ("%.1f %.1f %.1f"):format(pos.x - sh.x, pos.y - sh.y, pos.z - sh.z)
    log("cp_where: player %d is in %s at %s (design %s), bucket %s", id, text, fmtPos(pos), design, tostring(pos.bucket))
    notify(id, "info", ("%s  |  %s  |  design %s"):format(text, fmtPos(pos), design), 9000)
end, false)

RegisterCommand("cp_debug", function(source)
    local id = tonumber(source)
    if not id or id == 0 then return end
    debugOn[id] = not debugOn[id] or nil
    log("cp_debug: player %d sector toasts %s", id, debugOn[id] and "on" or "off")
    notify(id, "info", "Sector toasts " .. (debugOn[id] and "on" or "off") .. ".")
    TriggerClientEvent("crystal_palace:debug", id, debugOn[id] == true)
end, true)

RegisterCommand("cp_status", function(source)
    log("status: version %s, build %s, station centre %s, bucket %d, server sky %s", VERSION, layout.build,
        fmtPos(layout.center), cfg.bucket, skyReady and "set" or ("not set (" .. tostring(skyNote) .. ")"))
    local onStation = 0
    for id, pos in pairs(Open77.players.positions() or {}) do
        local here = CrystalPalace.onStation(pos)
        if here then onStation = onStation + 1 end
        log("status: player %s at %s bucket %s%s", tostring(id), fmtPos(pos), tostring(pos.bucket),
            here and (" -- on the station: " .. (CrystalPalace.describe(pos))) or "")
    end
    for _, h in ipairs(history) do
        log("status: travel player %s -> %s %s %s %s (%s)", tostring(h.player), h.to, h.ok and "ok" or "FAILED",
            h.ok and tostring(h.state) or tostring(h.reason), h.ms and (tostring(h.ms) .. " ms") or "", tostring(h.why))
    end
    for id, w in pairs(landing) do
        log("status: landing player %s at %s watched for %.1f s, %d put-back%s, fall shield %s", tostring(id), w.label,
            (GetGameTimer() - w.started) / 1000, w.pins, w.pins == 1 and "" or "s", w.shield and "on" or "off")
    end
    if CrystalPalace.spawnStatus then CrystalPalace.spawnStatus() end
    if CrystalPalace.shuttleStatus then CrystalPalace.shuttleStatus() end
    if CrystalPalace.hotelStatus then CrystalPalace.hotelStatus() end
    if CrystalPalace.liftsStatus then CrystalPalace.liftsStatus() end
    if CrystalPalace.monitorStatus then CrystalPalace.monitorStatus() end
    if CrystalPalace.doorsStatus then CrystalPalace.doorsStatus() end
    if CrystalPalace.leftBehindStatus then CrystalPalace.leftBehindStatus() end
    if source and source ~= 0 then
        notify(source, "info", ("%d on the station, %d moves logged (server log)."):format(onStation, #history))
    end
end, true)

-- ------------------------------------------------------------------ joiners
-- With the join spawn on (config.spawn.onJoin, server/spawn.lua) every joiner is placed at the spawn point and that is
-- all. Without it: a player who quits on the station comes back with the station's coordinates but in bucket 0: put
-- them back in the station's bucket where they stand.
AddEventHandler("onPlayerReady", function(playerId, detail)
    local id = tonumber(playerId)
    if not id then return end
    if CrystalPalace.joinSpawn and CrystalPalace.joinSpawn(id, detail) then return end
    CreateThread(function()
        for _ = 1, 20 do
            Wait(1000)
            local read = Open77.players.get(id)
            if not read then return end
            if read.position then
                if CrystalPalace.onStation(read.position) and Open77.routingBuckets.getPlayer(id) ~= cfg.bucket then
                    log("rejoin: player %d joined on the station at %s (%s): back into its bucket", id,
                        fmtPos(read.position), (CrystalPalace.describe(read.position)))
                    if not (CrystalPalace.hotelRejoin and CrystalPalace.hotelRejoin(id, read.position)) then
                        travel(id, "station", "rejoined on the station")
                    end
                end
                return
            end
        end
    end)
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if not id then return end
    if sectorOf[id] then log("left: player %d disconnected in sector %s", id, tostring(sectorOf[id])) end
    sectorOf[id], debugOn[id], lastReport[id], guardState[id], travelling[id], hinted[id] = nil, nil, nil, nil, nil, nil
    landing[id] = nil
end)

-- A game that (re)starts this resource says hello: answer with the sky and the debug state.
RegisterNetEvent("crystal_palace:hello", function(info)
    local id = tonumber(source)
    if not id then return end
    local pos, text = whereIs(id)
    log("hello: player %d's game runs crystal_palace %s (%s), it stands %s", id,
        type(info) == "table" and tostring(info.version) or "?", type(info) == "table" and tostring(info.build) or "?",
        pos and text or "nowhere yet")
    if pos and CrystalPalace.onStation(pos) then skyFor(id, true, "game asked on the station") end
    if debugOn[id] then TriggerClientEvent("crystal_palace:debug", id, true) end
end)

-- r36: a game asks which base-game pieces stay off (client/vanilla.lua): config.vanilla
local vanillaAsked = {}
RegisterNetEvent("crystal_palace:vanilla?", function(info)
    local id = tonumber(source)
    if not id then return end
    local v = cfg.vanilla or {}
    local policy = { questTracker = v.questTracker == true, radioport = v.radioport == true, metroGates = v.metroGates == true,
                     metroTrains = v.metroTrains == true, trainScanMs = tonumber(v.trainScanMs) or 2500,
                     trainWatch = v.trainWatch ~= false, phone = v.phone == true }     -- r37.2: the base game's phone
    TriggerClientEvent("crystal_palace:vanilla", id, policy)
    if not vanillaAsked[id] then
        vanillaAsked[id] = true
        log("vanilla: player %d's game (%s) told: quest tracker %s, radioport %s, the metro gates' prompts %s, the base "
            .. "game's trains %s, the base game's phone %s", id, type(info) == "table" and tostring(info.v) or "?",
            policy.questTracker and "on" or "off", policy.radioport and "on" or "off", policy.metroGates and "on" or "off",
            policy.metroTrains and "on" or ("off (removed round every player: %s)"):format(policy.trainWatch and
                "the rails watched by rays, a look when they find a vehicle" or ("timed looks every %d ms"):format(policy.trainScanMs)),
            policy.phone and "on" or "off (its HUD row hidden, a missions mod's phone handed back)")
    end
end)
AddEventHandler("playerDropped", function() local id = tonumber(source) if id then vanillaAsked[id] = nil end end)

-- Every minute: who is where on the station (server positions, independent of what the games report), and the
-- guards checked again from the server's side (a game that never reports cannot dodge them).
CreateThread(function()
    while true do
        Wait(cfg.log.whereEveryMs)
        for id, pos in pairs(Open77.players.positions() or {}) do
            if CrystalPalace.onStation(pos) then
                local text, sector = CrystalPalace.describe(pos)
                log("where: player %s in %s at %s, bucket %s", tostring(id), text, fmtPos(pos), tostring(pos.bucket))
                guardCheck(tonumber(id), pos, sector)
            end
        end
    end
end)

-- The guard also runs every 2 s for players in a guarded sector (cheap: only positions inside the station), and
-- players reaching an NCX boarding spot (the terminal, the gate, the pad) are told how to board.
CreateThread(function()
    while true do
        Wait(2000)
        for id, pos in pairs(Open77.players.positions() or {}) do
            local pid = tonumber(id)
            local spot = pid and not CrystalPalace.onStation(pos) and CrystalPalace.ncxSpot(pos) or nil
            if spot and (not hinted[pid] or GetGameTimer() - hinted[pid] > 300000) then
                hinted[pid] = GetGameTimer()
                log("hint: player %d at the %s (%s): told how to board", pid, spot, fmtPos(pos))
                notify(pid, "info", "NCX Spaceport: the shuttle to the Crystal Palace boards here. Type /" ..
                    cfg.shuttle.command .. ".", 7000)
            end
            if CrystalPalace.onStation(pos) then
                local _, sector = CrystalPalace.describe(pos)
                if sector and sector.guard then guardCheck(tonumber(id), pos, sector)
                elseif guardState[tonumber(id)] then guardState[tonumber(id)] = nil end
            end
        end
    end
end)

-- ------------------------------------------------------------------ the station's buckets, left behind (0.23.1)
-- A player leaves the station by more than the palace's own moves: an admin's /send (opx_infinity's Server.Place
-- respawns a player IN THE BUCKET THEY ARE IN), a respawn after a death on the station (a hospital in the bucket they
-- died in), another resource's teleport. They then stand in Night City in the station's bucket, where nothing of Night
-- City is theirs: on an RP server running opx_infinity (2026-11-24) a player sent from the station to the city sat on
-- the ripperdoc's chair (bucket 0) and was told "Get closer to the chair.". So every everyMs (2 s) a player who is off
-- the station in one of the palace's buckets -- the station's, a hotel room's, or their own private copy (another
-- player's number there is some other resource's bucket, not the palace's) -- on `sightings` (2) sweeps in a row, alive
-- by the platform's life record, not on one of the palace's own moves (a flight, the join spawn placing them, a landing
-- watched) and not watching the CCTV from a camera's spot, is put back in Night City's bucket
-- (config.leftBehind.worldBucket, 0) where they stand. Every step is logged -- seen, put back (with the bucket read
-- back after it) or FAILED, or no longer counted and why -- and mirrored to that player's own game log.
local lbcfg = type(cfg.leftBehind) == "table" and cfg.leftBehind or {}
local LB_ON = lbcfg.enabled ~= false
local WORLD_BUCKET = math.floor(tonumber(lbcfg.worldBucket) or 0)
local LB_EVERY_MS = math.max(500, math.floor(tonumber(lbcfg.everyMs) or 2000))
local LB_SIGHTINGS = math.max(1, math.floor(tonumber(lbcfg.sightings) or 2))
local LB_ROOMS = type(layout.hotel) == "table" and type(layout.hotel.rooms) == "table" and #layout.hotel.rooms or 500
local strayed = {}           -- playerId -> { since, bucket, seen }: off the station in a palace bucket, not yet put back
local leftBehind = { fixed = 0, failed = 0, dropped = 0, last = nil }

--- What the palace calls bucket b for player pid ("the station's", "room 12's", "their own private copy's"), or nil
--- when b is not a bucket the palace puts that player in.
local function leftIn(b, pid)
    b = tonumber(b)
    if not b then return nil end
    if b == cfg.bucket then return "the station's" end
    local h = type(cfg.hotel) == "table" and cfg.hotel or {}
    local rooms, private = tonumber(h.roomBucketBase), tonumber(h.privateBucketBase)
    if rooms and b > rooms and b <= rooms + LB_ROOMS then return ("room %d's"):format(b - rooms) end
    if private and pid and b == private + pid then return "their own private copy's" end
    return nil
end
CrystalPalace.leftIn = leftIn

--- Alive by the platform's life record (and the phase): true when this server cannot say; false with no record (the
--- continue screen) or in any other phase -- dead, respawning, recovering: whatever is placing them is not done yet.
local function lbLife(id)
    local get = Open77.players.getLifeState
    if type(get) ~= "function" then return true, "?" end
    local ok, life = pcall(get, id)
    if not ok then return true, "?" end
    if type(life) ~= "table" then return false, "none" end
    local phase = tostring(life.phase or "alive")
    return phase == "alive", phase
end

--- Why the palace itself has this player off the station now, or nil.
local function lbBusy(id)
    if travelling[id] then return "on the palace's move to " .. tostring(travelling[id]) end
    if landing[id] then return "its landing at " .. tostring(landing[id].label) .. " watched" end
    local placing = CrystalPalace.joinPlacing and CrystalPalace.joinPlacing(id)
    if placing then return "the " .. tostring(placing) .. " placing them" end
    local away = CrystalPalace.bodyAway(id)
    if away then return away end
    return nil
end

--- A left-behind line: the server log and the player's own game log.
local function lbLog(id, fmt, ...)
    local line = ("left behind: " .. fmt):format(...)
    log("%s", line)
    pcall(TriggerClientEvent, "crystal_palace:joinlog", id, line)
end

local function lbWhere(pos)
    return fmtPos(pos) .. " (" .. tostring((CrystalPalace.describe(pos))) .. ")"
end

--- Put player id (at pos, in bucket b: what) back in Night City's bucket where they stand. True when it is done.
local function lbBack(id, pos, b, what, s)
    local rb = Open77.routingBuckets
    local ok, res, reason, how
    if type(rb) == "table" and type(rb.setPlayer) == "function" then
        how = "routingBuckets.setPlayer"
        ok, res, reason = pcall(rb.setPlayer, id, WORLD_BUCKET)
    elseif type(Open77.players.teleport) == "function" then
        -- an older server without the seamless bucket change: a teleport on the spot carries the bucket
        how = "a teleport on the spot"
        ok, res, reason = pcall(Open77.players.teleport, id, { x = pos.x, y = pos.y, z = pos.z },
            { bucket = WORLD_BUCKET, fade = false })
    else
        how = "nothing"
        ok, res, reason = true, false, "this server has neither Open77.routingBuckets.setPlayer nor Open77.players.teleport"
    end
    local secs = (GetGameTimer() - s.since) / 1000
    if not ok or res == false or (res == nil and reason ~= nil) then
        leftBehind.failed = leftBehind.failed + 1
        s.fails = (s.fails or 0) + 1
        -- tried again on every sweep; said the first time and then every 15th (30 s)
        if s.fails == 1 or s.fails % 15 == 0 then
            lbLog(id, "player %d off the station at %s in %s bucket %d for %.1f s: back into Night City's bucket %d with "
                .. "%s FAILED (%d time%s): %s -- tried again on every sweep", id, lbWhere(pos), what, b, secs,
                WORLD_BUCKET, how, s.fails, s.fails == 1 and "" or "s", tostring(ok and reason or res))
        end
        return false
    end
    leftBehind.fixed = leftBehind.fixed + 1
    local okA, after = false, nil
    if type(rb) == "table" and type(rb.getPlayer) == "function" then okA, after = pcall(rb.getPlayer, id) end
    leftBehind.last = ("player %d at %s, %s bucket %d -> %d"):format(id, fmtPos(pos), what, b, WORLD_BUCKET)
    lbLog(id, "player %d was off the station at %s in %s bucket %d for %.1f s (%d sweeps) -- moved there by something "
        .. "that is not the palace (an admin's /send, a respawn, another resource's teleport): back into Night City's "
        .. "bucket %d (%s)%s%s", id, lbWhere(pos), what, b, secs, s.seen, WORLD_BUCKET, how,
        not okA and " -- bucket not read back" or (tonumber(after) == WORLD_BUCKET and ", reads back " .. tostring(after))
        or (" -- READS BACK " .. tostring(after)),
        (s.fails or 0) > 0 and (" -- after %d refusal%s"):format(s.fails, s.fails == 1 and "" or "s") or "")
    return true
end

--- One sweep: who is off the station in one of the palace's buckets; the sightings-th sweep in a row puts them back.
local function lbSweep()
    local seen = {}
    for id, pos in pairs(Open77.players.positions() or {}) do
        local pid = tonumber(id)
        local b = pid and type(pos) == "table" and tonumber(pos.bucket) or nil
        local what = b and leftIn(b, pid)
        if what and not CrystalPalace.onStation(pos) then
            seen[pid] = true
            local s = strayed[pid]
            local busy = lbBusy(pid)
            local alive, phase = lbLife(pid)
            if busy or not alive then
                if s then
                    leftBehind.dropped = leftBehind.dropped + 1
                    lbLog(pid, "player %d no longer counted: %s -- counted again once that is over", pid,
                        busy or ("life " .. phase))
                end
                strayed[pid] = nil
            elseif not s or s.bucket ~= b then
                strayed[pid] = { since = GetGameTimer(), bucket = b, seen = 1 }
                if LB_SIGHTINGS > 1 then
                    lbLog(pid, "player %d off the station at %s in %s bucket %d: seen once -- back into Night City's "
                        .. "bucket %d if still so in %.0f s", pid, lbWhere(pos), what, b, WORLD_BUCKET,
                        (LB_SIGHTINGS - 1) * LB_EVERY_MS / 1000)
                elseif lbBack(pid, pos, b, what, strayed[pid]) then
                    strayed[pid] = nil
                end
            else
                s.seen = s.seen + 1
                if s.seen >= LB_SIGHTINGS and lbBack(pid, pos, b, what, s) then strayed[pid] = nil end
            end
        end
    end
    for pid, s in pairs(strayed) do
        if not seen[pid] then
            local pos = Open77.players.position(pid)
            -- positions() leaves out a snapshot older than 2 s: one still left behind by its last position stays counted
            if not (pos and leftIn(pos.bucket, pid) and not CrystalPalace.onStation(pos)) then
                strayed[pid] = nil
                if pos then
                    leftBehind.dropped = leftBehind.dropped + 1
                    lbLog(pid, "player %d no longer counted: now at %s in bucket %s, %.1f s after they were seen -- "
                        .. "nothing to do", pid, lbWhere(pos), tostring(pos.bucket), (GetGameTimer() - s.since) / 1000)
                end
            end
        end
    end
end
CrystalPalace.leftBehindSweep = lbSweep

function CrystalPalace.leftBehindStatus()
    local counting = {}
    for pid, s in pairs(strayed) do
        counting[#counting + 1] = ("player %d (bucket %d, %d sweep%s)"):format(pid, s.bucket, s.seen, s.seen == 1 and "" or "s")
    end
    table.sort(counting)
    log("status: left behind %s, back into bucket %d after %d sweeps of %.0f s: %d put back, %d failed, %d no longer "
        .. "counted%s%s", LB_ON and "on" or "OFF (config.leftBehind.enabled = false)", WORLD_BUCKET, LB_SIGHTINGS,
        LB_EVERY_MS / 1000, leftBehind.fixed, leftBehind.failed, leftBehind.dropped,
        #counting > 0 and ("; counting " .. table.concat(counting, ", ")) or "",
        leftBehind.last and ("; the last: " .. leftBehind.last) or "")
end

function CrystalPalace.leftBehindStart()
    local h = type(cfg.hotel) == "table" and cfg.hotel or {}
    if not LB_ON then
        log("left behind: OFF (config.leftBehind.enabled = false) -- a player moved off the station by something else "
            .. "keeps the palace's bucket")
        return
    end
    log("left behind: on -- every %.0f s, a player off the station in one of the palace's buckets (the station's %d, a "
        .. "hotel room's %s-%s, their own private copy's %s + their id) on %d sweep%s in a row, alive and not on one of "
        .. "the palace's own moves, is put back in Night City's bucket %d (%s)", LB_EVERY_MS / 1000, cfg.bucket,
        tostring(tonumber(h.roomBucketBase) and h.roomBucketBase + 1 or "?"),
        tostring(tonumber(h.roomBucketBase) and h.roomBucketBase + LB_ROOMS or "?"), tostring(h.privateBucketBase or "?"),
        LB_SIGHTINGS, LB_SIGHTINGS == 1 and "" or "s", WORLD_BUCKET,
        (type(Open77.routingBuckets) == "table" and type(Open77.routingBuckets.setPlayer) == "function")
        and "routingBuckets.setPlayer" or "a teleport on the spot: this server has no routingBuckets.setPlayer")
end

if LB_ON then
    CreateThread(function()
        while true do
            Wait(LB_EVERY_MS)
            local ok, err = pcall(lbSweep)
            if not ok then log("left behind: the sweep FAILED: %s", tostring(err)) end
        end
    end)
end

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if id then strayed[id] = nil end
end)

-- ------------------------------------------------------------------ exports for other resources
exports("travel", function(playerId, where, why) return travel(playerId, where, why) end)
exports("isOnStation", function(playerId)
    local pos = Open77.players.position(tonumber(playerId) or -1)
    return pos ~= nil and CrystalPalace.onStation(pos)
end)
exports("sectorOf", function(playerId)
    local pos = Open77.players.position(tonumber(playerId) or -1)
    local _, sector = CrystalPalace.describe(pos)
    return sector and sector.id or nil
end)

AddEventHandler("onResourceStart", function(name)
    if name ~= RESOURCE then return end
    log("started %s: build %s, station centre %s (radius %.0f), %d sectors, bucket %d, Sky Port %s, NCX %s", VERSION,
        layout.build, fmtPos(layout.center), layout.radius, #layout.sectors, cfg.bucket, fmtPos(cfg.station.arrival),
        fmtPos(cfg.ncx.arrival))
    -- r22: the guards and how many sectors each holds (the deploy kit reads this line). A sector whose guard has no
    -- settings in config.guards would let everyone in: it is named.
    local held, order, unset = {}, {}, {}
    for _, s in ipairs(layout.sectors) do
        if s.guard and cfg.guards[s.guard] then
            if not held[s.guard] then held[s.guard] = 0 order[#order + 1] = s.guard end
            held[s.guard] = held[s.guard] + 1
        elseif s.guard then
            unset[#unset + 1] = ("%s (%s)"):format(s.id, tostring(s.guard))
        end
    end
    table.sort(order)
    local guards = {}
    for _, g in ipairs(order) do guards[#guards + 1] = ("%s %d (%s)"):format(g, held[g], cfg.guards[g].action or "warn") end
    log("guards: %s%s", #guards > 0 and table.concat(guards, ", ") or "none",
        #unset > 0 and ("; NO SETTINGS, open to everyone: " .. table.concat(unset, ", ")) or "")
    local spots = { ("%s %s"):format(cfg.ncx.arrival.name or "arrival", fmtPos(cfg.ncx.arrival)) }
    for _, p in ipairs(cfg.ncx.boardPoints or {}) do spots[#spots + 1] = ("%s %s"):format(p.name, fmtPos(p)) end
    log("ncx: flights down land at %s %s heading %.1f; /shuttle flies up within %.0f m of: %s", cfg.ncx.arrival.name or
        cfg.ncx.name, fmtPos(cfg.ncx.arrival), cfg.ncx.arrival.heading or 0, cfg.ncx.boardRadius, table.concat(spots, ", "))
    log("landing guard: %s -- after a move across the map a player who sinks more than %.0f m below the mark is put "
        .. "back on it for %.0f s (up to %d times), fall damage off meanwhile: %s", (tonumber(lcfg.guardMs) or 12000) > 0
        and "on" or "off", tonumber(lcfg.dropM) or 3.0, (tonumber(lcfg.guardMs) or 12000) / 1000, tonumber(lcfg.maxPins) or 3,
        lcfg.fallShield == false and "no" or (type(Open77.players.setFallDamage) == "function" and "yes" or
        "no (no Open77.players.setFallDamage here)"))
    if CrystalPalace.leftBehindStart then CrystalPalace.leftBehindStart() end
    if ensureSky() then return end
    CreateThread(function()
        for _ = 1, 10 do
            Wait(30000)
            if ensureSky(true) then return end
        end
    end)
end)

AddEventHandler("onResourceStop", function(name)
    if name ~= RESOURCE then return end
    if skyReady and type(Open77.environment.clearBucket) == "function" then
        local okCall, cleared, why = pcall(Open77.environment.clearBucket, cfg.bucket)
        log("stopped: server sky cleared=%s %s", tostring(okCall and cleared), tostring(why or ""))
    else
        log("stopped")
    end
end)
