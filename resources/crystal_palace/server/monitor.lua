-- Crystal Palace (server): the live staff monitor -- who is in which sector of the palace, for staff.
--
-- Every config.monitor.everyMs the server sorts everyone it has a position for into the station's sectors (its own
-- positions, not what the games report) and sends the list to every staff member watching; client/monitor.lua draws
-- it as a panel on the right of the screen (NativeUI). A player in a guarded sector without that guard's permission
-- is an ALERT (the guard moves them out within two seconds; the monitor shows them meanwhile).
--
-- /cp_monitor turns it on or off for whoever types it (staff only: config.monitor.permissions; /cp_monitor on|off
-- says which). At the operator desks under the monitoring office's screen wall (layout.monitorDesks) it comes on by
-- itself and goes off when the player walks away -- unless they turned it on with the command, and a player who turns
-- it off at a desk keeps it off until they have left the desks. Typed in the server console, /cp_monitor writes the
-- list to the server log.
--
-- r45: the monitoring office's desks carry VANTA//OS consoles: whoever of the staff sits down at one gets the list in the
-- console's own palace program (crystal_palace:monitor:console; the payload says console = true and the game draws no
-- panel over the screen); just standing there shows nothing any more.
--
-- A game without NativeUI (Open77 clients before op77.212) says so, and gets the list as a notification instead, at
-- most every config.monitor.fallbackMs and only when it changed.
--
-- Logged: every watcher on and off with the reason and how long they watched, refusals, send failures, a game that
-- cannot draw the panel, and while anyone watches a summary line every config.monitor.logEveryMs.
local cfg = CrystalPalace.config
local mc = cfg.monitor or {}
local layout = CrystalPalace.layout
local log = CrystalPalace.log
local notify = CrystalPalace.notify
local fmtPos = CrystalPalace.fmtPos

local COMMAND = mc.command or "cp_monitor"
local EVERY_MS = math.max(1000, tonumber(mc.everyMs) or 3000)
local DESK_MS = math.max(250, tonumber(mc.deskCheckMs) or 1000)
local DESK_R = tonumber(mc.deskRadius) or 2.5
local MAX_NAMES = math.max(1, math.tointeger(mc.maxNames) or 8)
local MAX_ROWS = math.max(4, math.tointeger(mc.maxRows) or 24)
local FALLBACK_MS = math.max(3000, tonumber(mc.fallbackMs) or 10000)
local LOG_EVERY_MS = math.max(10000, tonumber(mc.logEveryMs) or 60000)
local PERMS = mc.permissions or { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" }
local DESKS = layout.monitorDesks or {}
-- r28: the Sky Port's checkpoint desks (where the staff stand behind each dock's desk), each with its own radius
local CHECK_DESKS = {}
if mc.checkpointDesks ~= false and type(layout.skyport) == "table" then
    for _, d in ipairs(layout.skyport.docks or {}) do
        local desk = d.desk
        if type(desk) == "table" and type(desk.staff) == "table" and type(desk.staff.x) == "number" then
            CHECK_DESKS[#CHECK_DESKS + 1] = { x = desk.staff.x, y = desk.staff.y, z = tonumber(desk.z) or 0,
                                              r = tonumber(desk.radius) or DESK_R, dock = d.n }
        end
    end
end
local SCANS_SHOWN = math.max(0, math.tointeger(mc.scansShown) or 6)

--- r28b: what the dome's CCTV screens show, for the panel: { n, cam, name, pin } (server/cctv.lua)
local function cctvWall()
    if mc.cctvShown == false or type(CrystalPalace.cctvWall) ~= "function" then return {} end
    local ok, list = pcall(CrystalPalace.cctvWall)
    if not ok or type(list) ~= "table" then return {} end
    local out = {}
    for i, e in ipairs(list) do
        out[i] = { n = tostring(e.n or i), cam = tostring(e.cam or ""), name = tostring(e.name or ""),
                   pin = e.pinned and "PINNED" or "" }
    end
    return out
end

--- r28: the checkpoints' latest scans for the panel: { at, name, where, result } (newest first)
local function scans()
    if SCANS_SHOWN == 0 or type(CrystalPalace.recentScans) ~= "function" then return {} end
    local ok, list = pcall(CrystalPalace.recentScans, SCANS_SHOWN)
    if not ok or type(list) ~= "table" then return {} end
    local out = {}
    for i, e in ipairs(list) do
        out[i] = { at = tostring(e.at or ""), name = tostring(e.name or "?"), where = tostring(e.where or ""),
                   result = tostring(e.result or "") }
    end
    return out
