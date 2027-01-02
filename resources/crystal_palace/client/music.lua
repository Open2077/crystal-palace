-- Crystal Palace (client): the palace's music in a player's game (r36, 0.31.0).
--
-- The server says what plays where (server/music.lua: the whole palace, a floor, a sector -- the most precise wins; each a
-- YouTube video or playlist and a volume, the moment it was set on the server's clock). Every second this game looks where
-- its player stands (on the station: the sector, the floor by height) and plays that on its own page (web/music.html: a
-- hidden YouTube player), a video in step with the server's clock, faded in and out on a change, louder near the
-- palace's speakers (layout.speakers, when the build has them) -- nothing off the station. The player's own volume:
-- /palacemusic [on|off|0-100]. Staff: the dome's audio console (E) or /cp_music opens the panel on the same page (the
-- palace, each floor, each sector: a link, stop, clear, the volume). Logged as "[crystal_palace] music: ...".
--
-- r36.2 (0.31.1): the owner (2026-12-01): "i dont hear the audio from the crystal palace audio fix". The page was made
-- with Open77's default "strict" policy, under which the browser refuses every Internet script and frame -- YouTube's
-- player API never loaded, so nothing ever played. It is made with the "media" policy now (YouTube's player script and
-- frame, as the TV room's page), its refusals are logged, and the settings are asked for until the server answers (the
-- first ask can be refused while the resource is still being prepared).
--
-- r36.3 (0.31.2): the owner (2026-12-02): "fps is super low now". The one page was a full-screen surface (the game's
-- window size, 2560 x 1600 on his laptop) composited over every frame; while YouTube played in it -- which it could at
-- last in r36.2 -- the browser repainted all of it 30 times a second. Two pages now: the player is a world-screen page
-- (exactly 356 x 200, never drawn over the game's picture, painted 5 times a second: only its sound is wanted), and the
-- staff's panel is its own full-screen page, made the first time a member of staff opens it and empty (so free) while
-- it is closed.
-- r36.4 (0.31.3): the owner's log: YouTube error 5 twenty seconds after the page went to the palace's place in the staff's
-- 4 h 20 min mix (2 h 43 min in), every time -- silence. The page now loads the video at that place (not a seek), and a
-- video that will not play is loaded again (from its start when the palace's place failed, else on from where it stopped),
-- up to 3 times in 10 minutes, before the error comes here (web/music.js). The page's "recovering" state is logged.
-- r36.5 (0.31.4): the owner (2026-12-02): "the audio on the palace player isnt playing tracks from yt link fully ... they
-- appear to freeze and play". Three causes this side and the page's: (1) the player page was painted 5 times a second
-- (r36.3) -- Chromium feeds a video from its frames, and YouTube's player at 5 frames a second stalls; it is painted 30
-- times a second now (356 x 200: 1/57 of r36.2's full-window page); (2) a step over a floor's or a sector's edge (a
-- stair, a lift, a ramp) changed what plays at once -- faded out and started again at the palace's place, and back the
-- moment the player stepped back: now a new setting (or silence) must hold for HOLD_MS before the music changes; (3)
-- the same video or playlist set in two places (a floor and the palace) restarted when the player crossed between them:
-- now the same video or playlist plays on, only the volume follows. The page (web/music.js) waits longer before it
-- calls a load stuck (30 s with no progress), says each stall with how long it lasted, and every 30 s while it plays
-- where it is, how much is buffered ahead and how many stalls the last minute had.
-- r37 (0.32.0): the owner (2026-12-02): "give the admin dome music booth a realistic looking proffesional dj booth ... audio
-- visualizer that works and audio equalizer to give each place an audio effect when playing in that location". The page
-- tells what plays (YouTube's title and channel, where it is, how long) and this side keeps it for the booth's screens
-- (CrystalPalace.musicState: client/djbooth.lua); a staff member's game tells the server the title (the other games'
-- booth screens show it). Each place's sound (the server's: an equalizer preset and its room, by sector, floor, palace,
-- else the sector's default) is applied to the player's page where the player stands when this game's WebUI has page
-- sound effects (page:setAudioEffects); without them the music plays as it is, said once. The music's own levels
-- (page:audioLevels, the same WebUI) drive the booth's visualizer when there are any (CrystalPalace.musicLevels).
-- r37.1 (0.33.0): the owner (2026-12-02): "give audio player ability to skip songs in playlist and que up songs". The
-- server keeps each place's deck (server/music.lua): what plays -- a video, or a playlist at a track -- from when, and the
-- links queued after it. This side plays the playlist at the server's track from where it is on the server's clock, tells
-- the page whether the song loops (a lone video with nothing queued) or plays once, and passes on what the page learns --
-- how long the song is, how many tracks the playlist has, that it ended -- so the server moves the place on at the end;
-- a change of song in the place the player stands in plays at once (r36.5's hold is for a step into another place). The
-- staff's panel skips, goes back, queues and unqueues (the server's answer redraws it). Logged as "music: ...".
-- r37.2 (0.34.0): the owner (2026-12-02): "also add mp3 and mp4 to the palace audio". A place's song can be a link to a
-- sound or film file (server/music.lua: an https link to an .mp3, .mp4 and the like): the page plays it itself in step
-- with the server's clock (web/music.js: a media element; a file its browser cannot decode -- an mp4's AAC -- through
-- the game's own decoder, Open77's /op77/media routes), and everything else is as for a YouTube video: the place's
-- volume, its sound, the queue, the song's length and end told to the server, the booth's screens (the file's name).
-- r37.6 (0.35.0): the owner (2026-12-03): "when im underneath the studio i cant use the studio menu to play music fix also
-- make the studio its own location to play music". The DJ booth's card and its E go where the Sky Studio stands -- up, or
-- down in its pit (none while it rides); its sector follows it (client/studio.lua), so what is set for it plays in it up
-- or down, at full volume (its own PA stacks: the palace's speakers are not near it), and the panel opened in it is on it.
local VERSION = "0.45.0"
local HOLD_MS = 3000          -- r36.5: a new setting where the player stands must hold this long before the music changes
local TICK_MS = 1000
local CONSOLE_R = 1.8
local L = CrystalPalace and CrystalPalace.layout or {}
local AN = type(Open77) == "table" and Open77.anchors or nil
local CLK = CrystalPalace and CrystalPalace.clock

-- r36.3: the two pages. The player: a world-screen page (fixed at its size, never drawn over the game's picture) at
-- YouTube's minimum player size (r36.5: painted 30 times a second -- at 5 YouTube's video stalled). The panel: the
-- staff's, full screen, made when first opened.
local PAGES = {
    player = { opts = { entry = "web/music.html", width = 356, height = 200, fps = 30, transparent = true, visible = true,
                        worldScreen = true, hudSuppressed = true, policy = "media" },
               what = "the hidden YouTube player: 356 x 200, never drawn over the game, 30 frames a second, policy media" },
    panel = { opts = { entry = "web/music.html", layer = "menu", width = 1920, height = 1080, fps = 30, transparent = true,
                       visible = true, zIndex = 5 },
              what = "the staff's panel: full screen, gone 20 s after it was closed" },
}
local S = { wire = nil, pages = { player = {}, panel = {} }, playing = nil, volume = nil, mine = 100, off = false,
            panel = false, place = nil, errors = {}, stats = { plays = 0, stops = 0, errors = 0, fx = 0 }, now = nil,
            told = {}, fx = nil, fxSaid = {} }

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] music: " .. (ok and line or tostring(fmt)))
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local function serverMs()
    if CLK and type(CLK.nowOrLocal) == "function" then
        local ok, s = pcall(CLK.nowOrLocal)
        if ok and type(s) == "number" then return math.floor(s * 1000) end
    end
    return nil
end

local function myPos()
    local C = type(Open77) == "table" and Open77.character or nil
    if type(C) ~= "table" or type(C.position) ~= "function" then return nil end
    local ok, x, y, z = pcall(C.position)
    if not ok then return nil end
    if type(x) == "table" then return { x = x.x, y = x.y, z = x.z } end
    if type(x) == "number" then return { x = x, y = y, z = z } end
    return nil
end

-- ------------------------------------------------------------------ the speakers (a grid for the nearest)
local SPK = type(L.speakers) == "table" and L.speakers or {}
local GRID = 20.0
local grid = {}
for _, s in ipairs(SPK) do
    local k = math.floor(s.x / GRID) .. ":" .. math.floor(s.y / GRID)
    grid[k] = grid[k] or {}
    table.insert(grid[k], s)
end
local function nearestSpeaker(p)
    local best = nil
    local gx, gy = math.floor(p.x / GRID), math.floor(p.y / GRID)
    for dx = -2, 2 do
        for dy = -2, 2 do
            for _, s in ipairs(grid[(gx + dx) .. ":" .. (gy + dy)] or {}) do
                local d = math.sqrt((s.x - p.x) ^ 2 + (s.y - p.y) ^ 2 + ((s.z - p.z) * 1.5) ^ 2)
                if not best or d < best then best = d end
            end
        end
    end
    return best
end

--- r37.1: the place as the server names it ("all", "floor:<id>", "sector:<id>")
local function scopeKey(where)
    if where == "the palace" then return "all" end
    local kind, id = tostring(where):match("^(%a+) (.+)$")
    if kind == "sector" or kind == "floor" then return kind .. ":" .. id end
    return nil
end

-- ------------------------------------------------------------------ the page
local function send(kind, ev, payload)
    local pg = S.pages[kind]
    if not pg.page then return false end
    if not pg.ready then
        pg.queue[#pg.queue + 1] = { ev, payload }
        if #pg.queue > 20 then table.remove(pg.queue, 1) end
        return true
    end
    local ok, err = pcall(pg.page.send, pg.page, ev, payload)
    if not ok then log("the %s page refused %s: %s", kind, ev, tostring(err)) end
    return ok
end

local function focus(on, why)
    local pg = S.pages.panel
    if not pg.page then return end
    local ok, res, reason = pcall(pg.page.setFocus, pg.page, on, on)
    log("the panel %s the keyboard and mouse (%s)%s", on and "takes" or "gives back", why,
        (ok and res ~= false) and "" or (" -- refused: " .. tostring(ok and reason or res)))
end

--- r45: the panel's page goes when it has been closed for a while: a full-screen page keeps pictures as big as the screen in
--- the graphics card's memory, whether anything is on it or not.
local PANEL_LINGER_MS = 20000
local function panelLater()
    local pg = S.pages.panel
    local p, n = pg.page, (pg.closed or 0) + 1
    pg.closed = n
    if not p then return end
    SetTimeout(PANEL_LINGER_MS, function()
        if pg.page ~= p or pg.closed ~= n or S.panel then return end
        pg.page, pg.ready, pg.queue = nil, false, {}
        if type(p.destroy) == "function" then pcall(p.destroy, p) end
        log("the music panel's page is gone (closed for %d s)", PANEL_LINGER_MS // 1000)
    end)
end

--- The player's or the panel's page, made the first time it is wanted.
local function makePage(kind)
    local pg = S.pages[kind]
    if pg.page or pg.why then return pg.page end
    pg.queue = pg.queue or {}
    local make = (type(Open77) == "table" and type(Open77.webui) == "table" and Open77.webui.create) or
        (type(WebUI) == "table" and WebUI.create) or nil
    if not make then
        pg.why = "no WebUI in this game"
        log("NO WebUI in this game: no %s here", kind == "player" and "music" or "music panel")
        return nil
    end
    local ok, p, why = pcall(make, PAGES[kind].opts)
    if not ok or not p then
        pg.why = tostring(ok and why or p)
        log("the music %s page could not be made: %s", kind, pg.why)
        return nil
    end
    pg.page = p
    local function on(ev, fn)
        pcall(p.on, p, ev, function(payload)
            local okH, err = pcall(fn, type(payload) == "table" and payload or {})
            if not okH then log("the %s page's %s failed here: %s", kind, ev, tostring(err)) end
        end)
    end
    local function ready()
        if pg.ready then return end
        pg.ready = true
        log("the music %s page is ready (%d message(s) waited)", kind, #pg.queue)
        local q = pg.queue
        pg.queue = {}
        for _, m in ipairs(q) do send(kind, m[1], m[2]) end
    end
    on("ui:ready", ready)
    on("music:hello", ready)
    on("music:state", function(m)
        local st = tostring(m.state)
        if st == "error" then
            S.stats.errors = S.stats.errors + 1
            local url = type(m.url) == "string" and m.url:sub(1, 700) or nil              -- r37.2: a file
            local key = tostring(m.video or m.list or url) .. ":" .. tostring(m.code)
            if not S.errors[key] then
                S.errors[key] = true
                log("%s cannot play %s here: error %s (%s)", url and "the page" or "YouTube",
                    url and ("the file " .. tostring(m.name or url)) or tostring(m.video or m.list), tostring(m.code), tostring(m.why))
                TriggerServerEvent("crystal_palace:music:error", { video = m.video, list = m.list, url = url, code = m.code,
                                                                  why = type(m.why) == "string" and m.why:sub(1, 160) or m.why })
            end
        elseif st ~= S.lastState then
            log("the player: %s%s%s", st, m.video and (" " .. tostring(m.video)) or (m.name and (" " .. tostring(m.name)) or ""),
                m.at and (" at %.0f s"):format(tonumber(m.at) or 0) or "")
        end
        S.lastState = st
    end)
    on("music:set", function(m)
        TriggerServerEvent("crystal_palace:music:set", { scope = tostring(m.scope or ""):sub(1, 40), action = tostring(m.action or ""):sub(1, 16),
            link = type(m.link) == "string" and m.link:sub(1, 700) or nil, volume = tonumber(m.volume),
            fx = type(m.fx) == "string" and m.fx:sub(1, 24) or nil, n = tonumber(m.n) })
    end)
    -- r37: what plays, for the booth's screens; a title the server has not got yet goes to it (a staff member's is taken)
    on("music:now", function(m)
        S.now = { state = tostring(m.state or ""), title = type(m.title) == "string" and m.title:sub(1, 140) or "",
                  author = type(m.author) == "string" and m.author:sub(1, 80) or "", video = m.video, list = m.list,
                  url = type(m.url) == "string" and m.url:sub(1, 700) or nil,
                  at = tonumber(m.at) or 0, dur = tonumber(m.dur) or 0, track = tonumber(m.track), quiet = m.quiet == true,
                  t = nowMs() }
        local p = S.playing
        if p and not p.url and S.now.title ~= "" and S.now.state == "playing" and ((p.video and p.video == m.video) or p.list) then
            local key = p.list and ("list:" .. p.list) or p.video
            if not p.title and not S.told[key] then
                S.told[key] = true
                TriggerServerEvent("crystal_palace:music:title", { video = (not p.list) and p.video or nil, list = p.list,
                    title = S.now.title, author = S.now.author })
            end
        end
    end)
    -- r37.1: how long the song is, a playlist's tracks, its end: to the server, for the place it plays in (each once)
    on("music:track", function(m)
        local p = S.playing
        if not p or not S.playingWhere then return end
        local key = table.concat({ tostring(m.video or ""), tostring(m.list or ""), tostring(m.url or ""), tostring(m.index or ""),
                                   tostring(m.since or "") }, "|")
        local what = (m.ended and "ended" or "length") .. "|" .. key
        S.trackSent = S.trackSent or {}
        if S.trackSent[what] then return end
        S.trackSent[what] = true
        local scope = scopeKey(S.playingWhere)
        if not scope then return end
        TriggerServerEvent("crystal_palace:music:track", { scope = scope, video = m.video, list = m.list,
            url = type(m.url) == "string" and m.url:sub(1, 700) or nil,
            index = tonumber(m.index), dur = tonumber(m.dur), count = tonumber(m.count), ended = m.ended == true,
            since = tonumber(m.since) })
        local len = tonumber(m.dur) and ("%.0f s long"):format(tonumber(m.dur)) or "its length not known"
        log("the song %s%s: %s (told the server, %s)", m.list and ("playlist " .. tostring(m.list) .. " track " ..
            ((tonumber(m.index) or 0) + 1)) or (m.url and ("file " .. tostring(p.title or m.url)) or ("video " .. tostring(m.video))),
            m.count and (" of " .. tostring(m.count)) or "",
            m.ended and ("ended, " .. len) or len, scope)
    end)
    on("music:close", function()
        S.panel = false
        focus(false, "the panel closed")
        panelLater()
    end)
    on("music:log", function(m) log("%s page: %s", kind, tostring(m.text):sub(1, 200)) end)
    log("the music %s page made (web/music.html: %s)", kind, PAGES[kind].what)
    return p
end

-- ------------------------------------------------------------------ what plays here
local function floorOf(p)
    local w = S.wire
    for _, f in ipairs(w and w.floors or {}) do
        if p.z >= f.z0 and p.z < f.z1 then return f end
    end
    return nil
end

--- The setting where the player stands: the sector's, the floor's, the palace's (the first that exists), and which.
local function settingAt(p)
    local w = S.wire
    if not w or not CrystalPalace.onStation or not CrystalPalace.onStation(p) then return nil, "off the station" end
    local sec = CrystalPalace.sectorAt and CrystalPalace.sectorAt(p) or nil
    local fl = floorOf(p)
    if sec and w.sectors and w.sectors[sec.id] then return w.sectors[sec.id], "sector " .. sec.id, sec, fl end
    if fl and w.floors_set and w.floors_set[fl.id] then return w.floors_set[fl.id], "floor " .. fl.id, sec, fl end
    if w.all then return w.all, "the palace", sec, fl end
    return nil, "nothing set", sec, fl
end

local function sameSource(a, b)
    return a and b and a.video == b.video and a.list == b.list and a.url == b.url and a.since == b.since and a.index == b.index
end
-- r36.5: the same video or playlist (wherever it was set, whenever): it plays on, only the volume follows (r37.2: or file)
local function sameMusic(a, b)
    return a and b and a.video == b.video and a.list == b.list and a.url == b.url and a.index == b.index
end

--- r36.5: what plays changes only once the new setting has held HOLD_MS where the player stands (a step over a floor's
--- edge and back changes nothing); the first music of all starts at once. `key` names the new state, `what` says it.
local function held(key, what)
    local t = nowMs()
    if S.pend == nil or S.pend.key ~= key then
        S.pend = { key = key, at = t, what = what }
        if S.playing then
            S.stats.held = (S.stats.held or 0) + 1
            log("here the music would change (%s): changing in %.0f s unless the player goes back", what, HOLD_MS / 1000)
        end
    end
    return t - S.pend.at >= HOLD_MS or not S.playing
end

-- ------------------------------------------------------------------ r37: the place's sound
--- The place's sound where the player stands: its id, its preset and why (the staff's for the sector, the floor, the
--- palace; else the sector's default; else the palace's default).
local function fxFor(sec, fl)
    local w = S.wire
    if not w then return nil, nil, "no settings yet" end
    local f = type(w.fx) == "table" and w.fx or {}
    local id, why = nil, nil
    if sec and type(f.sectors) == "table" and f.sectors[sec.id] then id, why = f.sectors[sec.id], "sector " .. sec.id end
    if not id and fl and type(f.floors) == "table" and f.floors[fl.id] then id, why = f.floors[fl.id], "floor " .. fl.id end
    if not id and f.all then id, why = f.all, "the palace" end
    if not id and sec and type(w.fxSectors) == "table" and w.fxSectors[sec.id] then
        id, why = w.fxSectors[sec.id], "sector " .. sec.id .. "'s default"
    end
    if not id and w.fxDefault then id, why = w.fxDefault, "the palace's default" end
    local p = id and type(w.fxPresets) == "table" and w.fxPresets[id] or nil
    return id, p, why
end
local function canFx()
    local pg = S.pages.player
    return pg.page ~= nil and type(pg.page.setAudioEffects) == "function"
end
local function applyFx(id, p, why)
    local pg = S.pages.player
    if not pg.page or S.fx == id then return end
    S.fx = id
    if not canFx() then
        if not S.fxSaid.none then
            S.fxSaid.none = true
            log("the place's sound (%s: %s) is not applied: this game's WebUI has no page sound effects (Open77's " ..
                "page:setAudioEffects) -- the music plays as it is", tostring(why), tostring(id))
        end
        return
    end
    local spec = p and { eq = p.eq, room = p.room } or false
    local ok, res, reason = pcall(pg.page.setAudioEffects, pg.page, spec)
    if ok and res then
        S.stats.fx = S.stats.fx + 1
        log("the place's sound: %s (%s)", tostring(id), tostring(why))
    else
        log("the place's sound %s could not be applied (%s): %s", tostring(id), tostring(why), tostring(ok and reason or res))
    end
end

local function tick()
    local p = myPos()
    if not p or not S.wire then return end
    local v, where, sec, fl = settingAt(p)
    -- r37.6: the Sky Studio is its own place to play music (its sector follows it: up, or down in its pit): the panel
    -- opened in it is on it
    local stu = type(L.studio) == "table" and (L.studio.sector or "STU") or nil
    S.place = { sector = sec and sec.id or nil, floor = fl and fl.id or nil, where = where,
                studio = (sec ~= nil and stu ~= nil and sec.id == stu) or nil }
    applyFx(fxFor(sec, fl))
    local want = (v and v.on and not S.off and (v.video or v.list or v.url)) and v or nil
    if not want then
        if S.playing then
            -- r36.5: silence here: held HOLD_MS first (but the player's own "off" is at once)
            if not S.off and not held("stop", "silence: " .. tostring(where)) then return end
            send("player", "music:stop", { fadeMs = S.wire.fadeMs or 1200 })
            S.stats.stops = S.stats.stops + 1
            log("stopped (%s)", S.off and "the player turned the music off" or where)
            S.playing, S.volume, S.pend, S.playingWhere = nil, nil, nil, nil
        end
        return
    end
    local spk = 1.0
    if #SPK > 0 and not S.place.studio then          -- r37.6: in the Sky Studio its own PA stacks play it: full volume
        local d = nearestSpeaker(p)
        local full, far, floor_ = S.wire.speakerFull or 9.0, S.wire.speakerFar or 28.0, S.wire.speakerFloor or 0.35
        if not d or d >= far then spk = floor_
        elseif d > full then spk = 1.0 - (1.0 - floor_) * (d - full) / (far - full) end
    end
    local vol = math.floor((want.volume or 0) * (S.mine / 100) * spk + 0.5)
    if S.playing and not sameSource(S.playing, want) and sameMusic(S.playing, want) and S.playingWhere ~= where then
        -- r36.5: the same video or playlist set here too: it plays on (no restart), at this place's volume (r37.1: the
        -- same playlist's same track; in the place it already plays in, a change -- a song started again -- goes to the page)
        if not S.sameSaid or S.sameSaid ~= where then
            S.sameSaid = where
            log("the same %s set here (%s): it plays on, at %d%%", want.list and "playlist" or (want.url and "file" or "video"), where, vol)
        end
        S.playing, S.pend, S.playingWhere = want, nil, where
    end
    if not sameSource(S.playing, want) then
        -- r37.1: the next song of the place the player stands in (a skip, the deck's end of a song) plays at once; a
        -- step into another place is held (r36.5)
        local samePlace = S.playing ~= nil and S.playingWhere == where
        if not samePlace and not held("play:" .. tostring(want.video or want.list or want.url) .. ":" .. tostring(want.index) .. ":" ..
                                      tostring(want.since), where) then return end
        if not makePage("player") then return end
        local now = serverMs()
        send("player", "music:play", { video = want.video, list = want.list, url = want.url, media = want.media,
                             name = want.url and want.title or nil, index = want.index, since = want.since, now = now,
                             volume = vol, fadeMs = S.wire.fadeMs or 1200, loop = want.loop ~= false, scope = scopeKey(where) })
        S.stats.plays = S.stats.plays + 1
        log("playing %s (%s) at %d%% (setting %d%%, own %d%%, speakers x%.2f)%s%s", want.list and
            ("playlist " .. want.list .. " track " .. ((want.index or 0) + 1)) or
            (want.url and ("file " .. tostring(want.title or want.url)) or ("video " .. tostring(want.video))), where, vol,
            want.volume or 0, S.mine, spk, want.loop == false and (", then the next (%d queued)"):format(want.qn or 0) or "",
            now and "" or " -- no server clock yet: from the start")
        S.playing, S.volume, S.pend, S.playingWhere = want, vol, nil, where
    else
        S.playing = want                                 -- r37.1: the same song, its latest word (the queue, the title, the loop)
        if S.pend then                                   -- r36.5: back where the music is: nothing changes
            log("back where it plays (%s): the change to %s called off after %.1f s", where, tostring(S.pend.what),
                (nowMs() - S.pend.at) / 1000)
            S.stats.calledOff = (S.stats.calledOff or 0) + 1
            S.pend = nil
        end
        if S.volume == nil or math.abs(S.volume - vol) >= 2 then
            send("player", "music:volume", { volume = vol })
            S.volume = vol
        end
    end
end

-- the server's settings: asked for until it answers (every 5 s, at most 36 times), each refusal logged
CreateThread(function()
    Wait(2500)
    if CLK and type(CLK.want) == "function" then pcall(CLK.want, "music", true) end
    local tries = 0
    while not S.wire and tries < 36 do
        tries = tries + 1
        local ok, res, reason = pcall(TriggerServerEvent, "crystal_palace:music?", {})
        if not ok or res == false then
            log("asking the server for the palace's music failed (try %d): %s", tries, tostring(ok and reason or res))
        elseif tries > 1 then
            log("asked the server for the palace's music again (try %d)", tries)
        end
        Wait(5000)
    end
    if not S.wire then log("the server never answered with the palace's music (%d asks): nothing plays in this game", tries) end
end)

CreateThread(function()
    Wait(2500)
    while true do
        local ok, err = pcall(tick)
        if not ok then log("the tick failed: %s", tostring(err)) end
        Wait(TICK_MS)
    end
end)

RegisterNetEvent("crystal_palace:music", function(w)
    if type(w) ~= "table" then return end
    -- floors' settings come as w.floors (by id); the floors' bands with them (w.bands)
    S.wire = { rev = w.rev, all = w.all, sectors = w.sectors or {}, floors_set = w.floors or {}, floors = w.bands or (S.wire and S.wire.floors) or {},
               fadeMs = w.fadeMs, speakerFull = w.speakerFull, speakerFar = w.speakerFar, speakerFloor = w.speakerFloor,
               console = w.console,
               -- r37: the places' sounds, the sectors' names, the booth's settings
               fx = w.fx, fxPresets = w.fxPresets, fxSectors = w.fxSectors, fxDefault = w.fxDefault,
               sectorNames = w.sectorNames, dj = w.dj }
    S.fx = nil                                   -- (the place's sound looked at again with the new settings)
    local nf = (function() local n = 0 for _ in pairs(w.floors or {}) do n = n + 1 end return n end)()
    local ns = (function() local n = 0 for _ in pairs(w.sectors or {}) do n = n + 1 end return n end)()
    log("the server's settings (rev %s): the palace %s, %d floor(s) and %d sector(s) of their own", tostring(w.rev),
        w.all and (w.all.on and ("playing at " .. tostring(w.all.volume) .. "%") or "silent") or "unset", nf, ns)
    if not w.all and nf == 0 and ns == 0 then
        log("nothing is set anywhere: the palace is quiet until staff set a YouTube link (or an mp3 / mp4 link: the dome's "
            .. "DJ booth, E, or /%s)",
            "cp_music")
    end
    pcall(tick)
end)

-- ------------------------------------------------------------------ the staff's panel
RegisterNetEvent("crystal_palace:music:panel", function(m)
    if type(m) ~= "table" then return end
    if not m.allowed then
        log("the music panel: staff only")
        if type(Open77.notify) == "function" then pcall(Open77.notify, "Palace music: staff only.") end
        return
    end
    if not makePage("panel") then return end
    S.panel = true
    m.panel.fxLive = canFx()                        -- r37: whether this game hears the places' sounds
    send("panel", "panel:open", { panel = m.panel, place = S.place })
    focus(true, "the panel opened")
    log("the music panel is open (%d floors, %d sectors)", #(m.panel.floors or {}), #(m.panel.sectors or {}))
end)

RegisterNetEvent("crystal_palace:music:result", function(m)
    if type(m) ~= "table" then return end
    if type(m.panel) == "table" then m.panel.fxLive = canFx() end
    send("panel", "panel:result", m)
end)

-- ------------------------------------------------------------------ r37: for the DJ booth's screens (client/djbooth.lua)
CrystalPalace.musicState = function()
    return { playing = S.playing, volume = S.volume, mine = S.mine, off = S.off, place = S.place, now = S.now,
             wire = S.wire, fx = S.fx, fxLive = canFx(), pageState = S.lastState, scope = S.playingWhere and scopeKey(S.playingWhere) }
end
--- The music's own levels from this game's WebUI (page:audioLevels: { peak, rms, bands = { 0..1, ... } }), or nil and why.
CrystalPalace.musicLevels = function()
    local pg = S.pages.player
    if not (pg.page and type(pg.page.audioLevels) == "function") then return nil, "no page:audioLevels in this game" end
    local ok, lv, why = pcall(pg.page.audioLevels, pg.page)
    if ok and type(lv) == "table" then return lv end
    return nil, tostring(ok and why or lv)
end

-- the dome's DJ booth (r36: the audio console): E within reach of its DJ's spot
local CONSOLE = type(L.points) == "table" and L.points.audioConsole or nil
local promptH, promptZ = nil, nil
--- r37.4: the console is the Sky Studio's DJ counter; r37.6 ("when im underneath the studio i cant use the studio menu to
--- play music fix"): where the studio stands now -- up, or down in its pit -- and none while it rides
local function consoleZ()
    if not CONSOLE then return nil end
    if not CrystalPalace.studioState then return CONSOLE.z end
    local st = CrystalPalace.studioState()
    if st == "up" then return CONSOLE.z end
    if st == "down" then return CONSOLE.z + ((CrystalPalace.studioOffset and CrystalPalace.studioOffset()) or 0) end
    return nil
end
local function nearConsole(p)
    local z = consoleZ()
    return z ~= nil and p ~= nil and math.abs(p.z - z) < 3.0 and math.sqrt((p.x - CONSOLE.x) ^ 2 + (p.y - CONSOLE.y) ^ 2) <= CONSOLE_R
end
CreateThread(function()
    if not CONSOLE then return end
    while true do
        Wait(500)
        local near = nearConsole(myPos())
        local z = near and consoleZ() or nil
        if promptH and (not near or z ~= promptZ) then             -- gone, or the studio moved (up / down in its pit)
            if type(AN.remove) == "function" then pcall(AN.remove, promptH) end
            promptH, promptZ = nil, nil
        end
        if near and not promptH and AN and type(AN.create) == "function" then
            local ok, h = pcall(AN.create, { render = "card", position = { x = CONSOLE.x, y = CONSOLE.y, z = z + 1.1 },
                maxDistance = CONSOLE_R + 3.0, tag = "music-console",
                presentation = { label = "DJ booth", sublabel = "Staff: what plays where, its volume and sound", key = "E",
                                 color = "#F2F6F8", accent = "#6FD6FF", background = "#0A1220F0" } })
            if ok and h then
                promptH, promptZ = h, z
                log("the DJ booth's card at %.2f (%s)", z, z == CONSOLE.z and "the studio up" or "the studio down in its pit")
            end
        end
    end
end)
if type(RegisterKeyMapping) == "function" then
    pcall(RegisterKeyMapping, "cp_music_console", "Crystal Palace: the Sky Studio's DJ booth", "E", function()
        if nearConsole(myPos()) and not S.panel then TriggerServerEvent("crystal_palace:music:panel", {}) end
    end)
end

-- ------------------------------------------------------------------ the player's own volume
RegisterCommand("palacemusic", function(_, args)
    local a = args and args[1] and tostring(args[1]):lower() or nil
    if a == "off" then S.off = true
    elseif a == "on" then S.off = false
    elseif tonumber(a) then S.mine = math.max(0, math.min(100, math.floor(tonumber(a)))) S.off = false
    end
    local text = S.off and "Palace music: off for you (/palacemusic on)" or ("Palace music: your volume %d%% (/palacemusic 0-100, off)"):format(S.mine)
    log("%s", text)
    if type(Open77.notify) == "function" then pcall(Open77.notify, text) end
    S.volume = nil
    pcall(tick)
end, false)

-- Esc on the focused panel is the platform's pause key: the panel closes
AddEventHandler("open77:pauseKey", function()
    if S.panel then
        S.panel = false
        send("panel", "panel:close", {})
        focus(false, "Esc")
        panelLater()
    end
end)

AddEventHandler("onClientResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    if promptH and AN and type(AN.remove) == "function" then pcall(AN.remove, promptH) end
end)

CreateThread(function()
    log("%s: a hidden YouTube player (an mp3 / mp4 link: the page's own player) plays what the server sets where the "
        .. "player stands; %d speaker(s) in the layout%s; "
        .. "the Sky Studio's DJ booth %s; /palacemusic", VERSION, #SPK, #SPK > 0 and " (louder near them)" or "",
        CONSOLE and "(staff: E at the DJ's spot, where the studio stands)" or "not in this build (staff: /cp_music)")
end)
