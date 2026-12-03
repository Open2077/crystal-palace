-- crystal_palace client: the DJ booth (r37.3: the Sky Studio's; r37: the Head Admin Dome's) -- its three screens and the visualizer (r37; r37.1, 0.33.0:
-- client/djbooth.lua with client/music.lua and client/clock.lua). Run by run_tests.py after harness.lua and
-- shared/station.lua. Stand-ins record Open77's local props (the world screens' panels), the world screens (their state as
-- Open77 tells it), the NativeUI documents (their models as Open77 keeps them: an object with every top-level variable
-- there at creation, a merge into an unknown one an error), the WebUI pages (the music's hidden player, the screens' pages)
-- and r37.1's Open77.media (the TV rooms' screens: a page bound to a server prop's rectangle, drawn or why not).
-- DJ_MODE:
--   nil           the TV rooms' way (Open77.media, the server's anchors): three pages bound, drawn, live
--   "medianoprop" an anchor that never comes in (prop_not_projected): after 12 s that screen goes to the world screens
--   "mediaback"   "behind its panel" while the player stands in front: after 3 s the side is dropped, then it draws
--   "noanchors"   a server that sent no anchors: after 4 s near the stage, the world screens
--   "world"       a game without Open77.media: r37's world screens, the whole flow (models, bars, levels, distances)
--   "uiblack"     (world) the screens go live but a NativeUI document draws nothing: the web page takes over
--   "uinolive"    (world) a NativeUI source never goes live (r37 gave up): its web page after 6 s, live
--   "nolive"      (world) nothing ever goes live: page after 6 s, then given up after 10 s -- said on screen, reported
--   "noscreens"   neither Open77.media nor Open77.screens
--   "studio"      r37.4's default (media off, world screens, the page first): the screens are the Sky Studio's -- none while
--                 it is down, made at its height while it rises, each panel riding it (CrystalPalace.studioRide); r37.6:
--                 down in its pit with the player in it, made there at its height
--   "studiomedia" r37.6: the TV rooms' way riding the Sky Studio: up, hidden while it rides, shown again down in its pit for
--                 a player in it (the server moved the anchors), hidden for a player out of it
-- The r37 / r37.1 world-screen runs ask for the NativeUI source (dj.source = "ui"), as r37.4 does not by default.
local L = CrystalPalace.layout
local DJ = L.djBooth
local MODE = DJ_MODE
local WORLD = MODE == "world" or MODE == "uiblack" or MODE == "uinolive" or MODE == "nolive" or MODE == "noscreens"
local UNIX = 1796000000.0
local ME = { x = DJ.stage.x + 100, y = DJ.stage.y, z = DJ.stage.z + 0.3 }
local props, nextProp = {}, 0
local screens, screenSeq, attaches, detaches = {}, 0, {}, {}
local docs, pages, out, anchors, notes = {}, {}, {}, {}, {}
local media, mediaSeq, updates = {}, 0, {}
local RIDE, STUDIO = {}, { state = "down", off = -3.964 }
if MODE == "studio" or MODE == "studiomedia" then
    CrystalPalace.studioState = function() return STUDIO.state end
    CrystalPalace.studioOffset = function() return STUDIO.off end
    CrystalPalace.studioInPit = function(p) return STUDIO.inPit == true end   -- r37.6
    CrystalPalace.studioRide = function(id, up, yaw, what) RIDE[id] = { up = up, yaw = yaw, what = what } end
    CrystalPalace.studioUnride = function(id) RIDE[id] = nil end
end