end


local function now() return GetGameTimer() end

-- the wall clock for the panel's "live" stamp (the server sandbox has no os.date): UTC from Open77.time.unix
local function clock()
    local ok, unix = pcall(function() return Open77.time.unix() end)
    if ok and type(unix) == "number" then
        local s = math.floor(unix) % 86400
        return ("%02d:%02d:%02d UTC"):format(s // 3600, (s % 3600) // 60, s % 60)
    end
    local s = math.floor(now() / 1000)
    return ("+%d:%02d:%02d"):format(s // 3600, (s % 3600) // 60, s % 60)
end

-- the order the sectors are listed in: the station's own order (first match wins), so rows never jump about
local ORDER, NAMES = {}, {}
for i, s in ipairs(layout.sectors) do
    if not ORDER[s.id] then ORDER[s.id], NAMES[s.id] = i, s.name end
end

local watchers = {}      -- playerId -> { manual, desk, since, sent, noui, lastFallback, lastText, failNote }
local deskMuted = {}     -- playerId -> true: turned off at a desk; stays off until they leave the desks
local permCache = {}     -- playerId -> { yes, why, at }
local refusedNote = {}   -- playerId -> ms of the last "no permission at a desk" line
local stats = { snapshots = 0, sends = 0, failures = 0, fallbacks = 0, lastLog = 0 }

local function permitted(playerId)
    local c = permCache[playerId]
    if c and now() - c.at < 10000 then return c.yes, c.why end
    local yes, why = CrystalPalace.permitted(playerId, PERMS)
    permCache[playerId] = { yes = yes, why = why, at = now() }
    return yes, why
end

local function nameOf(playerId)
    local ok, read = pcall(Open77.players.get, playerId)
    local n = ok and type(read) == "table" and type(read.name) == "string" and read.name or nil
    if not n or n == "" then return "#" .. tostring(playerId) end
    n = n:gsub("[%c]", "")
    if #n > 22 then n = n:sub(1, 21) .. "~" end
    return n
end

local function onlineCount(positions)
    if type(Open77.players.all) == "function" then
        local ok, ids = pcall(Open77.players.all)
        if ok and type(ids) == "table" then return #ids end
    end
    local n = 0
    for _ in pairs(positions) do n = n + 1 end
    return n
end

-- The list everyone watching gets: { at, online, aboard, away, occupied, alerts, rows = { { id, name, who, count,
-- guarded, alert } } } -- rows in the station's order; past MAX_ROWS the busiest are kept and the rest summed up.
local function snapshot()
    local positions = Open77.players.positions() or {}
    local by, aboard, away, alerts = {}, 0, 0, 0
    for rawId, pos in pairs(positions) do
        local id = tonumber(rawId)
        if id and CrystalPalace.onStation(pos) then
            aboard = aboard + 1
            local s = CrystalPalace.sectorAt(pos)
            local key = s and s.id or "?"
            local row = by[key]
            if not row then
                row = { id = key, name = s and NAMES[s.id] or "Between sectors", guard = s and s.guard or nil,
                        players = {}, alert = false }
                by[key] = row
            end
            local intruder = false
            if s and s.guard and cfg.guards[s.guard] then
                local yes = CrystalPalace.allowed(id, s.guard)
                intruder = not yes
            end
            if intruder then alerts = alerts + 1 row.alert = true end
            local nm = nameOf(id)
            local key = nm:sub(1, 1) == "#" and ("~%010d"):format(id) or nm:lower()
            row.players[#row.players + 1] = { id = id, name = nm, key = key, intruder = intruder }
        elseif id then
            away = away + 1
        end
    end
    local list = {}
    for _, row in pairs(by) do list[#list + 1] = row end
    local rest, restN = 0, 0
    if #list > MAX_ROWS then
        table.sort(list, function(a, b)
            if #a.players ~= #b.players then return #a.players > #b.players end
            return (ORDER[a.id] or 9999) < (ORDER[b.id] or 9999)
        end)
        for i = #list, MAX_ROWS, -1 do
            rest, restN = rest + 1, restN + #list[i].players
            list[i] = nil
        end
    end
    table.sort(list, function(a, b) return (ORDER[a.id] or 9999) < (ORDER[b.id] or 9999) end)
    local rows = {}
    for _, row in ipairs(list) do
        table.sort(row.players, function(a, b)            -- intruders first, then by name (#ids by number)
            if a.intruder ~= b.intruder then return a.intruder end
            return a.key < b.key
        end)
        local names = {}
        for i, pl in ipairs(row.players) do
            if i > MAX_NAMES then names[#names + 1] = ("+%d more"):format(#row.players - MAX_NAMES) break end
            names[#names + 1] = pl.intruder and ("!" .. pl.name) or pl.name
        end
        rows[#rows + 1] = { id = row.id, name = row.name, who = table.concat(names, ", "), count = #row.players,
                            guarded = row.guard ~= nil, alert = row.alert }
    end
    if rest > 0 then
        rows[#rows + 1] = { id = "+" .. rest, name = ("%d more sectors"):format(rest), who = "", count = restN,
                            guarded = false, alert = false }
    end
    stats.snapshots = stats.snapshots + 1
    return { at = clock(), online = onlineCount(positions), aboard = aboard, away = away,
             occupied = #list + rest, alerts = alerts, rows = rows, scans = scans(), cctv = cctvWall() }
end

local function summaryText(snap, limit)
    local parts = {}
    for _, r in ipairs(snap.rows) do parts[#parts + 1] = ("%s %d"):format(r.id, r.count) end
    local text = table.concat(parts, ", ")
    if limit and #text > limit then text = text:sub(1, limit - 3) .. "..." end
    return text
end

local function send(id, payload)
    local w = watchers[id]
    local ok, err = pcall(TriggerClientEvent, "crystal_palace:monitor", id, payload)
    if ok then
        stats.sends = stats.sends + 1
        if w then w.sent = w.sent + 1 end
        return true
    end
    stats.failures = stats.failures + 1
    if w and (not w.failNote or now() - w.failNote > 60000) then
        w.failNote = now()
        log("monitor: sending the list to player %d failed: %s", id, tostring(err))
    end
    return false
end

local function payloadFor(id, w, snap)
    local p = { on = true, at = snap.at, online = snap.online, aboard = snap.aboard, occupied = snap.occupied,
                alerts = snap.alerts, rows = snap.rows, scans = snap.scans or scans(), cctv = snap.cctv or cctvWall(),
                source = w.manual and "COMMAND" or (w.checkpoint and "CHECKPOINT" or (w.console and "CONSOLE" or "DESK")),
                why = w.manual and "command" or (w.console and "console" or "desk"), console = w.console or nil,
                panel = w.manual or w.desk or nil }
    if w.manual then
        p.foot = ("Every %.0f s  ·  %d in Night City  ·  /%s off to close"):format(EVERY_MS / 1000, snap.away, COMMAND)
    else
        p.foot = ("Every %.0f s  ·  %d in Night City  ·  leave the desk to close"):format(EVERY_MS / 1000, snap.away)
    end
    return p
end

local function fallback(id, w, snap)
    local t = now()
    local text = ("%d aboard%s: %s"):format(snap.aboard, snap.alerts > 0 and (", " .. snap.alerts .. " ALERT") or "",
        #snap.rows > 0 and summaryText(snap, 240) or "nobody")
    if text == w.lastText and w.lastFallback and t - w.lastFallback < 30000 then return end
    if w.lastFallback and t - w.lastFallback < FALLBACK_MS then return end
    w.lastText, w.lastFallback = text, t
    stats.fallbacks = stats.fallbacks + 1
    notify(id, snap.alerts > 0 and "warning" or "info", "Palace monitor  ·  " .. text, FALLBACK_MS)
end

local function push(id, snap)
    local w = watchers[id]
    if not w then return end
    if w.noui then fallback(id, w, snap) return end
    send(id, payloadFor(id, w, snap))
end

local function start(id, how, detail, dock)
    local w = watchers[id]
    if w then                                           -- already watching: the other way in is noted, nothing else
        if how == "command" then w.manual = true elseif how == "console" then w.console = true else w.desk = true end
        log("monitor: player %d %s (%s) -- already on", id, how == "command" and "turned it on by command too" or
            (how == "console" and "sat down at a console too" or "at an operator desk too"), tostring(detail))
        push(id, snapshot())
        return
    end
    w = { manual = how == "command", desk = how == "desk", console = how == "console" or nil, checkpoint = dock, since = now(), sent = 0 }
    watchers[id] = w
    local n = 0
    for _ in pairs(watchers) do n = n + 1 end
    log("monitor: player %d on (%s%s) -- %d watching", id, how, detail and (", " .. detail) or "", n)
    push(id, snapshot())
end

local function stop(id, why)
    local w = watchers[id]
    if not w then return end
    watchers[id] = nil
    log("monitor: player %d off (%s) after %.0f s, %d list(s) sent%s", id, why, (now() - w.since) / 1000, w.sent,
        w.noui and (", notifications instead: " .. w.noui) or "")
    send(id, { on = false, why = why })
end

--- the desk a position is at: its number, how far, and (r28) the checkpoint's dock for a Sky Port checkpoint desk
local function nearDesk(pos)
    if type(pos) ~= "table" or type(pos.x) ~= "number" then return nil end
    for i, d in ipairs(DESKS) do
        local dx, dy, dz = pos.x - d.x, pos.y - d.y, (pos.z or 0) - d.z
        if dx * dx + dy * dy <= DESK_R * DESK_R and math.abs(dz) <= 2.0 then
            return i, math.sqrt(dx * dx + dy * dy)
        end
    end
    for i, d in ipairs(CHECK_DESKS) do
        local dx, dy, dz = pos.x - d.x, pos.y - d.y, (pos.z or 0) - d.z
        if dx * dx + dy * dy <= d.r * d.r and math.abs(dz) <= 2.0 then
            return #DESKS + i, math.sqrt(dx * dx + dy * dy), d.dock
        end
    end
    return nil
end
CrystalPalace.monitorNearDesk = nearDesk

-- ------------------------------------------------------------------ /cp_monitor
RegisterCommand(COMMAND, function(source, args)
    local id = tonumber(source) or 0
    local want = type(args) == "table" and tostring(args[1] or ""):lower() or ""
    if id == 0 then
        local snap = snapshot()
        log("monitor: %s  %d online, %d aboard, %d in Night City, %d sector(s) occupied, %d alert(s)", snap.at,
            snap.online, snap.aboard, snap.away, snap.occupied, snap.alerts)
        for _, r in ipairs(snap.rows) do
            log("monitor:   %-5s %-34s %3d  %s%s", r.id, r.name, r.count, r.who, r.alert and "  << ALERT" or "")
        end
        return
    end
    local yes, why = permitted(id)
    if not yes then
        log("monitor: player %d typed /%s without permission (%s): refused", id, COMMAND, tostring(why))
        notify(id, "error", "The live staff monitor is for palace staff.")
        return
    end
    local w = watchers[id]
    local showing = w ~= nil
    local turnOn = (want == "on") or (want ~= "off" and not showing)
    if turnOn then
        if w and w.manual then notify(id, "info", "The staff monitor is already on.", 3000) return end
        deskMuted[id] = nil
        start(id, "command", "/" .. COMMAND .. " (" .. tostring(why) .. ")")
        notify(id, "success", ("Staff monitor on: every sector, every %.0f s. /%s off to close."):format(EVERY_MS / 1000,
            COMMAND), 5000)
    else
        if not showing then notify(id, "info", "The staff monitor is off.", 3000) return end
        if w.desk and nearDesk(Open77.players.position(id)) then deskMuted[id] = true end
        stop(id, "/" .. COMMAND .. " off")
        notify(id, "info", "Staff monitor off.", 3000)
    end
end, false)

-- A game that cannot draw the panel (no NativeUI): the list comes as notifications instead.
RegisterNetEvent("crystal_palace:monitor_noui", function(reason)
    local id = tonumber(source)
    if not id then return end
    local w = watchers[id]
    local why = tostring(reason or "?"):sub(1, 120)
    log("monitor: player %d's game cannot draw the panel (%s)%s", id, why,
        w and ": notifications instead" or " (not watching: ignored)")
    if w and not w.noui then
        w.noui = why
        push(id, snapshot())
    end
end)

-- r45: sat down at a VANTA//OS console, or up from it (client/monitor.lua)
RegisterNetEvent("crystal_palace:monitor:console", function(on)
    local id = tonumber(source)
    if not id then return end
    local w = watchers[id]
    if on == true then
        local yes, why = permitted(id)
        if not yes then
            log("monitor: player %d sat down at a console without permission (%s): the list stays away", id, tostring(why))
            return
        end
        start(id, "console", "VANTA//OS; " .. tostring(why))
    elseif w and w.console then
        w.console = nil
        if not w.manual and not w.desk then stop(id, "up from the console") end
    end
end)

local function consolesHere()
    return type(CrystalPalace.vantaosRunning) == "function" and CrystalPalace.vantaosRunning() == true
end

-- the desks: on at a desk, off when walking away (unless turned on by command)
CreateThread(function()
    if #DESKS == 0 and #CHECK_DESKS == 0 then
        log("monitor: this station has no operator desks (layout.monitorDesks) and no checkpoint desks: /%s only", COMMAND)
        return
    end
    while true do
        Wait(DESK_MS)
        local positions = Open77.players.positions() or {}
        for rawId, pos in pairs(positions) do
            local id = tonumber(rawId)
            local desk, dist, dock = nil, nil, nil
            if id then desk, dist, dock = nearDesk(pos) end
            if desk and not dock and consolesHere() then desk = nil end       -- r45: the console shows it
            local w = id and watchers[id] or nil
            if desk then
                if not deskMuted[id] and not (w and w.desk) then
                    local yes, why = permitted(id)
                    if yes then
                        start(id, "desk", (dock and "dock %d's checkpoint desk, %.1f m; %s" or "operator desk %d, %.1f m; %s"):format(
                            dock or desk, dist, tostring(why)), dock)
                    elseif not refusedNote[id] or now() - refusedNote[id] > 60000 then
                        refusedNote[id] = now()
                        log("monitor: player %d at %s (%s) without permission (%s): not shown", id,
                            dock and ("dock " .. dock .. "'s checkpoint desk") or ("operator desk " .. desk), fmtPos(pos),
                            tostring(why))
                    end
                end
            elseif id then
                if deskMuted[id] then deskMuted[id] = nil end
                if w and w.desk then
                    w.desk = false
                    if not w.manual then stop(id, "left the operator desks") end
                end
            end
        end
        -- watchers the server has no position for (loading, gone): a desk watcher is let go after 30 s
        for id, w in pairs(watchers) do
            if not positions[id] and not positions[tostring(id)] and (w.desk or w.console) and not w.manual then
                w.lost = w.lost or now()
                if now() - w.lost > 30000 then stop(id, "no position for 30 s") end
            else
                w.lost = nil
            end
        end
    end
end)

-- the list, every EVERY_MS, to everyone watching; and a summary line in the log every LOG_EVERY_MS
CreateThread(function()
    while true do
        Wait(EVERY_MS)
        if next(watchers) then
            local snap = snapshot()
            local ids = {}
            for id in pairs(watchers) do
                ids[#ids + 1] = id
                push(id, snap)
            end
            if now() - stats.lastLog >= LOG_EVERY_MS then
                stats.lastLog = now()
                table.sort(ids)
                log("monitor: %d watching (player %s); %d online, %d aboard, %d in Night City, %d sector(s), %d alert(s): %s",
                    #ids, table.concat(ids, ", "), snap.online, snap.aboard, snap.away, snap.occupied, snap.alerts,
                    #snap.rows > 0 and summaryText(snap, 400) or "nobody aboard")
            end
        end
    end
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if not id then return end
    local w = watchers[id]
    if w then
        watchers[id] = nil
        log("monitor: player %d disconnected while watching (%.0f s, %d list(s) sent)", id, (now() - w.since) / 1000, w.sent)
    end
    deskMuted[id], permCache[id], refusedNote[id] = nil, nil, nil
end)

function CrystalPalace.monitorStatus()
    local n = 0
    for id, w in pairs(watchers) do
        n = n + 1
        log("status: monitor player %d watching %.0f s (%s%s), %d list(s) sent%s", id, (now() - w.since) / 1000,
            w.manual and "command" or "", w.desk and (w.manual and " + desk" or "desk") or "", w.sent,
            w.noui and (", notifications: " .. w.noui) or "")
    end
    log("status: monitor %d watching, %d list(s) built, %d sent, %d send failure(s), %d notification(s) instead",
        n, stats.snapshots, stats.sends, stats.failures, stats.fallbacks)
end

AddEventHandler("onResourceStart", function(name)
    if name ~= GetCurrentResourceName() then return end
    local d = {}
    for i, p in ipairs(DESKS) do d[#d + 1] = ("%d %s"):format(i, fmtPos(p)) end
    local c = {}
    for _, p in ipairs(CHECK_DESKS) do c[#c + 1] = ("dock %d %s (%.1f m)"):format(p.dock, fmtPos(p), p.r) end
    log("monitor: /%s for staff (%s); the list every %.1f s; on at %d operator desk(s) within %.1f m%s; at %d Sky Port " ..
        "checkpoint desk(s)%s; the latest %d checkpoint scan(s) shown", COMMAND, table.concat(PERMS, ", "), EVERY_MS / 1000,
        #DESKS, DESK_R, #d > 0 and (": " .. table.concat(d, "; ")) or "", #CHECK_DESKS,
        #c > 0 and (": " .. table.concat(c, "; ")) or "", SCANS_SHOWN)
end)
