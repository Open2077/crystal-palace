-- Crystal Palace (server): the Sky Deck's airlock (r26, 0.18.0).
--
-- The round vault door at the Sky Deck's gate (config.airlock.doors: D028) is an airlock. It does not simply open: a
-- player presses F (or the game's interact) at it and their game asks the server (crystal_palace:airlock:request; a door
-- that moved in their game anyway is reported by client/doors.lua and comes here as the same ask). The server checks the
-- ask -- the door is an airlock, the player stands at it (reach, on its level, a palace bucket), not too often, the door
-- shut and not cycling already -- and cycles it for everyone in that bucket:
--   * pressure: the lock lets go and steam fights at the seal -- Phantom Liberty's Cynosure steam jets out of the holes
--     round the door's lock ring and round its bore (Open77.effects.create, one jet per hole, in six groups that start
--     apart, each expiring with the cycle); the vent's sound and the announcer: "Pressure differential detected.
--     Pressure stabilizing. Please wait." (Play3DSound: the server's timeline, every game in the bucket within
--     hearRadius hears the same moment);
--   * open (the line's last word and a beat later): the door opens for everyone (server/doors.lua), the release sound
--     with it (the clamps, the rush, the servo), a burst out of every hole, and the announcer: "Operation completed.
--     Operation completed. Welcome to the Crystal Palace." when the asker came from the arrivals' side (the gangway),
--     "... Have a safe flight." when they were leaving;
--   * sealed: the door stays open holdOpenMs (the line done) and shuts once the doorway is clear (server/doors.lua);
--     the seal sound is started so its clunk lands when the door's lock bites -- the players' games time the door's
--     closing and opening (crystal_palace:airlock:timing) and the server lines the seal up with what they measured
--     (config closeAnimMs until one has) -- with a puff of steam over the bore at that moment.
-- An operator's /cp_doors open/close works as before (with the release and the seal). /cp_airlock [status | cycle <door>
-- [depart] | on | off] (ACL command.cp_airlock). Off: the airlocks are ordinary doors again (every game told).
-- Everything is logged as "[crystal_palace] airlock: ...": the start line, every ask and what came of it, each phase
-- with the sounds and jets it started (or why not), the games' timings, a summary every logEveryMs when anything happened.
local cfg = CrystalPalace.config
local acfg = cfg.airlock or {}
local dcfg = cfg.doors or {}
local layout = CrystalPalace.layout
local log, notify, fmtPos = CrystalPalace.log, CrystalPalace.notify, CrystalPalace.fmtPos

local enabled = acfg.enabled ~= false
local SOUNDS = acfg.sounds or {}
local STEAM = acfg.steam or {}
local VOICE = tostring(acfg.voice or "zira")
if not (type(SOUNDS.pressure) == "table" and type(SOUNDS.pressure.seconds) == "table" and SOUNDS.pressure.seconds[VOICE]) then
    log("airlock: WARNING: no announcer '%s' (config.airlock.voice) -- zira instead", VOICE)
    VOICE = "zira"
end
local REACH = tonumber(acfg.reach) or 4.0
local ASKS_PER_SECOND = tonumber(acfg.asksPerSecond) or 3
local BUSY_NOTE_MS = tonumber(acfg.busyNoteMs) or 2500
local OPEN_BEAT_MS = tonumber(acfg.openBeatMs) or 250
local RELEASE_DELAY_MS = tonumber(acfg.releaseDelayMs) or 150
local VOICE_AFTER_OPEN_MS = tonumber(acfg.voiceAfterOpenMs) or 800
local HOLD_OPEN_MS = tonumber(acfg.holdOpenMs) or 8500
local CLOSE_ANIM_MS = tonumber(acfg.closeAnimMs) or 1200
local HEAR = tonumber(acfg.hearRadius) or 40.0
local FULL = tonumber(acfg.fullRadius) or 4.0
local LOG_EVERY_MS = tonumber(acfg.logEveryMs) or 60000
local BORE_UP = tonumber(STEAM.boreUp) or 0.95
local GROUPS = math.max(1, math.floor(tonumber(STEAM.groups) or 6))
local STAGGER_MS = tonumber(STEAM.staggerMs) or 125
local AFTER_OPEN_MS = tonumber(STEAM.afterOpenMs) or 900
local RELEASE_MS = tonumber(STEAM.releaseMs) or 3200
local SEAL_MS = tonumber(STEAM.sealMs) or 1600