local function newDoc(o)
    local d = { opts = o, model = nil, name = nil, visible = o.visible, merges = {}, errors = {}, created = H.now }
    for name, m in pairs(o.models or {}) do
        d.name = name
        if type(m) ~= "table" or next(m) == nil then d.errors[#d.errors + 1] = "model_must_be_object" else d.model = {} end
        for k, v in pairs(type(m) == "table" and m or {}) do d.model[k] = v end
    end
    function d:merge(name, t)
        if name ~= self.name then self.errors[#self.errors + 1] = "unknown_model:" .. tostring(name) return true end
        if not self.model then self.errors[#self.errors + 1] = "no_model" return true end
        for k, v in pairs(t) do
            if self.model[k] == nil then self.errors[#self.errors + 1] = "unknown_model_variable:" .. tostring(k)
            else self.model[k] = v end
        end
        self.merges[#self.merges + 1] = { at = H.now, t = t }
        return true
    end
    function d:show() self.visible = true end
    function d:hide() self.visible = false end
    function d:destroy() self.gone = true end
    docs[#docs + 1] = d
    return d
end
local function newPage(o)
    local pg = { opts = o, handlers = {}, sent = {}, visible = true }
    function pg:on(ev, fn) self.handlers[ev] = fn return true end
    function pg:send(ev, m) self.sent[#self.sent + 1] = { ev = ev, m = m, at = H.now } return true end
    function pg:emit(ev, m) local f = self.handlers[ev] if f then f(m or {}) end end
    function pg:setFocus() return true end
    function pg:hide() self.visible = false end
    function pg:show() self.visible = true end
    function pg:destroy() self.gone = true end
    pages[#pages + 1] = pg
    if o.entry == "web/dj_screen.html" then
        SetTimeout(200, function() pg:emit("dj:hello", { ua = "test", kind = "now" }) end)
    end
    return pg
end

Open77 = {
    character = { position = function() return ME.x, ME.y, ME.z end },
    time = { monotonic = function() return H.now / 1000 end },
    anchors = { create = function(o) anchors[#anchors + 1] = o return #anchors end, remove = function() return true end },
    notify = function(text) notes[#notes + 1] = text return true end,
    ui = { create = function(o) return newDoc(o) end },
    webui = { create = function(o) return newPage(o) end },
    props = {
        create = function(o)
            for _, v in pairs(type(o.scale) == "table" and o.scale or { o.scale or 1.0 }) do     -- as Open77 checks it
                if v < 0.01 or v > 100 then return nil, "invalid_argument" end
            end
            nextProp = nextProp + 1
            local id = tostring(nextProp)
            props[id] = { model = o.model, pos = { x = o.position.x, y = o.position.y, z = o.position.z }, yaw = o.yaw, scale = o.scale,
                          collision = o.collision, at = H.now }
            return id
        end,
        remove = function(id) if not props[id] then return false, "unknown_prop" end props[id] = nil return true end,
    },
}
if MODE ~= "noscreens" then
    local function nAttached(sc) local n = 0 for _ in pairs(sc.attached) do n = n + 1 end return n end
    Open77.screens = {
        create = function(o)
            screenSeq = screenSeq + 1
            screens[screenSeq] = { opts = o, attached = {}, src = o.ui and "ui" or (o.page and "page" or "none") }
            return screenSeq
        end,
        attach = function(id, t)
            if not screens[id] then return false, "unknown_screen" end
            if t.localProp and not props[tostring(t.localProp)] then return false, "unknown_prop" end
            if nAttached(screens[id]) == 0 then screens[id].firstAttach = H.now end
            screens[id].attached[tostring(t.localProp)] = true
            attaches[#attaches + 1] = { id = id, target = t, at = H.now }
            return true
        end,
        detach = function(id, t)
            if screens[id] and t then screens[id].attached[tostring(t.localProp)] = nil
            elseif screens[id] then screens[id].attached = {} end
            if screens[id] and nAttached(screens[id]) == 0 then screens[id].firstAttach = nil end
            detaches[#detaches + 1] = { id = id, target = t, at = H.now }
            return true
        end,
        destroy = function(id) screens[id] = nil return true end,
        chunks = function() return { { component = "mesh", chunk = 0, material = "screen", screen = true } } end,
        -- live 0.8 s after its first panel ("nolive": never; "uinolive": never with a NativeUI source); a picture every 100 ms
        -- from its source (none from a NativeUI document in "uiblack": only the black it was cleared to)
        list = function()
            local o = {}
            for id, sc in pairs(screens) do
                local n = nAttached(sc)
                local since = sc.firstAttach and (H.now - sc.firstAttach) or -1
                local live = n > 0 and since >= 800 and MODE ~= "nolive" and not (MODE == "uinolive" and sc.src == "ui")
                local up = 0
                if live then
                    if MODE == "uiblack" and sc.src == "ui" then up = 1
                    else up = 1 + math.max(0, math.floor((H.now - math.max(sc.firstAttach + 800, (sc.srcAt or 0) + 300)) / 100)) end
                end
                o[#o + 1] = { id = id, width = sc.opts.width, height = sc.opts.height, source = sc.src, brightness = sc.opts.brightness,
                              attachments = n, applied = n, state = n == 0 and "idle" or (live and "live" or "waiting_texture"),
                              detail = "", updates = up }
            end
            return o
        end,
        setSource = function(id, src)
            if not screens[id] then return false, "screen_not_found" end
            screens[id].src = type(src) == "table" and (src.page and "page" or (src.ui and "ui" or "none")) or "none"
            screens[id].srcAt = H.now
            return true
        end,
    }
end
if not WORLD then
    -- the TV rooms' screens: drawn 0.5 s after the binding while its page shows ("medianoprop": the anchor never comes in;
    -- "mediaback": behind its panel while the rectangle says its side)
    Open77.media = {
        bind = function(o)
            if type(o.prop) ~= "string" or not o.page or type(o.quad) ~= "table" then return nil, "invalid_argument" end
            mediaSeq = mediaSeq + 1
            media[tostring(mediaSeq)] = { opts = o, at = H.now }
            return tostring(mediaSeq)
        end,
        unbind = function(id) if not media[tostring(id)] then return false, "not_found" end media[tostring(id)] = nil return true end,
        update = function(id, o)
            local m = media[tostring(id)]
            if not m then return false, "not_found" end
            if o.quad then m.opts.quad = o.quad end
            updates[#updates + 1] = { id = id, o = o, at = H.now }
            return true
        end,
        list = function()
            local o = {}
            for id, m in pairs(media) do
                local reason, drawn = "drawn", true
                if MODE == "medianoprop" then reason, drawn = "prop_not_projected", false
                elseif MODE == "mediaback" and m.opts.quad.faces then reason, drawn = "behind_panel", false
                elseif H.now - m.at < 500 or not m.opts.page.visible then reason, drawn = "off_view", false end
                o[#o + 1] = { id = id, prop = m.opts.prop, surface = "9", label = m.opts.label, drawn = drawn, reason = reason,
                              distance = 6.5 }
            end
            return o
        end,
    }
end
function RegisterKeyMapping(id, name, key, fn) return true, key end
function TriggerServerEvent(name, payload)
    out[#out + 1] = { name = name, payload = payload, at = H.now }
    if name == "crystal_palace:clock" then
        SetTimeout(40, function() H.deliver("crystal_palace:clock", nil, { unix = UNIX + H.now / 1000, t = payload.t, n = payload.n }) end)
    end
    return true
end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
local function run(ms) H.run(H.now + ms) end
local function nProps() local n = 0 for _ in pairs(props) do n = n + 1 end return n end
local function nMedia() local n = 0 for _ in pairs(media) do n = n + 1 end return n end
local function docOf(path) for _, d in ipairs(docs) do if d.opts.document == path then return d end end end
local function musicPage() for _, pg in ipairs(pages) do if pg.opts.entry == "web/music.html" and pg.opts.worldScreen then return pg end end end
local function djPages() local o = {} for _, pg in ipairs(pages) do if pg.opts.entry == "web/dj_screen.html" then o[#o + 1] = pg end end return o end
local function reports() local o = {} for _, m in ipairs(out) do if m.name == "crystal_palace:djbooth:report" then o[#o + 1] = m.payload end end return o end
local function lastMerge(d, key)
    for i = #d.merges, 1, -1 do if d.merges[i].t[key] ~= nil then return d.merges[i].t end end
end
local function mergesSince(d, key, t0)
    local n = 0
    for _, m in ipairs(d.merges) do if m.at >= t0 and m.t[key] ~= nil then n = n + 1 end end
    return n
end
local function lastSent(pg, ev)
    for i = #pg.sent, 1, -1 do if pg.sent[i].ev == ev then return pg.sent[i].m end end
end
local function maxOf(t) local m = -1 for _, v in ipairs(t or {}) do if v > m then m = v end end return m end
local function minOf(t) local m = 1e9 for _, v in ipairs(t or {}) do if v < m then m = v end end return m end
local since = math.floor((UNIX + 1) * 1000)
-- the server's anchors (server/djbooth.lua): 5.9 cm behind each picture's plane, 5 cm down, yaw 0
local ANCH = {}
for i, s in ipairs(DJ.screens) do
    ANCH[s.name] = { id = tostring(400 + i), x = s.x - s.fx * 0.059, y = s.y - s.fy * 0.059, z = s.z - 0.05, yaw = 0.0 }
end
local function wire(all, rev, extra)
    local dj = { enabled = true, near = 32.0, far = 38.0, dz = 8.0, brightness = 1.25, barsHz = 15,
                 media = MODE ~= "off" and MODE ~= "studio", world = MODE ~= "off",
                 source = MODE ~= "studio" and "ui" or nil,
                 anchors = (MODE ~= "noanchors" and not WORLD and MODE ~= "studio") and ANCH or nil }
    H.deliver("crystal_palace:music", nil, {
        rev = rev, all = all, floors = {}, sectors = {},
        bands = { { id = "penthouses", z0 = 14880, z1 = 14940 }, { id = "ringL", z0 = 15020, z1 = 15090 },
                  { id = "skydeck", z0 = 15412, z1 = 15448 } },
        fadeMs = 1200, speakerFull = 9.0, speakerFar = 28.0, speakerFloor = 0.35,
        fx = { floors = {}, sectors = {} },
        fxPresets = { club = { name = "Club (deep bass)", eq = { low = 6, mid = -1, high = 2 }, room = { mix = 0.1, size = 0.35, damping = 0.45 } },
                      walkway = { name = "Walkway (light echo)", eq = { low = 0, mid = 0, high = 1 }, room = { mix = 0.14, size = 0.55, damping = 0.4 } } },
        fxSectors = { STU = "club" }, fxDefault = "walkway", sectorNames = { STU = "The Sky Studio" }, dj = dj })
    run(50)
end
local PLAYING = { on = true, video = "dQw4w9WgXcQ", volume = 60, since = since, by = "Rhea", title = "Never Gonna Give You Up",
                  author = "Rick Astley", loop = true, queue = {}, qn = 0 }

run(4000)
check("r37.1 dj booth: the start line -- its three screens on the truss, the ways this game has", H.find(
    "dj booth: 0%.38%.0: 3 screens on the booth's truss at %-15001%.0 10519%.4 15416%.0; they come up within the music's settings' distance, " ..
    "the TV rooms' way %(Open77%.media%) when this game and the server can, else as world screens %(media " ..
    (WORLD and "no" or "yes") .. ", world screens " .. (MODE == "noscreens" and "no" or "yes") .. ", NativeUI yes, WebUI yes%)") ~= nil)
check("r37 dj booth: 100 m from the stage: no screens, no panels", #docs == 0 and nProps() == 0 and screenSeq == 0 and nMedia() == 0)

if MODE == "noscreens" then
    wire(PLAYING, 1)
    ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z }
    run(3000)
    local r = reports()
    check("r37.1 dj booth (neither Open77.media nor Open77.screens): nothing is made at the stage -- said once in the log, once "
        .. "on screen, and to the server", #docs == 0 and nProps() == 0 and
        H.count("dj booth: no Open77%.media and no Open77%.screens in this game: the booth's screens stay black") == 1 and
        #notes == 1 and notes[1]:find("cannot draw the booth's screens", 1, true) and #r == 1 and r[1].verdict == "failed" and
        r[1].apis == "media no, world screens no, NativeUI yes, WebUI yes", { notes, r })
    check("r37 dj booth: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

if MODE == "studio" then
    -- r37.4: the server's default -- world screens, the page first; the screens are the Sky Studio's
    wire(PLAYING, 1)
    ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z }
    run(3000)
    check("r37.4 dj booth (the studio down in its pit): at its place nothing is made -- no panels, no world screens, no pages",
        nProps() == 0 and screenSeq == 0 and #djPages() == 0 and #docs == 0, { nProps(), screenSeq, #djPages() })
    STUDIO.state, STUDIO.off = "rising", -2.0
    run(1500)
    check("r37.5 dj booth (the studio rising): still nothing made -- the screens come up when it is up",
        nProps() == 0 and screenSeq == 0 and #djPages() == 0, { nProps(), screenSeq })
    STUDIO.state, STUDIO.off = "up", 0.0
    run(1500)
    local okP, whyP, n = true, nil, 0
    for id, pr in pairs(props) do
        n = n + 1
        local r = RIDE[id]
        local s
        for _, d in ipairs(DJ.screens) do if r and r.what == "dj screen " .. d.name then s = d end end
        if not (r and s and math.abs(pr.pos.z - s.z) < 1e-6 and math.abs(r.up.z - s.z) < 1e-6 and
                math.abs(r.up.x - pr.pos.x) < 1e-6 and math.abs(r.up.y - pr.pos.y) < 1e-6 and r.yaw == pr.yaw) then okP, whyP = false, id end
    end
    check("r37.4 dj booth (the studio up): three panels made at its place, each riding it (its up place given)",
        okP and n == 3, { whyP, n })
    local pgs = djPages()
    local okS = #pgs == 3 and #docs == 0
    for _, pg in ipairs(pgs) do
        local o = pg.opts
        if not (o.worldScreen == true and ((o.width == 960 and o.height == 540 and o.fps == 8) or (o.width == 640 and o.height == 360 and
                (o.fps == 12 or o.fps == 2)))) then okS = false end
    end
    check("r37.4 dj booth: world screens with the page first (no NativeUI) -- 960 x 540 at 8 frames, 640 x 360 at 12 and 2",
        okS and screenSeq == 3 and nMedia() == 0, { #pgs, #docs, screenSeq })
    run(2000)
    check("r37.4 dj booth: the screens go live (the page drawn into each panel's material) -- logged, reported",
        H.count("screen is live: its web page draws on its world screen") == 3 and
        #(function() local o = {} for _, x in ipairs(reports()) do if x.verdict == "live" and x.path == "world" then o[#o + 1] = x end end return o end)() == 3)
    STUDIO.state, STUDIO.off = "down", -3.964
    run(600)
    local nr = 0
    for _ in pairs(RIDE) do nr = nr + 1 end
    check("r37.4 dj booth: the studio back down in its pit -- the panels go, none rides it, said once",
        nProps() == 0 and nr == 0 and H.count("the booth's screens are down %(the Sky Studio is down in its pit, this player not in it%)") == 1,
        { nProps(), nr })
    -- r37.6: "the tv dont work underneath either fix": down in its pit with the player in it, the screens as up there
    STUDIO.inPit = true
    ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z - 3.964 }
    local at0 = #attaches
    run(1500)
    local okD, whyD, nD = true, nil, 0
    for id, pr in pairs(props) do
        nD = nD + 1
        local r = RIDE[id]
        local s
        for _, d in ipairs(DJ.screens) do if r and r.what == "dj screen " .. d.name then s = d end end
        if not (r and s and math.abs(pr.pos.z - (s.z - 3.964)) < 1e-6 and math.abs(r.up.z - s.z) < 1e-6 and r.yaw == pr.yaw) then
            okD, whyD = false, id
        end
    end
    check("r37.6 dj booth (the studio down, this player in its pit): three panels made at its height down there, each riding "
        .. "it (its up place given) -- logged", okD and nD == 3 and
        H.count("the booth's screens are up: 3 screen%(s%), %d+ m from the stage %(the Sky Studio down in its pit, this player in it%)") == 1,
        { whyD, nD })
    local okA = #attaches - at0 == 3
    for i = at0 + 1, #attaches do if not props[tostring(attaches[i].target.localProp)] then okA = false end end
    check("r37.6 dj booth (in its pit): each world screen attached to its new panel (the same three screens, no new pages)",
        okA and screenSeq == 3 and #djPages() == 3, { #attaches - at0, screenSeq, #djPages() })
    -- out of its pit (walked out up the stairs to the deck): none for this player
    STUDIO.inPit = false
    ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z }
    run(1500)
    check("r37.6 dj booth (the studio down, this player out of its pit): the panels go",
        nProps() == 0 and H.count("the booth's screens are down %(the Sky Studio is down in its pit, this player not in it%)") == 2,
        nProps())
    -- in again, then it rises with the player: none while it rides, up again at its place
    STUDIO.inPit = true
    ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z - 3.964 }
    run(1500)
    local nIn = nProps()
    STUDIO.state, STUDIO.off, STUDIO.inPit = "rising", -2.0, false
    run(1500)
    local nRide = nProps()
    STUDIO.state, STUDIO.off = "up", 0.0
    ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z }
    run(1500)
    local okU = nProps() == 3
    for _, pr in pairs(props) do
        local hit = false
        for _, d in ipairs(DJ.screens) do if math.abs(pr.pos.z - d.z) < 1e-6 then hit = true end end
        if not hit then okU = false end
    end
    check("r37.6 dj booth: in its pit 3 panels; while it rises none (said: it rides); up again 3 at its place",
        nIn == 3 and nRide == 0 and okU and H.count("the booth's screens are down %(the Sky Studio rides %(rising%)%)") == 1,
        { nIn, nRide, nProps() })
    check("r37 dj booth: no Lua errors", (H.errors or 0) == 0 and H.find("failed %(") == nil, H.errors)
    return results
end

if MODE == "studiomedia" then
    -- r37.6: the TV rooms' way (r37.5's default), riding the Sky Studio: the server moves the anchors with it
    STUDIO.state, STUDIO.off = "up", 0.0
    wire(PLAYING, 1)
    ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z }
    run(3000)
    local function visible() local n = 0 for _, pg in ipairs(djPages()) do if pg.visible and not pg.gone then n = n + 1 end end return n end
    check("r37.6 dj booth (the TV rooms' way, the studio up): three pages bound to the server's anchors, shown, live",
        nMedia() == 3 and mediaSeq == 3 and visible() == 3 and H.count("screen is live") == 3, { nMedia(), visible() })
    STUDIO.state, STUDIO.off = "lowering", -1.0
    run(1500)
    check("r37.6 dj booth (it sinks): the pages hidden while it rides (the bindings kept)",
        visible() == 0 and nMedia() == 3 and H.count("the booth's screens are down %(the Sky Studio rides %(lowering%)%)") == 1,
        { visible(), nMedia() })
    STUDIO.state, STUDIO.off, STUDIO.inPit = "down", -3.964, true
    ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z - 3.964 }
    run(1500)
    check("r37.6 dj booth (down, this player in its pit): the same three bindings shown again down there -- no new binding "
        .. "(the server moved their anchors with it)", visible() == 3 and nMedia() == 3 and mediaSeq == 3 and
        H.count("the booth's screens are up: 3 screen%(s%), %d+ m from the stage %(the Sky Studio down in its pit, this player in it%)") == 1,
        { visible(), nMedia(), mediaSeq })
    run(2000)
    local drawn = 0
    for _, e in ipairs(Open77.media.list()) do if e.drawn then drawn = drawn + 1 end end
    check("r37.6 dj booth (in its pit): drawn there", drawn == 3, drawn)
    STUDIO.inPit = false
    ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z }
    run(1500)
    check("r37.6 dj booth (down, this player out of its pit): hidden",
        visible() == 0 and H.count("the booth's screens are down %(the Sky Studio is down in its pit, this player not in it%)") == 1,
        visible())
    check("r37 dj booth: no Lua errors", (H.errors or 0) == 0 and H.find("failed %(") == nil, H.errors)
    return results
end

if MODE == "off" then
    -- r37.3: the server's default (config.djBooth.media and .world = false): the screens' pictures are the Sky Studio
    -- model's own, so nothing is drawn over them
    wire(PLAYING, 1)
    ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z }
    run(6000)
    check("r37.3 dj booth (the server's default: media and world off): at the stage nothing is made over the screens -- no "
        .. "pages, no documents, no panels; said once in the log, nothing on screen, nothing reported to the server",
        nMedia() == 0 and #docs == 0 and nProps() == 0 and screenSeq == 0 and
        H.count("dj booth: the booth's screens: nothing drawn over them %(the server's settings: media and world off%)") == 1 and
        #notes == 0 and #reports() == 0, { nMedia(), #docs, nProps(), #notes, #reports() })
    ME = { x = DJ.dj.x + 120, y = DJ.dj.y, z = DJ.dj.z }
    run(2000)
    ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z }
    run(2000)
    check("r37.3 dj booth (media and world off): back at the stage, still nothing made (and said only the once)",
        nMedia() == 0 and #docs == 0 and nProps() == 0 and H.count("nothing drawn over them") == 1)
    check("r37 dj booth: no Lua errors", (H.errors or 0) == 0, H.errors)
    return results
end

-- 1. the music plays (the palace's video); the player walks up to the DJ's spot
wire(PLAYING, 1)
ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z }
run(1100)
local mp = musicPage()
if mp then mp:emit("music:hello") end
run(600)

if not WORLD and MODE ~= "noanchors" then
    -- ================================================================ r37.1: the TV rooms' way
    local dp = djPages()
    local byName = {}
    for id, m in pairs(media) do byName[m.opts.label:match("dj booth (%a+)$")] = m end
    check("r37.1 dj booth: at the stage, three pages bound the TV rooms' way (Open77.media) -- no NativeUI documents, no panels, "
        .. "no world screens", nMedia() == 3 and #dp == 3 and #docs == 0 and nProps() == 0 and screenSeq == 0 and
        byName.left and byName.middle and byName.right, { nMedia(), #dp, #docs })
    local okPg = true
    for name, m in pairs(byName) do
        local o = m.opts.page.opts
        local want = name == "middle" and { 960, 540, 8 } or (name == "left" and { 640, 360, 12 } or { 640, 360, 2 })
        if not (o.entry == "web/dj_screen.html" and o.hudSuppressed == true and o.layer == "hud" and o.width == want[1] and
                o.height == want[2] and o.fps == want[3] and o.transparent == false and o.worldScreen == nil and o.maxDeviceScale == 1.0) then okPg = false end
    end
    check("r37.1 dj booth: each page as the TV rooms' (web/dj_screen.html, hud-suppressed: never over the view; r37.4: 960 x 540 / "
        .. "640 x 360, 8 and 12 frames a second, the places' screen 2)", okPg)
    local okQ, whyQ = true, nil
    for _, s in ipairs(DJ.screens) do
        local m = byName[s.name]
        local q = m and m.opts.quad
        local a = ANCH[s.name]
        local cx, cy = s.x + s.fx * 0.004, s.y + s.fy * 0.004
        if not (m and m.opts.prop == a.id and math.abs(q.offset.x - (cx - a.x)) < 1e-6 and math.abs(q.offset.y - (cy - a.y)) < 1e-6 and
                math.abs(q.offset.z - (s.z - a.z)) < 1e-6 and math.abs(q.right.x - (-s.fy)) < 1e-9 and math.abs(q.right.y - s.fx) < 1e-9 and
                q.up.z == 1.0 and q.width == s.w and q.height == s.h and math.abs(q.faces.x - s.fx) < 1e-9 and
                math.abs(q.faces.y - s.fy) < 1e-9) then okQ, whyQ = false, s.name end
    end
    check("r37.1 dj booth: each bound to its screen's anchor, the rectangle in the anchor's frame -- its middle 4 mm in front of "
        .. "the picture's plane, the picture's right as its viewer sees it, up, the picture's size, the side it faces", okQ, whyQ)
    if MODE == "medianoprop" then
        run(12500)
        local r = reports()
        check("r37.1 dj booth (an anchor that never comes in): after 12 s each screen goes to the world screens -- logged with "
            .. "why, reported", nMedia() == 0 and #docs == 3 and nProps() == 3 and screenSeq == 3 and
            H.count("its anchor #40%d never came in %(prop_not_projected for 12 s%) %-%- the world screens instead") == 3 and
            (function() for _, x in ipairs(r) do if x.verdict == "fallback" and x.path == "media" then return true end end end)(),
            { nMedia(), #docs, nProps() })
        run(2000)
        check("r37.1 dj booth (an anchor that never comes in): ... where the screens go live (NativeUI) -- reported",
            H.count("screen is live: its NativeUI document draws on its world screen") == 3 and
            #(function() local o = {} for _, x in ipairs(reports()) do if x.verdict == "live" and x.path == "world" then o[#o + 1] = x end end return o end)() == 3)
        check("r37 dj booth: no Lua errors", (H.errors or 0) == 0 and H.find("failed %(") == nil, H.errors)
        return results
    end
    if MODE == "mediaback" then
        run(4000)
        check("r37.1 dj booth (behind its panel from the picture's side): after 3 s each screen's side is dropped (Open77.media.update, "
            .. "the rectangle without faces) -- logged, reported", #updates == 3 and updates[1].o.quad.faces == nil and
            H.count("says the player is behind it while they stand in front of it: drawn from both sides now") == 3, #updates)
        run(1000)
        check("r37.1 dj booth (behind its panel): ... then the screens draw -- live, from both sides", H.count("screen is live: drawn the TV rooms' way") == 3 and
            H.find("drawn from both sides%)") ~= nil)
        check("r37 dj booth: no Lua errors", (H.errors or 0) == 0 and H.find("failed %(") == nil, H.errors)
        return results
    end
    run(1000)
    local r = reports()
    check("r37.1 dj booth: the three screens are drawn: live, logged (the anchor, how far) and reported to the server (live by "
        .. "media, with what this game has)", H.count("screen is live: drawn the TV rooms' way on anchor #40%d, %d m away") == 3 and
        #r == 3 and r[1].verdict == "live" and r[1].path == "media" and r[1].v == "0.38.0" and
        r[1].apis == "media yes, world screens yes, NativeUI yes, WebUI yes", r)
    local kinds = {}
    for _, pg in ipairs(dp) do for _, m in ipairs(pg.sent) do if m.ev == "dj:kind" then kinds[#kinds + 1] = m.m.kind end end end
    table.sort(kinds)
    check("r37.1 dj booth: each page is told its layout once it says hello (now, viz, zones)", table.concat(kinds, ",") == "now,viz,zones", kinds)
    mp = musicPage()
    mp:emit("music:now", { state = "playing", title = "Never Gonna Give You Up", author = "Rick Astley", video = "dQw4w9WgXcQ", at = 61, dur = 213 })
    run(1100)
    local pNow = byName.middle.opts.page
    local nm = lastSent(pNow, "dj:now")
    check("r37.1 dj booth: the middle page says what plays (LIVE, the title, where it is, the place, who set it; ON REPEAT: "
        .. "a lone video)", nm and nm.badge == "LIVE" and nm.title == "Never Gonna Give You Up" and nm.dur == "3:33" and
        nm.place:find("STU", 1, true) and nm.by == "set by Rhea" and nm.next == "ON REPEAT", nm)
    local t0 = H.now
    run(2000)
    local nb = 0
    for _, m in ipairs(byName.left.opts.page.sent) do if m.ev == "dj:bars" and m.at >= t0 then nb = nb + 1 end end
    local lb = lastSent(byName.left.opts.page, "dj:bars")
    check("r37.1 dj booth: the visualizer's page gets its 40 bars and their reflection 15 times a second", nb >= 26 and nb <= 32 and
        lb and #lb.bars == 40 and #lb.refl == 40 and maxOf(lb.bars) >= 35, nb)
    check("r37.1 dj booth: the places' page gets the places", lastSent(byName.right.opts.page, "dj:zones") and
        lastSent(byName.right.opts.page, "dj:zones").rows[1].name == "The whole palace")
    -- what plays next: the queue's first link (its title), the playlist's next track
    wire({ on = true, video = "dQw4w9WgXcQ", volume = 60, since = since, by = "Rhea", title = "Never Gonna Give You Up", loop = false,
           queue = { { video = "bbbbbbbbbbb", title = "Take On Me" }, { video = "ccccccccccc" } }, qn = 2 }, 2)
    run(600)
    check("r37.1 dj booth: UP NEXT -- the queue's next link (its title, how many more)", lastSent(pNow, "dj:now").next == "UP NEXT: Take On Me  (+1)",
        lastSent(pNow, "dj:now").next)
    wire({ on = true, list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 4, count = 5, volume = 60, since = since, by = "Rhea", loop = false,
           queue = {}, qn = 0 }, 3)
    run(600)
    check("r37.1 dj booth: UP NEXT -- a playlist's next track (past its last: the first)", lastSent(pNow, "dj:now").next == "UP NEXT: track 1 of 5",
        lastSent(pNow, "dj:now").next)
    -- a playlist with links queued after it: its next track first (as the server skips), the queue past its last track
    wire({ on = true, list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 1, count = 5, volume = 60, since = since, by = "Rhea", loop = false,
           queue = { { video = "bbbbbbbbbbb", title = "Take On Me" }, { video = "ccccccccccc" } }, qn = 2 }, 4)
    run(600)
    local nx1 = lastSent(pNow, "dj:now").next
    wire({ on = true, list = "PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG", index = 4, count = 5, volume = 60, since = since, by = "Rhea", loop = false,
           queue = { { video = "bbbbbbbbbbb", title = "Take On Me" }, { video = "ccccccccccc" } }, qn = 2 }, 5)
    run(600)
    local nx2 = lastSent(pNow, "dj:now").next
    check("r37.1 dj booth: UP NEXT -- a playlist with a queue: its next track first (the queue said), the queue's first after its last",
        nx1 == "UP NEXT: track 3 of 5  (then 2 queued)" and nx2 == "UP NEXT: Take On Me  (+1)", { nx1, nx2 })
    -- r37.2: an mp3 playing, a film queued: the screens name each file by the server's title for it ("a file" until known)
    wire({ on = true, url = "https://cdn.example.com/music/Night%20Drive.mp3", media = "audio", title = "Night Drive.mp3",
           author = "cdn.example.com", volume = 60, since = since, by = "Rhea", loop = false,
           queue = { { url = "https://media.example.net/clips/show.mp4", media = "video", title = "show.mp4" } }, qn = 1 }, 6)
    run(600)
    local fnow = lastSent(pNow, "dj:now")
    wire({ on = true, url = "https://cdn.example.com/music/b.mp3", media = "audio", volume = 60, since = since, by = "Rhea", loop = false,
           queue = { { url = "https://media.example.net/clips/c.mp4", media = "video" } }, qn = 1 }, 7)
    run(600)
    local fnow2 = lastSent(pNow, "dj:now")
    local zrow = lastSent(byName.right.opts.page, "dj:zones").rows[1]
    check("r37.2 dj booth: an mp3 playing, a film queued -- the screens name each file (its title, its site); a file with no "
        .. "title yet: \"a file\" (what plays, what is next, the places' row)", fnow.title == "Night Drive.mp3" and
        fnow.artist == "cdn.example.com" and fnow.next == "UP NEXT: show.mp4" and fnow2.title == "a file" and
        fnow2.next == "UP NEXT: a file" and zrow.what:find("^a file") ~= nil, { fnow, fnow2, zrow })
    -- away and back: the pages hide and show, nothing made again
    ME = { x = DJ.stage.x + 40, y = DJ.stage.y, z = DJ.stage.z + 0.3 }
    run(1000)
    check("r37.1 dj booth: 40 m away the pages hide (their bindings kept)", nMedia() == 3 and not pNow.visible and
        not byName.left.opts.page.visible)
    ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z }
    run(1000)
    check("r37.1 dj booth: back at the stage the same pages show again (none made, none bound again)", nMedia() == 3 and #djPages() == 3 and
        pNow.visible and mediaSeq == 3)
    H.command("cp_djbooth", 0, {})
    run(100)
    check("r37.1 dj booth: /cp_djbooth says each screen's way and verdict -- in the log and on screen",
        H.find("dj booth: 0%.38%.0: up; left media #401/live; middle media #402/live; right media #403/live; levels state; %d+ bar frame") ~= nil and
        notes[#notes] and notes[#notes]:find("^DJ booth 0%.38%.0: up; left media #401/live"), notes[#notes])
    check("r37 dj booth: no Lua errors", (H.errors or 0) == 0 and H.find("failed %(") == nil, H.errors)
    return results
end

if MODE == "noanchors" then
    check("r37.1 dj booth (no anchors from the server): near the stage, nothing chosen for 4 s (the anchors may still come)",
        #docs == 0 and nMedia() == 0)
    run(4000)
    check("r37.1 dj booth (no anchors from the server): then the world screens (said once per screen)", #docs == 3 and nMedia() == 0 and
        nProps() == 3 and H.count("the server sent no anchor for the %a+ screen") == 3)
    check("r37 dj booth: no Lua errors", (H.errors or 0) == 0 and H.find("failed %(") == nil, H.errors)
    return results
end

-- ==================================================================== r37's world screens (a game without Open77.media)
local dNow, dViz, dZones = docOf("ui/dj_now.rml"), docOf("ui/dj_viz.rml"), docOf("ui/dj_zones.rml")
check("r37 dj booth: at the stage, three NativeUI documents on world screens: what plays (r37.4: 960 x 540), the visualizer and "
    .. "the palace's places (640 x 360 each)", #docs == 3 and dNow and dViz and dZones and dNow.opts.worldScreen.width == 960 and
    dNow.opts.worldScreen.height == 540 and dViz.opts.worldScreen.width == 640 and dZones.opts.worldScreen.height == 360 and
    dNow.name == "dj" and dViz.name == "viz" and dZones.name == "zones", #docs)
check("r37 dj booth: each document made with its model as Open77 needs it (an object, every variable there): no model error",
    dNow and #dNow.errors == 0 and #dViz.errors == 0 and #dZones.errors == 0 and #dNow.model.bars == 32 and #dViz.model.bars == 40 and
    #dViz.model.refl == 40, dNow and dNow.errors)
local sc = screens[1]
check("r37 dj booth: three world screens at the pictures' sizes, the configured glow (1.25), no sound of their own",
    screenSeq == 3 and sc and sc.opts.brightness == 1.25 and sc.opts.audio == false and
    (function() for _, s in pairs(screens) do if not s.opts.ui then return false end end return true end)(), sc and sc.opts)
local okPanels, panelsWhy = nProps() == 3, nil
for _, s in ipairs(DJ.screens) do
    local found = false
    for _, p in pairs(props) do
        local px, py = s.x - s.fx * 0.099, s.y - s.fy * 0.099
        if p.model:find("monitor_device_c_screen_a%.mesh$") and math.abs(p.pos.x - px) < 1e-6 and math.abs(p.pos.y - py) < 1e-6 and
           math.abs(p.pos.z - s.z) < 1e-6 and math.abs(p.yaw - math.deg(math.atan(-s.fy, -s.fx))) < 1e-6 and math.abs(p.scale.y - s.w / 1.396) < 1e-6 and
           math.abs(p.scale.z - s.h / 0.585) < 1e-6 and p.scale.x == 1.0 and p.collision == false then found = true end
    end
    if not found then okPanels, panelsWhy = false, s.name end
end
check("r37 dj booth: a panel in each bezel -- the game's monitor screen scaled to the picture (its width / 1.396, its height / "
    .. "0.585), its face on the picture's middle (9.9 cm in front of its pivot), facing the floor (r37.3: the Sky Studio's yaw 90), no collision",
    okPanels, panelsWhy)
check("r37 dj booth: each screen on its own panel", #attaches == 3 and attaches[1].target.localProp ~= attaches[2].target.localProp)
check("r37 dj booth: the screens up is logged (3 screens, how far); a game without Open77.media said once",
    H.find("dj booth: the booth's screens are up: 3 screen%(s%), %d+ m from the stage") ~= nil and
    H.count("no Open77%.media in this game %(the TV rooms' screens%): the booth's screens are world screens") == 1)

if MODE == "nolive" then
    run(7000)
    check("r37.1 dj booth (never live): a NativeUI source not live in 6 s: its web page instead (r37 gave up here)",
        H.count("NativeUI document is never live in 6 s %(state waiting_texture") == 3 and #djPages() == 3 and nProps() == 3)
    run(11000)
    local r = reports()
    local failedN = 0
    for _, x in ipairs(r) do if x.verdict == "failed" then failedN = failedN + 1 end end
    check("r37.1 dj booth (never live): ... and the page not live in 10 s either: every panel goes (the studio model's still picture "
        .. "stays) -- logged with the state, said once on screen, reported to the server", nProps() == 0 and
        H.count("its world screen was never live in 10 s %(state waiting_texture") == 3 and failedN == 3 and #notes == 1 and
        notes[1]:find("DJ booth: the %a+ screen shows its still picture") ~= nil, { nProps(), failedN, notes })
    ME = { x = DJ.stage.x + 60, y = DJ.stage.y, z = DJ.stage.z }
    run(1000)
    ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z }
    run(2000)
    check("r37 dj booth (never live): back at the stage no panel goes up again (until the resource restarts)", nProps() == 0 and
        screenSeq == 3)
    check("r37 dj booth: no Lua errors", (H.errors or 0) == 0 and H.find("failed %(") == nil, H.errors)
    return results
end

if MODE == "uinolive" then
    run(7500)
    check("r37.1 dj booth (a NativeUI source never live): after 6 s each screen's web page takes over -- and is live with it",
        H.count("NativeUI document is never live in 6 s") == 3 and #djPages() == 3 and
        H.count("screen is live: its web page draws on its world screen") == 3 and nProps() == 3, #djPages())
    check("r37 dj booth: no Lua errors", (H.errors or 0) == 0 and H.find("failed %(") == nil, H.errors)
    return results
end

if MODE == "uiblack" then
    run(7000)
    local dp = djPages()
    check("r37 dj booth (a document drawing nothing): after 5 s each screen's web page takes over (web/dj_screen.html at the "
        .. "screen's size, a world-screen page), logged", #dp == 3 and dp[1].opts.worldScreen == true and
        (dp[1].opts.width == 960 or dp[1].opts.width == 640) and H.count("NativeUI document draws nothing in 5 s") == 3 and
        (function() for _, s in pairs(screens) do if s.src ~= "page" then return false end end return true end)(), #dp)
    run(2000)
    local kinds = {}
    for _, pg in ipairs(dp) do for _, m in ipairs(pg.sent) do if m.ev == "dj:kind" then kinds[#kinds + 1] = m.m.kind end end end
    table.sort(kinds)
    check("r37 dj booth (web page): each page is told its layout once it says hello (now, viz, zones), and the screens are live "
        .. "with it", table.concat(kinds, ",") == "now,viz,zones" and H.count("screen is live: its web page draws on its world screen") == 3, kinds)
    local gotNow, gotBars = false, false
    for _, pg in ipairs(dp) do
        for _, m in ipairs(pg.sent) do
            if m.ev == "dj:now" and m.m.title == "Never Gonna Give You Up" then gotNow = true end
            if m.ev == "dj:bars" and type(m.m.bars) == "table" and #m.m.bars >= 32 then gotBars = true end
        end
    end
    check("r37 dj booth (web page): what plays and the bars go to the pages", gotNow and gotBars)
    check("r37 dj booth (web page): the documents that drew nothing are hidden", not dNow.visible and not dViz.visible and not dZones.visible)
    check("r37 dj booth: no Lua errors", (H.errors or 0) == 0 and H.find("failed %(") == nil, H.errors)
    return results
end

run(2000)
check("r37 dj booth: the three screens are live with their NativeUI documents (logged with the state; reported to the server)",
    H.count("screen is live: its NativeUI document draws on its world screen") == 3 and #djPages() == 0 and #reports() == 3)
check("r37.1 dj booth: each panel's mesh chunks told once it had time to come in (how many carry a screen material)",
    H.count("screen's panel: 1 mesh chunk%(s%), 1 with a screen material") == 3)

-- 2. what the screens say: the page tells what plays (YouTube's title and channel, where it is, how long)
mp = musicPage()
check("r37 dj booth: the music plays here (the music's own page made and told)", mp ~= nil)
mp:emit("music:now", { state = "playing", title = "Never Gonna Give You Up", author = "Rick Astley", video = "dQw4w9WgXcQ", at = 61, dur = 213 })
run(1100)
local nm = lastMerge(dNow, "title")
check("r37 dj booth: the middle screen says what plays where the player stands: LIVE, the title and channel, where it is in it "
    .. "of how long, the place, the volume, who set it, the palace's time", nm and nm.badge == "LIVE" and nm.live == true and
    nm.wait == false and nm.title == "Never Gonna Give You Up" and nm.artist == "Rick Astley" and nm.dur == "3:33" and
    nm.pos:match("^1:0%d$") and nm.pct >= 28 and nm.pct <= 32 and nm.place:find("STU", 1, true) and nm.vol > 0 and
    nm.by == "set by Rhea" and nm.clock:match("^%d%d:%d%d$") and nm.next == "ON REPEAT", nm)
local vm = lastMerge(dViz, "state")
check("r37 dj booth: the visualizer's screen says LIVE and the song", vm and vm.state == "LIVE" and vm.live == true and
    vm.foot == "Never Gonna Give You Up  --  Rick Astley", vm)
local zm = lastMerge(dZones, "rows")
local r1 = zm and zm.rows[1]
check("r37 dj booth: the places' screen: the whole palace (its title, who set it, its volume), the row playing where the player "
    .. "stands marked, where the player is; the places' sounds said to wait for Open77's page sound effects", r1 and
    r1.name == "The whole palace" and r1.what == "Never Gonna Give You Up  --  Rhea" and r1.vol == 60 and r1.on == true and
    r1.mute == false and r1.here == true and r1.fx == "" and zm.here:find("^YOU ARE IN: STU") and
    zm.foot == "The places' sounds play once Open77 applies page sound effects", zm)
check("r37 dj booth: every row has what the document binds (name, what, fx, vol, on, mute, here)", r1 and r1.name and r1.what and
    r1.fx and r1.vol and r1.on ~= nil and r1.mute ~= nil and r1.here ~= nil)

-- 3. the visualizer: 15 times a second, 40 bars and their reflection on the left, 32 on the middle screen, the rings
local t0 = H.now
run(2000)
local nb = mergesSince(dViz, "bars", t0)
local bm = lastMerge(dViz, "bars")
local bmid = lastMerge(dNow, "bars")
check("r37 dj booth: the bars 15 times a second (2 s: about 30 frames) -- 40 on the visualizer with their reflection and its "
    .. "rings, 32 on the middle screen", nb >= 26 and nb <= 32 and bm and #bm.bars == 40 and #bm.refl == 40 and bm.ring >= 1.0 and
    bm.ring <= 1.1 and bm.ring2 >= 1.0 and bmid and #bmid.bars == 32, { nb, bm and #bm.bars })
check("r37 dj booth: while it plays the bars move (tall and short, the reflection lower)", bm and maxOf(bm.bars) >= 35 and
    minOf(bm.bars) >= 3 and maxOf(bm.refl) < maxOf(bm.bars), bm and bm.bars)
check("r37 dj booth: without the WebUI's levels the bars follow the music's state -- said once",
    H.count("dj booth: levels: from the music's state %(this game's WebUI gives no levels: page:audioLevels%)") == 1)
check("r37 dj booth: no model error from 30 merges a second", #dNow.errors == 0 and #dViz.errors == 0 and #dZones.errors == 0,
    { dNow.errors[1], dViz.errors[1], dZones.errors[1] })

-- 4. silence: OFF AIR, the bars fall flat
wire({ on = false, volume = 0, since = since + 5, by = "Rhea" }, 2)
run(5000)
nm = lastMerge(dNow, "title")
bm = lastMerge(dViz, "bars")
check("r37 dj booth: the palace silenced: OFF AIR, nothing playing, the bars fall flat (3 of 100)", nm and nm.badge == "OFF AIR" and
    nm.title == "Nothing playing here" and bm and maxOf(bm.bars) == 3 and lastMerge(dViz, "state").state == "OFF AIR", { nm and nm.badge, bm and maxOf(bm.bars) })
local zr = lastMerge(dZones, "rows").rows[1]
check("r37 dj booth: ... and the places' screen says the palace's silence and who set it", zr.what == "silence  --  Rhea" and
    zr.mute == true and zr.on == false and zr.vol == 0, zr)

-- 5. the WebUI's own levels (Open77's page:audioLevels): the bars follow them (logged once the source held 2 s)
wire(PLAYING, 3)
run(4200)
mp = musicPage()
mp:emit("music:now", { state = "playing", title = "Never Gonna Give You Up", author = "Rick Astley", video = "dQw4w9WgXcQ", at = 70, dur = 213 })
mp.audioLevels = function() return { peak = 0.6, rms = 0.4, bands = { 0.5, 0.5, 0.5, 0.5 } } end
run(3000)
bm = lastMerge(dViz, "bars")
check("r37 dj booth: with the music's own levels the bars follow them (four bands at half: every bar 50) -- logged",
    bm and minOf(bm.bars) == 50 and maxOf(bm.bars) == 50 and
    H.find("dj booth: levels: the music's own %(4 bands from this game's WebUI%)") ~= nil, bm and bm.bars)
mp.audioLevels = function() return { peak = 0.0, rms = 0.0, bands = { 0.9, 0.6, 0.3, 0.0 } } end
run(500)
bm = lastMerge(dViz, "bars")
check("r37 dj booth: ... low bands to the left, high to the right (0.9 .. 0.0 spread over the 40 bars; falling 7 a frame at most)",
    bm and bm.bars[1] > bm.bars[40] and bm.bars[20] < bm.bars[1], bm and bm.bars)
mp.audioLevels = nil

-- 6. walking away: past 38 m every panel goes, the documents hide; back again: the same screens on new panels
local made = #docs
ME = { x = DJ.stage.x + 40, y = DJ.stage.y, z = DJ.stage.z + 0.3 }
run(1000)
check("r37 dj booth: 40 m from the stage the panels go (detached, removed) and the documents hide -- logged",
    nProps() == 0 and #detaches >= 3 and not dNow.visible and not dViz.visible and not dZones.visible and
    H.find("dj booth: the booth's screens are down %(40 m from the stage") ~= nil, nProps())
local nbAway = #dViz.merges
run(3000)
check("r37 dj booth: away, nothing is sent to the screens", #dViz.merges == nbAway)
ME = { x = DJ.stage.x + 34, y = DJ.stage.y, z = DJ.stage.z + 0.3 }
run(1000)
check("r37 dj booth: between 32 and 38 m nothing comes back (the two distances: no flicker at the edge)", nProps() == 0)
ME = { x = DJ.stage.x + 10, y = DJ.stage.y + 5, z = DJ.stage.z + 0.3 }
run(1000)
check("r37 dj booth: back within 32 m: three panels again, the same documents shown (none made again)", nProps() == 3 and
    #docs == made and dNow.visible and dViz.visible and dZones.visible and screenSeq == 3)
ME = { x = DJ.stage.x + 10, y = DJ.stage.y + 5, z = DJ.stage.z - 12 }
run(1000)
check("r37 dj booth: a floor below (12 m down) the panels go", nProps() == 0 and H.find("12 m above or below") ~= nil)
ME = { x = DJ.dj.x, y = DJ.dj.y, z = DJ.dj.z }
run(1000)
H.command("cp_djbooth", 0, {})
run(100)
check("r37 dj booth: /cp_djbooth says the state (each screen, its way, live, its panel; the levels -- back to the music's "
    .. "state 2 s after the WebUI's went; the counts) -- in the log and on screen",
    H.find("dj booth: 0%.38%.0: up; left world ui/live, panel up; middle world ui/live, panel up; right world ui/live, panel up; levels state; %d+ bar frame") ~= nil and
    H.count("dj booth: levels: from the music's state") == 2 and notes[#notes] and notes[#notes]:find("^DJ booth 0%.38%.0: up; left world ui/live"))
run(61000)
check("r37 dj booth: a line a minute while the screens are up", H.find("dj booth: 0%.38%.0: up; .- bar frame%(s%)") ~= nil)
check("r37 dj booth: no Lua errors", (H.errors or 0) == 0 and H.find("failed %(") == nil, H.errors)

-- 7. the documents and what the client gives them: every variable an RML binds is in its model; every row field too
local function bound(path)
    local f = H_IO.open(RESOURCE_DIR .. "/" .. path)
    if not f then return nil end
    local text = f:read("a")
    f:close()
    local iters, names = {}, {}
    for it in text:gmatch('data%-for="%s*([%a_][%w_]*)%s*:') do iters[it] = true end
    local function scan(expr)
        expr = expr:gsub("'[^']*'", ""):gsub('"[^"]*"', "")
        for pre, id in expr:gmatch("([%.]?)([%a_][%w_]*)") do
            if pre == "" and not iters[id] and not tonumber(id) then names[id] = true end
        end
    end
    for e in text:gmatch("{{(.-)}}") do scan(e) end
    for attr, e in text:gmatch('data%-([%a%-]+)="([^"]*)"') do
        if attr == "for" then scan(e:match(":%s*(.+)$") or "") elseif attr ~= "model" then scan(e) end
    end
    return names
end
local missing = {}
for _, d in ipairs(docs) do
    local names = bound(d.opts.document)
    if not names then missing[#missing + 1] = d.opts.document .. ": not readable" end
    for n in pairs(names or {}) do
        if d.model[n] == nil and n ~= "size" then missing[#missing + 1] = d.opts.document .. ": " .. n end
    end
end
check("r37 dj booth: every variable the three documents bind is in the model the client made them with (r37.1: next)", #missing == 0 and
    docOf("ui/dj_now.rml").model.next ~= nil, missing)
return results
end

return T
