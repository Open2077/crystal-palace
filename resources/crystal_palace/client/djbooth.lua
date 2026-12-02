-- Crystal Palace (client): the Head Admin Dome's DJ booth -- its three screens and the visualizer (r37, 0.32.0).
--
-- The owner (2026-12-02): "give the admin dome music booth a realistic looking proffesional dj booth design with 3 working
-- native ui tv also give dj booth audio visualizer that works". The booth (build37_dj.py) hangs three screens on its
-- truss; the layout gives each picture's middle, the way it faces and its size (layout.djBooth.screens). When the player
-- comes within `near` of the stage (config djBooth, sent with the music's settings) this game puts a screen panel (the
-- game's monitor screen mesh -- the NCART boards' -- a local prop scaled to the picture) in each bezel and draws a NativeUI
-- document on it (Open77.screens):
--   middle  ui/dj_now.rml    what plays where the player stands: YouTube's title and channel (the player's own page, or
--                            the server's when a staff member's game told it), LIVE / PAUSED / LOADING / OFF AIR, where it
--                            is in it, the place, the volume, who set it, and a strip of the visualizer's bars
--   left    ui/dj_viz.rml    the visualizer: 40 bars and their reflection, two rings pulsing on the beat
--   right   ui/dj_zones.rml  what plays in each place of the palace (the palace, every floor and sector with its own),
--                            each one's volume and sound (equalizer preset), the place the player stands in marked
-- The visualizer's bars follow the music's own levels when this game's WebUI gives them (page:audioLevels); without
-- them they move with what is known -- playing or not, the volume, a beat -- and lie flat and dim when nothing plays.
-- Which, is logged ("levels: the music's own" / "from the music's state"). A NativeUI document that draws nothing on this
-- game is swapped for the same screen as a web page (web/dj_screen.html); a screen never live gives its panel back (the
-- booth's own black panel stays). Beyond `far` every panel goes, the documents hide and a fallback page's compositor
-- stops. Logged as "[crystal_palace] dj booth: ..."; /cp_djbooth says the state.
local VERSION = "0.32.0"
local L = CrystalPalace and CrystalPalace.layout or {}
local DJ = type(L.djBooth) == "table" and L.djBooth or nil
local PR = type(Open77) == "table" and Open77.props or nil
local SC = type(Open77) == "table" and Open77.screens or nil
local CLK = CrystalPalace and CrystalPalace.clock

local PANEL = "base\\environment\\decoration\\electronics\\devices\\monitor_device\\monitor_device_c_screen_a.mesh"
local PANEL_W, PANEL_H, PANEL_FACE = 1.396, 0.585, 0.099    -- the mesh's screen (local y, z) and its face (local -x)
local KINDS = {
    middle = { doc = "ui/dj_now.rml", model = "dj", kind = "now" },
    left = { doc = "ui/dj_viz.rml", model = "viz", kind = "viz" },
    right = { doc = "ui/dj_zones.rml", model = "zones", kind = "zones" },
}
local NBARS_NOW, NBARS_VIZ, MAX_ROWS = 32, 40, 9
local TICK_MS, MODEL_MS = 250, 500
local SRC_WAIT_MS, LIVE_WAIT_MS = 5000, 15000
local LEVELS_HOLD_MS = 2000      -- the levels' source must hold this long before the log says it changed
local FALL = 7                   -- a bar falls at most this much (of 100) a frame: the meters' falloff

local B = { up = false, screens = {}, stats = { ups = 0, downs = 0, live = 0, pages = 0, failed = 0, frames = 0, errors = 0 },
            levels = nil, said = {}, disp = {}, beatPrev = 0, modeWant = nil, modeAt = 0 }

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
    return { enabled = d.enabled ~= false, near = tonumber(d.near) or 32.0, far = tonumber(d.far) or 38.0,
             dz = tonumber(d.dz) or 8.0, brightness = tonumber(d.brightness) or 1.25, barsHz = tonumber(d.barsHz) or 15 }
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

-- ------------------------------------------------------------------ what the screens say
--- the models as the documents are made with them: Open77 wants an object with every top-level key there at creation
local function initModel(kind)
    if kind == "now" then
        return { badge = "OFF AIR", live = false, wait = false, clock = "--:--", title = "", artist = "", bars = zeros(NBARS_NOW),
                 pct = 0, pos = "0:00", place = "", dur = "--:--", vol = 0, by = "" }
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

--- The "now playing" model (the middle screen) from the music's state where the player stands.
local function nowModel(st)
    local p = st and st.playing or nil
    local m = { clock = clockText(), place = placeName(st) }
    local s, badge = stateOf(st)
    m.badge, m.live, m.wait = badge, s == "live", s == "wait"
    if not p then
        m.title, m.artist, m.pos, m.dur, m.pct, m.vol, m.by = "Nothing playing here", "Staff: the booth's E, or /cp_music",
            "0:00", "--:--", 0, 0, ""
        return m
    end
    local n = st.now
    local fresh = n and (nowMs() - (n.t or 0)) < 6000
    local sameV = n and ((p.list and n.list == p.list) or (p.video and n.video == p.video))
    local mine = fresh and sameV
    m.title = (mine and n.title ~= "" and n.title) or p.title or
        (p.list and ("YouTube playlist " .. tostring(p.list)) or ("YouTube " .. tostring(p.video)))
    m.artist = (mine and n.author ~= "" and n.author) or p.author or (p.list and "playlist" or "")
    if p.list and mine and n.track then m.artist = (m.artist ~= "" and (m.artist .. "  |  ") or "") .. "track " .. tostring(n.track) end
    m.vol = math.floor(tonumber(st.volume) or tonumber(p.volume) or 0)
    m.by = p.by and ("set by " .. tostring(p.by)) or ""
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
        else what = (v.title or (v.list and ("playlist " .. tostring(v.list)) or ("video " .. tostring(v.video)))) ..
            (v.by and ("  --  " .. tostring(v.by)) or "") end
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

-- ------------------------------------------------------------------ the screens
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

--- a web page for the screen (its NativeUI document draws nothing here): web/dj_screen.html in the screen's layout
local function makePage(sr)
    local make = webApi()
    if not make then return nil, "no WebUI in this game" end
    local ok, page, why = pcall(make, { entry = "web/dj_screen.html", width = sr.w, height = sr.h, fps = 15, worldScreen = true,
                                        transparent = false, visible = true })
    if not ok or not page then return nil, tostring(ok and why or page) end
    pcall(page.on, page, "dj:hello", function(m)
        sr.pageReady = true
        pcall(page.send, page, "dj:kind", { kind = sr.kind })
        if sr.last then pcall(page.send, page, "dj:" .. sr.kind, sr.last) end
        log("the %s screen's web page is up (%s)", sr.name, type(m) == "table" and tostring(m.ua or "") or "")
    end)
    pcall(page.on, page, "dj:log", function(m) log("the %s screen's page: %s", sr.name, type(m) == "table" and tostring(m.text) or "?") end)
    B.stats.pages = B.stats.pages + 1
    return page
end

--- a screen record: { name, kind, model, w, h, def, doc | page, src ("ui" / "page"), id, prop, verdict }
local function makeScreen(s)
    local K = KINDS[s.name]
    if not K then return nil, "no such screen: " .. tostring(s.name) end
    local sr = { name = s.name, kind = K.kind, model = K.model, w = s.pw, h = s.ph, def = s }
    if uiApi() then
        local ok, d, why = pcall(Open77.ui.create, { document = K.doc, visible = true, worldScreen = { width = s.pw, height = s.ph },
                                                     models = { [K.model] = initModel(K.kind) } })
        if ok and d then sr.doc, sr.src = d, "ui" else sr.docWhy = tostring(ok and why or d) end
    end
    if not sr.doc then
        local page, why = makePage(sr)
        if not page then return nil, ("its NativeUI document: %s; its page: %s"):format(tostring(sr.docWhy), tostring(why)) end
        sr.page, sr.src = page, "page"
    end
    local opts = { width = s.pw, height = s.ph, brightness = cfg(music()).brightness, audio = false }
    if sr.src == "ui" then opts.ui = sr.doc else opts.page = sr.page end
    local ok, id, why = pcall(SC.create, opts)
    if not ok or not id then return nil, "its screen: " .. tostring(ok and why or id) end
    sr.id = id
    log("the %s screen is made (%dx%d, %s%s)", s.name, s.pw, s.ph, sr.src == "ui" and ("NativeUI " .. K.doc) or "a web page",
        sr.docWhy and (" -- the NativeUI document: " .. sr.docWhy) or "")
    return sr
end

--- the screen's panel: the monitor screen mesh scaled to the picture, its face on the picture's middle
local function panelUp(sr)
    local s = sr.def
    local fx, fy = (tonumber(s.fx) or 0) + 0.0, (tonumber(s.fy) or 1) + 0.0
    local yaw = math.deg(math.atan(-fy, -fx))
    local px, py = s.x - fx * PANEL_FACE, s.y - fy * PANEL_FACE
    local ok, id, why = pcall(PR.create, { model = PANEL, position = { x = px, y = py, z = s.z }, yaw = yaw,
                                           scale = { x = 1.0, y = s.w / PANEL_W, z = s.h / PANEL_H }, collision = false })
    if not ok or not id then return false, "its panel: " .. tostring(ok and why or id) end
    sr.prop = id
    local okA, done, whyA = pcall(SC.attach, sr.id, { localProp = id })
    if not okA or done == false then
        pcall(PR.remove, id)
        sr.prop = nil
        return false, "attach: " .. tostring(okA and whyA or done)
    end
    sr.watchAt, sr.liveAt, sr.u0, sr.blankMs, sr.waitMs, sr.lastWatch = nowMs(), nil, nil, 0, 0, nil
    return true
end

local function panelDown(sr)
    if sr.prop then
        pcall(SC.detach, sr.id, { localProp = sr.prop })
        pcall(PR.remove, sr.prop)
        sr.prop = nil
    end
end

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

local function giveUp(sr, why)
    sr.verdict = "failed"
    B.stats.failed = B.stats.failed + 1
    log("the %s screen %s: its panel goes, the booth's own black panel stays (until the resource restarts)", sr.name, why)
    panelDown(sr)
    if sr.doc then pcall(function() sr.doc:hide() end) end
    if sr.page then pcall(function() sr.page:hide() end) end
end

--- every tick while its panel is up: is the picture there? (as client/ncart_fx.lua's boards)
local function watch(sr)
    if sr.verdict or not sr.prop then return end
    local now = nowMs()
    local dt = sr.lastWatch and math.min(now - sr.lastWatch, 2000) or 0
    sr.lastWatch = now
    local s, why = screenState(sr.id)
    if not s then
        if not (SC and type(SC.list) == "function") then giveUp(sr, "cannot be watched (" .. tostring(why) .. ")") end
        return
    end
    local up = tonumber(s.updates) or 0
    if s.state == "live" then
        if not sr.liveAt then sr.liveAt, sr.u0 = now, up end
        if up - sr.u0 >= 3 then
            sr.verdict = "live"
            B.stats.live = B.stats.live + 1
            log("the %s screen is live: its %s draws on it %d ms after its panel went up (%s)", sr.name,
                sr.src == "ui" and "NativeUI document" or "web page", now - sr.watchAt, stateText(s))
            return
        end
        sr.blankMs = sr.blankMs + dt
        if sr.blankMs >= SRC_WAIT_MS + (sr.src == "page" and 3000 or 0) then
            if sr.src == "ui" and not sr.triedPage then
                sr.triedPage = true
                local page, pwhy = makePage(sr)
                local okS, done, swhy = false, false, nil
                if page then okS, done, swhy = pcall(SC.setSource, sr.id, { page = page }) end
                if page and okS and done ~= false then
                    log("the %s screen's NativeUI document draws nothing here in %d s (%s): the same as a web page instead",
                        sr.name, SRC_WAIT_MS // 1000, stateText(s))
                    pcall(function() sr.doc:hide() end)
                    sr.page, sr.src, sr.liveAt, sr.u0, sr.blankMs = page, "page", nil, nil, 0
                else
                    giveUp(sr, ("draws nothing (%s) and its web page could not take over: %s"):format(stateText(s),
                        tostring(page and (okS and swhy or done) or pwhy)))
                end
            else
                giveUp(sr, ("draws nothing (%s)"):format(stateText(s)))
            end
        end
    else
        sr.waitMs = sr.waitMs + dt
        if sr.waitMs >= LIVE_WAIT_MS then giveUp(sr, ("was never live in %d s (%s)"):format(LIVE_WAIT_MS // 1000, stateText(s))) end
    end
end

local function bringUp(d)
    if not (PR and SC and type(SC.create) == "function" and type(SC.attach) == "function" and type(PR.create) == "function") then
        once("noapi", "no Open77.screens / props in this game: the booth's screens stay black")
        return
    end
    if not uiApi() and not webApi() then once("noui", "no NativeUI or WebUI in this game: the booth's screens stay black") return end
    B.up = true
    B.stats.ups = B.stats.ups + 1
    local n = 0
    for _, s in ipairs(DJ.screens or {}) do
        local sr = B.screens[s.name]
        if not sr and not B.said["fail:" .. tostring(s.name)] then
            local made, why = makeScreen(s)
            if made then B.screens[s.name] = made sr = made
            else once("fail:" .. tostring(s.name), "the %s screen could not be made: %s", tostring(s.name), tostring(why)) end
        end
        if sr and sr.verdict ~= "failed" then
            if sr.src == "ui" and sr.doc then pcall(function() sr.doc:show() end) end
            if sr.src == "page" and sr.page then pcall(function() sr.page:show() end) end
            local ok, why = panelUp(sr)
            if ok then n = n + 1 else log("the %s screen's panel could not go up: %s", sr.name, tostring(why)) end
        end
    end
    log("the booth's screens are up: %d panel(s), %.0f m from the stage", n, d)
end

local function takeDown(why)
    B.up = false
    B.stats.downs = B.stats.downs + 1
    for _, sr in pairs(B.screens) do
        panelDown(sr)
        if sr.doc then pcall(function() sr.doc:hide() end) end
        if sr.page then pcall(function() sr.page:hide() end) end      -- (a hidden page's compositor stops)
    end
    log("the booth's screens are down (%s)", why)
end

-- ------------------------------------------------------------------ the loops
CreateThread(function()
    if not DJ or type(DJ.screens) ~= "table" or type(DJ.stage) ~= "table" then
        log("%s: no DJ booth in this build's layout", VERSION)
        return
    end
    log("%s: %d screens on the booth's truss at %.1f %.1f %.1f; they come up within the music's settings' distance", VERSION,
        #DJ.screens, DJ.stage.x, DJ.stage.y, DJ.stage.z)
    Wait(3000)
    local lastModel = 0
    while true do
        local st = music()
        local c = cfg(st)
        local p = myPos()
        if p then
            local d = math.sqrt((p.x - DJ.stage.x) ^ 2 + (p.y - DJ.stage.y) ^ 2)
            local inRange = math.abs(p.z - DJ.stage.z) <= c.dz
            if c.enabled and not B.up and inRange and d <= c.near then
                bringUp(d)
            elseif B.up and (not c.enabled or not inRange or d > c.far) then
                takeDown(not c.enabled and "switched off in the settings" or ("%.0f m from the stage, %.0f m above or below"):format(
                    d, math.abs(p.z - DJ.stage.z)))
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
        parts[#parts + 1] = ("%s %s/%s, panel %s"):format(name, tostring(sr.src), tostring(sr.verdict or "watching"),
            sr.prop and "up" or "down")
    end
    table.sort(parts)
    return ("%s: %s; %s; levels %s; %d bar frame(s), up %d, down %d, live %d, web page(s) %d, failed %d, errors %d"):format(
        VERSION, B.up and "up" or "down", #parts > 0 and table.concat(parts, "; ") or "no screens made", tostring(B.levels),
        B.stats.frames, B.stats.ups, B.stats.downs, B.stats.live, B.stats.pages, B.stats.failed, B.stats.errors)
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

RegisterCommand("cp_djbooth", function() log("%s", describe()) end, false)

AddEventHandler("onClientResourceStop", function(name)
    if name ~= GetCurrentResourceName() then return end
    for _, sr in pairs(B.screens) do
        panelDown(sr)
        if sr.id and SC then pcall(SC.destroy, sr.id) end
    end
end)

CrystalPalace = CrystalPalace or {}
CrystalPalace.djbooth = B
