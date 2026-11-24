-- Crystal Palace (client): the airlock's sounds in this game (r26b, 0.18.1).
--
-- The Sky Deck's airlock (server/airlock.lua) cycles for everyone in the bucket. With r26 the server played its sounds
-- (Play3DSound, the server's timeline); the owner (2026-11-18) heard no announcer in the gangway between the ship's hatch
-- and the door -- only once through it, on the Sky Deck. Now (config airlock.audio = "client") the server sends this game
-- a cue (crystal_palace:airlock:cue) the moment a sound starts, and this game plays it itself:
--   * the machine (the vent, the release, the seal) at the door (r27: the doorway's middle, where the server's cue says):
--     Play3DSound, full within `full`, silent at `hear`;
--   * the announcer as the station's PA: Play2DSound -- no direction, the same on both sides of the door: full volume
--     within paRadius of the door, fading to silence at hearRadius.
-- The clips are decoded ahead when the player first comes within PRELOAD_M of an airlock (each allocated paused and
-- silent, looked at until it has decoded, then released), so a decoder's first run cannot hold the first cycle's lines
-- back, and a clip this game cannot decode is in the log before anyone presses F.
-- Everything is logged as "[crystal_palace] airlock: ..." in the game's Open77 log: the clips decoded ahead (or why not),
-- every cue -- what, how far from the door and on which side, how loud, the handle -- how it plays 0.4 s in (the
-- decoder's state: playing, cached, or its error), a clip that has not ended when it should, and a summary every minute
-- after anything happened.
-- r26d (0.18.3): the sounds play with Web Audio on the palace's page (client/audio.lua: CrystalPalace.sound, the same calls
-- as Play2DSound / Play3DSound / GetSoundState / DestroySound; Brendan's page, or a small one of its own), where the game's
-- sound plays: Open77's package audio plays to Windows' default communications device, which on some PCs is not the
-- speakers the game uses (the owner heard nothing at the door). Open77's package audio stays the fallback.
-- r27 (0.19.0): the Sky Port's doors are Cynosure's airlock door; the cues come from its doorway's middle and say its
-- forward (D028's front, its chamber face, is the gangway's now) -- nothing to change here.
local VERSION = "0.22.0"
local PRELOAD_M = 60.0          -- the clips are decoded ahead within this of an airlock
local LOOK_MS = 400             -- a clip's state is looked at this long after it started ...
local END_MARGIN_MS = 800       -- ... and again this long after it should have ended, then it is released
local DECODE_MAX_MS = 5000      -- a clip still loading after this while decoded ahead: reported
local SUMMARY_MS = 60000
local QUIET = 0.02              -- a PA line quieter than this here is not played (far off)

local function log(fmt, ...)
    print(("[crystal_palace] " .. fmt):format(...))
end

local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end

local stats = { cues = 0, played = 0, failed = 0, quiet = 0, errors = 0, late = 0, decoded = 0, since = 0 }
local failNote = {}
local function failed(what, reason)
    local t = nowMs()
    if failNote[what] and t - failNote[what] < 60000 then return end
    failNote[what] = t
    log("airlock: %s failed: %s", what, tostring(reason))
end

local function here()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" then return nil end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "number" then return { x = x, y = y, z = z } end
    return nil
end

local function snd()
    return type(CrystalPalace.sound) == "table" and CrystalPalace.sound or nil
end

local function can2D() return (snd() and snd().available()) or type(Play2DSound) == "function" end
local function can3D() return (snd() and snd().available()) or type(Play3DSound) == "function" end

local function play2D(file, opts)
    if snd() then return snd().play2D(file, opts) end
    return Play2DSound(file, opts)
end

local function play3D(file, at, opts)
    if snd() then return snd().play3D(file, at, opts) end
    return Play3DSound(file, at, opts)
end

local function output(h)
    return snd() and snd().output(h) or "Open77's package audio"
end

--- the decoder's state of handle h (nil, reason when there is none)
local function state(h)
    if snd() then return snd().state(h) end
    if type(GetSoundState) ~= "function" then return nil, "this game has no GetSoundState" end
    local ok, st, why = pcall(GetSoundState, h)
    if not ok then return nil, st end
    if type(st) ~= "table" then return nil, why or "no state" end
    return st
end

--- "playing, cached=true, duration=6.56, position=0.38" -- the status first, then every other plain field
local function stateText(st)
    if type(st) ~= "table" then return tostring(st) end
    local parts = {}
    for k, v in pairs(st) do
        if k ~= "status" and (type(v) == "number" or type(v) == "boolean" or type(v) == "string") then
            parts[#parts + 1] = ("%s=%s"):format(tostring(k), type(v) == "number" and ("%.2f"):format(v) or tostring(v))
        end
    end
    table.sort(parts)
    table.insert(parts, 1, tostring(st.status or "?"))
    return table.concat(parts, ", ")
end

local function release(h)
    if snd() then snd().destroy(h) return end
    if type(DestroySound) == "function" then pcall(DestroySound, h) end
end

-- ------------------------------------------------------------------ the server's cues
RegisterNetEvent("crystal_palace:airlock:cue", function(c)
    if type(c) ~= "table" or type(c.file) ~= "string" or type(c.at) ~= "table" or type(c.at.x) ~= "number" then return end
    stats.cues = stats.cues + 1
    local tag = ("cue #%s: %s %s"):format(tostring(c.seq), tostring(c.door), tostring(c.kind))
    local at, p = c.at, here()
    local dist = p and math.sqrt((p.x - at.x) ^ 2 + (p.y - at.y) ^ 2 + ((p.z or at.z) - at.z) ^ 2) or nil
    local hear, full = tonumber(c.hear) or 40.0, tonumber(c.full) or 4.0
    local side = "?"
    if p and type(c.fwd) == "table" then
        local s = (p.x - at.x) * (tonumber(c.fwd.x) or 0) + (p.y - at.y) * (tonumber(c.fwd.y) or 0)
        side = s < 0 and "back" or "front"
    end
    local vol = math.max(0, math.min(1, tonumber(c.volume) or 1.0))
    local ok, h, why, how
    if c.pa then
        -- the announcer: the station's PA, the same on both sides of the door
        local pr = tonumber(c.paRadius) or 12.0
        if dist and dist > pr then vol = vol * math.max(0, 1 - (dist - pr) / math.max(1, hear - pr)) end
        if vol < QUIET then
            stats.quiet = stats.quiet + 1
            log("airlock: %s: %.1f m from the door, too far to hear the PA -- not played", tag, dist or -1)
            return
        end
        if not can2D() then
            stats.failed = stats.failed + 1
            failed("playing the airlock's announcer", snd() and snd().describe() or "this game has no Play2DSound (audio.play)")
            return
        end
        how = ("as the PA (2D) at volume %.2f"):format(vol)
        ok, h, why = pcall(play2D, c.file, { volume = vol })
    else
        -- the machine: at the door (the cue's place)
        if dist and dist > hear then
            stats.quiet = stats.quiet + 1
            log("airlock: %s: %.1f m from the door, beyond %.0f m -- not played", tag, dist, hear)
            return
        end
        if not can3D() then
            stats.failed = stats.failed + 1
            failed("playing the airlock's sounds", snd() and snd().describe() or "this game has no Play3DSound (audio.play)")
            return
        end
        how = ("at the door (3D: full within %.0f m, silent at %.0f m) at volume %.2f"):format(full, hear, vol)
        ok, h, why = pcall(play3D, c.file, { x = at.x, y = at.y, z = at.z },
            { volume = vol, minDistance = full, maxDistance = hear })
    end
    if not ok or not h then
        stats.failed = stats.failed + 1
        log("airlock: %s (%s): could not play it: %s", tag, c.file, tostring(ok and why or h))
        return
    end
    stats.played = stats.played + 1
    log("airlock: %s (%s, %.2f s) %s, %s from the door on its %s -- handle %s, %s", tag, c.file, tonumber(c.seconds) or -1,
        how, dist and ("%.1f m"):format(dist) or "? m", side, tostring(h), output(h))
    CreateThread(function()
        Wait(LOOK_MS)
        local st, why2 = state(h)
        if st and st.status == "error" then stats.errors = stats.errors + 1 end
        log("airlock: %s %.1f s in: %s", tag, LOOK_MS / 1000, st and stateText(st) or ("no state (" .. tostring(why2) .. ")"))
        Wait(math.max(0, math.floor((tonumber(c.seconds) or 5) * 1000) - LOOK_MS + END_MARGIN_MS))
        local st2 = state(h)
        if st2 and st2.status ~= "ended" then
            stats.late = stats.late + 1
            log("airlock: %s: %s %.1f s after it should have ended -- released", tag, stateText(st2), END_MARGIN_MS / 1000)
        end
        release(h)
    end)
end)

-- ------------------------------------------------------------------ the clips decoded ahead
local decoded = {}        -- clip file -> "ready" or why not (this session; not tried again)

local function decodeAhead(todo, near)
    if not snd() and (type(Play2DSound) ~= "function" or type(GetSoundState) ~= "function") then
        for _, f in ipairs(todo) do decoded[f.file] = "no audio API" end
        failed("decoding the airlock's clips ahead", "this game has no Play2DSound or GetSoundState (audio.play)")
        return
    end
    if snd() and not snd().available() then
        for _, f in ipairs(todo) do decoded[f.file] = "no audio here" end
        failed("decoding the airlock's clips ahead", snd().describe())
        return
    end
    local t0, parts, bad = nowMs(), {}, 0
    for _, f in ipairs(todo) do
        local ok, h, why = pcall(play2D, f.file, { volume = 0, paused = true })
        if not ok or not h then
            bad = bad + 1
            decoded[f.file] = "not allocated: " .. tostring(ok and why or h)
        else
            local t1, st = nowMs(), nil
            repeat
                Wait(100)
                st = state(h)
            until not st or st.status ~= "loading" or nowMs() - t1 >= DECODE_MAX_MS
            release(h)
            if st and st.status ~= "loading" and st.status ~= "error" then
                decoded[f.file] = "ready"
                stats.decoded = stats.decoded + 1
            else
                bad = bad + 1
                decoded[f.file] = st and stateText(st) or "no state"
            end
            if decoded[f.file] == "ready" then
                parts[#parts + 1] = ("%s %.2f s%s"):format(tostring(f.kind), tonumber(st.duration) or -1,
                    st.cached and " (cached)" or "")
            end
        end
        if decoded[f.file] ~= "ready" then parts[#parts + 1] = ("%s: %s"):format(tostring(f.kind), decoded[f.file]) end
    end
    log("airlock: %d clip(s) decoded ahead in %d ms (%s is %.0f m away) by %s: %s%s", #todo, nowMs() - t0, near.id, near.dist,
        snd() and snd().describe() or "Open77's package audio", table.concat(parts, "; "),
        bad > 0 and (" -- %d FAILED"):format(bad) or " -- all ready")
end

CreateThread(function()
    Wait(3000)
    log("airlock: %s: the airlock's sounds play in this game on the server's cue (the announcer as the PA, the machine at "
        .. "the door) through %s; its clips are decoded ahead within %.0f m of an airlock", VERSION,
        snd() and snd().describe() or "Open77's package audio", PRELOAD_M)
    local lastSummary, lastText = 0, ""
    while true do
        local au = CrystalPalace.airlockAudio
        if type(au) == "table" and au.mode == "client" and type(au.files) == "table" and type(au.doors) == "table" then
            local p = here()
            local near = nil
            if p then
                for id, at in pairs(au.doors) do
                    if type(at) == "table" and type(at.x) == "number" then
                        local d = math.sqrt((p.x - at.x) ^ 2 + (p.y - at.y) ^ 2 + ((p.z or at.z) - at.z) ^ 2)
                        if d <= PRELOAD_M and (not near or d < near.dist) then near = { id = tostring(id), dist = d } end
                    end
                end
            end
            if near then
                local todo = {}
                for _, f in ipairs(au.files) do
                    if type(f) == "table" and type(f.file) == "string" and decoded[f.file] == nil then todo[#todo + 1] = f end
                end
                if #todo > 0 then
                    local ok, err = pcall(decodeAhead, todo, near)
                    if not ok then failed("decoding the airlock's clips ahead", err) end
                end
            end
        end
        local t = nowMs()
        if t - lastSummary >= SUMMARY_MS and stats.cues + stats.decoded > stats.since then
            lastSummary = t
            stats.since = stats.cues + stats.decoded
            local text = ("airlock: %d cue(s) from the server: %d played, %d could not be played, %d too far off, %d decoder "
                .. "error(s), %d not ended in time; %d clip(s) decoded ahead"):format(stats.cues, stats.played, stats.failed,
                stats.quiet, stats.errors, stats.late, stats.decoded)
            if text ~= lastText then
                lastText = text
                log("%s", text)
            end
        end
        Wait(2000)
    end
end)
