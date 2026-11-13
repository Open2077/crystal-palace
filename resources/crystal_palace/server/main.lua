-- Crystal Palace (server): travel between NCX and the station, the station's sky, sectors, staff guards.
--
-- Commands (operators): cp_go, cp_back, cp_status, cp_debug, cp_rooms, cp_spawn (server/spawn.lua).  Everyone: cp_where,
-- shuttle (server/shuttle.lua), room (the Grand Hotel, server/hotel.lua).
-- Every joiner starts at the spawn point on the Sky Deck (server/spawn.lua, config.spawn).
-- Every move is logged with its outcome and timing, every sector change a player's game reports is logged, and once a
-- minute every player on the station is logged with their sector. Failures always name their reason.
local cfg = CrystalPalace.config
local layout = CrystalPalace.layout
local RESOURCE = GetCurrentResourceName()
local VERSION = "0.5.1"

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

--- Move a player to "station" | "cabin" | "lobby" | "ncx" | { pos, bucket, label }. Returns true when the move
--- started, or false, reason.
--- onDone(placed|nil, reason) runs when it is over. opts.fade (default true), opts.settleMs: the player's game's own
--- budget to settle the body (the platform's teleport timeoutMs, 1000..30000; default 30000 for a move further than
--- FAR_M or from an unknown place -- it streams a whole new area -- else 12000).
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
    local settleMs = math.floor(tonumber(opts and opts.settleMs) or ((dist == nil or dist > FAR_M) and 30000 or 12000))
    settleMs = math.max(1000, math.min(30000, settleMs))
    local started = GetGameTimer()
    local okCall, promise, refused = pcall(Open77.players.teleport, playerId, dest, {
        heading = dest.heading, bucket = bucket, fade = not (opts and opts.fade == false), dismount = true,
        timeoutMs = settleMs,
    })
    if not okCall then promise, refused = nil, "teleport error: " .. tostring(promise) end
    if not promise then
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
        if onDone then onDone(placed) end
    end)
    return true
end
CrystalPalace.travel = travel

-- ------------------------------------------------------------------ staff guards
local function allowed(playerId, guard)
    local spec = cfg.guards[guard]
    if not spec then return true, "no guard" end
    if type(Open77.acl) ~= "table" or type(Open77.acl.isAllowed) ~= "function" then return false, "no acl api" end
    for _, permission in ipairs(spec.permissions) do
        local ok, yes = pcall(Open77.acl.isAllowed, playerId, permission)
        if ok and yes == true then return true, permission end
    end
    return false, "none of " .. table.concat(spec.permissions, ", ")
end
CrystalPalace.allowed = allowed

local guardState = {}   -- playerId -> sector id the guard last acted on
local function guardCheck(playerId, pos, sector)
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
    if spec.action == "eject" then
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
    if CrystalPalace.hotelUpdate then CrystalPalace.hotelUpdate(id, pos, "sector report") end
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
    if CrystalPalace.spawnStatus then CrystalPalace.spawnStatus() end
    if CrystalPalace.shuttleStatus then CrystalPalace.shuttleStatus() end
    if CrystalPalace.hotelStatus then CrystalPalace.hotelStatus() end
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
-- players reaching the NCX gate are told how to board.
CreateThread(function()
    while true do
        Wait(2000)
        for id, pos in pairs(Open77.players.positions() or {}) do
            local pid = tonumber(id)
            if pid and not CrystalPalace.onStation(pos) and CrystalPalace.distance(pos, cfg.ncx.arrival) <= cfg.ncx.boardRadius
                and (not hinted[pid] or GetGameTimer() - hinted[pid] > 300000) then
                hinted[pid] = GetGameTimer()
                log("hint: player %d at the NCX gate (%s): told how to board", pid, fmtPos(pos))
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
