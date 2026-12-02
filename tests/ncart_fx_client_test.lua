-- crystal_palace client: NCART's platforms and cars come alive (r31: client/ncart_fx.lua with client/ncart.lua, shared/ncart.lua,
-- client/clock.lua). Run by run_tests.py after harness.lua and shared/station.lua. Stand-ins record Open77's local props (the
-- trains, the leaves, the boards' panels, the car's interior), projected props (the trains' sound emitters), the world screens
-- and their NativeUI pages, the sounds (Open77.sfx) and what the game sends the server; a "server" in the test sends every
-- station's door changes from the timetable on its own clock (as server/ncart.lua does), and the snapshot when asked.
-- NCART_FX_MODE: nil, or "noscreens" (a game without Open77.screens: the boards stay off, the rest works); r34: "uiblack"
-- (the world screens go live but a NativeUI document draws nothing on them: the web page takes over), "nolive" (the
-- world screens never go live: the panels go, the station's own boards show, no more screens -- never a black board).
local L = CrystalPalace.layout
local N = L.ncart
local MODE = NCART_FX_MODE
CARD = nil                         -- r32: the prompt card's last presentation
local U0 = 1795400000.25
local player = { x = -1400, y = 120, z = 20 }
local props, nextId = {}, 0
local projected = {}
local screens, screenSeq, attaches, detaches = {}, 0, {}, {}
local sounds, sfxSeq, stops2d = {}, 0, {}
local sent, keys, docs = {}, {}, {}
local cams, camSeq = {}, 0
local view = { held = false, active = nil }

local function mono() return H.now / 1000 end
local function newDoc(o)
    local d = { opts = o, model = {}, visible = o.visible, focused = false, handlers = {}, onModels = {} }
    for _, m in pairs(o.models or {}) do for k, v in pairs(m) do d.model[k] = v end end
    function d:merge(name, t) for k, v in pairs(t) do self.model[k] = v end end
    function d:set(name, path, v) self.model[path] = v end
    function d:show() self.visible = true end
    function d:hide() self.visible = false end
    function d:focus() self.focused = true return true end
    function d:blur() self.focused = false end
    function d:on(kind, fn) self.handlers[kind] = fn end
    function d:onModel(name, fn) self.onModels[name] = fn end
    function d:onEvent() end
    function d:scrollTo() end
    docs[#docs + 1] = d
    return d
end
Open77 = {
    time = { monotonic = mono },
    character = { position = function() return player.x, player.y, player.z end },
    anchors = { create = function(o) CARD = o.presentation return "card" end,
                update = function(_, o) if o and o.presentation then CARD = o.presentation end return true end,
                remove = function() CARD = nil return true end },
    ui = { create = function(o) return newDoc(o) end },
    props = {
        create = function(o)
            for _, v in pairs(type(o.scale) == "table" and o.scale or { o.scale or 1.0 }) do     -- r35: as Open77 checks it
                if v < 0.01 or v > 100 then return nil, "invalid_argument" end
            end
            nextId = nextId + 1
            created = (created or 0) + 1
            local id = tostring(nextId)
            props[id] = { model = o.model, kind = o.kind, pos = { x = o.position.x, y = o.position.y, z = o.position.z }, yaw = o.yaw,
                          scale = o.scale, appearance = o.appearance, collision = o.collision, moves = 0 }
            return id
        end,
        remove = function(id) if not props[id] then return false, "unknown_prop" end props[id] = nil return true end,
        setTransform = function(id, t)
            local p = props[id]
            if not p then return false, "unknown_prop" end
            p.pos = { x = t.position.x, y = t.position.y, z = t.position.z }
            p.yaw = t.yaw
            p.moves = p.moves + 1
            return true
        end,
        list = function()
            local out = {}
            for id, p in pairs(props) do out[#out + 1] = { id = id, model = p.model, rendered = true } end
            return out
        end,
        project = function(id, o)
            -- r35: as Open77 checks a prop: its scale 0.01..100 (r31's emitters at 0.002 were refused in the game)
            for _, v in pairs(type(o.scale) == "table" and o.scale or { o.scale or 1.0 }) do
                if v < 0.01 or v > 100 then return false, "invalid_argument" end
            end
            local e = projected[id]
            if not e then e = { model = o.model, n = 0, made = 0 } projected[id] = e projectedMade = (projectedMade or 0) + 1 end
            e.pos = { x = o.position.x, y = o.position.y, z = o.position.z }
            e.n = e.n + 1
            return true
        end,
        unproject = function(id) projected[id] = nil return true end,
    },
    vfx = {
        resolveTarget = function(t)
            if t.kind == "prop" and projected[t.id] then return "9" .. t.id end
            return nil, "target_not_streamed"
        end,
    },
    sfx = {
        play = function(ev, o)
            sfxSeq = sfxSeq + 1
            sounds[#sounds + 1] = { ev = ev, entity = o and o.entity, at = H.now, h = "s" .. sfxSeq }
            return "s" .. sfxSeq
        end,
        stop = function(h) stops2d[#stops2d + 1] = h return true end,
        play2d = function(ev) sounds[#sounds + 1] = { ev = ev, twoD = true, at = H.now } return true end,
    },
    players = { setLocalPuppetVisible = function() return true end },
    screen = { transition = function() return "fade" end },
    camera = {
        create = function(o) camSeq = camSeq + 1 cams[camSeq] = { pos = o.position } return camSeq end,
        setTransform = function(id, pos) if cams[id] then cams[id].pos = pos end return true end,
        lookAt = function() return true end,
        activate = function(id) view.held, view.active = true, id return true end,
        deactivate = function() view.held, view.active = false, nil return true end,
        destroy = function(id) cams[id] = nil if view.active == id then view.held, view.active = false, nil end return true end,
        cameras = function() return { held = view.held, holder = view.held and "crystal_palace" or nil, activeCamera = view.active } end,
    },
}
local pages = {}                   -- r34: the WebUI pages made (the screens' web page)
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
        chunks = function() return { { component = "mesh", chunk = 0, material = "screen_ui", screen = true } } end,
        -- r34: the screens' state as Open77 tells it: live 0.8 s after its first panel (never, "nolive"); a picture every
        -- 100 ms from its source (none from a NativeUI document, "uiblack": only the black it was cleared to)
        list = function()
            local out = {}
            for id, sc in pairs(screens) do
                local n = nAttached(sc)
                local since = sc.firstAttach and (H.now - sc.firstAttach) or -1
                local live = n > 0 and since >= 800 and MODE ~= "nolive"
                local up = 0
                if live then
                    if MODE == "uiblack" and sc.src == "ui" then up = 1
                    else up = 1 + math.max(0, math.floor((H.now - math.max(sc.firstAttach + 800, (sc.srcAt or 0) + 300)) / 100)) end
                end
                out[#out + 1] = { id = id, width = sc.opts.width, height = sc.opts.height, source = sc.src, brightness = 1.15,
                                  attachments = n, applied = n, state = n == 0 and "idle" or (live and "live" or "waiting_texture"),
                                  detail = "", updates = up }
            end
            return out
        end,
        setSource = function(id, src)
            if not screens[id] then return false, "screen_not_found" end
            screens[id].src = type(src) == "table" and (src.page and "page" or (src.ui and "ui" or "none")) or "none"
            screens[id].srcAt = H.now
            return true
        end,
    }
    Open77.webui = { create = function(o)
        local pg = { opts = o, handlers = {}, sent = {} }
        function pg:on(ev, fn) self.handlers[ev] = fn return true end
        function pg:send(ev, m) self.sent[#self.sent + 1] = { ev = ev, m = m, at = H.now } return true end
        pages[#pages + 1] = pg
        SetTimeout(200, function() if pg.handlers["ncart:hello"] then pg.handlers["ncart:hello"]({ ua = "test" }) end end)
        return pg
    end }
end
CrystalPalace.frameMs = 16
function RegisterKeyMapping(cmd, label, key, fn) keys[cmd] = { label = label, key = key, fn = fn } return true end

-- the server: its clock, its word on the doors (every change, from the timetable on its clock), the snapshot when asked
local NC = nil                     -- shared/ncart.lua loads after this file: set in T.run
local function serverT() return U0 + H.now / 1000 - NC.EPOCH end
local srvDoors, srvSeq, srvSent = {}, 0, {}
local function deliver(name, msg) for _, fn in ipairs(H.net[name] or {}) do fn(msg) end end
local function doorRead(sid, T)
    local k, left, open = NC.dwellingAt(sid, T)
    if not k then return nil, "closed", nil end
    return k, open and "open" or "closing", T + left
end
local hold = {}                    -- the test's server may say a station's doors shut whatever the timetable says
local function serverTick()
    local T = serverT()
    for sid in pairs(NC.stations) do
        local k, state, leave = doorRead(sid, T)
        if hold[sid] then k, state, leave = nil, "closed", nil end
        local d = srvDoors[sid]
        if d == nil or d.state ~= state or d.k ~= k then
            srvSeq = srvSeq + 1
            local nd = { k = k, state = state, T = T, leave = leave or (d and d.leave), seq = srvSeq,
                         lastLeave = (state == "closed" and d and d.leave) or nil }
            srvDoors[sid] = nd
            if d ~= nil then
                local line = NC.stations[sid].line
                local m = { st = sid, line = line, k = nd.k, state = nd.state, T = nd.T, leave = nd.leave,
                            lastLeave = nd.lastLeave, seq = nd.seq,
                            track = nd.k and NC.trackName(line, nd.k) or nil, dwell = nd.k and NC.dwellOf(line, nd.k) or nil }
                srvSent[#srvSent + 1] = m
                SetTimeout(25, function() deliver("crystal_palace:ncart:doors", m) end)     -- the way over: 25 ms
            end
        end
    end
end
CreateThread(function() while not NC do Wait(10) end while true do serverTick() Wait(50) end end)
function TriggerServerEvent(name, payload)
    sent[#sent + 1] = { name = name, payload = payload, at = H.now }
    if name == "crystal_palace:clock" then
        SetTimeout(30, function()
            local unix = U0 + H.now / 1000
            SetTimeout(30, function() deliver("crystal_palace:clock", { unix = unix, t = payload.t, n = payload.n }) end)
        end)
    elseif name == "crystal_palace:ncart:doors?" then
        SetTimeout(40, function()
            local all = {}
            for sid, d in pairs(srvDoors) do
                all[#all + 1] = { st = sid, line = NC.stations[sid].line, k = d.k, state = d.state, T = d.T, leave = d.leave,
                                  lastLeave = d.lastLeave, seq = d.seq }
            end
            deliver("crystal_palace:ncart:doorsAll", { T = serverT(), doors = all })
        end)
    end
    return true
end

local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end
local function byModel(pat) local out = {} for id, p in pairs(props) do if p.model:find(pat, 1, true) then p.id = id out[#out + 1] = p end end return out end
local function soundsOf(ev, since) local out = {} for _, s in ipairs(sounds) do if s.ev == ev and s.at >= (since or 0) then out[#out + 1] = s end end return out end
local function lastSent(name) for i = #sent, 1, -1 do if sent[i].name == name then return sent[i] end end end

local T = {}
function T.run()
local results = {}
local function check(name, cond, detail) results[#results + 1] = { name = name, ok = cond and true or false, detail = detail } end
NC = CrystalPalace.ncart
local FX = CrystalPalace.ncartFx
local function nowT() return serverT() end
local function frameOf(sid) return N.stations[sid].frame, N.stations[sid].psd end
local function st(f, x, y)
    local dx, dy = x - f.o[1], y - f.o[2]
    return dx * f.u[1] + dy * f.u[2], dx * f.n[1] + dy * f.n[2]
end

H.run(H.now + 3000)
check("r31 ncart fx: the start: the server asked for every station's doors (logged: screens, sounds, the emitters)",
    lastSent("crystal_palace:ncart:doors?") ~= nil and H.find(("ncart fx: 0%%.31%%.0: asked the server for every station's doors %%(sent%%); "
    .. "screens %s, sounds on, the emitters on"):format(MODE == "noscreens" and "not in this game" or "on")) ~= nil)
check("r31 ncart fx: the snapshot of every station's doors taken (logged)", H.find("doors: every station's doors from the server %(24%)") ~= nil)

-- 1. onto Arrivals Hall's platform (NC8, the Ring Line): the leaves, the boards, the train's sound
local SID = "NC8"
local b = N.stations[SID].board
player.x, player.y, player.z = b.x, b.y, b.z
H.run(H.now + 2000)
local f, ps = frameOf(SID)
local leaves = byModel("int_mlt_jp_arasaka_a_glass_wall_a_h600_l600")
local okL = #leaves == 8
for _, lf in ipairs(leaves) do
    local s_, t_ = st(f, lf.pos.x, lf.pos.y)
    local near = false
    for _, dd in ipairs(ps.doors) do
        if math.abs(s_ - (dd - ps.w / 2)) < 0.02 or math.abs(s_ - (dd - 0.02)) < 0.02 then near = true end
    end
    if not near or math.abs(t_ - (ps.t + 0.035)) > 0.01 or math.abs(lf.pos.z - ps.z) > 1e-6 or lf.collision ~= false then okL = false end
end
check("r31 ncart fx: at the station the platform doors' leaves come out shut: two in each of its four doorways, in the screen's "
    .. "line (logged)", okL and H.find("the platform doors' leaves of NC8 %(Arrivals Hall%)") == nil and
    H.find("the platform doors' leaves of Arrivals Hall %(NC8%) are out: 8 made, 0 kept from before %(0 failed%); 4 doorways") ~= nil, #leaves)
if MODE == "noscreens" then
    check("r31 ncart fx (no screens): the boards stay off, said once; no panels", #byModel("monitor_device_c_screen_a") == 0 and
        H.find("no Open77.screens / NativeUI in this game: the boards stay the station's own") ~= nil)
else
    local panels = byModel("monitor_device_c_screen_a")
    local okB = #panels == 2
    for i, pnl in ipairs(panels) do
        local bd = nil
        for _, bb in ipairs(N.stations[SID].boards) do
            if math.abs(pnl.pos.x - bb.x) < 0.01 and math.abs(pnl.pos.y - bb.y) < 0.01 then bd = bb end
        end
        if not bd or math.abs(pnl.yaw - bd.yaw) > 1e-6 or not screens[1] or not screens[1].attached[pnl.id] then okB = false end
    end
    check("r31 ncart fx: the boards: one screen (1280 x 536, a NativeUI page) on a panel over each of the station's two boards "
        .. "(logged)", okB and screens[1].opts.width == 1280 and screens[1].opts.height == 536 and screens[1].opts.ui ~= nil and
        H.find("NC8's boards show this game's countdown: 2 panel%(s%)") ~= nil, { panels = #panels, screens = screenSeq })
    H.run(H.now + 2600)
    check("r34 ncart fx: the board's panel's mesh chunks told once it had time to come in (logged)",
        H.find("board 1 of NC8: 1 mesh chunk%(s%), 1 with a screen material") ~= nil)
    if MODE == "nolive" then
        -- away from the station and back: the time on a panel adds up (a train ride passes the stations: never 15 s at one)
        player.x, player.y, player.z = -1400, 120, 20
        H.run(H.now + 3000)
        local goneAway = #byModel("monitor_device_c_screen_a") == 0
        player.x, player.y, player.z = b.x, b.y, b.z
        local backAt = H.now
        H.run(H.now + 16000)
        local failAt = nil
        for _, l in ipairs(H.logs) do
            if l:find("never live in 15 s", 1, true) then failAt = tonumber(l:match("^%[%s*([%d.]+)%]")) break end
        end
        check("r34 ncart fx (never live): 15 s on the panels in all (from station to station) and the boards' panels go, the screens "
            .. "are off on this game (logged: the state), the station's own boards show", goneAway and failAt and
            failAt * 1000 - backAt < 13000 and #byModel("monitor_device_c_screen_a") == 0 and next(screens[1].attached) == nil
            and H.find("the station boards' screen: never live in 15 s %(state waiting_texture, on 2 panel part%(s%) of 2, 0 picture%(s%) in, source ui%) "
            .. "%-%- the screens are off on this game") ~= nil and FX.screens.off ~= nil, { off = FX.screens.off, failAt = failAt, backAt = backAt })
        H.run(H.now + 1000)
        check("r34 ncart fx (never live): no panels come back while the player stays at the station",
            #byModel("monitor_device_c_screen_a") == 0)
    elseif MODE == "uiblack" then
        H.run(H.now + 6000)
        local pg = pages[1]
        check("r34 ncart fx (the NativeUI document draws nothing): 5 s after the screen went live with no picture, the web page "
            .. "(web/ncart_screen.html, 1280 x 536, a world screen) is its source instead (logged)", pg and pg.opts.entry ==
            "web/ncart_screen.html" and pg.opts.width == 1280 and pg.opts.height == 536 and pg.opts.worldScreen == true and
            screens[1].src == "page" and H.find("the station boards' NativeUI document draws nothing on its screen in 5 s") ~= nil,
            pg and pg.opts)
        H.run(H.now + 1500)
        local lastB = nil
        for _, m in ipairs(pg and pg.sent or {}) do if m.ev == "ncart:board" then lastB = m.m end end
        check("r34 ncart fx (the NativeUI document draws nothing): the web page draws (live, logged) and the board's countdown goes "
            .. "to it", H.find("the station boards' screen is live: the web page draws on it") ~= nil and lastB and
            lastB.station == "Arrivals Hall" and FX.screens.board.src == "page", lastB)
    else
        check("r34 ncart fx: the boards' screen watched: live, its NativeUI document drawing (logged)",
            H.find("the station boards' screen is live: the NativeUI document draws on it") ~= nil and
            FX.screens.board.verdict == "live" and #pages == 0)
    end
end
-- r34: the board's model as the game last gave it: the NativeUI document's, or the web page's (uiblack)
local function boardModel(bd)
    if MODE == "uiblack" and pages[1] then
        local last = nil
        for _, m in ipairs(pages[1].sent) do if m.ev == "ncart:board" then last = m.m end end
        return last or {}
    end
    return bd and bd.model or {}
end

-- wait for a train to come in: the server's word opens the doors, the leaves slide open, the board says so
local k0 = NC.dwellingAt(SID, nowT())
if k0 then H.run(H.now + 26000) end
local w = NC.nextArrival(SID, nowT(), 1)       -- r32: the near track's train (A): the platform doors open for it
local bd = nil
for _, d in ipairs(docs) do if d.opts.models and d.opts.models.board then bd = d end end
local boards = bd and MODE ~= "noscreens" and MODE ~= "nolive"      -- r34: never live: no board of this game's
if boards then
    H.run(H.now + 600)
    local w2 = NC.nextArrival(SID, nowT())
    local mm = ("%d:%02d"):format(math.floor(math.floor(w2 + 0.5) / 60), math.floor(w2 + 0.5) % 60)
    local bm = boardModel(bd)
    local utc = math.floor(U0 + H.now / 1000) % 86400
    local want = { ("%02d:%02d"):format(utc // 3600, (utc % 3600) // 60), ("%02d:%02d"):format(((utc - 60) % 86400) // 3600, ((utc - 60) % 3600) // 60) }
    check("r35 ncart fx: the board's clock: the station's time (UTC) from the palace's clock", bm.clock == want[1] or bm.clock == want[2],
        { clock = bm.clock, want = want[1] })
    check("r31 ncart fx: the board counts down to the next train on the server's clock (its line, its station)",
        bm.station == "Arrivals Hall" and bm.line == NC.lines[NC.stations[SID].line].name:upper() and
        (bm.next == mm or math.abs(((tonumber(tostring(bm.next):match("^(%d+):")) or 0) * 60 + (tonumber(tostring(bm.next):match(":(%d+)$")) or 0)) - w2) <= 1.5),
        { next = bm.next, want = mm, state = bm.state })
end
local soundsBefore = #sounds
local arriveAt = H.now + math.floor(w * 1000)
H.run(arriveAt + 100)
local kA, leftA = NC.dwellingAt(SID, nowT())
local L = nowT() + (leftA or 0)
local opensAt = L - NC.dwell + NC.DOOR_DELAY
local doorMsg = nil
for _, m in ipairs(srvSent) do if m.st == SID and m.state == "open" then doorMsg = m end end
check("r31 ncart fx: the train stands: the server's word (open, train, the moment it leaves) reached the game", kA and doorMsg and
    doorMsg.k == kA and math.abs(doorMsg.leave - L) < 0.06 and FX.doors[SID] and FX.doors[SID].state == "open",
    { k = kA, msg = doorMsg })
local function leafOpenness()
    local maxShift = 0
    for _, lf in ipairs(byModel("int_mlt_jp_arasaka_a_glass_wall_a_h600_l600")) do
        local s_ = st(f, lf.pos.x, lf.pos.y)
        local best = math.huge
        for _, dd in ipairs(ps.doors) do
            for _, c in ipairs({ dd - ps.w / 2, dd - 0.02 }) do if math.abs(s_ - c) < math.abs(best) then best = s_ - c end end
        end
        if math.abs(best) > maxShift then maxShift = math.abs(best) end
    end
    return maxShift
end
check("r31 ncart fx: the leaves still shut until the doors open (a second after the train stops)", leafOpenness() < 0.01, leafOpenness())
-- step to the moment the doors open, then through the slide
local t0 = H.now
while serverT() < opensAt + 0.02 do H.run(H.now + 16) end
local startOpen = nil
while H.now - t0 < 5000 do
    if leafOpenness() > 0.01 and not startOpen then startOpen = serverT() end
    if leafOpenness() > 1.23 then break end
    H.run(H.now + 16)
end
check("r31 ncart fx: the leaves start to slide open when the server's train's doors open (within a frame and a step of it) "
    .. "and are open 1.2 s later (each 1.24 m aside)", startOpen and math.abs(startOpen - opensAt) < 0.12 and leafOpenness() > 1.23,
    { startOpen = startOpen, opensAt = opensAt, open = leafOpenness() })
check("r31 ncart fx: ...logged (the platform doors open, train, on the server's word)", H.find(
    "NC8: the platform doors open %(train " .. tostring(kA) .. ", on the server's word") ~= nil)
if boards then
    H.run(H.now + 600)
    local bm = boardModel(bd)
    check("r31 ncart fx: the board: NOW, DOORS OPEN and the seconds left", bm.next == "NOW" and tostring(bm.state):find("^DOORS OPEN  %d+ s$") ~= nil,
        { next = bm.next, state = bm.state })
end
-- the sounds: the train's running sound stopped as it came in, the doors' open sound on it
local doorOpen = soundsOf("dev_elevator_01_doors_open", t0 - 5000)
local runs = soundsOf("v_metro_default_traffic_01_start")
local runStops = soundsOf("v_metro_default_traffic_01_stop")
check("r31 ncart fx: the trains near the player have their sound emitters (projected props) and the game's running sound on them",
    #runs >= 1 and runs[1].entity and tostring(runs[1].entity):sub(1, 1) == "9" and count(projected) >= 1, { runs = #runs, proj = count(projected) })
check("r31 ncart fx: the train that came in: its running sound stopped (the _stop event), the doors' open sound on it",
    #runStops >= 1 and #doorOpen >= 1 and doorOpen[#doorOpen].entity ~= nil, { stops = #runStops, open = #doorOpen })
-- to the closing: doorsClose before it leaves, the leaves slide shut
local closesAt = L - NC.doorsClose
while serverT() < closesAt + 0.02 do H.run(H.now + 16) end
local startClose = nil
local t1 = H.now
while H.now - t1 < 4000 do
    if leafOpenness() < 1.23 and not startClose then startClose = serverT() end
    if leafOpenness() < 0.01 then break end
    H.run(H.now + 16)
end
check("r31 ncart fx: doorsClose before it leaves the leaves slide shut (shut 1.2 s later), the doors' close sound",
    startClose and math.abs(startClose - closesAt) < 0.12 and leafOpenness() < 0.01 and #soundsOf("dev_elevator_01_doors_close", t1 - 500) >= 1,
    { startClose = startClose, closesAt = closesAt })
if boards then check("r31 ncart fx: the board: DOORS CLOSING", boardModel(bd).state == "DOORS CLOSING", boardModel(bd).state) end
H.run(H.now + 6000)
check("r31 ncart fx: the doors heard on time: how late each came is summed (the clock off by less than a second, none logged)",
    FX.stats.heard > 0 and FX.stats.off == 0 and FX.stats.late.n > 0 and FX.stats.late.max < 0.2 and FX.stats.late.min > -0.01,
    { heard = FX.stats.heard, late = FX.stats.late })

-- 2. the server's word over the clock: it says the next train's doors stay shut -- they do, whatever the timetable says
local w3 = NC.nextArrival(SID, nowT(), 1)     -- r32: the near track's
hold[SID] = true
H.run(H.now + math.floor((w3 + NC.DOOR_DELAY + 2.0) * 1000))
local k3 = NC.dwellingAt(SID, nowT())
check("r31 ncart fx: the server keeps the doors shut (a train stands by the timetable): the leaves stay shut",
    k3 ~= nil and leafOpenness() < 0.01 and FX.doorsAt(SID, nowT()) == nil, { k = k3, open = leafOpenness() })
hold[SID] = nil
H.run(H.now + 300)
check("r31 ncart fx: ...and when it says they open, they open (on the server's word)", leafOpenness() > 0.2 or
    (select(2, FX.doorsAt(SID, nowT()))) ~= nil, leafOpenness())
H.run(H.now + 30000)

-- r32: the far track's train (B) at the station: it stands on track B, 6 m across from the platform's track; the platform
-- doors stay shut for it (logged), the board and the prompt say FAR TRACK, the list says another line's stops are the near
-- track's train's, its doors' sound plays on it
local function distTo(V, x, y)
    local best = math.huge
    for i = 1, #V do
        local a, c = V[i], V[(i % #V) + 1]
        local dx, dy = c[1] - a[1], c[2] - a[2]
        local l2 = dx * dx + dy * dy
        local t = l2 > 0 and math.max(0, math.min(1, ((x - a[1]) * dx + (y - a[2]) * dy) / l2)) or 0
        local d = math.sqrt((x - a[1] - dx * t) ^ 2 + (y - a[2] - dy * t) ^ 2)
        if d < best then best = d end
    end
    return best
end
local lnB = NC.lines[NC.stations[SID].line]
do
    if NC.dwellingAt(SID, nowT()) then H.run(H.now + 30000) end
    local wB = NC.nextArrival(SID, nowT(), 2)
    if boards and wB > 3 then
        H.run(H.now + math.floor((wB - 2.5) * 1000))
        H.run(H.now + 600)
        check("r32 ncart fx: the board says the next train comes in on the far track", tostring(boardModel(bd).state):find("FAR TRACK$") ~= nil,
            boardModel(bd).state)
    end
    local sB0 = #sounds
    H.run(H.now + math.floor((NC.nextArrival(SID, nowT(), 2) + NC.DOOR_DELAY + 2.0) * 1000))
    local kB, leftB = NC.dwellingAt(SID, nowT())
    local shut, maxOpen = true, 0
    for _ = 1, 8 do
        maxOpen = math.max(maxOpen, leafOpenness())
        H.run(H.now + 1000)
    end
    if maxOpen > 0.01 then shut = false end
    check("r32 ncart fx: train 2 stands on the far track (B): the platform doors stay shut through its dwell (logged once)",
        kB == 2 and FX.doorsAt(SID, nowT()) == 2 and shut and H.find("NC8: train 2 stands on the far track %(B%): the platform "
        .. "doors stay shut") ~= nil, { k = kB, open = maxOpen })
    -- its props on track B (6 m across from A's), none on A's here
    local onB, total = true, 0
    for _, pr in ipairs(byModel("public_train_a")) do
        if math.sqrt((pr.pos.x - b.x) ^ 2 + (pr.pos.y - b.y) ^ 2) < 60 then
            total = total + 1
            if distTo(lnB.tracks[2].verts, pr.pos.x, pr.pos.y) > 0.5 or distTo(lnB.verts, pr.pos.x, pr.pos.y) < 5.0 then onB = false end
        end
    end
    check("r32 ncart fx: the far track's train is drawn on track B (every prop of it within 0.5 m of B, 6 m from A)",
        onB and total == 6, { props = total })
    -- its sound emitter on B, the doors' open sound on it
    local emB = false
    for _, e in pairs(projected) do
        if e.pos and math.sqrt((e.pos.x - b.x) ^ 2 + (e.pos.y - b.y) ^ 2) < 40 and distTo(lnB.tracks[2].verts, e.pos.x, e.pos.y) < 0.3 then
            emB = true
        end
    end
    local opB = {}
    for i = sB0 + 1, #sounds do if sounds[i].ev == "dev_elevator_01_doors_open" then opB[#opB + 1] = sounds[i] end end
    check("r32 ncart fx: its sound emitter rides on track B; the doors' open sound played on it", emB and #opB >= 1 and
        opB[1].entity ~= nil, { emitter = emB, opened = #opB })
    if boards then
        H.run(H.now + 600)
        local bm = boardModel(bd)
        check("r32 ncart fx: the board: NOW, DOORS OPEN and the seconds left -- FAR TRACK", bm.next == "NOW" and
            tostring(bm.state):find("^DOORS OPEN  %d+ s  ·  FAR TRACK$") ~= nil, bm.state)
    end
    check("r32 ncart fx: the prompt: far track, the doors' seconds, E for this line's stops", CARD and CARD.key == "E" and
        tostring(CARD.sublabel):find("^Far track  %-  Doors open %d+ s  %-  E: this line's stops$") ~= nil,
        CARD and CARD.sublabel)
    -- the list from the far track's train: another line's stations are the near track's train's
    keys.cp_ncart_use.fn()
    H.run(H.now + 400)
    local hud2 = nil
    for _, d in ipairs(docs) do if d.opts.models and d.opts.models.ncart then hud2 = d end end
    local sameVia, otherVia = nil, nil
    for _, row in ipairs(hud2 and hud2.model.rows or {}) do
        if NC.stations[row.id].line == NC.stations[SID].line then sameVia = sameVia or row.via else otherVia = otherVia or row.via end
    end
    check("r32 ncart fx: the list from the far track's train: this line's stops as ever, another line's: the near track's train "
        .. "only (logged: train 2, track B)", sameVia == "" and otherVia == "near track's train only" and
        H.find("the destinations' list open at Arrivals Hall: 23 stations %(train 2, track B%)") ~= nil, { same = sameVia, other = otherVia })
    if hud2 and hud2.handlers.keydown then hud2.handlers.keydown({ key = "escape" }) end
    H.run(H.now + math.floor(((leftB or 20) + 2.0) * 1000))
end

-- 3. the stop list's sounds (the game's own NCART menu)
H.run(H.now + math.floor((NC.nextArrival(SID, nowT()) + 2.0) * 1000))
local n2d = #sounds
keys.cp_ncart_use.fn()
H.run(H.now + 400)
local hud = nil
for _, d in ipairs(docs) do if d.opts.models and d.opts.models.ncart then hud = d end end
if hud and hud.handlers.keydown then
    hud.handlers.keydown({ key = "down" })
    hud.handlers.keydown({ key = "escape" })
end
H.run(H.now + 200)
local evs = {}
for i = n2d + 1, #sounds do evs[#evs + 1] = sounds[i].twoD and sounds[i].ev or nil end
check("r31 ncart fx: the stop list plays the game's NCART menu sounds: open, browse, close (2D)", table.concat(evs, ",") ==
    "ui_metro_open,ui_metro_browse,ui_metro_close", table.concat(evs, ","))

-- 4. a ride: the car's own sounds and screens
local k4, left4 = NC.dwellingAt(SID, nowT())
if not k4 then
    H.run(H.now + math.floor((NC.nextArrival(SID, nowT()) + 1.5) * 1000))
    k4, left4 = NC.dwellingAt(SID, nowT())
end
local to = "NC10"
local Tb = nowT()
local sch = NC.rideSchedule(SID, to, k4, Tb, 1)
local stops = {}
for _, m in ipairs(sch.marks) do stops[#stops + 1] = { at = m.at, text = m.text, kind = m.kind } end
local n4 = #sounds
deliver("crystal_palace:ncart:ride", { op = "start", mode = "train", id = 31, from = SID, to = to, fromName = "Arrivals Hall",
    toName = NC.stations[to].name, line = "RL", toLine = "RL", k = k4, Tb = Tb, seconds = sch.T1 - Tb, stops = stops, same = true,
    body = "server", unit = 1, seat = { u = 1, slot = 20, side = -1, j = 5 } })
H.run(H.now + 1500)
local enter = soundsOf("v_metro_ue_int_enter", 0)
local int = byModel("ue_metro_train_01.ent")
check("r31 ncart fx: the ride starts: the metro's own inside sound on the rider (logged); the seat said", #enter == 1 and
    enter[1].entity == nil and H.find("ride #31: inside the car: v_metro_ue_int_enter") ~= nil and
    H.find("ride #31: seat 6 on the left side of car 2") ~= nil, #enter)
if MODE == "nolive" then
    local carScreen = nil
    for id, sc in pairs(screens) do if sc.opts.height == 400 then carScreen = sc end end
    check("r34 ncart fx (never live): the car's own screens stay -- no screen of this game's on the interior", carScreen == nil)
elseif MODE ~= "noscreens" then
    local carScreen = nil
    for id, sc in pairs(screens) do if sc.opts.height == 400 then carScreen = sc end end
    local cd = nil
    for _, d in ipairs(docs) do if d.opts.models and d.opts.models.car then cd = d end end
    H.run(H.now + 600)
    local cm = cd and cd.model
    if MODE == "uiblack" then                      -- r34: the car's NativeUI document draws nothing either: its web page
        H.run(H.now + 7500)
        cm = nil
        for _, pg in ipairs(pages) do
            if pg.opts.height == 400 then for _, m in ipairs(pg.sent) do if m.ev == "ncart:car" then cm = m.m end end end
        end
        check("r34 ncart fx (the NativeUI document draws nothing): the car's screen takes its web page too (live, logged)",
            cm ~= nil and carScreen and carScreen.src == "page" and H.find("the car's screen is live: the web page draws on it") ~= nil, cm)
    else
        check("r34 ncart fx: the car's screen watched: live, its NativeUI document drawing (logged)",
            H.find("the car's screen is live: the NativeUI document draws on it") ~= nil or (function() H.run(H.now + 1500)
                return H.find("the car's screen is live: the NativeUI document draws on it") ~= nil end)())
    end
    check("r31 ncart fx: the car's screens show the next stop and the time to it (a page on the interior's screens)", carScreen and
        int[1] and carScreen.attached[int[1].id] and cm and cm.next ~= "" and tostring(cm.eta):find("^%d+:%d%d$") ~= nil and
        cm.route == "ARRIVALS HALL  >  " .. NC.stations[to].name:upper(), cm)
end
local dep = Tb + (left4 or 0)
H.run(H.now + math.floor((dep - nowT() + 1.0) * 1000))
check("r31 ncart fx: the train leaves: the metro's speed-up sound", #soundsOf("v_metro_ue_int_speed_up", 0) >= 1)
-- r35: the stations the car passes take the parked leaves back: no new leaf made while riding (each new one a spawn)
local glassMade0 = 0
for _, l in ipairs(H.logs) do
    local made = l:match("the platform doors' leaves of .- are out: (%d+) made")
    if made then glassMade0 = glassMade0 + tonumber(made) end
end
H.run(H.now + math.floor((sch.T1 - NC.ARRIVE_S - nowT() - 3.0) * 1000))
check("r31 ncart fx: coming into a stop: the slow-down sound (once per stop)", #soundsOf("v_metro_ue_int_slow_down", 0) >= 1)
H.run(H.now + 6000)
deliver("crystal_palace:ncart:release", { id = 31, why = "arrived", place = true })
H.run(H.now + 800)
deliver("crystal_palace:ncart:ride", { op = "end", id = 31, why = "arrived" })
H.run(H.now + 500)
local glassMade1, kept = 0, 0
for _, l in ipairs(H.logs) do
    local made, k2 = l:match("the platform doors' leaves of .- are out: (%d+) made, (%d+) kept from before")
    if made then glassMade1 = glassMade1 + tonumber(made) kept = kept + tonumber(k2) end
end
check("r35 ncart fx: the stations the ride passes take the parked leaves back (logged: kept from before), none made while "
    .. "riding", glassMade1 == glassMade0 and kept >= 8 and H.find("go in %(the player moved on%): 8, kept for the next station") ~= nil,
    { before = glassMade0, after = glassMade1, kept = kept })
check("r35 ncart fx: the trains' sound emitters are placed (scale 0.01, as the game takes it) and kept: none refused, a "
    .. "running sound played on one", H.find("sound emitter could not be placed") == nil and (projectedMade or 0) >= 1 and
    #soundsOf("v_metro_default_traffic_01_start") >= 1, { made = projectedMade })
check("r35 ncart fx: the platform's step never failed (the board's clock no longer reads os.date, which the game has not)",
    H.find("the platform effects %(step%) failed") == nil)
check("r31 ncart fx: the end: the exit sound, the car's screens given back (logged)", #soundsOf("v_metro_ue_int_exit", 0) == 1
    and H.find("ride #31: the car's sounds and screens off %(arrived%)") ~= nil and (MODE == "noscreens" or #detaches >= 1))

-- 5. away from the stations: the leaves, the panels and the emitters go
player.x, player.y, player.z = -1400, 120, 20
H.run(H.now + 3000)
check("r31 ncart fx: away from the stations: the leaves, the boards' panels and the sound emitters go (logged)",
    #byModel("int_mlt_jp_arasaka_a_glass_wall_a_h600_l600") == 0 and #byModel("monitor_device_c_screen_a") == 0 and
    count(projected) == 0 and H.find("the platform doors' leaves of NC8 go in %(the player moved on%): 8") ~= nil and
    H.find("away from the stations: the trains go in") ~= nil, count(projected))
H.commands.cp_ncart_fx.fn(0, {})
check("r31 ncart fx: /cp_ncart_fx prints the state (r34: the screens' verdicts)", H.find("ncart fx: 0%.31%.0: doors heard %d+ %(snapshots 1") ~= nil
    and H.find(MODE == "noscreens" and "the boards' not made, the car's not made" or (MODE == "nolive" and "the boards' failed, the car's not made; off: the station boards' screen: never live in 15 s"
        or (MODE == "uiblack" and "the boards' live %(web page%), the car's live %(web page%)" or "the boards' live %(NativeUI%), the car's live %(NativeUI%)")), 1, true) ~= nil)
check("r31 ncart fx: no Lua errors", (H.errors or 0) == 0, H.errors)
return results
end

return T
