-- Crystal Palace (client): the palace's sounds -- Brendan's voice and the airlock's -- played on the palace's WebUI page
-- (r26d, 0.18.3).
--
-- The owner (2026-11-19) heard neither Brendan nor the airlock while his game played every line at full volume
-- (GetSoundState: playing, 2 m away). Open77's package audio (Play2DSound / Play3DSound) shares the voice chat's mixer,
-- which plays to Windows' default COMMUNICATIONS device; the game plays to the default device. On a PC where the two
-- differ (his laptop), none of Open77's own sounds reach the speakers the game uses -- and no player should have to change
-- a Windows setting for the palace to be heard. The in-game TVs were heard: WebUI audio plays where the game does.
-- So the palace's sounds now play with Web Audio on the palace's page: Brendan's page (web/brendan.html, made by
-- client/brendan.lua, which hands it over with CrystalPalace.sound.adopt) carries web/audio.js; a game without Brendan's
-- page gets a small page of its own (web/audio.html) after ADOPT_WAIT_MS. Every WebUI page is a whole browser (as much
-- memory as a full-screen menu, one of the server's 32 page slots), so the palace does not make a second one when it has
-- Brendan's. The clip is fetched as open77://crystal_palace/<file> (then by its path relative to the page), decoded once
-- and kept. This module works out where each sound is, ten times a second while it plays -- the gain from the player's
-- distance (full within minDistance, silent at maxDistance, linear) and the pan from the camera's left and right -- and
-- sends it to the page.
-- Open77's package audio stays the fallback, with the same calls: a game without WebUI, a page that has not said it is
-- ready or whose Web Audio is not running (a page's audio may need a click or a key on it first: it runs from then on),
-- or a clip the page could not fetch or decode (that line is started again with Play2DSound / Play3DSound at once; after
-- FALLBACK_AFTER such failures in a row the page is no longer used).
-- client/brendan.lua and client/airlock.lua call CrystalPalace.sound.play2D / play3D / state / destroy / output exactly
-- as they called the natives; a handle of the page is a string ("w12"), Open77's are numbers.
-- Logged as "[crystal_palace] audio: ..." in the game's Open77 log: the start line (which page), the page ready (its Web
-- Audio state and rate, how long it took), its Web Audio starting or stopping, a page that never said it is ready, every
-- failure on the page (once a minute per file and reason), each fallback and why, and a summary every minute after
-- anything played.
local VERSION = "0.25.1"
local RESOURCE = "crystal_palace"
local UPDATE_MS = 100            -- gain and pan of the page's 3D sounds are worked out this often while they play
local ADOPT_WAIT_MS = 5000       -- Brendan's page is waited for this long; then the palace makes its own (web/audio.html)
local READY_WAIT_MS = 20000      -- the page has this long to say it is ready; until then (and if it never does) native
local FALLBACK_AFTER = 3         -- this many page failures in a row: the page is no longer used (native from then on)
local SUMMARY_MS = 60000
local KEEP_ENDED_MS = 60000      -- an ended sound nobody released is forgotten after this
local PAN_MAX = 0.8              -- a sound straight to one side is panned this far (never hard into one ear)

local function log(fmt, ...)
    print(("[crystal_palace] " .. fmt):format(...))
end

local lastOnce = {}
local function logOnce(key, fmt, ...)
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or 0
    if lastOnce[key] and t - lastOnce[key] < 60000 then return end
    lastOnce[key] = t
    log(fmt, ...)
end

local function nowMs()
    local t = (type(GetGameTimer) == "function" and GetGameTimer()) or (Open77.time.monotonic() * 1000)
    return math.floor(tonumber(t) or 0)
end

local function clamp(v, lo, hi)
    v = tonumber(v) or 0
    if v ~= v then return lo end
    return math.max(lo, math.min(hi, v))
end

local function round(v, step)
    return math.floor(v / step + 0.5) * step
end

local S = {}
CrystalPalace = CrystalPalace or {}
CrystalPalace.sound = S

local page, pageName, pageOwn = nil, nil, false
local pageReady, pageInfo, running = false, nil, false
local pageWhy = "not made yet"   -- why there is no page (when there is none)
local pageOff = nil              -- why the page is no longer used (nil while it is)
local waiting = true             -- the start still waits for Brendan's page
local createdMs, readyMs = 0, nil
local failsInARow = 0
local nextId = 0
local live = {}                  -- "w<n>" -> the page's sound
local stats = { page = 0, failed = 0, native = 0, fallbacks = 0, since = 0 }

local function hasNative2D() return type(Play2DSound) == "function" end
local function hasNative3D() return type(Play3DSound) == "function" end
local function hasNative() return hasNative2D() or hasNative3D() end

local function usePage()
    return page ~= nil and pageReady and running and pageOff == nil
end

local function myPos()
    if type(Open77) ~= "table" or type(Open77.character) ~= "table" then return nil end
    local ok, x, y, z = pcall(Open77.character.position)
    if ok and type(x) == "table" then return x end
    if ok and type(x) == "number" then return { x = x, y = y, z = z } end
    return nil
end

local function camView()
    if type(Open77) ~= "table" or type(Open77.camera) ~= "table" or type(Open77.camera.view) ~= "function" then return nil end
    local ok, v = pcall(Open77.camera.view)
    if ok and type(v) == "table" and type(v.position) == "table" and type(v.forward) == "table" then return v end
    return nil
end

--- the gain (0..volume) and pan (-PAN_MAX..PAN_MAX) of a 3D sound here and now
local function placeOf(s)
    local g = s.volume
    local p = myPos()
    if p then
        local d = math.sqrt((p.x - s.at.x) ^ 2 + (p.y - s.at.y) ^ 2 + ((p.z or s.at.z) - s.at.z) ^ 2)
        if d > s.full then g = g * math.max(0, 1 - (d - s.full) / math.max(0.1, s.hear - s.full)) end
    end
    local pan = 0
    local v = camView()
    if v then
        local dx, dy = s.at.x - (tonumber(v.position.x) or 0), s.at.y - (tonumber(v.position.y) or 0)
        local fx, fy = tonumber(v.forward.x) or 0, tonumber(v.forward.y) or 0
        local len, fl = math.sqrt(dx * dx + dy * dy), math.sqrt(fx * fx + fy * fy)
        -- the game is Z-up: the camera's right is (fy, -fx) on the ground
        if len > 0.3 and fl > 0.01 then pan = clamp((dx * fy - dy * fx) / (len * fl), -1, 1) * PAN_MAX end
    end
    return round(clamp(g, 0, 1), 0.001), round(pan, 0.01)
end

local function send(event, payload)
    if not page then return false, "no page" end
    local ok, res, why = pcall(page.send, page, event, payload)
    if not ok then return false, tostring(res) end
    if res == false then return false, tostring(why or "refused") end
    return true
end

local function stopUsingPage(why)
    if pageOff then return end
    pageOff = why
    log("audio: the palace's page is no longer used for its sounds (%s): Open77's package audio from now on%s", why,
        hasNative() and "" or " -- and this game has none: the palace is silent here")
end

local function startNative(s, why)
    local ok, h, reason
    if s.kind == "3d" then
        if not hasNative3D() then return nil, "this game has no Play3DSound (audio.play)" end
        ok, h, reason = pcall(Play3DSound, s.file, { x = s.at.x, y = s.at.y, z = s.at.z },
            { volume = s.volume, minDistance = s.full, maxDistance = s.hear, paused = s.preload or nil })
    else
        if not hasNative2D() then return nil, "this game has no Play2DSound (audio.play)" end
        ok, h, reason = pcall(Play2DSound, s.file, { volume = s.volume, paused = s.preload or nil })
    end
    if not ok then return nil, tostring(h) end
    if not h then return nil, tostring(reason) end
    stats.native = stats.native + 1
    if why then
        stats.fallbacks = stats.fallbacks + 1
        log("audio: %s: started again with Open77's package audio (handle %s): %s", s.file, tostring(h), why)
    end
    return h
end

-- ------------------------------------------------------------------ the page
local function onPage(event, fn)
    local ok, err = pcall(page.on, page, event, function(payload)
        local ok2, err2 = pcall(fn, type(payload) == "table" and payload or {})
        if not ok2 then log("audio: page event %s: handler failed: %s", event, tostring(err2)) end
    end)
    if not ok then log("audio: listening to %s on the page failed: %s", event, tostring(err)) end
end

local function onState(m)
    local id = tostring(m.id or "")
    local s = live[id]
    if not s or s.native then return end
    local status = tostring(m.status or "")
    if m.duration then s.duration = tonumber(m.duration) end
    if m.cached ~= nil then s.cached = m.cached and true or false end
    if m.via then s.via = tostring(m.via) end
    if status == "playing" then
        s.status, s.started = "playing", nowMs()
        s.ms = tonumber(m.ms)
        failsInARow = 0
    elseif status == "paused" then
        s.status = "paused"
        failsInARow = 0
    elseif status == "ended" or status == "stopped" then
        s.status, s.endedMs = status, nowMs()
    elseif status == "error" then
        local why = tostring(m.error or "?")
        stats.failed = stats.failed + 1
        failsInARow = failsInARow + 1
        logOnce("pagefail:" .. s.file .. ":" .. why, "audio: the page could not play %s: %s", s.file, why)
        if failsInARow >= FALLBACK_AFTER then stopUsingPage(("%d failures in a row, the last: %s"):format(failsInARow, why)) end
        -- the line is started again at once with Open77's own audio (when this game has it); its handle takes over
        local h, why2 = startNative(s, "the page could not play it (" .. why .. ")")
        if h then
            s.native = h
        else
            s.status, s.error = "error", why .. (why2 and ("; and natively: " .. why2) or "")
        end
    end
end

local function listen()
    onPage("audio:hello", function(m)
        local first = not pageReady
        pageReady = true
        readyMs = readyMs or nowMs()
        pageInfo = { state = tostring(m.state or "?"), rate = tonumber(m.rate) or 0 }
        running = pageInfo.state == "running"
        if first then
            log("audio: the palace's page (%s) is ready in %d ms: Web Audio %s at %d Hz -- %s", pageName, readyMs - createdMs,
                pageInfo.state, pageInfo.rate, running and "the palace's sounds play on it, where the game's sound plays"
                    or ("not running yet (%s): Open77's package audio until it runs (a click or a key on the page starts it)")
                        :format(tostring(m.waiting or m.error or pageInfo.state)))
        else
            -- the page started again (its browser was restored): what it was playing is gone
            local n = 0
            for _, s in pairs(live) do
                if not s.native and (s.status == "loading" or s.status == "playing" or s.status == "paused") then
                    s.status, s.endedMs, n = "stopped", nowMs(), n + 1
                end
            end
            log("audio: the palace's page started again (Web Audio %s): %d sound(s) it had are gone", pageInfo.state, n)
        end
        if m.error then stopUsingPage("its Web Audio did not start: " .. tostring(m.error)) end
    end)
    onPage("audio:context", function(m)
        local st = tostring(m.state or "?")
        local was = running
        running = st == "running"
        if pageInfo then pageInfo.state = st end
        if pageReady and running ~= was then
            log("audio: the page's Web Audio is %s now: %s", st, running and "the palace's sounds play on it"
                or "Open77's package audio until it runs again")
        end
    end)
    onPage("audio:state", onState)
    onPage("audio:log", function(m) logOnce("pagelog:" .. tostring(m.text), "audio: the page says: %s", tostring(m.text)) end)
end

local function attach(p, name, own)
    page, pageName, pageOwn = p, name, own
    createdMs = nowMs()
    pageWhy = "has not said it is ready"
    listen()
end

--- client/brendan.lua hands its page over (web/brendan.html carries web/audio.js): the palace's sounds play on it
function S.adopt(p, name)
    if page then return false, "the palace already has its page" end
    if p == nil then return false, "no page" end
    attach(p, tostring(name or "web/brendan.html"), false)
    return true
end

local function createOwnPage()
    local make = type(Open77) == "table" and type(Open77.webui) == "table" and Open77.webui.create or nil
    if not make and type(WebUI) == "table" then make = WebUI.create end
    if not make then
        pageWhy = "no WebUI in this client"
        return
    end
    local ok, p, why = pcall(make, { entry = "web/audio.html", layer = "hud", width = 16, height = 16, fps = 1,
                                     transparent = true, visible = true, zIndex = -10 })
    if not ok or not p then
        pageWhy = "its own page was refused: " .. tostring(ok and why or p)
        return
    end
    attach(p, "web/audio.html", true)
end

-- ------------------------------------------------------------------ the calls (as the natives)
local function playOnPage(kind, file, at, opts)
    nextId = nextId + 1
    local id = "w" .. nextId
    local s = { id = id, file = file, kind = kind, at = at, volume = clamp(opts.volume == nil and 1 or opts.volume, 0, 1),
                full = tonumber(opts.minDistance) or 1.0, hear = tonumber(opts.maxDistance) or 30.0,
                preload = opts.paused and true or false, status = "loading", sentMs = nowMs() }
    if s.hear <= s.full then s.hear = s.full + 0.1 end
    local gain, pan = s.volume, 0
    if kind == "3d" then gain, pan = placeOf(s) end
    s.lastGain, s.lastPan = gain, pan
    local ok, why = send("audio:play", { id = id, url = ("open77://%s/%s"):format(RESOURCE, file), rel = "../" .. file,
                                         gain = gain, pan = pan, offset = tonumber(opts.offset) or 0, preload = s.preload })
    if not ok then
        stopUsingPage("sending it a sound failed: " .. tostring(why))
        return nil
    end
    live[id] = s
    stats.page = stats.page + 1
    return id
end

--- like Play2DSound(file, opts): a handle, or nil and why
function S.play2D(file, opts)
    opts = type(opts) == "table" and opts or {}
    if usePage() then
        local id = playOnPage("2d", file, nil, opts)
        if id then return id end
    end
    return startNative({ kind = "2d", file = file, volume = clamp(opts.volume == nil and 1 or opts.volume, 0, 1),
                         preload = opts.paused and true or false })
end

--- like Play3DSound(file, at, opts): a handle, or nil and why
function S.play3D(file, at, opts)
    opts = type(opts) == "table" and opts or {}
    if type(at) ~= "table" or type(at.x) ~= "number" then return nil, "invalid_position" end
    if usePage() then
        local id = playOnPage("3d", file, at, opts)
        if id then return id end
    end
    return startNative({ kind = "3d", file = file, at = at, volume = clamp(opts.volume == nil and 1 or opts.volume, 0, 1),
                         full = tonumber(opts.minDistance) or 1.0, hear = tonumber(opts.maxDistance) or 30.0,
                         preload = opts.paused and true or false })
end

local function nativeState(h)
    if type(GetSoundState) ~= "function" then return nil, "this game has no GetSoundState" end
    local ok, st, why = pcall(GetSoundState, h)
    if not ok then return nil, st end
    if type(st) ~= "table" then return nil, why or "no state" end
    return st
end

--- like GetSoundState(h): { status = loading | playing | paused | ended | stopped | error, position, duration, ... }
function S.state(h)
    if type(h) ~= "string" then return nativeState(h) end
    local s = live[h]
    if not s then return nil, "unknown_handle" end
    if s.native then
        local st, why = nativeState(s.native)
        if st then
            local copy = { output = "native (after the page failed)" }
            for k, v in pairs(st) do if k ~= "output" then copy[k] = v end end
            st = copy
        end
        return st, why
    end
    local st = { status = s.status, output = "page", cached = s.cached or false, error = s.error or "",
                 spatial = s.kind == "3d", volume = s.lastGain }
    if s.kind == "3d" then st.pan = s.lastPan end
    if s.duration then st.duration = s.duration end
    if s.ms then st.startMs = s.ms end
    if s.via then st.via = s.via end
    if s.status == "playing" and s.started then
        st.position = math.min((nowMs() - s.started) / 1000, s.duration or math.huge)
    elseif s.status == "ended" then
        st.position = s.duration
    elseif s.status == "paused" then
        st.position = 0
    end
    return st
end

--- like DestroySound(h)
function S.destroy(h)
    if type(h) ~= "string" then
        if type(DestroySound) == "function" then pcall(DestroySound, h) end
        return true
    end
    local s = live[h]
    if not s then return true end
    live[h] = nil
    if s.native then
        if type(DestroySound) == "function" then pcall(DestroySound, s.native) end
        return true
    end
    -- a sound still loading or playing is stopped; one decoded ahead (paused) or over has nothing left on the page
    if s.status == "loading" or s.status == "playing" then send("audio:stop", { id = h }) end
    return true
end

--- where handle h plays
function S.output(h)
    if type(h) ~= "string" then return "Open77's package audio" end
    local s = live[h]
    if s and s.native then return "Open77's package audio, after the page failed" end
    return "the palace's page"
end

--- the start lines of brendan.lua and airlock.lua: how their sounds play here
function S.describe()
    if usePage() then return ("the palace's page (%s: Web Audio, where the game's sound plays)"):format(pageName) end
    if pageOff then return ("Open77's package audio (the page is not used: %s)"):format(pageOff) end
    local untilThen = hasNative() and "Open77's package audio until then" or "this game has no package audio meanwhile"
    if page and pageReady then return ("the palace's page (%s) once its Web Audio runs (%s)"):format(pageName, untilThen) end
    if page then return ("the palace's page (%s) once it is ready (%s)"):format(pageName, untilThen) end
    if waiting then return ("the palace's page once it is made (%s)"):format(untilThen) end
    if hasNative() then return ("Open77's package audio (no page: %s)"):format(pageWhy) end
    return ("nothing: no page (%s) and no package audio in this game"):format(pageWhy)
end

--- can anything play here at all (now, or once the page is there)
function S.available()
    return page ~= nil or waiting or hasNative()
end

-- ------------------------------------------------------------------ the start, the 3D sounds kept in place, the log
CreateThread(function()
    local t0 = nowMs()
    while not page and nowMs() - t0 < ADOPT_WAIT_MS do Wait(100) end
    if not page then createOwnPage() end
    waiting = false
    log("audio: %s: the palace's sounds (Brendan, the airlock) play %s", VERSION,
        page and (("on %s (%s: Web Audio, where the game's sound plays), Open77's package audio as the fallback%s"):format(
                pageOwn and "its own audio page" or "Brendan's page", pageName, hasNative() and "" or " -- this game has none"))
            or hasNative() and ("with Open77's package audio (no page: %s)"):format(pageWhy)
            or ("nowhere: no page (%s) and no package audio in this game"):format(pageWhy))
    local lastSummary, lastText, warned = 0, "", false
    while true do
        Wait(UPDATE_MS)
        local t = nowMs()
        if page and not pageReady and not warned and t - createdMs >= READY_WAIT_MS then
            warned = true
            log("audio: the palace's page (%s) has not said it is ready after %d s: Open77's package audio until it does",
                pageName, math.floor(READY_WAIT_MS / 1000))
        end
        for id, s in pairs(live) do
            if s.kind == "3d" and not s.native and (s.status == "loading" or s.status == "playing") then
                local g, p = placeOf(s)
                if math.abs(g - (s.lastGain or -1)) >= 0.01 or math.abs(p - (s.lastPan or -9)) >= 0.03 then
                    s.lastGain, s.lastPan = g, p
                    send("audio:update", { id = id, gain = g, pan = p })
                end
            end
            if s.endedMs and t - s.endedMs > KEEP_ENDED_MS then live[id] = nil end
        end
        if t - lastSummary >= SUMMARY_MS and stats.page + stats.native > stats.since then
            lastSummary, stats.since = t, stats.page + stats.native
            local text = ("audio: %d sound(s) sent to the palace's page, %d failed there; %d played with Open77's package "
                .. "audio (%d of them after the page failed)%s"):format(stats.page, stats.failed, stats.native,
                stats.fallbacks, pageOff and (" -- the page is not used: " .. pageOff) or "")
            if text ~= lastText then
                lastText = text
                log("%s", text)
            end
        end
    end
end)
