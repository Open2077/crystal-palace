-- Crystal Palace (client): the Head Admin Dome's DJ booth -- its three screens and the visualizer (r37, r37.1: 0.33.0).
--
-- The owner (2026-12-02): "give the admin dome music booth a realistic looking proffesional dj booth design with 3 working
-- native ui tv also give dj booth audio visualizer that works". The booth (build37_dj.py) hangs three screens on its
-- truss; the layout gives each picture's middle, the way it faces and its size (layout.djBooth.screens):
--   middle  what plays where the player stands: YouTube's title and channel, LIVE / PAUSED / LOADING / OFF AIR, where it
--           is in it, the place, the volume, who set it, what plays next (r37.1), a strip of the visualizer's bars
--   left    the visualizer: 40 bars and their reflection, two rings pulsing on the beat
--   right   what plays in each place of the palace, each one's volume and sound, the place the player stands in marked
-- The visualizer's bars follow the music's own levels when this game's WebUI gives them (page:audioLevels); without them
-- they move with what is known -- playing or not, the volume, a beat -- and lie flat and dim when nothing plays.
--
-- r37.1 (0.33.0): the owner (2026-12-02, after r37): "native ui tv at dj booth is showing blackscreen fix". r37 drew the
-- screens only as Open77 world screens (the picture written into the material of a panel this game makes): where this game
-- cannot draw one -- the screen never live, or live with no picture -- every panel went and the booth's own black panels
-- stayed; and nothing of it reached the server or the player. Now each screen is drawn, first, the way the server's TV rooms
-- draw their televisions on every player's game: Open77.media -- a page (web/dj_screen.html, the three layouts) composited
-- onto the rectangle of a prop the server owns (server/djbooth.lua: one small prop hidden in each screen's back box; their
-- ids come with the music's settings), the picture's side given (`faces`), the rectangle hidden behind what stands in
-- front of its middle. A screen whose anchor never comes in (12 s near the stage) goes to the world screens -- the NativeUI
-- document (ui/dj_*.rml), and its page when the document draws nothing or never goes live; a game with neither draws the
-- world screens at once. Only a screen no way can draw stays black, and then this game says so once on screen and the
-- server's log says why: every screen's way and verdict (live, which way; or why not) goes to the server
-- ("crystal_palace:djbooth:report"). The screens come up anywhere on the dome's floor (45 m from the stage, 14 m up or
-- down; r37: 32 m and 8 m). Logged as "[crystal_palace] dj booth: ..."; /cp_djbooth says the state (and on screen).
--
-- r37.2 (0.34.0): an mp3 / mp4 link plays where a YouTube link did (client/music.lua): the screens name a file by its
-- name (the server's title for it), "a file" until one is known -- in what plays, what is next and each place's row.
--
-- r37.4 (0.36.0): the owner (2026-12-02): "the tv isnt working anymore in dj booth ... keep the performance low keep the
-- res low". The booth is the Sky Studio's, which rises out of the Sky Deck's floor (client/studio.lua). Its three screens
-- are world screens again -- the page (web/dj_screen.html) drawn into a screen panel's own material, as VANTA//OS's
-- consoles are, so the picture is part of the panel and moves with it -- at 640 x 360 and 960 x 540, 8, 12 and 2 frames a
-- second. Each panel rides the studio (CrystalPalace.studioRide: moved with it in the same frame, up and down); none is
-- made while the studio is down. A screen that cannot be drawn live leaves its panel off: the studio model's own still
-- picture shows (r37.3's pictures faced the back glass; they face the room now). The TV rooms' way (Open77.media) stays
-- off: it draws over the frame and swam.
--
-- r37.6 (0.38.0): the owner (2026-12-03): "the tv dont work underneath either fix everything should still work as normal
-- when studio is retracted". Down in its pit the screens show for a player down there with it: the server's anchors went
-- down with it (server/djbooth.lua studioMoved), each world screen's panel is made at its height (panelUp), the distances
-- count from the stage where it is. For anybody else none (the deck closes over it); none while it rides.
local VERSION = "0.38.0"
local L = CrystalPalace and CrystalPalace.layout or {}
local DJ = type(L.djBooth) == "table" and L.djBooth or nil
local PR = type(Open77) == "table" and Open77.props or nil
local SC = type(Open77) == "table" and Open77.screens or nil
local MD = type(Open77) == "table" and Open77.media or nil
local CLK = CrystalPalace and CrystalPalace.clock

local PANEL = "base\\environment\\decoration\\electronics\\devices\\monitor_device\\monitor_device_c_screen_a.mesh"
local PANEL_W, PANEL_H, PANEL_FACE = 1.396, 0.585, 0.099    -- the mesh's screen (local y, z) and its face (local -x)
local KINDS = {
    middle = { doc = "ui/dj_now.rml", model = "dj", kind = "now", fps = 8 },      -- r37.4: low rates (the owner: "keep the
    left = { doc = "ui/dj_viz.rml", model = "viz", kind = "viz", fps = 12 },      -- performance low keep the res low"; the
    right = { doc = "ui/dj_zones.rml", model = "zones", kind = "zones", fps = 2 },  -- pictures 640 x 360 and 960 x 540)
}
local NBARS_NOW, NBARS_VIZ, MAX_ROWS = 32, 40, 9
local TICK_MS, MODEL_MS = 250, 500
local UI_LIVE_MS, UI_PIC_MS = 6000, 5000        -- r37.1: a NativeUI document live this soon, its pictures this soon after
local PAGE_LIVE_MS, PAGE_PIC_MS = 10000, 8000   -- ... a world screen's web page
local MEDIA_WAIT_MS = 12000                      -- r37.1: a media screen whose anchor never comes in this long (near)
local FACES_MS = 3000                            -- r37.1: "behind its panel" this long from the picture's side: no `faces`
local FRONT_Q = 0.004                            -- r37.1: the media rectangle this far in front of the picture's plane
local LEVELS_HOLD_MS = 2000      -- the levels' source must hold this long before the log says it changed
local FALL = 7                   -- a bar falls at most this much (of 100) a frame: the meters' falloff
local NOT_THERE = { prop_not_projected = true, prop_not_streamed = true, placement_unavailable = true, quad_invalid = true,
                    no_surface = true, ["not listed"] = true }

local B = { up = false, screens = {}, stats = { ups = 0, downs = 0, live = 0, pages = 0, failed = 0, frames = 0, errors = 0,
            media = 0, world = 0, reports = 0 }, levels = nil, said = {}, disp = {}, beatPrev = 0, modeWant = nil, modeAt = 0 }

local function log(fmt, ...)
    local ok, line = pcall(string.format, fmt, ...)
    print("[crystal_palace] dj booth: " .. (ok and line or tostring(fmt)))
end
local function once(key, fmt, ...)
    if B.said[key] then return end
    B.said[key] = true
    log(fmt, ...)
end
--- a failure in a loop: the first five are logged, then one line every 100
local function failed(what, err)
    B.stats.errors = B.stats.errors + 1
    if B.stats.errors <= 5 or B.stats.errors % 100 == 0 then
        log("%s failed (%d so far): %s", what, B.stats.errors, tostring(err))
    end
end
local function nowMs() return math.floor(tonumber(GetGameTimer()) or 0) end
local function zeros(n) local t = {} for i = 1, n do t[i] = 0 end return t end
local function music()
    if CrystalPalace and type(CrystalPalace.musicState) == "function" then
        local ok, st = pcall(CrystalPalace.musicState)
        if ok and type(st) == "table" then return st end
    end
    return nil
end
local function cfg(st)
    local d = st and st.wire and type(st.wire.dj) == "table" and st.wire.dj or {}
    return { enabled = d.enabled ~= false, near = tonumber(d.near) or 45.0, far = tonumber(d.far) or 55.0,
             dz = tonumber(d.dz) or 14.0, brightness = tonumber(d.brightness) or 1.25, barsHz = tonumber(d.barsHz) or 15,
             media = d.media ~= false, world = d.world ~= false, anchors = type(d.anchors) == "table" and d.anchors or nil,
             source = d.source == "ui" and "ui" or "page" }
end

--- r37.4: the screens are the Sky Studio's (client/studio.lua); r37.5: none while it moves (the TV rooms' way is bound to
--- the server's props, which go to its new place when it gets there); r37.6: down in its pit, for a player in its pit with
--- it, as up here -- for nobody else. Returns why they are not shown to this player now, or nil.
local function studioAway(p)
    if CrystalPalace.studioState == nil then return nil end
    local st = CrystalPalace.studioState()
    if st == "up" then return nil end
    if st == "down" then
        if CrystalPalace.studioInPit and CrystalPalace.studioInPit(p) then return nil end
        return "the Sky Studio is down in its pit, this player not in it"
    end
    return "the Sky Studio rides (" .. tostring(st) .. ")"
end
--- r37.6: the stage's height now: its place, or down in its pit with the studio
local function stageZ()
    if CrystalPalace.studioState and CrystalPalace.studioState() == "down" and CrystalPalace.studioOffset then
        return DJ.stage.z + (tonumber(CrystalPalace.studioOffset()) or 0.0)
    end
    return DJ.stage.z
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

local function uiApi() return type(Open77) == "table" and type(Open77.ui) == "table" and type(Open77.ui.create) == "function" end
local function webApi()
    if type(Open77) == "table" and type(Open77.webui) == "table" and type(Open77.webui.create) == "function" then return Open77.webui.create end
    if type(WebUI) == "table" and type(WebUI.create) == "function" then return WebUI.create end
    return nil
end
local function mediaApi() return MD and type(MD.bind) == "function" and type(MD.list) == "function" and webApi() ~= nil end
local function worldApi()
    return PR and SC and type(SC.create) == "function" and type(SC.attach) == "function" and type(PR.create) == "function" and
        (uiApi() or webApi() ~= nil)
end
local function apisText()
    return ("media %s, world screens %s, NativeUI %s, WebUI %s"):format(mediaApi() and "yes" or "no", SC and "yes" or "no",
        uiApi() and "yes" or "no", webApi() and "yes" or "no")
end

-- ------------------------------------------------------------------ what the screens say
--- the models as the documents are made with them: Open77 wants an object with every top-level key there at creation
local function initModel(kind)
    if kind == "now" then
        return { badge = "OFF AIR", live = false, wait = false, clock = "--:--", title = "", artist = "", bars = zeros(NBARS_NOW),
                 pct = 0, pos = "0:00", place = "", dur = "--:--", vol = 0, by = "", next = "" }
    elseif kind == "viz" then
        return { state = "OFF AIR", live = false, bars = zeros(NBARS_VIZ), refl = zeros(NBARS_VIZ), ring = 1.0, ring2 = 1.0, foot = "" }
    end
    return { here = "", rows = {}, foot = "" }
end

local function mmss(s)
    s = math.max(0, math.floor((tonumber(s) or 0) + 0.5))
    if s >= 3600 then return ("%d:%02d:%02d"):format(s // 3600, (s % 3600) // 60, s % 60) end
    return ("%d:%02d"):format(s // 60, s % 60)
end
--- the palace's time (UTC, the server's clock), as the NCART boards
local function clockText()
    local secs = nil
    if CLK and type(CLK.nowOrLocal) == "function" then
        local ok, v = pcall(CLK.nowOrLocal)
        if ok and type(v) == "number" and v > 1e9 then secs = v end
    end
    if not secs then return "--:--" end
    local d = math.floor(secs) % 86400
    return ("%02d:%02d"):format(d // 3600, (d % 3600) // 60)
end
local function placeName(st)
    local p = st and st.place or nil
    if not p then return "" end
    local names = st.wire and st.wire.sectorNames or {}
    if p.sector then
        local n = names[p.sector]
        return n and (tostring(p.sector) .. "  " .. tostring(n)) or tostring(p.sector)
    end
    return tostring(p.where or "")
end
local function fxName(st, id)
    local ps = st and st.wire and st.wire.fxPresets or {}
    local p = id and ps[id] or nil
    return p and tostring(p.name or id) or (id and tostring(id) or "")
end

--- the music's state where the player stands: "live", "wait" (loading, paused, starting), "error", "off"
local function stateOf(st)
    local p = st and st.playing or nil
    if not p then return "off", "OFF AIR" end
    local n = st.now
    local fresh = n and (nowMs() - (n.t or 0)) < 6000
    local state = fresh and n.state or (st.pageState or "")
    if state == "playing" and not (fresh and n.quiet) then return "live", "LIVE" end
    if state == "error" then return "error", "CANNOT PLAY" end
    if state == "paused" then return "wait", "PAUSED" end
    if state == "buffering" or state == "unstarted" or (fresh and n.quiet) then return "wait", "LOADING" end
    return "wait", "STARTING"
end

--- r37.1: what plays next where the player stands: the queue's first link, else the playlist's next track, else a loop
local function nextText(p)
    if not p then return "" end
    local q = type(p.queue) == "table" and p.queue[1] or nil
    local qn = tonumber(p.qn) or (type(p.queue) == "table" and #p.queue) or 0
    -- the server's order (server/music.lua advance): a playlist's next track first; past its last track, the queue's next
    -- link, else the playlist's first track again
    if p.list then
        local nxt = (tonumber(p.index) or 0) + 2
        if not p.count or nxt <= p.count then
            return ("UP NEXT: track %d%s%s"):format(nxt, p.count and (" of " .. tostring(p.count)) or "",
                qn > 0 and ("  (then %d queued)"):format(qn) or "")
        end
        if not q then return ("UP NEXT: track 1 of %s"):format(tostring(p.count)) end
    end
    if q then
        local more = qn > 1 and ("  (+%d)"):format(qn - 1) or ""
        return "UP NEXT: " .. (q.title or (q.list and ("playlist " .. tostring(q.list)) or
            (q.url and "a file" or ("YouTube " .. tostring(q.video))))) .. more
    end
    if p.loop then return "ON REPEAT" end
    return ""
end

--- The "now playing" model (the middle screen) from the music's state where the player stands.
local function nowModel(st)
    local p = st and st.playing or nil
    local m = { clock = clockText(), place = placeName(st) }
    local s, badge = stateOf(st)
    m.badge, m.live, m.wait = badge, s == "live", s == "wait"
    if not p then
        m.title, m.artist, m.pos, m.dur, m.pct, m.vol, m.by, m.next = "Nothing playing here", "Staff: the booth's E, or /cp_music",
            "0:00", "--:--", 0, 0, "", ""
        return m
    end
    local n = st.now
    local fresh = n and (nowMs() - (n.t or 0)) < 6000
    local sameV = n and ((p.list and n.list == p.list) or (p.video and n.video == p.video) or (p.url and n.url == p.url))   -- r37.2: a file
    local mine = fresh and sameV
    m.title = (mine and n.title ~= "" and n.title) or p.title or
        (p.list and ("YouTube playlist " .. tostring(p.list)) or (p.url and "a file" or ("YouTube " .. tostring(p.video))))
    m.artist = (mine and n.author ~= "" and n.author) or p.author or (p.list and "playlist" or "")
    if p.list and mine and n.track then
        m.artist = (m.artist ~= "" and (m.artist .. "  |  ") or "") .. "track " .. tostring(n.track) ..
            ((n.count or p.count) and (" of " .. tostring(n.count or p.count)) or "")
    end
    m.vol = math.floor(tonumber(st.volume) or tonumber(p.volume) or 0)
    m.by = p.by and ("set by " .. tostring(p.by)) or ""
    m.next = nextText(p)
    if mine and (n.dur or 0) > 0 then
        local at = (n.at or 0) + (n.state == "playing" and (nowMs() - n.t) / 1000 or 0)
        at = math.min(at, n.dur)
        m.pos, m.dur, m.pct = mmss(at), mmss(n.dur), math.max(0, math.min(100, math.floor(100 * at / n.dur + 0.5)))
    else
        m.pos, m.dur, m.pct = "0:00", "--:--", 0
    end
    return m
end

--- The visualizer's labels (the left screen; its bars come from the bars' loop).
local function vizModel(st)
    local s, badge = stateOf(st)
    local foot = "Nothing playing"
    if st and st.playing then
        local nm = nowModel(st)
        foot = nm.title .. ((nm.artist ~= "" and not nm.artist:find("^Staff")) and ("  --  " .. nm.artist) or "")
    end
    return { state = badge, live = s == "live", foot = foot }
end

--- The zones model (the right screen): the palace, then every floor and sector with music of its own; the row that
--- plays where the player stands is marked (and always on the screen).
local function zonesModel(st)
    local w = st and st.wire or nil
    local rows = {}
    local where = st and st.place and st.place.where or nil
    local fx = w and type(w.fx) == "table" and w.fx or {}
    local function row(name, v, fxId, key)
        local what
        if not v then what = "inherits"
        elseif v.on == false then what = "silence" .. (v.by and ("  --  " .. tostring(v.by)) or "")
        else what = (v.title or (v.list and ("playlist " .. tostring(v.list)) or (v.url and "a file" or ("video " .. tostring(v.video))))) ..
            ((tonumber(v.qn) or 0) > 0 and ("  (+%d queued)"):format(v.qn) or "") .. (v.by and ("  --  " .. tostring(v.by)) or "") end
        rows[#rows + 1] = { name = name, what = what, fx = (st.fxLive and fxId) and fxName(st, fxId) or "",
                            vol = (v and v.on ~= false) and math.floor(tonumber(v.volume) or 0) or 0,
                            on = (v and v.on ~= false) and true or false, mute = (v and v.on == false) and true or false,
                            here = (where ~= nil and where == key) }
    end
    if w then
        row("The whole palace", w.all, fx.all or w.fxDefault, "the palace")
        local bandName = {}
        for _, b in ipairs(w.floors or {}) do bandName[b.id] = b.name end
        local fl = {}
        for id, v in pairs(w.floors_set or {}) do fl[#fl + 1] = { id = id, v = v } end
        table.sort(fl, function(a, b) return tostring(a.id) < tostring(b.id) end)
        for _, f in ipairs(fl) do
            row(tostring(bandName[f.id] or f.id), f.v, (type(fx.floors) == "table" and fx.floors or {})[f.id], "floor " .. tostring(f.id))
        end
        local se = {}
        for id, v in pairs(w.sectors or {}) do se[#se + 1] = { id = id, v = v } end
        table.sort(se, function(a, b) return tostring(a.id) < tostring(b.id) end)
        local names = w.sectorNames or {}
        for _, s in ipairs(se) do
            row(tostring(s.id) .. (names[s.id] and ("  " .. tostring(names[s.id])) or ""), s.v,
                (type(fx.sectors) == "table" and fx.sectors or {})[s.id] or (w.fxSectors or {})[s.id], "sector " .. tostring(s.id))
        end
    end
    if #rows > MAX_ROWS then                             -- the screen holds MAX_ROWS: the player's own row stays on it
        local hereRow = nil
        for i = MAX_ROWS + 1, #rows do if rows[i].here then hereRow = rows[i] end end
        while #rows > MAX_ROWS do table.remove(rows) end
        if hereRow then rows[MAX_ROWS] = hereRow end
    end
    local foot
    if st and st.fxLive then foot = "Sound here: " .. (st.fx and fxName(st, st.fx) or "as it is")
    else foot = "The places' sounds play once Open77 applies page sound effects" end
    return { here = (st and st.place) and ("YOU ARE IN: " .. placeName(st)) or "", rows = rows, foot = foot }
end

-- ------------------------------------------------------------------ the visualizer
local function hash(i) local v = math.sin(i * 12.9898) * 43758.5453 return v - math.floor(v) end

--- the levels' source: "own" (the music's, from the WebUI) or "state"; a change is logged once it has held a while
local function noteMode(mode, detail)
    local t = nowMs()
    if B.levels == nil then B.levels = mode log("levels: %s", detail) return end
    if mode == B.levels then B.modeWant = nil return end
    if B.modeWant ~= mode then B.modeWant, B.modeAt = mode, t return end
    if t - B.modeAt >= LEVELS_HOLD_MS then
        B.levels, B.modeWant = mode, nil
        log("levels: %s", detail)
    end
end

--- n bars 0..100 and the beat 0..1: the music's own levels when this game has them (bands spread over the bars), else
--- from its state (playing or not, the volume, a 120 bpm pulse). Bars fall at most FALL a frame (the meters' look).
local function bars(n, t, st)
    local target = {}
    local beat = 0.0
    local lv = nil
    if CrystalPalace and type(CrystalPalace.musicLevels) == "function" then
        local ok, v = pcall(CrystalPalace.musicLevels)
        if ok and type(v) == "table" and type(v.bands) == "table" and #v.bands > 0 then lv = v end
    end
    if lv then
        noteMode("own", ("the music's own (%d bands from this game's WebUI)"):format(#lv.bands))
        local k = #lv.bands
        for i = 1, n do
            local f = (i - 1) / math.max(1, n - 1) * (k - 1) + 1
            local a = math.floor(f)
            local b = math.min(k, a + 1)
            local v = (tonumber(lv.bands[a]) or 0) * (1 - (f - a)) + (tonumber(lv.bands[b]) or 0) * (f - a)
            target[i] = math.max(3, math.min(100, v * 100))
        end
        beat = math.max(0.0, math.min(1.0, (tonumber(lv.peak) or 0) * 1.4))
    else
        noteMode("state", "from the music's state (this game's WebUI gives no levels: page:audioLevels)")
        local s = stateOf(st)
        local level = 0.0
        if s == "live" then level = 0.55 + 0.45 * math.min(1.0, (tonumber(st.volume) or 50) / 100.0)
        elseif s ~= "off" then level = 0.12 end
        local pulse = math.exp(-((t * 2.0) % 1.0) * 5.0)
        for i = 1, n do
            local f = (i - 1) / math.max(1, n - 1)
            local h1, h2 = hash(i), hash(i + 31)
            local wob = 0.5 + 0.5 * math.sin(t * (1.3 + 2.9 * h1) + h2 * 6.283)
            local wob2 = 0.5 + 0.5 * math.sin(t * (3.1 + 4.7 * h2) + h1 * 6.283)
            local shape = 1.0 - 0.55 * f
            local kick = pulse * (1.0 - f) ^ 2
            target[i] = math.max(3, math.min(100, level * (0.16 + 0.5 * shape * (0.6 * wob + 0.4 * wob2) + 0.45 * kick) * 100))
        end
        beat = pulse * level
    end
    local out = {}
    for i = 1, n do
        local prev = B.disp[i] or 0
        local v = target[i]
        if v < prev - FALL then v = prev - FALL end
        B.disp[i] = v
        out[i] = math.floor(v + 0.5)
    end
    return out, beat
end
--- r37.5: the studio's dancing bars (client/studio.lua) take the same levels: n bars (0..100) at time t (seconds)
function CrystalPalace.djBarsAt(n, t)
    local b = bars(n, t, music())
    return b
end

-- ------------------------------------------------------------------ the reports (the server's log) and the player
local function report(sr, verdict, why)
    B.stats.reports = B.stats.reports + 1
    pcall(TriggerServerEvent, "crystal_palace:djbooth:report", { v = VERSION, screen = sr.name, path = sr.path, src = sr.src,
        verdict = verdict, why = tostring(why or ""):sub(1, 240), apis = apisText() })
end
local function tell(text)
    if type(Open77) == "table" and type(Open77.notify) == "function" then pcall(Open77.notify, text) end
end

-- ------------------------------------------------------------------ r37.1: the media way (Open77.media, the TV rooms')
--- the rectangle of a screen's picture in its anchor's frame (the anchor: { id, x, y, z, yaw }): its middle FRONT_Q in front
--- of the picture's plane, the picture's right as its viewer sees it, up, its size, and the side it faces
local function quadFor(def, a, withFaces)
    local fx, fy = tonumber(def.fx) or 0.0, tonumber(def.fy) or 1.0
    local cx, cy, cz = def.x + fx * FRONT_Q, def.y + fy * FRONT_Q, def.z
    local yaw = math.rad(tonumber(a.yaw) or 0.0)
    local c, s = math.cos(-yaw), math.sin(-yaw)
    local function rot(x, y) return c * x - s * y, s * x + c * y end
    local ox, oy = rot(cx - a.x, cy - a.y)
    local rx, ry = rot(-fy, fx)
    local q = { offset = { x = ox, y = oy, z = cz - a.z }, right = { x = rx, y = ry, z = 0.0 }, up = { x = 0.0, y = 0.0, z = 1.0 },
                width = def.w, height = def.h }
    if withFaces ~= false then
        local ffx, ffy = rot(fx, fy)
        q.faces = { x = ffx, y = ffy, z = 0.0 }
    end
    return q
end

local function pageHandlers(sr, page)
    pcall(page.on, page, "dj:hello", function(m)
        sr.pageReady = true
        pcall(page.send, page, "dj:kind", { kind = sr.kind })
        if sr.last then pcall(page.send, page, "dj:" .. sr.kind, sr.last) end
        log("the %s screen's web page is up (%s, %s)", sr.name, sr.path, type(m) == "table" and tostring(m.ua or "") or "")
    end)
    pcall(page.on, page, "dj:log", function(m) log("the %s screen's page: %s", sr.name, type(m) == "table" and tostring(m.text) or "?") end)
end

--- the media way for a screen: its page (drawn by Open77 onto the anchor's rectangle, never over the view) and the binding
local function mediaMake(sr, anchor)
    local make = webApi()
    local K = KINDS[sr.name]
    local ok, page, why = pcall(make, { entry = "web/dj_screen.html", layer = "hud", width = sr.def.pw, height = sr.def.ph,
                                        fps = K.fps, transparent = false, visible = true, hudSuppressed = true, maxDeviceScale = 1.0 })
    if not ok or not page then return false, "its page: " .. tostring(ok and why or page) end
    B.stats.pages = B.stats.pages + 1
    sr.page, sr.pageReady = page, false
    pageHandlers(sr, page)
    local okB, id, whyB = pcall(MD.bind, { prop = anchor.id, page = page, label = "crystal_palace dj booth " .. sr.name,
                                           quad = quadFor(sr.def, anchor, true) })
    if not okB or not id then
        pcall(function() page:destroy() end)
        sr.page = nil
        return false, ("its binding to anchor #%s: %s"):format(tostring(anchor.id), tostring(okB and whyB or id))
    end
    sr.mediaId, sr.anchor, sr.faces = id, anchor, true
    sr.watchAt, sr.mWaitMs, sr.lastReason, sr.backMs, sr.lastWatch = nowMs(), 0, nil, 0, nil
    B.stats.media = B.stats.media + 1
    log("the %s screen is drawn the TV rooms' way (Open77.media: web/dj_screen.html %dx%d on anchor #%s, %.2f x %.2f m, "
        .. "%d frames a second)", sr.name, sr.def.pw, sr.def.ph, tostring(anchor.id), sr.def.w, sr.def.h, K.fps)
    return true
end
local function mediaDrop(sr)
    if sr.mediaId and MD and type(MD.unbind) == "function" then pcall(MD.unbind, sr.mediaId) end
    if sr.page then pcall(function() sr.page:destroy() end) end
    sr.mediaId, sr.page, sr.pageReady = nil, nil, false
end
local function mediaEntry(id)
    local ok, list = pcall(MD.list)
    if not ok or type(list) ~= "table" then return nil end
    for _, e in ipairs(list) do if type(e) == "table" and tostring(e.id) == tostring(id) then return e end end
    return nil
end

-- ------------------------------------------------------------------ the world screens (r37's way)
local function screenState(id)
    if not SC or type(SC.list) ~= "function" then return nil, "no Open77.screens.list in this game" end
    local ok, list = pcall(SC.list)
    if not ok or type(list) ~= "table" then return nil, "Open77.screens.list: " .. tostring(list) end
    for _, s in ipairs(list) do if type(s) == "table" and tostring(s.id) == tostring(id) then return s end end
    return nil, "not in Open77.screens.list"
end
local function stateText(s, why)
    if not s then return tostring(why) end
    return ("state %s%s, on %s of %s panel part(s), %s picture(s) in"):format(tostring(s.state),
        (s.detail and s.detail ~= "") and (" (" .. tostring(s.detail) .. ")") or "", tostring(s.applied),
        tostring(s.attachments), tostring(s.updates))
end

--- a world screen's web page: web/dj_screen.html in the screen's layout, drawn into the screen's mesh
local function worldPage(sr)
    local make = webApi()
    if not make then return nil, "no WebUI in this game" end
    local ok, page, why = pcall(make, { entry = "web/dj_screen.html", width = sr.w, height = sr.h, fps = KINDS[sr.name].fps,
                                        worldScreen = true, transparent = false, visible = true })
    if not ok or not page then return nil, tostring(ok and why or page) end
    pageHandlers(sr, page)
    B.stats.pages = B.stats.pages + 1
    return page
end

--- the world way for a screen: its NativeUI document (else its page) on a world screen; its panel when it is up
local function worldMake(sr)
    local K = KINDS[sr.name]
    sr.docWhy = nil
    -- r37.4: the page first (VANTA//OS's way, which draws on the owner's game); the NativeUI document only when asked
    if uiApi() and cfg(music()).source == "ui" then
        local ok, d, why = pcall(Open77.ui.create, { document = K.doc, visible = true, worldScreen = { width = sr.w, height = sr.h },
                                                     models = { [K.model] = initModel(K.kind) } })
        if ok and d then sr.doc, sr.src = d, "ui" else sr.docWhy = tostring(ok and why or d) end
    end
    local opts = { width = sr.w, height = sr.h, brightness = cfg(music()).brightness, audio = false }
    if sr.doc then
        opts.ui = sr.doc
        local ok, id, why = pcall(SC.create, opts)
        if ok and id then sr.id = id
        else
            -- r37.1: a world screen that refuses a NativeUI source: the page instead
            sr.docWhy = "its world screen refused it: " .. tostring(ok and why or id)
            pcall(function() sr.doc:hide() end)
            sr.doc, sr.src, opts.ui = nil, nil, nil
        end
    end
    if not sr.id then
        local page, why = worldPage(sr)
        if not page then return false, ("its NativeUI document: %s; its page: %s"):format(tostring(sr.docWhy or "no NativeUI"), tostring(why)) end
        sr.page, sr.src = page, "page"
        opts.page = page
        local ok, id, whyS = pcall(SC.create, opts)
        if not ok or not id then return false, "its world screen: " .. tostring(ok and whyS or id) end
        sr.id = id
    end
    B.stats.world = B.stats.world + 1
    log("the %s screen is made as a world screen (%dx%d, %s%s)", sr.name, sr.w, sr.h, sr.src == "ui" and ("NativeUI " .. K.doc) or "a web page",
        sr.docWhy and (" -- the NativeUI document: " .. sr.docWhy) or "")
    return true
end

--- the screen's panel: the monitor screen mesh scaled to the picture, its face on the picture's middle
local function panelUp(sr)
    local s = sr.def
    local fx, fy = (tonumber(s.fx) or 0) + 0.0, (tonumber(s.fy) or 1) + 0.0
    local yaw = math.deg(math.atan(-fy, -fx))
    local px, py = s.x - fx * PANEL_FACE, s.y - fy * PANEL_FACE
    -- r37.4: the screens are the Sky Studio's: where it is now (up, rising, sinking), and moved with it every frame after
    local off = (CrystalPalace.studioOffset and CrystalPalace.studioOffset()) or 0.0
    local ok, id, why = pcall(PR.create, { model = PANEL, position = { x = px, y = py, z = s.z + off }, yaw = yaw,
                                           scale = { x = 1.0, y = s.w / PANEL_W, z = s.h / PANEL_H }, collision = false })
    if not ok or not id then return false, "its panel: " .. tostring(ok and why or id) end
    sr.prop = id
    if CrystalPalace.studioRide then CrystalPalace.studioRide(id, { x = px, y = py, z = s.z }, yaw, "dj screen " .. sr.name) end
    local okA, done, whyA = pcall(SC.attach, sr.id, { localProp = id })
    if not okA or done == false then
        pcall(PR.remove, id)
        sr.prop = nil
        return false, "attach: " .. tostring(okA and whyA or done)
    end
    sr.watchAt, sr.liveAt, sr.u0, sr.blankMs, sr.waitMs, sr.lastWatch, sr.chunksAt = nowMs(), nil, nil, 0, 0, nil, nowMs() + 3000
    return true
end

local function panelDown(sr)
    if sr.prop then
        if CrystalPalace.studioUnride then CrystalPalace.studioUnride(sr.prop) end
        pcall(SC.detach, sr.id, { localProp = sr.prop })
        pcall(PR.remove, sr.prop)
        sr.prop = nil
    end
end
local function worldDrop(sr)
    panelDown(sr)
    if sr.id and SC then pcall(SC.destroy, sr.id) end
    if sr.doc then pcall(function() sr.doc:hide() end) end
    if sr.page then pcall(function() sr.page:destroy() end) end
    sr.id, sr.doc, sr.page, sr.src, sr.pageReady = nil, nil, nil, nil, false
end

-- ------------------------------------------------------------------ a screen: which way, its verdict
local function push(sr, model)
    sr.last = model
    if sr.src == "ui" and sr.doc then
        local ok, err = pcall(function() return sr.doc:merge(sr.model, model) end)
        if not ok then failed("the " .. sr.name .. " screen's model", err) end
    elseif sr.page and sr.pageReady then
        pcall(sr.page.send, sr.page, "dj:" .. sr.kind, model)
    end
end
--- the bars (and the rings): one merge a frame for a document, one message for a page
local function pushBars(sr, fields)
    if sr.src == "ui" and sr.doc then
        local ok, err = pcall(function() return sr.doc:merge(sr.model, fields) end)
        if not ok then failed("the " .. sr.name .. " screen's bars", err) end
    elseif sr.page and sr.pageReady then
        pcall(sr.page.send, sr.page, "dj:bars", { bars = fields.bars, refl = fields.refl })
        if fields.ring then pcall(sr.page.send, sr.page, "dj:viz", { ring = fields.ring, ring2 = fields.ring2 }) end
    end
end

local goWorld
--- no way draws this screen on this game: black, said once on screen, the server told
local function giveUp(sr, why)
    sr.verdict, sr.why = "failed", why
    B.stats.failed = B.stats.failed + 1
    log("the %s screen cannot be drawn live on this game (%s): its picture in the studio's model shows (until the resource "
        .. "restarts)", sr.name, why)
    if sr.path == "media" then mediaDrop(sr) else worldDrop(sr) end
    report(sr, "failed", why)
    if not B.toldPlayer then
        B.toldPlayer = true
        tell(("DJ booth: the %s screen shows its still picture (live: %s). Type /cp_djbooth for its state."):format(sr.name,
            tostring(why):sub(1, 90)))
    end
end
local function liveNow(sr, how)
    sr.verdict, sr.why = "live", how
    B.stats.live = B.stats.live + 1
    log("the %s screen is live: %s", sr.name, how)
    report(sr, "live", how)
end

--- the media way failed for this screen: the world screens (when this game has them), else black
goWorld = function(sr, why)
    report(sr, "fallback", why)                          -- (said as the way it leaves)
    mediaDrop(sr)
    sr.path, sr.verdict = "world", nil
    if not (cfg(music()).world and worldApi()) then return giveUp(sr, why .. "; no world screens in this game") end
    log("the %s screen: %s -- the world screens instead", sr.name, why)
    local ok, whyW = worldMake(sr)
    if not ok then return giveUp(sr, why .. "; and as a world screen: " .. tostring(whyW)) end
    if B.up then
        if sr.src == "ui" and sr.doc then pcall(function() sr.doc:show() end) end
        local okP, whyP = panelUp(sr)
        if not okP then giveUp(sr, "its panel could not go up: " .. tostring(whyP)) end
    end
end

--- a screen record: { name, kind, model, w, h, def, path ("media" / "world"), ... }; the way: media when this game has it
--- and the server made the screen's anchor, else the world screens
local function makeScreen(s, c)
    local K = KINDS[s.name]
    if not K then return nil, "no such screen: " .. tostring(s.name) end
    local sr = { name = s.name, kind = K.kind, model = K.model, w = s.pw, h = s.ph, def = s }
    local anchor = c.anchors and c.anchors[s.name]
    if c.media and mediaApi() and type(anchor) == "table" and anchor.id then
        sr.path = "media"
        local ok, why = mediaMake(sr, anchor)
        if ok then return sr end
        log("the %s screen cannot be drawn the TV rooms' way: %s", s.name, why)
        report(sr, "fallback", why)
        sr.mediaWhy = why
    elseif c.media and not mediaApi() then
        once("nomedia", "no Open77.media in this game (the TV rooms' screens): the booth's screens are world screens (%s)", apisText())
    elseif c.media and type(anchor) ~= "table" then
        once("noanchor:" .. s.name, "the server sent no anchor for the %s screen (an older server, or its props refused): a world screen",
            s.name)
    end
    sr.path = "world"
    if not (c.world and worldApi()) then
        return nil, ("%s; no world screens in this game (%s)"):format(sr.mediaWhy or "no media way", apisText())
    end
    local ok, why = worldMake(sr)
    if not ok then return nil, why end
    return sr
end

--- every tick while the screens are up: is the picture there?
local function watchMedia(sr, now, dt)
    local e = mediaEntry(sr.mediaId)
    local reason = e and tostring(e.reason or "") or "not listed"
    if e and e.drawn then
        sr.mWaitMs, sr.backMs = 0, 0
        if sr.verdict ~= "live" then
            liveNow(sr, ("drawn the TV rooms' way on anchor #%s, %.0f m away (%d ms after it went up%s)"):format(tostring(sr.anchor.id),
                tonumber(e.distance) or -1, now - (sr.watchAt or now), sr.faces and "" or ", drawn from both sides"))
        end
        sr.lastReason = "drawn"
        return
    end
    if reason ~= sr.lastReason then
        sr.lastReason = reason
        sr.reasons = (sr.reasons or 0) + 1
        if sr.reasons <= 6 then log("the %s screen is not drawn just now: %s", sr.name, reason) end
    end
    if NOT_THERE[reason] then
        sr.mWaitMs = (sr.mWaitMs or 0) + dt
        if sr.mWaitMs >= MEDIA_WAIT_MS and sr.verdict ~= "live" then
            goWorld(sr, ("its anchor #%s never came in (%s for %d s)"):format(tostring(sr.anchor.id), reason, MEDIA_WAIT_MS // 1000))
        end
        return
    end
    sr.mWaitMs = 0
    -- r37.1: "behind its panel" while the player stands on the picture's side: the side given is wrong here -- drawn from
    -- both sides instead (once)
    if reason == "behind_panel" and sr.faces then
        local p = myPos()
        local d = sr.def
        local front = p and ((p.x - d.x) * (tonumber(d.fx) or 0) + (p.y - d.y) * (tonumber(d.fy) or 1)) > 0.5
        sr.backMs = front and ((sr.backMs or 0) + dt) or 0
        if sr.backMs >= FACES_MS then
            local fn = type(MD.update) == "function" and MD.update or nil
            local ok, done, why = false, nil, nil
            if fn then ok, done, why = pcall(fn, sr.mediaId, { quad = quadFor(d, sr.anchor, false) }) end
            sr.faces, sr.backMs = false, 0
            log("the %s screen says the player is behind it while they stand in front of it: drawn from both sides now%s", sr.name,
                (ok and done ~= false) and "" or (" -- " .. (fn and ("the update was refused: " .. tostring(ok and why or done)) or
                "this game cannot update a binding: as it is")))
            report(sr, "faces", "behind_panel from the picture's side: the side dropped")
        end
    else
        sr.backMs = 0
    end
end

local function chunksNote(sr)
    if type(SC.chunks) ~= "function" or not sr.prop then return end
    local ok, list, why = pcall(SC.chunks, { localProp = sr.prop })
    if ok and type(list) == "table" then
        local n, scr = 0, 0
        for _, c in ipairs(list) do n = n + 1 if c.screen then scr = scr + 1 end end
        log("the %s screen's panel: %d mesh chunk(s), %d with a screen material", sr.name, n, scr)
    else
        log("the %s screen's panel: its mesh chunks not told (%s)", sr.name, tostring(ok and why or list))
    end
end

local function worldToPage(sr, s, why)
    if sr.src ~= "ui" or sr.triedPage then return false end
    sr.triedPage = true
    local page, pwhy = worldPage(sr)
    local okS, done, swhy = false, false, nil
    if page then okS, done, swhy = pcall(SC.setSource, sr.id, { page = page }) end
    if page and okS and done ~= false then
        log("the %s screen's NativeUI document %s (%s): the same as a web page instead", sr.name, why, stateText(s))
        pcall(function() sr.doc:hide() end)
        sr.page, sr.src, sr.liveAt, sr.u0, sr.blankMs, sr.waitMs, sr.watchAt = page, "page", nil, nil, 0, 0, nowMs()
        report(sr, "fallback", "its NativeUI document " .. why)
        return true
    end
    if page then pcall(function() page:destroy() end) end
    log("the %s screen's web page could not take over: %s", sr.name, tostring(page and (okS and swhy or done) or pwhy))
    return false
end

local function watchWorld(sr, now, dt)
    if not sr.prop then return end
    local s, why = screenState(sr.id)
    if not s then
        if not (SC and type(SC.list) == "function") then giveUp(sr, "cannot be watched (" .. tostring(why) .. ")") end
        return
    end
    local up = tonumber(s.updates) or 0
    if s.state == "live" then
        if not sr.liveAt then sr.liveAt, sr.u0 = now, up end
        if up - sr.u0 >= 3 then
            liveNow(sr, ("its %s draws on its world screen %d ms after its panel went up (%s)"):format(
                sr.src == "ui" and "NativeUI document" or "web page", now - sr.watchAt, stateText(s)))
            return
        end
        sr.blankMs = sr.blankMs + dt
        if sr.blankMs >= (sr.src == "page" and PAGE_PIC_MS or UI_PIC_MS) then
            if not worldToPage(sr, s, ("draws nothing in %d s"):format(UI_PIC_MS // 1000)) then
                giveUp(sr, ("its world screen is live but its %s draws nothing (%s)"):format(sr.src == "ui" and "document" or "page", stateText(s)))
            end
        end
    else
        sr.waitMs = sr.waitMs + dt
        if sr.waitMs >= (sr.src == "page" and PAGE_LIVE_MS or UI_LIVE_MS) then
            -- r37.1: a NativeUI source never live (r37 gave up here at once): its page first
            if not worldToPage(sr, s, ("is never live in %d s"):format(UI_LIVE_MS // 1000)) then
                giveUp(sr, ("its world screen was never live in %d s (%s)"):format((sr.src == "page" and PAGE_LIVE_MS or UI_LIVE_MS) // 1000,
                    stateText(s)))
            end
        end
    end
end

local function watch(sr)
    if sr.verdict == "failed" then return end
    local now = nowMs()
    local dt = sr.lastWatch and math.min(now - sr.lastWatch, 2000) or 0
    sr.lastWatch = now
    if sr.path == "media" then
        if sr.verdict ~= "live" or sr.lastReason ~= "drawn" then watchMedia(sr, now, dt) end
    else
        if sr.chunksAt and sr.prop and now >= sr.chunksAt then sr.chunksAt = nil chunksNote(sr) end
        if sr.verdict ~= "live" then watchWorld(sr, now, dt) end
    end
end

local function bringUp(d, c)
    if not mediaApi() and not worldApi() then
        once("noapi", "no Open77.media and no Open77.screens in this game: the booth's screens stay black (%s)", apisText())
        if not B.toldNoApi then
            B.toldNoApi = true
            tell("DJ booth: this game cannot draw the booth's screens (no Open77 screens in it).")
            pcall(TriggerServerEvent, "crystal_palace:djbooth:report", { v = VERSION, screen = "all", path = "none", verdict = "failed",
                why = "no Open77.media and no Open77.screens", apis = apisText() })
        end
        return
    end
    B.up = true
    B.stats.ups = B.stats.ups + 1
    local n = 0
    for _, s in ipairs(DJ.screens or {}) do
        local sr = B.screens[s.name]
        if not sr and not B.said["fail:" .. tostring(s.name)] then
            local made, why = makeScreen(s, c)
            if made then B.screens[s.name] = made sr = made
            else
                once("fail:" .. tostring(s.name), "the %s screen could not be made: %s", tostring(s.name), tostring(why))
                B.screens[s.name] = { name = s.name, kind = (KINDS[s.name] or {}).kind, def = s, path = "none" }
                giveUp(B.screens[s.name], tostring(why))
            end
        end
        if sr and sr.verdict ~= "failed" then
            if sr.path == "media" then
                if sr.page then pcall(function() sr.page:show() end) end
                n = n + 1
            else
                if sr.src == "ui" and sr.doc then pcall(function() sr.doc:show() end) end
                if sr.src == "page" and sr.page then pcall(function() sr.page:show() end) end
                local ok, why = panelUp(sr)
                if ok then n = n + 1 else giveUp(sr, "its panel could not go up: " .. tostring(why)) end
            end
        end
    end
    local st = CrystalPalace.studioState and CrystalPalace.studioState() or nil
    log("the booth's screens are up: %d screen(s), %.0f m from the stage%s", n, d,
        st == "down" and " (the Sky Studio down in its pit, this player in it)" or "")
end

local function takeDown(why)
    B.up = false
    B.stats.downs = B.stats.downs + 1
    for _, sr in pairs(B.screens) do
        if sr.path == "world" then
            panelDown(sr)
            if sr.doc then pcall(function() sr.doc:hide() end) end
        end
        if sr.page then pcall(function() sr.page:hide() end) end      -- (a hidden page's compositor stops)
        sr.lastWatch, sr.mWaitMs = nil, 0
    end
    log("the booth's screens are down (%s)", why)
end

-- ------------------------------------------------------------------ the loops
CreateThread(function()
    if not DJ or type(DJ.screens) ~= "table" or type(DJ.stage) ~= "table" then
        log("%s: no DJ booth in this build's layout", VERSION)
        return
    end
    log("%s: %d screens on the booth's truss at %.1f %.1f %.1f; they come up within the music's settings' distance, the TV "
        .. "rooms' way (Open77.media) when this game and the server can, else as world screens (%s)", VERSION, #DJ.screens,
        DJ.stage.x, DJ.stage.y, DJ.stage.z, apisText())
    Wait(3000)
    local lastModel = 0
    while true do
        local st = music()
        local c = cfg(st)
        local p = myPos()
        if p then
            local d = math.sqrt((p.x - DJ.stage.x) ^ 2 + (p.y - DJ.stage.y) ^ 2)
            local sz = stageZ()
            local inRange = math.abs(p.z - sz) <= c.dz
            local away = studioAway(p)
            -- r37.1: the anchors come with the music's settings: wait for them a little before choosing the world way
            local ready = c.anchors ~= nil or not c.media or not mediaApi() or (B.waitAnchorsFrom and nowMs() - B.waitAnchorsFrom > 4000)
            if c.enabled and not c.media and not c.world then
                -- the server's settings: nothing drawn over the booth's screens -- their pictures are the Sky Studio
                -- model's own, stuck to its frame (r37.4's default is the world screens: live, and moving with it)
                if inRange and d <= c.near then
                    once("off", "the booth's screens: nothing drawn over them (the server's settings: media and world off) -- "
                        .. "their pictures are the studio model's own, %.0f m from the stage", d)
                end
                if B.up then takeDown("media and world switched off in the settings") end
            elseif B.up and away then
                takeDown(away)
            elseif c.enabled and not B.up and inRange and d <= c.near and not away then
                B.waitAnchorsFrom = B.waitAnchorsFrom or nowMs()
                if ready then bringUp(d, c) end
            elseif B.up and (not c.enabled or not inRange or d > c.far) then
                takeDown(not c.enabled and "switched off in the settings" or ("%.0f m from the stage, %.0f m above or below"):format(
                    d, math.abs(p.z - sz)))
            end
        end
        if B.up then
            for _, sr in pairs(B.screens) do
                local ok, err = pcall(watch, sr)
                if not ok then failed("watching the " .. tostring(sr.name) .. " screen", err) end
            end
            local t = nowMs()
            if t - lastModel >= MODEL_MS then
                lastModel = t
                local ok, err = pcall(function()
                    if B.screens.middle then push(B.screens.middle, nowModel(st)) end
                    if B.screens.left then push(B.screens.left, vizModel(st)) end
                    if B.screens.right then push(B.screens.right, zonesModel(st)) end
                end)
                if not ok then failed("the screens' models", err) end
            end
        end
        Wait(TICK_MS)
    end
end)

-- the bars: barsHz while the screens are up (the documents re-draw every frame anyway; this sets 32 + 80 numbers)
CreateThread(function()
    if not DJ or type(DJ.screens) ~= "table" then return end
    Wait(3500)
    local t0 = nowMs()
    while true do
        local st = music()
        local hz = math.max(4, math.min(30, cfg(st).barsHz))
        if B.up then
            local t = (nowMs() - t0) / 1000.0
            local ok, err = pcall(function()
                local b, beat = bars(NBARS_VIZ, t, st)
                local ring2 = 1.0 + 0.06 * B.beatPrev               -- the inner ring follows a frame late
                B.beatPrev = beat
                local left = B.screens.left
                if left and left.verdict ~= "failed" then
                    local refl = {}
                    for i = 1, #b do refl[i] = math.floor(b[i] * 0.6) end
                    pushBars(left, { bars = b, refl = refl, ring = 1.0 + 0.10 * beat, ring2 = ring2 })
                end
                local mid = B.screens.middle
                if mid and mid.verdict ~= "failed" then
                    local m = {}
                    for i = 1, NBARS_NOW do m[i] = b[math.floor((i - 1) * (#b - 1) / (NBARS_NOW - 1)) + 1] end
                    pushBars(mid, { bars = m })
                end
                B.stats.frames = B.stats.frames + 1
            end)
            if not ok then failed("the bars", err) end
        end
        Wait(math.floor(1000 / hz))
    end
end)

local function describe()
    local parts = {}
    for name, sr in pairs(B.screens) do
        local way = sr.path == "media" and ("media #" .. tostring(sr.anchor and sr.anchor.id)) or
            (sr.path == "world" and ("world " .. tostring(sr.src)) or tostring(sr.path))
        parts[#parts + 1] = ("%s %s/%s%s"):format(name, way, tostring(sr.verdict or "watching"),
            sr.path == "world" and (", panel " .. (sr.prop and "up" or "down")) or
            (sr.path == "media" and sr.lastReason and sr.verdict ~= "live" and (", " .. sr.lastReason) or ""))
    end
    table.sort(parts)
    return ("%s: %s; %s; levels %s; %d bar frame(s), up %d, down %d, live %d, media %d, world %d, web page(s) %d, failed %d, "
        .. "reports %d, errors %d"):format(VERSION, B.up and "up" or "down", #parts > 0 and table.concat(parts, "; ") or "no screens made",
        tostring(B.levels), B.stats.frames, B.stats.ups, B.stats.downs, B.stats.live, B.stats.media, B.stats.world, B.stats.pages,
        B.stats.failed, B.stats.reports, B.stats.errors)
end
B.describe = describe

-- a line a minute while the screens are up
CreateThread(function()
    if not DJ then return end
    while true do
        Wait(60000)
        if B.up then log("%s", describe()) end
    end
end)

RegisterCommand("cp_djbooth", function()
    local text = describe()
    log("%s", text)
    tell("DJ booth " .. text:sub(1, 230))
end, false)

AddEventHandler("onClientResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    for _, sr in pairs(B.screens) do
        if sr.path == "media" then mediaDrop(sr) else panelDown(sr) if sr.id and SC then pcall(SC.destroy, sr.id) end end
    end
end)

CrystalPalace = CrystalPalace or {}
CrystalPalace.djbooth = B
