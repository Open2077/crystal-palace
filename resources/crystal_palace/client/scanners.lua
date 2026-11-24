-- Crystal Palace (client): the Sky Port checkpoints' scanner in this game (r28, 0.20.0).
--
-- When a player walks through one of the checkpoints' scanner gates (server/scanners.lua), the server tells every game
-- within its hearRadius of the gate (crystal_palace:scan) and this game plays the scanner there: a sweep as the gate's
-- light passes over the traveller, then the "clear" chime (audio/checkpoint_scan.mp3, synthesized). It plays with Web Audio
-- on the palace's page like the airlock and Brendan (client/audio.lua: CrystalPalace.sound.play3D -- full within `full`,
-- silent at `hear`), Open77's package audio as the fallback. The scanned player's readout comes from the server.
-- Logged as "[crystal_palace] scanners: ..." in the game's Open77 log: each cue (dock, gate, how far, whose scan, the
-- handle and where it plays, or why it did not), and a summary every minute after anything happened.
local VERSION = "0.23.1"
local SUMMARY_MS = 60000

local function log(fmt, ...)
    print(("[crystal_palace] " .. fmt):format(...))
end

local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end

local stats = { cues = 0, played = 0, failed = 0, mine = 0 }
local lastSummary, failNote = 0, {}

local function here()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" then return nil end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "number" then return { x = x, y = y, z = z } end
    return nil
end

local function snd()
    return type(CrystalPalace) == "table" and type(CrystalPalace.sound) == "table" and CrystalPalace.sound or nil
end

local function play3D(file, at, opts)
    if snd() then return snd().play3D(file, at, opts) end
    if type(Play3DSound) ~= "function" then return nil, "this game has no Play3DSound and no palace page" end
    return Play3DSound(file, at, opts)
end

local function release(h)
    if snd() then snd().destroy(h) return end
    if type(DestroySound) == "function" then pcall(DestroySound, h) end
end

local function output(h)
    return snd() and snd().output(h) or "Open77's package audio"
end

RegisterNetEvent("crystal_palace:scan", function(c)
    if type(c) ~= "table" or type(c.file) ~= "string" or type(c.x) ~= "number" then return end
    stats.cues = stats.cues + 1
    if c.you then stats.mine = stats.mine + 1 end
    local at = { x = c.x, y = c.y, z = c.z }
    local p = here()
    local dist = p and math.sqrt((p.x - at.x) ^ 2 + (p.y - at.y) ^ 2 + ((p.z or at.z) - at.z) ^ 2) or nil
    local ok, h, why = pcall(play3D, c.file, at, { volume = math.max(0, math.min(1, tonumber(c.volume) or 0.85)),
        minDistance = tonumber(c.full) or 3.0, maxDistance = tonumber(c.hear) or 28.0 })
    if not ok or not h then
        stats.failed = stats.failed + 1
        local reason = tostring(ok and why or h)
        if not failNote[reason] or nowMs() - failNote[reason] > 60000 then
            failNote[reason] = nowMs()
            log("scanners: scan #%s at dock %s, gate %s: the scanner did not play: %s", tostring(c.n), tostring(c.dock),
                tostring(c.gate), reason)
        end
        return
    end
    stats.played = stats.played + 1
    log("scanners: scan #%s at dock %s, gate %s (%s) %s m away: the scanner plays (handle %s, %s)", tostring(c.n),
        tostring(c.dock), tostring(c.gate), c.you and "you" or tostring(c.name), dist and ("%.1f"):format(dist) or "?",
        tostring(h), output(h))
    local ms = math.floor((tonumber(c.seconds) or 1.85) * 1000) + 1500
    CreateThread(function() Wait(ms) release(h) end)
    if nowMs() - lastSummary >= SUMMARY_MS then
        lastSummary = nowMs()
        log("scanners: %s: %d cue(s), %d played, %d not played, %d of them your own scans", VERSION, stats.cues,
            stats.played, stats.failed, stats.mine)
    end
end)