local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end

--- seconds of a clip (a number, or the voice's)
local function clipSeconds(kind)
    local s = SOUNDS[kind]
    if type(s) ~= "table" then return nil end
    if type(s.seconds) == "table" then return tonumber(s.seconds[VOICE]) end
    return tonumber(s.seconds)
end
local function speechEnds(kind)
    local s = SOUNDS[kind]
    if type(s) ~= "table" or type(s.speechEnds) ~= "table" then return clipSeconds(kind) end
    return tonumber(s.speechEnds[VOICE]) or clipSeconds(kind)
end
local OPEN_DELAY_MS = math.floor((speechEnds("pressure") or 5.2) * 1000 + OPEN_BEAT_MS + 0.5)

-- ------------------------------------------------------------------ the airlocks and their holes
local doorById = {}
for _, d in ipairs(layout.doors or {}) do doorById[d.id] = d end
local AIRLOCKS, airlockIds, unknown = {}, {}, {}

local function norm(v)
    local n = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)
    if n < 1e-9 then return { x = 0, y = 0, z = 1 } end
    return { x = v.x / n, y = v.y / n, z = v.z / n }
end

--- the unit quaternion that turns +Z (the jet's own axis) onto direction v
local function quatFromZ(v)
    v = norm(v)
    local w = 1.0 + v.z
    if w < 1e-6 then return { x = 1.0, y = 0.0, z = 0.0, w = 0.0 } end
    local q = { x = -v.y, y = v.x, z = 0.0, w = w }
    local n = math.sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w)
    return { x = q.x / n, y = q.y / n, z = q.z / n, w = q.w / n }
end
CrystalPalace.airlockQuat = quatFromZ        -- for the tests

--- the door's frame: right (across), forward (its +y at yaw 0: the deck's side), the bore's middle
local function frame(d)
    local yaw = math.rad(tonumber(d.yaw) or 0)
    return { x = math.cos(yaw), y = math.sin(yaw) }, { x = -math.sin(yaw), y = math.cos(yaw) },
        { x = d.x, y = d.y, z = d.z + BORE_UP }
end

