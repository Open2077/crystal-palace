-- Crystal Palace (server): the Sky Port's arrival checkpoints (r28, 0.20.0) -- NCX Spaceport's way.
--
-- Each of the three docks (layout.skyport.docks) has a checkpoint between its gate and the round Sky Deck: three
-- scanner gates in a row (Arasaka security gates), lockers between them, queue lanes, a sign band and the staff desk.
-- Every config.scanners.tickMs the server looks at everyone's position (its own positions, not what the games say); a
-- player whose step between two looks goes through a gate's plane from the gangway's side into the lobby, inside a
-- gate's opening and on the checkpoint's floor, is scanned:
--   * the gate's scan light sweeps (Open77.effects.create: config.scanners.effect, seen by everyone in the bucket),
--   * each game within hearRadius plays the scanner at the gate (client/scanners.lua, Web Audio on the palace's page),
--   * the player gets the readout ("SCAN COMPLETE ..."),
--   * the scan is logged and kept (config.scanners.keep) for staff: the checkpoint desks and the live staff monitor
--     list the latest (server/monitor.lua), /cp_scanners list prints them.
-- Scan and log only: nobody is ever stopped. One scan per player and checkpoint per cooldownMs (a player who steps back
-- and through again is not scanned twice in a row). A move longer than maxStepM between two looks is a teleport (a
-- flight, cp_go, the join spawn), not a walk: no scan. A walk out (lobby -> gangway) is counted, not scanned.
--
-- Logged as "[crystal_palace] scanners: ...": the checkpoints at start, every scan (player, dock, gate, the effect's
-- and the cue's outcome), a crossing outside every gate's opening, failures with their reason (once per reason a
-- minute), and a summary every logEveryMs when anything happened.
-- Operators: /cp_scanners [status | list | on | off | test <dock> [gate] | effect <path>].
local cfg = CrystalPalace.config
local sc = cfg.scanners or {}
local layout = CrystalPalace.layout
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos

local function num(v, d) v = tonumber(v) return v == nil and d or v end

local enabled = sc.enabled ~= false
local COMMAND = sc.command or "cp_scanners"
local TICK_MS = math.max(50, math.min(1000, num(sc.tickMs, 150)))
local MAX_STEP = num(sc.maxStepM, 8.0)
local COOLDOWN_MS = num(sc.cooldownMs, 20000)
local KEEP = math.max(1, math.floor(num(sc.keep, 40)))
local HEIGHT = num(sc.heightM, 2.6)
local SLACK = num(sc.slackM, 0.15)
local EFFECT_MS = math.max(200, math.floor(num(sc.effectMs, 2500)))
local STREAMING = num(sc.streamingRadius, 60.0)
local SOUND = sc.sound or "audio/checkpoint_scan.mp3"
local SOUND_S = num(sc.soundSeconds, 1.85)
local VOLUME = num(sc.volume, 0.85)
local HEAR = num(sc.hearRadius, 28.0)
local FULL = num(sc.fullRadius, 3.0)
local READOUT = sc.readout or "SCAN COMPLETE  ·  Cleared  ·  Welcome to the Crystal Palace"
local READOUT_MS = math.floor(num(sc.readoutMs, 4500))
local LOG_EVERY_MS = math.max(10000, num(sc.logEveryMs, 60000))
local effectPath = sc.effect or "base\\fx\\quest\\q000\\q000_sec_gate_scan.effect"

local function now() return GetGameTimer() end

-- the wall clock for the lists (the server sandbox has no os.date): UTC from Open77.time.unix
local function clock()
    local ok, unix = pcall(function() return Open77.time.unix() end)
    if ok and type(unix) == "number" then
        local s = math.floor(unix) % 86400
        return ("%02d:%02d:%02d"):format(s // 3600, (s % 3600) // 60, s % 60)
    end
    local s = math.floor(now() / 1000)
    return ("+%d:%02d:%02d"):format(s // 3600, (s % 3600) // 60, s % 60)
end

-- ------------------------------------------------------------------ the checkpoints
-- Each checkpoint in its own frame: `along` from the gates' plane towards the lobby (inward), `across` along the row
-- of gates (inward turned -90 degrees: dock 1's +x). A gate is open across [gate - halfOpen, gate + halfOpen].
local CHECKPOINTS = {}
do
    local sp = type(layout.skyport) == "table" and layout.skyport or {}
    for _, d in ipairs(sp.docks or {}) do
        local cp = type(d.checkpoint) == "table" and d.checkpoint or d      -- station.lua: gates and inward on the dock
        if type(cp.gates) == "table" and #cp.gates > 0 and type(cp.inward) == "table" then
            local ix, iy = tonumber(cp.inward.x) or 0, tonumber(cp.inward.y) or 0
            local l = math.sqrt(ix * ix + iy * iy)
            if l > 0 then
                ix, iy = ix / l, iy / l
                local ox, oy, oz, gates = 0, 0, 0, {}
                for _, g in ipairs(cp.gates) do ox, oy, oz = ox + g.x, oy + g.y, oz + g.z end
                ox, oy, oz = ox / #cp.gates, oy / #cp.gates, oz / #cp.gates
                local c = { dock = d.n, gate = d.gate, ix = ix, iy = iy, ax = iy, ay = -ix, x = ox, y = oy, z = oz,
                            gates = gates, desk = d.desk }
                for _, g in ipairs(cp.gates) do
                    gates[#gates + 1] = { n = g.n, x = g.x, y = g.y, z = g.z, yaw = tonumber(g.yaw) or 0,
                                          across = (g.x - ox) * c.ax + (g.y - oy) * c.ay,
                                          half = tonumber(g.halfOpen) or 0.55 }
                end
                CHECKPOINTS[#CHECKPOINTS + 1] = c
            end
        end
    end
end
CrystalPalace.checkpoints = CHECKPOINTS

local function frame(c, p)
    local dx, dy = p.x - c.x, p.y - c.y
    return dx * c.ix + dy * c.iy, dx * c.ax + dy * c.ay
end

-- ------------------------------------------------------------------ state
local last = {}           -- playerId -> { x, y, z } at the last look
local lastScan = {}       -- playerId -> { [dock] = ms }
local recent = {}         -- the latest scans, newest last
local seq = 0
local stats = { scans = 0, again = 0, outside = 0, out = 0, teleports = 0, effects = 0, effectFailed = 0, cues = 0,
                cueFailed = 0 }
local failNotes = {}      -- reason -> ms of its last line

local function failed(what, why)
    local key = what .. ": " .. tostring(why)
    if failNotes[key] and now() - failNotes[key] < 60000 then return end
    failNotes[key] = now()
    log("scanners: %s FAILED: %s", what, tostring(why))
end

local function nameOf(playerId)
    local ok, read = pcall(Open77.players.get, playerId)
    local n = ok and type(read) == "table" and type(read.name) == "string" and read.name or nil
    if not n or n == "" then return "#" .. tostring(playerId) end
    n = n:gsub("[%c]", "")
    if #n > 22 then n = n:sub(1, 21) .. "~" end
    return n
end

local FX_API = type(Open77) == "table" and type(Open77.effects) == "table" and type(Open77.effects.create) == "function"

--- the gate's scan light, for everyone in the station's bucket: the effect's id, or nil and why
local function sweep(g)
    if not FX_API then return nil, "this server has no Open77.effects (world.effects)" end
    local h = math.rad(g.yaw or 0) / 2
    local ok, id, reason = pcall(Open77.effects.create, {
        effect = effectPath, position = { x = g.x, y = g.y, z = g.z },
        orientation = { x = 0, y = 0, z = math.sin(h), w = math.cos(h) },
        bucket = cfg.bucket, streamingRadius = STREAMING, ttlMs = EFFECT_MS })
    if not ok then return nil, "error: " .. tostring(id) end
    if not id then return nil, tostring(reason or "refused") end
    return id
end

--- the scanner's cue to every game within HEAR of the gate (the scanned player's own game always): how many
local function cue(g, c, playerId, positions, entry)
    local sent, refused = 0, 0
    local seen = {}
    local function to(id, you)
        if seen[id] then return end
        seen[id] = true
        local ok, err = pcall(TriggerClientEvent, "crystal_palace:scan", id, {
            dock = c.dock, gate = g.n, x = g.x, y = g.y, z = g.z + 1.2, yaw = g.yaw, file = SOUND, seconds = SOUND_S,
            volume = VOLUME, full = FULL, hear = HEAR, you = you, name = entry.name, n = entry.n })
        if ok then sent = sent + 1 else refused = refused + 1 failed("the scanner's cue to player " .. id, err) end
    end
    if playerId and playerId > 0 then to(playerId, true) end
    for rawId, pos in pairs(positions or {}) do
        local id = tonumber(rawId)
        if id and id ~= playerId and type(pos) == "table" and type(pos.x) == "number" then
            local dx, dy, dz = pos.x - g.x, pos.y - g.y, (pos.z or 0) - g.z
            if dx * dx + dy * dy + dz * dz <= HEAR * HEAR then to(id, false) end
        end
    end
    return sent, refused
end

local function remember(entry)
    recent[#recent + 1] = entry
    while #recent > KEEP do table.remove(recent, 1) end
end

--- a scan: player `playerId` through gate `g` of checkpoint `c`
local function scan(playerId, c, g, pos, positions, why)
    local t = now()
    local byDock = lastScan[playerId] or {}
    lastScan[playerId] = byDock
    if why ~= "test" and byDock[c.dock] and t - byDock[c.dock] < COOLDOWN_MS then
        stats.again = stats.again + 1
        log("scanners: player %d through dock %d's gate %d again %.1f s after their scan: not scanned twice", playerId,
            c.dock, g.n, (t - byDock[c.dock]) / 1000)
        return nil
    end
    byDock[c.dock] = t
    seq = seq + 1
    local entry = { n = seq, at = clock(), ms = t, id = playerId, name = nameOf(playerId), dock = c.dock, gate = g.n,
                    result = "CLEAR", where = ("DOCK %d  ·  GATE %d"):format(c.dock, g.n) }
    remember(entry)
    stats.scans = stats.scans + 1
    local fx, fxWhy = sweep(g)
    if fx then stats.effects = stats.effects + 1 else stats.effectFailed = stats.effectFailed + 1 failed("the scan light", fxWhy) end
    local sent, refused = cue(g, c, playerId, positions, entry)
    stats.cues, stats.cueFailed = stats.cues + sent, stats.cueFailed + refused
    if playerId > 0 then notify(playerId, "success", READOUT, READOUT_MS) end
    log("scanners: #%d player %d (%s) scanned at dock %d, gate %d%s (%s): clear; the light %s, the scanner to %d game(s)%s",
        entry.n, playerId, entry.name, c.dock, g.n, why == "test" and " [test]" or "", fmtPos(pos),
        fx and ("on (effect " .. tostring(fx) .. ")") or ("NOT on (" .. tostring(fxWhy) .. ")"), sent,
        refused > 0 and (", " .. refused .. " refused") or "")
    return entry
end

--- one look at everyone: who walked through which gate since the last look
local function tick(t, positions)
    local here = {}
    for rawId, pos in pairs(positions or {}) do
        local id = tonumber(rawId)
        if id and type(pos) == "table" and type(pos.x) == "number" then
            here[id] = true
            local prev = last[id]
            last[id] = { x = pos.x, y = pos.y, z = pos.z or 0 }
            if prev then
                local dx, dy, dz = pos.x - prev.x, pos.y - prev.y, (pos.z or 0) - prev.z
                local step = math.sqrt(dx * dx + dy * dy + dz * dz)
                for _, c in ipairs(CHECKPOINTS) do
                    local a0, w0 = frame(c, prev)
                    local a1, w1 = frame(c, pos)
                    if (a0 < 0) ~= (a1 < 0) and math.abs(w0) < 8 and math.abs(w1) < 8 then
                        local z = (prev.z + (pos.z or 0)) / 2 - c.z
                        if step > MAX_STEP then
                            stats.teleports = stats.teleports + 1
                        elseif z >= -0.6 and z <= HEIGHT then
                            local f = a0 / (a0 - a1)
                            local w = w0 + (w1 - w0) * f
                            local gate = nil
                            for _, g in ipairs(c.gates) do
                                if math.abs(w - g.across) <= g.half + SLACK then gate = g break end
                            end
                            if a1 >= 0 then                       -- inwards: an arrival
                                if gate then
                                    scan(id, c, gate, pos, positions, "walk")
                                else
                                    stats.outside = stats.outside + 1
                                    log("scanners: player %d crossed dock %d's checkpoint %.2f m across, outside every " ..
                                        "gate's opening (at %s): not scanned", id, c.dock, w, fmtPos(pos))
                                end
                            else
                                stats.out = stats.out + 1
                            end
                        end
                    end
                end
            end
        end
    end
    for id in pairs(last) do if not here[id] then last[id] = nil end end
end
CrystalPalace.scannersTick = tick          -- for the tests
CrystalPalace.scannersScan = scan

--- the latest scans, newest first: { at, name, where, result, dock, gate, n } (max n)
function CrystalPalace.recentScans(n)
    local out = {}
    for i = #recent, math.max(1, #recent - (tonumber(n) or KEEP) + 1), -1 do
        local e = recent[i]
        out[#out + 1] = { at = e.at, name = e.name, where = e.where, result = e.result, dock = e.dock, gate = e.gate,
                          n = e.n }
    end
    return out
end

function CrystalPalace.scannersStatus()
    log("status: scanners %s, %d checkpoint(s), %d scan(s) (%d kept), %d not twice, %d outside a gate, %d out, %d " ..
        "teleport(s) ignored; the light %d on, %d failed (%s); the scanner %d cue(s), %d refused", enabled and "on" or "off",
        #CHECKPOINTS, stats.scans, #recent, stats.again, stats.outside, stats.out, stats.teleports, stats.effects,
        stats.effectFailed, effectPath, stats.cues, stats.cueFailed)
end

CreateThread(function()
    Wait(1000)
    local parts = {}
    for _, c in ipairs(CHECKPOINTS) do
        local gs = {}
        for _, g in ipairs(c.gates) do gs[#gs + 1] = ("%d at %s"):format(g.n, fmtPos(g)) end
        parts[#parts + 1] = ("dock %d (%s): gates %s"):format(c.dock, tostring(c.gate), table.concat(gs, ", "))
    end
    log("scanners: %s -- %d checkpoint(s): %s; a look every %d ms, one scan per player and checkpoint per %.0f s; the " ..
        "light %s (%s, %.1f s), the scanner %s heard within %.0f m", enabled and "on" or "off", #CHECKPOINTS,
        #parts > 0 and table.concat(parts, "; ") or "none in this station's layout", TICK_MS, COOLDOWN_MS / 1000,
        FX_API and "Open77.effects" or "NO Open77.effects", effectPath, EFFECT_MS / 1000, SOUND, HEAR)
    if #CHECKPOINTS == 0 then return end
    local lastLog, logged = now(), { scans = 0, outside = 0, out = 0 }
    while true do
        Wait(TICK_MS)
        if enabled then
            local ok, positions = pcall(Open77.players.positions)
            if ok and type(positions) == "table" then tick(now(), positions) end
        end
        if now() - lastLog >= LOG_EVERY_MS then
            lastLog = now()
            local d = { scans = stats.scans - logged.scans, outside = stats.outside - logged.outside, out = stats.out - logged.out }
            if d.scans + d.outside + d.out > 0 then
                log("scanners: last minute: %d scan(s), %d crossing(s) outside a gate, %d walked out; %d scan(s) in all",
                    d.scans, d.outside, d.out, stats.scans)
            end
            logged = { scans = stats.scans, outside = stats.outside, out = stats.out }
        end
    end
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if id then last[id], lastScan[id] = nil, nil end
end)

-- ------------------------------------------------------------------ /cp_scanners
RegisterCommand(COMMAND, function(src, args)
    src = tonumber(src) or 0
    local sub = tostring(args and args[1] or "status"):lower()
    local function say(kind, text)
        log("scanners: %s", text)
        if src ~= 0 then notify(src, kind, text, 6000) end
    end
    if sub == "on" or sub == "off" then
        enabled = sub == "on"
        say("info", ("checkpoint scanners turned %s by %s"):format(sub, src == 0 and "the console" or ("player " .. src)))
    elseif sub == "list" then
        local list = CrystalPalace.recentScans(12)
        if #list == 0 then say("info", "no scans yet") return end
        for _, e in ipairs(list) do log("scanners:   #%d %s  %-22s %s  %s", e.n, e.at, e.name, e.where, e.result) end
        if src ~= 0 then
            local parts = {}
            for i = 1, math.min(4, #list) do parts[#parts + 1] = ("%s %s (D%d G%d)"):format(list[i].at, list[i].name,
                list[i].dock, list[i].gate) end
            notify(src, "info", "Latest scans: " .. table.concat(parts, "; "), 8000)
        end
    elseif sub == "test" then
        local dock = tonumber(args[2]) or 1
        local c = nil
        for _, x in ipairs(CHECKPOINTS) do if x.dock == dock then c = x end end
        if not c then say("error", ("no checkpoint at dock %s"):format(tostring(args[2]))) return end
        local g = c.gates[tonumber(args[3]) or 2] or c.gates[1]
        local positions = {}
        pcall(function() positions = Open77.players.positions() or {} end)
        local e = scan(src, c, g, g, positions, "test")
        say("success", ("test scan at dock %d, gate %d (%s)%s"):format(c.dock, g.n, effectPath, e and "" or ": not run"))
    elseif sub == "effect" then
        local path = args[2]
        if type(path) ~= "string" or path == "" then say("info", "the scan light is " .. effectPath) return end
        effectPath = path
        say("success", "the scan light is now " .. effectPath .. " (until the resource restarts)")
    else
        CrystalPalace.scannersStatus()
        say("info", ("Checkpoint scanners %s: %d checkpoint(s), %d scan(s) since start; /%s list for the latest"):format(
            enabled and "on" or "off", #CHECKPOINTS, stats.scans, COMMAND))
    end
end, true)