local function holes(d, face, angles)
    local right, fwd, c = frame(d)
    local f = STEAM[face] or {}
    local fo, r = tonumber(f.forward) or 0, tonumber(f.radius) or 1.2
    local out, spread = tonumber(f.out) or 1.0, tonumber(f.spread) or 0.5
    local sign = fo < 0 and -1 or 1
    local list = {}
    for _, deg in ipairs(angles or STEAM.angles or {}) do
        local a = math.rad(deg)
        local ca, sa = math.cos(a), math.sin(a)
        local p = { x = c.x + right.x * r * ca + fwd.x * fo, y = c.y + right.y * r * ca + fwd.y * fo, z = c.z + r * sa }
        local dir = { x = fwd.x * sign * out + right.x * ca * spread, y = fwd.y * sign * out + right.y * ca * spread, z = sa * spread }
        list[#list + 1] = { face = face, angle = deg, position = p, orientation = quatFromZ(dir), dir = norm(dir) }
    end
    return list
end

for id, spec in pairs(acfg.doors or {}) do
    local d = doorById[id]
    if d then
        local a = { id = id, door = d, arrive = (type(spec) == "table" and spec.arrive == "front") and "front" or "back" }
        a.right, a.fwd, a.centre = frame(d)
        local back, front = holes(d, "back"), holes(d, "front")
        a.jets = {}                                  -- the back's holes round the ring, then the front's: dealt out in
        for _, j in ipairs(back) do a.jets[#a.jets + 1] = j end   -- turn, each group gets holes far apart, on both faces
        for _, j in ipairs(front) do a.jets[#a.jets + 1] = j end
        a.groups = {}
        for i, j in ipairs(a.jets) do
            local g = ((i - 1) % GROUPS) + 1
            a.groups[g] = a.groups[g] or {}
            table.insert(a.groups[g], j)
        end
        local sa = STEAM.sealAngles or { 60, 90, 120 }
        a.sealJets = {}
        for _, j in ipairs(holes(d, "back", sa)) do a.sealJets[#a.sealJets + 1] = j end
        for _, j in ipairs(holes(d, "front", sa)) do a.sealJets[#a.sealJets + 1] = j end
        a.timing = { open = {}, close = {} }       -- the games' measurements (ms), newest last
        AIRLOCKS[id] = a
        airlockIds[#airlockIds + 1] = id
    else
        unknown[#unknown + 1] = tostring(id)
    end
end
table.sort(airlockIds)
CrystalPalace.airlocks = AIRLOCKS            -- for the tests

local function describe(d) return ("%s %s"):format(d.id, d.name or "?") end
local function who(id) return id and ("player " .. tostring(id)) or "the console" end

-- ------------------------------------------------------------------ stats and failures
local stats = { asks = 0, routed = 0, cycles = 0, opened = 0, sealed = 0, busy = 0, alreadyOpen = 0, refused = 0,
                sounds = 0, soundFailed = 0, jets = 0, jetFailed = 0, timings = 0, since = 0 }
local failNote = {}
local function failed(what, reason)
    local k = what .. ": " .. tostring(reason)
    local t = nowMs()
    if failNote[k] and t - failNote[k] < 60000 then return end
    failNote[k] = t
    log("airlock: %s failed: %s", what, tostring(reason))
end

-- ------------------------------------------------------------------ sounds (the server's timeline) and steam
local SOUND_API = type(Play3DSound) == "function"
local FX_API = type(Open77) == "table" and type(Open77.effects) == "table" and type(Open77.effects.create) == "function"

local function soundFile(kind)
    local s = SOUNDS[kind]
    if type(s) ~= "table" or type(s.file) ~= "string" then return nil end
    return (s.file:gsub("%%s", VOICE))
end

--- plays clip `kind` at the door's bore for the games in `bucket`; the handle is released once it has played
local function playSound(kind, bucket, a, why)
    local file, seconds = soundFile(kind), clipSeconds(kind)
    if not file or not seconds then failed("sound " .. tostring(kind), "not in config.airlock.sounds") return nil end
    if not SOUND_API then
        stats.soundFailed = stats.soundFailed + 1
        failed("sound " .. kind, "this server has no Play3DSound (audio.network)")
        return nil
    end
    local ok, h, reason = pcall(Play3DSound, file, { x = a.centre.x, y = a.centre.y, z = a.centre.z }, {
        bucket = bucket, volume = tonumber(SOUNDS[kind].volume) or 1.0, minDistance = FULL, maxDistance = HEAR,
        duration = seconds })
    if not ok or not h then
        stats.soundFailed = stats.soundFailed + 1
        failed(("sound %s (%s)"):format(kind, file), ok and reason or h)
        return nil
    end
    stats.sounds = stats.sounds + 1
    log("airlock: %s: sound %s (%s, %.2f s) for bucket %d, handle %s%s", a.id, kind, file, seconds, bucket, tostring(h),
        why and (" -- " .. why) or "")
    CreateThread(function()            -- the platform keeps a finished sound 30 s; a resource has 16 handles
        Wait(math.floor(seconds * 1000) + 1500)
        if type(DestroySound) == "function" then pcall(DestroySound, h) end
    end)
    return h
end

local function jet(bucket, j, ttlMs)
    if not FX_API then
        stats.jetFailed = stats.jetFailed + 1
        failed("steam", "this server has no Open77.effects (world.effects)")
        return nil
    end
    local ok, id, reason = pcall(Open77.effects.create, {
        effect = STEAM.effect, position = { x = j.position.x, y = j.position.y, z = j.position.z },
        orientation = { x = j.orientation.x, y = j.orientation.y, z = j.orientation.z, w = j.orientation.w },
        bucket = bucket, streamingRadius = tonumber(STEAM.streamingRadius) or 60.0, ttlMs = math.max(100, math.floor(ttlMs)) })
    if not ok or not id then
        stats.jetFailed = stats.jetFailed + 1
        failed("steam jet (" .. tostring(STEAM.effect) .. ")", ok and reason or id)
        return nil
    end
    stats.jets = stats.jets + 1
    return id
end

--- the jets of list `jets` in `bucket`, each for ttlMs; returns how many started
local function vent(bucket, jets, ttlMs)
    local n = 0
    for _, j in ipairs(jets) do if jet(bucket, j, ttlMs) then n = n + 1 end end
    return n
end

-- ------------------------------------------------------------------ the games' timings of the door
local function median(list)
    if #list == 0 then return nil end
    local t = {}
    for i, v in ipairs(list) do t[i] = v end
    table.sort(t)
    return t[math.floor((#t + 1) / 2)]
end

--- how long the door takes to shut in the games (ms): what they measured, else config
local function closeAnim(a)
    local m = median(a.timing.close)
    return math.max(300, math.min(6000, m or CLOSE_ANIM_MS)), m ~= nil
end

-- ------------------------------------------------------------------ the doors' changes (server/doors.lua)
local cycles = {}      -- "bucket:id" -> the cycle in progress
local function key(bucket, id) return tostring(bucket) .. ":" .. id end

local function onDoorChange(bucket, d, isOpen, by, why)
    local a = AIRLOCKS[d.id]
    if not a or not enabled then return end
    if isOpen then
        stats.opened = stats.opened + 1
        CreateThread(function()
            if RELEASE_DELAY_MS > 0 then Wait(RELEASE_DELAY_MS) end
            playSound("release", bucket, a, "the door opens")
            local n = vent(bucket, a.jets, RELEASE_MS)
            log("airlock: %s OPEN in bucket %d (%s): the release, %d jet(s) for %.1f s", a.id, bucket, tostring(why), n,
                RELEASE_MS / 1000)
        end)
    else
        stats.sealed = stats.sealed + 1
        local anim, measured = closeAnim(a)
        local clunk = math.floor((tonumber(SOUNDS.seal and SOUNDS.seal.clunkAt) or 0.84) * 1000)
        local startIn = math.max(0, anim - clunk)
        log("airlock: %s shutting in bucket %d (%s): the seal's clunk lined up with the lock at %.2f s (%s)", a.id, bucket,
            tostring(why), anim / 1000, measured and ("the games' median of " .. #a.timing.close) or "config closeAnimMs, no game has timed it yet")
        CreateThread(function()
            if startIn > 0 then Wait(startIn) end
            playSound("seal", bucket, a, "the door shuts")
            Wait(math.max(0, anim - startIn))
            local n = vent(bucket, a.sealJets, SEAL_MS)
            log("airlock: %s SEALED in bucket %d: a puff from %d hole(s)", a.id, bucket, n)
        end)
    end
end
CrystalPalace.doorListeners = CrystalPalace.doorListeners or {}
table.insert(CrystalPalace.doorListeners, onDoorChange)

--- (server/doors.lua) how long an airlock stays open (nil: an ordinary door)
function CrystalPalace.doorHoldMs(id)
    if enabled and AIRLOCKS[id] then return math.max(tonumber(dcfg.closeAfterMs) or 5000, HOLD_OPEN_MS) end
    return nil
end

--- (server/doors.lua) the airlocks the games are told (their F and interact ask for a cycle)
function CrystalPalace.airlockIds()
    local out = {}
    if enabled then for _, id in ipairs(airlockIds) do out[id] = true end end
    return out
end

-- ------------------------------------------------------------------ the cycle
local function startCycle(bucket, a, by, side, why)
    local k = key(bucket, a.id)
    local arriving = side == a.arrive
    local c = { bucket = bucket, a = a, by = by, side = side, line = arriving and "welcome" or "departure",
                startedAt = nowMs(), why = why }
    cycles[k] = c
    stats.cycles = stats.cycles + 1
    log("airlock: %s CYCLING in bucket %d for %s (%s, from its %s; %s) -- it opens in %.2f s", describe(a.door), bucket,
        who(by), arriving and "arriving" or "leaving", side, tostring(why), OPEN_DELAY_MS / 1000)
    playSound("vent", bucket, a, "pressure")
    playSound("pressure", bucket, a, "the announcer")
    if by then notify(by, "info", "Airlock cycling -- stand by.", OPEN_DELAY_MS) end
    CreateThread(function()                    -- the steam: six groups, apart, all until just after the door opens
        local started = 0
        for g = 1, GROUPS do
            if cycles[k] ~= c then return end
            started = started + vent(bucket, a.groups[g] or {}, OPEN_DELAY_MS + AFTER_OPEN_MS - (g - 1) * STAGGER_MS)
            if g < GROUPS then Wait(STAGGER_MS) end
        end
        log("airlock: %s: %d steam jet(s) fighting at the seal in bucket %d (%s)", a.id, started, bucket,
            tostring(STEAM.effect))
    end)
    CreateThread(function()
        Wait(OPEN_DELAY_MS)
        if cycles[k] ~= c then
            log("airlock: %s in bucket %d: the cycle was called off before the door opened", a.id, bucket)
            return
        end
        cycles[k] = nil
        local text = ("the airlock cycled for %s (%s)"):format(who(by), arriving and "arriving" or "leaving")
        local opened = type(CrystalPalace.doorsOpen) == "function" and CrystalPalace.doorsOpen(bucket, a.id, true, by, text)
        if not opened then
            log("airlock: %s in bucket %d: the door was open already at the cycle's end (%s)", a.id, bucket,
                type(CrystalPalace.doorsOpen) == "function" and "nothing to do" or "server/doors.lua is missing")
        end
        Wait(VOICE_AFTER_OPEN_MS)
        playSound(c.line, bucket, a, arriving and "welcome" or "a safe flight")
    end)
    return c
end

--- the asks per player in the last second
local asksAt, busyNoteAt = {}, {}
local function rateOk(playerId)
    local t, keep = nowMs(), {}
    for _, at in ipairs(asksAt[playerId] or {}) do if t - at < 1000 then keep[#keep + 1] = at end end
    if #keep >= ASKS_PER_SECOND then asksAt[playerId] = keep return false end
    keep[#keep + 1] = t
    asksAt[playerId] = keep
    return true
end

local function refuse(playerId, a, reason, pos)
    stats.refused = stats.refused + 1
    log("airlock: REFUSED player %s at %s, %s: %s", tostring(playerId), fmtPos(pos), a and describe(a.door) or "?", reason)
    return true
end

--- a player's ask to cycle airlock `id` (the request, or a door their game reported moving). Answers true when `id`
--- is an airlock this module handles (whatever came of the ask), false when it is not (an ordinary door).
function CrystalPalace.airlockAsk(playerId, id, how, pos)
    local a = AIRLOCKS[id]
    if not a or not enabled then return false end
    stats.asks = stats.asks + 1
    if tostring(how):sub(1, 7) == "report:" then stats.routed = stats.routed + 1 end
    pos = pos or Open77.players.position(playerId)
    if not rateOk(playerId) then return refuse(playerId, a, "too many asks", pos) end
    if not pos then return refuse(playerId, a, "no position", pos) end
    local bucket = tonumber(pos.bucket)
    local palace = CrystalPalace.doorsPalaceBucket
    if not bucket or (type(palace) == "function" and not palace(bucket)) then
        return refuse(playerId, a, "bucket " .. tostring(pos.bucket) .. " is not the palace's", pos)
    end
    local d = a.door
    local cx, cy = d.cx or d.x, d.cy or d.y
    local across = math.sqrt((pos.x - cx) ^ 2 + (pos.y - cy) ^ 2)
    if across > REACH then return refuse(playerId, a, ("%.1f m away (reach %.1f)"):format(across, REACH), pos) end
    if math.abs((pos.z or d.z) - (d.z + 1.0)) > 3.0 then
        return refuse(playerId, a, ("on another level (%.1f m)"):format((pos.z or d.z) - d.z), pos)
    end
    if d.guard then
        local ok, yes = pcall(CrystalPalace.allowed, playerId, d.guard)
        if not (ok and yes) then return refuse(playerId, a, "not " .. d.guard .. " staff", pos) end
    end
    if type(CrystalPalace.doorOpenIn) == "function" and CrystalPalace.doorOpenIn(bucket, id) then
        stats.alreadyOpen = stats.alreadyOpen + 1
        log("airlock: player %d (%s) at %s: open already in bucket %d -- nothing to cycle", playerId, tostring(how), id, bucket)
        return true
    end
    local k = key(bucket, id)
    local c = cycles[k]
    if c and nowMs() - c.startedAt > OPEN_DELAY_MS + 5000 then
        log("airlock: %s in bucket %d: a cycle from %.1f s ago never finished -- starting over", id, bucket,
            (nowMs() - c.startedAt) / 1000)
        cycles[k], c = nil, nil
    end
    if c then
        stats.busy = stats.busy + 1
        local left = math.max(0, OPEN_DELAY_MS - (nowMs() - c.startedAt))
        log("airlock: player %d (%s) at %s: cycling already in bucket %d (opens in %.1f s)", playerId, tostring(how), id,
            bucket, left / 1000)
        local t = nowMs()
        if not busyNoteAt[playerId] or t - busyNoteAt[playerId] >= BUSY_NOTE_MS then
            busyNoteAt[playerId] = t
            notify(playerId, "info", "The airlock is cycling -- stand by.", math.max(1500, left))
        end
        return true
    end
    local s = (pos.x - a.centre.x) * a.fwd.x + (pos.y - a.centre.y) * a.fwd.y
    startCycle(bucket, a, playerId, s < 0 and "back" or "front", ("%s, %.1f m away"):format(tostring(how), across))
    return true
end

RegisterNetEvent("crystal_palace:airlock:request", function(req)
    local id = tonumber(source)
    if not id or type(req) ~= "table" or type(req.door) ~= "string" then return end
    local door, how = req.door:sub(1, 8), type(req.how) == "string" and req.how:sub(1, 24) or "asked"
    if not CrystalPalace.airlockAsk(id, door, how) then
        log("airlock: player %d asked to cycle %s (%s): %s", id, door, how, AIRLOCKS[door] and "the airlocks are off" or
            "not an airlock")
    end
end)

-- a game timed the door's opening or closing (from its own command to the door at rest): the seal lines up with it
local timingAt = {}
RegisterNetEvent("crystal_palace:airlock:timing", function(info)
    local id = tonumber(source)
    if not id or type(info) ~= "table" or type(info.door) ~= "string" then return end
    local a = AIRLOCKS[info.door:sub(1, 8)]
    local action, ms = info.action, tonumber(info.ms)
    if not a or (action ~= "open" and action ~= "close") or not ms or ms ~= ms or ms < 50 or ms > 15000 then return end
    local t = nowMs()
    if timingAt[id] and t - timingAt[id] < 1500 then return end
    timingAt[id] = t
    stats.timings = stats.timings + 1
    local list = a.timing[action]
    list[#list + 1] = math.floor(ms)
    while #list > 9 do table.remove(list, 1) end
    local fields = {}
    if type(info.fields) == "table" then
        for k, v in pairs(info.fields) do
            if #fields < 10 and type(k) == "string" and (type(v) == "number" or type(v) == "boolean" or type(v) == "string") then
                fields[#fields + 1] = ("%s=%s"):format(k:sub(1, 24), tostring(v):sub(1, 24))
            end
        end
        table.sort(fields)
    end
    log("airlock: player %d's game: %s %s in %d ms (moving %s ms)%s -- %s now %d ms (median of %d)", id, a.id,
        action == "open" and "opened" or "shut", math.floor(ms), tostring(tonumber(info.moving) and math.floor(info.moving) or "?"),
        #fields > 0 and (" [" .. table.concat(fields, ", ") .. "]") or "", action == "open" and "opening" or "the seal lines up with",
        median(list), #list)
end)

AddEventHandler("playerDropped", function()
    local id = tonumber(source)
    if id then asksAt[id], busyNoteAt[id], timingAt[id] = nil, nil, nil end
end)

-- ------------------------------------------------------------------ operators
local function statusLines()
    log("airlock: %s -- %d door(s), voice %s, opens %.2f s after the ask, holds open %.1f s; %d ask(s) (%d routed from "
        .. "door reports), %d cycle(s), %d opened, %d sealed, %d busy, %d open already, %d refused; %d sound(s) (%d failed), "
        .. "%d jet(s) (%d failed), %d timing(s)", enabled and "on" or "off", #airlockIds, VOICE, OPEN_DELAY_MS / 1000,
        HOLD_OPEN_MS / 1000, stats.asks, stats.routed, stats.cycles, stats.opened, stats.sealed, stats.busy, stats.alreadyOpen,
        stats.refused, stats.sounds, stats.soundFailed, stats.jets, stats.jetFailed, stats.timings)
    for _, id in ipairs(airlockIds) do
        local a = AIRLOCKS[id]
        local live = {}
        for _, c in pairs(cycles) do
            if c.a == a then live[#live + 1] = ("bucket %d %.1f s"):format(c.bucket, (nowMs() - c.startedAt) / 1000) end
        end
        local anim, measured = closeAnim(a)
        log("airlock: %s at %s, arrivals from its %s; cycling: %s; the door shuts in %.2f s (%s), opens in %s",
            describe(a.door), fmtPos(a.centre), a.arrive, #live > 0 and table.concat(live, ", ") or "no", anim / 1000,
            measured and ("measured, " .. #a.timing.close) or "config", median(a.timing.open) and
            (("%.2f s (measured, %d)"):format(median(a.timing.open) / 1000, #a.timing.open)) or "? (not measured yet)")
    end
end

RegisterCommand(acfg.command or "cp_airlock", function(src, args)
    local verb = args and args[1] or "status"
    local player = src and src ~= 0 and tonumber(src) or nil
    if verb == "on" or verb == "off" then
        enabled = verb == "on"
        log("airlock: /%s %s by %s -- the airlocks are %s", acfg.command or "cp_airlock", verb, who(player),
            enabled and "airlocks again (F cycles them)" or "ordinary doors now")
        if not enabled then cycles = {} end
        if type(CrystalPalace.doorsResnapshot) == "function" then CrystalPalace.doorsResnapshot("airlocks " .. verb) end
        if player then notify(player, "info", "Airlocks " .. (enabled and "on." or "off: ordinary doors.")) end
        return
    end
    if verb == "cycle" then
        local id = tostring(args[2] or airlockIds[1] or ""):upper()
        local a = AIRLOCKS[id]
        if not a then
            log("airlock: /%s cycle %s: not an airlock (%s)", acfg.command or "cp_airlock", id, table.concat(airlockIds, ", "))
            if player then notify(player, "warning", "Not an airlock.") end
            return
        end
        if not enabled then log("airlock: /%s cycle: the airlocks are off", acfg.command or "cp_airlock") return end
        local pos = player and Open77.players.position(player) or nil
        local bucket = pos and tonumber(pos.bucket) or cfg.bucket
        if type(CrystalPalace.doorOpenIn) == "function" and CrystalPalace.doorOpenIn(bucket, id) then
            log("airlock: /%s cycle %s: open already in bucket %d", acfg.command or "cp_airlock", id, bucket)
            return
        end
        if cycles[key(bucket, id)] then
            log("airlock: /%s cycle %s: cycling already in bucket %d", acfg.command or "cp_airlock", id, bucket)
            return
        end
        local side = args[3] == "depart" and (a.arrive == "back" and "front" or "back") or a.arrive
        startCycle(bucket, a, player, side, "/" .. (acfg.command or "cp_airlock") .. " cycle by " .. who(player))
        return
    end
    statusLines()
    if player then notify(player, "info", ("Airlocks %s: %d (server log)."):format(enabled and "on" or "off", #airlockIds)) end
end, true)

-- ------------------------------------------------------------------ the summary
CreateThread(function()
    while true do
        Wait(LOG_EVERY_MS)
        local total = stats.asks + stats.opened + stats.sealed + stats.timings
        if total > stats.since then
            stats.since = total
            statusLines()
        end
    end
end)

-- ------------------------------------------------------------------ the start line (the deploy kit reads it)
do
    local names = {}
    for _, id in ipairs(airlockIds) do
        local a = AIRLOCKS[id]
        names[#names + 1] = ("%s (arrivals from its %s, %d jets)"):format(describe(a.door), a.arrive, #a.jets)
    end
    local files = {}
    for _, kind in ipairs({ "vent", "pressure", "release", "welcome", "departure", "seal" }) do files[#files + 1] = soundFile(kind) or "?" end
    log("airlock: %s -- %d door(s): %s; opens %.2f s after the ask, the line %.1f s after it opens, holds open %.1f s; "
        .. "voice %s; sounds %s (%s); steam %s (%s)", enabled and "on" or "off", #airlockIds,
        #names > 0 and table.concat(names, ", ") or "none", OPEN_DELAY_MS / 1000, VOICE_AFTER_OPEN_MS / 1000,
        HOLD_OPEN_MS / 1000, VOICE, SOUND_API and "Play3DSound" or "NO Play3DSound", table.concat(files, ", "),
        FX_API and "Open77.effects" or "NO Open77.effects", tostring(STEAM.effect))
    if #unknown > 0 then
        table.sort(unknown)
        log("airlock: WARNING: config.airlock.doors names door(s) the station does not have: %s", table.concat(unknown, ", "))
    end
end
